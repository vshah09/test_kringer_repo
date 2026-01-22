from odoo import api, fields, models

class BillingShippingAddress(models.Model):
    _name = 'billing.shipping'
    _description = "Adding billing and shipping location menu in purchase module"

    name = fields.Many2one('res.partner', string="Company")
    billable = fields.Boolean(default=False)
    shippable = fields.Boolean(default=False)
    default_billable = fields.Boolean(string="Default Billable", default=False)
    default_shippable = fields.Boolean(string="Default Shippable", default=False)

    company_id = fields.Many2one('res.company', 'Company')
    address_id = fields.Many2one('res.partner', 'Company', compute="_compute_address_id", store=True, readonly=False,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    
    @api.depends('company_id')
    def _compute_address_id(self):
        for employee in self:
            address = employee.company_id.partner_id.address_get(['default'])
            employee.address_id = address['default'] if address else False
    
    
    # @api.depends('company_id')
    # def _compute_name(self):
    #     for rec in self:
    #         rec.name=self.address_id.id

    @api.onchange('default_billable')
    def _onchange_default_billable(self):
        if self.default_billable:
            existing_records = self.search([('default_billable', '=', True)])
            for record in existing_records:
                if record.id != self.id:
                    record.default_billable = False

    @api.onchange('default_shippable')
    def _onchange_default_shippable(self):
        if self.default_shippable:
            existing_records = self.search([('default_shippable', '=', True)])
            for record in existing_records:
                if record.id != self.id:
                    record.default_shippable = False

