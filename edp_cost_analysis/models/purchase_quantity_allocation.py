from odoo import api, fields, models,_
from odoo.exceptions import ValidationError

class PurchaseQunatityAllocation(models.Model):
    _name = 'purchase.quantity.allocation'
    _description = "This would be added in purchase order lines, which will break down quantity for the jobs"

    purchase_order_line_id = fields.Many2one('purchase.order.line')
    job_order_id = fields.Many2one('job.order', 'Job Order')
    # relese order , release qty , purchase qty 
    release_order_id = fields.Many2one('release.order','Release Order')
    # release_qty = fields.Integer('Release Qty',compute="_compute_release_qty",store=True)
    purchase_order_id  = fields.Many2one('purchase.order',related='purchase_order_line_id.order_id')
    state = fields.Selection('state',related='purchase_order_id.state')
    active = fields.Boolean(compute='_compute_active', store=True)

    @api.depends('state')
    def _compute_active(self):
        for rec in self:
            if rec.state=='purchase':
                rec.active = True
            else:
                rec.active = False
            rec.active=True
            # updating the cost for material
            rec.work_order_report_id._compute_total_po_qty()
            rec.work_order_report_id._compute_estimated_material_cost()
            rec.purchase_order_line_id.order_id._compute_job_order_ids()
            
    work_order_report_id = fields.Many2one('work.order.report','Work Order Report ID',domain=[('release_order_id','=',release_order_id)])
    release_qty = fields.Integer('Product Release Qty',related='release_order_id.engi_release_qty')
    total_qty = fields.Float('Total Release Qty',related='work_order_report_id.po_qty')
    # detail_no = fields.Char('Detail No', compute='_compute_detail_no', selection=[]) 
    purchase_qty = fields.Float('Purchase Qty')
    unit_cost = fields.Float('Unit Cost',related='purchase_order_line_id.price_unit',store=True)
    total_cost = fields.Float('Total Cost',compute="_compute_total_cost",store=True)

    # @api.depends('release_order_id')
    # def _compute_release_qty(self):
    #     for rec in self:
    #         if rec.release_order_id:
    #             # this would be actual quanity needed for the release
    #             # rec.release_qty = rec.release_order_id.cu_release_qty
    #             rec.release_qty = rec.release_order_id.po_qty

    # @api.onchange('job_order_id')
    # def onchange_release_domain(self):
    #     self.release_order_id = False
    #     if self.job_order_id:
    #         release_order_ids = self.env['release.order'].search([('job_order_id','=',self.job_order_id.id),('state', 'not in', ['draft', 'engineering'])]).ids
    #         if len(release_order_ids) == 1:
    #             self.release_order_id =  self.env['release.order'].browse(release_order_ids[0])
    #         return {'domain': {'release_order_id': [('id', 'in', release_order_ids)]}}
    
    # @api.onchange('release_order_id')
    # def onchange_work_order_domain(self):
    #     domain = {}
    #     if self.release_order_id:
    #         work_order_report_ids = self.env['work.order.report'].search([('release_order_id', '=', self.release_order_id.id)])
    #         detail_nos = work_order_report_ids.mapped('detail_no')
    #         if len(work_order_report_ids)==1:
    #             self.work_order_report_id = work_order_report_ids[0]
    #         domain['work_order_report_id'] = [('id', 'in', work_order_report_ids.ids)]
    #     return {'domain': domain}


    @api.depends('purchase_qty','unit_cost','release_order_id')
    def _compute_total_cost(self):
        for rec in self:
            rec.total_cost = rec.unit_cost * rec.purchase_qty
            
            rec.work_order_report_id._compute_total_po_qty()
            rec.work_order_report_id._compute_actual_material_cost()

    @api.model_create_multi
    def create(self, vals_list):
        created_records = self.env['purchase.quantity.allocation']
        for vals in vals_list:
            record = super(PurchaseQunatityAllocation, self).create(vals)
            created_records += record

        return created_records
            
    @api.model
    def create(self, vals):
        purchase_order_line_id = self.env['purchase.order.line'].browse(vals.get('purchase_order_line_id'))
        
        release_order_id = self.env['release.order'].browse(vals.get('release_order_id'))
        work_order_report_id = self.env['work.order.report'].browse(vals.get('work_order_report_id'))
        release_qty = work_order_report_id.po_qty
        purchase_qty = vals.get('purchase_qty') if 'purchase_qty' in vals else 0

        # Check if the release order ID already exists
        existing_record = self.env['purchase.quantity.allocation'].search([('release_order_id', '=', release_order_id.id),('purchase_order_line_id', '=', purchase_order_line_id.id)])
        # if existing_record:
        #     raise ValidationError("Release order ID already exists.")

        # Check if release quantity exceeds purchase quantity
        # if  release_qty and release_qty < purchase_qty:
        #     raise ValidationError("Purchase quantity cannot exceed release quantity.")

        # Calculate the sum of existing purchase quantities
        existing_purchase_qty = self.env['purchase.quantity.allocation'].search([('purchase_order_line_id', '=', purchase_order_line_id.id)])

        total_purchase_qty = sum(existing_purchase_qty.mapped('purchase_qty'))


        # Check if the sum of purchase quantities exceeds product quantity
        product_qty = purchase_order_line_id.product_qty
        if total_purchase_qty + purchase_qty > product_qty:
            if (total_purchase_qty + purchase_qty - product_qty) > 0.00001:
                raise ValidationError("The sum of purchase quantities cannot exceed the product quantity.")
        # self.work_order_report_id = self.env['work.order.report'].search([('release_order_ids','=',self.release_order_id.id),('component_id','=',)], limit=1).id

        res = super(PurchaseQunatityAllocation, self).create(vals)
        # res.work_order_report_id = self.env['work.order.report'].search([('release_order_id','=',res.release_order_id.id)], limit=1)
        res.work_order_report_id._compute_total_po_qty()
        res.work_order_report_id._compute_estimated_material_cost()
        res.purchase_order_line_id.order_id._compute_job_order_ids()
        
        return res

    def write(self, vals):
        # Check if release order ID is being modified
        if 'release_order_id' in vals:
            purchase_order_line_id = self.purchase_order_line_id
            release_order_id = self.env['release.order'].browse(vals['release_order_id'])
            release_qty = release_order_id.cu_purchase_qty

            # Check if the release order ID already exists for other records
            existing_record = self.env['purchase.quantity.allocation'].search([
                ('release_order_id', '=', release_order_id.id),
                ('purchase_order_line_id', '=', purchase_order_line_id.id),
                ('id', '!=', self.id)  # Exclude the current record from the search
            ])
            # if existing_record:
            #     raise ValidationError("Release order ID already exists.")

            # Check if release quantity exceeds purchase quantity
            # if release_qty and release_qty < self.purchase_qty:
            #     raise ValidationError("Purchase quantity cannot exceed release quantity.")

        # Calculate the sum of existing purchase quantities
        if 'purchase_qty' in vals:
            purchase_order_line_id = self.purchase_order_line_id
            total_purchase_qty = sum(self.env['purchase.quantity.allocation'].search([
                ('purchase_order_line_id', '=', purchase_order_line_id.id),
                ('id', '!=', self.id)  # Exclude the current record from the search
            ]).mapped('purchase_qty'))

            # Check if the sum of purchase quantities exceeds product quantity
            product_qty = purchase_order_line_id.product_qty
            if total_purchase_qty + vals['purchase_qty'] > product_qty:
                if (total_purchase_qty + vals['purchase_qty'] - product_qty) > 0.00001:
                 raise ValidationError("The sum of purchase quantities cannot exceed the product quantity.")
        res = super(PurchaseQunatityAllocation, self).write(vals)
        for rec in self:
            rec.work_order_report_id._compute_total_po_qty()
            rec.work_order_report_id._compute_actual_material_cost()
            rec.purchase_order_line_id.order_id._compute_job_order_ids()
        return res

    def unlink(self):
        
        temp_ids = []
        for rec in self:
            temp_ids.append([rec.work_order_report_id,rec.purchase_order_line_id])
        res = super(PurchaseQunatityAllocation, self).unlink()
        
        for work_order_report_id,purchase_order_line_id in temp_ids:
            work_order_report_id._compute_total_po_qty()
            work_order_report_id._compute_estimated_material_cost()
            purchase_order_line_id.order_id._compute_job_order_ids()
        return res

    def action_add_import_details(self):
        
        view_id = self.env.ref('edp_cost_analysis.view_add_import_job_details').id
        
        purchase_order_line_id = self.env.context.get('active_id')
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Add Import Details'),
            'res_model': 'import.job.details.wizard',
            'view_mode': 'form',
            # 'domain': ['|', ('bom_id', '=', False), ('bom_id.active', '=', True)],
            'target':'new',
            'views': [[view_id, 'form']],
            'context' : {
                'purchase_order_line_id': purchase_order_line_id,
                'no_unlink': True
            }
        }
    