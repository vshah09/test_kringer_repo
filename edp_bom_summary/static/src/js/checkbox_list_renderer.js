/** @odoo-module */
import { registry } from "@web/core/registry";
import { ListRenderer } from "@web/views/list/list_renderer";
import { X2ManyField } from "@web/views/fields/x2many/x2many_field";
import { useService } from "@web/core/utils/hooks";
import { Component } from "@odoo/owl";

export class CheckboxHighlightedListRenderer extends ListRenderer {
    async willStart() {
        await super.willStart();
    }

    /**
     * The purpose of this extension is to allow sections and notes in the one2many list,
     * primarily used on Sales Orders and Invoices.
     *
     * @override
     */
    async onCellClick(record, column, ev) {
        if (ev.target.type === "checkbox") {
            record.update({ select_components: ev.target.checked });
        }
        return super.onCellClick(...arguments);
    }
}

export class CheckboxHighlighted extends X2ManyField {}

CheckboxHighlighted.components = {
    ...X2ManyField.components,
    ListRenderer: CheckboxHighlightedListRenderer,
};

registry.category("fields").add("checkbox_highlighted", CheckboxHighlighted);
