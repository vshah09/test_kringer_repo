from odoo import api, fields, models, _


class EngineeringTask(models.Model):
    
    _name='engineering.task'
    _description = "Adding Engineering task in sales module"

    name=fields.Char(string="Engineering Task")
    hour=fields.Float(String="Hours")


