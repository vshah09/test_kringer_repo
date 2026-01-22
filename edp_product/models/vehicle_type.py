# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class VehicleType(models.Model):
    _name = "vehicle.type"
    _description = "Maintainence Vehicle Type"

    name = fields.Char("Vehicle Description",required=True)
    usable_length = fields.Float("Usable Length",required=True)
    usable_height = fields.Float("Usable Height",required=True)
    usable_width = fields.Float("Usable width",required=True)
    max_weight = fields.Float("Max Weight",required=True)


    active = fields.Boolean(default=True)
    



    


   