
    
import base64
import io
import re
import xlwt
import math

from odoo import api,fields,models,_ 
from odoo.tools import html_escape
from odoo.tools.misc import format_date 

COLUMN_HEADER_MAP = {
    "JOB#": "job_order_id",
    "PO" : 'po_id',
    'VENDOR': 'vendor_name',
    'QTY' : 'qty',
    'RECEIVED': 'received_qty',
    '%PERCENTAGE': 'percentage'

}

class JobsPurchaseStatus(models.TransientModel):
    _name= "jobs.purchase.status.report.wizard"
    _description ="Job Production Schedule"
    job_ids = fields.Many2many("job.order", string="Joural To Include")
    generate_xls_file = fields.Binary(
        "Generated file",
        help="Technical field used to temporarily hold the generated XLS file before its downloaded."
    )
    def get_receive_info(self,po_id,job_order_id):
        qty = 0
        received_qty = 0
        for order_line in po_id.order_line:
            allocation_ids = order_line.purchase_quantity_allocation_ids.filtered(lambda l:l.job_order_id.id == job_order_id.id)
            if len(allocation_ids)>0:
                allocated_qty = sum(allocation_ids.mapped('purchase_qty'))
                qty += allocated_qty
                received_qty += ((allocated_qty/order_line.product_qty)*(order_line.qty_received))
        
        return {
            'qty':qty,
            'received_qty' : received_qty,
            'percentage' : received_qty/qty if qty!=0 else 0
        }
                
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
        for job in self.job_ids:
            domain = [('job_order_ids', 'in', job.id),('state','in',['to approve','purchase'])]
            po_ids = self.env['purchase.order'].search(domain)
            if len(po_ids)>0:
                for po_id in po_ids:
                    received_info = self.get_receive_info(po_id,job)
                    value = {
                        'job_order_id' : job.name,
                        'po_id': po_id.name,
                        'vendor_name' : po_id.partner_id.name,
                        'qty' : received_info['qty'],
                        'received_qty' : received_info['received_qty'],
                        'percentage' : received_info['percentage']
                    } 
                    self._write_single_row(worksheet, worksheet_row, value)
                    worksheet_row += 1
    def action_generate(self):

        file_data = io.BytesIO()
        workbook = xlwt.Workbook(encoding='utf-8')
        worksheet = workbook.add_sheet('Job Purchase Report')
        heading_style = xlwt.easyxf("font: bold on;") 
        for index, col_header in enumerate(COLUMN_HEADER_MAP.keys()):
            worksheet.write(0, index, col_header,heading_style)
        

        self._write_rows(worksheet)

        # Setting the width of the columns

        worksheet.col(0).width = 256 * 12 #JOB
        worksheet.col(1).width = 256 * 20 #PO
        worksheet.col(2).width = 256 * 28 #VENDOR
        worksheet.col(3).width = 256 * 8 #QTY
        worksheet.col(4).width = 256 * 8 #RECEIVED
        worksheet.col(5).width = 256 * 20 #PERCENTAGE

        workbook.save(file_data)
        file_data.seek(0)
        self.generate_xls_file = base64.b64encode(file_data.read())

        url_action = {
            "type": "ir.actions.act_url",
            "target": "self",
            "url": "/web/content?model=jobs.purchase.status.report.wizard&download=true&field=generate_xls_file&filename=Jobs_Purchase_Status.xls&id={}".format(self.id),
        }

        return url_action
    
    