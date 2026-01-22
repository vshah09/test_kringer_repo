from odoo import models, fields, api

class HrResumeLineWizard(models.TransientModel):
    _name = 'hr.resume.line.wizard'
    _description = "Add Resume Line for Employee"

    
    name = fields.Char(required=True)
    date_start = fields.Date(required=True)
    date_end = fields.Date()
    description = fields.Text(string="Description")
    line_type_id = fields.Many2one('hr.resume.line.type', string="Type")

    display_type = fields.Selection([('classic', 'Classic'),('course', 'Course'),('certification', 'Certification')], string="Display Type", default='classic')
    channel_id = fields.Many2one('slide.channel', string="Course", readonly=True)
    course_url = fields.Char(compute="_compute_course_url", default=False)
    survey_id = fields.Many2one('survey.survey', string='Certification', readonly=True)
    _sql_constraints = [
            ('date_check', "CHECK ((date_start <= date_end OR date_end = NULL))", "The start date must be anterior to the end date."),
        ]

    @api.depends('channel_id')
    def _compute_course_url(self):
        for line in self:
            if line.display_type == 'course':
                line.course_url = line.channel_id.website_url
            else:
                line.course_url = False
    @api.onchange('channel_id')
    def _onchange_channel_id(self):
        self.name = self.channel_id.name
        pass


   
    def add_resume_line(self):
       selected_employee_ids = self.env.context.get('default_employee_ids', [])
       for employee in selected_employee_ids:
           
            resume_line_data = {
                'employee_id': employee,
                'name': self.name,
                'date_start': self.date_start,
                'date_end': self.date_end,
                'description': self.description,
                'line_type_id': self.line_type_id.id,
                'display_type':self.display_type,
                'course_url': self.course_url,
                'channel_id':self.channel_id.id,
                'survey_id':self.survey_id.id
                

            }
            # existing_record = self.env['hr.resume.line'].search([('line_type_id', '=', self.line_type_id.id),('display_type', '=', self.display_type),('employee_id', '=', employee)
            #                                 ('date_start', '=', self.date_start),('date_end', '=', self.date_end),('channel_id', '=', self.channel_id.id)], limit=1)

            # if not existing_record:                                
            self.env['hr.resume.line'].create(resume_line_data)

            employee_record = self.env['hr.employee'].browse(employee)
        
            # Access the address_home_id field to get the partner ID
            partner_id = employee_record.user_partner_id.id

            existing_course = self.env['slide.channel.partner'].search([('partner_id', '=', partner_id),('write_date', '=', self.date_end),('channel_id', '=', self.channel_id.id)], limit=1)

            if not existing_course: 

                self.env['slide.channel.partner'].create({
                'channel_id': self.channel_id.id,
                'partner_id': partner_id,
                'completion': 100,
                'employee_id':employee_record.employee_id_custom
             })