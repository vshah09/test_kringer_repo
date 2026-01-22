from odoo import models, fields, api, _

class WorkOrderReport(models.Model):
    _inherit = 'work.order.report'
    _description = 'It will update the job order costing cost'

    @api.model_create_multi
    def create(self,vals_list):
        res = super(WorkOrderReport, self).create(vals_list) 
        for rec in res:
            cost_line = self.env['job.cost.lines'].search([('release_order_id','=',rec.release_order_id.id)],limit=1)
            cost_line._compute_estimated_material_cost()
            cost_line._compute_actual_material_cost()
        return res

    def write(self,vals):
        res = super(WorkOrderReport, self).write(vals) 
        for rec in self:
            cost_line = self.env['job.cost.lines'].search([('release_order_id','=',rec.release_order_id.id)],limit=1)
            cost_line._compute_estimated_material_cost()
            cost_line._compute_actual_material_cost()
        return res