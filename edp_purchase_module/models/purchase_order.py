from odoo import api, fields, models, _, Command
from odoo.exceptions import ValidationError

class PurchaseOrderPO(models.Model):
    _inherit = 'purchase.order'

    # Adding this dummy field for computation
    #job_order_id=fields.Char(string="Job Order",required=True)
    READONLY_STATES = {
        'purchase': [('readonly', True)],
        'done': [('readonly', True)],
        'cancel': [('readonly', True)],
    }
    partner_id = fields.Many2one('res.partner', string='Vendor', required=True, states=READONLY_STATES, change_default=True, tracking=True, domain="['|', ('company_id', '=', False), ('company_id', '=', company_id) ,('supplier_rank','>',0)]", help="You can find a vendor by its Name, TIN, Email or Internal Reference.")
     
    #partner_id = fields.Many2one('res.partner' , string='Vendor',domain=[('supplier_rank','>',0)])
    #Adding the PO reference number
    po_reference_no=fields.Char(string="PO Reference No",readonly=True,default='0000-0000-0',compute='_compute_po_reference_no',store=True)

    # @api.depends('partner_id','job_order_id')
    # @api.depends('partner_id')
    # def _compute_po_reference_no(self):
        
    #     # Updating the existing PO reference to PO_number-vendor_no-which one is associated
    #     for rec in self:
    #         if rec.id:
                
    #             # if not rec.job_order_id:
    #             #     raise ValidationError(_('Please kindly set the Job Order in the form. It is required to generate the purchase order reference number. Thank you.'))
    #             # if not rec.partner_id:
    #             #     raise ValidationError(_('Please kindly select the vendor in the form. It is required to generate the purchase order reference number. Thank you.'))
    #             # if not rec.partner_id.vendor_no:
    #             #     raise ValidationError(_('Please set the vendor_no field of the vendor you have selected. You can fill that field by following the arrow sign which you will find next to vendor field. Thank you.'))
    #             # Removing first 2 char from job_order_id (JO0001->0001). Since it would not be used to create a reference number.
    #             # temp_job_number = str(rec.job_order_id.name or 'JOXXXX')[2:]
    #             temp_po_seq = str(rec.name)
    #             temp_vendor_no=str(rec.partner_id.vendor_no or 'XXXXX')

    #             # prefix_code = temp_job_number + '-' + temp_vendor_no + '-'
    #             prefix_code = temp_po_seq + '-' + temp_vendor_no + '-'
    #             list_of_po_num = self.env['purchase.order'].search_count([('po_reference_no', 'like', prefix_code + '%')])

    #             sequence_code=list_of_po_num
    #             temp_po_reference_number = prefix_code + str(sequence_code)
    #             rec.po_reference_no = temp_po_reference_number

    # @api.model
    # def create(self,vals):
    #     rec = super(PurchaseOrderPO,self).create(vals)
    #     self._compute_po_reference_no()
    #     return rec

   
    # Stroring user name and email of the user who is creating a record.
    # we can fetch the name from Buyer field which is user_id 
    # created_by_name = fields.Char(string='username', compute='_compute_created_by_name', store=True)
    created_by_email = fields.Char(string='useremail', compute='_compute_created_by_email', store=True)
    include_customs_broker = fields.Boolean(default=False)
    customs_broker = fields.Char(string='Customs Broker',default='Russel A Farrow')

    is_shop_supplies_purchase = fields.Boolean(default=False)

    @api.onchange('order_line','order_line.product_id.type','order_line.product_id.is_storable')
    def compute_is_shop_supplies_purchase(self):
        for rec in self:
            if rec.state not in ['draft','sent']:
                return
            l = len(rec.order_line)
            if l>0:
                rec.is_shop_supplies_purchase = bool(l == len(rec.order_line.filtered(lambda l:l.product_id.is_storable==False)))
            else:
                rec.is_shop_supplies_purchase = False


    @api.onchange('include_customs_broker')
    def onchange_include_customs_broker(self):
        for rec in self:
            rec.customs_broker = 'Russel A Farrow'
            


    @api.depends('create_uid')
    def _compute_created_by_email(self):
        for record in self:
            if record.create_uid:
                record.created_by_email = record.create_uid.email
            else:
                record.created_by_email = ''
                
    fob_selection = fields.Selection([
        ('kringer','KRINGER INDUSTRIAL'),
        ('supplier','Supplier'),
    ],default='kringer')


    # Adding F.O.B field for information 
    FOB=fields.Char(string="F.O.B", 
    default='KRINGER INDUSTRIAL')
    
   
    
    @api.onchange('fob_selection')
    def _onchnage_fob_selection(self):
        for rec in self:
            print(rec.fob_selection)
            if rec.fob_selection == 'kringer':

                rec.FOB = "KRINGER INDUSTRIAL"
            else:
                rec.FOB = rec.partner_id.name

    # Adding Ship Via field to choose shipping method
    ship_via=fields.Many2one('shipping.information',required=True)

    #Billing And Shipping Location option
    # shipping_address_id = fields.Many2one(
    #     'res.partner', 'Shipping Address',
    #     compute="_compute_shipping_address_id", store=True, readonly=False,
    #     domain=lambda self: [
    #         ('id', 'in', self.env['billing.shipping'].sudo().search([('shippable', '=', True)]).mapped('address_id').ids)
    #     ],
    #     default=lambda self: 
    #         self.env['res.partner'].sudo().search([('id', '=', self.env['billing.shipping'].sudo().search([('default_shippable', '=', True)]).mapped('address_id').id)], limit=1)
    # )
    def _default_shipping_address_id(self):
        return self.env['res.partner'].sudo().search([('id', '=', self.env['billing.shipping'].sudo().search([('default_shippable', '=', True)]).mapped('address_id').id)], limit=1)
    
    shipping_address_id = fields.Many2one(
        'res.partner', 'Shipping Address',
        compute="_compute_shipping_address_id", store=True, readonly=False,
        domain=lambda self: [
            ('id', 'in', self.env['billing.shipping'].sudo().search([('shippable', '=', True)]).mapped('address_id').ids)
        ],
        #default=_default_shipping_address_id
    )

    billing_address_id = fields.Many2one(
        'res.partner', 'Billing Address',
        compute="_compute_billing_address_id", store=True, readonly=False,
        domain=lambda self: [
            ('id', 'in', self.env['billing.shipping'].sudo().search([('billable', '=', True)]).mapped('address_id').ids)
        ],
        # default=lambda self: 
        #     self.env['res.partner'].sudo().search([('id', '=', self.env['billing.shipping'].sudo().search([('default_billable', '=', True)]).mapped('address_id').id)], limit=1)
    )
    
    @api.depends('company_id')
    def _compute_billing_address_id(self):
        for employee in self:
            address = employee.company_id.partner_id.address_get(['default'])
            self.billing_address_id = address['default'] if address else False
    
    @api.depends('company_id')
    def _compute_shipping_address_id(self):
        for employee in self:
            address = employee.company_id.partner_id.address_get(['default'])
            self.shipping_address_id = address['default'] if address else False
    
    @api.onchange('partner_id')
    def onchange_partner_id(self):
        for rec in self:
            rec.ship_via = rec.partner_id.ship_via
            rec.fob_selection = rec.partner_id.fob_selection
            rec.FOB = rec.partner_id.FOB
            rec.payment_term_id = rec.partner_id.property_supplier_payment_term_id.id
            rec.currency_id = rec.partner_id.property_purchase_currency_id
    
    @api.onchange('ship_via')
    def onchange_ship_via(self):
        for rec in self:
            rec.partner_id.ship_via = rec.ship_via

    #removed the lock functionality
    # def button_confirm(self):
    #     res = super(PurchaseOrderPO, self).button_confirm()
    #     if res:
    #         self.write({'state': 'done', 'priority': '0'})
    #     return res

    def print_purchase_report(self):
        wizard_action = self.env["ir.actions.act_window"]._for_xml_id("edp_purchase_module.view_purchase_report_act_window")
        wizard_action.update({
            'context': {'default_po_ids': self.ids}
        })
        return wizard_action