# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models,api



class AccountMove(models.Model):
    _inherit = 'account.move'

     
    old_invoice_number = fields.Char(
        string='Old Invoice Number',
    )

    po_number = fields.Char(
        string='PO Number',
    )



class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

     
    left_invoice_qty = fields.Float(string="Back Order", compute="_compute_left_invoice_qty")
    price_unit = fields.Float(
        string='Unit Price',
        compute="_compute_price_unit", store=True, readonly=False,
        digits=(16, 4),  # Setting precision to 4 decimal places
    )

    @api.depends('sale_line_ids.product_uom_qty', 'quantity')
    def _compute_left_invoice_qty(self):
        for line in self:
            total_qty = 0
            invoiced_qty = line.quantity  # Invoiced quantity is from the invoice line

            # If the invoice line is linked to a sale order line
            if line.sale_line_ids:
                # Get the total ordered quantity from the sale order line
                total_qty = sum(line.sale_line_ids.mapped('product_uom_qty'))

            # Compute the partially invoiced quantity
            if total_qty > invoiced_qty:
                line.left_invoice_qty = total_qty - invoiced_qty
            else:
                line.left_invoice_qty = 0.0
          








    

   