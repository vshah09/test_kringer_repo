from odoo import models, fields, api, _, tools
from odoo.exceptions import UserError


class ProductCategory(models.Model):
    _inherit = 'product.category'

    type = fields.Selection([
        ('fg', 'Finished Goods'),
        ('sg', 'Semi Finished Goods'),
        ('rm', 'Raw Material')], string='Type')
    is_default = fields.Boolean('Is Default')

    @api.onchange('is_default', 'type')
    def _onchange_is_default(self):
        if self.is_default and self.type:
            exiting_type = self.search([('type', '=', self.type), ('is_default', '=', True)])
            type_dict = {
                'fg': 'Finished Goods',
                'sg': 'Semi Finished Goods',
                'rm': 'Raw Material'
            }
            if exiting_type:
                raise UserError(_(" "
                                  " {} Category Default Already Set").format(type_dict.get(self.type)))
