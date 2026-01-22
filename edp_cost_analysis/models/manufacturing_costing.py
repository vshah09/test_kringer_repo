from odoo import api, fields, models , _
from odoo.exceptions import ValidationError

class ManufactuingCosting(models.Model):
    _name = 'manufacturing.costing'
    _description = "This would be used to calculate the costing of different prep operation of manufacturing"

    mrp_production_parent_id = fields.Many2one('mrp.production','Production Source id')
    mrp_production_child_id = fields.Many2one('mrp.production','Production id')
    mrp_workorder_id = fields.Many2one('mrp.workorder','Manufacturing Work Order id')

    job_order_id = fields.Many2one('job.order','Job Order',related='mrp_production_child_id.job_order_id',store=True)
    sale_order_id = fields.Many2one('sale.order',related='job_order_id.sale_order_id',string="Sale Order")
    currency_id = fields.Many2one('res.currency',related='sale_order_id.currency_id',string="Currency")

    release_order_id = fields.Many2one('release.order','Release Order',related='mrp_production_child_id.release_order_id',store=True)
    product_id = fields.Many2one('product.product',related='release_order_id.product_id',store=True)
    

    mrp_bom_id = fields.Many2one('mrp.bom',related='mrp_production_child_id.bom_id',store=True)
    child_product_id = fields.Many2one('product.product',string="Component",related='mrp_workorder_id.product_id',store=True)
    mrp_bom_line_id = fields.Many2one('mrp.bom.line',domain="[('product_id','=',child_product_id),('bom_id','=',mrp_bom_id)]")

    reference = fields.Char('Reference',related='mrp_production_child_id.name',store=True)
    path = fields.Char('Parent Hierarcy')
    detail_no = fields.Char('Detail No',related='mrp_bom_line_id.detail_no',store=True)
    name = fields.Char('Operation', related='mrp_workorder_id.name',store=True)
    estimated_minutes = fields.Float('Estimated Minutes',related='mrp_workorder_id.duration_expected')
    estimated_hours = fields.Float('Estimated Hours',compute="_compute_estimated_hours",store=True)
    actual_minutes = fields.Float('Actual Minutes' , related='mrp_workorder_id.duration')
    # actual_hours = fields.Float('Actual Hours' , related='mrp_workorder_id.duration',store=True)
    actual_hours = fields.Float('Actual Hours' , compute="_compute_actual_hours",store=True)
    actual_task_cost = fields.Monetary('Actual Manufacturing Cost' , compute="_compute_actual_task_cost",store=True)
    estimated_labour_hour_rate = fields.Monetary('Estimated Labour Hourly Rate' , compute="_compute_estimated_laboure_hour_rate",store=True)
    estimated_task_cost = fields.Monetary('Estimated Manufacturing Cost' , compute="_compute_estimated_task_cost",store=True)

    manufacturing_revenue = fields.Monetary(string='Revenue',compute='_compute_manufacturing_revenue',store=True )
    manufacturing_cost_variance = fields.Float(string='Cost Variance %',compute='_compute_manufacturing_cost_variance')
    @api.depends('estimated_minutes')
    def _compute_estimated_hours(self):
        for rec in self:
            rec.estimated_hours = rec.estimated_minutes/60
            
    @api.depends('actual_minutes')
    def _compute_actual_hours(self):
        for rec in self:
            rec.actual_hours = rec.actual_minutes/60
    @api.depends('actual_hours')
    def _compute_actual_task_cost(self):
        for rec in self:
            # task_lines = self.env['account.analytic.line'].search([('release_order_id','=',rec.release_order_id.id),('task_id','=',rec.project_task_id.id)])
            
            rec.actual_task_cost = 0
            for time_id in rec.mrp_workorder_id.time_ids:
                rec.actual_task_cost += time_id.duration * time_id.hourly_cost / 60

    @api.depends('estimated_hours')
    def _compute_estimated_laboure_hour_rate(self):
        for rec in self:
            if rec.mrp_bom_id.currency_configuration_ids:
                selected_currency = rec.mrp_bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD')
                if selected_currency:
                    rec.estimated_labour_hour_rate = selected_currency.labour_rate
    
    @api.depends('estimated_labour_hour_rate')
    def _compute_estimated_task_cost(self):
        for rec in self:
            rec.estimated_task_cost = rec.estimated_hours * rec.estimated_labour_hour_rate 


    @api.depends('actual_task_cost', 'estimated_task_cost')
    def _compute_manufacturing_revenue(self):
        for rec in self:
            rec.manufacturing_revenue = (rec.estimated_task_cost - rec.actual_task_cost)
            
    @api.depends('actual_task_cost', 'estimated_task_cost')
    def _compute_manufacturing_cost_variance(self):
        for rec in self:
            if rec.actual_task_cost and rec.estimated_task_cost:
                rec.manufacturing_cost_variance = (rec.estimated_task_cost - rec.actual_task_cost) / rec.estimated_task_cost * 100
            else:
                rec.manufacturing_cost_variance = 0    
    
    @api.model_create_multi
    def create(self, vals_list):

        records = super(ManufactuingCosting, self).create(vals_list)
        for res in records:
            res._compute_actual_task_cost()
            res._compute_estimated_laboure_hour_rate()
            res._compute_estimated_task_cost()
            res._compute_manufacturing_revenue()
            res._compute_manufacturing_cost_variance()

        return records
    
    @api.depends('actual_hours')
    def temp_func(self):
        print("updating the manufacturing cost within the actual model")

    def actual_manufacturing_cost_breakdown(self):
        view_id = self.env.ref('edp_cost_analysis.view_actual_manufacturing_cost_calculation_form').id
        
        return {
            'type': 'ir.actions.act_window',
            'name': _ ('Manufacturing Cost breakdown'),
            'res_model': 'actual.manufacturing.cost.wizard',
            'view_mode': 'form',
            'target':'new',
            'views': [
                (view_id, 'form'),
            ],
            'context' : {
                'manufacturing_costing_id': self.id,
            }
        }    
    
    # @api.model
    # def name_get(self):
    #     result = []
    #     for record in self:
    #         name = f'{record.release_order_id}'  # Customize the display format here
    #         result.append((record.id, name))
    #     return result

class MrpWorkCenterProductivity(models.Model):
    _inherit = 'mrp.workcenter.productivity'
    _description = "This will save the cost of hourly wage of employee working on a task" 



    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)

    hourly_cost = fields.Monetary('Hourly Cost', currency_field='currency_id', store=True, readonly=True)
    
    @api.model_create_multi
    def create(self, vals_list):
        # Get the default hourly cost
        default_hourly_cost = float(self.env['ir.config_parameter'].sudo().get_param(
            'edp_bom_summary.defaul_manufacruting_hourly_rate', 26.50))

        # Update each record in the vals_list
        for vals in vals_list:
            vals['hourly_cost'] = default_hourly_cost

        # Call create_multi using super
        recs = super(MrpWorkCenterProductivity, self).create(vals_list)

        return recs
    # def write(self, vals):
    #     flag = True if 'release_order_id' in vals else False
    #     old_release_order_id = self.release_order_id.id
        
    #     res = super(MrpWorkCenterProductivity, self).write(vals)
    #     for rec in self:
    #         # calling update cost function for this line's release_order_id 
    #         manufacturing_cost_id = self.env['support.task.costing'].search([('release_order_id','=',rec.release_order_id.id)],limit=1)
    #         manufacturing_cost_id._compute_actual_hours()
    #     if flag:
    #         manufacturing_cost_id = self.env['support.task.costing'].search([('release_order_id','=',old_release_order_id)],limit=1)
    #         manufacturing_cost_id._compute_actual_hours()
        
        
    #     return res
