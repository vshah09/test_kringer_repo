# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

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
        
    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        company = self.env.company
        res.update({
            'morning_hour_selection': company.morning_hour_selection,
            'morning_minute_selection': company.morning_minute_selection,
            'morning_hour_end_selection': company.morning_hour_end_selection,
            'morning_minute_end_selection': company.morning_minute_end_selection,
            'morning_allowed_minute_selection': company.morning_allowed_minute_selection,
            'mid_hour_selection': company.mid_hour_selection,
            'mid_minute_selection': company.mid_minute_selection,
            'mid_hour_end_selection': company.mid_hour_end_selection,
            'mid_minute_end_selection': company.mid_minute_end_selection,
            'mid_allowed_minute_selection': company.mid_allowed_minute_selection,
            'night_hour_selection': company.night_hour_selection,
            'night_minute_selection': company.night_minute_selection,
            'night_hour_end_selection': company.night_hour_end_selection,
            'night_minute_end_selection': company.night_minute_end_selection,
            'night_allowed_minute_selection': company.night_allowed_minute_selection,
            'morning_lunch_start_hour' : company.morning_lunch_start_hour,
            'morning_lunch_start_minute': company.morning_lunch_start_minute,
            'morning_lunch_end_hour' : company.morning_lunch_end_hour,
            'morning_lunch_end_minute': company.morning_lunch_end_minute,
            'mid_lunch_start_hour' : company.mid_lunch_start_hour,
            'mid_lunch_start_minute': company.mid_lunch_start_minute,
            'mid_lunch_end_hour' : company.mid_lunch_end_hour,
            'mid_lunch_end_minute': company.mid_lunch_end_minute,
            'night_lunch_start_hour' : company.night_lunch_start_hour,
            'night_lunch_start_minute': company.night_lunch_start_minute,
            'night_lunch_end_hour' : company.night_lunch_end_hour,
            'night_lunch_end_minute': company.night_lunch_end_minute,

        })
        return res

    def set_values(self):
        super().set_values()
        company = self.env.company
        # Done this way to have all the values written at the same time,
        # to avoid recomputing the overtimes several times with
        # invalid company configurations
        fields_to_check = [
            'morning_hour_selection',
            'morning_minute_selection',
            'morning_hour_end_selection',
            'morning_minute_end_selection',
            'morning_allowed_minute_selection',
            'mid_hour_selection',
            'mid_minute_selection',
            'mid_hour_end_selection',
            'mid_minute_end_selection',
            'mid_allowed_minute_selection',
            'night_hour_selection',
            'night_minute_selection',
            'night_hour_end_selection',
            'night_minute_end_selection',
            'night_allowed_minute_selection',
            'morning_lunch_start_hour',
            'morning_lunch_start_minute',
            'morning_lunch_end_hour',
            'morning_lunch_end_minute',
            'mid_lunch_start_hour',
            'mid_lunch_start_minute',
            'mid_lunch_end_hour',
            'mid_lunch_end_minute',
            'night_lunch_start_hour',
            'night_lunch_start_minute',
            'night_lunch_end_hour',
            'night_lunch_end_minute',
        ]
        if any(self[field] != company[field] for field in fields_to_check):
            company.write({field: self[field] for field in fields_to_check})
