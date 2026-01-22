from odoo import api, models, fields

class project_project(models.Model):
    _inherit = 'project.project'

    is_eos_project = fields.Boolean("EOS Project",default=False)

    