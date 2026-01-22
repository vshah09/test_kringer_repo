from odoo import api,fields,models,_ 
from odoo.exceptions import UserError

class ActualSupportTaskCostCalculation(models.TransientModel):
    _name= "actual.support.task.cost.wizard"
    _description ="This will show the calculation of how the support task cost is calculated"
    support_task_costing_id = fields.Many2one('support.task.costing')
    
    project_task_id = fields.Many2one('project.task','Project Task',related='support_task_costing_id.project_task_id')
    name = fields.Char('Task',related='project_task_id.name')
    planned_hours = fields.Float('Planned Hours',related='support_task_costing_id.estimated_hours')
    job_order_id = fields.Many2one('job.order', 'Job Order',related='support_task_costing_id.job_order_id')
    product_id = fields.Many2one('product.product','Product',related='support_task_costing_id.product_id')
    release_order_id = fields.Many2one('release.order','Release Order',related='support_task_costing_id.release_order_id')
    actual_support_task_cost_line_ids = fields.One2many('actual.support.task.cost.lines','project_task_id')
    
        
    @api.model
    def default_get(self,default_fields):
        res = super(ActualSupportTaskCostCalculation, self).default_get(default_fields)
        
        support_task_costing_id = self.env.context.get('support_task_costing_id')
        support_task_costing_id = self.env['support.task.costing'].search([('id','=',support_task_costing_id)],limit=1)
        res['support_task_costing_id'] = support_task_costing_id.id

        task_lines = self.env['account.analytic.line'].search([('release_order_id','=',support_task_costing_id.release_order_id.id),('task_id','=',support_task_costing_id.project_task_id.id)])

        actual_support_task_cost_lines = [(5,0,0)]

        for rec in task_lines:
            vals = {
                'account_analytic_line_id' : rec.id,
            }
            actual_support_task_cost_lines.append((0,0,vals))
        res['actual_support_task_cost_line_ids'] = actual_support_task_cost_lines

        return res

class ActualSupportTaskCostLines(models.TransientModel):
    _name="actual.support.task.cost.lines"
    _description = "actual.support.task.cost.lines"

    
    project_task_id = fields.Many2one("actual.material.cost.wizard",'Release Order')
    account_analytic_line_id = fields.Many2one('account.analytic.line')
    employee_id = fields.Many2one('hr.employee', string='Employee', readonly=True,related='account_analytic_line_id.employee_id')
    worked_hours = fields.Float('Worked Hours',related='account_analytic_line_id.unit_amount')
    currency_id = fields.Many2one('res.currency',related='account_analytic_line_id.currency_id',string="Currency id")
    hourly_cost = fields.Monetary('Hourly Cost',related='account_analytic_line_id.hourly_cost')

    total_cost = fields.Monetary("Cost",compute="_compute_total_cost")

    def _compute_total_cost(self):
        for rec in self:
            rec.total_cost = rec.worked_hours * rec.hourly_cost