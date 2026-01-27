from odoo import api, fields, models, _ , api
from odoo.exceptions import UserError
from ftplib import FTP
import socket

class StockLot(models.Model):
    _inherit = 'stock.lot'
    workorder_ids = fields.One2many('mrp.workorder', 'lot_producing_id')
    stock_move_line_ids = fields.One2many('stock.move.line', 'lot_id')
    job_wise_ids = fields.One2many('stock.lot.job.move','lot_id')
    lot_selection_type = fields.Selection([
        ('bin', 'Bin'),
        ('pallet', 'Pallet')
    ], string='Packaging', default='bin')

    @api.depends('stock_move_line_ids','workorder_ids')
    def create_or_update_job_wise_ids(self):
        for rec in self:
            job_order_ids_1 = rec.stock_move_line_ids.mapped('job_order_id').ids
            job_order_ids_2 = rec.stock_move_line_ids.mapped('job_order_id_2').ids
            job_order_ids_3 = rec.stock_move_line_ids.mapped('job_order_id_3').ids
            job_order_ids_4 = rec.stock_move_line_ids.mapped('job_order_id_4').ids
            job_order_ids_production_based = rec.production_ids.filtered(lambda l:l.state=='to_close').mapped('job_order_id').ids

            job_order_information_ids = rec.job_wise_ids.mapped('job_order_id')

            job_order_ids = list(set(job_order_ids_1 + job_order_ids_2 + job_order_ids_3 + job_order_ids_4+job_order_ids_production_based)) 
            for job_order_wise_id in rec.job_wise_ids:
                job_order_wise_id._compute_incoming_outgoing_line_qty()

            job_order_information_ids = job_order_information_ids.ids
            for job_order_id in job_order_ids:
                if job_order_id not in job_order_information_ids:
                    new_job_wise_id = self.env['stock.lot.job.move'].create({
                        'lot_id':self.id,
                        'job_order_id': job_order_id
                    })
                    new_job_wise_id._compute_incoming_outgoing_line_qty()



    def write(self, vals):
        res = super(StockLot, self).write(vals)
        return res
    @api.onchange('workorder_ids')
    def onchange_workorder_ids(self):
        for rec in self:
            print("lines have been changed")
    @api.onchange('stock_move_line_ids')
    def onchange_stock_move_line_ids(self):
        for rec in self:
            print("this will be called when user change the ids in the list")
            print(rec)
        print(self)
    def open_print_barcode_wizard(self):
        print("function is called to open wizard ::::")
        view_id = self.env.ref('edp_shipping_delivery.view_print_barcode_wizard').id
        
        # purchase_order_id = self.env.context.get('active_id')
        print("function is called to open wizard")
        return {
            'type': 'ir.actions.act_window',
            'name': _('Barcode Preview'),
            'res_model': 'print.barcode.wizard',
            'view_mode': 'form',
            # 'domain': ['|', ('bom_id', '=', False), ('bom_id.active', '=', True)],
            'target':'new',
            'views': [[view_id, 'form']],
            'context' : {
                'default_pallet_id': self.id
            }
        }
    
    def get_jobs(self):
        self.ensure_one()
        stock_lot_ids = self.env['stock.lot'].search([('name', '=', self.name)])
        jobs = set()
        print("We will be getting jobs")
        for job_wise_id in stock_lot_ids.job_wise_ids:
            # for production in stock_lot_id.production_ids:
            jobs.add(job_wise_id.job_order_id)
        print(jobs)
        return list(jobs)
    
    def print_barcode(self,print_code=1):
        for rec in self:
            try:
                files = self.generate_ftp_file_data(print_code)
                if files==[]:
                    return
                edp_print_barcode_id = self.env['edp.print.barcode'].create({})
                edp_print_barcode_id.print_barcode(files ,type_of_barcode='lot_print_barcode',directory='Odoo16_Kringer_Incoming')
            
            except Exception as e:
                raise UserError(_("Barcode not printed as the required files could not be generated.\nException: %s") % str(e))

    def old_print_barcode(self,printer_code=1):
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
       
        
        # print(rec)
        # print("barcode is done")
            # filecontent , ftp_filename = self.generate_ftp_file_data()
            # local_filename = "temp_barcode.txt"

            #     #writing the content into file
            # local_file_pointer = open(local_filename, 'w+') 
            # local_file_pointer.write(filecontent)
            # local_file_pointer.close()
            
        try:
            print("We will try to connect with ftp")
            # Trying to connect to the server
            ftp = FTP(HOSTNAME, USERNAME, PASSWORD)
            # force UTF-8 encoding
            ftp.encoding = "utf-8"

            ftp.cwd('Odoo16_Kringer_Incoming')
            for rec in self:
                # jobs = rec.get_jobs()
                # print(jobs)
                #generating file

                files = rec.generate_ftp_file_data(printer_code)
                print("got files")
                print(files)
                for file in files:
                    filecontent , ftp_filename = file[0],file[1]  
                    print(ftp_filename)  
                    print(filecontent)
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
                    print(ftp.dir())
            ftp.quit()
        except:
            raise UserError(_("Barcode not printed\nException: Unable to store the file to ftp server"))
            # print("Exception: Unable to store the file to ftp server")
            
    def generate_ftp_file_data(self,printer_code=1):
        self.ensure_one()
        files=[]
        for rec in self:
            # files=[]
            details_per_page = 3
            print_barcode_no = "290000"+str(rec.name)
            print_barcode_no = 2900002160901
            printer_no = "1234"
            pallet_no = str(rec.name)
            stock_lot_ids = self.env['stock.lot'].search([('name', '=', rec.name)])
            job_wise_ids = stock_lot_ids.job_wise_ids
            jobs = rec.get_jobs()
            file_content = ""
            for job_order_id in jobs:

                
            # print_sub_assembly = "1"
            
                filtered_job_wise_ids = job_wise_ids.filtered(lambda l: (l.job_order_id.id == job_order_id.id) and (l.is_finished_product == False) and (l.final_qty!=0) and (l.mrp_bom_line_id))
                l = len(filtered_job_wise_ids)
                if l==0:
                    continue
                print_job_no = job_order_id.name
                # print_job_no = 2900002160901
                # print_job_no = "1234"
                details_index = 0
                current_page_index = 1
                total_pages = (l+details_per_page-1)//details_per_page 
                lot_selection_type = str(rec.lot_selection_type).upper()
                print_container_details = ""

                for job_wise_id in filtered_job_wise_ids:
                    
                    print_container_details += '<tr align="center"><td style="font-size:10px;"rowspan="2">'+str(job_wise_id.mrp_bom_line_id.detail_no)+'</td><td rowspan="2">'+str(job_wise_id.final_qty)+'</td><td colspan="2">'+str(job_wise_id.product_id.name)+'</td><td rowspan="2">'+str(job_wise_id.operation)+'</td><td rowspan="2">'+str(job_wise_id.final_qty)+'</td></tr><tr align="center"border="0"><td>L:'+str(job_wise_id.mrp_bom_line_id.bom_length)+'</td><td>W:'+str(job_wise_id.mrp_bom_line_id.bom_width)+'</td></tr>'
                    details_index += 1 

                    if details_index == details_per_page:
                        file_content = 'Barcode_ID^Job_No^BOMName^ContainerType^ContainerNo^Details^PageNo\n\n'
                        file_content+= str(print_barcode_no)+'^'+str(print_job_no)+'^^'+lot_selection_type+'^'+str(rec.name)
                        file_content+= '^<body style="font-family:Calibri; font-size:10px;"><table style="width:100%;"border="1"><tr align="center"><td width="35%"><b>Detail No</b></td><td width="10%"><b>Unit Qty</b></td><td width="35%"colspan="2"><b>Description</b></td><td width="10%"><b>Ops</b></td><td width="10%"><b>Total Qty</b></td></tr>'+str(print_container_details)+'</table></body>^('+str(current_page_index)+'/'+str(total_pages)+')'
                        ftp_filename   = "KR_Prep_Print{printer_code}_{pallet_name}_{job_order_id}_{current_page}_{total_page}.txt".format(printer_code=str(printer_code),pallet_name=str(rec.name),job_order_id=str(print_job_no),current_page=str(current_page_index),total_page=str(total_pages))
                        # ftp_filename   = "KB_Prep_Print1_"+"1"+".txt"
                        files.append([file_content,ftp_filename])

                        file_content = ""
                        current_page_index += 1
                        details_index = 0
                        print_container_details = ""

                else:
                    if print_container_details!="":
                        file_content = 'Barcode_ID^Job_No^BOMName^ContainerType^ContainerNo^Details^PageNo\n\n'
                        file_content+= str(print_barcode_no)+'^'+str(print_job_no)+'^^'+lot_selection_type+'^'+str(rec.name)
                        file_content+= '^<body style="font-family:Calibri; font-size:10px;"><table style="width:100%;"border="1"><tr align="center"><td width="35%"><b>Detail No</b></td><td width="10%"><b>Unit Qty</b></td><td width="35%"colspan="2"><b>Description</b></td><td width="10%"><b>Ops</b></td><td width="10%"><b>Total Qty</b></td></tr>'+str(print_container_details)+'</table></body>^('+str(current_page_index)+'/'+str(total_pages)+')'
                        ftp_filename   = "KR_Prep_Print{printer_code}_{pallet_name}_{job_order_id}_{current_page}_{total_page}.txt".format(printer_code=str(printer_code),pallet_name=str(rec.name),job_order_id=str(print_job_no),current_page=str(current_page_index),total_page=str(total_pages))
                        # ftp_filename   = "KB_Prep_Print1_"+"1"+".txt"
                        files.append([file_content,ftp_filename])
                # detail_content = ""
                # for bom_line in line.container_detail_ids:
                #     detail_content = detail_content + "<tr><td>" +  bom_line.bom_line_id.bom_detail_id + "</td><td>" +  str(bom_line.unit_qty) + "</td><td>" + bom_line.material_description + "</td><td>" + str(bom_line.bom_length) + "</td><td>" + str(bom_line.bom_width) + "</td><td>" + str(bom_line.container_qty) + "</td></tr>"
                #     print_container_details = detail_content
        
        print_barcode_no ="1"
        print_job_no ="1"
        print_container_no = "1"
        print_container_details =""
        # file_content = "Barcode_ID^Job_No^BOMName^ContainerType^ContainerNo^Details^PageNo\n\n"+print_barcode_no+"^"+print_job_no+"^^PALLET"+"^"+print_container_no+"^<body style='font-family:Calibri; font-size:10px;'><table style='width:100%;'border='1'><tr align='center'><td width='35%'><b>Detail No</b></td><td width='10%'><b>Unit Qty</b></td><td width='35%'colspan='2'><b>Description</b></td><td width='10%'><b>Ops</b></td><td width='10%'><b>Total Qty</b></td></tr>"+print_container_details+"</table></body>^(1/1)"
        file_content ='Barcode_ID^Job_No^BOMName^ContainerType^ContainerNo^Details^PageNo\n\n2900002160901^5938^^PALLET^0019^<body style="font-family:Calibri; font-size:10px;"><table style="width:100%;"border="1"><tr align="center"><td width="35%"><b>Detail No</b></td><td width="10%"><b>Unit Qty</b></td><td width="35%"colspan="2"><b>Description</b></td><td width="10%"><b>Ops</b></td><td width="10%"><b>Total Qty</b></td></tr><tr align="center"><td style="font-size:10px;"rowspan="2">09-04</td><td rowspan="2">5</td><td colspan="2">TB: 2.5X2.5X.125 ASTM A500-01 GRD B</td><td rowspan="2">SC</td><td rowspan="2">49</td></tr><tr align="center"border="0"><td>L:91.5</td><td>W:0</td></tr></table></body>^(1/1)'
        ftp_filename   = "KB_Prep_Print1_"+print_barcode_no+".txt"
        
        # return ([file_content,ftp_filename])
        return files
   
    