from odoo import models, fields, _,api


class ProjectTask(models.Model):
    _inherit = 'project.task'

    # adding display type to make it have section 
    display_type = fields.Selection([
        ('line_section', "Section"),
        ('line_note', "Note")], default=False, help="Technical field for UX purpose.")


    # added this for making is movable.
    sequence = fields.Integer(string='Sequence', default=0)

    # @api.model
    # def create(self, vals):
    #     if 'sequence' in vals:
    #         job_order_id = vals.get('job_order_id')
            
    #         existing_task = self.env['project.task'].search([('name', '=', 'Shop Floor Task'), ('job_order_id', '=', job_order_id)], limit=1)
    #         print(existing_task)
    #         max_sequence = existing_task.sequence if existing_task else 0


    #         # Modify the sequence value as per your requirement

    #         # modified_sequence = max_sequence - 1
    #         print(max_sequence)
    #         modified_sequence = self.env['project.task'].search_count([('sequence', '<=', max_sequence), ('job_order_id', '=', job_order_id)])
    #         print(modified_sequence)
    #         vals['sequence'] = modified_sequence

    #     return super(ProjectTask, self).create(vals)

    

    def action_import_engineering_task(self):
        view_id = self.env.ref('edp_sales_module.view_import_engineering_task').id
        support_task_id = self.env.context.get('active_id')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Import Engineering tasks'),
            'res_model': 'import.engineering.task.wizard',
            'view_mode': 'form',
            # 'domain': ['|', ('bom_id', '=', False), ('bom_id.active', '=', True)],
            'target':'new',
            'views': [[view_id, 'form']],
            'context' : {
                'job_order_id': support_task_id
            }
        }
    
    def action_import_shop_floor_task(self):
        view_id = self.env.ref('edp_sales_module.view_import_shop_floor_task').id
        support_task_id = self.env.context.get('active_id')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Import Shop Floor tasks'),
            'res_model': 'import.shop.floor.task.wizard',
            'view_mode': 'form',
            # 'domain': ['|', ('bom_id', '=', False), ('bom_id.active', '=', True)],
            'target':'new',
            'views': [[view_id, 'form']],
            'context' : {
                'job_order_id': support_task_id
            }
        }
    def open_custom_form(self):
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'project.task',
            'res_id': self.id,
            'view_id': self.env.ref('project.view_task_form2').id,
            'target': 'current',
        }
    
    @api.model_create_multi
    def create(self, vals_list):
        tasks = super(ProjectTask,self).create(vals_list)
      
        return tasks