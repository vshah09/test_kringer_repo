from odoo import models, fields, api , http,_
from odoo.http import request

class SaleOrder(models.Model):
    _inherit = 'sale.order'


    def print_customer_report(self):
        wizard_action = self.env["ir.actions.act_window"]._for_xml_id("edp_job_reports.view_customer_report_act_window")
        wizard_action.update({
            'context': {'default_sale_ids': self.ids}
        })
        return wizard_action