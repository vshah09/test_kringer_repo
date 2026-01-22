from odoo import models, fields, api, _

class SupportTaskCosting(models.Model):
    _inherit = 'support.task.costing'
    _description = 'It will update the support task cost'

    @api.model_create_multi
    def create(self,vals_list):
        res = super(SupportTaskCosting, self).create(vals_list) 
        for rec in res:
            cost_line = self.env['job.cost.lines'].search([('release_order_id','=',rec.release_order_id.id)],limit=1)
            cost_line._compute_estimated_support_task_cost()
            cost_line._compute_actual_support_task_cost()
        return res

    def write(self,vals):
        res = super(SupportTaskCosting, self).write(vals) 
        for rec in self:
            cost_line = self.env['job.cost.lines'].search([('release_order_id','=',rec.release_order_id.id)],limit=1)
            cost_line._compute_estimated_support_task_cost()
            cost_line._compute_actual_support_task_cost()
        return res