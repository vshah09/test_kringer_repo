# -*- coding: utf-8 -*-
##############################################################################

{
    'name': "verts_v16_workcenter",
    'summary': "Kringer Job Planning",
    'description': "Kringer Job Planning by week & by operations",
    'version': '1.0',
    'license': 'LGPL-3',
    'depends': ['mrp','verts_v16_kringer_order','web', 'resource', 'mrp_workorder_hr_account'],
    'category': 'Generic Modules/Others',
    'data': [

            'security/security.xml',
            'security/ir.model.access.csv',
            'data/data.xml',
            'views/mrp_workcenter.xml',
            'views/mrp_workorder.xml',
            'views/hr_view.xml',
            # 'views/dashboard_view.xml',
            'views/shift_roster_view.xml',
            'views/gantt_view_allowed_employee_to_workcenter.xml',
            'views/workcenter_employee_assign.xml',
            'wizards/copy_shift_roster.xml',
            'wizards/copy_working_hours.xml',
            'wizards/copy_shift_employee.xml',
    ],   
    'assets': {
        # 'web.assets_backend': [
        #     'verts_v16_workcenter/static/src/js/**/*',
        #     'verts_v16_workcenter/static/src/xml/**/*',
        #     'verts_v16_workcenter/static/src/css/**/*',
        # ]
    },
    'installable': True,
    'auto_install': False,
}
