from odoo import api, fields, models

class StockMove(models.Model):
    _inherit = 'stock.move'

    job_order_id_2 = fields.Many2one('job.order','Job Order',related='production_id.job_order_id',store=True) 