# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta

class eos_data(models.Model):
    _name = 'eos.data'

    employee_id = fields.Many2one('hr.employee',string="Employee")
    
    week_start_date = fields.Date(string='Week Start')
    kpi_value    =   fields.Float(string='KPI Value')
    kpi_name     =   fields.Text("KPI Name",required=1)
    kpi_grid_name=   fields.Text("KPI Grid Name")
    target_value =   fields.Float(string="Goal")
    goal_display   =   fields.Text("Goal",compute='_get_goal_display_name',store=True)

    eos_task_id     =   fields.Many2one('project.task',string="EOS Task")
    goal_success    =   fields.Boolean("Goal Success",compute='_compute_goal_success')

    goal_oriented_rule = fields.Selection(
        [('outside_min_max', 'Outside min and max'), ('inside_min_max', 'Inside min and max'),
         ('greater_equal_goal', 'Greater than or equal to goal'),
         ('greater_goal', 'Greater Than Goal'), ('equal_goal', 'Equal to goal'), ('less_goal', 'Less than goal'),
         ('less_equal_goal', 'Less than or equal to goal')], string='Goal Oriented Rule',required="1",default='equal_goal')
    unit = fields.Selection(
        [('currency', 'Currency'), ('percenatge', 'Percentage'), ('number', 'Number'), ('yes_no', 'Yes/No'),
         ('time', 'Time')], string='Unit',default='number')
    goal_float = fields.Float("Goal")
    goal_yes_no = fields.Selection([('yes', 'Yes'), ('no', 'No')], string="Goal")
    goal_min = fields.Float("Goal Min")
    goal_max = fields.Float("Goal Max")
    currency_id = fields.Many2one('res.currency', 'Currency')
    description = fields.Html(string="Description")
    

    @api.model
    def create(self, vals):
        if not vals.get('week_start_date'):
            today = datetime.today()
            days_since_sunday = (today.weekday() + 1) % 7 # Sunday is 6, so +1 makes Sunday = 0
            last_sunday = today - timedelta(days=days_since_sunday)
            vals['week_start_date'] = last_sunday

        return super().create(vals)
    
    @api.depends('kpi_value')
    def _compute_goal_success(self):
        for rec in self:
            goal_success = False
            if rec.goal_oriented_rule == 'less_equal_goal' and rec.kpi_value <= rec.goal_float:
                goal_success = True
            elif rec.goal_oriented_rule == 'greater_equal_goal' and rec.kpi_value >= rec.goal_float:
                goal_success = True
            elif rec.goal_oriented_rule == 'greater_goal' and rec.kpi_value > rec.goal_float:
                goal_success = True
            elif rec.goal_oriented_rule == 'less_goal' and rec.kpi_value < rec.goal_float:
                goal_success = True
            elif rec.goal_oriented_rule == 'equal_goal' and rec.kpi_value == rec.goal_float:
                goal_success = True
            elif rec.goal_oriented_rule == 'outside_min_max' and rec.kpi_value <= rec.goal_min and rec.kpi_value >= rec.goal_max:
                goal_success = True
            elif rec.goal_oriented_rule == 'inside_min_max' and rec.kpi_value >= rec.goal_min and rec.kpi_value <= rec.goal_max:
                goal_success = True
            elif rec.unit == 'yes_no':
                if (rec.goal_yes_no == 'yes' and rec.kpi_value == '1') or (rec.goal_yes_no == 'no' and rec.kpi_value == '0'):
                    goal_success = True                
            else:
                goal_success = False
            
            rec.goal_success = goal_success
    
    @api.depends('unit','goal_oriented_rule','goal_yes_no','currency_id','goal_min','goal_max','goal_float')
    def _get_goal_display_name(self):
        for rec in self:
            rec.goal_display = rec.format_goal()

    @api.model
    def grid_update_cell(self, domain, measure_field_name, value):
        # Search for existing records
        records = self.search(domain)
        if records:
            records.write({measure_field_name: records.kpi_value + value})
        else:
            # Build vals for creation
            vals = {}

            # Parse domain to extract field values
            for condition in domain:
                if isinstance(condition, (list, tuple)) and len(condition) == 3:
                    field, operator, val = condition
                    if operator == "=":
                        vals[field] = val

            # Handle the date range: pick the >= date as week_start_date
            week_start = None
            for condition in domain:
                if isinstance(condition, (list, tuple)) and len(condition) == 3:
                    field, operator, val = condition
                    if field == "week_start_date" and operator == ">=":
                        week_start = val

            if week_start:
                vals["week_start_date"] = week_start

            # Add the measure field value
            vals[measure_field_name] = value

            # Validate required fields
            required_fields = ["employee_id", "week_start_date", "kpi_name"]
            missing = [f for f in required_fields if not vals.get(f)]
            if missing:
                raise ValueError(f"Cannot create record: missing fields {missing}")

            self.create(vals)

    def view_notification(self,title,message):
        message = _(""+message)
        return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'message': message,
                        'type': 'success',
                        'sticky': False,
                        'next': {'type': 'ir.actions.act_window_close'},
                    }
                }           

    def action_create_rock(self):        
        for rec in self:
            task_vals = {
                'name': rec.kpi_name,
                'project_id': rec.eos_task_id.project_id.id,
                'user_ids': [(6, 0, [rec.employee_id.user_id.id])],                
                'date_deadline': rec.eos_task_id.date_deadline,
                'eos_task_type':'1',
                'parent_id': rec.eos_task_id.id,
            }
            rec.env['project.task'].create(task_vals)        
            return self.view_notification('Rock Created','Rock Created Successfully!')                   
        return
    
    def action_create_to_do(self):        
        for rec in self:
            task_vals = {
                'name': rec.kpi_name,
                'project_id': rec.eos_task_id.project_id.id,
                'user_ids': [(6, 0, [self.employee_id.user_id.id])],                
                'date_deadline': rec.eos_task_id.date_deadline,
                'eos_task_type':'2',
                'parent_id': rec.eos_task_id.id,
            }
            rec.env['project.task'].create(task_vals)            
            return self.view_notification('To-Do Created','To-Do Created Successfully!')                   
        return
    
    def action_create_issues(self):        
        for rec in self:
            task_vals = {
                'name': rec.kpi_name,
                'project_id': rec.eos_task_id.project_id.id,
                'user_ids': self.employee_id.user_id,
                'date_deadline': rec.eos_task_id.date_deadline,
                'eos_task_type':'3',
                'parent_id': rec.eos_task_id.id,
            }
            rec.env['project.task'].create(task_vals)            
            return self.view_notification('Issue Created','Issue Created Successfully!')                   
        
        return
    
    def format_goal(self):
        unit_symbol = ''
        
        goal_float = self.goal_float
        if self.unit == 'currency':
            if self.currency_id:
                unit_symbol = self.currency_id.symbol
        elif self.unit == 'percenatge':
            unit_symbol = '%'
            goal_float = goal_float * 100
        elif self.unit == 'number':
            unit_symbol = ''
        elif self.unit == 'time':
            unit_symbol = 'hrs'
        elif self.unit == 'yes_no':
            return f"{self.goal_yes_no}"

        if self.goal_oriented_rule == 'less_equal_goal':
            return f"<= {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'greater_equal_goal':
            return f">= {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'greater_goal':
            return f"> {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'less_goal':
            return f"< {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'equal_goal':
            return f"= {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'outside_min_max':
            return f"<= {self.goal_min} and >= {self.goal_max}{unit_symbol}"

        elif self.goal_oriented_rule == 'inside_min_max':
            return f">= {self.goal_min} and <= {self.goal_max}{unit_symbol}"

        else:
            return f"{goal_float}{unit_symbol}"


class eos_data_template(models.Model):
    _name = 'eos.data.template'

    employee_id  = fields.Many2one('hr.employee',string="Employee",required=1)        
    kpi_name     =   fields.Text("KPI Name",required=1)            
    target_value =   fields.Float(string="Target Value")    
    eos_meeting_template_id = fields.Many2one('eos.meeting.template',string="Meeting Template")
    goal_display   =   fields.Text("Goal",compute='_get_goal_display_name',store=True)

    goal_oriented_rule = fields.Selection(
        [('outside_min_max', 'Outside min and max'), ('inside_min_max', 'Inside min and max'),
         ('greater_equal_goal', 'Greater than or equal to goal'),
         ('greater_goal', 'Greater Than Goal'), ('equal_goal', 'Equal to goal'), ('less_goal', 'Less than goal'),
         ('less_equal_goal', 'Less than or equal to goal')], string='Goal Oriented Rule',default='equal_goal')
    unit = fields.Selection(
        [('currency', 'Currency'), ('percenatge', 'Percentage'), ('number', 'Number'), ('yes_no', 'Yes/No'),
         ('time', 'Time')], string='Unit',default='number')
    goal_float = fields.Float("Goal")
    goal_yes_no = fields.Selection([('yes', 'Yes'), ('no', 'No')], string="Goal")
    goal_min = fields.Float("Goal Min")
    goal_max = fields.Float("Goal Max")
    currency_id = fields.Many2one('res.currency', 'Currency')
    description = fields.Html(string="Description")

    @api.depends('unit','goal_oriented_rule','goal_yes_no','currency_id','goal_min','goal_max','goal_float')
    def _get_goal_display_name(self):
        for rec in self:
            rec.goal_display = rec.format_goal()

    def format_goal(self):
        unit_symbol = ''
        goal_float = self.goal_float
        if self.unit == 'currency':
            if self.currency_id:
                unit_symbol = self.currency_id.symbol
        elif self.unit == 'percenatge':
            unit_symbol = '%'
            goal_float = goal_float * 100
        elif self.unit == 'number':
            unit_symbol = ''
        elif self.unit == 'time':
            unit_symbol = 'hrs'
        elif self.unit == 'yes_no':
            return f"{self.goal_yes_no}"

        if self.goal_oriented_rule == 'less_equal_goal':
            return f"<= {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'greater_equal_goal':
            return f">= {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'greater_goal':
            return f"> {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'less_goal':
            return f"< {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'equal_goal':
            return f"= {goal_float}{unit_symbol}"

        elif self.goal_oriented_rule == 'outside_min_max':
            return f"<= {self.goal_min} and >= {self.goal_max}{unit_symbol}"

        elif self.goal_oriented_rule == 'inside_min_max':
            return f">= {self.goal_min} and <= {self.goal_max}{unit_symbol}"

        else:
            return f"{goal_float}{unit_symbol}"

class eos_rating(models.Model):
    _name = 'eos.rating'

    user_id         =   fields.Many2one('res.users',string="User")
    rating_no       =   fields.Float("Rating")
    eos_task_id     =   fields.Many2one('project.task',string="EOS Task")

    @api.constrains('rating_no')
    def _check_my_rating_range(self):
        for record in self:
            if record.rating_no < 0.0 or record.rating_no > 10.0:
                raise ValidationError("User's Rating in the conclude section must be between 0 and 10.")

