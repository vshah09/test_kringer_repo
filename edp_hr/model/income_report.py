from odoo import models, fields, api
from datetime import datetime, date


import io
import xlsxwriter
import base64
from odoo import models, fields, api
from datetime import date

class IncomeReport(models.TransientModel):
    _name = 'income.report'
    _description = 'Income and Expense Report'

    month = fields.Selection([
        ('1', 'January'), ('2', 'February'), ('3', 'March'),
        ('4', 'April'), ('5', 'May'), ('6', 'June'),
        ('7', 'July'), ('8', 'August'), ('9', 'September'),
        ('10', 'October'), ('11', 'November'), ('12', 'December')],
        string="Month", required=True, default=lambda self: str(fields.Date.today().month),
    
    ) 
    year = fields.Selection(
        [(str(year), str(year)) for year in range(1990, 2050)],  # 2020-2030 range of years
        string='Year', default=lambda self: str(fields.Date.today().year),
    )

    state = fields.Selection(
        selection=[
            ('all', 'All'),
            ('draft', 'Draft'),
            ('posted', 'Posted'),
        ],
        string='Status',
        default='all',
    )
   

    def action_generate_report(self):
        month = int(self.month)
        year = int(self.year)

        # Date calculations
        start_date_month, end_date_month = self._get_month_date_range(year, month)
        quarter_start_date = self._get_quarter_start_date(year, month)
        year_start_date = date(year, 1, 1)
        income_totals = {}

        # Grouped data
        income_grouped_data = self._get_grouped_data('income', start_date_month, end_date_month, quarter_start_date, year_start_date,income_totals,self.state)

        income_totals = {
        'mtd': sum(data['mtd'] for data in income_grouped_data.values()),
        'qtd': sum(data['qtd'] for data in income_grouped_data.values()),
        'ytd': sum(data['ytd'] for data in income_grouped_data.values()),
        }
        expense_grouped_data = self._get_grouped_data('expense', start_date_month, end_date_month, quarter_start_date, year_start_date,income_totals,self.state)
        cost_of_good_grouped_data = self._get_grouped_data('expense_direct_cost', start_date_month, end_date_month, quarter_start_date, year_start_date,income_totals,self.state)
        other_income_data = self._get_grouped_data('income_other', start_date_month, end_date_month, quarter_start_date, year_start_date,income_totals,self.state)
        depreciation_data = self._get_grouped_data('expense_depreciation', start_date_month, end_date_month, quarter_start_date, year_start_date,income_totals,self.state)
        

        # Generate and download Excel
        return self._generate_excel_report(income_grouped_data, expense_grouped_data,cost_of_good_grouped_data,other_income_data,depreciation_data)

    def _get_month_date_range(self, year, month):
        """Calculate the start and end dates for the selected month."""
        start_date = date(year, month, 1)
        next_month = month + 1 if month < 12 else 1
        next_year = year if month < 12 else year + 1
        end_date = date(next_year, next_month, 1)
        return start_date, end_date

    def _get_quarter_start_date(self, year, month):
        """Get the start date of the quarter for the selected month."""
        if month in [1, 2, 3]:  # Q1
            return date(year, 1, 1)
        elif month in [4, 5, 6]:  # Q2
            return date(year, 4, 1)
        elif month in [7, 8, 9]:  # Q3
            return date(year, 7, 1)
        elif month in [10, 11, 12]:  # Q4
            return date(year, 10, 1)
        return date(year, 1, 1)

    def _get_grouped_data(self, internal_group, start_date_month, end_date_month, quarter_start_date, year_start_date,total_income,state):
        """Group data by account for income or expense accounts."""
        grouped_data = {}
        if state == 'all':
         move_lines = self.env['account.move.line'].search([('account_id.account_type', '=', internal_group)])
        elif state == 'draft':
         move_lines = self.env['account.move.line'].search([('account_id.account_type', '=', internal_group),('parent_state', '=', 'draft')])
        elif state == 'posted':
            move_lines = self.env['account.move.line'].search([('account_id.account_type', '=', internal_group),('parent_state', '=', 'posted')])
        else:
            move_lines = self.env['account.move.line'].search([('account_id.account_type', '=', internal_group)])

        total_mtd = 0
        total_qtd = 0
        total_ytd = 0

        
        for line in move_lines:
            account = line.account_id
            if account not in grouped_data:
                grouped_data[account] = {'account': account.name, 'mtd': 0, 'qtd': 0, 'ytd': 0}

            if start_date_month <= line.date < end_date_month:
                if internal_group in {'expense_direct_cost','expense'} :
                  grouped_data[account]['mtd'] += line.debit - line.credit 
                  total_mtd += line.debit
                else:
                    grouped_data[account]['mtd'] += line.credit - line.debit
                    total_mtd += line.credit


            if quarter_start_date <= line.date < end_date_month:
                if internal_group in {'expense_direct_cost','expense'} :
                    grouped_data[account]['qtd'] += line.debit - line.credit 
                    total_qtd += line.debit
                else:
                    grouped_data[account]['qtd'] += line.credit - line.debit
                    total_qtd += line.credit


            if year_start_date <= line.date < end_date_month:
                if internal_group in {'expense_direct_cost','expense'} :
                    grouped_data[account]['ytd'] += line.debit - line.credit 
                    total_ytd += line.debit
                else:
                    grouped_data[account]['ytd'] += line.credit - line.debit
                    total_ytd += line.credit


            # Add Sales Percentage to each account

        if internal_group in {'income'} :
            for account, data in grouped_data.items():
                data['mtd_sales_percentage'] = (data['mtd'] / total_mtd) * 100 if total_mtd else 0
                data['qtd_sales_percentage'] = (data['qtd'] / total_qtd) * 100 if total_qtd else 0
                data['ytd_sales_percentage'] = (data['ytd'] / total_ytd) * 100 if total_ytd else 0
        else : 
            for account, data in grouped_data.items():
                data['mtd_sales_percentage'] = (data['mtd'] / total_income['mtd']) * 100 if total_income and total_income['mtd'] else 0
                data['qtd_sales_percentage'] = (data['qtd'] / total_income['qtd']) * 100 if total_income and total_income['qtd'] else 0
                data['ytd_sales_percentage'] = (data['ytd'] / total_income['ytd']) * 100 if total_income and total_income['ytd'] else 0



       
       

        return grouped_data

    def _generate_excel_report(self, income_grouped_data, expense_grouped_data ,cost_of_good_grouped_data,other_income_data,depreciation_data):
        """Generate the Excel report with income and expense data."""
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Income Statement Report')

        # Add headers
        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
        header_format = workbook.add_format({'bold': True, 'bg_color': '#D3D3D3'})
        percent_format = workbook.add_format({'num_format': '0.0 %'})  # This formats the number as percentage with two decimal places
        currency_format = workbook.add_format({'num_format': '$#,##0.00'})
        currency_simple_format = workbook.add_format({'num_format': '#,##0.00'})

        headers = ['Account Name', 'MONTH-TO-DATE','sales(%)','QUARTER-TO-DATE','sales(%)', 'YEAR-TO-DATE','sales(%)']

       # Write Income Section
        row = self._write_section(sheet, 'Operating Income', income_grouped_data, headers, title_format, header_format, 0, percent_format,currency_format,currency_simple_format)

        # Add a gap before the Expense section
        gap = 3
        cost_of_revenue_start_row = row + gap  # Start the Expense section after Income

        # Write Expense Section
        row = self._write_section(sheet, 'Cost of Revenue',cost_of_good_grouped_data , headers, title_format, header_format, cost_of_revenue_start_row, percent_format,currency_format,currency_simple_format)


        # Add a row for Gross Profit Calculation
        gross_profit_start_row = row + 1

        # Calculate Gross Profit (Income - Cost of Revenue)
        gross_profit_mtd = sum(account['mtd'] for account in income_grouped_data.values()) - sum(account['mtd'] for account in cost_of_good_grouped_data.values())
        gross_profit_qtd = sum(account['qtd'] for account in income_grouped_data.values()) - sum(account['qtd'] for account in cost_of_good_grouped_data.values())
        gross_profit_ytd = sum(account['ytd'] for account in income_grouped_data.values()) - sum(account['ytd'] for account in cost_of_good_grouped_data.values())

         # Calculate Gross Profit (Income - Cost of Revenue)
        gross_profit_mtdp = sum(account['mtd_sales_percentage'] for account in income_grouped_data.values()) - sum(account['mtd_sales_percentage'] for account in cost_of_good_grouped_data.values())
        gross_profit_qtdp = sum(account['qtd_sales_percentage'] for account in income_grouped_data.values()) - sum(account['qtd_sales_percentage'] for account in cost_of_good_grouped_data.values())
        gross_profit_ytdp = sum(account['ytd_sales_percentage'] for account in income_grouped_data.values()) - sum(account['ytd_sales_percentage'] for account in cost_of_good_grouped_data.values())

        # Write Gross Profit Row
        sheet.write(gross_profit_start_row, 0, 'GROSS PROFIT', header_format)     # Title for the row
        sheet.write(gross_profit_start_row, 1, gross_profit_mtd,currency_format)  # Month to date
        sheet.write(gross_profit_start_row, 2, gross_profit_mtdp/100,percent_format)  
        sheet.write(gross_profit_start_row, 3, gross_profit_qtd,currency_format)  # Quarter to date
        sheet.write(gross_profit_start_row, 4, gross_profit_qtdp/100,percent_format)  
        sheet.write(gross_profit_start_row, 5, gross_profit_ytd,currency_format)  # Year to date
        sheet.write(gross_profit_start_row, 6, gross_profit_ytdp/100,percent_format) 


         # Add a gap before the Expense section
       
        other_income_start_row = row + gap  # Start the Expense section after Income

        # Write Expense Section
        row = self._write_section(sheet, 'Other Income',other_income_data , headers, title_format, header_format, other_income_start_row, percent_format,currency_format,currency_simple_format)


         # Add a row for Gross Profit Calculation
        total_income_start_row = row + 1

        # Calculate Gross Profit (Income - Cost of Revenue)
        total_income_mtd = sum(account['mtd'] for account in income_grouped_data.values()) + sum(account['mtd'] for account in other_income_data.values())
        total_income_qtd = sum(account['qtd'] for account in income_grouped_data.values()) + sum(account['qtd'] for account in other_income_data.values())
        total_income_ytd = sum(account['ytd'] for account in income_grouped_data.values()) + sum(account['ytd'] for account in other_income_data.values())

        # Write Gross Profit Row
        sheet.write(total_income_start_row, 0, 'Total Income', header_format)  # Title for the row
        sheet.write(total_income_start_row, 1, total_income_mtd,currency_format)  # Month to date
        sheet.write(total_income_start_row, 3, total_income_qtd,currency_format)  # Quarter to date
        sheet.write(total_income_start_row, 5, total_income_ytd,currency_format)  # Year to date


        # Add a gap before the Cost of Revenue section
       
        expense_start_row = row + gap  # Start the Cost of Revenue section after Expense

        # Write Cost of Revenue Section
        row = self._write_section(sheet, 'Expenses', expense_grouped_data, headers, title_format, header_format, expense_start_row, percent_format,currency_format,currency_simple_format)

        net_profit_start_row = row + 1

        # depreciation_start_row = row + gap  # Start the Cost of Revenue section after Expense

        # # Write Cost of Revenue Section
        # self._write_section(sheet, 'Depreciation', depreciation_data, headers, title_format, header_format, depreciation_start_row, percent_format,currency_format,currency_simple_format)


         # Calculate Gross Profit (Income - Cost of Revenue)
        net_profit_mtd = sum(account['mtd'] for account in income_grouped_data.values()) + sum(account['mtd'] for account in other_income_data.values()) - sum(account['mtd'] for account in cost_of_good_grouped_data.values())- sum(account['mtd'] for account in expense_grouped_data.values())
        net_profit_mtd_p = sum(account['mtd_sales_percentage'] for account in income_grouped_data.values()) + sum(account['mtd_sales_percentage'] for account in other_income_data.values()) - sum(account['mtd_sales_percentage'] for account in cost_of_good_grouped_data.values())- sum(account['mtd_sales_percentage'] for account in expense_grouped_data.values())

        net_profit_qtd = sum(account['qtd'] for account in income_grouped_data.values()) + sum(account['qtd'] for account in other_income_data.values()) - sum(account['qtd'] for account in cost_of_good_grouped_data.values()) - sum(account['qtd'] for account in expense_grouped_data.values())
        net_profit_qtd_p = sum(account['qtd_sales_percentage'] for account in income_grouped_data.values()) + sum(account['qtd_sales_percentage'] for account in other_income_data.values()) - sum(account['qtd_sales_percentage'] for account in cost_of_good_grouped_data.values()) - sum(account['qtd_sales_percentage'] for account in expense_grouped_data.values())


        net_profit_ytd = sum(account['ytd'] for account in income_grouped_data.values()) + sum(account['ytd'] for account in other_income_data.values()) - sum(account['ytd'] for account in cost_of_good_grouped_data.values()) - sum(account['ytd'] for account in expense_grouped_data.values())
        net_profit_ytd_p = sum(account['ytd_sales_percentage'] for account in income_grouped_data.values()) + sum(account['ytd_sales_percentage'] for account in other_income_data.values()) - sum(account['ytd_sales_percentage'] for account in cost_of_good_grouped_data.values()) - sum(account['ytd_sales_percentage'] for account in expense_grouped_data.values())


        # Write Gross Profit Row
        sheet.write(net_profit_start_row, 0, 'Net Profit', header_format)  # Title for the row
        sheet.write(net_profit_start_row, 1, net_profit_mtd,currency_format)  # Month to date
        sheet.write(net_profit_start_row, 2, net_profit_mtd_p/100,percent_format)  

        sheet.write(net_profit_start_row, 3, net_profit_qtd,currency_format)  # Quarter to date
        sheet.write(net_profit_start_row, 4, net_profit_qtd_p/100,percent_format)  
        sheet.write(net_profit_start_row, 5, net_profit_ytd,currency_format)  # Year to date
        sheet.write(net_profit_start_row, 6, net_profit_ytd_p/100,percent_format)  

        workbook.close()
        output.seek(0)

        # Save as attachment
        attachment = self.env['ir.attachment'].create({
            'name': f'Income_Statement_Report_{self.year}_{self.month}.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': 'income.report',
            'res_id': self.id,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def _write_section(self, sheet, title, data, headers, title_format, header_format, start_row,percent_format,currency_format,currency_simple_format):
        """Write a section of the report."""
        sheet.merge_range(start_row, 0, start_row, len(headers) - 1, title, title_format)
        for col, header in enumerate(headers):
            sheet.write(start_row + 1, col, header, header_format)

         # Initialize totals
        total_mtd = 0
        total_qtd = 0
        total_ytd = 0
        total_mtd_sales_percentage = 0
        total_qtd_sales_percentage = 0
        total_ytd_sales_percentage = 0
        total_count = len(data)  # Count of accounts in the section


        row = start_row + 2
        for account_data in data.values():
            sheet.write(row, 0, account_data['account'])
            sheet.write(row, 1, account_data['mtd'],currency_simple_format)
            sheet.write(row, 2, account_data['mtd_sales_percentage']/100,percent_format)
            sheet.write(row, 3, account_data['qtd'],currency_simple_format)
            sheet.write(row, 4, account_data['qtd_sales_percentage']/100,percent_format)
            sheet.write(row, 5, account_data['ytd'],currency_simple_format)
            sheet.write(row, 6, account_data['ytd_sales_percentage']/100,percent_format)


            # Add values to totals
            total_mtd += account_data['mtd']
            total_qtd += account_data['qtd']
            total_ytd += account_data['ytd']
            total_mtd_sales_percentage += account_data['mtd_sales_percentage']
            total_qtd_sales_percentage += account_data['qtd_sales_percentage']
            total_ytd_sales_percentage += account_data['ytd_sales_percentage']
            row += 1


             # Write total row
            sheet.write(row, 0, 'Total '+title, header_format)
            sheet.write(row, 1, total_mtd,currency_format)
            sheet.write(row, 2, total_mtd_sales_percentage/100, percent_format)  # Average percentage
            sheet.write(row, 3, total_qtd,currency_format)
            sheet.write(row, 4, total_qtd_sales_percentage/100, percent_format)  # Average percentage
            sheet.write(row, 5, total_ytd,currency_format)
            sheet.write(row, 6, total_ytd_sales_percentage/100, percent_format)  # Average percentage


        return row + 2 