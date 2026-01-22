from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date
# This file adding extra parameters to the employee models for getting employee's working job number and release oder from there start timer 
class HrEmployee(models.Model):
    _inherit = 'hr.employee'


    shift_roster_id = fields.Many2one('shift.roster')
    current_workcenter_id= fields.Many2many('mrp.workcenter', string='Current Work Center', compute='_compute_current_workcenter_id')
    job_order_ids = fields.Many2many('job.order',compute='_compute_current_workcenter_id')
    release_order_ids = fields.Many2many('release.order', compute='_compute_current_workcenter_id')
    mo_ids =  fields.Many2many('mrp.production',string="MO", compute='_compute_current_workcenter_id')
    workorder_ids = fields.Many2many('mrp.workorder',  compute='_compute_current_workcenter_id')
    shift_roster_line = fields.One2many('shift.roster.history', 'employee_id')
    # resource_calendar_id = fields.Many2one('resource.calendar', 'Working Hours')
    workcenter_type_id = fields.Many2one('mrp.workcenter.master')

    
    

    def _update_working_hours(self):
        ''' This method is called from a cron job.
        It is used to update latest working hours as per current date
        '''
        employee_ids = self.search([])
        for rec in employee_ids:
            if rec.shift_roster_id:
                for line in rec.shift_roster_id.shift_roster_line:
                    roster_line = line.shift_roster_id.shift_roster_line.filtered(lambda r:r.employee_id.id == rec.id and r.start_date <= date.today() and r.end_date >= date.today())
                    if roster_line:
                        rec.resource_calendar_id = roster_line[0].resource_calendar_id.id



# This Function is getting all employees they are currently working on the  workcenter, which job order and which release order 
    def _compute_current_workcenter_id(self):

        for rec in self:

            
            workcenters = self.env['mrp.workcenter'].search([])
            rec.workorder_ids = None
            rec.current_workcenter_id = None
            rec.job_order_ids = None
            rec.release_order_ids = None
            rec.mo_ids = None
            for workcenter in workcenters:
                if rec.id in workcenter.employee_ids.ids:

                    
                    for workorder in workcenter.order_ids:
                       
                       

                        if rec.id in workorder.employee_ids.ids:                           
                            rec.workorder_ids =  [(4, workorder.id)]
                            rec.current_workcenter_id =  [(4,  workcenter.id)]
                            rec.job_order_ids =  [(4,  workorder.job_order_id.id)]
                            rec.release_order_ids = [(4,  workorder.release_order_id.id)]
                            rec.mo_ids = [(4,  workorder.production_id.id)]


class ShiftRosterHistory(models.Model):
    _name = 'shift.roster.history'
    _description= 'ShiftRosterHistory'
    _order = 'id desc'


    shift_roster_id = fields.Many2one('shift.roster')
    shift_roster_line_id = fields.Many2one('shift.roster.line')
    employee_id = fields.Many2one('hr.employee', string='Employee')
    start_date = fields.Date()
    end_date = fields.Date()
    resource_calendar_id = fields.Many2one('resource.calendar', string='Working Hours')

                           
                            
class ResourceCalendarAttendance(models.Model):
    _inherit = 'resource.calendar.attendance'


    working_hours = fields.Float(string="Working Hours", compute="_get_working_hours", store=True)


    @api.depends('hour_from', 'hour_to')
    def _get_working_hours(self):
        for rec in self:
            if rec.hour_from and rec.hour_to:
                rec.working_hours = round(rec.hour_to - rec.hour_from)

    # @api.depends('hours_from', 'hours_to')
    # def _get_working_hours(self):
    #     for rec in self:
    #         if rec.start_date and rec.end_date and rec.resource_calendar_id:
    #             # initializing business days count
    #             total_days = 0
    #             # looping through each day in the date range
    #             current_date = rec.start_date
    #             while current_date <= rec.end_date:
    #                 # checking if the current day is a weekday
    #                 if current_date.weekday() < 5:
    #                     total_days += 1
    #                 # incrementing the current day by one day
    #                 current_date += timedelta(days=1)

    #             total_working_hours = (total_days * rec.resource_calendar_id.hours_per_day)   

    #             # Generate a list of dates between the two dates / start and end dates
    #             date_list = [rec.start_date + timedelta(days=i) for i in range((rec.end_date - rec.start_date).days + 1)]
                
    #             # check employee on leave / holiday
    #             hr_employee_ids = self.env['hr.leave'].search(
    #                 [('employee_id', '=', rec.employee_id.id), ('state', '=', 'validate')]).filtered(lambda r:r.date_from or r.date_to in date_list)
    #             employee_leave_days = round(sum(hr_employee_ids.mapped('number_of_days_display')))

    #             employee_leave_hours = 0
    #             if employee_leave_days > 0:
    #                 employee_leave_hours = (employee_leave_days * rec.resource_calendar_id.hours_per_day)
    #             rec.weekly_hours = round(total_working_hours - employee_leave_hours)
