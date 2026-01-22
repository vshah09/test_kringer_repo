from odoo import models, fields, api, _
import math
from datetime import datetime, date
from odoo.exceptions import ValidationError



class BomLiquidTable(models.Model):
    _name = 'bom.liquid.table'
    _description = "Bom Liquid Table"

    bom_ids =  fields.Many2many('mrp.bom',string='Total Liquid Allocation',column1='liquid_allocation_id',column2='bom_id')
    
    detail_no =  fields.Char(string='Detail No',readonly=True)

    liquid_selection = fields.Selection([
        ('URETHANE', 'Polyurethane'),
        ('ELASTOMER','Elastomer'),
        ('MOLD','Mold Cast'),
        ('POLYSPRAY','Poly Spray')
    ], string='Liquid Selection')

    product_qty = fields.Float(string='Product Qty',readonly=True)
    product_id = fields.Many2one('product.product',readonly=True)
    
    thickness = fields.Float(related='product_id.thickness')
    thickness_uom_id = fields.Many2one(related='product_id.thickness_uom_id')

    length = fields.Float(related='product_id.length')
    length_uom_id = fields.Many2one(related='product_id.length_uom_id')

    width = fields.Float(related='product_id.width')
    width_uom_id = fields.Many2one(related='product_id.width_uom_id')

    liquid_uom_id = fields.Many2one('uom.uom',
                                    default=lambda self: self.env['uom.uom'].search([('name', '=', 'GAL')]).id,string="UOM",readonly=True)

    estimated_unit_liquid = fields.Float(string='Estimated Liquid/Qty',readonly=True)
    estimated_total_liquid = fields.Float(string='Total Estimated Liquid',readonly=True)

    actual_unit_liquid = fields.Float(string='Actual Liquid/Qty')
    actual_total_liquid = fields.Float('Total Actual Liquid',compute='_compute_actual_total_liquid',store=True)

    estimated_unit_liquid_cost = fields.Float(string='Estimated Unit Liquid Cost')
    estimated_total_liquid_cost = fields.Float(string='Estimated Total Liquid Cost')

    actual_unit_liquid_cost = fields.Float(string='Actual Unit Liquid Cost')
    actual_total_liquid_cost = fields.Float(string='Actual Total Liquid Cost')

    revision_type = fields.Many2one('revision.type', 'Revision Type')
    revision_description = fields.Text("Revision Description")

    @api.onchange('actual_unit_liquid','product_qty')
    @api.depends('actual_unit_liquid','product_qty')
    def _compute_actual_total_liquid(self):
        for rec in self:
            rec.actual_total_liquid = rec.actual_unit_liquid * rec.product_qty
            rec.calculate_actual_liquid_cost()

    def calculate_cost(self,liquid_ammount):
        # liquid_ammount would be 
        # URETHANE -> grams 
        # ELASTOMER ->grams
        # MOLD -> GAL

         liquid_default_add_price_1 = self.env['ir.config_parameter'].sudo().get_param('edp_bom_summary.liquid_default_add_price_1',1.3)
         liquid_default_add_price_2 = self.env['ir.config_parameter'].sudo().get_param('edp_bom_summary.liquid_default_add_price_2',3.2)    
         liquid_default_add_price_mold = self.env['ir.config_parameter'].sudo().get_param('edp_bom_summary.liquid_default_add_price_mold',50.0)    

        

         for rec in self:
            unit_cost = 0.0

            if rec.liquid_selection == 'URETHANE':
                unit_cost = float(liquid_ammount/454)*float(liquid_default_add_price_1)*float(liquid_default_add_price_2)
            
            elif rec.liquid_selection == 'ELASTOMER':
                unit_cost = float(liquid_ammount/454)*float(liquid_default_add_price_2)*float(liquid_default_add_price_2)
            
            elif rec.liquid_selection == 'MOLD':
                unit_cost = float(liquid_ammount)*float(liquid_default_add_price_mold)
                    
            elif rec.liquid_selection == 'POLYSPRAY':
                unit_cost = 0.0
            
            else:
                unit_cost = 0.0
            
            return unit_cost
    
    # @api.onchange('estimated_unit_liquid','product_qty')
    # @api.depends('estimated_unit_liquid','product_qty')
    def calculate_estimated_liquid_cost(self):
        for rec in self:
            unit_cost = rec.calculate_cost(rec.estimated_unit_liquid)
            rec.write({
                'estimated_unit_liquid_cost': unit_cost,
                'estimated_total_liquid_cost': unit_cost * rec.product_qty
            })

    # @api.onchange('actual_unit_liquid','product_qty')
    # @api.depends('actual_unit_liquid','product_qty')
    def calculate_actual_liquid_cost(self):
        for rec in self:
            unit_cost = rec.calculate_cost(rec.actual_unit_liquid)
            rec.actual_unit_liquid_cost = unit_cost
            rec.update({
                'actual_unit_liquid_cost': unit_cost,
                'actual_total_liquid_cost': unit_cost * rec.product_qty
            })

    def action_edit_record(self):
        for rec in self:
            return {
            "type": "ir.actions.act_window",
            "res_model": "bom.liquid.table",
            "view_mode": 'form',
            "view_id": self.env.ref('edp_bom_summary.bom_liquid_table_view_form').id,
            "name": "Update Actual Liquid Volume",
            'res_id':rec.id,
            "target": "new",
        }

    def action_add_revision(self):

        for rec in self:
            if 'bom_id' in self.env.context:
                bom_id = self.env.context['bom_id']
            bom_id = self.env['mrp.bom'].browse(bom_id)
            revision_control_log = self.env['revision.control.log'].create({
                'bom_id': bom_id.id,
                'detail_no': self.detail_no,
                'bom_revision_no': bom_id.kringer_version,
                'revision_description':  self.revision_description,
                'revision_type': self.revision_type.id,
                'user_id': self.env.user.id,
                'revision_date': fields.Datetime.now(),
                'job_order_id': bom_id.sale_order_id.job_order_id.id if bom_id.sale_order_id and bom_id.sale_order_id.job_order_id else False
            })

            self.revision_description = False
            self.revision_type = False

            self.actual_total_liquid = self.actual_unit_liquid * self.product_qty