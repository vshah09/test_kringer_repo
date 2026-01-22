from odoo import models, fields, api


class PrepOperationWizard(models.TransientModel):
    _name = 'product.prep.operation.wizard'
    _description = "product.prep.operation.wizard"


    product_tmpl_id = fields.Many2one('product.template', 'Product')
    product_prep_operation_line_wizard_ids = fields.One2many('product.prep.operation.line.wizard', 'product_prep_operation_wizard_id',
                                                     'Prep Operation')
    
    @api.model
    def default_get(self, fields):
        result = super(PrepOperationWizard, self).default_get(fields)
        names = []
        if 'product_tmpl_id' in result:
            existing_prep_operations = self.env['product.prep.operation'].search([('product_tmpl_id','=',result['product_tmpl_id'])])
            names = existing_prep_operations.mapped('name')
        prep_operations = self.env['prep.operation'].search([('name','not in',names)])
        line_value_list = []
        for prep_operation in prep_operations:
            record_data = (0, 0, {
                'name': prep_operation.name,
                'hit_time': prep_operation.hit_time,
                'no_hits': prep_operation.no_hits,
                'no_men': prep_operation.no_men,
                'setup_time': prep_operation.setup_time,
                'short_name': prep_operation.short_name,
                'prep_sequence' : 0,
                'mrp_workcenter_id': prep_operation.mrp_workcenter_id.id if prep_operation.mrp_workcenter_id else False
            })
            line_value_list.append(record_data)
        result['product_prep_operation_line_wizard_ids'] = line_value_list

        return result

    def action_add_operation(self):
        for prep_operation in self.product_prep_operation_line_wizard_ids:
            if prep_operation.select_operation:
                prep_operation_id = self.env['prep.operation'].search([('name','=',prep_operation.name)],limit=1)
                product_prep_operation_record = self.env['product.prep.operation'].create({
                    'product_tmpl_id' : self.product_tmpl_id.id,
                    'prep_operation_id': prep_operation_id.id,
                    'hit_time': prep_operation.hit_time,
                    'no_hits': prep_operation.no_hits,
                    'no_men': prep_operation.no_men,
                    'setup_time': prep_operation.setup_time,
                    'short_name': prep_operation.short_name,
                    'prep_sequence' : prep_operation.prep_sequence,
                    'mrp_workcenter_id': prep_operation.mrp_workcenter_id.id if prep_operation.mrp_workcenter_id else False
                })

                message = f"New Prep Operation added: {prep_operation.name} "
                self.product_tmpl_id.message_post(body=message)

                

                



                

                


class PrepOperationLineWizard(models.TransientModel):
    _name = 'product.prep.operation.line.wizard'
    _description = "product.prep.operation.line.wizard"


    product_prep_operation_wizard_id = fields.Many2one('product.prep.operation.wizard', 'Prep Operation')
    name = fields.Char('Name')
    hit_time = fields.Float('Hit Time', default=1)
    no_hits = fields.Float('No.Of Hits', default=1)
    no_men = fields.Float('No Of Men', default=1)
    setup_time = fields.Float('Set Up Time', default=30)
    short_name = fields.Char('Shor Name')
    prep_sequence = fields.Integer('Sequence')
    run_time = fields.Float('Run Time', compute="_compute_runt_time")
    mrp_workcenter_id = fields.Many2one('mrp.workcenter', 'Work Center')
    select_operation = fields.Boolean('Select')

    @api.depends('hit_time', 'no_hits', 'no_men')
    def _compute_runt_time(self):
        for rec in self:
            rec.run_time = rec.hit_time * rec.no_hits * rec.no_men
