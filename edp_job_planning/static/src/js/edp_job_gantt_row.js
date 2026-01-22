odoo.define('edp_job_planning.JobGanttRow', function (require) {
    'use strict';
    // Manufacturing Planning By Job order would not be dropped in different row 
    // (which could be either different station or different detail or different job) 
    var core = require('web.core');
    var _t = core._t;
    const GanttRow = require('web_gantt.GanttRow');
    var { WarningDialog } = require("@web/legacy/js/_deprecated/crash_manager_warning_dialog");
    const EdpJobGanttRow = GanttRow.extend({
        template: 'GanttView.Row',
        events: Object.assign({ }, GanttRow.prototype.events || { }, {
            'click .o_gantt_row_title'  : 'onclick_job_order_id',
        }),
        /**
         * @override
         */
        init(parent, pillsInfo, viewInfo, options) {
            this._super(...arguments);
            var self = this
        },

        /**
         * When click on operation
         *
         * @private
         * @param {MouseEvent} ev
         */
        /* The `onclick_job_order_id` function is an event handler that is triggered when the user clicks
        on the `.o_gantt_row_title` element. */
        onclick_job_order_id: function(ev){
            ev.preventDefault();
            var self = this;
            console.log("this is clicked for certain row")
            console.log(this)
            console.log(ev)
            if (this.groupedByField =='job_order_id' &&  !this.isGroup){
                this.do_action({
                    type: 'ir.actions.act_window',
                    name: _t("Job Workorder Planner"),
                    target: 'new',
                    res_model:  'work.order.wizard',
                    views: [[false, 'form']],
                    context: { default_job_order_id : this.resId }
                });
            }
        },

        
        _saveDragChanges: function (pillId, diff, oldRowId, newRowId, action) {
            
            // When user tries to change the row in gantt view it would trigger which will restrict updating the fields of workorder
            if (oldRowId !== newRowId){
                new WarningDialog(self, {
                    title: _t("Work Order Assignment Error"),
                }, {
                    message: _t("The Workorder Can not be assigned to another Job Order or Detail No or Work Station.")
                }).open();
                return
            }
            else{
                // It will call parent method which would update the day or width of the workorder slot
                this._super(pillId, diff, oldRowId, newRowId, action); // Call the parent method.
            }
        },
    });

    return EdpJobGanttRow;
});
