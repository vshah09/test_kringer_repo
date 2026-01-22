import csv
from os.path import join, dirname, realpath




csv_path = join(dirname(realpath(__file__)),'res.users.csv')

csv_path_existing = join(dirname(realpath(__file__)),'kringer_odoo_9_users.csv')


columns_to_select = ['id', 'name','login']

new_column_names = ['id', 'name','login']

new_addrows = [
    {'id':'hr_user_dhara', 'name':'Dhara Patel', 'login':'dpatel1@kringerind.com'},
    {'id':'hr_user_jinal', 'name':'Jinal Godhani', 'login':'jgodhani11@kringerind.com'},
    {'id':'hr_user_randy', 'name':'Randy Friesen', 'login':'Friesenr1@essexweld.com'},
    {'id':'hr_user_jeremy', 'name':'Jeremy Friesen', 'login':'Friesenj1@essexweld.com'},
    {'id':'hr_user_vitrag', 'name':'Vitrag Shah', 'login':'vshah1@kringerind.com'},
    {'id':'hr_user_john', 'name':'John Friesen', 'login':'jfriesen1@essexweld.com'}
]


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

        for column in columns_to_select:
            # Copy the selected column to the new dictionary
            if row[column].startswith('__export__.'):
                new_row[column] = row[column][len('__export__.'):]
            else:
                new_row[column] = row[column]

        # Rename the 'notes' column to 'reference'
       

        # Write the new row to the output CSV file
        csv_writer.writerow(new_row)

    # for row in new_addrows:
    #     csv_writer.writerow(row)

        
        
    