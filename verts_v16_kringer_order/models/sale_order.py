# -*- coding: utf-8 -*-

import re

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.exceptions import AccessError



class SaleOrder(models.Model):
    _inherit = 'sale.order'

    job_order_id = fields.Many2one('job.order', 'Job Order', copy=False)
    kringer_project_id = fields.Many2one('project.project', 'Project ', copy=False)
    engineer_id = fields.Many2one('res.partner', 'Engineer')
    rack_code = fields.Char('Rack Code')
    rack_description = fields.Char('Rack Description')
    quotation_number = fields.Char('Quotation Number', copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        created_records = super(SaleOrder, self).create(vals_list)
        for res in created_records:
            if res.state == 'draft':
                res.name = self.env['ir.sequence'].next_by_code('sale.quotation') or _('New')
            else:
                res.name = self.env['ir.sequence'].next_by_code('sale.order') or _('New')
        return created_records

    def action_update_job_order(self):
        for line in self.order_line:
            if not line.job_order_id and line.order_id.job_order_id:
                mrp_bom = self.env['mrp.bom'].search([
                        ('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                        ('sale_order_id', '=', line.order_id.id)
                    ],limit=1)
                if not mrp_bom:
                    raise ValidationError(_('You Have To Create Bom For All Products....!'))
                if mrp_bom:
                    line.job_order_id = line.order_id.job_order_id.id
                    for rec in mrp_bom:
                        copy_mrp_bom = rec.copy()
                        copy_mrp_bom.write({
                            'bom_details': 'engineering',
                            'kringer_version': 2,
                            'code': copy_mrp_bom.code + "-2",
                            'is_start_revision_btn': True,
                        })
                        copy_mrp_bom_child_records = self.env['mrp.bom'].search(
                            [('parent_bom_id', '=', copy_mrp_bom.id)])
                        for copy_mrp_bom_child_record in copy_mrp_bom_child_records:
                            copy_mrp_bom_child_record.write({
                                'bom_details': 'engineering',
                                'is_start_revision_btn': True,
                            })
                        mrp_bom.write({
                            'is_bom_locked': True,
                            'kringer_version': 1,
                            'code': mrp_bom.code + "-1"
                        })
                        mrp_bom_child_records = self.env['mrp.bom'].search([('parent_bom_id', '=', mrp_bom.id)])
                        for mrp_bom_child in mrp_bom_child_records:
                            mrp_bom_child.write({
                                'is_bom_locked': True,
                                'bom_details': 'estimated'
                            })

    @api.onchange('partner_id')
    def onchange_partner_id_domain(self):
        if self.partner_id:
            self.engineer_id = False
            if self.partner_id.property_purchase_currency_id:
                self.currency_id = self.partner_id.property_purchase_currency_id.id
            if self.partner_id.property_payment_term_id:
                self.payment_term_id = self.partner_id.property_payment_term_id.id
            else:
                account_payment_term_30days = self.env.ref('account.account_payment_term_30days')
                self.payment_term_id = account_payment_term_30days.id if account_payment_term_30days else False

    def action_confirm(self):
        for rec in self:
            for line in rec.order_line:
                mrp_bom = self.env['mrp.bom'].search([
                    ('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                    ('sale_order_id', '=', line.order_id.id)
                ])
                if not mrp_bom:
                    raise ValidationError(_('You Have To Create Bom For All Products....!'))
                if mrp_bom:
                    for record in mrp_bom:
                        copy_mrp_bom = record.copy()
                        copy_mrp_bom.write({
                            'bom_details': 'engineering',
                            'kringer_version': 2,
                            'code': copy_mrp_bom.code + "-2",
                            'is_start_revision_btn': True,
                        })
                        mrp_bom_child_records = self.env['mrp.bom'].search([('parent_bom_id', '=', record.id)])
                        copy_mrp_bom_child_records = self.env['mrp.bom'].search([('parent_bom_id', '=', copy_mrp_bom.id)])
                        for copy_mrp_bom_child_record in copy_mrp_bom_child_records:
                            child_mrp_original = self.env['mrp.bom'].search([('id', 'in', mrp_bom_child_records.ids), (
                                'product_tmpl_id', '=', copy_mrp_bom_child_record.product_tmpl_id.id)], limit=1)
                            if len(copy_mrp_bom_child_record.bom_line_ids) != len(child_mrp_original.bom_line_ids):
                                for child_mrp_original_line in child_mrp_original.bom_line_ids:
                                    is_created = False
                                    for copy_mrp_bom_child_record_line in copy_mrp_bom_child_record.bom_line_ids:
                                        if copy_mrp_bom_child_record_line.detail_no == child_mrp_original_line.detail_no:
                                            is_created = True
                                        if is_created:
                                            continue
                                        else:
                                            new_copy_mrp_bom_child_record_line = child_mrp_original_line.copy()
                                            new_copy_mrp_bom_child_record_line.bom_id = copy_mrp_bom_child_record.id
                            copy_mrp_bom_child_record.write({
                                'bom_details': 'engineering',
                                'is_start_revision_btn': True,
                            })
                        mrp_bom.write({
                            'is_bom_locked': True,
                            'kringer_version': 1,
                            'code': mrp_bom.code + "-1"
                        })
                        for mrp_bom_child in mrp_bom_child_records:
                            mrp_bom_child.write({
                                'is_bom_locked': True,
                                'bom_details': 'estimated'
                            })
        res = super().action_confirm()
        for rec1 in self:
            job_order = self.env['job.order'].create({
                'pricelist_id': rec1.pricelist_id.id if rec1.pricelist_id else False,
                'partner_id': rec1.partner_id.id if rec1.partner_id else False,
                'sale_order_id': rec1.id,
                'quotation_number': rec1.name

            })
            for line in rec1.order_line:
                mrp_bom = self.env['mrp.bom'].search([
                    ('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                    ('sale_order_id', '=', line.order_id.id)
                ])
                if mrp_bom:
                    if mrp_bom.bom_line_ids:
                        for line in mrp_bom.bom_line_ids:
                            if line.material_type == 'prep_material':
                                if not line.product_id.default_code:
                                    line.product_id.product_tmpl_id.default_code = job_order.name
                                    line.product_id.default_code = job_order.name
            project = self.env['project.project'].create({
                'partner_id': rec1.partner_id.id if rec1.partner_id else False,
                'name': job_order.name,
                'is_kringer_project': True
            })
            rec1.job_order_id = job_order.id
            rec1.kringer_project_id = project.id
            job_order.project_id = project.id
            if rec1.state != 'draft':
                rec1.quotation_number = rec1.name
                rec1.name = self.env['ir.sequence'].next_by_code('sale.order') or _('New')
            for line in rec1.order_line:
                line.job_order_id = job_order.id
            mfg_orders_without_job = self.env['mrp.production'].search([('job_order_id', '=', False),('state', 'not in', ['cancel', 'done'])])
            for mrp in mfg_orders_without_job:
                 mrp.action_cancel()
        return res
    
    

    def action_view_project(self):
        action = {
            'name': 'Project',
            'res_id': self.kringer_project_id.id,
            'view_mode': 'form',
            'res_model': 'project.project',
            'type': 'ir.actions.act_window',
        }
        return action

    def copy(self, default=None):
        order = super(SaleOrder, self).copy(default)
        for line in self.order_line:
            if self.state == 'draft' or self.state == 'sent':
                mrp_bom = self.env['mrp.bom'].search([
                    ('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                    ('sale_order_id', '=', self.id)], limit=1)
            else:
                mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                                                    ('sale_order_id', '=', self.id),
                                                    ('is_bom_locked', '=', True)], limit=1)
            new_mrp_bom = mrp_bom.copy()
            new_mrp_bom.is_bom_locked = False
            new_mrp_bom.sale_order_id = order.id
        return order
    
    @api.onchange('fiscal_position_id')
    def onchange_fiscal_position_id(self):
        if self.order_line:
            for line in self.order_line:
                line._compute_tax_id()


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    job_order_id = fields.Many2one('job.order', 'Job Order', copy=False)
    mrp_bom_count = fields.Integer('Bom Count', compute='_mrp_bom_count')
    
    def compute_tax_id(self):
        self._compute_tax_id()

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        category = self.env['product.category'].search([('type', '=', 'fg'), ('is_default', '=', True)])
        mto = self.env['stock.route'].search([('name', '=', 'Replenish on Order (MTO)')]).id
        manufacture = self.env['stock.route'].search([('name', '=', 'Manufacture')]).id
        for line in lines:
            if line.product_id and category:
                line.product_id.update({'categ_id': category.id})
                line.product_id.product_tmpl_id.update({'categ_id': category.id})
                if  not line.product_id.product_sequence :
                    product_sequence = self.env['ir.sequence'].next_by_code('product.template')
                    if product_sequence:
                        name = line.product_id.name
                        pattern = r'-S0-(\d{4})'
                        match = re.search(pattern, line.name)
                        if match:
                            name = re.sub(pattern, '', name)
                        line.name = name
                        name  = name + "-" + product_sequence if product_sequence else ''                              
                        line.product_id.update({
                            'product_sequence': product_sequence,
                            'name':name              
                        })
                        line.product_id.product_tmpl_id.update({
                            'product_sequence': product_sequence,  
                            'name':name              
                        })
                        line.product_id.update({'is_storable':True})
                        line.product_id.product_tmpl_id.update({
                            'is_storable':True             
                        })
            if line.product_id and mto and manufacture:
                line.product_id.update({
                    'route_ids': [mto, manufacture]
                })
        return lines

    @api.model
    def write(self, vals):
        res = super(SaleOrderLine, self).write(vals)
        category = self.env['product.category'].search([('type', '=', 'fg'), ('is_default', '=', True)])
        mto = self.env['stock.route'].search([('name', '=', 'Replenish on Order (MTO)')]).id
        manufacture = self.env['stock.route'].search([('name', '=', 'Manufacture')]).id
        if self.product_id and category:
            self.product_id.update({'categ_id': category.id})
        if self.product_id and mto and manufacture:
            self.product_id.update({'route_ids': [mto, manufacture]})
        return res

    @api.depends('product_id')
    def _mrp_bom_count(self):
        for rec in self:
            if rec.product_id:
                mrp_bom = self.env['mrp.bom'].search([('sale_order_id', '=', rec.order_id.id),
                                                ('product_tmpl_id', '=', rec.product_id.product_tmpl_id.id)],limit=1)
                rec.mrp_bom_count = 1 if mrp_bom else 0
            else:
                rec.mrp_bom_count = 0
        return

    def action_view_bom(self):
        if self.env.user.has_group('verts_v16_kringer_order.sale_view_access'):
            raise AccessError(_("You are not allowed to perform this action."))
        if self.order_id.state == 'draft' or self.order_id.state == 'sent':
            mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_id.product_tmpl_id.id),
                                            ('sale_order_id', '=', self.order_id.id)], limit=1)
        else:
            mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_id.product_tmpl_id.id),
                                            ('sale_order_id', '=', self.order_id.id),
                                            ('is_bom_locked', '=', True),('bom_details','=','estimated')], limit=1)
        return {
            'name': 'Bill of Materials',
            'view_mode': 'form',
            'res_model': 'mrp.bom',
            'type': 'ir.actions.act_window',
            'res_id': mrp_bom.id if mrp_bom else False,
            'context': {
                'default_product_tmpl_id': self.product_id.product_tmpl_id.id,
                'default_sale_order_id': self.order_id.id,
                'default_product_qty': self.product_uom_qty,
                'default_bom_details': 'estimated'
            },
        }

    def action_view_both_bom(self):
        if self.env.user.has_group('verts_v16_kringer_order.sale_view_access'):
            raise AccessError(_("You are not allowed to perform this action."))
        mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_id.product_tmpl_id.id),
                                        ('sale_order_id', '=', self.order_id.id)])
        action = {
            'name': 'Bill of Materials',
            'view_mode': 'list,form',
            'res_model': 'mrp.bom',
            'type': 'ir.actions.act_window',
            'views': [(False, 'list'), (False, 'form')],
            "domain": [('id', 'in', mrp_bom.ids)]
        }
        return action

    def copy(self, default=None):
        if not default:
            default = {}
        return super(SaleOrderLine, self).copy(default)
