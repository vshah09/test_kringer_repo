# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Bom Summary',
    'version': '1.0',
    'category': 'Generic Modules/Others',
    'sequence': 40,
    'depends': ['mrp','purchase','verts_v16_kringer_order','edp_bom_support_task','base','web'],
    
    'description': """
        This is going to add a summary page on BOM.
    """,
    'data': [
        'security/ir.model.access.csv',
        'data/data.xml',
        # 'views/assets.xml',
        'report/report_mrp_bom_inherited.xml',
        'views/mrp_bom_line_view.xml',
        'views/bom_summary_inherit.xml',
        'views/mrp_bom_locked_view.xml',
        'views/product_view.xml',
        'views/sale_order_view.xml',
        'views/bom_liquid_table.xml',
        'views/bom_line_product_template_views.xml',
        'views/res_config_setting_views.xml',
        'views/mrp_routing_views.xml',
        'views/bin_master_view.xml',
        'wizard/bin_calculation_wizard_view.xml',
        'wizard/prep_labour_calculation_wizard_view.xml',
        'wizard/inbound_freight_wizard_view.xml',
        'wizard/prep_operation_wizard.xml',
        'wizard/import_mold_details_wizard_view.xml',
        'wizard/duplicate_order_line_wizard_view.xml',
        'wizard/mrp_routing_prep_operation_wizard_view.xml',
        'wizard/confirm_wizard.xml'
        # 'static/src/js/open_wizard.js',

    ],
    'demo' : [

    ],
    'css':[
        'static/src/css/my_custom_tree_view.css',
    ],    
    'assets': {
        'web.assets_backend': [
            # <!-- (MIG18) need to fix for Kringer migration to 18 -->
 
            # 'edp_bom_summary/static/src/js/collapse_group.js',
            # 'edp_bom_summary/static/src/js/checkbox_list_renderer.js',
            'edp_bom_summary/static/src/js/custom_summary_detail_table_widget.js',
            'edp_bom_summary/static/src/js/o2_tree_view.js',
            # 'edp_bom_summary/static/src/js/summary_detail_group.js',
            'edp_bom_summary/static/src/css/bom_summary.css',
            # 'edp_bom_summary/static/src/js/draggable.js',
            # 'edp_bom_summary/static/src/js/bom_line_form_view.js',
            # 'edp_bom_summary/static/src/js/list_widget.js',
            # 'edp_bom_summary/static/src/js/cost_summary_table_widget.js',
            # 'edp_bom_summary/static/src/js/open_wizard.js',
            'edp_bom_summary/static/src/js/x2many_fields_demo.js'
        ],
    },
    'license': 'LGPL-3',
    'images':['static/description/icon.png'],
    'installable':True,
    'application':True,
    'auto_install':False
}
