# -*- coding: utf-8 -*-

from odoo import models, fields, api

import re


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    material_prefix = fields.Char('Material Prefix')
    thickness = fields.Float('Thickness')
    thickness_uom_id = fields.Many2one('uom.uom', default=lambda self: self.env['uom.uom'].search([('name', '=', 'in')]).id)
    length = fields.Float('Length')
    length_uom_id = fields.Many2one('uom.uom', default=lambda self: self.env['uom.uom'].search([('name', '=', 'in')]).id)
    width = fields.Float('Width')
    width_uom_id = fields.Many2one('uom.uom', default=lambda self: self.env['uom.uom'].search([('name', '=', 'in')]).id)
    product_description = fields.Char('Descriptions ',tracking=True)
    formula_type_id = fields.Many2one('formula.type', 'Formula Type',tracking=True)
    is_intermediate_product = fields.Boolean("Inter Mediate")
    product_sequence = fields.Char()

    @api.model_create_multi
    def create(self, vals_list):
        products = super().create(vals_list)
        for product in products:
            if product.categ_id.type == 'fg':
                product.product_sequence = self.env['product.product'].search([('product_tmpl_id','=',product.id)],limit=1).product_sequence
                product.is_storable = True
                if product.product_sequence:
                    name = product.name
                    pattern = r'-S0-(\d{4})'
                    match = re.search(pattern, product.name)
                    if match:
                            name = re.sub(pattern, '', name)
                    name  = name + "-" + product.product_sequence if product.product_sequence else ''
                    product.name = name
            if product.categ_id.type == 'sg':
                formula_type_id = self.env['formula.type'].search([('name', '=', 'EACH'),('code', '=', '3')])
                if formula_type_id:
                    product.formula_type_id = formula_type_id.id
        return products

    @api.onchange('material_prefix', 'thickness', 'length', 'width', 'product_description', 'thickness_uom_id', 'length_uom_id', 'width_uom_id')
    def _onchange_names(self):
        thickness = []
        if self.thickness:
            thickness.append(
                ' ' + str(int(self.thickness)) + str(
                    self.thickness_uom_id.name) if self.thickness.is_integer() else str(self.thickness) + str(
                    self.thickness_uom_id.name))
        if self.length:
            thickness.append(' ' + (str(int(self.length))) + str(
                self.length_uom_id.name) if self.length.is_integer() else (str(self.length)) + str(
                self.length_uom_id.name))
        if self.width:
            thickness.append(' ' + (str(int(self.width))) + str(
                self.width_uom_id.name) if self.width.is_integer() else (str(self.width)) + str(
                self.width_uom_id.name))
        dimention_name = "X".join(thickness) if thickness else ''
        if self.material_prefix and dimention_name:
            self.name = str(
                self.material_prefix if self.material_prefix else '') + ":" + dimention_name + "-" + " " + str(
                self.product_description if self.product_description else '')
            

class ProductProduct(models.Model):
    _inherit = 'product.product'

    product_sequence = fields.Char()
    # formula_type_id = fields.Many2one('formula.type', 'Formula Type',tracking=True)
    formula_type_id = fields.Many2one(related='product_tmpl_id.formula_type_id',string='Formula Type',tracking=True, store=True)

    @api.model_create_multi
    def create(self, vals_list):
        products = super(ProductProduct, self).create(vals_list)
        for product in products:
            if product.categ_id.type == 'fg':
                product.is_storable = True
                if  not product.product_sequence :
                    product.product_sequence = self.env['ir.sequence'].next_by_code('product.template')
                    # Define a regular expression pattern to match the product sequence
                    if product.product_sequence:
                        name = product.name
                        pattern = r'-S0-(\d{4})'
                        match = re.search(pattern, product.name)
                        if match:
                            name = re.sub(pattern, '', name)
                        name  = name + "-" + product.product_sequence if product.product_sequence else ''
                        product.name = name
            if product.categ_id.type == 'sg':
                formula_type_id = self.env['formula.type'].search([('name', '=', 'EACH'),('code', '=', '3')])
                if formula_type_id:
                    product.formula_type_id = formula_type_id.id
        return products

    @api.onchange('material_prefix', 'thickness', 'length', 'width', 'product_description', 'thickness_uom_id', 'length_uom_id', 'width_uom_id')
    def _onchange_names(self):
        thickness = []
        if self.thickness:
            thickness.append(
                ' ' + str(int(self.thickness)) + str(
                    self.thickness_uom_id.name) if self.thickness.is_integer() else str(self.thickness) + str(
                    self.thickness_uom_id.name))
        if self.length:
            thickness.append(' ' + (str(int(self.length))) + str(
                self.length_uom_id.name) if self.length.is_integer() else (str(self.length)) + str(
                self.length_uom_id.name))
        if self.width:
            thickness.append(' ' + (str(int(self.width))) + str(
                self.width_uom_id.name) if self.width.is_integer() else (str(self.width)) + str(
                self.width_uom_id.name))
        dimention_name = "X".join(thickness) if thickness else ''
        if self.material_prefix and dimention_name:
            self.name = str(
                self.material_prefix if self.material_prefix else '') + ":" + dimention_name + "-" + " " + str(
                self.product_description if self.product_description else '')


class UoM(models.Model):
    _name = 'uom.uom'
    _inherit = ['uom.uom',"mail.thread"]
    
    
    name = fields.Char('Unit of Measure', required=True, translate=True,tracking=True)
    category_id = fields.Many2one(
        'uom.category', 'Category', required=True, ondelete='restrict',tracking=True,
        help="Conversion between Units of Measure can only occur if they belong to the same category. The conversion will be made based on the ratios.")
    factor = fields.Float(
        'Ratio', default=1.0, digits=0, required=True,tracking=True,  # force NUMERIC with unlimited precision
        help='How much bigger or smaller this unit is compared to the reference Unit of Measure for this category: 1 * (reference unit) = ratio * (this unit)')
    factor_inv = fields.Float(
        'Bigger Ratio', compute='_compute_factor_inv', digits=0,  # force NUMERIC with unlimited precision
        readonly=True, required=True,tracking=True,
        help='How many times this Unit of Measure is bigger than the reference Unit of Measure in this category: 1 * (this unit) = ratio * (reference unit)')
    rounding = fields.Float(
        'Rounding Precision', default=0.01, digits=0, required=True,tracking=True,
        help="The computed quantity will be a multiple of this value. "
             "Use 1.0 for a Unit of Measure that cannot be further split, such as a piece.")
    active = fields.Boolean('Active', tracking=True, default=True, help="Uncheck the active field to disable a unit of measure without deleting it.")
    uom_type = fields.Selection([
        ('bigger', 'Bigger than the reference Unit of Measure'),
        ('reference', 'Reference Unit of Measure for this category'),
        ('smaller', 'Smaller than the reference Unit of Measure')], 'Type',
        default='reference', required=True,tracking=True)
    ratio = fields.Float('Combined Ratio', compute='_compute_ratio', inverse='_set_ratio', store=False,tracking=True)

    essex_code = fields.Char('Essex Code',tracking=True)