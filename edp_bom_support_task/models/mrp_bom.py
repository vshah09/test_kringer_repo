# -*- coding: utf-8 -*-

from odoo import fields, models, api, _


class MrpBomInheirted(models.Model):
    _inherit = 'mrp.bom'

    project_id = fields.Many2one('project.project', "Project")
    project_task_ids = fields.One2many('project.task', 'mrp_bom_id', 'Support Tasks',copy=True)
    
    @api.model_create_multi
    def create(self, vals_list):
        records = super(MrpBomInheirted,self).create(vals_list)    
        for mrp_bom in records:
            if len(self.env['project.task'].search([('mrp_bom_id','=',mrp_bom.id),('display_type','=','line_section')]))==0:
                product_id = self.env['product.product'].search([('product_tmpl_id','=',mrp_bom.product_tmpl_id.id)],limit=1).id

                self.env['project.task'].create({
                    'mrp_bom_id':mrp_bom.id,
                    'name':'Engineering Task',
                    'display_type':'line_section',
                    'sequence': 0,
                    'project_id':mrp_bom.sale_order_id.mrp_bom_project_id.id,
                    'product_tmpl_id':product_id
                    })
                
                self.env['project.task'].create({
                    'mrp_bom_id':mrp_bom.id,
                    'name':'Shop Floor Task',
                    'display_type':'line_section',
                    'sequence': 50,
                    'project_id':mrp_bom.sale_order_id.mrp_bom_project_id.id,
                    'product_tmpl_id':product_id
                    })
        return records

    def write(self,vals):
        res = super(MrpBomInheirted, self).write(vals)
        for rec in self:
            # The code block you provided is iterating over a list of project tasks related to a
            # specific `mrp.bom` record.
            i=0
            task_ids=self.env['project.task'].search([('mrp_bom_id', '=',rec.id)])
            for task in task_ids:
                i+=1 
                if task.name=='Engineering Task':
                    task.sequence=0
                elif task.name=='Shop Floor Task':
                    task.sequence=50
                    i=50
                else:
                    task.sequence=i 

        return res