import { Component } from '@web/core/Component';
import { useService } from '@web/core/service';
import { _t } from '@web/core/l10n';
import { ListRenderer } from "@web/views/list/list_renderer";
import { FormController } from '@web/views/form_controller';
import { formView } from "@web/views/form/form_view";
import { registry } from "@web/core/registry";


ListRenderer.include({
    init: function (parent, state, params) {
        this._super.apply(this, arguments);
        if (this.getParent() && this.getParent().mode !== 'edit') {
            this.creates = [];
            this.addTrashIcon = false;
        }
    },
});

FormController.include({
    async _onQuickEdit(event) {
        const dialog = await this.env.services.dialog.add(AlertDialog, {
            message: _t("Quick Edit action triggered."),
        });
    },
});