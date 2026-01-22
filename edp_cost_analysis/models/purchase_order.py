from odoo import api, fields, models

class PurchaseOrder(models.Model):

    _inherit = 'purchase.order'

    job_order_ids = fields.Many2many('job.order',string="Job Orders",computed="_compute_job_order_ids")
    
    purchase_revision_ids = fields.One2many('purchase.revision.log','purchase_order_id','Revision ids')
    # job_release_info = fields.One2many('purchase.quantity.allocation', string="Job and Release Info", compute="_compute_job_release_info")

    # field_test = fields.Char(string='field_name',compute="_compute_job_release_info" )
    
    
    # @api.depends('partner_id','job_order_ids')
   
    def button_confirm(self):
        res = super(PurchaseOrder, self).button_confirm() 
        
        for order in self:
            # if order.state=='purchase':
                # order._compute_po_reference_no()
            order._compute_po_reference_no()
        return res 



    def _compute_po_reference_no(self):
        for rec in self:
            if rec.state in ['draft','sent']:
                rec.po_reference_no = 'XXXXXX-XXXX-X'
                continue
            temp_po_seq = 'BLK0' if len(rec.job_order_ids)!=1 else rec.job_order_ids[0].name[2:]

            if not rec.partner_id.vendor_no:
                # if rec.partner_id.supplier_rank>0:
                rec.partner_id.update({
                    'vendor_no' : self.env['ir.sequence'].next_by_code('vendor.no.sequence') or '/'
                })
            

            temp_vendor_no=str(rec.partner_id.vendor_no or 'XXXX')

            if rec.partner_id.name=='STOCK':
                temp_vendor_no = '0000'
            #     # prefix_code = temp_job_number + '-' + temp_vendor_no + '-'
            prefix_code = temp_po_seq + '-' + temp_vendor_no + '-'
            list_of_po_num = self.env['purchase.order'].search_count([('po_reference_no', 'like', prefix_code + '%')])

            sequence_code=list_of_po_num
            temp_po_reference_number = prefix_code + str(sequence_code)
            rec.po_reference_no = temp_po_reference_number   
            rec.name = temp_po_reference_number  

    @api.depends('order_line')
    def _compute_job_order_ids(self):
        for rec in self:
            # if rec.state in  ['draft', 'sent']:
            #     rec.job_order_ids = False
            # else:
            if rec.state:
                ids = []
                for lines in rec.order_line:
                    for id in self.env['purchase.quantity.allocation'].search([('purchase_order_line_id','=',lines.id)]):
                        ids.append(id.job_order_id.id)

                        if rec.partner_id not in id.job_order_id.vendor_list.mapped('vendor'):
                            id.job_order_id.vendor_list =  [(0,0,{'vendor':rec.partner_id.id,'vendor_selection':'external'})] 
                        
                rec.job_order_ids = [(6, 0, ids)]

    @api.model
    def default_get(self, default_fields):

        res = super(PurchaseOrder, self).default_get(default_fields) 
        # res['order_line']['purchase_quantity_allocation_ids'] = self.env.context['purchase_quantity_allocation_ids']
        return res

    
    # @api.onchange('order_line')
    # def call_this_function(self):
    #     for rec in self:
    #         print("what is here")
    #         if 'allocation_dict' in self.env.context:
    #             for order_line in rec.order_line:

                
            # rec.order_line[0].purchase_quantity_allocation_ids  = 
            # vals = {'job_order_id':1,
            #         'purchase_order_line_id':rec.order_line[0].id,
            #         'purchase_qty' :15
            #     }
            # rec.order
            # allocation = self.env['purchase.quantity.allocation'].create(self.env.context['purchase_quantity_allocation_ids'])
            # allocation.purchase_order_line_id = rec.order_line[0]

    @api.model_create_multi
    def create(self, vals_list):
        res = super(PurchaseOrder, self).create(vals_list)

        # Check if allocation_dict exists in the context
        allocation_dict = self.env.context.get('allocation_dict', {})

        if allocation_dict:
            for order in res:
                for order_line in order.order_line:
                    key = str(order_line.product_id.id)
                    if key in allocation_dict:
                        order_line.purchase_quantity_allocation_ids = [(5, 0, 0)] + [(0, 0, vals) for vals in allocation_dict[key]]

        return res



    # @api.depends('order_line')
    # def _compute_job_release_info(self):
    #     print("In Here")
    #     for rec in self:
    #         job_release_info = []

    #         for lines in rec.order_line:
    #             print("Job Release Info:")
    #             for allocation in self.env['purchase.quantity.allocation'].search([('purchase_order_line_id', '=', lines.id)]):
    #                 # print("Job  Info:", allocation.job_order_id.name)
    #                 # print(" Release Info:", allocation.release_order_id.description)
    #                 # print(" Release Qty:", allocation.release_qty)
    #                 job_release_info.append((4, allocation.id, 0))  # Remove existing associations
    #                 job_release_info.append((0, 0, {
    #                 'job_order_id': allocation.job_order_id.id,
    #                 'release_order_id': allocation.release_order_id.description,
    #                 'release_qty': allocation.release_qty,
    #             }))

    #         rec.job_release_info = job_release_info  
    #         # print('job_release_info',job_release_info)  
        