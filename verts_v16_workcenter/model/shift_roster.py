from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from dateutil import parser
from datetime import timedelta
from datetime import datetime



class ShiftRoster(models.Model):
    _name = 'shift.roster'
    _description= 'ShiftRoaster'


    name = fields.Char()
    start_date = fields.Date()
    end_date = fields.Date()
    shift_roster_line = fields.One2many('shift.roster.line', 'shift_roster_id',copy=True)
    start_dayofweek = fields.Selection([
        ('0', 'Monday'),
        ('1', 'Tuesday'),
        ('2', 'Wednesday'),
        ('3', 'Thursday'),
        ('4', 'Friday'),
        ('5', 'Saturday'),
        ('6', 'Sunday')
        ], 'Start Day of Week')
    end_dayofweek = fields.Selection([
        ('0', 'Monday'),
        ('1', 'Tuesday'),
        ('2', 'Wednesday'),
        ('3', 'Thursday'),
        ('4', 'Friday'),
        ('5', 'Saturday'),
        ('6', 'Sunday')
        ], 'End Day of Week')
    employee_id = fields.Many2one('hr.employee', string='Employee')
    is_select_all_line = fields.Boolean()

    # _sql_constraints = [
    #     ('uniq_name', 'unique(name)', 'A name must be unique per shift roster.'),
    # ]


    def copy_existing_employees(self):
        return {
            'name': 'Select Employees',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'employee.copy.wizard',
            'view_id': False,
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'default_shift_roster_id': self.id
            }
        }

    def update_shift_to_week(self):
        if self.shift_roster_line:
            for line in self.shift_roster_line:
                line.write({
                        'start_date': self.start_date,
                        'end_date': self.end_date,
                    })
        else:
            raise UserError(_('There is no shift roster lines..!!'))

    def found_last_record(self):

        last_record = self.env['shift.roster'].search([], order='id desc', limit=1)

        if last_record:

            copy_record = last_record.copy()
            week_number = copy_record.start_date.isocalendar()[1]

            next_week_info = self.get_next_week_info(copy_record.start_date)

            name = str(next_week_info['next_week_number']) +"th week Shift Roster"

            copy_record.write({

                    'start_date': next_week_info['start_of_next_week'],
                    'end_date': next_week_info['end_of_next_week'],
                    'start_dayofweek':'0',
                    'end_dayofweek':'4' ,
                    'name':name
                })

            if copy_record.shift_roster_line:
                for line in copy_record.shift_roster_line:



                    line.write({
                            'start_date': next_week_info['start_of_next_week'],
                            'end_date': next_week_info['end_of_next_week'],
                        })

                    employee_ids = line.mapped('employee_id')
                    for employee_id in employee_ids:
                        roster_lines = line.filtered(lambda r:r.employee_id.id == employee_id.id)
                        rosters = []
                        for roster_line in roster_lines:
                            existing_lines = self.env['shift.roster.history'].search(
                                [('shift_roster_line_id', '=', roster_line.id)])
                            if existing_lines:
                                existing_lines.unlink()
                            rosters.append([0, 0, {
                                'shift_roster_id' : copy_record.id,
                                'employee_id': roster_line.employee_id.id,
                                'start_date': roster_line.start_date,
                                'end_date': roster_line.end_date,
                                'shift_roster_line_id': roster_line.id,
                                'resource_calendar_id': roster_line.resource_calendar_id.id
                            }])
                        employee_id.write({
                            'shift_roster_id': copy_record.id,
                            'shift_roster_line': rosters
                        })
                        rosters = []

                    
            else:
                print("There is no Shift roster line ")



    def get_next_week_info(self,start_date):
        # Get today's date
        today = start_date

        # Calculate the start of the current week (assuming Monday as the start of the week)
        start_of_current_week = today - timedelta(days=today.weekday())


        # Calculate the start of the next week
        start_of_next_week = start_of_current_week + timedelta(days=7)

        # Calculate the week number of the next week
        next_week_number = start_of_next_week.isocalendar()[1]

        # Calculate the end of the next week
        end_of_next_week = start_of_next_week + timedelta(days=4)

        return {
            'next_week_number': next_week_number,
            'start_of_next_week': start_of_next_week,
            'end_of_next_week': end_of_next_week
        }


        









    def update_shift_to_employee(self):
        if self.shift_roster_line:
            employee_ids = self.shift_roster_line.mapped('employee_id')
            for employee_id in employee_ids:
                roster_lines = self.shift_roster_line.filtered(lambda r:r.employee_id.id == employee_id.id)
                rosters = []
                for line in roster_lines:
                    existing_lines = self.env['shift.roster.history'].search(
                        [('shift_roster_line_id', '=', line.id)])
                    if existing_lines:
                        existing_lines.unlink()
                    rosters.append([0, 0, {
                        'shift_roster_id' : self.id,
                        'employee_id': line.employee_id.id,
                        'start_date': line.start_date,
                        'end_date': line.end_date,
                        'shift_roster_line_id': line.id,
                        'resource_calendar_id': line.resource_calendar_id.id
                    }])
                employee_id.write({
                    'shift_roster_id': self.id,
                    'shift_roster_line': rosters
                })
                rosters = []


        else:
            raise UserError(_('There is no shift roster lines..!!'))


    @api.onchange('start_date')
    def get_start_dayofweek(self):
        if self.start_date:
            start_dayofweek = self.start_date.strftime("%Y-%m-%d")
            day = parser.parse(start_dayofweek).strftime('%A')
            if day == 'Monday':
                self.start_dayofweek = '0'
            elif day == 'Tuesday':
                self.start_dayofweek = '1'
            elif day == 'Wednesday':
                self.start_dayofweek = '2'
            elif day == 'Thursday':
                self.start_dayofweek = '3'
            elif day == 'Friday':
                self.start_dayofweek = '4'
            elif day == 'Saturday':
                self.start_dayofweek = '5'
            elif day == 'Sunday':
                self.start_dayofweek = '6'
        else:
            self.start_dayofweek = False

    @api.onchange('end_date')
    def get_end_dayofweek(self):
        if self.end_date:
            end_dayofweek = self.end_date.strftime("%Y-%m-%d")
            day = parser.parse(end_dayofweek).strftime('%A')
            if day == 'Monday':
                self.end_dayofweek = '0'
            elif day == 'Tuesday':
                self.end_dayofweek = '1'
            elif day == 'Wednesday':
                self.end_dayofweek = '2'
            elif day == 'Thursday':
                self.end_dayofweek = '3'
            elif day == 'Friday':
                self.end_dayofweek = '4'
            elif day == 'Saturday':
                self.end_dayofweek = '5'
            elif day == 'Sunday':
                self.end_dayofweek = '6'
        else:
            self.end_dayofweek = False


    def copy_existing_shift(self):
        return {
            'name': 'Copy Shifts',
            'view_mode': 'form',
            'res_model': 'shift.roster.copy.wizard',
            'type': 'ir.actions.act_window',
            'target': 'new',
        }

    def change_employee_working_hours(self):
        selected_lines = self.shift_roster_line.filtered(lambda r:r.is_select)
        # resource_calendar_ids = selected_lines.mapped('resource_calendar_id')
        if len(selected_lines.ids) == 0:
            raise UserError(_('There is no selected Employees..!!'))
        return {
            'name': 'Change Working Hours',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'working.hours.copy.wizard',
            'view_id': False,
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'selected_lines': selected_lines.ids
            }
        }

    @api.onchange('is_select_all_line')
    def select_all_component(self):
        if self.shift_roster_line and self.is_select_all_line:
            for line in self.shift_roster_line:
                line.is_select = True
        else:
            for line in self.shift_roster_line:
                line.is_select = False



class ShiftRosterLine(models.Model):
    _name = 'shift.roster.line'
    _description= 'ShiftRoaster'


    shift_roster_id = fields.Many2one('shift.roster')
    employee_id = fields.Many2one('hr.employee', string='Employee')
    start_date = fields.Date()
    end_date = fields.Date()
    resource_calendar_id = fields.Many2one('resource.calendar', string='Working Hours')
    is_select = fields.Boolean(default=False, string="Select")