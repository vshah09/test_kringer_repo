odoo.define('edp_job_planning.JobGanttRenderer', function (require) {
    'use strict';
    // creating custom EdpJobGanttRenderer to let user restrict the dragging and dropping of a workrder slot
    // to another work station of another job or detail by using custom JobGanttRow
    const GanttRenderer = require('web_gantt.GanttRenderer');
    const EdpJobGanttRow = require('edp_job_planning.JobGanttRow');

    const EdpJobGanttRenderer = GanttRenderer.extend({
        config: Object.assign({}, GanttRenderer.prototype.config, {
            GanttRow: EdpJobGanttRow
        }),
    });

    return EdpJobGanttRenderer;
});
