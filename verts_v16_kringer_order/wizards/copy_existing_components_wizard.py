# -*- coding: utf-8 -*-

from odoo import models, fields, api, _

class CopyExistingComponents(models.Model):
    _name = 'copy.existing.components.wizard'
    _description = 'Copy Existing Component Wizard'

    product_tmpl_id = fields.Many2one('product.template', "Product")
    bom_id = fields.Many2one('mrp.bom', 'Bill Of Material')
    parent_bom_id = fields.Many2one('mrp.bom', 'Bill Of Material ')
    mrp_bom_line_id = fields.Many2one('mrp.bom.line', 'Mrp Bom Line')
    copy_line_ids = fields.One2many('copy.existing.components.line.wizard', 'copy_exiting_id', 'Lines')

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


    @api.onchange('product_tmpl_id')
    def onchange_product_tmpl_id(self):
        if self.product_tmpl_id:
            return {'domain': {'bom_id': [('product_tmpl_id', '=', self.product_tmpl_id.id)]}}

    @api.onchange('bom_id')
    def onchange_bom_id(self):
        self.copy_line_ids = [(5, 0, 0)]
        if self.bom_id:
            copy_line_ids = []
            for bom_line_id in self.bom_id.bom_line_ids:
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
                vals = {
                    'product_id': bom_line_id.product_id.id,
                    'product_qty': bom_line_id.product_qty,
                    'product_uom_id': bom_line_id.product_uom_id.id,
                    'material_type': bom_line_id.material_type,
                    'detail_no': bom_line_id.detail_no,
                    'from_component_id': bom_line_id.from_component_id.id if bom_line_id.from_component_id else '',
                    'unit_quantity': bom_line_id.unit_quantity,
                    'stock_length': bom_line_id.stock_length if bom_line_id.from_component_id else '',
                    'stock_width': bom_line_id.stock_width if bom_line_id.from_component_id else '',
                    'stock_length_mm': bom_line_id.stock_length_mm if bom_line_id.from_component_id else '',
                    'stock_width_mm': bom_line_id.stock_width_mm if bom_line_id.from_component_id else '',
                    'bom_length': bom_line_id.bom_length,
                    'bom_length_mm': bom_line_id.bom_length_mm,
                    'bom_width': bom_line_id.bom_width,
                    'bom_width_mm': bom_line_id.bom_width_mm,
                    'component_thickness':bom_line_id.component_thickness,
                    'from_qty': bom_line_id.from_qty if bom_line_id.from_component_id else '',
                    'bom_prep_operation_line_ids': prep_operation_line_ids,
                    'lead_time': bom_line_id.lead_time,
                    'material_weight': bom_line_id.material_weight,
                    'material_notes': bom_line_id.material_notes,
                    'formula_type_id': bom_line_id.formula_type_id.id,
                    'partner_id': bom_line_id.partner_id.id,
                    'currency_id': bom_line_id.currency_id.id,
                    'date_of_price': bom_line_id.date_of_price,
                    'exchange_buy_rate': bom_line_id.exchange_buy_rate,
                    'price': bom_line_id.price,
                    'hedge': bom_line_id.hedge,
                    'freight_rate': bom_line_id.freight_rate,
                    'no_truck_loads': bom_line_id.no_truck_loads,
                    'component_image': bom_line_id.component_image,
                    'liquid_selection': bom_line_id.liquid_selection,
                }
                copy_line_ids.append([0, 0,vals])
            self.copy_line_ids = copy_line_ids
    def action_add_exiting_components(self):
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
                    # 'liquid_selection': copy_line_id.liquid_selection,
                })
        self.parent_bom_id.update({'product_qty':self.parent_bom_id.product_qty})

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
