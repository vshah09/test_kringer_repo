from odoo import models, fields, api
from datetime import datetime,date,timedelta
import pytz
import math


class SaleScorecard(models.Model):
    _name = 'sale.score.card'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Sale Score Card'
    
    
    name = fields.Char(string="Name",default="Score Card",tracking=True)
    start_date = fields.Date(string='Start Date', default=lambda self: self._default_start_date(),tracking=True)
    end_date = fields.Date(string='End Date', default=lambda self: self._default_end_date(),tracking=True)
    programmer_id = fields.Many2one('res.users', 'Programmer Id',tracking=True)

    hours_week = fields.Float(string="Total/Week Quote(Hrs)",tracking=True)
    hours_week_sales = fields.Float(string="Total/Week Sales(Hrs)",tracking=True)
    hours_week_cad = fields.Float(string="CAD/Week Quote(Hrs)",tracking=True)
    hours_week_cad_sales = fields.Float(string="CAD/Week Sales(Hrs)",tracking=True)
    hours_week_us = fields.Float(string="USD/Week Quote(Hrs) ",tracking=True)
    hours_week_us_sales = fields.Float(string="USD/Week Sales(Hrs) ",tracking=True)
    target_quote_count = fields.Float(string="Quotes(No.)",tracking=True)
    target_sales_count = fields.Float(string="Sales(No.)",tracking=True)
    score_card_line_ids = fields.One2many('sale.score.card.line','score_card_id',string="Score Card Line")
    new_customer_quotes_hours = fields.Float(string="New Customer Quote(Hrs)",tracking=True)
    new_customer_quotes_count = fields.Float(string="New Customer Quote(No.)",tracking=True)
    new_customer_sales_hours = fields.Float(string="New Customer Sales(Hrs)",tracking=True)
    new_customer_sales_count = fields.Float(string="New Customer Sales(No.)",tracking=True)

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
            


            date_range_orders_with_job = self.env['sale.order'].search([
                ('programer_id', '=', self.programmer_id.id),
                ('job_order_id.create_date', '>=', week_start),
                ('job_order_id.create_date', '<=', week_end),
                ('job_order_id', '!=', False)
                
            ])
            print("date_range_orders_with_job",date_range_orders_with_job)
            
            
            
            date_range_orders_quote = self.env['sale.order'].search([
                ('programer_id', '=', self.programmer_id.id),
                ('create_date', '>=', week_start),
                ('create_date', '<=', week_end),
                ('job_order_id', '=', False)
                
            ])
            
            

            hours_week_job = 0
            hours_week_quote = 0
            cad_hours = 0
            cad_hours_quote = 0
            us_hours = 0
            us_hours_quote = 0

            for order in date_range_orders_with_job:
                print(order.get_total_hours())
                hours_week_job += order.get_total_hours()
            for order in date_range_orders_quote:
                hours_week_quote += order.get_total_hours()
                
            cad_currency = self.env['res.currency'].search([('name', '=', 'CAD')], limit=1)
            usd_currency = self.env['res.currency'].search([('name', '=', 'USD')], limit=1)

            cad_orders_with_job = self.env['sale.order'].search([
                ('programer_id', '=', self.programmer_id.id),
                ('job_order_id.create_date', '>=', week_start),
                ('job_order_id.create_date', '<=', week_end),
                ('currency_id', '=', cad_currency.id),
                ('job_order_id', '!=', False)
            ])
            cad_orders_with_quote = self.env['sale.order'].search([
                ('programer_id', '=', self.programmer_id.id),
                ('create_date', '>=', week_start),
                ('create_date', '<=', week_end),
                ('currency_id', '=', cad_currency.id),
                ('job_order_id', '=', False)
            ])
            for order in cad_orders_with_job:
                cad_hours += order.get_total_hours()
            for order in cad_orders_with_quote:
                cad_hours_quote += order.get_total_hours()
                
                

            usd_orders_with_job = self.env['sale.order'].search([
                ('programer_id', '=', self.programmer_id.id),
                ('job_order_id.create_date', '>=', week_start),
                ('job_order_id.create_date', '<=', week_end),
                ('currency_id', '=', usd_currency.id),
                ('job_order_id', '!=', False)
            ])
            
            usd_orders_with_quote = self.env['sale.order'].search([
                ('programer_id', '=', self.programmer_id.id),
                ('create_date', '>=', week_start),
                ('create_date', '<=', week_end),
                ('currency_id', '=', usd_currency.id),
                ('job_order_id', '=', False)
            ])
            for order in usd_orders_with_job:
                us_hours += order.get_total_hours()
            for order in usd_orders_with_quote:
                us_hours_quote += order.get_total_hours()
                
        

           
            total_quotes = len(date_range_orders_quote)
            total_Job = len(date_range_orders_with_job)
            domain = [
                ('programer_id', '=', self.programmer_id.id),
                ('create_date', '>=', week_start),
                ('create_date', '<=', week_end),
                ('job_order_id', '=', False)
            ]
            week_quotes = self.env['sale.order'].search(domain)
            
            domain_job = [
                ('programer_id', '=', self.programmer_id.id),
                ('job_order_id.create_date', '>=', week_start),
                ('job_order_id.create_date', '<=', week_end),
                ('job_order_id', '!=', False)
            ]
            week_quotes = self.env['sale.order'].search(domain)
            week_job = self.env['sale.order'].search(domain_job)

            # Step 2: Get all previous (before this week) quotes (no job_order)
            prev_domain = [
                
                ('create_date', '<', week_start),
                ('partner_id', 'in', week_quotes.mapped('partner_id').ids),
            ]
            prev_domain_job = [
                
                ('job_order_id.create_date', '<', week_start),
                ('partner_id', 'in', week_job.mapped('partner_id').ids),
            ]
            previous_quotes = self.env['sale.order'].search(prev_domain)
            previous_partner_ids = set(previous_quotes.mapped('partner_id').ids)
            
            previous_job = self.env['sale.order'].search(prev_domain_job)
            previous_partner_ids_job = set(previous_job.mapped('partner_id').ids)

            # Step 3: Filter only those week_quotes whose partner is not in previous_partner_ids
            new_cust_quote_list_ids = week_quotes.filtered(lambda q: q.partner_id.id not in previous_partner_ids)
            new_cust_total_hours_quoted = sum(record.get_total_hours() for record in new_cust_quote_list_ids)
            new_cust_total_count_quoted = len(new_cust_quote_list_ids)
            
           
            
            
            
            new_cust_job_list_ids = week_job.filtered(lambda q: q.partner_id.id not in previous_partner_ids_job)
            new_customer_sales_hours = sum(record.get_total_hours() for record in new_cust_job_list_ids)
            new_customer_sales_count = len(new_cust_job_list_ids)
            
            
          

           

            goal_hours_week = 0
            if self.hours_week > 0 :
                goal_hours_week = (self.hours_week - hours_week_quote) / self.hours_week * 100
                
            
                
            goal_hours_week_sales = 0
            if self.hours_week_sales > 0 :
                goal_hours_week_sales = (self.hours_week_sales - hours_week_job) / self.hours_week_sales * 100
                
           

            goal_hours_week_cad = 0
            if self.hours_week_cad > 0 :
                goal_hours_week_cad = (self.hours_week_cad - cad_hours_quote) / self.hours_week_cad * 100
                
            goal_hours_week_cad_sales = 0
            if self.hours_week_cad_sales > 0 :
                goal_hours_week_cad_sales = (self.hours_week_cad_sales - cad_hours) / self.hours_week_cad_sales * 100


            goal_hours_week_us = 0
            if self.hours_week_us > 0 :
                goal_hours_week_us = (self.hours_week_us - us_hours_quote) / self.hours_week_us * 100
                
            goal_hours_week_us_sales = 0
            if self.hours_week_us_sales > 0 :
                goal_hours_week_us_sales = (self.hours_week_us_sales - us_hours) / self.hours_week_us_sales * 100

           

            goal_quotes_count = 0
            if self.target_quote_count > 0 :
                goal_quotes_count = (self.target_quote_count - total_quotes) / self.target_quote_count * 100
                
            goal_sales_count = 0
            if self.target_sales_count > 0 :
                goal_sales_count = (self.target_sales_count - total_Job) / self.target_sales_count * 100
                
                
            

        
            
            
            goal_new_customer_quotes_hours = 0
            if self.new_customer_quotes_hours > 0 :
                goal_new_customer_quotes_hours = (self.new_customer_quotes_hours - new_cust_total_hours_quoted) / self.new_customer_quotes_hours * 100
                
                
            goal_new_customer_sales_hours = 0
            if self.new_customer_sales_hours > 0 :
                goal_new_customer_sales_hours = (self.new_customer_sales_hours - new_customer_sales_hours) / self.new_customer_sales_hours * 100
                
            goal_new_customer_quotes_count = 0
            if self.new_customer_quotes_count > 0 :
                goal_new_customer_quotes_count = (self.new_customer_quotes_count - new_cust_total_count_quoted) / self.new_customer_quotes_count * 100
                
            goal_new_customer_sales_count = 0
            if self.new_customer_sales_count > 0 :
                goal_new_customer_sales_count = (self.new_customer_sales_count - new_customer_sales_count) / self.new_customer_sales_count * 100

           

            lines.append((0, 0, {
                'week_no': current_date,
                'week_end': week_end,
                'hours_week': hours_week_job,
                'hours_week_quote': hours_week_quote,
                'hours_week_cad': cad_hours,
                'hours_week_cad_Quote': cad_hours_quote,
                'hours_week_us': us_hours,
                'hours_week_us_quote': us_hours_quote,
                'total_quote_count': total_quotes,
                'total_sales_count': total_Job,
                'new_customer_quotes_hours': new_cust_total_hours_quoted,
                'new_customer_quotes_count': new_cust_total_count_quoted,
                'new_customer_sales_hours': new_customer_sales_hours,
                'new_customer_sales_count':new_customer_sales_count,

                'sc_hours_week': goal_hours_week,
                'sc_hours_week_cad': goal_hours_week_cad,
                'sc_hours_week_us': goal_hours_week_us,
                'sc_total_quotes':goal_quotes_count,
                'sc_new_customer_quotes_hours': goal_new_customer_quotes_hours,
                'sc_new_customer_quotes_count': goal_new_customer_quotes_count,
                
                
                'sc_hours_week_sales': goal_hours_week_sales,
                'sc_hours_week_cad_sales': goal_hours_week_cad_sales,
                'sc_hours_week_us_sales': goal_hours_week_us_sales,
                'sc_total_sales':goal_sales_count,
                'sc_new_customer_sales_hours': goal_new_customer_sales_hours,
                'sc_new_customer_sales_count': goal_new_customer_sales_count,
                
             

            }))

            current_date += timedelta(days=7)
            
        lines.sort(key=lambda line: line[2]['week_no'], reverse=True)

        self.update({'score_card_line_ids': lines})
        
        

    



class SaleScorecardLine(models.Model):
    _name = 'sale.score.card.line'
    _description = 'Sale Score Card Line'


    week_no = fields.Date(string="Week")
    week_end = fields.Date(string="Week End")
    formatted_date = fields.Char(string="Formatted Date", compute="_compute_formatted_date")
    total_quote_count = fields.Float(string="Total Quotes(No.)") 
    total_sales_count = fields.Float(string="Total Sales(No.)") 

    
    hours_week = fields.Float(string="Total(Sales)/Week(Hrs)")
    hours_week_quote = fields.Float(string="Total(Quote)/Week(Hrs)")
    hours_week_cad = fields.Float(string="CAD-Sales(Hrs)")
    hours_week_cad_Quote = fields.Float(string="CAD-Quote(Hrs)")
    hours_week_us = fields.Float(string="USD-Sales(Hrs)")
    hours_week_us_quote = fields.Float(string="USD-Quote(Hrs)")
    score_card_id = fields.Many2one('sale.score.card',string="Score Card")
    new_customer_quotes_hours = fields.Float(string="New Customer Quote(Hrs)")
    new_customer_quotes_count = fields.Float(string="New Customer Quote(NO.)")
    new_customer_sales_hours = fields.Float(string="New Customer Sales(Hrs)")
    new_customer_sales_count = fields.Float(string="New Customer Sales(NO.)")


    sc_hours_week = fields.Float(string="Hours Per Week (Total)")
    sc_hours_week_cad = fields.Float(string="Hours Per Week (Total) CAD")
    sc_hours_week_us = fields.Float(string="Hours Per Week (Total) US")
    sc_total_quotes = fields.Float(string="Total Quotes")
    sc_new_customer_quotes_hours = fields.Float(string="New Customer Sales(Hrs)")
    sc_new_customer_quotes_count = fields.Float(string="New Customer Sales(No.)")
    
    
    sc_hours_week_sales = fields.Float(string="Hours Per Week (Total)")
    sc_hours_week_cad_sales = fields.Float(string="Hours Per Week (Total) CAD")
    sc_hours_week_us_sales = fields.Float(string="Hours Per Week (Total) US")
    sc_total_sales = fields.Float(string="Total Quotes")
    sc_new_customer_sales_hours = fields.Float(string="New Customer Sales(Hrs)")
    sc_new_customer_sales_count = fields.Float(string="New Customer Sales(No.)")

    @api.depends('week_no')
    def _compute_formatted_date(self):
        for record in self:
            if record.week_no:
                formatted_date = record.week_no.strftime("%d %b")
                record.formatted_date = formatted_date
            else:
                record.formatted_date = ""
    



    
    