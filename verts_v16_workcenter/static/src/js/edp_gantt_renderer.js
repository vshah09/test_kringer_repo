odoo.define('verts_v16_workcenter.GanttRenderer', function (require) {
    'use strict';

    const GanttRenderer = require('web_gantt.GanttRenderer');
    const EdpGanttRow = require('verts_v16_workcenter.GanttRow');

    const EdpGanttRenderer = GanttRenderer.extend({
        config: Object.assign({}, GanttRenderer.prototype.config, {
            GanttRow: EdpGanttRow
        }),
    });

    return EdpGanttRenderer;
});
