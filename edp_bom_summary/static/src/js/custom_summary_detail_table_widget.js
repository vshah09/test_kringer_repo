/** @odoo-module */
import { registry } from "@web/core/registry";
import { ListRenderer } from "@web/views/list/list_renderer";
import { X2ManyField,x2ManyField } from "@web/views/fields/x2many/x2many_field";
import { useService } from "@web/core/utils/hooks";

export class SummaryDetailTableListRenderer extends ListRenderer {
    setup() {
        super.setup();
        this.actionService = useService("action");
        // this.routerService = useService("router");
    }

    async open_wizard(name,bom_id) {
        console.log("Opening wizard for:", name);
        
        const name_mapping = {
            "prep_labour": "prep_labour_calc",
            "assembly_labour": "assembly_labour_calc",
            "material_cost": "material_cost_page",
            "material_markup_cost": "material_markup_cost",
            "labour_markup_cost": "labour_markup_cost",
            "commissions": "commission_cost_page",
            "freight_cost": "other_cost_page",
            "duty_cost": "other_cost_page",
            "brokerage_cost": "other_cost_page",
            "engineering_task": "other_cost_page",
            "shop_floor_task": "other_cost_page",
            "basic_selling_price": "other_cost_page",
        };

        try {
            await this.actionService.doAction({
                name: "Bom Cost Calculation",
                type: "ir.actions.act_window",
                res_model: "prep.labour.calculation.wizard",
                target: "new",
                views: [[false, "form"]],
                context: {
                    parent_id: bom_id,
                },
            });

            const element = document.querySelector(`[name="${name_mapping[name]}"]`);
            if (element) {
                element.click();
            }
        } catch (error) {
            console.error("Error executing the action:", error);
        }
    }

    async onCellClicked(record, column, ev) {
        console.log("value"+ev.target.checked)
        const array = ['Quoted Price', 'Incoming Material Cost(Include Tariff)', 'Incoming Tariff Price', 'Outgoing Tariff Price'];

        if (!array.includes(record.data['name'])) {  // If name is NOT in the array
            console.log(record);
            this.open_wizard(record.data['summary_detail_type'],record.data['bom_id'][0]);
        } else {
            super.onCellClicked(record, column, ev);
        }
        
        // console.log("==================================================")
    }
}

export class SummaryDetailTableO2m extends X2ManyField {
    static components = {
        ...X2ManyField.components,
        ListRenderer: SummaryDetailTableListRenderer,
    };
}

export const SummaryDetailTableO2mComponent = {
    ...x2ManyField,
    component: SummaryDetailTableO2m,
};

registry.category("fields").add("summary_detail_table_widget", SummaryDetailTableO2mComponent);
