from odoo import api, fields, models
from odoo.exceptions import  UserError

class DocumentsDocument(models.Model):
    _inherit = 'documents.document'

    obsolete = fields.Boolean(string='Obsolete', default=False)

    def action_mark_obsolete(self):
        for rec in self:
            rec.write({'obsolete': True})
            rec.message_post(body="Document marked as Obsolete.")

    def write(self, vals):
        for rec in self:
            if rec.obsolete:
                raise UserError("This document is obsolete and cannot be modified.")
        return super(DocumentsDocument, self).write(vals)