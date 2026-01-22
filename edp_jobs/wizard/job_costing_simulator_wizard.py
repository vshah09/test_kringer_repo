from odoo import api,fields,models,_ 
from odoo.exceptions import UserError

class JobCostingSimulator(models.Model):
    _name = 'job.costing.simulator.wizard'
    _description = 'This will be added in job costing for simulation'
    _transient = True

    name = fields.Char()
    job_costing_id = fields.Many2one('job.costing', 'Job Costing',store=True)

    job_order_id = fields.Many2one('job.order','Job Order',related='job_costing_id.job_order_id')
    sale_order_id = fields.Many2one('sale.order',related='job_order_id.sale_order_id',string="Sale Order")
    product_ids = fields.Many2many('product.product',related='job_costing_id.product_ids')
    release_order_ids = fields.One2many('release.order',related='job_order_id.release_order_ids')
    # job_costing_line_ids = fields.Many2many('job.cost.lines',domain="[('job_costing_id','=',job_costing_id)]") 
    job_costing_line_ids = fields.One2many('job.cost.lines',string="Release Orders",related='job_costing_id.job_costing_line_ids')

    product_id = fields.Many2one(string="Select Product", comodel_name='product.product',domain="[('id', 'in', product_ids)]",no_create=True,store=False)
    filter_by_product = fields.Boolean(string="Filter By Product",default=False)
    is_group_readonly = fields.Boolean(string='Is Group Readonly')
    add_actual_release_orders_checkbox = fields.Boolean(string='Include Actual Release Orders', default=False)

    total_revenue = fields.Monetary(string='Revenue' , compute='_compute_total_revenue')
    cost_variance = fields.Float(string='Cost Variance', compute='_compute_cost_variance')
    @api.onchange('filter_by_product')
    def _onchange_show_all(self):
        for rec in self:
            if rec.filter_by_product == False:
                self.product_id = False
                return
            if rec.filter_by_product == True:
                rec.filtered_releaselines_ids = False

    def create_default_lines(self):
        releaselines = []
        for rec in self:
            for order in rec.job_costing_id.job_costing_line_ids:
                vals = {
                    'name' : order.release_order_id.display_name,
                    'quantity' : order.product_quantity,
                    'product_id' : order.product_id.id,
                    'release_order_ids' :[(6, 0, [order.id])],
                    'estimated_cost_deduction_checkbox' : False,
                    'actual_cost_deduction_checkbox' : False,
                    'cost_calculation_method': 'weighted_average',
                    'is_actual_release_order_checkbox' : True,
                    'is_visible_checkbox' : False
                }
                context = {'job_costing_simulator_id': self.id,'active_id':self.id}
                self.env['job.costing.simulator.releaselines.wizard'].with_context(context).create(vals)
        
    releaselines_ids = fields.One2many(
        'job.costing.simulator.releaselines.wizard',
        'job_costing_simulator_id',
        string='Release Lines',
    )

    filtered_releaselines_ids = fields.One2many(
        'job.costing.simulator.releaselines.wizard',
        'job_costing_simulator_id',
        string='Filtered Release Lines',
        compute='_compute_filtered_releaselines_ids'
    )
    
    @api.depends('product_id', 'releaselines_ids','add_actual_release_orders_checkbox')
    def _compute_filtered_releaselines_ids(self):
        for rec in self:
            if rec.add_actual_release_orders_checkbox == True:
                for release in rec.releaselines_ids:
                    release.is_visible_checkbox = True
            else:
                for release in rec.releaselines_ids.filtered(lambda line: line.is_actual_release_order_checkbox == True):
                    release.is_visible_checkbox = False

        for rec in self:
            ids = rec.releaselines_ids.filtered(lambda line: line.is_visible_checkbox == True)
            if rec.product_id:
                rec.filtered_releaselines_ids = ids.filtered(
                    lambda line: line.product_id.id == rec.product_id.id
                )
            if not rec.product_id.id:
                rec.filtered_releaselines_ids = ids.filtered(
                    lambda line: line.product_id.id in  rec.product_ids.ids
                )
            
    @api.onchange('filtered_releaselines_ids')
    def _compute_total_revenue(self):
        for rec in self:
            rec.total_revenue = sum(rec.filtered_releaselines_ids.mapped('job_cost_revenue'))

    @api.onchange('total_revenue')
    def _compute_cost_variance(self):
        for rec in self:        
            denominator = sum(rec.filtered_releaselines_ids.mapped('job_cost_estimated'))
            denominator = 1 if denominator==0 else denominator
            rec.cost_variance = rec.total_revenue / denominator
    # configuration variables
    material_cost_checkbox = fields.Boolean(string='Material Cost', onchange='_on_checkbox_change')
    support_task_cost_checkbox = fields.Boolean(string='Support Task Cost', onchange='_on_checkbox_change')
    manufacturing_cost_checkbox = fields.Boolean(string='Manufacturing Cost', onchange='_on_checkbox_change')
    select_all_checkbox = fields.Boolean(string='Select All', compute='_compute_select_all', inverse='_inverse_select_all')

    estimated_material_cost_reduction = fields.Float(string='Material Cost')
    estimated_support_task_cost_reduction = fields.Float(string='Support Task Cost ')
    estimated_manufacturing_cost_reduction = fields.Float(string='Manufacturing Cost ')
    estimated_job_cost_reduction = fields.Float(string='Job Cost')

    actual_material_cost_reduction = fields.Float(string='Material Cost')
    actual_support_task_cost_reduction = fields.Float(string='Support Task Cost ')
    actual_manufacturing_cost_reduction = fields.Float(string='Manufacturing Cost ')
    actual_job_cost_reduction = fields.Float(string='Job Cost')

    overhead_cost = fields.Float(string='Overhead Cost')
    currency_id = fields.Many2one('res.currency',related='job_costing_id.currency_id',string="Currency")
    fixed_cost = fields.Monetary(string='Fixed Cost')

    COST_CALCULATION_METHODS = [
        ('weighted_average', 'Weighted Average Cost'),
        ('weighted_unit', 'Weighted Unit Cost'),
    ]

    cost_calculation_method = fields.Selection(selection=COST_CALCULATION_METHODS, string='Cost Calculation Method', required=True,default="weighted_average")


    @api.depends('material_cost_checkbox', 'support_task_cost_checkbox', 'manufacturing_cost_checkbox')
    def _compute_select_all(self):
        for record in self:
            if record.material_cost_checkbox and record.support_task_cost_checkbox and record.manufacturing_cost_checkbox:
                record.select_all_checkbox = True
            else:
                record.select_all_checkbox = False

    def _inverse_select_all(self):
        for record in self:
            if record.select_all_checkbox:
                record.material_cost_checkbox = True
                record.support_task_cost_checkbox = True
                record.manufacturing_cost_checkbox = True

    def _on_checkbox_change(self):
        for record in self:
            if record.material_cost_checkbox and record.support_task_cost_checkbox and record.manufacturing_cost_checkbox:
                record.select_all_checkbox = True
            else:
                record.select_all_checkbox = False

    @api.onchange('select_all_checkbox')
    def _on_select_all_change(self):
        if self.select_all_checkbox:
            self.material_cost_checkbox = True
            self.support_task_cost_checkbox = True
            self.manufacturing_cost_checkbox = True

    @api.model
    def default_get(self, default_fields):
        res = super(JobCostingSimulator, self).default_get(default_fields)


        res['name'] ="Job Cost Forecasting"
        res['material_cost_checkbox'] = True
        res['support_task_cost_checkbox'] = True
        res['manufacturing_cost_checkbox'] = True
        res['select_all_checkbox'] = True

        res['estimated_material_cost_reduction'] = 0.1
        res['estimated_support_task_cost_reduction'] = 0.1
        res['estimated_manufacturing_cost_reduction'] = 0.1
        res['estimated_job_cost_reduction'] = 0.1

        res['actual_material_cost_reduction'] = 0.1
        res['actual_support_task_cost_reduction'] = 0.1
        res['actual_manufacturing_cost_reduction'] = 0.1
        res['actual_job_cost_reduction'] = 0.1

        res['overhead_cost'] = 0.1
        job_costing_id = self.env.context.get('default_job_costing_id')
        job_costing_id = self.env['job.costing'].browse(job_costing_id)
        
        if len(job_costing_id.product_ids)==1:
            res['is_group_readonly'] = True
            res['filter_by_product'] = True
            res['product_id']=job_costing_id.product_ids[0]
        else:
            res['is_group_readonly'] = False
            res['filter_by_product'] = False

        return res
        
    def add_new_release_line(self):
        view_id = self.env.ref('edp_jobs.view_job_costing_simulator_releaselines_wizard').id
        return {
            'name': 'Virtual Release Order Simulator ',
            'view_mode': 'form',
            'res_model': 'job.costing.simulator.releaselines.wizard',
            'view_id': view_id,
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'active_id': self.id,
                'estimated_material_cost_reduction': self.estimated_material_cost_reduction
            },
        }
    # @api.model
    # def create(self, vals):
    #     record = super(JobCostingSimulator, self).create(vals)
    #     for rec in record:
    #         rec.create_default_lines()
    #     return record
    
    @api.model_create_multi
    def create(self, vals_list):
        record = super(JobCostingSimulator, self).create(vals_list)
        for rec in record:
            rec.create_default_lines()
        return record


class JobCostingSimulatorReleaseLinesWizard(models.Model):
    _name = 'job.costing.simulator.releaselines.wizard'
    _description = 'Job Costing Simulator Release Lines Wizard'
    _transient = True

    name = fields.Char(required=True)
    job_costing_simulator_id = fields.Many2one('job.costing.simulator.wizard')
    quantity = fields.Float(string='Quantity',default=1)
    currency_id = fields.Many2one('res.currency',related='job_costing_simulator_id.currency_id',string="Currency")
    product_ids = fields.Many2many('product.product',related='job_costing_simulator_id.product_ids')
    product_id = fields.Many2one('product.product',domain="[('id','in',product_ids)]")
    
    material_cost_actual = fields.Float(string='Material Cost (Actual)')
    support_task_cost_actual = fields.Float(string='Support Task Cost (Actual)')    
    manufacturing_cost_actual = fields.Float(string='Manufacturing Cost (Actual)')
    total_cost_actual = fields.Float(string='Total Cost (Actual)')
    
    manufacturing_cost_estimated = fields.Float(string='Manufacturing Cost (Estimated)')
    material_cost_estimated = fields.Float(string='Material Cost (Estimated)')
    support_task_cost_estimated = fields.Float(string='Support Task Cost (Estimated)')
    total_cost_estimated = fields.Float(string='Total Cost (Estimated)')
    
    estimated_material_cost_reduction = fields.Float(string='Material Cost Reduction (%)')
    estimated_manufacturing_cost_reduction = fields.Float(string='Manufacturing Cost Reduction (%)')
    estimated_support_task_cost_reduction = fields.Float(string='Support Task Cost Reduction (%)')
    estimated_job_cost_reduction = fields.Float(string='Job Cost') 

    actual_material_cost_reduction = fields.Float(string='Material Cost Reduction (%)')
    actual_manufacturing_cost_reduction = fields.Float(string='Manufacturing Cost Reduction (%)')
    actual_support_task_cost_reduction = fields.Float(string='Support Task Cost Reduction (%)')
    actual_job_cost_reduction = fields.Float(string='Job Cost') 

    manufacturing_cost_revenue = fields.Float(string='Revenue')
    material_cost_revenue = fields.Float(string='Revenue')
    support_task_cost_revenue = fields.Float(string='Revenue')
    total_cost_revenue = fields.Float(string='Revenue')

    reduced_manufacturing_cost_revenue = fields.Float(string='Revenue')
    reduced_material_cost_revenue = fields.Float(string='Revenue')
    reduced_support_task_cost_revenue = fields.Float(string='Revenue')
    reduced_total_cost_revenue = fields.Float(string='Revenue')

    job_cost_estimated = fields.Float(string='Job Cost (Estimated)')
    job_cost_actual = fields.Float(string='Job Cost (Actual)')
    job_cost_revenue = fields.Float(string='Job Revenue')

    state = fields.Selection([
        ('virtual', 'Virtual'),
        ('actual', 'Actual'),
    ], string='State', compute='_compute_state')
    
    @api.depends('is_actual_release_order_checkbox')
    def _compute_state(self):
        for record in self:
            if record.is_actual_release_order_checkbox:
                record.state = 'actual'
            else:
                record.state = 'virtual'
    
    def calculate_job_cost(self):
        for rec in self:
            rec.job_cost_estimated = rec.reduced_total_cost_estimated
            rec.job_cost_actual = rec.reduced_total_cost_actual
            
            if rec.overhead_cost_checkbox==True:
                rec.job_cost_actual  *= (1+rec.overhead_cost)
            if rec.fixed_cost_checkbox==True:
                rec.job_cost_actual  += rec.fixed_cost
            
            rec.job_cost_revenue =  rec.job_cost_estimated - rec.job_cost_actual 


    estimated_cost_deduction_checkbox = fields.Boolean(string='Estimated Cost ',default=True)
    actual_cost_deduction_checkbox = fields.Boolean(string='Actual Cost',default=True)
    overhead_cost_checkbox = fields.Boolean(string='Overhead Cost',default=False)
    fixed_cost_checkbox = fields.Boolean(string='Fixed Cost',default=False) 

    is_actual_release_order_checkbox = fields.Boolean(string='Actual Release Order',default=False)
    is_visible_checkbox = fields.Boolean(string='Visible',default=True) 


    COST_CALCULATION_METHODS = [
        ('weighted_average', 'Weighted Average Cost'),
        ('weighted_unit', 'Weighted Unit Cost'),
    ]

    cost_calculation_method = fields.Selection(selection=COST_CALCULATION_METHODS, string='Cost Calculation Method', required=True,default="weighted_average")
    overhead_cost = fields.Float(string='Overhead Cost')
    fixed_cost = fields.Monetary(string='Fixed Cost')

    job_costing_id = fields.Many2one('job.costing', 'Job Costing',related='job_costing_simulator_id.job_costing_id')
    release_order_parent_ids =  fields.One2many('job.cost.lines',string="Release Orders",related='job_costing_id.job_costing_line_ids')
    release_order_ids = fields.Many2many('job.cost.lines',string="Relase Orders",domain="[('id','in',release_order_parent_ids),('product_id','=',product_id)]",default=False)

    # @api.onchange('job_costing_simulator_id')
    # def _onchange_job_costing_simulator_id(self):
    #     for record in self:
    #         release_orders = record.job_costing_simulator_id.job_costing_line_ids.mapped('id')
    #         record.release_order_ids = release_orders
    
    reduced_material_cost_actual = fields.Float(string='Material Cost (Actual)')
    reduced_support_task_cost_actual = fields.Float(string='Support Task Cost (Actual)')
    reduced_manufacturing_cost_actual = fields.Float(string='Manufacturing Cost (Actual)')
    reduced_total_cost_actual = fields.Float(string='Total Cost (Actual)')
    
    reduced_material_cost_estimated = fields.Float(string='Material Cost (Estimated)')
    reduced_manufacturing_cost_estimated = fields.Float(string='Manufacturing Cost (Estimated)')
    reduced_support_task_cost_estimated = fields.Float(string='Support Task Cost (Estimated)')
    reduced_total_cost_estimated = fields.Float(string='Total Cost (Estimated)')


    @api.onchange('quantity','release_order_ids','cost_calculation_method')
    def _onchange_release_order_ids(self):
        for rec in self:

            rec.material_cost_actual = 0
            rec.support_task_cost_actual = 0
            rec.manufacturing_cost_actual = 0

            rec.material_cost_estimated = 0
            rec.support_task_cost_estimated = 0
            rec.manufacturing_cost_estimated = 0

            rec.quantity = max(1,rec.quantity)

            if rec.cost_calculation_method == 'weighted_average':
                temp_product_quantity = 0
                for order in rec.release_order_ids:
                    temp_product_quantity += order.product_quantity

                    rec.material_cost_actual += order.actual_material_cost
                    rec.support_task_cost_actual += order.actual_support_task_cost
                    rec.manufacturing_cost_actual += order.actual_manufacturing_cost

                    rec.material_cost_estimated += order.estimated_material_cost
                    rec.support_task_cost_estimated += order.estimated_support_task_cost
                    rec.manufacturing_cost_estimated += order.estimated_manufacturing_cost
                
                rec.material_cost_actual /= max(1,temp_product_quantity)
                rec.support_task_cost_actual /= max(1,temp_product_quantity)
                rec.manufacturing_cost_actual /= max(1,temp_product_quantity)

                rec.material_cost_estimated /= max(1,temp_product_quantity)
                rec.support_task_cost_estimated /= max(1,temp_product_quantity)
                rec.manufacturing_cost_estimated /= max(1,temp_product_quantity)
                
            else:
                for order in rec.release_order_ids:
                    rec.material_cost_actual += (order.actual_material_cost/max(1,order.product_quantity))
                    rec.support_task_cost_actual += (order.actual_support_task_cost/max(1,order.product_quantity))
                    rec.manufacturing_cost_actual += (order.actual_manufacturing_cost/max(1,order.product_quantity))

                    rec.material_cost_estimated += (order.estimated_material_cost/max(1,order.product_quantity))
                    rec.support_task_cost_estimated += (order.estimated_support_task_cost/max(1,order.product_quantity))
                    rec.manufacturing_cost_estimated += (order.estimated_manufacturing_cost/max(1,order.product_quantity))
                
                rec.material_cost_actual /=  max(1,len(rec.release_order_ids))
                rec.support_task_cost_actual /= max(1,len(rec.release_order_ids))
                rec.manufacturing_cost_actual /= max(1,len(rec.release_order_ids))

                rec.material_cost_estimated /= max(1,len(rec.release_order_ids))
                rec.support_task_cost_estimated /= max(1,len(rec.release_order_ids))
                rec.manufacturing_cost_estimated /= max(1,len(rec.release_order_ids))
            
            rec.material_cost_actual *= rec.quantity
            rec.support_task_cost_actual *= rec.quantity
            rec.manufacturing_cost_actual *= rec.quantity

            rec.material_cost_estimated *= rec.quantity
            rec.support_task_cost_estimated *= rec.quantity
            rec.manufacturing_cost_estimated *= rec.quantity

            rec.total_cost_actual = rec.material_cost_actual + rec.support_task_cost_actual + rec.manufacturing_cost_actual
            rec.total_cost_estimated = rec.material_cost_estimated + rec.support_task_cost_estimated + rec.manufacturing_cost_estimated
            
            
            rec.calculate_reduced_cost()


    @api.onchange('material_cost_estimated','manufacturing_cost_estimated','support_task_cost_estimated','total_cost_estimated','material_cost_actual','manufacturing_cost_actual','support_task_cost_actual','total_cost_actual','estimated_manufacturing_cost_reduction','estimated_material_cost_reduction','estimated_support_task_cost_reduction','estimated_job_cost_reduction','actual_job_cost_reduction','actual_material_cost_reduction','actual_manufacturing_cost_reduction','actual_support_task_cost_reduction','actual_cost_deduction_checkbox','estimated_cost_deduction_checkbox','fixed_cost','overhead_cost','overhead_cost_checkbox','fixed_cost_checkbox')
    def calculate_reduced_cost(self):
        for rec in self:

            rec.material_cost_revenue =  rec.material_cost_estimated - rec.material_cost_actual 
            rec.support_task_cost_revenue =  rec.support_task_cost_estimated - rec.support_task_cost_actual
            rec.manufacturing_cost_revenue = rec.manufacturing_cost_estimated - rec.manufacturing_cost_actual 
            
            if rec.estimated_cost_deduction_checkbox==True:
                rec.reduced_material_cost_estimated = rec.material_cost_estimated*(1-rec.estimated_material_cost_reduction)
                rec.reduced_manufacturing_cost_estimated = rec.manufacturing_cost_estimated*(1-rec.estimated_manufacturing_cost_reduction)
                rec.reduced_support_task_cost_estimated = rec.support_task_cost_estimated*(1-rec.estimated_support_task_cost_reduction)
                rec.total_cost_estimated = rec.reduced_material_cost_estimated + rec.reduced_manufacturing_cost_estimated + rec.reduced_support_task_cost_estimated
                rec.reduced_total_cost_estimated = rec.total_cost_estimated*(1-rec.estimated_job_cost_reduction)
            else:
                rec.reduced_material_cost_estimated = rec.material_cost_estimated
                rec.reduced_manufacturing_cost_estimated = rec.manufacturing_cost_estimated
                rec.reduced_support_task_cost_estimated = rec.support_task_cost_estimated
                rec.total_cost_estimated = rec.reduced_material_cost_estimated + rec.reduced_manufacturing_cost_estimated + rec.reduced_support_task_cost_estimated
                rec.reduced_total_cost_estimated = rec.total_cost_estimated
           

            if rec.actual_cost_deduction_checkbox==True:
                rec.reduced_material_cost_actual = rec.material_cost_actual*(1-rec.actual_material_cost_reduction)
                rec.reduced_manufacturing_cost_actual = rec.manufacturing_cost_actual*(1-rec.actual_manufacturing_cost_reduction)
                rec.reduced_support_task_cost_actual = rec.support_task_cost_actual*(1-rec.actual_support_task_cost_reduction)
                rec.total_cost_actual = rec.reduced_material_cost_actual + rec.reduced_manufacturing_cost_actual + rec.reduced_support_task_cost_actual
                rec.reduced_total_cost_actual = rec.total_cost_actual*(1-rec.actual_job_cost_reduction)
            else:
                rec.reduced_material_cost_actual = rec.material_cost_actual
                rec.reduced_manufacturing_cost_actual = rec.manufacturing_cost_actual
                rec.reduced_support_task_cost_actual = rec.support_task_cost_actual
                rec.total_cost_actual = rec.reduced_material_cost_actual + rec.reduced_manufacturing_cost_actual + rec.reduced_support_task_cost_actual
                rec.reduced_total_cost_actual = rec.total_cost_actual

            rec.reduced_material_cost_revenue = rec.reduced_material_cost_estimated - rec.reduced_material_cost_actual 
            rec.reduced_support_task_cost_revenue = rec.reduced_support_task_cost_estimated - rec.reduced_support_task_cost_actual 
            rec.reduced_manufacturing_cost_revenue = rec.reduced_manufacturing_cost_estimated - rec.reduced_manufacturing_cost_actual 

            rec.total_cost_revenue = rec.total_cost_estimated - rec.total_cost_actual
            rec.reduced_total_cost_revenue =  rec.reduced_total_cost_estimated - rec.reduced_total_cost_actual

            rec.calculate_job_cost()



    @api.model
    def default_get(self, default_fields):
        res = super(JobCostingSimulatorReleaseLinesWizard, self).default_get(default_fields)
        
        job_costing_simulator_id = self.env.context.get('active_id')

        res['job_costing_simulator_id'] = job_costing_simulator_id

        job_costing_simulator_id = self.env['job.costing.simulator.wizard'].browse(job_costing_simulator_id)
        # print({field: getattr(job_costing_simulator_id, field) for field in job_costing_simulator_id._fields})
        # print(job_costing_simulator_id)
        # print(job_costing_simulator_id.job_costing_id)
        # print(job_costing_simulator_id._fields)
        res['estimated_material_cost_reduction'] = job_costing_simulator_id.estimated_material_cost_reduction 
        res['estimated_manufacturing_cost_reduction']=job_costing_simulator_id.estimated_manufacturing_cost_reduction
        res['estimated_support_task_cost_reduction'] = job_costing_simulator_id.estimated_support_task_cost_reduction 
        res['estimated_job_cost_reduction']=job_costing_simulator_id.estimated_job_cost_reduction
        
        res['actual_material_cost_reduction'] = job_costing_simulator_id.actual_material_cost_reduction 
        res['actual_manufacturing_cost_reduction']=job_costing_simulator_id.actual_manufacturing_cost_reduction
        res['actual_support_task_cost_reduction'] = job_costing_simulator_id.actual_support_task_cost_reduction 
        res['actual_job_cost_reduction']=job_costing_simulator_id.actual_job_cost_reduction
        
        res['cost_calculation_method'] = job_costing_simulator_id.cost_calculation_method 
        res['job_costing_id'] = job_costing_simulator_id.job_costing_id.id
        res['overhead_cost'] = job_costing_simulator_id.overhead_cost
        res['fixed_cost'] = job_costing_simulator_id.fixed_cost
        res['release_order_ids'] = [(6, 0, [])]
        
        if len(job_costing_simulator_id.product_ids)==1:
            res['product_id']=job_costing_simulator_id.product_ids[0]


        return res

    @api.model_create_multi
    def create(self, vals):
        record = super(JobCostingSimulatorReleaseLinesWizard, self).create(vals)

        for rec in record:
            rec._onchange_release_order_ids()

        return record

    def on_row_click(self):
        # Perform the desired action when a row is clicked
            # Do something with the record
            # Example: Open a form view in editable mode
            action = {
                'name': 'Edit Record',
                'view_mode': 'form',
                'res_model': 'job.costing.simulator.releaselines.wizard',
                'res_id': self.id,
                'type': 'ir.actions.act_window',
                'target': 'new',
                'flags': {'form': {'action_buttons': True}},
            }
            return action