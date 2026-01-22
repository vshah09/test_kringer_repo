from odoo import models, fields, api


class ProductTemplate(models.Model):
    _inherit = 'product.template'
    barcode = fields.Char( readonly=True,tracking=True)

    @api.model
    def create(self, vals):
        product_id = super(ProductTemplate, self).create(vals)
        
# create barcode from product id 
        if  not product_id.barcode :

             product_id_val = int(product_id)

             product_id.barcode = 'PR'+(9-len(str(product_id_val+1)))*'0'+str(product_id_val+1)

       
        return product_id


    

