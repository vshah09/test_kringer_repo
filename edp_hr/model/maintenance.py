from odoo import  api,models,_


class MaintenanceEquipment(models.Model):
    _inherit = 'maintenance.equipment'

    def _prepare_maintenance_request_vals(self, date):
        vals = super()._prepare_maintenance_request_vals(date)  # Call the original method
        vals['description'] = self.note  # Add extra description
        return vals

  