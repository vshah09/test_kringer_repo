
from odoo import api, fields, models, _, Command
from lxml import etree

class ProjectTaskInhetied(models.Model):

    _inherit = 'project.task'

    @api.model_create_multi
    def create(self, vals_list):
    # Call super to create multiple records at once
        recs = super(ProjectTaskInhetied, self).create(vals_list)

        for rec in recs:
            rec._compute_product_ids()
            if len(rec.product_ids) == 1:
                rec.product_tmpl_id = rec.product_ids[0].id

        return recs

    # This will be connected to each purchase order line
    # product_tmpl_id = fields.Many2one(domain=lambda self: self._get_product_domain())

    # def _get_product_domain(self):
    #     if self.job_order_id:
    #         sale_order_lines = self.env['sale.order.line'].search([('job_order_id', '=', self.job_order_id.id)])
    #         product_ids = sale_order_lines.mapped('product_id.id')
    #         print("called from fields view get")
    #         return [('id', 'in', product_ids)]
    #     else:
    #         return []
    # product_tmpl_id = fields.Many2one(domain="[('id','in',)]")
    
    # @api.model
    # def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
    #     res = super(ProjectTaskInhetied, self).fields_view_get(view_id=view_id, view_type=view_type, toolbar=toolbar, submenu=submenu)
    #     if view_type == 'tree':
    #         doc = etree.XML(res['arch'])
    #         product_id_field = doc.xpath("//field[@name='product_tmpl_id']")
    #         if product_id_field:
    #             print("calling domain method")
    #             product_domain = self._get_product_domain()
    #             print(product_domain)
    #             product_id_field[0].attrib['domain'] = product_domain
    #         res['arch'] = etree.tostring(doc)
    #     return res
    
    support_task_costing_ids =  fields.One2many('support.task.costing','project_task_id',string='Support Task Hours Allocation ids' )
    # purchase_quantity_allocation_ids = fields.One2many('purchase.quantity.allocation', 'purchase_order_line_id')

    def open_support_task_costing(self):
        view_id = self.env.ref('edp_cost_analysis.project_task_form3').id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Support Task Hours Allocation'),
            'res_model': 'project.task',
            'view_mode': 'form',
            'target':'new',
            'views': [[view_id, 'form']],
            'res_id': self.id,
            'context' : {
                'project_task_id':self.id
            }
        }