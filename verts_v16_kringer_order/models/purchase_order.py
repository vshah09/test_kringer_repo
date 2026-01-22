# -*- coding: utf-8 -*-

from odoo import models, fields


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    job_order_id = fields.Many2one('job.order', 'Job Order')
