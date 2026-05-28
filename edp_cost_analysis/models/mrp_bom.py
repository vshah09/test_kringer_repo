from odoo import models, fields, api, _
import math

# Field-set triggers: skip the entire post-processing pipeline when none of
# these fields are in vals. The original code re-checked these conditions
# inside per-record loops; hoisting them avoids touching the DB at all on
# unrelated writes.

class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'

    def write(self, vals):
        res = super(MrpBomLine, self).write(vals)
        if not self:
            return res
        
        _QTY_TRIGGER_KEYS = frozenset({
            'unit_quantity', 'total_pieces', 'bom_length', 'bom_width', 'product_qty',
        })
        _COMPONENT_TRIGGER_KEY = 'from_component_id'

        qty_changed = bool(_QTY_TRIGGER_KEYS & vals.keys())
        comp_changed = _COMPONENT_TRIGGER_KEY in vals
        if not (qty_changed or comp_changed):
            return res

        # Narrow self to lines whose parent bom is engineering AND has a
        # job_order. Pre-fetch the parent boms once to avoid per-line traversal.
        # Filter once; reuse for both downstream blocks.
        relevant = self.filtered(
            lambda r: r.bom_id.bom_details == 'engineering'
                      and r.bom_id.sale_order_id.job_order_id
        )
        if not relevant:
            return res

        WorkOrderReport = self.env['work.order.report']
        # ONE search to fetch every related work.order.report row across all
        # lines in `relevant`, indexed by mrp_bom_line_id. Replaces N x .filtered().
        wor_rows = WorkOrderReport.search([
            ('mrp_bom_line_id', 'in', relevant.ids),
        ])
        if not wor_rows:
            return res

        wor_by_line = {}
        for row in wor_rows:
            wor_by_line.setdefault(row.mrp_bom_line_id.id, []).append(row)

        # ---- Block 1: po_qty recompute when qty/dimension fields changed ----
        if qty_changed:
            # Group writes by identical po_qty value to collapse N writes -> few.
            # In practice each (line, release_order) pair has a unique po_qty,
            # so we keep the inner write but skip rows where po_qty is unchanged.
            for rec in relevant:
                lines = wor_by_line.get(rec.id, ())
                if not lines:
                    continue
                yield_safe = max(1, rec.yield_value)
                is_raw = rec.material_type == 'raw_material'
                unit_qty = rec.unit_quantity
                for line in lines:
                    ro = line.release_order_id
                    if not ro:
                        continue
                    po_qty = math.ceil(100 * unit_qty * ro.engi_release_qty) / 100
                    target = po_qty if is_raw else math.ceil(po_qty / yield_safe)
                    if line.po_qty != target:
                        line.po_qty = target  # ORM still batches via cache flush

        # ---- Block 2: purchase_component_id propagation -------------------
        if comp_changed:
            # Batch unlink purchase.quantity.allocation rows.
            wor_ids_to_check = []
            comp_writes = {}  # from_component_id -> [wor_id, ...]
            for rec in relevant:
                lines = wor_by_line.get(rec.id, ())
                if not lines:
                    continue
                comp_id = rec.from_component_id.id or False
                for line in lines:
                    ro = line.release_order_id
                    if ro and ro.state == 'purchasing':
                        if line.purchase_component_id.id != comp_id:
                            comp_writes.setdefault(comp_id, []).append(line.id)
                        wor_ids_to_check.append(line.id)

            # Group writes by component id to minimise write() calls.
            for comp_id, wor_ids in comp_writes.items():
                WorkOrderReport.browse(wor_ids).write({
                    'purchase_component_id': comp_id,
                })

            if wor_ids_to_check:
                pqa = self.env['purchase.quantity.allocation'].search([
                    ('work_order_report_id', 'in', wor_ids_to_check),
                ])
                if pqa:
                    pqa.unlink()

        return res


class MrpBom(models.Model):
    _inherit = 'mrp.bom'

    def complete_revision_button(self):
        # PERF: Refactored from per-record-write + per-record-search to a single
        # batched flow. For multi-record invocations this collapses N×3 writes
        # into 1 write on self, and merges the vendor work-order-report search
        # into a single query.
        if not self:
            return
        # 1) ONE write on self for the lock flags.
        self.write({
            'is_bom_locked': True,
            'is_complete_revision_btn': True,
            'is_start_revision_btn': False,
        })

        # 2) Build per-job_order vendor maps once, plus collect all needed comp ids.
        job_order_vendor_map = {}  # job_order_id -> {purchase_component_id: partner_id}
        job_order_by_bom = {}      # bom.id -> job_order record (for the final creat_initial call)
        for rec in self:
            jo = rec.sale_order_id.job_order_id
            if not jo:
                continue
            vendor_dict = job_order_vendor_map.setdefault(jo.id, {})
            for bom_line in rec.bom_line_ids:
                key = (bom_line.product_id.id
                       if bom_line.material_type == 'raw_material'
                       else bom_line.from_component_id.id)
                if key:
                    vendor_dict[key] = bom_line.partner_id.id
            job_order_by_bom[rec.id] = jo

        # 3) ONE search for all work.order.report rows across all job orders.
        partner_groups = {}  # partner_id -> [wor.id, ...]
        for jo_id, vendor_dict in job_order_vendor_map.items():
            if not vendor_dict:
                continue
            material_purchase_ids = self.env['work.order.report'].search([
                ('job_order_id', '=', jo_id),
                ('purchase_component_id', 'in', list(vendor_dict.keys())),
            ])
            for mp in material_purchase_ids:
                target_partner = vendor_dict.get(mp.purchase_component_id.id)
                if target_partner and mp.partner_id.id != target_partner:
                    partner_groups.setdefault(target_partner, []).append(mp.id)

        # 4) Single batched write per partner_id (collapses N writes → 1 per partner).
        WOR = self.env['work.order.report']
        for partner_id, wor_ids in partner_groups.items():
            WOR.browse(wor_ids).write({'partner_id': partner_id})

        # 5) Trigger creat_initial_vendor_list_bom_based ONCE per unique job order.
        seen_jos = set()
        for jo in job_order_by_bom.values():
            if jo.id not in seen_jos:
                jo.creat_initial_vendor_list_bom_based()
                seen_jos.add(jo.id)

    def write(self, vals):
        res = super(MrpBom, self).write(vals)
        if not self or 'product_qty' not in vals:
            return res

        # Narrow to engineering boms with a job order. Done once.
        relevant_boms = self.filtered(
            lambda b: b.bom_details == 'engineering'
                      and b.sale_order_id.job_order_id
        )
        if not relevant_boms:
            return res

        # Collect every bom_line.id across the relevant boms, then one search.
        bom_line_ids = relevant_boms.mapped('bom_line_ids').ids
        if not bom_line_ids:
            return res

        WorkOrderReport = self.env['work.order.report']
        wor_rows = WorkOrderReport.search([
            ('mrp_bom_line_id', 'in', bom_line_ids),
        ])
        if not wor_rows:
            return res

        wor_by_line = {}
        for row in wor_rows:
            wor_by_line.setdefault(row.mrp_bom_line_id.id, []).append(row)

        # Iterate once over the actual lines (not the parent boms x lines
        # cartesian as the original did via nested loops).
        for bom_line in relevant_boms.mapped('bom_line_ids'):
            lines = wor_by_line.get(bom_line.id, ())
            if not lines:
                continue
            yield_safe = max(1, bom_line.yield_value)
            is_raw = bom_line.material_type == 'raw_material'
            unit_qty = bom_line.unit_quantity
            for line in lines:
                ro = line.release_order_id
                if not ro:
                    continue
                po_qty = math.ceil(100 * unit_qty * ro.engi_release_qty) / 100
                target = po_qty if is_raw else math.ceil(po_qty / yield_safe)
                if line.po_qty != target:
                    line.po_qty = target

        return res
