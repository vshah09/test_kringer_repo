from odoo import models, fields, _,api


class JobOrderInheirted(models.Model):
    _inherit = 'job.order'


    # @api.model
    # def create(self, vals):
        
    #     rec = super(JobOrderInheirted,self).create(vals) 
    #     print(vals)   
        
    #     self.env['project.task'].create({
    #         'job_order_id':rec.id,
    #         'name':'Engineering Task',
    #         'display_type':'line_section',
    #         'project_id': rec.sale_order_id.project_id.id,
    #         'sequence': 0,})
        
    #     self.env['project.task'].create({
    #         'job_order_id':rec.id,
    #         'name':'Shop Floor Task',
    #         'display_type':'line_section',
    #         'project_id': rec.sale_order_id.project_id.id,
    #         'sequence': 50,})
    #     return rec
    
    @api.model_create_multi
    def create(self, vals_list):
        
        records = super(JobOrderInheirted,self).create(vals_list) 
        
        
        
        for rec in records:  
        
            self.env['project.task'].create({
                'job_order_id':rec.id,
                'name':'Engineering Task',
                'display_type':'line_section',
                'project_id': rec.sale_order_id.project_id.id,
                'sequence': 0,})
            
            self.env['project.task'].create({
                'job_order_id':rec.id,
                'name':'Shop Floor Task',
                'display_type':'line_section',
                'project_id': rec.sale_order_id.project_id.id,
                'sequence': 50,})
            
        return records

    