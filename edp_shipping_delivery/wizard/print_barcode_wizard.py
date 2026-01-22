from odoo import api,fields,models,_ 
import json
from odoo.exceptions import UserError
class PrintBarcodeWizard(models.TransientModel):
    _name= "print.barcode.wizard"
    _description ="This will create a wizard which will help user to select printer to do the job"

    pallet_id = fields.Many2one('stock.lot')
    # name = fields.Char(string='Name')
    pallet_name  = fields.Char(string='Pallet Name',related='pallet_id.name')
    job_order_id = fields.Many2one(string='Job Order',comodel_name='job.order')
    detail_no = fields.Many2one('mrp.bom.line')
    # pallet_ids = fields.One2many('stock.lot','product_id',auto_join=False)
    printer_id = fields.Many2one('barcode.printer.list','Printer',domain="[('activated','=',True)]")
    product_tmpl_id = fields.Many2one(string="Product", comodel_name='product.product')
    bom_id = fields.Many2one(comodel_name='mrp.bom', string="Bill of Material", domain="[('product_tmpl_id','=',product_tmpl_id)]")
    json_dumps_dict = fields.Char(string="Dict")
    total_jobs = fields.Integer(string='Total Job')
    copy_line_ids = fields.One2many('import.pallet.details.lines', 'print_barcode_wizard_id', 'BoM Lines', copy=True)
    lot_selection_type = fields.Selection(related='pallet_id.lot_selection_type')
    @api.onchange('pallet_name')
    def onchange_pallet_name(self):
        for rec in self:
            stock_lot_ids = self.env['stock.lot'].search([('name', '=', rec.pallet_name)])
            lines= [(5,0,0)]
            jobs = set()
            dump_dict = {}
            i=0
            for stock_lot_id in stock_lot_ids:
                for job_wise_id in stock_lot_id.job_wise_ids:
                    if not job_wise_id.is_finished_product and job_wise_id.final_qty!=0:
                        vals={
                            'mrp_bom_line_id' : job_wise_id.mrp_bom_line_id.id,
                            'product_id':job_wise_id.product_id.id,
                            'job_order_id' : job_wise_id.job_order_id.id,
                            'prep_operation' : job_wise_id.operation,
                            'product_qty': job_wise_id.final_qty
                        }
                        modified_val  = {
                            'job_order_name' : job_wise_id.job_order_id.name,
                            'detail_no' : job_wise_id.mrp_bom_line_id.detail_no,
                            'prep_operation' : job_wise_id.operation,
                            # 'unit_qty': production.product_qty,
                            'description': job_wise_id.product_id.name,
                            'product_qty': job_wise_id.final_qty,
                            'length':job_wise_id.mrp_bom_line_id.bom_width,
                            'width':job_wise_id.mrp_bom_line_id.bom_length,
                        }
                        dump_dict[i] = modified_val
                        i+=1
                        lines.append((0,0,vals))
                        jobs.add(job_wise_id.job_order_id.id)
                # print(stock_lot_id.production_ids)
                # for production in stock_lot_id.production_ids:
                #     for workorder_id in production.workorder_ids:    
                #         vals={
                #             'mrp_bom_line_id' : workorder_id.mrp_bom_line_id[0].id,
                #             'product_id':production.product_id.id,
                #             'job_order_id' : production.job_order_id.id,
                #             'prep_operation' : workorder_id.name,
                #             'product_qty': production.product_qty
                #         }
                #         modified_val  = {
                #             'job_order_name' : production.job_order_id.name,
                #             'detail_no' : workorder_id.mrp_bom_line_id.detail_no,
                #             'prep_operation' : workorder_id.name,
                #             # 'unit_qty': production.product_qty,
                #             'description': production.product_id.name,
                #             'product_qty': production.product_qty,
                #             'length':workorder_id.mrp_bom_line_id.bom_width,
                #             'width':workorder_id.mrp_bom_line_id.bom_length,
                #         }
                #         dump_dict[i] = modified_val
                #         i+=1
                #         lines.append((0,0,vals))
                #         jobs.add(production.job_order_id.id)
           
            rec.copy_line_ids=lines
            
            jobs = list(jobs)
            rec.total_jobs = len(jobs) 
            # rec.job_order_id = self.env['job.order'].browse(jobs[0])
            rec.json_dumps_dict = json.dumps({
                    'dict':dump_dict
                })
            return {'domain': {'job_order_id': [('id','in',jobs)]}}

    @api.model
    def default_get(self,default_fields):
        res = super(PrintBarcodeWizard, self).default_get(default_fields)
        return res
    
    # @api.onchange('bom_id')
    def _onchange_bom_id(self):
        for rec in self:
            lines= [(5,0,0)]
            
            mrp_bom_line_id = self.env['mrp.bom.line'].search([('bom_id', '=', rec.bom_id.id)])
            for line in mrp_bom_line_id:
                vals={
                        'mrp_bom_line_id' : line.id,
                    }
                lines.append((0,0,vals))
            rec.copy_line_ids=lines


    

    # @api.onchange('product_tmpl_id')
    def _onchange_product_tmpl_id(self):
        
        domain = []
        mrp_bom = []
        if self.job_order_id:
            mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_tmpl_id.product_tmpl_id.id),
                                                        ('sale_order_id', '=', self.job_order_id.sale_order_id.id), ('bom_details', '=', 'engineering')])
        else:
            mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product_tmpl_id.product_tmpl_id.id),('bom_details', '=', 'engineering')])
        
        domain = [('id','in',mrp_bom.ids)]
        if len(mrp_bom.ids)==1:
            self.bom_id = mrp_bom

        return {'domain': {'bom_id': domain}}

    # @api.onchange('job_order_id')
    def onchange_job_order(self):
        self.product_tmpl_id = False 
        self.bom_id = False
        if self.job_order_id:
            sale_order_lines = self.env['sale.order.line'].search([('job_order_id', '=', self.job_order_id.id)])
            product_ids = sale_order_lines.mapped('product_id.id')
            domain = [('id', 'in', product_ids)]
            if len(product_ids)==1:
                    self.product_tmpl_id = self.env['product.product'].browse(product_ids[0])
            return {'domain': {'product_tmpl_id': domain}}
        else:
            return {'domain': {'product_tmpl_id': []}}


    def print_barcode(self):
        self.ensure_one()
        self.pallet_id.print_barcode(self.printer_id.code)
   



class PalletDetailsLines(models.TransientModel):
    _name='import.pallet.details.lines'
    _description = "import.pallet.details.lines"


    # select_components = fields.Boolean(string="Select", default=False,readonly=False, required=False)

    print_barcode_wizard_id = fields.Many2one(comodel_name='print.barcode.wizard', string="Barcode Wizard")
    
    job_order_id = fields.Many2one(string='Job Order',comodel_name='job.order')
    mrp_bom_line_id = fields.Many2one('mrp.bom.line', string='Product')
    detail_no = fields.Char(related='mrp_bom_line_id.detail_no')
    unit_qty = fields.Float(related='mrp_bom_line_id.unit_quantity')
    product_qty = fields.Float(string="Quantity")
    product_id = fields.Many2one(related='mrp_bom_line_id.product_id')
    bom_length = fields.Float(related='mrp_bom_line_id.bom_length')
    bom_width = fields.Float(related='mrp_bom_line_id.bom_width')
    prep_operation = fields.Char(string="Operation name")


    
    # @api.onchange('select_components')
    # def _onchange_select_components(self):
    #     all_selected = all(line.select_components for line in self.bom_id.copy_line_ids)
    #     self.bom_id.select_all = all_selected
        

    