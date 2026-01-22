# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# YTI FIXME: This module should be named timesheet_enterprise
{
    'name': "EDP Phone List",
    'summary': "Kringer Phone List",
    'description': "Kringer All Phone List",
    'version': '18.0.0.1',
    'depends': ['hr_holidays','website_slides','hr_skills_slides','maintenance','hr_expense'],
    'category': 'Generic Modules/Others',
    'sequence': 30,
    'data': [
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'views/employee_id_hr_employee.xml',
        'views/kringer_phone_list.xml',
        'report/hr_employee_phone_list_report.xml',
        'report/hr_employee_phone_list_template.xml',
        'report/report_invoice_inherit.xml',
        'views/slide_channel_partner_views.xml',
        'views/hr_employee_views.xml',
        'views/hr_expense_views.xml',
        'views/account_views.xml',
        'wizard/hr_resume_line_wizard.xml',
        'views/income_report.xml'
        
        
    ],
    'demo': [
        
    ],

    'website': ' https://www.odoo.com/app/timesheet',
    'installable': True,
    'assets': {
        'web.assets_backend': [
            'edp_hr/static/src/xml/**/*',
        ]
    },
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
    
}
