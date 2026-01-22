from odoo import api, fields, models

class EdpAttendanceNotes(models.Model):
    _name = 'edp.attendance.notes' 
    _description ="Notes with requested hours and reason done by employee"

    edp_hr_timesheet_attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report','EDP Timesheet Attendance Id')

    requested_hours = fields.Float("Requested Hours",default=0)
    reason_note = fields.Char(string='Reason')

    approved = fields.Boolean(
        string='Approval',default=False
    )
    