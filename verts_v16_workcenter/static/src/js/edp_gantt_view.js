odoo.define('verts_v16_workcenter.GanttView', function (require) {
    'use strict';

    const viewRegistry = require('web.view_registry');
    const GanttView = require('web_gantt.GanttView');
    const EdpGanttRenderer = require('verts_v16_workcenter.GanttRenderer');

    const EdpGanttView = GanttView.extend({
        config: Object.assign({}, GanttView.prototype.config, {
            Renderer: EdpGanttRenderer,
        }),
    });

    viewRegistry.add('edp_gantt', EdpGanttView);
    return EdpGanttView;
});
