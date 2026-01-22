from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.fields import Datetime




class StockPicking(models.Model):
    _inherit = "stock.picking"
    # job_order_id = fields.Many2one('job.order',related='sale_id.job_order_id',store=True)
    job_order_id = fields.Many2one('job.order',compute="_compute_job_order_id",store=True)
    bill_to = fields.Many2one('res.partner',related='job_order_id.sale_order_id.partner_id',store=True)
    
    shipping_sequence = fields.Char(string="Shipping Sequence")

    due_date = fields.Date("Deadline",related='sale_id.due_date',store=True)
    is_overdue = fields.Boolean(compute='_compute_is_overdue', string='Is Overdue', store=True)


    @api.depends('due_date')
    def _compute_is_overdue(self):
        today = fields.Date.today()
        for record in self:
            record.is_overdue = record.due_date and record.due_date < today

    @api.model
    def default_get(self, fields_list):
        res = super(StockPicking, self).default_get(fields_list)

        context = self._context 

        if 'default_sales_id' in context:

        

            res['sale_id'] = context['default_sales_id']
            sale_order = self.env['sale.order'].browse(context['default_sales_id'])
            res['origin'] = sale_order.name if sale_order else False

            res['job_order_id'] = context['default_job_order_id']
            res['bill_to'] = context['default_bill_to']
            res['partner_id'] = context['default_partner_id']
            res['picking_type_id'] = context['default_picking_type_id']
            res['location_id'] = self.env.ref('stock.warehouse0').lot_stock_id.id
            res['location_dest_id'] = self.env.ref('stock.warehouse0').lot_stock_id.id

            
        

        return res

    

    def copy(self, default=None):
        if default is None:
            default = {}
        default['shipping_sequence'] = False
       

        return super(StockPicking, self).copy(default)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:  
            self.change_value_bygetting_context_for_non_billable(vals)  # Process each vals

            if 'default_partner_id' in self._context and 'default_sales_id' in self._context:
                vals['partner_id'] = self._context['default_partner_id']  # Assign context value
            
        return super(StockPicking, self).create(vals_list)  # Pass the full list)

    def change_value_bygetting_context_for_non_billable(self,vals):
        if 'default_sales_id' in self._context:
            vals['sale_id'] = self._context['default_sales_id']
            sale_order = self.env['sale.order'].browse(self._context['default_sales_id'])
            vals['origin'] = sale_order.name if sale_order else False
            vals['job_order_id'] = self._context['default_job_order_id']
            vals['bill_to'] = self._context['default_bill_to']
            vals['picking_type_id'] = self._context['default_picking_type_id']
            vals['location_id'] = self.env.ref('stock.warehouse0').lot_stock_id.id
            vals['location_dest_id'] = self.env.ref('stock.warehouse0').lot_stock_id.id


    def _create_backorder(self):
        res = super(StockPicking, self)._create_backorder()
        for backorder in res:

            backorder.shipping_sequence = False


        # Set 'delivered_qty' to 0.0 in the duplicated 'release.order.allocation' records
            for move in backorder.move_ids_without_package:
            
                for allocation in move.release_order_allocation_ids:
                    allocation.write({'delivered_qty': 0.0})
        return res

    def action_generate_serial(self):
        for rec in self:
            if not rec.shipping_sequence:
                
                 picking_type_id = self.env.ref('edp_shipping_delivery.non_billable_shipping').id
                 if picking_type_id and self.picking_type_id.id == picking_type_id:
                     serial_no = self.env['ir.sequence'].next_by_code('nonbillableshipping.Sequence.serial')
                     rec.shipping_sequence = serial_no
                     rec.scheduled_date = Datetime.now()

                 else:
                     serial_no = self.env['ir.sequence'].next_by_code('shipping.Sequence.serial')
                     rec.shipping_sequence = serial_no
                     rec.scheduled_date = Datetime.now()

    
    def _compute_date_deadline(self):
        super()._compute_date_deadline()
        # Custom logic for computing date_deadline
        for picking in self:
            picking.date_deadline = picking.sale_id.due_date



    
    @api.depends('sale_id')
    def _compute_job_order_id(self):
        for rec in self:
            if rec.sale_id:
                rec.job_order_id = rec.sale_id.job_order_id
            else:
                rec.job_order_id = False

    # user would not be able to modify the record if the delivery address field is empty
    def button_validate(self):
        if not self.partner_id:
            if self.picking_type_id:
                if self.picking_type_id.code == 'outgoing':
                    raise UserError(_("The delivery address field can't not be empty.")) 
        return super(StockPicking,self).button_validate()


    def action_cancel(self):
        for rec in self:
            for move in rec.move_ids_without_package:                
                       
                       for rel in move.release_order_allocation_ids:
                         rel.delivered_qty = 0.0
        res = super(StockPicking, self).action_cancel() 
        return res
    
    def action_clear_quantities_to_zero(self):
        super().action_clear_quantities_to_zero()
        for rec in self:
            for move in rec.move_ids_without_package:
                if move.picking_type_code:
                    picking_type_id = self.env.ref('edp_shipping_delivery.non_billable_shipping').id
                    if move.picking_type_code == 'outgoing' and move.picking_type_id.id != picking_type_id:
                        move.quantity = 0
                        move.update_release_order_allocation()

    def action_set_quantities_to_reservation(self):
        picking = super().action_set_quantities_to_reservation()
        for rec in self:
            for move in rec.move_ids_without_package:
                 picking_type_id = self.env.ref('edp_shipping_delivery.non_billable_shipping').id
                    
                 if move.picking_type_code: 
                    if move.picking_type_code == 'outgoing' and move.picking_type_id.id != picking_type_id:
                        # move.quantity = move.shipping_qty
                        move.update_release_order_allocation()
        return picking

    def write(self, vals):
        if 'default_sales_id' in self._context:
            vals['sale_id'] = self._context['default_sales_id']
            sale_order = self.env['sale.order'].browse(self._context['default_sales_id'])
            vals['origin'] = sale_order.name if sale_order else False
            vals['job_order_id'] = self._context['default_job_order_id']
            vals['bill_to'] = self._context['default_bill_to']
            vals['location_id'] = self.env.ref('stock.warehouse0').lot_stock_id.id
            vals['location_dest_id'] = self.env.ref('stock.warehouse0').lot_stock_id.id
        # self.change_value_bygetting_context_for_non_billable(vals)
        res = super(StockPicking, self).write(vals)
       

        for id in self.move_ids_without_package:
            picking_type_id = self.env.ref('edp_shipping_delivery.non_billable_shipping').id
            if id.picking_type_code:
                    if id.picking_type_code == 'outgoing' and id.picking_type_id.id != picking_type_id:
                        id.update_release_order_allocation()
        return res

    def action_print_product_shipping_label(self):
        view_id = self.env.ref('edp_shipping_delivery.view_print_product_shipping_labels_wizard').id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Product Shipping Label Preview'),
            'res_model': 'print.product.shipping.label.wizard',
            'view_mode': 'form',
            'target':'new',
            'views': [[view_id, 'form']],
            'context' : {
                'default_stock_picking_id': self.id
            }
        }



class StockMove(models.Model):
    _inherit = 'stock.move'
    picking_type_code = fields.Selection('stock.picking.type', 'Operation Type',related='picking_id.picking_type_code')
    job_order_id = fields.Many2one('job.order',related='picking_id.job_order_id',store=True,default=False)
    # state = fields.Selection('State',related='picking_id.state')
    shipping_qty = fields.Float(string='Quantities for Shipment') 
    release_order_allocation_ids = fields.One2many('release.order.allocation','stock_move_id','Allocation IDs',copy=True) 

    
   



    def open_quantity_allocation(self):
        view_id = self.env.ref('edp_shipping_delivery.stock_move_allocation_form').id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Delivered Quantity Allocation'),
            'res_model': 'stock.move',
            'view_mode': 'form',
            'target':'new',
            'views': [[view_id, 'form']],
            'res_id': self.id,
            'context' : {
                'default_product_id':self.product_id.id,
                'default_product_uom_qty':self.product_uom_qty,
                'stock_move_id': self.id
            }
        }

    def _compute_is_non_billable_shipping_id(self):
        for record in self:
            record.non_billable_picking_id = self.env.ref('edp_shipping_delivery.non_billable_shipping').id

    
    def get_release_order_allocation_ids(self):
        for rec in self:
            names = rec.release_order_allocation_ids.mapped('release_order_id').mapped('display_name')
            return ','.join(names)
    

    @api.depends('release_order_allocation_ids')
    def _onchange_release_order_allocation_ids(self):
        for rec in self:
            

            rec.shipping_qty = sum(rec.release_order_allocation_ids.mapped('delivered_qty'))
            rec.quantity = rec.shipping_qty
            # if rec.quantity != 0 :
            #     rec.quantity = rec.shipping_qty

    
    

    # @api.onchange('quantity')
    # @api.depends('quantity')
    def update_release_order_allocation(self):
        for rec in self:
            if rec.quantity == rec.shipping_qty:
                continue
            else:
                ids = rec.release_order_allocation_ids
                total_diff = rec.quantity - rec.shipping_qty
                
                # case when total_diff is negative 
                # we have to either unlink allocation which would remove the record ,
                # or we have to adjust the quantity of the record if that is possible
                if total_diff<0:
                    # converting to positive number 
                    total_diff *=-1 
                    for id in ids[::-1]:
                        qty = id.delivered_qty 
                        if qty > total_diff:
                            qty -= total_diff
                            id.delivered_qty = qty 
                            break 
                        else:
                            # when the line is having more qty then total_diff
                            total_diff = max(0, total_diff-qty)
                            id.unlink()

                        if total_diff == 0:
                            break
                # when we did overpurchase
                else:
                    for id in ids:
                        qty_can_be_increased = id.undelivered_qty - id.delivered_qty
                        if qty_can_be_increased >= total_diff:
                            id.delivered_qty += total_diff
                            total_diff = 0
                            break 
                        else:
                            id.delivered_qty += qty_can_be_increased
                            total_diff -= qty_can_be_increased

                        if total_diff==0:
                            break
                    else:
                        # fixed if the state is not cancel state
                        release_order_ids = self.env['release.order'].search([('job_order_id','=',rec.job_order_id.id),('product_id','=',rec.product_id.id),('id','not in',ids.mapped('release_order_id').ids),('state','!=','cancel')])
                        for release_order in release_order_ids:
                            can_be_allocated_qty =  release_order.engi_release_qty - release_order.delivered_qty
                            if can_be_allocated_qty==0:
                                continue
                            if  can_be_allocated_qty >= total_diff:
                                vals = {
                                    'stock_move_id' : rec.id,
                                    'release_order_id' : release_order.id,
                                    'delivered_qty' : total_diff
                                }
                                
                            else:
                                vals = {
                                    'stock_move_id' : rec.id,
                                    'release_order_id' : release_order.id,
                                    'delivered_qty' : can_be_allocated_qty
                                }

                            self.env['release.order.allocation'].create(vals)
                            total_diff = max(0,total_diff-can_be_allocated_qty)

                            if total_diff == 0:
                                break
                rec.quantity = rec.shipping_qty
        
                        
class ReleaseOrderAllocation(models.Model):
    _name = 'release.order.allocation'
    _description = "This would be added in stock move line, which will break down quantity for the jobs"

    stock_move_id = fields.Many2one('stock.move')

    job_order_id = fields.Many2one('job.order',related='stock_move_id.job_order_id',store=True)
    product_id = fields.Many2one('product.product',related='stock_move_id.product_id')
    release_order_id = fields.Many2one('release.order',required=True)

    @api.onchange('job_order_id')
    def _onchange_job_order_id(self):
        for rec in self:
            release_order_ids = self.env['release.order'].search([('job_order_id','=',rec.job_order_id.id),('product_id','=',rec.product_id.id),('id','not in',rec.stock_move_id.release_order_allocation_ids.mapped('release_order_id').ids),('state','!=','cancel')])
            domain = [('id','in',release_order_ids.ids)] 
            return {'domain':{'release_order_id':domain}}

    def _get_release_order_domain(self):
        domain = [
            ('job_order_id', '=', self.job_order_id.id),
            ('state', 'not in', ['draft', 'engineering']),
        ]
        # used_release_order_ids = self.stock_move_id.release_order_allocation_ids.mapped('release_order_id')
        # print(used_release_order_ids)
        # print(self.stock_move_id.release_order_allocation_ids)
        # if used_release_order_ids:
        #     domain.append(('id', 'not in', used_release_order_ids.ids))
        return domain

    release_qty = fields.Integer('Product Release Qty',related='release_order_id.engi_release_qty') 

    delivered_qty = fields.Integer('Delivering Qty')

    undelivered_qty  = fields.Integer('Undelivered Qty',compute="_compute_undelivered_qty",store=True)

    @api.onchange('release_order_id')
    def _compute_undelivered_qty(self):
        for rec in self:
            if rec.release_order_id:
                total_delivered = self.env['release.order.allocation'].search([('release_order_id','=',rec.release_order_id.id),('job_order_id', '=', rec.job_order_id.id)]).mapped('delivered_qty')
                rec.undelivered_qty = rec.release_qty - sum(total_delivered) 

    @api.onchange('delivered_qty')
    def _validation_on_delivered_qty(self):
        for rec in self:
            if rec.undelivered_qty:
                if rec.delivered_qty > rec.undelivered_qty:
                     rec.delivered_qty = rec.undelivered_qty
      

            
    @api.model
    def create(self, vals):
        if vals['release_order_id'] == False:
            raise ValidationError("Please specify the Release Order")
        release_order_id = self.env['release.order'].browse(vals['release_order_id'])
        release_qty = release_order_id.engi_release_qty

        total_delivered = self.env['release.order.allocation'].search([('release_order_id','=',release_order_id.id),('job_order_id', '=', release_order_id.job_order_id.id)]).mapped('delivered_qty')
        undelivered_qty = release_qty - sum(total_delivered) 
        
        # if vals['delivered_qty'] > undelivered_qty:
        #     raise ValidationError("Delivery quantity is higher than quantity needs to be delivered, for Release order : "+ release_order_id.display_name)

        res = super(ReleaseOrderAllocation, self).create(vals)
        res.stock_move_id._onchange_release_order_allocation_ids()
        res.undelivered_qty = undelivered_qty
        res.release_order_id._compute_delivered_qty()
        return res

    def write(self, vals):
        res = super(ReleaseOrderAllocation, self).write(vals)
        # if 'delivered_qty' in vals:
        #     if vals['delivered_qty'] > self.undelivered_qty:
        #         raise ValidationError("Delivery quantity is higher than quantity needs to be delivered, for Release order : "+self.release_order_id.display_name)
        self.stock_move_id._onchange_release_order_allocation_ids()
        self.release_order_id._compute_delivered_qty()

        return res

    def unlink(self):
        
        temp_ids = []
        stock_move_ids = set()
        for rec in self:
            temp_ids.append(rec.release_order_id)
            stock_move_ids.add(rec.stock_move_id)
        res = super(ReleaseOrderAllocation, self).unlink()
        
        for release_order_id in temp_ids:
            release_order_id._compute_delivered_qty()
            
        for stock_move_id in stock_move_ids:
            stock_move_id._onchange_release_order_allocation_ids()
        return res
    
    def copy(self, default=None):
        default = dict(default or {})

        # Set the value of 'delivered_qty' to 0.0 in the duplicated record
        default['delivered_qty'] = 0.0

        return super(ReleaseOrderAllocation, self).copy(default=default)

   

       