# -*- coding: utf-8 -*-

from odoo import models, fields, api
import math
from datetime import date
from odoo.exceptions import ValidationError


class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'
    def copy_existing_components(self):
        default_bom_id = self.env.context.get('default_bom_id')
        

        copy_existing_component = self.env['copy.existing.components.wizard'].create(
            {'parent_bom_id': default_bom_id}
        )
        return {
            "type": "ir.actions.act_window",
            "res_model": "copy.existing.components.wizard",
            "view_mode": 'form',
            "name": "Copy Exiting Components",
            "res_id":copy_existing_component.id,
            "target": "new",
        }

    


