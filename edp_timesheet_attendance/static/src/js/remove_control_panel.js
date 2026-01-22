/** @odoo-module */

import { FormController } from "@web/views/form/form_controller";
import { ControlPanel } from "@web/search/control_panel/control_panel";
import { registry } from "@web/core/registry";
import { formView } from "@web/views/form/form_view";
import { FormStatusIndicator } from "@web/views/form/form_status_indicator/form_status_indicator";

/**
 * This extension of the FormStatusIndicator is used to add a new indicator to the ones that already
 * exists. This new icon is used in the same way as the icon in Google Docs => indicate that all changes
 * have been committed to the DB.
 */
export class FormStatusIndicatorInherited extends FormStatusIndicator {
    static template = 'edp_timesheet_attendance.form_status_indicator';
}
export class FormControllPanelInherited extends ControlPanel {
    static template = "edp_timesheet_attendance.remove_form_control_panel";
}

export class RemoveControlPanel extends FormController {
    static components = { ...FormController.components, FormStatusIndicatorInherited };
}
// RemoveControlPanel.template = 'edp_timesheet_attendance.remove_form_control_panel_template';

export const RemoveControlPanelForm = {
    ...formView,
    Controller: RemoveControlPanel,
    ControlPanel: FormControllPanelInherited,
    
};

registry.category('views').add('remove_control_panel',RemoveControlPanelForm)
