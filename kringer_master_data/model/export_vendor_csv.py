import csv
from os.path import join, dirname, realpath


# Define the input and output file paths
file_customer_path = join(dirname(realpath(__file__)),'kringer_odoo_9_customer.csv')
file_vendor_path = join(dirname(realpath(__file__)),'kringer_odoo_9_vendor.csv')
output_path = join(dirname(realpath(__file__)),'kringer_odoo_9_customer_vendor.csv')

# Read existing data from the customer CSV and store it in a set
existing_data = set()
with open(file_customer_path, 'r') as file1:
    csv_reader = csv.reader(file1)
    next(csv_reader)  # Skip the header row if it has one
    for row in csv_reader:
        # Assuming the first column contains the unique identifier (e.g., ID)
        unique_identifier = row[0]
        existing_data.add(unique_identifier)

# Read the data from the vendor CSV
data_to_add = []
with open(file_vendor_path, 'r') as file2:
    csv_reader = csv.reader(file2)
    next(csv_reader)  # Skip the header row if it has one
    for row in csv_reader:
        # Assuming the first column contains the unique identifier (e.g., ID)
        unique_identifier = row[0]
        # Check if it's not in the existing data before adding it
        if unique_identifier not in existing_data:
            data_to_add.append(row)

# Append the non-duplicate data from the vendor CSV to the customer CSV
with open(file_customer_path, 'a', newline='') as file1:
    csv_writer = csv.writer(file1)
    csv_writer.writerows(data_to_add)