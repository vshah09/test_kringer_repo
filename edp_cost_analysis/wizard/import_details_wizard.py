from odoo import api,fields,models,_ 
from odoo.tools import html_escape

class AddImportDetailsWizard(models.TransientModel):
    _inherit= "import.details.wizard"
    _description ="This will be used to inehrit parent method and add functionality to copy the task to purchase quantity allocation"

    def action_add_exiting_components(self):
        #po_line = self.env['purchase.order.line'].browse(self.env.context.get('active_id'))    
        po_line = self.env.context.get('order_id')
        
        all_products = {}
        for order_line in self.env['purchase.order.line'].search([('order_id','=',po_line)]):
            all_products[order_line.product_id.id] = order_line 
        for line in self.copy_line_ids:
            if line.select_components==True:
                
                purchase_order_line_id = 0
                if line.product_id.id not in all_products:
                    vals={
                        'order_id':po_line,
                        'product_id':line.product_id.id,
                        'name':line.product_id.name,
                        'product_qty':max(1,line.product_qty),
                        'product_uom': line.product_uom_id.id,
                        'price_unit':0,
                        'display_type':False,
                        'copied_from_bom':True,
                        'product_length' : line.bom_length,
                        'product_width': line.bom_width
                    }    
                    #po_line.order_line.append((0,0,vals))
                    
                    purchase_order_line_id = self.env['purchase.order.line'].create(vals)
                    all_products[line.product_id.id] = purchase_order_line_id
                else:
                    purchase_order_line_id = all_products[line.product_id.id]
                    purchase_order_line_id.product_qty += max(1,line.product_qty)
                    

                total_qty = line.product_qty
                temp_state = self.env['purchase.order'].browse(po_line).state


                all_allocations = {}
                for allocation in self.env['purchase.quantity.allocation'].search([('purchase_order_line_id','=',purchase_order_line_id.id)]):
                    all_allocations[allocation.work_order_report_id.id] = allocation
                for release_order_id in  self.release_order_ids:
                    # purchase_qty = min(total_qty,release_order_id.engi_release_qty*line.mrp_bom_line_id.unit_quantity)
                    purchase_qty = total_qty
                    work_order_report = self.env['work.order.report'].search([('job_order_id','=',release_order_id.job_order_id.id),('detail_no','=',line.detail_no),('release_order_id','=',release_order_id.id),('purchase_component_id','=',line.product_id.id)],limit=1)
                    if work_order_report.id not in all_allocations:
                        vals={
                            'job_order_id':self.job_order_id.id,
                            'release_order_id':release_order_id.id,
                            'work_order_report_id':work_order_report.id,
                            'purchase_order_line_id' : purchase_order_line_id.id,
                            'purchase_qty' : purchase_qty
                        }
                        allocation = self.env['purchase.quantity.allocation'].create(vals)
                        all_allocations[allocation.work_order_report_id.id] = allocation
                    else:
                        all_allocations[work_order_report.id].purchase_qty += total_qty
                    # total_qty -= purchase_qty 
                    # print(total_qty)
                    # if total_qty==0:
                    #     break
                
        return {'type': 'ir.actions.act_window_close'}