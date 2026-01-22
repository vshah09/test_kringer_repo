from odoo import api,fields,models,_ 
from odoo.exceptions import UserError
from collections import Counter
class AttendanceTimesheetApporval(models.TransientModel):
    _name= "attendance.timesheet.approval.wizard"
    _description ="It would let manager approve the mass entries"
   
    res_id = fields.Integer('Document ID')
    res_ids = fields.Char('Document IDs')
    state = fields.Char('state')
    new_state = fields.Char('new state')
    select_all = fields.Boolean(string="Select All", default=True,readonly=False, required=False)
    attendance_timesheet_approval_line_ids = fields.One2many("attendance.timesheet.approval.lines.wizard",'edp_hr_timesheet_attendance_report_wizard_id')
    attendance_timesheet_ignored_line_ids = fields.One2many("attendance.timesheet.ignored.lines.wizard",'edp_hr_timesheet_attendance_report_wizard_id')
    invalid_count_ids = fields.Integer('Invalid ids')
    invalid_state_ids = fields.Integer('Invalid state ids')
    invalid_access_ids = fields.Integer('Invalid access ids')
    invalid_state_access_ids = fields.Integer('Invalid state and access ids')
    valid_count_ids = fields.Integer('Valid ids')
    total_count_ids = fields.Integer('total ids')

    @api.model
    def default_get(self, fields):
        result = super(AttendanceTimesheetApporval, self).default_get(fields)
        if not result.get('res_ids'):
            if not result.get('res_id') and self.env.context.get('active_ids') and len(self.env.context.get('active_ids')) > 1:
                result['res_ids'] = repr(self.env.context.get('active_ids'))
        if not result.get('res_id'):
            if not result.get('res_ids') and self.env.context.get('active_id'):
                result['res_id'] = self.env.context.get('active_id')
        
        return result
    
    @api.onchange('res_ids')
    def create_lines(self):
        attendance_timesheet_approval_lines =[(5,0,0)]
        attendance_timesheet_ignored_lines =[(5,0,0)]
        state_count = 0
        access_count = 0
        state_access_count = 0
        for rec in self.env.context.get('active_ids'):
            vals = {}
            edp_hr_timesheet_attendance_report_record = self.env['edp.hr.timesheet.attendance.report'].browse(rec)
            if edp_hr_timesheet_attendance_report_record.state == self.env.context.get('default_state') and edp_hr_timesheet_attendance_report_record.check_authorization():
                vals = {
                    'edp_hr_timesheet_attendance_report_id' : rec,
                    'report_id' : rec
                }
                attendance_timesheet_approval_lines.append((0,0,vals))
            else:
                if not edp_hr_timesheet_attendance_report_record.check_authorization() and edp_hr_timesheet_attendance_report_record.state != self.env.context.get('default_state') :
                    vals = { 
                        'edp_hr_timesheet_attendance_report_id' : rec,
                        'report_id' : rec,
                        'not_state' : True,
                        'not_access' : True 
                    }
                    state_access_count += 1
                    access_count +=1 
                    state_count +=1
                elif not edp_hr_timesheet_attendance_report_record.check_authorization():
                    vals = { 
                        'edp_hr_timesheet_attendance_report_id' : rec,
                        'report_id' : rec,
                        'not_access' : True 
                    }
                    access_count += 1
                elif edp_hr_timesheet_attendance_report_record.state != self.env.context.get('default_state'):
                    vals = { 
                        'edp_hr_timesheet_attendance_report_id' : rec,
                        'report_id' : rec,
                        'not_state' : True 
                    }
                    state_count += 1
                else:
                    print("something is wrong")
                attendance_timesheet_ignored_lines.append((0,0,vals))
        self.attendance_timesheet_approval_line_ids = attendance_timesheet_approval_lines
        self.attendance_timesheet_ignored_line_ids = attendance_timesheet_ignored_lines

        self.total_count_ids = len(self.attendance_timesheet_approval_line_ids) + len(self.attendance_timesheet_ignored_line_ids)
        self.valid_count_ids = len(self.attendance_timesheet_approval_line_ids)
        self.invalid_count_ids =  len(self.attendance_timesheet_ignored_line_ids)
        self.invalid_state_ids = state_count 
        self.invalid_access_ids = access_count
        self.invalid_state_access_ids = state_access_count
    
    @api.onchange('select_all')
    def _onchange_select_all(self):
        for line in self.attendance_timesheet_approval_line_ids:
            if self.select_all:
                line.select_components = True
            else:
                line.select_components = False

    def action_supervisor_approval(self):
        approval_line_ids = self.attendance_timesheet_approval_line_ids
        i = 0
        for rec in self.env.context.get('active_ids'):
            edp_hr_timesheet_attendance_report_record = self.env['edp.hr.timesheet.attendance.report'].browse(rec)
            if edp_hr_timesheet_attendance_report_record.state == self.env.context.get('default_state') and edp_hr_timesheet_attendance_report_record.check_authorization():
                if approval_line_ids[i].select_components:
                    edp_hr_timesheet_attendance_report_record.action_supervisor_approval(display_message=False)
                    i+=1

        return {'type': 'ir.actions.act_window_close'}

    def action_hr_approval(self):
        approval_line_ids = self.attendance_timesheet_approval_line_ids
        i = 0
        for rec in self.env.context.get('active_ids'):
            edp_hr_timesheet_attendance_report_record = self.env['edp.hr.timesheet.attendance.report'].browse(rec)
            if edp_hr_timesheet_attendance_report_record.state == self.env.context.get('default_state') and edp_hr_timesheet_attendance_report_record.check_authorization():
                if approval_line_ids[i].select_components:
                    edp_hr_timesheet_attendance_report_record.action_hr_approval(display_message=False)
                i+=1

        return {'type': 'ir.actions.act_window_close'}
    
    def action_payroll_approval(self):
        approval_line_ids = self.attendance_timesheet_approval_line_ids
        i = 0
        for rec in self.env.context.get('active_ids'):
            edp_hr_timesheet_attendance_report_record = self.env['edp.hr.timesheet.attendance.report'].browse(rec)
            if edp_hr_timesheet_attendance_report_record.state == self.env.context.get('default_state') and edp_hr_timesheet_attendance_report_record.check_authorization():
                if approval_line_ids[i].select_components:
                    edp_hr_timesheet_attendance_report_record.action_payroll_approval(display_message=False)
                i+=1

        return {'type': 'ir.actions.act_window_close'}
    
    def action_confirm(self):
        approval_line_ids = self.attendance_timesheet_approval_line_ids
        i = 0
        for rec in self.env.context.get('active_ids'):
            edp_hr_timesheet_attendance_report_record = self.env['edp.hr.timesheet.attendance.report'].browse(rec)
            if edp_hr_timesheet_attendance_report_record.state == self.env.context.get('default_state') and edp_hr_timesheet_attendance_report_record.check_authorization():
                if approval_line_ids[i].select_components:
                    edp_hr_timesheet_attendance_report_record.action_confirm(display_message=False)
                i+=1

        return {'type': 'ir.actions.act_window_close'}

class AttendanceTimesheetApporvalLines(models.TransientModel):
    _name= "attendance.timesheet.approval.lines.wizard"
    _description ="It would show the list of the entries which is being approved"

    report_id = fields.Integer('Report Id')
    edp_hr_timesheet_attendance_report_wizard_id = fields.Many2one('attendance.timesheet.approval.wizard','EDP Timesheet Attendance wizard Id')
    edp_hr_timesheet_attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report','EDP Timesheet Attendance Id')

    select_components = fields.Boolean(string="Select", default=True,readonly=False, required=False)
    state = fields.Selection(string="State", related='edp_hr_timesheet_attendance_report_id.state')
    employee_id = fields.Many2one('hr.employee', string="Employee", related='edp_hr_timesheet_attendance_report_id.employee_id')
    attendance_hours = fields.Float("Attendance Hours",related='edp_hr_timesheet_attendance_report_id.attendance_hours')
    record_date = fields.Date(string="Date", related='edp_hr_timesheet_attendance_report_id.record_date')  
    @api.onchange('select_components')
    def _onchange_select_components(self):
        all_selected = all(line.select_components for line in self.edp_hr_timesheet_attendance_report_wizard_id.attendance_timesheet_approval_line_ids)
        self.edp_hr_timesheet_attendance_report_wizard_id.select_all = all_selected

class AttendanceTimesheetIgnoredLines(models.TransientModel):
    _name= "attendance.timesheet.ignored.lines.wizard"
    _description ="It would show the list of the entries which is not being approved"

    report_id = fields.Integer('Report Id',store=True)
    edp_hr_timesheet_attendance_report_wizard_id = fields.Many2one('attendance.timesheet.approval.wizard','EDP Timesheet Attendance wizard Id')
    edp_hr_timesheet_attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report','EDP Timesheet Attendance Id')

    state = fields.Selection(string="State", related='edp_hr_timesheet_attendance_report_id.state')
    employee_id = fields.Many2one('hr.employee', string="Employee", related='edp_hr_timesheet_attendance_report_id.employee_id')
    attendance_hours = fields.Float("Attendance Hours",related='edp_hr_timesheet_attendance_report_id.attendance_hours')
    record_date = fields.Date(string="Date", related='edp_hr_timesheet_attendance_report_id.record_date')

    not_state = fields.Boolean(string="Not Right State", default=False,readonly=True)
    not_access = fields.Boolean(string="Not Authorized", default=False,readonly=True)

