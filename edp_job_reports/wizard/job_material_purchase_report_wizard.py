
    
import base64
import io
import re
import xlwt
import math

from odoo import api,fields,models,_ 
from odoo.tools import html_escape,groupby
from odoo.tools.misc import format_date 

COLUMN_HEADER_MAP = {
    "MATERIAL" : 'product_id',
    'QTY': 'qty',
    'SCRAP QTY': 'scrap_qty',
    'PURCHASED' : 'purchased_qty',
    'RECEIVED': 'received_qty',
    '%PERCENTAGE': 'percentage'

}

class JobsPurchaseStatus(models.TransientModel):
    _name= "job.material.purchase.report.wizard"
    _description ="Job Material purchase report"
    job_order_id = fields.Many2one("job.order", string="Job of the report")
    job_order_ids = fields.Many2many("job.order", string="Jobs")
    generate_xls_file = fields.Binary(
        "Generated file",
        help="Technical field used to temporarily hold the generated XLS file before its downloaded."
    )
    def update_material_list_by_po(self,po_id,material_list):
        for order_line in po_id.order_line:
            purchased_qty = 0
            received_qty = 0
            product_id = order_line.product_id.id
            if product_id in material_list:
                allocation_ids = order_line.purchase_quantity_allocation_ids.filtered(lambda l:l.job_order_id.id == self.job_order_id.id)
                if len(allocation_ids)>0:
                    purchased_qty = sum(allocation_ids.mapped('purchase_qty'))
                    received_qty = ((purchased_qty/order_line.product_qty)*(order_line.qty_received))
                material_list[product_id]['purchased_qty'] += purchased_qty
                material_list[product_id]['received_qty'] += received_qty
            # else:
            #     print("This Product is not part of job purchase")            
        
                
    def _write_single_row(self, worksheet, worksheet_row, values):
        percentage_style = xlwt.XFStyle()
        percentage_style.num_format_str = '0.00%'

        for index, field in enumerate(COLUMN_HEADER_MAP.values()):
            if field =='percentage':
                worksheet.write(worksheet_row, index, label=values[field],style=percentage_style)
            else:
                worksheet.write(worksheet_row, index, label=values[field])

    def _write_rows(self, worksheet):
        worksheet_row = 1
        material_list = {}
        
        for product, material_purchase_ids in groupby(self.job_order_id.work_order_report_ids,lambda wid: wid.purchase_component_id.id):
            material_list[product] = {
                'product' : material_purchase_ids[0].purchase_component_id.name,
                'qty' : sum([material_row.po_qty for material_row in material_purchase_ids]),
                'purchased_qty' : 0,
                'received_qty' : 0,
                'scrap_qty': sum([material_row.scrap_qty for material_row in material_purchase_ids])
            }
        
        domain = [('job_order_ids', 'in', self.job_order_id.id),('state','in',['to approve','purchase'])]
        po_ids = self.env['purchase.order'].search(domain)
        if len(po_ids)>0:
            for po_id in po_ids:
                self.update_material_list_by_po(po_id,material_list)
        
        for material_key in material_list:
            material = material_list[material_key]    
            value = {
                'product_id' : material['product'],
                'qty' : material['qty'],
                'scrap_qty' : material['scrap_qty'],
                'purchased_qty':material['purchased_qty'],
                'received_qty' : material['received_qty'],
                'percentage' : material['received_qty']/material['purchased_qty'] if material['purchased_qty']!=0 else 0 
            } 
            self._write_single_row(worksheet, worksheet_row, value)
            worksheet_row += 1
    def action_generate(self):

        file_data = io.BytesIO()
        workbook = xlwt.Workbook(encoding='utf-8')
        for job_order_id in self.job_order_ids:
            worksheet = workbook.add_sheet(job_order_id.name)
            self.job_order_id = job_order_id
            heading_style = xlwt.easyxf("font: bold on;") 
            for index, col_header in enumerate(COLUMN_HEADER_MAP.keys()):
                worksheet.write(0, index, col_header,heading_style)

            self._write_rows(worksheet)

            # Setting the width of the columns
            worksheet.col(0).width = 256 * 30 #MATERIAL
            worksheet.col(1).width = 256 * 8 #QTY
            worksheet.col(2).width = 256 * 16 #SCRAP QTY
            worksheet.col(3).width = 256 * 16 #PURCHASED
            worksheet.col(4).width = 256 * 16 #RECEIVED
            worksheet.col(5).width = 256 * 20 #PERCENTAGE

        workbook.save(file_data)
        file_data.seek(0)
        self.generate_xls_file = base64.b64encode(file_data.read())

        url_action = {
            "type": "ir.actions.act_url",
            "target": "self",
            "url": "/web/content?model=job.material.purchase.report.wizard&download=true&field=generate_xls_file&filename=Jobs_Material_Purchase_Status.xls&id={}".format(self.id),
        }

        return url_action
    
        
        
    