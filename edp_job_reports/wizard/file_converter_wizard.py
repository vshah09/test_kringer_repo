from odoo import models, fields
import xlrd
import xlsxwriter
import tempfile
from datetime import datetime, timedelta
import re
import base64


def excel_date_to_datetime(excel_date):
    return (datetime(1899, 12, 30) + timedelta(days=excel_date)).date()

class FileconverterWizard(models.TransientModel):
    _name = 'file.converter.wizard'
    _description = "file.converter.wizard"


    file = fields.Binary('File')
    file_name = fields.Char('File Name')


    def transform_and_download(self):
        # Load the input file from the binary field
        input_file = base64.b64decode(self.file)

        # Create a temporary file for the input Excel file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_input_file:
            input_excel_path = tmp_input_file.name
            tmp_input_file.write(input_file)
        
        # Read the Excel file
        workbook = xlrd.open_workbook(input_excel_path)
        sheet = workbook.sheet_by_index(0)

        # Read the headers from the first row
        headers = [sheet.cell_value(0, col_idx).strip() for col_idx in range(sheet.ncols)]
  

        transformed_data = []
        for row_idx in range(1, sheet.nrows):  # Skip the header row
            row = sheet.row(row_idx)

            if row[headers.index('Description')].value:

              date_value = excel_date_to_datetime(row[headers.index('Description')].value)




           

             # Check if critical columns are empty and skip the row if they are
            if not row[headers.index('G/L Account Distribution')].value.strip():
                continue

             # Check if the reference field contains "payroll" and skip the row if it does
            if "payroll" in row[headers.index('Trans.')].value.lower():
                reference_value = ''
               
            else:

                reference_value = row[headers.index('Trans.')].value

                if reference_value != '':

                  prev_reference_value = reference_value

                # Extract the specific part of the reference value

            
              # Extract the 6-digit employee ID from the reference field
            match = re.search(r'\b\d{6}\b', prev_reference_value)
            extracted_reference = match.group(0) if match else ''
            extracted_reference_int = int(extracted_reference) if extracted_reference else 0 
            # Search for the employee in the Odoo database

            employee = self.env['hr.employee'].search([('employee_id_custom', '=', str(extracted_reference_int))], limit=1)

            partner_name = employee.user_partner_id.name if employee else ''

            journal = ''



            if reference_value != '':

                date_value = str(date_value)

                journal = 'Miscellaneous Operations'
                partner_name = partner_name

                if row[5].value == '11120':

                    row[5].value = '11105'
                    row[6].value = 'Outstanding Payments'


            else:
                date_value = ''

                partner_name = partner_name


            

            transformed_row = {
                'Number': '',
                'Reference': reference_value,
                'Date': str(date_value),
                'Journal': journal,
                'Journal Items/Account': f"{row[5].value} {row[6].value}",
                'Journal Items/Partner': partner_name,
                'Journal Items/Label': partner_name +'-'+ row[headers.index('G/L Account Distribution')].value,
                'Journal Items/Debit': row[headers.index('Debit')].value,
                'Journal Items/Credit': row[headers.index('Credit')].value
            }
            transformed_data.append(transformed_row)

        # Create a temporary file for the output Excel file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_output_file:
            output_excel_path = tmp_output_file.name

        # Write the transformed data to a new Excel file using xlsxwriter
        output_workbook = xlsxwriter.Workbook(output_excel_path)
        output_sheet = output_workbook.add_worksheet()
        header_format = output_workbook.add_format({'bold': True})

        # Write the header row
        headers = [
            'Number', 'Reference', 'Date', 'Journal',
            'Journal Items/Account', 'Journal Items/Partner',
            'Journal Items/Label', 'Journal Items/Debit',
            'Journal Items/Credit'
        ]
        for col_idx, header in enumerate(headers):
            output_sheet.write(0, col_idx, header,header_format)

        # Write the data rows
        for row_idx, row_data in enumerate(transformed_data, start=1):
            output_sheet.write(row_idx, 0, row_data['Number'])
            output_sheet.write(row_idx, 1, row_data['Reference'])
            output_sheet.write(row_idx, 2, row_data['Date'])
            output_sheet.write(row_idx, 3, row_data['Journal'])
            output_sheet.write(row_idx, 4, row_data['Journal Items/Account'])
            output_sheet.write(row_idx, 5, row_data['Journal Items/Partner'])
            output_sheet.write(row_idx, 6, row_data['Journal Items/Label'])
            output_sheet.write(row_idx, 7, row_data['Journal Items/Debit'])
            output_sheet.write(row_idx, 8, row_data['Journal Items/Credit'])

        output_workbook.close()

        # Encode the output file for downloading
        with open(output_excel_path, 'rb') as f:
            file_data = f.read()
        
        self.file = base64.b64encode(file_data)
        self.file_name = 'odoo_compatible_journal_entry.xlsx'
        
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/file.converter.wizard/%s/file/%s?download=true' % (self.id, self.file_name),
            'target': 'self',
        }
