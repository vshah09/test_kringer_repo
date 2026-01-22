# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    edp_project_id = fields.Many2one('project.project', 'Project')
    analytic_account_id = fields.Many2one('account.analytic.account', 'Analytic Account', readonly=True)

    
    @api.onchange('job_order_id')
    def _onchange_job_order_id(self):
        """
        The function sets the `edp_project_id` field of a record based on the `project_id` field of the
        `job_order_id` field of the same record.
        """
        for rec in self:
            if rec.job_order_id:
                rec.edp_project_id = rec.job_order_id.project_id

    @api.onchange('edp_project_id')
    def _onchange_project(self):
        """
        The function sets the analytic account of a record based on the analytic account of its associated
        project.
        """
        for rec in self:
            if rec.edp_project_id:
                rec.analytic_account_id = rec.edp_project_id.account_id

    # def write(self, vals):
    #     """
    #     The function updates the `edp_project_id` and `analytic_account_id` fields of child
    #     `mrp.production` records based on the `job_order_id` and `project_id` fields.
        
    #     :param vals: The `vals` parameter is a dictionary containing the fields and values to be updated
    #     in the `MrpProduction` model
    #     :return: The variable "res" is being returned.
    #     """
    #     res = super(MrpProduction, self).write(vals)
    #     for rec in self:
    #         mrp_production_ids = rec._get_children().ids
    #         if mrp_production_ids:
    #             child_mo = self.env['mrp.production'].browse(mrp_production_ids)
    #             for child in child_mo:
    #                 if child.job_order_id:
    #                     if not child.edp_project_id:
    #                         child.edp_project_id = child.job_order_id.project_id
    #                     if not child.analytic_account_id:
    #                         child.analytic_account_id = child.edp_project_id.analytic_account_id.id
    #     return res