# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# YTI FIXME: This module should be named timesheet_enterprise
{
    'name': "EDP Job Reports",
    'summary': "Kringer Job Reports",
    'description': "Kringer Job Reports of Day in Review",
    'version': '1.0',

    'depends': ['edp_jobs','edp_mrp_extended'],
    'category': 'Generic Modules/Others',
    'sequence': 60,
    'data': [
                'security/ir.model.access.csv',
                'views/day_in_review_report_menu.xml',
                'views/prep_master_report.xml',
                'views/job_order_view.xml',
                'views/job_labour_hour_report.xml',
                'views/inventory_lot_container_number_report.xml',
                'views/release_order.xml',
                'views/labour_hour_menu_views.xml',
                'views/sale_order_view.xml',
                'views/built_qty_report.xml',
                'views/account_menuitem.xml',
                'wizard/jobs_production_schedule_wizard_view.xml',
                'wizard/sales_customer_report_wizard_view.xml',
                'wizard/jobs_purchase_status_report_wizard_view.xml',
                'wizard/job_material_purchase_report_view.xml',
                'wizard/file_converter_wizard_view.xml'
    ],    

    'demo': [
        
    ],
    'website': ' https://www.odoo.com/app/timesheet',    
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
    
}
