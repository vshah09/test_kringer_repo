# -*- coding: utf-8 -*-

{
    'name': 'Sales KPI Modules',
    'version': '18.0.0.0',
    'category': 'Generic Modules/Others',
    'author': '',
    'summary': '',
    'website': '',
    'description': """
    """,
    # 'depends': ['sale_stock', 'mrp', 'essex_weld_bom', 'crm','sale_crm', 'essex_weld_sale','essex_weld_shipping','hr','base','sale','essex_weld_user_access'],
    'depends': ['sale_stock', 'mrp','hr','base','sale'],
    # ,'populating_ms_word_template'
    'data': [
       
       
        'security/ir.model.access.csv',
        'views/estimating_score_card.xml',
        'views/sale_score_card.xml',
        'views/purchase_score_card.xml',
        'views/labour_hour_efficency_score_card.xml',
        'views/production_score_card.xml',
        'views/menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'edp_sale_kpi/static/src/css/custom_css.css',
        ],
    },
    
    'demo': [],
    'images': [],
   
    'application': True,
    'installable': True,
    'auto_install': False,
    'license': 'OPL-1',
}
