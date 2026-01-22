# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import _, api, fields, models


class StockScrap(models.Model):
    _inherit = 'stock.scrap'

    job_order_id = fields.Many2one(
        'job.order', 'Job Order',
        related='production_id.job_order_id',store=True)
  