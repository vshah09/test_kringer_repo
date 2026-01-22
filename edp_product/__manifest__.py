
# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# YTI FIXME: This module should be named timesheet_enterprise
{
    'name': "Edp Product",
    'summary': "Kringer Phone List",
    'description': "Kringer Product Validation",
    'version': '1.0',
    'depends':  ['base','product','stock','verts_v16_kringer_order'],
    'category': 'Generic Modules/Others',
    'sequence': 20,
    'data': [
        
        'views/product_view.xml',
        'views/custom_menu_vehicle_type.xml',
        "security/sale_security.xml",
        "wizard/product_change_uom_view.xml",
        "security/ir.model.access.csv",
        "views/stock_valuation_layer_views.xml",
        "views/stock_quantity_history.xml"


    ],
    'demo': [
        
    ],
    'website': ' https://www.odoo.com/app/timesheet',    
    'installable': True,
    'assets': {
        
    },
    'license': 'LGPL-3',    
    'application':True,
    'auto_install':False
}
