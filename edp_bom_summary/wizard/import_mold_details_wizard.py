from odoo import models, fields, api ,_
from odoo.exceptions import ValidationError

class CopyExistingComponents(models.Model):
    _name = 'import.mold.details.wizard'
    _description = "import.mold.details.wizard"

    product_tmpl_id = fields.Many2one('product.template', "Product")
    product_tmpl_id_domain = fields.Many2many('product.template', compute='_compute_product_tmpl_id_domain')

    bom_id = fields.Many2one('mrp.bom', 'Bill Of Material')
    parent_bom_id = fields.Many2one('mrp.bom', 'Bill Of Material')

    mrp_bom_line_id = fields.Many2one('mrp.bom.line', 'Mrp Bom Line')
    mrp_bom_line_domain_ids = fields.Many2many(
    'mrp.bom.line', compute='_compute_mrp_bom_line_domain_ids'
)
    copy_line_ids = fields.One2many('import.mold.details.line.wizard', 'copy_exiting_id', 'Lines')
    select_all = fields.Boolean('Select All')
    @api.depends('parent_bom_id')
    def _compute_product_tmpl_id_domain(self):
        for rec in self:
            if rec.parent_bom_id and rec.parent_bom_id.sale_order_id:
                product_templates = rec.parent_bom_id.sale_order_id.order_line.mapped('product_template_id').filtered(
                    lambda p: p.id != rec.parent_bom_id.product_tmpl_id.id
                )
                rec.product_tmpl_id_domain = product_templates
            else:
                rec.product_tmpl_id_domain = [(5, 0, 0)]

    # @api.onchange('parent_bom_id')
    # def onchange_parent_bom_id(self):
    #     print("parent_bom_id",self.parent_bom_id)
    #     self.product_tmpl_id = False
    #     self.copy_line_ids = [(5,0,0)]
    #     if self.parent_bom_id.sale_order_id:
    #         ids = self.parent_bom_id.sale_order_id.order_line.mapped('product_template_id').filtered(lambda l:l.id != self.parent_bom_id.product_tmpl_id.id)
    #         print(ids)
    #         if len(ids)==1:
    #             self.product_tmpl_id = ids[0]
    #         else:
    #            domain =  {'product_tmpl_id': [('id', 'in', ids.ids)]}
    #            print("domain",domain)
    #            return {'domain':domain }
    
    # @api.onchange('parent_bom_id')
    # def onchange_parent_bom_id(self):
    #     self.product_tmpl_id = False
    #     self.copy_line_ids = [(5, 0, 0)]

    #     if self.parent_bom_id.sale_order_id:
    #         ids = self.parent_bom_id.sale_order_id.order_line.mapped('product_template_id').filtered(
    #             lambda l: l.id != self.parent_bom_id.product_tmpl_id.id
    #         )
    #         if len(ids) == 1:
    #             self.product_tmpl_id = ids[0].id
    #         else:
    #             self.product_tmpl_id = False  # force refresh
            
    #         # Trick to refresh dropdown in modal
    #         return {
    #             'value': {'product_tmpl_id': False},  # force clear
    #             'domain': {'product_tmpl_id': [('id', 'in', ids.ids)]}
    #         }

    @api.onchange('product_tmpl_id')
    def onchange_product_tmpl_id(self):
        self.bom_id = False
        self.mrp_bom_line_id = False
        self.copy_line_ids = [(5,0,0)]
        if self.product_tmpl_id:
            bom_ids = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_tmpl_id.id), ('sale_order_id', '=', self.parent_bom_id.sale_order_id.id)])
            if len(bom_ids)==1:
                self.bom_id = bom_ids[0]
            return {'domain': {'bom_id': [('id','in',bom_ids.ids)]}}
        
        
    @api.depends('bom_id')
    def _compute_mrp_bom_line_domain_ids(self):
        for rec in self:
            if rec.bom_id:
                # Apply filter if needed here (e.g., formula_type_id.code == '8')
                filtered_lines = rec.bom_id.bom_line_ids
                rec.mrp_bom_line_domain_ids = filtered_lines
            else:
                rec.mrp_bom_line_domain_ids = [(5, 0, 0)]
                
                
    @api.onchange('bom_id')
    def onchange_bom_id(self):
        self.mrp_bom_line_id = False 
        self.copy_line_ids = [(5, 0, 0)]
        if self.bom_id:
            filtered_ids = self.bom_id.bom_line_ids
            if len(filtered_ids) == 1:
                self.mrp_bom_line_id = filtered_ids[0]

    # @api.onchange('bom_id')
    # def onchange_bom_id(self):
    #     self.mrp_bom_line_id = False 
    #     self.copy_line_ids = [(5,0,0)]
    #     if self.bom_id:
    #         # filtered_ids = self.bom_id.bom_line_ids.filtered(lambda l: l.formula_type_id.code == '8')
    #         filtered_ids = self.bom_id.bom_line_ids
    #         if len(filtered_ids) == 1:
    #             self.mrp_bom_line_id = filtered_ids[0]
    #         return {'domain': {'mrp_bom_line_id': [('id','in',filtered_ids.ids)]}}
    
    
    def action_generate_lines_from_bom(self):

        
        if not self.mrp_bom_line_id:
            return
        else:
            mrp_bom_line_id = self.mrp_bom_line_id
            old_bom_id = self.bom_id 
            old_product_tmpl_id = self.product_tmpl_id
            copy_exiting_id = self.id
            
        bom_id = self.env['bom.line.product.template'].search([('name','=','MOLD'),('code','=',1)],limit=1).mrp_bom_id
        
        if bom_id:
            mold_details = [(5,0,0)]
            val_list = []
            for bom_line_id in bom_id.bom_line_ids:
                prep_operation_line_ids = []
                for line in bom_line_id.bom_prep_operation_line_ids:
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
                    
                detail_no = mrp_bom_line_id.detail_no + ' - ' + bom_line_id.detail_no
                unit_quantity = bom_line_id.unit_quantity
                from_component_id = bom_line_id.from_component_id.id if bom_line_id.from_component_id else ''
                bom_length = mrp_bom_line_id.product_id.product_tmpl_id.length
                bom_width = mrp_bom_line_id.product_id.product_tmpl_id.width
                bom_thickness  = mrp_bom_line_id.product_id.product_tmpl_id.thickness

                if mrp_bom_line_id.formula_type_id.code == '8':

                    bom_length = mrp_bom_line_id.bom_length
                    bom_width =  mrp_bom_line_id.bom_width
                    bom_thickness = mrp_bom_line_id.component_thickness
                    unit_quantity = mrp_bom_line_id.unit_quantity


                if bom_line_id.detail_no=='F100 BLUE PART A & B' or bom_line_id.detail_no=='PINS' or bom_line_id.detail_no=='TOOLING BOARD':
                    detail_no , product_id = detail_no,bom_line_id.product_id 
                    if bom_line_id.detail_no=='F100 BLUE PART A & B' :
                        length = bom_length + 4
                        width = bom_width + 4
                        thickness = bom_thickness + 2
                        unit_quantity = bom_line_id.unit_quantity
                    if bom_line_id.detail_no=='PINS' :
                        length = bom_line_id.bom_length
                        width = bom_line_id.bom_width
                        thickness = 0.0
                        unit_quantity = bom_line_id.unit_quantity
                    if bom_line_id.detail_no=='TOOLING BOARD':
                         length = bom_length
                         width = bom_width
                         thickness = bom_thickness

                         
                         from_component_id = self.get_raw_material_based_on_tooling_board_thickness(bom_thickness)
                         if length > 60.0 or width > 20.0:
                            unit_quantity = 2
                         else :
                            unit_quantity = 1



                         
                else:
                    mold_product = mrp_bom_line_id.product_id.product_tmpl_id
                    unit_quantity = bom_line_id.unit_quantity

                    if bom_line_id.detail_no == 'ALUMINUM LID':    
                        material_prefix = 'ALUMINUM LID'
                        length = bom_length + 6
                        width = bom_width + 4
                        thickness = 0.5 
                        product_description = ''

                    if bom_line_id.detail_no == 'PLYWOOD BASE':
                        material_prefix = 'LUMBER'
                        length = bom_length + 6
                        width = bom_width + 4
                        thickness = 0.75 
                        product_description = 'GRD PRESSURE TREATED PLYWOOD'
                    
                    if bom_line_id.detail_no == 'PLYWOOD ENDS':
                        material_prefix = 'LUMBER'
                        length = bom_width + 4
                        width = bom_thickness + 2
                        thickness = 0.75 
                        product_description = 'GRD PRESSURE TREATED PLYWOOD'

                    if bom_line_id.detail_no == 'PLYWOOD SIDES':
                        material_prefix = 'LUMBER'
                        length = bom_length + 4
                        width = bom_thickness + 2
                        thickness = 0.75
                        product_description = 'GRD PRESSURE TREATED PLYWOOD'

                  
                product_id = False
                product_tmpl_id = self.env['product.template'].search([('material_prefix','=',material_prefix),('thickness','=',thickness),('length','=',length),('width','=',width),('product_description','=',product_description)],limit=1)
                if product_tmpl_id:
                     product_id = self.env['product.product'].search([('product_tmpl_id','=',product_tmpl_id.id)])
                if not product_id:
                     product_id = bom_line_id.product_id 

                dimentions = []
                product_id = bom_line_id.product_id
                if bom_line_id.detail_no == 'PINS':
                    product_name = 'PINS'

                else : 
                    dimentions.append(' ' + str(thickness) + str(product_id.thickness_uom_id.name) + ' ')
                    dimentions.append(' ' + (str(length)) + str(product_id.length_uom_id.name) + ' ')
                    dimentions.append(' ' + (str(width)) + str(product_id.width_uom_id.name) + ' ')
                    dimention_name = "X".join(dimentions) if thickness else ''
                    if bom_line_id.detail_no == 'F100 BLUE PART A & B':
                        product_id.thickness = thickness
                    product_name = str(
                    product_id.material_prefix if product_id.material_prefix else '') + " " + ":" + dimention_name + "-" + " " + str(
                    product_id.product_description if product_id.product_description else '')

        # return detail_no,product_id

                              
                vals = {
                    'product' : product_name,
                    'copy_exiting_id': copy_exiting_id,
                    'product_id': product_id.id,
                    'product_qty': unit_quantity,
                    'product_uom_id': bom_line_id.product_uom_id.id,
                    'material_type': bom_line_id.material_type,
                    'detail_no': detail_no,
                    'from_component_id': from_component_id,
                    'unit_quantity': unit_quantity,
                    'stock_length': bom_line_id.stock_length if bom_line_id.from_component_id else '',
                    'stock_width': bom_line_id.stock_width if bom_line_id.from_component_id else '',
                    'stock_length_mm': bom_line_id.stock_length_mm if bom_line_id.from_component_id else '',
                    'stock_width_mm': bom_line_id.stock_width_mm if bom_line_id.from_component_id else '',
                    'bom_length': length,
                    'bom_length_mm': length*2.54,
                    'bom_width': width,
                    'bom_width_mm': width*2.54,
                    'from_qty': bom_line_id.from_qty if bom_line_id.from_component_id else '',
                    'bom_prep_operation_line_ids': prep_operation_line_ids,
                    'lead_time': bom_line_id.lead_time,
                    'material_weight': bom_line_id.material_weight,
                    'material_notes': bom_line_id.material_notes,
                    'formula_type_id': bom_line_id.formula_type_id.id,
                    'liquid_selection': bom_line_id.liquid_selection,
                    'partner_id': bom_line_id.partner_id.id,
                    'currency_id': bom_line_id.currency_id.id,
                    'date_of_price': bom_line_id.date_of_price,
                    'exchange_buy_rate': bom_line_id.exchange_buy_rate,
                    'price': bom_line_id.price,
                    'hedge': bom_line_id.hedge,
                    'freight_rate': bom_line_id.freight_rate,
                    'no_truck_loads': bom_line_id.no_truck_loads,
                    'component_image': bom_line_id.component_image,
                }
                
                val_list.append(vals)
            copy_line_ids = [(5,0,0)]
            for vals in val_list:
                copy_line_ids.append((0,0,vals))
            self.copy_line_ids = copy_line_ids
            self.mrp_bom_line_id = mrp_bom_line_id
        return {
                'type': 'ir.actions.act_window',
                'res_model': self._name,
                'res_id': self.id,
                'view_mode': 'form',
                'target': 'new',
            }

        
    def get_product_information(self,mrp_bom_line_id,bom_line_id):
        detail_no = mrp_bom_line_id.detail_no + ' - ' + bom_line_id.detail_no

        if bom_line_id.detail_no=='F100 BLUE PART A & B':
            return detail_no,bom_line_id.product_id

        mold_product = mrp_bom_line_id.product_id.product_tmpl_id

        if bom_line_id.detail_no == 'ALUMINUM LID':    
                        material_prefix = 'ALUMINUM LID'
                        length = mold_product.length + 6
                        width = mold_product.width + 4
                        thickness = 0.5 
                        product_description = ''

        if bom_line_id.detail_no == 'PLYWOOD BASE':
                        material_prefix = 'LUMBER'
                        length = mold_product.length + 6
                        width = mold_product.width + 4
                        thickness = 0.75 
                        product_description = 'GRD PRESSURE TREATED PLYWOOD'
                    
        if bom_line_id.detail_no == 'PLYWOOD ENDS':
                        material_prefix = 'LUMBER'
                        length = mold_product.width + 4
                        width = mold_product.thickness + 2
                        thickness = 0.75 
                        product_description = 'GRD PRESSURE TREATED PLYWOOD'

        if bom_line_id.detail_no == 'PLYWOOD SIDES':
                        material_prefix = 'LUMBER'
                        length = mold_product.length + 4
                        width = mold_product.thickness + 2
                        thickness = 0.75
                        product_description = 'GRD PRESSURE TREATED PLYWOOD'

       

        

        product_id = self.env['product.product'].search([('material_prefix','=',material_prefix),('thickness','=',thickness),('length','=',length),('width','=',width),('product_description','=',product_description)],limit=1)

        if not product_id:
            product_id = bom_line_id.product_id.copy()
            product_id.length = length 
            product_id.width = width 
            product_id.thickness = thickness 
            product_id._onchange_names() 
        return detail_no,product_id 


         
    def get_raw_material_based_on_tooling_board_thickness(self,thickness):
        name=''
        if thickness<2:
            name='PROLAB 65 1500 x 500 x 2" TOOLING BOARD'
        elif thickness<3:
            name='PROLAB 65 1500 x 500 x 3" TOOLING BOARD'
        else:
            name='PROLAB 65 1500 x 500 x 4" TOOLING BOARD'
        product_id = self.env['product.product'].search([('name','=',name)])
        if product_id:
            return product_id.id
        else:
            raise ValidationError(_("The operation can not be completed. Unable to find product ",name))

    def action_import_exiting_components(self):
        for copy_line_id in self.copy_line_ids:
            prep_operation_line_ids = []
            for line in copy_line_id.bom_prep_operation_line_ids:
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

            current_product_id = copy_line_id.product_id.product_tmpl_id


            if copy_line_id.product_id.product_tmpl_id.name == 'PINS':
                 current_product_id = copy_line_id.product_id
                 copy_line_id.product_id = current_product_id
                 from_component_id = False
            else:
                product_id = False
                from_component_id = copy_line_id.from_component_id.id if copy_line_id.from_component_id else ''
                if copy_line_id.product_id.product_tmpl_id.material_prefix != 'PROLAB 65':
                    product_tmpl_id = self.env['product.template'].search([('material_prefix','=',current_product_id.material_prefix),('thickness','=',current_product_id.thickness),('length','=',copy_line_id.bom_length),('width','=',copy_line_id.bom_width),('product_description','=',current_product_id.product_description)],limit=1)
                else:
                    from_component_id = self.get_raw_material_based_on_tooling_board_thickness(self.mrp_bom_line_id.component_thickness)
                    product_tmpl_id = self.env['product.template'].search([('material_prefix','=',current_product_id.material_prefix),('thickness','=',self.mrp_bom_line_id.component_thickness),('length','=',copy_line_id.bom_length),('width','=',copy_line_id.bom_width),('product_description','=',current_product_id.product_description)],limit=1)    
                if product_tmpl_id:
                    product_id = self.env['product.product'].search([('product_tmpl_id','=',product_tmpl_id.id)],limit=1) 
                if not product_id:
                    product_tmpl_id = copy_line_id.product_id.copy()
                    product_tmpl_id.length = copy_line_id.bom_length 
                    product_tmpl_id.width = copy_line_id.bom_width 
                    if copy_line_id.product_id.product_tmpl_id.material_prefix == 'PROLAB 65':
                        product_tmpl_id.thickness = self.mrp_bom_line_id.component_thickness
                    product_tmpl_id._onchange_names() 
                    copy_line_id.product_id = product_tmpl_id 
                else:
                    copy_line_id.product_id = product_id  
            self.env['mrp.bom.line'].create({
                'bom_id': self.parent_bom_id.id,
                'product_qty': copy_line_id.product_qty,
                'product_id': copy_line_id.product_id.id,
                'product_uom_id': copy_line_id.product_uom_id.id,
                'material_type': copy_line_id.material_type,
                'detail_no': copy_line_id.detail_no,
                'from_component_id': from_component_id,
                'unit_quantity': copy_line_id.unit_quantity if copy_line_id.unit_quantity else '',
                'stock_length': copy_line_id.stock_length if copy_line_id.from_component_id else '',
                'stock_width': copy_line_id.stock_width if copy_line_id.from_component_id else '',
                'stock_length_mm': copy_line_id.stock_length_mm if copy_line_id.from_component_id else '',
                'stock_width_mm': copy_line_id.stock_width_mm if copy_line_id.from_component_id else '',
                'bom_length': copy_line_id.bom_length,
                'bom_length_mm': copy_line_id.bom_length_mm,
                'bom_width': copy_line_id.bom_width,
                'bom_width_mm': copy_line_id.bom_width_mm,
                'component_thickness': current_product_id.thickness if 'F100 BLUE PART A & B' in copy_line_id.detail_no else 0,
                'from_qty': copy_line_id.from_qty if copy_line_id.from_component_id else '',
                'prep_operations': '',
                'bom_prep_operation_line_ids': prep_operation_line_ids,
                'lead_time': copy_line_id.lead_time,
                'material_weight': copy_line_id.material_weight,
                'material_notes': copy_line_id.material_notes,
                'formula_type_id': copy_line_id.formula_type_id.id,
                'liquid_selection':copy_line_id.liquid_selection,
                'partner_id': copy_line_id.partner_id.id,
                'currency_id': copy_line_id.currency_id.id,
                'date_of_price': copy_line_id.date_of_price,
                'exchange_buy_rate': copy_line_id.exchange_buy_rate,
                'price': copy_line_id.price,
                'hedge': copy_line_id.hedge,
                'freight_rate': copy_line_id.freight_rate,
                'no_truck_loads': copy_line_id.no_truck_loads,
                'component_image': copy_line_id.component_image,
            })

class BomPrepOperationLine(models.Model):
    _inherit = 'bom.prep.operation.line'
    copy_exiting_id_mold = fields.Many2one('import.mold.details.line.wizard')

class CopyExistingComponentsLine(models.Model):
    _name = 'import.mold.details.line.wizard'
    _description = "import.mold.details.line.wizard"

    product = fields.Char(string='Product')
    copy_exiting_id = fields.Many2one('import.mold.details.wizard', 'Copy Existing')
    product_id = fields.Many2one('product.product', 'Product')
    product_qty = fields.Float('Quantity')
    product_uom_id = fields.Many2one('uom.uom', 'Product Unit Of Measure')
    select_components = fields.Boolean('Select',related='copy_exiting_id.select_all',readonly=False)
    detail_no = fields.Char('Detail No')
    from_component_id = fields.Many2one('product.product', 'From Component')
    bom_length = fields.Float('BOM Length')
    bom_width = fields.Float('BOM Width')
    bom_length_mm = fields.Float('BOM Length (MM)')
    bom_width_mm = fields.Float('BOM Width (MM)')
    stock_length = fields.Float('Stock Length')
    stock_width = fields.Float('Stock Width')
    stock_length_mm = fields.Float('Stock Length (MM)')
    stock_width_mm = fields.Float('Stock Width (MM)')
    unit_quantity = fields.Float('Unit Quantity')
    material_type = fields.Selection([('raw_material', 'Raw Material'), ('prep_material', 'Prep Material')],
                                     string='Material Type')
    from_qty = fields.Float('Quantity')
    bom_prep_operation_line_ids = fields.One2many('bom.prep.operation.line', 'copy_exiting_id_mold', 'Prep Operation')
    lead_time = fields.Float('Lead Time')
    formula_type_id = fields.Many2one('formula.type', 'Formula Type')
    liquid_selection = fields.Selection([
        ('URETHANE', 'Polyurethane'),
        ('ELASTOMER','Elastomer'),
        ('MOLD','Mold Cast'),
        ('POLYSPRAY','Poly Spray')
    ], string='Liquid Selection')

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
