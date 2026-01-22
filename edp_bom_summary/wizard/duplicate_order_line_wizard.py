from odoo import models, fields, api, _
import re

class DuplicateOrderLine(models.Model):
    _name = 'duplicate.order.line.wizard'
    _description = "Duplicate order line"

    

    sale_order_id = fields.Many2one('sale.order', 'Mrp Sale Order')
    copy_line_ids = fields.One2many('duplicate.order.line.line.wizard', 'copy_exiting_id', 'Lines')

    def select_all_component(self):
        if self.copy_line_ids:
            for line in self.copy_line_ids:
                line.select_component = True
        return {
            'name': (_('Copy Exiting Components')),
            'view_mode': 'form',
            'view_id': False,
            'res_model': self._name,
            'domain': [],
            'context': dict(self._context, active_ids=self.ids),
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': self.id,
        }
      
    @api.onchange('sale_order_id')
    def _onchange_sale_order_id(self):
        if not self.sale_order_id:
            self.copy_line_ids = [(5, 0, 0)]  # Clear lines
            return

        lines = []
        for order_line in self.sale_order_id.order_line:
            lines.append((0, 0, {
                'sale_order_line_id': order_line.id,
                'product_name': order_line.product_id.name,
                'product_qty': 1,
            }))
        self.copy_line_ids = lines
    
    
   
    
    def action_duplicate_order_lines(self):
        for copy_line_id in self.copy_line_ids:
            if copy_line_id.select_component:
                new_product_id = copy_line_id.product_id.copy()
                name = copy_line_id.product_name
                pattern = r'-S0-(\d{4})'
                match = re.search(pattern, name)
                if match:
                    name = re.sub(pattern, '', name)
                
                new_product_id.update({
                    'name':name + "-" + new_product_id.product_sequence if new_product_id.product_sequence else name
                })
            
                order_line = self.env['sale.order.line'].create({
                    'order_id':self.sale_order_id.id,
                    'product_id':new_product_id.id,
                    'product_qty':copy_line_id.product_qty
                })

                existing_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', copy_line_id.product_id.product_tmpl_id.id),
                                            ('sale_order_id', '=', self.sale_order_id.id)], limit=1)
                if existing_bom:
                    new_bom = existing_bom.copy()
                    new_bom.update({
                        'product_tmpl_id':new_product_id.product_tmpl_id.id,
                        'product_qty':copy_line_id.product_qty
                    })                

            
        
class CopyExistingOrderLineLines(models.Model):
    _name = 'duplicate.order.line.line.wizard'
    _description = "duplicate.order.line.line.wizard"

    copy_exiting_id = fields.Many2one('duplicate.order.line.wizard', 'Copy Existing')
    select_component = fields.Boolean('Select')
    sale_order_line_id = fields.Many2one('sale.order.line')
    product_id = fields.Many2one('product.product', 'Product',related='sale_order_line_id.product_id')
    product_name = fields.Char('Product Name') 
    product_qty = fields.Float('Quantity')
    product_uom_id = fields.Many2one('uom.uom', 'UoM',related='sale_order_line_id.product_uom')
    # select_components = fields.Boolean('Select', default=False)
    
