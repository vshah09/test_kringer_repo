from odoo import api,fields,models,_ 
import json
from odoo.exceptions import UserError
from ftplib import FTP
import socket

class PrintConfiguredBarcodeWizard(models.TransientModel):

    _name= "print.configured.barcode.wizard"
    _description ="This will create a wizard which will help user to select printer to do the job"
    pallet_id = fields.Many2one('stock.lot')
    # name = fields.Char(string='Name')
    pallet_name  = fields.Char(string='Lot Number')
    job_order_id = fields.Many2one(string='Job Order',comodel_name='job.order')
    detail_no = fields.Many2one('mrp.bom.line')
    # pallet_ids = fields.One2many('stock.lot','product_id',auto_join=False)
    printer_id = fields.Many2one('barcode.printer.list','Printer',domain="[('activated','=',True)]")
    # product_tmpl_id = fields.Many2one(string="Product", comodel_name='product.product')
    # bom_id = fields.Many2one(comodel_name='mrp.bom', string="Bill of Material", domain="[('product_tmpl_id','=',product_tmpl_id)]")
    json_dumps_dict = fields.Char(string="Dict")
    total_barcodes = fields.Integer(string='Total Barcodes')
    copy_line_ids = fields.One2many('import.pallet.details.configured.lines', 'print_configured_barcode_wizard_id', 'BoM Lines')
    lot_selection_type = fields.Selection([
        ('bin', 'Bin'),
        ('pallet', 'Pallet')
    ], string='Packaging', default='bin')

    @api.onchange('copy_line_ids')
    def onchange_copy_line_ids(self):
        dump_dict = {}
        i=0
        for line in self.copy_line_ids:

            modified_val  = {
                'job_order_name' : self.job_order_id.name,
                'detail_no' : line.detail_no,
                'prep_operation' : line.prep_operation,
                'description': line.product_id.name,
                'product_qty': line.product_qty,
                'length':line.bom_width,
                'width':line.bom_length,
            }
            dump_dict[i] = modified_val
            i+=1
        self.json_dumps_dict = json.dumps({
            'dict':dump_dict
        })

    def print_configured_barcode(self):

        try:
            files = self.generate_ftp_file_data()
            if files==[]:
                return
            edp_print_barcode_id = self.env['edp.print.barcode'].create({})
            edp_print_barcode_id.print_barcode(files ,type_of_barcode='configurable_print_barcode',directory='Odoo16_Kringer_Incoming')
        
        except Exception as e:
            raise UserError(_("Barcode not printed as the required files could not be generated.\nException: %s") % str(e))

    def old_print_configured_barcode(self):
        HOSTNAME = "50.115.179.154"
        # USERNAME = "btftp"
        # PASSWORD = "weld706Trw"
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
                
      
                
        for rec in self:
            print(rec.generate_ftp_file_data())
        try:
            # Trying to connect to the server
            ftp = FTP(HOSTNAME, USERNAME, PASSWORD)
            # force UTF-8 encoding
            ftp.encoding = "utf-8"

            ftp.cwd('Odoo16_Kringer_Incoming')
            files = self.generate_ftp_file_data()
            if files==[]:
                return
            for file in files:
                filecontent , ftp_filename = file[0],file[1]  
                local_filename = "temp_barcode.txt"

                    #writing the content into file
                local_file_pointer = open(local_filename, 'w+') 
                local_file_pointer.write(filecontent)
                local_file_pointer.close()

                    # Read file in binary mode
                    
                with open(local_filename, "rb") as file:
                    # Command for Uploading the file "STOR filename"
                    cmd = "STOR "+str(ftp_filename)
                    ftp.storbinary(cmd, file)
            ftp.quit()
        except:
            raise UserError(_("Barcode not printed\nException: Unable to store the file to ftp server"))
            # print("Exception: Unable to store the file to ftp server")
        
    def generate_ftp_file_data(self):
        files=[]
        details_per_page = 3
        # print_barcode_no = "290000"+str(self.pallet_name)
        print_barcode_no = 2900002160901
        printer_no = "1234"
        pallet_no = str(self.pallet_name)
            
        file_content = ""
            
        l = len(self.copy_line_ids)

        if l==0:
            raise UserError(_("Barcode not printed\nThere is no details needs to be printed"))
            return
        print_job_no = self.job_order_id.name
        # print_job_no = 2900002160901
                # print_job_no = "1234"
        details_index = 0
        current_page_index = 1
        total_pages = (l+details_per_page-1)//details_per_page     
        lot_selection_type = str(self.lot_selection_type).upper()
        print_container_details = ""
        printer_code = self.printer_id.code if self.printer_id else 1 
        # if self.printer_id:
        #     printer_code = self.printer_id.code 
        for line in self.copy_line_ids:
                    
            print_container_details += '<tr align="center"><td style="font-size:10px;"rowspan="2">'+str(line.detail_no)+'</td><td rowspan="2">'+str(line.product_qty)+'</td><td colspan="2">'+str(line.product_id.name)+'</td><td rowspan="2">'+str(line.prep_operation)+'</td><td rowspan="2">'+str(line.product_qty)+'</td></tr><tr align="center"border="0"><td>L:'+str(line.bom_length)+'</td><td>W:'+str(line.bom_width)+'</td></tr>'
            details_index += 1 

            if details_index == details_per_page:
                file_content = 'Barcode_ID^Job_No^BOMName^ContainerType^ContainerNo^Details^PageNo\n\n'
                file_content+= str(print_barcode_no)+'^'+str(print_job_no)+'^^'+lot_selection_type+'^'+str(self.pallet_name)
                file_content+= '^<body style="font-family:Calibri; font-size:10px;"><table style="width:100%;"border="1"><tr align="center"><td width="35%"><b>Detail No</b></td><td width="10%"><b>Unit Qty</b></td><td width="35%"colspan="2"><b>Description</b></td><td width="10%"><b>Ops</b></td><td width="10%"><b>Total Qty</b></td></tr>'+str(print_container_details)+'</table></body>^('+str(current_page_index)+'/'+str(total_pages)+')'
                ftp_filename   = "KR_Prep_Print{printer_code}_{pallet_name}_{job_order_id}_{current_page}_{total_page}.txt".format(printer_code=printer_code,pallet_name=str(self.pallet_name),job_order_id=str(print_job_no),current_page=str(current_page_index),total_page=str(total_pages))
                        # ftp_filename   = "KB_Prep_Print1_"+"1"+".txt"
                files.append([file_content,ftp_filename])

                file_content = ""
                current_page_index += 1
                details_index = 0
                print_container_details = ""

        else:
            if print_container_details!="":
                file_content = 'Barcode_ID^Job_No^BOMName^ContainerType^ContainerNo^Details^PageNo\n\n'
                file_content+= str(print_barcode_no)+'^'+str(print_job_no)+'^^'+lot_selection_type+'^'+str(self.pallet_name)
                file_content+= '^<body style="font-family:Calibri; font-size:10px;"><table style="width:100%;"border="1"><tr align="center"><td width="35%"><b>Detail No</b></td><td width="10%"><b>Unit Qty</b></td><td width="35%"colspan="2"><b>Description</b></td><td width="10%"><b>Ops</b></td><td width="10%"><b>Total Qty</b></td></tr>'+str(print_container_details)+'</table></body>^('+str(current_page_index)+'/'+str(total_pages)+')'
                ftp_filename   = "KR_Prep_Print{printer_code}_{pallet_name}_{job_order_id}_{current_page}_{total_page}.txt".format(printer_code=printer_code,pallet_name=str(self.pallet_name),job_order_id=str(print_job_no),current_page=str(current_page_index),total_page=str(total_pages))
                files.append((file_content,ftp_filename))
        
        return files
   
    



class PalletDetailsLines(models.TransientModel):
    _name='import.pallet.details.configured.lines'
    _description = "import.pallet.details.configured.lines"


    # select_components = fields.Boolean(string="Select", default=False,readonly=False, required=False)

    print_configured_barcode_wizard_id = fields.Many2one(comodel_name='print.configured.barcode.wizard', string="Barcode Configured Wizard")
    
    # job_order_id = fields.Many2one(string='Job Order',comodel_name='job.order')
    # mrp_bom_line_id = fields.Many2one('mrp.bom.line', string='Product')
    detail_no = fields.Char('Detail No')
    # unit_qty = fields.Float(related='mrp_bom_line_id.unit_quantity')
    product_qty = fields.Float(string="Quantity")
    product_id = fields.Many2one('product.product')
    bom_length = fields.Float('Length')
    bom_width = fields.Float('width')
    prep_operation = fields.Char(string="Operation name")


    @api.model_create_multi
    def create(self, vals):
        res = super(PalletDetailsLines, self).create(vals)
        print("New is created")
        return res 
    # @api.onchange('select_components')
    # def _onchange_select_components(self):
    #     all_selected = all(line.select_components for line in self.bom_id.copy_line_ids)
    #     self.bom_id.select_all = all_selected
        

    