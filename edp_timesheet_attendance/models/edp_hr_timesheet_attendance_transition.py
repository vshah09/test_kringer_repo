from odoo import api, fields, models, tools , _
class EdpTimesheetAttendanceTransition(models.Model):
    _name = 'edp.hr.timesheet.attendance.transition'
    _description = "edp.hr.timesheet.attendance.transition"
    
    source_state = fields.Selection([
        ('draft', 'Draft'),
        ('supervisor_approval', 'Supervisor Approval'),
        ('hr_approval', 'HR Approval'),
        ('payroll_approval', 'PayRoll Approval'),
        ('confirmed', 'PayRoll Confirmed')
    ], string='Source State', required=True)
    
    dest_state = fields.Selection([
        ('draft', 'Draft'),
        ('supervisor_approval', 'Supervisor Approval'),
        ('hr_approval', 'HR Approval'),
        ('payroll_approval', 'PayRoll Approval'),
        ('confirmed', 'PayRoll Confirmed')
    ], string='Destination State', required=True)
    
    employee_id = fields.Many2one('hr.employee', string='Employee')
    timestamp = fields.Datetime(string='Timestamp')
    timesheet_attendance_id = fields.Many2one('edp.hr.timesheet.attendance.report', string='Timesheet Attendance')