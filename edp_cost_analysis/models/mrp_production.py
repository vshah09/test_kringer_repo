from odoo import models, fields, api , _
import math 

class MrpProduction(models.Model):
    _inherit = 'mrp.production'
    _description = 'this will add costing lines when user confirms the mrp production'

    manufacturing_cost_ids = fields.One2many('manufacturing.costing','mrp_production_parent_id',string="Manufacturing Costing Lines")

    def action_confirm(self):
        
        res = super(MrpProduction, self).action_confirm()
        
        # print(self)
        # #mrp_production_ids = self._get_children().ids

        # for mrp_production_child_id in self:
        #     #child_id = self.env['mrp.production'].browse(mrp_production_child_id)
        #     for mrp_workorder_id in mrp_production_child_id.workorder_ids:
        #         self.env['manufacturing.costing'].create({
        #                 'mrp_production_parent_id': mrp_production_child_id.id,
        #                 'mrp_production_child_id': mrp_production_child_id.id,
        #                 'mrp_workorder_id' :mrp_workorder_id.id,
        #             })
        
        return res

    def write(self,vals):
        res = super(MrpProduction, self).write(vals)

        for rec in self:
            rec.check_scrap_update_material_qty()

        return res 
    
    def check_scrap_update_material_qty(self):
        for rec in self:
            if rec.state == 'done' and len(rec._get_sources()) == 0:
                if rec.release_order_id:
                    bom_id = rec.bom_id
                    
                    scrap_detail_dict = {}

                    for bom_line in bom_id.bom_line_ids:
                        scrap_detail_dict[bom_line] = 0 

                    scrap_ids = self.env['stock.scrap'].search([(
                        'production_id','=',rec.id
                    )])

                    for scrap in scrap_ids:
                        if scrap.product_id.id == rec.product_id.id:
                            for bom_line in bom_id.bom_line_ids:
                                scrap_detail_dict[bom_line] += bom_line.unit_quantity * scrap.scrap_qty
                        else:
                            bom_line = bom_id.bom_line_ids.filtered(lambda l:l.product_id.id == scrap.product_id.id)
                            bom_line = bom_line[0] if bom_line else False
                            if bom_line:
                                scrap_detail_dict[bom_line] += bom_line.unit_quantity * scrap.scrap_qty

                    for child in rec._get_children():
                        bom_line = bom_id.bom_line_ids.filtered(lambda l:l.product_id.id == child.product_id.id)

                        if bom_line:

                            for bom_line_id in bom_line : 
                              qty = self.get_child_scraps(child,bom_line_id)
                              scrap_detail_dict[bom_line_id] += qty 

                        

                    scrap_detail_id_dict = {}
                    for bom_line in scrap_detail_dict:
                        

                        scrap_detail_id_dict[bom_line.detail_no] = bom_line

                    material_ids = self.env['work.order.report'].search([
                            ('release_order_id', '=', rec.release_order_id.id),
                            ('job_order_id', '=', rec.job_order_id.id)
                    ])
                    for material_id in material_ids:
                        if material_id.name in scrap_detail_id_dict:
                            bom_line = scrap_detail_id_dict[material_id.name]
                            qty = scrap_detail_dict[bom_line]
                            material_id.scrap_pieces = qty
                            material_id.scrap_qty = math.ceil(qty/max(1, bom_line.yield_value)) if bom_line.material_type!='raw_material' else qty
                            # material_id.action_auto_allocation()
    def get_child_scraps(self,production_id,bom_line):
        qty = 0
        scrap_ids = self.env['stock.scrap'].search([(
                        'production_id','=',production_id.id
                    )])
        for scrap in scrap_ids:
            if scrap.product_id.id == production_id.product_id.id:
                qty += scrap.scrap_qty 
            else:
                if scrap.product_id.id == bom_line.from_component_id.id:
                    qty += (scrap.scrap_qty*bom_line.yield_value)
                else:
                    qty += scrap.scrap_qty
        for child in production_id._get_children():
            qty += self.get_child_scraps(child,bom_line)
        return qty 
    def button_scrap(self):
        self.ensure_one()
        product_ids = []
        product_ids = [self.product_id.id]
        # if len(self._get_sources()) == 0:
        #     product_ids =  self.move_raw_ids.mapped('product_id').ids
        # else:
        #     product_ids = [self.product_id.id]
        return {
            'name': _('Scrap'),
            'view_mode': 'form',
            'res_model': 'stock.scrap',
            'view_id': self.env.ref('stock.stock_scrap_form_view2').id,
            'type': 'ir.actions.act_window',
            'context': {'default_production_id': self.id,
                        'product_ids': product_ids,
                        'default_company_id': self.company_id.id
                        },
            'target': 'new',
        }
class MrpWorkOrder(models.Model):
    _inherit = "mrp.workorder"
    _description = "This will create a manufacturing cost line when this is created"

    def find_parent(self):
        path = ''
        join = '->'
        heirarchy_order = 0

        temp_production_id = self.production_id
        for rec in self:
            while temp_production_id.origin != False:
                if heirarchy_order != 0:
                    path += join 
                path += str(temp_production_id.origin) 
                heirarchy_order += 1  
                temp_production_id = self.env['mrp.production'].search([('name','=',temp_production_id.origin)],limit=1)      

        return [heirarchy_order,path,temp_production_id]
    @api.model_create_multi
    def create(self,vals_list):
        res = super(MrpWorkOrder, self).create(vals_list)
        # Prepare a list of values for bulk creation in 'manufacturing.costing'
        costing_vals_list = []
        for rec in res:
            vals = {
                    'mrp_production_child_id': rec.production_id.id,
                    'mrp_workorder_id' :rec.id,
                }
            
            heirarchy_order,path,temp_production_id = rec.find_parent()
            if heirarchy_order != 0:
                vals['mrp_production_parent_id'] = temp_production_id.id
                vals['path'] = path   
                vals['mrp_bom_line_id'] = self.env['mrp.bom.line'].search([('bom_id','=',temp_production_id.bom_id.id),('product_id','=',rec.product_id.id)],limit=1).id
                
            costing_vals_list.append(vals)

                
            # res.production_id.job_order_id = temp_production_id.job_order_id
            # res.production_id.release_order_id = temp_production_id.release_order_id
            # res.production_id.bom_id = temp_production_id.bom_id

        # Bulk create records in 'manufacturing.costing'
        if costing_vals_list:
            self.env['manufacturing.costing'].create(costing_vals_list)

        return res

    def button_scrap(self):
        self.ensure_one()

        product_ids = []
        # if len(self.production_id._get_children()) == 0:
        product_ids = [self.production_id.product_id.id]
        # else:
        #     product_ids = self.production_id.move_raw_ids.mapped('product_id').ids
        return {
            'name': _('Scrap'),
            'view_mode': 'form',
            'res_model': 'stock.scrap',
            'views': [(self.env.ref('stock.stock_scrap_form_view2').id, 'form')],
            'type': 'ir.actions.act_window',
            'context': {'default_company_id': self.production_id.company_id.id,
                        'default_workorder_id': self.id,
                        'default_production_id': self.production_id.id,
                        'product_ids':product_ids,
            },
            'target': 'new',
        }