from odoo import api,fields,models,_ 
from odoo.exceptions import UserError

class AttendanceRefuseWizard(models.TransientModel):
    _name= "attendance.refuse.wizard"
    _description ="It would let employee refuse hours entries"
   
    edp_hr_timesheet_attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report','EDP Timesheet Attendance Id')
    
    employee_id = fields.Many2one('hr.employee', string="Employee", readonly=True,related='edp_hr_timesheet_attendance_report_id.employee_id')
    record_date = fields.Date(string="Date",related='edp_hr_timesheet_attendance_report_id.record_date')
    # notes = fields.Text(string='Notes',related='edp_hr_timesheet_attendance_report_id.notes') 
    attendance_hours = fields.Float("Attendance Hours",related='edp_hr_timesheet_attendance_report_id.attendance_hours')
    # hr_attendance_ids = fields.One2many('hr.attendance','edp_hr_timesheet_attendance_report_id',related='edp_hr_timesheet_attendance_report_id.hr_attendance_ids')
    requested_hours = fields.Float("Requested Hours",default=0)
    reason_note = fields.Text(string='Reason')
    @api.model
    def default_get(self, fields):
        result = super(AttendanceRefuseWizard, self).default_get(fields)
        result['edp_hr_timesheet_attendance_report_id'] = self.env.context['edp_hr_timesheet_attendance_report_id']
        return result
    
    def action_submit_refusal(self):
        note = 'Requested Hours: '+ str(self.requested_hours) +', Reason: '+self.reason_note 
        if self.edp_hr_timesheet_attendance_report_id.state != 'supervisor_approval':
            self.edp_hr_timesheet_attendance_report_id.state ='supervisor_approval'
        self.env['edp.attendance.notes'].create({
            'requested_hours' : self.requested_hours,
            'reason_note' : self.reason_note,
            'edp_hr_timesheet_attendance_report_id' : self.edp_hr_timesheet_attendance_report_id.id
        })
        if self.edp_hr_timesheet_attendance_report_id.notes == '' or self.edp_hr_timesheet_attendance_report_id.notes==False:
            self.edp_hr_timesheet_attendance_report_id.notes = note 
        else:
            self.edp_hr_timesheet_attendance_report_id.notes = self.edp_hr_timesheet_attendance_report_id.notes + '\n' + note
        return

    def action_go_back(self):
        action = {
            'name': 'Attendance Notes',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'target': 'new',
            'res_model': 'attendance.refuse.submit.wizard',
            'context': {
                'edp_hr_timesheet_attendance_report_id' : self.edp_hr_timesheet_attendance_report_id.id
            }
        } 
        return action