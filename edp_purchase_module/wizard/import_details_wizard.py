from odoo import api,fields,models,_ 
from odoo.tools import html_escape

class AddImportDetailsWizard(models.TransientModel):
    _name= "import.details.wizard"
    _description ="This will create a wizard which will help user to select existing details which can be imported in purchase order line"

    name = fields.Char(string='Name')
    is_job = fields.Boolean(string='Is a job', default=False)

    filter_type = fields.Selection(string='Filter By:',
        selection=[('job_order', 'Job Order'), ('product', 'Product')],
        default='product', compute='_compute_filter_type', inverse='_write_filter_type')

    @api.depends('is_job')
    def _compute_filter_type(self):
        for rec in self:
            rec.filter_type = 'job_order' if rec.is_job else 'product'
    
    @api.depends('filter_type')
    def _compute_is_job(self):
        for rec in self:
            rec.is_job = True if rec.filter_type=='job_order' else False
    
    def _write_filter_type(self):
        for rec in self:
            rec.is_job = rec.filter_type == 'job_order'
    
    job_order_id = fields.Many2one('job.order','Job Order')

    product_tmpl_id = fields.Many2one(string="Product", comodel_name='product.product')
    bom_id = fields.Many2one(comodel_name='mrp.bom', string="Bill of Material", domain="[('product_tmpl_id','=',product_tmpl_id)]")
    #bom_line_ids = fields.One2many('mrp.bom.line', 'bom_id', 'BoM Lines', copy=True)
    parent_bom_id = fields.Many2one(comodel_name='mrp.bom', string="Parent BOM")
    select_all = fields.Boolean(string="Select All", default=False,readonly=False, required=False)
    mrp_bom_line_id = fields.One2many('mrp.bom.line', 'bom_id')
    release_order_ids = fields.Many2many('release.order',string='Release Order',auto_join=False,domain="[('product_id','=',product_tmpl_id),('job_order_id','=',job_order_id),('state', 'not in', ['draft', 'engineering'])]")

    copy_line_ids = fields.One2many('import.details.lines', 'bom_id', 'BoM Lines', copy=True)
    

    
    @api.onchange('bom_id')
    def _onchange_bom_id(self):
        for rec in self:
            lines= [(5,0,0)]
            
            mrp_bom_line_id = self.env['mrp.bom.line'].search([('bom_id', '=', rec.bom_id.id)])
            for line in mrp_bom_line_id:
                vals={}

                if line.from_component_id:
                    vals={
                        'mrp_bom_line_id' : line.id,
                        'select_components':False,
                        'product_id' : line.from_component_id.id,
                        'bom_length' : line.stock_length,
                        'bom_width' : line.stock_width,
                        'product_qty' : 1,
                        'detail_no' : line.detail_no,
                        'product_uom_id' : line.product_uom_id
                    }
                    # vals['product_qty'] = line.from_qty if line.from_qty else 1
                    # vals['product_qty'] = 1 
                else:
                    vals={
                        'mrp_bom_line_id' : line.id,
                        'select_components':False,
                        'product_id' : line.product_id.id,
                        'bom_length' : line.bom_length,
                        'bom_width' : line.bom_width,
                        'product_qty' : line.product_qty,
                        'detail_no' : line.detail_no,
                        'product_uom_id' : line.product_uom_id
                    }
                
                lines.append((0,0,vals))
            rec.copy_line_ids=lines
             
    @api.onchange('copy_line_ids')
    def _onchange_copy_line_ids(self):
        if self.copy_line_ids:
            all_selected = all(line.select_components for line in self.copy_line_ids)
            self.select_all = all_selected

    @api.onchange('select_all')
    def _onchange_select_all(self):
        for line in self.copy_line_ids:
            if self.select_all:
                line.select_components = True
            else:
                line.select_components = False

    
    @api.onchange('filter_type')
    def _onchange_filter_type(self):
        if self.filter_type=='product':
            self.job_order_id = False
            self.bom_id = False 
            self.release_order_ids= False
            domain = [('id','in',self.env['product.product'].search([]).ids)] 
            return {'domain':{'product_tmpl_id':domain}}
        else:  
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

    @api.onchange('product_tmpl_id')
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

    @api.onchange('job_order_id')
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

    @api.onchange('release_order_ids')
    def _onchange_release_order_id(self):
        total_qty = 0
        for release_order_id in self.release_order_ids:
            total_qty += release_order_id.engi_release_qty
        if total_qty == 0:
            total_qty = self.bom_id.product_qty
        for line in self.copy_line_ids:
            line.product_qty = total_qty*line.mrp_bom_line_id.unit_quantity
        

    def action_add_exiting_components(self):
        
        #po_line = self.env['purchase.order.line'].browse(self.env.context.get('active_id'))    
        po_line = self.env.context.get('order_id')

        for line in self.copy_line_ids:
            if line.select_components==True:
                # print({field: getattr(line, field) for field in line._fields})

                vals={
                    'order_id':po_line,
                    'product_id':line.product_id.id,
                    'name':line.product_id.name,
                    'product_qty':max(1,line.product_qty),
                    'product_uom': line.product_uom_id.id,
                    'price_unit':0,
                    'display_type':False
                }    
                #po_line.order_line.append((0,0,vals))
                self.env['purchase.order.line'].create(vals)
        return {'type': 'ir.actions.act_window_close'}



class ProductLines(models.TransientModel):
    _name='import.details.lines'
    _description = "import.details.lines"


    select_components = fields.Boolean(string="Select", default=False,readonly=False, required=False)


    mrp_bom_line_id = fields.Many2one('mrp.bom.line', string='Product')
    
    bom_id = fields.Many2one(comodel_name='import.details.wizard', string="Bill of Material")
    # product_id = fields.Many2one('product.product', string='Product',related='mrp_bom_line_id.product_id')
    product_id = fields.Many2one('product.product', string='Product')
    product_tmpl_id = fields.Many2one('product.template', 'Product Template', related='product_id.product_tmpl_id')
    product_qty = fields.Float(string="Qty")
    product_uom_id = fields.Many2one('uom.uom', String="UOM")


    detail_no = fields.Char('Detail No')
    # bom_length = fields.Float('BOM Length',related='mrp_bom_line_id.bom_length')
    # bom_width = fields.Float('BOM Width',related='mrp_bom_line_id.bom_width')
    bom_length = fields.Float('BOM Length')
    bom_width = fields.Float('BOM Width')


    @api.onchange('select_components')
    def _onchange_select_components(self):
        all_selected = all(line.select_components for line in self.bom_id.copy_line_ids)
        self.bom_id.select_all = all_selected
        

    