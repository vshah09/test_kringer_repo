from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # vendor_no = fields.Integer(string="Vendor No", required=True, unique=True)

    # @api.constrains('vendor_no')
    # def _check_unique_vendor_number(self):
    #     for rec in self:
    #         existing_rec = self.search([('vendor_no', '=', rec.vendor_no), ('id', '!=', rec.id)])
    #         if existing_rec:
    #             raise ValidationError(_('A vendor with this vendor number already exists. Please choose a unique vendor number.'))
    

    vendor_no = fields.Char(string='Vendor Number',readonly=True)
    ship_via = fields.Many2one('shipping.information')
    
    fob_selection = fields.Selection([
        ('kringer','KRINGER INDUSTRIAL'),
        ('supplier','Supplier'),
    ],default='kringer')


    # Adding F.O.B field for information 
    FOB=fields.Char(string="F.O.B",default="KRINGER INDUSTRIAL")
    
    @api.onchange('fob_selection')
    def _onchnage_fob_selection(self):
        for rec in self:
            print(rec.fob_selection)
            if rec.fob_selection == 'kringer':
                rec.FOB = "KRINGER INDUSTRIAL"
            else:
                rec.FOB = rec.name
    # @api.model
    # def create(self, vals):
    #     # if vals.get('vendor_no', '0000') == '0000':
    #     #     vals['vendor_no'] = self.env['ir.sequence'].next_by_code('vendor.no.sequence') or '/'
    #     # return super(ResPartner, self).create(vals)
    #     res = super(ResPartner, self).create(vals)
        
    #     if not res.vendor_no and res.supplier_rank>0:
    #         res.vendor_no = self.env['ir.sequence'].next_by_code('vendor.no.sequence') or '/'
         
    #     return res
    
    # [FIXMEMIG18]
    @api.model_create_multi
    def create(self, vals_list):
        # if vals.get('vendor_no', '0000') == '0000':
        #     vals['vendor_no'] = self.env['ir.sequence'].next_by_code('vendor.no.sequence') or '/'
        # return super(ResPartner, self).create(vals)
        records = super(ResPartner, self).create(vals_list)
        
        for res in records:            
            if not res.vendor_no and res.supplier_rank>0:
                res.vendor_no = self.env['ir.sequence'].next_by_code('vendor.no.sequence') or '/'
         
        return records