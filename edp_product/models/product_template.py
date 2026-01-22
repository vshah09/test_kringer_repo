from odoo import models, fields, api
from datetime import  date
from odoo.tools.float_utils import float_round
from odoo.osv import expression  
import ast
from odoo.tools.misc import format_datetime

import xlsxwriter
from io import BytesIO
import base64
from odoo import models
from markupsafe import Markup





class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # for validation of product

    is_validated = fields.Boolean( default=False, invisible=True )

    validation_status = fields.Char(string="Unvalidated", compute="_compute_validation_status")

    barcode = fields.Char( readonly=True)

    unit_cost_kr = fields.Monetary(string="Unit Cost", compute='_compute_value_unit_cost')
   

    def _compute_value_unit_cost(self):
         for product in self:
            latest_price = 0.0
            latest_date = None

            for rec in product.variant_seller_ids:
                if rec.date_start and (latest_date is None or rec.date_start > latest_date):
                    latest_date = rec.date_start
                    latest_price = rec.price

            # Set unit_cost_kr to the latest price found, or 0.0 if no price was found
            product.unit_cost_kr = latest_price



 
    # @api.model
    # def create(self, vals):
    #     product_id = super(ProductTemplate, self).create(vals)
    #     print("edp_product")
        
    #  # create barcode from product id 
    #     if  not product_id.barcode :

    #          product_id_val = int(product_id)

    #          product_id.barcode = 'PR'+(9-len(str(product_id_val+1)))*'0'+str(product_id_val+1)

       
    #     return product_id
    
    @api.model_create_multi
    def create(self, vals_list):
        product_records = super(ProductTemplate, self).create(vals_list)
        
     # create barcode from product id 
        for product_id in product_records:
            if  not product_id.barcode :

                product_id_val = int(product_id)

                product_id.barcode = 'PR'+(9-len(str(product_id_val+1)))*'0'+str(product_id_val+1)

       
        return product_records

    def write(self, vals):
        for rec in self:
            old_values = {field: rec[field] for field in vals.keys()}
            res = super(ProductTemplate, rec).write(vals)

            rec._log_changes(rec, old_values, vals)

            if not rec.barcode:
                product_id_val = int(rec.id)
                new_barcode = 'PR' + (9 - len(str(product_id_val + 1))) * '0' + str(product_id_val + 1)
                rec.write({'barcode': new_barcode})

        return True  # because you're iterating manually

 
    # this fuction is use for get default data of product
    @api.model
    def default_get(self, default_fields):
        res = super(ProductTemplate, self).default_get(default_fields)
        uom = self.env['uom.uom'].search([('name', '=', 'EACH'),('essex_code', '=', '48')], limit=1)
        if uom.id:
            res.update({
                'uom_id': uom.id
            })
        else:
            res.update({
                'uom_id': self.env.ref('uom.product_uom_unit').id
            })
        return res

# this fuction is use for click of validate and unvalidate button
    @api.depends('is_validated')
    def _compute_validation_status(self):
        for record in self:
            if record.is_validated == True:
                record.validation_status = "Validated"
            else:
                record.validation_status = "Unvalidated"
                
                

#  this function crete entry in chater part
    def toggle_validate(self):
        color = 'red'
        color1 = '#000000'
        for product in self:

            if product.is_validated:
            # If already validated, invalidate it
                 product.is_validated = False
                 color = 'red'
            else:
            # If not validated, validate it
                product.is_validated = True
                color = '#2eb82e'

        
        message_body = Markup(
            f"{self.name} -> "
            f"<span style='color:{color}'><b>{self.validation_status}</b></span> "
            f"by <span style='color:{color1}'><b>{self.env.user.partner_id.name}</b></span>")

        self.message_post(body=message_body)
            
        return True
    @api.onchange('categ_id')
    def _onchange_(self):
        if self.categ_id.type in ['fg', 'sg']:
            self.route_ids = [(4, self.env.ref('stock.route_warehouse0_mto').id), (4, self.env.ref('mrp.route_warehouse0_manufacture').id),(3, self.env.ref('purchase_stock.route_warehouse0_buy').id)]
        if self.categ_id.type in ['fg']:
            self.is_storable = True
            
        pass

    def _log_changes(self, product, old_values,vals):

        for field, old_value in old_values.items():
            
            new_value = product[field]
            old_display_value = self._get_display_value(old_value)
            new_display_value = self._get_display_value(new_value)
            field_string = self._fields[field].string
            color = '#2eb82e'
            color1 = 'red'
            color2 = '#000000'
            if old_display_value != new_display_value:
   
                    message = Markup(f"<span style='color:{color2}'><b>{field_string} -> </b></span> from <span style='color:{color1}'><b>{old_display_value}</b></span> to <span style='color:{color}'><b>{new_display_value}</b></span> changed by <b>{self.env.user.partner_id.name}</b>")

                    self.message_post(body=message)

            if 'prep_operation_ids' in vals:
                    prep_operation_ids = vals['prep_operation_ids']
                    opperation_model = self.env['product.prep.operation']

                    for operation in prep_operation_ids:
                     if operation:
                        

                       
                        if operation[0] == 1:

                                operation_info = opperation_model.browse(operation[1])
                                changes = operation[2]
                                change_messages = []
                                for field, value in changes.items():
                                    field_string = opperation_model._fields[field].string
                                   
                                    change_messages.append(f"{field_string}: {value}")
                                message = Markup(f"Operation Info updated <b>{operation_info.name}: -  {', '.join(change_messages)}</b>")
                                self.message_post(body=message)
                        else:
                            continue

            if 'supplier_taxes_id' in vals:
                tax_command = vals['supplier_taxes_id'][0]
                if tax_command[0] == 6:
                    tax_ids = tax_command[2]
                    tax_names = ', '.join(self.env['account.tax'].browse(tax_ids).mapped('name'))
                    # Post the message to all affected records
                    self.message_post(
                        body="Vendor Taxes updated to: {}".format(tax_names),
                        message_type='notification'
                    )
                   
                      
            if 'seller_ids' in vals:
                
                
                supplierinfo_ids = vals['seller_ids']

                old_supplier_info_ids = old_values['seller_ids']
                
                supplierinfo_model = self.env['product.supplierinfo']

                for operation in supplierinfo_ids:
                    
                  if operation:
                    

                    if operation[0] == 0:
                        supplierinfo_data = operation[2]
                        partner = self.env['res.partner'].browse(supplierinfo_data['partner_id'])
                        date_start = supplierinfo_data.get('date_start') or date.today().strftime('%Y-%m-%d')
                        message = Markup(f"New Supplier added: {partner.name} with <b>price : {supplierinfo_data['price']} , {date_start}</b>")
                        self.message_post(body=message)
                    elif operation[0] == 1:

                            supplierinfo = supplierinfo_model.browse(operation[1])
                            changes = operation[2]
                            change_messages = []
                            if 'price' in changes:
                                for field, value in changes.items():
                                    field_string = supplierinfo_model._fields[field].string
                                    if field == 'price':
                                        change_messages.append(f"<b>{field_string}: {value} , {supplierinfo['date_start']}</b>")
                        
                                       
                            for field, value in changes.items():
                                    field_string = supplierinfo_model._fields[field].string
                                    if field == 'currency_id':
                                        currency = self.env['res.currency'].browse(value)
                                        change_messages.append(f"<b>{field_string}: {currency.name}</b>")
                                
                            if change_messages:
                                    message = Markup(f"Supplier Info updated {supplierinfo.partner_id.name}: - {', '.join(change_messages)}")
                                    self.message_post(body=message)


                

    def _get_display_value(self, value):
        """Helper method to get the display value of a field."""
        if isinstance(value, models.Model):
             display_name = value._compute_display_name()
             return display_name[0][1] if display_name else ''
        else:
            return str(value)
               



class ProductProduct(models.Model):
    _inherit = 'product.product'

    unit_cost_kr = fields.Monetary(string="Unit Cost", compute='_compute_value_unit_cost',store=True)
    total_cost_kr = fields.Monetary(string="Total value", compute='_compute_value_unit_cost',store=True)

 
    @api.model
    def create(self, vals):
        
 

        old_values = {field: self[field] for field in vals.keys()}
        res = super(ProductProduct, self).create(vals)
      
        
       
     
        return res


    

    
    def write(self, vals):
        # Call the superclass write method to update the record
        
        
 

        old_values = {field: self[field] for field in vals.keys()}
        res = super(ProductProduct, self).write(vals)
 
        self._log_changes(self, old_values,vals)
       
        
        return res
    def _compute_quantities(self):
         res = super(ProductProduct, self)._compute_quantities()

         for rec in self:

            if rec.qty_available < 0.0:
                rounding = rec.uom_id.rounding

                rec.qty_available = 0.0
                rec.virtual_available = float_round(
                rec.qty_available + rec.incoming_qty - rec.outgoing_qty,
                precision_rounding=rounding) 
                
         return res


        

    def _log_changes(self, product, old_values,vals):
        for field, old_value in old_values.items():
            new_value = product[field]
            old_display_value = self._get_display_value(old_value)
            new_display_value = self._get_display_value(new_value)
            field_string = self._fields[field].string
            color = '#2eb82e'
            color1 = 'red'
            color2 = '#000000'


        
            if old_display_value != new_display_value:
   
                    message = Markup(f"<span style='color:{color2}'><b>{field_string} -> </b></span> from <span style='color:{color1}'><b>{old_display_value}</b></span> to <span style='color:{color}'><b>{new_display_value}</b></span> changed by <b>{self.env.user.partner_id.name}</b>")

                    self.message_post(body=message)
            if 'prep_operation_ids' in vals:
                    prep_operation_ids = vals['prep_operation_ids']
                    opperation_model = self.env['product.prep.operation']

                    for operation in prep_operation_ids:
                     if operation:
                        

                       
                        if operation[0] == 1:

                                operation_info = opperation_model.browse(operation[1])
                                changes = operation[2]
                                change_messages = []
                                for field, value in changes.items():
                                    field_string = opperation_model._fields[field].string
                                   
                                    change_messages.append(f"{field_string}: {value}")
                                message = Markup(f"Operation Info updated <b>{operation_info.name}: -  {', '.join(change_messages)}</b>")
                                self.message_post(body=message)
                                
                                self.product_tmpl_id.message_post(body=message)
                        else:
                            continue


            if 'seller_ids' in vals:
                
                supplierinfo_ids = vals['seller_ids']

                old_supplier_info_ids = old_values['seller_ids']
                
                supplierinfo_model = self.env['product.supplierinfo']

                for operation in supplierinfo_ids:
                    
                  if operation:
                    

                    if operation[0] == 0:
                        supplierinfo_data = operation[2]
                        partner = self.env['res.partner'].browse(supplierinfo_data['partner_id'])
                        date_start = supplierinfo_data.get('date_start') or date.today().strftime('%Y-%m-%d')
                        message = Markup(f"New Supplier added: {partner.name} with <b>price : {supplierinfo_data['price']} , {date_start}</b>")
                        self.message_post(body=message)
                    elif operation[0] == 1:

                            supplierinfo = supplierinfo_model.browse(operation[1])
                            changes = operation[2]
                            change_messages = []
                            if 'price' in changes:
                                for field, value in changes.items():
                                    field_string = supplierinfo_model._fields[field].string
                                    if field == 'price':
                                        change_messages.append(f"<b>{field_string}: {value} , {supplierinfo['date_start']}</b>")
                        
                                       
                            for field, value in changes.items():
                                    field_string = supplierinfo_model._fields[field].string
                                    if field == 'currency_id':
                                        currency = self.env['res.currency'].browse(value)
                                        change_messages.append(f"<b>{field_string}: {currency.name}</b>")
                                
                            if change_messages:
                                    message = Markup(f"Supplier Info updated {supplierinfo.partner_id.name}: - {', '.join(change_messages)}")
                                    self.message_post(body=message)
                                    self.product_tmpl_id.message_post(body=message)
                           
                    
    def _get_display_value(self, value):
        """Helper method to get the display value of a field."""
        if isinstance(value, models.Model):
             display_name = value._compute_display_name()
             return display_name[0][1] if display_name else ''
        else:
            return str(value)
    

    


    # @api.depends('seller_ids')
    # @api.depends_context('partner_id')
    def _compute_value_unit_cost(self):
         for product in self:
            latest_price = 0.0
            latest_date = None

            for rec in product.variant_seller_ids:
                if rec.date_start and (latest_date is None or rec.date_start > latest_date):
                    latest_date = rec.date_start
                    latest_price = rec.price
                    if rec.currency_id == self.env['res.currency'].search([('name', '=', 'USD')]):
                        latest_price = latest_price / rec.currency_id.rate
                    

            # Set unit_cost_kr to the latest price found, or 0.0 if no price was found
            product.unit_cost_kr = latest_price

            product.total_cost_kr = product.unit_cost_kr * product.qty_available
            
            
class StockQuantityHistory(models.TransientModel):
    _inherit = 'stock.quantity.history'
    generate_xls_file = fields.Binary(
        "Generated file",
        help="Technical field used to temporarily hold the generated XLS file before its downloaded."
    )
    
  
    


   
    
    def open_at_date(self):
        active_model = self.env.context.get('active_model')
        if active_model == 'stock.valuation.layer':
            # Retrieve the base action
            action = self.env["ir.actions.actions"]._for_xml_id("stock_account.stock_valuation_layer_action")
            
            # Set a custom domain
            action['domain'] = [
                ('create_date', '<=', self.inventory_datetime),
                ('product_id.active', '=', True),
                ('product_id.type', '=', 'consu'),
                ('product_id.is_storable', '=', True),
                ('product_id.categ_id.name', '=', 'Raw Material')
            ]
            
            # Add default filters in the context
            context = action.get('context', {}) and ast.literal_eval(action['context'])
            context.update({
                'group_by': 'product_id'       # Group by "Product" by default
                })
        
            # Assign the updated context to the action
            action['context'] = context
                # Set a custom display name
            action['display_name'] = format_datetime(self.env, self.inventory_datetime)
            
            # return self.generate_excel_report()
        
        

        return super(StockQuantityHistory, self).open_at_date()
    
    def open_at_date2(self):
        active_model = self.env.context.get('active_model')
        if active_model == 'stock.valuation.layer':
            # Retrieve the base action
            action = self.env["ir.actions.actions"]._for_xml_id("stock_account.stock_valuation_layer_action")
            
            # Set a custom domain
            action['domain'] = [
                ('create_date', '<=', self.inventory_datetime),
                ('product_id.active', '=', True),
                ('product_id.type', '=', 'consu'),
                ('product_id.is_storable', '=', True),
                ('product_id.categ_id.name', '=', 'Raw Material')
            ]
            
            # Add default filters in the context
            context = action.get('context', {}) and ast.literal_eval(action['context'])
            context.update({
                'group_by': 'product_id'       # Group by "Product" by default
                })
        
            # Assign the updated context to the action
            action['context'] = context
                # Set a custom display name
            action['display_name'] = format_datetime(self.env, self.inventory_datetime)
            
            return self.generate_excel_report()
        
        

    
    
    
    
    def generate_excel_report(self):
        # Define the query to get the necessary data
        stock_valuation_layers = self.env['stock.valuation.layer'].search([
            ('product_id.type', '=', 'consu'),
            ('product_id.is_storable', '=', True),
            ('product_id.active', '=', True),
            ('product_id.categ_id.name', '=', 'Raw Material'),
            ('create_date', '<=', self.inventory_datetime)
        ])
        
        # Create a dictionary to store the grouped data (sum of quantities and total cost per product)
        grouped_data = {}
        
        # Group data by product_id and calculate the sum of quantity and total_cost_kr
        for record in stock_valuation_layers:
            product = record.product_id
            if product.id not in grouped_data:
                grouped_data[product.id] = {
                    'product_name': product.name,
                    'category_name': product.categ_id.name,
                    'total_quantity': 0,
                    'total_cost': 0.0
                }
            
            # Add the quantity and total cost for the current product
            grouped_data[product.id]['total_quantity'] += record.quantity
            grouped_data[product.id]['total_cost'] += record.total_cost_kr

        # Create a BytesIO buffer to store the Excel data
        output = BytesIO()
        
        # Create an Excel workbook and worksheet using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Stock Valuation")
        
        
                # Define bold format for headers
        merge_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'bold': True})

        bold_format = workbook.add_format({'bold': True})

            # Define currency format for numeric values
        currency_format = workbook.add_format({'num_format': '$#,##0.00'})
        qty_format = workbook.add_format({'num_format': '#,##0.0'})

            # Define percentage format for job_cost_variance
        date_format = workbook.add_format({'num_format': 'mm/dd/yyyy hh:mm:ss'})
        formatted_date = self.inventory_datetime.strftime('%m/%d/%Y %H:%M:%S')

        
        worksheet.merge_range(0, 0, 0, 3, formatted_date, merge_format)


            

            # Write headers
        headers = ['Product', 'Quantity On Hand', 'Total Cost']
        for col, header in enumerate(headers):
                worksheet.write(1, col, header,bold_format)

        
       
        row = 3
        total_quantity_sum = 0
        total_cost_sum = 0.0
        
        # Loop through the grouped data and add rows for each product with positive quantity
        for product_id, data in grouped_data.items():
            if data['total_quantity'] > 0:
                worksheet.write(row, 0, data['product_name'])
                worksheet.write(row, 1, data['total_quantity'],qty_format)
                worksheet.write(row, 2, data['total_cost'],currency_format)
              
                
                # Add to the totals
                total_quantity_sum += data['total_quantity']
                total_cost_sum += data['total_cost']
                
                row += 1

        # Add the total row at the bottom
        worksheet.write(row, 0, "Total",bold_format)
        worksheet.write(row, 1, total_quantity_sum,qty_format)
        worksheet.write(row, 2, total_cost_sum,currency_format)
        
        # Close the workbook and retrieve the Excel data
        workbook.close()
        output.seek(0)
        
        self.generate_xls_file = base64.b64encode(output.read())

        url_action = {
                    "type": "ir.actions.act_url",
                    "target": "self",
                    "url": "/web/content?model=stock.quantity.history&download=true&field=generate_xls_file&filename=valuation.xlsx&id={}".format(self.id),
                }
       


    
        return url_action

    

class StockValuationLayer(models.Model):
    """Stock Valuation Layer"""

    _inherit = 'stock.valuation.layer'
    
    unit_cost_kr = fields.Monetary(string="Unit Cost",related='product_id.unit_cost_kr' )
    total_cost_kr = fields.Monetary(string="Total Value",  compute='_compute_value_Total_cost',store=True )
   
    
    
    
    @api.depends('unit_cost_kr')
    def _compute_value_Total_cost(self):
        for record in self:
                record.total_cost_kr = record.unit_cost_kr * record.quantity
    
    




   
             
    