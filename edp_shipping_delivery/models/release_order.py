from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class ReleaseOrder(models.Model):
    _inherit = 'release.order'
    _description = ' Adding Delivered Qty fields to keep track of delivered qty'

    delivered_qty = fields.Float(compute='_compute_delivered_qty', string='Delivered Qty',store=True)
    delivery_count = fields.Float(compute='_compute_delivery_count', string='Delivery Count',store=True)

    

    def purchasing_release_order(self):
        rec = super(ReleaseOrder,self).purchasing_release_order()

        picking_type_id = self.env.ref('edp_shipping_delivery.non_billable_shipping').id



        stock_picking = self.env['stock.picking'].search([('job_order_id','=',self.job_order_id.id),('state', 'not in', ('cancel', 'done'))]) 
        # mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_id.product_tmpl_id.id),
        #                                       ('sale_order_id', '=', self.sale_order_id.id),
        #                                       ('bom_details', '=', 'engineering')], limit=1)



        if stock_picking:

         for stock in stock_picking:

            move_ids = self.env['stock.move'].search([
            ('picking_id', '=', stock.id),
            ('product_id', '=', self.product_id.id),('product_uom_qty', '=', self.engi_release_qty)])

            # print("move_id.product_id.name",move_ids.product_id.name)

            # release_order_ids = self.env['release.order'].search([('job_order_id','=',self.job_order_id.id),('product_id','=',move_id.product_id.id),('state','!=','cancel')])
            # print("release_order_ids",release_order_ids)

            # total_quantity = sum(release_order_ids.mapped('engi_release_qty'))
            # total_deliverd = sum(release_order_ids.mapped('delivered_qty'))

            # print("total_quantity",total_quantity)
            # print("total_deliverd",total_deliverd)
            # total_demand  = total_quantity - total_deliverd

            # if total_demand >= 0:
            #     print("total_demand",total_demand)
            #     move_id.product_uom_qty = total_demand
            # if total_demand != mrp_bom.product_qty :
            #     mrp_bom.product_qty = 

            for move_id in move_ids:
                

                if len(move_id.release_order_allocation_ids) <= 0:
                    existing_record = self.env['release.order.allocation'].search([
                                        ('release_order_id', '=', self.id),
                                        ('job_order_id', '=', self.job_order_id.id),
                                        ('stock_move_id', '=',move_id.id),])

                    if not existing_record:

                            
                                        
                                self.env['release.order.allocation'].create({
                                'stock_move_id': move_id.id,
                                'release_order_id': self.id,
                                'delivered_qty' : 0.0
                            })
                                break

                    else :

                            existing_record.release_qty = self.engi_release_qty
                            existing_record.undelivered_qty = existing_record.release_qty - self.delivered_qty
                        


           


        return rec

  
    # def _compute_delivered_qty(self):
    #     for rec in self:
    #         ids = self.env['release.order.allocation'].search([('release_order_id','=',rec.id),('job_order_id', '=', rec.job_order_id.id)])
    #         rec.delivered_qty = sum(ids.mapped('delivered_qty'))

    def _compute_delivered_qty(self):
        for rec in self:
            out_ids = self.env['release.order.allocation'].search([('release_order_id','=',rec.id),('job_order_id', '=', rec.job_order_id.id),('stock_move_id.picking_id.picking_type_id.code','=','outgoing')])
            in_ids = self.env['release.order.allocation'].search([('release_order_id','=',rec.id),('job_order_id', '=', rec.job_order_id.id),('stock_move_id.picking_id.picking_type_id.code','=','incoming')])
            delivered_out_qty = sum(out_ids.mapped('delivered_qty'))
            delivered_in_qty = sum(in_ids.mapped('delivered_qty'))
            rec.delivered_qty = delivered_out_qty - delivered_in_qty            

    def action_view_delivery(self):
        for rec in self:
            allocation_ids = self.env['release.order.allocation'].search([('release_order_id','=',rec.id),('job_order_id', '=', rec.job_order_id.id)])
            stock_move_ids = allocation_ids.mapped('stock_move_id')
            delivery_ids = stock_move_ids.mapped('picking_id')
            action = {
                'domain': [('id', 'in', delivery_ids.ids)],
                'name': 'Delivery',
                'view_mode': 'list,form',
                'res_model': 'stock.picking',
                'type': 'ir.actions.act_window',
            }
            return action
    
    @api.depends('delivered_qty')
    def _compute_delivery_count(self):
        for rec in self:
            allocation_ids = self.env['release.order.allocation'].search([('release_order_id','=',rec.id),('job_order_id', '=', rec.job_order_id.id)])
            stock_move_ids = allocation_ids.mapped('stock_move_id')
            delivery_ids = stock_move_ids.mapped('picking_id')

            rec.delivery_count = len(delivery_ids)