import csv
from os.path import join, dirname, realpath




csv_path = join(dirname(realpath(__file__)),'product.template.csv')

csv_path_existing = join(dirname(realpath(__file__)),'kringer_odoo_9_product.csv')


columns_to_select = ['id', 'name','stock_length','stock_width','notes','uom_id/id','weight','image','formula_id/id']

new_column_names = ['id', 'name','material_prefix' ,'thickness','length','width','description','detailed_type','barcode','uom_id/id','uom_po_id/id','weight','image_1920','formula_type_id/id']

# Function to split the name and extract prefix, thickness, length, width, and description
def split_name(name):
    
    parts = name.split(':')



    if len(parts) != 2:
        return None

    prefix = parts[0]

    dimensions = parts[1].split('X')

    if len(dimensions) != 3:
        return None
    desc = parts[1].split('-')
    description = ''
    if  len(desc) == 2:
        description = desc[1]

    thickness = dimensions[0]
    length = dimensions[1]
    widtharr = dimensions[2].split('-')
    width = ""
    if len(widtharr) == 2:
        width = widtharr[0]
    else :
        return None        

    


    if not (prefix or thickness or length or width or description):
        return None

    try:
        thickness_float = float(thickness.strip())
        length_float = float(length.strip())
        width_float = float(width.strip())
    except ValueError:
        return None

    


    return prefix, thickness_float, length_float, width_float, description


# Function to generate an incrementing barcode sequence with a prefix and a fixed length
def generate_incrementing_barcode_sequence(prefix, length, start_number, row_count):
    barcode_sequence = []
    for number in range(start_number, start_number + row_count):
        barcode = prefix + str(number).zfill(length)
        barcode_sequence.append(barcode)
    return barcode_sequence


    # Open the input and output CSV files
with open(csv_path_existing,mode='r', encoding='utf-8', newline='') as input_csv_file, \
        open(csv_path, mode='w', encoding='utf-8', newline='') as output_csv_file:

    # Create a CSV reader object for the input file
    csv_reader = csv.DictReader(input_csv_file)
    fieldnames = csv_reader.fieldnames + ['detailed_type'] + ['barcode']  + ['thickness'] + ['material_prefix'] + ['uom_po_id/id']

    # Create a CSV writer object for the output file
    csv_writer = csv.DictWriter(output_csv_file, fieldnames=new_column_names)

    # Write the header row to the output CSV file
    csv_writer.writeheader()
    # Count the number of rows in the input CSV file
    row_count = sum(1 for row in csv_reader)

    # Reset the file pointer to the beginning of the input CSV file
    input_csv_file.seek(0)

    # Skip the header row in the input CSV file
    next(csv_reader)

    # Generate an incrementing barcode sequence with prefix 'PR', length 9,
    # and start number based on the last count
    barcode_sequence = generate_incrementing_barcode_sequence('PR', 9, 1, row_count)

    count = 0


    # Iterate over each row in the input CSV file
    for index, row in enumerate(csv_reader):
        # Create a new dictionary to store the selected columns
        new_row = {}

        for column in columns_to_select:
            # Copy the selected column to the new dictionary


          

            if row[column].startswith('__export__.') or row[column].startswith('ews_sale_mrp.'):
                if row[column].startswith('ews_sale_mrp.'): 
                 new_value = 'kringer_master_data.' + row[column][len('ews_sale_mrp.'):]
                else:
                    new_value = 'kringer_master_data.' + row[column][len('__export__.'):] 

                new_row[column] = new_value
            else:
                new_row[column] = row[column]

                

           

        # Rename the 'notes' column to 'reference'
        new_row['description'] = new_row.pop('notes')
        new_row['length'] = new_row.pop('stock_length')
        new_row['width'] = new_row.pop('stock_width')
        new_row['image_1920'] = new_row.pop('image')
        new_row['formula_type_id/id'] = new_row.pop('formula_id/id')
        
        new_row['detailed_type'] = 'Storable Product'


        # Split the name and extract the values
        name = new_row['name']
        
        split_values = split_name(name)

      

        if split_values is not None:
            # If the name matches the specified format, assign the extracted values to the corresponding columns
            prefix, thickness, length, width, description = split_values
            new_row['material_prefix'] = prefix
            new_row['thickness'] = thickness
            new_row['length'] = length
            new_row['width'] = width
            new_row['description'] = description
            count += 1
            
        else:
            # If the name doesn't match the format, preserve the original value
            new_row['name'] = name
            new_row['material_prefix'] = ''
            new_row['thickness'] = 0.0
            new_row['length'] = 0.0
            new_row['width'] = 0.0
            new_row['description'] = ''

         # Assign the corresponding barcode from the sequence
        new_row['barcode'] = barcode_sequence[index]
        new_row['uom_po_id/id'] = new_row['uom_id/id']

           

        # Write the new row to the output CSV file
        csv_writer.writerow(new_row)
    