/** @odoo-module */
import { registry } from "@web/core/registry";
import { listView } from "@web/views/list/list_view";
import { ListController } from "@web/views/list/list_controller";
import { onMounted, useState, useEffect } from "@odoo/owl";

export class CollapsedFieldsListController extends ListController {
    async willStart() {
        this.done = false;
        await super.willStart();
    }

    /**
     * The purpose of this extension is to allow sections and notes in the one2many list
     * primarily used on Sales Orders and Invoices.
     *
     * @override
     */
    setup() {
        super.setup();
        this.state = useState({ collapsed: false });

        onMounted(async () => {
            if (!this.done) {
                await this.CollapseGroups();
                console.log("Collapse Done");
                this.state.collapsed = true;
            }
        });

        useEffect(
            async () => {
                if (!this.done && !this.state.collapsed) {
                    await this.CollapseGroups();
                    this.temp_function();
                    this.state.collapsed = true;
                }
            },
            () => [this.props.groupBy] // Runs when groupBy changes
        );
    }

    async CollapseGroups() {
        return new Promise((resolve) => {
            const caretEles = Array.from(document.getElementsByClassName("fa-caret-right"));
            if (this.props.groupBy.length === 2) {
                caretEles.forEach((ele) => ele.click());
            }
            resolve();
        });
    }

    temp_function() {
        const caretEles = Array.from(document.getElementsByClassName("fa-caret-right"));
        caretEles.forEach((ele) => ele.click());
        this.done = true;
    }
}

export const CollapsedFields = {
    ...listView,
    Controller: CollapsedFieldsListController,
};

registry.category("views").add("collapse_list", CollapsedFields);
