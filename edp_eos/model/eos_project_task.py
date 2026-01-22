from odoo import api, models, fields, _
from datetime import datetime, timedelta


class project_task(models.Model):
    _inherit = 'project.task'

    eos_task_type = fields.Selection([
        ('1','Rock'),
        ('2','To-Do'),
        ('3','Issues')        
    ], string='EOS Task Type')

    eos_parent_id = fields.Many2one('project.task')
    parent_task_type = fields.Selection(related='parent_id.eos_task_type', store=True,string="Parent EOS Task Type")

    eos_data_ids = fields.One2many('eos.data','eos_task_id',string="KPI DATA")
    eos_rating_ids  =   fields.One2many('eos.rating','eos_task_id',string="Ratings")

    eos_segue = fields.Text("SEGUE")
    eos_headlines = fields.Text("Headlines")

    rock_partner_id = fields.Many2one(
        "project.task",
        string="Rock Parent",
        related="parent_id",
        store=True,   
        readonly=True
    )

    eos_child_ids_rock = fields.One2many(
        'project.task', 'rock_partner_id',
        string='Rocks',
        domain=[('eos_task_type','=','1')]
    )

    eos_child_ids_todos = fields.One2many(
        'project.task', 'rock_partner_id',
        string='To-Dos',   
        domain=[('eos_task_type','=','2')]
    )

    eos_child_ids_issues = fields.One2many(
        'project.task', 'rock_partner_id',
        string='Issues',   
        domain=[('eos_task_type','=','3')]
    )

    is_eos_project = fields.Boolean(related='project_id.is_eos_project')
    eos_meeting_template_id    =   fields.Many2one('eos.meeting.template',string="Meeting Template")
    
    # @api.depends('child_ids.eos_task_type')
    # def _compute_filtered_child_ids(self):
    #     for rec in self:
    #         rec.filtered_child_ids = rec.child_ids.filtered(lambda t: t.eos_task_type == '1')

    # child_list_rock = fields.Many2many('project.task',domain="[('parent_id','=',parent_id)]")

    # child_ids_rock = fields.One2many('project.task', 'parent_id', string="Rocks", domain="[('eos_task_type', '=','1')]", export_string_translation=False)
    # child_ids_todo = fields.One2many('project.task', 'parent_id', string="To-Dos", domain="[('eos_task_type', '=','2')]", export_string_translation=False)
    # child_ids_issues = fields.One2many('project.task', 'parent_id', string="Issues", domain="[('eos_task_type', '=','3')]", export_string_translation=False)

    def action_eos_grid_view(self):
          
    
        view_id = self.env.ref('edp_eos.view_weekly_metric_grid').id
        
        return {            
            'type': 'ir.actions.act_window',
            'view_mode': 'grid',
            'res_model': 'eos.data',
            'view_id': view_id,   
            'domain' : [('eos_task_id','=',self.id)],         
            'target': 'new',
        }
    

    
    @api.onchange('eos_meeting_template_id')
    def update_eos_meeting_template(self):
        for rec in self:
            if rec.eos_meeting_template_id:
                rec.user_ids = rec.eos_meeting_template_id.user_ids
                
                # get next sunday from today
                # today = datetime.today()
                # days_ahead = 6 - today.weekday() # Sunday is 6
                # if days_ahead < 0:
                #     days_ahead += 7
                # next_sunday = today + timedelta(days=days_ahead)

                today = datetime.today()
                days_since_sunday = (today.weekday() + 1) % 7 # Sunday is 6, so +1 makes Sunday = 0
                last_sunday = today - timedelta(days=days_since_sunday)

                new_lines = []
                for kdata in rec.eos_meeting_template_id.eos_data_template_ids:                    
                    new_line = (0, 0, {
                        'employee_id': kdata.employee_id.id,
                        'kpi_name': kdata.kpi_name,
                        'target_value': kdata.target_value,
                        'goal_oriented_rule' : kdata.goal_oriented_rule,
                        'unit' : kdata.unit,
                        'goal_float': kdata.goal_float,
                        'goal_yes_no' : kdata.goal_yes_no,
                        'goal_min':kdata.goal_min,
                        'goal_max':kdata.goal_max,
                        'currency_id':kdata.currency_id.id if kdata.currency_id else None,
                        'description': kdata.description,
                        'week_start_date':last_sunday,
                        })
                    new_lines.append(new_line)
                rec.eos_data_ids = new_lines

    # def view_notification(self,title,message):
    #     return {
    #                 'type': 'ir.actions.client',
    #                 'tag': 'display_notification',
    #                 'params': {
    #                     'title': title,
    #                     'message': message,
    #                     'type': 'success',  # 'success', 'warning', 'danger', 'info'
    #                     'sticky': False,
    #                 }
    #             }    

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
        self.ensure_one()             
        self.copy({'eos_task_type':'1','name':self.name})    

        return self.view_notification('Rock Created','Rock Created Successfully!')                   
        
    def action_create_to_do(self):        
        self.ensure_one()             
        self.copy({'eos_task_type':'2','name':self.name})            
        return self.view_notification('TO-Do Created','To-Do Created Successfully!')                   
    
    def action_create_issues(self):        
        self.ensure_one()             
        self.copy({'eos_task_type':'3','name':self.name})  
        return self.view_notification('Issue Created','Issue Created Successfully!')   

    @api.onchange('user_ids')
    def _onchange_user_ids_update_eos_rating(self):
        if not self.user_ids:
            self.eos_rating_ids = [(5, 0, 0)]  # Clear all if no users
            return

        current_user_ids = {rating.user_id.id for rating in self.eos_rating_ids}
        new_user_ids = set(self.user_ids.ids)

        users_to_add = new_user_ids - current_user_ids
        users_to_remove = current_user_ids - new_user_ids

        updates = []

        # Remove ratings for users no longer assigned
        for rating in self.eos_rating_ids:
            if rating.user_id.id in users_to_remove:
                updates.append((2, rating.id, 0))

        for user_id in users_to_add:
            updates.append((0, 0, {
                    'user_id': user_id,
                    'eos_task_id': self.id,  # May be None in form view
                }))

        self.eos_rating_ids = updates

    # def copy(self, default=None):
    #     if default is None:
    #         default = {}

    #     # Filter only subtasks that are not done
    #     if self.env.context.get('custom_eos_recurrence_flag'):
    #         if self.is_eos_project and self.recurring_task:                        
    #                 open_subtasks = self.child_ids.filtered(
    #                     lambda t: t.state != '1_done'
    #                 )
    #                 default['child_ids'] = [
    #                     (0, 0, subtask.copy_data()[0]) for subtask in open_subtasks
    #                 ]

    #     return super(project_task, self).copy(default)

    # def write(self, vals):
    #     res = super().write(vals)

    #     if 'state' in vals and vals['state'] == '1_done':
    #         if self.is_eos_project and self.recurring_task: 
    #             self.with_context(custom_eos_recurrence_flag=True)                 
    #         # sudo as sms template model is protected
            
    #     return res

    # def copy_data(self, default=None):
    #     print ("IN DEFAULT COPY")
    #     default = dict(default or {})
    #     if self.recurrence_id and self.is_eos_project and default.get('recurrence_id'):
    #         remaining_tasks = self.child_ids.filtered(lambda t: t.state != '1_done')
    #         default["child_ids"] = [
    #             (0, 0, subtask.copy_data()[0])
    #             for subtask in remaining_tasks
    #         ]

    #     vals_list = super().copy_data(default=default)
        
    #     # for task, vals in zip(self, vals_list):
    #     #     if task.recurrence_id and default.get('recurrence_id') and task.is_eos_project:                                
    #     #         child_tasks = self.env["project.task"].browse(vals['child_ids'])
    #     #         for child_task in child_tasks:
    #     #             print ("Task State",child_task.eos_task_type)
    #     #         remaining_tasks = child_tasks.filtered(lambda t: t.eos_task_type == '1')
    #     #         vals['child_ids'] = remaining_tasks.ids

    #     return vals_list

class eos_meeting_template(models.Model):
    _name = 'eos.meeting.template'

    name = fields.Char("Name")
    user_ids = fields.Many2many('res.users',string='Assignees')
    eos_data_template_ids = fields.One2many('eos.data.template','eos_meeting_template_id',string="EOS KPI data")
    
class ProjectTaskRecurrence(models.Model):
    _inherit = 'project.task.recurrence'
 
    def _create_next_occurrence_values(self, occurrence_from):
        self.ensure_one()
        fields_to_copy = occurrence_from.read(self._get_recurring_fields_to_copy()).pop()
        create_values = {
            field: value[0] if isinstance(value, tuple) else value
            for field, value in fields_to_copy.items()
        }
 
        fields_to_postpone = occurrence_from.read(self._get_recurring_fields_to_postpone()).pop()
        fields_to_postpone.pop('id', None)
        create_values.update({
            field: value and value + self._get_recurrence_delta()
            for field, value in fields_to_postpone.items()
        })
 
        create_values['priority'] = '0'
        create_values['stage_id'] = (
            occurrence_from.project_id.type_ids[0].id
            if occurrence_from.project_id.type_ids else occurrence_from.stage_id.id
        )
        
        
        if  occurrence_from.is_eos_project : 
 
            open_subtasks = occurrence_from.with_context(active_test=False).child_ids.filtered(
                lambda c:  c.state != '1_done'
            )
    
            create_values['child_ids'] = [
                child.with_context(copy_project=True).sudo().copy(
                    self._create_next_occurrence_values(child)
                ).id for child in open_subtasks
            ]            

            if occurrence_from.recurrence_id:
                dedaline_date = create_values['date_deadline']
                days_since_sunday = (dedaline_date.weekday() + 1) % 7 # Sunday is 6, so +1 makes Sunday = 0
                last_sunday = dedaline_date - timedelta(days=days_since_sunday)
                previous_sunday_of_deadline = last_sunday

                create_values['eos_data_ids'] = [
                    eos_data_kpi.with_context(copy_project=True).sudo().copy({'kpi_value':0,'week_start_date':previous_sunday_of_deadline}).id 
                    for eos_data_kpi in occurrence_from.with_context(active_test=False).eos_data_ids
                ]                         
            
        else:
            create_values['child_ids'] = [
            child.with_context(copy_project=True).sudo().copy(self._create_next_occurrence_values(child)).id for child in occurrence_from.with_context(active_test=False).child_ids
        ]
 
        return create_values