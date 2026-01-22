from odoo import models, fields,api
from bs4 import BeautifulSoup


class AccountabilityChartSeat(models.Model):
    _name = 'accountability.chart.seat'
    _description = 'EOS Accountability Chart Seat'
    
    name = fields.Char('Seat Name', required=True)
    parent_id = fields.Many2one('accountability.chart.seat', string='Parent Seat')
    child_ids = fields.One2many('accountability.chart.seat', 'parent_id', string='Subordinates')
    seat_holders_ids = fields.Many2many(
        string='Seat Holders',
        comodel_name='res.users', domain=[('active', '=', True)])

    description = fields.Text('Roles and Responsibilities')
    color = fields.Integer(string='Color Index', default=6)
    org_my_chart_id = fields.Many2one('org.my.chart', string='Org Chart')

    
    
    description_bullets = fields.Text(string="Description (Plain)", compute='_compute_description_bullets', store=False)

    @api.depends('description')
    def _compute_description_bullets(self):
        for rec in self:
            if rec.description:
                soup = BeautifulSoup(rec.description, 'html.parser')
                items = soup.find_all('li')
                if items:
                    # Handle HTML bullet list
                    bullet_points = [li.get_text(strip=True) for li in items]
                    rec.description_bullets = '\n'.join(f"• {item}" for item in bullet_points)
                else:
                    # Handle plain text (strip tags, decode HTML entities)
                    text = soup.get_text(separator='\n', strip=True)
                    text_lines = [line.strip() for line in text.splitlines() if line.strip()]
                    rec.description_bullets = '\n'.join(f"• {line}" for line in text_lines)
            else:
                rec.description_bullets = ''
    