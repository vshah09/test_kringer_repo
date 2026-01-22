from odoo import models, fields, api, _

# class MrpBomLineInherited(models.Model):
#     _inherit = 'mrp.bom.line'

#     bom_line_product_template_id = fields.Many2one('bom.line.product.template')
    
class BomLineProductTemplate(models.Model):
    _name = 'bom.line.product.template'
    _description = "Bom Line product template"

    name = fields.Char(string='Name')

    code = fields.Integer('Code')

    # product_ids = fields.Many2many(comodel_name='product.product',string='Products')

    mrp_bom_id = fields.Many2one('mrp.bom')
    
    # bom_line_ids = fields.One2many(comodel_name='mrp.bom.line', inverse_name='bom_line_product_template_id')

    _sql_constraints = [
        ('uniq_name', 'unique(name, code)', 'Name and Code must be a unique combination....!'),
    ]

