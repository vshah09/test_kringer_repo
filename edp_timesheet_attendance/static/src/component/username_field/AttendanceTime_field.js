/** @odoo-module */

import { registry } from "@web/core/registry";
import { CharField , charField} from "@web/views/fields/char/char_field";
import { useService } from "@web/core/utils/hooks";
import { useState } from "@odoo/owl";

export class AttendanceTimeField extends CharField {
    static template = "edp_timesheet_attendance.AttendanceTimeField";
    // static supportedTypes = ["char"];
    setup() {
        super.setup();
        this.orm = useService("orm");
        // this.rpc = useService("rpc");
        this.action = useService("action");
        this.state = useState({ show: true });
    }

    get ColorType() {
        let type = 0;
        const current_record = this.props.record;

        if (this.props.name === "date_start_hh_mm") {
            if (current_record.data.start_status === "late") {
                type = current_record.data.got_late_early_start_flag_approval ? 1 : 2;
            } else if (current_record.data.start_status === "early") {
                type = current_record.data.got_late_early_start_flag_approval ? 1 : 3;
            }
        }

        if (this.props.name === "date_end_hh_mm" && current_record.data.end_status === "late") {
            type = current_record.data.got_late_early_end_flag_approval ? 1 : 3;
        }

        return type;
    }

    get ShowFlag() {
        const current_record = this.props.record;
        if (this.props.name === "date_start_hh_mm") {
            return ["late", "early"].includes(current_record.data.start_status);
        }
        if (this.props.name === "date_end_hh_mm") {
            return current_record.data.end_status === "late";
        }
        return false;
    }

    get emailDomain() {
        return this.props.record.data.email?.split("@")[1] || "";
    }

    async ViewAction(ev) {
        ev.stopPropagation();
        ev.preventDefault();
        await this.openView();
    }

    async openView() {
        var current_record = this.props.record
        if (this.props.name == 'date_start_hh_mm'){
            if (current_record.data.start_status == 'late'){
                var action1 = await this.orm.call('edp.hr.timesheet.attendance.report', "action_late_start_approval", [[this.props.record.resId]], {});
                this.action.doAction(action1);
            }
            if (current_record.data.start_status == 'early'){
                var action1 = await this.orm.call('edp.hr.timesheet.attendance.report', "action_early_start_approval", [[this.props.record.resId]], {});
                this.action.doAction(action1);
            }   
        }
        if(this.props.name == 'date_end_hh_mm'){
            if (current_record.data.end_status == 'late'){
                var action1 = await this.orm.call('edp.hr.timesheet.attendance.report', "action_late_finish_approval", [[this.props.record.resId]], {});
                this.action.doAction(action1);
            }
        }        
    }

    async OLDopenView() {
        const current_record = this.props.record;
        let action = null;

        if (this.props.name === "date_start_hh_mm") {
            if (current_record.data.start_status === "late") {
                action = await this.orm.call("edp.hr.timesheet.attendance.report", "action_late_start_approval", [[this.props.record.resId]]);
            } else if (current_record.data.start_status === "early") {
                action = await this.orm.call("edp.hr.timesheet.attendance.report", "action_early_start_approval", [[this.props.record.resId]]);
            }
        }

        if (this.props.name === "date_end_hh_mm" && current_record.data.end_status === "late") {
            action = await this.orm.call("edp.hr.timesheet.attendance.report", "action_late_finish_approval", [[this.props.record.resId]]);
        }

        // if (action) {
        //     this.action.doAction(action);
        // }
    }
}

// AttendanceTimeField.template = "temp_app.AttendanceTimeField";
// AttendanceTimeField.supportedTypes = ["char"];
// AttendanceTimeField.components = { CharField };



export const AttendanceTimeWidget = {
    ...charField,
    component: AttendanceTimeField,
};


// Register field in Odoo 17+
registry.category("fields").add("AttendanceTime", AttendanceTimeWidget);
