from odoo import models, fields, api , _
import io
import xlsxwriter
import base64

# this model is used for break down of built quantity in manufacture order

class BuiltQuantityReport(models.Model):
    _name = 'built.qty.report'
    _description = 'Built Quantity Report'
    _order = "timeStamp DESC"

    production_id = fields.Many2one('mrp.production','Manufacture Order')
    product_id = fields.Many2one('product.product','Product',related='production_id.product_id',store=True)
    release_order_id = fields.Many2one('release.order','Release Order',related='production_id.release_order_id',store=True)
    release_qty = fields.Integer('Product Release Qty',related='release_order_id.engi_release_qty') 
    job_order_id = fields.Many2one('job.order','Job Order',related='production_id.job_order_id',store=True)
    job_order_id = fields.Many2one('job.order','Job Order',related='production_id.job_order_id',store=True)
    built_qty = fields.Integer('Built Qty')
    scrap_qty = fields.Float(
        string='Scrap Qty',
            compute='_compute_field_scrap_qty')
    employee_id = fields.Many2one('hr.employee', 'Employee')
    employee_shift  = fields.Many2one('resource.calendar', 'Working Hours', related='employee_id.resource_calendar_id',store=True)
    timeStamp = fields.Datetime(string='Built Date Time')
    backorder_sequence = fields.Integer("Backorder Sequence", related='production_id.backorder_sequence',store=True)
    generate_xls_file = fields.Binary(
        "Generated file",
        help="Technical field used to temporarily hold the generated XLS file before its downloaded."
    )


    @api.depends('scrap_qty','production_id')
    def _compute_field_scrap_qty(self):
            for record in self:
                qty = 0.0
                record.scrap_qty = qty
                
                for scrap in record.production_id.scrap_ids:
                        if scrap.product_id.id == record.production_id.product_id.id:
                             qty += scrap.scrap_qty
                             record.scrap_qty = qty 


    def generate_excel_built_qtuantity_report(self):
        selected_records = self.env['built.qty.report'].browse(self.env.context.get('active_ids', []))

        for record in selected_records:
            

            output = io.BytesIO()
            workbook = xlsxwriter.Workbook(output)
            worksheet = workbook.add_worksheet('Job Costing Report')

        
   

                # Define bold format for headers
            bold_format = workbook.add_format({'bold': True})

            # Define currency format for numeric values
            currency_format = workbook.add_format({'num_format': '$#,##0.00'})

            # Define percentage format for job_cost_variance
            percent_format = workbook.add_format({'num_format': '0.00%'})
            date_format = workbook.add_format({'num_format': 'mm/dd/yyyy hh:mm:ss'})

            

            # Write headers
            headers = ['Employee', 'Shift', 'Job Order', 'Release Order','Manufacture Order','Product','Built Qty','Scrap Qty','Built Date time']
            for col, header in enumerate(headers):
                worksheet.write(0, col, header,bold_format)

            # Write data for each selected record


            row = 1
            for record in selected_records:

                worksheet.write(row, 0, record.employee_id.name)
                worksheet.write(row, 1, record.employee_shift.name)
                worksheet.write(row, 2, record.job_order_id.name)
                worksheet.write(row, 3, record.release_order_id.description)
                worksheet.write(row, 4, record.production_id.name)
                worksheet.write(row, 5, record.product_id.name)
                worksheet.write(row, 6, record.built_qty)
                worksheet.write(row, 7, record.scrap_qty)
                worksheet.write(row, 8, record.timeStamp,date_format)
    
                row += 1
            # Add total row
            total_row = row
            worksheet.write(total_row, 0, '', bold_format)
            worksheet.write(total_row+1, 0, 'Total', bold_format)
            for col in range(6, 8):  # Assuming actual_job_cost, estimated_job_cost, job_revenue, and job_cost_variance are in columns 5 to 8
                cell_range = xlsxwriter.utility.xl_range(1, col, total_row - 1, col)
                worksheet.write_formula(total_row+1, col, f'=SUM({cell_range})')
                 # Write an empty string to retain the formula but apply bold formatting


            workbook.close()
            output.seek(0)
            record.generate_xls_file = base64.b64encode(output.read())

            url_action = {
                    "type": "ir.actions.act_url",
                    "target": "self",

                    "url": "/web/content?model=built.qty.report&download=true&field=generate_xls_file&filename=built_quantity_report.xlsx&id={}".format(record.id),
                }

        return url_action
        
        
        
        

    
    







    


