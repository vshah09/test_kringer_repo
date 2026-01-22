# -*- coding: utf-8 -*-

{
    'name': 'Edp Org Chart',
    'version': '18.0.0.0',
    'category': 'Generic Modules/Others',
    'author': '',
    'summary': '',
    'website': '',
    'description': """
    """,
    'depends': ['base','hr'],
    'data': [
       
       
        'security/ir.model.access.csv',
        'views/org_my_chart_view.xml',
        'views/accountability_chart_views.xml',
        'views/menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'edp_org_chart/static/src/css/custom_css.css',
        ],
    },
    
    'demo': [],
    'images': [],
   
    'application': True,
    'installable': True,
    'auto_install': False,
    'license': 'OPL-1',
}
