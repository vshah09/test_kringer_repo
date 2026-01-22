from odoo import models, fields, api, _

class ManufacturingCosting(models.Model):
    _inherit = 'manufacturing.costing'
    _description = 'It will update the support task cost'

    # @api.model
    # def create(self,vals):
    #     res = super(ManufacturingCosting, self).create(vals) 
    #     for rec in self:
    #         cost_line = self.env['job.cost.lines'].search([('release_order_id','=',rec.release_order_id.id)],limit=1)
    #         cost_line._compute_estimated_manufacturing_cost()
    #         cost_line._compute_actual_manufacturing_cost()
    #     return res
    
    @api.model_create_multi
    def create(self,vals_list):
        res = super(ManufacturingCosting, self).create(vals_list) 
        for rec in res:
            cost_line = self.env['job.cost.lines'].search([('release_order_id','=',rec.release_order_id.id)],limit=1)
            cost_line._compute_estimated_manufacturing_cost()
            cost_line._compute_actual_manufacturing_cost()
        return res

    @api.depends('actual_hours')
    def updating_costing_lines(self):
        for rec in self:
            cost_line = self.env['job.cost.lines'].search([('release_order_id','=',rec.release_order_id.id)],limit=1)
            cost_line._compute_estimated_manufacturing_cost()
            cost_line._compute_actual_manufacturing_cost()
