from odoo import api, fields, models , _
from odoo.exceptions import ValidationError

class SupportTaskEstimatedHours(models.Model):
    _name = 'support.task.costing'
    _description = "This would be added in project task lines to calculate the hours allocation of different task"

    project_task_id = fields.Many2one('project.task')
    name = fields.Char('Task', related='project_task_id.name',store=True)
    job_order_id = fields.Many2one('job.order','Job Order',related='project_task_id.job_order_id',store=True)
    product_id = fields.Many2one('product.product',related='project_task_id.product_tmpl_id',store=True)
    # planned_hours = fields.Float('Total Planned Hours',related='project_task_id.allocated_hours',store=True)
    release_order_id = fields.Many2one('release.order','Release Order',domain="[('job_order_id' ,'=',job_order_id),('product_id','=',product_id)]")
    sale_order_id = fields.Many2one('sale.order',related='job_order_id.sale_order_id',string="Sale Order")
    currency_id = fields.Many2one('res.currency',related='sale_order_id.currency_id',string="Currency")
    estimated_hours = fields.Float('Estimated Hours',default=0)
    actual_hours = fields.Float('Actual Hours' , compute="_compute_actual_hours",store=True)
    category = fields.Char("Type",compute="_compute_category",store=True)
    actual_task_cost = fields.Monetary('Actual Task Cost' , compute="_compute_actual_task_cost",store=True)

    estimated_laboure_hour_rate = fields.Monetary('Estimated Labour Hourly Rate' , compute="_compute_estimated_laboure_hour_rate",store=True)
    estimated_task_cost = fields.Monetary('Estimated Task Cost' , compute="_compute_estimated_task_cost",store=True)

    support_task_revenue = fields.Monetary(string='Revenue',compute='_compute_support_task_revenue',store=True )
    support_task_cost_variance = fields.Float(string='Cost Variance %',compute='_compute_support_task_cost_variance')



    def _compute_category(self):
        for rec in self:
            if rec.project_task_id.sequence <50:
                rec.category ="Engineering"
            else:
                rec.category ="Shop Floor"

    def _compute_actual_hours(self):
        for rec in self:
            rec.actual_hours = 0
            task_lines = self.env['account.analytic.line'].search([('release_order_id','=',rec.release_order_id.id),('task_id','=',rec.project_task_id.id)])

            for task in task_lines:
                rec.actual_hours += task.unit_amount
    
    @api.depends('actual_hours')
    def _compute_actual_task_cost(self):
        for rec in self:
            # hour_rate = 15
            # rec.actual_task_cost = rec.actual_hours * hour_rate 
            task_lines = self.env['account.analytic.line'].search([('release_order_id','=',rec.release_order_id.id),('task_id','=',rec.project_task_id.id)])

            rec.actual_task_cost = 0
            for task in task_lines:
                rec.actual_task_cost += task.unit_amount * task.hourly_cost

    @api.depends('estimated_hours')
    def _compute_estimated_laboure_hour_rate(self):
        for rec in self:
 
            mrp_bom_id = self.env['mrp.bom'].search([('sale_order_id','=',rec.release_order_id.sale_order_id.id), ('product_tmpl_id','=',rec.release_order_id.product_id.product_tmpl_id.id),('is_bom_locked','=',True)],limit=1)
            
            if mrp_bom_id.currency_configuration_ids:
                selected_currency = mrp_bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD')
                if selected_currency:
                    rec.estimated_laboure_hour_rate = selected_currency.labour_rate
    
    @api.depends('estimated_laboure_hour_rate')
    def _compute_estimated_task_cost(self):
        for rec in self:
            rec.estimated_task_cost = rec.estimated_hours * rec.estimated_laboure_hour_rate 


    
    
    @api.model_create_multi
    def create(self, vals_list):

        records = super(SupportTaskEstimatedHours, self).create(vals_list)
        
        for res in records:
            res._compute_category()
            res._compute_actual_hours()
            res._compute_actual_task_cost()
            res._compute_estimated_laboure_hour_rate()
            res._compute_estimated_task_cost()
            res._compute_support_task_revenue()
            res._compute_support_task_cost_variance()
    
        return records

    @api.depends('actual_task_cost', 'estimated_task_cost')
    def _compute_support_task_revenue(self):
        for rec in self:
            rec.support_task_revenue = (rec.estimated_task_cost - rec.actual_task_cost)
        
    @api.depends('actual_task_cost', 'estimated_task_cost')
    def _compute_support_task_cost_variance(self):
        for rec in self:
            if rec.actual_task_cost and rec.estimated_task_cost:
                rec.support_task_cost_variance = (rec.estimated_task_cost - rec.actual_task_cost) / rec.estimated_task_cost * 100
            else:
                rec.support_task_cost_variance = 0


    def actual_support_task_cost_breakdown(self):
        view_id = self.env.ref('edp_cost_analysis.view_actual_support_task_cost_calculation_form').id
        
        return {
            'type': 'ir.actions.act_window',
            'name': _ ('Support Task Cost breakdown'),
            'res_model': 'actual.support.task.cost.wizard',
            'view_mode': 'form',
            'target':'new',
            'views': [
                (view_id, 'form'),
            ],
            'context' : {
                'support_task_costing_id': self.id,
            }
        }    
    
    # @api.model
    # def name_get(self):
    #     result = []
    #     for record in self:
    #         name = f'{record.release_order_id}'  # Customize the display format here
    #         result.append((record.id, name))
    #     return result

class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'
    _description = "This will let user select the release order for which they spend the duration" 
    job_order_id = fields.Many2one('job.order','job Order',related='task_id.job_order_id',store=True)
    temp_product_id = fields.Many2one('product.product','Product id',related='task_id.product_tmpl_id',store=True)
    release_order_id = fields.Many2one('release.order','Release Order',domain="[('job_order_id' ,'=',job_order_id),('product_id','=',temp_product_id)]")
    # hourly_cost = fields.Monetary('Hourly Cost',related='employee_id.hourly_cost',store=True,readonly=True)
    hourly_cost = fields.Monetary('Hourly Cost', store=True, readonly=True)
    # @api.onchange('release_order_id','unit_amount')
    # def Update_support_task_cost(self):
    #     print("based on the change of release order and unit amount we will call this function which will update the support cost chart")
    #     for rec in self:
    #         print(rec.release_order_id)
    #         print(rec.unit_amount)

    @api.model
    def default_get(self, default_fields):
        res = super(AccountAnalyticLine, self).default_get(default_fields)
        # if self.task_id:
        #     if self.task_id.job_order_id:
        #         self.job_order_id = self.task_id.job_order_id
        return res
    @api.model_create_multi
    def create(self, vals_list):
        default_hourly_cost = float(self.env['ir.config_parameter'].sudo().get_param(
            'edp_bom_summary.defaul_support_task_hourly_rate', 26.50))

        # Update each record in the vals_list
        for vals in vals_list:
            vals['hourly_cost'] = default_hourly_cost
        # employee_id = vals.get('employee_id', False)
        # if employee_id:
        #     employee = self.env['hr.employee'].browse(employee_id)
        #     vals['hourly_cost'] = employee.hourly_cost
        # else:
        #     if 'user_id' in vals:
        #         employee = self.env['hr.employee'].search([('user_id','=', vals.get('user_id'))],limit=1)
        #         if employee:
        #             vals['hourly_cost'] = employee.hourly_cost
        rec = super(AccountAnalyticLine, self).create(vals_list)
        
        for records in rec:

            support_task_cost_id = self.env['support.task.costing'].search([('project_task_id','=',records.task_id.id),('release_order_id','=',records.release_order_id.id)])
            if not support_task_cost_id:
                self.env['support.task.costing'].create({
                            'project_task_id': records.task_id.id,
                            'release_order_id': records.release_order_id.id,
                            'estimated_hours' : 0,
                        })
            else:
                support_task_cost_id._compute_actual_hours()

        return rec

    def write(self, vals):
        flag = True if 'release_order_id' in vals else False
        flag2 = True if 'unit_amount' in vals else False     
        
        old_release_order_ids = [rec.release_order_id.id for rec in self]
        res = super(AccountAnalyticLine, self).write(vals)
        for rec in self:
            # calling update cost function for this line's release_order_id 
            support_task_cost_id = self.env['support.task.costing'].search([('release_order_id','=',rec.release_order_id.id),('project_task_id','=',rec.task_id.id)],limit=1)
            if not support_task_cost_id:
                self.env['support.task.costing'].create({
                            'project_task_id': rec.task_id.id,
                            'release_order_id': rec.release_order_id.id,
                            'estimated_hours' : 0,
                        })
            else:
                support_task_cost_id._compute_actual_hours()
        
        if flag or flag2:
            for release_order_id in old_release_order_ids:
                support_task_cost_id = self.env['support.task.costing'].search([('release_order_id','=',release_order_id),('project_task_id','=',rec.task_id.id)],limit=1)
                support_task_cost_id._compute_actual_hours()
        
        
        return res

    def unlink(self):
        
        support_task_cost_ids = set()
        
        for rec in self:
            support_task_cost_id = self.env['support.task.costing'].search([('release_order_id','=',rec.release_order_id.id),('project_task_id','=',rec.task_id.id)],limit=1)
            support_task_cost_ids.add(support_task_cost_id)

        res = super(AccountAnalyticLine, self).unlink()
        
        for support_task_cost_id in list(support_task_cost_ids):
            support_task_cost_id._compute_actual_hours()
        return res