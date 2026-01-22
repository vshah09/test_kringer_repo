from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import timedelta
from datetime import  datetime,timedelta,timezone
import pytz

class EmployeeWorkScreen(models.TransientModel):
    _name = 'employee.work.screen'

    user_id = fields.Many2one('res.users')
    name = fields.Char(string="Name",compute='_compute_name')
    employee_id = fields.Many2one('hr.employee')
    image_1920 = fields.Image(related='employee_id.image_1920')
    midnight_time = fields.Datetime('Mid Night Time')
    is_checked_in = fields.Boolean('Is check in',compute='_compute_is_checked_in') 
    is_review_hours = fields.Boolean('Review Hours',compute='_compute_is_review_hours')
    timer_start = fields.Datetime('Timer Start',compute='_compute_timer_start')
    timer_pause = fields.Datetime('Timer Pause',compute='_compute_timer_start')
    current_date = fields.Date('Current Date',default=fields.Date.context_today)
    description = fields.Html()
    is_general_employee = fields.Boolean('Is General Employee',compute='_compute_is_general_employee')
    check_in_button_visible = fields.Boolean('Is check in Button Visible',compute='_compute_is_check_in_button_visible',store=False)
    
    @api.depends('has_timer_today', 'is_checked_in','is_review_hours','is_general_employee')
    def _compute_is_check_in_button_visible(self):
        for rec in self:
            
            if rec.is_general_employee:
                
                if rec.has_timer_today and not rec.is_checked_in and  not rec.is_review_hours:
                    rec.check_in_button_visible = True
                else:
                    rec.check_in_button_visible = False
            else:
                
                if not rec.is_checked_in and  not rec.is_review_hours:
                    rec.check_in_button_visible = True
                else:
                    rec.check_in_button_visible = False 
                    
                          
                    
                
                
           

    
    

    def find_is_general_employee(self,employee_id):

      
        
         is_general_employee = False
         parent_name = employee_id.department_id.parent_id.name if employee_id.department_id.parent_id else ""
         if parent_name and "Assembly" in parent_name:
                is_general_employee = True
         if not employee_id:
            is_general_employee = False

         return is_general_employee
    def _compute_is_general_employee(self):
        for rec in self:
            is_general_employee = self.find_is_general_employee(rec.employee_id)

            rec.is_general_employee = is_general_employee

    def get_default_table(self):
       return '<table><thead class="weekdays"><tr><th>S</th><th>M</th><th>T</th><th>W<div>W</div></th><th>T<div>T</div></th><th>F<div>F</div></th><th>S<div>S</div></th><th>+<div>Total</div></th></tr></thead><tbody class="days">'+'<tr><td name=0>0</td><td name=0>0</td><td name=0>0</td><td name=0>0</td><td name=0>0</td><td name=0>0</td><td name=0>0</td><td>0</td></tr>'*5+'</tbody></table>'
    
    def action_select_task(self):
        # is_administrative_employee = bool(self.env.ref('edp_timesheet_attendance.administrative_task_category_group') in self.employee_id.user_id.groups_id)
        # is_general_employee = not bool(self.env.ref('essex_weld_eng.engineering_ews_employee') in self.employee_id.user_id.groups_id)

        # if is_administrative_employee:
        #     action = self.env["ir.actions.actions"]._for_xml_id("edp_timesheet_attendance.project_administrative_task")
        # elif is_general_employee:
        #     action = self.env["ir.actions.actions"]._for_xml_id("essex_weld_eng.project_shop_support_view_all_task_emp")
        # else:
        #     action = self.env["ir.actions.actions"]._for_xml_id("essex_weld_eng.project_employeaction_view_all_task_emp")
        action = self.env["ir.actions.actions"]._for_xml_id("edp_project.action_project_view_allTask")
        return action
    
    def action_select_station(self):

        action = self.env["ir.actions.actions"]._for_xml_id("mrp.mrp_workcenter_kanban_action")
        return action


    def check_current_user(self):
            for rec in self:
                if rec.user_id.id != self.env.user.id:
                    raise UserError("Can you please click on the check in/ check out tab on top of your screen to reload the page with accurate data.")
                
    def get_midnight_time(self,user_id,date_ref=fields.Datetime.now()):
        
        current_date = date_ref
        diff_seconds = -14400
        
        if user_id:
            user_tz = pytz.timezone(user_id.tz)
            user_time = datetime.now(tz=user_tz)
            diff_seconds=user_time.utcoffset().total_seconds()
        
        date = (current_date + timedelta(seconds=diff_seconds)).date() 
        year, day , month ,hour,minute = date.year ,  date.day , date.month, 0, 0
        time =  datetime(year,month,day,int(hour),int(minute)) - timedelta(seconds=diff_seconds)
        
        # self.midnight_time = time
        return time
    
    def _compute_timer_start(self):

        for rec in self:
            rec.check_current_user()
            midnight_time = rec.get_midnight_time(self.env.user.employee_id)
            rec.midnight_time =  midnight_time
            rec.current_date = fields.Date.context_today(self)
            if midnight_time:
                
                rec.timer_start = fields.Datetime.now() - timedelta(seconds=(fields.Datetime.now()-midnight_time).total_seconds())
                rec.timer_pause = False
            else:
                rec.timer_start = fields.Datetime.now()  
                rec.timer_pause = fields.Datetime.now()
    @api.model
    def default_get(self, default_fields):
        """ Override method for update default values """
        res = super(EmployeeWorkScreen, self).default_get(default_fields)
        res['user_id'] = self.env.user.id
        res['employee_id'] = self.env.user.employee_id.id
        res['midnight_time'] = self.get_midnight_time(self.env.user)
        res['timer_start'] = fields.Datetime.now() - timedelta(seconds=(fields.Datetime.now()-res['midnight_time']).total_seconds())
        res['is_checked_in'] = True if self.env['hr.attendance'].search([('employee_id','=',self.env.user.employee_id.id),('check_in','!=',False),('check_out','=',False)]) else False
        res['is_review_hours'] = self.get_is_review_hours(self.env.user.employee_id)
        res['has_timer_today'] = self.get_has_task_timer_started(self.env.user.employee_id)
        # res['description'] = self.get_html_table()
        if res['has_timer_today']:
            if res['is_checked_in']:
                self.action_check_in()
        if res['employee_id']:
            res['image_1920'] =  self.env.user.employee_id.image_1920
        res['description'] = self.get_html_table()
        res['is_general_employee'] = self.find_is_general_employee(self.env.user.employee_id)
        temp = self.new(res)
        temp._compute_is_check_in_button_visible()
        print("temp.check_in_button_visible",temp.check_in_button_visible)
        res['check_in_button_visible'] = temp.check_in_button_visible
        
        return res
    
    def get_html_table(self):
        user_id = self.env.user


        default_table = self.get_default_table()

        if user_id and user_id.employee_id:
            employee_id = user_id.employee_id
            today = datetime.today()

            # Find the next upcoming Saturday
            days_until_saturday = (5 - today.weekday()) % 7
            saturday = today + timedelta(days=days_until_saturday)

            # Calculate the date 34 days back from the upcoming Saturday to get the sunday
            days_back = 34
            sunday = saturday - timedelta(days=days_back) 

            start = sunday.date()
            stop = saturday.date()
            
            weeks = 5
            days = 7
            cal_matrix = [
               [ [0,0,'N/A'] for i in range(days)]  for i in range(weeks)
            ]


            code_dict = {
                'draft':1,
                'supervisor_approval':2,
                'hr_approval':3,
                'payroll_approval':4,
                'confirmed':5
            }

            state_dict = {
                'draft':'Not_Submitted',
                'supervisor_approval':'Supervisor_Approval',
                'hr_approval': 'Hr_Approval',
                'payroll_approval':'Payroll_Approval',
                'confirmed': 'Payroll_Confirmed'
            }

            attendance_ids = self.env['edp.hr.timesheet.attendance.report'].search([('employee_id','=',employee_id.id),('record_date','<=',stop),('record_date','>=',start)])
            
            for attendance in attendance_ids:
                index = (attendance.record_date-start).days
                row = index // 7
                col = index %7 
                cal_matrix[row][col] = [ attendance.attendance_hours , code_dict[attendance.state] ,  str(attendance.record_date) + '-' + state_dict[attendance.state]]

            actual_rows = ''

            for row in range(weeks):
                current_rows = ''
                sum_hours = 0  
                for col in range(days):
                    hour,code,tooltip = cal_matrix[row][col]
                    sum_hours += hour

                    if code!= 0 :
                        current_rows+=  f'<td name={code} class={tooltip}>{round(hour,2)}</td>'
                    else:
                        current_rows+=  f'<td name={code} class={tooltip}></td>'
                current_rows += f'<td>{round(sum_hours,2)}</td>'
                actual_rows = ('<tr>' + current_rows + '</tr>') + actual_rows
                current_rows = ''
                sum_hours = 0  

            header = '<table><thead class="weekdays"><tr><th>S</th><th>M</th><th>T</th><th>W<div>W</div></th><th>T<div>T</div></th><th>F<div>F</div></th><th>S<div>S</div></th><th>+<div>Total</div></th></tr></thead><tbody class="days">'  
            body = actual_rows
            footer  = '</tbody></table>'

            return header + body + footer

        return default_table
        

    def _compute_name(self):
        for rec in self:
            name = 'PUNCH CLOCK'
            # if rec.employee_id:
            #     name = rec.employee_id.display_name + ' ' + name
            rec.name = name
            
    has_timer_today = fields.Boolean(
        compute="_compute_has_timer_today",
        store=False
    )

    def _compute_has_timer_today(self):
        
        for emp in self:
             emp.has_timer_today = emp.get_has_task_timer_started(emp.employee_id)
            
    def get_has_task_timer_started(self,employee_id):
            today = fields.Date.today()
        
            if employee_id:
                has_workorder = bool(self.env['mrp.workcenter.productivity'].search_count([
                    ('employee_id', '=', employee_id.id),
                    ('date_start', '>=', today),
                ]))
                
                
                has_timer_today = has_workorder
               
                
                # find_record = self.env['hr.attendance'].search([('employee_id','=',self.employee_id.id),('check_out','!=',False),('record_date','=',today)])
                # print("Find Record",find_record)
                
                # if find_record:
                #     has_timer_today = False
                
                # Get the last attendance for today
                last_attendance = self.env['hr.attendance'].search(
                    [('employee_id', '=', employee_id.id),
                    ('check_in', '>=', fields.Datetime.to_string(datetime.combine(today, datetime.min.time())))],
                    order="check_in desc",
                    limit=1
                )

                if last_attendance and last_attendance.check_out:
                    # Already checked out → no active timer
                    return False
                
                
                
                return has_timer_today
                
            else : 
                return False
            
           
        

    def _compute_is_checked_in(self):
        for rec in self:
            is_checked_in = False

            if rec.employee_id:
                find_record = self.env['hr.attendance'].search([('employee_id','=',rec.employee_id.id),('check_in','!=',False),('check_out','=',False)])

                if find_record:
                    is_checked_in = True 
            rec.is_checked_in = is_checked_in
            
            employee = self.env.user.employee_id
           

    def get_is_review_hours(self,employee_id):

        if employee_id:
            last_attendance_record = self.env['hr.attendance'].search([('employee_id','=',employee_id.id)],order='check_in desc',limit=1)
            is_review_hours = False
            if last_attendance_record:
                if last_attendance_record.check_out:
                    if last_attendance_record.edp_hr_timesheet_attendance_report_id.state == 'draft':
                        is_review_hours = True

                    else:
                        if any(hr_attendance_id.state == 'draft' for hr_attendance_id in last_attendance_record.edp_hr_timesheet_attendance_report_id.hr_attendance_ids):
                            is_review_hours = True
            return is_review_hours
        else:
            return False

    def _compute_is_review_hours(self):
        for rec in self:
            rec.is_review_hours = self.get_is_review_hours(rec.employee_id)

    def action_check_in(self):
        for rec in self:
            if rec.is_checked_in:
                continue 
            else:
                if rec.employee_id:
                    rec.env['hr.attendance'].create({
                        'employee_id': rec.employee_id.id,
                        'check_in': fields.Datetime.now()
                    })

    def action_check_out(self):
        for rec in self:
            # rec.workcenter_id = False
            if not rec.is_checked_in:
                continue 
            else:
                print("Check Out")
                if rec.employee_id:
                    find_record = self.env['hr.attendance'].search([('employee_id','=',rec.employee_id.id),('check_in','!=',False),('check_out','=',False)])

                    if find_record:
                        find_record.write({
                            'check_out' : fields.Datetime.now()
                        })
                   

            return rec.action_review_hours()
        
    def action_review_hours(self):
        return {
            'name': _('Review Hours'),
            'view_mode': 'form',
            'res_model': 'attendance.refuse.submit.wizard',
            'context': {
                'attendance_id': self.env['hr.attendance'].search([('employee_id','=',self.employee_id.id)],order='check_in desc',limit=1).id
            },
            'type': 'ir.actions.act_window',
            'target': 'new',
        }