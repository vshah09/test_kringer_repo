/* @odoo-module */

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useState } from "@odoo/owl";
import { _t } from "web.core";

import { GanttRow } from "web_gantt.GanttRow";  // Importing the original GanttRow class

export class EdpGanttRow extends Component {
    // Optional template binding if needed
    // static template = "GanttView.Row";

    state = useState({
        progressBar: { custom_val_formatted: '', value_formatted: '', max_value_formatted: '' },
    });

    // Initialize the state and setup
    constructor(parent, pillsInfo, viewInfo, options) {
        super(parent);
        this.pillsInfo = pillsInfo;
        this.viewInfo = viewInfo;
        this.options = options;
    }

    // Event handler for clicking on the work center
    onClick_WorkCenter(ev) {
        if (this.groupedByField !== 'workcenter_id') {
            return;
        }

        ev.preventDefault();
        let view_id = 0;

        fetch('/workcenter_gantt_view_id')
            .then(response => response.json())
            .then(data => {
                view_id = data['view_id'];
                this.doAction({
                    type: 'ir.actions.act_window',
                    name: _t(this.name),
                    target: 'new',
                    res_id: this.resId,
                    res_model: 'mrp.workcenter',
                    views: [[view_id, 'form']],
                }).then(() => {
                    const employee_span = document.querySelector('.o_wrap_input div[name="employee_hours"] span');
                    const planned_span = document.querySelector('.o_wrap_input div[name="planned_hours"] span');
                    const total_span = document.querySelector('.o_wrap_input div[name="total_hours"] span');

                    if (employee_span) {
                        employee_span.textContent = this.state.progressBar.custom_val_formatted;
                    }
                    if (planned_span) {
                        planned_span.textContent = this.state.progressBar.value_formatted;
                    }
                    if (total_span) {
                        total_span.textContent = this.state.progressBar.max_value_formatted;
                    }
                });
            })
            .catch(error => {
                console.error("Error:", error);
            });
    }

    // This component has a `render` method automatically handled by OWL. You can customize this if necessary.
}

// Register the custom GanttRow in the OWL registry
registry.category('actions').add('verts_v16_workcenter.GanttRow', EdpGanttRow);

