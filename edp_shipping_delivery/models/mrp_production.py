from odoo import api, fields, models

class MrpProduction(models.Model):
    _inherit = 'mrp.production'
    stock_lot_job_move_id = fields.Many2one('stock.lot.job.move')