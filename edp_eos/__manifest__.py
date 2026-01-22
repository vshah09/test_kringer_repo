# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# YTI FIXME: This module should be named timesheet_enterprise
{
    'name': "EDP EOS ",
    'summary': "EDATAPlus EOS Management Tool",
    'description': "To handle L10 Meetings for Organization",
    'version': '1.0',
    'depends': ['project','edp_project'],
    'category': 'Generic Modules/Others',
    'sequence': 30,
    'data': [
            'security/ir.model.access.csv',  
            'views/eos_view.xml', 
            'views/eos_templates.xml', 
    ],
    'demo': [
        
    ],

    'website': '',
    'installable': True,
    'assets': {
        'web.assets_backend': [
            'edp_eos/static/src/xml/**/*',
        ]
    },
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
    
}
