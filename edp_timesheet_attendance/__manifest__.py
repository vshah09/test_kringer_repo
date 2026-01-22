# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': "EDP Timesheets/attendances reporting",
    'description': """
        Module will update the existing timesheet and attendance module.
    """,
    'category': 'Generic Modules/Others',
    'version': '1.0',
    'depends': ['hr_timesheet_attendance','mail','hr_attendance','timesheet_grid','planning','mrp','project','base','edp_project','edp_job_reports','edp_hr','base_user_role'],
    'data': [
        'security/ir.model.access.csv',
        'security/user_group_security.xml',
        'data/attendance_variance_reasons_data.xml',
        'data/cron.xml',
        'views/hr_attendance_view.xml',
        'views/edp_hr_timesheet_attendance_report_view.xml',
        'views/hr_employee_view.xml',
        'views/res_config_settings_view.xml',
        'views/planning_slot_view.xml',
        'views/attendance_variance_reasons_views.xml',
        'views/early_start_review_view.xml',
        'views/late_start_review_view.xml',
        'views/late_finish_review_view.xml',
        'views/planning_views.xml',
        'report/edp_hr_timesheet_attendance_report_pdf.xml',
        'wizard/attendance_timesheet_approval_wizard_view.xml',
        'wizard/attendance_refuse_submit_wizard_view.xml',
        'wizard/attendance_refuse_wizard_view.xml',
        'wizard/employee_work_screen_view.xml',
    ],
    'assets': {
        'web.assets_backend': [
            # <!-- (MIG18) need to fix for Kringer migration to 18 -->
            'edp_timesheet_attendance/static/src/component/**/*',
            # 'edp_timesheet_attendance/static/src/js/remove_control_panel.js',
            # 'edp_timesheet_attendance/static/src/xml/remove_control_panel.xml',
            # 'edp_timesheet_attendance/static/src/js/edp_greeting_message.js',
            # 'edp_timesheet_attendance/static/src/js/edp_my_attendances.js',
            'edp_timesheet_attendance/static/src/css/*',
        ]
    },
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
    'auto_install':False 
}
