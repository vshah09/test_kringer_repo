from odoo import fields, models, _


class SlideChannelPartner(models.Model):
    _inherit = 'slide.channel.partner'

    employee_id = fields.Char('Employee ID',store=True,compute='_compute_employee_id')



    def _compute_employee_id(self):
        for rec in self:

            user = self.env['res.users'].sudo().search([('partner_id', '=', rec.partner_id.id)], limit=1)
            rec.employee_id = user.employee_id.employee_id_custom
