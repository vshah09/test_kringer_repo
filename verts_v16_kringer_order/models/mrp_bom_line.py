# -*- coding: utf-8 -*-

from odoo import models, fields, api
import math
from datetime import date
from odoo.exceptions import ValidationError


class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'


    @api.depends('formula_type_id', 'bom_length', 'bom_width', 'material_type', 'material_weight', 'unit_quantity')
    def compute_rack_weight(self):
        """ To compute Rack Weight in BOM lines """
        for rec in self:
            rec.rack_weight = 0.0
            formula_type_code = rec.formula_type_id and rec.formula_type_id.code
            weight = rec.material_weight
            if formula_type_code and formula_type_code == '1':
                rec.rack_weight = ((rec.bom_length / 12) * weight * rec.unit_quantity)
            elif formula_type_code and formula_type_code == '2':
                rec.rack_weight = ((rec.bom_length * rec.bom_width / 144) * weight * rec.unit_quantity)
            elif formula_type_code and formula_type_code == '3':
                rec.rack_weight = (weight * rec.unit_quantity)
            elif formula_type_code and formula_type_code == '4':
                rec.rack_weight = ((rec.bom_length / 12) * (weight * rec.unit_quantity) / 2)
            elif formula_type_code and formula_type_code == '5':
                rec.rack_weight = ((rec.bom_length * rec.bom_width / 144) * (weight * rec.unit_quantity) / 2)
            elif formula_type_code and str(formula_type_code) in ['6', '7']:
                rec.rack_weight = ((rec.bom_length * rec.bom_width / 144) * weight * rec.unit_quantity)
            else:
                rec.rack_weight = 0.0

    @api.depends('formula_type_id', 'stock_length', 'stock_width', 'material_type', 'material_weight', 'total_pieces')
    def compute_raw_weight(self):
        """ To compute Raw Weight in BOM lines """
        for rec in self:
            rec.raw_weight = 0.0
            formula_type_code = rec.formula_type_id and rec.formula_type_id.code
            weight = rec.material_weight
            if formula_type_code and formula_type_code == '1':
                rec.raw_weight = (rec.stock_length / 12 * weight * rec.total_pieces)
            elif formula_type_code and formula_type_code == '2' and rec.stock_length != 0 and rec.stock_width != 0:
                rec.raw_weight = (rec.stock_length * rec.stock_width / 144 * weight * rec.total_pieces)
            elif formula_type_code and formula_type_code == '3':
                rec.raw_weight = (weight * rec.total_pieces)
            elif formula_type_code and formula_type_code == '4':
                rec.raw_weight = (rec.stock_length / 12 * weight * rec.total_pieces)
            elif formula_type_code and formula_type_code == '5' and rec.stock_length != 0 and rec.stock_width != 0:
                rec.raw_weight = (rec.stock_length * rec.stock_width / 144 * weight * rec.total_pieces)
            elif formula_type_code and formula_type_code == '6' and rec.stock_length != 0 and rec.stock_width != 0:
                rec.raw_weight = (rec.stock_length * rec.stock_width / 144 * weight * rec.total_pieces)
            elif formula_type_code and formula_type_code == '7' and rec.stock_length != 0 and rec.stock_width != 0:
                rec.raw_weight = (rec.stock_length * rec.stock_width / 144 * weight * rec.total_pieces)
            else:
                rec.raw_weight = 0.0

    @api.depends('formula_type_id', 'rack_weight', 'bom_id.product_qty', 'bom_length', 'bom_width', 'material_type',
                 'material_weight', 'unit_quantity')
    def compute_total_rack_weight(self):
        """ To compute Total Rack Weight in BOM lines """
        for rec in self:
            rec.total_rack_weight = rec.rack_weight * rec.bom_id.product_qty
            formula_type_code = rec.formula_type_id and rec.formula_type_id.code
            weight = rec.material_weight
            if formula_type_code and formula_type_code == '6':
                rec.total_rack_weight = (((rec.bom_length + 0.5) * (rec.bom_width + 0.5) / 144) * weight * (
                        rec.unit_quantity * (rec.bom_id.product_qty)))
            elif formula_type_code and formula_type_code == '7':
                rec.total_rack_weight = (((rec.bom_length + 1) * (rec.bom_width + 1) / 144) * weight * (
                        rec.unit_quantity * (rec.bom_id.product_qty)))

    @api.depends('formula_type_id', 'stock_length', 'stock_width', 'bom_length', 'bom_width','is_optimize_yield')
    def compute_yield_value(self):
        """ To compute Yield in BOM lines """
        for rec in self:
            rec.yield_value = 0.0
            formula_type_code = rec.formula_type_id and rec.formula_type_id.code
            if formula_type_code and formula_type_code == '1':
                rec.yield_value = (rec.stock_length - 3) / (rec.bom_length + 0.187)
                if rec.yield_value < 1 :
                    rec.yield_value = 1
            elif formula_type_code and formula_type_code == '2' and rec.bom_length != 0 and rec.bom_width != 0:
                rec.yield_value = math.floor(rec.stock_width / rec.bom_width) * math.floor(
                    rec.stock_length / rec.bom_length)
            elif formula_type_code and str(formula_type_code) in ['3','8']   :
                rec.yield_value = 1
            elif formula_type_code and formula_type_code == '4':
                if rec.stock_length == rec.bom_length:
                    rec.yield_value = 2
                else:
                    rec.yield_value = math.floor((rec.stock_length - 3) / (rec.bom_length + 0.187) * 2)
            elif formula_type_code and formula_type_code == '5' and rec.bom_length != 0 and rec.bom_width != 0:
                rec.yield_value = math.floor(rec.stock_width / rec.bom_width) * math.floor(
                    rec.stock_length / rec.bom_length) * 2
            elif formula_type_code and formula_type_code == '6' and rec.bom_length != 0 and rec.bom_width != 0:
                yield1 = 0 
                yield2 = 0 
                yield3 = 0 
                yield4 = 0 
                yield5 = 0
                yield6 = 0
                if rec.stock_width == rec.bom_width and rec.stock_length == rec.bom_length:
                    rec.yield_value = 1
                else:
                    yield1 = math.floor(rec.stock_width/(rec.bom_width+0.5))*math.floor(rec.stock_length/(rec.bom_length+0.5))
                    if rec.is_optimize_yield : 
                        yield2 = math.floor(rec.stock_length/(rec.bom_width+.5))*math.floor(rec.stock_width/(rec.bom_length+.5))
                if rec.is_optimize_yield : 
                    if rec.stock_width == rec.bom_length and rec.stock_length != rec.bom_width:
                            yield3 = math.floor(rec.stock_length / (rec.bom_width + 0.5))
                    if rec.stock_length == rec.bom_width and rec.stock_width != rec.bom_length:
                            yield4 = math.floor(rec.stock_width / (rec.bom_length + 0.5))
                if rec.stock_width == rec.bom_width and rec.stock_length != rec.bom_length:
                    yield5 = math.floor(rec.stock_length / (rec.bom_length + 0.5))
                if rec.stock_width != rec.bom_width and rec.stock_length == rec.bom_length:
                    yield6 = math.floor(rec.stock_width / (rec.bom_width + 0.5)) * math.floor(
                        rec.stock_length / rec.bom_length)
                # this condition is change by Edata+ Team
                
                rec.yield_value = max(yield1, yield2, yield3, yield4, yield5, yield6)           
                #  Previous code of Calculate yield   done by verts team 
                # elif ((rec.stock_length / (rec.bom_width + 0.5)) * (rec.stock_width / (rec.bom_length + 0.5))) > (
                #         (rec.stock_width / (rec.bom_width + 0.5)) * (rec.stock_length / (rec.bom_length + 0.5))):
                #     rec.yield_value = math.floor(rec.stock_length / (rec.bom_width + 0.5)) * math.floor(
                #         rec.stock_width / (rec.bom_length + 0.5))
                # elif ((rec.stock_length / (rec.bom_width + 0.5)) * (rec.stock_width / (rec.bom_length + 0.5))) <= (
                #         (rec.stock_width / (rec.bom_width + 0.5)) * (rec.stock_length / (rec.bom_length + 0.5))):
                #     rec.yield_value = math.floor(rec.stock_width / (rec.bom_width + 0.5)) * math.floor(
                #         rec.stock_length / (rec.bom_length + 0.5))
            elif formula_type_code and formula_type_code == '7':
                if rec.stock_width == rec.bom_width and rec.stock_length == rec.bom_length:
                    rec.yield_value = 1
                elif rec.stock_width == rec.bom_width and rec.stock_length != rec.bom_length:
                    rec.yield_value = math.floor((rec.stock_length - 3) / (rec.bom_length + 1))
                elif rec.stock_width != rec.bom_width and rec.stock_length == rec.bom_length:
                    rec.yield_value = math.floor((rec.stock_width - 3) / (rec.bom_width + 1))
                 # this condition is change by Edata+ Team
                else:
                    rec.yield_value = math.floor((rec.stock_width-3)/(rec.bom_width+1))*math.floor((rec.stock_length-3)/(rec.bom_length+1))
                    yield2 = math.floor((rec.stock_length-3)/(rec.bom_width+1))*math.floor((rec.stock_width-3)/(rec.bom_length+1))
                    if yield2 > rec.yield_value:
                        rec.yield_value = yield2
            else:
                rec.yield_value = 0
            rec.yield_value = math.floor(rec.yield_value)

    @api.depends('formula_type_id', 'bom_length', 'bom_width', 'unit_quantity', 'bom_id.product_qty', 'yield_value',
                 'product_qty')
    def compute_total_pieces(self):
        """ To compute Total Pieces in BOM lines """
        for rec in self:
            rec.total_pieces = 0.0
            formula_type_code = rec.formula_type_id and rec.formula_type_id.code
            if formula_type_code and formula_type_code == '1':
                if rec.stock_length == rec.bom_length:
                    rec.total_pieces = rec.product_qty
                elif rec.yield_value != 0:
                    rec.total_pieces = rec.unit_quantity * rec.bom_id.product_qty / rec.yield_value
            elif formula_type_code and str(formula_type_code) in ['2', '5'] and rec.bom_length != 0 and rec.bom_width != 0 and rec.yield_value != 0:
                rec.total_pieces = rec.unit_quantity * rec.bom_id.product_qty / rec.yield_value
            elif formula_type_code and str(formula_type_code) in ['3', '8']:
                rec.total_pieces = rec.unit_quantity * rec.bom_id.product_qty
            elif formula_type_code and formula_type_code == '4' and rec.yield_value != 0:
                rec.total_pieces = rec.unit_quantity * rec.bom_id.product_qty / rec.yield_value
            elif formula_type_code and str(formula_type_code) in ['6', '7'] and rec.yield_value != 0:
                rec.total_pieces = rec.unit_quantity * rec.bom_id.product_qty / rec.yield_value
            elif rec.yield_value != 0:
                rec.total_pieces = rec.product_qty / rec.yield_value

    @api.depends('date_of_price')
    def compute_age_of_price(self):
        """ To compute Age of Price in BOM lines """
        for rec in self:
            rec.age_of_price = 0
            if rec.date_of_price:
                diff = fields.Date.today() - rec.date_of_price
                rec.age_of_price = diff.days

    @api.depends('price', 'exchange_buy_rate')
    def compute_price_cad(self):
        """ To compute Price CAD in BOM lines """
        for rec in self:
            rec.price_cad = rec.price * rec.exchange_buy_rate

    @api.depends('formula_type_id', 'product_uom_id', 'price', 'total_pieces', 'hedge', 'stock_length', 'rack_weight',
                 'raw_weight', 'total_rack_weight', 'freight_rate','pallet_rate', 'pallet_count','no_truck_loads')
    def compute_total_cost(self):
        """ To compute Total Cost in BOM lines """

        for rec in self:
            rec.total_cost = 0.0
            formula_type_code = rec.formula_type_id and rec.formula_type_id.code
            uom_code = rec.product_uom_id and rec.product_uom_id.essex_code
            if uom_code and uom_code == '48':
                rec.total_cost = (rec.price * (1 + float(rec.hedge) / 100)) * rec.total_pieces
            elif uom_code and uom_code == '49':
                rec.total_cost = ((rec.price * (1 + float(rec.hedge)) / 100) * rec.total_pieces * rec.stock_length) / 12
            elif uom_code and uom_code == '46':
                rec.total_cost = ((rec.price * (
                        1 + float(rec.hedge) / 100)) * rec.total_pieces * rec.stock_length) / 1200
            elif uom_code and uom_code == '45':
                rec.total_cost = ((rec.price * (1 + float(rec.hedge) / 100)) * rec.total_pieces) / 100
            elif uom_code and uom_code == '51':
                rec.total_cost = (rec.price * (1 + float(rec.hedge) / 100)) * rec.total_pieces * rec.stock_length
            elif uom_code and uom_code == '47':
                if str(formula_type_code) in ['2', '5', '6']:
                    rec.total_cost = ((rec.price * (1 + float(rec.hedge) / 100)) / 100) * rec.total_rack_weight
                else:
                    rec.total_cost = ((rec.price * (1 + float(rec.hedge) / 100)) / 100) * rec.raw_weight
            elif uom_code and uom_code == '50':
                rec.total_cost = (rec.price * (1 + float(rec.hedge) / 100)) * rec.total_pieces
            else:
                rec.total_cost = 0
            total_cost_with_freight = rec.total_cost + (rec.freight_rate * rec.no_truck_loads)+(rec.pallet_rate * rec.pallet_count)
            rec.total_cost = total_cost_with_freight

    @api.depends('total_cost', 'exchange_buy_rate')
    def compute_total_cost_cad(self):
        """ To compute Total Cost CAD in BOM lines """
        for rec in self:
            rec.total_cost_cad = rec.total_cost * rec.exchange_buy_rate

    @api.depends('total_cost_cad', 'product_qty', 'exchange_buy_rate', 'total_pieces')
    def compute_cost_cad_piece(self):
        """ To compute Cost CAD/Piece in BOM lines """
        for rec in self:
            product_qty = rec.product_qty
            if product_qty > 0:
                rec.cost_cad_piece = (rec.total_cost_cad - (((rec.freight_rate * rec.no_truck_loads)+(rec.pallet_rate * rec.pallet_count))*rec.exchange_buy_rate))/ product_qty
            else:
                rec.cost_cad_piece = 0

    @api.depends('raw_weight', 'total_rack_weight')
    def compute_drop_weight(self):
        for rec in self:
            rec.drop_weight = rec.raw_weight - rec.total_rack_weight

      
    @api.depends('bom_prep_operation_line_ids','product_qty','unit_quantity','revision_description')
    def compute_prep_labour(self):
        for rec in self:
            prep_labour = 0.0
            for line in rec.bom_prep_operation_line_ids.filtered(lambda r: r.prep_sequence > 0):
                prep_labour += (line.run_time + (line.setup_time / rec.product_qty if rec.product_qty > 0 else 1))
            rec.prep_labour = prep_labour


    @api.depends('bom_prep_operation_line_ids')
    def compute_prep_operations(self):
        
        for rec in self:
            prep_operations = ''
            for line in rec.bom_prep_operation_line_ids.filtered(lambda r: r.prep_sequence > 0):
                prep_operations += line.short_name + '(' + str(line.run_time) + ')' + ',' + ' '
            rec.prep_operations = prep_operations

    @api.depends('total_pieces')
    def compute_from_qty(self):
        for rec in self:
            if rec.total_pieces:
                rec.from_qty = math.ceil(rec.total_pieces)
            else:
                rec.from_qty = 0

    def default_product_qty(self):
        return self.bom_id.product_qty

    detail_no = fields.Char('Detail No')
    product_qty = fields.Float('Total Quantity', digits=(12,6), compute='_compute_total_quantity')
    unit_quantity = fields.Float('Unit Quantity', default=1.0,digits=(12,6))
    from_qty = fields.Float('Stock  Quantity', compute='compute_from_qty')
    component_image = fields.Binary('Image for Component')
    material_type = fields.Selection([('raw_material', 'Raw Material'), ('prep_material', 'Prep Material')],
                                     string='Material Type', default='raw_material')
    bom_length = fields.Float('BOM Length')
    bom_width = fields.Float('BOM Width')
    bom_length_mm = fields.Float('BOM Length (MM)')
    bom_width_mm = fields.Float('BOM Width (MM)')
    from_component_id = fields.Many2one('product.product', 'From Component', domain="[('is_intermediate_product','=',False)]")
    product_id = fields.Many2one('product.product', 'Component', required=True, check_company=True, domain="[('is_intermediate_product','=',False)]")
    stock_length = fields.Float('Stock Length')
    stock_width = fields.Float('Stock Width')
    stock_length_mm = fields.Float('Stock Length (MM)')
    stock_width_mm = fields.Float('Stock Width (MM)')
    lead_time = fields.Float('Lead Time')
    formula_type_id = fields.Many2one('formula.type', 'Formula Type')
    material_notes = fields.Text('Material Notes')
    partner_id = fields.Many2one('res.partner', 'Supplier',  domain="[('supplier_rank','>', 0), ('is_company', '=', True)]")
    currency_id = fields.Many2one('res.currency', 'Currency')
    cad_currency_id = fields.Many2one('res.currency', default=lambda self: self.env.user.company_id.currency_id)
    date_of_price = fields.Date('Date Of Price')
    exchange_buy_rate = fields.Float('Exchange Buy Rate', default=1.00)
    price = fields.Float('Price', default=1.0)
    hedge = fields.Integer('Hedge', default=10)
    freight_rate = fields.Float('Freight Rate')
    no_truck_loads = fields.Integer('No Of Truck Loads')
    bom_prep_operation_line_ids = fields.One2many('bom.prep.operation.line', 'mrp_bom_line_id', 'Prep Operation', copy=True)
    mrp_bom_count = fields.Integer('Bom Count', compute='_mrp_bom_count')
    material_weight = fields.Float('Material Weight')
    price_cad = fields.Float('Price (CAD)', compute='compute_price_cad')
    total_cost = fields.Float('Total Cost', compute='compute_total_cost')
    total_cost_cad = fields.Float('Total Cost (CAD)', compute='compute_total_cost_cad')
    cost_cad_piece = fields.Float('Cost CAD/Piece', compute='compute_cost_cad_piece')
    drop_weight = fields.Float(string='Drop Weight', compute="compute_drop_weight")
    yield_value = fields.Float('Yield', compute='compute_yield_value')
    total_pieces = fields.Float('Total Pieces', compute='compute_total_pieces')
    age_of_price = fields.Float('Age Of Price', compute='compute_age_of_price')
    rack_weight = fields.Float(string='Rack Weight', compute='compute_rack_weight')
    raw_weight = fields.Float(string='Raw Weight', compute='compute_raw_weight')
    total_rack_weight = fields.Float(string='Total Rack Weight', compute='compute_total_rack_weight')
    prep_labour = fields.Float(string="Prep Labour", compute="compute_prep_labour", store=True, copy=True)
    prep_operations = fields.Char(string="Prep Operations", compute='compute_prep_operations', store=True, copy=True)
    is_bom_locked = fields.Boolean(related="bom_id.is_bom_locked", store=True)
    weight_uom_id = fields.Many2one('uom.uom', default=lambda self: self.env['uom.uom'].search([('name', '=', 'lb')]).id)
    material_weight_uom_id = fields.Many2one('uom.uom', default=lambda self: self.env['uom.uom'].search([('name', '=', 'lb')]).id)
    time_uom_id = fields.Many2one('uom.uom', default=lambda self: self.env['uom.uom'].search([('name', '=', 'Days')]).id)
    units_uom_id = fields.Many2one('uom.uom', related="product_id.uom_id")
    is_reverse_create = fields.Boolean(string="Update Material Price")
    revision_type = fields.Many2one('revision.type', 'Revision Type')
    revision_description = fields.Text("Revision Description")
    is_source_override = fields.Boolean(string="Source Override")
    is_create_product = fields.Boolean(string="Create Product")
    component_thickness = fields.Float(string="BOM Thickness")
    pallet_rate = fields.Float('Pallet rate',copy=True)
    pallet_count = fields.Integer('No Of pallet',copy=True)
    is_optimize_yield = fields.Boolean(string="Optimize Yield")
    @api.onchange('from_component_id', 'bom_length', 'bom_width', 'is_create_product','component_thickness')
    def onchange_is_create_product(self):
        if self.from_component_id and self.is_create_product:
            category = self.env['product.category'].search([('type', '=', 'sg'), ('is_default', '=', True)])
            mto = self.env['stock.route'].search([('name', '=', 'Replenish on Order (MTO)')]).id
            manufacture = self.env['stock.route'].search([('name', '=', 'Manufacture')]).id
            sg_product_id = self.env['product.product'].create({
                'name': self.from_component_id.material_prefix or self.from_component_id.name,
                'categ_id': category.id,
                'categ_id_type': 'sg',
                'material_prefix': self.from_component_id.material_prefix,
                'thickness': self.from_component_id.thickness if self.from_component_id.formula_type_id.name != 'Liquid' else self.component_thickness,
                'length': self.bom_length,
                'width': self.bom_width,
                'thickness_uom_id': self.from_component_id.thickness_uom_id.id,
                'route_ids': [mto, manufacture],
                'liquid_selection': self.from_component_id.liquid_selection
            })
            sg_product_id._onchange_names()
            self.product_id = sg_product_id.id

    @api.onchange('from_component_id', 'bom_length', 'bom_width')
    def onchange_from_component_id_val(self):
        if self.from_component_id and self.bom_length and self.bom_width: 
            category = self.env['product.category'].search([('type', '=', 'sg'), ('is_default', '=', True)])
            raw_product_id = self.env['product.product'].search([
                ('categ_id', '=', category.id),
                ('categ_id_type', '=', 'sg'),
                ('material_prefix', 'ilike', self.from_component_id.material_prefix),
                ('thickness', '=', self.from_component_id.thickness),
                ('length', '=', self.bom_length),
                ('width', '=', self.bom_width)])
            if len(raw_product_id) == 1:
                self.product_id = raw_product_id.id
            else:
                domain = {'product_id': [('id', 'in', raw_product_id.ids)]}
                return {'domain': domain}

    @api.onchange('is_source_override', 'product_id', 'from_component_id')
    def onchangesource_override(self):
        product_id = False
        if self.material_type == 'raw_material':
            product_id = self.product_id
        else:
            product_id = self.from_component_id
        if not self.is_source_override and product_id:
            partner_ids = product_id.variant_seller_ids.mapped('partner_id').ids
            return {'domain': {'partner_id': [('id', 'in', partner_ids)]}}
        else:
            partner_ids = self.env['res.partner'].search([('supplier_rank','>', 0)]).ids
            return {'domain': {'partner_id': [('id', 'in', partner_ids)]}}

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        if self.partner_id:
            self.currency_id = self.partner_id.property_purchase_currency_id.id if self.partner_id.property_purchase_currency_id else False

    @api.model
    def default_get(self, fields_list):
        result = super(MrpBomLine, self).default_get(fields_list)
        # IMPROVEMENT E — read only the columns we need (avoids loading binary/text
        # fields from every prep.operation row) and build tuples in one pass.
        prep_operations = self.env['prep.operation'].search_read(
            domain=[],
            fields=['name', 'hit_time', 'no_hits', 'no_men', 'setup_time', 'short_name', 'mrp_workcenter_id'],
        )
        result['bom_prep_operation_line_ids'] = [
            (0, 0, {
                'name': op['name'],
                'hit_time': op['hit_time'],
                'no_hits': op['no_hits'],
                'no_men': op['no_men'],
                'setup_time': op['setup_time'],
                'short_name': op['short_name'],
                'prep_sequence': 0,
                'mrp_workcenter_id': op['mrp_workcenter_id'][0] if op['mrp_workcenter_id'] else False,
            })
            for op in prep_operations
        ]
        return result

    def unlink(self):
        revision_type = self.env['revision.type'].search([('name', '=', 'Delete')])
        for rec in self:
            self.env['revision.control.log'].create({
                'bom_id': rec.bom_id.id,
                'detail_no': rec.detail_no,
                'bom_revision_no': rec.bom_id.kringer_version,
                'revision_description': 'Delete',
                'revision_type': revision_type.id if revision_type else False,
                'user_id': rec.env.user.id,
                'revision_date': fields.Datetime.now(),
                'job_order_id': rec.bom_id.sale_order_id.job_order_id.id if rec.bom_id.sale_order_id and rec.bom_id.sale_order_id.job_order_id else False
            })
            self.bom_id.bom_prep_operation_ids.unlink()
            self.env['mrp.bom'].search([('parent_bom_id', '=', rec.bom_id.id)]).unlink()
        return super(MrpBomLine, self).unlink()

    def write_prep_operations(self):
        # IMPROVEMENT D — Diff-based update: skip the full delete+recreate when
        # only timing/rate values changed (same set of active prep sequences).
        # This is the most common case (user tweaks run_time or setup_time) and
        # previously caused O(N) deletes + O(N*3) inserts for every change.

        bom_prep_operation_line_ids = self.bom_prep_operation_line_ids.filtered(
            lambda r: r.prep_sequence > 0
        ).sorted(key=lambda r: r.prep_sequence)

        new_by_seq = {op.prep_sequence: op for op in bom_prep_operation_line_ids}
        new_seqs = frozenset(new_by_seq)

        # ── FAST PATH ── same sequence set, only data changed ──────────────────
        existing_bop = self.env['bom.prep.operation'].search(
            [('mrp_bom_line_id', '=', self.id)]
        )
        existing_seqs = frozenset(op.prep_sequence for op in existing_bop)

        if new_seqs and new_seqs == existing_seqs:
            # Load sub-BOMs for this line and map prep_sequence → routing
            sub_boms = self.env['mrp.bom'].search([
                ('parent_bom_id', '=', self.bom_id.id),
                ('mrp_bom_line_id', '=', self.id),
            ])
            routing_by_seq = {}
            for sub_bom in sub_boms:
                rt = self.env['mrp.routing.workcenter'].search(
                    [('bom_id', '=', sub_bom.id), ('name', '!=', 'URETHANE')],
                    limit=1,
                )
                if rt and rt.prep_sequence:
                    routing_by_seq[rt.prep_sequence] = rt

            bop_by_seq = {op.prep_sequence: op for op in existing_bop}
            unit_qty = self.unit_quantity or 1
            product_qty = self.bom_id.product_qty or 1
            prep_ops_str = self.prep_operations

            for seq, op_line in new_by_seq.items():
                run_time = op_line.run_time * unit_qty
                setup_time = op_line.setup_time / product_qty
                time_cycle = round((run_time + setup_time) / unit_qty, 4)

                if seq in routing_by_seq:
                    routing_by_seq[seq].write({'time_cycle_manual': time_cycle})

                if seq in bop_by_seq:
                    bop_by_seq[seq].write({
                        'time_cycle_manual': time_cycle,
                        'prep_operations': prep_ops_str,
                    })

            self.bom_id.write({'write_date': fields.Datetime.now()})
            return  # ← skips all the delete+recreate below

        # ── SLOW PATH ── sequence set changed — full delete + recreate ──────────
        ops_to_delete = self.env['mrp.routing.workcenter'].search(
            [('bom_id', '=', self.bom_id.id)]
        ).filtered(lambda op: op.name != 'URETHANE')
        ops_to_delete.unlink()
        self.env['bom.prep.operation'].search(
            [('mrp_bom_line_id', '=', self.id)]
        ).unlink()
        self.env['mrp.bom'].search([
            ('parent_bom_id', '=', self.bom_id.id),
            ('mrp_bom_line_id', '=', self.id),
        ]).unlink()

        for bom_prep_operation_line in bom_prep_operation_line_ids:
            if bom_prep_operation_line_ids[-1:].id == bom_prep_operation_line.id:
                product_tmpl_id = self.product_id.product_tmpl_id
            else:
                product_tmpl_name = (
                    str(self.product_id.product_tmpl_id.name) + '/'
                    + str(bom_prep_operation_line.name) + '/'
                    + str(self.bom_id.id) + '/' + str(self.detail_no)
                )
                product_tmpl_id = self.env['product.template'].search(
                    [('name', '=', product_tmpl_name)], limit=1
                )
                if not product_tmpl_id:
                    mto = self.env['stock.route'].search(
                        [('name', '=', 'Replenish on Order (MTO)')]
                    ).id
                    manufacture = self.env['stock.route'].search(
                        [('name', '=', 'Manufacture')]
                    ).id
                    categ_id = self.env['product.category'].search(
                        [('type', '=', 'sg')], limit=1
                    )
                    product_tmpl_id = self.env['product.template'].create({
                        'name': product_tmpl_name,
                        'type': 'consu',
                        'categ_id': categ_id.id if categ_id else False,
                        'is_intermediate_product': True,
                        'route_ids': [mto, manufacture],
                        'is_storable': True,
                    })
                    product_tmpl_id.categ_id = categ_id.id if categ_id else False
                    product_tmpl_id.categ_id_type = 'sg'

            mrp_bom = self.env['mrp.bom'].create({
                'product_tmpl_id': product_tmpl_id.id,
                'product_qty': 1,
                'mrp_bom_line_id': self.id,
                'parent_bom_id': self.bom_id.id,
                'product_uom_id': self.product_id.product_tmpl_id.uom_id.id,
                'bom_details': self.bom_id.bom_details,
            })

            if bom_prep_operation_line_ids[:1].id == bom_prep_operation_line.id:
                product_id = self.from_component_id
            else:
                product_id = self.env['mrp.bom'].browse(
                    [mrp_bom.id - 1]
                ).product_tmpl_id.product_variant_id

            categ_id = self.env['product.category'].search(
                [('type', '=', 'rm')], limit=1
            )
            unit_qty = 1
            if product_id.categ_id.id == categ_id.id:
                unit_qty = (
                    self.total_pieces / self.product_qty
                    if self.product_qty != 0
                    else self.total_pieces
                )

            self.create({
                'product_id': product_id.id,
                'bom_id': mrp_bom.id,
                'unit_quantity': unit_qty,
                'detail_no': self.detail_no,
                'bom_length': self.stock_length,
                'bom_length_mm': self.stock_length_mm,
                'bom_width': self.stock_width,
                'bom_width_mm': self.stock_width_mm,
                'material_type': 'raw_material',
            })

            # Create routing workcenter
            run_time = (
                bom_prep_operation_line.run_time
                * bom_prep_operation_line.mrp_bom_line_id.unit_quantity
            )
            set_up_time = (
                bom_prep_operation_line.setup_time
                / bom_prep_operation_line.mrp_bom_line_id.bom_id.product_qty
            )
            operation_record = self.env['mrp.routing.workcenter'].create({
                'bom_id': mrp_bom.id,
                'name': bom_prep_operation_line.name,
                'prep_sequence': bom_prep_operation_line.prep_sequence,
                'workcenter_id': (
                    bom_prep_operation_line.mrp_workcenter_id.id
                    if bom_prep_operation_line.mrp_workcenter_id
                    else False
                ),
                'time_cycle_manual': round(
                    (run_time + set_up_time)
                    / bom_prep_operation_line.mrp_bom_line_id.unit_quantity,
                    4,
                ),
            })

            # Create bom.prep.operation
            self.env['bom.prep.operation'].create({
                'bom_id': bom_prep_operation_line.mrp_bom_line_id.bom_id.id,
                'name': operation_record.name,
                'mrp_workcenter_id': (
                    operation_record.workcenter_id.id
                    if operation_record.workcenter_id
                    else False
                ),
                'time_cycle_manual': operation_record.time_cycle_manual,
                'time_mode': operation_record.time_mode,
                'prep_operations': self.prep_operations,
                'detail_no': self.detail_no,
                'prep_sequence': bom_prep_operation_line.prep_sequence,
                'mrp_bom_line_id': self.id,
            })
            self.bom_id.write({'write_date': fields.Datetime.now()})
            
    @api.model_create_multi
    def create(self, vals_list):
        records = super(MrpBomLine, self).create(vals_list)
        
        for res, vals in zip(records, vals_list):
            if vals.get('material_type') == 'prep_material':
                self._create_revision_control_log(res)
                self._create_bom_and_operations(res)
            
            self._assign_product_category(res, vals)
            self._handle_reverse_create(res, vals)

        return records

    def _create_revision_control_log(self, res):
        self.env['revision.control.log'].create({
            'bom_id': res.bom_id.id,
            'detail_no': res.detail_no,
            'bom_revision_no': res.bom_id.kringer_version,
            'revision_description': res.revision_description,
            'revision_type': res.revision_type.id,
            'user_id': self.env.user.id,
            'revision_date': fields.Datetime.now(),
            'job_order_id': res.bom_id.sale_order_id.job_order_id.id if res.bom_id.sale_order_id and res.bom_id.sale_order_id.job_order_id else False
        })

    def _create_bom_and_operations(self, res):
        bom_prep_operation_line_ids = res.bom_prep_operation_line_ids.filtered(
            lambda r: r.prep_sequence > 0).sorted(key=lambda r: r.prep_sequence)
        
        for bom_prep_operation_line in bom_prep_operation_line_ids:
            product_tmpl_id = self._get_or_create_product_template(res, bom_prep_operation_line, bom_prep_operation_line_ids)
            
            mrp_bom = self.env['mrp.bom'].create({
                'product_tmpl_id': product_tmpl_id.id,
                'product_qty': 1,
                'mrp_bom_line_id': res.id,
                'parent_bom_id': res.bom_id.id,
                'product_uom_id': res.product_id.product_tmpl_id.uom_id.id,
            })

            product_id = res.from_component_id if bom_prep_operation_line_ids[:1].id == bom_prep_operation_line.id \
                else self.env['mrp.bom'].browse([mrp_bom.id - 1]).product_tmpl_id.product_variant_id
            categ_id = self.env['product.category'].search([('type', '=', 'rm')], limit=1)
            unit_qty = 1
            if product_id.categ_id.id == categ_id.id:
               unit_qty =  res.total_pieces / res.product_qty
                
            
            self.create([{
                'product_id': product_id.id,
                'bom_id': mrp_bom.id,
                'unit_quantity': unit_qty,
                'detail_no': res.detail_no,
                'bom_length': res.stock_length,
                'bom_length_mm': res.stock_length_mm,
                'bom_width': res.stock_width,
                'bom_width_mm': res.stock_width_mm,
                'material_type': 'raw_material'
            }])
            
            self._create_operations(res, mrp_bom, bom_prep_operation_line)

    def _get_or_create_product_template(self, res, bom_prep_operation_line, bom_prep_operation_line_ids):
        if bom_prep_operation_line_ids[-1:].id == bom_prep_operation_line.id:
            return res.product_id.product_tmpl_id
        
        product_tmpl_name = f"{res.product_id.product_tmpl_id.name}/{bom_prep_operation_line.name}/{res.bom_id.id}/{res.detail_no}"
        product_tmpl = self.env['product.template'].search([('name', '=', product_tmpl_name)], limit=1)
        
        if not product_tmpl:
            mto = self.env.ref('stock.route_warehouse0_mto').id
            manufacture = self.env.ref('mrp.route_warehouse0_manufacture').id
            categ_id = self.env['product.category'].search([('type', '=', 'sg')], limit=1)
            
            product_tmpl = self.env['product.template'].create({
                'name': product_tmpl_name,
                'type': 'consu',
                'is_storable': True,
                'categ_id': categ_id.id if categ_id else False,
                'is_intermediate_product': True,
                'route_ids': [(6, 0, [mto, manufacture])]
            })
        
        return product_tmpl

    def _create_operations(self, res, mrp_bom, bom_prep_operation_line):
        # run_time = bom_prep_operation_line.run_time
        run_time = bom_prep_operation_line.run_time * bom_prep_operation_line.mrp_bom_line_id.unit_quantity
        setup_time = bom_prep_operation_line.setup_time/ bom_prep_operation_line.mrp_bom_line_id.bom_id.product_qty
        operation_record = self.env['mrp.routing.workcenter'].create({
            'bom_id': mrp_bom.id,
            'name': bom_prep_operation_line.name,
            'prep_sequence': bom_prep_operation_line.prep_sequence,
            'workcenter_id': bom_prep_operation_line.mrp_workcenter_id.id if bom_prep_operation_line.mrp_workcenter_id else False,
            'time_cycle_manual': round((run_time +setup_time )/ bom_prep_operation_line.mrp_bom_line_id.unit_quantity,4)
        })
        
        
       
        
        self.env['bom.prep.operation'].create({
            'bom_id': bom_prep_operation_line.mrp_bom_line_id.bom_id.id,
            'name': operation_record.name,
            'mrp_workcenter_id': operation_record.workcenter_id.id if operation_record.workcenter_id else False,
            'time_cycle_manual': operation_record.time_cycle_manual,
            'time_mode': operation_record.time_mode,
            'prep_operations': res.prep_operations,
            'detail_no': res.detail_no,
            'prep_sequence': bom_prep_operation_line.prep_sequence,
            'mrp_bom_line_id': res.id
        })

    def _assign_product_category(self, res, vals):
        if vals.get('material_type'):
            category = self.env['product.category'].search([('type', '=', 'rm'), ('is_default', '=', True)])
            if vals['material_type'] == 'raw_material' and category and not res.product_id.is_intermediate_product:
                res.product_id.write({'categ_id': category.id})
            
    def _handle_reverse_create(self, res, vals):
        if vals.get('is_reverse_create') and vals.get('partner_id'):
            product_id = res.product_id if vals['material_type'] == 'raw_material' else res.from_component_id
            vendor = product_id.variant_seller_ids.filtered(lambda r: r.partner_id.id == res.partner_id.id)
            
            if not vendor:
                product_id.write({'variant_seller_ids': [(0, 0, {
                    'partner_id': res.partner_id.id,
                    'currency_id': res.currency_id.id,
                    'date_start': res.date_of_price,
                    'date_end': res.date_of_price,
                    'price': res.price,
                    'mrp_bom_line_id': res.id
                })]})
                res.write({'is_reverse_create': False})
            else:
                vendor.write({
                    'price': res.price,
                    'date_start': res.date_of_price,
                    'date_end': res.date_of_price
                })
            
 


    # @api.model_create_multi
    # def create(self, vals_list, **data):
    #     print("in mrp bom_lines____1")
    #     bom_lines = super(MrpBomLine, self).create(vals_list)
    #     for index, line in enumerate(bom_lines):
    #         print(f"Index: {index}, Value: {line}")
    #         for indexin, val in enumerate(vals_list):
    #             print(f"Index inner .....: {indexin}, Value: {val}")
    #             if val.get('material_type') == 'prep_material':
    #                 self.env['revision.control.log'].create({
    #                     'bom_id': line.bom_id.id,
    #                     'detail_no': line.detail_no,
    #                     'bom_revision_no': line.bom_id.kringer_version,
    #                     'revision_description': line.revision_description,
    #                     'revision_type': line.revision_type.id,
    #                     'user_id': self.env.user.id,
    #                     'revision_date': fields.Datetime.now(),
    #                     'job_order_id': line.bom_id.sale_order_id.job_order_id.id if line.bom_id.sale_order_id and line.bom_id.sale_order_id.job_order_id else False
    #                 })
    #                 bom_prep_operation_line_ids = line.bom_prep_operation_line_ids.filtered(
    #                     lambda r: r.prep_sequence > 0).sorted(key=lambda r: r.prep_sequence)
    #                 for bom_prep_operation_line in bom_prep_operation_line_ids:
    #                     if bom_prep_operation_line_ids[-1:].id == bom_prep_operation_line.id:
    #                         product_tmpl_id = line.product_id.product_tmpl_id
    #                     else:
    #                         product_tmpl_name = str(line.product_id.product_tmpl_id.name) + '/' + str(
    #                             bom_prep_operation_line.name) + '/' + str(line.bom_id.id)
    #                         product_tmpl_id = self.env['product.template'].search([('name', '=', product_tmpl_name)], limit=1)
    #                         if not product_tmpl_id:
    #                             mto = self.env['stock.route'].search([('name', '=', 'Replenish on Order (MTO)')]).id
    #                             manufacture = self.env['stock.route'].search([('name', '=', 'Manufacture')]).id
    #                             categ_id = self.env['product.category'].search([('type', '=', 'sg')], limit=1)
    #                             product_tmpl_id = self.env['product.template'].create({
    #                                 'name': product_tmpl_name,
    #                                 'type': 'consu',
                                    #    'is_storable': True,
    
    #                                 'categ_id': categ_id.id if categ_id else False,
    #                                 'is_intermediate_product': True,
    #                                 'route_ids': [mto, manufacture]
    #                             })
    #                             product_tmpl_id.categ_id = categ_id.id if categ_id else False
    #                             product_tmpl_id.categ_id_type = 'sg'
    #                     mrp_bom = self.env['mrp.bom'].create({
    #                         'product_tmpl_id': product_tmpl_id.id,
    #                         'product_qty': line.unit_quantity,
    #                         'mrp_bom_line_id': line.id,
    #                         'parent_bom_id': line.bom_id.id,
    #                         'product_uom_id': line.product_id.product_tmpl_id.uom_id.id,
    #                     })
    #                     if bom_prep_operation_line_ids[:1].id == bom_prep_operation_line.id:
    #                         product_id = line.from_component_id.id
    #                     else:
    #                         product_id = self.env['mrp.bom'].browse([mrp_bom.id - 1]).product_tmpl_id.product_variant_id.id
    #                     self.create({
    #                         'product_id': product_id,
    #                         'bom_id': mrp_bom.id,
    #                         'unit_quantity': line.total_pieces/line.product_qty,
    #                         'detail_no': line.detail_no,
    #                         'bom_length': line.stock_length,
    #                         'bom_length_mm': line.stock_length_mm,
    #                         'bom_width': line.stock_width,
    #                         'bom_width_mm': line.stock_width_mm,
    #                         'material_type': 'raw_material'
    #                     })
    #                     # >>>>>>>>> Create Operations >>>>>>>>>
                        
                    
    #                     operation_record = self.env['mrp.routing.workcenter'].create({
    #                         'bom_id': mrp_bom.id,
    #                         'name': bom_prep_operation_line.name,
    #                         'prep_sequence':bom_prep_operation_line.prep_sequence,
    #                         'workcenter_id': bom_prep_operation_line.mrp_workcenter_id.id if bom_prep_operation_line.mrp_workcenter_id else False,
    #                         'time_cycle_manual': (
    #                                                     bom_prep_operation_line.run_time + bom_prep_operation_line.setup_time) / bom_prep_operation_line.mrp_bom_line_id.product_qty
    #                     })
    #                     # >>>>>>>>>> Create Prep Operation >>>>>>>>
    #                     self.env['bom.prep.operation'].create({
    #                         'bom_id': bom_prep_operation_line.mrp_bom_line_id.bom_id.id,
    #                         'name': operation_record.name,
    #                         'mrp_workcenter_id': operation_record.workcenter_id.id if operation_record.workcenter_id else False,
    #                         'time_cycle_manual': operation_record.time_cycle_manual,
    #                         'time_mode': operation_record.time_mode,
    #                         'prep_operations': line.prep_operations,
    #                         'detail_no': line.detail_no,
    #                         'prep_sequence': bom_prep_operation_line.prep_sequence,
    #                         'mrp_bom_line_id': line.id
    #                     })
    #             if val.get('material_type'):
    #                 if val.get('material_type') == 'raw_material':
    #                     category = self.env['product.category'].search([('type', '=', 'rm'), ('is_default', '=', True)])
    #                     if category:
    #                         if line.product_id.is_intermediate_product == False:
    #                             line.product_id.write({'categ_id': category.id})
    #                 else:
    #                     category_rm = self.env['product.category'].search([('type', '=', 'rm'), ('is_default', '=', True)])
    #                     category_sg = self.env['product.category'].search([('type', '=', 'sg'), ('is_default', '=', True)])
    #                     mto = self.env['stock.route'].search([('name', '=', 'Replenish on Order (MTO)')]).id
    #                     manufacture = self.env['stock.route'].search([('name', '=', 'Manufacture')]).id
    #                     formula_type_id = self.env['formula.type'].search([('name', '=', 'EACH'),('code', '=', '3')])
    #                     if line.from_component_id.formula_type_id.name == 'Liquid':
    #                         formula_type_id = line.from_component_id.formula_type_id
    #                     if category_rm:
    #                         if line.from_component_id.is_intermediate_product == False:
    #                             line.from_component_id.write({'categ_id': category_rm.id})
    #                     if category_sg:
    #                         line.product_id.write({'categ_id': category_sg.id})
    #                         if line.product_id.categ_id.id == category_sg.id:
    #                             if formula_type_id:
    #                                 line.product_id.write({'formula_type_id':formula_type_id.id})
    #                                 line.product_id.product_tmpl_id.write({'formula_type_id':formula_type_id.id})
    #                             if mto and manufacture:
    #                                 line.product_id.write({
    #                                     'route_ids': [mto, manufacture],
    #                                     # 'tracking': 'lot'
    #                                     })
    #             if val.get('is_reverse_create') == True and val.get('partner_id'):
    #                 values = [[0, 0, {
    #                     'partner_id': line.partner_id.id,
    #                     'currency_id': line.currency_id.id,
    #                     'date_start': line.date_of_price,
    #                     'date_end': line.date_of_price,
    #                     'price': line.price,
    #                     'mrp_bom_line_id': line.id
    #                 }]]
    #                 if val.get('material_type') == 'raw_material':
    #                     product_id = line.product_id
    #                 else:
    #                     product_id = line.from_component_id
    #                 vendor = product_id.variant_seller_ids.filtered(lambda r: r.partner_id.id == line.partner_id.id)
    #                 if not vendor:
    #                     product_id.update({'variant_seller_ids': values})
    #                     line.update({'is_reverse_create': False})
    #                 else:
    #                     vendor.update({
    #                         'partner_id': self.partner_id.id,
    #                         'currency_id': self.currency_id.id,
    #                         'price': self.price,
    #                         'date_start': self.date_of_price,
    #                         'date_end': self.date_of_price
    #                     })
    #     return bom_lines

    def write(self, vals):
        res = super(MrpBomLine, self).write(vals)
        # PERF: early-out on the common case (no revision / no prep-ops /
        # no reverse-create) so we skip the rest of the method entirely.
        has_revision_keys = bool(vals.get('revision_type') or vals.get('revision_description'))
        has_prep_ops = bool(vals.get('bom_prep_operation_line_ids'))
        if not has_revision_keys and not has_prep_ops and not any(self.mapped('is_reverse_create')):
            return res

        if has_revision_keys:
            self.env['revision.control.log'].create({
                'bom_id': self.bom_id.id,
                'detail_no': self.detail_no,
                'bom_revision_no': self.bom_id.kringer_version,
                'revision_description': vals.get('revision_description') or self.revision_description,
                'revision_type': vals.get('revision_type') or self.revision_type.id,
                'user_id': self.env.user.id,
                'revision_date': fields.Datetime.now(),
                'job_order_id': self.bom_id.sale_order_id.job_order_id.id if self.bom_id.sale_order_id and self.bom_id.sale_order_id.job_order_id else False
            })
            # FIX C — single UPDATE instead of two separate assignments
            super(MrpBomLine, self).write({'revision_description': False, 'revision_type': False})
        if has_prep_ops:
            self.write_prep_operations()
        # PERF: removed dead `self.env['mrp.bom'].search(..., limit=1)` whose
        # result was discarded — it produced one wasted SELECT per write.
        if self.material_type == 'raw_material':
            product_id = self.product_id
        else:
            product_id = self.from_component_id
        if self.is_reverse_create and self.partner_id:
            supplier = product_id.variant_seller_ids.filtered(
                lambda r: r.partner_id.id == self.partner_id.id)
            common_vals = {
                'partner_id': self.partner_id.id,
                'currency_id': self.currency_id.id,
                'price': self.price,
                'date_start': self.date_of_price,
                'date_end': self.date_of_price,
            }
            if supplier:
                supplier.update(common_vals)
            else:
                product_id.update({'variant_seller_ids':
                                       [[0, 0, dict(common_vals, mrp_bom_line_id=self.id)]]
                                   })
            # Single batched reset of the two follow-up fields (was two assignments).
            self.write({'is_reverse_create': False, 'date_of_price': date.today()})
        return res

    @api.onchange('product_id', 'from_component_id')
    def onchange_products(self):
        if self.material_type == 'raw_material':
            product_id = self.product_id
        else:
            product_id = self.from_component_id
        self.update({'partner_id': '', 'currency_id': '', 'price': 1.0, 'date_of_price': '', 'material_weight': 0.0,
                     'formula_type_id': ''})
        if product_id.variant_seller_ids:
            # Get All Start Dates
            start_date_list = []
            for rec in product_id.variant_seller_ids:
                if rec.date_start:
                    start_date_list.append(rec.date_start)
            # Closest Date From Today
            if len(start_date_list) > 0:
                final_date = min(start_date_list, key=lambda r: abs(r - date.today()))
                suppliers = product_id.variant_seller_ids.filtered(lambda r: r.date_start == final_date)
                supplier = self.env['product.supplierinfo'].search([('id', 'in', suppliers.ids)], order='price asc',
                                                                   limit=1)
                if supplier:
                    self.update({
                        'partner_id': supplier.partner_id.id if supplier.partner_id else '',
                        'currency_id': supplier.currency_id.id if supplier.currency_id else '',
                        'price': float(supplier.price) if supplier.price else 0.0,
                        'date_of_price': supplier.date_start if supplier.date_start else ''
                    })
        # product_id.product_tmpl_id.update({
        #             'formula_type_id': product_id.formula_type_id.id,         
        #         })
        formula_type_id = product_id.product_tmpl_id.formula_type_id.id if product_id.product_tmpl_id.formula_type_id else False
        self.update({'material_weight': product_id.weight, 'formula_type_id': formula_type_id})

    @api.onchange('product_id')
    def onchange_product_id(self):
        res = super(MrpBomLine, self).onchange_product_id()
        if self.product_id:
            self.bom_length = self.product_id.length
            self.bom_width = self.product_id.width
            self.bom_length_mm = self.product_id.length * 25.4
            self.bom_width_mm = self.product_id.width * 25.4
            categ_type = 'sg' if self.material_type == 'prep_material' else 'rm'
            category = self.env['product.category'].search([('type', '=', categ_type), ('is_default', '=', True)])
            self.product_id.categ_id = category.id
        return res

    @api.onchange('from_component_id')
    def onchange_from_component_id(self):
        if self.from_component_id:
            self.stock_length = self.from_component_id.length
            self.stock_width = self.from_component_id.width
            self.stock_length_mm = self.from_component_id.length * 25.4
            self.stock_width_mm = self.from_component_id.width * 25.4
            #setting the right category
            category = self.env['product.category'].search([('type', '=', 'rm'), ('is_default', '=', True)])
            self.from_component_id.categ_id = category.id 

    @api.onchange('bom_length', 'bom_width', 'stock_length', 'stock_width')
    def onchange_width_length(self):
        if self.bom_length:
         if self.material_type == 'prep_material' and self.bom_length > self.stock_length and self.stock_length > 0 and self.bom_length > 0:
            raise ValidationError("BOM length should not exceed Stock Length.")
         else:
            self.bom_length_mm = self.bom_length * 25.4
        if self.bom_width:
            if self.material_type == 'prep_material' and self.bom_width > self.stock_width and self.stock_width > 0 and self.bom_width > 0:
              raise ValidationError("BOM Width should not exceed Stock Width.")
            else:
             self.bom_width_mm = self.bom_width * 25.4
        if self.stock_length:
            self.stock_length_mm = self.stock_length * 25.4
        if self.stock_width:
            self.stock_width_mm = self.stock_width * 25.4

    @api.depends('unit_quantity', 'bom_id.product_qty')
    def _compute_total_quantity(self):
        for rec in self:
            rec.product_qty = rec.unit_quantity * rec.bom_id.product_qty



    @api.depends('product_id')
    def _mrp_bom_count(self):
        for rec in self:
            if rec.product_id:
                rec.mrp_bom_count = 1 if rec.material_type == 'prep_material' else 0
            else:
                rec.mrp_bom_count = 0

    def action_view_bom(self):
        mrp_bom = self.env['mrp.bom'].search([('parent_bom_id', '=', self.bom_id.id)])
        action = {
            'name': 'Bill of Materials',
            'view_mode': 'list,form',
            'res_model': 'mrp.bom',
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', mrp_bom.ids)]
        }
        return action


class FormulaType(models.Model):
    _name = 'formula.type'
    _description="Formula Type"

    name = fields.Char('Name',tracking=True)
    code = fields.Char('Code',tracking=True)
    # active = fields.Boolean('Active', default=True, tracking=True)

class ProductSupplierinfo(models.Model):
    _inherit = "product.supplierinfo"

    mrp_bom_line_id = fields.Many2one('mrp.bom.line')
