from odoo import models, fields, api , _
from collections import defaultdict 
from odoo.exceptions import ValidationError
import datetime
import requests
class WorkOrderReport(models.Model):
    _name = 'work.order.report'
    _description = 'work.order.report'
    display_type = fields.Selection([
        ('line_section', "Section"),
        ('line_note', "Note")], default=False, help="Technical field for UX purpose.")
    name = fields.Char(string='Description')
    flag = fields.Boolean(string="Show" ,default="false")
    # added this for making is movable.
    sequence = fields.Integer(string='Sequence', default=0)
    release_order_id = fields.Many2one('release.order')
    job_order_id = fields.Many2one('job.order',string='Job Order')
    sale_order_id = fields.Many2one('sale.order',related='release_order_id.sale_order_id',string='Sale Order',store=True)
    product_id = fields.Many2one('product.product',related='release_order_id.product_id',string='Product',store=True)
    purchase_component_id = fields.Many2one('product.product',string="Purchased Component")
    mrp_bom_line_id = fields.Many2one('mrp.bom.line')
    detail_no = fields.Char(string='Detail No',related='mrp_bom_line_id.detail_no')
    component_id = fields.Many2one('product.product',related='mrp_bom_line_id.product_id', string="Component")
    po_qty = fields.Float('Required Component Qty')
    scrap_pieces = fields.Float('Scrap Pieces')
    scrap_qty = fields.Float('Scrap Qty')
    is_purchased_fully = fields.Boolean('is Fully Purchased?',compute='_compute_is_purchased_fully')
    engi_release_qty = fields.Integer('Release Qty',related='release_order_id.engi_release_qty')
    unit_cost = fields.Float('Unit Cost')
    total_cost = fields.Float('Total Cost', compute='_compute_total_cost')
    estimated_cost = fields.Float('Estimated Cost',default=50)
    cost_variance = fields.Float('Cost Variance %',compute='_compute_cost_variance')
    total_po_qty = fields.Float('Purchased Component Qty',compute='_compute_total_po_qty',store=True)
    # display_name = fields.Char('Display Name' ,related='release_order_id.display_name',store=True)
    actual_material_cost = fields.Float(string='Actual Cost',compute='_compute_actual_material_cost',store=False ,group_operator="sum")
    estimated_material_cost = fields.Float(string='Estimated Cost',compute='_compute_estimated_material_cost',store=True,group_operator="sum")
    material_revenue = fields.Float(string='Revenue',compute='_compute_material_revenue',store=False )
    material_cost_variance = fields.Float(string='Cost Variance %',compute='_compute_material_cost_variance')

    yield_value = fields.Float('Yield', related='mrp_bom_line_id.yield_value', store=True)
    total_pieces = fields.Float('Total Pieces', related='mrp_bom_line_id.total_pieces', store=True)
    total_pieces_1 = fields.Float('Total Pieces', compute='_compute_total_pieces_1', store=True)
    
    reserve_qty = fields.Float('Reserve Qty')
    po_count = fields.Integer(
        string='po_count',
        compute='_compute_po_count'
    )
    
     
    @api.depends('engi_release_qty')    
    def _compute_total_pieces_1(self):
        for rec in self:
            po_qty = rec.mrp_bom_line_id.unit_quantity * rec.engi_release_qty
            if rec.mrp_bom_line_id.material_type != 'raw_material':
                yield_value = rec.mrp_bom_line_id.yield_value or 0.0
                if yield_value != 0:
                    rec.total_pieces_1 = po_qty / yield_value
                else:
                    rec.total_pieces_1 = 0.0  # or po_qty, depending on your business logic
            else:
                rec.total_pieces_1 = po_qty

    def _default_partner_id(self):
        for rec in self:
            rec.partner_id = rec.mrp_bom_line_id.partner_id
    
    partner_id = fields.Many2one('res.partner' ,default=_default_partner_id,
     domain=[('supplier_rank', '>', 0),('is_company', '=', True)]
    )
    
    @api.constrains('reserve_qty', 'total_po_qty')
    def _check_reserve_qty(self):
        for record in self:
            if record.reserve_qty > record.total_po_qty:
                raise ValidationError("Reserved quantity cannot exceed total PO quantity.")
    
    def _compute_is_purchased_fully(self):
        for rec in self:
            rec.is_purchased_fully = rec.total_po_qty >= rec.po_qty + rec.scrap_qty
    # @api.onchange('reserve_qty')
    # def _onchange_reserve_qty(self):
    #     for record in self:
    #         if record.reserve_qty > record._origin.total_po_qty:
    #             print(record)
    #             print(record.reserve_qty)
    #             print(record._origin.total_po_qty)
    #             raise ValidationError("Reserved quantity {res} cannot exceed total PO quantity {po}.".format(res=str(record.reserve_qty),po=str(record._origin.total_po_qty)))
    
    def _compute_po_count(self):
        for rec in self:
            purchase_quantity_ids = self.env['purchase.quantity.allocation'].search([('work_order_report_id','=',rec.id)])

            if len(purchase_quantity_ids)>0:
                po_ids = set(purchase_quantity_ids.filtered(lambda l:l.purchase_order_line_id).mapped('purchase_order_line_id').filtered(lambda l:l.order_id).mapped('order_id').mapped('id'))
                po_ids = list(po_ids)
            else:
                po_ids = []
            rec.po_count = len(po_ids)

    @api.model
    def name_get(self):
        result = []
        for record in self:
            name = f'{record.detail_no}'  # Customize the display format here
            result.append((record.id, name))
        return result

    @api.depends('unit_cost', 'engi_release_qty')
    def _compute_total_cost(self):
        for rec in self:
            if rec.unit_cost and rec.engi_release_qty:
                rec.total_cost = rec.unit_cost * rec.engi_release_qty
            else:
                rec.total_cost = 0

    @api.depends('total_cost', 'estimated_cost')
    def _compute_cost_variance(self):
        for rec in self:
            if rec.total_cost and rec.estimated_cost:
                rec.cost_variance = (rec.total_cost - rec.estimated_cost) / rec.total_cost * 100
            else:
                rec.cost_variance = 0

    def _compute_total_po_qty(self):
        for rec in self:
            purchase_quantity_ids = self.env['purchase.quantity.allocation'].search([('work_order_report_id','=',rec.id),('state','in',['purchase','done'])])
            if len(purchase_quantity_ids)!=0:
                rec.total_po_qty = sum(purchase_quantity_ids.mapped('purchase_qty'))            
            else:
                rec.total_po_qty = 0
            rec.job_order_id.compute_contains_incomplete_purchase()

    @api.depends('sale_order_id','product_id','po_qty')
    def _compute_estimated_material_cost(self):
        for rec in self:
            # print(rec.product_id)
            # print(rec.sale_order_id)
            # mrp_bom_id = self.env['mrp.bom'].search([('product_tmpl_id', '=', rec.product_id.product_tmpl_id.id),
            #                                             ('sale_order_id', '=', rec.sale_order_id.id), ('is_bom_locked', '=', True)], limit=1)
            # material_cost = mrp_bom_id.summary_detail_table_ids.filtered(lambda sdtid: sdtid.summary_detail_type == 'material_cost')
            # print(material_cost)
            # print(mrp_bom_id)
            # print(material_cost.cad_cost)
            # product_qty = rec.mrp_bom_line_id.product_qty if rec.mrp_bom_line_id.product_qty else 1
            # rec.estimated_material_cost=rec.mrp_bom_line_id.total_cost_cad*rec.po_qty / product_qty
            rec.estimated_material_cost = rec.release_order_id.engi_release_qty * rec.mrp_bom_line_id.unit_quantity * rec.mrp_bom_line_id.cost_cad_piece

    @api.depends('actual_material_cost', 'estimated_material_cost')
    def _compute_material_revenue(self):
        for rec in self:
            rec.material_revenue = (rec.estimated_material_cost - rec.actual_material_cost)

    @api.depends('actual_material_cost', 'estimated_material_cost')
    def _compute_material_cost_variance(self):
        for rec in self:
            if rec.actual_material_cost and rec.estimated_material_cost:
                rec.material_cost_variance = (rec.estimated_material_cost - rec.actual_material_cost) / rec.estimated_material_cost * 100
            else:
                rec.material_cost_variance = 0
    # @api.depends('total_po_qty')
    def _compute_actual_material_cost(self):
        for rec in self:
            purchase_quantity_ids = self.env['purchase.quantity.allocation'].search([('work_order_report_id','=',rec.id),('state','in',['purchase','done'])])
            if len(purchase_quantity_ids)!=0:
                # rec.actual_material_cost = sum(purchase_quantity_ids.mapped('total_cost'))
                rec.actual_material_cost = rec.get_sum_allocation_ids(purchase_quantity_ids)
                rec._compute_estimated_material_cost()
                rec._compute_material_revenue()
                rec._compute_material_cost_variance()
                
            else:
                rec.actual_material_cost = 0.0
    
    def get_sum_allocation_ids(self,allocation_ids):
        total_cost = 0
        for allocation_id in allocation_ids:
            po_id = allocation_id.purchase_order_line_id.order_id
            total_cost += (self.get_exchanged_amount(allocation_id) if po_id.currency_id.name!='CAD' else allocation_id.total_cost)
        return total_cost
    def get_exchanged_amount(self,allocation_id):
        
        po_id = allocation_id.purchase_order_line_id.order_id
        currencry_id = po_id.currency_id 
        amount_total = allocation_id.total_cost
        date_str = str(po_id.date_approve.date())
        
        if date_str == str(fields.date.today()):
            yesterday = (fields.date.today()-datetime.timedelta(days=1))
            date_str = fields.Date.to_string(yesterday)

        
        date = fields.Date.from_string(date_str)
        week_date_frame = [date - datetime.timedelta(days=i) for i in range(7)]
        rate_arr = self.fetch_from_table(week_date_frame,currencry_id)
        
        if rate_arr:
            return rate_arr[0]*amount_total
        else:
            exchange_rate_data = self.fetch_from_api(week_date_frame,currencry_id)
            if date_str in exchange_rate_data:
                return exchange_rate_data[date_str][currencry_id.name]*amount_total
            else:
                date = fields.Date.from_string(date_str)
                # -5 day window 
                go_back = 1
                for i in range(7):
                    previous_date = (date-datetime.timedelta(days=go_back))
                    previous_date_str = fields.Date.to_string(previous_date)
                    if previous_date_str in exchange_rate_data:
                        date_str = previous_date_str 
                        break 
                    go_back +=1

                return exchange_rate_data[date_str][currencry_id.name]*amount_total
    def fetch_from_table(self,date_frame,currencry_id):
        arr = []
        for approve_date in date_frame:
            rate_id = currencry_id.rate_ids.filtered(lambda l:l.name==approve_date)
            if rate_id:
                arr.append(rate_id.inverse_company_rate)
                break
        return False if  len(arr)==0 else arr 

    def fetch_from_api(self,date_frame,currencry_id):
        exchange_rate_data = {}
        start_date = date_frame[-1]
        end_date = date_frame[0]
        request_url = 'https://www.bankofcanada.ca/valet/observations/group/FX_RATES_DAILY/json?start_date={}&end_date={}&order_dir=asc'.format(start_date,end_date)
        response = requests.get(request_url, timeout=30)
        if not 'application/json' in response.headers.get('Content-Type', ''):
            raise ValueError('Fetching exchange rate got failed')
        data = response.json()

        for date in data['observations']:
            exchange_rate_data[date['d']] = {
                'USD' : float(date['FXUSDCAD']['v']),
                'CAD' : 1,
                'MXN' : float(date['FXMXNCAD']['v'])
            }
        return exchange_rate_data

    # @api.depends('release_order_id')
    # def test(self):
    #     print(self)
    #     print("This release order has been changed")
        
     



    def material_actual_cost_breakdown(self):
        view_id = self.env.ref('edp_cost_analysis.view_actual_material_cost_calculation_form').id
        
        return {
            'type': 'ir.actions.act_window',
            'name': _ ('Material Cost breakdown'),
            'res_model': 'actual.material.cost.wizard',
            'view_mode': 'form',
            'target':'new',
            'views': [
                (view_id, 'form'),
            ],
            'context' : {
                'work_order_report_id': self.id,
            }
        }
    
    # def create_ext_purchase_order(self):
    #     view_id = self.env.ref('edp_cost_analysis.vendor_selection_wizard_form').id
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': _ ('Update Vendor'),
    #         'res_model': 'vendor.selection.wizard',
    #         'view_mode': 'form',
    #         'views':[
    #             (view_id,'form')
    #         ],
    #         'context' : {
    #             'default_material_line_id':self.id
    #         },
    #         'target':'new',
    #     }
    
    def create_ext_purchase_order(self):
        wizard = self.env['vendor.selection.wizard'].create({
            'material_line_id': self.id,
        })
        view_id = self.env.ref('edp_cost_analysis.vendor_selection_wizard_form').id
   
        return {
            'name': 'Vendor Selection Wizard',
            'view_mode': 'form',
            'res_model': 'vendor.selection.wizard',
            'views':[
                (view_id,'form')
            ],
            'res_id': wizard.id,
            'type': 'ir.actions.act_window',
            'target': 'new',
        }

    def create_purchase_order(self,external_partner_id=False):

        default_partner_id = self.partner_id.id if not external_partner_id else external_partner_id
        
        allocation_dict = defaultdict(list)
        
        allocation_vals = {
                        'job_order_id':self.job_order_id.id,
                        'release_order_id':self.release_order_id.id,
                        'work_order_report_id':self.id,
                        'purchase_qty' : self.po_qty + self.scrap_qty - self.total_po_qty
                    }
        
        purchase_line_vals = {
            'product_id':self.purchase_component_id.id,
            'name':self.purchase_component_id.name,
            'product_qty':self.po_qty + self.scrap_qty - self.total_po_qty,
            'product_uom': self.mrp_bom_line_id.product_uom_id.id,
            'price_unit':10,
            'display_type':False
        }

        allocation_dict[self.purchase_component_id.id].append(allocation_vals)

        default_order_line = [(0,0,purchase_line_vals)]
        
        return {
            'type': 'ir.actions.act_window',
            'name': _ ('Request For Quotation'),
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'target':'current',
            'views': [
                (False, 'form'),
            ],
            'context' : {
                'default_partner_id': default_partner_id,
                'default_order_line':default_order_line,
                'allocation_dict' : allocation_dict
            }
        }    
    
    def edit_vendor(self):
        view_id = self.env.ref('edp_cost_analysis.work_order_vendor_view_form').id
        return {
            'type': 'ir.actions.act_window',
            'name': _ ('Update Vendor'),
            'res_model': 'work.order.report',
            'res_id':self.id,
            'view_mode': 'form',
            'views':[
                (view_id,'form')
            ],
            'target':'new',
        }

    def action_view_purchase_order(self):
        # ids = self.env['purchase.order'].search([('')])
        
        purchase_quantity_ids = self.env['purchase.quantity.allocation'].search([('work_order_report_id','=',self.id)])

        if len(purchase_quantity_ids)>0:
            po_ids = set(purchase_quantity_ids.filtered(lambda l:l.purchase_order_line_id).mapped('purchase_order_line_id').filtered(lambda l:l.order_id).mapped('order_id').mapped('id'))
            po_ids = list(po_ids)
        else:
            po_ids = []
        

        # po_ids = self.env['purchase.order'].search([('job_order_ids', 'in', self.job_order_id.id),('partner_id','=',self.vendor.id)])
        res_id = po_ids[0] if len(po_ids)==1 else False
        view_mode = 'list,form' if len(po_ids) > 1 else 'form'
        action = {
            'domain': [('id','in',po_ids)],
            'name': 'Purchase Order',
            'view_mode': view_mode,
            'res_model': 'purchase.order',
            'res_id' : res_id,
            'type': 'ir.actions.act_window',
        }
        return action
    
    def action_reserve_qty(self):
        view_id = self.env.ref('edp_cost_analysis.work_order_reserve_qty_form').id
        return {
            'type': 'ir.actions.act_window',
            'name': _ ('Update Vendor'),
            'res_model': 'work.order.report',
            'res_id':self.id,
            'view_mode': 'form',
            'views':[
                (view_id,'form')
            ],
            'target':'new',
        }
    
    def update_reserve_qty(self):
        for rec in self:
            if not self.release_order_id.stock_picking_id:
                self.release_order_id.create_stock_picking()
            move_id = self.env['stock.move'].search([('material_purchase_id' ,'=', rec.id)],limit=1)
            move_id.write({'quantity':rec.reserve_qty})
    
    def action_unreserve_qty(self):
        for rec in self:
            move_id = self.env['stock.move'].search([('material_purchase_id' ,'=', rec.id)],limit=1)
            move_id.write({'quantity':0})
            rec.write({'reserve_qty':0})

    def action_open_bom_line(self):
        view_id = self.env.ref('verts_v16_kringer_order.mrp_bom_line_view_form').id
        return {
            'type': 'ir.actions.act_window',
            'name': _ ('Bom Detail'),
            'res_model': 'mrp.bom.line',
            'res_id':self.mrp_bom_line_id.id,
            'view_mode': 'form',
            'views':[
                (view_id,'form')
            ],
            'target':'new',
        }

    # @api.model_create_multi
    # def create(self, vals_list):
    #     records = super(WorkOrderReport, self).create(vals_list)
    #     for rec in records:
    #        rec.action_auto_allocation()
    #     return records

    
    def action_auto_allocation(self):
        for rec in self:
            po_line_ids = self.env['purchase.order.line'].search([
                ('state','in',['purchase','done']),
                ('product_id','=',rec.purchase_component_id.id),
                ('not_allocated_qtys','>',0),
            ],order='create_date asc')
            available_qty_to_purchase = rec.po_qty + rec.scrap_qty - rec.total_po_qty
            if available_qty_to_purchase == 0:
                continue

            for po_line in po_line_ids:
                current_buy_qty = po_line.not_allocated_qtys if po_line.not_allocated_qtys <= available_qty_to_purchase else available_qty_to_purchase
                existing_allocation_id = self.env['purchase.quantity.allocation'].search([
                    ('purchase_order_line_id','=',po_line.id),
                    ('job_order_id','=',rec.job_order_id.id),
                    ('release_order_id','=',rec.release_order_id.id),
                    ('work_order_report_id','=',rec.id),
                ],limit=1)
                if existing_allocation_id:
                    existing_allocation_id.purchase_qty += current_buy_qty
                else:
                    vals = {
                        'purchase_order_line_id':po_line.id,
                        'job_order_id':rec.job_order_id.id,
                        'release_order_id':rec.release_order_id.id,
                        'work_order_report_id': rec.id,
                        'purchase_qty' : current_buy_qty
                    }  
                    allocation_rec = self.env['purchase.quantity.allocation'].create(vals)
                po_line._compute_allocation_remaining_qty()
                available_qty_to_purchase -= current_buy_qty
            
                if available_qty_to_purchase==0:
                    break
            return