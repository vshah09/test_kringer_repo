from odoo import models, fields, api

class ORGMYChart(models.Model):
    _name = 'org.my.chart'
    _description = 'Org My Chart Configuration'
    _order = 'create_date desc'

    name = fields.Char(string='Title', required=True)
    create_user_id = fields.Many2one('res.users', string='Created by', default=lambda self: self.env.user, readonly=True)
    create_date = fields.Datetime(string='Created on', readonly=True)
    accountability_chart_ids = fields.One2many('accountability.chart.seat',  'org_my_chart_id',string='Enter Seat')
    
   
    
    
    
    
    def action_open_accountability_chart(self):

        return {

            'type': 'ir.actions.act_window',

            'name': 'Accountability Chart',
            'res_model': 'accountability.chart.seat',
            'view_mode': 'hierarchy,form',
            'domain': [('org_my_chart_id', '=', self.id)],
            'context': {'default_org_my_chart_id': self.id},

        }