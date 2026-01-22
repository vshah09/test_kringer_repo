from odoo import fields,models,api

class ResPartner(models.Model):
    _inherit = 'res.partner'

    # When 'show_name_only' is passed as context it will return the name as name only
    def _get_contact_name(self, partner, name):
        if self._context.get('show_name_only'):
            return name
        else:
            return "%s, %s" % (partner.commercial_company_name or partner.sudo().parent_id.name, name)
    
    
    # @api.depends('is_company', 'name', 'parent_id.display_name', 'type', 'company_name')
    # def _compute_display_name(self):
    #     # overrriding the model's compute function so when user type is contact it would show only the name of the contact instead of company,name
 
       
    #     for partner in self:
    #         if partner.type != 'contact':
                
    #             partners = self.env['res.partner'].browse([partner.id])
    #             names = dict(partners.with_context({}).name_get())
 
    #             partner.display_name = names.get(partner.id)

                
    #         else:
    #             partner.display_name = partner.name
                
                
    @api.depends('is_company', 'name', 'parent_id.display_name', 'type', 'company_name')
    def _compute_display_name(self):
        super()._compute_display_name()
        for partner in self:
            if partner.type != 'contact':
                partners = self.env['res.partner'].browse([partner.id])
            else:
                if partner.company_type != 'company':
                     partner.display_name = partner.name
                
                    
                