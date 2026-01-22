# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ProjectProject(models.Model):
    _inherit = 'project.project'

    is_kringer_project = fields.Boolean('Kringer Project')


class ProjectTask(models.Model):
    _inherit = 'project.task'

    job_order_id = fields.Many2one('job.order', 'Job Order')
    is_kringer_task = fields.Boolean('Kringer Task')

    @api.model_create_multi
    def create(self, vals_list):
        tasks = super(ProjectTask, self.with_context(mail_create_nosubscribe=True)).create(vals_list)
        for task in tasks:
            if task.job_order_id:
                # task.project_id = task.job_order_id.project_id.id if task.job_order_id.project_id else False
                task.is_kringer_task = True if task.job_order_id else False
        return tasks
