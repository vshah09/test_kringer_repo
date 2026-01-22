# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError

from datetime import datetime


class MrpProduction(models.Model):
    _inherit = 'mrp.production'
    _order = "kringer_priority ASC"

    job_order_id = fields.Many2one('job.order', 'Job Order')
    release_order_id = fields.Many2one('release.order', 'Release Order ', domain="[('job_order_id', '=', job_order_id),('product_id', '=', product_id)]")
    is_auto_reload = fields.Boolean("Auto Reload")
    kringer_priority = fields.Integer(string="Priority ", store=True)
    time_duration = fields.Float("Duration")
    timer_process_completed = fields.Boolean("Timer Process Completed")
    one_go_mo = fields.Boolean("One Go Mo")
    time_duration_added = fields.Integer()
    timer_start = fields.Datetime("Timer Start")
    process_wo_ids = fields.Many2many("mrp.production", relation='process_mo_product', column1='process_mo_id', string="Process Wo IDs")

    def action_timer_start(self):
        self.timer_start = fields.Datetime.now()

    def action_timer_stop(self):
        """ Stop the timer and return the spent minutes since it started
            :return minutes_spent if the timer is started,
                    otherwise return False
        """
        duration = self._get_minutes_spent()
        self.write({'time_duration': duration, "timer_process_completed": True, 'timer_start': False})
        self.action_distribute_time()

    def _get_minutes_spent(self):
        if self.timer_start:
            start_time = self.timer_start
        else:
            start_time = fields.Datetime.now()
        stop_time = fields.Datetime.now()
        # timer was either running or paused
        return (stop_time - start_time).total_seconds() / 60

    def action_distribute_time(self):
        if self.time_duration:
            minutes_spent = self.time_duration
            mrp_child_records = self.env['mrp.production'].search([('id', 'in', self.process_wo_ids.ids)])
            total_mrp_list = self.ids + mrp_child_records.ids
            workorder_ids = self.env['mrp.workorder'].search([('production_id', 'in', total_mrp_list)])
            wo_timing = sum(workorder_ids.mapped('duration_expected'))

            for wo in workorder_ids:
                percentages = (wo.duration_expected / wo_timing) * 100
                duration = (minutes_spent * percentages) / 100
                wo.duration = duration

    def action_process_workorders(self):
        return {
            'name': 'Workorders',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'process.workorder.wizard',
            'view_id': False,
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'active_id': self.id
            }
        }

    @api.depends('product_id')
    def _compute_bom_id(self):
        res = super(MrpProduction, self)._compute_bom_id()
        for rec in self:
            if rec.job_order_id and rec.job_order_id.sale_order_id:
                mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', rec.product_id.product_tmpl_id.id),
                                                      ('sale_order_id', '=', rec.job_order_id.sale_order_id.id),
                                                      ('bom_details', '=', 'engineering')], limit=1,
                                                     order='kringer_version DESC')
                if mrp_bom:
                    rec.bom_id = mrp_bom.id
        return res

    def action_confirm(self):
        res = super(MrpProduction, self).action_confirm()
        for rec in self:
            if rec.is_auto_reload:
                rec.is_auto_reload = False
                return {
                    'type': 'ir.actions.client',
                    'tag': 'reload',
                }
        return res

    @api.depends('bom_id', 'release_order_id')
    def _compute_product_qty(self):
        res = super(MrpProduction, self)._compute_product_qty()
        for rec in self:
            mrp_production_ids = rec._get_children().ids
            if mrp_production_ids:
                child_mo = self.env['mrp.production'].browse(mrp_production_ids)
                if child_mo:
                    for child in child_mo:
                        child.product_qty = rec.release_order_id.engi_release_qty
            if rec.release_order_id.engi_release_qty:
                rec.product_qty = rec.release_order_id.engi_release_qty
            else:
                rec.product_qty = 1.0
        return res

    @api.onchange('release_order_id', 'job_order_id')
    def onchange_release_order_id(self):
        if self.job_order_id:
            if self.job_order_id.kringer_priority:
                self.kringer_priority = self.job_order_id.kringer_priority
            if self.job_order_id.order_line:
                product_ids = self.job_order_id.order_line.mapped('product_id')
                release_order_ids = self.job_order_id.release_order_ids
                if len(product_ids) == 1:
                    self.product_id = product_ids[0].id
                elif len(release_order_ids) == 1:
                    self.release_order_id = release_order_ids[0].id
                else:
                    return {'domain': {'product_id': [('id', 'in', product_ids.ids)],
                                       'release_order_id': [('id', 'in', release_order_ids.ids)]}}


class MrpWorkcenterProductivity(models.Model):
    _inherit = 'mrp.workcenter.productivity'

    name = fields.Char('Operation', related='workorder_id.name')


class StockMove(models.Model):
    _inherit = 'stock.move'

    bom_length = fields.Float(related="bom_line_id.bom_length", string='BOM Length', readonly=False)
    bom_width = fields.Float(related="bom_line_id.bom_width", string='BOM Width', readonly=False)
    bom_length_mm = fields.Float(related="bom_line_id.bom_length_mm", string='BOM Length (MM)', readonly=False)
    bom_width_mm = fields.Float(related="bom_line_id.bom_width_mm", string='BOM Width (MM)', readonly=False)
    detail_no = fields.Char(related="bom_line_id.detail_no", string='Detail No', readonly=False, store=True)
    prep_labour = fields.Float(related="bom_line_id.prep_labour")
    prep_operations = fields.Char(related="bom_line_id.prep_operations")


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'
    _order = 'kringer_priority ASC'
    
    kringer_priority = fields.Integer(related="production_id.kringer_priority", string="Priority", store=True)
