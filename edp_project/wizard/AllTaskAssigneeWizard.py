from odoo import fields, models,api , _
from math import ceil

class AllTaskAssigneeWizard(models.TransientModel):
    _name = "all.task.assignee.wizard"
    _description = "Show Assignee Names"
    
    name = fields.Char(string='name',
        compute='_compute_name' )
    
    @api.depends('task_id')
    def _compute_name(self):
        for record in self:
            if record.task_id: 
                record.name = record.task_id.name
            if record.project_id:
                record.name += ( '-' + record.project_id.name)
    

    task_id = fields.Many2one('project.task', string='Task')
    state = fields.Selection(related='task_id.state')
    project_id = fields.Many2one(related='task_id.project_id')
    copy_line_ids = fields.One2many('all.task.assignee.wizard.lines', 'parent_wizard_id')

    def open_task(self):
        for rec in self:
            rec.task_id.write({'state': 'open'})

    def close_task(self):
        for rec in self:
            rec.task_id.write({'state': 'closed'})
            rec.task_id.close_all_timers()

    # @api.model
    # def default_get(self,default_fields):

    #     res = super(AllTaskAssigneeWizard, self).default_get(default_fields)
    #     print(res)
    #     # print(res.id)
    #     print(default_fields)
    #     lines = [(5,0,0)]
    #     print(self.env.context)
    #     task_id = self.env['project.task'].browse(res['task_id'])
        
    #     for user in task_id.user_ids:            
    #         vals = {
    #             'user_id' : user.id,
    #         } 
    #         lines.append((0,0,vals))
        
    #     res['copy_line_ids'] = lines
    #     print(lines)
    #     return res

    @api.model
    def create(self,vals):
        res = super(AllTaskAssigneeWizard, self).create(vals)
        lines = [(5,0,0)]
        task_id = res.task_id
        for user in task_id.user_ids:            
            vals = {
                'user_id' : user.id,
            } 
            lines.append((0,0,vals))
        
        res['copy_line_ids'] = lines
        return res

class AllTaskAssigneeWizardLines(models.TransientModel):
    _name='all.task.assignee.wizard.lines'
    _description = "all.task.assignee.wizard.lines"


    parent_wizard_id = fields.Many2one(comodel_name='all.task.assignee.wizard', string="Parent Wizard")
    parent_state = fields.Selection(related='parent_wizard_id.state')
    user_id = fields.Many2one('res.users',string="Employee")
    
    state = fields.Selection(
        string='status',
        selection=[('stopped','Stopped'),('started', 'Started'), ('paused', 'Paused')],
        compute="_compute_state",
    )

    timer_id = fields.Many2one('timer.timer',compute='_compute_timer_id')
    timer_start = fields.Datetime(related='timer_id.timer_start')
    timer_pause = fields.Datetime(related='timer_id.timer_pause')

    @api.onchange('user_id')
    def _compute_timer_id(self):
        for rec in self:
            timer = self.env['timer.timer'].search([('user_id','=',rec.user_id.id),('res_model','=','project.task'),('res_id','=',rec.parent_wizard_id.task_id.id)],limit=1)
        
            rec.timer_id = timer

    @api.onchange('timer_id')
    def _compute_state(self):
        for rec in self:
            if rec.timer_id:
                if rec.timer_id.timer_pause:
                    rec.state = 'paused'
                else:
                    rec.state = 'started'
            else:
                rec.state = 'stopped'    

    
    def action_timer_start(self):
        self.ensure_one()
        timer = self.timer_id 
        if not timer:
            timer = self.env['timer.timer'].create({
                'timer_start': False,
                'timer_pause': False,
                'is_timer_running': False,
                'res_model': 'project.task',
                'res_id': self.parent_wizard_id.task_id.id,
                'user_id': self.user_id.id, 
            })
            timer.action_timer_start()
        else:
            # Check if it is in pause then resume it or start it
            if timer.timer_pause: 
                timer.action_timer_resume()
            else:
                timer.action_timer_start()
        
    
    def open_again(self):
        context = self.env.context.copy()
        context['form_view_ref'] = 'edp_project.view_all_task_assignee_wizard_form'
        return {
            "type": "ir.actions.act_window",
            "res_model": "all.task.assignee.wizard",
            "view_mode": 'form',
            "name": "Show Assignee Names",
            'res_id':self.id,
            "context": context,
            "target": "new",
        }

    def action_timer_resume(self):
        self.ensure_one()
        timer = self.timer_id
        timer.action_timer_resume()
        
    def action_timer_pause(self):
        self.ensure_one()
        timer = self.timer_id
        timer.action_timer_pause()
        
    def action_timer_stop(self):
        timer = self.timer_id
        minutes_spent = timer._get_minutes_spent()
        rounded_hours = self._get_rounded_hours(minutes_spent)
        return self._action_open_new_timesheet(rounded_hours)

    @api.model
    def _timer_rounding(self, minutes_spent, minimum, rounding):
        minutes_spent = max(minimum, minutes_spent)
        if rounding and ceil(minutes_spent % rounding) != 0:
            minutes_spent = ceil(minutes_spent / rounding) * rounding
        return minutes_spent

    def _get_rounded_hours(self, minutes):
        minimum_duration = int(self.env['ir.config_parameter'].sudo().get_param('timesheet_grid.timesheet_min_duration', 0))
        rounding = int(self.env['ir.config_parameter'].sudo().get_param('timesheet_grid.timesheet_rounding', 0))
        rounded_minutes = self._timer_rounding(minutes, minimum_duration, rounding)
        return rounded_minutes / 60
    
    def _action_open_new_timesheet(self, time_spent):
        view_id = self.env.ref('edp_project.project_task_create_timesheet_view_form_user')

        if view_id:
            view_id = view_id.id
        
            return {
                "name": _("Confirm Time Spent"),
                "type": 'ir.actions.act_window',
                "res_model": 'project.task.create.timesheet',
                "views": [[view_id, "form"]],
                "target": 'new',
                "context": {
                    'active_id': self.parent_wizard_id.task_id.id,
                    'active_model': 'project.task',
                    'default_user_id': self.user_id.id,
                    'default_timer_id': self.timer_id.id,
                    'default_time_spent': time_spent,
                },
            }