/** @odoo-module **/

import GanttModel from 'web_gantt.GanttModel';
import fieldUtils from 'web.field_utils';

GanttModel.include({
    /**
     * Recursive function to add progressBar info to rows grouped by the field.
     *
     * @private
     * @override
     */
    _addProgressBarInfo(field, rows, progressBarInfo) {
        this._super(...arguments);
        const rowsWithProgressBar = rows.filter((row) => row.progressBar);
        for (const row of rowsWithProgressBar) {
            row.progressBar.custom_val_formatted = fieldUtils.format.float(row.progressBar.custom_val, {'digits': [false, 0]});
            console.log('---custom_val_formatted--------',row.progressBar.custom_val_formatted)
        }
    },
});