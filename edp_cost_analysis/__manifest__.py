# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': "Edp Cost Analysis",

    'version': '1.0',

    'author': 'OdooPS',

    'category': 'Generic Modules/Others',
    'sequence': 70,
    'summary': 'Cost analysis',

    'description': """ """,

    'depends': ['edp_purchase_module','mrp_workorder_hr_account','edp_bom_support_task','edp_bom_summary'],
    'data': [
        'data/stock_picking_data.xml',
        'security/ir.model.access.csv',
        'report/purchase_order_pdf_template_inherited.xml',
        'views/job_order_view.xml',
        'views/work_order_report_view.xml',
        'views/purchase_order_line_view.xml',
        'views/support_task_costing_view.xml',
        'views/manufacturing_costing_view.xml',
        'views/release_order_view.xml',
        'views/stock_scrap_views.xml',
        'wizard/actual_material_cost_calculation_view.xml',
        'wizard/actual_support_task_cost_calculation_view.xml',
        'wizard/actual_manufacturing_cost_calculation_view.xml',
        'wizard/import_job_details_wizard_view.xml',
        'wizard/material_purchase_guide_wizard.xml',
        'wizard/vendor_selection_wizard_view.xml'
    ],
    # <!-- (MIG18) need to fix for Kringer migration to 18 -->
 
    # 'assets': {
    #     'web.assets_backend': [
    #         'edp_cost_analysis/static/src/js/tree_view_expand.js',
    #     ],
    # },

    'installable': True,
    'application':True,
    'license': 'OEEL-1',
}
