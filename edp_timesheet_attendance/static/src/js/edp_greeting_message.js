
import { renderToElement } from "@web/core/utils/render";
import publicWidget from "@web/legacy/js/public/public_widget";
import { debounce } from "@web/core/utils/timing";
import { rpc } from "@web/core/network/rpc";

odoo.define('edp_timesheet_attendance.edp_greeting_message', function (require) {
    'use strict';

    var core = require('web.core');    
    var _t = core._t;
    var rpc = require('web.rpc');
    var web_client = require('web.web_client');
    var GreetingMessage = require('hr_attendance.greeting_message');
    
    var EdpGreetingMessage  = GreetingMessage.extend({

        events: _.extend({}, GreetingMessage.prototype.events, {
            "click .o_hr_attendance_button_dismiss_review": 'perform_action',
            "click .o_hr_attendance_button_dismiss_station": 'open_work_station',
            "click .o_hr_attendance_button_open_my_tasks": 'open_my_tasks',
        }),
        
        init: function(parent, action) { {
                this._super(...arguments);
                console.log("It will be printed wheneever we are refreshing the website")
                this.total_overtime_float = 0
                var self = this
                this.is_general_employee = action.is_general_employee
            }
        }, 
        open_work_station: function() {
            let menu_id = 0
            rpc.query({
                model: 'ir.ui.menu',
                method: 'search_read',
                fields: ['id', 'name'],
                domain: [['name', '=', "Manufacturing"]],
                limit:1, // Retrieve only the 'name' field
            }).then(function(menuRecords) {
                console.log(menuRecords)
                menuRecords.forEach(function(record) {
                    console.log(record.id)
                });
                menu_id = menuRecords[0].id
            });
            var self = this
            // clearTimeout(this.return_to_main_menu);
            this.do_action('mrp.mrp_workcenter_kanban_action',{clear_breadcrumbs: true}).then(()=>{
                console.log("now we will perform this action")
                    // var newMenuId = 'new_menu_id';
                    // var currentHash = window.location.hash;
                    // var newHash = currentHash.replace(/menu_id=[^&]*/, 'menu_id=' + 377);
                    // window.location.hash = newHash;
                    // window.location.reload()
            });
            // document.querySelector('.o_menu_toggle').click();
            // var element = document.querySelector('a.o_menuitem[data-menu-xmlid="mrp.menu_mrp_root"]');
            // setTimeout(() =>element.click(),1000);
        },
        open_my_tasks: function() {
            console.log('')
            // this.do_action('project.action_view_all_task',{clear_breadcrumbs: true})
            this.do_action('edp_project.action_project_view_allTask',{clear_breadcrumbs: true})
        },
        perform_action: function(e){
            var self = this;
            var attendanceAction = {
                    type: 'ir.actions.act_window',
                    name: _t('Atteendance Notes'),
                    target: 'new',
                    // res_id:this.attendance['id'],
                    res_model: 'attendance.refuse.submit.wizard',
                    views: [[false, 'form']],
                    context: {
                        'attendance_id':this.attendance['id'],
                    },
                };
                // await this._asyncDoAction(attendanceAction);
                console.log("the action is being performed")
                self.do_action(attendanceAction).then(()=>{
                    clearTimeout(this.return_to_main_menu);
                    this.check_dialog_presence_id = setInterval(this.checkDialogPresence.bind(this), 5000);  
                })
                // setTimeout(()=>self.do_action(attendanceAction),1000) ;
                console.log("the action is perfomed")
                // this.do_action(this.next_action, {clear_breadcrumbs: true});
        },
        checkDialogPresence: function () {
            var dialogElement = document.querySelector('.o_dialog');
            
            if (dialogElement) {
                // Reset your timeout or perform any action here
            } else {
                // Print a message when the form view is not found
                console.log("Form view not found");
                this.do_action(this.next_action, {clear_breadcrumbs: true});
                clearInterval(this.check_dialog_presence_id,5000)
            }
        }
    
    });

    core.action_registry.add('edp_hr_attendance_greeting_message', EdpGreetingMessage);
    return EdpGreetingMessage;

});

