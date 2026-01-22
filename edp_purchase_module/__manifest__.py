
{
    'name': 'EDP Purchase Module',
    'version': '1.0',
    'category': 'Generic Modules/Others',
    'sequence': 50,
    'depends' : ['base','purchase','verts_v16_kringer_order'],
        
    'description': """
            This Purchase module will be used to add different fields in different forms.
        """,
        'js':[
            'static\src\js\on_checkbox_clicked.js'
        ],
        'data': [
            'security/ir.model.access.csv',
            'data/sequence.xml',
            'report/purchase_order_pdf_template.xml',
            'report/purchase_order_pdf_views.xml',
            'report/request_for_quotation_pdf_template.xml',
            'wizard/import_details_wizard_view.xml',
            'wizard/purhcase_order_report_wizard_view.xml',
            'views/loading_shipping_information.xml',
            'views/purchase_order_line_view.xml',
            'views/purchase_order_view.xml',
            'views/res_partner_view.xml',
            'views/shipping_information_view.xml',
            'views/billing_shipping_view.xml',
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
