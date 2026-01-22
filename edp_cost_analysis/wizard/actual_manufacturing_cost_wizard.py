from odoo import api,fields,models,_ 
from odoo.exceptions import UserError

class ActualManufacturingCostCalculation(models.TransientModel):
    _name= "actual.manufacturing.cost.wizard"
    _description ="This will show the calculation of how the manufacturing cost is calculated"
    manufacturing_costing_id = fields.Many2one('manufacturing.costing')
    
    mrp_workorder_id = fields.Many2one('mrp.workorder','Manufacturing Work Order id',related='manufacturing_costing_id.mrp_workorder_id')
    mrp_production_parent_id = fields.Many2one('mrp.production','Production Source id',related='manufacturing_costing_id.mrp_production_parent_id')
    mrp_production_child_id = fields.Many2one('mrp.production','Production id',related='manufacturing_costing_id.mrp_production_child_id')

    job_order_id = fields.Many2one('job.order','Job Order',related='manufacturing_costing_id.job_order_id')
    sale_order_id = fields.Many2one('sale.order',string="Sale Order",related='manufacturing_costing_id.sale_order_id')
    currency_id = fields.Many2one('res.currency',string="Currency",related='manufacturing_costing_id.currency_id')

    release_order_id = fields.Many2one('release.order','Release Order',related='mrp_production_parent_id.release_order_id')
    product_id = fields.Many2one('product.product',related='release_order_id.product_id')
    

    mrp_bom_id = fields.Many2one('mrp.bom',related='mrp_production_parent_id.bom_id')
    child_product_id = fields.Many2one('product.product',string="Component",related='mrp_workorder_id.product_id')
    mrp_bom_line_id = fields.Many2one('mrp.bom.line',related='manufacturing_costing_id.mrp_bom_line_id')

    reference = fields.Char('Reference',related='mrp_production_child_id.name')
    path = fields.Char('Parent MOs',related='manufacturing_costing_id.path')
    detail_no = fields.Char('Detail No',related='mrp_bom_line_id.detail_no')
    name = fields.Char('Operation', related='mrp_workorder_id.name')
    estimated_minutes = fields.Float('Estimated Minutes',related='mrp_workorder_id.duration_expected')
    estimated_hours = fields.Float('Estimated Hours',compute="_compute_estimated_hours")
    # estimated_hours = fields.Float('Estimated Hours',related='mrp_workorder_id.duration_expected')
    actual_hours = fields.Float('Actual Hours' , related='mrp_workorder_id.duration')
    
    actual_task_cost = fields.Monetary('Actual Task Cost',related='manufacturing_costing_id.actual_task_cost')
    estimated_labour_hour_rate = fields.Monetary('Estimated Labour Hourly Rate',related='manufacturing_costing_id.estimated_labour_hour_rate')
    estimated_task_cost = fields.Monetary('Estimated Task Cost' ,related='manufacturing_costing_id.estimated_task_cost')

    manufacturing_revenue = fields.Monetary(string='Revenue',related='manufacturing_costing_id.manufacturing_revenue')
    manufacturing_cost_variance = fields.Float(string='Cost Variance %',related='manufacturing_costing_id.manufacturing_cost_variance')

    
    actual_manufacturing_cost_line_ids = fields.One2many('actual.manufacturing.cost.lines','mrp_workorder_id')
    @api.depends('estimated_minutes')
    def _compute_estimated_hours(self):
        for rec in self:
            rec.estimated_hours = rec.estimated_minutes/60
        
    @api.model
    def default_get(self,default_fields):
        res = super(ActualManufacturingCostCalculation, self).default_get(default_fields)
        
        manufacturing_costing_id = self.env.context.get('manufacturing_costing_id')
        manufacturing_costing_id = self.env['manufacturing.costing'].search([('id','=',manufacturing_costing_id)],limit=1)
        res['manufacturing_costing_id'] = manufacturing_costing_id.id

        task_lines = self.env['mrp.workcenter.productivity'].search([('workorder_id','=',manufacturing_costing_id.mrp_workorder_id.id)])

        actual_manufacturing_cost_lines = [(5,0,0)]

        for rec in task_lines:
            vals = {
                'workcenter_lines_id' : rec.id,
                'currency_id' : manufacturing_costing_id.currency_id.id ,
            }
            actual_manufacturing_cost_lines.append((0,0,vals))
        res['actual_manufacturing_cost_line_ids'] = actual_manufacturing_cost_lines

        return res

class ActualManufacturingCostLines(models.TransientModel):
    _name="actual.manufacturing.cost.lines"
    _description = "actual.manufacturing.cost.lines"

    
    mrp_workorder_id = fields.Many2one('mrp.workorder','Manufacturing Work Order id')
    workcenter_lines_id = fields.Many2one('mrp.workcenter.productivity')
    employee_id = fields.Many2one('hr.employee', string='Employee', readonly=True,related='workcenter_lines_id.user_id.employee_id')
    worked_minutes = fields.Float('Worked Minutes',related='workcenter_lines_id.duration')
    worked_hours = fields.Float('Worked Hours' , compute="_compute_worked_hours")
    currency_id = fields.Many2one('res.currency',string="Currency id")
    hourly_cost = fields.Monetary('Hourly Cost',related='workcenter_lines_id.hourly_cost')

    total_cost = fields.Monetary("Cost",compute="_compute_total_cost")

    def _compute_worked_hours(self):
        for rec in self:
            rec.worked_hours = rec.worked_minutes/60 
    def _compute_total_cost(self):
        for rec in self:
            rec.total_cost = rec.worked_hours * rec.hourly_cost