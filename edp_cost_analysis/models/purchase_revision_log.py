from odoo import models, fields, api


class PurchaseRevisionLog(models.Model):
    _name = 'purchase.revision.log'
    _description = "product revision"


    revision_description = fields.Text("Description")
    purchase_order_id = fields.Many2one('purchase.order', "Purchase Order")
    purchase_order_line_id = fields.Many2one('purchase.order.line','Purchase Order Line')
    product_id = fields.Many2one('product.product',related='purchase_order_line_id.product_id')
    user_id = fields.Many2one('res.users', 'Revised By')
    date = fields.Date("Date")
    
