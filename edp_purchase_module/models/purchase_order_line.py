from odoo import api, fields, models, _, Command

class AddImportDetails(models.Model):

    _inherit = 'purchase.order.line'
    # This will be connected to each line
    # purchase_quantity_allocation_ids = fields.One2many('purchase.quantity.allocation', 'purchase_order_line_id')

    # def open_quantity_allocation(self):
    #     print(self.product_qty)
    #     view_id = self.env.ref('edp_purchase_module.purchase_order_line_form3').id
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': _('Purchase Quantity Allocation'),
    #         'res_model': 'purchase.order.line',
    #         'view_mode': 'form',
    #         'target':'new',
    #         'views': [[view_id, 'form']],
    #         'res_id': self.id,
    #         'context' : {
    #             'default_product_id':self.product_id.id,
    #             'default_product_qty':self.product_qty,
    #             'purchase_order_line_id': self.id,
    #             'unit_cost':self.price_unit
    #         }
    #     }
    #     return
    
    def action_add_import_details(self):

        view_id = self.env.ref('edp_purchase_module.view_add_import_details').id
        
        purchase_order_id = self.env.context.get('active_id')
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Add Import Details'),
            'res_model': 'import.details.wizard',
            'view_mode': 'form',
            'domain': ['|', ('bom_id', '=', False), ('bom_id.active', '=', True)],
            'target':'new',
            'views': [[view_id, 'form']],
            'context' : {
                'order_id': purchase_order_id
            }
        }
    
    def _get_product_purchase_description(self, product_lang):        
        self.ensure_one()
        if product_lang.product_description:
            name = product_lang.product_description
        else:
            name = product_lang.display_name
            if product_lang.description_purchase:
                name += '\n' + product_lang.description_purchase
        return name
    
    
