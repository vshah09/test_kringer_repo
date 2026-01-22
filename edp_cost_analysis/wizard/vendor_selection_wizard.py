
# -*- coding: utf-8 -*-

from odoo import models, fields ,api
from odoo.tools import groupby


class VendorSelectionWizard(models.TransientModel):
    _name = 'vendor.selection.wizard'
    _description = 'Vendor Selection Wizard'

    material_line_id = fields.Many2one('work.order.report', string="Material Line")
    purchase_component_id = fields.Many2one(related='material_line_id.purchase_component_id')
    po_qty = fields.Float(related='material_line_id.po_qty')
    vendor_selection_line_wizard_ids = fields.One2many('vendor.selection.line.wizard', 'vendor_selection_wizard_id', string='Lines')

    @api.model_create_multi
    def create(self, vals_list):
        # Create the wizard record
        wizards = super().create(vals_list)
        for wizard in wizards:
            wizard._load_vendor_lines()  # Load the lines after creation
        return wizards

    def _load_vendor_lines(self):
        # Function to load vendor lines
        for rec in self:
            vendor_selection_line_wizard_lines = []
            vendor_list = []

            if rec.material_line_id.partner_id:
                vendor_selection_line_wizard_lines.append((0, 0, {
                    'Vendor': rec.material_line_id.partner_id.id,
                    'vendor_selection': 'current',
                    'vendor_selection_wizard_id': self.id,
                    'material_line_id': rec.material_line_id.id
                }))
                vendor_list.append(rec.material_line_id.partner_id.id)

                if rec.material_line_id.partner_id != rec.material_line_id.mrp_bom_line_id.partner_id:
                    vendor_selection_line_wizard_lines.append((0, 0, {
                        'Vendor': rec.material_line_id.mrp_bom_line_id.partner_id.id,
                        'vendor_selection': 'quoted',
                        'vendor_selection_wizard_id': self.id,
                        'material_line_id': rec.material_line_id.id
                    }))
                    vendor_list.append(rec.material_line_id.mrp_bom_line_id.partner_id.id)

            bom_line_id = rec.material_line_id.mrp_bom_line_id
            product_id = bom_line_id.product_id if bom_line_id.material_type == 'raw_material' else bom_line_id.from_component_id

            for vendor in product_id.seller_ids:
                if vendor.partner_id.id not in vendor_list:
                    vendor_selection_line_wizard_lines.append((0, 0, {
                        'Vendor': vendor.partner_id.id,
                        'vendor_selection': 'external',
                        'vendor_selection_wizard_id': self.id,
                        'material_line_id': rec.material_line_id.id
                    }))
                    vendor_list.append(vendor.partner_id.id)

            stock = self.env['res.partner'].search([('name', '=', 'STOCK')], limit=1)
            if stock and stock.id not in vendor_list:
                vendor_selection_line_wizard_lines.append((0, 0, {
                    'Vendor': stock.id,
                    'vendor_selection': 'external',
                    'vendor_selection_wizard_id': self.id,
                    'material_line_id': rec.material_line_id.id
                }))

            rec.vendor_selection_line_wizard_ids = vendor_selection_line_wizard_lines

# class VendorSelectionWizard(models.TransientModel):
#     _name = 'vendor.selection.wizard'
#     _description = 'Vendor Selection Wizard'

#     material_line_id = fields.Many2one('work.order.report',string="Material Line")
#     purchase_component_id = fields.Many2one(related='material_line_id.purchase_component_id')
#     po_qty = fields.Float(related='material_line_id.po_qty')
#     vendor_selection_line_wizard_ids = fields.One2many('vendor.selection.line.wizard', 'vendor_selection_wizard_id', string='Lines')
    
    
#     @api.onchange('material_line_id')
#     def _onchange_material_line_id(self):
#         for rec in self:
#             vendor_selection_line_wizard_lines = [(5, 0, 0)]  # Clear existing lines
#             vendor_list = []

#             if rec.material_line_id.partner_id:
#                 vendor_selection_line_wizard_lines.append((0, 0, {
#                     'Vendor': rec.material_line_id.partner_id.id,
#                     'vendor_selection': 'current',
#                     'vendor_selection_wizard_id': self._origin.id,
#                     'material_line_id':rec.material_line_id.id
#                 }))
#                 vendor_list.append(rec.material_line_id.partner_id.id)

#                 if rec.material_line_id.partner_id != rec.material_line_id.mrp_bom_line_id.partner_id:
#                     vendor_selection_line_wizard_lines.append((0, 0, {
#                         'Vendor': rec.material_line_id.mrp_bom_line_id.partner_id.id,
#                         'vendor_selection': 'quoted',
#                         'vendor_selection_wizard_id': self._origin.id,
#                         'material_line_id':rec.material_line_id.id
#                     }))
#                     vendor_list.append(rec.material_line_id.mrp_bom_line_id.partner_id.id)

#             bom_line_id = rec.material_line_id.mrp_bom_line_id
#             product_id = bom_line_id.product_id if bom_line_id.material_type == 'raw_material' else bom_line_id.from_component_id

#             for vendor in product_id.seller_ids:
#                 if vendor.partner_id.id not in vendor_list:
#                     vendor_selection_line_wizard_lines.append((0, 0, {
#                         'Vendor': vendor.partner_id.id,
#                         'vendor_selection': 'external',
#                         'vendor_selection_wizard_id': self._origin.id,
#                         'material_line_id':rec.material_line_id.id
#                     }))
#                     vendor_list.append(vendor.partner_id.id)

#             stock = self.env['res.partner'].search([('name', '=', 'STOCK')], limit=1)
#             if stock and stock.id not in vendor_list:
#                 vendor_selection_line_wizard_lines.append((0, 0, {
#                     'Vendor': stock.id,
#                     'vendor_selection': 'external',
#                     'vendor_selection_wizard_id': self._origin.id,
#                     'material_line_id':rec.material_line_id.id
#                 }))

#             rec.vendor_selection_line_wizard_ids = vendor_selection_line_wizard_lines

    # @api.onchange('material_line_id')
    # def _onchange_material_line_id(self):
    #     for rec in self:
    #         vendor_selection_line_wizard_dict = {}
    #         vendor_selection_line_wizard_lines = [(5,0,0)]
    #         vals_list = []
    #         vendor_list = []
    #         if rec.material_line_id.partner_id:
    #             # vendor_selection_line_wizard_lines.append((0, 0, {'Vendor': rec.material_line_id.partner_id.id, 'vendor_selection': 'current'}))
    #             vals = {
    #                 'Vendor': rec.material_line_id.partner_id.id,
    #                 'vendor_selection': 'current',
    #                 'vendor_selection_wizard_id': self._origin.id
    #             }
    #             vendor_list.append(rec.material_line_id.partner_id.id)
    #             vals_list.append(vals)
    #             if rec.material_line_id.partner_id != rec.material_line_id.mrp_bom_line_id.partner_id:
    #                 # vendor_selection_line_wizard_lines.append((0, 0, {'Vendor': rec.material_line_id.mrp_bom_line_id.partner_id.id, 'vendor_selection': 'quoted'}))
    #                 vals = {
    #                     'Vendor': rec.material_line_id.mrp_bom_line_id.partner_id.id,
    #                     'vendor_selection': 'quoted',
    #                     'vendor_selection_wizard_id': self._origin.id
    #                 }
    #                 vals_list.append(vals)
    #                 vendor_list.append(rec.material_line_id.mrp_bom_line_id.partner_id.id)
    #         bom_line_id = rec.material_line_id.mrp_bom_line_id
    #         if bom_line_id.material_type == 'raw_material':
    #             product_id = bom_line_id.product_id
    #         else:
    #             product_id = bom_line_id.from_component_id

    #         for vendor in product_id.seller_ids:
    #             # vendor_selection_line_wizard_lines.append((0, 0, {'Vendor': vendor.partner_id.id, 'vendor_selection': 'external'}))
    #             if vendor.partner_id.id not in vendor_list:
    #                 vals = {
    #                         'Vendor': vendor.partner_id.id,
    #                         'vendor_selection': 'external',
    #                         'vendor_selection_wizard_id': self._origin.id
    #                     }
    #                 vals_list.append(vals)
    #                 vendor_list.append(vendor.partner_id.id)

    #         stock = self.env['res.partner'].search([('name','=','STOCK')],limit=1)

    #         if stock:
    #             vals = {
    #                     'Vendor': stock.id,
    #                     'vendor_selection': 'external',
    #                     'vendor_selection_wizard_id': self._origin.id
    #                 }
    #             if stock.id not in vendor_list:
    #                 vals_list.append(vals)

    #         for vals in vals_list:
    #             _ = self.env['vendor.selection.line.wizard'].create(vals)

    #         # rec.vendor_selection_line_wizard_ids = vendor_selection_line_wizard_lines


class InboundFreightLineWizard(models.TransientModel):
    _name = 'vendor.selection.line.wizard'
    _description = 'Vendor Selection Line Wizard'

    vendor_selection_wizard_id = fields.Many2one('vendor.selection.wizard',store=True)

    Vendor = fields.Many2one('res.partner', string='Vendor',store=True)
    
    vendor_selection = fields.Selection([
        ('current', 'Current'),
        ('quoted', 'Quoted'),
        ('external', 'External')],
        string='Vendor Selection',
        default='current',
        store=True
    )
    material_line_id = fields.Many2one('work.order.report',string="Material Line",store=True)

    def create_purchase_order(self):
        for rec in self:

            return rec.material_line_id.create_purchase_order(rec.Vendor.id)