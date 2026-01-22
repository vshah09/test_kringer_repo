
from odoo import api, fields, models, tools


class TimesheetAttendance(models.Model):
    _inherit = 'hr.timesheet.attendance.report' 

    @api.depends('date')
    def _compute_week_number(self):
        for record in self:
            if record.date:
                
                week_number = record.date.isocalendar()[1]
                record.week_number = str(week_number)

    @api.model
    def _get_week_number_selection(self):
        # Create a list of tuples for week number selection choices
        week_numbers = [(str(week), f"Week {week}") for week in range(1, 53)]
        return week_numbers

    week_number = fields.Selection(
        selection='_get_week_number_selection',
        string='Week Number',
        compute='_compute_week_number',
        store=True
    )

    

    # @api.model_create_multi
    # def create(self, vals_list):    
    #     print("creating record for timesheet and report")
    #     print(vals_list)
    #     return super().create(vals_list)

    # def init(self):
    #     super().init()
    #     print("the init hook of timesheet and attendance")
    #     print(self)