from odoo import models, fields, api, _

class ReleaseOrder(models.Model):
    _inherit = 'release.order'

    



    
    # def create(self,vals):
    #     res = super(ReleaseOrder, self).create(vals) 
  
    #     cost_line = {
    #         'job_costing_id' : self.env['job.costing'].search([('job_order_id','=',res.job_order_id.id)],limit=1).id,
    #         'job_order_id' : res.job_order_id.id,
    #         'release_order_id' : res.id
    #     }
    #     self.env['job.cost.lines'].create(cost_line)
        
    #     return res
    @api.model_create_multi
    def create(self,vals_list):
        records = super(ReleaseOrder, self).create(vals_list) 
        
        for res in records:
  
            cost_line = {
                'job_costing_id' : self.env['job.costing'].search([('job_order_id','=',res.job_order_id.id)],limit=1).id,
                'job_order_id' : res.job_order_id.id,
                'release_order_id' : res.id
            }
            self.env['job.cost.lines'].create(cost_line)
        
        return records
    
    def back_to_draft(self):
        self.write({
            'state': 'draft'
        })
        job_costing_id  = self.env['job.costing'].search([('job_order_id','=', self.job_order_id.id)])
        
        if job_costing_id :
                cost_line = {
                    'job_costing_id' : job_costing_id.id,
                    'job_order_id' : self.job_order_id.id,
                    'release_order_id' : self.id
                }
                existing_cost_line = self.env['job.cost.lines'].search([
                    ('job_costing_id', '=', job_costing_id.id),
                    ('job_order_id', '=', self.job_order_id.id),
                    ('release_order_id', '=', self.id),
                ], limit=1)
                if not existing_cost_line:
                    self.env['job.cost.lines'].create(cost_line)

    # It will update the total cost currency and make it same as unit cost currency    
    @api.onchange('unit_cost_currency')
    def onchange_unit_cost_currency(self):
        for rec in self:
            rec.total_cost_currency = rec.unit_cost_currency

    def cancel_release_order(self):
        self.write({
            'state': 'cancel'
        })
        job_cost_lines = self.env['job.cost.lines'].search([('release_order_id', 'in', self.ids)])
        job_cost_lines.unlink()

        purchase_quantity_ids = self.env['purchase.quantity.allocation'].search([('release_order_id','=',self.id)])


        if purchase_quantity_ids : 
                purchase_quantity_ids.unlink()

        work_order_ids = self.env['work.order.report'].search([('release_order_id','=',self.id)])

        if work_order_ids : 
                work_order_ids.unlink()

        mrp_order_ids = self.env['mrp.production'].search([('release_order_id', '=', self.id)])

        for mrp_order_id in mrp_order_ids:
             mrp_order_id.action_cancel()




  
    
    




    def action_prep_master_built_line_by_release_order(self):
        print("innertmaster")

    