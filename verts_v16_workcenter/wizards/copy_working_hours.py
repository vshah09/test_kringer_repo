from odoo import models, fields, api, _


class WorkingHoursCopyWizard(models.Model):
    _name = 'working.hours.copy.wizard'
    _description= 'WorkingHoursCopyWizard'

    resource_calendar_id = fields.Many2one('resource.calendar', string='Working Hours')

    def change_record(self):
        selected_lines = self._context.get('selected_lines')
        shift_roster_lines = self.env['shift.roster.line'].browse(selected_lines)
        for line in shift_roster_lines:
            line.write({
                    'resource_calendar_id': self.resource_calendar_id.id,
                    'is_select': False
                })


