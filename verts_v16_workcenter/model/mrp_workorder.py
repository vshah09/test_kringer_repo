from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from collections import defaultdict
from datetime import datetime, date
import pytz
from pytz import utc
from odoo.addons.resource.models.utils import Intervals, sum_intervals,string_to_datetime

from datetime import timedelta
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DF
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as DTF


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    workcenter_type_id = fields.Many2one(related="workcenter_id.workcenter_type_id", store=True)
    total_hours = fields.Float(string="Total workcenter hours")
    planned_hours = fields.Float(string="Planned hours")
    employee_hours = fields.Float(string="Employee hours")


    def get_workcenter_data(self, start_date, end_date, date_filter, workorder_selection):        
        workcenters_data = []
        start_date = datetime.strptime(start_date, DF)
       
        end_date = datetime.strptime(end_date, DF) + timedelta(hours=23, minutes=59, seconds=59)
        
        manager_group = self.env.ref('mrp.group_mrp_manager')
        user_tz = pytz.timezone(self.env.user.tz)
        
        # Workcenter and workcenter type all data get below lists
        workcenters_list = []
        workcenters_types = []

        
        # Get Workcenter where which employee assigned 
        if self.env.user.id not in manager_group.users.ids:
            workcenter_ids = self.env['mrp.workcenter'].search([('employee_ids','child_of', [self.env.user.employee_id.id])])
        else:
            workcenter_ids = self.env['mrp.workcenter'].search([])

        


        # Get Data of Assign Employee Hours/ Planned Hours / Total Hours
        workcenter_hours_data = self._web_gantt_progress_bar_workcenter_id(workcenter_ids.ids, pytz.utc.localize(start_date), pytz.utc.localize(end_date))

        # For Workcenter

        # employee_hours_dict = {}

        for workcenter in workcenter_ids:
            # workcenter_employee_ids = 0
            # for i in workcenter.employee_ids:
            #     workcenter_employee_ids += len(i.current_workcenter_id)
            workorders = False
            workorder_list = []
            total_hours = round(workcenter_hours_data[workcenter.id].get('max_value'))
            planned_hours = round(workcenter_hours_data[workcenter.id].get('value'))
            # if workcenter_employee_ids > 0:
            #     employee_hours = round((workcenter_hours_data[workcenter.id].get('custom_val')) / workcenter_employee_ids)
            # else:
            employee_hours = round(workcenter_hours_data[workcenter.id].get('custom_val'))
            # print('-------workcenter-------------',round(workcenter_hours_data[workcenter.id].get('custom_val')))
            # print('-------current_workcenter_employee_ids-------------',workcenter.name, workcenter_employee_ids)
            # employee_hours_dict.update({
            #         workcenter.id : employee_hours
            #     })            

            if workorder_selection == 'planned':
                workorders = self.env['mrp.workorder'].search(
                    [('workcenter_id', '=', workcenter.id),
                    ('date_start', '<=', end_date.replace(tzinfo=None)),
                    ('date_finished', '>=', start_date.replace(tzinfo=None)),
                    ('state', 'in', ['progress', 'ready', 'waiting', 'pending']),
                    ('production_state', '!=', 'draft')], order="kringer_priority ASC")
            else:
                workorders = self.env['mrp.workorder'].search(
                    [('workcenter_id', '=', workcenter.id),
                    ('date_start', '=', False),
                    ('date_finished', '=', False),
                    ('state', 'not in', ['cancel'])], order="kringer_priority ASC")
            for workorder in workorders:
                state_value = dict(workorder._fields['state'].selection).get(workorder.state)
                name = str(workorder.production_id.name) + '-' + str(workorder.production_id.product_id.name) + '-' + str(workorder.name)
                if workorder_selection == 'planned':
                    wo_planned_start = pytz.utc.localize(workorder.date_start).astimezone(user_tz).strftime(DTF)
                    wo_planned_finished = pytz.utc.localize(workorder.date_finished).astimezone(user_tz).strftime(DTF)
                    workorder_vals = {
                        'kringer_priority': workorder.kringer_priority,
                        'name': name,
                        'date_start' : wo_planned_start,
                        'date_finished': wo_planned_finished,
                        'duration_expected': workorder.duration_expected,
                        'qty_remaining': workorder.qty_remaining,
                        'real_duration': workorder.duration,
                        'state': state_value
                    } 
                    workorder_list.append(workorder_vals)
                else:
                    workorder_vals = {
                        'kringer_priority': workorder.kringer_priority,
                        'name': name,
                        'date_start' : '',
                        'date_finished': '',
                        'duration_expected': workorder.duration_expected,
                        'qty_remaining': workorder.qty_remaining,
                        'real_duration': workorder.duration,
                        'state': state_value
                    } 
                    workorder_list.append(workorder_vals)
            
            workcenter_vals = {
                'workcenter_id': workcenter.id,
                'workcenter_name' : workcenter.name,
                'workcenter_type_name': workcenter.workcenter_type_id.name,
                'employee_hours': employee_hours or 0,
                'planned_hours': planned_hours or 0,
                'total_hours': total_hours or 0,
                'workorders': workorder_list,
                'workorders_length': len(workorder_list)
            }
            workcenters_list.append(workcenter_vals)

        # For Workcenter type
        workcenter_type_ids = self.env['mrp.workcenter.master'].search([], order="id")
        for workcenter_type in workcenter_type_ids:           
            workorder_list = [] 
            employee_hours = 0
            planned_hours = 0
            total_hours = 0
            labour_hours = 0


            # Add calculation for Labour Hours
            employee_workcenter_type_ids = self.env['hr.employee'].search([('workcenter_type_id', '=', workcenter_type.id)])
            if employee_workcenter_type_ids:
                shift_roster_ids = []
                for employee_id in employee_workcenter_type_ids:
                    shift_roster_ids.append(employee_id.shift_roster_id.id)
                day_count = (pytz.utc.localize(end_date).date() - pytz.utc.localize(start_date).date()).days + 1
                for date in [d for d in (pytz.utc.localize(start_date).date() + timedelta(n) for n in range(day_count)) if d <= pytz.utc.localize(end_date).date()]:
                    shift_roster_line = self.env['shift.roster.line'].search([
                        ('start_date', '<=', date), 
                        ('end_date', '>=', date), 
                        ('employee_id', 'in', employee_workcenter_type_ids.ids), 
                        ('shift_roster_id', 'in', shift_roster_ids)])
                    for line in shift_roster_line:
                        for i in line.resource_calendar_id.attendance_ids:
                            if date.weekday() == int(i.dayofweek):
                                labour_hours += round(i.working_hours)
            if self.env.user.id not in manager_group.users.ids:
                workcenters = self.env["mrp.workcenter"].search([('workcenter_type_id', '=', workcenter_type.id), ('employee_ids','child_of', [self.env.user.employee_id.id])])
            else:
                workcenters = self.env["mrp.workcenter"].search([('workcenter_type_id', '=', workcenter_type.id)])

            workcenter_type_employee_ids = 0
            for workcenter in workcenters:
                # workcenter_type_employee_ids = len(workcenter.employee_ids)
                total_hours += round(workcenter_hours_data[workcenter.id].get('max_value'))
                planned_hours += round(workcenter_hours_data[workcenter.id].get('value'))
                employee_hours += round(workcenter_hours_data[workcenter.id].get('custom_val'))

            workorders = False
            if workorder_selection == 'planned':
                workorders = self.env['mrp.workorder'].search(
                    [('workcenter_id', 'in', workcenters.ids),
                    ('date_start', '<=', end_date.replace(tzinfo=None)),
                    ('date_finished', '>=', start_date.replace(tzinfo=None)),
                    ('state', 'in', ['progress', 'ready', 'waiting', 'pending']),
                    ('production_state', '!=', 'draft')], order="kringer_priority ASC")
            else:
                workorders = self.env['mrp.workorder'].search(
                    [('workcenter_id', 'in', workcenters.ids),
                    ('date_start', '=', False),
                    ('date_finished', '=', False),
                    ('state', 'not in', ['cancel'])], order="kringer_priority ASC")

            for workorder in workorders:
                state_value = dict(workorder._fields['state'].selection).get(workorder.state)
                name = str(workorder.production_id.name) + '-' + str(workorder.production_id.product_id.name) + '-' + str(workorder.name)
                if workorder_selection == 'planned':
                    workorder_vals = {
                        'kringer_priority': workorder.kringer_priority,
                        'name': name,
                        'date_start' : workorder.date_start,
                        'date_finished': workorder.date_finished,
                        'duration_expected': workorder.duration_expected,
                        'qty_remaining': workorder.qty_remaining,
                        'real_duration': workorder.duration,
                        'state': state_value
                    } 
                    workorder_list.append(workorder_vals)
                else:
                    workorder_vals = {
                        'kringer_priority': workorder.kringer_priority,
                        'name': name,
                        'date_start' : '',
                        'date_finished': '',
                        'duration_expected': workorder.duration_expected,
                        'qty_remaining': workorder.qty_remaining,
                        'real_duration': workorder.duration,
                        'state': state_value
                    } 
                    workorder_list.append(workorder_vals)

            workcenter_type_vals = {
                'workcenter_type_id': workcenter_type.id,
                'workcenter_type_name': workcenter_type.name,
                'employee_hours': employee_hours,
                'planned_hours': planned_hours,
                'total_hours': total_hours,
                'workorders': workorder_list,
                'labour_hours': labour_hours,
                'workorders_length': len(workorder_list)

            }
            workcenters_types.append(workcenter_type_vals)
        workcenters_data.append(workcenters_list)
        workcenters_data.append(workcenters_types)
        return workcenters_data


    def _web_gantt_progress_bar_workcenter_id(self, res_ids, start, stop):
        self.env['mrp.workorder'].check_access_rights('read')
        workcenters = self.env['mrp.workcenter'].search([('id', 'in', res_ids)])
        workorders = self.env['mrp.workorder'].search([
            ('workcenter_id', 'in', res_ids),
            ('state', 'not in', ['done', 'cancel']),
            ('date_start', '<=', stop.replace(tzinfo=None)),
            ('date_finished', '>=', start.replace(tzinfo=None)),
        ])
        planned_hours = defaultdict(float)
        hours = defaultdict(float)
        workcenters_work_intervals, dummy = workcenters.resource_id._get_valid_work_intervals(start, stop)
        for workorder in workorders:
            workorder.planned_hours = 0
            workorder.employee_hours = 0
            workorder.total_hours = 0

            resource_calendar_ids = workorder.employee_ids.mapped('resource_calendar_id')
            max_start = max(start, utc.localize(workorder.date_start))
            min_end = min(stop, utc.localize(workorder.date_finished))
            interval = Intervals([(max_start, min_end, self.env['resource.calendar.attendance'])])
            work_intervals = interval & workcenters_work_intervals[workorder.workcenter_id.resource_id.id]
            planned_hours[workorder.workcenter_id] += sum_intervals(work_intervals)
            workorder.planned_hours = round(sum_intervals(work_intervals))
        for workcenter_id in workcenters:
            employee_ids = workcenter_id.employee_ids
            if employee_ids:
                shift_roster_ids = []
                current_workcenter_id = []
                
                day = 0

                if stop.date() == start.date():
                    day = 1
                else:
                    day = 0

                day_count = (stop.date() - start.date()).days + day


                
                
                for employee_id in employee_ids:
                    # shift_roster_ids.append(employee_id.shift_roster_id.id)
                    # current_workcenter_id.append(employee_id.current_workcenter_id.ids)

                    for date in [d for d in (start.date() + timedelta(n) for n in range(day_count)) if d <= stop.date()]:
                        shift_roster_line = self.env['shift.roster.line'].search([
                            ('start_date', '<=', date), 
                            ('end_date', '>=', date), 
                            ('employee_id', '=', employee_id.id), 
                            ('shift_roster_id', '=', employee_id.shift_roster_id.id)])
                        for line in shift_roster_line:
                            for i in line.resource_calendar_id.attendance_ids:
                                if date.weekday() == int(i.dayofweek):
                                        hours[workcenter_id] += round(i.working_hours)

                                    # hours[workcenter_id] += round(i.working_hours) / len(employee_id.wo.ids)
                                # workorder.employee_hours = round(i.working_hours)

        work_hours = {
            id: sum_intervals(work_intervals) for id, work_intervals in workcenters_work_intervals.items()
        }

        # print("work_hours.get(workcenter.resource_id.id, 0.0)",work_hours.get(workcenter.resource_id.id, 0.0))
        return {
            workcenter.id: {
                'value': planned_hours[workcenter],
                'custom_val': hours[workcenter] if hours[workcenter] else 0.0,
                'max_value': work_hours.get(workcenter.resource_id.id, 0.0),
            }
            for workcenter in workcenters
            
        }
