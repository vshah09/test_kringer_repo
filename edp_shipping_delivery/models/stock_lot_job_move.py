from odoo import api, models, fields

class StockLotJobMove(models.Model):
    _name = 'stock.lot.job.move'
    _description = 'it will show the running jobs and also the move status'

    lot_id = fields.Many2one('stock.lot','lot id')
    job_order_id = fields.Many2one('job.order','Job Order')
    product_id = fields.Many2one('product.product','product',related='lot_id.product_id')
    incoming = fields.Float('Incoming',compute='_compute_incoming_outgoing_line_qty', compute_sudo=True)
    outgoing = fields.Float('Out Going',compute='_compute_incoming_outgoing_line_qty', compute_sudo=True)
    final_qty = fields.Float('Stored Qty',compute='_compute_incoming_outgoing_line_qty', compute_sudo=True)
    production_ids = fields.One2many('mrp.production', 'stock_lot_job_move_id',compute='_compute_incoming_outgoing_line_qty', compute_sudo=True)
    incoming_stock_move_lines  = fields.One2many('stock.move.line', 'stock_lot_job_move_id', string='Incoming Source',compute='_compute_incoming_outgoing_line_qty', compute_sudo=True)
    outgoing_stock_move_lines = fields.One2many('stock.move.line', 'stock_lot_job_move_id',string='Outgoing Source',compute='_compute_incoming_outgoing_line_qty', compute_sudo=True)
    is_finished_product = fields.Boolean('Is finished product',compute='_compute_incoming_outgoing_line_qty', compute_sudo=True)
    mrp_bom_line_id = fields.Many2one('mrp.bom.line',compute='_compute_incoming_outgoing_line_qty',store=True, compute_sudo=True,index=True)
    detail_no = fields.Char(related = 'mrp_bom_line_id.detail_no')
    bom_length = fields.Float(related='mrp_bom_line_id.bom_length')
    bom_width = fields.Float(related='mrp_bom_line_id.bom_width')
    operation = fields.Char('Operation')
    
    @api.depends('lot_id' , 'lot_id.production_ids', 'job_order_id')
    def _compute_incoming_outgoing_line_qty(self):
        for rec in self:
            rec.incoming = 0
            rec.outgoing = 0
            rec.final_qty = 0
            rec.production_ids = [(5,0,0)]
            rec.incoming_stock_move_lines = [(5,0,0)]
            rec.outgoing_stock_move_lines = [(5,0,0)]
            rec.is_finished_product = False
            rec.mrp_bom_line_id = False
        return
        for rec in self:
            incoming_qty = 0
            outgoing_qty = 0
            incoming_ids = set()
            outgoing_ids = set()
            stock_move_line_ids = rec.lot_id.stock_move_line_ids
            not_checked_finished_product = True
            for line in stock_move_line_ids:

                if line.state == 'cancel':
                    continue
                
                incoming = False
                
                if line.location_dest_usage =='internal':
                    incoming = True

                if line.location_dest_usage =='customer' and not_checked_finished_product:
                    rec.is_finished_product = True
                
                if line.location_dest_usage =='production' and not_checked_finished_product:
                    rec.is_finished_product = False
                # search the production and match the name with release order product 
                if not_checked_finished_product:
                    production_id = self.env['mrp.production'].search([('name','=',line.reference)],limit=1)
                    if production_id and incoming:
                       
                        if production_id.release_order_id:
                            rec.is_finished_product = production_id.release_order_id.product_id == production_id.product_id
                            rec.mrp_bom_line_id = False

                            not_checked_finished_product = False
                        
                        if rec.is_finished_product == False:
                            not_found = True
                            temp_production_id = production_id
                            last_product = temp_production_id.product_id
                            while not_found:
                                mrp_production_ids = temp_production_id._get_sources()
                                
                                if len(mrp_production_ids)>0:
                                    if mrp_production_ids[0].release_order_id.product_id == mrp_production_ids[0].product_id:
                                        not_found = False
                                        bom_line = mrp_production_ids[0].bom_id.bom_line_ids.filtered(lambda l:l.product_id.id==last_product.id)
                                        
                                        rec.mrp_bom_line_id = bom_line[0]
                                    else:
                                        temp_production_id = mrp_production_ids[0]
                                        last_product = temp_production_id.product_id
                                else:
                                    not_found = False

                if incoming:
                    if line.job_order_id_3 == rec.job_order_id:
                        incoming_qty += line.qty_done 
                        incoming_ids.add(line.id)

                else:
                    if line.job_order_id_4 == rec.job_order_id or line.job_order_id == rec.job_order_id :
                        outgoing_qty += line.qty_done
                        outgoing_ids.add(line.id)

            production_ids = rec.lot_id.production_ids.filtered(lambda l:l.state=='to_close')
            production_ids_set = set()
            production_qty = 0
            
            for production_id in production_ids:
                if production_id.job_order_id == rec.job_order_id: 
                    production_qty += production_id.product_qty
                    production_ids_set.add(production_id.id)

                    # if not_checked_finished_product:
                        # rec.is_finished_product = production_id.release_order_id.product_id == production_id.product_id

            
            rec.incoming = incoming_qty + production_qty
            rec.outgoing = outgoing_qty
            rec.final_qty = incoming_qty + production_qty - outgoing_qty
            if len(incoming_ids) !=0:
                stock_move_line = self.env['stock.move.line'].browse(list(incoming_ids)[0])
                if stock_move_line:
                    production_id = self.env['mrp.production'].search([('name','=',stock_move_line.reference)],limit=1)
                    if production_id:
                     rec.operation = production_id.workorder_ids[0].name
            rec.incoming_stock_move_lines = [(6,0,list(incoming_ids))]
            rec.outgoing_stock_move_lines = [(6,0,list(outgoing_ids))]
            rec.production_ids = [(6,0,list(production_ids_set))]
