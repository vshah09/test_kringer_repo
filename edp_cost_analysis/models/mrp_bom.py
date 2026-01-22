from odoo import models, fields, api, _
import math
class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'

    def write(self,vals):
        res = super(MrpBomLine, self).write(vals)
        
        for rec in self:
            if rec.bom_id.sale_order_id.job_order_id and rec.bom_id.bom_details=='engineering':
                if ('unit_quantity' in vals) or ('total_pieces' in vals) or ('bom_length' in vals) or ('bom_width' in vals) or ('product_qty' in vals):
                    lines = rec.bom_id.sale_order_id.job_order_id.work_order_report_ids.filtered(lambda l:l.mrp_bom_line_id.id == rec.id)
                    for line in lines:
                        if line.release_order_id:
                            po_qty = math.ceil(100*rec.unit_quantity*line.release_order_id.engi_release_qty)/100
                            line.write({
                                'po_qty' : math.ceil(po_qty/max(1, rec.yield_value)) if rec.material_type!='raw_material' else po_qty
                            })

                if 'from_component_id' in vals:

                    lines = rec.bom_id.sale_order_id.job_order_id.work_order_report_ids.filtered(lambda l:l.mrp_bom_line_id.id == rec.id)
                    for line in lines:
                        if line.release_order_id and line.release_order_id.state == 'purchasing':

                            
                            line.write({
                                'purchase_component_id' : rec.from_component_id
                            })


                            purchase_quantity_ids = self.env['purchase.quantity.allocation'].search([('work_order_report_id','=',line.id)])

                            if purchase_quantity_ids:
                                purchase_quantity_ids.unlink()
                            else:
                                print("No records found to unlink.")
                    
                
        return res 


class MrpBom(models.Model):
    _inherit = 'mrp.bom'

    def complete_revision_button(self):
        for rec in self:
            rec.is_bom_locked = True,
            rec.is_complete_revision_btn = True
            rec.is_start_revision_btn = False

            #  rec.sale_order_id.job_order_id
            vendor_dict = {}
            for bom_line_id in rec.bom_line_ids:
                purchase_component_id = bom_line_id.product_id if bom_line_id.material_type == 'raw_material' else bom_line_id.from_component_id 
                vendor_dict[purchase_component_id.id] = bom_line_id.partner_id.id 

            material_purchase_ids = self.env['work.order.report'].search([('job_order_id','=',rec.sale_order_id.job_order_id.id),('purchase_component_id','in',list(vendor_dict.keys()))])

            for material_purchase_id in material_purchase_ids:
                material_purchase_id.update({
                    'partner_id' : vendor_dict[material_purchase_id.purchase_component_id.id]
                })

            # update the vendor information whenever we have change in vendor information.
            rec.sale_order_id.job_order_id.creat_initial_vendor_list_bom_based()


    def write(self,vals):
        res = super(MrpBom, self).write(vals)
        
        for rec in self:
            if rec.sale_order_id.job_order_id and rec.bom_details=='engineering':
                if 'product_qty' in vals:
                 for rec_mrp_line in rec.bom_line_ids:
                    lines = rec.sale_order_id.job_order_id.work_order_report_ids.filtered(lambda l:l.mrp_bom_line_id.id == rec_mrp_line.id)

                    for line in lines:
                        if line.release_order_id:
                            po_qty = math.ceil(100*rec_mrp_line.unit_quantity*line.release_order_id.engi_release_qty)/100

                            line.write({
                                'po_qty' : math.ceil(po_qty/max(1, rec_mrp_line.yield_value)) if rec_mrp_line.material_type!='raw_material' else po_qty
                            })

                
        return res 