# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields


class MrpWorkcenterProductivity(models.Model):
    _inherit = "mrp.workcenter.productivity"

    def _create_analytic_entry(self, previous_duration=0):        
        result = super()._create_analytic_entry(previous_duration)
        # for rec in self:
        #     employee_aal = rec.workorder_id.employee_analytic_account_line_ids.filtered(
        #         lambda line: line.employee_id and line.employee_id == rec.employee_id
        #     )
        #     if employee_aal:
        #         employee_aal.write({
        #             'project_id': rec.workorder_id.production_id.edp_project_id.id,
        #             'edp_work_order_id': rec.workorder_id.id,
        #         })
        return result


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    def _create_or_update_analytic_entry(self):
        res = super()._create_or_update_analytic_entry()
     
        return res
