
{
    'name': 'EDP sales Module',
    'version': '1.0',
    'category': 'Generic Modules/Others',
    'sequence': 25,
    'depends' : ['verts_v16_kringer_order'],
   'description': """
        This sales module will be used to add a option to import engineering,shop floor task in support task tab of job order form.
    """,
  
    'data': [
        'security/ir.model.access.csv',
        'report/sale_report_inherited.xml',
        'views/sale_order_view.xml',
        'views/support_task_line.xml',
        'views/engineering_task_view.xml',
        'views/loading_engineering_task.xml',
        'views/shop_floor_task_view.xml',
        'views/loading_shop_floor_task.xml',
        'views/mrp_bom_line_view.xml',
        'wizard/import_engineering_task_wizard_view.xml',
        'wizard/import_shop_floor_task_wizard_view.xml',
        'wizard/copy_existing_components_wizard_view.xml',
        'static/src/js/custom_tree_view.js',
    ],
    'demo' : [

    ],
    
    'installable': True,
    'assets': {
        
    },
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
    'auto_install':False

}
