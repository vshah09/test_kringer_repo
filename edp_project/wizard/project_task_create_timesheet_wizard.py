# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class ProjectTaskCreateTimesheet(models.TransientModel):
    _inherit = 'project.task.create.timesheet'

    user_id = fields.Many2one('res.users',string="Employee")
    timer_id = fields.Many2one('timer.timer')
    
    def save_timesheet_user(self):
        values = {
            'task_id': self.task_id.id,
            'project_id': self.task_id.project_id.id,
            'date': fields.Date.context_today(self),
            'name': self.description,
            'user_id': self.user_id.id,
            'unit_amount': self.task_id._get_rounded_hours(self.time_spent * 60),
        }
        
        self.timer_id.unlink()
        return self.env['account.analytic.line'].create(values)
    
    def action_delete_timesheet_user(self):
        self.timer_id.unlink()