# -*- coding: utf-8 -*-

from odoo import models, fields, api


class PrepOperationWizard(models.TransientModel):
    _name = 'prep.operation.wizard'
    _description = 'Prep Operation Wizard'

    bom_id = fields.Many2one('mrp.bom', 'Bom')
    prep_operation_line_wizard_ids = fields.One2many('prep.operation.line.wizard', 'prep_operation_wizard_id', 'Pep Operation')

    @api.model
    def default_get(self, fields_list):
        result = super(PrepOperationWizard, self).default_get(fields_list)
        prep_operations = self.env['prep.operation'].search([])
        line_value_list = []
        for prep_operation in prep_operations:
            record_data = (0, 0, {
                'name': prep_operation.name,
                'hit_time': prep_operation.hit_time,
                'no_hits': prep_operation.no_hits,
                'no_men': prep_operation.no_men,
                'setup_time': prep_operation.setup_time,
                'short_name': prep_operation.short_name,
                'mrp_workcenter_id': prep_operation.mrp_workcenter_id.id if prep_operation.mrp_workcenter_id else False
            })
            line_value_list.append(record_data)
        result['prep_operation_line_wizard_ids'] = line_value_list
        return result

    def action_add_operation(self):
        for bom_prep_operation_line in self.prep_operation_line_wizard_ids:
            if bom_prep_operation_line.select_operation:
                operation_record = self.env['mrp.routing.workcenter'].create({
                    'bom_id': self.bom_id.id,
                    'name': bom_prep_operation_line.name,
                    'workcenter_id': bom_prep_operation_line.mrp_workcenter_id.id if bom_prep_operation_line.mrp_workcenter_id else False,
                    'time_cycle_manual': bom_prep_operation_line.run_time
                })


class PrepOperationLineWizard(models.TransientModel):
    _name = 'prep.operation.line.wizard'
    _description = 'Prep Operation Line Wizard'

    name = fields.Char('Name')
    prep_operation_wizard_id = fields.Many2one('prep.operation.wizard', 'Prep Operation')
    hit_time = fields.Float('Hit Time', default=1)
    no_hits = fields.Float('No.Of Hits', default=1)
    no_men = fields.Float('No Of Men', default=1)
    setup_time = fields.Float('Set Up Time', default=30)
    short_name = fields.Char('Shor Name')
    run_time = fields.Float('Run Time', compute="_compute_runt_time")
    mrp_workcenter_id = fields.Many2one('mrp.workcenter', 'Work Center')
    select_operation = fields.Boolean('Select')

    @api.depends('hit_time', 'no_hits', 'no_men')
    def _compute_runt_time(self):
        for rec in self:
            rec.run_time = rec.hit_time * rec.no_hits * rec.no_men
