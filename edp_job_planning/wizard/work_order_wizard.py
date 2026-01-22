from odoo import models, fields, api
from datetime import datetime, timedelta

class WorkOrderWizard(models.TransientModel):
    _name = 'work.order.wizard'
    _description = "work.order.wizard"

    
    job_order_id = fields.Many2one('job.order', string='Job Order')
    workorder_ids = fields.One2many('work.order.wizard.lines', 'wizard_id', string='Work Orders')
    select_all = fields.Boolean(string="Select All", default=False,readonly=False, required=False)

    filter_type = fields.Selection([ ('date', 'For Specific Date'),('day', 'Add Uniform Days')],string='Plan Workorders')    
    day = fields.Integer(string='Day',default=0)
    date = fields.Date(string='Date')
    
    workcenter_ids = fields.Many2many('mrp.workcenter')

    @api.onchange('select_all')
    def _onchange_select_all(self):
        for line in self.workorder_ids:
            if self.select_all:
                line.select_components = True
            else:
                line.select_components = False

    @api.onchange('job_order_id')
    def _onchange_job_order_id(self):
        """
        The function `_onchange_job_order_id` updates the `workorder_ids` field based on the selected
        `job_order_id`.
        """
        for rec in self:
            lines= [(5,0,0)]
            
            if self.job_order_id:
                mrp_workorder_ids = self.env['mrp.workorder'].search([('job_order_id', '=', rec.job_order_id.id),('state','!=','done')])
                for mrp_workorder_id in mrp_workorder_ids.filtered(lambda wo: wo.date_start and wo.date_finished):
                    vals={
                            'workorder_id' : mrp_workorder_id.id,
                            'select_components':False,
                        } 
                    lines.append((0,0,vals))

            rec.workorder_ids=lines
    
    @api.onchange('day','date','filter_type')
    def _onchange_day_or_date_or_filter_type(self):
        for workorder_id in self.workorder_ids:
            workorder_id._onchange_day_or_date_or_filter_type()
    
    # @api.onchange('workcenter_ids')
    # def _onchange_workcenter_ids(self):
    #     for rec in self:
    #         lines= [(5,0,0)]
    #         print(rec.workcenter_ids)
    #         workcenter_ids = rec.workcenter_ids.ids
    #         if self.job_order_id:
    #             if len(workcenter_ids)>0:
                    
    #                 mrp_workorder_ids = self.env['mrp.workorder'].search([('job_order_id', '=', rec.job_order_id.id),('state','!=','done'),('workcenter_id','in',)])
    #             else:
    #                 mrp_workorder_ids = self.env['mrp.workorder'].search([('job_order_id', '=', rec.job_order_id.id),('state','!=','done')])
    #             for mrp_workorder_id in mrp_workorder_ids.filtered(lambda wo: wo.date_start and wo.date_finished):
    #                 vals={
    #                         'workorder_id' : mrp_workorder_id.id,
    #                         'select_components':False,
    #                     } 
    #                 lines.append((0,0,vals))

    #         rec.workorder_ids=lines

    def update_schedule(self):
        """
        The function updates the planned start and finish dates of work orders based on a filter type
        and a specified number of days.
        :return: a dictionary with a single key-value pair. The key is 'type' and the value is
        'ir.actions.act_window_close'.
        """

        for line in self.workorder_ids:
            if line.select_components == True:

                days = 0 
                if self.filter_type =='day':
                    days = self.day
                else:
                    day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

                    days= (self.date - (line.workorder_id.date_start-timedelta(hours=day_light_saving_constant_parameter)).date()).days
                date_from = line.workorder_id.date_start + timedelta(days=days)
                date_to = line.workorder_id.date_finished + timedelta(days=days)

                line.workorder_id.write({
                    'date_start': date_from,
                    'date_finished': date_to,
                })

        return {'type': 'ir.actions.act_window_close'}

class WorkOrderLine(models.TransientModel):
    _name = 'work.order.wizard.lines'
    _description = "work order lines"


    wizard_id = fields.Many2one('work.order.wizard', string='Wizard')
    workorder_id = fields.Many2one('mrp.workorder', string='Work Order')
    production_id = fields.Many2one(related='workorder_id.production_id')
    select_components = fields.Boolean(string="Select", default=False,readonly=False, required=False)
    date_start = fields.Datetime( related='workorder_id.date_start')
    date_finished = fields.Datetime( related='workorder_id.date_finished')
    
    
    related_date_start = fields.Datetime( string="New Start Time")
    related_date_stop = fields.Datetime( string="New End Time")


    

    filter_type = fields.Selection( related='wizard_id.filter_type' ) 
    date = fields.Date(related='wizard_id.date')
    day = fields.Integer(related='wizard_id.day')

    changed_date = fields.Date(string='New Date')
    changed_days = fields.Integer(string='Days Change')

    @api.onchange('day','date','filter_type')
    def _onchange_day_or_date_or_filter_type(self):
        """
        The function `_onchange_day_or_date_or_filter_type` updates the `changed_date` and
        `changed_days` fields based on the selected `filter_type` and other related fields.
        """
        for rec in self:
            if rec.filter_type == 'day':
                rec.changed_date = rec.date_start.date() + timedelta(days=rec.day)
                rec.changed_days = rec.day

                
            elif rec.filter_type =='date': 
                if rec.date:
                    rec.changed_date = rec.date 
                    day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

                    rec.changed_days = (rec.date - (rec.date_start-timedelta(hours=day_light_saving_constant_parameter)).date()).days
                else:
                    rec.changed_date = rec.date_start.date()
                    rec.changed_days = 0
            else:
                rec.changed_date = rec.date_start.date()
                rec.changed_days = 0

            rec.related_date_start = rec.date_start + timedelta(days=rec.changed_days)
            rec.related_date_stop = rec.date_finished + timedelta(days=rec.changed_days)


    @api.onchange('select_components')
    def _onchange_select_components(self):
        all_selected = all(line.select_components for line in self.wizard_id.workorder_ids)
        self.wizard_id.select_all = all_selected