from odoo import models, fields, api, _


class ProductTemplate(models.Model):
    _inherit = 'product.template'


    # If it is purchased component then we would add frieght cost to bill of materil otherwise we would not
    purchased_component = fields.Boolean('Purchased Component',default=True)

    prep_operation_ids = fields.One2many('product.prep.operation', 'product_tmpl_id', 'Prep Operation')

    # Added hedge field which would auto populate when user has selected the product or component
    hedge = fields.Integer('Hedge', default=10)
    
    # It would be  for only those whose formula type is liquid
    formula_type_id_code = fields.Char(related='formula_type_id.code')
    liquid_selection = fields.Selection([
        ('URETHANE', 'Polyurethane'),
        ('ELASTOMER','Elastomer'),
        ('MOLD','Mold Cast'),
        ('POLYSPRAY','Poly Spray')
    ], string='Liquid Selection',tracking=True)

    def action_add_operation(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": "product.prep.operation.wizard",
            "view_mode": 'form',
            "name": "Prep Operation",
            "context": {'default_product_tmpl_id': self.id},
            "target": "new",
        }

class ProductProduct(models.Model):
    _inherit = 'product.product'
    formula_type_id_code = fields.Char(related='formula_type_id.code')
    def action_add_operation(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": "product.prep.operation.wizard",
            "view_mode": 'form',
            "name": "Prep Operation",
            "context": {'default_product_tmpl_id': self.id},
            "target": "new",
        }
    @api.onchange('categ_id')
    def _onchange_(self):
        if self.categ_id.type in ['fg', 'sg']:
            self.route_ids = [(4, self.env.ref('stock.route_warehouse0_mto').id), (4, self.env.ref('mrp.route_warehouse0_manufacture').id),(3, self.env.ref('purchase_stock.route_warehouse0_buy').id)]
        # if self.categ_id.type in ['sg']:
        #     self.tracking = 'lot'
            
        pass