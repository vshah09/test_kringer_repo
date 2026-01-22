from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class ProductPrepOperation(models.Model):
    _name = 'product.prep.operation'
    _description = "Product Prep Operation"

    product_tmpl_id = fields.Many2one('product.template', 'Product')
    name = fields.Char(related = 'prep_operation_id.name',string='Prep Operation',store=True)
    hit_time = fields.Float('Hit Time', default=1)
    no_hits = fields.Float('No.Of Hits', default=1)
    no_men = fields.Float('No Of Men', default=1)
    setup_time = fields.Float('Set Up Time', default=30)
    short_name = fields.Char('Short Name')
    prep_sequence = fields.Integer('Sequence')
    run_time = fields.Float('Run Time', compute="_compute_runt_time")
    mrp_workcenter_id = fields.Many2one('mrp.workcenter', 'Work Center')
    prep_operation_id = fields.Many2one('prep.operation',"Prep Operation Id")

    @api.depends('hit_time', 'no_hits', 'no_men')
    def _compute_runt_time(self):
        for rec in self:
            rec.run_time = rec.hit_time * rec.no_hits * rec.no_men


    @api.constrains('prep_sequence')
    def _check_unique_prep_sequence(self):
        for record in self:
            if record.prep_sequence == 0:
                raise ValidationError(_("Prep Sequence must be non zero."))
            if record.prep_sequence:
                existing_records = self.search([('prep_sequence', '=', record.prep_sequence), ('id', '!=', record.id),('product_tmpl_id','=',record.product_tmpl_id.id)])
                if existing_records:
                    raise ValidationError(_("Prep Sequence must be unique. Record with " + str(record.prep_sequence)+" already exists."))

    # @api.constrains('name')
    # def _check_unique_name(self):
    #     for record in self:
    #         if record.name:
    #             existing_records = self.search([('name', '=', record.name), ('id', '!=', record.id)])
    #             if existing_records:
    #                 raise ValidationError(_("Prep Operation name must be unique."))


    # Checking the existence of mrp_workcenter_id if it is not imported , it will fetch from the current work center id based on the operation
    @api.model_create_multi
    def create(self, vals_list):
        product_prep_operations = super(ProductPrepOperation,self).create(vals_list)
        for product_prep_operation in product_prep_operations:
            if not product_prep_operation.mrp_workcenter_id:
                product_prep_operation.mrp_workcenter_id = product_prep_operation.prep_operation_id.mrp_workcenter_id.id if product_prep_operation.prep_operation_id.mrp_workcenter_id else False
        return product_prep_operations
    
   

    def action_remove_prep_operation(self):
        for record in self:
            
            # Log the removal in the product's chatter
            if record.product_tmpl_id:
                record.product_tmpl_id.message_post(
                    body=f"Prep Operation '{record.name}' (ID: {record.id}) has been removed."
                )
            
            # Perform the unlink (deletion)
            record.unlink()