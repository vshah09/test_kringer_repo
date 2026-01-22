from odoo import models, fields, api, _


class EmployeeCopyWizard(models.Model):
    _name = 'employee.copy.wizard'
    _description = "employee.copy.wizard"



    employee_copy_line_ids = fields.Many2many('hr.employee', 'employee_copy_id')
    shift_roster_id = fields.Many2one('shift.roster')


    def get_copy_record(self):
        # employee_ids = self.employee_copy_line_ids.filtered(lambda r:r.is_select_employee)
        # if self.shift_roster_id
        if self.shift_roster_id:
            vals = []
            employee_ids = self.employee_copy_line_ids
            if employee_ids:
                for rec in employee_ids:
                    vals.append([0, 0, {
                            'employee_id': rec.id,
                            'start_date': self.shift_roster_id.start_date,
                            'end_date': self.shift_roster_id.end_date, 
                            # 'resource_calendar_id': rec.resource_calendar_id.id,
                        }])
            self.shift_roster_id.shift_roster_line = vals


class EmployeeCopyWizardLine(models.Model):
    _name = 'employee.copy.wizard.line'

    is_select_employee = fields.Boolean(string="Select", default=False)
    employee_copy_id = fields.Many2one('employee.copy.wizard')
    employee_id = fields.Many2one('hr.employee')


    # def get_copy_record(self):
