import base64
import io
import re
import xlwt
import math


from odoo import api,fields,models,_ 
from odoo.tools import html_escape,groupby
from odoo.tools.misc import format_date 

COLUMN_HEADER_MAP_QUOTE = {
    "CUSTOMER": "customer",
    "#QUOTES": "quotes",
    "CURRENCY": "currency",
    "TOTAL AMOUNT": "amount",
    "TOTAL CAD AMOUNT": "total_amount",
}

COLUMN_HEADER_MAP_SALES = {
    "#SALES": "sales",
    "CURRENCY": "currency",
    "TOTAL AMOUNT": "amount",
    "TOTAL CAD AMOUNT": "total_amount",
}

COLUMN_HEADER_MAP_SUMMARY = {
    "#TOTAL":'total',
    '%CONVERTED':'conversion_percentage'
}



class SalesCustomerReportWizard(models.TransientModel):
    _name= "sales.customer.report.wizard"
    _description = "sale customer report"


    sale_ids = fields.Many2many("sale.order", string="Joural To Include")
    
    generate_xls_file = fields.Binary(
        "Generated file",
        help="Technical field used to temporarily hold the generated XLS file before its downloaded."
    )

    def _write_single_row(self, worksheet, worksheet_row, values,col_header,add_column_index=0):
        
        # currency_style = xlwt.XFStyle()
        # currency_style.num_format_str = "[$$-409]#,##0.00;-[$$-409]#,##0.00"

        currency_symbol = "[$$-409]"
        currency_style = xlwt.XFStyle()
        currency_style.num_format_str = f"{currency_symbol}#,##0.00;-{currency_symbol}#,##0.00"

        percentage_style = xlwt.XFStyle()
        percentage_style.num_format_str = '0.00%'
        
        for index, field in enumerate(col_header.values()):
            if field in  ['total_amount','amount']:
                worksheet.write(worksheet_row, index+add_column_index, label=values[field],style=currency_style)
            elif field == 'conversion_percentage':
                worksheet.write(worksheet_row, index+add_column_index, label=values[field],style=percentage_style)
            else:
                worksheet.write(worksheet_row, index+add_column_index, label=values[field])

    def _write_rows(self, worksheet):
        worksheet_row = 0
        for customer, sale_order_ids in groupby(self.sale_ids,lambda sale_id: sale_id.partner_id):
            
            worksheet_row += 1

            quotes = list(filter(lambda s:s.state in ['draft','sent'],sale_order_ids))
            total_quotes = len(quotes)
            currency = customer.property_purchase_currency_id.name
            amount =  sum([q.amount_total for q in quotes]) if len(quotes)>0 else 0

            quote_value = {
                'customer' : customer.name ,
                'quotes' : total_quotes,
                'currency' : currency ,
                'amount' : amount ,
                'total_amount' :amount if currency=='CAD' else self.calculate_total_amount(quotes)
            }

            sales = list(filter(lambda s:s.state in ['sale','done'],sale_order_ids))

            total_sales = len(sales)
            sales_amount =  sum([s.amount_total for s in sales]) if len(sales)>0 else 0

            sale_value = {
                'sales' : total_sales,
                'currency' : currency ,
                'amount' : sales_amount ,
                'total_amount' :sales_amount if currency=='CAD' else self.calculate_total_amount(sales)
            }

            summary_value = {
                'total' : total_quotes+total_sales ,
                'conversion_percentage' : (total_sales)/(total_sales+total_quotes)
            }
        
            GAP = 1
            add_column_index = 0
            
            self._write_single_row(worksheet,worksheet_row,quote_value,COLUMN_HEADER_MAP_QUOTE,add_column_index)
            
            add_column_index += len(COLUMN_HEADER_MAP_QUOTE.keys()) + GAP
            self._write_single_row(worksheet,worksheet_row,sale_value,COLUMN_HEADER_MAP_SALES,add_column_index)
            
            add_column_index += len(COLUMN_HEADER_MAP_SALES.keys()) + GAP
            self._write_single_row(worksheet,worksheet_row,summary_value,COLUMN_HEADER_MAP_SUMMARY,add_column_index)

        #TOTAL 

        heading_style = xlwt.easyxf("font: bold on;") 
        
        currency_symbol = "[$$-409]"
        currency_style = xlwt.XFStyle()
        currency_style.num_format_str = f"{currency_symbol}#,##0.00;-{currency_symbol}#,##0.00"
        percentage_style = xlwt.XFStyle()
        percentage_style.num_format_str = '0.00%'
        
        worksheet_row += 2 
        worksheet.write(worksheet_row, 0, 'TOTAL',heading_style)
        worksheet.write(worksheet_row,1,xlwt.Formula(f'SUM(B2:B{worksheet_row})'))
        worksheet.write(worksheet_row,4,xlwt.Formula(f'SUM(E2:E{worksheet_row})'),currency_style)
        worksheet.write(worksheet_row,6,xlwt.Formula(f'SUM(G2:G{worksheet_row})'))
        worksheet.write(worksheet_row,9,xlwt.Formula(f'SUM(J2:J{worksheet_row})'),currency_style)
        worksheet.write(worksheet_row,11,xlwt.Formula(f'SUM(L2:L{worksheet_row})'))
        # worksheet.write(worksheet_row,1,xlwt.Formula(f'SUM(L2:L{worksheet_row-1})'))
        worksheet.write(worksheet_row,12, xlwt.Formula(f'G{worksheet_row+1}/L{worksheet_row+1}'),percentage_style)
    def calculate_total_amount(self,sale_ids):
        cad_amount = 0 
        for sale_id in sale_ids:
            cad_amount += self.calculate_single_cad_amount(sale_id)
        return cad_amount 
    
    def calculate_single_cad_amount(self,sale_id):
        cad_amount = 0
        for line in sale_id.order_line:
            if line.order_id.state == 'draft' or line.order_id.state == 'sent':
                mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                                            ('sale_order_id', '=', line.order_id.id)], limit=1)
            else:
                mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                                            ('sale_order_id', '=', line.order_id.id),
                                            ('is_bom_locked', '=', True)], limit=1)
            if mrp_bom:
                cad_quoted_price = mrp_bom.summary_detail_table_ids.filtered(lambda sdid: sdid.summary_detail_type == 'quoted_price').cad_cost
                cad_amount += (line.product_uom_qty*cad_quoted_price)
            else:
                cad_amount += line.price_subtotal
        return cad_amount

    def action_generate(self):

        file_data = io.BytesIO()
        workbook = xlwt.Workbook(encoding='utf-8')
        worksheet = workbook.add_sheet('CUSTOMER REPORT')
        heading_style = xlwt.easyxf("font: bold on;") 

        #QUOTE HEADER
        for index, col_header in enumerate(COLUMN_HEADER_MAP_QUOTE.keys()):
            worksheet.write(0, index, col_header,heading_style)
        
        GAP = 1
        add_column_index = len(COLUMN_HEADER_MAP_QUOTE.keys()) + GAP


        #SALE HEADER
        for index, col_header in enumerate(COLUMN_HEADER_MAP_SALES.keys()):
            worksheet.write(0, index+add_column_index, col_header,heading_style)
        
        add_column_index += len(COLUMN_HEADER_MAP_SALES.keys())  + GAP

        #SUMMARY HEADER
        for index, col_header in enumerate(COLUMN_HEADER_MAP_SUMMARY.keys()):
            worksheet.write(0, index+add_column_index, col_header,heading_style)

        self._write_rows(worksheet)

        # Setting the worksheet width
        worksheet.col(0).width = 256 * 36 #customer
        worksheet.col(2).width = 256 * 10 #currency
        worksheet.col(3).width = 256 * 16 #total amount
        worksheet.col(4).width = 256 * 20 #total cad amount
        worksheet.col(7).width = 256 * 10 #curency
        worksheet.col(8).width = 256 * 16 #total amount
        worksheet.col(9).width = 256 * 20 #total cad amount
        
        workbook.save(file_data)
        file_data.seek(0)
        self.generate_xls_file = base64.b64encode(file_data.read())

        url_action = {
            "type": "ir.actions.act_url",
            "target": "self",
            "url": "/web/content?model=sales.customer.report.wizard&download=true&field=generate_xls_file&filename=Customers_Report.xls&id={}".format(self.id),
        }

        return url_action

        
    