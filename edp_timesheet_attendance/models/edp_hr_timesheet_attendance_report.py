from odoo import api, fields, models, tools , _
from odoo.exceptions import ValidationError, RedirectWarning,AccessDenied
from datetime import  datetime,timedelta
import warnings
from werkzeug.utils import redirect
import json
from math import floor

class EdpTimesheetAttendance(models.Model):
    _name = 'edp.hr.timesheet.attendance.report' 
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "edp.hr.timesheet.attendance.report"


    name = fields.Char('name',compute="_compute_name",store=True)
    #Basic Fields
    employee_id = fields.Many2one('hr.employee', string="Employee", readonly=True)
    emp_id = fields.Char(string='Emp ID',related='employee_id.employee_id_custom',store=True)
    timesheet_approver_ids = fields.Many2many('res.users', string='Timesheet', related='employee_id.timesheet_approver_ids',
                                              help='Select the user responsible for approving "Timesheet" of this employee.\n,Also the approval is done by a User: Approve all timesheets (as determined in the users technical settings).')
    attendance_hours = fields.Float("Attendance Hours",compute='_compute_attendance_hours',store=True)  
    timesheet_hours = fields.Float("Timesheet Hours",compute='_compute_timesheet_hours',store=True)
    hours_difference = fields.Float("Hours Difference",compute='_compute_hours_difference',store=True)
    efficiency = fields.Float("Efficiency")
    
    record_date = fields.Date(string="Date")
    date_start = fields.Datetime(string="Start Time",compute='_compute_date_start',store=True)
    date_stop = fields.Datetime(string="End Time",compute='_compute_date_stop',store=True)
    year = fields.Integer(string='Year', compute='_compute_year', store=True)

    hr_attendance_ids = fields.One2many('hr.attendance','edp_hr_timesheet_attendance_report_id',tracking=True)
    timesheet_ids = fields.One2many('account.analytic.line','edp_hr_timesheet_attendance_report_id',tracking=True)
    hr_workorder_ids = fields.One2many('mrp.workcenter.productivity', compute='_compute_current_work_orders', string='Work Orders',tracking=True)
    workorder_hours = fields.Float("Workorder Hours",compute='_compute_workorders_hours',store=True)


    
    note_ids = fields.One2many('edp.attendance.notes','edp_hr_timesheet_attendance_report_id',tracking=True)
    notes = fields.Text(string='Notes',tracking=True)
    json_dumps_notes = fields.Char(string='Json Dumps',compute='_compute_json_dumps_notes',store=True)

    regular_hours = fields.Float(string="Regular Hours", compute='_compute_regular_and_overtime_hours', store=True)
    overtime_hours = fields.Float(string="Overtime Hours", compute='_compute_regular_and_overtime_hours', store=True)
    
    confirmed_regular_hours = fields.Float(string="Confirmed Regular Hours",default=0)
    confirmed_overtime_hours = fields.Float(string="Confirmed Overtime Hours",default=0)
    
    attendance_count = fields.Float(compute='_compute_attendance_count', string='Delivery Count',store=True)
    timesheet_count = fields.Float(compute='_compute_timesheet_count', string='Delivery Count',store=True)
    
    needs_to_be_checked = fields.Boolean(string='Needs to be checked', compute='_compute_needs_to_be_checked',store=True)
    no_attendance = fields.Boolean(string='No Attendance', compute='_compute_no_attendance',store=True)
    no_timesheet = fields.Boolean(string='No Timesheet', compute='_compute_no_timesheet',store=True)  
    
    system_punched_out = fields.Boolean(string='System Punched Out')
    # late_start = fields.Boolean(string='Late Start',readonly=True)
    # early_start = fields.Boolean(string='Early Start',readonly=True)

    # late_early_start_flag = fields.Boolean(string='Needs to be checked', compute='_compute_late_early_start_flag',store=True)
    got_late_early_start_flag_approval = fields.Boolean(string='Late/Early Start Approval',readonly=False,default=False)
    got_late_early_end_flag_approval = fields.Boolean(string='Late Finish Approval',readonly=False,default=False)


    planning_slot_id = fields.Many2one('planning.slot', string='Planning Slot')  
    planned_date_start_time = fields.Datetime(string='Planned Start Time', compute='_compute_planned_date_start_time', store=True)
    planned_date_end_time = fields.Datetime(string='Planned End Time', compute='_compute_planned_date_end_time', store=True)
    
    date_start_hh_mm = fields.Char(string='Actual Start',compute='_compute_date_start_hh_mm',store=True)
    date_end_hh_mm = fields.Char(string='Actual End',compute='_compute_date_end_hh_mm',store=True)
    planned_date_start_time_hh_mm = fields.Char(string='Actual Start',compute='_compute_planned_date_start_time_hh_mm',store=True)
    planned_date_end_time_hh_mm = fields.Char(string='Actual End',compute='_compute_planned_date_end_time_hh_mm',store=True)
    
    lunch_start_time_hh_mm = fields.Char(string='Lunch Start',compute='_compute_lunch_start_time_hh_mm',store=True)
    lunch_end_time_hh_mm = fields.Char(string='Lunch End',compute='_compute_lunch_end_time_hh_mm',store=True)


    transition_ids = fields.One2many('edp.hr.timesheet.attendance.transition', 'timesheet_attendance_id', string='Transitions')

    #selection fields
    day_of_week = fields.Selection(
        [('monday', 'Monday'),
         ('tuesday', 'Tuesday'),
         ('wednesday', 'Wednesday'),
         ('thursday', 'Thursday'),
         ('friday', 'Friday'),
         ('saturday', 'Saturday'),
         ('sunday', 'Sunday')],
        string='Day of the Week',
        compute='_compute_day_of_week',
        store=True
    )

    start_status = fields.Selection([
        ('early', 'Early start'),
        ('on_time', 'On Time'),
        ('late', 'Late Start'),
    ], string='Start Status', compute='_compute_start_status',store=True)

    end_status = fields.Selection([
        ('early', 'Early Finish'),
        ('on_time', 'On Time'),
        ('late', 'Late Finish'),
    ], string='End Status', compute='_compute_end_status',store=True)
    
    early_start_selection = fields.Selection([
        ('approved','O.T. Approved'),
        ('denied','O.T. Denied')
    ], readonly=True)

    late_start_selection = fields.Selection([
        ('approved','Excused'),
        ('denied','Not Excused')
    ], readonly=True)

    late_finish_selection = fields.Selection([
        ('approved','O.T. Approved'),
        ('denied','O.T. Denied')
    ], readonly=True)

    shift_selection = fields.Selection(
        [('morning', 'Morning'),
         ('mid', 'Mid'),
         ('night', 'Night')],
        string='Shift',
        # compute='_compute_shift_selection',
        store=True
    )
    week_number = fields.Selection(
        selection='_get_week_numbers',
        string='Week Number',
        compute='_compute_week_number',
        store=True
    )

    state = fields.Selection([
        ('draft', 'Draft'),
        ('supervisor_approval', 'Supervisor Approval'),
        ('hr_approval', 'HR Approval'),
        ('payroll_approval', 'PayRoll Approval'),
        ('confirmed', 'PayRoll Confirmed')  # Changed the last state name to 'confirmed'
    ], string='State', default='draft',tracking=True)
    
    is_general_employee = fields.Boolean('Is General Employee',compute='_compute_is_general_employee')
    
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
            is_general_employee = rec.find_is_general_employee(rec.employee_id)

            rec.is_general_employee = is_general_employee




    def _compute_current_work_orders(self):

        # print("Cumputing current work orders")
        # work_orders = self.env['mrp.workcenter.productivity'].search([
        #             # ('user_id', '=', self.employee_id.user_id.id),
        #             # ('date_start', '>=', start_datetime),
        #             # ('date_end', '<=', end_datetime)
        #         ])
        # self.hr_workorder_ids = [(6, 0, work_orders.ids)]
        for record in self:
            if record.employee_id and record.record_date:
                 # Get the start and end datetime objects for the specified date
                start_datetime = datetime.combine(record.record_date, datetime.min.time())
                end_datetime = datetime.combine(record.record_date, datetime.max.time())
                
                # Search for work orders with user_id and date_start within the specified date range
                work_orders = self.env['mrp.workcenter.productivity'].search([
                    ('user_id', '=', record.employee_id.user_id.id),
                    ('date_start', '>=', start_datetime),
                    ('date_start', '<=', end_datetime),
                ])
                record.hr_workorder_ids = [(6, 0, work_orders.ids)]
                record._compute_workorders_hours()
            else:
                record.hr_workorder_ids = False
                
                
    def check_supervisor_authorization(self):
        group_hr_attendance_supervisor = ((self.env.user.id in self.timesheet_approver_ids.ids) and self.env.user.has_group('edp_timesheet_attendance.group_hr_attendance_supervisor'))
        hr_permission = self.env.user.has_group('edp_timesheet_attendance.group_hr_hr_access')
        permission = group_hr_attendance_supervisor or hr_permission
        return permission

    def check_accounting_authorization(self):
        # hr_permission = self.env.user.has_group('edp_timesheet_attendance.group_hr_hr_access')
        accounting_permission = self.env.user.has_group('edp_timesheet_attendance.group_hr_accounting_access')
        return accounting_permission
    
    def check_hr_authorization(self):
        hr_permission = self.env.user.has_group('edp_timesheet_attendance.group_hr_hr_access')
        return hr_permission

                
    def check_back_authorization(self,display_message=False):

        if self.state in ['supervisor_approval','hr_approval']:
            
            if not self.check_supervisor_authorization():
                if display_message:
                    raise ValidationError(_('You do not have permission to modify this record.'))
                return False 

            return True
        
        if self.state in ['payroll_approval']:
            if not self.check_hr_authorization():
                if display_message:
                    raise ValidationError(_('You do not have permission to modify this record.'))
                return False 

            return True

        if self.state == 'confirmed':
            if not self.check_accounting_authorization():
                if display_message:
                    raise ValidationError(_('You do not have permission to modify this record.'))
                return False
            return True 
        
        return False

    def check_authorization(self,display_message=False):
        """
        The function checks if the user has authorization to modify a record and raises an error message if
        not.
        
        :param display_message: A boolean parameter that determines whether or not to display an error
        message when the user does not have authorization. If set to True, an error message will be
        displayed. If set to False, no error message will be displayed, defaults to False (optional)
        :return: a boolean value. If the user does not have the necessary access rights, it returns False.
        Otherwise, it returns True.
        """
        if (self.env.user.id not in self.timesheet_approver_ids.ids) and (not self.env.user.has_group('edp_timesheet_attendance.group_approve_timesheet_all_user')):
            if display_message:
                raise ValidationError(_('You do not have permission to modify this record.'))
            return False 
        
        if len(self.hr_attendance_ids.filtered(lambda l:l.check_out==False)) >0:
            if display_message:
                raise ValidationError(_('User has not checked out. The operation for approval can not be completed.'))
            return False
       
        # if self.is_general_employee:
        #     if (self.timesheet_hours + self.workorder_hours) < self.attendance_hours:            
        #         if display_message:
        #             raise ValidationError(_('Please report timesheet to submit. Timesheet hours should be equal or more than Attendance hours.'))
        #         return False
        
        
        if self.is_general_employee:
            # Get today's date
            today = fields.Date.today()
            
            # Get Monday of current week
            start_of_week = today - timedelta(days=today.weekday())

            # Assuming self.date represents the record's relevant date (like attendance/timesheet date)
            if self.record_date >= start_of_week:  
                one_min_allowance = 1/60 #1 min attendance allowance
                if (self.timesheet_hours + self.workorder_hours + one_min_allowance) < self.attendance_hours:            
                    if display_message:
                        raise ValidationError(_('Please report timesheet to submit.workorder Hours should be equal or more than Attendance hours.'))
                    return False
        return True
    
    @api.depends('hr_attendance_ids')
    def update_time(self):
        """
        The function `update_time` updates the `date_start` and `date_stop` fields based on the check-in and
        check-out times of the attendance records.
        """
        for rec in self:
            rec._compute_date_start()
            rec._compute_date_stop()
            # rec.action_punch_out_timesheet_record()
        return
        for rec in self:
            flag = True
            if rec.hr_attendance_ids:
                date_start = rec.hr_attendance_ids[0].check_in
                date_stop = False
                if isinstance(rec.hr_attendance_ids[0].check_out,bool)!=True: 
                    date_stop = rec.hr_attendance_ids[0].check_out 
                for attendance in rec.hr_attendance_ids:
                    if attendance.check_out == False:
                        flag = False
                    date_start = min(date_start,attendance.check_in)
                    if isinstance(attendance.check_out,bool)!=True:
                        if date_stop == False:
                            date_stop = attendance.check_out
                        else:
                            date_stop = max(date_stop,attendance.check_out)
                rec.date_start = date_start 
                rec.date_stop = date_stop if flag else False
            else:
                rec.date_start = False
                rec.date_stop = False

    def update_child_state(self):
        """
        The function updates the state of child records based on the state of the parent record.
        """
        for rec in self:
            state_index = { 'draft' : 1, 'supervisor_approval':2 ,'hr_approval':3,'payroll_approval':4, 'confirmed':5}
            get_state = {1: 'draft' ,2: 'supervisor_approval' ,3:'hr_approval',4:'payroll_approval',5:'confirmed'}
            try:
                current_state_index = state_index[rec.state]
                update_attendance_child = []
                for attendance in rec.hr_attendance_ids:
                    if state_index[attendance.state] < current_state_index:
                        update_attendance_child.append(attendance)
                for child in update_attendance_child:
                    child.state = rec.state 
            except:
                continue
    def update_state(self):
        """
        The function `update_state` updates the state of a record based on the minimum state index of
        its associated attendance records.
        """
        for rec in self:
            state_index = { 'draft' : 1, 'supervisor_approval':2 ,'hr_approval':3,'payroll_approval':4, 'confirmed':5}
            get_state = {1: 'draft' ,2: 'supervisor_approval' ,3:'hr_approval',4:'payroll_approval',5:'confirmed'}
            minimum_state_index = state_index[rec.hr_attendance_ids[0].state]
            for attendance in rec.hr_attendance_ids:
                minimum_state_index = min(minimum_state_index,state_index[attendance.state])
            rec.state =  get_state[minimum_state_index]
    
    def find_week_and_year(self,passed_date,sunday_flag=True):
        # Convert input string to a datetime object
        for rec in self:
            if passed_date:
                # it returns the index of the date based on day of the week (monday 0 sunday 6)
                days = passed_date.weekday()

                # for canada and usa this flag would be on so it will say sunday is 1 more day fat
                if sunday_flag:
                    days +=1 
                days %= 7

                # here based on the days we get, we try to find closed monday for mexico sunday for usa / canada 
                sunday_monday = passed_date - timedelta(days=days)

                # it will give the value of the time tuple of the given day from which the week starts
                t = sunday_monday.timetuple()

                # we will obtain the week number by counting which nth sunday/monday is it 
                week_number = (t.tm_yday//7)+1

                # the year for that would be same 
                year =  sunday_monday.year 

                # for case of the week which started last year the date and days will be based on the week starts.
                return week_number,year

    
    @api.depends('attendance_hours', 'day_of_week', 'week_number')
    def _compute_regular_and_overtime_hours(self):
        """
        The function calculates regular and overtime hours for each day based on cumulative hours for
        the week.
        """
        for record in self:
            if record.week_number == False:
                continue
            regular_hours = 0
            overtime_hours = 0
            # Calculate cumulative hours for the week up to the current day
            week_records = self.env['edp.hr.timesheet.attendance.report'].search([('employee_id','=',record.employee_id.id),('week_number','=',record.week_number),('year','=',record.year)])
            day_dict = { 'monday': 1,'tuesday':2 , 'wednesday':3 , 'thursday' : 4 , 'friday':5 ,'saturday' : 6 ,'sunday':7}
            current_index = day_dict[record.day_of_week]
            cumulative_hours = 0 
            update_other_days = [] 
            for day_record in week_records:
                if day_dict[day_record.day_of_week] <=  current_index:
                    cumulative_hours += day_record.attendance_hours
                else:
                    update_other_days.append(day_record)

            # Check if cumulative hours exceed 44 for regular hours
            if cumulative_hours <= 44:
                regular_hours = record.attendance_hours
            else:
                regular_hours = max(record.attendance_hours - (cumulative_hours - 44), 0)

            overtime_hours = max(record.attendance_hours - regular_hours, 0)
            record.regular_hours = regular_hours
            record.overtime_hours = overtime_hours
            
           
            # <!-- (MIG18) need to fix for Kringer migration to 18 -->
            # recursion remove for temparary
            # for other_day in update_other_days:
            #     other_day._compute_regular_and_overtime_hours() 
    
    
   
    @api.depends('record_date')
    def _compute_day_of_week(self):
        """
        The function `_compute_day_of_week` assigns the day of the week (in lowercase) to the `day_of_week`
        attribute of each record in a collection.
        """
        for record in self:
            if record.record_date:
                # Get the day of the week as a lowercase string
                day_of_week = record.record_date.strftime('%A').lower()
                record.day_of_week = day_of_week

    @api.depends('record_date')
    def _compute_week_number(self):
        """
        The function calculates the week number for each record's date using the isocalendar function and
        assigns it to the record's week_number attribute.
        """
        for record in self:
            if record.record_date:
                week_number,year = record.find_week_and_year(record.record_date)
                record.week_number = str(week_number)


    def get_converted_minutes(self,shift_type):
        """
        The function `get_converted_minutes` takes a shift type as input and returns the converted
        minutes based on the shift type and the values stored in the company settings.
        
        :param shift_type: The shift_type parameter is a string that represents the type of shift. It
        can have three possible values: 'morning', 'mid', or 'night'
        :return: the converted minutes based on the shift type.
        """
        hour = 0
        minute = 0
        allowance = 0 

        if shift_type=='morning':
            #hour
            if self.env.company.morning_hour_selection:
                hour = int(self.env.company.morning_hour_selection)
            else:
                hour = 7
            #minute
            if self.env.company.morning_minute_selection:
                minute = int(self.env.company.morning_minute_selection)
            else:
                minute = 0
            #allowance
            if self.env.company.morning_allowed_minute_selection:
                allowance = int(self.env.company.morning_allowed_minute_selection)
            else:
                allowance = 30
        
        elif shift_type=='mid':
            #hour
            if self.env.company.mid_hour_selection:
                hour = int(self.env.company.mid_hour_selection)
            else:
                hour = 7
            #minute
            if self.env.company.mid_minute_selection:
                minute = int(self.env.company.mid_minute_selection)
            else:
                minute = 0
            #allowance
            if self.env.company.mid_allowed_minute_selection:
                allowance = int(self.env.company.mid_allowed_minute_selection)
            else:
                allowance = 30
        
        elif shift_type=='night':
            #hour
            if self.env.company.night_hour_selection:
                hour = int(self.env.company.night_hour_selection)
            else:
                hour = 7
            #minute
            if self.env.company.night_minute_selection:
                minute = int(self.env.company.night_minute_selection)
            else:
                minute = 0
            #allowance
            if self.env.company.night_allowed_minute_selection:
                allowance = int(self.env.company.night_allowed_minute_selection)
            else:
                allowance = 30
        
        else:
            print("something is wrong")

        return (60*hour + minute - allowance) 
    


    def _compute_shift_selection_based_on_timestamp(self,timestamp,morning_minutes,mid_minutes,night_minutes):
        """
        The function calculates the shift selection based on a given timestamp and predefined time
        intervals.
        
        :param timestamp: The timestamp parameter is the date and time for which you want to compute the
        shift selection
        :return: the value of the variable "shift_selection".
        """
        for record in self:
            shift_selection = False
            if True:
                # Extract the hour from the date_start timestamp
                start_hour = timestamp.hour  
                start_minute = timestamp.minute 
                
                total_minutes = start_hour*60 + start_minute - 240

                if total_minutes<0:
                    total_minutes+=3600
                
                if total_minutes>3600:
                    total_minutes -=3600
                

                # Adding 60 minute buffer on top of existing morning buffere to make sure the morning people would be fine
                morning_minutes -= 60   

                # Determine the shift based on the hour
                if (0 <= total_minutes < morning_minutes) or (night_minutes<= total_minutes):
                    shift_selection = 'night'
                elif morning_minutes <= total_minutes and total_minutes< mid_minutes:
                    shift_selection = 'morning'
                elif mid_minutes<= total_minutes <night_minutes:
                    shift_selection = 'mid'
                else:
                    shift_selection = False
            else:
                shift_selection = False

            return shift_selection

    
    # @api.depends('date_start')
    def _compute_shift_selection(self):
        for record in self:
            morning_minutes = record.get_converted_minutes('morning')
            mid_minutes = record.get_converted_minutes('mid')
            night_minutes = record.get_converted_minutes('night')

            if record.planning_slot_id:
                record.shift_selection = record._compute_shift_selection_based_on_timestamp(record.planned_date_start_time,morning_minutes,mid_minutes,night_minutes)
                if record.shift_selection:
                    # record.notes = "This is based on planning shift" 
                    return
            if record.date_start:
                record.shift_selection = record._compute_shift_selection_based_on_timestamp(record.date_start,morning_minutes,mid_minutes,night_minutes)
                if record.shift_selection:
                    # record.notes = "This is based on date start" 
                    return
            
            # if record.timesheet_ids:
            #     time = record.timesheet_ids[0].started_work_time
            #     for timesheet in record.timesheet_ids:
            #         time = min(time, timesheet.started_work_time)
            #     record.shift_selection = record._compute_shift_selection_based_on_timestamp(time,morning_minutes,mid_minutes,night_minutes)
            #     if record.shift_selection:
            #         record.notes = "This is based on timesheet"
            #         return

            if record.employee_id.shift_selection:
                if record.employee_id.shift_selection:
                    record.shift_selection = record.employee_id.shift_selection
                    # record.notes = "This is based on employee shift" 
                

    @api.model
    def _get_week_numbers(self):
        """
        The function `_get_week_numbers` returns a list of tuples containing week numbers and their
        corresponding labels.
        :return: a list of tuples, where each tuple contains a string representation of a week number and a
        corresponding string label.
        """
        # weeks = [(str(week), f"Week {week}") for week in range(1, 53)]
        weeks = [(str(week), f"Week {week}") for week in range(1, 54)]
        return weeks
        
    
    @api.model
    def _search_week_number(self, operator, value):
        # Convert the input value to integer and create the domain for the search
        # print(value+" in search")
        if value==False:
            return [()]
        if len(value.split(' '))>1:
            week_number = value.split(' ')[1]
        else:
            week_number = value
        domain = [('week_number', operator, week_number)]
        return domain

    # Override the search method to use the custom week_number filter
    @api.model
    def search(self, args, offset=0, limit=None, order=None, count=False):
        args = args or []
        for arg in args:
            if arg[0] == 'week_number' and arg[1] in ['=', '!=', '<', '<=', '>', '>=']:
                new_args = self._search_week_number(arg[1], arg[2])
                args += new_args
                args.remove(arg)
        return super().search(args)
    
    def round_up(self,timestamp):
        
        seconds = int(timestamp.strftime('%S'))
        minutes = int(timestamp.strftime('%M'))

        temp_time = timestamp - timedelta(seconds=seconds)
        minutes_remaining = minutes % 15
        temp_time -= timedelta(minutes=minutes_remaining)

        return temp_time

    def round_down(self,timestamp):
        
        seconds = int(timestamp.strftime('%S'))
        minutes = int(timestamp.strftime('%M'))

        temp_time = timestamp - timedelta(seconds=seconds)
        minutes_remaining = (15 - minutes % 15) % 15
        temp_time += timedelta(minutes=minutes_remaining)

        return temp_time
    
    def convert_str_hh_mm_to_int(self,str_time,rounded=False):
        
        time = str_time.split(':')
        hour, minutes = time[0],time[1]
        
        if not rounded:
            return hour,minutes
        else:
            minutes_remaining = (15 - minutes % 15) % 15
            
            minutes += minutes_remaining
            if minutes==60:
                minutes=0 

                hour +=1
                if hour == 24:
                    hour = 0

            return hour,minutes

    def get_timestamp_from_hh_mm(self,str_time):
        hour,minute = self.convert_str_hh_mm_to_int(str_time)
        if not self.planned_date_start_time:
            return False
        day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

        start_timestamp = self.planned_date_start_time - timedelta(hours=day_light_saving_constant_parameter) 
        start_hour = start_timestamp.strftime('%H')
        
        date = self.record_date
        year, day , month = date.year ,  date.day , date.month

        extra_day = 0 if hour > start_hour else 1
        day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

        return datetime(year,month,day,int(hour),int(minute)) + timedelta(hours=day_light_saving_constant_parameter) + timedelta(days=extra_day)
        

    def find_overlapped_seconds_with_lunch(self,check_in,check_out,lunch_start,lunch_end):
        if check_in and lunch_start:
            overlap_start = max(check_in, lunch_start)
        else:
            return 0
        
        if check_out and lunch_end:
            overlap_end = min(check_out, lunch_end)
        else:
            return 0
        
        # print("we will see which is bigger")
        # print(overlap_start)
        # print("overlap end")
        # print(check_out)
        # print(lunch_end)
        # print(overlap_end)

        # Check if there is any overlap
        if overlap_start < overlap_end:
            overlap_duration = overlap_end - overlap_start
            return int(overlap_duration.total_seconds())
        else:
            return 0
    def get_merged_attendance_list(self):
        for rec in self:
            SHIFT_BUFFER_MINUTE = 1 #minute gap to check between shift and merging them to make sure time does not get rounded off on each side 
            sorted_hr_attendance_ids= sorted(rec.hr_attendance_ids, key=lambda x: x['check_in'])
            total_attendance = len(sorted_hr_attendance_ids)
            updated_attendance_list = []
            i=0
            while i < total_attendance:
                attendance_id = sorted_hr_attendance_ids[i]
                
                check_in = attendance_id.check_in 
                if attendance_id.check_out == False:
                    break
                else:
                    check_out = attendance_id.check_out  
                merged_attendance = 0
                while (i+merged_attendance+1)!=total_attendance:
                    temp_check_in = sorted_hr_attendance_ids[i+1].check_in 
                    if (temp_check_in - check_out).total_seconds() <= SHIFT_BUFFER_MINUTE*60:
                        if sorted_hr_attendance_ids[i+1].check_out:
                            check_out = sorted_hr_attendance_ids[i+1].check_out 
                        else:
                            break
                        merged_attendance  += 1
                    else:
                        break 
                
                if check_out < rec.planned_date_start_time:
                    if not rec.got_late_early_start_flag_approval:
                        i+=(merged_attendance+1)
                        continue 
                if check_in > rec.planned_date_end_time:
                    if not rec.got_late_early_end_flag_approval:
                        i+=(merged_attendance+1)
                        continue
                
                if rec.round_down(check_out)<= rec.round_up(check_in):
                    i+=(merged_attendance+1)
                    continue
                
                updated_attendance_list.append([rec.round_down(check_in),rec.round_up(check_out)])
                i+=(merged_attendance+1)
            
            return updated_attendance_list
    
    def get_total_worked_seconds(self,updated_attendance_list):
        for rec in self:
            total_worked_seconds = 0
            total_attendances = len(updated_attendance_list)
            attendance_order_index = 1 
            
            passed_date_start_time = False 
            passed_date_end_time =  False 
            
            start_approved = rec.got_late_early_start_flag_approval 
            end_approved = rec.got_late_early_end_flag_approval

            last_check_out = False
            
            if start_approved:
                if rec.start_status == 'early':
                    start_approval_id = self.env['early.start.review'].search([('attendance_report_id','=',rec._origin.id)],limit=1)
                    if start_approval_id:
                        if start_approval_id.review_status == 'denied':
                            start_approved = False
                    else:
                        start_approved = False 

                elif rec.start_status == 'late':
                    start_approval_id = self.env['late.start.review'].search([('attendance_report_id','=',rec._origin.id)],limit=1)
                    if start_approval_id:
                        if start_approval_id.review_status == 'denied':
                            start_approved = False
                    else:
                        start_approved = False
                else:
                    start_approved = True

            if end_approved:
                if rec.end_status == 'late':
                    end_approval_id = self.env['late.finish.review'].search([('attendance_report_id','=',rec._origin.id)],limit=1)
                    if end_approval_id:
                        if end_approval_id.review_status == 'denied':
                            end_approved = False
                    else:
                        end_approved = False
                        
            print("end_approved in Attendnece",end_approved)





            for attendance in updated_attendance_list:
                
                check_in , check_out = attendance[0],attendance[1]
                
                

                
                if check_out <= rec.planned_date_start_time:
                    if not start_approved:
                        continue 
                if check_in >= rec.planned_date_end_time:
                    if not end_approved:
                        continue
                
                if not start_approved:
                    check_in = max(check_in,rec.planned_date_start_time)
                else:
                #     if rec.start_status=='early':
                #         if not passed_date_start_time:
                #             if check_out >= rec.planned_date_start_time:
                #                 passed_date_start_time = True 
                #                 if last_check_out != False:
                #                     if check_in >= rec.planned_date_start_time:
                #                         # total_worked_seconds = (rec.planned_date_start_time - last_check_out ).total_seconds()
                #                         total_worked_seconds += 0
                    if rec.start_status == 'late':
                        if not passed_date_start_time:
                            if check_out >= rec.planned_date_start_time:
                                passed_date_start_time = True 
                                check_in = rec.planned_date_start_time


                if not end_approved:
                    check_out = min(check_out,rec.planned_date_end_time)
                # else:
                #     if rec.end_status=='late':
                #         if not passed_date_end_time:
                #             if check_out >= rec.planned_date_end_time:
                #                 passed_date_end_time = True 
                #                 if last_check_out != False:
                #                     if check_in >= rec.planned_date_end_time:
                #                         total_worked_seconds = (rec.planned_date_end_time-last_check_out).total_seconds()

                if check_out<= check_in:
                    continue
                
               
                lunch_start_timestamp = rec.get_timestamp_from_hh_mm(self.lunch_start_time_hh_mm)
                lunch_end_timestamp = rec.get_timestamp_from_hh_mm(self.lunch_end_time_hh_mm) 
                overlapped_seconds_with_lunch = rec.find_overlapped_seconds_with_lunch(check_in,check_out,lunch_start_timestamp,lunch_end_timestamp)
                worked_seconds = (check_out - check_in).total_seconds()
                worked_seconds = max(0,worked_seconds)

               
                total_worked_seconds = total_worked_seconds + worked_seconds - overlapped_seconds_with_lunch

                attendance_order_index +=1
                last_check_out = check_out
            
            # if not passed_date_start_time:
            #     if rec.start_status=='early':
            #         total_worked_seconds += (rec.planned_date_start_time - last_check_out).total_seconds()

            # if not passed_date_end_time:
            #     if rec.end_status=='late':
            #         total_worked_seconds += (rec.planned_date_end_time - last_check_out).total_seconds()
        return total_worked_seconds
    
    def get_start_approved(self):
        for rec in self:
            start_approved = rec.got_late_early_start_flag_approval
            
            if start_approved:
                if rec.start_status == 'early':
                    start_approval_id = self.env['early.start.review'].search([('attendance_report_id','=',rec._origin.id)],limit=1)
                    if start_approval_id:
                        if start_approval_id.review_status == 'denied':
                            start_approved = False
                    else:
                        start_approved = False 

                elif rec.start_status == 'late':
                    start_approval_id = self.env['late.start.review'].search([('attendance_report_id','=',rec._origin.id)],limit=1)
                    if start_approval_id:
                        if start_approval_id.review_status == 'denied':
                            start_approved = False
                    else:
                        start_approved = False
                else:
                    start_approved = True
                    
            return start_approved
        
    def get_end_approved(self):
         for rec in self:
             end_approved = rec.got_late_early_end_flag_approval
             
             if end_approved:
                if rec.end_status == 'late':
                    end_approval_id = self.env['late.finish.review'].search([('attendance_report_id','=',rec._origin.id)],limit=1)
                    if end_approval_id:
                        if end_approval_id.review_status == 'denied':
                            end_approved = False
                    else:
                        end_approved = False
                        
             return end_approved
            
        
    
    def get_adjusted_workorder_seconds(self, workorders):
        for rec in self:
            if not workorders:
                return 0

            sorted_wos = sorted(workorders, key=lambda w: w.date_start or fields.Datetime.now())

            start_approved = rec.get_start_approved()
            end_approved = rec.get_end_approved()
           

            first_wo = sorted_wos[0]
            last_wo = sorted_wos[-1]
            updated_attendance_list = rec.get_merged_attendance_list()
            
            total_attendances = len(updated_attendance_list)
            passed_date_start_time = False 
            passed_date_end_time =  False 
            
            
            for attendance in updated_attendance_list:
                
                check_in , check_out = attendance[0],attendance[1]
                
                

                
                if check_out <= rec.planned_date_start_time:
                    if not start_approved:
                        continue 
                if check_in >= rec.planned_date_end_time:
                    if not end_approved:
                        continue
                
                if not start_approved:
                    check_in = max(check_in,rec.planned_date_start_time)
                else:
                    if rec.start_status == 'late':
                        if not passed_date_start_time:
                            if check_out >= rec.planned_date_start_time:
                                passed_date_start_time = True 
                                check_in = rec.planned_date_start_time


                if not end_approved:
                    check_out = min(check_out,rec.planned_date_end_time)
                    
             
            

                # ---- Adjust FIRST work order ----
                if first_wo.date_start:
                        if start_approved:
                            # supervisor approved → snap to planned start
                            first_wo.date_start = check_in
                    

                # ---- Adjust LAST work order ----
                if last_wo.date_end:
                        if end_approved:
                            # supervisor approved → snap to planned end (overtime)
                            last_wo.date_end = check_out
                 
                    
                    
            

            # ---- Compute worked time ----
            total_seconds = 0
            lunch_start_ts = rec.get_timestamp_from_hh_mm(rec.lunch_start_time_hh_mm)
            lunch_end_ts = rec.get_timestamp_from_hh_mm(rec.lunch_end_time_hh_mm)

            for wo in sorted_wos:
                check_in, check_out = wo.date_start, wo.date_end
                if not check_in or not check_out or check_out <= check_in:
                    continue

                overlapped = rec.find_overlapped_seconds_with_lunch(
                    check_in, check_out, lunch_start_ts, lunch_end_ts
                )
                worked_seconds = (check_out - check_in).total_seconds() - overlapped
                worked_seconds = max(0, worked_seconds)

                # update WO duration so Work Order tab matches Attendance tab
                wo.duration = worked_seconds / 60.0
                total_seconds += worked_seconds

            return total_seconds
        
        
    

    
    def _update_default_timesheet_information(self):
        for rec in self:
            for timesheet in rec.timesheet_ids:
                    if not timesheet._origin:
                        if timesheet.employee_id.id != rec.employee_id.id:
                            timesheet.employee_id = rec.employee_id
                        if timesheet.date == False or timesheet.date!=rec.record_date:
                            timesheet.date = rec.record_date
                            # timesheet.check_in -= timedelta(days=(timesheet.check_in.date()-rec.record_date).days)
                        if rec.planning_slot_id:
                            if not timesheet.planning_slot_id:
                                timesheet.planning_slot_id = rec.planning_slot_id 

    @api.depends('attendance_hours','timesheet_hours','workorder_hours')
    def _compute_hours_difference(self):
        """
        The function calculates the difference in hours between attendance hours and timesheet hours, and
        also calculates the efficiency percentage.
        """
        for rec in self:
            
            
            total_hours = rec.timesheet_hours + rec.workorder_hours
            rec.hours_difference = rec.attendance_hours - total_hours
            attendance_hours = 1 if not rec.attendance_hours else rec.attendance_hours 
            rec.efficiency = 100 * ((rec.timesheet_hours + rec.workorder_hours) / attendance_hours) 
    
    
        
        
    # def is_early_late(self,t1,t2):
        
    #     # t1 -> either ideal shift start time or user end shift time
    #     # t2 -> either user start time or ideal shift end time

    #     t1_hour,t1_min = self.convert_str_hh_mm_to_int(t1)
    #     t2_hour,t2_min = self.convert_str_hh_mm_to_int(t2)

    #     total_seconds1 = t1_hour*3600 + t1_min*60 
    #     total_seconds2 = t2_hour*3600 + t2_min*60

    #     if total_seconds2>total_seconds1:
    
                
    @api.depends('hr_attendance_ids','timesheet_ids')
    def _compute_needs_to_be_checked(self):
        """
        The function `_compute_needs_to_be_checked` checks if a record has no attendance or timesheet
        entries and sets the `needs_to_be_checked` field accordingly.
        """
        for rec in self:
            if len(rec.hr_attendance_ids) ==0 and len(rec.timesheet_ids) ==0:
                rec.needs_to_be_checked = True
            else:
                rec.needs_to_be_checked = False

    @api.depends('hr_attendance_ids')
    def _compute_no_attendance(self):
        """
        The function `_compute_no_attendance` checks if a record has any attendance entries and sets the
        `no_attendance` field accordingly.
        """
        for rec in self:
            if len(rec.hr_attendance_ids) ==0:
                rec.no_attendance = True
            else:
                rec.no_attendance = False

    @api.depends('timesheet_ids')
    def _compute_no_timesheet(self):
        """
        The function `_compute_no_timesheet` checks if a record has any timesheets associated with it and
        sets the `no_timesheet` field accordingly.
        """
        for rec in self:
            if len(rec.timesheet_ids) ==0:
                rec.no_timesheet = True
            else:
                rec.no_timesheet = False  

    # @api.depends('date_start','planned_date_start_time')
    # def _compute_late_start(self):
    #     for rec in self:
    #         if rec.date_start and rec.planned_date_start_time:
    #             if rec.date_start > rec.planned_date_start_time:
    #                 rec.late_start = True 
    #             else:
    #                 rec.late_start = False 
    #         else:
    #             rec.late_start = False

    
    @api.depends('record_date')
    def _compute_year(self):
        """
        The function `_compute_year` assigns the year of the `record_date` attribute to the `year` attribute
        for each record in the given list.
        """
        for record in self:
            if record.record_date:
                week_number , year = record.find_week_and_year(record.record_date)
                record.year = year

    @api.depends('employee_id','record_date')
    def _compute_name(self):
        """
        The function `_compute_name` concatenates the name of an employee with a formatted date to create a
        new name for a record.
        """
        for rec in self:
            if rec.employee_id.name and rec.record_date:
                rec.name = rec.employee_id.name + ' - ' + rec.record_date.strftime("%m/%d/%Y")

    def action_supervisor_approval(self,display_message=True):
        for rec in self:
            if self.env.user.employee_id == rec.employee_id:
                if len(self.hr_attendance_ids.filtered(lambda l:l.check_out==False)) >0:
                    if display_message:
                        raise ValidationError(_('User has not checked out. The operation for approval can not be completed.'))
                else:
                    rec.state = 'supervisor_approval' 
                return
            if rec.check_authorization(display_message):
                rec.state = 'supervisor_approval'
            else:
                return
    def action_hr_approval(self,display_message=True):
        for rec in self:
            if rec.check_authorization(display_message):
                if not rec.got_late_early_start_flag_approval and not rec.got_late_early_end_flag_approval:
                    if display_message:
                        raise ValidationError(_('Record needs to be approved/denied for '+rec.start_status +' punch in and '+ rec.end_status+' punch out.'))
                    return
                elif not rec.got_late_early_start_flag_approval:
                    if display_message:
                        raise ValidationError(_('Record needs to be approved/denied for '+rec.start_status +' punch in.'))
                    return
                elif not rec.got_late_early_end_flag_approval:
                    if display_message:
                        raise ValidationError(_('Record needs to be approved/denied for '+ rec.end_status +' punch out.'))
                    return
                elif len(rec.note_ids.filtered(lambda note:note.approved != True))>0:
                    if display_message:
                        raise ValidationError(_('There are some notes, Needs to be acknowledged.'))
                    return
                else:
                    rec.state = 'hr_approval'
            else:
                return
            

    def action_payroll_approval(self,display_message=True):
        for rec in self:
            if rec.check_authorization(display_message):
                rec.state = 'payroll_approval'
            else:
                return

    def action_confirm(self,display_message=True):
        for rec in self:
            if rec.check_authorization(display_message):
                rec.state = 'confirmed'
                rec.confirmed_regular_hours = rec.regular_hours 
                rec.confirmed_overtime_hours = rec.overtime_hours
            else:
                return

    def action_back(self,display_message=True):
        for attendance in self:
            if attendance.check_back_authorization(display_message):
                if attendance.state == 'hr_approval':
                    attendance.state = 'supervisor_approval'
                elif attendance.state == 'payroll_approval':
                    attendance.state = 'hr_approval'
                elif attendance.state == 'confirmed':
                    attendance.state = 'payroll_approval'
                elif attendance.state == 'supervisor_approval':
                    attendance.state = 'draft'
            else:
                return

    @api.depends('hr_attendance_ids')
    def _compute_attendance_count(self):
        for rec in self:
            rec.attendance_count = len(rec.hr_attendance_ids)

    def action_view_attendance(self):
        for rec in self:
            action = {
                'domain': [('id', 'in', rec.hr_attendance_ids.ids)],
                'name': 'Attendaces',
                'view_mode': 'list,kanban',
                'res_model': 'hr.attendance',
                'type': 'ir.actions.act_window',
            }
            return action
    @api.onchange('date_start','planned_date_start_time')
    @api.depends('date_start','planned_date_start_time')
    def _compute_start_status(self):
        for rec in self:
            if rec.date_start and rec.planned_date_start_time:

                temp_start_datetime = rec.round_down(rec.date_start)
                diff = temp_start_datetime - rec.planned_date_start_time
                
                if diff.total_seconds() != 0:
                    if diff.total_seconds()>0:
                        rec.start_status = 'late'
                        late_start_approval = self.env['late.start.review'].search([('attendance_report_id','=',rec._origin.id)],limit=1)
                        if late_start_approval:
                            rec.got_late_early_start_flag_approval = True
                        else:
                            rec.got_late_early_start_flag_approval = False
                    else:
                        rec.start_status = 'early'
                        early_start_approval = self.env['early.start.review'].search([('attendance_report_id','=',rec._origin.id)],limit=1)
                        if early_start_approval:
                            rec.got_late_early_start_flag_approval = True
                        else:
                            rec.got_late_early_start_flag_approval = False
                else:
                    rec.start_status = 'on_time'
                    rec.got_late_early_start_flag_approval = True
    
    @api.depends('date_stop','planned_date_end_time')
    def _compute_end_status(self):
        for record in self:
            if record.date_stop and record.planned_date_end_time:
                
                temp_end_datetime = record.round_up(record.date_stop)
                diff = temp_end_datetime - record.planned_date_end_time 

                if diff.total_seconds() != 0:
                    if diff.total_seconds()>0:
                        record.end_status = 'late'
                        late_finish_approval = self.env['late.finish.review'].search([('attendance_report_id','=',record._origin.id)],limit=1)
                        if late_finish_approval:
                            record.got_late_early_end_flag_approval = True
                        else:
                            record.got_late_early_end_flag_approval = False
                    else:
                        record.end_status = 'early'
                        record.got_late_early_end_flag_approval = True    
                else:
                    record.end_status = 'on_time'
                    record.got_late_early_end_flag_approval = True 
                

    @api.depends('timesheet_ids')
    def _compute_timesheet_count(self):
        """
        The function `_compute_timesheet_count` calculates the number of timesheets associated with each
        record.
        """
        for rec in self:
            rec.timesheet_count = len(rec.timesheet_ids)

    def action_view_timesheet(self):
        """
        The function "action_view_timesheet" returns an action dictionary that opens a view of timesheets
        for a specific record.
        :return: an action dictionary.
        """
        for rec in self:
            action = {
                'domain': [('id', 'in', rec.timesheet_ids.ids)],
                'name': 'Timesheets',
                'view_mode': 'list,kanban',
                'res_model': 'account.analytic.line',
                'type': 'ir.actions.act_window',
            }
            return action
    @api.depends('notes')
    def _compute_json_dumps_notes(self):
        for rec in self:
            rec.json_dumps_notes = False
            if rec.notes:
                rec.json_dumps_notes = json.dumps({
                    'notes':rec.notes
                })
            
                
    
    @api.depends('state')
    def _onchange_state(self):
        print('it should be called')
        if self.state != self._origin.state:  # Only log on state change
            transition_obj = self.env['edp.hr.timesheet.attendance.transition']
            transition_obj.create({
                'source_state': self._origin.state,
                'dest_state': self.state,
                'employee_id': self.env.user.employee_id.id,
                'timestamp': fields.Datetime.now(),
                'timesheet_attendance_id': self.id,
            })
    
    @api.onchange('hr_attendance_ids')
    @api.depends('hr_attendance_ids')
    def _compute_date_start(self):
        for rec in self:

           
            sorted_hr_attendance_ids= sorted(rec.hr_attendance_ids, key=lambda x: x['check_in'])
            if len(sorted_hr_attendance_ids) > 0:
                

                rec.date_start = sorted_hr_attendance_ids[0].check_in
            else:
                rec.date_start = False

    @api.onchange('hr_attendance_ids')
    @api.depends('hr_attendance_ids')
    def _compute_date_stop(self):
        for rec in self:
            sorted_hr_attendance_ids= sorted(rec.hr_attendance_ids, key=lambda x: x['check_in'])
            if len(sorted_hr_attendance_ids) > 0:
                rec.date_stop = sorted_hr_attendance_ids[-1].check_out
            else:
                rec.date_stop = False

    @api.depends('date_start')
    def _compute_date_start_hh_mm(self):
        for rec in self:
            if rec.date_start:
                day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))


                modified_timestamp = rec.date_start - timedelta(hours=day_light_saving_constant_parameter)
                rec.date_start_hh_mm = modified_timestamp.strftime('%H:%M')
            else:
                rec.date_start_hh_mm = False
    
    @api.depends('date_stop')
    def _compute_date_end_hh_mm(self):
        for rec in self:
            if rec.date_stop:
                day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))
                modified_timestamp = rec.date_stop - timedelta(hours=day_light_saving_constant_parameter)
                rec.date_end_hh_mm = modified_timestamp.strftime('%H:%M')
            else:
                rec.date_end_hh_mm = False 
    
    @api.depends('planning_slot_id','record_date','shift_selection','planning_slot_id.start_datetime')
    def _compute_planned_date_start_time(self):
        for rec in self:
            if rec.planning_slot_id:
                rec.planned_date_start_time = rec.planning_slot_id.start_datetime
            else:
                if rec.record_date and rec.shift_selection:
                    date = rec.record_date
                    hour , minute = 0,0
                    if rec.shift_selection=='morning':
                        hour = self.env.company.morning_hour_selection 
                        minute = self.env.company.morning_minute_selection
                    elif rec.shift_selection=='mid':
                        hour = self.env.company.mid_hour_selection 
                        minute = self.env.company.mid_minute_selection
                    elif rec.shift_selection=='night':
                        hour = self.env.company.night_hour_selection 
                        minute = self.env.company.night_minute_selection
                    else:
                        hour = self.env.company.morning_hour_selection 
                        minute = self.env.company.morning_minute_selection
                    year, day , month = date.year ,  date.day , date.month

                    day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

                    rec.planned_date_start_time = datetime(year,month,day,int(hour),int(minute)) + timedelta(hours=day_light_saving_constant_parameter) 
        
    @api.depends('planning_slot_id','record_date','shift_selection','planning_slot_id.end_datetime')
    def _compute_planned_date_end_time(self):
        for rec in self:
            if rec.planning_slot_id:
                rec.planned_date_end_time = rec.planning_slot_id.end_datetime
            else:
                if rec.record_date and rec.shift_selection:
                    date = rec.record_date
                    hour , minute = 0,0
                    if rec.shift_selection=='morning':
                        hour = self.env.company.morning_hour_end_selection 
                        minute = self.env.company.morning_minute_end_selection
                    elif rec.shift_selection=='mid':
                        hour = self.env.company.mid_hour_end_selection 
                        minute = self.env.company.mid_minute_end_selection
                    elif rec.shift_selection=='night':
                        hour = self.env.company.night_hour_end_selection 
                        minute = self.env.company.night_minute_end_selection
                    else:
                        hour = self.env.company.morning_hour_end_selection 
                        minute = self.env.company.morning_minute_end_selection
                    year, day , month = date.year ,  date.day , date.month 
                    extra_day = 0 
                    extra_day = 1 if rec.shift_selection=='night' else 0
                    extra_day = 1 if rec.shift_selection=='mid' and int(hour)<6 else extra_day
                    day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

                    rec.planned_date_end_time = datetime(year,month,day,int(hour),int(minute)) + timedelta(hours=day_light_saving_constant_parameter) + timedelta(days=extra_day)
                
    @api.depends('planned_date_start_time')
    def _compute_planned_date_start_time_hh_mm(self):
        for rec in self:
            if rec.planned_date_start_time:
                day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

                modified_timestamp = rec.planned_date_start_time - timedelta(hours=day_light_saving_constant_parameter)
                rec.planned_date_start_time_hh_mm = modified_timestamp.strftime('%H:%M')
            else:
                rec.planned_date_start_time_hh_mm = False 
    
    @api.depends('planned_date_end_time')
    def _compute_planned_date_end_time_hh_mm(self):
        for rec in self:
            if rec.planned_date_end_time:
                day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

                modified_timestamp = rec.planned_date_end_time - timedelta(hours=day_light_saving_constant_parameter)
                rec.planned_date_end_time_hh_mm = modified_timestamp.strftime('%H:%M')
            else:
                rec.planned_date_end_time_hh_mm = False 
    
    @api.depends('planned_date_start_time','shift_selection','planning_slot_id','planning_slot_id.lunch_start_hour','planning_slot_id.lunch_start_minute')
    def _compute_lunch_start_time_hh_mm(self):
        for rec in self:
            hour='00'
            minute='00'
            if rec.planning_slot_id:
                hour = rec.planning_slot_id.lunch_start_hour 
                minute = rec.planning_slot_id.lunch_start_minute 
            else:
                if rec.shift_selection:
                    if rec.shift_selection=='morning':
                        hour = self.env.company.morning_lunch_start_hour 
                        minute = self.env.company.morning_lunch_start_minute
                    elif rec.shift_selection=='mid':
                        hour = self.env.company.mid_lunch_start_hour 
                        minute = self.env.company.mid_lunch_start_minute
                    elif rec.shift_selection=='night':
                        hour = self.env.company.night_lunch_start_hour 
                        minute = self.env.company.night_lunch_start_minute
                    else:
                        hour = self.env.company.morning_lunch_start_hour 
                        minute = self.env.company.morning_lunch_start_minute
            
            minute = minute if len(minute)==2 else '0'+minute
            rec.lunch_start_time_hh_mm = hour + ':' + minute 
    
    @api.depends('planning_slot_id','shift_selection','planning_slot_id','planning_slot_id.lunch_end_hour','planning_slot_id.lunch_end_minute')
    def _compute_lunch_end_time_hh_mm(self):
        for rec in self:
            hour='00'
            minute='00'
            if rec.planning_slot_id:
                hour = rec.planning_slot_id.lunch_end_hour 
                minute = rec.planning_slot_id.lunch_end_minute
            else:
                if rec.shift_selection:
                    if rec.shift_selection=='morning':
                        hour = self.env.company.morning_lunch_end_hour 
                        minute = self.env.company.morning_lunch_end_minute
                    elif rec.shift_selection=='mid':
                        hour = self.env.company.mid_lunch_end_hour 
                        minute = self.env.company.mid_lunch_end_minute
                    elif rec.shift_selection=='night':
                        hour = self.env.company.night_lunch_end_hour 
                        minute = self.env.company.night_lunch_end_minute
                    else:
                        hour = self.env.company.morning_lunch_end_hour 
                        minute = self.env.company.morning_lunch_end_minute

            minute = minute if len(minute)==2 else '0'+minute
            rec.lunch_end_time_hh_mm = hour + ':' + minute 
    
    # @api.onchange('hr_attendance_ids','got_late_early_start_flag_approval','got_late_early_end_flag_approval')
    @api.depends('hr_attendance_ids','got_late_early_start_flag_approval','got_late_early_end_flag_approval','planned_date_start_time','planned_date_end_time','lunch_start_time_hh_mm','lunch_end_time_hh_mm')
    def _compute_attendance_hours(self):
        """
        The function calculates the total attendance hours for each record and updates the time.
        """
        for rec in self:
            if rec._origin:
                if not rec._origin.planning_slot_id:
                    rec.create_and_assign_planning_slot_id()
            else:
                if not rec.planning_slot_id:
                    rec.create_and_assign_planning_slot_id()
            rec.check_planning_information_and_update()
            updated_attendance_list = rec.get_merged_attendance_list()
            total_worked_seconds = rec.get_total_worked_seconds(updated_attendance_list)

            attendance_hours = total_worked_seconds/3600
            
            rec.attendance_hours = attendance_hours
            # rec._compute_hours_difference()
            # rec.update_default_attendance_data()
            # The above code is calling the `update_time()` method on the `rec` object.
            # rec.update_time()

    
    @api.depends('timesheet_ids', 'attendance_hours')
    def _compute_timesheet_hours(self):
        """
        Calculates total timesheet hours and ensures it cannot exceed attendance hours.
        """
        for rec in self:
            # Sum all timesheet hours
           

            total_hours = sum(rec.timesheet_ids.mapped('unit_amount'))

            # Compare with attendance hours
            if rec.attendance_hours and total_hours > rec.attendance_hours:
                total_hours = rec.attendance_hours

            rec.timesheet_hours = total_hours
            rec._update_default_timesheet_information()
            
 
        
        
    


    @api.depends('hr_attendance_ids','got_late_early_start_flag_approval','got_late_early_end_flag_approval','planned_date_start_time','planned_date_end_time','lunch_start_time_hh_mm','lunch_end_time_hh_mm','hr_workorder_ids')
    def _compute_workorders_hours(self):
        """
        The function calculates the total timesheet hours for each record and then calls another
        function to compute the difference between the timesheet hours and the expected hours.
        """
        for rec in self:
            
            total_seconds = rec.get_adjusted_workorder_seconds(rec.hr_workorder_ids)
            rec.workorder_hours = total_seconds / 3600.0
            

            
    
    def check_planning_information_and_update(self):
        for rec in self:
            if not rec.shift_selection:
                rec._compute_shift_selection()
            if not rec.planned_date_start_time:
                rec._compute_planned_date_start_time()
            if not rec.planned_date_end_time:
                rec._compute_planned_date_end_time()
            if not rec.lunch_start_time_hh_mm:
                rec._compute_lunch_start_time_hh_mm()
            if not rec.lunch_end_time_hh_mm:
                rec._compute_lunch_end_time_hh_mm()
            


    def create_and_assign_planning_slot_id(self):
        for rec in self:
            if rec.planning_slot_id:
                return 
            if rec._origin:
                if rec.planning_slot_id:
                    return 
                
            planning_slot = self.env['planning.slot']
            rec.check_planning_information_and_update()
            lunch_start_hours , lunch_start_minute = rec.convert_str_hh_mm_to_int(rec.lunch_start_time_hh_mm)
            lunch_end_hours , lunch_end_minute = rec.convert_str_hh_mm_to_int(rec.lunch_end_time_hh_mm)
            planning_slot_obj = planning_slot.create({
                    'resource_id': self.env['resource.resource'].search([('user_id','=',rec.employee_id.user_id.id)],limit=1).id,
                    'start_datetime': rec.planned_date_start_time,
                    'end_datetime': rec.planned_date_end_time,
                    'lunch_start_hour': str(int(lunch_start_hours)),
                    'lunch_start_minute': str(int(lunch_start_minute)),
                    'lunch_end_hour': str(int(lunch_end_hours)),
                    'lunch_end_minute': str(int(lunch_end_minute)),
                })
            rec.planning_slot_id = planning_slot_obj


    # @api.model_create_multi
    # def create(self, vals_list):
    #     records = super(EdpTimesheetAttendance, self).create(vals_list)
    #     for rec in records:
    #         rec._compute_date_start()
    #         # rec._compute_shift_selection()
    #         # if not rec.planning_slot_id:
    #         #     rec.create_and_assign_planning_slot_id()
    #     return records

    # @api.model
    # def create(self,vals):
    #     rec = super(EdpTimesheetAttendance,self).create(vals)
    #     rec._compute_date_start()    
    #     rec._compute_shift_selection()
    #     # if not rec.planning_slot_id:
    #     #     rec.create_and_assign_planning_slot_id()
    #     return rec

    def write(self,vals):
        # if self.env.user.id not in self.timesheet_approver_ids.ids and (not self.env.user.has_group('edp_timesheet_attendance.group_approve_timesheet_all_user')): 
        #     raise ValidationError(_('You are not authorized to perform this action.'))
        #     return
        # print("this will be helpful for writing the data to the model")
        # print(vals)
        if 'state' in vals:
            if vals['state']!=self.state:
                transition_obj = self.env['edp.hr.timesheet.attendance.transition'].search([('source_state','=',self.state),('dest_state','=',vals['state']),('timesheet_attendance_id','=',self.id)],limit=1)
                if transition_obj:
                    transition_obj['timestamp'] = fields.Datetime.now() 
                    transition_obj['employee_id'] = self.env.user.employee_id.id 
                else:
                    transition_obj = self.env['edp.hr.timesheet.attendance.transition']
                    transition_obj.create({
                        'source_state': self.state,
                        'dest_state': vals['state'],
                        'employee_id': self.env.user.employee_id.id,
                        'timestamp': fields.Datetime.now(),
                        'timesheet_attendance_id': self.id,
                    })
        if 'hr_attendance_ids' in vals:
            for val in vals['hr_attendance_ids']:
                if val[0]==0:
                    val[2]['employee_id'] = self.employee_id.id
        res = super(EdpTimesheetAttendance,self).write(vals)
        if 'state' in vals:
            for rec in self:
                rec.update_child_state()
        return res


    # @api.model
    # def default_get(self, default_fields):
    #     print("we will retrive the default_get for edp report id")
    #     print(default_fields)
    #     res = super(EdpTimesheetAttendance, self).default_get(default_fields)
    #     print(res)
    #     return res
    
    @api.onchange('hr_attendance_ids')
    def update_default_attendance_data(self):
        for rec in self:
            for attendance in rec.hr_attendance_ids:
                if not attendance._origin:
                    if attendance.employee_id.id != rec.employee_id.id:
                        attendance.employee_id = rec.employee_id
                    if attendance.record_date == False:
                        attendance.record_date = rec.record_date
                        attendance.check_in -= timedelta(days=(attendance.check_in.date()-rec.record_date).days)
                        attendance.check_out = attendance.check_in + timedelta(hours=1)
                    if rec.planning_slot_id:
                        if not attendance.planning_slot_id:
                            attendance.planning_slot_id = rec.planning_slot_id 
    
    # @api.model
    # def unlink(self,new_id=-1):
    def action_view_planning(self):
        for rec in self:
            if rec._origin:
                if not rec._origin.planning_slot_id:
                    rec.create_and_assign_planning_slot_id()
            else:
                if not rec.planning_slot_id:
                    rec.create_and_assign_planning_slot_id()
            rec.check_planning_information_and_update()
            return {
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'planning.slot',
                'res_id': rec.planning_slot_id.id,
                'view_id': self.env.ref('edp_timesheet_attendance.planning_view_form_attendance').id,
                'target': 'new',
            }
    def find_date(self):
        """
        The function `find_date` searches for planning slots within a 24-hour window of a given
        timestamp and returns the date of the closest planning slot.
        :return: a date object.
        """
        for rec in self:
            current_timestamp = rec.date_start 

            # Find within the 24 hours window of the current timestamp +12 hours and -12 hours 

            prev_timestamp = current_timestamp - timedelta(hours=12)
            next_timestamp = current_timestamp + timedelta(hours=12)

            planning_slots = self.env['planning.slot'].search([('employee_id','=',rec.employee_id.id),('end_datetime','>=',prev_timestamp),('start_datetime','<=',next_timestamp)])
            
            if not planning_slots:
                return False

            if len(planning_slots) == 1:
                return planning_slots[0].start_datetime.date()
            else:
                store_diff = []
                for planning_slot in planning_slots:
                    store_diff.append(abs(planning_slot.start_datetime.hour - current_timestamp.hour))
                
                if store_diff[0] > store_diff[1]:
                    return planning_slots[1].start_datetime.date()
                else:
                    return planning_slots[0].start_datetime.date()
    
    def action_early_start_approval(self):

        res_id = self.env['early.start.review'].search([('attendance_report_id','=',self.id)],limit=1)
        if res_id:
            action = {
                'name' : _("Details for Early Start"),
                'type': 'ir.actions.act_window',
                'res_model': 'early.start.review',
                'view_mode': 'form',
                'views' : [
                    [False ,'form'],
                ],
                'res_id' : res_id.id,
                'target': 'new',
            }
        else:
            action = {
                'name' : _("Details for Early Start"),
                'type': 'ir.actions.act_window',
                'res_model': 'early.start.review',
                'view_mode': 'form',
                'views' : [
                    [False ,'form'],
                ],
                'context' : {
                    'default_attendance_report_id' : self.id
                },
                'target': 'new',
            }
        return action 
    
    def action_late_start_approval(self):
        
        res_id = self.env['late.start.review'].search([('attendance_report_id','=',self.id)],limit=1)
        if res_id:
            action = {
                'name' : _("Details for Late Start"),
                'type': 'ir.actions.act_window',
                'res_model': 'late.start.review',
                'view_mode': 'form',
                'views' : [
                    [False ,'form'],
                ],
                'res_id' : res_id.id,
                'target': 'new',
            }
        else:
            action = {
                'name' : _("Details for Late Start "),
                'type': 'ir.actions.act_window',
                'res_model': 'late.start.review',
                'view_mode': 'form',
                'views' : [
                    [False ,'form'],
                ],
                'context' : {
                    'default_attendance_report_id' : self.id
                },
                'target': 'new',
            }
        return action

    def action_late_finish_approval(self):
        
        res_id = self.env['late.finish.review'].search([('attendance_report_id','=',self.id)],limit=1)
        if res_id:
            action = {
                'name' : _("Details for Late Finish"),
                'type': 'ir.actions.act_window',
                'res_model': 'late.finish.review',
                'view_mode': 'form',
                'views' : [
                    [False ,'form'],
                ],
                'res_id' : res_id.id,
                'target': 'new',
            }
        else:
            action = {
                'name' : _("Details for Late Finish"),
                'type': 'ir.actions.act_window',
                'res_model': 'late.finish.review',
                'view_mode': 'form',
                'views' : [
                    [False ,'form'],
                ],
                'context' : {
                    'default_attendance_report_id' : self.id
                },
                'target': 'new',
            }
        return action

    def find_right_approval_action(self,field_name):
        if field_name =='date_start_hh_mm':
            if self.start_status == 'early':
                return self.action_early_start_approval()
            elif self.start_status =='late':
                return self.action_late_start_approval() 
            else:
                return 
        elif field_name=='date_end_hh_mm':
            if self.end_status =='early':
                return 
            elif self.end_status == 'late':
                return self.action_late_finish_approval()
            else:
                return 

    def action_recalculate_attendance(self):
        for rec in self:
            rec._compute_attendance_hours()

    @api.model
    def action_punch_out(self):

        MAX_HOURS_AFTER_PLANNED_END = 3  #hours
        current_time = fields.Datetime.now() 
        day_light_saving_constant_parameter = int(self.env['ir.config_parameter'].sudo().get_param('day_light_saving_constant_parameter', 4))

        current_timestamp = (current_time - timedelta(hours=day_light_saving_constant_parameter))

        current_date = current_timestamp.date()
        yesterday_date = (current_timestamp-timedelta(days=1)).date()
        next_date = (current_timestamp+timedelta(days=1)).date()
        # we will look for records of cumulative 3 days and based on the condition 
        # when there is a record when they have not checked out and exceeded the max hours planned after they were suppose to be
        records = self.search([('record_date','in',[current_date,yesterday_date,next_date])])
        for rec in records:
            
            if not rec.planned_date_end_time:
                rec._compute_planned_date_end_time()
            not_checked_out_attendance_id = rec.hr_attendance_ids.filtered(lambda l:l.check_out == False)
            
            if len(not_checked_out_attendance_id)>0:
                
                max_shift_end_time = rec.planned_date_end_time + timedelta(hours=MAX_HOURS_AFTER_PLANNED_END)
                
                if current_time < max_shift_end_time:
                    continue 
                
                else:   
                    # if will check them out based on modified end time
                    if not_checked_out_attendance_id.check_in < max_shift_end_time:
                        check_out_time = max_shift_end_time
                    else:
                        # if user punched out after their scheduled end time                        
                        check_out_time = not_checked_out_attendance_id.check_in + timedelta(minutes=1) 
                    
                    not_checked_out_attendance_id.check_out = check_out_time
                    rec.write({'system_punched_out':True})
                    # rec.action_punch_out_timesheet_record()

    @api.model
    def _timer_rounding(self, minutes_spent, minimum, rounding):
        minutes_spent = max(minimum, minutes_spent)
        if rounding and floor(minutes_spent % rounding) != 0:
            minutes_spent = floor(minutes_spent / rounding) * rounding
        return minutes_spent

    def _get_rounded_hours(self, minutes):
        minimum_duration = int(self.env['ir.config_parameter'].sudo().get_param('timesheet_grid.timesheet_min_duration', 0))
        rounding = int(self.env['ir.config_parameter'].sudo().get_param('timesheet_grid.timesheet_rounding', 0))
        rounded_minutes = self._timer_rounding(minutes, minimum_duration, rounding)
        return rounded_minutes / 60
    

    # We will also stop their running timesheets
    def action_punch_out_timesheet_record(self):
        for rec in self:
            running_timers = self.env['timer.timer'].search([('user_id','=',rec.employee_id.user_id.id)])
            for timer in running_timers:
                minutes_spent = timer.action_timer_stop()
                rounded_hours = self._get_rounded_hours(minutes_spent)

                if timer.res_model == 'project.task':
                    task_id = self.env['project.task'].browse(timer.res_id)
                    values = {
                        'task_id': task_id.id,
                        'project_id': task_id.project_id.id if task_id.project_id else False,
                        'date': fields.Date.context_today(self),
                        'name': '',
                        'user_id': timer.user_id.id,
                        'unit_amount': rounded_hours,
                    }
                    account_analytic_line_id = self.env['account.analytic.line'].create(values)

                elif timer.res_model == 'account.analytic.line':
                    account_analytic_line_id = self.env['account.analytic.line'].search([('id','=',timer.res_id)])
                    account_analytic_line_id.write({'amount':rounded_hours})

                else:
                    print("This case would not exist cause there would be only two kind of timers")

                timer.unlink()



# class MrpWorkCenterProductivity(models.Model):
#     _inherit = 'mrp.workcenter.productivity'
   

#     job_oder_id = fields.Many2one('job.order', related='workorder_id.job_order_id', store=True)
#     detail_no = fields.Char(string='Detail No',related='workorder_id.detail_no', store=True)
    


    