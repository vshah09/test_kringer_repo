from odoo import models, fields, api, _
import math

class ReleaseOrderInherit(models.Model):
    # this class will create a work order report line and it will generate the values for it
    _inherit = 'release.order'

    stock_picking_id = fields.Many2one('stock.picking')
    
    @api.model_create_multi
    def create(self, vals_list):
        recs = super(ReleaseOrderInherit, self).create(vals_list)
        
        for rec in recs:
         for task in self.env['project.task'].search([('job_order_id','=',rec.job_order_id.id),('product_tmpl_id','=',rec.product_id.id)]):
            hours = 0
            if len(task.support_task_costing_ids) == 0:
                hours = task.planned_hours
                self.env['support.task.costing'].create({
                    'project_task_id': task.id,
                    'release_order_id': rec.id,
                    'estimated_hours' : hours
                })

        

        

        return recs


  


    def purchasing_release_order(self):
        res = super(ReleaseOrderInherit, self).purchasing_release_order()

        # mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', rec.product_id.product_tmpl_id.id),
        #                                             ('sale_order_id', '=', rec.order_id.id)],order='kringer_version desc', limit=1)
        mrp_bom_id = self.env['mrp.bom'].search([('sale_order_id','=',self.sale_order_id.id), ('product_tmpl_id','=',self.product_id.product_tmpl_id.id)],order='kringer_version desc', limit=1)
        
        for line in self.env['mrp.bom.line'].search([('bom_id','=',mrp_bom_id.id)]):
            po_qty = math.ceil(100*line.unit_quantity*self.engi_release_qty)/100
            existing_record = self.env['work.order.report'].search([
            ('release_order_id', '=', self.id),
            ('job_order_id', '=', self.job_order_id.id),
            ('mrp_bom_line_id', '=', line.id),
        ])

            if not existing_record:
                self.env['work.order.report'].create({
                    'name': line.detail_no,
                    'release_order_id': self.id,
                    'job_order_id': self.job_order_id.id,
                    'mrp_bom_line_id': line.id,
                    'unit_cost': line.price_cad * line.unit_quantity * self.po_qty,
                    'po_qty': math.ceil(po_qty/max(1, line.yield_value)) if line.material_type!='raw_material' else po_qty,
                    'purchase_component_id': line.from_component_id.id if line.material_type!='raw_material' else line.product_id.id,
                    'partner_id': line.partner_id.id
                })
            else:
                print("Duplicate record found for parameters:", {
                    'name': line.detail_no,
                    'release_order_id': self.id,
                    'job_order_id': self.job_order_id.id,
                    'mrp_bom_line_id': line.id,
                })

            
            # self.env['work.order.report'].create({
            #     'name':self.name_get()[0][1],
            #     'release_order_id':self.id,
            #     'job_order_id':self.job_order_id.id,
            #     'mrp_bom_line_id' : line.id,
            #     'unit_cost' : line.price_cad*line.unit_quantity*self.po_qty,
            #     'po_qty' : math.ceil(po_qty/max(1,line.yield_value)) if line.from_component_id else po_qty,
            #     'purchase_component_id' : line.from_component_id.id if line.from_component_id else line.product_id.id,
            #     'partner_id':line.partner_id.id
            # })
        if not self.stock_picking_id:
            self.create_stock_picking()
        
        # Add your custom logic or modifications
        return res

        
            

    def action_view_material_purchase(self):

        return {
            'type': 'ir.actions.act_window',
            'name': 'Material Purchase Guide Wizard',
            'res_model': 'material.purchase.guide.wizard',
            'view_mode': 'form',
            'context': {
                'default_release_order_id': self.id
            },
            'target': 'new'
        }

    def create_stock_picking(self):

        picking_type_id = self.env.ref('edp_cost_analysis.stock_reservation_picking').id
        location_id = self.env.ref('stock.warehouse0').lot_stock_id.id
        location_dest_id = self.env.ref('stock.stock_location_locations_virtual').id
        
        picking = self.env['stock.picking'].create({
                'picking_type_id':picking_type_id,
                'location_id': location_id,
                'location_dest_id': location_dest_id,
                'origin': self.display_name,
            })

        mrp_bom_id = self.env['mrp.bom'].search([('sale_order_id','=',self.sale_order_id.id), ('product_tmpl_id','=',self.product_id.product_tmpl_id.id)],order='kringer_version desc', limit=1)
        
        for line in self.env['mrp.bom.line'].search([('bom_id','=',mrp_bom_id.id)]):
             
            product = line.from_component_id if line.from_component_id else line.product_id   
            self.env['stock.move'].create({
                'name':product.name,
                'product_id' : product.id,
                'location_id': location_id,
                'location_dest_id': location_dest_id,
                'product_uom': line.product_uom_id.id,
                'product_uom_qty':0,
                'picking_id':picking.id,
                'material_purchase_id': self.env['work.order.report'].search([('release_order_id','=',self.id),('mrp_bom_line_id','=',line.id)],limit=1),
            })

        picking.action_confirm()

        self.stock_picking_id = picking.id 

    def action_view_show_reserved_products(self):

        return {
            'type': 'ir.actions.act_window',
            'name': 'Inventory Reservation',
            'res_model': 'stock.picking',
            'view_mode': 'form',
            'res_id' : self.stock_picking_id.id,
            'target': 'current'
        }


class StockMove(models.Model):
    _inherit = 'stock.move'

    material_purchase_id = fields.Integer(
        string='material_purchase_id',
        default=0,   
    )
    
    