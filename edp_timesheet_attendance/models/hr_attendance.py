from odoo import models, fields, api, exceptions, _
from odoo.exceptions import ValidationError,UserError
from datetime import datetime, timedelta
from odoo.http import request
from odoo.addons.bus.websocket import wsrequest
import socket
import ipaddress





CUTOFF_HOUR = 9 # Canadian Time is GMT-4 so 9:00 GMT would be 5:00 Local Time (Stamps are in GMT)

class HrAttendance(models.Model):
    _name = 'hr.attendance'
    _inherit = ['hr.attendance','mail.thread', 'mail.activity.mixin']
    _description = "hr.attendance"


    _description = "This module will add label and other button in attendance form"
    edp_hr_timesheet_attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report','EDP Timesheet Attendance Id')
    planning_slot_id = fields.Many2one('planning.slot', string='Planning Slot')
    notes = fields.Text(string='Notes')
    record_date = fields.Date(string="Date")
    boolean_notes = fields.Boolean(string='Any Notes?',default=False)    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('supervisor_approval', 'Supervisor Approval'),
        ('hr_approval', 'HR Approval'),
        ('payroll_approval', 'PayRoll Approval'),
        ('confirmed', 'PayRoll Confirmed')  # Changed the last state name to 'confirmed'
    ], string='State', default='draft',tracking=True)

    def check_authorization(self,display_message=False):
        if (self.env.user.id not in self.employee_id.timesheet_approver_ids.ids) and (not self.env.user.has_group('edp_timesheet_attendance.group_approve_timesheet_all_user')): 
            if display_message:
                raise ValidationError(_("You do not have an access rights to modify the record"))
            return False 
        else:
            return True

    def action_supervisor_approval(self,display_message=True):
        for rec in self:
            if rec.check_authorization(display_message):
                rec.state = 'supervisor_approval'
                rec._onchange_state()
            else:
                return 
    def action_hr_approval(self,display_message=True):
        for rec in self:
            if rec.check_authorization(display_message):
                rec.state = 'hr_approval'
                rec._onchange_state()
            else:
                return
    def action_payroll_approval(self,display_message=True):
        for rec in self:
            if rec.check_authorization(display_message):
                rec.state = 'payroll_approval'
                rec._onchange_state()
            else:
                return
    def action_confirm(self,display_message=True):
        for rec in self:
            if rec.check_authorization(display_message):
                rec.state = 'confirmed'
                rec._onchange_state()
            else:
                return 

    def action_back(self,display_message=True):
        for attendance in self:
            if attendance.check_authorization(display_message):
                if attendance.state == 'hr_approval':
                    attendance.state = 'supervisor_approval'
                elif attendance.state == 'payroll_approval':
                    attendance.state = 'hr_approval'
                elif attendance.state == 'confirmed':
                    attendance.state = 'payroll_approval'
                elif attendance.state == 'supervisor_approval':
                    attendance.state = 'draft'
                else:
                    print("Something is wrong with current state")
            else:
                return    
    
    # @api.onchange('state')
    def _onchange_state(self):
        for rec in self:
           rec.edp_hr_timesheet_attendance_report_id.update_state()

    def create_timesheet_attendance(self):
        attendance_ids = self.env['hr.attendance'].search([])
        for rec in attendance_ids:
            rec.calculate_timesheet_attendance_id()
        
        timesheet_ids = self.env['account.analytic.line'].search([])
        for rec in timesheet_ids:
            rec.calculate_timesheet_attendance_id()


    def find_date(self):
        for rec in self:
            current_timestamp = rec.check_in 

            # Find within the 24 hours window of the current timestamp +12 hours and -12 hours 

            prev_timestamp = current_timestamp - timedelta(hours=12)
            next_timestamp = current_timestamp + timedelta(hours=12)

            planning_slots = self.env['planning.slot'].search([('employee_id','=',rec.employee_id.id),('end_datetime','>=',prev_timestamp),('start_datetime','<=',next_timestamp)])
            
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
            if not rec.edp_hr_timesheet_attendance_report_id:
                day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

                temp_check_in = rec.check_in - timedelta(hours=day_light_saving_constant_parameter)
                date =  temp_check_in.date()
                planning_slot_date = rec.find_date()
                # if rec.check_in.hour<int(self.env.company.morning_hour_selection)+4:
                #     date -= timedelta(days=1)
                if not planning_slot_date:
                
                    if int(self.env.company.morning_hour_selection)-2<=temp_check_in.hour:
                        
                        if rec.employee_id.shift_selection:

                            if rec.employee_id.shift_selection != 'morning':

                                # Vitrag write this Line
                                # date = rec.check_in.date() - timedelta(days=1)

                                 # Jinal  write this Line

                                date = rec.check_in.date()

                                # print( rec.check_in.date())

                            # elif rec.employee_id.shift_selection == 'night':
                            #     date = rec.check_in.date()
                    
                    if 0<= temp_check_in.hour < int(self.env.company.morning_hour_selection)-2:
                        # Vitrag write this Line
                        # date = date - timedelta(days=1)
                        # Jinal  write this Line
                        date = date

                     
                existing_record = self.env['edp.hr.timesheet.attendance.report'].search([('employee_id','=',rec.employee_id.id),('record_date','=',date)],limit=1)
                if existing_record:
                    rec.edp_hr_timesheet_attendance_report_id = existing_record.id
                    rec.edp_hr_timesheet_attendance_report_id.date_stop = rec.check_out
                    if not rec.edp_hr_timesheet_attendance_report_id.planning_slot_id:
                        rec.edp_hr_timesheet_attendance_report_id.planning_slot_id = rec.planning_slot_id.id
                else:
                    res = self.env['edp.hr.timesheet.attendance.report'].create({
                        'employee_id':rec.employee_id.id,
                        'record_date':date,
                        'planning_slot_id':rec.planning_slot_id.id,
                    })
                    
                    
                    rec.edp_hr_timesheet_attendance_report_id = res.id
                    res._compute_shift_selection()
                    if not res.planning_slot_id:
                        res.create_and_assign_planning_slot_id()
                rec.record_date = date 
            # rec.edp_hr_timesheet_attendance_report_id._compute_attendance_hours()
            # rec.edp_hr_timesheet_attendance_report_id.update_time()
            # rec.edp_hr_timesheet_attendance_report_id._compute_shift_selection()
            rec.edp_hr_timesheet_attendance_report_id.update_state()

    @api.model_create_multi
    def create(self,vals_list):
        
        records = super(HrAttendance,self).create(vals_list)
        for rec in records:
            public_ip = self.get_public_ip()

            
            
            

            
            allowed_ip = self.env['ir.config_parameter'].sudo().get_param('allowed_ip_address', '72.38.233.58')

            if public_ip not in allowed_ip and not self.env.user.has_groups('base.group_erp_manager,base_user_role.group_hr'):
                raise exceptions.ValidationError("You can only check-in/out from the Kringer office"+public_ip)



            rec.calculate_timesheet_attendance_id()
        return records
    
    @api.model
    def default_get(self, default_fields):
        res = super(HrAttendance, self).default_get(default_fields)
        return res
    # @api.model_create_multi
    # def create(self, vals):
    #     orders = super().create(vals)

    def stop_running_workorder_timers(self):
        domain = [('user_id', '=', self.env.user.id), ('date_end', '=', False)]
        
        poductivity_ids = self.env['mrp.workcenter.productivity'].search(domain, limit=None)
        if poductivity_ids:
            poductivity_ids._close()
    
    def write(self,vals):
        # if self.env.user.id not in self.employee_id.timesheet_approver_ids.ids: 
        #     return

        res = super(HrAttendance,self).write(vals)
        for rec in self:
            # rec.edp_hr_timesheet_attendance_report_id = False
            # rec.calculate_timesheet_attendance_id()
            # if 'state' in vals: 
            #     rec.edp_hr_timesheet_attendance_report_id.update_state()
            public_ip = self.get_public_ip()

        
            allowed_ip = self.env['ir.config_parameter'].sudo().get_param('allowed_ip_address', '72.38.233.58')

            if public_ip not in allowed_ip and not self.env.user.has_groups('base.group_erp_manager,base_user_role.group_hr'):
              raise exceptions.ValidationError("You can only check-in/out from the Kringer office "+public_ip)

            if 'check_out' in vals:
                # rec.edp_hr_timesheet_attendance_report_id._compute_attendance_hours()
                rec.stop_running_workorder_timers()
                rec.edp_hr_timesheet_attendance_report_id.update_time()

            if 'check_in' in vals:
                # id_in_parent = rec.edp_hr_timesheet_attendance_report_id.hr_attendance_ids.filtered(lambda r: r.id == rec.id)
                # id_in_parent.unlink()
                if rec.edp_hr_timesheet_attendance_report_id and rec.check_in.hour<int(self.env.company.morning_hour_selection)+4: 
                    edp_hr_timesheet_attendance_report_id = rec.edp_hr_timesheet_attendance_report_id
                    rec.edp_hr_timesheet_attendance_report_id = False 

                    if len(edp_hr_timesheet_attendance_report_id.hr_attendance_ids)==0:
                        # edp_hr_timesheet_attendance_report_id.unlink()
                        print("Should be deleted or flagged")
                    else:
                        # edp_hr_timesheet_attendance_report_id._compute_attendance_hours()
                        edp_hr_timesheet_attendance_report_id.update_time()

                    rec.calculate_timesheet_attendance_id()
            if 'record_date' in vals:
                print("record_date is changed")
                # rec.update_edp_hr_timesheet_attendance_report_id()
                print("everything is fine")
        # if 'params' in self.env.context:
        #     del self.env.context['params']
        return res
    
    def action_open_attendance_timesheet_report_form(self):
        for rec in self:
            return {
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'edp.hr.timesheet.attendance.report',
                'res_id': self.edp_hr_timesheet_attendance_report_id.id,
                'view_id': self.env.ref('edp_timesheet_attendance.view_edp_hr_timesheet_attendance_report_form').id,
                'target': 'current',
            }
    def action_view_planning(self):
        for rec in self:
            return {
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'planning.slot',
                'res_id': rec.planning_slot_id.id,
                'view_id': self.env.ref('planning.planning_view_form').id,
                'target': 'current',
            }

    

    def trim_timestamp(self,timestamp):
        day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

        return timestamp - timedelta(hours=day_light_saving_constant_parameter)
        
    @api.onchange('record_date')
    def _onchange_record_date(self):
        for rec in self:
            if not rec.record_date:
                return
            if rec.edp_hr_timesheet_attendance_report_id:
                check_in =  rec.trim_timestamp(rec.check_in)
                date1 = rec.check_in.date()
                date2 = rec.check_in.date()

                day = (check_in.date()-rec.record_date).days 

                if abs(day)>1:
                    raise ValidationError(_("Date you were trying to assign is not valid. The date must be on the same day as the check in date, or the previous date based on the check in time. The possible value for the date is :"+str(check_in)))

    
    @api.depends('record_date')
    def update_edp_hr_timesheet_attendance_report_id(self):
        for rec in self:
            if rec.edp_hr_timesheet_attendance_report_id:
                currend_report_id = rec.edp_hr_timesheet_attendance_report_id
                if rec.edp_hr_timesheet_attendance_report_id.record_date!= rec.record_date:
                    rec.edp_hr_timesheet_attendance_report_id = False
                    
                    
                    new_report_id = self.env['edp.hr.timesheet.attendance.report'].search([('employee_id','=',rec.employee_id.id),('record_date','=',rec.record_date)],limit=1)
                    if new_report_id:
                        rec.edp_hr_timesheet_attendance_report_id = new_report_id
                    else:
                        res = self.env['edp.hr.timesheet.attendance.report'].create({
                            'employee_id':rec.employee_id.id,
                            'record_date':rec.record_date
                        })
                        rec.edp_hr_timesheet_attendance_report_id = res.id
                    
                    # rec.edp_hr_timesheet_attendance_report_id._compute_attendance_hours()
                    rec.edp_hr_timesheet_attendance_report_id.update_time()
                    
                    currend_report_id._compute_shift_selection()
                    # currend_report_id._compute_attendance_hours()
                    currend_report_id.update_time()
                    # if len(currend_report_id.hr_attendance_ids)==0 and len(currend_report_id.timesheet_ids)==0:
                    #     # currend_report_id.unlink()
                    #     currend_report_id.needs_to_be_checked = True
    


    


    def get_public_ip(self):

       
            try:

                ip_address = request.httprequest.environ['REMOTE_ADDR']
                

             
                return ip_address
            except request.RequestException as e:
                   print(f"Error getting public IP address: {e}")
                   return None
           
           
        # try:
        #     # Use a public service to get the public IP address
        #     response = requests.get('https://api64.ipify.org?format=json')
        #     print(response)
        #     data = response.json()

        #     public_ip = data['ip']
        #     return public_ip
        # except requests.RequestException as e:
        #     print(f"Error getting public IP address: {e}")
        #     return None

