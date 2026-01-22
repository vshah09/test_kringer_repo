# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2011-2015 Verts Services India Pvt. Ltd. (<http://www.verts.co.in>)
#    Copyright (C) 2004-2010 OpenERP SA (<http://www.openerp.com>)
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>
#
##############################################################################

{
    'name': 'Verts V16 Kringer Order',
    'version': '18.0.0.1',
    'category': 'Order',
    "sequence": '16',
    'complexity': 'easy',
    'license': 'LGPL-3',
    'category': 'Generic Modules/Others',
    'description': """Verts - Product Customizations
    TASK ID - 4508472""",
    'author': 'Odoo PS',
    'depends': ['web', 'sale_management', 'sale_mrp', 'purchase_mrp', 'project', 'hr_timesheet',
                'documents', 'verts_v16_kringer_product'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/sequence.xml',
        'data/workcenter_data.xml',
        'views/job_order_view.xml',
        'views/release_order_view.xml',
        'views/mrp_bom_line_view.xml',
        'views/mrp_views.xml',
        'views/sale_order_view.xml',
        'views/purchase_order_view.xml',
        'views/project_view.xml',
        'views/product_view.xml',
        'views/res_partner.xml',
        'views/res_user.xml',
        'views/revision_type_view.xml',
        'views/prep_operation_view.xml',
        'views/configuration.xml',
        # 'wizards/copy_existing_components_wizard_view.xml',
        'wizards/prep_operation_wizard.xml',
        'wizards/process_wo.xml',
    ],
    "assets": {
        'web.assets_backend': [
            'verts_v16_kringer_order/static/src/css/auto_fill.css',
            'verts_v16_kringer_order/static/src/scss/Listview_sticky_header.scss',
            'verts_v16_kringer_order/static/src/js/auto_fill.js',
            'verts_v16_kringer_order/static/src/js/worck_center_kanaban_button.js',
            'verts_v16_kringer_order/static/src/js/hide_button.js',
            'verts_v16_kringer_order/static/src/xml/auto_fill.xml',
            'verts_v16_kringer_order/static/src/xml/worck_center_kanaban_button.xml'
        ],
    },
    'installable': True,
}
