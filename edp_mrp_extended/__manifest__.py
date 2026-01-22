# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': "Employees' time tracking on timesheet",

    'version': '1.0',

    'author': 'OdooPS',

    'category': 'Generic Modules/Others',
    'sequence': 17,
    'summary': 'Time tracking on timesheet of employee work in manufacturing',

    'description': """ """,

    'depends': ['mrp_workorder_hr_account', 'timesheet_grid','verts_v16_kringer_order','account_accountant'],
    
    'data': [
 
        # 'views/mrp_production_views.xml',

    ],
    'license': 'OEEL-1',
    'installable': True,
    'application':True,
    'auto_install':False
  
}
