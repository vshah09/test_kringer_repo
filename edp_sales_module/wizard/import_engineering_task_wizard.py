from odoo import api,fields,models,_ 
from odoo.tools import html_escape

class ImportEngineeringTask(models.TransientModel):
    _name= "import.engineering.task.wizard"
    _description ="This will create a wizard which will help uset to select existing engineering task which can be imported in support task line"
    select_all = fields.Boolean(string="Select All", default=False,readonly=False, required=False)
    project_id = fields.Many2one('project.project', "Project")
    # engineering_task = fields.Char(string="Engineering Task")
    # hour = fields.Float(string="Hour",default=1)
    copy_line_ids = fields.One2many('import.engineering.task.lines', 'project_id', 'Engineering Task Lines', copy=True)


    @api.model
    def default_get(self,default_fields):
        res = super(ImportEngineeringTask, self).default_get(default_fields)

        lines=[(5,0,0)]
        
        engineering_task_ids = self.env['engineering.task'].search([])

        for task in engineering_task_ids:
            vals = {
                'name': task.name,
                'hour': task.hour
            }
            lines.append((0,0,vals))

        res['copy_line_ids']=lines

        return res

    def action_add_exiting_components(self):  
        context_dict=self.env.context        
        field_name = 'job_order_id' if 'job_order_id' in context_dict else 'mrp_bom_id'
        task_line_id = self.env.context.get(field_name)
        existing_task = self.env['project.task'].search([('name', '=', 'Shop Floor Task'), (field_name, '=', task_line_id)], limit=1)
        max_sequence = existing_task.sequence if existing_task else 0
        seuquence_num = self.env['project.task'].search_count([('sequence', '<', max_sequence), (field_name, '=', task_line_id)])
        for line in self.copy_line_ids:
            seuquence_num +=1
            if line.select_components==True:
                vals={
                    field_name :task_line_id,
                    'name':line.name,
                    'allocated_hours':line.hour,
                    'sequence': seuquence_num,
                }  
                if 'job_order_id' in context_dict:
                    job_order = self.env['job.order'].browse(context_dict['job_order_id'])
                    vals['project_id'] = job_order.project_id.id
                self.env['project.task'].create(vals)
        return {'type': 'ir.actions.act_window_close'}

    @api.onchange('copy_line_ids')
    def _onchange_copy_line_ids(self):
        if self.copy_line_ids:
            all_selected = all(line.select_components for line in self.copy_line_ids)
            self.select_all = all_selected
        else:
            self.select_all = False
            
    @api.onchange('select_all')
    def _onchange_select_all(self):
        for copy_line_id in self.copy_line_ids:
            if self.select_all:
                copy_line_id.select_components = True
            else:
                copy_line_id.select_components = False
                


class EngineeringTaskLines(models.TransientModel):
    _name='import.engineering.task.lines'

    select_components = fields.Boolean(string="Select", default=False,readonly=False, required=False)
    project_id = fields.Many2one('import.engineering.task.wizard', "Project")
    name=fields.Char(string="Engineering Task")
    hour=fields.Float(String="Hours")

    @api.onchange('select_components')
    def _onchange_select_components(self):
        for line in self:
            if line.select_components:
                if all(x.select_components for x in line.bom_id.copy_line_ids):
                    line.bom_id.select_all = True
            else:
                line.bom_id.select_all = False

    @api.onchange('select_components')
    def _onchange_select_components(self):
        all_selected = all(line.select_components for line in self.project_id.copy_line_ids)
        self.project_id.select_all = all_selected