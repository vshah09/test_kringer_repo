from odoo import api, models, fields

class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    state_updated = fields.Boolean(
        string='state_updated', compute='_depends_state',store=False,default=False
    )
    planned_status = fields.Char(string="Planned Status", compute="_compute_planned_status")

    @api.depends('is_planned')
    def _compute_planned_status(self):
        for record in self:
            if len(record.workorder_ids)>0:
                if record.is_planned:
                    record.planned_status = "Planned"
                else:
                    record.planned_status = "Unplanned"
            else:
                record.planned_status = ""

    
    @api.depends('state')
    def _depends_state(self):
        for rec in self:
            if rec.state == 'done' and rec.state_updated != True:
                mrp_production_ids = rec._get_sources() 
                if len(mrp_production_ids) == 1:
                    parent = mrp_production_ids[0]
                    if parent.state!='done' and parent.mrp_production_source_count == 0 and len(parent.workorder_ids)==0:
                        children  = parent._get_children()
                        if all(child.state=='done' for child in children):
                            mapping_product_dict = {}
                            for child in children:
                                mapping_product_dict[child.product_id.id] = child
                            for move_raw_id in parent.move_raw_ids:
                                move_raw_id.write({'quantity':move_raw_id.product_uom_qty})
                                mapped_production = mapping_product_dict[move_raw_id.product_id.id] if move_raw_id.product_id.id in mapping_product_dict else False 
                                if move_raw_id:
                                    move_line_ids = move_raw_id.move_line_ids
                                    index=0
                                    for move_line in move_line_ids:
                                        if index>0:
                                            move_line.unlink()
                                        else:
                                            if move_raw_id.has_tracking=='lots':
                                                move_line.write({
                                                    'lot_id':mapped_production.lot_producing_id.id,
                                                    'quantity':move_raw_id.product_uom_qty
                                                })  
                                            else:
                                                move_line.write({
                                                    'quantity':float(move_raw_id.product_uom_qty)
                                                })
                                        index+=1
                            parent.write({'qty_producing':parent.product_qty})
                            parent.write({'qty_produced':parent.product_qty})
                            parent.write({'product_qty':parent.product_qty})
                            # default_context = dict(self.env.context, default_mo_ids=[(4, mo.id) for mo in self])
                            parent.button_mark_done()
                            rec.state_updated = True
                rec.state_updated = False
            else:
                rec.state_updated = False

