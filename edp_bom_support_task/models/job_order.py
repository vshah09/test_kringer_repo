# -*- coding: utf-8 -*-

from odoo import fields, models, api, _


class JobOrderInherit(models.Model):
    _inherit = 'job.order'
    
    dynamic_product_ids = fields.Many2many('product.template')

    # this will substact engineering task and shop floor task section title's count which is not an actual task.
    @api.depends('project_task_ids')
    def _compute_tasks_count(self):
        for rec in self:
            if rec.project_task_ids:
                rec.tasks_count = len(rec.project_task_ids.filtered(lambda task: task.display_type!='line_section'))
            else:
                rec.tasks_count = 0
    
    # this will filter out the actual tasks only , not the line sections such as engineering task and shop floor task
    def action_view_task(self):
        action = {
            'domain': [('id', 'in', self.project_task_ids.ids),('display_type','!=','line_section')],
            'name': 'Support Task',
            'view_mode': 'list,form',
            'res_model': 'project.task',
            'type': 'ir.actions.act_window',
        }
        return action
    
    def write(self,vals):
        """
        The function updates the sequence field of project tasks based on their name in a job order.
        
        :param vals: The "vals" parameter is a dictionary that contains the field names and their
        corresponding values that you want to update in the record(s) of the current model
        """
        res = super(JobOrderInherit, self).write(vals)
        
        for rec in self:

            # This code block is updating the sequence field of project tasks based on their name in a
            # job order.
            i=0
            task_ids=self.env['project.task'].search([('job_order_id', '=',rec.id)])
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