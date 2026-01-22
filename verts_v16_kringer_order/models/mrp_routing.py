# -*- coding: utf-8 -*-

from odoo import models, fields


class MrpRoutingWorkcenter(models.Model):
    _inherit = 'mrp.routing.workcenter'

    prep_sequence = fields.Integer("Sequence ")
