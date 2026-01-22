{
    'name':'EDP Projects',
    'category': 'Generic Modules/Others', 
    'summary': "Kringer Task List",
    'description': "Kringer show task for each employee for staff",
    'version': '1.0', 
    'depends': ['documents', 'project','edp_cost_analysis','timesheet_grid'],  
    'data': [
        'security/ir.model.access.csv',
        'views/project_task_view.xml',
        'views/documents_document_views.xml',
        'wizard/AllTaskAssigneeList.xml',
        'wizard/project_task_create_timesheet_views.xml'
    ],
    'demo': [ 
    ],
    'website': ' https://www.odoo.com/app/timesheet',    
    'license': 'LGPL-3',
    'installable':True,
    'application':True,
    'auto_install':False
}