from odoo import models, fields, api , _

# this model is used for break down of built quantity in manufacture order

class PrepMasterBuiltLine(models.TransientModel):
    _name = 'prep.master.built.line'
    _description = 'Prep Master Built Line'

    release_order_id = fields.Many2one('release.order','Release Order')
    production_id = fields.Many2one('mrp.production','Manufacture Order')
    detail_no = fields.Char(string='Detail No')
    work_order_id = fields.Many2one('mrp.workorder','Work Order')
    mrp_operation_name = fields.Char('Operation')
    built_qty = fields.Float('Built Qty')
    employee_id = fields.Many2one('hr.employee', 'Employee')
    timeStamp = fields.Datetime(string='Built Date Time')
    prep_master_id = fields.Many2one('prep.master.report.data', 'Prep Master')
    







    


