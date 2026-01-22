# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields


class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    edp_work_order_id = fields.Many2one('mrp.workorder', 'Work Order')
    

    def _timesheet_postprocess(self, values):
        """Temporary override to avoid KeyError traceback due to passing of NewID"""
        return super(AccountAnalyticLine, self._origin)._timesheet_postprocess(values)

    def _timesheet_postprocess_values(self, values):
        """Temporary override to avoid KeyError traceback due to passing of NewID"""
        return super(AccountAnalyticLine, self._origin)._timesheet_postprocess_values(values)
