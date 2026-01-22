from odoo import models, fields


class IrSequence(models.Model):
    _inherit = 'ir.sequence'

    def _create_product_barcode_sequence(self):
        sequence = self.env['ir.sequence'].create({
            'name': 'Product Barcode Sequence',
            'code': 'product.barcode',
            'padding': 9,  # Padding length for the sequence
            'prefix': 'PR',  # Prefix for the sequence
            'number_next_actual': 1,  # Initial value for the sequence
        })
        return sequence