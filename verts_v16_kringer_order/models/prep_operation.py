# -*- coding: utf-8 -*-

from odoo import models, fields, api


class PrepOperation(models.Model):
    _name = 'prep.operation'
    _description="Prep Operation"
    _order = "name asc"
    _inherit = ["mail.thread"]

    def _default_workcenter(self):
        worck_center = self.env.ref('verts_v16_kringer_order.workcenetr_prep_operation')
        if worck_center:
            return worck_center.id
        else:
            return False

    name = fields.Char('Name',tracking=True)
    hit_time = fields.Float('Hit Time', default=1,tracking=True)
    hit_time_unit = fields.Selection([('minutes', 'Minutes'), ('hours', 'Hours')], default='minutes',tracking=True)
    no_hits = fields.Float('No.Of Hits', default=1,tracking=True)
    no_men = fields.Float('No Of Men', default=1,tracking=True)
    setup_time = fields.Float('Set Up Time', default=30,tracking=True)
    setup_time_unit = fields.Selection([('minutes', 'Minutes'), ('hours', 'Hours')], default='minutes',tracking=True)
    short_name = fields.Char('Short Name',tracking=True)
    run_time = fields.Float('Run Time', compute="_compute_runt_time",tracking=True)
    run_time_unit = fields.Selection([('minutes', 'Minutes'), ('hours', 'Hours')], default='minutes',tracking=True)
    mrp_workcenter_id = fields.Many2one('mrp.workcenter', 'Work Center', default=_default_workcenter,tracking=True)

    _sql_constraints = [
        ('short_name_unique', 'UNIQUE (short_name)',
         'This Short Name is already exist')]

    @api.depends('hit_time', 'no_hits', 'no_men')
    def _compute_runt_time(self):
        for rec in self:
            rec.run_time = rec.hit_time * rec.no_hits * rec.no_men


class BomPrepOperationLine(models.Model):
    _name = 'bom.prep.operation.line'
    _description = 'Bom Prep Operation Line'

    name = fields.Char('Prep Operation')
    hit_time = fields.Float('Hit Time', default=1)
    no_hits = fields.Float('No.Of Hits', default=1)
    no_men = fields.Float('No Of Men', default=1)
    setup_time = fields.Float('Set Up Time', default=30)
    short_name = fields.Char('Short Name')
    prep_sequence = fields.Integer('Sequence')
    run_time = fields.Float('Run Time', compute="_compute_runt_time")
    mrp_bom_line_id = fields.Many2one('mrp.bom.line', 'Bom Line')
    mrp_workcenter_id = fields.Many2one('mrp.workcenter', 'Work Center')
    copy_exiting_id = fields.Many2one('copy.existing.components.line.wizard')

    @api.depends('hit_time', 'no_hits', 'no_men')
    def _compute_runt_time(self):
        for rec in self:
            rec.run_time = rec.hit_time * rec.no_hits * rec.no_men


class BomPrepOperation(models.Model):
    _name = 'bom.prep.operation'
    _description = 'Bom Prep Operation'

    mrp_workcenter_id = fields.Many2one('mrp.workcenter', 'Work Center')
    name = fields.Char('Prep Operation')
    time_mode = fields.Selection([
        ('auto', 'Compute based on tracked time'),
        ('manual', 'Set duration manually')], string='Duration Computation',
        default='manual')
    time_cycle_manual = fields.Float(
        'Manual Duration', default=60,
        help="Time in minutes:"
             "- In manual mode, time used"
             "- In automatic mode, supposed first time when there aren't any work orders yet")
    bom_id = fields.Many2one('mrp.bom', 'Bom')
    prep_operations = fields.Char('Prep Operations')
    detail_no = fields.Char('Detail No')
    prep_sequence = fields.Integer('Sequence')
    mrp_bom_line_id = fields.Many2one('mrp.bom.line', 'Bom Line')
