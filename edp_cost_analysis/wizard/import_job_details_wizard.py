from odoo import api,fields,models,_ 
from odoo.tools import html_escape

class AddJobdetails(models.TransientModel):
    _name= "import.job.details.wizard"
    _description ="This will create a wizard which will help user to select existing details which can be imported in purchase quantity allocation line"
    
    purchase_order_line_id = fields.Many2one('purchase.order.line')
    purchase_order_id  = fields.Many2one('purchase.order',related='purchase_order_line_id.order_id')
    job_order_id = fields.Many2one('job.order','Job Order')
    release_order_id = fields.Many2one('release.order','Release Order')
       
    select_all = fields.Boolean(string="Select All", default=False,readonly=False, required=False)
    copy_line_ids = fields.One2many('import.job.details.lines', 'wizard_id', 'BoM Lines', copy=True)
    
    @api.onchange('job_order_id')
    def onchange_release_domain(self):
        self.release_order_id = False
        if self.job_order_id:
            release_order_ids = self.env['release.order'].search([('job_order_id','=',self.job_order_id.id),('state', 'not in', ['draft', 'engineering'])])
            if len(release_order_ids)==1:
                self.release_order_id = release_order_ids[0]
            return {'domain': {'release_order_id': [('id', 'in', release_order_ids.ids)]}}
    
    @api.onchange('release_order_id')
    def _onchange_release_order_id(self):
        for rec in self:
            lines= [(5,0,0)]
            
            ids = self.env['work.order.report'].search([('release_order_id', '=', rec.release_order_id.id)])
            for line in ids:
                vals={
                    'release_order_id' : rec.release_order_id.id,
                    'work_order_report_id' : line.id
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

    



    # @api.onchange('job_order_id')
    # def onchange_job_order(self):
    #     self.product_tmpl_id = False 
    #     self.bom_id = False
    #     if self.job_order_id:
    #         sale_order_lines = self.env['sale.order.line'].search([('job_order_id', '=', self.job_order_id.id)])
    #         product_ids = sale_order_lines.mapped('product_id.id')
    #         domain = [('id', 'in', product_ids)]
    #         if len(product_ids)==1:
    #                 self.product_tmpl_id = self.env['product.product'].browse(product_ids[0])
    #         return {'domain': {'product_tmpl_id': domain}}
    #     else:
    #         return {'domain': {'product_tmpl_id': []}}



    def action_add_exiting_components(self):
        
        #po_line = self.env['purchase.order.line'].browse(self.env.context.get('active_id'))    
        po_line = self.env.context.get('purchase_order_line_id')

        for line in self.copy_line_ids:
            if line.select_components==True:
                # print({field: getattr(line, field) for field in line._fields})
                vals={
                    'purchase_order_line_id':po_line,
                    'job_order_id':self.job_order_id.id,
                    'release_order_id':self.release_order_id.id,
                    'work_order_report_id': line.work_order_report_id.id
                }    
                #po_line.order_line.append((0,0,vals))
                self.env['purchase.quantity.allocation'].create(vals)
        return self.close_wizard()

    # def close_wizard(self):
    #     return {'type': 'ir.actions.act_window_close'}
    


    def close_wizard(self):
        if self._context.get('no_unlink'):
            parent_wizard = self.env['purchase.order.line'].browse(self.env.context.get('purchase_order_line_id'))
            if parent_wizard:
                return parent_wizard.open_quantity_allocation()
        return super(AddJobdetails, self).close()

class ProductLines(models.TransientModel):
    _name='import.job.details.lines'
    _description = "import.job.details.lines"


    select_components = fields.Boolean(string="Select", default=False,readonly=False, required=False)
    wizard_id = fields.Many2one('import.job.details.wizard','job import details Wizard id')
    release_order_id = fields.Many2one('release.order','Release Order')
    work_order_report_id = fields.Many2one('work.order.report','Work Order Report ID')

    @api.onchange('select_components')
    def _onchange_select_components(self):
        all_selected = all(line.select_components for line in self.wizard_id.copy_line_ids)
        self.wizard_id.select_all = all_selected
        

    