from odoo import fields, models
from math import floor

class AllTask(models.Model):
    _inherit = 'project.task'
    

    state2 = fields.Selection([
        ('open', 'Open'),
        ('closed', 'Closed'),
    ], string='State', default='open')

    def open_task(self):
        for rec in self:
            rec.write({'state2': 'open'})

    def close_task(self):
        for rec in self:
            rec.write({'state2': 'closed'})
            rec.close_all_timers()
    
    def close_all_timers(self):
        for rec in self:
            timers = self.env['timer.timer'].search([('res_model','=','project.task'),('res_id','=',rec.id)])
            for timer_id in timers:
                minutes_spent = timer_id.action_timer_stop()
                rounded_hours = rec._get_new_rounded_hours(minutes_spent)
                # return self._action_open_new_timesheet(rounded_hours)
                values = {
                    'task_id': rec.id,
                    'project_id': rec.project_id.id,
                    'date': fields.Date.context_today(self),
                    'name': '',
                    'user_id': timer_id.user_id.id,
                    'unit_amount': rounded_hours,
                }
                _ = self.env['account.analytic.line'].create(values)
                timer_id.unlink()
    def action_see_all_the_assignee(self):
        default_id = self.env['all.task.assignee.wizard'].create({
                'task_id': self.id
            })
        
        return {
            "type": "ir.actions.act_window",
            "res_model": "all.task.assignee.wizard",
            "view_mode": 'form',
            "name": "Show Assignee Names",
            'res_id':default_id.id,
            "context": {
                    'default_task_id': self.id,
                },
            "target": "current",
        }

    #inheriting existing action_timer_stop which will save the timesheet record will not give user option to enter hours
    def action_timer_stop(self):
        # timer was either running or paused
        timer_id = self.env['timer.timer'].search([('res_id','=',self.id),('res_model','=','project.task'),('user_id','=',self.env.uid)],limit=1)
        
        if timer_id.timer_start:
            rounded_hours = self._get_new_rounded_hours(timer_id._get_minutes_spent())
            # return self._action_open_new_timesheet(rounded_hours)
            values = {
                'task_id': self.id,
                'project_id': self.project_id.id,
                'date': fields.Date.context_today(self),
                'name': '',
                'user_id': timer_id.user_id.id,
                'unit_amount': rounded_hours,
            }
            timer_id.unlink()
            return self.env['account.analytic.line'].create(values)
        return False

    def _timer_rounding_method(self, minutes_spent, minimum, rounding):
        minutes_spent = max(minimum, minutes_spent)
        if rounding and floor(minutes_spent % rounding) != 0:
            minutes_spent = floor(minutes_spent / rounding) * rounding
        return minutes_spent

    def _get_new_rounded_hours(self, minutes):
        minimum_duration = int(self.env['ir.config_parameter'].sudo().get_param('timesheet_grid.timesheet_min_duration', 0))
        rounding = int(self.env['ir.config_parameter'].sudo().get_param('timesheet_grid.timesheet_rounding', 0))
        rounded_minutes = self._timer_rounding_method(minutes, minimum_duration, rounding)
        return rounded_minutes / 60