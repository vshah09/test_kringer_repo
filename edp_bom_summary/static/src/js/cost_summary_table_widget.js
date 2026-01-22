/** @odoo-module **/

import { registry } from "@web/core/registry";
import { X2ManyField } from "@web/views/fields/x2many/x2many_field";
import { ListRenderer } from "@web/views/list/list_renderer";

export class O2mCostSummaryRenderer extends ListRenderer {
    
    async setRowMode(recordID, mode) {
        let record = this._getRecord(recordID);
        if (!record) return Promise.resolve();

        const editMode = mode === "edit";
        let $row = this._getRow(recordID);
        this.currentRow = editMode ? $row.prop("rowIndex") - 1 : null;
        let $tds = $row.children(".o_data_cell");

        const options = {
            renderInvisible: editMode,
            renderWidgets: editMode,
            mode: editMode ? "edit" : "readonly",
        };

        for (let colIndex in this.columns) {
            let node = this.columns[colIndex];
            let $td = $tds.eq(colIndex);
            let $newTd = this._renderBodyCell(record, node, colIndex, options);

            if ($newTd) {
                if (editMode) {
                    if (["rate", "is_enable", "vehicle_type_id"].includes(node.attrs.name)) {
                        $tds.eq(1).replaceWith($newTd);
                    } else {
                        $td.empty().append($newTd.contents());
                    }
                } else {
                    if (["rate", "is_enable", "vehicle_type_id"].includes(node.attrs.name)) {
                        $tds.eq(1).replaceWith($newTd);
                    } else {
                        $td.replaceWith($newTd);
                    }
                }
            }
        }

        $row.toggleClass("o_selected_row", editMode);
        return Promise.resolve();
    }

    _renderBodyCell(record, node, colIndex, options) {
        if (
            ["include_actual_freight", "stackable_rack"].includes(record.data.cost_rate_type) &&
            ["rate", "vehicle_type_id"].includes(node.attrs.name)
        ) {
            return;
        } else if (record.data.cost_rate_type === "vehicle_type" && ["rate", "is_enable"].includes(node.attrs.name)) {
            return;
        } else if (!["include_actual_freight", "stackable_rack", "vehicle_type"].includes(record.data.cost_rate_type)) {
            if (["is_enable", "vehicle_type_id"].includes(node.attrs.name)) {
                return;
            }
        }
        return super._renderBodyCell(record, node, colIndex, options);
    }

    _renderHeaderCell(node) {
        if (["is_enable", "vehicle_type_id"].includes(node.attrs.name)) {
            return;
        }
        return super._renderHeaderCell(node);
    }

    _renderAggregateCells(aggregateValues) {
        let res = super._renderAggregateCells(aggregateValues);
        res.pop();
        res.pop();
        return res;
    }
}

export class O2mCostSummaryWidget extends X2ManyField {}
O2mCostSummaryWidget.components = {
    ...X2ManyField.components,
    ListRenderer: O2mCostSummaryRenderer,
};

registry.category("fields").add("one2many_cost_summary_widget", O2mCostSummaryWidget);
