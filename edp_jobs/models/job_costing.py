from odoo import api, fields, models , _
from odoo.exceptions import ValidationError
import io
import xlsxwriter
import base64



class JobCosting(models.Model):

    _name = 'job.costing'
    _description = "This would be used to show summary of the job and the cost associated with it"
    _order = "name DESC"

    job_order_id = fields.Many2one('job.order','Job Order')
    
    name = fields.Char(related='job_order_id.name',store=True)
    sale_order_id = fields.Many2one('sale.order',related='job_order_id.sale_order_id',string="Sale Order")
    partner_id = fields.Many2one('res.partner',related='job_order_id.partner_id',string="Customer",store=True)
    currency_id = fields.Many2one('res.currency',related='sale_order_id.currency_id',string="Currency")
    
    actual_job_cost = fields.Monetary('Actual Cost' , compute="_compute_actual_job_cost",store=True)
    estimated_job_cost = fields.Monetary('Estimated Cost' , compute="_compute_estimated_job_cost",store=True)
    job_revenue = fields.Monetary(string='Revenue',compute='_compute_job_revenue',store=True )
    job_cost_variance = fields.Float(string='Cost Variance %',compute='_compute_job_cost_variance',store=True)

    job_costing_line_ids = fields.One2many('job.cost.lines','job_costing_id')
    job_status = fields.Selection(selection=[
                    ('draft', "Draft"),
                    ('confirmed', 'Confirmed'),
                    ('in_progress', 'In Progress'),
                    ('invoice', 'Invoice'),
                    ('done', "Done"),
                    ('cancel', "Cancelled"),
                ],string='Status',related='job_order_id.state',store=True)
    generate_xls_file = fields.Binary(
        "Generated file",
        help="Technical field used to temporarily hold the generated XLS file before its downloaded."
    )

    def _compute_product_ids(self):
        for rec in self:
            sale_order_lines = self.env['sale.order.line'].search([('job_order_id', '=', rec.job_order_id.id)])
            product_ids = sale_order_lines.mapped('product_id.id')
            # rec.product_ids = product_ids
            rec.product_ids = [(6, 0, product_ids)]
           

    product_ids = fields.Many2many(
        'product.product',
        compute='_compute_product_ids',
        string="Products",
        store=True
    ) 
    product_id = fields.Many2one(string="Select Product", comodel_name='product.product',domain="[('id', 'in', product_ids)]",no_create=True)
    show_all = fields.Boolean(string="Show All Release Orders",default=False)
    
    @api.onchange('show_all')
    def _onchange_show_all(self):
        if self.show_all == True:
            if len(self.product_ids.ids)==1:
                self.product_id = self.product_ids.ids[0]
            else:
                self.product_id = False
        if len(self.product_ids.ids)==1:
                self.product_id = self.product_ids.ids[0]
                self.show_all = True

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if len(self.product_ids.ids)==1:
                self.show_all = True
                self.product_id = self.product_ids.ids[0]
        if self.product_id == False:
            self.show_all = True

        if self.product_id and self.product_id.id not in self.product_ids.ids:
            self.product_id = False
            self.show_all = True
        else:
            if self.product_id != False:
                if len(self.product_ids.ids)==1:
                    self.show_all = True
                else:
                    self.show_all = False
            else:
                self.show_all = True

    def _compute_actual_job_cost(self):
        for rec in self:
            rec.actual_job_cost = sum(rec.job_costing_line_ids.mapped('actual_material_cost')) + sum(rec.job_costing_line_ids.mapped('actual_support_task_cost')) + sum(rec.job_costing_line_ids.mapped('actual_manufacturing_cost')) 

    def _compute_estimated_job_cost(self):
        for rec in self:
            rec.estimated_job_cost = sum(rec.job_costing_line_ids.mapped('estimated_material_cost')) + sum(rec.job_costing_line_ids.mapped('estimated_support_task_cost')) + sum(rec.job_costing_line_ids.mapped('estimated_manufacturing_cost')) 
            
    def _compute_job_revenue(self):
        for rec in self:
            if rec.actual_job_cost and rec.estimated_job_cost:
                rec.job_revenue = (rec.estimated_job_cost - rec.actual_job_cost)
            else:
                if rec.actual_job_cost:
                    rec.job_revenue = rec.estimated_job_cost
                elif rec.estimated_job_cost :
                    rec.job_revenue = rec.estimated_job_cost
                else:
                    rec.job_revenue = 0
    
    def _compute_job_cost_variance(self):
        for rec in self:
            if rec.actual_job_cost and rec.estimated_job_cost:
                rec.job_cost_variance = (rec.estimated_job_cost - rec.actual_job_cost) / rec.estimated_job_cost * 100
            else:
                rec.job_cost_variance = 0 


    filtered_job_costing_line_ids = fields.One2many(
        'job.cost.lines', 'job_costing_id', string='Filtered Job Costing Lines',
        compute='_compute_filtered_job_costing_line_ids'
    )

    @api.depends('product_id', 'job_costing_line_ids')
    def _compute_filtered_job_costing_line_ids(self):
        for rec in self:
            rec.filtered_job_costing_line_ids = rec.job_costing_line_ids.filtered(
                lambda line: line.product_id.id == rec.product_id.id
            )
            if not rec.product_id.id:
                rec.filtered_job_costing_line_ids = rec.job_costing_line_ids.filtered(
                    lambda line: line.product_id.id in  rec.product_ids.ids
                )

    @api.model_create_multi
    def create(self, vals_list):
        res_list = super(JobCosting, self).create(vals_list)

        for res in res_list:
            for release_order in res.job_order_id.release_order_ids:
                if release_order.state != 'cancel':
                    self.env['job.cost.lines'].create({
                        'job_costing_id' : res.id,
                        'job_order_id' : res.job_order_id.id,
                        'release_order_id' : release_order.id,
                        'product_quantity' : release_order.engi_release_qty
                    })
            res._compute_product_ids()
            if len(res.product_ids)!=0:
                res.product_id = res.product_ids[0]
            res.calculate_cost()
        return res_list
    
    def calculate_cost(self):
        self._compute_actual_job_cost()
        self._compute_estimated_job_cost()
        self._compute_job_revenue()
        self._compute_job_cost_variance()

    def action_view_material_cost(self):
        action = {
            'domain': [('id', 'in', self.job_order_id.work_order_report_ids.ids)],
            'name': 'Material Costing Report',
            'view_mode': 'list,form,graph',
            'res_model': 'work.order.report',
            'type': 'ir.actions.act_window',
            'context' : {
                'group_by':['product_id','release_order_id'],
                'default': {
                    'group_by': ['product_id', 'release_order_id'],
                },
                'search_default_group_by': 1,
            },
        }
        return action

    def action_view_support_task_cost(self):
        action = {
            'domain': [('job_order_id', '=', self.job_order_id.id)],
            'name': 'Support Task Costing Report',
            'view_mode': 'list,form,graph',
            'res_model': 'support.task.costing',
            'type': 'ir.actions.act_window',
            'context' : {
                'group_by':['product_id','release_order_id'],

            },
        }
        return action

    def action_view_manufacturing_cost(self):
        action = {
            'domain': [('job_order_id', '=', self.job_order_id.id)],
            'name': 'Manufacturing Costing Report',
            'view_mode': 'list,form,graph',
            'res_model': 'manufacturing.costing',
            'type': 'ir.actions.act_window',
            'context' : {
                'group_by':['product_id','release_order_id'],
                'group_by_no_leaf': 1,  # Expands grouped records by default

            },
        }
        return action
    
    
    def open_job_costing_simulator(self):
        view_id = self.env.ref('edp_jobs.view_job_costing_simulator_wizard').id
        if len(self.env['job.costing.simulator.wizard'].search([('job_costing_id','=',self.id)],limit=1))==0:
            self.env['job.costing.simulator.wizard'].create({
                'job_costing_id':self.id
            })
        # for rec in self.env['job.costing.simulator.wizard'].search([]):
        #     for line in rec.releaselines_ids:
        #         line.unlink()
        #     rec.unlink()
        
        # simulator_id = self.env['job.costing.simulator.wizard'].search([('job_costing_id','=',self.id)],limit=1)
        # print(simulator_id)
        # for ids in self.env['job.costing.simulator.wizard'].search([]):
        #     print(ids)
        #     print(ids.job_costing_id)
        #     print(ids.job_costing_id.id)
        #     print(self.id)
        #     print(ids.job_costing_id.id == self.id)

        # return {
        #     'name': 'Job Costing Simulator',
        #     'view_mode': 'form',
        #     'res_model': 'job.costing.simulator.wizard',
        #     'view_id': view_id,
        #     'type': 'ir.actions.act_window',
        #     'target': 'current',
        #     'context': {
        #         'default_job_costing_id': self.id,
        #         'res_id' : simulator_id.id
        #     },
        # }
        action = {
            'domain': [('job_costing_id', '=', self.id)],
            'name': 'Job Costing Simulator',
            'view_mode': 'form',
            'res_model': 'job.costing.simulator.wizard',
            'type': 'ir.actions.act_window',
            'res_id' : self.env['job.costing.simulator.wizard'].search([('job_costing_id','=',self.id)],limit=1).id,
            'view_id': view_id,
            'context': {
                 'default_job_costing_id': self.id,
                 'create': False
            }
        }
        return action

    def update_details(self):
        self._compute_product_ids()
        for lines in self.job_costing_line_ids:
            lines.calculate_cost()
        self.calculate_cost()
        if len(self.env['job.costing.simulator.wizard'].search([('job_costing_id','=',self.id)],limit=1))==0:
            self.env['job.costing.simulator.wizard'].create({
                'job_costing_id':self.id
            })

    def generate_excel_report(self):
        selected_records = self.env['job.costing'].browse(self.env.context.get('active_ids', []))

        for record in selected_records:
            record.update_details()
            record.calculate_cost()

            output = io.BytesIO()
            workbook = xlsxwriter.Workbook(output)
            worksheet = workbook.add_worksheet('Job Costing Report')

        
   

                # Define bold format for headers
            bold_format = workbook.add_format({'bold': True})

            # Define currency format for numeric values
            currency_format = workbook.add_format({'num_format': '$#,##0.00'})

            # Define percentage format for job_cost_variance
            percent_format = workbook.add_format({'num_format': '0.00%'})
            

            # Write headers
            headers = ['Job Order', 'Sale Order', 'Customer', 'Estimated Material Cost','Actual Material Cost','Estimated Labour Cost','Actual Labour Cost','Estimated Support Task Cost','Actual Support Task Cost','Estimated Total Cost','Actual Total Cost' , 'Revenue', 'Cost Variance %', 'Status']
            for col, header in enumerate(headers):
                worksheet.write(0, col, header,bold_format)

            # Write data for each selected record


            row = 1
            for record in selected_records:

                actual_material_cost = sum(record.job_costing_line_ids.mapped('actual_material_cost'))
                actual_support_task_cost = sum(record.job_costing_line_ids.mapped('actual_support_task_cost'))
                actual_manufacturing_cost = sum(record.job_costing_line_ids.mapped('actual_manufacturing_cost'))

                estimated_material_cost = sum(record.job_costing_line_ids.mapped('estimated_material_cost'))
                estimated_support_task_cost = sum(record.job_costing_line_ids.mapped('estimated_support_task_cost'))
                estimated_manufacturing_cost = sum(record.job_costing_line_ids.mapped('estimated_manufacturing_cost'))



                
                worksheet.write(row, 0, record.job_order_id.name)
                worksheet.write(row, 1, record.sale_order_id.name)
                worksheet.write(row, 2, record.partner_id.name)
                worksheet.write(row, 3, estimated_material_cost,currency_format)
                worksheet.write(row, 4, actual_material_cost,currency_format)
                worksheet.write(row, 5, estimated_manufacturing_cost,currency_format)
                worksheet.write(row, 6, actual_manufacturing_cost,currency_format)
                worksheet.write(row, 7, estimated_support_task_cost,currency_format)
                worksheet.write(row, 8, actual_support_task_cost,currency_format)
                worksheet.write(row, 9, record.estimated_job_cost,currency_format)
                worksheet.write(row, 10, record.actual_job_cost,currency_format)
                worksheet.write(row, 11, record.job_revenue,currency_format)
                worksheet.write(row, 12, record.job_cost_variance / 100,percent_format)
                worksheet.write(row, 13, record.job_status)
                row += 1
            # Add total row
            total_row = row
            worksheet.write(total_row, 0, '', bold_format)
            worksheet.write(total_row+1, 0, 'Total', bold_format)
            for col in range(3, 12):  # Assuming actual_job_cost, estimated_job_cost, job_revenue, and job_cost_variance are in columns 5 to 8
                cell_range = xlsxwriter.utility.xl_range(1, col, total_row - 1, col)
                worksheet.write_formula(total_row+1, col, f'=SUM({cell_range})',currency_format)
                 # Write an empty string to retain the formula but apply bold formatting


            workbook.close()
            output.seek(0)
            record.generate_xls_file = base64.b64encode(output.read())

            url_action = {
                    "type": "ir.actions.act_url",
                    "target": "self",

                    "url": "/web/content?model=job.costing&download=true&field=generate_xls_file&filename=Job_costing.xlsx&id={}".format(record.id),
                }

        return url_action

        

class JobCostLines(models.Model):
    _name = 'job.cost.lines'
    _description = "This will show summary based on the release for the job" 
    job_costing_id = fields.Many2one('job.costing','Job Costing Id')
    job_order_id = fields.Many2one('job.order','Job Order',related='job_costing_id.job_order_id',store=True)

    release_order_id = fields.Many2one('release.order',"Release Order")
    sale_order_id = fields.Many2one('sale.order',related='job_order_id.sale_order_id',string="Sale Order")
    currency_id = fields.Many2one('res.currency',related='sale_order_id.currency_id',string="Currency")
    product_id = fields.Many2one(string="Product", comodel_name='product.product',related='release_order_id.product_id')
    product_quantity = fields.Integer(string="Qty",related='release_order_id.engi_release_qty',store=True)
    scrap_qty = fields.Float(string="Scrap Qty",computed='_compute_scrap_qty',store=True)
    estimated_material_cost = fields.Monetary('Estimated Material Cost',computed='_compute_estimated_material_cost',store=True)
    estimated_support_task_cost = fields.Monetary('Estimated Support Task Cost',computed='_compute_estimated_support_task_cost',store=True)
    estimated_manufacturing_cost = fields.Monetary('Estimated manufacturing Cost',computed='_compute_estimated_manufacturing_cost',store=True)

    actual_material_cost = fields.Monetary('Actual Material Cost',computed='_compute_actual_material_cost',store=True)
    actual_support_task_cost = fields.Monetary('Actual Support Task Cost',computed='_compute_actual_support_task_cost',store=True)
    actual_manufacturing_cost = fields.Monetary('Actual manufacturing Cost',computed='_compute_actual_manufacturing_cost',store=True)

    # quoted_price_unit = fields.Monetary('Quoted Price Unit',computed='_compute_quoted_price_unit',store=)


    @api.model
    def create(self, vals):
        res = super(JobCostLines, self).create(vals)        
        res.calculate_cost()

        # for rec in self:
        #     rec.job_costing_id.calculate_cost()
        
        return res

    def calculate_cost(self):
        self._compute_scrap_qty()
        self._compute_estimated_material_cost()
        self._compute_estimated_support_task_cost()
        self._compute_estimated_manufacturing_cost()
        
        self._compute_actual_material_cost()
        self._compute_actual_support_task_cost()
        self._compute_actual_manufacturing_cost()

    def _compute_scrap_qty(self):
        ids = self.env['work.order.report'].search([('release_order_id','=',self.release_order_id.id),('job_order_id','=',self.job_order_id.id)])

        self.scrap_qty = sum(ids.mapped('scrap_qty'))
    def _compute_estimated_material_cost(self):
        ids = self.env['work.order.report'].search([('release_order_id','=',self.release_order_id.id),('job_order_id','=',self.job_order_id.id)])
        if len(ids)!=0:
            self.estimated_material_cost = sum(ids.mapped('estimated_material_cost'))         
        else:
            self.estimated_material_cost = 0

    def _compute_estimated_support_task_cost(self):
        ids = self.env['support.task.costing'].search([('release_order_id','=',self.release_order_id.id),('job_order_id','=',self.job_order_id.id)])
        if len(ids)!=0:
            self.estimated_support_task_cost = sum(ids.mapped('estimated_task_cost'))         
        else:
            self.estimated_support_task_cost = 0
        
    def _compute_estimated_manufacturing_cost(self):
        ids = self.env['manufacturing.costing'].search([('release_order_id','=',self.release_order_id.id),('job_order_id','=',self.job_order_id.id)])
        if len(ids)!=0:
            self.estimated_manufacturing_cost = sum(ids.mapped('estimated_task_cost'))         
        else:
            self.estimated_manufacturing_cost = 0

    def _compute_actual_material_cost(self):
        ids = self.env['work.order.report'].search([('release_order_id','=',self.release_order_id.id),('job_order_id','=',self.job_order_id.id)])
        if len(ids)!=0:
            self.actual_material_cost = sum(ids.mapped('actual_material_cost'))         
        else:
            self.actual_material_cost = 0
    def _compute_actual_support_task_cost(self):
        ids = self.env['support.task.costing'].search([('release_order_id','=',self.release_order_id.id),('job_order_id','=',self.job_order_id.id)])
        if len(ids)!=0:
            self.actual_support_task_cost = sum(ids.mapped('actual_task_cost'))         
        else:
            self.actual_support_task_cost = 0
        # self.actual_support_task_cost = self.env['support.task.costing'].search([('release_order_id','=',self.release_order_id.id),('job_order_id','=',self.job_order_id.id)]).mapped('actual_task_cost')

    def _compute_actual_manufacturing_cost(self):
        ids = self.env['manufacturing.costing'].search([('release_order_id','=',self.release_order_id.id),('job_order_id','=',self.job_order_id.id)])
        if len(ids)!=0:
            self.actual_manufacturing_cost = sum(ids.mapped('actual_task_cost'))         
        else:
            self.actual_manufacturing_cost = 0
        
    # def write(self,vals):
    #     res = super(JobCostLines, self).write(vals) 
    #     print(self)
    #     print(vals)
    #     for rec in self:
    #         rec.job_costing_id.calculate_cost()
    #     return res
    
    def action_view_material_cost(self):
        action = {
            'domain': [('release_order_id', '=', self.release_order_id.id)],
            'name': 'Material Costing Report',
            'view_mode': 'list,form,graph',
            'res_model': 'work.order.report',
            'type': 'ir.actions.act_window',
            # 'context' : {
            #     'group_by':['product_id','release_order_id'],
            #     'default': {
            #         'group_by': ['product_id', 'release_order_id'],
            #     },
            #     'search_default_group_by': 1,
            # },
        }
        return action
    
    def action_view_support_task_cost(self):
        action = {
            'domain': [('release_order_id', '=', self.release_order_id.id)],
            'name': 'Support Task Cost',
            'view_mode': 'list,form,graph',
            'res_model': 'support.task.costing',
            'type': 'ir.actions.act_window',
        }
        return action

    def action_view_manufacturing_cost(self):
        action = {
            'domain': [('release_order_id', '=', self.release_order_id.id)],
            'name': 'Manufacturing Cost',
            'view_mode': 'list,form,graph',
            'res_model': 'manufacturing.costing',
            'type': 'ir.actions.act_window',
            'context' : {
                'group_by':['reference'],
                'group_by_no_leaf': 1,  # Expands grouped records by default
            }
        }
        return action
    
    
    @api.model
    def name_get(self):
        result = []
        for record in self:
            name = f'{record.release_order_id.display_name}'  # Customize the display format here
            result.append((record.id, name))
        return result