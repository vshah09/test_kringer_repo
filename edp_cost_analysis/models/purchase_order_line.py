from odoo import api, fields, models, _, Command
from datetime import datetime, date
from odoo.exceptions import ValidationError
import json 

class PurchaseOrderLineInherited(models.Model):

    _inherit = 'purchase.order.line'
    # This will be connected to each purchase order line
    purchase_quantity_allocation_ids = fields.One2many('purchase.quantity.allocation', 'purchase_order_line_id')
    product_length = fields.Float("Length")
    product_width = fields.Float("Width")
    copied_from_bom = fields.Boolean('Copied from bom',default=False)
    state = fields.Selection('state',related='order_id.state',store=True)
    detail_no = fields.Char(compute='_compute_detail_no', store=True)
    warning_msg = fields.Char(string='Json Dumps',compute='_compute_warning_msg')
    not_allocated_qtys = fields.Float('Remaining Qtys',store=True,compute='_compute_allocation_remaining_qty')

    @api.onchange('purchase_quantity_allocation_ids','product_qty')
    @api.depends('purchase_quantity_allocation_ids','product_qty')
    def _compute_allocation_remaining_qty(self):
        for rec in self:
            rec.not_allocated_qtys = rec.product_qty - sum(rec.purchase_quantity_allocation_ids.mapped('purchase_qty'))
            if rec.not_allocated_qtys < 0.00001:
                rec.not_allocated_qtys = 0.0
    
    @api.depends('product_id.variant_seller_ids','order_id.partner_id')
    def _compute_warning_msg(self):
        for rec in self:
            msg = ''
            if rec.order_id and rec.product_id:
                if rec.partner_id.name == 'STOCK':
                    rec.warning_msg = False 
                    continue
                if rec.order_id.state in ['purchase','done','cancel']:
                    rec.warning_msg = False 
                    continue

                vendors = rec.product_id.variant_seller_ids.filtered(lambda r: r.partner_id.id == rec.order_id.partner_id.id)
                if len(vendors)>0:
                    within_90_days = vendors.filtered(lambda r:  (-90 <= (r.date_start - date.today()).days <= 90) if r.date_start else False)
                    if len(within_90_days)==0:
                        msg = 'Pricelist have the expired price for the above vendor. Kindly update the price.'    
                else:
                    msg = 'You do not have the vendor '+ str(rec.order_id.partner_id.name)+ ' in the pricelist. Kindly add the vendor.'
            
            rec.warning_msg = json.dumps({'Message':msg}) if msg != '' else False
            


    @api.depends('purchase_quantity_allocation_ids')
    def _compute_detail_no(self):
        for line in self:
            allocation_ids = line.purchase_quantity_allocation_ids
            job_order_ids = allocation_ids.mapped('job_order_id.name')
            work_order_ids = allocation_ids.mapped('work_order_report_id')
            
            detail_list = {}
            for allocation in allocation_ids:
                if allocation.job_order_id.name not in detail_list:
                    detail_list[allocation.job_order_id.name] = []
                if allocation.work_order_report_id.detail_no!=False:
                    if allocation.work_order_report_id.detail_no not in detail_list[allocation.job_order_id.name]:
                        detail_list[allocation.job_order_id.name].append(allocation.work_order_report_id.detail_no)
            
            detail_no = ', '.join([f"{key}({', '.join(values)})" for key, values in detail_list.items()])
            line.detail_no = detail_no
    # @api.model
    # def default_get(self, default_fields):
    #     res = super(PurchaseOrderLineInherited, self).default_get(default_fields)
    #     res['price_unit']=1000
    #     return res

    # @api.onchange('product_id')
    # def _onchange_product_id(self):
    #     for rec in self:
    #         if rec.product_id:
    #             rec.price_unit =1089
    #         else:
    #             rec.price_unit = 500
    @api.onchange('product_qty')
    def _onchange_product_qty(self):

        uom = self.env['uom.uom'].search([('name', '=', 'C'),('essex_code', '=', '45')], limit=1)

        if self.product_uom == uom:
            qty = self.product_qty/100
            self.product_qty = qty


        
        pass 
    @api.model_create_multi
    def create(self, vals_list):
        # Fetch all order IDs to avoid multiple DB queries
        order_ids = {vals['order_id'] for vals in vals_list}
        order_records = {order.id: order for order in self.env['purchase.order'].browse(order_ids)}

        # Check permissions before creating records
        for vals in vals_list:
            order_id = order_records.get(vals['order_id'])
            if order_id and order_id.state == 'purchase' and not (
                self.env.user.has_group('base_user_role.group_purchaser') or 
                self.env.user.has_group('purchase.group_purchase_manager')
            ):
                raise ValidationError(_('Only users in the purchaser group can create the record'))

        # Bulk create records
        recs = super(PurchaseOrderLineInherited, self).create(vals_list)

        # Prepare list for purchase revision logs
        revision_log_vals = []

        for rec in recs:
            if not rec.copied_from_bom:
                rec.product_length = rec.product_id.length
                rec.product_width = rec.product_id.width

            # When a new product is added to a confirmed order, log the revision
            if rec.order_id.state == 'purchase':
                revision_log_vals.append({
                    'revision_description': f"Added the product: {rec.product_id.name}",
                    'purchase_order_id': rec.order_id.id,
                    'purchase_order_line_id': rec.id,
                    'user_id': self.env.user.id,
                    'date': fields.Date.today(),
                })

        # Bulk insert logs instead of looping create calls
        if revision_log_vals:
            self.env['purchase.revision.log'].create(revision_log_vals)

        return recs


    def write(self,vals):
        old_prices = []
        old_qtys = []
        for rec in self:
            old_prices.append(rec.price_unit)
            old_qtys.append(rec.product_qty)
        
            order_id = rec.order_id

            if order_id.state=='purchase' and not (self.env.user.has_group('base_user_role.group_purchaser') or self.env.user.has_group('purchase.group_purchase_manager')):
                raise ValidationError(_('Only User who are part of purchaser group can modify the record'))

        res = super(PurchaseOrderLineInherited, self).write(vals)

        i=0
        for rec in self:    
            if rec.order_id.state == 'purchase':
                rec.create_revision_log(old_prices[i],old_qtys[i])
            i+=1
        return res
    
    def get_product_default_price(self,prod_id,order_id,price_unit):
        product_id = self.env['product.product'].browse(prod_id)
        purchase_order_id = self.env['purchase.order'].browse(order_id)
        # vendors = product_id.variant_seller_ids.filtered(lambda r: r.partner_id.id == purchase_order_id.partner_id.id).filtered(lambda r:  (-90 <= (r.date_start - date.today()).days <= 90) if r.date_start else False )
        vendors = product_id.variant_seller_ids.filtered(lambda r: r.partner_id.id == purchase_order_id.partner_id.id)

        if len(vendors)>0:
            # return min([vendor.price*vendor.currency_id.inverse_rate for vendor in vendors]) 
            # return min([vendor.price for vendor in vendors]) 
            today_date = date.today()
            vendors_with_date = vendors.filtered(lambda r: r.date_start)
            if len(vendors_with_date) >0:
                closest_vendor = min(vendors, key=lambda vendor: abs((vendor.date_start or today_date) - today_date))
                return closest_vendor.price
            else:
                return min([vendor.price for vendor in vendors]) 
        else:
            return price_unit
    
    def update_price_list(self):
        for rec in self:
            vendor = rec.product_id.variant_seller_ids.filtered(lambda r: r.partner_id.id == rec.order_id.partner_id.id)

            if not vendor:
                raise ValidationError(_('You do not have the vendor under the pricelist for '+rec.product_id.name+' To update the price kindly add the vendor to the list.'))
            else:
                vendor.update({
                    'price' : rec.price_unit,
                    'date_start':fields.Date.today()
                })
                
                # warning msg for purchase order line.
                rec._compute_warning_msg()
                
                message = _("PriceList Updated Successfully!")
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'message': message,
                        'type': 'success',
                        'sticky': False,
                    }
                }
            
    def open_revision_form(self):
        view_id = self.env.ref('edp_cost_analysis.purchase_order_line_form_revision').id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchase Quantity Allocation'),
            'res_model': 'purchase.order.line',
            'view_mode': 'form',
            'target':'new',
            'views': [[view_id, 'form']],
            'res_id': self.id,
        }

    def action_revision_log(self):
        
        old_price = self.env.context['original_price']
        old_qty = self.env.context['original_qty']

        self.create_revision_log(old_price=old_price,old_qty=old_qty)

    def create_revision_log(self,old_price,old_qty):
        revision_description = ''
        
        if old_price!=self.price_unit:
            msg = 'Price ->  from {0} to {1}'.format(old_price,self.price_unit)
            revision_description += msg
        
        if old_qty!=self.product_qty:
            msg = 'Product qty -> from {0} to {1}'.format(old_qty,self.product_qty)
            if revision_description!='':
                revision_description += '\n'
            revision_description += msg
        
        if revision_description != '':
            self.env['purchase.revision.log'].create({
                'revision_description':revision_description,
                'purchase_order_id':self.order_id.id,
                'purchase_order_line_id':self.id,
                'user_id':self.env.user.id,
                'date':fields.Date.today(),
            })
        

    def open_quantity_allocation(self):
        view_id = self.env.ref('edp_cost_analysis.purchase_order_line_form3').id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchase Quantity Allocation'),
            'res_model': 'purchase.order.line',
            'view_mode': 'form',
            'target':'new',
            'views': [[view_id, 'form']],
            'res_id': self.id,
            'context' : {
                'default_product_id':self.product_id.id,
                'default_product_qty':self.product_qty,
                'purchase_order_line_id': self.id,
                'unit_cost':self.price_unit,
                'no_unlink': True
            }
        }
    
    @api.depends('price_unit')
    def update_price_quantity_allocation(self):
        for rec in self:
            for line in rec.purchase_quantity_allocation_ids:
                line.unit_cost = rec.price_unit
                # line._get_total_cost()

    

    
   
    
