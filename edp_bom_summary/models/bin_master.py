from odoo import models, fields, api

class BinMaster(models.Model):
    _name = 'bin.master'
    _description = 'Bin Master'

    # Define fields
    length = fields.Float(string='Length')
    width = fields.Float(string='Width')
    height = fields.Float(string='Height', default=48)
    prefix = fields.Char(string='Prefix',default= 'BIN')
    name = fields.Char(string='Name', compute='_compute_name', store=True)

    # Compute function to generate the name
    @api.onchange('length', 'width', 'height', 'prefix')
    @api.depends('length', 'width', 'height', 'prefix')
    def _compute_name(self):
        for bin_rec in self:
            name = f"{bin_rec.prefix}: {bin_rec.height} X {bin_rec.length} X {bin_rec.width}"
            bin_rec.name = name

