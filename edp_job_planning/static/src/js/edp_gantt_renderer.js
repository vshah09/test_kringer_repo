odoo.define('edp_job_planning.GanttRenderer', function (require) {
    'use strict';

    const GanttRenderer = require('web_gantt.GanttRenderer');
    const EdpGanttRow = require('edp_job_planning.GanttRow');

    const EdpGanttRenderer = GanttRenderer.extend({
        config: Object.assign({}, GanttRenderer.prototype.config, {
            GanttRow: EdpGanttRow
        }),
    });

    return EdpGanttRenderer;
});
