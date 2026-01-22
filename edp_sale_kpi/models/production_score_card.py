from odoo import models, fields, api
from datetime import datetime,date,timedelta
import pytz
import math
from dateutil.relativedelta import relativedelta



class ProductionScorecard(models.Model):
    _name = 'prodcution.score.card'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Production Score Card'
    
    name = fields.Char(string="Name",compute="_compute_name", store=True,tracking=True)
    start_date = fields.Date(string='Start Date', default=lambda self: self._default_start_date(),tracking=True)
    end_date = fields.Date(string='End Date', default=lambda self: self._default_end_date(),tracking=True)
    production_manager_id = fields.Many2one('res.users', 'Production Manager',tracking=True)
    turn_over_target = fields.Float(string="Turnover(%)",tracking=True)
    absenteeism_rate_target = fields.Float(string="Absenteeism Rate(%)",tracking=True)
    shipping_efficency_target = fields.Float(string="Shipping Efficiency(%)",tracking=True)
    quality_target = fields.Float(string="Quality Target(%)",tracking=True)
    ontime_production_target = fields.Float(string="On time Production Delivery(%)",tracking=True)
    shop_supply_save_target_per_employee = fields.Float(string="Shop Supply Save Target/Employee(%)",default=0.0,store=True,tracking=True)
    
    last_month_shop_supply_amount = fields.Float(string="Last Month Shop Supply")
    current_month_shop_supply_amount = fields.Float(string="Current Month Shop Supply")
    
    last_month_shop_supply_amount_per_emp = fields.Float(string="Last Month Shop Supply/Employee")
    current_month_shop_supply_amount_per_emp = fields.Float(string="Current Month Shop Supply/Employee")
    
    shop_supply_saving_percent = fields.Float("Saving from Last year%", digits=(16, 2))
    shop_supply_saving_html = fields.Html("Saving Shop Supply(%)", compute="_compute_shop_supply_saving_html", sanitize=False)
   
    active_employee = fields.Integer(string='Active Shop Employee')
    waterjet_total_hours = fields.Float("waterjet Workcenter (Hr)", digits=(16, 2))
    polyurethane_total_hours = fields.Float("Polyurethane Workcenter (Hr)", digits=(16, 2))


    score_card_line_ids = fields.One2many('production.score.card.line','score_card_id',string="Production Scorecard line")
    
    @api.depends('shop_supply_saving_percent')
    def _compute_shop_supply_saving_html(self):
        for rec in self:
            percent = rec.shop_supply_saving_percent
            formatted = f"{percent:.2f}%"
            color = "green" if percent >= rec.shop_supply_save_target_per_employee else "red"
            rec.shop_supply_saving_html = f'<span style="color:{color}; font-weight:bold;">{formatted}</span>'
    
    @api.depends('start_date', 'end_date' )
    def _compute_name(self):
        for rec in self:
            if rec.start_date and rec.end_date:
                date_part = f"{rec.start_date} to {rec.end_date}"
                rec.name = f"Production SC - {date_part}"
                    
            else:
                rec.name = "Production SC"

    @api.model
    def _default_start_date(self):
        today = date.today()
        start = today - timedelta(days=today.weekday())  # Monday
        return start

    @api.model
    def _default_end_date(self):
        today = date.today()
        end = today + timedelta(days=(6 - today.weekday()))  # Sunday
        return end
    
    def get_delivered_qty_by_job_week(self, job, week_start, week_end):
        StockPicking = self.env['stock.picking']

        pickings = StockPicking.search([
            ('job_id', '=', job.id),
            ('state', '=', 'done'),
            ('date_done', '>=', week_start),
            ('date_done', '<=', week_end),
        ])

        total_delivered_qty = sum(picking.delivered_qty for picking in pickings)
        return total_delivered_qty


    def view_report(self):
        # Remove existing lines
        self.score_card_line_ids.unlink()
        
        
        polyurethane_domain = [
            ('workcenter_id', '=', 5),
            ('is_planned', '=', True),
            ('job_order_id', '!=', False),('state', 'not in', ('done', 'cancel')),('job_order_id.state', 'not in', ('done', 'cancel'))
        ]
        waterjet_domain = [
            ('workcenter_id', '=', 2),
            ('is_planned', '=', True),
            ('job_order_id', '!=', False),('state', 'not in', ('done', 'cancel')),('job_order_id.state', 'not in', ('done', 'cancel'))
        ]

        # fetch workorders
        workorders_polyurethane = self.env["mrp.workorder"].search(polyurethane_domain)
        workorders_waterjet = self.env["mrp.workorder"].search(waterjet_domain)

        # sum duration_expected (usually stored in minutes)
        total_minutes_polyurethane = sum(workorders_polyurethane.mapped("duration_expected"))
        total_minutes_waterjet = sum(workorders_waterjet.mapped("duration_expected"))
        print("total_minutes_polyurethane:", total_minutes_polyurethane)
        print("total_minutes_waterjet:", total_minutes_waterjet)

        # convert to hours
        self.polyurethane_total_hours = total_minutes_polyurethane / 60.0
        self.waterjet_total_hours = total_minutes_waterjet / 60.0
        
        print("polyurethane_total_hours:", self.polyurethane_total_hours)
        print("waterjet_total_hours:", self.waterjet_total_hours)

        # Generate lines for every Monday
        start_date = self.start_date
        end_date = self.end_date
        
        account_codes = ['71160', '71162']
        accounts = self.env['account.account'].search([('code', 'in', account_codes)])
        if not accounts:
            return

            # Get current month range
        today = end_date  # typically end of the week selected
        current_month_start = date(today.year, today.month, 1)
        next_month_start = current_month_start + relativedelta(months=1)
        current_month_end = next_month_start - relativedelta(days=1)

            # Get previous month range
        previous_month_start = current_month_start - relativedelta(months=1)
        previous_month_end = current_month_start - relativedelta(days=1)

        def _get_total(from_date, to_date):
                lines = self.env['account.move.line'].search([
                    ('account_id', 'in', accounts.ids),
                    ('date', '>=', from_date),
                    ('date', '<=', to_date),
                    ('move_id.state', '=', 'posted'),
                ])
                return sum(lines.mapped('balance'))

            # 1. Get spend totals
        current_month_total = _get_total(current_month_start, current_month_end)
        previous_month_total = _get_total(previous_month_start, previous_month_end)
        depts = ['Administration', 'Engineering', 'Program Manager']  # adjust as needed

        
        # Step 2: Count active shop floor employees
        
        dept_ids = self.env['hr.department'].search([('name', 'in', depts)]).ids
        active_employees = self.env['hr.employee'].search_count([
            ('department_id', 'not in', dept_ids),  # Make sure this domain matches your tagging
            ('active', '=', True),
        ])
        
        print('active_employees',active_employees)

        # Prevent division by zero
        current_per_employee = current_month_total / active_employees if active_employees else 0
        previous_per_employee = previous_month_total / active_employees if active_employees else 0

        # Step 3: Calculate % saving
        if previous_per_employee:
            shop_supply_save_percent = ((previous_per_employee - current_per_employee) / previous_per_employee) * 100
        else:
            shop_supply_save_percent = 0


            # 4. Set values
        self.shop_supply_saving_percent = shop_supply_save_percent
        self.last_month_shop_supply_amount = previous_month_total
        self.current_month_shop_supply_amount = current_month_total    
        
        self.last_month_shop_supply_amount_per_emp  = previous_per_employee
        self.current_month_shop_supply_amount_per_emp  = current_per_employee
        self.active_employee  = active_employees
        
   
        

        # Ensure the start_date is a Monday
        while start_date.weekday() != 0:  # 0 is Monday
            start_date += timedelta(days=1)

        # Generate lines for every Monday within the date range
        current_date = start_date
        lines = []
        while current_date <= end_date:
            week_start = current_date
            week_end = week_start + timedelta(days=6)
            
            # Turnover rate Calcualtion
            
            employees_left = self.env['hr.employee'].search_count([
                ('departure_date', '>=',week_start),
                ('departure_date', '<=', week_end),
                ('active', '=', False),
                
            ])
            
            active_employees = self.env['hr.employee'].search([
                ('create_date', '<=', week_end),
                '|',
                ('departure_date', '=', False),
                ('departure_date', '>=', week_start),
            ])
            
            turnover_rate = (employees_left / len(active_employees)) * 100 if active_employees else 0
            
            
            # Absent Rate calculation
            
            
            # Step 1: Get employees who PUNCHED IN during the week
            punched_employee_ids = self.env['hr.attendance'].search([
                ('check_in', '>=', week_start),
                ('check_in', '<=', week_end),
            ]).mapped('employee_id.id')
            
            punched_employees = self.env['hr.employee'].browse(punched_employee_ids)
            num_employees = len(punched_employees)

            # Step 2: Total scheduled hours = employees * 40 (standard hours)
            total_scheduled_hours = num_employees * 40.0

            # Step 3: Get validated Sick Leaves during the week
            sick_leaves = self.env['hr.leave'].search([
                # ('employee_id', 'in', punched_employee_ids),
                ('state', '=', 'validate'),
                ('request_date_from', '<=', week_end),
                ('request_date_to', '>=', week_start),
                ('holiday_status_id', '=', 2),
            ])

            # Step 4: Total Sick Leave hours = leave records * 8 hours per request
            sick_leave_hours = sum(sick_leaves.mapped('number_of_days')) * 8.0

            # Step 5: Compute absenteeism rate
            absenteeism_rate = 0.0
            if total_scheduled_hours > 0:
                absenteeism_rate = (sick_leave_hours / total_scheduled_hours) * 100.0
                if absenteeism_rate > 0 :
                    absenteeism_rate = 1 - absenteeism_rate
            
        

            goal_turnover = 0
            if self.turn_over_target > 0 :
                goal_turnover = (self.turn_over_target - turnover_rate) / self.turn_over_target * 100
                
                
            # Shipping Efficency
                
                
            result_shipping_eff = self.compute_shipping_efficiency(week_start,week_end)
            
            total_shipped_qty = sum(data['shipped_qty'] for data in result_shipping_eff.values())
            total_estimated_hours = sum(data['estimated_hours_used'] for data in result_shipping_eff.values())
            total_actual_worked_hours = sum(data['actual_hours_worked'] for data in result_shipping_eff.values())
            total_actual_reported_qty = sum(data.get('actual_reported_qty', 0.0) for data in result_shipping_eff.values())
            
            
            
            
           
            if total_actual_worked_hours > 0:
                    shipping_efficency =  round(total_estimated_hours / total_actual_worked_hours * 100.0, 2)
            else:
                    shipping_efficency = 0.0
                    
                    
           
            # Fetch built quantity reports for the given week
            quality_built_qty = self.env['built.qty.report'].search([
                ('create_date', '>=', week_start),
                ('create_date', '<=', week_end),
            ])

            # Initialize accumulators
            total_built_qty_hour = 0.00000
            total_scrap_qty_hour = 0.00000
            total_built_qty = 0.0
            total_scrap_qty = 0.0
            scrap_percent = 0.0

            # Loop through each built report
            for built in quality_built_qty:
                mrp_order = built.production_id
                workorders = mrp_order.workorder_ids

                # Calculate total production hours (assuming duration is in minutes)
                total_hours = sum(w.duration_expected for w in workorders) / 60.0
                total_quantity = sum(w.qty_produced for w in workorders)

             

                if total_quantity > 0.0 :
                    unit_qty_hour = total_hours / total_quantity

                    total_built_qty += built.built_qty
                    total_scrap_qty += built.scrap_qty

                    total_built_qty_hour += unit_qty_hour * built.built_qty
                    total_scrap_qty_hour += unit_qty_hour * built.scrap_qty

                  


            # Calculate scrap percentage
            if total_built_qty_hour > 0:
                scrap_percent = (total_scrap_qty_hour / total_built_qty_hour) * 100
                
                
             # on Time Production Delivery       
            pickings_ontime = self.env['stock.picking'].search([
                    ('state', '=', 'done'),
                    ('date_done', '>=', week_start),
                    ('date_done', '<=', week_end),
                    ('job_order_id', '!=', False),
                    ('picking_type_id.code', '=', 'outgoing'),
                ])
            
            ontime = 0
            
            for picking in pickings_ontime:
                ship_date = picking.date_done.date()
                job = picking.job_order_id
                due_dt = job.sale_order_id.commitment_date or job.sale_order_id.due_date
                due_date = due_dt.date() if isinstance(due_dt, datetime) else due_dt

                if ship_date <= due_date:
                    ontime += 1

            percent_ontime = round(100 * ontime / len(pickings_ontime), 2) if pickings_ontime else 0
            
            
            
                        
            
            
           
            
            
            
               
            
                
            
        
        
       
        

                    

         

                    
              

            lines.append((0, 0, {
                'week_no': current_date,
                'week_end': week_end,
                'turnover_rate': turnover_rate,
                'employee_left':employees_left,
                'employee_count':len(active_employees),
                'absenteeism_rate': absenteeism_rate,
                'shipped_qty': total_shipped_qty,
                'actual_reported_qty': total_actual_reported_qty,
                'estimated_hours_used': total_estimated_hours,
                'actual_worked_hours': total_actual_worked_hours,
                'shipping_efficency': shipping_efficency,
                'scrap_percent':scrap_percent,
                'total_produced_qty':total_built_qty,
                'total_scrap_qty':total_scrap_qty,
                'total_scrap_hours':total_scrap_qty_hour,
                'total_built_hours':total_built_qty_hour,
                'total_shipments':len(pickings_ontime),
                'total_on_time_shipments':ontime,
                'total_on_time_shipments_per':percent_ontime,

               

                'sc_turnover_rate': goal_turnover,
                'sc_absenteeism_rate': self.absenteeism_rate_target,
                'sc_shipping_efficency_target': self.shipping_efficency_target,
                
          
            }))

            current_date += timedelta(days=7)
            
        lines.sort(key=lambda line: line[2]['week_no'], reverse=True)

        self.update({'score_card_line_ids': lines})
        
        
   
        
            
        
        
    def compute_shipping_efficiency(self, week_start, week_end):
            Picking = self.env['stock.picking']
            Productivity = self.env['mrp.workcenter.productivity']
            result = {}

            # STEP 1: Get shipped quantities by job
            pickings = Picking.search([
                ('state', '=', 'done'),
                ('date_done', '>=', week_start),
                ('date_done', '<=', week_end),
                ('picking_type_id.code', '=', 'outgoing'),
                ('job_order_id', '!=', False),
            ])

            for picking in pickings:
                job = picking.job_order_id
                if job.id not in result:
                    result[job.id] = {
                        'job': job,
                        'shipped_qty': 0.0,
                        'actual_reported_qty':0.0,
                        'estimated_hours_used': 0.0,
                        'actual_hours_worked': 0.0,
                        'efficiency': 0.0
                    }

                for move in picking.move_ids:
                    result[job.id]['shipped_qty'] += move.quantity
                    
           

            # STEP 2: Calculate estimated hours for shipped qty
            for job_id, data in result.items():
                job = data['job']
                estimated_total_hours = job.sale_order_id.get_total_hours()
                planned_qty = sum(line.product_uom_qty for line in job.sale_order_id.order_line) or 1.0  # avoid divide-by-zero
                shipped_qty = data['shipped_qty']

                est_hours_per_unit = estimated_total_hours / planned_qty
                data['estimated_hours_used'] = est_hours_per_unit * shipped_qty

            # STEP 3: Get actual hours worked from mrp.workcenter.productivity
            logs = Productivity.search([
                ('date_start', '>=', week_start),
                ('date_end', '<=', week_end),
                ('workorder_id.production_id.job_order_id', '!=', False),
            ])

            for log in logs:
                job = log.workorder_id.production_id.job_order_id
                duration = (log.duration or 0.0) / 60.0  # Convert minutes to hours
                
                if job.id not in result:
                    result[job.id] = {
                        'job': job,
                        'shipped_qty': 0.0,
                        'estimated_hours_used': 0.0,
                        'actual_hours_worked': 0.0,
                        'efficiency': 0.0
                    }

                result[job.id]['actual_hours_worked'] += duration

            # STEP 4: Calculate efficiency
            for job_id, data in result.items():
                est = data['estimated_hours_used']
                actual = data['actual_hours_worked']
                source_mos = job.mrp_production_ids.filtered(lambda m: m.is_source and m.state == 'done' and m.date_finished.date() and week_start <= m.date_finished.date() <= week_end)
                total_qty = sum(mo.qty_produced for mo in source_mos)
                data['actual_reported_qty'] = total_qty
                if actual > 0:
                    data['efficiency'] = round(est / actual * 100.0, 2)
                else:
                    data['efficiency'] = 0.0
                    
                    

            return result
    
        

        
        

    



class ProductionScoreCardLine(models.Model):
    _name = 'production.score.card.line'
    _description = 'Production Score Card Line'


    week_no = fields.Date(string="Week")
    week_end = fields.Date(string="Week End")
    formatted_date = fields.Char(string="Formatted Date", compute="_compute_formatted_date")
    employee_left = fields.Integer(string='Left Employee')
    employee_count = fields.Integer(string='Active Employee')
    absenteeism_rate = fields.Float(string="Absenteeism Rate",digits=(16, 4))
    
    
    
   

    
    turnover_rate = fields.Float(string="Turnover(%)")
    shipped_qty = fields.Float(string="Shipped Qty")
    actual_reported_qty = fields.Float(string="Produced Qty")
    estimated_hours_used = fields.Float(string="Shipped Estimated hours")
    actual_worked_hours = fields.Float(string="Actual worked hour")
    shipping_efficency = fields.Float(string="Shipping Efficency")
    total_produced_qty = fields.Float(string="Produced Qty")
    total_scrap_qty = fields.Float(string="Scrap Qty")
    total_scrap_hours = fields.Float(string="Total Scrap Hours")
    total_built_hours = fields.Float(string="Total built Hours")
    scrap_percent = fields.Float(string="Scrap(%)")
    total_shipments = fields.Float(string="Total Shipment")
    total_on_time_shipments = fields.Float(string="Ontime Shipment")
    total_on_time_shipments_per = fields.Float(string="Ontime Shipment(%)")

   
    score_card_id = fields.Many2one('prodcution.score.card',string="Score Card")


    sc_turnover_rate = fields.Float(string="SC Turn Over Rate")
    sc_absenteeism_rate = fields.Float(string="SC Absenteeism Rate")
    sc_shipping_efficency_target = fields.Float(string="Shipping efficency target(%)")
   

    @api.depends('week_no')
    def _compute_formatted_date(self):
        for record in self:
            if record.week_no:
                formatted_date = record.week_no.strftime("%d %b")
                record.formatted_date = formatted_date
            else:
                record.formatted_date = ""
                
    def action_open_shipping(self):
        for rec in self:
            rec._flush()  # Force writing to DB
            record = self.env['production.score.card.line'].browse(rec.id)

            pickings = self.env['stock.picking'].search([
                    ('state', '=', 'done'),
                    ('date_done', '>=', record.week_no),
                    ('date_done', '<=', record.week_end),
                    ('picking_type_id.code', '=', 'outgoing'),
                    ('job_order_id', '!=', False),
                ])
           

            if not pickings:
                raise UserError("No Shipping Found")
            
            return {
            'domain': [('id', 'in', pickings.ids)],
            'name': 'Delivery',
            'view_mode': 'list,form',
            'res_model': 'stock.picking',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'context': {
                    'group_by': 'job_order_id',
                }
        }

    



    
    