import csv
from os.path import join, dirname, realpath




csv_path = join(dirname(realpath(__file__)),'hr.department.csv')

csv_path_existing = join(dirname(realpath(__file__)),'kringer_odoo_9_department.csv')


columns_to_select = ['id', 'name']

new_column_names = ['id', 'name']


    # Open the input and output CSV files
with open(csv_path_existing,mode='r', encoding='utf-8', newline='') as input_csv_file, \
        open(csv_path, mode='w', encoding='utf-8', newline='') as output_csv_file:

    # Create a CSV reader object for the input file
    csv_reader = csv.DictReader(input_csv_file)

    # Create a CSV writer object for the output file
    csv_writer = csv.DictWriter(output_csv_file, fieldnames=new_column_names)

    # Write the header row to the output CSV file
    csv_writer.writeheader()

    # Iterate over each row in the input CSV file
    for row in csv_reader:
        # Create a new dictionary to store the selected columns
        new_row = {}


        # Iterate over each column to select
        for column in columns_to_select:
            # Copy the selected column to the new dictionary
            if row[column].startswith('__export__.'):
               new_value  = row[column][len('__export__.'):]
               new_value.replace('__export__.', 'kringer_master_data.')
               new_row[column] = new_value
            else:
                new_row[column] = row[column]
               

        
      
        
        

        # Write the new row to the output CSV file
        csv_writer.writerow(new_row)
    