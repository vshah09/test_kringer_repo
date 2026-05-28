from odoo import api, fields, models, _, Command
from odoo.exceptions import ValidationError


class BomSummary(models.Model):
    _name='mrp.bom.summary'
    _description = "Mrp bom summary"

    time=fields.Float(string="Time",default="10.0")

class MRPBomInherited(models.Model):
    _inherit='mrp.bom'
    
    currency_id = fields.Many2one('res.currency', string="Currency")
    bom_summary=fields.Many2one('mrp.bom.summary',string="Bom Summary") 
    currency_configuration_ids = fields.One2many('res.currency.configuration', 'bom_id', string='Currencies',copy=True)
    summary_adjustment_table_ids = fields.One2many('summary.adjustment.table', 'bom_id', string='Summary Adjustment Table')
    engineering_support_task_summary_ids = fields.One2many('project.task', 'mrp_bom_id', string='Engineering Support Task Summary',compute='_compute_filtered_engineering_task')
    #summary_cost_chart_ids = fields.One2many('summary.cost.chart', 'bom_id', string='Cost Chart')
    summary_detail_table_ids = fields.One2many('summary.detail.table', 'bom_id', string='Summary Detail Table',copy=True)
    #revision_control_ids = fields.One2many('revision.control', 'bom_id', string='Revision Controls')
    #engineering_support_task_ids = fields.One2many('bom.engineering.support.task', 'bom_id', string="Engineering Support Task")
    shop_support_task_ids = fields.One2many('bom.shop.support.task', 'bom_id', string="Shop Support Task")
    # shop_support_task_summary_ids = fields.One2many('shop.support.task.summary', 'bom_id', string='Shop Support Task Summary')
    shop_support_task_summary_ids = fields.One2many('project.task', 'mrp_bom_id', string='Shop Floor Support Task Summary',compute='_compute_filtered_shop_floor_task')
    
    summary_cost_chart_ids = fields.One2many('summary.cost.chart', 'bom_id', string='Cost Chart',copy=True)
    
    contain_liquid_detail = fields.Boolean('Have any liquid detail',compute='_compute_contain_liquid_detail')
    liquid_ids =  fields.Many2many('bom.liquid.table',string='Total Liquid Allocation',column1='bom_id',column2='liquid_allocation_id')
    # liquid
    # def copy(self, default=None):
    #     default = dict(default or {})

    #     # ====== Copy summary_detail_table_ids and add missing records ====== #
    #     copied_summary_details = [(0, 0, {'name': rec.name, 'summary_detail_type': rec.summary_detail_type}) 
    #                               for rec in self.summary_detail_table_ids]

    #     required_summary_details = [
    #         {'name': 'Incoming Material Cost(Include Tariff)', 'summary_detail_type': 'incoming_material_cost'},
    #         {'name': 'Incoming Tariff Price', 'summary_detail_type': 'incoming_teriff_price'},
    #         {'name': 'Outgoing Tariff Price', 'summary_detail_type': 'outgoing_tariff_price'},
    #     ]

    #     existing_types = {rec[2]['summary_detail_type'] for rec in copied_summary_details}

    #     for new_detail in required_summary_details:
    #         if new_detail['summary_detail_type'] not in existing_types:
    #             copied_summary_details.append((0, 0, new_detail))

    #     # ====== Copy summary_cost_chart_ids and add 'Incoming Tariff Percentage%' if missing ====== #
    #     copied_summary_cost_chart = [(0, 0, {'name': rec.name, 'cost_rate_type': rec.cost_rate_type}) 
    #                                  for rec in self.summary_cost_chart_ids]

    #     required_cost_chart_details = [
    #         {'name': 'Incoming Tariff Percentage%', 'cost_rate_type': 'incoming_tariff_percentage'},
    #         {'name': 'Outgoing Tariff Percentage%', 'cost_rate_type': 'outgoing_tariff_percentage'},
    #     ]

    #     existing_cost_types = {rec[2]['cost_rate_type'] for rec in copied_summary_cost_chart}

    #     for new_cost in required_cost_chart_details:
    #         if new_cost['cost_rate_type'] not in existing_cost_types:
    #             copied_summary_cost_chart.append((0, 0, new_cost))

    #     # Update the duplicated record with modified summary details and cost chart
    #     default.update({
    #         'summary_detail_table_ids': copied_summary_details,
    #         'summary_cost_chart_ids': copied_summary_cost_chart,
    #     })

    #     return super(MRPBomInherited, self).copy(default)
    
    @api.depends('bom_line_ids')
    def _compute_contain_liquid_detail(self):
        for rec in self:
            filtered_ids = rec.bom_line_ids.filtered(lambda l:l.formula_type_id.code == '8')
            rec.contain_liquid_detail = True if len(filtered_ids)>0 else False


    @api.depends('bom_line_ids')
    def check_and_update_iso_material_id(self):
        # PERF: previously did `.create()` inside an inner `for i in range(...)`
        # loop — N separate INSERTs per BOM. We now collect every routing-
        # workcenter dict and every new bom-line dict, then batch-create at the
        # end of each rec iteration (one INSERT per model per BOM).
        for rec in self:
            filtered_ids_urathane_elastomer_prep_operation = rec.bom_line_ids.filtered(
                lambda l: l.formula_type_id.code == '8'
                          and l.liquid_selection in ['URETHANE', 'ELASTOMER']
                          and l.liquid_sub_categ == 'MATERIAL'
            )
            reference_count = len(filtered_ids_urathane_elastomer_prep_operation)
            if not reference_count:
                continue

            routing_vals_to_create = []
            new_lines_vals = []
            update_map = {}  # bom_line_id → vals (for connected_detail_liquid)

            for bom_line in filtered_ids_urathane_elastomer_prep_operation:
                urathane_prep_operation = bom_line.product_id.prep_operation_ids.filtered(
                    lambda op: op.name == 'URETHANE'
                )
                if urathane_prep_operation:
                    operation = urathane_prep_operation[0]
                    existing_operations = rec.operation_ids.filtered(lambda op: op.name == 'URETHANE')
                    operations_to_create = reference_count - len(existing_operations)
                    base_vals = {
                        'bom_id': rec.id,
                        'name': operation.name,
                        'workcenter_id': operation.mrp_workcenter_id.id if operation.mrp_workcenter_id else False,
                        'time_cycle_manual': operation.run_time,
                        'setup_time': operation.setup_time,
                        'run_time_data': '*'.join([
                            str(operation.hit_time), str(operation.no_hits), str(operation.no_men)
                        ]),
                    }
                    for _ in range(operations_to_create):
                        routing_vals_to_create.append(dict(base_vals))

                if bom_line.connected_detail_liquid:
                    update_map[bom_line.connected_detail_liquid] = {
                        'bom_length': bom_line.bom_length,
                        'bom_width': bom_line.bom_width,
                        'component_thickness': bom_line.component_thickness,
                        'unit_liquid': bom_line.unit_liquid,
                        'unit_liquid_2': bom_line.unit_liquid_2,
                        'total_liquid': bom_line.total_liquid,
                        'total_liquid_2': bom_line.total_liquid_2,
                        'total_sub_liquid': bom_line.total_liquid - bom_line.total_sub_liquid,
                        'total_sub_liquid_2': bom_line.total_liquid_2 - bom_line.total_sub_liquid_2,
                        'unit_quantity': bom_line.unit_liquid_2 - bom_line.unit_quantity,
                    }
                else:
                    new_lines_vals.append((bom_line, rec.create_vals_dict_liquid(bom_line)))

            # Batched writes/creates — one SQL per model.
            if routing_vals_to_create:
                self.env['mrp.routing.workcenter'].create(routing_vals_to_create)
            for connected, vals in update_map.items():
                connected.update(vals)
            if new_lines_vals:
                new_records = self.env['mrp.bom.line'].create([v for (_b, v) in new_lines_vals])
                # Pair each new line back to its source bom_line for connected_detail_liquid
                for (source_line, _v), new_rec in zip(new_lines_vals, new_records):
                    source_line.connected_detail_liquid = new_rec.id
                rec.bom_line_ids = [(4, new_rec.id) for new_rec in new_records]
                    
    @api.depends('bom_line_ids')
    def check_and_update_liquid_ids(self):
        # PERF: Was a nested for-line / for-liquid_id O(N×M) scan +
        # per-iteration .create() + per-row .unlink(). Now: build a dict of
        # existing liquid rows by detail_no for O(1) lookup, batch-create new
        # rows, batch-unlink obsolete rows.
        for rec in self:
            filtered_ids = rec.bom_line_ids.filtered(lambda l: l.formula_type_id.code == '8')
            detail_no_set = set(filtered_ids.mapped('detail_no'))

            # Build dict for O(1) liquid lookup by detail_no.
            liquid_by_detail = {}
            for liquid_id in rec.liquid_ids:
                liquid_by_detail.setdefault(liquid_id.detail_no, liquid_id)

            new_create_vals = []
            touched_liquids = []  # liquid rows that we updated (for calculate_estimated_liquid_cost)

            for bom_line in filtered_ids:
                liquid_match = liquid_by_detail.get(bom_line.detail_no)
                is_special_liquid = bom_line.liquid_selection in ('URETHANE', 'ELASTOMER')
                product_qty = rec.product_qty if is_special_liquid else bom_line.product_qty
                est_unit = bom_line.unit_quantity * 454 if is_special_liquid else bom_line.unit_liquid
                est_total = bom_line.product_qty * 454 if is_special_liquid else bom_line.total_liquid

                base_vals = {
                    'product_id': bom_line.product_id.id,
                    'liquid_selection': bom_line.liquid_selection,
                    'liquid_uom_id': bom_line.liquid_uom_id.id,
                    'product_qty': product_qty,
                    'estimated_unit_liquid': est_unit,
                    'estimated_total_liquid': est_total,
                }
                if liquid_match:
                    liquid_match.update(base_vals)
                    touched_liquids.append(liquid_match)
                else:
                    new_create_vals.append(dict(base_vals, detail_no=bom_line.detail_no))

            # Batch create new liquid rows.
            if new_create_vals:
                new_records = self.env['bom.liquid.table'].create(new_create_vals)
                for new_rec in new_records:
                    new_rec.calculate_estimated_liquid_cost()
                rec.liquid_ids = [(4, r.id) for r in new_records]

            # Recompute estimated cost for updated rows.
            for liquid_row in touched_liquids:
                liquid_row.calculate_estimated_liquid_cost()

            # Batch-unlink obsolete liquid rows (one DELETE WHERE id IN (...)).
            unlink_liquid_ids = rec.liquid_ids.filtered(lambda l: l.detail_no not in detail_no_set)
            if unlink_liquid_ids:
                unlink_liquid_ids.unlink()

            # for liquid_id in self.env['bom.liquid.table']:
            #     liquid_id.unlink()
    
    def get_iso_percentage(self,product_name):

        if '24 PCF' in product_name:
            return  1 - 0.6423
        elif '27 PCF' in product_name:
            return  1 - 0.6423
        elif '30 PCF' in product_name:
            return  1 - 0.5750
        elif '90 SHORE A' in product_name:
            return  1 - 0.6379
        elif '95 SHORE A' in product_name:
            return  1 - 0.4573
        else:
            return 0.4

    def create_vals_dict_liquid(self,bom_line_id):
        product_id = self.env['ir.config_parameter'].sudo().get_param('edp_bom_summary.iso_product_id') 
        # bom_line_id.bom_id.write({'allow_operation_dependencies': True})
        
        return {
                'connected_detail_liquid':bom_line_id.id,
                'bom_id': bom_line_id.bom_id.id,
                'unit_quantity': bom_line_id.unit_quantity * 0.66,
                'product_id': int(product_id),
                'product_uom_id': bom_line_id.product_uom_id.id,
                'material_type': 'raw_material',
                'detail_no': '(ISO)'+bom_line_id.detail_no,
                'bom_length': bom_line_id.bom_length,
                'bom_length_mm': bom_line_id.bom_length_mm,
                'bom_width': bom_line_id.bom_width,
                'bom_width_mm': bom_line_id.bom_width_mm,
                'component_thickness': bom_line_id.component_thickness,
                'lead_time': bom_line_id.lead_time,
                'material_weight': bom_line_id.material_weight,
                'material_notes': bom_line_id.material_notes,
                'formula_type_id': bom_line_id.formula_type_id.id,
                'liquid_selection':bom_line_id.liquid_selection,
                'liquid_sub_categ' : 'ISO',
                'liquid_uom_id':self.env['uom.uom'].search([('name','=','g')]).id,
                'unit_liquid' : bom_line_id.unit_liquid,
                'unit_liquid_2' : bom_line_id.unit_liquid_2,
                'total_liquid' : bom_line_id.total_liquid,
                'total_liquid_2' : bom_line_id.total_liquid_2,
                'partner_id': bom_line_id.partner_id.id,
                'currency_id': bom_line_id.currency_id.id,
                'date_of_price': bom_line_id.date_of_price,
                'exchange_buy_rate': bom_line_id.exchange_buy_rate,
                'price': 0,
                'hedge': bom_line_id.hedge,
                'freight_rate': bom_line_id.freight_rate,
                'no_truck_loads': bom_line_id.no_truck_loads,
        }


    @api.depends('project_task_ids')
    def _compute_filtered_engineering_task(self):
        """
        The function `_compute_filtered_engineering_task` searches for project tasks related to a
        specific MRP BOM and assigns them to a field called `engineering_support_task_summary_ids` when the sequence is <50.
        """

        for records in self:
            adj     = records.summary_adjustment_table_ids
            chart   = records.summary_cost_chart_ids
            detail  = records.summary_detail_table_ids
            lines   = records.bom_line_ids
            cur_cfg = records.currency_configuration_ids
            
            indices = {
                'adj':    {r.adjustment_type:    r for r in adj    if r.adjustment_type},
                'chart':  {r.cost_rate_type:     r for r in chart  if r.cost_rate_type},
                'detail': {r.summary_detail_type: r for r in detail if r.summary_detail_type},
                'cur':    {cfg.currency_id.name: cfg for cfg in cur_cfg if cfg.currency_id},
            }
            
            domain=[('mrp_bom_id','=',records.id),('sequence','>','0'),('sequence','<','50')]
            records.engineering_support_task_summary_ids = self.env['project.task'].search(domain)
            records.summary_detail_table_ids.compute_engineering_task_price(records,indices)
            records.summary_detail_table_ids.compute_basic_selling_price(records,indices)            
            records.summary_detail_table_ids.compute_quoted_price(records,indices)
            records.summary_detail_table_ids.compute_incoming_teriff_price(records,indices)   
            records.summary_detail_table_ids.compute_outgoing_tariff_price(records,indices)
    @api.depends('project_task_ids')
    def _compute_filtered_shop_floor_task(self):
        """
        The function `_compute_filtered_shop_floor_task` searches for project tasks with a specific MRP
        BOM ID and sequence number greater than 50, and assigns the results to the
        `shop_support_task_summary_ids` field when sequence is greater than 50.
        """
        for records in self:
            adj     = records.summary_adjustment_table_ids
            chart   = records.summary_cost_chart_ids
            detail  = records.summary_detail_table_ids
            lines   = records.bom_line_ids
            cur_cfg = records.currency_configuration_ids
            
            indices = {
                'adj':    {r.adjustment_type:    r for r in adj    if r.adjustment_type},
                'chart':  {r.cost_rate_type:     r for r in chart  if r.cost_rate_type},
                'detail': {r.summary_detail_type: r for r in detail if r.summary_detail_type},
                'cur':    {cfg.currency_id.name: cfg for cfg in cur_cfg if cfg.currency_id},
            }

            domain=[('mrp_bom_id','=',records.id),('sequence','>','50')]
            records.shop_support_task_summary_ids = self.env['project.task'].search(domain)
            records.summary_detail_table_ids.compute_shop_floor_task_price(records,indices)
            records.summary_detail_table_ids.compute_basic_selling_price(records,indices)            
            records.summary_detail_table_ids.compute_quoted_price(records,indices)
            records.summary_detail_table_ids.compute_incoming_teriff_price(records,indices)   
            records.summary_detail_table_ids.compute_outgoing_tariff_price(records,indices)
    @api.depends('project_task_ids')     
    def compute_total_engineering_task_hours(self):
        """
        The function computes the total planned hours for engineering tasks related to a specific MRP
        BOM.
        """
        for records in self:
            domain=[('mrp_bom_id','=',records.id),('sequence','>','0'),('sequence','<','50')]
            records.total_engineering_task_hours = sum(self.env['project.task'].search(domain).mapped('allocated_hours'))
    
    @api.depends('project_task_ids')     
    def compute_total_shop_task_hours(self):
        """
        The function computes the total shop task hours for each record by summing the planned hours of
        project tasks with a specific MRP BOM ID and sequence number greater than 50.
        """
        for records in self:
            domain=[('mrp_bom_id','=',records.id),('sequence','>','50')]
            records.total_shop_task_hours = sum(self.env['project.task'].search(domain).mapped('allocated_hours'))

    def update_sale_order_line_qty(self):
        for rec in self:
            if rec.sale_order_id:
                sale_order_line = self.env['sale.order.line'].search([('product_template_id', '=', rec.product_tmpl_id.id),
                                                    ('order_id', '=', rec.sale_order_id.id)], limit=1)
                if sale_order_line:
                    if sale_order_line.product_uom_qty != rec.product_qty and rec.bom_details == 'engineering':
                        color = 'red'
                        message_body =(
                            f"<b>IMPORTANT</b> -> "
                            f" Quantity adjusted from an initial  <span style='color:{color}'><b>{sale_order_line.product_uom_qty}</span></b>  to meet the new demand of  <span style='color:{color}'><b>{rec.product_qty}</b></span> "
                            f" </span> - by <span style='color:{color}'><b>{self.env.user.partner_id.name}</b></span>")
            
                        rec.message_post(body=message_body)
                    sale_order_line.update_product_uom_qty()

    def update_sale_order_line_hours(self):
        """
        The function updates the total_job_hours field of a sale order line.
        """
        for rec in self:
            if rec.sale_order_id:
                sale_order_line = self.env['sale.order.line'].search([('product_template_id', '=', rec.product_tmpl_id.id),
                                                    ('order_id', '=', rec.sale_order_id.id)], limit=1)
                if sale_order_line:
                    sale_order_line.update_total_job_hours()

    def update_sale_order_price_unit(self):
        for rec in self:
            if rec.sale_order_id:
                sale_order_line = self.env['sale.order.line'].search([('product_template_id', '=', rec.product_tmpl_id.id),
                                                    ('order_id', '=', rec.sale_order_id.id)], limit=1)
                if sale_order_line:
                    sale_order_line.update_price_unit()

    # def compute_engineering_shop_floor_tasks_id(self):
    #     for rec in self:
    #         print("cmpute function of engineering and shop tasks")
    #         tasks=self.env['project.task'].search([('mrp_bom_id','=',rec.id)])
    #         print(tasks)
    #         lines= [(5,0,0)]
    #         for task in tasks:
    #             if task.name not in ['Engineering Task','Shop Floor Task']:
    #                 vals={
    #                     'bom_engineering_support_id': task.id,
    #                     'setup_time_min':task.allocated_hours*60
    #                 }
    #                 print(vals)
    #                 lines.append((0,0,vals))
    #         rec.engineering_support_task_summary_ids=lines
    #         print("this will update task in project ids")

    # @api.depends('bom_line_ids', 'bom_line_ids.raw_weight', 'bom_template_id')
    # def compute_total_raw_weight(self):
    #     """ To compute Total Raw Weight in BOM """
    #     for rec in self:
    #         raw_weight = 0
    #         for rec1 in rec.bom_line_ids:
    #             if rec1.formula_type_id.name != 'SHEET':
    #                 raw_weight += rec1.raw_weight
    #         rec.total_raw_weight = raw_weight

    @api.depends('bom_line_ids')
    def compute_total_setup_time(self):
        """
        The function computes the total setup time by iterating through the bom_line_ids and summing up
        the setup times of the prep operations.
        """
        for rec in self:
            total = 0
            for line in rec.bom_line_ids :
                if line.bom_prep_operation_line_ids:
                    for prep_operation in line.bom_prep_operation_line_ids:
                        if prep_operation.prep_sequence==0:
                            continue
                        total += (prep_operation.setup_time / rec.product_qty if rec.product_qty>0 else 1)

            rec.total_setup_time = total
    
    @api.depends('bom_line_ids')
    def compute_total_prep_labour(self):
        """
        The function computes the total prep labour in a bill of materials (BOM) by iterating through
        the BOM lines and their associated prep operation lines, and calculating the total based on the
        run time, setup time, and product quantities.
        """
        for rec in self:
                total = 0
                for line in rec.bom_line_ids :
                    if line.bom_prep_operation_line_ids:
                        for prep_operation in line.bom_prep_operation_line_ids:
                            # total = total + (prep_operation.no_men * line.product_qty)
                            if prep_operation.prep_sequence==0:
                                continue
                            total += (prep_operation.run_time * line.unit_quantity)
                rec.total_prep_labour = total


    @api.depends('bom_line_ids')
    def compute_total_rack_weight(self):
        """
        The function computes the total weight of racks by summing the weights of their components.
        """

        for rec in self:
            try:
                total_rack_weight = 0
                for rec1 in rec.bom_line_ids:
                    if rec1.formula_type_id.name != 'SHEET':
                        total_rack_weight += rec1.total_rack_weight
                rec.total_rack_weight = total_rack_weight
            except:
                rec.total_rack_weight = 0

    def get_summary_adjustment_table(self):
        """
        The function `get_summary_adjustment_table` returns a list of dictionaries representing a
        default summary adjustment table for a Bill of Materials (BOM).
        :return: a list of dictionaries. Each dictionary represents a summary adjustment with keys
        'name' and 'adjustment_type'.
        """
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
        """
        The function `get_summary_cost_chart` returns a list of dictionaries representing a summary cost
        chart.
        :return: a list called `summary_cost_chart_list`.
        """
        summary_cost_chart_list = []
        # summary_cost_chart_list.append((0, 0, {'name': 'Labour Rate', 'cost_rate_type': 'labour_rate'}))
        # summary_cost_chart_list.append((0, 0, {'name': '$US Labour Rate', 'cost_rate_type': 'us_labour_rate'}))
        # summary_cost_chart_list.append((0, 0, {'name': '$US Buy Rate'}))
        # summary_cost_chart_list.append((0, 0, {'name': '$MXN Labour Rate', 'cost_rate_type': 'mxn_labour_rate'}))
        # summary_cost_chart_list.append((0, 0, {'name': '$MXN Buy Rate'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Efficiency %', 'rate': 100}))
        summary_cost_chart_list.append((0, 0, {'name': 'Material Markup %', 'cost_rate_type': 'material_markup', 'rate': 10}))
        summary_cost_chart_list.append((0, 0, {'name': 'Labour Markup%', 'cost_rate_type': 'labour_markup','rate': 0.0}))
        summary_cost_chart_list.append((0, 0, {'name': 'Commission Rate %', 'cost_rate_type': 'commission_rate'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Duty Cost %', 'cost_rate_type': 'duty_cost_per', 'rate': 0.5}))
        # summary_cost_chart_list.append((0, 0, {'name': 'Weld Rate (inches/min)', 'cost_rate_type': 'weld_rate', 'rate': 6}))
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
        summary_cost_chart_list.append((0, 0, {'name': 'Include Engineering Task Cost', 'cost_rate_type': 'include_engineering_cost', 'is_enable': True}))
        summary_cost_chart_list.append((0, 0, {'name': 'Include Shop Floor Task Cost', 'cost_rate_type': 'include_shop_cost', 'is_enable': True}))
        summary_cost_chart_list.append((0, 0, {'name': 'Brokerage Cost/Load', 'cost_rate_type': 'brokerage_cost_per_load'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Inbound Freight', 'cost_rate_type': 'inbound_freight'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Die Cut Cost', 'cost_rate_type': 'die_cut_cost'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Update Quoted Price', 'cost_rate_type': 'update_quoted_price','is_enable':True}))
        summary_cost_chart_list.append((0, 0, {'name': 'Incoming Tariff Percentage%', 'cost_rate_type': 'incoming_tariff_percentage'}))
        summary_cost_chart_list.append((0, 0, {'name': 'Outgoing Tariff Percentage%', 'cost_rate_type': 'outgoing_tariff_percentage'}))
        return summary_cost_chart_list
    
    def get_summary_detail_table(self):
        """
        The function `get_summary_detail_table` returns a list of dictionaries representing a default
        summary detail table for creating a new BOM.
        :return: a list of tuples. Each tuple contains three elements: (0, 0, {'name': '...',
        'summary_detail_type': '...'}).
        """
        summary_detail_table_list = []
        summary_detail_table_list.append((0, 0, {'name': 'Prep Labour', 'summary_detail_type': 'prep_labour'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Weld Labour', 'summary_detail_type': 'weld_labour'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Gut Labour', 'summary_detail_type': 'gut_labour'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Paint Labour', 'summary_detail_type': 'paint_labour'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Stencil Labour', 'summary_detail_type': 'stencil_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Assembly Labour', 'summary_detail_type': 'assembly_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Labour Markup', 'summary_detail_type': 'labour_markup_cost'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Inspect Labour', 'summary_detail_type': 'inspect_labour'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Fixture Labour', 'summary_detail_type': 'fixture_labour'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Tooling Labour', 'summary_detail_type': 'tooling_labour'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Proto Labour', 'summary_detail_type': 'proto_labour'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Design Labour', 'summary_detail_type': 'design_labour'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Unit Labour', 'summary_detail_type': 'unit_labour'}))
        summary_detail_table_list.append((0, 0, {'name': 'Material Cost', 'summary_detail_type': 'material_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Material Markup', 'summary_detail_type': 'material_markup_cost'}))
        
        # summary_detail_table_list.append((0, 0, {'name': 'Manufactuing Cost', 'summary_detail_type': 'manufacturing_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Commissions', 'summary_detail_type': 'commissions'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Factory Cost', 'summary_detail_type': 'factory_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Freight Cost', 'summary_detail_type': 'freight_cost'}))
        # summary_detail_table_list.append((0, 0, {'name': 'Net Selling Price', 'summary_detail_type': 'net_selling_price'}))
        summary_detail_table_list.append((0, 0, {'name': 'Duty Cost', 'summary_detail_type': 'duty_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Brokerage Cost', 'summary_detail_type': 'brokerage_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Engineering Task Cost', 'summary_detail_type': 'engineering_task'}))
        summary_detail_table_list.append((0, 0, {'name': 'Shop Floor Task Cost', 'summary_detail_type': 'shop_floor_task'}))
        summary_detail_table_list.append((0, 0, {'name': 'Basic Selling Price', 'summary_detail_type': 'basic_selling_price'}))
        summary_detail_table_list.append((0, 0, {'name': 'Quoted Price', 'summary_detail_type': 'quoted_price'}))
        summary_detail_table_list.append((0, 0, {'name': 'Incoming Material Cost(Include Tariff)', 'summary_detail_type': 'incoming_material_cost'}))
        summary_detail_table_list.append((0, 0, {'name': 'Incoming Tariff Price', 'summary_detail_type': 'incoming_teriff_price'}))
        summary_detail_table_list.append((0, 0, {'name': 'Outgoing Tariff Price', 'summary_detail_type': 'outgoing_tariff_price'}))
        return summary_detail_table_list
    
    @api.model
    def default_get(self, default_fields):
        """
        The function sets currency configurations and summary tables lines in a Bill of Materials (BOM)
        object.
        
        :param default_fields: The parameter `default_fields` is a list of fields that are requested to
        be retrieved from the model's default values
        :return: the variable 'res', which is a dictionary containing the default values for the
        specified fields.
        """
        res = super(MRPBomInherited, self).default_get(default_fields)
        currencies = self.env['res.currency'].search([])
        currency_configurations = []
        res['allow_operation_dependencies'] = True

        for currency in currencies:
            vals = {}
            cad_labour_rate = self.env['ir.config_parameter'].sudo().get_param('edp_bom_summary.defaul_cad_labour_rate',75)

            if self.bom_details != 'engineering':
                if currency.name =='CAD':
                    vals = {
                        'currency_id':currency.id,
                        'labour_rate':cad_labour_rate,
                        'sale_rate' : currency.inverse_rate,
                        'exchange_buy_rate' :1.0000,
                    }
                    
                elif currency.name == 'USD':
                    vals = {
                        'currency_id':currency.id,
                        'labour_rate': float(cad_labour_rate)/currency.inverse_rate ,
                        'sale_rate' : currency.inverse_rate,
                        'exchange_buy_rate' :1.33,
                    }
                elif currency.name == 'MXN':
                    vals = {
                        'currency_id':currency.id,
                        'labour_rate': float(cad_labour_rate)/currency.inverse_rate,
                        'sale_rate' : currency.inverse_rate,
                        'exchange_buy_rate' :0.0,
                    }
                else:
                    vals = {
                        'currency_id':currency.id,
                        'labour_rate': 0 ,
                        'sale_rate' : currency.inverse_rate,
                        'exchange_buy_rate' :currency.rate,
                        'sale_rate' : currency.rate,
                        'exchange_buy_rate' :currency.inverse_rate,
                    }
            # vals = {
            #    'currency_id':currency.id,
            #    'labour_rate': 40 if currency.name == 'CAD' else 0,
            #    'sale_rate' : 1 if currency.name == 'CAD' else 0,
            #    'exchange_buy_rate' :0 if currency.name == 'MXN' else 1,
            # }
            currency_configurations.append((0, 0, vals))
        res['currency_configuration_ids'] = currency_configurations
        summary_adjustmnet_list = self.get_summary_adjustment_table()
        res['summary_adjustment_table_ids'] = summary_adjustmnet_list
        summary_cost_chart_list = self.get_summary_cost_chart()
        res['summary_cost_chart_ids'] = summary_cost_chart_list
        summary_detail_table_list = self.get_summary_detail_table()
        res['summary_detail_table_ids'] = summary_detail_table_list
        #sub_assemblies_list = self.get_default_sub_assembly_list()
        #res['sub_assembly_ids'] = sub_assemblies_list
        return res
    

    #total_raw_weight = fields.Float(string='Total Raw Weight', compute='compute_total_raw_weight')
    total_rack_weight = fields.Float(string='Total Rack Weight', compute='compute_total_rack_weight')
    total_prep_labour = fields.Float(string='Total Prep Labour', compute='compute_total_prep_labour')
    total_setup_time = fields.Float(string='Total Setup time', compute='compute_total_setup_time')
    total_engineering_task_hours = fields.Float(string='Total Engineering Task hour',compute='compute_total_engineering_task_hours')
    total_shop_task_hours = fields.Float(string='Total Shop Task hour',compute='compute_total_shop_task_hours') 
    
    @api.model_create_multi
    def create(self, vals_list):
        """
        This function computes various summary tables and checks constraints while creating a new BOM
        (Bill of Materials) in the MRP (Manufacturing Resource Planning) module.
        
        :param vals: The `vals` parameter is a dictionary that contains the values to be set for the
        fields of the model being created. It is used to initialize the fields of the new record
        :return: The variable "res" is being returned.
        """
        all_bom = super(MRPBomInherited, self).create(vals_list)
        
        for res in all_bom:
            adj     = res.summary_adjustment_table_ids
            chart   = res.summary_cost_chart_ids
            detail  = res.summary_detail_table_ids
            lines   = res.bom_line_ids
            cur_cfg = res.currency_configuration_ids
            
            indices = {
                'adj':    {r.adjustment_type:    r for r in adj    if r.adjustment_type},
                'chart':  {r.cost_rate_type:     r for r in chart  if r.cost_rate_type},
                'detail': {r.summary_detail_type: r for r in detail if r.summary_detail_type},
                'cur':    {cfg.currency_id.name: cfg for cfg in cur_cfg if cfg.currency_id},
            }
            # res.summary_adjustment_table_ids.compute_run_time_weld(res.summary_cost_chart_ids, res.bom_line_ids)
            # res.summary_adjustment_table_ids.compute_paint_labour(res.bom_line_ids)
            # res.summary_adjustment_table_ids.compute_inspect_labour(res.bom_line_ids)
            # res.summary_adjustment_table_ids.compute_compute_fixture_labour(res.bom_line_ids)
            # res.summary_cost_chart_ids.compute_us_labour_rate(res.currency_configuration_ids)
            # res.summary_cost_chart_ids.compute_mxn_labour_rate(res.currency_configuration_ids)
            res.update_sale_order_line_qty()
            res.summary_cost_chart_ids.compute_tare_weight(res.bom_line_ids,indices)
            res.summary_cost_chart_ids.compute_max_weight_per_truck(indices)
            res.summary_cost_chart_ids.compute_actual_freight(indices)
            res.summary_cost_chart_ids.compute_die_cut_cost(res.bom_line_ids,indices)
            res.summary_cost_chart_ids.compute_incoming_terrif_per(res.bom_line_ids,indices)
            res.summary_cost_chart_ids.compute_inbound_freight(res.bom_line_ids, res.currency_id, res.currency_configuration_ids,indices)
            res.summary_detail_table_ids.compute_prep_labour(res, res.summary_cost_chart_ids,indices)
            
            # res.summary_detail_table_ids.compute_weld_labour(res.summary_adjustment_table_ids)
            # res.summary_detail_table_ids.compute_gut_labour(res)
            # res.summary_detail_table_ids.compute_paint_labour(res)
            # res.summary_detail_table_ids.compute_stencil_labour(res)
            res.summary_detail_table_ids.compute_assembly_labour(res,indices)
            res.update_sale_order_line_hours()
            # res.summary_detail_table_ids.compute_inspect_labour(res)
            # res.summary_detail_table_ids.compute_fixture_labour(res)
            # res.summary_detail_table_ids.compute_tooling_labour(res)
            # res.summary_detail_table_ids.compute_proto_labour(res)
            # res.summary_detail_table_ids.compute_design_labour(res)
            # res.summary_detail_table_ids.compute_unit_labour(res)
            res.summary_detail_table_ids.compute_material_cost(res,indices)
            res.summary_detail_table_ids.compute_material_markup_cost(res,indices)
            res.summary_detail_table_ids.compute_labour_markup_cost(res,indices)
            
            # res.summary_detail_table_ids.compute_manufacturing_cost(res)
            res.summary_detail_table_ids.compute_commissions(res,indices)
            # res.summary_detail_table_ids.compute_factory_cost(res)
            res.summary_detail_table_ids.compute_freight_cost(res,indices)
            # res.summary_detail_table_ids.compute_net_selling_price(res)
            res.summary_detail_table_ids.compute_duty_cost(res,indices)
            res.summary_detail_table_ids.compute_brokerage_cost(res,indices)
            # res.checkBomLines()
            res.summary_detail_table_ids.compute_engineering_task_price(res,indices)
            res.summary_detail_table_ids.compute_shop_floor_task_price(res,indices)
            res.summary_detail_table_ids.compute_basic_selling_price(res,indices)
            res.summary_detail_table_ids.compute_incoming_teriff_price(res,indices)
            res.summary_detail_table_ids.compute_quoted_price(res,indices)
            res.summary_detail_table_ids.compute_outgoing_tariff_price(res,indices)
            res.update_sale_order_price_unit()
            res.check_and_update_iso_material_id()
            # res.compute_engineering_shop_floor_tasks_id()
            res.check_and_update_liquid_ids()
        return all_bom

    def write(self, vals):
        """
        The function `write` updates various fields in the `MRPBomInherited` model based on the provided
        `vals` dictionary.
        
        :param vals: The "vals" parameter is a dictionary that contains the values to be updated in the
        record. It is used to update the fields of the record with the new values provided
        :return: The variable "res" is being returned.
        """
        res = super(MRPBomInherited, self).write(vals)
        for rec in self:
            if 'summary_detail_table_ids' in vals:
                quoted_price = vals['summary_detail_table_ids'][-1]
                if quoted_price[2]:
                    update_quoted_price = rec.summary_cost_chart_ids.filtered(lambda cc:cc.cost_rate_type =='update_quoted_price')
                    if update_quoted_price:
                        update_quoted_price.is_enable = False

            if 'currency_configuration_ids' in vals:
                rec.bom_line_ids._onchange_currency_id()

            adj     = rec.summary_adjustment_table_ids
            chart   = rec.summary_cost_chart_ids
            detail  = rec.summary_detail_table_ids
            lines   = rec.bom_line_ids
            cur_cfg = rec.currency_configuration_ids
            
            indices = {
                'adj':    {r.adjustment_type:    r for r in adj    if r.adjustment_type},
                'chart':  {r.cost_rate_type:     r for r in chart  if r.cost_rate_type},
                'detail': {r.summary_detail_type: r for r in detail if r.summary_detail_type},
                'cur':    {cfg.currency_id.name: cfg for cfg in cur_cfg if cfg.currency_id},
            }

            rec.update_sale_order_line_qty()
            # rec.summary_adjustment_table_ids.compute_run_time_weld(rec.summary_cost_chart_ids, rec.bom_line_ids)
            # rec.summary_adjustment_table_ids.compute_paint_labour(rec.bom_line_ids)
            # rec.summary_adjustment_table_ids.compute_inspect_labour(rec.bom_line_ids)
            # rec.summary_adjustment_table_ids.compute_compute_fixture_labour(rec.bom_line_ids)
            # rec.summary_cost_chart_ids.compute_us_labour_rate(rec.currency_configuration_ids)
            # rec.summary_cost_chart_ids.compute_mxn_labour_rate(rec.currency_configuration_ids)
            rec.summary_cost_chart_ids.compute_tare_weight(rec.bom_line_ids,indices)
            rec.summary_cost_chart_ids.compute_max_weight_per_truck(indices)
            rec.summary_cost_chart_ids.compute_actual_freight(indices)
            rec.summary_cost_chart_ids.compute_die_cut_cost(rec.bom_line_ids,indices)
            rec.summary_cost_chart_ids.compute_incoming_terrif_per(rec.bom_line_ids,indices)
            rec.summary_cost_chart_ids.compute_inbound_freight(rec.bom_line_ids,rec.currency_id, rec.currency_configuration_ids,indices)
            rec.summary_detail_table_ids.compute_prep_labour(rec, rec.summary_cost_chart_ids,indices)
            # rec.summary_detail_table_ids.compute_weld_labour(rec.summary_adjustment_table_ids)
            # rec.summary_detail_table_ids.compute_paint_labour(rec)
            # rec.summary_detail_table_ids.compute_stencil_labour(rec)
            rec.summary_detail_table_ids.compute_assembly_labour(rec,indices)
            rec.update_sale_order_line_hours()
            # rec.summary_detail_table_ids.compute_inspect_labour(rec)
            # rec.summary_detail_table_ids.compute_fixture_labour(rec)
            # rec.summary_detail_table_ids.compute_tooling_labour(rec)
            # rec.summary_detail_table_ids.compute_proto_labour(rec)
            # rec.summary_detail_table_ids.compute_design_labour(rec)
            # rec.summary_detail_table_ids.compute_unit_labour(rec)
            rec.summary_detail_table_ids.compute_material_cost(rec,indices)
            rec.summary_detail_table_ids.compute_material_markup_cost(rec,indices)
            rec.summary_detail_table_ids.compute_labour_markup_cost(rec,indices)
            
            # rec.summary_detail_table_ids.compute_manufacturing_cost(rec)
            rec.summary_detail_table_ids.compute_commissions(rec,indices)
            # rec.summary_detail_table_ids.compute_factory_cost(rec)
            rec.summary_detail_table_ids.compute_freight_cost(rec,indices)
            # rec.summary_detail_table_ids.compute_net_selling_price(rec)
            rec.summary_detail_table_ids.compute_duty_cost(rec,indices)
            rec.summary_detail_table_ids.compute_brokerage_cost(rec,indices)
            rec.summary_detail_table_ids.compute_engineering_task_price(rec,indices)
            rec.summary_detail_table_ids.compute_shop_floor_task_price(rec,indices)
            rec.summary_detail_table_ids.compute_basic_selling_price(rec,indices)          
            rec.summary_detail_table_ids.compute_quoted_price(rec,indices)
            rec.summary_detail_table_ids.compute_incoming_teriff_price(rec,indices)   
            rec.summary_detail_table_ids.compute_outgoing_tariff_price(rec,indices)
            rec.update_sale_order_price_unit()

            if 'bom_line_ids' in vals:
                rec.check_and_update_iso_material_id()
                # rec.compute_engineering_shop_floor_tasks_id()
                rec.check_and_update_liquid_ids()

            material_cost = rec.summary_detail_table_ids.filtered(lambda sdid: sdid.summary_detail_type == 'material_cost')


            cad_cost = material_cost.cad_cost

            if float(cad_cost) == 0.0 and rec.code and rec.bom_line_ids:
                raise ValidationError(_("Material Cost can't be zero !"))

        return res