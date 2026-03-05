
{
    'name': 'Jobs',
    'version': '1.0',
    'category': 'Generic Modules/Others',
    'sequence': 45,
    'depends' : ['verts_v16_kringer_order','edp_cost_analysis','edp_job_planning','web'],
    'description': """
        This module will be used to show different jobs and release order and their cost summary.
    """,
  
    'data': [
        'security/ir.model.access.csv',
        'views/job_costing_view.xml',
        'views/job_order_view.xml',
        'wizard/job_costing_simulator_wizard_view.xml',
        'views/menu.xml',
        'views/mrp_production.xml',
        'views/partner_view.xml',
        'views/release_order_view.xml',
        'views/job_shipping_tab.xml',
        
    ],
    'demo' : [

    ],    
    'assets': {
        'web.assets_backend': [
                # 'edp_jobs/static/src/js/background_color.js',
                # 'edp_jobs/static/src/css/background_css.js',
        ],
    },
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
    'auto_install':False
}
