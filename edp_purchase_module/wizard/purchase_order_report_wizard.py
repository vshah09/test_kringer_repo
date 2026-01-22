import base64
import io
import re
import xlwt
import math
import requests
import datetime
from odoo import api,fields,models,_ 
from odoo.tools import html_escape,groupby
from odoo.tools.misc import format_date 

COLUMN_HEADER_MAP_QUOTE = {
    "VENDOR": "vendor",
    "#QUOTES": "quotes",
    "CURRENCY": "currency",
    "TOTAL AMOUNT": "amount",
    "TOTAL CAD AMOUNT": "total_amount",
}

COLUMN_HEADER_MAP_CONFIRMED = {
    "PO": "confirmed",
    "CURRENCY": "currency",
    "TOTAL AMOUNT": "amount",
    "TOTAL CAD AMOUNT": "total_amount",
}

COLUMN_HEADER_MAP_SUMMARY = {
    "#TOTAL":'total',
    '%CONVERTED':'conversion_percentage'
}
exchange_rate_data = {}


class PurchaseOrderReportWizard(models.TransientModel):
    _name= "purchase.order.report.wizard"
    _description = "purchase order report"


    po_ids = fields.Many2many("purchase.order", string="Joural To Include")
    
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
        sorted_po_ids = sorted(self.po_ids, key=lambda po: po.partner_id.name)
        for vendor, po_ids in groupby(sorted_po_ids,lambda po_id: po_id.partner_id ):
            
            worksheet_row += 1

            quotes = list(filter(lambda po:po.state in ['draft','sent'],po_ids))
            total_quotes = len(quotes)
            currency = vendor.property_purchase_currency_id.name
            amount =  sum([q.amount_total for q in quotes]) if len(quotes)>0 else 0

            quote_value = {
                'vendor' : vendor.name ,
                'quotes' : total_quotes,
                'currency' : currency ,
                'amount' : amount ,
                'total_amount' :amount if currency=='CAD' else self.calculate_total_amount(quotes)
            }

            confirmed = list(filter(lambda po:po.state in ['to approve','purchase'],po_ids))

            total_confirmed = len(confirmed)
            confirmed_amount =  sum([s.amount_total for s in confirmed]) if len(confirmed)>0 else 0

            purchase_value = {
                'confirmed' : total_confirmed,
                'currency' : currency ,
                'amount' : confirmed_amount ,
                'total_amount' :confirmed_amount if currency=='CAD' else self.calculate_total_amount(confirmed)
            }
            if total_confirmed==0 and total_quotes==0:
                worksheet_row -= 1
                continue

            summary_value = {
                'total' : total_quotes+total_confirmed ,
                'conversion_percentage' : (total_confirmed)/(total_confirmed+total_quotes)
            }
        
            GAP = 1
            add_column_index = 0
            
            self._write_single_row(worksheet,worksheet_row,quote_value,COLUMN_HEADER_MAP_QUOTE,add_column_index)
            
            add_column_index += len(COLUMN_HEADER_MAP_QUOTE.keys()) + GAP
            self._write_single_row(worksheet,worksheet_row,purchase_value,COLUMN_HEADER_MAP_CONFIRMED,add_column_index)
            
            add_column_index += len(COLUMN_HEADER_MAP_CONFIRMED.keys()) + GAP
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
    def calculate_total_amount(self,po_ids):
        cad_amount = 0 
        for po_id in po_ids:
            cad_amount += self.calculate_single_cad_amount(po_id)
        return cad_amount 
    
    def calculate_single_cad_amount(self,po_id):
        if po_id.state in ['draft','sent']:
            return self.get_exchnaged_amount(str(po_id.create_date.date()),po_id.currency_id.name,po_id.amount_total)
        if po_id.state in ['to approve','purchase']:
            return self.get_exchnaged_amount(str(po_id.date_approve.date()),po_id.currency_id.name,po_id.amount_total)
        
    def get_exchnaged_amount(self,date_str,currency,amount_total):
        if date_str == str(fields.date.today()):
            yesterday = (fields.date.today()-datetime.timedelta(days=1))
            date_str = fields.Date.to_string(yesterday)

        if date_str in exchange_rate_data:
            return exchange_rate_data[date_str][currency]*amount_total
        else:
            date = fields.Date.from_string(date_str)
            # -5 day window 
            go_back = 1
            for i in range(5):
                previous_date = (date-datetime.timedelta(days=go_back))
                previous_date_str = fields.Date.to_string(previous_date)
                if previous_date_str in exchange_rate_data:
                    date_str = previous_date_str 
                    break 
                go_back +=1

            return exchange_rate_data[date_str][currency]*amount_total

    def FETCH_EXCHANGE_RATE_DATA(self):
        dates = self.po_ids.mapped('create_date')
        start_date = str(min(dates).date())
        end_date = str(fields.date.today())

        request_url = 'https://www.bankofcanada.ca/valet/observations/group/FX_RATES_DAILY/json?start_date={}&end_date={}&order_dir=asc'.format(start_date,end_date)
        response = requests.get(request_url, timeout=30)
        if not 'application/json' in response.headers.get('Content-Type', ''):
            raise ValueError('Fetching exchange rate got failed')
        data = response.json()

        for date in data['observations']:
            exchange_rate_data[date['d']] = {
                'USD' : float(date['FXUSDCAD']['v']),
                'CAD' : 1,
                'MXN' : float(date['FXMXNCAD']['v'])
            }
    
    def action_generate(self):

        file_data = io.BytesIO()
        workbook = xlwt.Workbook(encoding='utf-8')
        worksheet = workbook.add_sheet('VENDOR REPORT')
        heading_style = xlwt.easyxf("font: bold on;") 
        
        # get the data 

        self.FETCH_EXCHANGE_RATE_DATA()
        #QUOTE HEADER
        for index, col_header in enumerate(COLUMN_HEADER_MAP_QUOTE.keys()):
            worksheet.write(0, index, col_header,heading_style)
        
        GAP = 1
        add_column_index = len(COLUMN_HEADER_MAP_QUOTE.keys()) + GAP


        #SALE HEADER
        for index, col_header in enumerate(COLUMN_HEADER_MAP_CONFIRMED.keys()):
            worksheet.write(0, index+add_column_index, col_header,heading_style)
        
        add_column_index += len(COLUMN_HEADER_MAP_CONFIRMED.keys())  + GAP

        #SUMMARY HEADER
        for index, col_header in enumerate(COLUMN_HEADER_MAP_SUMMARY.keys()):
            worksheet.write(0, index+add_column_index, col_header,heading_style)

        self._write_rows(worksheet)

        # Setting the worksheet width
        worksheet.col(0).width = 256 * 36 #vendor
        worksheet.col(2).width = 256 * 12 #currency
        worksheet.col(3).width = 256 * 16 #total amount
        worksheet.col(4).width = 256 * 20 #total cad amount
        worksheet.col(6).width = 256 * 10 #confrmed
        worksheet.col(7).width = 256 * 12 #curency
        worksheet.col(8).width = 256 * 16 #total amount
        worksheet.col(9).width = 256 * 20 #total cad amount
        worksheet.col(9).width = 256 * 16 #converted
        
        workbook.save(file_data)
        file_data.seek(0)
        self.generate_xls_file = base64.b64encode(file_data.read())

        url_action = {
            "type": "ir.actions.act_url",
            "target": "self",
            "url": "/web/content?model=purchase.order.report.wizard&download=true&field=generate_xls_file&filename=Vendors_Report.xls&id={}".format(self.id),
        }

        return url_action

        
    