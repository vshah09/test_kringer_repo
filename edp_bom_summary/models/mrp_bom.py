# -*- coding: utf-8 -*-

import math
# import simplejson
import json as simplejson
import io
import base64
from lxml import etree
from odoo.http import request
from odoo.tools.misc import xlwt
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.tools import html2plaintext




class MRPBomInherited(models.Model):
    _name = 'mrp.bom'
    _inherit = ['mrp.bom', 'mail.activity.mixin']
    _description = "Mrp.Bom"


    @api.depends('bom_line_ids', 'bom_line_ids.raw_weight', 'bom_template_id')
    def compute_total_raw_weight(self):
        """ To compute Total Raw Weight in BOM """
        for rec in self:
            raw_weight = 0
            for rec1 in rec.bom_line_ids:
                if rec1.formula_type_id.name != 'SHEET':
                    raw_weight += rec1.raw_weight
            rec.total_raw_weight = raw_weight

    @api.depends('bom_line_ids', 'bom_line_ids.rack_weight', 'bom_template_id')
    def compute_total_rack_weight(self):
        """ To compute Total Rack Weight in BOM """

        for rec in self:
            try:
                total_rack_weight = 0
                for rec1 in rec.bom_line_ids:
                    if rec1.formula_type_id.name != 'SHEET':
                        total_rack_weight += rec1.total_rack_weight
                rec.total_rack_weight = total_rack_weight
            except:
                rec.total_rack_weight = 0


    @api.depends('potential_drop', 'total_raw_weight', 'bom_template_id')
    def compute_percent_drop(self):
        """ To compute Percent Drop in BOM """
        for rec in self:
            rec.percent_drop = (rec.potential_drop / rec.total_raw_weight )* 100 if rec.total_raw_weight > 0 else 1

    @api.depends('total_raw_weight', 'total_rack_weight', 'bom_template_id')
    def compute_potential_drop(self):
        """ To compute Potential Drop in BOM """
        for rec in self:
            rec.potential_drop = rec.total_raw_weight - rec.total_rack_weight

    @api.depends('bom_line_ids', 'bom_line_ids.total_cost_cad', 'bom_template_id')
    def compute_total_cost_cdn(self):
        """ To compute Total Cost CDN in BOM """
        for rec in self:
            rec.total_cost_cdn = sum(rec.bom_line_ids.mapped('total_cost_cad'))

    @api.depends('total_cost_cdn', 'product_qty', 'bom_template_id')
    def compute_cost_per_rack_cad(self):
        """ To compute Cost Per Rack CAD in BOM """
        for rec in self:
            rec.cost_per_rack_cad = rec.total_cost_cdn / rec.product_qty

    @api.depends('bom_line_ids', 'bom_line_ids.prep_labour', 'bom_template_id')
    def compute_total_prep_labour(self):
        """ To compute Total Prep Labour in BOM """

        for rec in self:

            total = 0

            for line in rec.bom_line_ids :

                total = total + (line.prep_labour * line.product_qty)



            rec.total_prep_labour = total

    @api.depends('bom_line_ids', 'bom_line_ids.gut_labour', 'bom_template_id')
    def compute_total_gut_labour(self):
        """ To compute Total Gut Labour in BOM """
        for rec in self:
            rec.total_gut_labour = sum(rec.bom_line_ids.mapped('gut_labour'))

    @api.depends('bom_line_ids', 'bom_line_ids.weld_inches', 'bom_template_id')
    def compute_total_weld_inches(self):
        """ To compute Total Weld Inches in BOM """

        for rec in self:

            total = 0

            for line in rec.bom_line_ids :

                total = total + (line.weld_inches * line.product_qty)

            rec.total_weld_inches = total
    @api.depends('bom_line_ids', 'bom_line_ids.assembly_labour', 'bom_template_id')
    def compute_total_assembly_labour(self):
        """ To compute Total Assembly Labour in BOM """
        for rec in self:

            total = 0

            for line in rec.bom_line_ids :

                total = total + (line.assembly_labour * line.product_qty)

            rec.total_assembly_labour = total

    def compute_total_vendor_detail_purchases(self):
        purchase = self.env['purchase.order']
        for rec in self:
            rec.total_vendor_detail_purchases = len(purchase.search([('vendor_detail_bom_id', '=', rec.id)]))

    @api.model
    def default_get(self, default_fields):
        """ To set Currency Configurations and Summary Tables lines in BOM """
        res = super(MRPBomInherited, self).default_get(default_fields)
        currencies = self.env['res.currency'].search([])
        currency_configurations = []
        for currency in currencies:
            currency_configurations.append((0, 0, {'currency_id': currency.id,
                                                'labour_rate': 100
                                                 if currency.name == 'CAD' else 0}))
        res['currency_configuration_ids'] = currency_configurations
        summary_adjustmnet_list = self.get_summary_adjustment_table()
        res['summary_adjustment_table_ids'] = summary_adjustmnet_list
        summary_cost_chart_list = self.get_summary_cost_chart()
        res['summary_cost_chart_ids'] = summary_cost_chart_list
        summary_detail_table_list = self.get_summary_detail_table()
        res['summary_detail_table_ids'] = summary_detail_table_list
        sub_assemblies_list = self.get_default_sub_assembly_list()
        res['sub_assembly_ids'] = sub_assemblies_list
        return res

    def get_default_sub_assembly_list(self):
        weld_workcenter = self.env.ref('essex_weld_bom.work_weld_default')
        paint_workcenter = self.env.ref('essex_weld_bom.work_paint_default')
        wash_workcenter = self.env.ref('essex_weld_bom.work_wash_default')
        assembly_workcenter = self.env.ref('essex_weld_bom.work_assembly_default')
        return [(0, 0, {'name': 'Weld Default', 'parent_selection': 'weld', 'workcenter_id': weld_workcenter.id}),
                (0, 0, {'name': 'Paint Default', 'parent_selection': 'paint', 'workcenter_id': paint_workcenter.id}),
                (0, 0, {'name': 'Wash Default', 'parent_selection': 'wash', 'workcenter_id': wash_workcenter.id}),
                (0, 0, {'name': 'Assembly Default', 'parent_selection': 'assembly', 'workcenter_id': assembly_workcenter.id})]

    def add_wash_time(self):
        summary_adjustmnet_list = []
        # check_list = ('wash_time','sandblast_time','stencil_time')

        
        summary_adjustmnet_list.append((0, 0, {'name': 'Wash Time', 'adjustment_type': 'wash_time'}))
        
        self.summary_adjustment_table_ids = summary_adjustmnet_list

        return





    def get_summary_adjustment_table(self):
        """ To set default Summary Adjustment Table while creating new BOM """
        summary_adjustmnet_list = []
        summary_adjustmnet_list.append((0, 0, {'name': 'Weld Time', 'adjustment_type': 'weld_runtime'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Clean Up Time', 'adjustment_type': 'clean_up_time'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Handle Time', 'adjustment_type': 'handle_time'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Wash Time', 'adjustment_type': 'wash_time'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Sandblast Time', 'adjustment_type': 'sandblast_time'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Prime Paint Time', 'adjustment_type': 'prime_paint_time'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Finish Paint Time', 'adjustment_type': 'finish_paint_time'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'BOM Paint Time',  'adjustment_type': 'bom_paint_runtime'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Stencil Time', 'adjustment_type': 'stencil_time'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Inspection Time', 'adjustment_type': 'inspection_time'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Inspection Time 2', 'adjustment_type': 'inspection_time_two'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'BOM Inspection Time',  'adjustment_type': 'bom_inspect_runtime'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Make Fixtures', 'adjustment_type': 'make_fixtures'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'BOM Fixture Time',  'adjustment_type': 'bom_fixture_runtime'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Tooling', 'adjustment_type': 'tooling'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Proto Time', 'adjustment_type': 'proto_time'}))
        summary_adjustmnet_list.append((0, 0, {'name': 'Design Time', 'adjustment_type': 'design_time'}))
        return summary_adjustmnet_list

    def get_summary_cost_chart(self):
        """ To set default Summary Cost Chart while creating new BOM """
        summary_cost_chart_list = []
        # summary_cost_chart_list.append((0, 0, {'name': 'Labour Rate', 'cost_rate_type': 'labour_rate'}))
        # summary_cost_chart_list.append((0, 0, {'name': '$US Labour Rate', 'cost_rate_type': 'us_labour_rate'}))
        # summary_cost_chart_list.append((0, 0, {'name': '$US Buy Rate'}))
        # summary_cost_chart_list.append((0, 0, {'name': '$MXN Labour Rate', 'cost_rate_type': 'mxn_labour_rate'}))
        # summary_cost_chart_list.append((0, 0, {'name': '$MXN Buy Rate'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Efficiency %', 'rate': 100}))
        summary_cost_chart_list.append((0, 0, {'name': 'Material Markup %', 'cost_rate_type': 'material_markup', 'rate': 10}))
        summary_cost_chart_list.append((0, 0, {'name': 'Labour Markup %', 'cost_rate_type': 'labour_markup', 'rate': 0.0}))
        summary_cost_chart_list.append((0, 0, {'name': 'Commission Rate %', 'cost_rate_type': 'commission_rate'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Duty Cost %', 'cost_rate_type': 'duty_cost_per', 'rate': 0.5}))
        summary_cost_chart_list.append((0, 0, {'name': 'Weld Rate (inches/min)', 'cost_rate_type': 'weld_rate', 'rate': 6}))
        summary_cost_chart_list.append((0, 0, {'name': 'F. O. B. Point'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Vehicle Type', 'cost_rate_type': 'vehicle_type'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Stackable Rack', 'cost_rate_type': 'stackable_rack'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Total Truck Loads', 'cost_rate_type': 'total_truck_loads'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Max Units/Load', 'cost_rate_type': 'max_unit_per_load'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Tare Weight', 'cost_rate_type': 'tare_weight'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Max Weight/Truck', 'cost_rate_type': 'max_weight_per_truck'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Freight Cost/Load', 'cost_rate_type': 'freight_cost_per_load'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Actual Freight', 'cost_rate_type': 'actual_freight'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Include Actual Freight', 'cost_rate_type': 'include_actual_freight', 'is_enable': True}))
        summary_cost_chart_list.append((0, 0, {'name': 'Brokerage Cost/Load', 'cost_rate_type': 'brokerage_cost_per_load'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Inbound Freight', 'cost_rate_type': 'inbound_freight'}))
        return summary_cost_chart_list

    def get_summary_detail_table(self):
        """ To set default Summary Detail Table while creating new BOM """
        summary_detail_table_list = []
        summary_detail_table_list.append((0, 0, {'name': 'Prep Labour', 'summary_detail_type': 'prep_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Weld Labour', 'summary_detail_type': 'weld_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Gut Labour', 'summary_detail_type': 'gut_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Paint Labour', 'summary_detail_type': 'paint_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Stencil Labour', 'summary_detail_type': 'stencil_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Assembly Labour', 'summary_detail_type': 'assembly_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Inspect Labour', 'summary_detail_type': 'inspect_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Fixture Labour', 'summary_detail_type': 'fixture_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Tooling Labour', 'summary_detail_type': 'tooling_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Proto Labour', 'summary_detail_type': 'proto_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Design Labour', 'summary_detail_type': 'design_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Unit Labour', 'summary_detail_type': 'unit_labour'}))

        summary_detail_table_list.append((0, 0, {'name': 'Material Cost', 'summary_detail_type': 'material_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Material Markup', 'summary_detail_type': 'material_markup_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Manufactuing Cost', 'summary_detail_type': 'manufacturing_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Commissions', 'summary_detail_type': 'commissions'}))
        summary_detail_table_list.append((0, 0, {'name': 'Factory Cost', 'summary_detail_type': 'factory_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Freight Cost', 'summary_detail_type': 'freight_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Net Selling Price', 'summary_detail_type': 'net_selling_price'}))
        summary_detail_table_list.append((0, 0, {'name': 'Duty Cost', 'summary_detail_type': 'duty_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Brokerage Cost', 'summary_detail_type': 'brokerage_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Basic Selling Price', 'summary_detail_type': 'basic_selling_price'}))
        summary_detail_table_list.append((0, 0, {'name': 'Quoted Price', 'summary_detail_type': 'quoted_price'}))
        return summary_detail_table_list

    @api.depends('summary_adjustment_table_ids', 'summary_adjustment_table_ids.run_time')
    def compute_total_time_assembly(self):
        for rec in self:
            clean_up_time = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'clean_up_time')
            handle_time = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'handle_time')
            wash_time = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'wash_time')
            sandblast_time = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'sandblast_time')
            prime_paint_time = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'prime_paint_time')
            finish_paint_time = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'finish_paint_time')
            stencil_time = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'stencil_time')
            inspection_time = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'inspection_time')
            inspection_time_two = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'inspection_time_two')
            tooling = rec.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'tooling')
            total_run_time = sum(clean_up_time.mapped('run_time')) + sum(handle_time.mapped('run_time')) + sum(wash_time.mapped('run_time')) + sum(sandblast_time.mapped('run_time')) + sum(prime_paint_time.mapped('run_time')) + sum(finish_paint_time.mapped('run_time')) + sum(stencil_time.mapped('run_time')) + sum(inspection_time.mapped('run_time')) + sum(inspection_time_two.mapped('run_time')) + sum(tooling.mapped('run_time'))
            weld_rate = sum(rec.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'weld_rate').mapped('rate'))
            weld_time = 0.0
            labour_time = 0.0
            gut_time = 0.0
            for line in rec.bom_line_ids:
                calc_weld_rate = weld_rate if weld_rate > 0 else 1
                weld_time += line.weld_inches * line.product_qty / calc_weld_rate
            for line in rec.bom_line_ids.filtered(lambda bl: bl.weld_inches > 0):
                labour_time += (line.inspect_labour + line.paint_labour + line.assembly_labour) * line.product_qty
            for line in rec.bom_line_ids.mapped('sub_gut_operation_ids'):
                gut_time += (line.hit_time + line.no_of_hits + line.no_of_men) * line.bom_line_id.product_qty
            rec.total_time_assembly = (total_run_time + weld_time + labour_time + gut_time) * 0.9

    bom_template_id = fields.Many2one('mrp.bom.template', string='BOM Template')
    partner_id = fields.Many2one('res.partner', string='Customer')
    description = fields.Char(string='Description')
    rack_code = fields.Char(string='Rack Code')
    drawing_no = fields.Char(string='Drawing No')
    drawing_revision = fields.Char(string='Drawing Revision')
    estimator_id = fields.Many2one('res.users', string='Estimator')
    image = fields.Binary(string='Image')
    currency_id = fields.Many2one('res.currency', string='Currency')
    currency_configuration_ids = fields.One2many('res.currency.configuration', 'bom_id', string='Currencies')
    total_raw_weight = fields.Float(string='Total Raw Weight', compute='compute_total_raw_weight')
    total_rack_weight = fields.Float(string='Total Rack Weight', compute='compute_total_rack_weight')
    percent_drop = fields.Float(string='Percent Drop', compute='compute_percent_drop')
    potential_drop = fields.Float(string='Potential Drop', compute='compute_potential_drop')
    total_cost_cdn = fields.Float(string='Total Cost CDN', compute='compute_total_cost_cdn')
    cost_per_rack_cad = fields.Float(string='Cost Per Rack CAD', compute='compute_cost_per_rack_cad')
    total_prep_labour = fields.Float(string='Total Prep Labour', compute='compute_total_prep_labour')
    total_gut_labour = fields.Float(string='Total Gut Labour', compute='compute_total_gut_labour')
    total_weld_inches = fields.Float(string='Total Weld Inches', compute='compute_total_weld_inches')
    total_assembly_labour = fields.Float(string='Total Assembly Labour', compute='compute_total_assembly_labour')
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed'), ('engineering', 'Engineering'), ('lock', 'Lock')], string='State', default='draft', copy=False, tracking=True)
    summary_adjustment_table_ids = fields.One2many('summary.adjustment.table', 'bom_id', string='Summary Adjustment Table')
    summary_cost_chart_ids = fields.One2many('summary.cost.chart', 'bom_id', string='Cost Chart')
    summary_detail_table_ids = fields.One2many('summary.detail.table', 'bom_id', string='Summary Detail Table')
    revision_control_ids = fields.One2many('revision.control', 'bom_id', string='Revision Controls')
    engineering_support_task_ids = fields.One2many('bom.engineering.support.task', 'bom_id', string="Engineering Support Task")
    shop_support_task_ids = fields.One2many('bom.shop.support.task', 'bom_id', string="Shop Support Task")
    total_revision_lines = fields.Integer(string='Total Revision Lines')
    engineering_support_task_summary_ids = fields.One2many('engineering.support.task.summary', 'bom_id', string='Engineering Support Task Summary')
    shop_support_task_summary_ids = fields.One2many('shop.support.task.summary', 'bom_id', string='Shop Support Task Summary')
    sub_assembly_ids = fields.One2many('mrp.sub.assembly', 'bom_id', string='Sub Assembly', copy=False)
    filename = fields.Char(string='File Name')
    excel_tdp_file = fields.Binary(string='Excel File')
    cost_filename = fields.Char(string='Cost File Name')
    excel_cost_file = fields.Binary(string='Excel Cost File')
    bom_notes = fields.Text(string='Notes')
    bom_type = fields.Selection([('normal_bom', 'Normal BOM'), ('eng_bom', 'Engineering BOM')], default='normal_bom', string='Type', required=True)
    total_time_assembly = fields.Float(string='Total Assembly Time', compute='compute_total_time_assembly')
    quoted_price = fields.Float(string='Quoted Price')
    total_vendor_detail_purchases = fields.Integer(compute='compute_total_vendor_detail_purchases', string='Vendor Purchase Order')
    bom_vendor_detail_ids = fields.One2many('bom.vendor.detail', 'bom_id', string='BOM Vendor Details')
    
    @api.model
    def fields_view_get(self, view_id=None, view_type=False, toolbar=False, submenu=False):
        """ To set BOM in readonly form when state is locked """
        res = super(MRPBomInherited, self).fields_view_get(view_id=view_id, view_type=view_type, toolbar=toolbar, submenu=submenu)
        doc = etree.XML(res['arch'])
        if view_type == 'form':
            for node in doc.xpath("//field"):
                modifiers = simplejson.loads(node.get("modifiers"))
                if 'readonly' not in modifiers:
                    modifiers['readonly'] = [['state','=','lock']]
                else:
                    if type(modifiers['readonly']) != bool:
                        modifiers['readonly'].insert(0, '|')
                        modifiers['readonly'] += [['state','=','lock']]
                node.set('modifiers', simplejson.dumps(modifiers))
                res['arch'] = etree.tostring(doc)
        return res

    def append_zero_detail_no(self):
        for line in self.bom_line_ids:
            if line.detail_no.isdigit():
                line.detail_no = '0%s' % line.detail_no
        return True

    def reset_to_draft(self):
        """ To set BOM to Draft state """
        self.state = 'draft'

    def set_to_confirmed(self):
        """ To set BOM to Confirmed state """
        self.state = 'confirmed'
    
    def set_engineering_state(self):
        self.state = 'engineering'

    def set_to_lock(self):
        """ To set BOM to Lock state """
        self.state = 'lock'

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        """ From the Import Iines wizard to make sure that user will not select same BOM to import lines. """
        context = dict(self.env.context)
        args = args or []
        if 'wizard_bom' in context:
            args.append(('id', '!=', context['wizard_bom']))
        return super(MRPBomInherited, self)._name_search(name=name, args=args, operator=operator, limit=limit, name_get_uid=name_get_uid)

    @api.model
    def search_read(self, domain=None, fields=None, offset=0, limit=None, order=None, **read_kwargs):
        """ From the Import Iines wizard to make sure that user will not select same BOM to import lines. """
        context = dict(self.env.context)
        domain = domain or []
        if 'wizard_bom' in context:
            domain.append(('id', '!=', context['wizard_bom']))
        return super(MRPBomInherited, self).search_read(domain=domain, fields=fields, offset=offset, limit=limit, order=order, **read_kwargs)

    def compute_component_lines_from_template(self, line):
        """ To Prepare data from BOM template """
        sub_assembly_obj = self.env['mrp.sub.assembly']
        prep_operations_list = []
        gut_operations_list = []
        sub_assembly_list = []
        for prep_operation in line.prep_operation_ids:
            prep_operations_data = {'prep_operation_id': prep_operation.prep_operation_id.id,
                                    'prep_sequence': prep_operation.prep_sequence,
                                    'hit_time': prep_operation.hit_time,
                                    'no_of_hits': prep_operation.no_of_hits,
                                    'no_of_men': prep_operation.no_of_men,
                                    'run_time': prep_operation.run_time,
                                    'set_up_time': prep_operation.set_up_time,
                                    'short_name': prep_operation.short_name}
            prep_operations_list.append((0, 0, prep_operations_data))
        for gut_operation in line.gut_operation_ids:
            gut_operation_data = {'gut_operation_id': gut_operation.gut_operation_id.id,
                                'hit_time': gut_operation.hit_time,
                                'no_of_hits': gut_operation.no_of_hits,
                                'no_of_men': gut_operation.no_of_men,
                                'set_up_time': gut_operation.set_up_time,
                                'active': gut_operation.active}
            gut_operations_list.append((0, 0, gut_operation_data))
        for sub_assembly in line.sub_assembly_ids:
            sub_assembly_data = {'bom_id': self.id,
                                'product_id': sub_assembly.product_id.id,
                                'quantity': sub_assembly.quantity,
                                }
            assembly_id = sub_assembly_obj.create(sub_assembly_data)
            sub_assembly_list.append(assembly_id.id)

        return {'detail_no': line.detail_no,
                'product_qty': line.product_qty,
                'product_id': line.product_id.id,
                'bom_length': line.bom_length,
                'bom_length_mm': line.bom_length_mm,
                'bom_length_selection': line.bom_length_selection,
                'bom_width': line.bom_width,
                'bom_width_mm': line.bom_width_mm,
                'stock_length': line.stock_length,
                'stock_width': line.stock_width,
                'lead_time': line.lead_time,
                'product_uom_id': line.product_uom_id.id,
                'formula_type_id': line.formula_type_id.id,
                'material_weight': line.material_weight,
                'material_notes': line.material_notes,
                'weld_inches': line.weld_inches,
                'assembly_labour': line.assembly_labour,
                'paint_labour': line.paint_labour,
                'wash_labour': line.wash_labour,
                'inspect_labour': line.inspect_labour,
                'fixture_labour': line.fixture_labour,
                'supplier_id': line.supplier_id.id,
                'currency_id': line.currency_id.id,
                'date_of_price': line.date_of_price,
                'price': line.price,
                'hedge': line.hedge,
                'freight_rate': line.freight_rate,
                'no_of_truck_loads': line.no_of_truck_loads,
                'revision_description': line.revision_description,
                'is_set_prep_defaults': line.is_set_prep_defaults,
                'prep_operation_ids': prep_operations_list,
                'sub_gut_operation_ids': gut_operations_list,
                'sub_assembly_ids': [(6, 0, sub_assembly_list)],
                }

    @api.onchange('bom_template_id')
    def onchange_bom_template_id(self):
        """ To fill the fields when BOM template is selected """
        if self.bom_template_id:
            self.product_tmpl_id = self.bom_template_id.product_tmpl_id.id
            self.product_id = self.bom_template_id.product_id.id
            self.product_qty = self.bom_template_id.product_qty
            self.type = self.bom_template_id.type
            self.company_id = self.bom_template_id.company_id.id
            component_lines = []
            sub_assembly_ids_list = []
            for line in self.bom_template_id.mrp_bom_template_line_ids:
                data = self.compute_component_lines_from_template(line)
                component_lines.append((0, 0, data))
            self.bom_line_ids = component_lines

    def set_revision_lines(self, vals):
        """ Add the revision lines in BOM when any change occur in Component lines """
        revision_lines = []
        context = dict(self.env.context)
        total_revision_line = self.total_revision_lines or 0
        if 'bom_line_ids' in vals and self.state == 'engineering':
            for bom_line in vals['bom_line_ids']:
                line_vals = bom_line[2]
                check_line_list = line_vals and set(line_vals.keys()) - set(['supplier_id', 'currency_id', 'price', 'date_of_price', 'revision_description'])
                if bom_line[2] and check_line_list:
                    total_revision_line += 1
                    bom_line_id = self.bom_line_ids.filtered(lambda blid: blid.id == bom_line[1])
                    revision_data = {'job_no': 1,
                                    'detail_no': bom_line_id.detail_no,
                                    'rev_no': total_revision_line,
                                    'revision_description': bom_line_id.revision_description,
                                    'drawing_no': 0,
                                    'revision_datetime': fields.datetime.now(),
                                    'revised_by': self.env.user.id}
                    revision_lines.append((0, 0, revision_data))
        if revision_lines:
            context.update({'revision_lines': True})
            self.revision_control_ids = revision_lines
            self.total_revision_lines = total_revision_line
        return True

    def checkBomLines(self):
        """ Constrains for Component lines """
        detail_no = self.bom_line_ids.mapped('detail_no')
        if len(detail_no) > len(list(set(self.bom_line_ids.mapped('detail_no')))):
            raise ValidationError(_("Duplicate Detail No. Exist !"))
        for line in self.bom_line_ids:
            if line.weld_inches == 0.0 and line.wash_labour == 0.0 and line.assembly_labour == 0.0 and line.paint_labour == 0.0 and line.inspect_labour == 0.0 and line.fixture_labour == 0.0:
                raise ValidationError(_('Labour value should not be zero ! \n Detail No.: %s' % line.detail_no))
            if line.yield_amount == 0.0:
                raise ValidationError(_('Yield amount should not be zero ! \n Detail No.: %s' % line.detail_no))
            if line.bom_length > line.stock_length and line.formula_type_id.code != '3':
                raise ValidationError(_('BOM Length can not be more than Stock Length ! \n Detail No.: %s' % line.detail_no))
            if line.bom_width > line.stock_width and line.formula_type_id.code != '3':
                raise ValidationError(_('BOM Width can not be more than Stock Width ! \n Detail No.: %s' % line.detail_no))
            if line.bom_length == 0 and line.formula_type_id.code in ['1', '4']:
                raise ValidationError(_('BOM Length can not be Zero ! \n Detail No.: %s' % line.detail_no))
            if line.bom_length == 0 and line.bom_width == 0 and line.formula_type_id.code in ['2', '5', '6', '7']:
                raise ValidationError(_("BOM Length and width can not be Zero ! \n Detail No.: %s" % line.detail_no))

    @api.model_create_multi
    def create(self, vals_list):
        """ To compute the summary tables and check constrains while creating the new BOM """
        all_bom = super(MRPBomInherited, self).create(vals_list)
        for res in all_bom:
            res.summary_adjustment_table_ids.compute_run_time_weld(res.summary_cost_chart_ids, res.bom_line_ids)
            res.summary_adjustment_table_ids.compute_paint_labour(res.bom_line_ids)
            res.summary_adjustment_table_ids.compute_inspect_labour(res.bom_line_ids)
            res.summary_adjustment_table_ids.compute_compute_fixture_labour(res.bom_line_ids)
            res.summary_cost_chart_ids.compute_us_labour_rate(res.currency_configuration_ids)
            res.summary_cost_chart_ids.compute_mxn_labour_rate(res.currency_configuration_ids)
            res.summary_cost_chart_ids.compute_tare_weight(res.bom_line_ids)
            res.summary_cost_chart_ids.compute_max_weight_per_truck()
            res.summary_cost_chart_ids.compute_actual_freight()
            res.summary_cost_chart_ids.compute_inbound_freight(res.bom_line_ids, res.currency_id, res.currency_configuration_ids)
            res.summary_detail_table_ids.compute_prep_labour(res, res.summary_cost_chart_ids)
            res.summary_detail_table_ids.compute_weld_labour(res.summary_adjustment_table_ids)
            res.summary_detail_table_ids.compute_gut_labour(res)
            res.summary_detail_table_ids.compute_paint_labour(res)
            res.summary_detail_table_ids.compute_stencil_labour(res)
            res.summary_detail_table_ids.compute_assembly_labour(res)
            res.summary_detail_table_ids.compute_inspect_labour(res)
            res.summary_detail_table_ids.compute_fixture_labour(res)
            res.summary_detail_table_ids.compute_tooling_labour(res)
            res.summary_detail_table_ids.compute_proto_labour(res)
            res.summary_detail_table_ids.compute_design_labour(res)
            res.summary_detail_table_ids.compute_unit_labour(res)
            res.summary_detail_table_ids.compute_material_cost(res)
            res.summary_detail_table_ids.compute_material_markup_cost(res)  
            res.summary_detail_table_ids.compute_labour_markup_cost(res)  
            
            res.summary_detail_table_ids.compute_manufacturing_cost(res)
            res.summary_detail_table_ids.compute_commissions(res)
            res.summary_detail_table_ids.compute_factory_cost(res)
            res.summary_detail_table_ids.compute_freight_cost(res)
            res.summary_detail_table_ids.compute_net_selling_price(res)
            res.summary_detail_table_ids.compute_duty_cost(res)
            res.summary_detail_table_ids.compute_brokerage_cost(res)
            res.summary_detail_table_ids.compute_basic_selling_price(res)
            res.checkBomLines()
        return all_bom

    def set_support_tasks(self):
        engineering_summaries = self.engineering_support_task_ids.filtered(lambda estid: estid.blend_to_unit_time and estid.bom_engineering_support_id.id in self.engineering_support_task_summary_ids.mapped('bom_engineering_support_id').ids)
        shop_summaries = self.shop_support_task_ids.filtered(lambda sstid: sstid.blend_to_unit_time and sstid.bom_shop_support_id.id in self.shop_support_task_summary_ids.mapped('bom_shop_support_id').ids)
        add_engineering_summaries = self.engineering_support_task_ids.filtered(lambda estid: not estid.blend_to_unit_time and estid.bom_engineering_support_id.id not in self.engineering_support_task_summary_ids.mapped('bom_engineering_support_id').ids)
        add_shop_summaries = self.shop_support_task_ids.filtered(lambda sstid: not sstid.blend_to_unit_time and sstid.bom_shop_support_id.id not in self.shop_support_task_summary_ids.mapped('bom_shop_support_id').ids)
        exist_engineering_summaries = self.engineering_support_task_ids.filtered(lambda estid: not estid.blend_to_unit_time and estid.bom_engineering_support_id.id in self.engineering_support_task_summary_ids.mapped('bom_engineering_support_id').ids)
        exist_shop_summaries = self.shop_support_task_ids.filtered(lambda sstid: not sstid.blend_to_unit_time and sstid.bom_shop_support_id.id in self.shop_support_task_summary_ids.mapped('bom_shop_support_id').ids)
        delete_engineer_summary_lines = self.engineering_support_task_summary_ids.filtered(lambda estsid: estsid.bom_engineering_support_id.id not in self.engineering_support_task_ids.mapped('bom_engineering_support_id').ids)
        delete_shop_summary_lines = self.shop_support_task_summary_ids.filtered(lambda sstsid: sstsid.bom_shop_support_id.id not in self.shop_support_task_ids.mapped('bom_shop_support_id').ids)
        engineering_summaries_vals = [(2, delete.id) for delete in delete_engineer_summary_lines]
        shop_summaries_vals = [(2, delete.id) for delete in delete_shop_summary_lines]
        # if engineering_summaries or shop_summaries:
        for engineer in exist_engineering_summaries:
            engineering_summaries_tasks = self.engineering_support_task_summary_ids.filtered(lambda estsid: estsid.bom_engineering_support_id.id == engineer.bom_engineering_support_id.id)
            engineering_summaries_vals.extend([(1, engineering_summary.id, {'setup_time_min': engineer.estimated_hour * 60}) for engineering_summary in engineering_summaries_tasks])
        for shop in exist_shop_summaries:
            shop_summaries_tasks = self.shop_support_task_summary_ids.filtered(lambda sstsid: sstsid.bom_shop_support_id.id == shop.bom_shop_support_id.id)
            shop_summaries_vals.extend([(1, shop_summary.id, {'setup_time_min': shop.estimated_hour * 60}) for shop_summary in shop_summaries_tasks])
        for engineer in engineering_summaries:
            engineering_summaries_tasks = self.engineering_support_task_summary_ids.filtered(lambda estsid: estsid.bom_engineering_support_id.id == engineer.bom_engineering_support_id.id)
            engineering_summaries_vals.extend([(2, engineering_summary.id) for engineering_summary in engineering_summaries_tasks])
        for shop_summary in shop_summaries:
            shop_summaries_tasks = self.shop_support_task_summary_ids.filtered(lambda sstsid: sstsid.bom_shop_support_id.id == shop_summary.bom_shop_support_id.id)
            shop_summaries_vals.extend([(2, shop.id) for shop in shop_summaries_tasks])

        # if add_engineering_summaries or add_shop_summaries:
        for engineer in add_engineering_summaries:
            engineering_summaries_vals.append((0, 0, {'bom_engineering_support_id': engineer.bom_engineering_support_id.id, 'setup_time_min': engineer.estimated_hour * 60}))
        for shop_summary in add_shop_summaries:
            # shop_summaries_tasks = self.shop_support_task_summary_ids.filtered(lambda sstsid: sstsid.bom_shop_support_id.id == engineer.bom_shop_support_id.id)
            shop_summaries_vals.extend([(0, 0, {'bom_shop_support_id': shop_summary.bom_shop_support_id.id, 'setup_time_min': shop_summary.estimated_hour * 60})])

        if engineering_summaries_vals or shop_summaries_vals:
            context = dict(self.env.context)
            context.update({'set_support_tasks': True})
            self.env.context = context
            self.write({'engineering_support_task_summary_ids': engineering_summaries_vals,
                        'shop_support_task_summary_ids': shop_summaries_vals})
        return True

    def write(self, vals):
        """ To compute the summary tables, add revision lines and check constrains while creating the new BOM """
        if 'sub_assembly_ids' in vals:
            keys = [key for key, val in request.session.items() if key.startswith('assembly_ids_')]
            values = [val for key, val in request.session.items() if key.startswith('assembly_ids_')]
            for assembly in vals['sub_assembly_ids']:
                if assembly[0] == 1 and assembly[1] in values and isinstance(assembly[2], dict) and 'sequence' in assembly[2]:
                    sequence = assembly[2]['sequence']
                    filtered_list = list(filter(lambda said: said[0] == 1 and isinstance(said[2], dict) and 'sequence' in said[2] and said[2]['sequence'] == sequence - 1, vals['sub_assembly_ids']))
                    if len(filtered_list) != 0:
                        assembly[2].update({'parent_id': list(filtered_list)[0][1]})
                    elif sequence == 0:
                        assembly[2].update({'parent_id': False})
                    else:
                        parent_assembly_id = self.sub_assembly_ids.filtered(lambda said: said.sequence < sequence)
                        if parent_assembly_id:
                            assembly[2].update({'parent_id': parent_assembly_id[-1].id})

            for key in keys:
                request.session.pop(key)
        old_assembly_lines = self.sub_assembly_ids.ids
        res = super(MRPBomInherited, self).write(vals)
        new_assembly_lines = self.sub_assembly_ids.ids
        context = dict(self.env.context)
        if 'bom_vendor_detail' in context:
            return res
        if 'bom_vendor_detail_ids' not in vals:
            vendor_detail = self.env['bom.vendor.detail']
            for rec in self:
                vendor_list = []
                for line in rec.bom_line_ids:
                    detail_id = vendor_detail.search([('bom_line_id', '=', line.id)], limit=1)
                    if not detail_id and line.supplier_id:
                        vendor_list.append((0, 0, {'bom_line_id': line.id,
                                                'supplier_id': line.supplier_id.id}))
                    elif detail_id and line.supplier_id and not detail_id.purchase_id:
                        vendor_list.append((1, detail_id.id, {'supplier_id': line.supplier_id.id}))
                    elif detail_id and not line.supplier_id and not detail_id.purchase_id:
                        vendor_list.append((2, detail_id.id))
                if vendor_list:
                    rec.with_context({'bom_vendor_detail': True}).write({'bom_vendor_detail_ids': vendor_list})
        # else:
        #     return res
        # if len(new_assembly_lines) > len(old_assembly_lines):
        #     new_lines = list(filter(lambda said: said not in old_assembly_lines, new_assembly_lines))
        #     print(' new_lines = list(filter', new_lines)
        #     for new_line in new_lines:
        #         assembly = self.sub_assembly_ids.filtered(lambda said: said.id == new_line)
        #         sequence = assembly.parent_id.sequence + 1
        #         child_lines = self.sub_assembly_ids.filtered(lambda said: said.id != new_line and said.sequence >= sequence)
        #         assembly.write({'sequence': sequence})
        #         print(' assembly.write', sequence, 'child_lines.filtered(lambda cl: cl.parent_id)', child_lines.filtered(lambda cl: cl.parent_id))
        #         for child_line in child_lines.filtered(lambda cl: cl.parent_id):
        #             print(' child_line.write', child_line)
        #             child_line.write({'sequence': child_line.sequence + 1})

        for rec in self:
            if not context.get('revision_lines'):
                rec.set_revision_lines(vals)
            if not context.get('set_support_tasks'):
                rec.set_support_tasks()
            rec.summary_adjustment_table_ids.compute_run_time_weld(rec.summary_cost_chart_ids, rec.bom_line_ids)
            rec.summary_adjustment_table_ids.compute_paint_labour(rec.bom_line_ids)
            rec.summary_adjustment_table_ids.compute_inspect_labour(rec.bom_line_ids)
            rec.summary_adjustment_table_ids.compute_compute_fixture_labour(rec.bom_line_ids)
            rec.summary_cost_chart_ids.compute_us_labour_rate(rec.currency_configuration_ids)
            rec.summary_cost_chart_ids.compute_mxn_labour_rate(rec.currency_configuration_ids)
            rec.summary_cost_chart_ids.compute_tare_weight(rec.bom_line_ids)
            rec.summary_cost_chart_ids.compute_max_weight_per_truck()
            rec.summary_cost_chart_ids.compute_actual_freight()
            rec.summary_cost_chart_ids.compute_inbound_freight(rec.bom_line_ids, rec.currency_id, rec.currency_configuration_ids)
            rec.summary_detail_table_ids.compute_prep_labour(rec, rec.summary_cost_chart_ids)
            rec.summary_detail_table_ids.compute_weld_labour(rec.summary_adjustment_table_ids)
            rec.summary_detail_table_ids.compute_paint_labour(rec)
            rec.summary_detail_table_ids.compute_stencil_labour(rec)
            rec.summary_detail_table_ids.compute_assembly_labour(rec)
            rec.summary_detail_table_ids.compute_inspect_labour(rec)
            rec.summary_detail_table_ids.compute_fixture_labour(rec)
            rec.summary_detail_table_ids.compute_tooling_labour(rec)
            rec.summary_detail_table_ids.compute_proto_labour(rec)
            rec.summary_detail_table_ids.compute_design_labour(rec)
            rec.summary_detail_table_ids.compute_unit_labour(rec)
            rec.summary_detail_table_ids.compute_material_cost(rec)
            rec.summary_detail_table_ids.compute_material_markup_cost(rec)
            rec.summary_detail_table_ids.compute_labour_markup_cost(rec)
            rec.summary_detail_table_ids.compute_manufacturing_cost(rec)
            rec.summary_detail_table_ids.compute_commissions(rec)
            rec.summary_detail_table_ids.compute_factory_cost(rec)
            rec.summary_detail_table_ids.compute_freight_cost(rec)
            rec.summary_detail_table_ids.compute_net_selling_price(rec)
            rec.summary_detail_table_ids.compute_duty_cost(rec)
            rec.summary_detail_table_ids.compute_brokerage_cost(rec)
            rec.summary_detail_table_ids.compute_basic_selling_price(rec)
            rec.summary_detail_table_ids.compute_engineering_task_price(rec)
            rec.summary_detail_table_ids.compute_quoted_price(rec)
            rec.checkBomLines()
        return res

    def print_tdp_excel_report(self, columns=False):
        """ To print excel TDP report """
        workbook = xlwt.Workbook(encoding="UTF-8")
        file_name = 'tdp_report.xlsx'
        worksheet = workbook.add_sheet('TDP Report', cell_overwrite_ok=True)
        heading_style = xlwt.easyxf("font: bold on;")
        for rec in self:
            row, column = 0, 0
            for col in columns:
                worksheet.col(column).width = 256 * 20
                worksheet.write(row, column, col.get('string', False), heading_style)
                column += 1
            for line in rec.bom_line_ids:
                column = 0
                row += 1
                for col in columns:
                    col_value = getattr(line, col.get('name'))
                    if isinstance(col_value, models.Model):
                        worksheet.write(row, column, col_value.name)
                    elif isinstance(col_value, (str, float, int, bool)):
                        worksheet.write(row, column, col_value)
                    column += 1
            fp = io.BytesIO()
            workbook.save(fp)
            fp.seek(0)
            data = base64.encodebytes(fp.read())
            fp.close()
            rec.write({'filename': file_name, 'excel_tdp_file': data})
            return {
                'type': 'ir.actions.act_url',
                'url': 'web/content/?model=mrp.bom&field=excel_tdp_file&download=true&id=%s&filename=%s' % (rec.id, file_name),
                'target': 'new',
            }
        return True

    def print_cost_excel_report(self):
        """ To print cost excel report """
        workbook = xlwt.Workbook(encoding="UTF-8")
        file_name = 'cost_report.xlsx'
        worksheet = workbook.add_sheet('Cost Report', cell_overwrite_ok=True)
        worksheet.col(1).width = 256 * 20
        worksheet.col(2).width = 256 * 20
        worksheet.col(3).width = 256 * 20
        worksheet.col(4).width = 256 * 20
        worksheet.col(5).width = 256 * 20
        heading_style = xlwt.easyxf("font: bold on;")
        for rec in self:
            row, column = 0, 0
            worksheet.write(row, 0, 'Detail No', heading_style)
            worksheet.write(row, 1, 'Material', heading_style)
            worksheet.write(row, 2, 'Unit Qty', heading_style)
            worksheet.write(row, 3, 'BOM Length', heading_style)
            worksheet.write(row, 4, 'BOM Width', heading_style)
            worksheet.write(row, 5, 'Rack Weight', heading_style)
            worksheet.write(row, 6, 'Cost CAD/Piece', heading_style)
            for line in rec.bom_line_ids:
                row += 1
                worksheet.write(row, 0, line.detail_no)
                worksheet.write(row, 1, line.product_id.name)
                worksheet.write(row, 2, round(line.product_qty, 2))
                worksheet.write(row, 3, round(line.bom_length, 2))
                worksheet.write(row, 4, round(line.bom_width, 2))
                worksheet.write(row, 5, round(line.rack_weight, 2))
                worksheet.write(row, 5, round(line.cost_cad_per_piece, 2))
            fp = io.BytesIO()
            workbook.save(fp)
            fp.seek(0)
            data = base64.encodebytes(fp.read())
            fp.close()
            rec.write({'cost_filename': file_name, 'excel_cost_file': data})
            return {
                'type': 'ir.actions.act_url',
                'url': 'web/content/?model=mrp.bom&field=excel_cost_file&download=true&id=%s&filename=%s' % (rec.id, file_name),
                'target': 'new',
            }


# class MRPBomLineInherited(models.Model):
#     _inherit = 'mrp.bom.line'
#     _order = 'detail_no'

#     @api.depends('product_qty', 'bom_id.product_qty', 'bom_id.bom_template_id')
#     def compute_total_qty(self):
#         """ To compute Total Quantity in BOM lines """
#         for rec in self:
#             rec.total_qty = rec.product_qty * rec.bom_id.product_qty

#     @api.depends('formula_type_id', 'bom_length', 'bom_width', 'material_type', 'material_weight', 'material_weight_otp', 'product_qty', 'bom_id.bom_template_id')
#     def compute_rack_weight(self):
#         """ To compute Rack Weight in BOM lines """
#         for rec in self:
#             rec.rack_weight = 0.0
#             formula_type_code = rec.formula_type_id and rec.formula_type_id.code
#             weight = rec.material_weight
#             if rec.material_type == 'one_time_purchase':
#                 weight = rec.material_weight_otp
#             if formula_type_code and formula_type_code == '1':
#                 rec.rack_weight = ((rec.bom_length / 12) * weight * rec.product_qty)
#             elif formula_type_code and formula_type_code == '2':
#                 rec.rack_weight = ((rec.bom_length * rec.bom_width / 144) * weight * rec.product_qty)
#             elif formula_type_code and formula_type_code == '3':
#                 rec.rack_weight = (weight * rec.product_qty)
#             elif formula_type_code and formula_type_code == '4':
#                 rec.rack_weight = ((rec.bom_length / 12) * (weight * rec.product_qty) / 2)
#             elif formula_type_code and formula_type_code == '5':
#                 rec.rack_weight = ((rec.bom_length * rec.bom_width / 144) * (weight * rec.product_qty) / 2)
#             elif formula_type_code and formula_type_code in ['6', '7']:
#                 rec.rack_weight = ((rec.bom_length * rec.bom_width / 144) * weight * rec.product_qty)

#     @api.depends('formula_type_id', 'stock_length', 'stock_width', 'material_type', 'material_weight', 'material_weight_otp', 'total_pieces', 'bom_id.bom_template_id')
#     def compute_raw_weight(self):
#         """ To compute Raw Weight in BOM lines """
#         for rec in self:
#             rec.raw_weight = 0.0
#             formula_type_code = rec.formula_type_id and rec.formula_type_id.code
#             weight = rec.material_weight
#             if rec.material_type == 'one_time_purchase':
#                 weight = rec.material_weight_otp
#             if formula_type_code and formula_type_code == '1':
#                 rec.raw_weight = (rec.stock_length / 12 * weight * rec.total_pieces)
#             elif formula_type_code and formula_type_code == '2' and rec.stock_length != 0 and rec.stock_width != 0:
#                 rec.raw_weight = (rec.stock_length * rec.stock_width / 144 * weight * rec.total_pieces)
#             elif formula_type_code and formula_type_code == '3':
#                 rec.raw_weight = (weight * rec.total_pieces)
#             elif formula_type_code and formula_type_code == '4':
#                 rec.raw_weight = (rec.stock_length / 12 * weight * rec.total_pieces)
#             elif formula_type_code and formula_type_code == '5' and rec.stock_length !=0 and rec.stock_width !=0:
#                 rec.raw_weight = (rec.stock_length * rec.stock_width / 144 * weight * rec.total_pieces)
#             elif formula_type_code and formula_type_code == '6' and rec.stock_length !=0 and rec.stock_width !=0:
#                 rec.raw_weight = (rec.stock_length * rec.stock_width / 144 * weight * rec.total_pieces)
#             elif formula_type_code and formula_type_code == '7' and rec.stock_length !=0 and rec.stock_width !=0:
#                 rec.raw_weight = (rec.stock_length * rec.stock_width / 144 * weight * rec.total_pieces)

#     @api.depends('formula_type_id', 'rack_weight', 'bom_id.product_qty', 'bom_length', 'bom_width', 'material_type', 'material_weight', 'material_weight_otp', 'product_qty', 'bom_id.bom_template_id')
#     def compute_total_rack_weight(self):
#         """ To compute Total Rack Weight in BOM lines """
#         for rec in self:
#             rec.total_rack_weight = rec.rack_weight * rec.bom_id.product_qty
#             formula_type_code = rec.formula_type_id and rec.formula_type_id.code
#             weight = rec.material_weight
#             if rec.material_type == 'one_time_purchase':
#                 weight = rec.material_weight_otp
#             if formula_type_code and formula_type_code == '6':
#                 rec.total_rack_weight = (((rec.bom_length + 0.5) * (rec.bom_width + 0.5) / 144) * weight * (rec.product_qty * (rec.bom_id.product_qty)))
#             elif formula_type_code and formula_type_code == '7':
#                 rec.total_rack_weight = (((rec.bom_length + 1) * (rec.bom_width + 1) / 144) * weight * (rec.product_qty * (rec.bom_id.product_qty)))

#     @api.depends('formula_type_id', 'stock_length', 'stock_width', 'bom_length', 'bom_width', 'bom_id.bom_template_id')
#     def compute_yield_amount(self):
#         """ To compute Yield in BOM lines """
#         for rec in self:
#             rec.yield_amount = 0.0
#             formula_type_code = rec.formula_type_id and rec.formula_type_id.code
#             if formula_type_code and formula_type_code == '1':
#                 if ((rec.stock_length - 3) / (rec.bom_length + 0.187)) >= 1:
#                     rec.yield_amount = math.floor((rec.stock_length - 3) / (rec.bom_length + 0.187))
#                 else:
#                     rec.yield_amount = 1
#             elif formula_type_code and formula_type_code == '2' and rec.bom_length != 0 and rec.bom_width != 0:
#                 rec.yield_amount = math.floor(rec.stock_width / rec.bom_width) * math.floor(rec.stock_length / rec.bom_length)
#             elif formula_type_code and formula_type_code == '3':
#                 rec.yield_amount = 1
#             elif formula_type_code and formula_type_code == '4':
#                 if rec.stock_length == rec.bom_length:
#                     rec.yield_amount = 2
#                 else:
#                     rec.yield_amount = math.floor((rec.stock_length - 3) / (rec.bom_length + 0.187) * 2)
#             elif formula_type_code and formula_type_code == '5' and rec.bom_length != 0 and rec.bom_width != 0:
#                 rec.yield_amount = math.floor(rec.stock_width / rec.bom_width) * math.floor(rec.stock_length / rec.bom_length) * 2
#             elif formula_type_code and formula_type_code == '6' and rec.bom_length != 0 and rec.bom_width != 0:
#                 if rec.stock_width == rec.bom_width and rec.stock_length == rec.bom_length:
#                     rec.yield_amount = 1
#                 elif rec.stock_width == rec.bom_width and rec.stock_length != rec.bom_length:
#                     rec.yield_amount = math.floor(rec.stock_length / (rec.bom_length + 0.5))
#                 elif rec.stock_width != rec.bom_width and rec.stock_length == rec.bom_length:
#                     rec.yield_amount = math.floor(rec.stock_width / (rec.bom_width + 0.5)) * math.floor(rec.stock_length / rec.bom_length)
#                 elif ((rec.stock_length / (rec.bom_width + 0.5)) * (rec.stock_width / (rec.bom_length + 0.5))) > ((rec.stock_width / (rec.bom_width + 0.5)) * (rec.stock_length / (rec.bom_length + 0.5))):
#                     rec.yield_amount = math.floor(rec.stock_length/(rec.bom_width + 0.5)) * math.floor(rec.stock_width/(rec.bom_length+0.5))
#                 elif ((rec.stock_length / (rec.bom_width + 0.5)) * (rec.stock_width / (rec.bom_length + 0.5))) <= ((rec.stock_width / (rec.bom_width + 0.5)) * (rec.stock_length / (rec.bom_length + 0.5))):
#                     rec.yield_amount = math.floor(rec.stock_width / (rec.bom_width + 0.5)) * math.floor(rec.stock_length / (rec.bom_length + 0.5))
#             elif formula_type_code and formula_type_code == '7':
#                 if rec.stock_width == rec.bom_width and rec.stock_length == rec.bom_length:
#                     rec.yield_amount = 1
#                 elif rec.stock_width == rec.bom_width and rec.stock_length != rec.bom_length:
#                     rec.yield_amount = math.floor((rec.stock_length - 3) / (rec.bom_length + 1))
#                 elif rec.stock_width != rec.bom_width and rec.stock_length == rec.bom_length:
#                     rec.yield_amount = math.floor((rec.stock_width - 3) / (rec.bom_width + 1))
#                 elif (((rec.stock_width - 3) / (rec.bom_width + 1)) * ((rec.stock_length - 3) / (rec.bom_length + 1))) > (((rec.stock_length - 3) / (rec.bom_width + 1)) * ((rec.stock_width - 3) / (rec.bom_length + 1))):
#                     rec.yield_amount = math.floor((rec.stock_width - 3) / (rec.bom_width + 1)) * math.floor((rec.stock_length - 3) / (rec.bom_length + 1))
#                 elif (((rec.stock_width - 3) / (rec.bom_width + 1)) * ((rec.stock_length - 3) / (rec.bom_length + 1))) <= (((rec.stock_length - 3) / (rec.bom_width + 1)) * ((rec.stock_width - 3) / (rec.bom_width + 1))):
#                     rec.yield_amount = math.floor((rec.stock_length - 3) / (rec.bom_width + 1)) * math.floor((rec.stock_width - 3) / (rec.bom_length + 1))

#     @api.depends('formula_type_id', 'bom_length',  'bom_width', 'product_qty', 'bom_id.product_qty', 'yield_amount', 'total_qty', 'bom_id.bom_template_id')
#     def compute_total_pieces(self):
#         """ To compute Total Pieces in BOM lines """
#         for rec in self:
#             rec.total_pieces = 0.0
#             formula_type_code = rec.formula_type_id and rec.formula_type_id.code
#             if formula_type_code and formula_type_code == '1':
#                 if rec.stock_length == rec.bom_length:
#                     rec.total_pieces = rec.total_qty
#                 elif rec.yield_amount != 0:
#                     rec.total_pieces = rec.product_qty * rec.bom_id.product_qty / rec.yield_amount
#             elif formula_type_code and formula_type_code in ['2', '5'] and rec.bom_length != 0 and rec.bom_width != 0 and rec.yield_amount != 0:
#                 rec.total_pieces = rec.product_qty * rec.bom_id.product_qty / rec.yield_amount
#             elif formula_type_code and formula_type_code == '3':
#                 rec.total_pieces = rec.product_qty * rec.bom_id.product_qty
#             elif formula_type_code and formula_type_code == '4' and rec.yield_amount != 0:
#                 rec.total_pieces = rec.product_qty * rec.bom_id.product_qty / rec.yield_amount
#             elif formula_type_code and formula_type_code in ['6', '7'] and rec.yield_amount != 0:
#                 rec.total_pieces = rec.product_qty * rec.bom_id.product_qty / rec.yield_amount
#             elif rec.yield_amount != 0:
#                 rec.total_pieces = rec.total_qty / rec.yield_amount

#     @api.depends('prep_operation_ids', 'bom_id.bom_template_id', 'total_qty')
#     def compute_prep_labour(self):
#         """ To compute Prep Labour in BOM lines """
#         for rec in self:
#             filtered_prep_operations = rec.prep_operation_ids.filtered(lambda poid: poid.selected_prep_operation)
#             prep_labour_calc = []
#             calc = 0
#             total_qty = rec.total_qty if rec.total_qty != 0 else 1
#             for filtered_prep_operation in rec.prep_operation_ids:

#                 if filtered_prep_operation.selected_prep_operation == True :
#                     print ("000000000000000000000000000",calc)
#                     calc = calc  + ((filtered_prep_operation.hit_time *  filtered_prep_operation.no_of_hits * filtered_prep_operation.no_of_men) + (filtered_prep_operation.set_up_time / total_qty))
#                     print ("111111111111111111111111",calc)

#             print ("333333333333333333333333",calc)
#             rec.prep_labour = calc
#             print ("44444444444444444444444444",rec.prep_labour)
#                 #prep_labour_calc.append(calc)
#             #rec.prep_labour = sum(filtered_prep_operations.mapped('run_time'))

#     @api.depends('sub_gut_operation_ids', 'bom_id.bom_template_id')
#     def compute_gut_labour(self):
#         """ To compute Gut Labour in BOM lines """
#         for rec in self:
#             hit_time = sum(rec.sub_gut_operation_ids.mapped('hit_time'))
#             no_of_hits = sum(rec.sub_gut_operation_ids.mapped('no_of_hits'))
#             no_of_men = sum(rec.sub_gut_operation_ids.mapped('no_of_men'))
#             set_up_time = sum(rec.sub_gut_operation_ids.mapped('set_up_time'))
#             total_qty = rec.total_qty if rec.total_qty != 0 else 1
#             rec.gut_labour = (hit_time * rec.product_qty * no_of_hits * no_of_men) + (set_up_time / total_qty)

#     @api.depends('prep_labour', 'bom_id.bom_template_id', 'total_qty')
#     def compute_prep_operations(self):
#         """ To compute Prep Operations in BOM lines """
#         for rec in self:
#             filtered_prep_operations = rec.prep_operation_ids.filtered(lambda poid: poid.selected_prep_operation)
#             prep_operation_list = []
#             total_qty = rec.total_qty if rec.total_qty != 0 else 1
#             for prep_operation in filtered_prep_operations.sorted(key=lambda prep: prep.prep_sequence):
#                 prep_operation_calc = (prep_operation.hit_time * rec.product_qty * prep_operation.no_of_hits * prep_operation.no_of_men) + (prep_operation.set_up_time / total_qty)
#                 prep_operation_text = '%s(%s, Hit Time %s)' % (prep_operation.short_name, round(prep_operation_calc, 2), round(prep_operation.hit_time, 2))
#                 prep_operation_list.append(prep_operation_text)
#             rec.prep_operations = ','.join(prep_operation_list)

#     @api.depends('date_of_price', 'bom_id.bom_template_id')
#     def compute_age_of_price(self):
#         """ To compute Age of Price in BOM lines """
#         for rec in self:
#             rec.age_of_price = 0
#             if rec.date_of_price:
#                 diff = fields.date.today() - rec.date_of_price
#                 rec.age_of_price = diff.days

#     @api.depends('currency_id', 'bom_id.currency_configuration_ids', 'bom_id.bom_template_id')
#     def compute_exchange_buy_rate(self):
#         """ To compute Exchange Buy Rate in BOM lines """
#         for rec in self:
#             exchange_buy_rate = rec.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.id == rec.currency_id.id)
#             rec.exchange_buy_rate = exchange_buy_rate and exchange_buy_rate[0].exchange_buy_rate or 0.0

#     @api.depends('price', 'exchange_buy_rate', 'bom_id.bom_template_id')
#     def compute_price_cad(self):
#         """ To compute Price CAD in BOM lines """
#         for rec in self:
#             rec.price_cad = rec.price * rec.exchange_buy_rate

#     @api.depends('formula_type_id', 'product_uom_id', 'price', 'total_pieces', 'hedge', 'stock_length', 'rack_weight', 'raw_weight', 'bom_id.bom_template_id','total_rack_weight','freight_rate','no_of_truck_loads')
#     def compute_total_cost(self):
#         """ To compute Total Cost in BOM lines """
#         for rec in self:
#             rec.total_cost = 0.0
#             formula_type_code = rec.formula_type_id and rec.formula_type_id.code
#             uom_code = rec.product_uom_id and rec.product_uom_id.essex_code
#             if uom_code and uom_code == '48':
#                 rec.total_cost = (rec.price * (1 + float(rec.hedge) / 100) ) * rec.total_pieces
#             elif uom_code and uom_code == '49':
#                 rec.total_cost = ((rec.price * (1 + float(rec.hedge)) / 100) * rec.total_pieces * rec.stock_length) / 12
#             elif uom_code and uom_code == '46':
#                 rec.total_cost = ((rec.price * (1+ float(rec.hedge) / 100)) * rec.total_pieces * rec.stock_length) / 1200
#             elif uom_code and uom_code == '45':
#                 rec.total_cost = ((rec.price * (1+ float(rec.hedge) / 100))  * rec.total_pieces) / 100
#             elif uom_code and uom_code == '51':
#                 rec.total_cost = (rec.price * (1+ float(rec.hedge)/100)) * rec.total_pieces * rec.stock_length
#             elif uom_code and uom_code == '47':
#                 if formula_type_code in ['2', '5', '6']:
#                     rec.total_cost = ((rec.price * (1+ float(rec.hedge) / 100)) / 100) * rec.total_rack_weight
#                 else:
#                     rec.total_cost = ((rec.price * (1+ float(rec.hedge) / 100)) / 100) * rec.raw_weight
#             elif uom_code and uom_code == '50':
#                 rec.total_cost = (rec.price * (1+ float(rec.hedge) / 100)) * rec.total_pieces

#             total_cost_with_freight = rec.total_cost + (rec.freight_rate * rec.no_of_truck_loads)
            

#             rec.total_cost = total_cost_with_freight
            
#     @api.depends('total_cost', 'exchange_buy_rate', 'bom_id.bom_template_id')
#     def compute_total_cost_cad(self):
#         """ To compute Total Cost CAD in BOM lines """
#         for rec in self:
#             rec.total_cost_cad = rec.total_cost * rec.exchange_buy_rate

#     @api.depends('total_cost_cad', 'total_qty', 'exchange_buy_rate', 'bom_id.bom_template_id','total_pieces')
#     def compute_cost_cad_per_piece(self):
#         """ To compute Cost CAD/Piece in BOM lines """
#         for rec in self:
#             exchange_buy_rate =  rec.exchange_buy_rate
#             total_qty = rec.total_qty
#             if total_qty > 0 :
#                 rec.cost_cad_per_piece = rec.total_cost_cad / total_qty
#             else :
#                 rec.cost_cad_per_piece = 0


#     @api.depends('raw_weight', 'total_rack_weight')
#     def compute_drop_weight(self):
#         for rec in self:
#             rec.drop_weight = rec.raw_weight - rec.total_rack_weight

#     @api.depends('sub_assembly_ids')
#     def compute_sub_assemblies_names(self):
#         for rec in self:
#             rec.sub_assemblies_names = ','.join(rec.sub_assembly_ids.filtered(lambda sa: sa.name).mapped('name'))

#     detail_no = fields.Char(string='Detail No')
#     product_id = fields.Many2one(required=False)
#     one_time_purchase_material = fields.Char(string='Material (OTP)')
#     fast_track = fields.Boolean(string='Fast Track')
#     bom_image = fields.Binary(string='Image')
#     total_qty = fields.Float(string='Total Qty', compute='compute_total_qty')
#     bom_length = fields.Float(string='BOM Length')
#     bom_length_mm = fields.Float(string="mm ")
#     bom_length_selection = fields.Selection([('lwd', 'LWD'), ('swd', 'SWD')], string='Length Selection')
#     bom_width = fields.Float(string='BOM Width')
#     source_supplier = fields.Char(string='Supplier')
#     bom_width_mm = fields.Float(string="mm")
#     stock_length = fields.Float(string='Stock Length')
#     stock_width = fields.Float(string='Stock Width')
#     rack_weight = fields.Float(string='Rack Weight', compute='compute_rack_weight')
#     raw_weight = fields.Float(string='Raw Weight', compute='compute_raw_weight')
#     material_weight = fields.Float(string='Material Weight', related='product_id.weight')
#     material_weight_otp = fields.Float(string='Material Weight (OTP)')
#     total_rack_weight = fields.Float(string='Total Rack Weight', compute='compute_total_rack_weight')
#     yield_amount = fields.Float(string='Yield', compute='compute_yield_amount')
#     total_pieces = fields.Float(string='Total Pieces', compute='compute_total_pieces')
#     lead_time = fields.Integer(string='Lead Time')
#     formula_type_id = fields.Many2one('formula.type', string='Formula Type')
#     material_notes = fields.Text(string='Material Notes')
#     product_uom_id = fields.Many2one(default=False, domain="[]")
#     weld_inches = fields.Float(string='Weld Inches')
#     assembly_labour = fields.Float(string='Assembly Labour')
#     paint_labour = fields.Float(string='Paint Labour')
#     wash_labour = fields.Float(string='Wash Labour')
#     inspect_labour = fields.Float(string='Inspect Labour')
#     fixture_labour = fields.Float(string='Fixture Labour')
#     prep_labour = fields.Float(string='Prep Labour', compute='compute_prep_labour')
#     gut_labour = fields.Float(string='Gut Labour', compute='compute_gut_labour')
#     prep_operations = fields.Char(string='Prep Operations ', compute='compute_prep_operations')
#     supplier_id = fields.Many2one('res.partner', string='Supplier')
#     otp_supplier_id = fields.Many2one('res.partner', string='Supplier (OTP)')
#     currency_id = fields.Many2one('res.currency', string='Currency')
#     date_of_price = fields.Date(string='Date Of Price')
#     age_of_price = fields.Integer(string='Age Of Price', compute='compute_age_of_price')
#     exchange_buy_rate = fields.Float(string='Exchange Buy Rate', compute='compute_exchange_buy_rate')
#     price = fields.Monetary(string='Price')
#     price_cad = fields.Monetary(string='Price (CAD)', compute='compute_price_cad')
#     hedge = fields.Integer(string='Hedge', default=10)
#     freight_rate = fields.Float(string='Freight Rate')
#     purchase_type = fields.Selection([('source_override', 'Source Override'), ('update_material_price', 'Update Material Price')], string='Purchase Type')
#     no_of_truck_loads = fields.Integer(string='No. Of Truck Loads')
#     total_cost = fields.Monetary(string='Total Cost', compute='compute_total_cost')
#     total_cost_cad = fields.Monetary(string='Total Cost CAD', compute='compute_total_cost_cad')
#     cost_cad_per_piece = fields.Monetary(string='Cost CAD/Piece', compute='compute_cost_cad_per_piece')
#     revision_description = fields.Text(string='Revision Description', translate=True)
#     prep_operation_ids = fields.One2many('sub.mrp.prep.operations', 'bom_line_id', string='Prep Operations')
#     is_set_prep_defaults = fields.Boolean(string='Set Prep Defaults')
#     drop_weight = fields.Float(string='Drop Weight', compute="compute_drop_weight")
#     sub_assembly_ids = fields.Many2many('mrp.sub.assembly', 'mrp_sub_assembly_bom_line_rel', 'bom_line_id', 'sub_assembly_id', string='Sub Assemblies ', copy=False)
#     sub_gut_operation_ids = fields.One2many('sub.mrp.gut.operations', 'bom_line_id', string='Gut Operations')
#     sub_assemblies_names = fields.Char(string='Sub Assemblies', compute='compute_sub_assemblies_names')
#     material_type = fields.Selection([('one_time_purchase', 'One Time Purchase'), ('anywhere', 'Anywhere')], string='')

#     @api.onchange('one_time_purchase_material', 'material_type')
#     def onchange_one_time_purchase_material(self):
#         if self.one_time_purchase_material and self.material_type == 'one_time_purchase':
#             prep_operation_ids = self.env['mrp.prep.operations'].search([])
#             prep_operations = [(5,)]
#             for prep_operation in prep_operation_ids:
#                 data = {'product_tmpl_id': False, 
#                         'selected_prep_operation': False,
#                         'prep_operation_id': prep_operation.id,
#                         'prep_sequence': prep_operation.prep_sequence,
#                         'hit_time': prep_operation.hit_time,
#                         'no_of_hits': prep_operation.no_of_hits,
#                         'no_of_men': prep_operation.no_of_men,
#                         'run_time': prep_operation.run_time,
#                         'set_up_time': prep_operation.set_up_time,
#                         'short_name': prep_operation.short_name}
#                 prep_operations.append((0, 0, data))
#             self.prep_operation_ids = prep_operations

#     @api.onchange('bom_length')
#     def onchange_bom_length(self):
#         if self.bom_length:
#             bom_length_mm = self.bom_length * 25.4
#             if bom_length_mm != self.bom_length_mm:
#                 self.bom_length_mm = bom_length_mm

#     @api.onchange('bom_length_mm')
#     def onchange_bom_length_mm(self):
#         if self.bom_length_mm and self.bom_length_mm != 0.0:
#             bom_length = self.bom_length_mm / 25.4
#             if self.bom_length != bom_length:
#                 self.bom_length = bom_length

#     @api.onchange('bom_width')
#     def onchange_bom_width(self):
#         if self.bom_width:
#             bom_width_mm = self.bom_width * 25.4
#             if bom_width_mm != self.bom_width_mm:
#                 self.bom_width_mm = bom_width_mm

#     @api.onchange('bom_width_mm')
#     def onchange_bom_width_mm(self):
#         if self.bom_width_mm and self.bom_width_mm != 0.0:
#             bom_width = self.bom_width_mm / 25.4
#             if self.bom_width != bom_width:
#                 self.bom_width = bom_width

#     @api.onchange('product_id')
#     def onchange_product_id(self):
#         """ To fill the fields from Product form when material is selected in Component Lines """
#         length = self.env.ref('metisa_product_configurator.metisa_product_attribute_1')
#         width = self.env.ref('metisa_product_configurator.metisa_product_attribute_2')
#         assembly = self.env.ref('metisa_product_configurator.metisa_product_attribute_3')
#         paint = self.env.ref('metisa_product_configurator.metisa_product_attribute_4')
#         weld = self.env.ref('metisa_product_configurator.metisa_product_attribute_5')
#         lb_weight = self.env.ref('metisa_product_configurator.metisa_product_attribute_7')

#         prep_operation_ids = self.env['mrp.prep.operations'].search([])
#         if self.product_id:
#             seller = sorted(self.product_id.seller_ids, key= lambda seller: seller.write_date, reverse=True)
#             if seller:
#                 self.supplier_id = seller[0].name.id
#                 self.price = seller[0].price

#             self.stock_length = self.product_id.get_attribute_value(length)
#             self.stock_width = self.product_id.get_attribute_value(width)
#             self.paint_labour = self.product_id.get_attribute_value(paint)
#             self.weld_inches = self.product_id.get_attribute_value(weld)
#             self.assembly_labour = self.product_id.get_attribute_value(assembly)
#             self.material_weight = self.product_id.get_attribute_value(lb_weight)

#             self.product_uom_id = self.product_id.uom_id.id

#             self.formula_type_id = self.product_id.material_formula_type_id
#             self.material_notes = html2plaintext(self.product_id.material_notes) if self.product_id.material_notes else False

            
#             # self.hedge = self.product_id.material_hedge
#             prep_operations = [(5,)]
#             # (5,)
#             prep_sequence = 0
#             for prep_operation in prep_operation_ids:
#                 data = {'product_tmpl_id': False, 
#                         'selected_prep_operation': False,
#                         'prep_operation_id': prep_operation.id,
#                         'prep_sequence': prep_operation.prep_sequence,
#                         'hit_time': prep_operation.hit_time,
#                         'no_of_hits': prep_operation.no_of_hits,
#                         'no_of_men': prep_operation.no_of_men,
#                         'run_time': prep_operation.run_time,
#                         'set_up_time': prep_operation.set_up_time,
#                         'short_name': prep_operation.short_name}
#                 if prep_operation.id in self.product_id.sub_mrp_prep_operations_ids.mapped('prep_operation_id').ids:
#                     prep_sequence += 1
#                     filtered_prep = self.product_id.sub_mrp_prep_operations_ids.filtered(lambda ppid: ppid.prep_operation_id.id == prep_operation.id)
#                     data.update({'selected_prep_operation': True,
#                                 'prep_sequence': prep_sequence,
#                                 'hit_time': filtered_prep[0].hit_time,
#                                 'no_of_hits': filtered_prep[0].no_of_hits,
#                                 'no_of_men': filtered_prep[0].no_of_men,
#                                 'run_time': filtered_prep[0].run_time,
#                                 'set_up_time': filtered_prep[0].set_up_time,
#                                 'short_name': filtered_prep[0].short_name})
#                 prep_operations.append((0, 0, data))
#             # if prep_operations:
#             self.prep_operation_ids = prep_operations

#     @api.onchange('supplier_id')
#     def onchange_supplier_id(self):
#         if self.supplier_id:
#             seller_line = self.product_id.seller_ids.filtered(lambda seid: seid.name.id == self.supplier_id.id)
#             if seller_line:
#                 self.currency_id = seller_line.currency_id.id

#     def set_prep_default(self):
#         """ To link the Prep Operation line with Product when Set Prep Default is set in Component Lines """
#         active_ids = request.session.active_ids is not None and request.session.active_ids or []
#         if self.is_set_prep_defaults:
#             prep_operations = self.prep_operation_ids.filtered(lambda poid: poid.selected_prep_operation and poid.prep_operation_id.id not in self.product_id.sub_mrp_prep_operations_ids.mapped('prep_operation_id').ids)
#             product_prep_operation = []
#             for prep_operation in prep_operations:
#                 data = {'prep_operation_id': prep_operation.prep_operation_id.id,
#                         'prep_sequence': prep_operation.prep_sequence,
#                         'hit_time': prep_operation.hit_time,
#                         'no_of_hits': prep_operation.no_of_hits,
#                         'no_of_men': prep_operation.no_of_men,
#                         'run_time': prep_operation.run_time,
#                         'set_up_time': prep_operation.set_up_time,
#                         'short_name': prep_operation.short_name}
#                 product_prep_operation.append((0, 0, data))
#             if product_prep_operation:
#                 prep_operations.write({'selected_prep_operation': True})
#                 self.product_id.product_tmpl_id.sub_mrp_prep_operations_ids = product_prep_operation
#         request.session.active_ids = False

#     @api.model
#     def create(self, vals):
#         """ While creation of the Component Line, link prep operation with material. """
#         if vals:
#             prep_operations = vals['prep_operation_ids'] if 'prep_operation_ids' in vals else []
#             for prep_operation in prep_operations:
#                 if isinstance(prep_operation[2], dict) and isinstance(prep_operation[2].get('prep_operation_id'), list):
#                     prep_operation[2].update({'prep_operation_id': prep_operation[2].get('prep_operation_id')[0]})
#             if 'material_type' in vals and vals['material_type'] == 'one_time_purchase':
#                 product_obj = self.env['product.product']
#                 mto_route = self.env.ref('stock.route_warehouse0_mto')
#                 buy_route = self.env.ref('purchase_stock.route_warehouse0_buy')
#                 # product_id = product_obj.search([('name', '=', vals['one_time_purchase_material']), ('associated_bom_id', '=')])
#                 # if not product_id:
#                 product_id = product_obj.create({'name': vals['one_time_purchase_material'],
#                                                 'detailed_type': 'product',
#                                                 'weight': vals['material_weight_otp'],
#                                                 'bom_material_type': False,
#                                                 'variant_seller_ids': [(0, 0, {'name': vals['otp_supplier_id'],
#                                                                             'product_uom': vals['product_uom_id'],
#                                                                             'price': vals['price'],
#                                                                             'currency_id': vals['currency_id']})],
#                                                 'route_ids': [(6, 0, [mto_route.id, buy_route.id])]})
#                 vals.update({'product_id': product_id.id})
#             if 'purchase_type' in vals and vals['purchase_type'] == 'source_override' and 'source_supplier' in vals:
#                 partner = self.env['res.partner'].create({'name': vals['source_supplier'],
#                                                         'supplier_rank': '1'})
#                 product = self.env['product.product'].browse(vals['product_id'])
#                 product.write({'variant_seller_ids': [(0, 0, {'name': partner.id,
#                                                             'product_uom': vals['product_uom_id'],
#                                                             'price': vals['price'],
#                                                             'currency_id': vals['currency_id']})]})
#             res = super(MRPBomLineInherited, self).create(vals)
#             res.set_prep_default()
#             return res
#         return self

#     def write(self, vals):
#         """ While update of the Component Line, link prep operation with material. """
#         for rec in self:
#             if 'material_type' in vals and vals['material_type'] == 'one_time_purchase' and 'one_time_purchase_material' in vals:
#                 product_obj = self.env['product.product']
#                 product_id = product_obj.search([('name', '=', vals['one_time_purchase_material'])])
#                 if not product_id:
#                     mto_route = self.env.ref('stock.route_warehouse0_mto')
#                     buy_route = self.env.ref('purchase_stock.route_warehouse0_buy')
#                     product_id = product_obj.create({'name': vals['one_time_purchase_material'],
#                                                     'detailed_type': 'product',
#                                                     'weight': vals['material_weight_otp'] if 'material_weight_otp' in vals else rec.material_weight_otp,
#                                                     'bom_material_type': False,
#                                                     'variant_seller_ids': [(0, 0, {'name': vals['otp_supplier_id'] if 'otp_supplier_id' in vals else rec.otp_supplier_id.id,
#                                                                             'product_uom': vals['product_uom_id'] if 'product_uom_id' in vals else rec.product_uom_id.id,
#                                                                             'price': vals['price'] if 'price' in vals else rec.price,
#                                                                             'currency_id': vals['currency_id'] if 'currency_id' in vals else rec.currency_id.id})],
#                                                     'route_ids': [(6, 0, [mto_route.id, buy_route.id])]})
#                 vals.update({'product_id': product_id.id})
#             if 'purchase_type' in vals and vals['purchase_type'] == 'source_override' and 'source_supplier' in vals:
#                 partner = self.env['res.partner'].create({'name': vals['source_supplier'],
#                                                         'supplier_rank': '1'})
#                 product = rec.product_id
#                 if 'product_id' in vals:
#                     product = product.browse(vals['product_id'])
#                 product.write({'variant_seller_ids': [(0, 0, {'name': partner.id,
#                                                             'product_uom': vals['product_uom_id'] if 'product_uom_id' in vals else rec.product_uom_id.id,
#                                                             'price': vals['price'] if 'price' in vals else rec.price,
#                                                             'currency_id': vals['currency_id'] if 'currency_id' in vals else rec.currency_id.id})]})
#         res = super(MRPBomLineInherited, self).write(vals)
#         for rec in self:
#             rec.set_prep_default()
#         return res

#     @api.model
#     def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
#         context = dict(self.env.context)
#         args = args or []
#         bom_obj = self.env['mrp.bom']
#         if 'mrp_bom_id' in context:
#             args.append(('bom_id', '=', context['mrp_bom_id']))
#             if 'parent_selection' in context:
#                 if context['parent_selection'] == 'weld':
#                     args.append(('weld_inches', '>', 0.0))
#                 elif context['parent_selection'] == 'paint':
#                     args.append(('paint_labour', '>', 0.0))
#                 elif context['parent_selection'] == 'wash':
#                     args.append(('wash_labour', '>', 0.0))
#                 elif context['parent_selection'] == 'assembly':
#                     args.append(('assembly_labour', '>', 0.0))
#         return super(MRPBomLineInherited, self)._name_search(name=name, args=args, operator=operator, limit=limit, name_get_uid=name_get_uid)

#     def name_get(self):
#         context = dict(self.env.context)
#         if 'mrp_bom_id' in context:
#             # return [(rec.id, '%s - [Detail No: %s]' % (rec.product_id.display_name, rec.detail_no)) for rec in self]
#             return [(rec.id, '%s' % (rec.detail_no)) for rec in self]
#         return super(MRPBomLineInherited, self).name_get()

#     @api.model
#     def search_read(self, domain=None, fields=None, offset=0, limit=None, order=None, **read_kwargs):
#         """ In the Import lines wizard filter selected BOM components """
#         context = dict(self.env.context)
#         domain = domain or []
#         if 'mrp_bom_id' in context:
#             domain.append(('bom_id', '=', context['mrp_bom_id']))
#         return super(MRPBomLineInherited, self).search_read(domain=domain, fields=fields, offset=offset, limit=limit, order=order, **read_kwargs)

#     def weld_inches_plant_laser(self):
#         form_view = self.env.ref('essex_weld_bom.mrp_bom_plate_laser_inches_form_view_inherited')
#         record_id = self.env['bom.plate.laser.inches'].search([('mrp_bom_line_id', '=', self.id)], limit=1)
#         res = {
#                 'type': 'ir.actions.act_window',
#                 'name': _('Plate Laser Inches'),
#                 'res_model': 'bom.plate.laser.inches',
#                 'view_mode': 'form',
#                 'views': [(form_view.id, 'form')],
#                 'target': 'new'
#             }
#         if record_id:
#             res['res_id'] = record_id.id
#         return res
