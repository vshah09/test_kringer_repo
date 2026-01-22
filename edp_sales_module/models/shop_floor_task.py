from odoo import api, fields, models, _


class ShopFloorTask(models.Model):
    
    _name='shop.floor.task'
    _description = "Adding Shop Floor task in sales module"

    name=fields.Char(string="Shop Floor Task")
    hour=fields.Float(String="Hours")


