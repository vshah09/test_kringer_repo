odoo.define('edp_timesheet_attendance.edp_my_attendances', function (require) {
    'use strict';

    var core = require('web.core');    
    var _t = core._t;
    var rpc = require('web.rpc');
    var web_client = require('web.web_client');
    var MyAttendances = require('hr_attendance.my_attendances');
    const session = require('web.session');
    var EdpMyAttendances  = MyAttendances.extend({

        /**
         * @override
         */
        willStart: function () {
            var self = this;
            console.log("self.job_title"+session.uid)
            return this._super.apply(this, arguments).then(function () {
                // Fetch employee data including job title
                return self._fetchEmployeeData();
            });


            // var isGeneralEmployee = (self.job_title === 'Engineer' || self.job_title === 'Design Engineer');
            // self.is_general_employee = isGeneralEmployee;

            // // var def = session.user_has_group('base_user_role.group_General_Employee').then(function(has_group) {
            // //     self.is_general_employee = has_group;
            // // });
            // return this._super.apply(this, arguments);
        },
            /**
         * Fetch employee data including job title
         */
        _fetchEmployeeData: function () {
            var self = this;
            return rpc.query({
                model: 'hr.employee',
                method: 'search_read',
                domain: [['user_id', '=', session.uid]],
                fields: ['job_title'],
            }).then(function (employees) {
                if (employees.length > 0) {
                    // Assuming there's only one employee per user
                    self.job_title = employees[0].job_title;
                    var isGeneralEmployee = true;
                    if (self.job_title === 'Engineer' || self.job_title === 'Design Engineer' || self.job_title === 'Controller' || self.job_title === 'Purchasing' || self.job_title === 'Program Manager' || self.job_title === 'Estimator' || self.job_title === 'Administrative Assistant' ){
                        isGeneralEmployee = false;
                    }

                    self.is_general_employee = isGeneralEmployee;
                    // Now you can use self.job_title as needed
                    console.log("Job Title:", self.job_title);

                    console.log("is_general_employee", self.is_general_employee);
                } else {
                    console.error('Employee data not found for the current user.');
                }
            });
        },
        events: _.extend({}, MyAttendances.prototype.events, {
            "click .o_hr_attendance_button_dismiss_station": 'open_work_station',
            "click .o_hr_attendance_button_open_my_tasks": 'open_my_tasks',
        }),

        open_work_station: function() {
            this.do_action('mrp.mrp_workcenter_kanban_action',{clear_breadcrumbs: true})
        },
        open_my_tasks: function() {
            console.log('')
            // this.do_action('project.action_view_all_task',{clear_breadcrumbs: true})
            this.do_action('edp_project.action_project_view_allTask',{clear_breadcrumbs: true})
        },
        update_attendance: function () {
            var self = this;
            this._rpc({
                    model: 'hr.employee',
                    method: 'attendance_manual',
                    args: [[self.employee.id], 'edp_timesheet_attendance.hr_attendance_action_my_attendances'],
                    context: session.user_context,
                })
                .then(function(result) {
                    if (result.action) {
                        self.do_action(result.action);
                    } else if (result.warning) {
                        self.displayNotification({ title: result.warning, type: 'danger' });
                    }
                });
        },
        
    });

    core.action_registry.add('edp_hr_attendance_my_attendances', EdpMyAttendances);
    return EdpMyAttendances;

});






// code used for testing in update_attendance function of hr_attendance

// .then(function(result) {
//     var originalResult; 
//     console.log(result)
//     if (result.action) {
//         originalResult = result;  
//         // self.do_action('hr_attendance.hr_employee_attendance_action_kanban');
//         var attendanceAction = {
//             type: 'ir.actions.act_window',
//             name: _t('Hello'),
//             target: 'new',
//             res_id: result.action.attendance['id'],
//             res_model: 'hr.attendance',
//             views: [[false, 'form']],
//         };

//         console.log('Before first action:', result);
//         console.log(self);
//         self.do_action(attendanceAction).then(function(result) {
//             console.log('After first action:', result);
//             setTimeout(function() {
//                 if (originalResult && originalResult.action) {
//                     // Perform the action with result.action again
//                     self.do_action(originalResult.action);
//                 } else {
//                     console.error('Second action result or action is undefined.');
//                 }
//             }, 5000);
//         });