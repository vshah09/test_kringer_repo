odoo.define('essex_weld_bom.form_widgets', function (require) {
    "use strict";

    var core = require('web.core');
    var fieldRegistry = require('web.field_registry');
    var Dialog = require('web.Dialog');
    var FieldOne2Many = require('web.relational_fields').FieldOne2Many;
    var _t = core._t;

    var One2manyDelete = FieldOne2Many.extend({
        // To raise the warning on deletion of the BOM lines
        _onRemoveRecord: function (ev) {
            ev.stopPropagation();
            var self = this;
            var delete_arguments = arguments;
            var id = ev.data.id;
            var $row = _.find(this.recordData.bom_line_ids.data, function (record) {
                    return record.id === id;
                });
            var delete_super = this._super;
            Dialog.confirm(this, _t("Are you sure you want to delete this record ? \n Detail No:") + $row.data.detail_no, {
                confirm_callback: function () {
                    delete_super.apply(self, delete_arguments);
                }
            });
        }
    });

    fieldRegistry.add('one2many_delete', One2manyDelete);
});
