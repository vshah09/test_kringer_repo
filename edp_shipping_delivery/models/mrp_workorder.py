from odoo import api, fields, models

class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    lot_producing_id = fields.Many2one('stock.lot', related='production_id.lot_producing_id',store=True)
    
    @api.depends('state')
    def onchange_state(self):
        for rec in self:
            print(rec.state)
            print(rec.lot_producing_id)

    def write(self,vals):
        res = super(MrpWorkorder, self).write(vals)
        for rec in self:
            if 'state' not in vals:
                if rec.lot_producing_id:
                    rec.lot_producing_id.create_or_update_job_wise_ids()
        return res 