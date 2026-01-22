
{
    'name': 'Shipping Delivery',
    'version': '1.0',
    'category': 'Generic Modules/Others',
    'depends' : ['edp_cost_analysis','verts_v16_kringer_order','edp_job_reports','edp_bom_summary'],
    'sequence': 66,
    'description': """
        This module will be used to show different jobs and release order and their cost summary.
    """,
  
    'data': [
        'data/sequence.xml',
        'data/stock_picking_data.xml',
        'security/ir.model.access.csv',
        'report/report_deliveryslip_job_order.xml',
        'wizard/print_barcord_wizard_views.xml',
        'wizard/print_configured_barcode_wizard_views.xml',
        'wizard/print_product_shipping_labels_wizard.xml',
        'views/stock_picking_view.xml',
        'views/stock_lot_view.xml',
        'views/release_order_view.xml',
        'views/barcode_printer_list_view.xml',
        'views/job_order_view.xml'
    ],
    'demo' : [

    ],        
    'assets': {
        'web.assets_backend': [
            'edp_shipping_delivery/static/src/components/*',
        ],
    },
    'license': 'LGPL-3',   
    'installable': True, 
    'application':True,
    'auto_install':False
}
