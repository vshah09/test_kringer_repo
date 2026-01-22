# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class ProcessWorkorder(models.Model):
    _name = 'process.workorder.wizard'
    _description = "Process Work order"

    @api.model
    def default_get(self, fields_list):
        # company_id is added so that we are sure to fetch a default value from it to use in repartition lines, below
        res = super(ProcessWorkorder, self).default_get(fields_list)
        mo_id = self.env['mrp.production'].browse([self._context.get('active_id')])
        mrp_production_ids = mo_id._get_children().ids
        child_mo_list = []
        for mrp_production_id in mrp_production_ids:
            child_mo = self.env['mrp.production'].browse(mrp_production_id)
            if child_mo:
                if not child_mo.state == 'done':
                    child_mo_list.append(mrp_production_id)
            new_mrp_production_ids = child_mo._get_children().ids
            mrp_production_ids += new_mrp_production_ids
        mrp_child_records = self.env['mrp.production'].search([('id', 'in', child_mo_list)])
        total_mrp_list = mo_id.ids + mrp_child_records.ids
        if mo_id.backorder_sequence == 0:
            workorder_ids = self.env['mrp.workorder'].search([('production_id', 'in', total_mrp_list)], order='id desc')
        else:
            workorder_ids = self.env['mrp.workorder'].search([('production_id', 'in', total_mrp_list)], order='id asc')
        mrp_lines = []
        for line_id in workorder_ids:
            origin = False
            component_lot = False
            component_id = line_id.production_id.move_raw_ids.product_id.id if len(
                line_id.production_id.move_raw_ids.product_id) == 1 else False
            if component_id:
                component_lot = self.env['stock.lot'].search(
                    [('name', '=', mo_id.name), ('product_id', '=', component_id)],
                    limit=1)
                if not component_lot:
                    component_lot = self.env['stock.lot'].create({
                        'name': mo_id.name,
                        'product_id': component_id,
                        'company_id': line_id.production_id.company_id.id
                    })
            product_lot = self.env['stock.lot'].search(
                [('name', '=', mo_id.name), ('product_id', '=', line_id.product_id.id)],
                limit=1)
            if not product_lot:
                product_lot = self.env['stock.lot'].create({
                    'name': mo_id.name,
                    'product_id': line_id.product_id.id,
                    'company_id': line_id.production_id.company_id.id
                })
            if len(line_id.production_id._get_sources()) == 1:
                origin = line_id.production_id._get_sources().name
            mrp_lines.append([0, 0, {
                'mo_id': line_id.production_id.id,
                'origin': origin if origin else '',
                'name': line_id.name,
                'component_lot_id': component_lot,
                'lot_id': product_lot.id,
                'workcenter_id': line_id.workcenter_id.id,
                'component_id': component_id,
                'product_id': line_id.product_id.id,
                'qty_remaining': line_id.qty_remaining,
                'available_qty': line_id.qty_remaining,
                'date_start': line_id.date_start,
                'duration_expected': line_id.duration_expected,
                'duration': line_id.duration,
                'workorder_id': line_id.id
            }])
        res['process_wo_line'] = mrp_lines
        return res

    process_wo_line = fields.One2many('process.workorder.line', 'process_wo_line_id')
    timer_started = fields.Boolean(string="Time Start / Stop")
    timer = fields.Float('Duration')
    display_timesheet_timer = fields.Boolean("Display Timesheet Time", default=True)

    def action_save(self):
        if self.process_wo_line:
            process_wo_ids = []
            for line in self.process_wo_line:
                process_wo_ids.append(line.mo_id.id)
                line.mo_id.lot_producing_id = line.lot_id.id
                for workorder_id in line.mo_id.workorder_ids:
                    workorder_id.finished_lot_id = line.lot_id.id
                    workorder_id.qty_producing = line.available_qty
                    for check_id in workorder_id.check_ids:
                        check_id.lot_id = line.component_lot_id.id
                        check_id.qty_done = line.available_qty
                        check_id.action_next()
                    workorder_id.do_finish()
                if line.mo_id.mrp_production_source_count == 0:
                    for move_raw_id in line.mo_id.move_raw_ids:
                        self.env['stock.move.line'].create({
                            'product_id': move_raw_id.product_id.id,
                            'move_id': move_raw_id.id,
                            'qty_done': line.available_qty,
                            'location_id': move_raw_id.location_id.id,
                            'location_dest_id': move_raw_id.location_dest_id.id,
                            'lot_id': line.component_lot_id.id
                        })
                        move_raw_id._action_confirm()
                line.mo_id.button_mark_done()
            mo_id = self.env['mrp.production'].browse([self._context.get('active_id')])
            mo_id.time_duration_added = mo_id.time_duration_added + 1
            mo_id.process_wo_ids = process_wo_ids


class ProcessWorkorderLine(models.Model):
    _name = 'process.workorder.line'
    _description = "process.workorder.line"

    process_wo_line_id = fields.Many2one('process.workorder.wizard')
    mo_id = fields.Many2one('mrp.production', string="Manufacturing Order")
    origin = fields.Char(string="Source")
    name = fields.Char(string="Operation")
    workcenter_id = fields.Many2one('mrp.workcenter')
    product_id = fields.Many2one('product.product')
    qty_remaining = fields.Float()
    date_start = fields.Datetime(string="Scheduled Date")
    duration_expected = fields.Float(string="Expected Duration")
    duration = fields.Float(string="Real Duration")
    lot_id = fields.Many2one('stock.lot', 'Lot/Serial Number')
    available_qty = fields.Float()
    component_id = fields.Many2one('product.product', string="Component")
    component_lot_id = fields.Many2one('stock.lot', 'Lot/Serial Numbers')
    workorder_id = fields.Many2one('mrp.workorder')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    has_tracking = fields.Selection(related='component_id.tracking', string='Component with Tracking')
    product_has_tracking = fields.Selection(related='product_id.tracking', string='Product with Tracking')
    date_start = fields.Datetime('Start')

    @api.onchange('available_qty')
    def onchange_available_qty(self):
        if self.available_qty:
            if self.available_qty > self.qty_remaining:
                raise UserError(_('Done qty can not be greater than total qty'))
        return
