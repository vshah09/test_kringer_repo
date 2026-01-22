from odoo import models, fields, api, _
from itertools import groupby

class MrpWorkcenter(models.Model):
    _inherit = "mrp.workcenter"

    multi_workorder_ids = fields.One2many(
        'mrp.workorder',  # Same model
        compute='_compute_multi_workorder_ids',
        string='Related Work Centers'
    )

    # Compute function to fetch related records based on the current record's ID
    def _compute_multi_workorder_ids(self):
        for record in self:
            # Fetch records dynamically based on the work center ID
            related_records = self.env['mrp.workorder'].search([
                ('workcenter_id', '=', record.id),
                ('job_order_id','!=',False),
                ('state', 'in', ['progress', 'ready', 'waiting', 'pending']),
                ('production_state', '!=', 'draft')], order="kringer_priority ASC")
            
            sorted_records = sorted(related_records, key=lambda x: x.job_order_id.id)
            sorted_records = sorted(sorted_records, key=lambda x: x.kringer_priority)
            # sorted_records = sorted(related_records, key=lambda x: (x.job_order_id.id, x.kringer_priority))


            non_zero_priority = filter(lambda x:x.kringer_priority!=0, sorted_records)
            zero_priority = filter(lambda x:x.kringer_priority==0, sorted_records)

            non_zero_grouped_records = groupby(non_zero_priority, key=lambda x: x.job_order_id.id)
            zero_grouped_records = groupby(zero_priority, key=lambda x: x.job_order_id.id)
            # grouped_records = groupby(sorted_records, key=lambda x: x.job_order_id.id and x.kringer_priority==0)

            record.multi_workorder_ids = [(5, 0, 0)]  # Clear existing related_records
            for group_key, group_records in non_zero_grouped_records:
                records_to_add = [(4, related.id) for related in group_records]
                record.write({'multi_workorder_ids': records_to_add})
            
            for group_key, group_records in zero_grouped_records:
                records_to_add = [(4, related.id) for related in group_records]
                record.write({'multi_workorder_ids': records_to_add})
            

