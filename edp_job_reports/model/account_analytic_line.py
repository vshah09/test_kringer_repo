# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields,api


class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'



    # for day in review reports fields


    workcenter_id = fields.Many2one('mrp.workcenter',related='edp_work_order_id.workcenter_id',string='Work center ',store=True)
    production_id = fields.Many2one('mrp.production',related='edp_work_order_id.production_id',string='Manufracture Order',store=True)
    release_order_id_1 = fields.Many2one('release.order',related='production_id.release_order_id',string='Release Order',store=True)
    job_order_id_1 = fields.Many2one('job.order',related='release_order_id_1.sale_order_id.job_order_id',string='Job Order',store=True)
    job_order_name = fields.Char(string="Job Order", compute='_compute_name_of_task_and_workorder' ,store=True)
    task_workorder = fields.Char(string="Work Order/Task", compute='_compute_name_of_task_and_workorder' ,store=True)


    # this function is define this is project task or work order task for getting job order name
    @api.depends('task_id','task_workorder')
    def _compute_name_of_task_and_workorder(self):
        for rec in self:

            if rec.task_id:
                rec.task_workorder = str(rec.task_id.name)
                rec.job_order_name = str(rec.project_id.name)
                rec.release_order_id_1 = rec.release_order_id.id
                rec.job_order_id_1 = rec.job_order_id.id

            else:
                rec.task_workorder = str(rec.edp_work_order_id.name) 
                rec.job_order_name = str(rec.job_order_id_1.name)

        return rec


class MrpWorkCenterProductivity(models.Model):
    _inherit = 'mrp.workcenter.productivity'
   

    job_oder_id = fields.Many2one('job.order', related='workorder_id.job_order_id', store=True)
    detail_no = fields.Char(string='Detail No',related='workorder_id.detail_no', store=True)
    workorder_hours = fields.Float("Workorder Hours",compute='_compute_workorders_hours',store=True)

    @api.depends('duration')
    def _compute_workorders_hours(self):
        """
        The function calculates the total timesheet hours for each record and then calls another
        function to compute the difference between the timesheet hours and the expected hours.
        """
        for rec in self:
            total_hours = rec.duration / 60
            rec.workorder_hours = total_hours


    