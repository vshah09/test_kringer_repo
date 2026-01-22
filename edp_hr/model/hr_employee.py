# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models,_


class HrEmployee(models.Model):
    _inherit = 'hr.employee'


    employee_id_custom=fields.Char('Employee ID',readonly=True, default='New')


    @api.model
    def default_get(self, default_fields):
        res = super(HrEmployee, self).default_get(default_fields)
        # Defalut seted hourly cost of the employee
        res['hourly_cost'] = 22
        return res
    
    @api.model_create_multi    
    def create(self, vals_list):
        sequence_obj = self.env['ir.sequence']
        
        for vals in vals_list:
            if not vals.get('employee_id_custom') or vals['employee_id_custom'] == _('New'):
                vals['employee_id_custom'] = sequence_obj.next_by_code('kringer.employee.id') or _('New')
        
        return super(HrEmployee, self).create(vals_list)

    # @api.model
    # def create(self, vals):
    #     if not vals.get('employee_id') or vals['employee_id'] == _('New'):
    #         vals['employee_id'] = self.env['ir.sequence'].next_by_code('kringer.employee.id') or _('New')
    #     return super(HrEmployee, self).create(vals)

    def add_training_button(self):
       selected_employee_ids = self.ids
        
       return {
            'name': 'Add Training',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.resume.line.wizard',
            'view_mode': 'form',
            'view_type': 'form',
            # 'views': [(action.id, 'form')],
            'target': 'new',
            'context': {'default_employee_ids': selected_employee_ids},
    }


   

         


        


