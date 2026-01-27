from odoo import api,fields,models,_ 
import json
from odoo.exceptions import UserError
from ftplib import FTP
import os

class PrintBarcodeWizard(models.TransientModel):
    _name= "print.product.shipping.label.wizard"
    _description ="This will create a wizard which will help user to select printer to do the job"

    stock_picking_id = fields.Many2one('stock.picking',string="Stock Picking")
    job_order_id = fields.Many2one(related='stock_picking_id.job_order_id')
    
    delivery_partner_id = fields.Many2one(related='stock_picking_id.partner_id')
    printer_id = fields.Many2one('barcode.printer.list','Printer',domain="[('activated','=',True)]")
    
    select_all = fields.Boolean(string="Select All", default=False,readonly=False, required=False)
    copy_line_ids = fields.One2many('print.product.shipping.label.wizard.lines', 'print_barcode_wizard_id')

    label_qty = fields.Integer('Number of Labels',default=1)
    json_dumps_dict = fields.Char(string="Dict")
    @api.onchange('label_qty')
    def onchange_label_qty(self):
        for rec in self:
            for line in rec.copy_line_ids:
                line.label_qty = rec.label_qty
                
                
    @api.onchange('stock_picking_id')
    def onchange_pallet_name(self):
        for rec in self:
            lines = [(5, 0, 0)]  # Clear existing lines

            po_number_map = {}
            processed_products = set()

            for move in rec.stock_picking_id.move_ids_without_package:
                po_numbers = []
                release_orders = move.release_order_allocation_ids.release_order_id
                if release_orders:
                    for release_order in release_orders:
                        if release_order.po_customer_id:
                            po_id = release_order.po_customer_id.po_id
                            if po_id not in po_numbers:
                                po_numbers.append('PO#' + po_id)
                po_number = ', '.join(po_numbers)

                # Get all related release orders
                release_orders = self.env['release.order'].search([('job_order_id', '=', move.job_order_id.id)])

                for release_order in release_orders:
                    if move.product_id == release_order.product_id and move.product_id.id not in processed_products:
                        lines.append((0, 0, {
                            'product_id': move.product_id.name,
                            'product_id_id': move.product_id.id,
                            'product_qty': move.quantity if move.quantity != 0.0 else move.product_uom_qty,
                            'po_number': po_number,
                        }))
                        processed_products.add(move.product_id.id)

            rec.copy_line_ids = lines

            # JSON dict setup
            company_name, ship_to, street, city, postal_code = rec.get_company_data()
            dump_dict = {
                'job_name': rec.job_order_id.name,
                'company_name': company_name,
                'ship_to': ship_to,
                'street': street,
                'street2': city + ',' + postal_code,
            }

            rec.json_dumps_dict = json.dumps({'dict': dump_dict})


    def print_barcode(self):
        self.ensure_one()
        self.pallet_id.print_barcode(self.printer_id.code)
   
    @api.onchange('select_all')
    def _onchange_select_all(self):
        for line in self.copy_line_ids:
            if self.select_all:
                line.select_components = True
            else:
                line.select_components = False

    def print_configured_barcode(self):

        try:
            files = self.generate_ftp_file_data()
            if files==[]:
                return
            edp_print_barcode_id = self.env['edp.print.barcode'].create({})
            edp_print_barcode_id.print_barcode(files,type_of_barcode='product_shipping_label',directory='Incoming')
        
        except Exception as e:
            raise UserError(_("Barcode not printed as the required files could not be generated.\nException: %s") % str(e))
    
    def old_print_configured_barcode(self):
        HOSTNAME = "50.115.179.154"
        USERNAME = "KR.Bartender"
        PASSWORD = "weldBB778"
        
        barcode_ip = self.env['ir.config_parameter'].sudo().search([('key','=','barcode_ip')],limit=1)
        bartendar_uname = self.env['ir.config_parameter'].sudo().search([('key','=','barcode_bartender_username')],limit=1)
        bartendar_pass = self.env['ir.config_parameter'].sudo().search([('key','=','barcode_bartender_password')],limit=1)
        if barcode_ip :
            if barcode_ip.value :
                HOSTNAME = barcode_ip.value
                
        if bartendar_uname :
            if bartendar_uname.value :
                USERNAME = bartendar_uname.value
                
        if bartendar_pass :
            if bartendar_pass.value :
                PASSWORD = bartendar_pass.value
                

        try:
            ftp = FTP(HOSTNAME, USERNAME, PASSWORD)
            ftp.encoding = "utf-8"
            ftp.cwd('Incoming')
            files = self.generate_ftp_file_data()
            if files==[]:
                return
            for file in files:
                filecontent , ftp_filename, label_qty = file[0],file[1] ,file[2]
                print("filecontent",filecontent)
                print("path",os.path.abspath(os.getcwd()))

                for file_no in range(label_qty):
                    # local_filename = 'C:\\Users\\jinal.godhani\\source\\repos\\kringer_industrial\\edp_shipping_delivery\\views\\barcode.txt'
                    local_filename = "temp_barcode.txt"

                    local_file_pointer = open(local_filename, 'w+') 
                    local_file_pointer.write(filecontent)
                    local_file_pointer.close()

                    cmd = "STOR "+str(ftp_filename+'_'+str(file_no)+'.txt')

                    with open(local_filename, "rb") as file:
                        ftp.storbinary(cmd, file) 
            ftp.quit()
        except:
            raise UserError(_("Labels not printed\nException: Unable to store the file to ftp server"))

    def generate_ftp_file_data(self):
        files=[]

        if self.select_all:
            filtered_lines = self.copy_line_ids
        else:
            filtered_lines = self.copy_line_ids.filtered(lambda l:l.select_components)
        
        printer_code = self.printer_id.code if self.printer_id else 1 
        
        company_name,ship_to,street,city,postal_code  = self.get_company_data()

        job_name = self.job_order_id.name

        for line in filtered_lines:
            # file_content = 'CompanyName^Address^Address2^Address3^Address4^CustomerReference^Item^Quantity\n'
            file_content = 'JobNo^CompanyName^ShipTo^Address^CustomerReference^Item^Quantity\n'

            ref =  '(' + line.po_number + ')' if line.po_number else ''
            item = line.product_id  if line.product_id else ""
            qty = line.product_qty if line.product_qty else 0

            file_content+= ('{job_name}^{company_name}^{ship_to}^{address}^{ref}^{item}^{qty}'.format(job_name=job_name,company_name=company_name,ship_to=ship_to,address=(street+city+', '+postal_code),ref=ref,item=item,qty=qty))

            ftp_filename   = "KR_shipping_label{printer_code}_{name}".format(printer_code=printer_code,name=line.id)
            label_qty = line.label_qty
            files.append([file_content,ftp_filename,label_qty])


        if len(files)==0:
            raise UserError(_("Labels are not printed\nThere is no product label needs to be printed"))
            return []
        return files

    
    def get_company_data(self):
    
        ship = self.delivery_partner_id 
        try:
            company_name = self.stock_picking_id.job_order_id.sale_order_id.partner_id.name 
        except:
            company_name = ship.parent_id.name if ship.parent_id else ship.name 
        # ship_to = ship.parent_id if else ship
        ship_to = ship.parent_id.name if ship.parent_id else ship.name 
        if ship.street:
            street = (ship.street + ',' + ship.street2) if ship.street2 else ship.street
        else:
            street = ''
        if ship.city:
            city = ship.city + ', ' + ship.state_id.name if ship.state_id else ship.city 
        else:
            city = ship.state_id.name if ship.state_id else ''

        if ship.country_id:
            postal_code = ship.country_id.name + ', '+ ship.zip if ship.zip else ship.country_id.name
        else:
            postal_code = ship.zip if ship.zip else '' 
        
        return [company_name,ship_to,street,city,postal_code]

class PalletDetailsLines(models.TransientModel):
    _name='print.product.shipping.label.wizard.lines'

    print_barcode_wizard_id = fields.Many2one(comodel_name='print.product.shipping.label.wizard', string="Label Wizard")
    product_id = fields.Char(string="Product")
    product_id_id = fields.Many2one(
        string='Product',
        comodel_name='product.product',)
    product_qty = fields.Float(string="Qty")
    po_number = fields.Char('Customer Ref') 
    label_qty = fields.Integer('Label Qty',default=1)
    select_components = fields.Boolean(string="Select", default=True,readonly=False, required=False)
    
    @api.onchange('select_components')
    def _onchange_select_components(self):
        all_selected = all(line.select_components for line in self.print_barcode_wizard_id.copy_line_ids)
        self.print_barcode_wizard_id.select_all = all_selected
        

    