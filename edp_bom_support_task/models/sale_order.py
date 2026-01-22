# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class SaleOrderInherited(models.Model):
    _inherit = 'sale.order'

    mrp_bom_project_id= fields.Many2one('project.project', "Project")

    @api.model_create_multi
    def create(self,vals_list):
        #It will create a project for sale orders and will assign the associated bom task to that project
        orders = super(SaleOrderInherited,self).create(vals_list)
        for so in orders:
            project = self.env['project.project'].create({
                'partner_id': so.partner_id.id if so.partner_id else False,
                'name': so['name'],
                'is_kringer_project': True,
            })
            so.mrp_bom_project_id = project.id
        return orders

    def action_confirm(self):
        self.ensure_one()
        res = super(SaleOrderInherited, self).action_confirm()
        
        eng_task_sequence=1
        shop_task_seqeunce=51
        flag=False
        sequence_value=eng_task_sequence

        for order in self.order_line:
            if order.display_type in ['line_section','line_note']:
                continue

            mrp_bom_id = self.env['mrp.bom'].search([('sale_order_id', '=', order.order_id.id),
                                                    ('product_tmpl_id', '=', order.product_id.product_tmpl_id.id),('bom_details','=','estimated')], limit=1).id
            tasks=self.env['project.task'].search([('mrp_bom_id','=',mrp_bom_id)])
            
            # It will iterate through task created in each bill of materials, It will copy them into the job order with the associated product id
            for task in tasks:
                if task.name == 'Shop Floor Task':
                    flag=True
                    sequence_value=shop_task_seqeunce
                if task.display_type!='line_section':
                    vals={
                        'job_order_id' :self.job_order_id.id,
                        'name':task.name,
                        'allocated_hours':task.allocated_hours,
                        'sequence': sequence_value,
                        'product_tmpl_id' : order.product_id.id,
                        'project_id': self.job_order_id.project_id.id,
                    }  
                    self.env['project.task'].create(vals) 
                sequence_value = shop_task_seqeunce  if flag else eng_task_sequence
                shop_task_seqeunce += 1 if flag else 0 
                eng_task_sequence += 0 if flag else 1
            else:
                flag = False
        return res