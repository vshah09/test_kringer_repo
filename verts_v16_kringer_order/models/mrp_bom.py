# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class MrpBom(models.Model):
    _inherit = 'mrp.bom'

    bom_prep_operation_ids = fields.One2many('bom.prep.operation', 'bom_id', 'Prep Operation')
    mrp_bom_count = fields.Integer('Bom Count', compute='_mrp_bom_count')
    sale_order_id = fields.Many2one('sale.order')
    parent_bom_id = fields.Many2one('mrp.bom')
    is_bom_locked = fields.Boolean()
    bom_details = fields.Selection([('estimated', 'Estimated'), ('engineering', 'Engineering')], string="BoM Details", default='estimated',copy=False)
    revision_control_log_ids = fields.One2many("revision.control.log",'bom_id',"Revision Control Log")
    kringer_version = fields.Integer("Version")
    is_start_revision_btn = fields.Boolean()
    is_complete_revision_btn = fields.Boolean()
    mrp_bom_line_id = fields.Many2one('mrp.bom.line', "Bom Line")


    def action_add_operation(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": "prep.operation.wizard",
            "view_mode": 'form',
            "name": "Prep Operation",
            "context": {'default_bom_id': self.id},
            "target": "new",
        }

    def _mrp_bom_count(self):
        # PERF + BUGFIX: original used `self.id` instead of `rec.id` (so the
        # search domain was constant across all recs in `self`, returning the
        # same count for every record). Replaced with a single read_group that
        # counts children per parent in one SQL aggregate.
        if not self:
            return
        counts = {}
        groups = self.env['mrp.bom'].read_group(
            [('parent_bom_id', 'in', self.ids)],
            ['parent_bom_id'],
            ['parent_bom_id'],
        )
        for g in groups:
            counts[g['parent_bom_id'][0]] = g['parent_bom_id_count']
        for rec in self:
            rec.mrp_bom_count = counts.get(rec.id, 0)

    def action_view_bom(self):
        mrp_bom = self.env['mrp.bom'].search([('parent_bom_id', '=', self.id)]).ids
        action = {
            'name': _('Bill of Materials'),
            'view_mode': 'list,form',
            'res_model': 'mrp.bom',
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', mrp_bom)]
        }
        return action

    @api.onchange('product_uom_id')
    def onchange_product_uom_id(self):
        res = super(MrpBom, self).onchange_product_uom_id()
        if self.product_tmpl_id and self.product_tmpl_id.is_intermediate_product:
            self.product_tmpl_id.uom_id = self.product_uom_id.id
            self.product_tmpl_id.uom_po_id = self.product_uom_id.id
        return res

    @api.onchange('product_tmpl_id')
    def onchange_ref_product_tmpl_id(self):
        if self.product_tmpl_id:
            domain = [('product_tmpl_id', '=', self.product_tmpl_id.id)]
            if self.id.origin:
                domain.append(('id', '!=', self.id.origin))
            number_of_bom_of_this_product = self.env['mrp.bom'].search_count(domain)
            if number_of_bom_of_this_product:  # add a reference to the bom if there is already a bom for this product
                self.code = _("%s (new) %s", self.product_tmpl_id.name, number_of_bom_of_this_product)
            else:
                self.code = self.product_tmpl_id.name


    def action_start_revision(self):
        # PERF: original ran four per-rec writes plus two per-rec searches per
        # invocation. We now collect copies and batch the child-search/write
        # passes across all recs in self.
        Bom = self.env['mrp.bom']
        copy_recs = Bom.browse()  # accumulating recordset of all copies
        original_recs = self
        for rec in self:
            copy_mrp_bom = rec.copy()
            copy_mrp_bom.write({
                'bom_details': 'engineering',
                'kringer_version': rec.kringer_version + 1,
                'code': str(copy_mrp_bom.code or '') + "-" + str(rec.kringer_version + 1),
                'is_complete_revision_btn': False,
                'is_start_revision_btn': True,
                'is_bom_locked': False,
            })
            copy_recs |= copy_mrp_bom

        # Batch: one search returns every child of every copy.
        if copy_recs:
            copy_children = Bom.search([('parent_bom_id', 'in', copy_recs.ids)])
            if copy_children:
                copy_children.write({
                    'bom_details': 'engineering',
                    'is_complete_revision_btn': False,
                    'is_start_revision_btn': True,
                })

        # Batch: lock all originals in one write.
        if original_recs:
            original_recs.write({
                'is_bom_locked': True,
                'bom_details': 'engineering',
                'is_start_revision_btn': True,
            })
            # Batch: one search returns every child of every original.
            original_children = Bom.search([('parent_bom_id', 'in', original_recs.ids)])
            if original_children:
                original_children.write({
                    'is_bom_locked': True,
                    'bom_details': 'engineering',
                    'is_complete_revision_btn': False,
                    'is_start_revision_btn': True,
                })

    def complete_revision_button(self):
        # PERF: collapsed three per-rec attribute assignments (each triggering
        # a separate write() cycle) into ONE batched write on self.
        if self:
            self.write({
                'is_bom_locked': True,
                'is_complete_revision_btn': True,
                'is_start_revision_btn': False,
            })
