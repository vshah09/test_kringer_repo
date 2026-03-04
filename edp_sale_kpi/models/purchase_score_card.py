from odoo import models, fields, api
from datetime import datetime,date,timedelta
import pytz
import math
import ast
from odoo.exceptions import UserError


class PurchaseScorecard(models.Model):
    _name = 'purchase.score.card'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Purchase Score Card'
    
    name = fields.Char(string="Name",default="Score Card",tracking=True)
    start_date = fields.Date(string='Start Date', default=lambda self: self._default_start_date(),tracking=True)
    end_date = fields.Date(string='End Date', default=lambda self: self._default_end_date(),tracking=True)
    user_id = fields.Many2one('res.users', 'Purchaser',tracking=True)
   

    target_purchasing_days = fields.Float(string="Target Purchasing days",tracking=True)
    target_savings_on_cost = fields.Float(string="Target Savings on Cost",tracking=True)
    
    score_card_line_ids = fields.One2many('purchase.score.card.line','score_card_id',string="Score Card Line")
    # yearly_shop_supply_save_target = fields.Float(string="Shop Supply Save Target/Year",default=5.0,store=True)
    
    # last_year_shop_supply_amount = fields.Float(string="Last Year Shop Supply")
    # current_year_shop_supply_amount = fields.Float(string="Current Year Shop Supply")
    
    # shop_supply_saving_percent = fields.Float("Saving from Last year%", digits=(16, 2))
    # shop_supply_saving_html = fields.Html("Saving Shop Supply(%)", compute="_compute_shop_supply_saving_html", sanitize=False)
    
    
    # @api.depends('shop_supply_saving_percent')
    # def _compute_shop_supply_saving_html(self):
    #     for rec in self:
    #         percent = rec.shop_supply_saving_percent
    #         formatted = f"{percent:.2f}%"
    #         color = "green" if percent >= rec.yearly_shop_supply_save_target else "red"
    #         rec.shop_supply_saving_html = f'<span style="color:{color}; font-weight:bold;">{formatted}</span>'
    
    
    

    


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

       
    
    def view_report(self):
        # Remove existing lines
        self.score_card_line_ids.unlink()     
        # Generate lines for every Monday
        start_date = self.start_date
        end_date = self.end_date

        # Ensure the start_date is a Monday
        while start_date.weekday() != 0:  # 0 is Monday
            start_date += timedelta(days=1)

        # Generate lines for every Monday within the date range
        current_date = start_date
        
        lines = []
        while current_date <= end_date:
            week_start = current_date
            week_end = week_start + timedelta(days=6) 
            
            week_start_dt = fields.Datetime.from_string(week_start)
            week_end_dt = fields.Datetime.from_string(week_end)
            
            
            Job = self.env['job.order']
            Tracking = self.env['mail.tracking.value']

            job_purchasing_days = {}
            jobs_with_purchasing = set()

            # Search confirmed jobs that have releases
            all_jobs = Job.search([('create_date', '>=', week_start),
                ('create_date', '<=', week_end)])

            for job in all_jobs:
                job_had_purchasing_this_week = False
                total_days_in_purchasing = 0

                unique_purchasing_business_dates = set()
                for release in job.release_order_ids:
                    # --- Get enter message (Purchasing)
                    enter_msg = Tracking.search([
                        ('field_id.name', '=', 'state'),
                        ('field_id.model_id.model', '=', 'release.order'),
                        ('new_value_char', '=', 'Purchasing'),
                        ('mail_message_id.author_id.name','=',self.user_id.name),
                        ('mail_message_id.res_id', '=', release.id),
                    ] , limit=1)

                    # --- Get exit message (leaving Purchasing)
                    exit_msg = Tracking.search([
                        ('field_id.name', '=', 'state'),
                        ('field_id.model_id.model', '=', 'release.order'),
                        ('old_value_char', '=', 'Purchasing'),
                        ('new_value_char', '=', 'Manufacturing'),
                        ('mail_message_id.author_id.name','=',self.user_id.name),
                        ('mail_message_id.res_id', '=', release.id),
                    ], limit=1)

                    # Establish purchase state start/end
                    purchase_start = enter_msg.mail_message_id.date if enter_msg else None
                    purchase_end = exit_msg.mail_message_id.date if exit_msg else None

                    if purchase_start:
                        if not purchase_end:
                            purchase_end = fields.Datetime.now()

                        # Check if release was in Purchasing during the week
                        if purchase_start <= week_end_dt and purchase_end >= week_start_dt:
                            job_had_purchasing_this_week = True

                        # Count total days in Purchasing
                        # delta_days = (purchase_end - purchase_start).days   
                        # 
                        def business_days(start_date, end_date):
                            delta = end_date - start_date
                            count = 0
                            for i in range(delta.days):
                                day = start_date + timedelta(days=i)
                                if day.weekday() < 5:  # Monday=0, Sunday=6
                                    count += 1
                                    current_day = (start_date + timedelta(days=i)).date()
                                    unique_purchasing_business_dates.add(current_day)
                            return count
                        
                        business_days(purchase_start, purchase_end)
                        # total_days_in_purchasing += max(delta_days, 0)  # Avoid negatives
                
                total_days_in_purchasing += len(unique_purchasing_business_dates)

                if job_had_purchasing_this_week:
                    jobs_with_purchasing.add(job.id)

                # Save job purchasing days if any
                if total_days_in_purchasing > 0:
                    # Determine job status based on any release still in "purchasing"
                    is_still_purchasing = any(r.state == 'purchasing' for r in job.release_order_ids)
                    job_status = 'Purchasing' if is_still_purchasing else 'Not Purchasing'

                    job_purchasing_days[job.name] = {
                        'total_days': total_days_in_purchasing,
                        'status': job_status,
                    }
                    
                job_count_in_purchasing_week = sum(1 for data in job_purchasing_days.values() if data['status'] == 'Purchasing')

                total_purchasing_days = sum(data['total_days'] for data in job_purchasing_days.values())
                job_count_with_days = len(job_purchasing_days)
                average_days = total_purchasing_days / job_count_with_days if job_count_with_days else 0.0
                
                
            jobs_Done = self.env['job.costing'].search([
                ('create_date', '>=', week_start),
                ('create_date', '<=', week_end),
                
            ]) 
            
            print("jobs_Done job costing",jobs_Done)
            
            
            total_est = total_act = total_rev = 0.0
            for job in jobs_Done:
                job.update_details()
                est = sum(job.job_costing_line_ids.mapped('estimated_material_cost'))
                act = sum(job.job_costing_line_ids.mapped('actual_material_cost'))
                rev = est - act
                
                total_est += est
                total_act += act
                total_rev += rev

           
            
            
           
             

            goal_purchasing_days = 0
            if self.target_purchasing_days > 0 :
                goal_purchasing_days = (self.target_purchasing_days - average_days) / self.target_purchasing_days * 100
                
            cost_efficiency = 100-((total_act / total_est * 100) if total_est else 0.0)
            
            goal_saving_on_costing = 0
            if self.target_savings_on_cost > 0 :
                goal_saving_on_costing = (self.target_savings_on_cost - cost_efficiency) / self.target_savings_on_cost * 100
                
                
            # account_codes = ['71160', '71162']
            # accounts = self.env['account.account'].search([('code', 'in', account_codes)])
            # if not accounts:
            #     return

            # date_from = week_start
            # date_to = week_end
            # today = week_end # usually end of the week selected
            # current_year = today.year
            # current_ytd_from = date(current_year, 1, 1)
            # current_ytd_to = date.today()
            # year_start = fields.Date.to_date(f"{date_from.year - 1}-01-01")
            # year_end = fields.Date.to_date(f"{date_from.year - 1}-12-31")
            # last_year_from = date_from.replace(year=date_from.year - 1)
            # last_year_to = date_to.replace(year=date_to.year - 1)

            # def _get_total(from_date, to_date):
                
                
            #     lines = self.env['account.move.line'].search([
            #         ('account_id', 'in', accounts.ids),
            #         ('date', '>=', from_date),
            #         ('date', '<=', to_date),
            #         ('move_id.state', '=', 'posted'),
            #     ])
                
                
                
                
                
            #     return sum(lines.mapped('balance'))

            # # 1. Last year's full spend
            # last_year_total = _get_total(year_start, year_end)
            

            # # 2. Manager-defined savings target %
            # percent = self.yearly_shop_supply_save_target or 0.0

            # # 3. Target spend for year and per week
            # yearly_target = last_year_total * (1 - (percent / 100))
            # weekly_target = yearly_target / 52

            # # 4. Actual spend this week
            # current_week_total = _get_total(date_from, date_to)
            # last_week_total = _get_total(last_year_from, last_year_to)
            
            # if last_week_total:
            #     shop_supply_weekly_saving_percent = ((last_week_total - current_week_total) / last_week_total) * 100
            # else:
            #     shop_supply_weekly_saving_percent = 0
            

            # # 5. Difference
            # diff_vs_target = weekly_target - current_week_total
            # actual_ytd = _get_total(current_ytd_from, current_ytd_to)
            # if last_year_total:
            #     self.shop_supply_saving_percent = ((last_year_total - actual_ytd) / last_year_total) * 100
            # else:
            #     self.shop_supply_saving_percent = 0
            
            
            # self.last_year_shop_supply_amount = last_year_total
            # self.current_year_shop_supply_amount = actual_ytd
        


            lines.append((0, 0, {
                'week_no': current_date,
                'week_end': week_end,
                'total_purchasing_job_count': job_count_in_purchasing_week,
                'total_purchasing_days':total_purchasing_days,
                'average_days':average_days,
                'total_estimated':total_est,
                'total_actual':total_act,
                'total_revenue':total_rev,
                'sc_purchasing_days': goal_purchasing_days,
                'sc_saving_on_costing': goal_saving_on_costing,
                'job_purchasing_days':job_purchasing_days,
                # 'cuurent_year_week_shop_supply_amount': current_week_total,
                # 'last_year_week_shop_supply_amount':last_week_total,
                # 'weekly_shop_supply_savings_percent': shop_supply_weekly_saving_percent,

            }))

            current_date += timedelta(days=7)
            
            
        lines.sort(key=lambda line: line[2]['week_no'], reverse=True)

        self.update({'score_card_line_ids': lines})
        
        

    



class PurchaseScorecardline(models.Model):
    _name = 'purchase.score.card.line'
    _description = 'Purchase Score Card Line'


    week_no = fields.Date(string="Week")
    week_end = fields.Date(string="Week End")
    formatted_date = fields.Char(string="Formatted Date", compute="_compute_formatted_date")
    total_purchasing_job_count = fields.Float(string="Job in Purchasing(No.)") 
    total_purchasing_days = fields.Float(string="Job in purchasing(Days)") 
    average_days = fields.Float(string="Average(Days)")
    job_purchasing_days = fields.Char(string="Job Order")
    total_estimated = fields.Float(string='Estimated Material Cost')
    total_actual = fields.Float(string='Actual Material Cost')
    total_revenue = fields.Float(string='Revenue')
    cost_efficiency = fields.Float(string='Cost Savings (%)', compute='_compute_percentages')
    revenue_efficiency = fields.Float(string='Revenue % on Actual', compute='_compute_percentages')
    
    
    
    score_card_id = fields.Many2one('purchase.score.card',string="Score Card")


    sc_saving_on_costing = fields.Float(string="Saving on Costing")
    sc_purchasing_days = fields.Float(string="Target purchasing days")
    # cuurent_year_week_shop_supply_amount = fields.Float(string='Shop Supply Current year week ')
    # last_year_week_shop_supply_amount = fields.Float(string='Shop Supply Last year week')
    # weekly_shop_supply_savings_percent = fields.Float(string="inner")
    # weekly_shop_supply_saving_html = fields.Html("Saving Shop Supply(%)", compute="_compute_saving_html", sanitize=False)
    
    
    
    @api.depends('total_estimated', 'total_actual', 'total_revenue')
    def _compute_percentages(self):
        for rec in self:
            cost_efficiency = (rec.total_actual / rec.total_estimated * 100) if rec.total_estimated else 0.0
            rec.cost_efficiency =  100 - cost_efficiency
            rec.revenue_efficiency = (rec.total_revenue / rec.total_actual * 100) if rec.total_actual else 0.0
  

    @api.depends('week_no')
    def _compute_formatted_date(self):
        for record in self:
            if record.week_no:
                formatted_date = record.week_no.strftime("%d %b")
                record.formatted_date = formatted_date
            else:
                record.formatted_date = ""
                
                
    job_purchasing_html = fields.Html(string='Job Order', compute='_compute_job_purchasing_html')
    
    # @api.depends('weekly_shop_supply_savings_percent')
    # def _compute_saving_html(self):
    #     for line in self:
    #         val = line.weekly_shop_supply_savings_percent
    #         color = 'green' if val >= 0 else 'red'
    #         line.weekly_shop_supply_saving_html = f'<span style="color:{color}; font-weight:bold;">{val:.2f}%</span>'
    
    
    @api.depends('job_purchasing_days')
    def _compute_job_purchasing_html(self):
        for rec in self:
            try:
                # Safely parse the string into a dictionary
                job_data = ast.literal_eval(rec.job_purchasing_days or '{}')
            except Exception as e:
                job_data = {}
                print("Failed to parse job_purchasing_days: %s", e)

            html = '<div style="display: flex; flex-wrap: wrap; gap: 5px;">'
            
            for job, data in job_data.items():
                days = data.get('total_days', 0)
                status = data.get('status', 'Not Purchasing')

                # Use different color if still in Purchasing
                bg_color = '#d1f7c4' if status == 'Purchasing' else '#f0f0f0'

                html += f'''
                    <div style="
                        background-color: {bg_color};
                        padding: 5px 5px;
                        border-radius: 5px;
                        min-width: 80px;
                        text-align: center;
                        box-shadow: 1px 1px 3px #ccc;
                    ">
                        <strong>{job}</strong><br/>
                        <span>{days} days</span><br/>
                    </div>
                '''
            
            html += '</div>'
            rec.job_purchasing_html = html
    
    
    def action_open_job_costings(self):
        for rec in self:
            rec._flush()  # Force writing to DB

            # Re-browse the record to get proper relational fields loaded
            record = self.env['purchase.score.card.line'].browse(rec.id)
            jobs_Done = record.env['job.costing'].search([
                ('create_date', '>=', record.week_no),
                ('create_date', '<=', record.week_end),
              
            ]) 

            job_ids = jobs_Done.ids

            if not job_ids:
                raise UserError("No Job Costing records found.")

            return {
                'type': 'ir.actions.act_window',
                'name': 'Job Costings',
                'res_model': 'job.costing',
                'view_mode': 'list,form',
                'domain': [('id', 'in', job_ids)],
                'target': 'current',
            }


    
    