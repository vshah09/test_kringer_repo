from odoo import models, fields, api , http,_
from odoo.http import request

class JobOrder(models.Model):
    _inherit = 'job.order'

    prep_master_report_ids = fields.One2many('prep.master.report.data', 'job_order_id', 'Prep Master Reports')

    total_estimated_minute = fields.Float(
        string="Total Estimated Time(Minutes)",
        compute="_compute_total_estimated_hours",
    )

    total_real_duration_min = fields.Float(
        string="Total Real Duration (Minutes)",
        compute="_compute_total_estimated_hours",
        
    )

    

    total_estimated_hours = fields.Float(
        string="Total Estimated Time(Hours)",
        compute="_compute_total_estimated_hours",
        
    )

    


    total_real_duration_hour = fields.Float(
        string="Total Real Duration (Hours)",
        compute="_compute_total_estimated_hours",
        
    )
    
    

    @api.depends('mrp_production_ids.workorder_ids')
    def _compute_total_estimated_hours(self):
        for job in self:
            
            expected_total_min = 0.0
            expected_total_hour = 0.0
            real_total_min = 0.0
            real_total_hour = 0.0
            for mrp in job.mrp_production_ids:
                for work_order in mrp.workorder_ids:
                    real_total_min += work_order.duration 
                    real_total_hour += work_order.duration / 60
                    
                    expected_total_min += work_order.duration_expected
                    expected_total_hour += work_order.duration_expected / 60
            job.total_estimated_hours = expected_total_hour
            job.total_estimated_minute = expected_total_min 
            job.total_real_duration_min = real_total_min
            job.total_real_duration_hour = real_total_hour

    def print_schedule(self):
        wizard_action = self.env["ir.actions.act_window"]._for_xml_id("edp_job_reports.view_jobs_production_schedule_act_window")
        wizard_action.update({
            'context': {'default_job_ids': self.ids}
        })
        return wizard_action
        
    def print_purchase_status_report(self):
        wizard_action = self.env["ir.actions.act_window"]._for_xml_id("edp_job_reports.view_jobs_purchase_status_report_act_window")
        wizard_action.update({
            'context': {'default_job_ids': self.ids}
        })
        return wizard_action
    
    def print_job_material_purchase_report(self):
        wizard_action = self.env["ir.actions.act_window"]._for_xml_id("edp_job_reports.view_job_material_purchase_report_act_window")
        wizard_action.update({
            'context': {'default_job_order_ids': self.ids}
        })
        return wizard_action
    # on click of prep master report button that is displayed in job order as smart button!!
    def action_prep_master_report(self):


        # always update first data then show prep master reports

        self.action_update_prep_master_report()
        action = {
            'domain': [('job_order_id', '=', self.id)],
            'name': 'Prep Master report',
            'view_mode': 'list',
            'res_model': 'prep.master.report.data',
            'type': 'ir.actions.act_window',
            
        }
        return action


    #  this function is used for remove that perticular jobs data from prep master reports

    def remove_data_for_job_id(self,job_id_to_remove):
        
        records_to_remove = self.env['prep.master.report.data'].search([('job_order_id', '=', job_id_to_remove)])
        records_to_remove.unlink()


    # this function is used for get total of engineering release qty
    def engineering_release_qty(self,job_id):
       
            release_order_ids = self.env['release.order'].search([('job_order_id', '=', job_id),('state', 'not in', ['draft', 'engineering'])])
            total_engi_release_qty = 0.0

            for release_order in release_order_ids:

                total_engi_release_qty += release_order.engi_release_qty

            return total_engi_release_qty

        
        

       
# update prep master report data
    def action_update_prep_master_report(self):

        
            self.remove_data_for_job_id(self.id)

            for order in self:
                for line in order.order_line:

                    mrp_bom_id = self.env['mrp.bom'].search([('sale_order_id', '=', line.order_id.id),
                                                    ('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),('bom_details','=','engineering')], limit=1)

                   
                    if mrp_bom_id.operation_ids:
                        for operation in mrp_bom_id.operation_ids :
                                prep_master_report_vals = {
                                        'job_order_id': self.id,
                                        'sale_order_id':line.order_id.id,
                                        'sale_order_line':line.id,
                                        'mrp_bom_id':mrp_bom_id.id,
                                        'mrp_bom_line_id':operation.bom_id.bom_line_ids[0].id,
                                        # 'mrp_bom_prep_operation_id':operation.id,
                                        'mrp_workcenter_id':operation.workcenter_id.id,
                                        'mrp_operation_name':operation.name,
                                        'prep_sequence':operation.prep_sequence,
                                        'detail_no':operation.bom_id.bom_line_ids[0].detail_no,
                                        'bom_width':operation.bom_id.bom_line_ids[0].bom_width,
                                        'bom_length':operation.bom_id.bom_line_ids[0].bom_length,
                                        'unit_qty':operation.bom_id.product_qty,
                                        'product_id':operation.bom_id.bom_line_ids[0].product_id.id,
                                        'release_flag':False
                                        

                                    }


                                total_engi_release_qty = self.engineering_release_qty(prep_master_report_vals['job_order_id'])

                                prep_master_report_vals['eng_release_qty'] = total_engi_release_qty


                                mrp_production = self.env['mrp.production'].search([('job_order_id','=',prep_master_report_vals['job_order_id'])])
                                if mrp_production:
                                    qty = 0.0
                                    for mrp in mrp_production:
                                        if mrp.workorder_ids:
                                        
                                            for work_order in mrp.workorder_ids:
                                                if work_order.name == prep_master_report_vals['mrp_operation_name']:
                                                    qty = qty + float(work_order.qty_produced)
                                                
                                                    prep_master_report_vals['built_qty'] = qty
                                                    prep_master_report_vals['production_id'] = work_order.production_id.id
                                            
                                
                                self.env['prep.master.report.data'].create(prep_master_report_vals)
                    

                  

         
                    for operation in mrp_bom_id.bom_prep_operation_ids : 
                            

                            prep_master_report_vals = {
                                'job_order_id': self.id,
                                'sale_order_id':line.order_id.id,
                                'sale_order_line':line.id,
                                'mrp_bom_id':mrp_bom_id.id,
                                'mrp_bom_line_id':operation.mrp_bom_line_id.id,
                                'mrp_bom_prep_operation_id':operation.id,
                                'mrp_workcenter_id':operation.mrp_workcenter_id.id,
                                'mrp_operation_name':operation.name,
                                'prep_sequence':operation.prep_sequence,
                                'detail_no':operation.detail_no,
                                'bom_width':operation.mrp_bom_line_id.bom_width,
                                'bom_length':operation.mrp_bom_line_id.bom_length,
                                'unit_qty':operation.mrp_bom_line_id.unit_quantity,
                                'product_id':operation.mrp_bom_line_id.product_id.id,
                                'release_flag':False
                                

                            }

                            total_engi_release_qty = self.engineering_release_qty(prep_master_report_vals['job_order_id'])

                            prep_master_report_vals['eng_release_qty'] = total_engi_release_qty


                            mrp_production = self.env['mrp.production'].search([('job_order_id','=',prep_master_report_vals['job_order_id'])])
                            if mrp_production:
                                qty = 0.0
                                for mrp in mrp_production:
                                    if mrp.workorder_ids:
                                       
                                        for work_order in mrp.workorder_ids:
                                            if work_order.name == prep_master_report_vals['mrp_operation_name']:
                                                qty = qty + float(work_order.qty_produced)
                                               
                                                prep_master_report_vals['built_qty'] = qty
                                                prep_master_report_vals['production_id'] = work_order.production_id.id
                                        
                            
                            self.env['prep.master.report.data'].create(prep_master_report_vals)



            return True


            


  