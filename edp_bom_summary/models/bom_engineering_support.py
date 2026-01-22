# -*- coding: utf-8 -*-

from odoo import models, fields


class BOMEngineeringSupportTask(models.Model):
    _name = 'bom.engineering.support.task'
    _description = 'BOM Engineering Support Task'

    bom_id = fields.Many2one('mrp.bom', string='BOM')
    bom_engineering_support_id = fields.Many2one('bom.engineering.support', string='Engineering Support Task', required=True)
    estimated_hour = fields.Float(string='Estimated Hour')
    blend_to_unit_time = fields.Boolean(string='Blend to Unit Time')


class BOMEngineeringSupport(models.Model):
    _name = 'bom.engineering.support'
    _description = 'BOM Engineering Support'

    name = fields.Char(string="Name", required=True, translate=True)
    estimated_hour = fields.Float(string='Estimated Hour')
    work_category_id = fields.Many2one('bom.engineering.support.category', string='Work Category')


class BOMEngineeringSupportCategory(models.Model):
    _name = 'bom.engineering.support.category'
    _description = 'BOM Engineering Support Category'

    name = fields.Char(string='Name', required=True, translate=True)
    code = fields.Char(string='Code', required=True)
