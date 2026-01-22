from odoo import api, fields, models, _


class ShippingInformation(models.Model):
    
    _name='shipping.information'
    _description = "Adding shipping information in purchase module"

    name=fields.Char(string="Shipping Method")

    

