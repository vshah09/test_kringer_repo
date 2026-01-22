from odoo import api, fields, models


class StockLotContent(models.Model):
    _inherit = 'stock.lot'

    production_ids = fields.One2many('mrp.production', 'lot_producing_id')

class StockDetailLine(models.Model):

    _inherit = 'mrp.production'
    workorder_operation_name = fields.Char('mrp.workorder', related='workorder_ids.name')
    detail_no = fields.Char('mrp.workorder',related = 'workorder_ids.detail_no')
    mrp_bom_line_id = fields.One2many('mrp.bom.line',related = 'workorder_ids.mrp_bom_line_id')
    bom_length = fields.Float(related='mrp_bom_line_id.bom_length')
    bom_width = fields.Float(related='mrp_bom_line_id.bom_width')
   