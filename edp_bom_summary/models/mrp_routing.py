from odoo import models, fields, api, _
import math
from datetime import datetime, date


class MrpRoutingWorkcenter(models.Model):
    _inherit = 'mrp.routing.workcenter'

    setup_time = fields.Float("Set Up Time")

    run_time_data = fields.Char('Run Time Data',default='1*1*1')

    def action_change_operation_parameter(self):
        for rec in self:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Prep Operation Parameter',
                'res_model': 'mrp.routing.prep.operation.wizard',
                'view_mode': 'form',
                "view_id": self.env.ref('edp_bom_summary.view_mrp_routing_prep_operation_wizard_form').id,
                'context': {'default_mrp_routing_workcenter_id': rec.id},
                'target': 'new'
            }