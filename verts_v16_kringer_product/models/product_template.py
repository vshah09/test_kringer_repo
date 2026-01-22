from odoo import models, fields, api, _, tools
from odoo.exceptions import UserError


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    categ_id_type = fields.Selection([
        ('fg', 'Finished Goods'),
        ('sg', 'Semi Finished Goods'),
        ('rm', 'Raw Material')], string=' Category Type',trackings=True)

    @api.model
    def default_get(self, default_fields):
        res = super(ProductTemplate, self).default_get(default_fields)
        category = self.env['product.category'].search(
            [('is_default', '=', True), ('type', '=', res.get('categ_id_type'))],
            limit=1)
        if res.get('categ_id_type') in ['fg', 'sg']:
            res.update({
                'route_ids': [(4, self.env.ref('stock.route_warehouse0_mto').id), (4, self.env.ref('mrp.route_warehouse0_manufacture').id)],
            })
        if category:
            res.update({
                'categ_id': category.id
            })
        else:
            res.update({
                'categ_id': self.env.ref('product.product_category_all').id
            })
        return res

    categ_id = fields.Many2one(
        'product.category', 'Product Category',
        change_default=True, group_expand='_read_group_categ_id',
        required=True,tracking=True)
    @tools.ormcache()
    def _get_default_uom_id(self):
        # Deletion forbidden (at least through unlink)
        return self.env.ref('uom.product_uom_unit')
    uom_id = fields.Many2one(
        'uom.uom', 'Unit of Measure',
        default=_get_default_uom_id, required=True,
        help="Default unit of measure used for all stock operations.",tracking=True)
    
    
    
 

    @api.model_create_multi
    def create(self, vals_list):

        res = super(ProductTemplate, self).create(vals_list)
        type_dict = {
            'fg': 'Finished Goods',
            'sg': 'Semi Finished Goods',
            'rm': 'Raw Material'
        }
       
        return res

    def write(self, vals):
        """
        Inherited for adding the main image in common images.
        """
        res = super(ProductTemplate, self).write(vals)
        type_dict = {
            'fg': 'Finished Goods',
            'sg': 'Semi Finished Goods',
            'rm': 'Raw Material'
        }
        # if self.categ_id_type:
        #     if not self.categ_id.type == self.categ_id_type:
        #         raise UserError(_("Please select "
        #                           " {} Category.").format(type_dict.get(self.categ_id_type)))
        return res
