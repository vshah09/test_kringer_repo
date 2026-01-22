from odoo import api, fields, models

class MrpRoutingPrepOperationWizard(models.TransientModel):
    _name = 'mrp.routing.prep.operation.wizard'
    _description = 'MRP Routing Prep Operation Wizard'

    mrp_routing_workcenter_id = fields.Many2one(
        'mrp.routing.workcenter',
        string='Routing Workcenter',
        required=True,
    )
    operation = fields.Char("Operation Name",related='mrp_routing_workcenter_id.name')
    hit_time = fields.Float(string='Hit Time')
    no_hits = fields.Float(string='No of Hits')
    no_men = fields.Float(string='No of Men')
    run_time = fields.Float('Run Time', compute="_compute_runt_time")
    setup_time = fields.Float('Set Up Time')

    @api.depends('hit_time', 'no_hits', 'no_men')
    def _compute_runt_time(self):
        for rec in self:
            rec.run_time = rec.hit_time * rec.no_hits * rec.no_men

    @api.onchange('mrp_routing_workcenter_id')
    def _onchange_mrp_routing_workcenter_id(self):
        for rec in self:
            if rec.mrp_routing_workcenter_id:
                rec.hit_time, rec.no_hits, rec.no_men = [float(val) for val in rec.mrp_routing_workcenter_id.run_time_data.split('*')]
                
                rec.setup_time = rec.mrp_routing_workcenter_id.setup_time 
            # Calculate values based on run_time_data, setup_time, etc.
            # Update hit_time, no_hits, no_men accordingly
            # ...

    def apply_action(self):
        for rec in self:
            if rec.mrp_routing_workcenter_id:
            # Update mrp_routing_workcenter_id with the calculated values
                rec.mrp_routing_workcenter_id.write({
                    'setup_time': rec.setup_time,
                    'time_cycle_manual': rec.run_time,
                    'run_time_data': '*'.join([str(rec.hit_time),str(rec.no_hits),str(rec.no_men)]),
                })
    
