# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.


{
    'name': 'Kringer Master Data',
    'version': '1.0',
    'category': 'Generic Modules/Others',
    'sequence': 75,
    'summary': 'Kringer Mandetory Master Data',
    'website': 'https://www.odoo.com/app/crm',
    'depends': [
        'base_setup',
        'web',        
        'mrp',
        'hr',
        'product',
        'sale',
        'timesheet_grid',
        'verts_v16_kringer_order'
    ],
    'data': [   
        # 'security/ir.model.access.csv',     
        # 'data/machine_data_work_center.xml',
        # 'data/hr.contract.type.csv',
        # 'data/product.category.csv',
        # 'data/formula.type.csv',
        # 'data/vehicle.type.csv',
        # 'data/prep.operation.csv',
        # 'data/uom.category.csv',
        # 'data/uom.uom.csv',
        # 'model/product.template.csv',
        # 'model/res.partner.csv',
        # '../../../csv_files/res.partner.csv',

        # c:\Users\jinal.godhani\source\csv_files\res.partner.csv
        # C:\Users\jinal.godhani\source\repos\kringer_industrial\kringer_master_data
        
        # '../../../res.partner.csv',
        # 'model/res.users.csv',
        # 'model/hr.department.csv',
        # 'model/hr.job.csv',
        # 'data/hr_employeee_data.xml',
        # 'model/hr.employee.csv',

        
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
