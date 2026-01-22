# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models ,api


class ResCompany(models.Model):
    _inherit = 'res.company'

    # CUTOFF_HOURS

    # Morning Shift
    morning_hour_selection = fields.Selection(selection='_get_hour_options', string='Morning Shift Hour', default='7')
    morning_minute_selection = fields.Selection(selection='_get_minute_options', string='Morning Shift Minute', default='0')
    morning_hour_end_selection = fields.Selection(selection='_get_hour_options', string='Morning Shift End Hour', default='15')
    morning_minute_end_selection = fields.Selection(selection='_get_minute_options', string='Morning Shift End Minute', default='30')
    morning_allowed_minute_selection = fields.Selection(selection='_get_minute_options', string='Morning Shift Allowed Minute', default='30')

    # Mid Shift
    mid_hour_selection = fields.Selection(selection='_get_hour_options', string='Mid Shift Hour', default='15')
    mid_minute_selection = fields.Selection(selection='_get_minute_options', string='Mid Shift Minute', default='30')
    mid_hour_end_selection = fields.Selection(selection='_get_hour_options', string='Mid Shift End Hour', default='0')
    mid_minute_end_selection = fields.Selection(selection='_get_minute_options', string='Mid Shift End Minute', default='0')
    mid_allowed_minute_selection = fields.Selection(selection='_get_minute_options', string='Mid Shift Allowed Minute', default='30')

    # Night Shift
    night_hour_selection = fields.Selection(selection='_get_hour_options', string='Night Shift Hour', default='22')
    night_minute_selection = fields.Selection(selection='_get_minute_options', string='Night Shift Minute', default='0')
    night_hour_end_selection = fields.Selection(selection='_get_hour_options', string='Night Shift End Hour', default='6')
    night_minute_end_selection = fields.Selection(selection='_get_minute_options', string='Night Shift End Minute', default='30')
    night_allowed_minute_selection = fields.Selection(selection='_get_minute_options', string='Night Shift Allowed Minute', default='30')

    #lunch 

    morning_lunch_start_hour = fields.Selection(selection='_get_hour_options', string='Morning Shift Lunch Start Hour', default='11')
    morning_lunch_start_minute = fields.Selection(selection='_get_minute_options', string='Morning Shift Lunch Start Minute', default='30')
    morning_lunch_end_hour = fields.Selection(selection='_get_hour_options', string='Morning Shift Lunch End Hour', default='12')
    morning_lunch_end_minute = fields.Selection(selection='_get_minute_options', string='Morning Shift Lunch End Minute', default='0')

    mid_lunch_start_hour = fields.Selection(selection='_get_hour_options', string='Mid Shift Lunch Start Hour', default='20')
    mid_lunch_start_minute = fields.Selection(selection='_get_minute_options', string='Mid Shift Lunch Start Minute', default='0')
    mid_lunch_end_hour = fields.Selection(selection='_get_hour_options', string='Mid Shift Lunch End Hour', default='20')
    mid_lunch_end_minute = fields.Selection(selection='_get_minute_options', string='Mid Shift Lunch End Minute', default='30')

    night_lunch_start_hour = fields.Selection(selection='_get_hour_options', string='Night Shift Lunch Start Hour', default='1')
    night_lunch_start_minute = fields.Selection(selection='_get_minute_options', string='Night Shift Lunch Start Minute', default='0')
    night_lunch_end_hour = fields.Selection(selection='_get_hour_options', string='Night Shift Lunch End Hour', default='1')
    night_lunch_end_minute = fields.Selection(selection='_get_minute_options', string='Night Shift Lunch End Minute', default='30')

    
    @api.model
    def _get_hour_options(self):
        return [(str(hour), str(hour).zfill(2)) for hour in range(24)]

    @api.model
    def _get_minute_options(self):
        return [(str(minute), str(minute).zfill(2)) for minute in range(0,60,5)]
