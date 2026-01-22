
# -*- coding: utf-8 -*-

from odoo import models, fields ,api
from odoo.tools import groupby

class InboundFreightWizard(models.TransientModel):
    _name = 'inbound.freight.wizard'
    _description = 'Inbound Freight Wizard'

    cost_chart_id = fields.Many2one('summary.cost.chart', string='Cost Chart')
    inbound_freight_line_wizard_ids = fields.One2many('inbound.freight.line.wizard', 'wizard_id', string='Lines')

    @api.onchange('cost_chart_id')
    def _onchange_cost_chart_id(self):
        for rec in self:
            inbound_freight_line_wizard_dict = {}
            inbound_freight_line_wizard_lines = [(5,0,0)]
            for supplier, bom_lines in groupby(rec.cost_chart_id.bom_id.bom_line_ids.filtered(lambda bid: bid.partner_id and bid.product_id.purchased_component == True), lambda blid: blid.partner_id):
                freight_rate = 0
                for line in bom_lines:
                    if line.product_id.purchased_component:
                        freight_rate += line.freight_rate * line.no_truck_loads * line.currency_id.inverse_rate
                inbound_freight_line_wizard_lines.append((0, 0, {'supplier_id': supplier.id, 'inbound_freight': freight_rate}))
            rec.inbound_freight_line_wizard_ids = inbound_freight_line_wizard_lines


class InboundFreightLineWizard(models.TransientModel):
    _name = 'inbound.freight.line.wizard'
    _description = 'Inbound Freight Line Wizard'

    wizard_id = fields.Many2one('inbound.freight.wizard', string='Inbound Freight')
    supplier_id = fields.Many2one('res.partner', string='Supplier')
    inbound_freight = fields.Float(string='Inbound Freight')
