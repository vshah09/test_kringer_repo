from odoo import models, fields, api, _
import math
from odoo.exceptions import ValidationError

class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'

    assembly_labour = fields.Float(string='Assembly Labour',default=0.01)
    assembly_setup_time = fields.Float(string='Assembly Setup Time', default=0)

    unit_liquid = fields.Float('Liquid',compute='onchange_product_id_formula_type_id',store=True)
    unit_liquid_2 = fields.Float('Liquid',compute='onchange_product_id_formula_type_id',store=True)
    
    total_liquid = fields.Float('Total Liquid')
    total_liquid_2 = fields.Float('Total Liquid')

    total_sub_liquid = fields.Float('Total Component liquid')
    total_sub_liquid_2 = fields.Float('Total Component liquid')

    liquid_uom_id = fields.Many2one('uom.uom',
                                    default=lambda self: self.env['uom.uom'].search([('name', '=', 'GAL')]).id)
    liquid_uom_id_2 = fields.Many2one('uom.uom',
                                    default=lambda self: self.env['uom.uom'].search([('name', '=', 'GAL')]).id)
    bom_line_product_template_id = fields.Many2one('bom.line.product.template')
    formula_type_id_code = fields.Char(related='formula_type_id.code')

    die_cut_cost = fields.Float('Die Cut Cost',default=0)

    liquid_selection = fields.Selection([
        ('URETHANE', 'Polyurethane'),
        ('ELASTOMER','Elastomer'),
        ('MOLD','Mold Cast'),
        ('POLYSPRAY','Poly Spray')
    ], string='Liquid Selection')

    liquid_sub_categ = fields.Selection([
        ('MATERIAL','MATERIAL'),
        ('ISO','ISO'),
    ],default='MATERIAL')

    top_bottom = fields.Selection([
        ('0', '0'),
        ('1','1'),
        ('2','2'),], string='Top + Bottom',default='2')
    front_back = fields.Selection([
        ('0', '0'),
        ('1','1'),
        ('2','2'),], string='Front + Back',default='2')
    side_side = fields.Selection([
        ('0', '0'),
        ('1','1'),
        ('2','2'),], string='Right Side + Left Side',default='2')
    
    connected_detail_liquid = fields.Many2one('mrp.bom.line','connected liquid detail')
    bin_id = fields.Many2one('bin.master') 
    bin_qty = fields.Integer('Required Qty',compute="_compute_bin_qty",store=True)
    bin_rate = fields.Integer('Unit Bin/pallet Rate',compute="_compute_bin_qty",store=True)

    total_inches_per_piece = fields.Float('Total Inches/piece',compute="_compute_total_inches",store=True)
    total_inches = fields.Float('Total Inches',compute="_compute_total_inches",store=True)

    adjusted_total_inches = fields.Float('Adjusted Inches',compute="_compute_total_inches",store=True)
    adjusted_total_inches_per_piece = fields.Float('Adjusted Inches/piece',compute="_compute_total_inches",store=True)
    include_tariff = fields.Boolean(string='Include Tariff', default=False)  
                

    def next_multiple_of_six(self, number):
        """Finds the next multiple of 6."""
        if number <= 0:
            return 0
        return math.ceil(number / 6) * 6

    # PERF: dropped duplicate @api.onchange — the @api.depends handler already
    # fires for the same fields and writes them back through the ORM, so having
    # both was causing the method to run twice per UI edit.
    @api.depends('bom_length','bom_width','component_thickness','top_bottom','front_back','side_side')
    def _compute_total_inches(self):
          for rec in self:
            L = rec.bom_length
            W = rec.bom_width
            T = rec.component_thickness

            TB = rec.top_bottom
            FB = rec.front_back
            SS = rec.side_side

            rec.total_inches_per_piece = (L * W * float(TB)) + (L * T * float(FB)) + (T * W * float(SS))
            rec.total_inches = rec.total_inches_per_piece * rec.product_qty

              # Use the next_multiple_of_six function to round dimensions
            rounded_width = self.next_multiple_of_six(W)
            rounded_length = self.next_multiple_of_six(L)
            rounded_thickness = self.next_multiple_of_six(T)

            min_surface1 = min((L * rounded_width),(rounded_length * W))
            min_surface2 = min((L * rounded_thickness),(rounded_length * T))
            min_surface3 = min((T * rounded_width),(rounded_thickness * W))

            # Previous Formula for record
            # rec.adjusted_total_inches_per_piece = (L * rounded_width * float(TB)) + (L * rounded_thickness * float(FB)) + (T * rounded_width * float(SS))

            rec.adjusted_total_inches_per_piece = (min_surface1 * float(TB)) + (min_surface2 * float(FB)) + (min_surface3 * float(SS))
            
            rec.adjusted_total_inches = rec.adjusted_total_inches_per_piece * rec.product_qty
        
    @api.model
    def default_get(self, fields_list):
        res = super(MrpBomLine, self).default_get(fields_list)
        # Set default UoM, replace 'product_uom_categ_unit' with the desired UoM's external ID
        product_uom_id = self.env['uom.uom'].search([('name','=','EACH'),('essex_code','=','48')], limit=1).id
        res.update({
            'product_uom_id': product_uom_id,
        })
       
        return res

    @api.onchange('liquid_selection')
    def _onchnage_liquid_selection(self):
        for rec in self:
            if rec.liquid_selection in ['URETHANE','ELASTOMER']:
                if rec.from_component_id:
                    rec.product_id = rec.from_component_id.id
                    rec.from_component_id = False
                    rec.is_create_product = False
                rec.material_type = 'raw_material'

    @api.onchange('price')
    def _onchange_price(self):
        for rec in self:
            if rec.formula_type_id.code == '8':

                if rec.component_thickness == 0.0:
                    rec.update({
                        'component_thickness':1.0
                    })

                # filtering out the liquid types which might cause the price to zero and will show warnings instead
                # if  rec.price <= 0.0 and rec.liquid_sub_categ!= 'ISO' and rec.component_thickness != 0.0:
                #      raise ValidationError("price should be greater than zero")
            else:
                 if rec.price <= 0.0 :
                    raise ValidationError("price should be greater than zero")


       


        # if self.price <= 0.0 and self.liquid_sub_categ!= 'ISO':
           
    # PERF: dropped duplicate @api.onchange (see _compute_total_inches above).
    @api.depends('bom_length','bom_width','component_thickness','bin_id','product_qty')
    def _compute_bin_qty(self):
        for rec in self:
            if rec.bin_id:
                if rec.bom_length == 0 or rec.bom_width == 0:
                    rec.bin_qty = 0    
                else:
                    product_qty = rec.product_qty
                    if rec.liquid_selection in ['URETHANE','ELASTOMER'] and rec.liquid_sub_categ=='MATERIAL':
                        product_qty = rec.bom_id.product_qty
                    thickness = rec.component_thickness if rec.component_thickness!=0 else 1
                    L = rec.bin_id.length // rec.bom_length if rec.bom_length > 0 else 1
                    W = rec.bin_id.width // rec.bom_width if rec.bom_width > 0 else 1
                    T = rec.bin_id.height // thickness if thickness > 0 else 1     
                    max_qty = L * W * T

                    L = rec.bin_id.length // rec.bom_width if rec.bom_width > 0 else 1
                    W = rec.bin_id.width // rec.bom_length if rec.bom_length > 0 else 1
                    
                    max_qty = max(max_qty,L*W*T)
                    
                    if max_qty!=0:
                        rec.bin_qty = math.ceil(product_qty/max_qty if max_qty > 0 else 1)
                        rec.bin_rate = max_qty
                    else:
                        rec.bin_qty = 0
                        rec.bin_rate =0
            else:
                rec.bin_qty = 0
                rec.bin_rate = 0
    
    # Open bin simulator
    def action_open_bin_calculation_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Calculate Bins Required',
            'res_model': 'bin.calculation.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context':{
                'default_mrp_bom_line_id' : self.id,
                'default_length' : self.bom_length,
                'default_width' : self.bom_width,
                'default_height' : self.component_thickness if self.component_thickness!=0 else 1,
                'default_bin_id':self.bin_id.id if self.bin_id else False
            }
        }
    # @api.constrains('price')
    # def _onchange_check_positive_price(self):
    #     if self.price <= 0.0 and self.liquid_sub_categ!= 'ISO':
    #         raise ValidationError("Price must be greater than zero.")

    
    @api.onchange('product_id','formula_type_id','material_type')
    @api.depends('product_id','formula_type_id','material_type')
    def onchange_product_id_formula_type_id_to_liquid_selection(self):
        for rec in self:

            if rec.formula_type_id.code == '8':
                liquid_selection = rec.product_id.liquid_selection
                if liquid_selection:
                    rec.update({
                        'liquid_selection':liquid_selection
                    })
            else:
                # Hide the liquid fields when it is not necessary. Also reset the liquid selection.
                rec.update({
                        'liquid_selection':False
                    })
    def get_iso_percentage(self,product_name):
        if not product_name:
            return 0
        if '24 PCF' in product_name:
            return  1 - 0.6423
        elif '27 PCF' in product_name:
            return  1 - 0.6423
        elif '30 PCF' in product_name:
            return  1 - 0.5750
        elif '90 SHORE A' in product_name:
            return  1 - 0.6379
        elif '95 SHORE A' in product_name:
            return  1 - 0.4573
        else:
            return 0.4

    # PERF: dropped duplicate @api.onchange — this is a stored compute via the
    # @api.depends below, so the onchange decorator was making it fire twice per
    # UI edit (once as onchange, once as a re-compute of the stored fields).
    @api.depends('product_id','formula_type_id','product_qty','liquid_selection','bom_length', 'bom_width','component_thickness')
    def onchange_product_id_formula_type_id(self):
        # ---------------------------------------------------------------------------
        # FIX #4 — Cache ir.config_parameter lookups ONCE before the record loop.
        #           Previously these were fetched inside the loop — 3 SQL SELECTs
        #           per record.  Now they are fetched at most once per method call.
        # ---------------------------------------------------------------------------
        _icp = self.env['ir.config_parameter'].sudo()
        liquid_default_add_price_1 = float(_icp.get_param('edp_bom_summary.liquid_default_add_price_1', 1.3))
        liquid_default_add_price_2 = float(_icp.get_param('edp_bom_summary.liquid_default_add_price_2', 3.2))
        liquid_default_add_price_mold = float(_icp.get_param('edp_bom_summary.liquid_default_add_price_mold', 50.00))

        # ---------------------------------------------------------------------------
        # PERF: Pre-fetch UoM ids ONCE per method call (was 6+ search() calls per
        # record). All 4 uom.uom rows we ever need are looked up via a single
        # search() with an "in" domain, then bucketed by (name, essex_code).
        # ---------------------------------------------------------------------------
        Uom = self.env['uom.uom']
        uom_each_48_id = Uom.search([('name', '=', 'EACH'), ('essex_code', '=', '48')], limit=1).id or False
        uom_inch_51_id = Uom.search([('name', '=', 'INCH'), ('essex_code', '=', '51')], limit=1).id or False
        # The remaining ones are keyed by name only.
        needed_names = ['g', 'lb', 'GAL', 'in³']
        uom_rows = Uom.search([('name', 'in', needed_names)])
        # First match per name wins (consistent with the original `search(...).id` semantics).
        _uom_by_name = {}
        for u in uom_rows:
            _uom_by_name.setdefault(u.name, u.id)
        uom_g_id  = _uom_by_name.get('g')
        uom_lb_id = _uom_by_name.get('lb')
        uom_gal_id = _uom_by_name.get('GAL')
        uom_in3_id = _uom_by_name.get('in³')

        for rec in self:
            unit_liquid = 0.0
            unit_liquid_2 = 0.0

            total_liquid = 0.0
            total_liquid_2 = 0.0

            total_sub_liquid = 0.0
            total_sub_liquid_2 = 0.0
            price = 0.01

            unit_quantity = rec.unit_quantity
            liquid_uom_id = rec.liquid_uom_id
            liquid_uom_id_2 = rec.liquid_uom_id_2

            # this is code used for liquid
            if rec.formula_type_id.code == '8':
                rec.product_uom_id = uom_each_48_id
            if rec.formula_type_id.code == '8' and rec.liquid_selection:


                product = rec.product_id
                product_qty = rec.product_qty if rec.product_qty else 1

                L = rec.bom_length
                W = rec.bom_width
                T = product.thickness
                # (liquid_default_add_price_* are now pre-fetched above the loop)
              

                
                if rec.liquid_selection == 'URETHANE':
                    T = rec.component_thickness
                    product_qty = rec.bom_id.product_qty
                    unit_liquid = float(L * W * T * 6)
                    unit_liquid_2 = float(float(unit_liquid)/454)

                    liquid_uom_id = uom_g_id
                    liquid_uom_id_2 = uom_lb_id
                    
                    if rec.liquid_sub_categ == 'MATERIAL':
                        iso_percentage = rec.get_iso_percentage(product.name) 
                        price = float(unit_liquid_2) * float(liquid_default_add_price_1) * float(liquid_default_add_price_2)
                        total_sub_liquid = (1-iso_percentage) * unit_liquid * product_qty
                        total_sub_liquid_2 = (1-iso_percentage) * unit_liquid_2 * product_qty
                        unit_quantity =  (1-iso_percentage) * unit_liquid_2
                    else:
                        product_name = rec.connected_detail_liquid.product_id.name
                        iso_percentage = rec.get_iso_percentage(product_name) 
                        price = 0.0
                        total_sub_liquid = iso_percentage * unit_liquid * product_qty
                        total_sub_liquid_2 = iso_percentage * unit_liquid_2 * product_qty
                        unit_quantity =  iso_percentage * unit_liquid_2

                elif rec.liquid_selection == 'ELASTOMER':
                    T = rec.component_thickness
                    product_qty = rec.bom_id.product_qty
                    unit_liquid = float(L * W * T * 14 )
                    unit_liquid_2 = float(float(unit_liquid)/454)

                    liquid_uom_id = uom_g_id
                    liquid_uom_id_2 = uom_lb_id
                    price = float(unit_liquid_2) * float(liquid_default_add_price_1) * float(liquid_default_add_price_2)

                    if rec.liquid_sub_categ == 'MATERIAL':
                        iso_percentage = rec.get_iso_percentage(product.name) 
                        price = float(unit_liquid_2) * float(liquid_default_add_price_1) * float(liquid_default_add_price_2)
                        total_sub_liquid = (1-iso_percentage) * unit_liquid * product_qty
                        total_sub_liquid_2 = (1-iso_percentage) * unit_liquid_2 * product_qty
                        unit_quantity =  (1-iso_percentage) * unit_liquid_2
                    else:
                        product_name = rec.connected_detail_liquid.product_id.name
                        iso_percentage = rec.get_iso_percentage(product_name) 
                        price = 0.0
                        total_sub_liquid = iso_percentage * unit_liquid * product_qty
                        total_sub_liquid_2 = iso_percentage * unit_liquid_2 * product_qty
                        unit_quantity =  iso_percentage * unit_liquid_2
                    
                elif rec.liquid_selection == 'MOLD':
                    unit_liquid_2 = float(L+2.5) * float(W+2.5) * float(T+1.25)
                    unit_liquid= float(float(unit_liquid_2)/231)  #("This would be main unit") and unit_liquid is primary unit

                    liquid_uom_id = uom_gal_id
                    liquid_uom_id_2 = uom_in3_id
                    price = float(unit_liquid) * float(liquid_default_add_price_mold)

                    
                elif rec.liquid_selection == 'POLYSPRAY':
                    unit_liquid = 0

                    liquid_uom_id = uom_in3_id
                    liquid_uom_id_2 = uom_in3_id
                    price = rec.price

                    #update the yield and also the prep operation which is polayspray modify no_of_hits

                    polyspray_operation = rec.bom_prep_operation_line_ids.filtered(lambda op:op.name == 'POLY SPRAY')

                    if polyspray_operation:
                        T = rec.component_thickness
                        polyspray_operation.update({
                            'no_hits':L*W*T
                        })
                    # if polyspray_operation.prep_sequence == 0:
                    #     polyspray_operation.update({
                    #         'prep_sequence':1
                    #     })
                    rec.update({
                        'product_uom_id': uom_inch_51_id,
                    })


                else:
                    unit_liquid = 0

                    liquid_uom_id = uom_in3_id
                    liquid_uom_id_2 = uom_in3_id
                    price = 0.01
                    
                
                # unit_liquid = product.thickness*product.length*product.width*6*1.3
                total_liquid = float(unit_liquid) * float(product_qty) 
                total_liquid_2 = float(unit_liquid_2) * float(product_qty) 

                
                
                # liquid_default_add_price_1 = float(self.env['ir.config_parameter'].sudo().get_param('edp_bom_summary.liquid_default_add_price_1'))
                # liquid_default_add_price_2 = float(self.env['ir.config_parameter'].sudo().get_param('edp_bom_summary.liquid_default_add_price_2'))

                # # liquid_default_add_price_2 = settings.get_values()['liquid_default_add_price_2']

                # print("liquid_default_add_price_1",liquid_default_add_price_1)
                # print("liquid_default_add_price_2",liquid_default_add_price_2)
                



            
                rec.update({
                    'unit_liquid':unit_liquid,
                    'unit_liquid_2':unit_liquid_2,
                    'total_liquid':total_liquid,
                    'total_liquid_2':total_liquid_2,
                    'liquid_uom_id' : liquid_uom_id,
                    'liquid_uom_id_2':liquid_uom_id_2,
                    'price':price,
                    'total_sub_liquid':total_sub_liquid,
                    'total_sub_liquid_2':total_sub_liquid_2,
                    'unit_quantity':unit_quantity
                })
            else:
                liquid_uom_id = rec.liquid_uom_id
                liquid_uom_id_2 = rec.liquid_uom_id_2
                rec.update({
                    'unit_liquid':0.0,
                    'unit_liquid_2':0.0,
                    'total_liquid':0.0,
                    'total_liquid_2':0.0,
                    'liquid_uom_id' : liquid_uom_id,
                    'liquid_uom_id_2':liquid_uom_id_2,
                    'total_sub_liquid':total_sub_liquid,
                    'total_sub_liquid_2':total_sub_liquid_2,
                    'unit_quantity':unit_quantity
                    })


    @api.onchange('material_type')
    def onchange_material_type(self):
        category_sg = self.env['product.category'].search([('type', '=', 'sg'), ('is_default', '=', True)])
        category_rm = self.env['product.category'].search([('type', '=', 'rm'), ('is_default', '=', True)])

        if self.material_type == 'raw_material':

            return {'domain': {'product_id': [('categ_id', '=', category_rm.id),('is_intermediate_product','=',False)]}}
          
        else:
            return {'domain': {'product_id': [('categ_id', '=', category_sg.id),('is_intermediate_product','=',False)]}}
        
    @api.depends('formula_type_id', 'product_uom_id', 'price', 'total_pieces', 'hedge', 'stock_length', 'rack_weight',
                 'raw_weight', 'total_rack_weight', 'freight_rate','pallet_rate', 'pallet_count','no_truck_loads')
    def get_cost_without_hedge_and_fright(self):
        total_cost_with_out_freight = 0.0
        

        for rec in self:
            total_cost = 0
            
            formula_type_code = rec.formula_type_id and rec.formula_type_id.code
            uom_code = rec.product_uom_id and rec.product_uom_id.essex_code
            if uom_code and uom_code == '48':
                total_cost = (rec.price * (1 + float(rec.hedge) / 100)) * rec.total_pieces
            elif uom_code and uom_code == '49':
                total_cost = ((rec.price * (1 + float(rec.hedge)) / 100) * rec.total_pieces * rec.stock_length) / 12
            elif uom_code and uom_code == '46':
                total_cost = ((rec.price * (
                        1 + float(rec.hedge) / 100)) * rec.total_pieces * rec.stock_length) / 1200
            elif uom_code and uom_code == '45':
                total_cost = ((rec.price * (1 + float(rec.hedge) / 100)) * rec.total_pieces) / 100
            elif uom_code and uom_code == '51':
                total_cost = (rec.price * (1 + float(rec.hedge) / 100)) * rec.total_pieces * rec.stock_length
            elif uom_code and uom_code == '47':
                if str(formula_type_code) in ['2', '5', '6']:
                    total_cost = ((rec.price * (1 + float(rec.hedge) / 100)) / 100) * rec.total_rack_weight
                else:
                   total_cost = ((rec.price * (1 + float(rec.hedge) / 100)) / 100) * rec.raw_weight
            elif uom_code and uom_code == '50':
                total_cost = (rec.price * (1 + float(rec.hedge) / 100)) * rec.total_pieces
            else:
                total_cost = 0
            total_cost_with_out_freight = rec.total_cost * rec.exchange_buy_rate
            
            return total_cost_with_out_freight
            

    @api.onchange('product_id','from_component_id','material_type')
    def _onchange_product_id(self):
        # Hedge Would be updated based on the raw material selected
        if self.material_type == 'raw_material':
            product_id = self.product_id
        else:
            product_id = self.from_component_id
        
        if product_id:
            self.update({'hedge':product_id.hedge})
        else:
            self.update({'hedge':10})
    @api.onchange('product_id', 'from_component_id')
    def onchange_products(self):
        res = super(MrpBomLine, self).onchange_products()
        if self.product_id.formula_type_id.code == '8':
            self.update({'formula_type_id': self.product_id.formula_type_id.id})
        return res
    
    @api.depends('formula_type_id', 'product_uom_id', 'price', 'total_pieces', 'hedge', 'stock_length', 'rack_weight','total_inches',
                 'raw_weight', 'total_rack_weight', 'freight_rate', 'no_truck_loads','die_cut_cost','liquid_selection','pallet_rate','pallet_count','product_qty','component_thickness')
    def compute_total_cost(self):
        res = super(MrpBomLine, self).compute_total_cost()
        """ Adding the die cut cost in total cost. """
        for rec in self:
            uom_code = rec.product_uom_id and rec.product_uom_id.essex_code
            if rec.liquid_selection == 'POLYSPRAY' and rec.formula_type_id_code =='8':
                # if uom_code and uom_code == '47':
                fixed_date = fields.Date.from_string("2024-11-25")  # Fixed date: 22nd November
                

                if rec.bom_id.sale_order_id.date_order and fields.Date.from_string(rec.bom_id.sale_order_id.date_order) <= fixed_date:
                    # If due_date is before fixed_date, use adjusted_total_inches_per_piece
                    base_inches = rec.adjusted_total_inches_per_piece

                else:
                    # Otherwise, use adjusted_total_inches
                    base_inches = rec.adjusted_total_inches
                
                rec.total_cost = (base_inches * rec.price) * (1 + float(rec.hedge) / 100)
                
                # rec.total_cost = (rec.price*rec.bom_length*math.ceil(rec.bom_width/6)*6*(rec.component_thickness if rec.component_thickness!=0 else 1)*(1 + float(rec.hedge) / 100))

                total_cost_with_freight = rec.total_cost + (rec.freight_rate * rec.no_truck_loads) + (rec.pallet_rate * rec.pallet_count)
                #     # total_cost_with_freight = rec.total_cost
                rec.total_cost = total_cost_with_freight
            if rec.liquid_selection in ['URETHANE','ELASTOMER'] and rec.formula_type_id_code =='8':
                rec.total_cost = ((rec.price * (1 + float(rec.hedge) / 100))) * rec.bom_id.product_qty
                
                total_cost_with_freight = rec.total_cost + (rec.freight_rate * rec.no_truck_loads) + (rec.pallet_rate * rec.pallet_count)
                rec.total_cost = total_cost_with_freight
            rec.total_cost += rec.die_cut_cost
        return res
    
    @api.depends('formula_type_id','liquid_selection', 'bom_length', 'bom_width', 'material_type', 'material_weight', 'unit_quantity')
    def compute_rack_weight(self):
        rec = super(MrpBomLine, self).compute_rack_weight()

        for rec in self:
            if rec.liquid_selection == 'POLYSPRAY' and rec.formula_type_id_code =='8':
                rec.rack_weight = ((rec.bom_length * rec.bom_width / 144) * rec.material_weight * rec.unit_quantity)

        return rec 
    
    @api.depends('formula_type_id', 'stock_length', 'stock_width', 'material_type', 'material_weight', 'total_pieces','liquid_selection')
    def compute_raw_weight(self):
        rec = super(MrpBomLine, self).compute_raw_weight()
        for rec in self:
            if rec.liquid_selection == 'POLYSPRAY' and rec.formula_type_id_code =='8':
                if rec.stock_length != 0 and rec.stock_width != 0:
                    rec.raw_weight = (rec.stock_length * rec.stock_width / 144 * rec.material_weight * rec.total_pieces)
                else:
                    rec.rack_weight = 0
        return rec

    @api.depends('formula_type_id', 'stock_length', 'stock_width', 'bom_length', 'bom_width','liquid_selection')
    def compute_yield_value(self):
        rec = super(MrpBomLine, self).compute_yield_value()

        for rec in self:
            if rec.liquid_selection == 'POLYSPRAY' and rec.formula_type_id_code =='8':
                if rec.bom_length != 0 and rec.bom_width != 0:
                    rec.yield_value = math.floor(rec.stock_width / rec.bom_width) * math.floor(
                        rec.stock_length / rec.bom_length)
                else:
                    rec.yield_value = 1
                rec.yield_value = math.floor(rec.yield_value)
        return rec 

    @api.depends('formula_type_id', 'bom_length', 'bom_width', 'unit_quantity', 'bom_id.product_qty', 'yield_value',
                 'product_qty','liquid_selection')
    def compute_total_pieces(self):
        rec = super(MrpBomLine, self).compute_total_pieces()

        for rec in self:
            if rec.liquid_selection == 'POLYSPRAY' and rec.formula_type_id_code =='8':
                if rec.bom_length != 0 and rec.bom_width != 0 and rec.yield_value!=0:
                    rec.total_pieces = rec.unit_quantity * rec.bom_id.product_qty / rec.yield_value
                else:
                    rec.total_pieces = 0
        return rec

    @api.depends('total_cost_cad', 'product_qty', 'exchange_buy_rate', 'total_pieces')
    def compute_cost_cad_piece(self):
        """ To eliminate the die cut cost from Cost CAD/Piece in BOM lines """
        res = super(MrpBomLine, self).compute_cost_cad_piece()
        for rec in self:
            exchange_buy_rate = rec.exchange_buy_rate
            product_qty = rec.product_qty
            if product_qty > 0:
             if rec.liquid_selection == 'POLYSPRAY' and rec.formula_type_id_code =='8':
                rec.cost_cad_piece = (rec.total_cost_cad - (((rec.freight_rate * rec.no_truck_loads)+(rec.pallet_rate * rec.pallet_count))*rec.exchange_buy_rate))/product_qty
             else:
                rec.cost_cad_piece -= (rec.die_cut_cost/product_qty)
            else:
                rec.cost_cad_piece = 0
        return res

    @api.onchange('currency_id')
    def _onchange_currency_id(self):
        """
        The function updates the exchange buy rate based on the selected currency.
        """
        for rec in self:
            if rec.currency_id:
                rec.exchange_buy_rate = rec.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == rec.currency_id.name).exchange_buy_rate
    
    @api.onchange('material_type','from_component_id')
    def _onchange_material_type(self):
        """
        The function `_onchange_material_type` sets default values for prep operations based on the
        selected material type and the associated component.
        """
        for rec in self:
            if rec.material_type == 'prep_material':
                if rec.from_component_id:

                    rec.set_default_values_prep_operations()

                    product_prep_operations = rec.from_component_id.prep_operation_ids  
                    # filter(lambda o:o.prep_sequence >0)
                    if len(product_prep_operations) == 0:
                        return 

                    prep_operation_dict = {}
                    for prep_operation in product_prep_operations:
                        prep_operation_dict[prep_operation.name] = prep_operation

                    for bom_prep_operation in rec.bom_prep_operation_line_ids:
                        if bom_prep_operation.name in prep_operation_dict:
                            prep_operation = prep_operation_dict[bom_prep_operation.name]

                            bom_prep_operation.prep_sequence = prep_operation.prep_sequence
                            bom_prep_operation.hit_time = prep_operation.hit_time
                            bom_prep_operation.no_hits = prep_operation.no_hits
                            bom_prep_operation.no_men = prep_operation.no_men
                            bom_prep_operation.setup_time = prep_operation.setup_time
                            bom_prep_operation.short_name = prep_operation.short_name    
                else:
                    rec.set_default_values_prep_operations()
            else:
                rec.set_default_values_prep_operations()
        

    def set_default_values_prep_operations(self):
        """
        The function sets default values for certain fields in a record based on values from another
        related record.
        """
        for rec in self:
            for bom_prep_operation in rec.bom_prep_operation_line_ids:
                if bom_prep_operation.prep_sequence > 0:
                    prep_operation = self.env['prep.operation'].search([('name','=',bom_prep_operation.name)],limit=1)
                    bom_prep_operation.prep_sequence = 0
                    bom_prep_operation.hit_time = prep_operation.hit_time
                    bom_prep_operation.no_hits = prep_operation.no_hits
                    bom_prep_operation.no_men = prep_operation.no_men
                    bom_prep_operation.setup_time = prep_operation.setup_time
                    bom_prep_operation.short_name = prep_operation.short_name 

    def update_default_product_prep_operation(self):
        """
        The function updates the default product preparation operations based on the values in the
        bom_prep_operation_line_ids field.
        """
        for rec in self:
            line_value_list = [(5,0,0)]
            for prep_operation in rec.bom_prep_operation_line_ids:
                if prep_operation.prep_sequence > 0:
                    prep_operation_id = self.env['prep.operation'].search([('name','=',prep_operation.name)],limit=1)
                    record_data = (0, 0, {
                        'product_tmpl_id' : rec.from_component_id.id,
                        'prep_operation_id': prep_operation_id.id,
                        'hit_time': prep_operation.hit_time,
                        'no_hits': prep_operation.no_hits,
                        'no_men': prep_operation.no_men,
                        'setup_time': prep_operation.setup_time,
                        'short_name': prep_operation.short_name,
                        'prep_sequence': prep_operation.prep_sequence,
                        'mrp_workcenter_id': prep_operation.mrp_workcenter_id.id if prep_operation.mrp_workcenter_id else False
                    })
                    line_value_list.append(record_data)
            rec.from_component_id.prep_operation_ids = line_value_list

    def import_mold_details(self):
        default_bom_id = self.env.context.get('default_bom_id')
        return {
            "type": "ir.actions.act_window",
            "res_model": "import.mold.details.wizard",
            "view_mode": 'form',
            "view_id": self.env.ref('edp_bom_summary.import_mold_details_wizard_form_view').id,
            "name": "import Mold Details",
            # "res_id": self.env['import.mold.details.wizard'].create({'parent_bom_id':default_bom_id}).id,
            "context": {'default_parent_bom_id': default_bom_id},
            "target": "new",
        }
        
    def get_prep_labour(self):
        # PERF: cache CAD labour_rate per bom_id (was reading the same Many2one
        # filter on every call inside the loop body if used as a method on a recordset).
        all_prep_vals = []
        cad_rate_cache = {}

        for mrp_bom_line in self:
            bom = mrp_bom_line.bom_id
            bom_id = bom.id
            if bom_id not in cad_rate_cache:
                cad_rate_cache[bom_id] = bom.currency_configuration_ids.filtered(
                    lambda ccid: ccid.currency_id.name == 'CAD'
                ).labour_rate
            labour_rate_cad = cad_rate_cache[bom_id]

            unit_quantity = mrp_bom_line.unit_quantity
            total_quantity = mrp_bom_line.product_qty
            bom_product_qty = bom.product_qty
            detail_no = mrp_bom_line.detail_no

            for prep_operation in mrp_bom_line.bom_prep_operation_line_ids:
                if prep_operation.prep_sequence == 0:
                    continue

                run_time_cal = prep_operation.run_time
                setup_time_cal = prep_operation.setup_time / total_quantity
                qty_total = run_time_cal + setup_time_cal

                all_prep_vals.append({
                    'name': detail_no,
                    'operation_name': prep_operation.name,
                    'Unit_Qty': unit_quantity,
                    'run_time': prep_operation.run_time,
                    'effective_run_time': run_time_cal,
                    'setup_time': prep_operation.setup_time,
                    'setup_time_per_piece': setup_time_cal,
                    'qty_totals': qty_total,
                    'total_hours_per_piece': qty_total / 60,
                    'total_hours': (qty_total * bom_product_qty) / 60,
                    'cad_cost': (qty_total / 60) * labour_rate_cad,
                })

        return all_prep_vals

    
    # @api.model
    # def name_get(self):
    #     result = []
    #     for record in self:
    #         # result.append((record.detail_no, record.product_id))
    #         name = f'{record.detail_no}-{record.product_id}'  # Customize the display format here
    #         result.append((record.id, name))
    #     return result
    

    def name_get(self):
        result = []
        for record in self:
            name = f'{record.detail_no}' + ' ' + f'{record.product_id.name}' # Customize the display format here
            result.append((record.id, name))
        return result

    @api.onchange('liquid_selection', 'from_component_id')
    def _onchange_liquid_selection(self):
        for rec in self:
            if rec.liquid_selection in ['URETHANE', 'ELASTOMER'] and rec.material_type != 'raw_material':
                if rec.from_component_id:
                    rec.material_type = 'raw_material'
                    rec.product_id = rec.from_component_id
                    rec.bom_length = rec.bom_length
                    rec.bom_width = rec.bom_width

                    bom_prep_operation_line_ids = rec.bom_prep_operation_line_ids.filtered(
                        lambda l: l.prep_sequence != 0
                    )

                    for prep_operation in bom_prep_operation_line_ids:
                        prep_operation.prep_sequence = 0