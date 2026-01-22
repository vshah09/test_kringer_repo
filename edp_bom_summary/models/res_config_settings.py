# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    liquid_default_add_price_1 = fields.Float(string='Liquid Formula Price 1',digits=(12,3) ,default = 1.3  ,config_parameter='edp_bom_summary.liquid_default_add_price_1',help = "When We calculate Liquid Material Price Default Multiplication By this Value e.g Lb(counted liquid)*1.3*3.2"  )
    liquid_default_add_price_2 = fields.Float(string='Liquid Formula Price 2',digits=(12,3) ,default = 3.2, config_parameter='edp_bom_summary.liquid_default_add_price_2',help = "When We calculate Liquid Material Price Default Multiplication By this Value e.g Lb(counted liquid)*1.3*3.2" )
    liquid_default_add_price_mold = fields.Float(string='Liquid Formula Price Mold',digits=(12,3) ,default = 50, config_parameter='edp_bom_summary.liquid_default_add_price_mold',help = "When We calculate Liquid Material Price Default Multiplication By this Value e.g Lb(counted liquid)*50" )

    defaul_cad_labour_rate = fields.Float(string='Cad Labour Rate',digits=(12,4),default=75,config_parameter='edp_bom_summary.defaul_cad_labour_rate')
    defaul_support_task_hourly_rate = fields.Float(string='Support Task Hourly Rate',digits=(12,2),default=26.50,config_parameter='edp_bom_summary.defaul_support_task_hourly_rate')
    defaul_manufacruting_hourly_rate = fields.Float(string='Manufacturing Hourly Rate',digits=(12,2),default=26.50,config_parameter='edp_bom_summary.defaul_manufacruting_hourly_rate')

   

    iso_product_id = fields.Many2one('product.product','ISO Product',config_parameter='edp_bom_summary.iso_product_id')

   
   