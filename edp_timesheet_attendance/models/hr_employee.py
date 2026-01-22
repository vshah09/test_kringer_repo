# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models

class Employee(models.Model):
    _inherit = 'hr.employee'

    timesheet_approver_ids = fields.Many2many('res.users', string='Timesheet',help='Select the user responsible for approving "Timesheet" of this employee.\n'
             ',Also the approval is done by a User: Approve all timesheets (as determined in the users technical settings).')
    
    shift_selection = fields.Selection(
        [('morning', 'Morning Shift'),
         ('mid', 'Mid Shift'),
         ('night', 'Night Shift')],
         default='morning', string='Shift')
    # def attendance_manual(self, next_action, entered_pin=None):
    #     return self._attendance_action(next_action)
    def _attendance_action(self, next_action):
        """ Changes the attendance of the employee.
            Returns an action to the check in/out message,
            next_action defines which menu the check in/out message should return to. ("My Attendances" or "Kiosk Mode")
        """ 
        self.ensure_one()
        employee = self.sudo()
        action_message = self.env["ir.actions.actions"]._for_xml_id("edp_timesheet_attendance.hr_attendance_action_greeting_message")
        action_message['previous_attendance_change_date'] = employee.last_attendance_id and (employee.last_attendance_id.check_out or employee.last_attendance_id.check_in) or False
        action_message['employee_name'] = employee.name
        action_message['barcode'] = employee.barcode
        action_message['next_action'] = 'edp_timesheet_attendance.hr_attendance_action_my_attendances'
        action_message['hours_today'] = employee.hours_today
        action_message['kiosk_delay'] = employee.company_id.attendance_kiosk_delay * 1000
        
        if employee.department_id.parent_id and "Assembly" in employee.department_id.parent_id.name:
            action_message['is_general_employee'] = True
        else:
            action_message['is_general_employee'] = False


        if employee.user_id:
            modified_attendance = employee.with_user(employee.user_id).sudo()._attendance_action_change()
        else:
            modified_attendance = employee._attendance_action_change()
        action_message['attendance'] = modified_attendance.read()[0]
        action_message['total_overtime'] = employee.total_overtime
        # Overtime have an unique constraint on the day, no need for limit=1
        action_message['overtime_today'] = self.get_today_overtime_hours()
        # action_message['overtime_today'] = self.env['hr.attendance.overtime'].sudo().search([
        #     ('employee_id', '=', employee.id), ('date', '=', fields.Date.context_today(self)), ('adjustment', '=', False)]).duration or 0

        return {'action': action_message}
    
    #this function would return 
    def get_today_overtime_hours(self):
        today_overtime = 0
        if self.last_attendance_id:
            if self.last_attendance_id.edp_hr_timesheet_attendance_report_id:
                today_overtime = self.last_attendance_id.edp_hr_timesheet_attendance_report_id.overtime_hours
        return today_overtime

    # This function calculates worked hours today based on the attendance entry we have
    def _compute_hours_today(self):
        super()._compute_hours_today()
        for employee in self:
            if employee.last_attendance_id:
                hours = employee.last_attendance_id.edp_hr_timesheet_attendance_report_id.attendance_hours

                if employee.last_attendance_id.check_out == False:
                    hours += (fields.Datetime.now()-employee.last_attendance_id.check_in).total_seconds()/3600.0
                employee.hours_today = hours
            else:
                employee.hours_today = 0

    # @api.depends('last_check_out')
    # def _compute_total_overtime(self):
    #     for employee in self:
    #         employee.total_overtime = employee.last_attendance_id.edp_hr_timesheet_attendance_report_id.overtime_hours
    #         # print(employee.last_attendance_id.edp_hr_timesheet_attendance_report_id.overtime_hours)