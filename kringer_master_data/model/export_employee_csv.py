import csv
from datetime import datetime
import base64
from os.path import join, dirname, realpath
import os
import stat






csv_path = join(dirname(realpath(__file__)),'hr.employee.csv')

csv_path_existing = join(dirname(realpath(__file__)),'kringer_odoo_9_employee.csv')


columns_to_select = ['id', 'first_name', 'last_name','supervisor_id/id','birthday','department_id/id','emp_id','gender','personal_email','sinid','work_email','job_id/id','notes','image_small']

new_column_names = ['id', 'name','parent_id/id','birthday','department_id/id','employee_id','gender','private_email','sinid','work_email','job_id/id','notes','hourly_cost','image_1920']


    # Open the input and output CSV files
with open(csv_path_existing,mode='r', encoding='utf-8', newline='') as input_csv_file, \
        open(csv_path, mode='w', encoding='utf-8', newline='') as output_csv_file:

    # Create a CSV reader object for the input file
    csv_reader = csv.DictReader(input_csv_file)

    fieldnames = csv_reader.fieldnames + ['hourly_cost']

    # Create a CSV writer object for the output file
    csv_writer = csv.DictWriter(output_csv_file, fieldnames=new_column_names)


    # Write the header row to the output CSV file
    csv_writer.writeheader()
    

    # Iterate over each row in the input CSV file
    for row in csv_reader:
        # Create a new dictionary to store the selected columns
        date_str = row['birthday']
       
        
            
        if date_str:
            date_obj = datetime.strptime(date_str, '%m/%d/%Y')

        # Format the datetime object as a string with leading zeros
            formatted_date_str = date_obj.strftime('%Y-%m-%d')

        # Update the row with the formatted date string
            row['birthday'] = formatted_date_str
       

        image_url = row['image_small']
    
        script_path = os.path.abspath(__file__)
        parent_dir = os.path.dirname(script_path)
        image_path = os.path.join(parent_dir,  'employee_images', image_url)

        if image_url:
                
                try:
                    with open(image_path, 'rb') as file:
                        image_data = file.read()
                        base64_data = base64.b64encode(image_data).decode('utf-8')
                        row['image_small'] = base64_data
                except IOError:

                    # Handle file not found or access denied errors
                    pass
       


             
        
        new_row = {}
         # Iterate over each column to select
        for column in columns_to_select:
            # Copy the selected column to the new dictionary
            if row[column].startswith('__export__.'):
                 new_value = 'kringer_master_data.' + row[column][len('__export__.'):]
                 new_row[column] = new_value
            else:
                new_row[column] = row[column]

            


        
                
            
                
               
            

       
       

        new_row['name'] = new_row.pop('first_name')
        new_row['image_1920'] = new_row.pop('image_small')
        new_row['private_email'] = new_row.pop('personal_email')
        new_row['parent_id/id'] = new_row.pop('supervisor_id/id')
        new_row['employee_id'] = new_row.pop('emp_id')

        

        
        


        # Write the new row to the output CSV file

        new_value = new_row['name'] +' '+ row['last_name']
        new_row['name'] = new_value
        new_row['hourly_cost'] = '22'
        
        
        del new_row['last_name']
       
        csv_writer.writerow(new_row)
        


    