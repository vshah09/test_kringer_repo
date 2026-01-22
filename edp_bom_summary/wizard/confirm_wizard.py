
from odoo import models, fields, api, _


class ConfirmWizard(models.TransientModel):
    _name = 'confirm.wizard'
    _description = 'Confirmation Wizard'

    model_id = fields.Many2one('sale.order.line', string='Model')
    action_name = fields.Char(string='Action Name')

    def action_confirm(self):
        if self.action_name and self.model_id:
            getattr(self.model_id, self.action_name)()
        return {'type': 'ir.actions.act_window_close'}

    def action_cancel(self):
        return {'type': 'ir.actions.act_window_close'}