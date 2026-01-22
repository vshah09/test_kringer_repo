from odoo import models, fields, api , _
import math 

class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    # manufacturing_built_qty_ids = fields.One2many('built.qty.report','production_id',string="Built Quantity Lines")


    def button_mark_done(self):
        res = super().button_mark_done()
        for rec in self:
            if rec.state == 'done' and rec.is_source:

                manufacture_id = self.env['built.qty.report'].search([('production_id','=',rec.id)])


                if not manufacture_id:
                    built_qty_report_line = {
                                                    'production_id':rec.id,
                                                    'built_qty':int(rec.qty_producing),
                                                    'employee_id':self.env.user.employee_id.id,
                                                    'timeStamp':fields.Datetime.now(),
                                                }
                    self.env['built.qty.report'].create(built_qty_report_line)
        return res
    def _split_productions(self, amounts=False, cancel_remaining_qty=False, set_consumed_qty=False):
        productions = super()._split_productions(amounts=amounts, cancel_remaining_qty=cancel_remaining_qty, set_consumed_qty=set_consumed_qty)
        backorders = productions[1:]
        if  backorders:
            backorders.button_plan()
        #     return productions
        # for wo in backorders.workorder_ids:
        #     if wo.current_quality_check_id.component_id:
        #         wo.current_quality_check_id._update_component_quantity()
        return productions

class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'
 
    

    def do_finish(self):

         res = super().do_finish()


        

         for rec in self:
            

                if rec.production_id.is_source:
                    manufacture_id = self.env['built.qty.report'].search([('production_id','=',rec.production_id.id)])


                    if not manufacture_id:
                        built_qty_report_line = {
                                                        'production_id':rec.production_id.id,
                                                        'built_qty':int(rec.qty_producing),
                                                        'employee_id':self.env.user.employee_id.id,
                                                        'timeStamp':fields.Datetime.now(),
                                                    }
                        self.env['built.qty.report'].create(built_qty_report_line)

         return res

    

   






