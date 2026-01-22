from odoo import models, fields, api , _
from odoo.tools.float_utils import float_round

class PrepMasterReport(models.Model):
    _name = 'prep.master.report.data'
    _description = "This would be used to calculate the build and remaining Qty of different prep operation of manufacturing"


    job_order_id = fields.Many2one('job.order','Job Order')
    sale_order_id = fields.Many2one('sale.order','Sale Order')
    release_order_id = fields.Many2one('release.order','Release Order')
    production_id = fields.Many2one('mrp.production','Manufacture Order')
    sale_order_line = fields.Many2one('sale.order.line','Sale Order line')
    mrp_bom_id = fields.Many2one('mrp.bom','BOM')
    mrp_bom_line_id = fields.Many2one('mrp.bom.line','BOM Lines')
    product_id = fields.Many2one('product.product','Product')
    mrp_bom_prep_operation_id = fields.Many2one('bom.prep.operation','Prep Operation')
    mrp_workcenter_id = fields.Many2one('mrp.workcenter', 'Work Center')
    prep_sequence = fields.Integer('Sequence')
    mrp_operation_name = fields.Char('Operation')
    detail_no = fields.Char(string='Detail No')
    bom_length = fields.Float('BOM Length ')
    bom_width = fields.Float('BOM Width ')
    eng_release_qty = fields.Float('Release Qty')
    unit_qty = fields.Float('Unit Qty')
    required_qty = fields.Float('Required Qty',compute = '_compute_required_qty')
    built_qty = fields.Float('Built Qty')
    remaining_qty = fields.Float('Remaining Qty',compute = '_compute_qty_remaining')
    progress = fields.Float("Progress Built Qty", compute='_compute_progress_percentage', store=True, group_operator="avg")
    release_flag = fields.Boolean('Release Flag')


    # calculate the progress of built qty
    @api.depends('built_qty', 'required_qty')
    def _compute_progress_percentage(self):
        for rec in self:
            if (rec.built_qty > 0.0) and rec.required_qty >= 0.0:
              if rec.built_qty > rec.required_qty:
                rec.progress = 100

              else:
                rec.progress = round(100.0 * rec.built_qty / rec.required_qty, 2)
            else:
                rec.progress = 0.0

    # calculate required Qty
    @api.depends('unit_qty','required_qty')
    def _compute_required_qty(self):
        for rec in self:
                rec.required_qty = rec.unit_qty * rec.eng_release_qty
           

   # calculate remaining Qty
    @api.depends('required_qty', 'built_qty')
    def _compute_qty_remaining(self):
        for rec in self:
                rec.remaining_qty = rec.required_qty  - rec.built_qty
                if rec.remaining_qty < 0.0:
                  rec.remaining_qty = 0.0

    # Remove data of built qty break down
    def remove_data_for_prepMaster(self):
        
        records_to_remove = self.env['prep.master.built.line'].search([])
        records_to_remove.unlink()
    
    # button click of breck down of built qty
    def action_prep_master_built_line(self):
     self.remove_data_for_prepMaster()

     for rec in self:
        mrp_production = self.env['mrp.production'].search([('job_order_id','=',rec.job_order_id.id)])


        title = f"{rec.detail_no} -  {rec.product_id.name} - {rec.mrp_operation_name} "

        if mrp_production:
          for mrp in mrp_production:
            if mrp.workorder_ids:
              for work_order in mrp.workorder_ids:
                                        
                if work_order.name == rec.mrp_operation_name:
                  if work_order.qty_produced > 0.0:
                   

                    employee_id = None

                    if len(work_order.employee_ids) > 0:
                       employee_id = work_order.employee_ids[len(work_order.employee_ids)-1].id
                    else:
                       employee_id = work_order.employee_id.id


                     

                    prep_master_built_line = {
                                                  'release_order_id': mrp.release_order_id.id,
                                                  'production_id':mrp.id,
                                                  'detail_no':work_order.detail_no,
                                                  'work_order_id':work_order.id,
                                                  'mrp_operation_name':rec.mrp_operation_name,
                                                  'built_qty':work_order.qty_produced,
                                                  'employee_id':employee_id,
                                                  'timeStamp':work_order.date_finished,
                                                  'prep_master_id':rec.id,
                                              }
                    self.env['prep.master.built.line'].create(prep_master_built_line)


                  
     view_id = self.env.ref('edp_job_reports.view_break_down_built_qty').id
     search_view_id = self.env.ref('edp_job_reports.view_prep_master_report_built_qty_search').id

     if rec.release_flag == True:
      domain = [('release_order_id','=',rec.release_order_id.id)]
     else:
      domain = []
        

     return {
                'domain': domain,
                'name': title,
                'type': 'ir.actions.act_window',
                'view_mode': 'list',
                'res_model': 'prep.master.built.line',
                'view_id': view_id,
                'context': {
                            'search_view_id': search_view_id,
                           },
                'target': 'new',
        }

                



                  
                                                






     





    
  


           


    
   
     



   