# -*- coding: utf-8 -*-
{
    'name': 'EDP Bom Support Task Module',
    'version': '18.0.1.0.0',
    'category': 'Generic Modules/Others',
    'sequence': 35,
    'depends' : ['purchase_mrp','verts_v16_kringer_order'],
    'description': """
        This module will be used to add a support task page in bill of material section.
        TASK ID - 4508474
    """,
    'data': [
        'security/ir.model.access.csv',
        'views/support_task_line.xml',
        'views/bom_support_task.xml',
        'views/project_task_kanban_filter_task.xml'
    ],
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
}