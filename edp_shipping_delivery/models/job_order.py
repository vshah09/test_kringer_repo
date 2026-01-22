from odoo import models, fields, api, _

class JobOrder(models.Model):
    _inherit = 'job.order'


    def action_view_non_billable_delivery(self):
        picking_type_id = self.env.ref('edp_shipping_delivery.non_billable_shipping').id

        action = {
            'domain': [('picking_type_id', '=', picking_type_id),('job_order_id', '=', self.id)],
            'name': 'Non Billable Delivery',
            'view_mode': 'list,form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
            'context': {
            'default_sales_id': self.sale_order_id.id,
            'default_job_order_id': self.id,
            'default_bill_to': self.sale_order_id.partner_id.id,
            'default_partner_id': self.partner_id.id,
            'default_picking_type_id': picking_type_id,
             }
        }
        return action
