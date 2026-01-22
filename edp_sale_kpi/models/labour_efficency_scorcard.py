from odoo import models, fields, api
from collections import defaultdict

class LabourEfficiencyScorecard(models.Model):
    _name = 'labour.efficiency.scorecard'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'HR Efficiency Scorecard'
    
    
    name = fields.Char(string="Name", compute="_compute_name", store=True)
    

    date_from = fields.Date(string="From Date", required=True,tracking=True)
    date_to = fields.Date(string="To Date", required=True,tracking=True)
    department_ids = fields.Many2many('hr.department', string="Departments")
    line_ids = fields.One2many('labour.efficiency.scorecard.line', 'scorecard_id', string="Lines")
    total_efficiency = fields.Float(string="Total Efficiency (%)", compute="_compute_total_efficiency", store=True)
    target_efficiency = fields.Float(string="Target Efficiency (%)",tracking=True)
    efficiency_color = fields.Boolean(string='efficiency_color', compute='_compute_efficiency_color',store=True)
    
    @api.depends('total_efficiency', 'target_efficiency')
    def _compute_efficiency_color(self):
        for rec in self:
            if rec.total_efficiency >= rec.target_efficiency:
                rec.efficiency_color = True
            else:
                rec.efficiency_color = False
        
    
   
    
    
    
    
    @api.depends('line_ids.attendance_hours', 'line_ids.workorder_hours', 'line_ids.timesheet_hours')
    def _compute_total_efficiency(self):
        for rec in self:
            total_attendance = sum(rec.line_ids.mapped('attendance_hours'))
            total_work = sum(rec.line_ids.mapped('workorder_hours')) + sum(rec.line_ids.mapped('timesheet_hours'))

            if total_attendance > 0:
                rec.total_efficiency = (total_work / total_attendance) * 100
            else:
                rec.total_efficiency = 0.0

    
    @api.depends('date_from', 'date_to', 'department_ids')
    def _compute_name(self):
        for rec in self:
            if rec.date_from and rec.date_to:
                date_part = f"{rec.date_from} to {rec.date_to}"
                rec.name = f"Labour Hour Efficiency - {date_part}"
                    
            else:
                rec.name = "Labour Hour Efficiency Report"

    def generate_scorecard(self):
        self.ensure_one()
        Report = self.env['edp.hr.timesheet.attendance.report']
        domain = [
            ('record_date', '>=', self.date_from),
            ('record_date', '<=', self.date_to),
            ('state', '=', 'confirmed'),
        ]
        if self.department_ids:
            domain.append(('employee_id.department_id', 'in', self.department_ids.ids))
        records = Report.search(domain)

        grouped = defaultdict(lambda: {'attendance': 0, 'timesheet': 0, 'workorder': 0})
        for rec in records:
            emp = rec.employee_id
            grouped[emp]['attendance'] += rec.attendance_hours
            grouped[emp]['timesheet'] += rec.timesheet_hours
            grouped[emp]['workorder'] += rec.workorder_hours

        # Clear old lines
        self.line_ids.unlink()
        lines = []

        # Create new summary lines
        for emp, vals in grouped.items():
            attendance = vals['attendance']
            reported = vals['timesheet'] + vals['workorder']
            efficiency = (reported / attendance) * 100 if attendance else 0
          
            
            lines.append((0, 0, {
                'scorecard_id': self.id,
                'employee_id': emp.id,
                'attendance_hours': attendance,
                'timesheet_hours': vals['timesheet'],
                'workorder_hours': vals['workorder'],
                'efficiency': round(efficiency, 2),

            }))

        self.update({'line_ids': lines})

class LabourEfficiencyScorecardLine(models.TransientModel):
    _name = 'labour.efficiency.scorecard.line'
    _description = 'Labour Efficiency Scorecard Line'

    scorecard_id = fields.Many2one('labour.efficiency.scorecard', required=True)
    employee_id = fields.Many2one('hr.employee', string="Employee", required=True)
    attendance_hours = fields.Float("Attendance Hours")
    timesheet_hours = fields.Float("Timesheet Hours")
    workorder_hours = fields.Float("Workorder Hours")
    efficiency = fields.Float("Efficiency (%)")