# -*- coding: utf-8 -*-

from odoo import models, fields


class Vehicle(models.Model):
    _name = 'vehicle.vehicle'
    _description = 'Vehicle'
    

    name = fields.Char(string="Vehicle Description", required=True, translate=True)
