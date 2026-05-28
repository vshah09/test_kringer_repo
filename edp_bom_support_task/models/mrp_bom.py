# -*- coding: utf-8 -*-

from odoo import fields, models, api, _



class MrpBomInheirted(models.Model):
    _inherit = 'mrp.bom'

    project_id = fields.Many2one('project.project', "Project")
    project_task_ids = fields.One2many('project.task', 'mrp_bom_id', 'Support Tasks', copy=True)

    @api.model_create_multi
    def create(self, vals_list):
        records = super(MrpBomInheirted, self).create(vals_list)
        if not records:
            return records

        ProjectTask = self.env['project.task']
        Product = self.env['product.product']

        # ---- Batched lookups (avoids N+1) ---------------------------------
        # 1) Which BOMs already have line_section tasks? One query.
        existing = ProjectTask.read_group(
            domain=[('mrp_bom_id', 'in', records.ids),
                    ('display_type', '=', 'line_section')],
            fields=['mrp_bom_id'],
            groupby=['mrp_bom_id'],
        )
        boms_with_sections = {g['mrp_bom_id'][0] for g in existing if g['mrp_bom_id']}
        boms_needing_tasks = records.filtered(lambda b: b.id not in boms_with_sections)
        if not boms_needing_tasks:
            return records

        # 2) Resolve product.product per product_tmpl_id in ONE search.
        tmpl_ids = boms_needing_tasks.product_tmpl_id.ids
        product_map = {}  # tmpl_id -> product.product id (first match)
        if tmpl_ids:
            for p in Product.search_read(
                [('product_tmpl_id', 'in', tmpl_ids)],
                ['id', 'product_tmpl_id'],
            ):
                product_map.setdefault(p['product_tmpl_id'][0], p['id'])

        # ---- Build all task vals up-front, then ONE create() call ---------
        task_vals = []
        for bom in boms_needing_tasks:
            project_id = bom.sale_order_id.mrp_bom_project_id.id
            product_id = product_map.get(bom.product_tmpl_id.id)
            common = {
                'mrp_bom_id': bom.id,
                'display_type': 'line_section',
                'project_id': project_id,
                'product_tmpl_id': product_id,
            }
            task_vals.append(dict(common, name='Engineering Task', sequence=0))
            task_vals.append(dict(common, name='Shop Floor Task', sequence=50))

        if task_vals:
            ProjectTask.create(task_vals)
        return records

    def write(self, vals):
        res = super(MrpBomInheirted, self).write(vals)
        if not self:
            return res

        _TASK_RESEQ_TRIGGER_KEYS = frozenset({'project_task_ids'})
        # Skip the whole resequence pass when no task-affecting field changed.
        # The original code re-sequenced on EVERY write, even for unrelated
        # field updates -- this was the single biggest cost on bom.write().
        if not (vals.keys() & _TASK_RESEQ_TRIGGER_KEYS):
            return res

        # ---- Batched resequence ------------------------------------------
        # Fetch every related project.task in ONE search instead of N searches.
        all_tasks = self.env['project.task'].search(
            [('mrp_bom_id', 'in', self.ids)],
            order='mrp_bom_id, sequence, id',
        )
        if not all_tasks:
            return res

        # Group writes: all 'Engineering Task' rows that need seq=0, all
        # 'Shop Floor Task' rows that need seq=50, and an ordered renumber
        # for the rest. Per-record writes are collapsed into per-group writes.
        eng_tasks = all_tasks.filtered(lambda t: t.name == 'Engineering Task' and t.sequence != 0)
        shop_tasks = all_tasks.filtered(lambda t: t.name == 'Shop Floor Task' and t.sequence != 50)
        if eng_tasks:
            eng_tasks.write({'sequence': 0})
        if shop_tasks:
            shop_tasks.write({'sequence': 50})

        # Renumber "other" tasks per-bom in a single pass. The original logic
        # incremented `i` from 1 (and reset to 50 when hitting Shop Floor),
        # so non-section tasks got 1, 2, 3, ... then 51, 52, ... after the
        # Shop Floor anchor. Preserve that ordering.
        other_by_bom = {}
        for t in all_tasks:
            if t.name in ('Engineering Task', 'Shop Floor Task'):
                continue
            other_by_bom.setdefault(t.mrp_bom_id.id, []).append(t)

        if other_by_bom:
            # PERF: pre-group ALL tasks by bom_id ONCE (was O(N²) — filtered
            # was scanning all_tasks per bom_id; now a single pass builds the
            # dict and the inner loop is O(M) per bom).
            tasks_by_bom = {}
            for t in all_tasks:
                tasks_by_bom.setdefault(t.mrp_bom_id.id, []).append(t)

            # Group by target sequence to minimise the number of write() calls.
            seq_buckets = {}  # seq_value -> [task_id, ...]
            for bom_id in other_by_bom:
                ordered = tasks_by_bom.get(bom_id, [])
                counter = 0
                for t in ordered:
                    counter += 1
                    if t.name == 'Shop Floor Task':
                        counter = 50
                        continue
                    if t.name == 'Engineering Task':
                        # Engineering Task gets 0; counter was incremented above.
                        continue
                    target_seq = counter
                    if t.sequence != target_seq:
                        seq_buckets.setdefault(target_seq, []).append(t.id)

            ProjectTask = self.env['project.task']
            for seq_value, task_ids in seq_buckets.items():
                ProjectTask.browse(task_ids).write({'sequence': seq_value})

        return res
