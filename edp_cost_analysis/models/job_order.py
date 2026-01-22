from odoo import models, fields, api, _
from collections import defaultdict

class JobOrder(models.Model):
    _inherit = 'job.order'

    work_order_report_ids = fields.One2many('work.order.report', 'job_order_id')
    # work_order_report_temp_ids =  fields.One2many('work.order.report', compute='_compute_work_order_report_temp_ids', string='Extra Rows', store=False)
    filter_work_order_report_ids = fields.One2many('work.order.report',compute="_compute_filter_work_order_report_ids")

    filter_release_order = fields.Many2one('release.order',)

    vendor_list = fields.One2many('job.vendor.list','job_order_id')
    
    other_vendor_list = fields.One2many('job.other.vendor.list','job_order_id')

    check_incomplete_purchase = fields.Boolean(string = 'Check Insufficient Purchases')

    contains_incomplete_purchase = fields.Boolean(string='Material needs to be purchased',compute='compute_contains_incomplete_purchase',search=True,store=True)

    @api.depends('work_order_report_ids','work_order_report_ids.po_qty','work_order_report_ids.scrap_qty','work_order_report_ids.total_po_qty')
    def compute_contains_incomplete_purchase(self):
        for rec in self:
            ids = rec.work_order_report_ids.filtered(
                    lambda material : (material.po_qty + material.scrap_qty) > material.total_po_qty 
                )
            rec.contains_incomplete_purchase = bool(len(ids)>0)

    def action_auto_allocation(self):
        for rec in self:
            for work_order_report_id in rec.work_order_report_ids:
                work_order_report_id.action_auto_allocation()
    @api.model_create_multi
    def create(self,vals_list):
        all_job = super(JobOrder, self).create(vals_list) 
        
        for res in all_job:

            bom_ids = self.env['mrp.bom'].search([('bom_details','=','engineering'),('sale_order_id','=',self.sale_order_id.id)]) 
            partner_ids = set()
            other_partner_ids = defaultdict(list)
            for bom_line_id in bom_ids.bom_line_ids:
                
                if bom_line_id.partner_id:
                    partner_ids.add(bom_line_id.partner_id.id)
                
                if bom_line_id.material_type == 'raw_material':
                    product_id = bom_line_id.product_id
                else:
                    product_id = bom_line_id.from_component_id
                for vendor in product_id.seller_ids:
                    other_partner_ids[vendor.partner_id.id].append(product_id.id)
                
            res['vendor_list'] = [(0,0,{'vendor':vendor_id,'vendor_selection':'default'}) for vendor_id in partner_ids]
            res['other_vendor_list'] = [(0,0,{'vendor':other_vendor_id,'product_ids':[(6,0,list(set(product_ids)))]}) for other_vendor_id,product_ids in other_partner_ids.items()]

            
        

        return all_job


    def fetch_default_vendor(self):
        for rec in self:
            for id in rec.work_order_report_ids:
                id.write({'partner_id':id.mrp_bom_line_id.partner_id.id})

    def fetch_default_product(self):
        for rec in self:
            for id in rec.work_order_report_ids:
                id.write({'purchase_component_id':id.mrp_bom_line_id.from_component_id.id if id.mrp_bom_line_id.material_type!='raw_material' else id.mrp_bom_line_id.product_id.id,})

                

    def creat_initial_vendor_list_bom_based(self):
        for rec in self:
            bom_ids = self.env['mrp.bom'].search([('bom_details','=','engineering'),('sale_order_id','=',rec.sale_order_id.id)]) 
            partner_ids = set(bom_ids.bom_line_ids.filtered(lambda l: l.partner_id != False).mapped('partner_id'))

            to_add_vendor_ids = list(set(partner_ids))


            rec.vendor_list = [(5,0,0)] + [(0,0,{'vendor':vendor.id,'vendor_selection':'default'}) for vendor in to_add_vendor_ids]

    def creat_other_vendor_list_bom_based(self):
        for rec in self:
            bom_ids = self.env['mrp.bom'].search([('bom_details','=','estimated'),('sale_order_id','=',rec.sale_order_id.id)]) 

            other_partner_ids = defaultdict(list)
            for bom_line_id in bom_ids.bom_line_ids:
                
                if bom_line_id.material_type == 'raw_material':
                    product_id = bom_line_id.product_id
                else:
                    product_id = bom_line_id.from_component_id
                for vendor in product_id.seller_ids:
                    other_partner_ids[vendor.partner_id.id].append(product_id.id)
                
            # for other_vendor_id,product_ids in other_partner_ids.items():
            #     vals = {
            #         'vendor' : other_vendor_id,
            #         'job_order_id' : self.id
            #     }
            #     other_vendor_record = self.env['job.other.vendor.list'].create(vals)
            #     other_vendor_record.product_ids = [(6,0,list(set(product_ids)))]
            rec.other_vendor_list = [(5,0,0)]+[(0,0,{'vendor':other_vendor_id,'product_ids':[(6,0,list(set(product_ids)))]}) for other_vendor_id,product_ids in other_partner_ids.items()]

        
    
    def update_vendor_list(self):
        for rec in self:
            partner_ids = rec.vendor_list.mapped('vendor')
            new_vendors = self.filter_work_order_report_ids.filtered(lambda l: l.partner_id!=False and l.partner_id not in partner_ids).mapped('partner_id')
            rec.creat_initial_vendor_list_bom_based()
            rec.vendor_list = [(0,0,{'vendor':vendor.id,'vendor_selection':'changed'}) for vendor in set(new_vendors)] 

            purchased_orders = self.env['purchase.order'].search([('job_order_ids', 'in', rec.id)])

            if len(purchased_orders)>0:
                external_vendors = purchased_orders.filtered(lambda l: l.partner_id!=False and l.partner_id not in partner_ids and l.partner_id not in new_vendors).mapped('partner_id')
                rec.vendor_list = [(0,0,{'vendor':vendor.id,'vendor_selection':'external'}) for vendor in set(external_vendors)]




    def remove_duplicate_work_order_reports(self):
        for rec in self:
            lines_to_create = []
            seen_values = set()

            for line in rec.work_order_report_ids:
                key = (line.release_order_id.id, line.job_order_id.id, line.mrp_bom_line_id.id, line.purchase_component_id.id, line.partner_id.id)
                if key not in seen_values:
                    seen_values.add(key)
                    lines_to_create.append((0, 0, {
                        'name': self.name_get()[0][1],
                        'release_order_id': line.release_order_id.id,
                        'job_order_id': line.job_order_id.id,
                        'mrp_bom_line_id': line.mrp_bom_line_id.id,
                        'unit_cost': line.unit_cost,
                        'po_qty': line.po_qty,
                        'purchase_component_id': line.purchase_component_id.id,
                        'partner_id': line.partner_id.id
                    }))
            rec.work_order_report_ids = [(5, 0, 0)]
            rec.work_order_report_ids = lines_to_create


                





    @api.onchange('filter_release_order')
    def _compute_filter_work_order_report_ids(self):
        # self.remove_duplicate_work_order_reports()
        for rec in self:
            if not rec.filter_release_order:
                rec.filter_work_order_report_ids = rec.work_order_report_ids 
            else:
                rec.filter_work_order_report_ids = rec.work_order_report_ids.filtered(
                    lambda line: line.release_order_id.id == rec.filter_release_order.id
                )
            
            if rec.check_incomplete_purchase:
                rec.onchange_check_incomplete_purchase()

    @api.onchange('check_incomplete_purchase')
    def onchange_check_incomplete_purchase(self):
        for rec in self:
            if rec.check_incomplete_purchase:
                rec.filter_work_order_report_ids = rec.filter_work_order_report_ids.filtered(
                    lambda material : material.po_qty > material.total_po_qty 
                )
            else:
                rec._compute_filter_work_order_report_ids()
    # @api.onchange('priority')
    # def action_view_manufacturing_cost(self):
    #     print("Action manufacturing costing")
    #     work_order_reports = self.env['work.order.report'].search([('job_order_id', '=', self.id)])
    #     action = self.env.ref('edp_cost_analysis.work_order_material_report_tree_view').read()[0]
    #     action['domain'] = [('id', 'in', work_order_reports.ids)]
    #     return action


    def action_view_material_cost(self):
        action = {
            'domain': [('id', 'in', self.work_order_report_ids.ids)],
            'name': 'Material Costing Report',
            'view_mode': 'list,form,graph',
            'res_model': 'work.order.report',
            'type': 'ir.actions.act_window',
            'context' : {
                'group_by':['product_id','release_order_id'],
                'default': {
                    'group_by': ['product_id', 'release_order_id'],
                },
                'search_default_group_by': 1,
            },
        }
        return action

    def action_view_support_task_cost(self):
        action = {
            'domain': [('job_order_id', '=', self.id)],
            'name': 'Support Task Costing Report',
            'view_mode': 'list,form,graph',
            'res_model': 'support.task.costing',
            'type': 'ir.actions.act_window',
            'context' : {
                'group_by':['product_id','release_order_id'],

            },
        }
        return action

    def action_view_manufacturing_cost(self):
        action = {
            'domain': [('job_order_id', '=', self.id)],
            'name': 'Manufacturing Costing Report',
            'view_mode': 'list,form,graph',
            'res_model': 'manufacturing.costing',
            'type': 'ir.actions.act_window',
            'context' : {
                'group_by':['product_id','release_order_id'],
                'group_by_no_leaf': 1,  # Expands grouped records by default

            },
        }
        return action
    
    # overidden action of  verts_v16_kringer_order module , also need to update the purchase_order_ids of the job_order 
    def action_view_purchase_order(self):
        # ids = self.env['purchase.order'].search([('')])
        action = {
            'domain': [('job_order_ids', 'in', self.id)],
            'name': 'Purchase Order',
            'view_mode': 'list,form',
            'res_model': 'purchase.order',
            'type': 'ir.actions.act_window',
        }
        return action

    @api.depends('purchase_order_ids')
    def _compute_purchase_order_count(self):
        for rec in self:
            ids = self.env['purchase.order'].search([
                ('job_order_ids', 'in', rec.id)
            ])    
            rec.purchase_order_count = len(ids)   

    def action_view_planning_by_work_order(self):

         
        action = self.env["ir.actions.actions"]._for_xml_id("edp_job_planning.action_job_order_planning")
        action['domain'] = [('job_order_id', '=', self.id)]

    
       
        return action        
    # @api.onchange('release_order_ids')
    # def _onchange_release_order_ids(self):
    #     for release_order in self.release_order_ids:
    #         # Perform your desired logic on each release_order record
    #             # Do something with the changed record
    #         print(release_order)
    #         print(release_order._origin)

    # @api.onchange('work_order_report_ids')
    # def _compute_work_order_report_temp_ids(self):
    #     # lines = [(5,0,0)]
    #     print("is it called?")
    #     # engineering_task_ids = self.env['work.order.report'].
    #     for record in self:
    #         extra_rows = []
    #         for report in record.work_order_report_ids:
    #                 # Add your custom logic to create extra rows
    #             extra_rows.append((0, 0, {'name': 'Extra Row 1', 'job_order_id': record.id}))
    #             extra_rows.append((0, 0, {'name': 'Extra Row 2', 'job_order_id': record.id}))
    #         record.work_order_report_temp_ids = extra_rows

    #     return 
    
    # def write(self,vals):
    #     res = super(JobOrder,self).write(vals)
    #     self.remove_duplicate_work_order_reports()
    #     return res

