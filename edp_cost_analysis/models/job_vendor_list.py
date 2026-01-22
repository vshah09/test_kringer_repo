    
from odoo import models, fields, api, _
from collections import defaultdict 
from odoo.tools import groupby

class JobVendorList(models.Model):
    _name = 'job.vendor.list'
    _description = "job vendor list"


    vendor = fields.Many2one('res.partner')
    job_order_id =  fields.Many2one('job.order')

    vendor_selection = fields.Selection([
        ('default', 'Default Vendors'),
        ('external', 'External Vendors'),
        ('changed', 'Changed BOM Vendors')],
        string='Vendor Selection',
        default='default',
    )

    po_count = fields.Integer(
        string='po_count',
        compute='_compute_po_count'
    )
    
    def _compute_po_count(self):
        for rec in self:
            rec.po_count = len(self.env['purchase.order'].search([('job_order_ids', 'in', rec.job_order_id.id),('partner_id','=',rec.vendor.id)]))

    def create_purchase_order(self):

        default_partner_id = self.vendor.id 
        default_order_line =[(5,0,0)]

        allocation_dict = defaultdict(list)
        for purchase_component_id,material_ids in groupby(self.job_order_id.work_order_report_ids.filtered(lambda l: l.partner_id.id==default_partner_id ), lambda blid: blid.purchase_component_id):
            purchase_qty = 0 
            for material_id in material_ids:
                to_purchase_qty = material_id.po_qty + material_id.scrap_qty - material_id.total_po_qty
                if to_purchase_qty <= 0:
                    continue
                allocation_vals = {
                                'job_order_id':self.job_order_id.id,
                                'release_order_id':material_id.release_order_id.id,
                                'work_order_report_id':material_id.id,
                                'purchase_qty' : to_purchase_qty
                            }
                purchase_qty += to_purchase_qty
                allocation_dict[material_id.purchase_component_id.id].append(allocation_vals)

            purchase_line_vals = {
                'product_id':purchase_component_id.id,
                'name':purchase_component_id.name,
                'product_qty':purchase_qty,
                'product_uom': material_ids[0].mrp_bom_line_id.product_uom_id.id,
                'price_unit':1,
                'display_type':False
            }
            default_order_line += [(0,0,purchase_line_vals)]
            

        
        return {
            'type': 'ir.actions.act_window',
            'name': _ ('Request For Quotation'),
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'target':'current',
            'views': [
                (False, 'form'),
            ],
            'context' : {
                'default_partner_id': default_partner_id,
                'default_order_line':default_order_line,
                'allocation_dict' : allocation_dict
            }
        }    
    

    def action_view_purchase_order(self):
        # ids = self.env['purchase.order'].search([('')])
        
        view_mode = 'list,form' if self.po_count > 1 else 'form'
        po_ids = self.env['purchase.order'].search([('job_order_ids', 'in', self.job_order_id.id),('partner_id','=',self.vendor.id)])
        res_id = po_ids.ids[0] if len(po_ids)>0 else False
        
        action = {
            'domain': [('job_order_ids', 'in', self.job_order_id.id),('partner_id','=',self.vendor.id)],
            'name': 'Purchase Order',
            'view_mode': view_mode,
            'res_model': 'purchase.order',
            'res_id' : res_id,
            'type': 'ir.actions.act_window',
        }
        return action