odoo.define('edp_job_planning.GanttView', function (require) {
    'use strict';

    console.log('hr gantt is loaded')
    const viewRegistry = require('web.view_registry');
    const GanttView = require('web_gantt.GanttView');
    const EdpGanttRenderer = require('edp_job_planning.GanttRenderer');

    const EdpGanttView = GanttView.extend({
        config: Object.assign({}, GanttView.prototype.config, {
            Renderer: EdpGanttRenderer,
        }),
    });

    viewRegistry.add('edp_gantt', EdpGanttView);
    return EdpGanttView;
});
