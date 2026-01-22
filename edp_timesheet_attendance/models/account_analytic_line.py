from odoo import api, fields, models, tools
from datetime import datetime, timedelta

class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    edp_hr_timesheet_attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report','EDP Timesheet Attendance Id')
    planning_slot_id = fields.Many2one('planning.slot', string='Planning Slot')
    started_work_time = fields.Datetime(string='Started Work Time', readonly=True)

    def find_date(self):
        for rec in self:
            current_timestamp = rec.started_work_time 
            # Find within the 24 hours window of the current timestamp +12 hours and -12 hours 

            prev_timestamp = current_timestamp - timedelta(hours=14)
            next_timestamp = current_timestamp + timedelta(hours=14)

            planning_slots = self.env['planning.slot'].search([('employee_id','=',rec.employee_id.id),('end_datetime','>=',prev_timestamp),('start_datetime','<=',next_timestamp)])
            print(planning_slots)
            if not planning_slots:
                rec.planning_slot_id = False
                return False

            if len(planning_slots) == 1:
                rec.planning_slot_id = planning_slots[0].id
                return planning_slots[0].start_datetime.date()
            else:
                store_diff = []
                for planning_slot in planning_slots:
                    store_diff.append(abs(planning_slot.start_datetime.hour - current_timestamp.hour))

                if store_diff[0] > store_diff[1]:
                    rec.planning_slot_id = planning_slots[1].id
                    return planning_slots[1].start_datetime.date()
                else:
                    rec.planning_slot_id = planning_slots[0].id
                    return planning_slots[0].start_datetime.date()

    def calculate_timesheet_attendance_id(self):
        for rec in self:
            if not rec.started_work_time:
                rec.started_work_time = rec.create_date - timedelta(hours=int(rec.unit_amount))
            if not rec.edp_hr_timesheet_attendance_report_id:
                date =  rec.started_work_time.date()
                planning_slot_date = rec.find_date()

                if int(self.env.company.morning_hour_selection)<=rec.started_work_time.hour<int(self.env.company.morning_hour_selection)+6:
                    if planning_slot_date:
                        date = planning_slot_date 
                    else:
                        if rec.employee_id.shift_selection:
                            if rec.employee_id.shift_selection == 'night':
                                date = rec.started_work_time.date() - timedelta(days=1)
                        else:
                            date = rec.started_work_time.date()
                if 0<= rec.started_work_time.hour < int(self.env.company.morning_hour_selection):
                    date = date - timedelta(days=1)

                existing_record = self.env['edp.hr.timesheet.attendance.report'].search([('employee_id','=',rec.employee_id.id),('record_date','=',date)],limit=1)
                if existing_record:
                    rec.edp_hr_timesheet_attendance_report_id = existing_record.id
                else:
                    res = self.env['edp.hr.timesheet.attendance.report'].create({
                        'employee_id':rec.employee_id.id,
                        'record_date':date
                    })
                    rec.edp_hr_timesheet_attendance_report_id = res.id
            rec.edp_hr_timesheet_attendance_report_id._compute_timesheet_hours()
            rec.edp_hr_timesheet_attendance_report_id._compute_shift_selection()

    @api.model_create_multi
    def create(self,vals_list):
        records = super(AccountAnalyticLine,self).create(vals_list)
        for rec in records:

            if not rec.holiday_id and rec.display_name != "Internal - Time Off" and not rec.global_leave_id:
        
                if rec.create_date == rec.write_date:
                    rec.started_work_time = rec.create_date - timedelta(hours=int(rec.unit_amount))
                else:
                    rec.started_work_time = rec.write_date - timedelta(hours=int(rec.unit_amount)) 
                rec.calculate_timesheet_attendance_id()
        return records
    
    # @api.model_create_multi
    # def create(self, vals):
    #     orders = super().create(vals)
    
    # def write(self,vals):
    #     res = super(AccountAnalyticLine,self).write(vals)
    #     for rec in self:
    #         rec.edp_hr_timesheet_attendance_report_id._compute_timesheet_hours()
    #     return res
    
    @api.model
    def default_get(self, default_fields):
        res = super(AccountAnalyticLine, self).default_get(default_fields)
        context = self.env.context

        params = context.get('params')
        if params and params.get('model') == 'edp.hr.timesheet.attendance.report':
            report_id = self.env['edp.hr.timesheet.attendance.report'].browse(params.get('id'))
            res.update({
                'employee_id': report_id.employee_id.id,
                'date': report_id.record_date,
                'planning_slot_id': report_id.planning_slot_id.id,
            })

        return res