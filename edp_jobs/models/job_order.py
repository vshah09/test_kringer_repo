from odoo import models, fields, api, _
from odoo.exceptions import  ValidationError

class JobOrder(models.Model):
    _inherit = 'job.order'

    engineer_contact                =       fields.Many2one('res.partner',      related='sale_order_id.engineer_id')
    eng_contact_phone               =       fields.Char(string="Phone",         related='sale_order_id.engineer_id.phone')
    eng_contact_mobile              =       fields.Char(string="Mobile",        related='sale_order_id.engineer_id.mobile')
    eng_contact_email               =       fields.Char(string="Email",         related='sale_order_id.engineer_id.email')
    currency_id                     =       fields.Many2one('res.currency',     related='sale_order_id.currency_id',string="Currency",track_visibility='onchange')
    
    # customer Information
    customer_id                     =       fields.Many2one('res.partner',      related='sale_order_id.partner_id',string="CUSTOMER",track_visibility='onchange')
    country_id                      =       fields.Many2one('res.country',      related='partner_id.country_id',readonly=True)
    state_id                        =       fields.Many2one('res.country.state',related='partner_id.state_id',readonly=True)
    street                          =       fields.Char(                        related='partner_id.street',readonly=True)
    street2                         =       fields.Char(                        related='partner_id.street2',readonly=True)
    city                            =       fields.Char(                        related='partner_id.city',readonly=True)
    zip                             =       fields.Char(                        related='partner_id.zip',readonly=True)
    phone                           =       fields.Char(                        related='partner_id.phone',readonly=True)
    email                           =       fields.Char(                        related='partner_id.email',readonly=True)
    contact_address_complete        =       fields.Char(                       related='partner_id.contact_address_complete',readonly=True)
    ship_to_id                      =       fields.Many2one('res.partner', 'Ship To', check_company=True,
                                                            states={'done': [('readonly', True)], 'cancel': [('readonly', True)]})
    # rfc                             =       fields.Char(                        related='partner_id.rfc',readonly=True)
    
    customer_pick_up                =       fields.Boolean("Customer Freight",default=False)
    ews_freight                     =       fields.Boolean("Kringer Freight",default=False)
    # freight_cost_per_load           =       fields.Float(string="Freight Cost/Load",        compute='_get_shipping_info')
    max_units_load                  =       fields.Integer("Max Units/Load")
   

    # latest_bom_ids                  =       fields.One2many('mrp.bom','job_id',string="BOM IDS",domain=[('bom_team_selection','=','ENG'),('bom_state','=','1')])
    # def action_create_costing(self):
        
        # for rec in self:
        #     self.env['job.costing'].create({
        #         'job_order_id': rec.id
        #     })
        # for rec in self.env['job.order'].search([]).ids:
        #     self.env['job.costing'].create({
        #         'job_order_id': rec
        #     })
    
    # @api.model
    # def create(self,vals):
    #     res = super(JobOrder, self).create(vals) 
    #     self.env['job.costing'].create({
    #         'job_order_id': res.id
    #     })
    #     res['rack_description'] = res.sale_order_id.rack_description
        
    #     return res
    @api.model_create_multi
    def create(self, vals_list):
        res_list = super(JobOrder, self).create(vals_list)

        job_costing_vals = [{'job_order_id': res.id} for res in res_list]
        
        # Bulk create job costing records (better performance)
        if job_costing_vals:
            self.env['job.costing'].create(job_costing_vals)

        for res in res_list:
            res.rack_description = res.sale_order_id.rack_description

        return res_list

    customer_po_no_list = fields.Char(string='Customer Po No List'
                                        ,compute='_compute_customer_po_no_list',
                                        default=lambda self: self._compute_customer_po_no_list(),store=True)
    rack_code = fields.Char('Rack Code',related='sale_order_id.rack_code')
    rack_description = fields.Char('Rack Description',store=True)
    
    
    @api.onchange('rack_description')
    def _onchange_rack_description(self):
        self.sale_order_id.write({'rack_description': self.rack_description})
    
    
    
    @api.model
    def default_get(self, fields_list):
        res = super(JobOrder, self).default_get(fields_list)
        res['rack_description'] = self.sale_order_id.rack_description
        return res
    
    
    
    def _compute_customer_po_no_list(self):
        """
        The function `_compute_customer_po_no_list` retrieves a list of customer purchase order numbers
        associated with a job order and stores them as a comma-separated string in the
        `customer_po_no_list` field.
        """
        for rec in self:
            str_value = ''
            po_ids = self.env['po.customer.order'].search([('job_order_id','=',rec.id)])
            if po_ids:
                str_value = ','.join(po_ids.mapped('po_id'))
            rec.customer_po_no_list = str_value
    # @api.model
    # def search(self, args, offset=0, limit=None, order=None, count=False):
    #     res = super(JobOrder , self).search(args, offset, limit, order, count)
    #     return res
    
    # @api.model
    # def search_read(self, domain=None, fields=None, offset=0, limit=None, order=None, **read_kwargs):
    #     res =  super(JobOrder , self).search_read(domain, fields, offset, limit, order)
    #     return res
        # def write(self,vals):
    #     res = super(JobOrder, self).write(vals) 

    #     for rec in self.env['job.order'].search([]).ids:
    #         self.env['job.costing'].create({
    #             'job_order_id': rec
    #         })
    #     return res

    def reset_to_draft(self):
        self.state = 'draft'

    def action_done(self):
        for move in self.mrp_production_ids.move_raw_ids.filtered(lambda m: m.state not in ['done', 'cancel']):


                if move.has_tracking == 'lot':
                    move.write({'has_tracking': 'none'})
                    move.product_id.write({'tracking': 'none'})

        res = self.mrp_production_ids.filtered(lambda mo: mo.state in {'confirmed', 'to_close', 'progress'}).button_mark_done()

       
        if res is not True:
            return res
        else:
             self.write({
            'state': 'done'
        })