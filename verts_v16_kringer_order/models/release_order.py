# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ReleaseOrder(models.Model):
    _name = 'release.order'
    _description = 'Release Order'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'description'

    @api.onchange('job_order_id')
    def onchange_job_order_id_id(self):
        if self.job_order_id:
            if self.job_order_id.sale_order_id:
                self.sale_order_id = self.job_order_id.sale_order_id.id
            if self.job_order_id.order_line:
                product_ids = self.job_order_id.order_line.mapped('product_id')
                for product in product_ids:
                    self.product_domain = [(4, product.id)]
    
    @api.onchange('description', 'product_id')
    def onchange_des_product_id(self):
        self.release_no = 1
        if self.description and self.product_id:
            release_order_ids = self.env['release.order'].search(
                [('description', '=', self.description), ('product_id', '=', self.product_id.id)])
            if release_order_ids:
                self.release_no = len(release_order_ids.ids) + 1
            else:
                self.release_no = 1

    @api.depends('mrp_production_ids')
    def _compute_mrp_production_count(self):
        for rec in self:
            mrp_order_ids = self.env['mrp.production'].search([('release_order_id', '=', rec.id)]).ids
            if mrp_order_ids:
                rec.mrp_production_count = len(mrp_order_ids)
            else:
                rec.mrp_production_count = 0

    job_order_id = fields.Many2one('job.order', 'Job Order', tracking=True)
    sale_order_id = fields.Many2one('sale.order', 'Sale Order', domain="[('job_order_id', '=', job_order_id)]", tracking=True)
    product_domain = fields.Many2many('product.product', relation='product_release_order', string="Domain")
    product_id = fields.Many2one('product.product', 'Product', tracking=True, domain="[('id', 'in', product_domain)]")
    po_qty = fields.Integer('PO Qty', tracking=True)
    release_no = fields.Integer('Release No', tracking=True)
    cu_release_date = fields.Date('Customer Release Date', tracking=True)
    cu_release_qty = fields.Integer('Customer Release Qty', tracking=True)
    cu_purchase_qty = fields.Integer('Customer Purchase Qty', tracking=True)
    engi_release_date = fields.Date('Engineer Release Date', tracking=True)
    engi_release_qty = fields.Integer('Engineer Release Qty', tracking=True)
    engi_purchase_qty = fields.Integer('Engineer Purchase Qty', tracking=True)
    purchase_release_date = fields.Date('Purchase Release Date', tracking=True)
    unit_cost = fields.Float('Unit Cost')
    unit_cost_currency = fields.Many2one('res.currency', default=2)
    total_cost = fields.Float('Total Cost', compute='_get_total_cost')
    total_cost_currency = fields.Many2one('res.currency', default=2)
    po_id = fields.Many2one('purchase.order', 'PO No', tracking=True)
    po_customer_id = fields.Many2one('po.customer.order', domain="[('job_order_id', '=', job_order_id)]")
    buyers_no = fields.Text('Buyers Number', tracking=True)
    notes = fields.Text('Notes', tracking=True)
    start_seq_no = fields.Integer('Start Seq No')
    end_seq_no = fields.Integer('End Seq No', compute='_get_end_seq')
    po_approved = fields.Boolean('Po Approved')
    state = fields.Selection(
        selection=[
            ('draft', "Draft"),
            ('engineering', 'Engineering'),
            ('purchasing', 'Purchasing'),
            ('manufacturing', 'Manufacturing'),
            ('done', "Done"),
            ('cancel', "Cancelled")
        ],
        string="Status",
        copy=False,
        index=True,
        tracking=True,
        default='draft')
    description = fields.Char(required=True)
    mrp_production_count = fields.Integer('Mrp Count', compute='_compute_mrp_production_count')
    mrp_production_ids = fields.One2many('mrp.production', 'release_order_id', 'Manufacturing Orders')

    _sql_constraints = [
        ('uniq_name', 'unique(description, release_no)', 'A Description and Release No must be unique....!'),
    ]

    def manufacturing_order_view(self):
        for rec in self:
            mrp_order_ids = self.env['mrp.production'].search([('release_order_id', '=', rec.id)]).ids
            return {
                'name': 'Manufacturing Orders',
                'view_mode': 'list,form',
                'res_model': 'mrp.production',
                'type': 'ir.actions.act_window',
                'views': [(False, 'list'), (False, 'form')],
                "domain": [('id', 'in', mrp_order_ids)]
            }
    
    @api.depends('description', 'release_no', 'engi_release_qty')
    def _compute_display_name(self):
        for rec in self:
            name = "%s - %s" % (rec.description, rec.release_no)
            if rec.engi_release_qty:
                name = "%s - %s - %s" % (rec.description, rec.release_no, rec.engi_release_qty)
            rec.display_name = name

    # def create_mo_button(self):
    #     mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_id.product_tmpl_id.id),
    #                                           ('sale_order_id', '=', self.sale_order_id.id),
    #                                           ('bom_details', '=', 'engineering')], limit=1, order='kringer_version DESC')
    #     return {
    #         'name': 'Manufacturing Order',
    #         'view_mode': 'form',
    #         'res_model': 'mrp.production',
    #         'type': 'ir.actions.act_window',
    #         'target': 'current',
    #         'context': {
    #             'default_release_order_id': self.id,
    #             'default_job_order_id': self.job_order_id.id,
    #             'default_product_qty': self.engi_release_qty,
    #             'default_product_id': self.product_id.id,
    #             'default_is_auto_reload': True,
    #             'default_bom_id': mrp_bom.id if mrp_bom else None
    #         }
    #     }
    
    def create_mo_button(self):
        self.ensure_one()
        MrpProduction = self.env['mrp.production']

        # Get the BOM
        mrp_bom = self.env['mrp.bom'].search([
            ('product_tmpl_id', '=', self.product_id.product_tmpl_id.id),
            ('sale_order_id', '=', self.sale_order_id.id),
            ('bom_details', '=', 'engineering')
        ], limit=1, order='kringer_version DESC')

        # Prepare values
        vals = {
            'release_order_id': self.id,
            'job_order_id': self.job_order_id.id,
            'product_id': self.product_id.id,
            'product_qty': self.engi_release_qty,
            'bom_id': mrp_bom.id if mrp_bom else None,
            'is_auto_reload': True,
        }

        mo = MrpProduction.new(vals)
        mo = MrpProduction.create(mo._convert_to_write(mo._cache))

        # Open the newly created MO
        return {
            'name': 'Manufacturing Order',
            'view_mode': 'form',
            'res_model': 'mrp.production',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': mo.id,
        }

    @api.depends('start_seq_no', 'engi_release_qty')
    def _get_end_seq(self):
        for rec in self:
            if rec.start_seq_no and rec.engi_release_qty:
                rec.end_seq_no = rec.start_seq_no + rec.engi_release_qty
            else:
                rec.end_seq_no = 0
        return

    @api.depends('unit_cost', 'engi_release_qty')
    def _get_total_cost(self):
        for rec in self:
            if rec.unit_cost and rec.engi_release_qty:
                rec.total_cost = rec.unit_cost * rec.engi_release_qty
            else:
                rec.total_cost = 0
        return

    def engineering_release_order(self):
        self.write({'state': 'engineering'})
        return {
        'type': 'ir.actions.client',
        'tag': 'reload',
    }

    def purchasing_release_order(self):
        self.write({'state': 'purchasing'})
        return

    def manufacturing_release_order(self):
        self.write({'state': 'manufacturing'})
        return

    def done_release_order(self):
        self.write({'state': 'done'})
        return

    def cancel_release_order(self):
        self.write({'state': 'cancel'})
        return

    def back_to_draft(self):
        self.write({'state': 'draft'})
        return

    def back_to_engineering(self):
        self.write({'state': 'engineering'})
        return

    def back_to_purchasing(self):
        self.write({'state': 'purchasing'})
        return
