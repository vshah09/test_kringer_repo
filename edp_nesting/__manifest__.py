
# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# YTI FIXME: This module should be named timesheet_enterprise
{
    'name': "Edp Nesting Tool",
    'summary': "EDP Nesting Tool",
    'description': "EDP Nesting Tool",
    'version': '1.0',
    'depends':  ['base'],
    'category': 'Generic Modules/Others',
    'sequence': 22,
    'data': [
        'security/ir.model.access.csv',
        'views/material_nesting_calculater.xml'
    ],
    'demo': [      
    ],
    'website': ' https://www.odoo.com/app/timesheet',        
    'assets': {
        'web.assets_backend': [
                'edp_nesting/static/src/custom.css',
        ],
    },
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
    'auto_install':False    
}
