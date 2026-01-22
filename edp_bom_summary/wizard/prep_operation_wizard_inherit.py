from odoo import models, fields, api


class PrepOperationWizard(models.TransientModel):
    _inherit = 'prep.operation.wizard'

    def action_add_operation(self):
        for bom_prep_operation_line in self.prep_operation_line_wizard_ids:
            if bom_prep_operation_line.select_operation:
                operation_record = self.env['mrp.routing.workcenter'].create({
                    'bom_id': self.bom_id.id,
                    'name': bom_prep_operation_line.name,
                    'workcenter_id': bom_prep_operation_line.mrp_workcenter_id.id if bom_prep_operation_line.mrp_workcenter_id else False,
                    'time_cycle_manual': bom_prep_operation_line.run_time,
                    'setup_time':bom_prep_operation_line.setup_time,
                    'run_time_data': '*'.join([str(bom_prep_operation_line.hit_time),str(bom_prep_operation_line.no_hits),str(bom_prep_operation_line.no_men)]),
                })
