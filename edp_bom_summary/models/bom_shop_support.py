# -*- coding: utf-8 -*-

from odoo import models, fields


class BOMShopSupportTask(models.Model):
    _name = 'bom.shop.support.task'
    _description = 'BOM Shop Support Task'

    bom_id = fields.Many2one('mrp.bom', string='BOM')
    bom_shop_support_id = fields.Many2one('bom.shop.support', string='Shop Support Task', required=True)
    estimated_hour = fields.Float(string='Estimated Hour')
    blend_to_unit_time = fields.Boolean(string='Blend to Unit Time')


class BOMShopSupport(models.Model):
    _name = 'bom.shop.support'
    _description = 'BOM Shop Support'

    name = fields.Char(string="Name", required=True, translate=True)
    estimated_hour = fields.Float(string='Estimated Hour')
    work_category_id = fields.Many2one('bom.shop.support.category', string='Work Category')


class BOMShopSupportCategory(models.Model):
    _name = 'bom.shop.support.category'
    _description = 'BOM Shop Support Category'

    name = fields.Char(string='Name', required=True, translate=True)
    code = fields.Char(string='Code', required=True)
