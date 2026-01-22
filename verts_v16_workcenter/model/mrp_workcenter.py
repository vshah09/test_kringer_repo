from odoo import models, fields, api, _


class MrpWorkcenter(models.Model):
    _inherit = "mrp.workcenter"

    workcenter_type_id = fields.Many2one("mrp.workcenter.master", string="Workcenter Type")
    parent_id = fields.Many2one('mrp.workcenter')
    total_hours = fields.Float(string="Total workcenter hours")
    planned_hours = fields.Float(string="Planned hours")
    employee_hours = fields.Float(string="Employee hours")
    
    def open_workcenter(self):
        workcenter_id = self.id
        view_id = self.env.ref('verts_v16_workcenter.mrp_workcenter_view_from_gantt_view').id
        
        return {
            'name': self.name,
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mrp.workcenter',
            'view_id': view_id,
            'res_id': workcenter_id,
            'target': 'new',
        }




class MrpWorkcenterMaster(models.Model):
    _name = "mrp.workcenter.master"
    _rec_name = "name"


    name = fields.Char()

    _sql_constraints = [
        ('name_uniq', 'unique (name)', 'The name of the workcenter type be unique per company !')
    ]