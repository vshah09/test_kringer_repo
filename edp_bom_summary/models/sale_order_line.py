from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    product_sequence = fields.Char("Product Sequence",related='product_template_id.product_sequence')

    def duplicate_sale_order_line(self):
        default_sale_order_id = self.env.context.get('default_sale_order_id')
        order_id = self.env['sale.order'].browse(default_sale_order_id)
        if order_id.state not in ['draft','sent']:
            notification = {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Warning'),
                    'type': 'warning',
                    'message': 'You cannot duplicate lines when it is a sales order',
                    'sticky': False,
                }
            }
            return notification
        return {
            "type": "ir.actions.act_window",
            "res_model": "duplicate.order.line.wizard",
            "view_mode": 'form',
            "view_id": self.env.ref('edp_bom_summary.duplicate_order_line_wizard_form_view').id,
            "name": "Duplicate Order Line",
            "context": {'default_sale_order_id': default_sale_order_id},
            "target": "new",
        }



    def _default_job_hours(self):
        # It will fetch the bom associated with the sale order line and based on the prep labours total hours it will update the fields
        for rec in self:
            mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', rec.product_id.product_tmpl_id.id),
                                                    ('sale_order_id', '=', rec.order_id.id)],order='kringer_version desc', limit=1)
            if mrp_bom:   
                prep_labour_line = mrp_bom.summary_detail_table_ids.filtered(lambda sdid: sdid.summary_detail_type == 'prep_labour')
                assembly_labour_line = mrp_bom.summary_detail_table_ids.filtered(lambda sdid: sdid.summary_detail_type == 'assembly_labour')
                rec.write({
                    'total_job_hours': prep_labour_line.total_hours + assembly_labour_line.total_hours,
                    'job_hours_per_unit': prep_labour_line.hours_per_piece + assembly_labour_line.hours_per_piece,
                })
            else:
                rec.write({
                    'job_hours_per_unit':0,
                    'total_job_hours':0,
                })


    def open_confirm_wizard(self):
        return {
            'name': _('Confirm Action'),
            'type': 'ir.actions.act_window',
            'res_model': 'confirm.wizard',
            'view_mode': 'form',
            'view_type': 'form',
            'target': 'new',
            'context': {
                'default_model_id': self.id,
                'default_action_name': 'update_product_qty_to_zero',
            },
        }

    def update_product_qty_to_zero(self):
        for rec in self:
                    rec.write({
                        'product_uom_qty': 0.0,
                    })

       

  
    def update_product_uom_qty(self):
        for rec in self:
            mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', rec.product_id.product_tmpl_id.id),
                                                    ('sale_order_id', '=', rec.order_id.id)],order='kringer_version desc', limit=1)
            # We will update the sale order line qty based on the bom qty
            if mrp_bom:
                if rec.product_uom_qty != mrp_bom.product_qty:
                    rec.write({
                        'product_uom_qty': mrp_bom.product_qty,
                    })


    def update_price_unit(self):
        for rec in self:
            sale_order_id = rec.order_id.id if not rec.order_id._origin else rec.order_id._origin.id
            mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', rec.product_id.product_tmpl_id.id),
                                                    ('sale_order_id', '=', sale_order_id)],order='kringer_version desc', limit=1)
             # We will update the sale order price  based on the bom price
            price_unit = 0
            if mrp_bom:   
                quoted_price = mrp_bom.summary_detail_table_ids.filtered(lambda sdid: sdid.summary_detail_type == 'quoted_price')
                if quoted_price:
                    currency = rec.order_id.currency_id.name
                    if currency=='USD':
                        price_unit = quoted_price.us_cost
                    elif currency=='MXN':
                        price_unit = quoted_price.mxn_cost
                    elif currency=='CAD':
                        price_unit = quoted_price.cad_cost
                    else:
                        price_unit = quoted_price.cad_cost
                if rec.price_unit != price_unit:
                    rec.write({
                        'price_unit': price_unit,
                    })


            
    def update_total_job_hours(self):
        self._default_job_hours()

    job_hours_per_unit = fields.Float('Job Hours Per Unit',default=0)
    total_job_hours = fields.Float('Total Job Hours',default=0)

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_update_job_hours(self):
        # Action to update job hours of all sale order lines at once 
        for rec in self:
            for sale_order_line in rec.order_line:
                sale_order_line.update_total_job_hours()

    @api.onchange('currency_id')
    def onchange_currency_id(self):
        for rec in self:
            for order_line in rec.order_line:
                order_line.update_price_unit()
    
    def write(self,vals):
        res = super(SaleOrder, self).write(vals)
        for rec in self:
            for order_line in rec.order_line:
                order_line.update_price_unit()