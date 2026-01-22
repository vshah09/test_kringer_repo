# -*- coding: utf-8 -*-

from odoo import models, fields


class ResCurrencyConfigurationInherited(models.Model):
    _name = 'res.currency.configuration'
    _description = 'Currency Configuration'
    _rec_name = 'currency_id'

    bom_id = fields.Many2one('mrp.bom', string='BOM')
    currency_id = fields.Many2one('res.currency', string='Currency')
    sale_rate = fields.Float(string='Sale Rate',digits=(12,4))
    labour_rate = fields.Float(string='Labour Rate',digits=(12,4))
    exchange_buy_rate = fields.Float(string='Exchange Buy Rate',digits=(12,4))

    _sql_constraints = [
        ('bom_uniq', 'unique (bom_id, currency_id)', "Currency already exists !"),
    ]
