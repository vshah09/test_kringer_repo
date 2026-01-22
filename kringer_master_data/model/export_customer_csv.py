import csv
from os.path import join, dirname, realpath

# c:\Users\jinal.godhani\source\csv_files
print("dirname",dirname(realpath(__file__)))

csv_path = join(dirname(realpath(__file__)),'..\..\..\..\csv_files\\res.partner.csv')
csv_path_existing = join(dirname(realpath(__file__)),'kringer_odoo_9_customer.csv')
# csv_path =  join(dirname(realpath(__file__)),'..\..\..\csv_files\res.partner.csv')

# csv_path = r"c:\users\jinal.godhani\source\repos\kringer_industrial\kringer_master_data\model\res.partner.csv"
# csv_path = r"c:\Users\jinal.godhani\source\csv_files\res.partner.csv"

# csv_path = r"c:\users\jinal.godhani\source\repos\kringer_industrial\kringer_master_data\model\..\..\..\..\csv_files\res.partner.csv"




columns_to_select = ['id', 'name', 'type', 'city','company_type','country_id/id','email','phone','mobile','state_id/id','street','street2','zip','website','comment','supplier']

new_column_names = ['id', 'name', 'type', 'city','company_type','country_id/id','email','phone','mobile','state_id/id','street','street2','zip','website','comment','customer_rank','supplier_rank']


    # Open the input and output CSV files
with open(csv_path_existing,mode='r', encoding='utf-8', newline='') as input_csv_file, \
        open(csv_path, mode='w', encoding='utf-8', newline='') as output_csv_file:

    # Create a CSV reader object for the input file
    csv_reader = csv.DictReader(input_csv_file)

    fieldnames = csv_reader.fieldnames  + ['supplier_rank']


    # Create a CSV writer object for the output file
    csv_writer = csv.DictWriter(output_csv_file, fieldnames=new_column_names)

    # Write the header row to the output CSV file
    csv_writer.writeheader()

    # Iterate over each row in the input CSV file
    for row in csv_reader:
        # Create a new dictionary to store the selected columns
        new_row = {}

        for column in columns_to_select:
            # Copy the selected column to the new dictionary
            if row[column].startswith('__export__.'):
                new_row[column] = row[column][len('__export__.'):]
            else:
                new_row[column] = row[column]

        if new_row['supplier'] == 'FALSE':
            new_row['supplier'] = '1'
        else:
            new_row['supplier'] = '0'
            new_row['supplier_rank'] = '1'

        new_row['customer_rank'] = new_row.pop('supplier')


        if new_row['country_id/id'] == 'res_country_272':
            new_row['country_id/id'] = 'base.us'

        if new_row['country_id/id'] == 'res_country_271':
            new_row['country_id/id'] = 'base.ca'

        if new_row['state_id/id'] == 'res_country_state_154' or new_row['state_id/id'] == 'res_country_state_61':
            new_row['state_id/id'] = 'base.state_ca_on'

        if new_row['state_id/id'] == 'res_country_state_209':
            new_row['state_id/id'] = 'base.state_us_35'
        if new_row['state_id/id'] == 'res_country_state_103':
            new_row['state_id/id'] = 'base.state_mx_nl'
        if new_row['state_id/id'] == 'res_country_state_119':
            new_row['state_id/id'] = 'base.state_ca_qc'
        if new_row['state_id/id'] == 'res_country_state_228':
            new_row['state_id/id'] = 'base.state_cn_JS'
        if new_row['state_id/id'] == 'res_country_state_88':
            new_row['state_id/id'] = 'base.state_mx_pue'




        

        # Write the new row to the output CSV file
        csv_writer.writerow(new_row)
    