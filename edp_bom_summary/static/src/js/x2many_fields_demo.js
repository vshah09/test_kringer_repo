/** @odoo-module **/

import { makeContext } from "@web/core/context";
import { registry } from "@web/core/registry";
import { Pager } from "@web/core/pager/pager";
import { sprintf } from "@web/core/utils/strings";
import {
    useActiveActions,
    useAddInlineRecord,
    useOpenX2ManyRecord,
    useSelectCreate,
    useX2ManyCrud,
} from "@web/views/fields/relational_utils";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { KanbanRenderer } from "@web/views/kanban/kanban_renderer";
import { ListRenderer } from "@web/views/list/list_renderer";
import { evalDomain } from "@web/views/utils";
import { _lt } from "@web/core/l10n/translation";
import { X2ManyField,x2ManyField } from "@web/views/fields/x2many/x2many_field";
import { Component } from "@odoo/owl";

export class CustomX2ManyField extends X2ManyField {
    setup(){
        console.log("custom x2mnay field module ")
        super.setup();
    }
    async openRecord(record) {
        const readonlyMode = this.props.readonly || (record.data.liquid_sub_categ === 'ISO');
        return this._openRecord({ record, mode: readonlyMode ? "readonly" : "edit" });
        // return this._openRecord({ record, mode: this.props.readonly ? "readonly" : "edit" });
    }
}
// CustomX2ManyField.components = { Pager, KanbanRenderer, ListRenderer };
// CustomX2ManyField.props = {
//     ...standardFieldProps,
//     addLabel: { type: String, optional: true },
//     editable: { type: String, optional: true },
// };
// CustomX2ManyField.supportedTypes = ["one2many", "many2many"];
// CustomX2ManyField.displayName = _lt("Relational table");
// CustomX2ManyField.template = "web.X2ManyField";
// CustomX2ManyField.useSubView = true;
// CustomX2ManyField.extractProps = ({ attrs }) => {
//     return {
//         addLabel: attrs["add-label"],
//     };
// };

// registry.category("fields").add("custom_one2many", CustomX2ManyField);


export const CustomX2ManyFieldComponent = {
    ...x2ManyField,
    component: CustomX2ManyField,
}

registry.category("fields").add("custom_one2many", CustomX2ManyFieldComponent);




