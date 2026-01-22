from odoo import models, fields, api, _

class POCustomerOrderInherited(models.Model):
    _inherit = 'po.customer.order'
    # def create(self,vals):
    #     """
    #     The function creates a record and then computes a list of customer purchase order numbers if a
    #     job order ID is present.
    #     """
    #     res = super(POCustomerOrderInherited, self).create(vals) 
    #     if res.job_order_id:
    #         res.job_order_id._compute_customer_po_no_list()
    #     return res 
    
    @api.model_create_multi
    def create(self,vals_list):
        """
        The function creates a record and then computes a list of customer purchase order numbers if a
        job order ID is present.
        """
        res = super(POCustomerOrderInherited, self).create(vals_list) 
        
        for rec in res:
            if rec.job_order_id:
                rec.job_order_id._compute_customer_po_no_list()
        return res 

    def write(self, vals):
        """
        The function writes values to a record and then computes a customer purchase order number list
        for a related job order.
        """
        res = super(POCustomerOrderInherited, self).write(vals)
        for rec in self:
            if rec.job_order_id:
                rec.job_order_id._compute_customer_po_no_list()