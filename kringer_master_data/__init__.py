# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models as odoo_models,api

from . import model


# def _create_product_barcode_sequence(cr, registry):
#     env = api.Environment(cr, odoo_models.SUPERUSER_ID, {})
#     env['ir.sequence']._create_product_barcode_sequence()

# def post_init_hook(cr, registry):
#     cr.after('auto_generate_barcode', _create_product_barcode_sequence)