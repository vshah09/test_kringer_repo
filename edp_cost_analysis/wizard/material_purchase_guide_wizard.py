
# -*- coding: utf-8 -*-

from odoo import models, fields ,api
from odoo.tools import groupby
import math
class MaterialPurchaseGuideWizard(models.TransientModel):
    _name = 'material.purchase.guide.wizard'
    _description = "material.purchase.guide.wizard"


    release_order_id = fields.Many2one(
        string='release_order',
        comodel_name='release.order',
    )
    
    material_purchase_guide_wizard_line_ids = fields.One2many('material.purchase.guide.wizard.line', 'wizard_id', string='Material List')

    @api.onchange('release_order_id')
    def _onchange_release_order_id(self):
        for rec in self:
            purchase_material_lines = [(5,0,0)]
            mrp_bom_id = self.env['mrp.bom'].search([('sale_order_id','=',rec.release_order_id.sale_order_id.id), ('product_tmpl_id','=',rec.release_order_id.product_id.product_tmpl_id.id),('is_bom_locked','=',True)],limit=1)
            for line in self.env['mrp.bom.line'].search([('bom_id','=',mrp_bom_id.id)]):
                po_qty = line.unit_quantity*rec.release_order_id.engi_release_qty
                vals = ({
                    'mrp_bom_line_id' : line.id,
                    'po_qty' : math.ceil(po_qty/max(1,line.yield_value)) if line.from_component_id else po_qty,
                    'purchase_component_id' : line.from_component_id.id if line.from_component_id else line.product_id.id
                })
                purchase_material_lines.append((0,0,vals))
            rec.material_purchase_guide_wizard_line_ids = purchase_material_lines
            


class MaterialPurchaseGuideLineWizard(models.TransientModel):
    _name = 'material.purchase.guide.wizard.line'
    _description = "material.purchase.guide.wizard.line"

    wizard_id = fields.Many2one('material.purchase.guide.wizard', string='Wizard Id')

    mrp_bom_line_id = fields.Many2one('mrp.bom.line')
    detail_no = fields.Char(string='Detail No',related='mrp_bom_line_id.detail_no')
    component_id = fields.Many2one('product.product',related='mrp_bom_line_id.product_id', string="Component")
    purchase_component_id = fields.Many2one('product.product',string="Need To Purchase Component")
    po_qty = fields.Integer('Required Component Qty')
