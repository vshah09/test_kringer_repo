odoo.define('edp_job_planning.GanttRow', function (require) {
    'use strict';
    var core = require('web.core');
    var _t = core._t;
    const GanttRow = require('web_gantt.GanttRow');
    const EdpGanttRow = GanttRow.extend({
        template: 'GanttView.Row',
        events: Object.assign({ }, GanttRow.prototype.events || { }, {
            'click .o_gantt_row_title'  : 'onClick_WorkCenter',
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
        /* The `onClick_WorkCenter` function is an event handler that is triggered when the user clicks
        on the `.o_gantt_row_title` element. */
        onClick_WorkCenter: function(ev){
            if (this.groupedByField !=='workcenter_id'){
                return
            }
            ev.preventDefault();
            var self = this;
            let view_id = 0
            fetch(`/workcenter_gantt_view_id`)
              .then(response => response.json())
              .then(data => {
                // Fetched View Id from controller 
                view_id = data['view_id']
                self.do_action({
                    type: 'ir.actions.act_window',
                    name: _t(this.name),
                    target: 'new',
                    res_id: this.resId,
                    res_model:  'mrp.workcenter',
                    views: [[view_id, 'form']],
                });
            })
              .catch(error => {
                console.error("Error:", error);
              });
        },
    });

    return EdpGanttRow;
});
