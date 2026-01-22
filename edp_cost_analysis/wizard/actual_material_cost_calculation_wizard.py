from odoo import api,fields,models,_ 
from odoo.exceptions import UserError
import datetime
import requests

class ActualMaterialCostCalculation(models.TransientModel):
    _name= "actual.material.cost.wizard"
    _description ="This will show the calculation used for different prep operations"
    work_order_report_id = fields.Many2one('work.order.report')
    detail_no = fields.Char('Detail No',related='work_order_report_id.detail_no')
    release_order_id = fields.Many2one('release.order','Release Order',related='work_order_report_id.release_order_id')
    sale_order_id = fields.Many2one('sale.order', 'Sale Order',related='work_order_report_id.sale_order_id')
    job_order_id = fields.Many2one('job.order', 'Job Order',related='work_order_report_id.job_order_id' )
    product_id = fields.Many2one('product.product','Product',related='work_order_report_id.product_id')
    product_bom_id = fields.Many2one('mrp.bom', 'Product Bom',related='work_order_report_id.mrp_bom_line_id.bom_id')
    product_qty = fields.Integer('Engineering relese Qty',related='work_order_report_id.engi_release_qty')
    component_bom_line_id = fields.Many2one('mrp.bom.line', 'Component Bom Line',related='work_order_report_id.mrp_bom_line_id')  
    component_id= fields.Many2one('product.product','Component',related='work_order_report_id.component_id')
    po_qty = fields.Float('Total Qty',related='work_order_report_id.po_qty')
    # release_no = fields.Integer('Release No')
    actual_material_cost_line_ids = fields.One2many('actual.material.cost.lines','release_order_id')
    estimated_material_unit_qty = fields.Float('Unit Quantity',related='work_order_report_id.mrp_bom_line_id.unit_quantity')
    estimated_material_engi_release_qty = fields.Integer('Engineer Release Qty',related='work_order_report_id.release_order_id.engi_release_qty')
    estimated_material_price_cad = fields.Float('Price(CAD)/Piece',related='work_order_report_id.mrp_bom_line_id.cost_cad_piece')
    estimated_total_qty = fields.Float('Total Estimated Qty',compute='_compute_estimated_total_qty')
    estimated_material_cost = fields.Float('Material Cost',related='work_order_report_id.estimated_material_cost')

    @api.onchange('estimated_material_unit_qty','estimated_material_engi_release_qty')
    @api.depends('estimated_material_unit_qty','estimated_material_engi_release_qty')
    def _compute_estimated_total_qty(self):
        for rec in self:
            rec.estimated_total_qty = rec.estimated_material_unit_qty * rec.estimated_material_engi_release_qty
    def open_bom_line(self):
        # Perform any necessary logic here
        # Retrieve the `bom_line_id` related to the current record
        bom_line_id = self.work_order_report_id.mrp_bom_line_id.id

        # Open the `bom_line_id` record
        # action = self.env.ref('verts_v16_kringer_order.mrp_bom_line_view_form').read()[0]
        # action = self.env.ref('mrp.action_mrp_bom_line_form').read()[0]
        # action['views'] = [(self.env.ref('verts_v16_kringer_order.mrp_bom_line_view_form').id, 'form')]
        # action['res_id'] = bom_line_id

        view_id = self.env.ref('verts_v16_kringer_order.mrp_bom_line_view_form').id  # Replace 'my_module.my_form_view_id' with the actual external ID of your form view
        return {
            'name': 'Form View',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mrp.bom.line',
            'view_id': view_id,
            'res_id': bom_line_id,
            'target': 'current',
        }
        
        
    @api.model
    def default_get(self,default_fields):
        res = super(ActualMaterialCostCalculation, self).default_get(default_fields)
        
        work_order_report_id = self.env.context.get('work_order_report_id')
        work_order_report_id = self.env['work.order.report'].search([('id','=',work_order_report_id)],limit=1)
        res['work_order_report_id'] = work_order_report_id.id
        # release_order_id = self.env['release.order'].search([('id','=',work_order_report_id.release_order_id.id)],limit=1)
        pq_allocation_ids = self.env['purchase.quantity.allocation'].search([('work_order_report_id','=',work_order_report_id.id),('state','in',['purchase','done'])])
        # res['release_order_id'] = release_order_id.id
        # res['sale_order_id'] = release_order_id.sale_order_id.id
        # res['job_order_id'] = release_order_id.job_order_id.id
        # res['product_id'] = release_order_id.product_id.id
        # res['po_qty'] = release_order_id.po_qty
        # res['release_no'] = release_order_id.release_no

        actual_material_cost_lines = [(5,0,0)]

        for rec in pq_allocation_ids:
            po_id = rec.purchase_order_line_id.order_id
            vals = {
                'purchase_quantity_allocation_ids' : rec.id ,
                # 'release_order_ids' : release_order_id.id ,
                'purchase_order_line_id' : rec.purchase_order_line_id.id,
                'purchase_order_id' : rec.purchase_order_line_id.order_id.id,
                'purchase_qty' : rec.purchase_qty,
                'unit_cost' : rec.unit_cost,
                'currency' : po_id.currency_id.name,
                'total_cost' : rec.total_cost,
                'total_cad_cost' : (self.get_exchanged_amount(rec) if po_id.currency_id.name!='CAD' else rec.total_cost)
            }
            actual_material_cost_lines.append((0,0,vals))
        res['actual_material_cost_line_ids'] = actual_material_cost_lines
        return res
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

class ActualMaterialCostLines(models.TransientModel):
    _name="actual.material.cost.lines"
    _description = "actual.material.cost.lines"


    
    purchase_quantity_allocation_ids = fields.Many2one('purchase.quantity.allocation')
    release_order_id = fields.Many2one("actual.material.cost.wizard",'Release Order')
    # purchase_order_line_id = fields.Many2one('purchase.order.line',related='purchase_quantity_allocation_ids.purchase_order_line_id')
    # purchase_order_id = fields.Many2one('purchase.order',related='purchase_order_line_id.order_id')
    # purchase_qty = fields.Integer('Purchase Qty',related='purchase_quantity_allocation_ids.purchase_qty')
    # unit_cost = fields.Float('Unit Cost',related='purchase_quantity_allocation_ids.unit_cost')
    # total_cost = fields.Float('Total Cost',related='purchase_quantity_allocation_ids.total_cost')

    purchase_order_line_id = fields.Many2one('purchase.order.line')
    purchase_order_id = fields.Many2one('purchase.order')
    purchase_qty = fields.Float('Purchase Qty')
    currency = fields.Char('Currency')
    unit_cost = fields.Float('Unit Cost')
    total_cost = fields.Float('Total Cost')
    total_cad_cost = fields.Float('Total Cad Cost')