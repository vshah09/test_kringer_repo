from odoo import models, fields, api

class HrEmployee(models.Model):
    _inherit = 'hr.employee'


    

    workorder_ids = fields.Many2many('mrp.workorder', compute='_compute_current_workcenter_id')
    current_workcenter_id= fields.Many2many('mrp.workcenter', string='Current Work Center', compute='_compute_current_workcenter_id')
    job_order_ids = fields.Many2many('job.order', compute='_compute_current_workcenter_id')
    release_order_ids = fields.Many2many('release.order', compute='_compute_current_workcenter_id')
    mo_ids =  fields.Many2many('mrp.production',string="MO",compute='_compute_current_workcenter_id')



    

# This Function is getting all employees they are currently working on the  workcenter, which job order and which release order 
    def _compute_current_workcenter_id(self):

        for rec in self:

            
            workcenters = self.env['mrp.workcenter'].search([])
            rec.workorder_ids = None
            rec.current_workcenter_id = None
            rec.job_order_ids = None
            rec.release_order_ids = None
            rec.mo_ids = None
            for workcenter in workcenters:
                if rec.id in workcenter.employee_ids.ids:

                    
                    for workorder in workcenter.order_ids:
                       
                       

                        if rec.id in workorder.employee_ids.ids:

                          
                            rec.workorder_ids =  [(4, workorder.id)]
                            rec.current_workcenter_id =  [(4,  workcenter.id)]
                            rec.job_order_ids =  [(4,  workorder.job_order_id.id)]
                            rec.release_order_ids = [(4,  workorder.release_order_id.id)]
                            rec.mo_ids = [(4,  workorder.production_id.id)]


                           
                            

