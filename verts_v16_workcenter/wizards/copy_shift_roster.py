from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from dateutil import parser
from datetime import datetime, timedelta
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DF


class ShiftRosterCopyWizard(models.Model):
    _name = 'shift.roster.copy.wizard'
    _description= 'ShiftRosterCopyWizard'


    name = fields.Char()
    start_date = fields.Date()
    end_date = fields.Date()
    shift_roster_id = fields.Many2one('shift.roster')
    shift_roster_line = fields.One2many('shift.roster.copy.wizard.line', 'shift_roster_copy_id')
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


    is_select_all_line = fields.Boolean()

    # _sql_constraints = [
    #     ('uniq_name', 'unique(name)', 'A name must be unique per shift roster.'),
    # ]

    @api.onchange('is_select_all_line')
    def select_all_components(self):
        if self.shift_roster_line and self.is_select_all_line:
            for line in self.shift_roster_line:
                line.select_line = True
        else:
            for line in self.shift_roster_line:
                line.select_line = False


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

    def get_dates(self):
        start_date = self.start_date
        end_date = self.end_date

        # Initialize the list to store the output date ranges
        output_ranges = []

        # Define the step size in days (7 days in this case)
        step = timedelta(days=7)

        # Initialize the current date as the start date
        current_date = start_date
        # Define a function to get the next valid date (excluding Sundays)

        while current_date <= end_date:
            if current_date.weekday() != 6:  # Skip Sundays (0-based index)
                sub_range_start = current_date
                sub_range_end = current_date + step - timedelta(days=2)

                # Ensure the sub-range end date does not exceed the end_date
                if sub_range_end > end_date:
                    sub_range_end = end_date

                output_ranges.append([sub_range_start.strftime("%m/%d/%Y"), sub_range_end.strftime("%m/%d/%Y")])

            # Update the current_date to start the next sub-range
            current_date += step
        i = 0
        employee_ids = self.shift_roster_line.mapped('employee_id')
        for employee_id in employee_ids:
            shift_roster_emp = self.shift_roster_line.filtered(lambda r:r.employee_id.id == employee_id.id)
            shift_roster_emp = shift_roster_emp[::-1]

            for line in shift_roster_emp:
                if i <= len(output_ranges) - 1:
                    line.write({
                            'start_date': datetime.strptime(output_ranges[i][0], "%m/%d/%Y"),
                            'end_date': datetime.strptime(output_ranges[i][1], "%m/%d/%Y"),
                            # 'resource_calendar_id': shift_roster_emp_wise[-1].resource_calendar_id.id
                        })
                    i += 1
                else:
                    line.unlink()
            i= 0
        # self.next_by_working_hrs()
        return {
            'name': (_('Copy Shifts')),
            'view_mode': 'form',
            'view_id': False,
            'res_model': self._name,
            'domain': [],
            'context': dict(self._context, active_ids=self.ids),
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': self.id,
        }

    def get_copy_record(self):
        shift_roster_list = []
        shift_roster_line = self.shift_roster_line.filtered(lambda r:r.select_line == True)
        if shift_roster_line:
            for line in shift_roster_line:
                shift_roster_list.append([0,0, {
                        'employee_id': line.employee_id.id,
                        'start_date': line.start_date,
                        'end_date': line.end_date,
                        'resource_calendar_id': line.resource_calendar_id.id 
                    }])
        roster_id = self.env['shift.roster'].create({
                'name': self.name,
                'start_date': self.start_date,
                'start_dayofweek': self.start_dayofweek,
                'end_dayofweek': self.end_dayofweek,
                'end_date': self.end_date,
                'shift_roster_line': shift_roster_list
            })
        return {
            'name': (_('Shift Roster')),
            'view_mode': 'form',
            'res_model': 'shift.roster',
            'type': 'ir.actions.act_window',
            'res_id': roster_id.id,
        }

    def select_all_component(self):
        if self.shift_roster_line:
            for line in self.shift_roster_line:
                line.select_line = True
        return {
            'name': (_('Copy Shifts')),
            'view_mode': 'form',
            'view_id': False,
            'res_model': self._name,
            'domain': [],
            'context': dict(self._context, active_ids=self.ids),
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': self.id,
        }

    @api.model
    def default_get(self, default_fields):
        res = super(ShiftRosterCopyWizard, self).default_get(default_fields)
        shift_roster_id = self.env['shift.roster'].browse([self._context.get('active_id')])
        vals = []
        if shift_roster_id:
            shift_roster_line = shift_roster_id.shift_roster_line.sorted(key=lambda r: r.employee_id.id)
            if shift_roster_line:
                for rec in shift_roster_line:
                    vals.append([0, 0, {
                            'employee_id': rec.employee_id.id,
                            'start_date': rec.start_date,
                            'end_date': rec.end_date, 
                            'resource_calendar_id': rec.resource_calendar_id.id,
                        }])
        res['shift_roster_line'] = vals
        return res


class ShiftRosterCopyWizardLine(models.Model):
    _name = 'shift.roster.copy.wizard.line'
    _description= 'ShiftRosterCopyWizardLine'


    employee_id = fields.Many2one('hr.employee', string='Employee')
    start_date = fields.Date()
    end_date = fields.Date()
    resource_calendar_id = fields.Many2one('resource.calendar', string='Working Hours')
    shift_roster_copy_id = fields.Many2one('shift.roster.copy.wizard')
    select_line = fields.Boolean('Select')
