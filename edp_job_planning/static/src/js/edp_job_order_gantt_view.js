odoo.define('edp_job_planning.JobGanttView', function (require) {
    'use strict';
    // creating custom EdpJobGanttView to let user restrict the dragging and dropping of a workrder slot
    //  to another work station or another job or another detail.
    const viewRegistry = require('web.view_registry');
    const GanttView = require('web_gantt.GanttView');
    const EdpJobGanttRenderer = require('edp_job_planning.JobGanttRenderer');

    const EdpJobGanttView = GanttView.extend({
        config: Object.assign({}, GanttView.prototype.config, {
            Renderer: EdpJobGanttRenderer,
        }),
    });

    viewRegistry.add('edp_job_gantt', EdpJobGanttView);
    return EdpJobGanttView;
});
