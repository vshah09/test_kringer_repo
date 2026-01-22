from odoo import models, fields, api, _

class ReleaseOrder(models.Model):
    _inherit = 'release.order'



    def remove_data_for_prepMaster_relase_order(self):
        
        records_to_remove = self.env['prep.master.report.data'].search([('release_order_id', '=', self.id)])
        records_to_remove.unlink()


#  button click of breck down of built qty from the release order model
    def action_prep_master_built_line_by_release_order(self):


        self.remove_data_for_prepMaster_relase_order()

        for rec in self:

            for line in rec.job_order_id.order_line:

                            mrp_bom_id = self.env['mrp.bom'].search([('sale_order_id', '=', line.order_id.id),
                                                            ('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),('bom_details','=','engineering')], limit=1)

                            if mrp_bom_id.operation_ids:
                                for operation in mrp_bom_id.operation_ids :
                                        prep_master_report_vals = {
                                                'job_order_id': rec.job_order_id.id,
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
                                                'eng_release_qty':rec.engi_release_qty,
                                                'release_order_id':rec.id,
                                                'release_flag':True
                                                

                                            }


                                       

                                        mrp_production = self.env['mrp.production'].search([('release_order_id','=',prep_master_report_vals['release_order_id'])])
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
                                        'job_order_id': rec.job_order_id.id,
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
                                        'eng_release_qty':rec.engi_release_qty,
                                        'release_order_id':rec.id,
                                        'release_flag':True

                                    }

                                    


                                    mrp_production = self.env['mrp.production'].search([('release_order_id','=',prep_master_report_vals['release_order_id'])])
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

            title = f"{rec.display_name} / Prep Master Report"

            action = {
                        'domain': [('release_order_id', '=', self.id)],
                        'name': title,
                        'view_mode': 'list',
                        'res_model': 'prep.master.report.data',
                        'type': 'ir.actions.act_window',
                        
                    }
        return action