from odoo import api, fields, models

class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'
    stock_lot_job_move_id = fields.Many2one('stock.lot.job.move')
    job_order_id = fields.Many2one('job.order','Job Order',related='move_id.job_order_id')
    job_order_id_2 = fields.Many2one('job.order','Job Order',related='production_id.job_order_id',store=True)
    job_order_id_4 = fields.Many2one('job.order','Job Order',related='raw_material_production_id.job_order_id',store=True)
    job_order_id_3 = fields.Many2one('job.order','Job Order',related='move_id.job_order_id_2')
    production_id_2 = fields.Many2one('mrp.production','Manufacture Order',related='move_id.production_id')
    raw_material_production_id = fields.Many2one('mrp.production', 'Production Order for components',related='move_id.raw_material_production_id')
    # picking_type_code = fields.Selection('stock.picking.type', 'Operation Type',related='move_id.picking_type_code')
    detail_no = fields.Char('Detail No', related='move_id.detail_no')
    mrp_bom_line = fields.Many2one('mrp.bom.line','Bom',related='move_id.bom_line_id')
    @api.model_create_multi
    def create(self, values):
        records = super(StockMoveLine, self).create(values)
        for res in records:
            if res.lot_id:
                res.lot_id.create_or_update_job_wise_ids()
        return records 
    
    
    
    def write(self,vals):
        res = super(StockMoveLine, self).write(vals)
        for rec in self:
        
            if rec.lot_id:
                if 'stock_lot_job_move_id' not in vals:
                    if rec.lot_id:
                        rec.lot_id.create_or_update_job_wise_ids()
        
        return res            

    def unlink(self):
        lot_id = self.mapped('lot_id')
        res = super(StockMoveLine, self).unlink()
        for id in lot_id:
            id.create_or_update_job_wise_ids()
        return res