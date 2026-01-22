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
    'name': 'Verts V16 Kringer Product',
    'version': '1.0',
    'category': 'Product',
    "sequence": '16',
    'complexity': "easy",
    'license': 'LGPL-3',
    'category': 'Generic Modules/Others',
    'description': """
     Verts - Product Customizations
    """,
    'author': 'VERTS Services India Pvt. Ltd.',
    'website': 'www.verts.co.in',
    'depends': ['base','product','stock','mrp'],
    'init_xml': [],
    'data': [
        'views/product_category_view.xml'

    ],

    'demo_xml': [],
    'test': [
    ],
    'qweb': [
    ],
    'installable': True,
    'auto_install': False,
}
