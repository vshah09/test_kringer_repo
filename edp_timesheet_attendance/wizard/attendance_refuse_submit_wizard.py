from odoo import api,fields,models,_ 
from odoo.exceptions import UserError
from datetime import datetime, timedelta


class AttendanceRefuseSubmitWizard(models.TransientModel):
    _name= "attendance.refuse.submit.wizard"
    _description ="It would let employee refuse or submit the entries"
   
    edp_hr_timesheet_attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report','EDP Timesheet Attendance Id')
    
    employee_id = fields.Many2one('hr.employee', string="Employee", readonly=True,related='edp_hr_timesheet_attendance_report_id.employee_id')
    record_date = fields.Date(string="Date",related='edp_hr_timesheet_attendance_report_id.record_date')
    
    date_start_hh_mm = fields.Char(string='Actual Start',related='edp_hr_timesheet_attendance_report_id.date_start_hh_mm')
    date_end_hh_mm = fields.Char(string='Actual End',related='edp_hr_timesheet_attendance_report_id.date_end_hh_mm')
    
    notes = fields.Text(string='Notes',related='edp_hr_timesheet_attendance_report_id.notes') 
    note_ids = fields.One2many(related='edp_hr_timesheet_attendance_report_id.note_ids')
    attendance_hours = fields.Float("Attendance Hours",related='edp_hr_timesheet_attendance_report_id.attendance_hours')
    hr_attendance_ids = fields.One2many('hr.attendance','edp_hr_timesheet_attendance_report_id',related='edp_hr_timesheet_attendance_report_id.hr_attendance_ids')
    
    not_approved_ids_count = fields.Integer(string='Draft Count',compute='_compute_not_approved_ids_count')
    
    total_worked_hours = fields.Float(string="Total Worked Hours", compute="_compute_total_worked_hours")
    
    extra_worked_hours = fields.Float(string="Extra Worked Hours", compute="_compute_extra_worked_hours")
    
            
    @api.depends('date_start_hh_mm', 'date_end_hh_mm', 'edp_hr_timesheet_attendance_report_id.planned_date_start_time_hh_mm', 'edp_hr_timesheet_attendance_report_id.planned_date_end_time_hh_mm')
    def _compute_extra_worked_hours(self):
        dt_format = "%H:%M"
        break_duration = 0.5  # 30 mins

        def round_to_nearest_15(dt_obj, direction='up'):
            minute = dt_obj.minute
            if direction == 'up':
                add_minutes = (15 - minute % 15) % 15
                return dt_obj + timedelta(minutes=add_minutes)
            elif direction == 'down':
                sub_minutes = minute % 15
                return dt_obj - timedelta(minutes=sub_minutes)
            return dt_obj

        def to_dt(time_str):
            if not time_str or not isinstance(time_str, str):
                return datetime.strptime("00:00", dt_format)
            return datetime.strptime(time_str.strip(), dt_format)

        for record in self:
            actual_start = to_dt(record.date_start_hh_mm)
            actual_end = to_dt(record.date_end_hh_mm)
            shift_start = to_dt(record.edp_hr_timesheet_attendance_report_id.planned_date_start_time_hh_mm)
            shift_end = to_dt(record.edp_hr_timesheet_attendance_report_id.planned_date_end_time_hh_mm)

            # Apply rounding
            actual_start = round_to_nearest_15(actual_start, 'up')
            actual_end = round_to_nearest_15(actual_end, 'down')

            worked_duration = (actual_end - actual_start).total_seconds() / 3600.0 - break_duration
            worked_duration = max(0, round(worked_duration, 2))

            # Shift overlap (regular hours)
            overlap_start = max(actual_start, shift_start)
            overlap_end = min(actual_end, shift_end)
            regular_worked = (overlap_end - overlap_start).total_seconds() / 3600.0 - break_duration
            regular_worked = max(0, round(regular_worked, 2))

            # Extra = total worked - within-shift worked
            extra_hours = max(0, round(worked_duration - regular_worked, 2))

            # Set values
            record.extra_worked_hours = extra_hours
            record.total_worked_hours = record.attendance_hours +  record.extra_worked_hours

           
            
    
    
    
    @api.depends('hr_attendance_ids.worked_hours')
    def _compute_total_worked_hours(self):
        for record in self:
            record.total_worked_hours = sum(record.hr_attendance_ids.mapped('worked_hours'))


    @api.depends('hr_attendance_ids')
    def _compute_not_approved_ids_count(self):
        self.not_approved_ids_count = len(self.hr_attendance_ids.filtered(lambda x: x.state!='supervisor_approval')) 
    
    @api.model
    def default_get(self, fields):
        result = super(AttendanceRefuseSubmitWizard, self).default_get(fields)
        attendance_id = self.env.context['attendance_id']
        result['edp_hr_timesheet_attendance_report_id'] =self.env['hr.attendance'].browse(attendance_id).edp_hr_timesheet_attendance_report_id.id
        return result
    
    def action_submit(self):
        if self.edp_hr_timesheet_attendance_report_id.state != 'supervisor_approval':
            self.edp_hr_timesheet_attendance_report_id.state ='supervisor_approval'
        # for attendance in self.hr_attendance_ids:
        #     if attendance.state != 'supervisor_approval':
        #         attendance.state ='supervisor_approval'
        return {'type': 'ir.actions.act_window_close'}
    
    def action_refuse(self):
        action = {
            'name': 'Refuse Hours Request',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'target': 'new',
            'res_model' : 'attendance.refuse.wizard',
            'context' : {
                'edp_hr_timesheet_attendance_report_id' : self.edp_hr_timesheet_attendance_report_id.id 
            }
        }
        return action