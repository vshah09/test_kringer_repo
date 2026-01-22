from odoo import api, fields, models, tools
from datetime import datetime, timedelta

class PlanningSlot(models.Model):
    _inherit = 'planning.slot'

    lunch_start_hour = fields.Selection(selection='_get_hour_options', string='Shift Lunch Start Hour', default='0')
    lunch_start_minute = fields.Selection(selection='_get_minute_options', string='Shift Lunch Start Minute', default='0')
    lunch_end_hour = fields.Selection(selection='_get_hour_options', string='Shift Lunch End Hour', default='0')
    lunch_end_minute = fields.Selection(selection='_get_minute_options', string='Shift Lunch End Minute', default='0')

    def get_converted_minutes(self,shift_type):
        """
        The function `get_converted_minutes` takes a shift type as input and returns the converted
        minutes based on the shift type and the values stored in the company settings.
        
        :param shift_type: The shift_type parameter is a string that represents the type of shift. It
        can have three possible values: 'morning', 'mid', or 'night'
        :return: the converted minutes based on the shift type.
        """
        hour = 0
        minute = 0
        allowance = 0 

        if shift_type=='morning':
            #hour
            if self.env.company.morning_hour_selection:
                hour = int(self.env.company.morning_hour_selection)
            else:
                hour = 7
            #minute
            if self.env.company.morning_minute_selection:
                minute = int(self.env.company.morning_minute_selection)
            else:
                minute = 0
            #allowance
            if self.env.company.morning_allowed_minute_selection:
                allowance = int(self.env.company.morning_allowed_minute_selection)
            else:
                allowance = 30
        
        elif shift_type=='mid':
            #hour
            if self.env.company.mid_hour_selection:
                hour = int(self.env.company.mid_hour_selection)
            else:
                hour = 7
            #minute
            if self.env.company.mid_minute_selection:
                minute = int(self.env.company.mid_minute_selection)
            else:
                minute = 0
            #allowance
            if self.env.company.mid_allowed_minute_selection:
                allowance = int(self.env.company.mid_allowed_minute_selection)
            else:
                allowance = 30
        
        elif shift_type=='night':
            #hour
            if self.env.company.night_hour_selection:
                hour = int(self.env.company.night_hour_selection)
            else:
                hour = 7
            #minute
            if self.env.company.night_minute_selection:
                minute = int(self.env.company.night_minute_selection)
            else:
                minute = 0
            #allowance
            if self.env.company.night_allowed_minute_selection:
                allowance = int(self.env.company.night_allowed_minute_selection)
            else:
                allowance = 30
        
        else:
            print("something is wrong")

        return (60*hour + minute - allowance) 
    
    @api.onchange('resource_id','start_datetime')
    def _onchange_resource_id_start_datetime(self):
        for rec in self:
            shift_selection = False
            morning_minutes = rec.get_converted_minutes('morning')
            mid_minutes = rec.get_converted_minutes('mid')
            night_minutes = rec.get_converted_minutes('night')
            if rec.start_datetime and rec.resource_id:
                # Extract the hour from the date_start timestamp
                start_hour = int(rec.start_datetime.hour)
                start_minute = int(rec.start_datetime.minute)
                
                total_minutes = start_hour*60 + start_minute - 240

                if total_minutes<0:
                    total_minutes+=3600
                
                if total_minutes>3600:
                    total_minutes -=3600

                # Determine the shift based on the hour
                if (0 <= total_minutes < morning_minutes) or (night_minutes<= total_minutes):
                    shift_selection = 'night'
                elif morning_minutes <= total_minutes and total_minutes< mid_minutes:
                    shift_selection = 'morning'
                elif mid_minutes<= total_minutes <night_minutes:
                    shift_selection = 'mid'
                else:
                    shift_selection = False
                    
            else:
                shift_selection = False

            if shift_selection:

                if shift_selection=='morning':
                    
                    rec.lunch_start_hour = self.env.company.morning_lunch_start_hour
                    rec.lunch_start_minute = self.env.company.morning_lunch_start_minute
                    rec.lunch_end_hour = self.env.company.morning_lunch_end_hour
                    rec.lunch_end_minute = self.env.company.morning_lunch_end_minute

                elif shift_selection=='mid':
                    
                    rec.lunch_start_hour = self.env.company.mid_lunch_start_hour
                    rec.lunch_start_minute = self.env.company.mid_lunch_start_minute
                    rec.lunch_end_hour = self.env.company.mid_lunch_end_hour
                    rec.lunch_end_minute = self.env.company.mid_lunch_end_minute
                
                elif shift_selection=='night':
                    
                    rec.lunch_start_hour = self.env.company.night_lunch_start_hour
                    rec.lunch_start_minute = self.env.company.night_lunch_start_minute
                    rec.lunch_end_hour = self.env.company.night_lunch_end_hour
                    rec.lunch_end_minute = self.env.company.night_lunch_end_minute
                
                else:
                    continue


    @api.model
    def _get_hour_options(self):
        return [(str(hour), str(hour).zfill(2)) for hour in range(24)]

    @api.model
    def _get_minute_options(self):
        return [(str(minute), str(minute).zfill(2)) for minute in range(0,60,5)]
