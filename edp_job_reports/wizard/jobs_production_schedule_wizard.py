import base64
import io
import re
import xlwt
import math

from odoo import api,fields,models,_ 
from odoo.tools import html_escape
from odoo.tools.misc import format_date 

COLUMN_HEADER_MAP = {
    "OPERATION": "operation",
    "CUSTOMER": "customer",
    "PM/SALES": "purchase_manager",
    "PART": "part",
    "JOB#": "job_order_id",
    "HRS": "total_hours",
    "DELIVERY DATE": "delivery_date",
}

class JobsProductionScheudle(models.TransientModel):
    _name= "jobs.production.schedule.wizard"
    _description ="Job Production Schedule"
    job_ids = fields.Many2many("job.order", string="Joural To Include")
    generate_xls_file = fields.Binary(
        "Generated file",
        help="Technical field used to temporarily hold the generated XLS file before its downloaded."
    )

    def _write_single_row(self, worksheet, worksheet_row, values):
        for index, field in enumerate(COLUMN_HEADER_MAP.values()):
            worksheet.write(worksheet_row, index, label=values[field])

    def _write_rows(self, worksheet):
        worksheet_row = 0
        operation_vals_dict = {'OTHER':[],'URETHANE':[]}
        for job in self.job_ids:
            sale_id = job.sale_order_id 
            # CHECK IF IT IS ACTIVE OR NOT
            operation = self.get_operation_name(sale_id)
            values = {
                'operation': operation,
                'customer' : sale_id.partner_id.name,
                'purchase_manager' : sale_id.programer_id.name if sale_id.programer_id else "",
                'part' : sale_id.rack_description,
                'job_order_id' : job.name ,
                'total_hours' : self.get_total_hours(sale_id),
                'delivery_date' : format_date(self.env, sale_id.commitment_date, date_format="MM/dd/yyyy")
            }
            
            key = 'URETHANE' if (('ELASTOMER' in operation) or ('URETHANE' in operation)) else 'OTHER' 
            operation_vals_dict[key].append(values)

        
        for value in operation_vals_dict['OTHER']:
            worksheet_row += 1
            self._write_single_row(worksheet, worksheet_row, value)

        empty_vals = {
                'operation': '',
                'customer' : '',
                'purchase_manager' :  '',
                'part' : '',
                'job_order_id' : '' ,
                'total_hours' : '',
                'delivery_date' : ''
            }
        worksheet_row += 1
        self._write_single_row(worksheet, worksheet_row,empty_vals)
        
        for value in operation_vals_dict['URETHANE']:
            worksheet_row += 1
            self._write_single_row(worksheet, worksheet_row, value)

        worksheet_row += 2 
        heading_style = xlwt.easyxf("font: bold on;") 
        worksheet.write(worksheet_row, 4, 'TOTAL',heading_style)
        worksheet.write(worksheet_row, 5,xlwt.Formula(f'SUM(F2:F{worksheet_row})'))
    def get_operation_name(self,sale_id):

        operation_set = set()
        found_urathane = False
        found_27_PCF = False
        found_30_PCF = False
        found_water_jet = False 
        found_elastomer = False
        found_other = False 
        raw_material = False
        for order_line in sale_id.order_line:
            mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', order_line.product_id.product_tmpl_id.id),
                                              ('sale_order_id', '=', sale_id.id),
                                              ('bom_details', '=', 'engineering')], limit=1, order='kringer_version DESC')
            for operation in mrp_bom.operation_ids:
                if operation.name == 'WATER JET':
                    found_water_jet = True 
                elif operation.name == 'URETHANE':
                    found_urathane = True
                    raw_material = 'URETHANE'
                elif operation.name == 'MOLD BUILD':
                    found_urathane = True
                    raw_material = 'URETHANE'
                else:
                    found_other = True
            
            for operation in mrp_bom.bom_prep_operation_ids:
                if operation.name == 'WATER JET':
                    found_water_jet = True 
                elif operation.name == 'URETHANE':
                    found_urathane = True
                    if operation.mrp_bom_line_id:
                        rm = operation.mrp_bom_line_id.from_component_id.name
                        if '27 PCF' in rm:
                            found_27_PCF = True
                            raw_material = '27 PCF URETHANE'
                        elif '30 PCF' in rm:
                            found_30_PCF = True
                            raw_material = '30 PCF URETHANE' 
                        elif 'Elastomer' in rm:
                            found_elastomer = True
                            break
                        else:
                            raw_material = 'URETHANE'
                elif operation.name == 'MOLD BUILD':
                    found_urathane = True
                else:
                    found_other = True
            if found_elastomer or (found_urathane and found_30_PCF and found_27_PCF) or (found_other and found_water_jet and found_urathane and found_27_PCF and found_30_PCF):
                break
        
        URATHANE = raw_material if raw_material else 'URATHANE'

        if found_elastomer:
            return 'ELASTOMER'
        elif found_urathane:
            if found_27_PCF and found_30_PCF:
                return '27/30 PCF URETHANE'
            elif found_27_PCF:
                return '27 PCF URETHANE'
            elif found_30_PCF:
                return '30 PCF URETHANE'
            else:
                return 'URETHANE' 
        elif found_water_jet:
            if found_other:
                return 'WATERJET/SECONDARY'
            else:
                return 'WATERJET'
        else:
            if found_other:
                return 'SECONDARY'
            else: 
                return 'NO OPS'
            
    def get_total_hours(self,sale_id):

            total_hours = 0
            hours_for_release = 0.0

            for release in sale_id.job_order_id.release_order_ids:

                if release.state == 'cancel':
                    continue

                
                # Search for sale order line based on the product in the release line
                sale_order_line = self.env['sale.order.line'].search([
                    ('product_id', '=', release.product_id.id), 
                ], limit=1) 
                if sale_order_line:
                    # Get the total quantity from the sale order line and the job hours from the sale order line
                    total_quantity = sale_order_line.product_uom_qty
                    total_hours_for_line = sale_order_line.total_job_hours
                    
                    # Calculate the job hours for the release line based on the release quantity
                    release_quantity = release.cu_release_qty
                    if total_quantity > 0 :
                        hours_for_release = (release_quantity / total_quantity) * total_hours_for_line
                    total_hours += hours_for_release

            # Set the total job hours for the job order
            return math.ceil(total_hours)
        # return math.ceil(sum(sale_id.order_line.mapped('total_job_hours')))

    def action_generate(self):

        file_data = io.BytesIO()
        workbook = xlwt.Workbook(encoding='utf-8')
        worksheet = workbook.add_sheet('Production Schedule')
        heading_style = xlwt.easyxf("font: bold on;") 
        for index, col_header in enumerate(COLUMN_HEADER_MAP.keys()):
            worksheet.write(0, index, col_header,heading_style)
        

        self._write_rows(worksheet)

        # Setting the width of the columns

        worksheet.col(0).width = 256 * 36 #OPERATION
        worksheet.col(1).width = 256 * 36 #CUSTOMER
        worksheet.col(2).width = 256 * 16 #PM
        worksheet.col(3).width = 256 * 36 #PART
        worksheet.col(6).width = 256 * 20 #DELIVERY DATE

        workbook.save(file_data)
        file_data.seek(0)
        self.generate_xls_file = base64.b64encode(file_data.read())

        url_action = {
            "type": "ir.actions.act_url",
            "target": "self",
            "url": "/web/content?model=jobs.production.schedule.wizard&download=true&field=generate_xls_file&filename=Production_schedule.xls&id={}".format(self.id),
        }

        return url_action
    
    