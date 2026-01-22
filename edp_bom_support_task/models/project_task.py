# -*- coding: utf-8 -*-

from odoo import fields, models, api, _


class ProjectProject(models.Model):
    _inherit = 'project.project'

    is_kringer_project = fields.Boolean('Kringer Project')

class ProjectTask(models.Model):
    _inherit = 'project.task'
   
    @api.depends('job_order_id')
    def _compute_product_ids(self):
        for rec in self:
            #It will make sure the domain of the product in the task is based on job order it is associated with.
            sale_order_lines = self.env['sale.order.line'].search([('job_order_id', '=', self.job_order_id.id)])
            
            if sale_order_lines:
                product_ids = sale_order_lines.mapped('product_id.id')
                rec.product_ids = [(6, 0, product_ids)]
            else:
                rec.product_ids = [(6,0,[])]
                
    product_ids = fields.Many2many('product.product', compute='_compute_product_ids', compute_sudo = True) 
    product_tmpl_id = fields.Many2one(string="Product", comodel_name='product.product', domain="[('id', 'in', product_ids)]")
    mrp_bom_id = fields.Many2one('mrp.bom', 'Mrp Bom')
    is_kringer_task = fields.Boolean('Kringer Task')
    is_bom_locked = fields.Boolean('Bom locked',related='mrp_bom_id.is_bom_locked')
    
    @api.model_create_multi
    def create(self, vals_list):
        tasks = super(ProjectTask, self).create(vals_list)
       
        for task in tasks:
            # if task.mrp_bom_id:
            #     print("task.mrp_bom_id:",task.mrp_bom_id)
            #     task.project_id = task.mrp_bom_id.project_id.id if task.mrp_bom_id.project_id else False
            #     print("task.project_id:",task.project_id)
            task.is_kringer_task = True if task.mrp_bom_id else False
        return tasks
    
    display_type = fields.Selection([
        ('line_section', "Section"),
        ('line_note', "Note")], default=False, help="Technical field for UX purpose.")

    sequence = fields.Integer(string='Sequence', default=0)    

    def action_import_engineering_task_bom(self):
        view_id = self.env.ref('edp_sales_module.view_import_engineering_task').id 
        support_task_id = self.env.context.get('active_id')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Import Engineering tasks'),
            'res_model': 'import.engineering.task.wizard',
            'view_mode': 'form',
            'target':'new',
            'views': [[view_id, 'form']],
            'context' : {
                'mrp_bom_id': support_task_id
            }
        }
    
    def action_import_shop_floor_task_bom(self):
        view_id = self.env.ref('edp_sales_module.view_import_shop_floor_task').id
        support_task_id = self.env.context.get('active_id')
        return {
            'type': 'ir.actions.act_window',
            'name': _('Import Shop Floor tasks'),
            'res_model': 'import.shop.floor.task.wizard',
            'view_mode': 'form',
            'target':'new',
            'views': [[view_id, 'form']],
            'context' : {
                'mrp_bom_id': support_task_id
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