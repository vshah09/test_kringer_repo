# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# YTI FIXME: This module should be named timesheet_enterprise
{
    'name': "EDP Job Planning",
    'summary': "Kringer Job Planning",
    'description': "Kringer Job Planning by week & by operations",
    'version': '1.0',
    'depends': ['mrp','verts_v16_kringer_order','mrp_workorder','edp_sales_module','verts_v16_workcenter'],
    'category': 'Generic Modules/Others',
    'sequence': 55,
    'data': [
         'security/ir.model.access.csv',
         'views/job_planning_menu.xml',
        #  'views/workcenter_employee_assign.xml',
        #  'views/gantt_view_allowed_employee_to_workcenter.xml',
         'views/mrp_production_view.xml',
         'views/mrp_workorder_views.xml',
         'wizard/work_order_wizard_view.xml'

    ],
    
    'demo': [
        
    ],
    'website': ' https://www.odoo.com/app/timesheet',      
    'assets': {
        'web.assets_backend': [
            # 'edp_job_planning/static/src/js/**/*',
        ]
    },
    'license': 'LGPL-3',
    'application':True,
    'installable': True,
}
