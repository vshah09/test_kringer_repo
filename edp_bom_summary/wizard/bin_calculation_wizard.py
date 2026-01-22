from odoo import models, fields, api
import math 

class BinCalculationWizard(models.TransientModel):
    _name = 'bin.calculation.wizard'
    _description = 'Bin Calculation Wizard'

    mrp_bom_line_id = fields.Many2one('mrp.bom.line')
    product_id = fields.Many2one('product.product', string='Product',related='mrp_bom_line_id.product_id')
    product_qty = fields.Float('Product Qty',related='mrp_bom_line_id.product_qty')

    bin_id = fields.Many2one('bin.master',string='Bin')
    length = fields.Float(string='Length')
    width = fields.Float(string='Width')
    height = fields.Float(string='Height')

    bin_length = fields.Float(related='bin_id.length') 
    bin_width = fields.Float(related='bin_id.width') 
    bin_height = fields.Float(related='bin_id.height') 

    bins_required = fields.Integer(string='Required Qty', compute='_compute_bins_required')
    bins_capacity = fields.Integer(string='Capacity', compute='_compute_bins_required')


    @api.onchange('length', 'width', 'height', 'bin_id')
    @api.depends('length', 'width', 'height', 'bin_id')
    def _compute_bins_required(self):
        for wizard in self:
            if wizard.bin_id:
                if wizard.length == 0 or wizard.width == 0 or wizard.height == 0:
                    wizard.bins_required = 0    
                else:
                    L = wizard.bin_length // wizard.length
                    W = wizard.bin_width // wizard.width
                    T = wizard.bin_height // wizard.height 
                       
                    max_qty = L * W * T

                    L = wizard.bin_length // wizard.width
                    W = wizard.bin_width // wizard.length
                    
                    max_qty = max(max_qty,L*W*T)
                    if max_qty!=0: 
                        wizard.bins_required = math.ceil(wizard.product_qty/max_qty)   
                        wizard.bins_capacity = max_qty
                    else:
                        wizard.bins_required = 0
                        wizard.bins_capacity = 0
            else:
                wizard.bins_capacity = 0
                wizard.bins_required = 0
