from odoo import  _, models, fields, api

class CopyExistingComponentsInherited(models.Model):
    _name = 'copy.existing.components.wizard'
    
    sale_order_id = fields.Many2one('sale.order', string='Sales Order')
    is_sale_order = fields.Boolean(string='Is a job', default=False)

    filter_type = fields.Selection(string='Filter By:',
        selection=[('sale_order', 'Sale Order'), ('product', 'Product')],
        default='product', compute='_compute_filter_type', inverse='_write_filter_type')
    
    product_tmpl_id = fields.Many2one('product.template', "Product")
    product_domain_ids = fields.Many2many('product.template', compute='_compute_product_domain_ids')
    sales_product_tmpl_id = fields.Many2one('product.template', "Product")

    bom_id = fields.Many2one('mrp.bom', 'Bill Of Material')
    bom_domain_ids = fields.Many2many('mrp.bom', compute='_compute_bom_domain_ids')
    parent_bom_id = fields.Many2one('mrp.bom', 'Bill Of Material ')
    mrp_bom_line_id = fields.Many2one('mrp.bom.line', 'Mrp Bom Line')
    copy_line_ids = fields.One2many('copy.existing.components.line.wizard', 'copy_exiting_id', 'Lines')

    @api.onchange('filter_type')
    def _onchange_filter(self):
        for rec in self:
            if rec.filter_type == 'sale_order':
                rec.product_tmpl_id = False
                rec.bom_id = False
            elif rec.filter_type == 'product':
                rec.sale_order_id = False
                rec.bom_id = False                                
            else:
                rec.sale_order_id = False
                rec.product_tmpl_id = False
                rec.bom_id = False

    @api.onchange('sale_order_id')
    def _compute_product_domain_ids(self):
        for rec in self:
            product_domain = []
            if rec.filter_type == 'sale_order':
                if rec.sale_order_id:
                    product_domain = rec.sale_order_id.order_line.mapped('product_template_id')            
            rec.product_domain_ids = product_domain

    @api.onchange('sales_product_tmpl_id')
    def _onchange_sales_product_tmpl_id(self):
        for rec in self:
            rec.product_tmpl_id = rec.sales_product_tmpl_id
            rec.bom_id = False

    @api.onchange('product_tmpl_id')
    def _compute_bom_domain_ids(self):
        for rec in self:
            # Always assign a value, even if it's an empty recordset            
            boms = []            
            if rec.product_tmpl_id:
                boms = rec.product_tmpl_id.bom_ids                
                if rec.filter_type == 'sale_order' and rec.sale_order_id:
                    boms = boms.filtered(lambda b: b.sale_order_id == rec.sale_order_id)                               
            rec.bom_domain_ids = boms
    
    # @api.depends('sale_order_id', 'filter_type')
    # def _compute_product_domain_ids(self):
    #     for rec in self:
    #         if rec.filter_type == 'sale_order' and rec.sale_order_id:
    #             rec.product_domain_ids = rec.sale_order_id.order_line.mapped('product_template_id')
    #         else:
    #             rec.product_domain_ids = self.env['product.template'].search([])
                
                
   

    @api.depends('is_sale_order')
    def _compute_filter_type(self):
        for rec in self:
            rec.filter_type = 'sale_order' if rec.is_sale_order else 'product'
    
    @api.depends('filter_type')
    def _compute_is_sale_order(self):
        for rec in self:
            rec.is_sale_order = True if rec.filter_type=='sale_order' else False
    
    def _write_filter_type(self):
        for rec in self:
            rec.is_sale_order = rec.filter_type == 'sale_order'

    # @api.onchange('filter_type')
    # def _onchange_filter_type(self):
    #     if self.filter_type=='product':
    #         # self.sale_order_id = False
    #         self.bom_id = False 
    #         domain = [('id','in',self.env['product.template'].search([]).ids)] 
    #         return {'domain':{'product_tmpl_id':domain}}
    #     else:  
    #         self.product_tmpl_id = False
    #         self.bom_id = False 
    #         if self.sale_order_id:
    #             sale_order_lines = self.env['sale.order.line'].search([('order_id', '=', self.sale_order_id.id)])
    #             product_ids = sale_order_lines.mapped('product_template_id.id')
    #             domain = [('id', 'in', product_ids)]
    #             if len(product_ids)==1:
    #                 self.product_tmpl_id = self.env['product.template'].browse(product_ids[0])
    #             return {'domain': {'product_tmpl_id': domain}}
    #         else:
    #             return {'domain': {'product_tmpl_id': []}}

    # @api.onchange('sale_order_id')
    # def onchange_sale_order_id(self):
    #     if self.sale_order_id:
    #         sale_order_lines = self.env['sale.order.line'].search([('order_id','=',self.sale_order_id.id)])
    #         print(sale_order_lines)
    #         product_ids = sale_order_lines.mapped('product_template_id')
    #         if len(product_ids)==1:
    #             self.product_tmpl_id = product_ids[0]
    #         return {'domain':{'product_tmpl_id':[('id','in',product_ids.ids)]}}
    #     else:
    #         self.product_tmpl_id = False
    
    
    # @api.onchange('product_tmpl_id')
    # def onchange_product_tmpl_id(self):
    #     self.bom_id = False
    #     self.mrp_bom_line_id = False
    #     if self.filter_type == 'sale_order':
    #         if self.product_tmpl_id and self.sale_order_id:
    #             bom_ids = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_tmpl_id.id), ('sale_order_id', '=', self.parent_bom_id.sale_order_id.id)])
    #             if len(bom_ids)==1:
    #                 self.bom_id = bom_ids[0]
    #         else :
    #             if self.product_tmpl_id:
    #                 bom_ids = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_tmpl_id.id)])
    #                 if len(bom_ids)==1:
    #                     self.bom_id = bom_ids[0]
                
    # @api.depends('product_tmpl_id', 'sale_order_id', 'filter_type')
    # def _compute_bom_domain_ids(self):
    #     for rec in self:
    #         # Always assign a value, even if it's an empty recordset
    #         rec.bom_domain_ids = self.env['mrp.bom']
    #         if rec.product_tmpl_id:
    #             if rec.filter_type == 'sale_order' and rec.sale_order_id:
    #                 rec.bom_domain_ids = self.env['mrp.bom'].search([
    #                     ('product_tmpl_id', '=', rec.product_tmpl_id.id),
    #                     ('sale_order_id', '=', rec.sale_order_id.id)
    #                 ])
    #             else:
    #                 rec.bom_domain_ids = self.env['mrp.bom'].search([
    #                     ('product_tmpl_id', '=', rec.product_tmpl_id.id)
    #             ])
                
                
        

            
    # @api.onchange('product_tmpl_id')
    # def onchange_product_tmpl_id(self):
    #     # self.bom_id = False
    #     if self.is_sale_order:
    #         if self.product_tmpl_id and self.sale_order_id:
    #             return {'domain': {'bom_id': [('product_tmpl_id', '=', self.product_tmpl_id.id),('sale_order_id','=',self.sale_order_id.id)]}}
    #     else:
    #         if self.product_tmpl_id:
    #             return {'domain': {'bom_id': [('product_tmpl_id', '=', self.product_tmpl_id.id)]}}
            
            
    def select_all_component(self):
        if self.copy_line_ids:
            for line in self.copy_line_ids:
                line.select_component = True
        return {
            'name': (_('Copy Exiting Components')),
            'view_mode': 'form',
            'view_id': False,
            'res_model': self._name,
            'domain': [],
            'context': dict(self._context, active_ids=self.ids),
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': self.id,
        }
        
   


   
    # def action_generate_lines_from_bom(self):
    #     self.copy_line_ids = [(5, 0, 0)]
    #     if self.bom_id:
    #         copy_line_ids_1 = []
    #         for bom_line_id in self.bom_id.bom_line_ids:
    #             prep_operation_line_ids = []
    #             for line in bom_line_id.bom_prep_operation_line_ids:
    #                 prep_operation_line_ids.append([0, 0, {
    #                     'name': line.name,
    #                     'mrp_workcenter_id': line.mrp_workcenter_id.id if line.mrp_workcenter_id else False,
    #                     'hit_time': line.hit_time,
    #                     'no_hits': line.no_hits,
    #                     'no_men': line.no_men,
    #                     'setup_time': line.setup_time,
    #                     'short_name': line.short_name,
    #                     'prep_sequence': line.prep_sequence,
    #                     'run_time': line.run_time
    #                 }])
    #             vals = {
    #                 'product_id': bom_line_id.product_id.id,
    #                 'product_qty': bom_line_id.product_qty,
    #                 'product_uom_id': bom_line_id.product_uom_id.id,
    #                 'material_type': bom_line_id.material_type,
    #                 'detail_no': bom_line_id.detail_no,
    #                 'from_component_id': bom_line_id.from_component_id.id if bom_line_id.from_component_id else False,
    #                 'unit_quantity': bom_line_id.unit_quantity,
    #                 'stock_length': bom_line_id.stock_length if bom_line_id.from_component_id else False,
    #                 'stock_width': bom_line_id.stock_width if bom_line_id.from_component_id else False,
    #                 'stock_length_mm': bom_line_id.stock_length_mm if bom_line_id.from_component_id else False,
    #                 'stock_width_mm': bom_line_id.stock_width_mm if bom_line_id.from_component_id else False,
    #                 'bom_length': bom_line_id.bom_length,
    #                 'bom_length_mm': bom_line_id.bom_length_mm,
    #                 'bom_width': bom_line_id.bom_width,
    #                 'bom_width_mm': bom_line_id.bom_width_mm,
    #                 'component_thickness':bom_line_id.component_thickness,
    #                 'from_qty': bom_line_id.from_qty if bom_line_id.from_component_id else False,
    #                 'bom_prep_operation_line_ids': prep_operation_line_ids,
    #                 'lead_time': bom_line_id.lead_time,
    #                 'material_weight': bom_line_id.material_weight,
    #                 'material_notes': bom_line_id.material_notes,
    #                 'formula_type_id': bom_line_id.formula_type_id.id if bom_line_id.formula_type_id else False,
    #                 'partner_id': bom_line_id.partner_id.id if bom_line_id.partner_id else False,
    #                 'currency_id': bom_line_id.currency_id.id if bom_line_id.currency_id else False,
    #                 'date_of_price': bom_line_id.date_of_price,
    #                 'exchange_buy_rate': bom_line_id.exchange_buy_rate,
    #                 'price': bom_line_id.price,
    #                 'hedge': bom_line_id.hedge,
    #                 'freight_rate': bom_line_id.freight_rate,
    #                 'no_truck_loads': bom_line_id.no_truck_loads,
    #                 'component_image': bom_line_id.component_image,
    #                 'liquid_selection': bom_line_id.liquid_selection,
    #                 'pallet_rate':bom_line_id.pallet_rate,
    #                 'pallet_count':bom_line_id.pallet_count,
                    
    #             }
    #             copy_line_ids_1.append([0, 0,vals])
    #         self.copy_line_ids = copy_line_ids_1
    #     return {
    #         'name': (_('Copy Exiting Components')),
    #         'view_mode': 'form',
    #         'res_model': self._name,
    #         'type': 'ir.actions.act_window',
    #         'target': 'new',
    #         'res_id': self.id,
    #     }


    def action_generate_lines_from_bom(self):
        self.copy_line_ids = [(5, 0, 0)]
        if self.bom_id:
            copy_line_ids_1 = []
            for bom_line_id in self.bom_id.bom_line_ids:
                # prep_operation_line_ids = []
                # for line in bom_line_id.bom_prep_operation_line_ids:
                #     prep_operation_line_ids.append([0, 0, {
                #         'name': line.name,
                #         'mrp_workcenter_id': line.mrp_workcenter_id.id if line.mrp_workcenter_id else False,
                #         'hit_time': line.hit_time,
                #         'no_hits': line.no_hits,
                #         'no_men': line.no_men,
                #         'setup_time': line.setup_time,
                #         'short_name': line.short_name,
                #         'prep_sequence': line.prep_sequence,
                #         'run_time': line.run_time
                #     }])
                vals = {
                    'product_id': bom_line_id.product_id.id,
                    'product_qty': bom_line_id.product_qty,
                    'product_uom_id': bom_line_id.product_uom_id.id,
                    'material_type': bom_line_id.material_type,
                    'detail_no': bom_line_id.detail_no,
                    'from_component_id': bom_line_id.from_component_id.id if bom_line_id.from_component_id else False,
                    'unit_quantity': bom_line_id.unit_quantity,
                    'stock_length': bom_line_id.stock_length if bom_line_id.from_component_id else False,
                    'stock_width': bom_line_id.stock_width if bom_line_id.from_component_id else False,
                    'stock_length_mm': bom_line_id.stock_length_mm if bom_line_id.from_component_id else False,
                    'stock_width_mm': bom_line_id.stock_width_mm if bom_line_id.from_component_id else False,
                    'bom_length': bom_line_id.bom_length,
                    'bom_length_mm': bom_line_id.bom_length_mm,
                    'bom_width': bom_line_id.bom_width,
                    'bom_width_mm': bom_line_id.bom_width_mm,
                    'component_thickness':bom_line_id.component_thickness,
                    'from_qty': bom_line_id.from_qty if bom_line_id.from_component_id else False,
                    # 'bom_prep_operation_line_ids': prep_operation_line_ids,
                    'lead_time': bom_line_id.lead_time,
                    'material_weight': bom_line_id.material_weight,
                    'material_notes': bom_line_id.material_notes,
                    'formula_type_id': bom_line_id.formula_type_id.id if bom_line_id.formula_type_id else False,
                    'partner_id': bom_line_id.partner_id.id if bom_line_id.partner_id else False,
                    'currency_id': bom_line_id.currency_id.id if bom_line_id.currency_id else False,
                    'date_of_price': bom_line_id.date_of_price,
                    'exchange_buy_rate': bom_line_id.exchange_buy_rate,
                    'price': bom_line_id.price,
                    'hedge': bom_line_id.hedge,
                    'freight_rate': bom_line_id.freight_rate,
                    'no_truck_loads': bom_line_id.no_truck_loads,
                    'component_image': bom_line_id.component_image,
                    'liquid_selection': bom_line_id.liquid_selection,
                    'pallet_rate':bom_line_id.pallet_rate,
                    'pallet_count':bom_line_id.pallet_count,
                    'original_bom_line_id': bom_line_id.id,
                }
                copy_line_ids_1.append([0, 0,vals])
            self.copy_line_ids = copy_line_ids_1
        return {
            'name': (_('Copy Exiting Components')),
            'view_mode': 'form',
            'res_model': self._name,
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': self.id,
        }

    def action_add_exiting_components(self):
        for copy_line_id in self.copy_line_ids:
            prep_operation_line_ids = []            
            for line in copy_line_id.original_bom_line_id.bom_prep_operation_line_ids:
                prep_operation_line_ids.append([0, 0, {
                    'name': line.name,
                    'mrp_workcenter_id': line.mrp_workcenter_id.id,
                    'hit_time': line.hit_time,
                    'no_hits': line.no_hits,
                    'no_men': line.no_men,
                    'setup_time': line.setup_time,
                    'short_name': line.short_name,
                    'prep_sequence': line.prep_sequence,
                    'run_time': line.run_time
                }])
            if copy_line_id.select_component:
                self.env['mrp.bom.line'].create({
                    'bom_id': self.parent_bom_id.id,
                    'product_qty': copy_line_id.product_qty,
                    'product_id': copy_line_id.product_id.id,
                    'product_uom_id': copy_line_id.product_uom_id.id,
                    'material_type': copy_line_id.material_type,
                    'detail_no': copy_line_id.detail_no,
                    'from_component_id': copy_line_id.from_component_id.id if copy_line_id.from_component_id else '',
                    'unit_quantity': copy_line_id.unit_quantity if copy_line_id.unit_quantity else '',
                    'stock_length': copy_line_id.stock_length if copy_line_id.from_component_id else '',
                    'stock_width': copy_line_id.stock_width if copy_line_id.from_component_id else '',
                    'stock_length_mm': copy_line_id.stock_length_mm if copy_line_id.from_component_id else '',
                    'stock_width_mm': copy_line_id.stock_width_mm if copy_line_id.from_component_id else '',
                    'bom_length': copy_line_id.bom_length,
                    'bom_length_mm': copy_line_id.bom_length_mm,
                    'bom_width': copy_line_id.bom_width,
                    'bom_width_mm': copy_line_id.bom_width_mm,
                    'component_thickness':copy_line_id.component_thickness,
                    'from_qty': copy_line_id.from_qty if copy_line_id.from_component_id else '',
                    'bom_prep_operation_line_ids': prep_operation_line_ids,
                    'lead_time': copy_line_id.lead_time,
                    'material_weight': copy_line_id.material_weight,
                    'material_notes': copy_line_id.material_notes,
                    'formula_type_id': copy_line_id.formula_type_id.id,
                    'partner_id': copy_line_id.partner_id.id,
                    'currency_id': copy_line_id.currency_id.id,
                    'date_of_price': copy_line_id.date_of_price,
                    'exchange_buy_rate': copy_line_id.exchange_buy_rate,
                    'price': copy_line_id.price,
                    'hedge': copy_line_id.hedge,
                    'freight_rate': copy_line_id.freight_rate,
                    'no_truck_loads': copy_line_id.no_truck_loads,
                    'component_image': copy_line_id.component_image,
                    'pallet_rate':copy_line_id.pallet_rate,
                    'pallet_count':copy_line_id.pallet_count,
                    'die_cut_cost': copy_line_id.original_bom_line_id.die_cut_cost,
                    # 'liquid_selection': copy_line_id.liquid_selection,
                })
        self.parent_bom_id.update({'product_qty':self.parent_bom_id.product_qty})

    # def action_add_exiting_components(self):
    #     for copy_line_id in self.copy_line_ids:
    #         prep_operation_line_ids = []
    #         for line in copy_line_id.bom_prep_operation_line_ids:
    #             prep_operation_line_ids.append([0, 0, {
    #                 'name': line.name,
    #                 'mrp_workcenter_id': line.mrp_workcenter_id.id,
    #                 'hit_time': line.hit_time,
    #                 'no_hits': line.no_hits,
    #                 'no_men': line.no_men,
    #                 'setup_time': line.setup_time,
    #                 'short_name': line.short_name,
    #                 'prep_sequence': line.prep_sequence,
    #                 'run_time': line.run_time
    #             }])
    #         if copy_line_id.select_component:
    #             self.env['mrp.bom.line'].create({
    #                 'bom_id': self.parent_bom_id.id,
    #                 'product_qty': copy_line_id.product_qty,
    #                 'product_id': copy_line_id.product_id.id,
    #                 'product_uom_id': copy_line_id.product_uom_id.id,
    #                 'material_type': copy_line_id.material_type,
    #                 'detail_no': copy_line_id.detail_no,
    #                 'from_component_id': copy_line_id.from_component_id.id if copy_line_id.from_component_id else '',
    #                 'unit_quantity': copy_line_id.unit_quantity if copy_line_id.unit_quantity else '',
    #                 'stock_length': copy_line_id.stock_length if copy_line_id.from_component_id else '',
    #                 'stock_width': copy_line_id.stock_width if copy_line_id.from_component_id else '',
    #                 'stock_length_mm': copy_line_id.stock_length_mm if copy_line_id.from_component_id else '',
    #                 'stock_width_mm': copy_line_id.stock_width_mm if copy_line_id.from_component_id else '',
    #                 'bom_length': copy_line_id.bom_length,
    #                 'bom_length_mm': copy_line_id.bom_length_mm,
    #                 'bom_width': copy_line_id.bom_width,
    #                 'bom_width_mm': copy_line_id.bom_width_mm,
    #                 'component_thickness':copy_line_id.component_thickness,
    #                 'from_qty': copy_line_id.from_qty if copy_line_id.from_component_id else '',
    #                 'bom_prep_operation_line_ids': prep_operation_line_ids,
    #                 'lead_time': copy_line_id.lead_time,
    #                 'material_weight': copy_line_id.material_weight,
    #                 'material_notes': copy_line_id.material_notes,
    #                 'formula_type_id': copy_line_id.formula_type_id.id,
    #                 'partner_id': copy_line_id.partner_id.id,
    #                 'currency_id': copy_line_id.currency_id.id,
    #                 'date_of_price': copy_line_id.date_of_price,
    #                 'exchange_buy_rate': copy_line_id.exchange_buy_rate,
    #                 'price': copy_line_id.price,
    #                 'hedge': copy_line_id.hedge,
    #                 'freight_rate': copy_line_id.freight_rate,
    #                 'no_truck_loads': copy_line_id.no_truck_loads,
    #                 'component_image': copy_line_id.component_image,
    #                 'pallet_rate':copy_line_id.pallet_rate,
    #                 'pallet_count':copy_line_id.pallet_count,
    #                 # 'liquid_selection': copy_line_id.liquid_selection,
    #             })
    #     self.parent_bom_id.update({'product_qty':self.parent_bom_id.product_qty})

class CopyExistingComponentsLine(models.Model):
    _name = 'copy.existing.components.line.wizard'
    _description = 'Copy Existing Coponents Line Wizard'

    copy_exiting_id = fields.Many2one('copy.existing.components.wizard', 'Copy Existing')
    product_id = fields.Many2one('product.product', 'Product')
    product_qty = fields.Float('Quantity')
    product_uom_id = fields.Many2one('uom.uom', 'Product Unit Of Measure')
    select_component = fields.Boolean('Select')
    detail_no = fields.Char('Detail No')
    from_component_id = fields.Many2one('product.product', 'From Component')
    bom_length = fields.Float('BOM Length')
    bom_width = fields.Float('BOM Width')
    component_thickness = fields.Float('Thickness')
    bom_length_mm = fields.Float('BOM Length (MM)')
    bom_width_mm = fields.Float('BOM Width (MM)')
    stock_length = fields.Float('Stock Length')
    stock_width = fields.Float('Stock Width')
    stock_length_mm = fields.Float('Stock Length (MM)')
    stock_width_mm = fields.Float('Stock Width (MM)')
    unit_quantity = fields.Float('Unit Quantity')
    material_type = fields.Selection([('raw_material', 'Raw Material'), ('prep_material', 'Prep Material')], string='Material Type')
    from_qty = fields.Float('Quantity ')
    bom_prep_operation_line_ids = fields.One2many('bom.prep.operation.line', 'copy_exiting_id', 'Prep Operation')
    lead_time = fields.Float('Lead Time')
    formula_type_id = fields.Many2one('formula.type', 'Formula Type')
    material_notes = fields.Text('Material Notes')
    partner_id = fields.Many2one('res.partner', 'Supplier')
    currency_id = fields.Many2one('res.currency', 'Currency')
    date_of_price = fields.Date('Date Of Price')
    exchange_buy_rate = fields.Float('Exchange Buy Rate')
    price = fields.Float('Price')
    hedge = fields.Integer('Hedge')
    freight_rate = fields.Float('Freight Rate')
    component_image = fields.Binary('Image for Component')
    no_truck_loads = fields.Integer('No Of Truck Loads')
    material_weight = fields.Float('Material Weight')
    liquid_selection = fields.Selection([
        ('URETHANE', 'Polyurethane'),
        ('ELASTOMER','Elastomer'),
        ('MOLD','Mold Cast'),
        ('POLYSPRAY','Poly Spray')
    ], string='Liquid Selection')
    pallet_rate = fields.Float('Pallet rate')
    pallet_count = fields.Integer('No Of pallet')
    original_bom_line_id = fields.Many2one('mrp.bom.line', 'Original BOM Line')

    