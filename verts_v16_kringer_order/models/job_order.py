# -*- coding: utf-8 -*-

from datetime import datetime

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class JobOrder(models.Model):
    _name = 'job.order'
    _description="Job Order"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Name')
    partner_id = fields.Many2one('res.partner', 'Customer')
    order_line = fields.One2many('sale.order.line', 'job_order_id', 'Order Lines', copy=False)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company.id)
    pricelist_id = fields.Many2one(comodel_name='product.pricelist', string="Pricelist", help="Product Price is set in selected Pricelist if Catalog Price Scope is Website")
    mrp_production_ids = fields.One2many('mrp.production', 'job_order_id', 'Manufacturing Orders')
    purchase_order_ids = fields.One2many('purchase.order', 'job_order_id', 'Purchase Order')
    priority = fields.Selection([('0', 'Very Low'), ('1', 'Low'), ('2', 'Normal'), ('3', 'High')], string='Priority')
    kringer_priority = fields.Integer(string='Priority ')
    order_quantity = fields.Integer('Order Quantity', compute='_compute_order_quantity')
    delivered_quantity = fields.Integer('Delivered Quantity', compute='_compute_order_quantity')
    state = fields.Selection(
        selection=[
            ('draft', "Draft"),
            ('confirmed', 'Confirmed'),
            ('in_progress', 'In Progress'),
            ('invoice', 'Invoice'),
            ('done', "Done"),
            ('cancel', "Cancelled"),
        ],
        string="Status",
        readonly=True, copy=False, index=True,
        tracking=3,
        default='draft')
    sale_order_id = fields.Many2one('sale.order', 'Sale Order')
    mrp_production_count = fields.Integer('Mrp Count', compute='_compute_mrp_production_count')
    delivery_count = fields.Integer('Delivery Count', compute='_compute_delivery_count')
    purchase_order_count = fields.Integer('Purchase Count', compute='_compute_purchase_order_count')
    work_order_count = fields.Integer('Work Count', compute='_compute_work_order_count')
    po_customer_count = fields.Integer('Work Count ', compute='_compute_po_customer_count')
    time_ids_count = fields.Integer('Time Tracking', compute='_compute_work_order_count')
    project_id = fields.Many2one('project.project', "Project")
    project_task_ids = fields.One2many('project.task', 'job_order_id', 'Support Tasks')
    tasks_count = fields.Integer('Task', compute='_compute_tasks_count')
    timesheet_count = fields.Integer('Timesheet', compute='_compute_timesheet_count')
    notes = fields.Text('Notes')
    release_order_ids = fields.One2many('release.order', 'job_order_id')
    release_order_count = fields.Integer('Mrp Count ', compute='_compute_release_order_count')
    quotation_number = fields.Char('Quotation Number', copy=False)

    @api.constrains('kringer_priority')
    def _check_kringer_priority(self):
        for res in self:
            if res.kringer_priority == 0:
                raise ValidationError(("Priority Can't be Zero..!!"))

    @api.depends('order_line.product_uom_qty', 'order_line.qty_delivered')
    def _compute_order_quantity(self):
        for rec in self:
            order_quantity = 0
            delivered_quantity = 0
            for order_line in rec.order_line:
                order_quantity += order_line.product_uom_qty
                delivered_quantity += order_line.qty_delivered
            rec.order_quantity = order_quantity
            rec.delivered_quantity = delivered_quantity

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('kringer.job.order') or _('New')
        return super(JobOrder, self).create(vals_list)

    def action_view_manufacturing_order(self):
        return {
            'domain': [('id', 'in', self.mrp_production_ids.ids)],
            'name': 'Manufacturing Order',
            'view_mode': 'list,form',
            'res_model': 'mrp.production',
            'type': 'ir.actions.act_window',
        }

    @api.depends('mrp_production_ids')
    def _compute_mrp_production_count(self):
        for rec in self:
            if rec.mrp_production_ids:
                rec.mrp_production_count = len(rec.mrp_production_ids)
            else:
                rec.mrp_production_count = 0

    @api.depends('release_order_ids')
    def _compute_release_order_count(self):
        for rec in self:
            if rec.release_order_ids:
                rec.release_order_count = len(rec.release_order_ids)
            else:
                rec.release_order_count = 0

    def action_view_release_order(self):
        return {
            'domain': [('job_order_id', '=', self.id)],
            'name': 'Release Order',
            'view_mode': 'list,form',
            'res_model': 'release.order',
            'type': 'ir.actions.act_window',
        }

    def action_view_sale_orders(self):
        return {
            'name': 'Sale Order',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'sale.order',
            'res_id': self.sale_order_id.id,
            'type': 'ir.actions.act_window',
        }

    def action_view_delivery(self):
        return {
            'domain': [('id', 'in', self.sale_order_id.picking_ids.ids)],
            'name': 'Delivery',
            'view_mode': 'list,form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
        }

    @api.depends('sale_order_id')
    def _compute_delivery_count(self):
        for rec in self:
            if rec.sale_order_id:
                if rec.sale_order_id.picking_ids:
                    rec.delivery_count = len(rec.sale_order_id.picking_ids)
                else:
                    rec.delivery_count = 0
            else:
                rec.delivery_count = 0

    def action_view_purchase_order(self):
        return {
            'domain': [('id', 'in', self.purchase_order_ids.ids)],
            'name': 'Purchase Order',
            'view_mode': 'list,form',
            'res_model': 'purchase.order',
            'type': 'ir.actions.act_window',
        }

    def action_view_work_order(self):
        work_order_ids = []
        for mrp in self.mrp_production_ids:
            for work_order in mrp.workorder_ids:
                work_order_ids.append(work_order.id)
        return {
            'domain': [('id', 'in', work_order_ids)],
            'name': 'Work Order',
            'view_mode': 'list,form',
            'res_model': 'mrp.workorder',
            'type': 'ir.actions.act_window',
        }

    @api.depends('mrp_production_ids', 'mrp_production_ids.workorder_ids', 'mrp_production_ids.workorder_ids.time_ids')
    def _compute_work_order_count(self):
        for rec in self:
            work_order_count = 0
            time_ids_count = 0
            for mrp in rec.mrp_production_ids:
                if mrp.workorder_ids:
                    work_order_count += len(mrp.workorder_ids)
                    for work_order in mrp.workorder_ids:
                        if work_order.time_ids:
                            time_ids_count += len(work_order.time_ids)
            rec.work_order_count = work_order_count
            rec.time_ids_count = time_ids_count

    @api.depends('purchase_order_ids')
    def _compute_purchase_order_count(self):
        for rec in self:
            if rec.purchase_order_ids:
                rec.purchase_order_count = len(rec.purchase_order_ids)
            else:
                rec.purchase_order_count = 0

    def action_view_time_tracking(self):
        time_ids = []
        for mrp in self.mrp_production_ids:
            for work_order in mrp.workorder_ids:
                for time_id in work_order.time_ids:
                    time_ids.append(time_id.id)
        return {
            'domain': [('id', 'in', time_ids)],
            'name': 'Time Tracking',
            'view_mode': 'list,form',
            'res_model': 'mrp.workcenter.productivity',
            'type': 'ir.actions.act_window',
        }

    def action_view_task(self):
        return{
            'domain': [('id', 'in', self.project_task_ids.ids)],
            'name': 'Support Task',
            'view_mode': 'list,form',
            'res_model': 'project.task',
            'type': 'ir.actions.act_window',
        }

    def _compute_po_customer_count(self):
        for rec in self:
            po_id = self.env['po.customer.order'].search([('job_order_id', '=', self.id)])
            if po_id:
                rec.po_customer_count = len(po_id)
            else:
                rec.po_customer_count = 0

    def action_view_customer_po(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Customer PO',
            'res_model': 'po.customer.order',
            'view_mode': 'list',
            'domain': [('job_order_id', '=', self.id)],
            'context': {
                'default_job_order_id': self.id
            }
        }

    @api.depends('project_task_ids')
    def _compute_tasks_count(self):
        for rec in self:
            if rec.project_task_ids:
                rec.tasks_count = len(rec.project_task_ids)
            else:
                rec.tasks_count = 0

    def action_view_timesheet(self):
        timesheet_ids = []
        for task in self.project_task_ids:
            for timesheet_id in task.timesheet_ids:
                timesheet_ids.append(timesheet_id.id)
        return {
            'domain': [('id', 'in', timesheet_ids)],
            'name': 'Timesheet',
            'view_mode': 'list,form',
            'res_model': 'account.analytic.line',
            'type': 'ir.actions.act_window',
        }

    @api.depends('project_task_ids')
    def _compute_timesheet_count(self):
        for rec in self:
            timesheet_ids = []
            for task in rec.project_task_ids:
                for timesheet_id in task.timesheet_ids:
                    timesheet_ids.append(timesheet_id.id)
            rec.timesheet_count = len(timesheet_ids)

    def action_view_planning_by_work_order(self):
        work_order_ids = []
        for mrp in self.mrp_production_ids:
            for work_order in mrp.workorder_ids:
                work_order_ids.append(work_order.id)
        return {
            'domain': [('id', 'in', work_order_ids)],
            'name': 'Work Order',
            'view_mode': 'gantt',
            'res_model': 'mrp.workorder',
            "context": {'search_default_workcentersearch': True},
            'type': 'ir.actions.act_window',
        }

    def action_view_project(self):
        return {
            'name': 'Project',
            'res_id': self.project_id.id,
            'view_mode': 'form',
            'res_model': 'project.project',
            'type': 'ir.actions.act_window',
        }

    def action_view_document(self):
        folder = self.env['documents.document'].search([('name', '=', self.project_id.name)], limit=1)
        return {
            'name': 'Documents',
            'view_mode': 'kanban,list',
            'res_model': 'documents.document',
            'type': 'ir.actions.act_window',
            'domain': [
                '|',
                '&',
                ('res_model', '=', 'project.project'), ('res_id', '=', self.project_id.id),
                '&',
                ('res_model', '=', 'project.task'), ('res_id', 'in', self.project_id.task_ids.ids)
            ],
            'context': {
                'searchpanel_default_folder_id': folder.id if folder else False,
                'default_folder_id': folder.id if folder else False,
                'default_res_model': 'project.project',
                'default_res_model_name': 'Project',
                'default_res_id': self.project_id.id
            }
        }

    def action_confirm(self):
        self.write({'state': 'confirmed'})
        return

    def action_invoice(self):
        self.write({'state': 'invoice'})
        return

    def action_in_progress(self):
        self.write({'state': 'in_progress'})
        return

    def action_done(self):
        self.write({'state': 'done'})
        return

    def action_cancel(self):

        for rec in self:
            if rec.release_order_ids:
                for release_order in rec.release_order_ids:
                    release_order.cancel_release_order()

            if rec.sale_order_id.picking_ids:
                for picking in self.sale_order_id.picking_ids:
                    if picking.state != 'done':
                     picking.action_cancel()

        self.write({
            'state': 'cancel'
        })


class POCustomerOrder(models.Model):
    _name = 'po.customer.order'
    _description="Po Customer Order"
    _rec_name = 'po_id'

    job_order_id = fields.Many2one('job.order')
    po_id = fields.Char('Purchase Order No.')
    po_document = fields.Binary('PO Document')
    create_date = fields.Date('Create Date', default=datetime.now())
