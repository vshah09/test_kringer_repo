# Copyright 2014 ABF OSIELL <http://osiell.com>
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).


{
    "name": "User roles",
    "version": "18.0.0.1",
    "category": "Generic Modules/Others",
    "author": "ABF OSIELL, Odoo Community Association (OCA)",
    "license": "LGPL-3",        
    "website": "https://www.odoo.com/app/timesheet",
    "depends": ["base","sign","survey","edp_job_reports"],
    # "depends": ["base","sign","survey"],
    "data": [
        "data/ir_module_category.xml",
        "data/group_of_users.xml",
        "data/res.users.role.csv",
        "security/ir.model.access.csv",
        "data/ir_cron.xml",
        "views/role.xml",
        "views/user.xml",
        "views/group.xml"
    ],
    'assets': {
        'web.assets_backend': [
            # 'base_user_role/static/scss/style.scss',
        ],
    },
    "installable": True,
    'application':True,
    'auto_install':False
}
