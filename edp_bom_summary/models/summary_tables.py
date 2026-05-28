# -*- coding: utf-8 -*-

from odoo import models, fields, api,_
from odoo.tools import groupby
from datetime import datetime
from odoo.exceptions import ValidationError

# ---------------------------------------------------------------------------
# PERF: Shared write-short-circuit helper.
# The summary tables receive ~30 compute_*() calls per BOM save. Many of those
# calls re-write the SAME value that is already on the row, because nothing
# meaningful changed on the parent BOM. Each redundant write() costs:
#     1× SQL UPDATE
#     1× ORM cache invalidation
#     N× cascading recompute triggers on any field with @api.depends
#
# This helper compares each incoming val against the current field value and
# strips matching entries from vals. If nothing differs, the write is skipped
# entirely. Comparison uses == (good for str/int/float/bool). For Many2one,
# the orm stores the int id, so an int comparison still works after a write
# would normalise it; we keep the comparison conservative and only short-
# circuit on scalar types to be safe.
# ---------------------------------------------------------------------------


_SCALAR_TYPES = (int, float, bool, str, type(None))


def _filter_unchanged(records, vals):
    """Return a reduced vals dict containing only keys whose new value differs
    from the current value on at least one record in `records`. Returns an
    empty dict if every key matches everywhere."""
    if not records or not vals:
        return vals
    reduced = {}
    for key, new_val in vals.items():
        # Only scalar-typed values are safely comparable without triggering
        # ORM normalisation. Pass other types through unchanged.
        if not isinstance(new_val, _SCALAR_TYPES):
            reduced[key] = new_val
            continue
        # If any record currently has a different value, the write is needed.
        for rec in records:
            try:
                cur = rec[key]
            except KeyError:
                reduced[key] = new_val
                break
            if cur != new_val:
                reduced[key] = new_val
                break
    return reduced


class SummaryAdjustmentTable(models.Model):
    _name = 'summary.adjustment.table'
    _description = 'Summary Adjustment Table'

    def write(self, vals):
        # PERF: short-circuit if the incoming vals match what's already on
        # every record (very common during compute pipeline replays).
        reduced = _filter_unchanged(self, vals)
        if not reduced:
            return True
        return super().write(reduced)

    name = fields.Char(string='Operation', required=True)
    run_time = fields.Float(string='Run Time')
    setup = fields.Float(string='Set Up')
    remarks = fields.Char(string='Remarks')
    adjustment_type = fields.Selection([('weld_runtime', 'Run Time Weld'), ('bom_paint_runtime', 'Run Time BOM Paint'),
                                        ('bom_inspect_runtime', 'Run Time BOM Inspection'), ('bom_fixture_runtime', 'Run Time BOM Fixtures'),
                                        ('clean_up_time', 'Clean-Up Time'), ('handle_time', 'Handle Time'),
                                        ('wash_time', 'Wash Time'), ('sandblast_time', 'Sandblast Time'),
                                        ('prime_paint_time', 'Prime Paint Time'), ('finish_paint_time', 'Finish Paint Time'),
                                        ('stencil_time', 'Stencil Time'), ('inspection_time', 'Inspection Time'),
                                        ('inspection_time_two', 'Inspection time 2'), ('make_fixtures', 'Make Fixtures'),
                                        ('tooling', 'Tooling'), ('proto_time', 'Proto Time'),
                                        ('design_time', 'Design Time')], string='Type')
    bom_id = fields.Many2one('mrp.bom', string='BOM')

    def compute_run_time_weld(self, cost_lines, bom_lines, indices=None):
        """ To Compute Run Time Weld """
        _adj   = (indices or {}).get('adj',   {})
        _chart = (indices or {}).get('chart', {})
        cost_weld_rate = (
            _chart['weld_rate'].rate if 'weld_rate' in _chart
            else sum(cost_lines.filtered(lambda clid: clid.cost_rate_type == 'weld_rate').mapped('rate'))
        )
        cost_weld_rate = cost_weld_rate if cost_weld_rate > 0 else 1
        weld_run_time = (
            _adj.get('weld_runtime')
            or self.filtered(lambda satid: satid.adjustment_type == 'weld_runtime')
        )
        weld_inches = 0
        for line in bom_lines:
            weld_inches = weld_inches + (line.weld_inches * line.product_qty)
        weld_run_time.write({'run_time': weld_inches / cost_weld_rate})

    def compute_paint_labour(self, bom_lines, indices=None):
        """ To Compute Run Time BOM Paint """
        _adj = (indices or {}).get('adj', {})
        runtime_paint_ids = (
            _adj.get('bom_paint_runtime')
            or self.filtered(lambda satid: satid.adjustment_type == 'bom_paint_runtime')
        )
        sum_paint_labour = sum(bom_lines.mapped('paint_labour'))
        runtime_paint_ids.write({'run_time': sum_paint_labour})

    def compute_inspect_labour(self, bom_lines, indices=None):
        """ To Compute Run Time Inspect Labour """
        _adj = (indices or {}).get('adj', {})
        inspect_runtime_ids = (
            _adj.get('bom_inspect_runtime')
            or self.filtered(lambda satid: satid.adjustment_type == 'bom_inspect_runtime')
        )
        sum_inspect_labour = sum(bom_lines.mapped('inspect_labour'))
        inspect_runtime_ids.write({'run_time': sum_inspect_labour})

    def compute_compute_fixture_labour(self, bom_lines, indices=None):
        """ To Compute Run Time Fixture Labour """
        _adj = (indices or {}).get('adj', {})
        fixture_runtime_ids = (
            _adj.get('bom_fixture_runtime')
            or self.filtered(lambda satid: satid.adjustment_type == 'bom_fixture_runtime')
        )
        sum_fixture_labour = sum(bom_lines.mapped('fixture_labour'))
        fixture_runtime_ids.write({'run_time': sum_fixture_labour})


class SummaryCostChart(models.Model):
    _name = 'summary.cost.chart'
    _description = 'Summary Cost Chart'

    def write(self, vals):
        # PERF: short-circuit unchanged writes (see SummaryAdjustmentTable).
        reduced = _filter_unchanged(self, vals)
        if not reduced:
            return True
        return super().write(reduced)

    name = fields.Char(string='Name')
    rate = fields.Float(string='Rate')
    bom_id = fields.Many2one('mrp.bom', string='BOM')
    cost_rate_type = fields.Selection([('labour_rate', 'Labour Rate'), ('us_labour_rate', 'US Labour Rate'), ('mxn_labour_rate', 'MXN Labour Rate'),
                                    ('tare_weight', 'Tare Weight'), ('max_weight_per_truck', 'Max Weight/Truck'), ('vehicle_type', 'Vehicle Type'),
                                    ('actual_freight', 'Actual Freight'), ('inbound_freight', 'Inbound Freight'),
                                    ('weld_rate', 'Weld Rate'), ('max_unit_per_load', 'max unit per load'), ('total_truck_loads', 'Total Truck Loads'),
                                    ('freight_cost_per_load', 'Freight Cost/Load'), ('material_markup', 'Material Markup'),('labour_markup', 'Labour Markup'),
                                    ('stackable_rack', 'Stackable Rack'), ('include_actual_freight', 'Include Actual Freight'),
                                    ('include_engineering_cost','Include Engineering Task Cost'),('include_shop_cost','Include Shop Floor Task Cost'),
                                    ('duty_cost_per', 'Duty Cost %'), ('brokerage_cost_per_load', 'Brokerage Cost/Load'),
                                    ('commission_rate', 'Commission Rate %'),('die_cut_cost','Die Cut Cost'),('update_quoted_price','Update Quoted Price'),('incoming_tariff_percentage','Incoming Tariff Percentage%'),('outgoing_tariff_percentage','Outgoing Tariff Percentage%')], string='Type')
    is_enable = fields.Boolean(string='Is Enable', default=False)
    vehicle_type_id = fields.Many2one('vehicle.vehicle', string='Vehicle Type')
    def compute_incoming_terrif_per(self, bom_lines, indices=None):
        _chart = (indices or {}).get('chart', {})
        incoming_tariff_percentage = (
            _chart.get('incoming_tariff_percentage')
            or self.filtered(lambda r: r.cost_rate_type == 'incoming_tariff_percentage')
        )
        has_tariff = any(bom_lines.mapped('include_tariff'))
        if has_tariff:
            if incoming_tariff_percentage.rate > 0.0:
                incoming_tariff_percentage.write({'rate': incoming_tariff_percentage.rate})
            else:
                incoming_tariff_percentage.write({'rate': 25.0})
        else:
            incoming_tariff_percentage.write({'rate': 0.0})

    def compute_die_cut_cost(self, bom_lines, indices=None):
        _chart = (indices or {}).get('chart', {})
        die_cut_cost = (
            _chart.get('die_cut_cost')
            or self.filtered(lambda r: r.cost_rate_type == 'die_cut_cost')
        )
        die_cut_cost.write({'rate': sum(bom_lines.mapped('die_cut_cost'))})

    def compute_us_labour_rate(self, currencies, indices=None):
        """ To Compute US Labour Rate """
        _chart = (indices or {}).get('chart', {})
        _cur   = (indices or {}).get('cur',   {})
        labour_rate_ids = (
            _chart.get('us_labour_rate')
            or self.filtered(lambda sccid: sccid.cost_rate_type == 'us_labour_rate')
        )
        usd_currency = _cur.get('USD') or currencies.filtered(lambda cid: cid.currency_id.name == 'USD')
        usd_currency_sale_rate = usd_currency.sale_rate if usd_currency.sale_rate > 0 else 1
        labour_rate_ids.write({'rate': usd_currency.labour_rate / usd_currency_sale_rate})

    def compute_mxn_labour_rate(self, currencies, indices=None):
        """ To Compute MXN Labour Rate """
        _chart = (indices or {}).get('chart', {})
        _cur   = (indices or {}).get('cur',   {})
        labour_rate_ids = (
            _chart.get('mxn_labour_rate')
            or self.filtered(lambda sccid: sccid.cost_rate_type == 'mxn_labour_rate')
        )
        mxn_currency = _cur.get('MXN') or currencies.filtered(lambda cid: cid.currency_id.name == 'MXN')
        mxn_currency_sale_rate = mxn_currency.sale_rate if mxn_currency.sale_rate > 0 else 1
        labour_rate_ids.write({'rate': mxn_currency.labour_rate / mxn_currency_sale_rate})

    def compute_tare_weight(self, bom_lines, indices=None):
        """ To Compute Tare Weight Rate """
        _chart = (indices or {}).get('chart', {})
        tare_weight_ids = (
            _chart.get('tare_weight')
            or self.filtered(lambda sccid: sccid.cost_rate_type == 'tare_weight')
        )
        total_rack_weight = sum(bom_lines.mapped('rack_weight'))
        tare_weight_ids.write({'rate': total_rack_weight})

    def compute_max_weight_per_truck(self, indices=None):
        """ To Compute Max Weight/Truck Rate """
        _chart = (indices or {}).get('chart', {})
        max_weight_per_truck_ids = (
            _chart.get('max_weight_per_truck')
            or self.filtered(lambda sccid: sccid.cost_rate_type == 'max_weight_per_truck')
        )
        tare_weight = _chart.get('tare_weight') or self.filtered(lambda sccid: sccid.cost_rate_type == 'tare_weight')
        max_unit_per_load = (
            _chart.get('max_unit_per_load')
            or self.filtered(lambda sccid: sccid.cost_rate_type == 'max_unit_per_load')
        )
        max_weight_per_truck_ids.write({'rate': tare_weight.rate * max_unit_per_load.rate})

    def compute_actual_freight(self, indices=None):
        """ To Compute Actual Freight Rate """
        _chart = (indices or {}).get('chart', {})
        actual_freight_ids = (
            _chart.get('actual_freight')
            or self.filtered(lambda sccid: sccid.cost_rate_type == 'actual_freight')
        )
        freight_cost_per_load = (
            _chart.get('freight_cost_per_load')
            or self.filtered(lambda sccid: sccid.cost_rate_type == 'freight_cost_per_load')
        )
        material_markup = (
            _chart.get('material_markup')
            or self.filtered(lambda sccid: sccid.cost_rate_type == 'material_markup')
        )
        actual_freight_ids.write({'rate': freight_cost_per_load.rate * (1 + (material_markup.rate / 100))})

    def compute_inbound_freight(self, bom_lines, currency, currency_configurations, indices=None):
        """ To Compute Inbound Freight Rate """
        _chart = (indices or {}).get('chart', {})
        inbound_freight_id = (
            _chart.get('inbound_freight')
            or self.filtered(lambda sccid: sccid.cost_rate_type == 'inbound_freight')
        )
        inbound_freight = 0
        is_enable = False
        for line in bom_lines:
            if line.product_id.purchased_component:
                inbound_freight += line.freight_rate * line.no_truck_loads * line.currency_id.inverse_rate
            else:
                is_enable = True
        inbound_freight_id.write({'rate': inbound_freight, 'is_enable': is_enable})

    def open_inbound_freight(self):

        freight_rate_lines = []
        
        for supplier, bom_lines in groupby(self.bom_id.bom_line_ids.filtered(lambda bid: bid.partner_id and bid.product_id.purchased_component == True), lambda blid: blid.partner_id):
            freight_rate = 0
            for line in bom_lines:
                if line.product_id.purchased_component:
                    freight_rate += line.freight_rate * line.no_truck_loads 
            freight_rate_lines.append((0, 0, {'supplier_id': supplier.id, 'inbound_freight': freight_rate}))
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Inbound Freight Cost Breakdown',
            'res_model': 'inbound.freight.wizard',
            'view_mode': 'form',
            'context': {'default_cost_chart_id': self.id,
                        'default_inbound_freight_line_wizard_ids': freight_rate_lines},
            'target': 'new'
        }


class SummaryDetailTable(models.Model):
    _name = 'summary.detail.table'
    _description = 'Summary Detail Table'

    def write(self, vals):
        # PERF: short-circuit unchanged writes (see SummaryAdjustmentTable).
        # This is the highest-impact instance — SummaryDetailTable receives
        # ~24 compute_*() calls per BOM save and most repeat values.
        print("this will be called when user change the ids in the list with flush -------------",flush=True)
        print("this will be called when user change the ids in the without flush within function -------------")
        reduced = _filter_unchanged(self, vals)
        if not reduced:
            return True
        return super().write(reduced)

    name = fields.Char(string='Operation')
    cad_cost = fields.Float(string='CAD Cost')
    us_cost = fields.Float(string='US Cost')
    mxn_cost = fields.Float(string='MXN Cost')
    run_time_min = fields.Float(string='Run Time (Min.)')
    setup_per_piece_min = fields.Float(string='Setup/Piece (Min.)')
    qty_totals = fields.Float(string='Qty Totals')
    hours_per_piece = fields.Float(string='Hours/Piece')
    total_hours = fields.Float(string='Total Hours')
    bom_id = fields.Many2one('mrp.bom', string='BOM')
    summary_detail_type = fields.Selection([('prep_labour', 'Prep Labour'), ('weld_labour', 'Weld Labour'),
                                            ('gut_labour', 'Gut Labour'), ('paint_labour', 'Paint Labour'),
                                            ('stencil_labour', 'Stencil Labour'), ('assembly_labour', 'Assembly Labour'),
                                            ('inspect_labour', 'Inspect Labour'), ('fixture_labour', 'Fixture Labour'),
                                            ('tooling_labour', 'Tooling Labour'), ('proto_labour', 'Proto Labour'),
                                            ('design_labour', 'Design Labour'), ('unit_labour', 'Unit Labour'),  ('labour_markup_cost', 'Labour Markup Cost'),('material_cost', 'Material Cost'),
                                            ('material_markup_cost', 'Material Markup Cost'), ('manufacturing_cost', 'Manufacturing Cost'),
                                            ('commissions', 'Commissions'), ('factory_cost', 'Factory Cost'),
                                            ('freight_cost', 'Freight Cost'), ('net_selling_price', 'Net Selling Price'),
                                            ('duty_cost', 'Duty Cost'), ('brokerage_cost', 'Brokerage Cost'),
                                            ('basic_selling_price', 'Basic Selling Price'),
                                            ('engineering_task','Engineering Task Price'),
                                            ('shop_floor_task','Shop Floor Task Price'),
                                            ('incoming_teriff_price', 'Incoming Tariff Price'),
                                            ('incoming_material_cost', 'Incoming Material Cost(Include Tariff)'),
                                            ('outgoing_tariff_price', 'Outgoing Tariff Price'),
                                            ('quoted_price', 'Quoted Price')],string='Type')

    def compute_engineering_task_price(self, bom, indices=None):
        """ To Compute Engineering Task Cost value in Summary Detail Table """
        # IMPROVEMENT F — merged two conditional writes into one single write
        _detail = (indices or {}).get('detail', {})
        _chart  = (indices or {}).get('chart',  {})
        _cur    = (indices or {}).get('cur',    {})
        engineering_task_id = (
            _detail.get('engineering_task')
            or self.filtered(lambda sdid: sdid.summary_detail_type == 'engineering_task')
        )
        include_engineering_cost = (
            _chart.get('include_engineering_cost')
            or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'include_engineering_cost')
        )
        product_qty = bom.product_qty if bom.product_qty > 0 else 1
        total_hrs = bom.total_engineering_task_hours / product_qty

        if include_engineering_cost.is_enable:
            cad_currency_id = _cur.get('CAD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD')
            usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
            mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
            cad_cost = total_hrs * cad_currency_id.labour_rate
            usd_cost = total_hrs * usd_currency_id.labour_rate
            mxn_cost = total_hrs * mxn_currency_id.labour_rate
        else:
            cad_cost = usd_cost = mxn_cost = 0.0

        engineering_task_id.write({
            'total_hours': total_hrs,
            'cad_cost': cad_cost,
            'us_cost': usd_cost,
            'mxn_cost': mxn_cost,
        })

    def compute_shop_floor_task_price(self, bom, indices=None):
        """ To Compute Shop Floor Task Cost value in Summary Detail Table """
        # IMPROVEMENT F — merged two conditional writes into one single write
        _detail = (indices or {}).get('detail', {})
        _chart  = (indices or {}).get('chart',  {})
        _cur    = (indices or {}).get('cur',    {})
        shop_floor_task_id = (
            _detail.get('shop_floor_task')
            or self.filtered(lambda sdid: sdid.summary_detail_type == 'shop_floor_task')
        )
        include_shop_cost = (
            _chart.get('include_shop_cost')
            or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'include_shop_cost')
        )
        product_qty = bom.product_qty if bom.product_qty > 0 else 1
        total_hrs = bom.total_shop_task_hours / product_qty

        if include_shop_cost.is_enable:
            cad_currency_id = _cur.get('CAD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD')
            usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
            mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
            cad_cost = total_hrs * cad_currency_id.labour_rate
            usd_cost = total_hrs * usd_currency_id.labour_rate
            mxn_cost = total_hrs * mxn_currency_id.labour_rate
        else:
            cad_cost = usd_cost = mxn_cost = 0.0

        shop_floor_task_id.write({
            'total_hours': total_hrs,
            'cad_cost': cad_cost,
            'us_cost': usd_cost,
            'mxn_cost': mxn_cost,
        })

    def compute_quoted_price(self, bom, indices=None):
        """ To Compute Quoted price line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _cur    = (indices or {}).get('cur',    {})
        basic_quoted_price = (
            _detail.get('quoted_price')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'quoted_price')
        )
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        usd_currency_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_currency_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1
        basic_quoted_price.write({
            'us_cost':  basic_quoted_price.cad_cost / usd_currency_sale_rate,
            'mxn_cost': basic_quoted_price.cad_cost / mxn_currency_sale_rate,
        })



    def compute_prep_labour(self, bom, cost_charts, indices=None):
        """ To Compute Prep Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _cur    = (indices or {}).get('cur',    {})
        prep_labour_ids = (
            _detail.get('prep_labour')
            or self.filtered(lambda sdid: sdid.summary_detail_type == 'prep_labour')
        )
        cad_currency_id = _cur.get('CAD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD')
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        # labour_rate_cost = cost_charts.filtered(lambda ccid: ccid.cost_rate_type == 'labour_rate')
        # us_labour_rate_cost = cost_charts.filtered(lambda ccid: ccid.cost_rate_type == 'us_labour_rate')
        # mxn_labour_rate_cost = cost_charts.filtered(lambda ccid: ccid.cost_rate_type == 'mxn_labour_rate')
        cad_currency_sale_rate = cad_currency_id.sale_rate if cad_currency_id.sale_rate > 0 else 1
        usd_currency_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_currency_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1
        labour_rate_cost = cad_currency_id.labour_rate / cad_currency_sale_rate
        us_labour_rate_cost = usd_currency_id.labour_rate / usd_currency_sale_rate
        mxn_labour_rate_cost = mxn_currency_id.labour_rate / mxn_currency_sale_rate
        run_time_min = bom.total_prep_labour
        # prep_operations_set_up_time = sum(bom.bom_line_ids.mapped('bom_prep_operation_line_ids').filtered(lambda poid: poid).mapped('set_up_time'))
        setup_per_piece_min = 0
        prep_operations_set_up_time = 0
        prep_labour_qty_total = 0
        prep_labour_hours_per_piece = 0
        for line in bom.bom_line_ids:
            for bom_prep_operation_line in line.bom_prep_operation_line_ids.filtered(lambda l:l.prep_sequence>0):
                
                temp_setup_time_per_piece = round(bom_prep_operation_line.setup_time /bom.product_qty,4)
                temp_prep_labour_qty_total = (bom_prep_operation_line.run_time * line.unit_quantity + bom_prep_operation_line.setup_time/bom.product_qty) 
                
                prep_operations_set_up_time += bom_prep_operation_line.setup_time
                setup_per_piece_min += temp_setup_time_per_piece
                prep_labour_qty_total += temp_prep_labour_qty_total


        prep_labour_hours_per_piece = prep_labour_qty_total / 60 
        total_hours_prep = (prep_labour_hours_per_piece) * bom.product_qty
        prep_labour_cost_cad = prep_labour_hours_per_piece * cad_currency_id.labour_rate
        prep_labour_cost_usd = prep_labour_hours_per_piece * usd_currency_id.labour_rate
        prep_labour_cost_mxn = prep_labour_hours_per_piece * mxn_currency_id.labour_rate
        
        prep_labour_ids.write({'run_time_min': run_time_min,
                            'setup_per_piece_min': setup_per_piece_min,
                            'qty_totals': prep_labour_qty_total,
                            'hours_per_piece': prep_labour_hours_per_piece,
                            'cad_cost': prep_labour_cost_cad,
                            'us_cost': prep_labour_cost_usd,
                            'total_hours':total_hours_prep,
                            'mxn_cost': prep_labour_cost_mxn})


   

    def compute_weld_labour(self, adjustments, indices=None):
        """ To Compute Weld Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _adj    = (indices or {}).get('adj',    {})
        _cur    = (indices or {}).get('cur',    {})
        weld_labour = (
            _detail.get('weld_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'weld_labour')
        )
        weld_run_time = _adj.get('weld_runtime') or adjustments.filtered(lambda atid: atid.adjustment_type == 'weld_runtime')
        clean_up_time = _adj.get('clean_up_time') or adjustments.filtered(lambda atid: atid.adjustment_type == 'clean_up_time')
        handle_time   = _adj.get('handle_time')   or adjustments.filtered(lambda atid: atid.adjustment_type == 'handle_time')
        weld_support_category = self.bom_id.shop_support_task_ids.filtered(lambda stsid: stsid.bom_shop_support_id.work_category_id.code == 'weld')
        run_time_min = weld_run_time.run_time + clean_up_time.run_time + handle_time.run_time
        # weld labour setup time pending due to shop support setup weld category
        product_qty = self.bom_id.product_qty if self.bom_id.product_qty > 0 else 1
        support_time = 0
        for support in weld_support_category:
            support_time = support_time + (support.estimated_hour * 60) / product_qty

        setup = weld_run_time.setup + clean_up_time.setup + handle_time.setup + support_time
        select_conf_cad = self.bom_id.currency_id and (_cur.get('CAD') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "CAD"))
        labour_cad_rate = select_conf_cad.labour_rate if select_conf_cad else 0
        cad_cost = ((run_time_min + setup) / 60) * labour_cad_rate

        select_conf_mxn = self.bom_id.currency_id and (_cur.get('MXN') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "MXN"))
        labour_mxn_rate = select_conf_mxn.labour_rate if select_conf_mxn else 0
        mxn_cost = ((run_time_min + setup) / 60) * labour_mxn_rate

        select_conf_usd = self.bom_id.currency_id and (_cur.get('USD') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "USD"))
        labour_usd_rate = select_conf_usd.labour_rate if select_conf_usd else 0
        usd_cost = ((run_time_min + setup) / 60) * labour_usd_rate

        total_hours_weld = ((run_time_min + setup) / 60) * product_qty

        weld_labour.write({'run_time_min': run_time_min,
                            'cad_cost': cad_cost,
                            'us_cost': usd_cost,
                            'mxn_cost': mxn_cost,
                            'setup_per_piece_min': setup,
                            'qty_totals': run_time_min + setup,
                            'hours_per_piece': total_hours_weld / product_qty,
                            'total_hours': total_hours_weld})

    def compute_gut_labour(self, bom, indices=None):
        """ To Compute Gut Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        gut_labour = (
            _detail.get('gut_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'gut_labour')
        )
        gut_labour_run_time = bom.total_gut_labour
        gut_operations_setup_time = sum(bom.bom_line_ids.mapped('sub_gut_operation_ids').mapped('set_up_time'))
        product_qty = bom.product_qty if bom.product_qty > 0 else 1
        gut_labour_setup_per_piece_min = gut_operations_setup_time / product_qty
        gut_labour.write({'run_time_min': gut_labour_run_time,
                        'setup_per_piece_min': gut_labour_setup_per_piece_min})

    def compute_paint_labour(self, bom, indices=None):
        """ To Compute Paint Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _adj    = (indices or {}).get('adj',    {})
        _cur    = (indices or {}).get('cur',    {})
        paint_labour = (
            _detail.get('paint_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'paint_labour')
        )
        # PERF: when indices is available, pull each adj row from the dict (O(1))
        # instead of iterating bom.summary_adjustment_table_ids.
        # When indices is absent, fall back to the original single-pass loop.
        paint_types = {'wash_time', 'sandblast_time', 'prime_paint_time',
                       'finish_paint_time', 'bom_paint_runtime'}
        if _adj:
            def _rt(k): return _adj[k].run_time if k in _adj else 0.0
            def _su(k): return _adj[k].setup    if k in _adj else 0.0
            wash_run_time     = _rt('wash_time')
            sandblast_time    = _rt('sandblast_time')
            prime_paint_time  = _rt('prime_paint_time')
            finish_paint_time = _rt('finish_paint_time')
            bom_paint_runtime = _rt('bom_paint_runtime')
            wash_setup        = _su('wash_time')
            sandblast_setup   = _su('sandblast_time')
            prime_setup       = _su('prime_paint_time')
            finish_setup      = _su('finish_paint_time')
        else:
            rt = {t: 0.0 for t in paint_types}
            su = {t: 0.0 for t in paint_types}
            for adj_row in bom.summary_adjustment_table_ids:
                t = adj_row.adjustment_type
                if t in paint_types:
                    rt[t] += adj_row.run_time
                    su[t] += adj_row.setup
            wash_run_time     = rt['wash_time']
            sandblast_time    = rt['sandblast_time']
            prime_paint_time  = rt['prime_paint_time']
            finish_paint_time = rt['finish_paint_time']
            bom_paint_runtime = rt['bom_paint_runtime']
            wash_setup        = su['wash_time']
            sandblast_setup   = su['sandblast_time']
            prime_setup       = su['prime_paint_time']
            finish_setup      = su['finish_paint_time']
        paint_support_category = self.bom_id.shop_support_task_ids.filtered(lambda stsid: stsid.bom_shop_support_id.work_category_id.code == 'paint')

        product_qty = self.bom_id.product_qty if self.bom_id.product_qty > 0 else 1

        support_time_paint = 0
        for support in paint_support_category:
            support_time_paint = support_time_paint + (support.estimated_hour * 60)

        setup = (wash_setup + sandblast_setup + prime_setup + finish_setup + support_time_paint) / product_qty

        run_time_min = wash_run_time + sandblast_time + prime_paint_time + finish_paint_time + bom_paint_runtime

        select_conf_cad = self.bom_id.currency_id and (_cur.get('CAD') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "CAD"))
        labour_cad_rate = select_conf_cad.labour_rate if select_conf_cad else 0
        cad_cost = ((run_time_min + setup) / 60) * labour_cad_rate

        select_conf_mxn = self.bom_id.currency_id and (_cur.get('MXN') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "MXN"))
        labour_mxn_rate = select_conf_mxn.labour_rate if select_conf_mxn else 0
        mxn_cost = ((run_time_min + setup) / 60) * labour_mxn_rate

        select_conf_usd = self.bom_id.currency_id and (_cur.get('USD') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "USD"))
        labour_usd_rate = select_conf_usd.labour_rate if select_conf_usd else 0
        usd_cost = ((run_time_min + setup) / 60) * labour_usd_rate

        total_hours_paint = ((run_time_min + setup) / 60) * product_qty



        paint_labour.write({'run_time_min':run_time_min ,
                            'setup_per_piece_min':setup ,
                            'qty_totals':run_time_min + setup,
                             'cad_cost': cad_cost,
                            'us_cost':usd_cost,
                            'mxn_cost':mxn_cost,
                            'hours_per_piece' : total_hours_paint / product_qty,
                        'total_hours':total_hours_paint
                            })
        # Paint Labor setup/piece pending due to shop support setup paint category

    def compute_stencil_labour(self, bom, indices=None):
        """ To Compute Stencil Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _adj    = (indices or {}).get('adj',    {})
        stencil_labour = (
            _detail.get('stencil_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'stencil_labour')
        )
        stencil_runtime = (
            _adj.get('stencil_time')
            or bom.summary_adjustment_table_ids.filtered(lambda satid: satid.adjustment_type == 'stencil_time')
        )
        stencil_labour.write({'run_time_min': stencil_runtime.run_time,
                              'setup_per_piece_min': stencil_runtime.setup / bom.product_qty})

    def compute_assembly_labour(self, bom, indices=None):
        """ To Compute Assembly Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _cur    = (indices or {}).get('cur',    {})
        assembly_labour = (
            _detail.get('assembly_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'assembly_labour')
        )

        lines_assembly_labour = sum(bom.bom_line_ids.mapped('assembly_labour'))

        product_qty = self.bom_id.product_qty if self.bom_id.product_qty > 0 else 1

        assembly_labour_total = 0
        setup_time = 0
        qty_totals = 0

        for line in bom.bom_line_ids:
            assembly_labour_total += (line.assembly_labour * line.unit_quantity)
            setup_time += (line.assembly_setup_time / product_qty)
            qty_totals += ((line.assembly_labour * line.unit_quantity) + (line.assembly_setup_time / product_qty))

        for operation in bom.operation_ids:
            assembly_labour_total += operation.time_cycle
            setup_time += (operation.setup_time / product_qty)
            qty_totals += (operation.time_cycle + operation.setup_time / product_qty)

        cad_currency_id = _cur.get('CAD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD')
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        
        cad_currency_sale_rate = cad_currency_id.sale_rate if cad_currency_id.sale_rate > 0 else 1
        usd_currency_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_currency_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1

        labour_rate_cost = cad_currency_id.labour_rate 
        us_labour_rate_cost = usd_currency_id.labour_rate 
        mxn_labour_rate_cost = mxn_currency_id.labour_rate 
        
        assembly_hours_per_piece = qty_totals / 60
        total_assembly_hours = assembly_hours_per_piece * bom.product_qty
        
        cad_cost = assembly_hours_per_piece * labour_rate_cost
        mxn_cost = assembly_hours_per_piece * mxn_labour_rate_cost
        usd_cost = assembly_hours_per_piece * us_labour_rate_cost


        assembly_labour.write({'run_time_min': assembly_labour_total,
                                'setup_per_piece_min': setup_time,
                                'qty_totals':qty_totals,
                                'cad_cost': cad_cost,
                                'us_cost':usd_cost,
                                'mxn_cost':mxn_cost,
                                'hours_per_piece' :assembly_hours_per_piece ,
                                'total_hours':total_assembly_hours
                            })
        # Assembly Labor setup/piece due to shop support setup assembly category

    def compute_inspect_labour(self, bom, indices=None):
        """ To Compute Inspect Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _adj    = (indices or {}).get('adj',    {})
        _cur    = (indices or {}).get('cur',    {})
        inspect_labour = (
            _detail.get('inspect_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'inspect_labour')
        )
        inspection_time     = _adj.get('inspection_time')     or bom.summary_adjustment_table_ids.filtered(lambda itid: itid.adjustment_type == 'inspection_time')
        inspection_time_two = _adj.get('inspection_time_two') or bom.summary_adjustment_table_ids.filtered(lambda itid: itid.adjustment_type == 'inspection_time_two')
        bom_inspect_runtime = _adj.get('bom_inspect_runtime') or bom.summary_adjustment_table_ids.filtered(lambda itid: itid.adjustment_type == 'bom_inspect_runtime')
        inspect_support_category = self.bom_id.shop_support_task_ids.filtered(lambda stsid: stsid.bom_shop_support_id.work_category_id.code == 'inspect')
        product_qty = self.bom_id.product_qty if self.bom_id.product_qty > 0 else 1

        support_time = 0
        for support in inspect_support_category:
            support_time = support_time + (support.estimated_hour * 60)

        setup = support_time / product_qty

        run_time_min = inspection_time.run_time + inspection_time_two.run_time + bom_inspect_runtime.run_time

        select_conf_cad = self.bom_id.currency_id and (_cur.get('CAD') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "CAD"))
        labour_cad_rate = select_conf_cad.labour_rate if select_conf_cad else 0
        cad_cost = ((run_time_min + setup) / 60) * labour_cad_rate

        select_conf_mxn = self.bom_id.currency_id and (_cur.get('MXN') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "MXN"))
        labour_mxn_rate = select_conf_mxn.labour_rate if select_conf_mxn else 0
        mxn_cost = ((run_time_min + setup) / 60) * labour_mxn_rate

        select_conf_usd = self.bom_id.currency_id and (_cur.get('USD') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "USD"))
        labour_usd_rate = select_conf_usd.labour_rate if select_conf_usd else 0
        usd_cost = ((run_time_min + setup) / 60) * labour_usd_rate

        total_hours_paint = ((run_time_min + setup) / 60) * product_qty


        inspect_labour.write({'run_time_min': run_time_min,
                            'setup_per_piece_min': setup,

                             'qty_totals':run_time_min + setup,
                             'cad_cost': cad_cost,
                            'us_cost':usd_cost,
                            'mxn_cost':mxn_cost,
                            'hours_per_piece' : total_hours_paint / product_qty,
                             'total_hours':total_hours_paint
                            

                            })
        # Inspect Labor setup/piece due to shop support setup inspection category

    def compute_fixture_labour(self, bom, indices=None):
        """ To Compute Fixture Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _adj    = (indices or {}).get('adj',    {})
        _cur    = (indices or {}).get('cur',    {})
        fixture_labour = (
            _detail.get('fixture_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'fixture_labour')
        )
        make_fixtures_runtime = _adj.get('make_fixtures')     or bom.summary_adjustment_table_ids.filtered(lambda mfid: mfid.adjustment_type == 'make_fixtures')
        bom_fixture_runtime   = _adj.get('bom_fixture_runtime') or bom.summary_adjustment_table_ids.filtered(lambda mfid: mfid.adjustment_type == 'bom_fixture_runtime')
        fixture_support_category     = self.bom_id.shop_support_task_ids.filtered(lambda stsid: stsid.bom_shop_support_id.work_category_id.code == 'fixture')
        fixture_eng_support_category = self.bom_id.engineering_support_task_ids.filtered(lambda stsid: stsid.bom_engineering_support_id.work_category_id.code == 'fixture')

        product_qty = self.bom_id.product_qty if self.bom_id.product_qty > 0 else 1
        run_time_min = make_fixtures_runtime.run_time + bom_fixture_runtime.run_time

        support_time = 0
        for support in fixture_support_category:
            support_time = support_time + (support.estimated_hour * 60)
        for eng in fixture_eng_support_category:
            support_time = support_time + (eng.estimated_hour * 60)

        setup = make_fixtures_runtime.setup + (support_time / product_qty)

        select_conf_cad = self.bom_id.currency_id and (_cur.get('CAD') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "CAD"))
        labour_cad_rate = select_conf_cad.labour_rate if select_conf_cad else 0
        cad_cost = ((run_time_min + setup) / 60) * labour_cad_rate

        select_conf_mxn = self.bom_id.currency_id and (_cur.get('MXN') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "MXN"))
        labour_mxn_rate = select_conf_mxn.labour_rate if select_conf_mxn else 0
        mxn_cost = ((run_time_min + setup) / 60) * labour_mxn_rate

        select_conf_usd = self.bom_id.currency_id and (_cur.get('USD') or self.bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == "USD"))
        labour_usd_rate = select_conf_usd.labour_rate if select_conf_usd else 0
        usd_cost = ((run_time_min + setup) / 60) * labour_usd_rate

        total_hours_fixture = ((run_time_min + setup) / 60) * product_qty


        fixture_labour.write({'run_time_min': run_time_min,
                            'setup_per_piece_min': setup,

                            'qty_totals':run_time_min + setup,
                             'cad_cost': cad_cost,
                            'us_cost':usd_cost,
                            'mxn_cost':mxn_cost,
                            'hours_per_piece' : total_hours_fixture / product_qty,
                             'total_hours':total_hours_fixture

                            })

    def compute_tooling_labour(self, bom, indices=None):
        """ To Compute Tooling Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _adj    = (indices or {}).get('adj',    {})
        tooling_labour = (
            _detail.get('tooling_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'tooling_labour')
        )
        tooling = _adj.get('tooling') or bom.summary_adjustment_table_ids.filtered(lambda mfid: mfid.adjustment_type == 'tooling')
        tooling_labour.write({'run_time_min': tooling.run_time,
                              'setup_per_piece_min': tooling.setup / bom.product_qty})

    def compute_proto_labour(self, bom, indices=None):
        """ To Compute Proto Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _adj    = (indices or {}).get('adj',    {})
        proto_labour = (
            _detail.get('proto_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'proto_labour')
        )
        proto_time = _adj.get('proto_time') or bom.summary_adjustment_table_ids.filtered(lambda mfid: mfid.adjustment_type == 'proto_time')
        fixture_support_category = self.bom_id.shop_support_task_summary_ids.filtered(lambda stsid: stsid.bom_shop_support_id.work_category_id.code == 'fixture')
        product_qty = self.bom_id.product_qty if self.bom_id.product_qty > 0 else 1
        proto_labour.write({'run_time_min': proto_time.run_time,
                            'setup_per_piece_min': (proto_time.setup + sum(fixture_support_category.mapped('setup_time_min'))) / product_qty})
        # Proto Labor setup/piece due to shop support setup fixture category

    def compute_design_labour(self, bom, indices=None):
        """ To Compute Design Labour line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _adj    = (indices or {}).get('adj',    {})
        design_labour = (
            _detail.get('design_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'design_labour')
        )
        design_time = _adj.get('design_time') or bom.summary_adjustment_table_ids.filtered(lambda mfid: mfid.adjustment_type == 'design_time')
        design_support_category = self.bom_id.engineering_support_task_summary_ids.filtered(lambda etsid: etsid.bom_engineering_support_id.work_category_id.code == 'design')
        product_qty = self.bom_id.product_qty if self.bom_id.product_qty > 0 else 1
        design_labour.write({'run_time_min': design_time.run_time,
                             'setup_per_piece_min': (design_time.setup + sum(design_support_category.mapped('setup_time_min'))) / product_qty})
        # Design Labor setup/piece due to engineering support setup design category

    def compute_unit_labour(self, bom, indices=None):
        # PERF: single pass over bom.summary_detail_table_ids accumulating the
        # three aggregates for the 11 labour types (was 11 .filtered() passes
        # plus 33 .mapped() passes — 44 recordset traversals → 1).
        # When indices is provided, iterate the pre-built dict values directly
        # instead of going back to the database.
        labour_types = frozenset({
            'prep_labour', 'weld_labour', 'gut_labour', 'paint_labour',
            'stencil_labour', 'assembly_labour', 'inspect_labour',
            'fixture_labour', 'tooling_labour', 'proto_labour', 'design_labour',
        })
        _detail = (indices or {}).get('detail', {})
        unit_labour = (
            _detail.get('unit_labour')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'unit_labour')
        )
        qty_total = 0.0
        hours_per_piece = 0.0
        total_hours = 0.0
        # When indices is available, iterate the dict values (already in memory,
        # no DB round-trip) instead of bom.summary_detail_table_ids.
        source = _detail.values() if _detail else bom.summary_detail_table_ids
        for row in source:
            if row.summary_detail_type in labour_types:
                qty_total += row.qty_totals
                hours_per_piece += row.hours_per_piece
                total_hours += row.total_hours
        unit_labour.write({'qty_totals': qty_total,
                           'hours_per_piece': hours_per_piece,
                           'total_hours': total_hours})

    def compute_material_cost(self, bom, indices=None):
        """ To Compute Material Cost line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _cur    = (indices or {}).get('cur',    {})
        material_cost = (
            _detail.get('material_cost')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'material_cost')
        )
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        usd_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1

        bom_total_cost_cad=0

        for line in bom.bom_line_ids:
            # Adding bom_line_freight_cost            
            # bom_line_freight_cost = ((line.freight_rate * line.no_truck_loads) + (line.pallet_rate * line.pallet_count)) * line.exchange_buy_rate
            bom_line_freight_cost = (line.freight_rate * line.no_truck_loads) * line.exchange_buy_rate 
            bom_total_cost_cad += (line.total_cost_cad - bom_line_freight_cost)

        if usd_sale_rate and mxn_sale_rate  > 0 :
            material_cost.write({'cad_cost': bom_total_cost_cad / bom.product_qty,
                            'us_cost': (bom_total_cost_cad / bom.product_qty) / usd_sale_rate,
                            'mxn_cost':(bom_total_cost_cad / bom.product_qty) / mxn_sale_rate})


    def compute_material_markup_cost(self, bom, indices=None):
        """ To Compute Material Markup line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _chart  = (indices or {}).get('chart',  {})
        _cur    = (indices or {}).get('cur',    {})
        material_markup_cost = (
            _detail.get('material_markup_cost')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'material_markup_cost')
        )
        material_markup = _chart.get('material_markup') or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'material_markup')
        material_cost   = _detail.get('material_cost')  or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'material_cost')
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        usd_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1

        freight_cost = _detail.get('freight_cost') or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'freight_cost')
        bom_line_freight_cost = 0
        for line in bom.bom_line_ids:
            bom_line_freight_cost += (line.freight_rate * line.no_truck_loads) * line.exchange_buy_rate

        material_cost_with_freight = material_cost.cad_cost + (bom_line_freight_cost / bom.product_qty)

        if usd_sale_rate and mxn_sale_rate  > 0 :
            material_markup_cost.write({'cad_cost': (material_cost_with_freight * material_markup.rate) / 100,
                                    'us_cost': ((material_cost_with_freight * material_markup.rate) / 100) / usd_sale_rate,
                                    'mxn_cost': ((material_cost_with_freight * material_markup.rate) / 100) / mxn_sale_rate,})

    def compute_labour_markup_cost(self, bom, indices=None):
        """ To Compute labour Markup line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _chart  = (indices or {}).get('chart',  {})
        _cur    = (indices or {}).get('cur',    {})
        labour_markup_cost = (
            _detail.get('labour_markup_cost')
            or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'labour_markup_cost')
        )
        labour_markup   = _chart.get('labour_markup')  or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'labour_markup')
        prep_labour     = _detail.get('prep_labour')   or bom.summary_detail_table_ids.filtered(lambda mfid: mfid.summary_detail_type == 'prep_labour')
        assembly_labour = _detail.get('assembly_labour') or bom.summary_detail_table_ids.filtered(lambda mfid: mfid.summary_detail_type == 'assembly_labour')

        total_hours = prep_labour.cad_cost + assembly_labour.cad_cost

        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        usd_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1
        if usd_sale_rate and mxn_sale_rate  > 0 :
            labour_markup_cost.write({'cad_cost': (total_hours * labour_markup.rate) / 100,
                                    'us_cost': ((total_hours * labour_markup.rate) / 100) / usd_sale_rate,
                                    'mxn_cost': ((total_hours * labour_markup.rate) / 100) / mxn_sale_rate,})

    def compute_manufacturing_cost(self, bom, indices=None):
        """ To Compute Manufacturing Cost line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _cur    = (indices or {}).get('cur',    {})

        def _d(k): return _detail.get(k) or self.filtered(lambda r: r.summary_detail_type == k)

        manufacturing_cost = _d('manufacturing_cost')
        cad_cost = (
            _d('prep_labour').cad_cost + _d('weld_labour').cad_cost
            + _d('gut_labour').cad_cost + _d('paint_labour').cad_cost
            + _d('stencil_labour').cad_cost + _d('assembly_labour').cad_cost
            + _d('inspect_labour').cad_cost + _d('fixture_labour').cad_cost
            + _d('tooling_labour').cad_cost + _d('proto_labour').cad_cost
            + _d('design_labour').cad_cost
            + _d('material_cost').cad_cost + _d('material_markup_cost').cad_cost
        )
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        usd_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1
        if usd_sale_rate and mxn_sale_rate  > 0 :
            manufacturing_cost.write({'cad_cost': cad_cost,
                                'us_cost': cad_cost / usd_sale_rate,
                                'mxn_cost': cad_cost / mxn_sale_rate,})

    def compute_commissions(self, bom, indices=None):
        """ To Compute Commission line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _chart  = (indices or {}).get('chart',  {})
        _cur    = (indices or {}).get('cur',    {})

        def _d(k): return _detail.get(k) or self.filtered(lambda r: r.summary_detail_type == k)

        commissions = _d('commissions')
        manufacturing_cost = (
            _d('prep_labour').cad_cost + _d('assembly_labour').cad_cost
            + _d('material_cost').cad_cost + _d('material_markup_cost').cad_cost
        )
        commission_rate = _chart.get('commission_rate') or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'commission_rate')

        cad_currency_id = _cur.get('CAD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD')
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        
        cad_currency_sale_rate = cad_currency_id.sale_rate if cad_currency_id.sale_rate > 0 else 1
        usd_currency_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_currency_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1

        cad_cost = manufacturing_cost * commission_rate.rate / 100
        usd_cost = cad_cost / usd_currency_sale_rate
        mxn_cost = cad_cost / mxn_currency_sale_rate

        commissions.write({'cad_cost': cad_cost,
                        'us_cost': usd_cost,
                        'mxn_cost': mxn_cost,})

    def compute_factory_cost(self, bom, indices=None):
        """ To Compute Factory Cost line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _cur    = (indices or {}).get('cur',    {})

        def _d(k): return _detail.get(k) or self.filtered(lambda r: r.summary_detail_type == k)

        factory_cost       = _d('factory_cost')
        manufacturing_cost = _d('manufacturing_cost')
        commissions        = _d('commissions')
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        usd_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1
        if usd_sale_rate and mxn_sale_rate  > 0 :
            factory_cost.write({'cad_cost': manufacturing_cost.cad_cost + commissions.cad_cost,
                            'us_cost': (manufacturing_cost.cad_cost + commissions.cad_cost) / usd_sale_rate,
                            'mxn_cost': (manufacturing_cost.cad_cost + commissions.cad_cost) / mxn_sale_rate,})

    def compute_freight_cost(self, bom, indices=None):
        """ To Compute Freight Cost line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _chart  = (indices or {}).get('chart',  {})
        _cur    = (indices or {}).get('cur',    {})
        freight_cost      = _detail.get('freight_cost')   or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'freight_cost')
        actual_freight    = _chart.get('actual_freight')  or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'actual_freight')
        total_truck_loads = _chart.get('total_truck_loads') or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'total_truck_loads')
        product_qty = bom.product_qty if bom.product_qty > 0 else 1

        cad_currency_id = _cur.get('CAD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD')
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        
        cad_currency_sale_rate = cad_currency_id.sale_rate if cad_currency_id.sale_rate > 0 else 1
        usd_currency_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_currency_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1


        cad_cost = (actual_freight.rate * total_truck_loads.rate) / product_qty
        bom_line_freight_cost = 0
        for line in bom.bom_line_ids:
            # bom_line_freight_cost += ((line.freight_rate * line.no_truck_loads) + (line.pallet_rate * line.pallet_count)) * line.exchange_buy_rate
            bom_line_freight_cost += (line.freight_rate * line.no_truck_loads) * line.exchange_buy_rate
        cad_cost += (bom_line_freight_cost / product_qty)
        usd_cost = cad_cost / usd_currency_sale_rate
        mxn_cost = cad_cost / mxn_currency_sale_rate

        if usd_currency_id.sale_rate and mxn_currency_id.sale_rate > 0 :
            us_cost = cad_cost / usd_currency_id.sale_rate
            mxn_cost = cad_cost / mxn_currency_id.sale_rate
        include_actual_freight = _chart.get('include_actual_freight') or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'include_actual_freight')
        if include_actual_freight and not include_actual_freight[0].is_enable:
            cad_cost = 0.0
            us_cost = 0.0
            mxn_cost = 0.0
        freight_cost.write({'cad_cost': cad_cost,
                            'us_cost': usd_cost,
                            'mxn_cost': mxn_cost,})

    def compute_net_selling_price(self, bom, indices=None):
        """ To Compute Net Selling Price line value in Summary Detail Table """
        _detail = (indices or {}).get('detail', {})
        _cur    = (indices or {}).get('cur',    {})

        def _d(k): return _detail.get(k) or self.filtered(lambda r: r.summary_detail_type == k)

        net_selling_price = _d('net_selling_price')
        factory_cost      = _d('factory_cost')
        freight_cost      = _d('freight_cost')
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        usd_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1
        if usd_sale_rate and mxn_sale_rate  > 0 :
            net_selling_price.write({'cad_cost': factory_cost.cad_cost + freight_cost.cad_cost,
                                'us_cost': (factory_cost.cad_cost + freight_cost.cad_cost) / usd_sale_rate,
                                'mxn_cost': (factory_cost.cad_cost + freight_cost.cad_cost) / mxn_sale_rate,})

    def compute_duty_cost(self, bom, indices=None):
        """
        The function computes the duty cost for a given bill of materials (bom) and updates the duty
        cost values in the summary detail table.
        """
        _detail = (indices or {}).get('detail', {})
        _chart  = (indices or {}).get('chart',  {})
        _cur    = (indices or {}).get('cur',    {})

        def _d(k): return _detail.get(k) or self.filtered(lambda r: r.summary_detail_type == k)

        duty_cost         = _d('duty_cost')
        freight_cost      = _d('freight_cost')
        manufacturing_cost = (
            _d('prep_labour').cad_cost + _d('assembly_labour').cad_cost
            + _d('material_cost').cad_cost + _d('material_markup_cost').cad_cost
        )
        commissions       = _d('commissions')
        net_selling_price = freight_cost.cad_cost + manufacturing_cost + commissions.cad_cost
        duty_cost_per     = _chart.get('duty_cost_per') or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'duty_cost_per')

        cad_currency_id = _cur.get('CAD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD')
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')

        cad_currency_sale_rate = cad_currency_id.sale_rate if cad_currency_id.sale_rate > 0 else 1
        usd_currency_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_currency_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1

        cad_cost = (net_selling_price * duty_cost_per.rate) / 100
        usd_cost = cad_cost / usd_currency_sale_rate
        mxn_cost = cad_cost / mxn_currency_sale_rate

        duty_cost.write({'cad_cost': cad_cost,
                         'us_cost': usd_cost,
                         'mxn_cost': mxn_cost})

    def compute_brokerage_cost(self, bom, indices=None):
        """
        The function computes the brokerage cost based on various factors such as truck loads, cost
        rates, and currency rates.
        """
        _detail = (indices or {}).get('detail', {})
        _chart  = (indices or {}).get('chart',  {})
        _cur    = (indices or {}).get('cur',    {})
        brokerage_cost     = _detail.get('brokerage_cost') or self.filtered(lambda sdtid: sdtid.summary_detail_type == 'brokerage_cost')
        total_truck_loads  = _chart.get('total_truck_loads')       or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'total_truck_loads')
        brokerage_cost_per = _chart.get('brokerage_cost_per_load') or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'brokerage_cost_per_load')
        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        usd_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1
        if usd_sale_rate and mxn_sale_rate  > 0 :
            brokerage_cost.write({'cad_cost': total_truck_loads.rate * (brokerage_cost_per.rate / bom.product_qty),
                            'us_cost': total_truck_loads.rate * (brokerage_cost_per.rate / bom.product_qty) / usd_sale_rate,
                            'mxn_cost': total_truck_loads.rate * (brokerage_cost_per.rate / bom.product_qty) / mxn_sale_rate})

    def compute_basic_selling_price(self, bom, indices=None):
        """
        The function computes the basic selling price by calculating the manufacturing cost,
        commissions, and other costs in different currencies.
        """
        _detail = (indices or {}).get('detail', {})
        _chart  = (indices or {}).get('chart',  {})
        _cur    = (indices or {}).get('cur',    {})

        def _d(k): return _detail.get(k) or self.filtered(lambda r: r.summary_detail_type == k)

        basic_selling_price  = _d('basic_selling_price')
        freight_cost         = _d('freight_cost')
        inbound_freight_cost = _chart.get('inbound_freight') or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'inbound_freight')

        manufacturing_cost = (
            _d('prep_labour').cad_cost + _d('assembly_labour').cad_cost
            + _d('material_cost').cad_cost + _d('material_markup_cost').cad_cost
            + _d('labour_markup_cost').cad_cost
            + _d('engineering_task').cad_cost + _d('shop_floor_task').cad_cost
        )
        commissions       = _d('commissions')
        net_selling_price = freight_cost.cad_cost + manufacturing_cost + commissions.cad_cost

        usd_currency_id = _cur.get('USD') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'USD')
        mxn_currency_id = _cur.get('MXN') or bom.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'MXN')
        usd_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
        mxn_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1

        duty_cost      = _d('duty_cost')
        brokerage_cost = _d('brokerage_cost')
        basic_selling_price.write({
            'cad_cost': net_selling_price + duty_cost.cad_cost + brokerage_cost.cad_cost,
            'us_cost':  (net_selling_price / usd_sale_rate) + duty_cost.us_cost + brokerage_cost.us_cost,
            'mxn_cost': (net_selling_price / mxn_sale_rate) + duty_cost.mxn_cost + brokerage_cost.mxn_cost,
        })

        basic_quoted_price  = _d('quoted_price')
        update_quoted_price = _chart.get('update_quoted_price') or bom.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'update_quoted_price')
        if update_quoted_price and update_quoted_price.is_enable:
            basic_quoted_price.write({'cad_cost': net_selling_price + duty_cost.cad_cost + brokerage_cost.cad_cost})
                
                
    def compute_incoming_teriff_price(self, bom, indices=None):
        """ To Compute Steel Tariff Price line value in Summary Detail Table """
        _chart  = (indices or {}).get('chart',  {})
        _detail = (indices or {}).get('detail', {})
        _cur    = (indices or {}).get('cur',    {})

        incoming_tariff_percentage = (
            _chart.get('incoming_tariff_percentage')
            or bom.summary_cost_chart_ids.filtered(
                lambda r: r.cost_rate_type == 'incoming_tariff_percentage')
        )
        incoming_teriff_price = (
            _detail.get('incoming_teriff_price')
            or self.filtered(lambda r: r.summary_detail_type == 'incoming_teriff_price')
        )
        if incoming_tariff_percentage and incoming_teriff_price:
            incoming_tariff_percentage = incoming_tariff_percentage.rate if incoming_tariff_percentage else 0

            usd_currency_id = (
                _cur.get('USD')
                or bom.currency_configuration_ids.filtered(lambda r: r.currency_id.name == 'USD')
            )
            mxn_currency_id = (
                _cur.get('MXN')
                or bom.currency_configuration_ids.filtered(lambda r: r.currency_id.name == 'MXN')
            )

            usd_sale_rate = usd_currency_id.sale_rate if usd_currency_id.sale_rate > 0 else 1
            mxn_sale_rate = mxn_currency_id.sale_rate if mxn_currency_id.sale_rate > 0 else 1

            product_qty = bom.product_qty if bom.product_qty > 0 else 1
            total_steel_material_price = 0

            tariff_rate = incoming_tariff_percentage / 100
            for bom_line_id in self.bom_id.bom_line_ids:
                if bom_line_id.include_tariff:
                    total_steel_material_price += bom_line_id.get_cost_without_hedge_and_fright()

            cad_base = total_steel_material_price / product_qty
            cad_cost = cad_base * tariff_rate

            incoming_material_cost = (
                _detail.get('incoming_material_cost')
                or self.filtered(lambda r: r.summary_detail_type == 'incoming_material_cost')
            )
            if incoming_material_cost:
                incoming_material_cost.write({
                    'cad_cost': cad_base,
                    'us_cost':  cad_base / usd_sale_rate,
                    'mxn_cost': cad_base / mxn_sale_rate,
                })

            incoming_teriff_price.write({
                'cad_cost': cad_cost,
                'us_cost':  cad_cost / usd_sale_rate,
                'mxn_cost': cad_cost / mxn_sale_rate,
            })
            
    
    def compute_outgoing_tariff_price(self, bom, indices=None):
        """ To Compute Total Tariff Price line value in Summary Detail Table """
        _chart  = (indices or {}).get('chart',  {})
        _detail = (indices or {}).get('detail', {})

        outgoing_tariff_percentage = (
            _chart.get('outgoing_tariff_percentage')
            or bom.summary_cost_chart_ids.filtered(
                lambda r: r.cost_rate_type == 'outgoing_tariff_percentage')
        )
        outgoing_tariff_price = (
            _detail.get('outgoing_tariff_price')
            or self.filtered(lambda r: r.summary_detail_type == 'outgoing_tariff_price')
        )

        if outgoing_tariff_percentage:
            outgoing_tariff_percentage = outgoing_tariff_percentage.rate if outgoing_tariff_percentage else 0
            tariff_rate = outgoing_tariff_percentage / 100

            basic_basic_selling_price = (
                _detail.get('basic_selling_price')
                or self.filtered(lambda r: r.summary_detail_type == 'basic_selling_price')
            )

            outgoing_tariff_price.write({
                'cad_cost': basic_basic_selling_price.cad_cost * tariff_rate,
                'us_cost':  basic_basic_selling_price.us_cost  * tariff_rate,
                'mxn_cost': basic_basic_selling_price.mxn_cost * tariff_rate,
            })

            update_quoted_price = (
                _chart.get('update_quoted_price')
                or bom.summary_cost_chart_ids.filtered(
                    lambda r: r.cost_rate_type == 'update_quoted_price')
            )
            if update_quoted_price and update_quoted_price.is_enable:
                basic_quoted_price = (
                    _detail.get('quoted_price')
                    or self.filtered(lambda r: r.summary_detail_type == 'quoted_price')
                )
                incoming_teriff_price = (
                    _detail.get('incoming_teriff_price')
                    or self.filtered(lambda r: r.summary_detail_type == 'incoming_teriff_price')
                )
                basic_quoted_price.write({'cad_cost': (
                    basic_basic_selling_price.cad_cost
                    + incoming_teriff_price.cad_cost
                    + basic_basic_selling_price.cad_cost * tariff_rate
                )})

            self.compute_quoted_price(bom, indices)

    def open_wizard(self):
        
        view_id = self.env.ref('edp_bom_summary.view_prep_labour_calculation').id
        parent_id = self.env.context.get('active_id')

        return {
            'type': 'ir.actions.act_window',
            'name': _('BOM Cost Calculation'),
            'res_model': 'prep.labour.calculation.wizard',
            'view_mode': 'form',
            'target':'new',
            'views': [
                (view_id, 'form'),
            ],
            'context' : {
                'parent_id': parent_id,
            }
        }
        
    
class EngineeringSupportTaskSummary(models.TransientModel):
    _name = 'engineering.support.task.summary'
    _description = 'Engineering Support Task Summary'

    bom_id = fields.Many2one('mrp.bom', string='BOM')
    bom_engineering_support_id = fields.Many2one('project.task', string='Engineering Tasks', required=True)
    setup_time_min = fields.Float(string='Setup Time(Min.)')


class ShopSupportTaskSummary(models.Model):
    _name = 'shop.support.task.summary'
    _description = 'Shop Support Task Summary'

    bom_id = fields.Many2one('mrp.bom', string='BOM')
    bom_shop_support_id = fields.Many2one('bom.shop.support', string='Shop Support Task', required=True)
    setup_time_min = fields.Float(string='Setup Time(Min.)')
