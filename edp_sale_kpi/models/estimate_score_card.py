from odoo import models, fields, api
from datetime import datetime,date,timedelta
import pytz
import math


class Qscorencard(models.Model):
    _name = 'score.card'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Estimate Score Card'
    
    name = fields.Char(string="Name",default="Score Card")
    start_date = fields.Date(string='Start Date', default=lambda self: self._default_start_date(),tracking=True)
    end_date = fields.Date(string='End Date', default=lambda self: self._default_end_date(),tracking=True)
    estimator_id = fields.Many2one('res.users', 'Estimator',tracking=True)

    hours_week = fields.Float(string="Total Per Week (Hrs)",tracking=True)
    hours_week_cad = fields.Float(string="CAD Per Week (Hrs)",tracking=True)
    hours_week_us = fields.Float(string="USD Per Week (Hrs)",tracking=True)
   
    quotes_submitted_on_time = fields.Float(string="Quotes On Time %",tracking=True)
    year_average_hit_rate = fields.Float(string="Average Hit Rate (Quotes to JO#)",tracking=True)
    quotes_hours = fields.Float(string="Quoted Hours")
    new_customer_quotes_hours = fields.Float(string="New Customer Quote(Hrs)",tracking=True)
    new_customer_quotes_count = fields.Float(string="New Customer Quote(No.)",tracking=True)
    score_card_line_ids = fields.One2many('score.card.line','score_card_id',string="Score Card Line")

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
    
    
    def _compute_hit_rate(self,week_end):
        today = date.today()
        start_of_year = date(today.year, 1, 1)
        
        quotes = self.env['sale.order'].search([
                ('user_id', '=', self.estimator_id.id),
                ('create_date', '>=', start_of_year),
                ('create_date', '<=', week_end),
                ('partner_id.name','not ilike','Essex Weld Solutions')
                
            ])
        total_quotes = len(quotes)
        total_quotes_with_job_order = quotes.filtered(lambda q: q.job_order_id)
        hit_rate = (len(total_quotes_with_job_order) / total_quotes * 100) if total_quotes else 0
        
        return hit_rate
        
       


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
           


            date_range_orders = self.env['sale.order'].search([
                ('user_id', '=', self.estimator_id.id),
                ('create_date', '>=', week_start),
                ('create_date', '<=', week_end)
            ])

            hours_week = 0
            cad_hours = 0
            us_hours = 0

            for order in date_range_orders:
                hours_week += order.get_total_hours()
                
            cad_currency = self.env['res.currency'].search([('name', '=', 'CAD')], limit=1)
            usd_currency = self.env['res.currency'].search([('name', '=', 'USD')], limit=1)

            cad_orders = self.env['sale.order'].search([
                ('user_id', '=', self.estimator_id.id),
                ('create_date', '>=', week_start),
                ('create_date', '<=', week_end),
                ('currency_id', '=', cad_currency.id)
            ])
            for order in cad_orders:
                cad_hours += order.get_total_hours()

            usd_orders = self.env['sale.order'].search([
                ('user_id', '=', self.estimator_id.id),
                ('create_date', '>=', week_start),
                ('create_date', '<=', week_end),
                ('currency_id', '=', usd_currency.id)
            ])
            for order in usd_orders:
                us_hours += order.get_total_hours()
                
            


            domain = [('due_date', '!=', False),('user_id', '=', self.estimator_id.id)]
            total_due_quotes_domain = [('due_date', '!=', False),('user_id', '=', self.estimator_id.id)]
        
            if week_start:
                domain.append(('create_date', '>=', fields.Date.to_string(week_start)))
                total_due_quotes_domain.append(('due_date', '>=', fields.Date.to_string(week_start)))
            if week_end:
                domain.append(('create_date', '<=', fields.Date.to_string(week_end)))
                total_due_quotes_domain.append(('due_date', '<=', fields.Date.to_string(week_end)))

            total_quotes = self.env['sale.order'].search(domain)
            print(domain)
            print(total_quotes)

            total_due_quotes = self.env['sale.order'].search(total_due_quotes_domain)
            print(total_due_quotes_domain)
            print(total_due_quotes)
            
            # domain.append(('job_order_id', '=', False))
            total_quotes_without_job = self.env['sale.order'].search(domain)
            
            prev_domain = [
               
                ('create_date', '<', week_start),
                ('partner_id', 'in', total_quotes.mapped('partner_id').ids),
            ]
            previous_quotes = self.env['sale.order'].search(prev_domain)
            previous_partner_ids = set(previous_quotes.mapped('partner_id').ids)
            
            new_cust_quote_list_ids = total_quotes_without_job.filtered(lambda q: q.partner_id.id not in previous_partner_ids)

            
            
          


            new_cust_total_hours_quoted = sum(record.get_total_hours() for record in new_cust_quote_list_ids)
            new_cust_total_count_quoted = len(new_cust_quote_list_ids)



            # def is_on_time(quote):
            #     if quote.quote_sent_date and quote.due_date:
            #         submit_date = quote.quote_sent_date  # already a date

            #         return quote.due_date >= submit_date
            #     return False

            # total_quotes_on_time = total_quotes.filtered(is_on_time)

            def is_on_time(quote):
                if quote.quote_sent_date :
                    submit_date = quote.quote_sent_date  # already a date
                elif quote.job_order_id and quote.job_order_id.create_date:
                    submit_date = quote.job_order_id.create_date.date()  # Convert to date
                else:
                    return False  # No submit date available, consider it not on time
                    
                if quote.due_date and submit_date:
                    return quote.due_date >= submit_date
                return False

            total_quotes_on_time = total_due_quotes.filtered(is_on_time)
            total_quotes_with_job_order = total_quotes.filtered(lambda q: q.job_order_id)
            total_quotes_submitted = total_quotes.filtered(lambda q: q.state == 'sent')

            number_of_wo = len(total_quotes_with_job_order)
            quotes_submitted = len(total_quotes)
            percentage_quote_submmited_on_time = 0
            percentage_not_submmited_on_time = 0
            
            if quotes_submitted > 0:
                percentage_quote_submmited_on_time = (len(total_quotes_on_time) / len(total_due_quotes)) * 100
                not_submit = len(total_due_quotes) - len(total_quotes_on_time)
                percentage_not_submmited_on_time = (not_submit / quotes_submitted) * 100
            else:
                percentage_quote_submmited_on_time = 0
            
            total_quotes = len(total_quotes)
            year_average_hit_rate = self._compute_hit_rate(week_end)
            # if total_quotes > 0 :
            #     year_average_hit_rate= (number_of_wo / total_quotes) * 100

            goal_hours_week = 0
            if self.hours_week > 0 :
                goal_hours_week = (self.hours_week - hours_week) / self.hours_week * 100

            goal_hours_week_cad = 0
            if self.hours_week_cad > 0 :
                goal_hours_week_cad = (self.hours_week_cad - cad_hours) / self.hours_week_cad * 100


            goal_hours_week_us = 0
            if self.hours_week_us > 0 :
                goal_hours_week_us = (self.hours_week_us - us_hours) / self.hours_week_us * 100

           

            goal_quotes_submitted_on_time = 0
            if self.quotes_submitted_on_time > 0 :
                goal_quotes_submitted_on_time = (self.quotes_submitted_on_time - percentage_quote_submmited_on_time) / self.quotes_submitted_on_time * 100

            goal_year_average_hit_rate = 0
            if self.year_average_hit_rate > 0 :
                goal_year_average_hit_rate = (self.year_average_hit_rate - year_average_hit_rate) / self.year_average_hit_rate * 100

           

            goal_new_customer_quotes_hours = 0
            if self.new_customer_quotes_hours > 0 :
                goal_new_customer_quotes_hours = (self.new_customer_quotes_hours - new_cust_total_hours_quoted) / self.new_customer_quotes_hours * 100
                
            goal_new_customer_quotes_count = 0
            if self.new_customer_quotes_count > 0 :
                goal_new_customer_quotes_count = (self.new_customer_quotes_count - new_cust_total_count_quoted) / self.new_customer_quotes_count * 100

           
            
            




            lines.append((0, 0, {
                'week_no': current_date,
                'week_end': week_end,
                'hours_week': hours_week,
                'hours_week_cad': cad_hours,
                'hours_week_us': us_hours,
                'quotes_submitted_on_time': percentage_quote_submmited_on_time,
                'quote_submited_ontime_count': len(total_quotes_on_time),
                'all_quote_submited_count': quotes_submitted,
                'total_due_quotes_count': len(total_due_quotes),
                'year_average_hit_rate': year_average_hit_rate,
                'new_customer_quotes_hours': new_cust_total_hours_quoted,
                'new_customer_quotes_count':new_cust_total_count_quoted,

                'sc_hours_week': goal_hours_week,
                'sc_hours_week_cad': goal_hours_week_cad,
                'sc_hours_week_us': goal_hours_week_us,
                'sc_quotes_submitted_on_time': goal_quotes_submitted_on_time,
                'sc_year_average_hit_rate': goal_year_average_hit_rate,
                'sc_new_customer_quotes_hours': goal_new_customer_quotes_hours,
                'sc_new_customer_quotes_count': goal_new_customer_quotes_count,

            }))

            current_date += timedelta(days=7)
            
        lines.sort(key=lambda line: line[2]['week_no'], reverse=True)

        self.update({'score_card_line_ids': lines})
        
        

    



class EstimateScoreCardLine(models.Model):
    _name = 'score.card.line'
    _description = 'Estimate Score Card Line'


    week_no = fields.Date(string="Week")
    week_end = fields.Date(string="Week End")
    formatted_date = fields.Char(string="Formatted Date", compute="_compute_formatted_date")
    quote_submited_ontime_count = fields.Float(string="Quote On-Time(NO.)") 
    all_quote_submited_count = fields.Float(string="Total Quotes(NO.)") 
    total_due_quotes_count = fields.Float(string="Total Due Quotes(NO.)")

    hours_week = fields.Float(string="Total/Week(Hrs)")
    hours_week_cad = fields.Float(string="CAD(Hrs)")
    hours_week_us = fields.Float(string="US(Hrs)")
    quotes_submitted_on_time = fields.Float(string="Quotes On Time (%)")
    year_average_hit_rate = fields.Float(string="Avg Hit Rate(Quotes to JO#)")
    quotes_hours = fields.Float(string="Quoted Hours")
    new_customer_quotes_hours = fields.Float(string="New Customer Quote(Hrs)")
    new_customer_quotes_count = fields.Float(string="New Customer Quote(NO.)")
    score_card_id = fields.Many2one('score.card',string="Score Card")


    sc_hours_week = fields.Float(string="Hours Per Week (Total)")
    sc_hours_week_cad = fields.Float(string="Hours Per Week (Total) CAD")
    sc_hours_week_us = fields.Float(string="Hours Per Week (Total) US")
    sc_quotes_submitted_on_time = fields.Float(string="Quotes Submitted On Time")
    sc_year_average_hit_rate = fields.Float(string="Year Average Hit Rate (Quotes to JO#)")
    sc_quotes_hours = fields.Float(string="Quoted Hours")
    sc_new_customer_quotes_hours = fields.Float(string="New Customer Quote(Hrs)")
    sc_new_customer_quotes_count = fields.Float(string="New Customer Quote(No.)")


    @api.depends('week_no')
    def _compute_formatted_date(self):
        for record in self:
            if record.week_no:
                formatted_date = record.week_no.strftime("%d %b")
                record.formatted_date = formatted_date
            else:
                record.formatted_date = ""
    



    
    