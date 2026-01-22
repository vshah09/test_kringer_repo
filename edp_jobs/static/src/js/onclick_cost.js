odoo.define('edp_jobs.onclick_cost', function (require) {
    "use strict";

    var ListController = require('web.ListController');
    var core = require('web.core');
    var _t = core._t;
    console.log("Clicked on actual_material_cost field of record with ID: this is loaded")
    ListController.include({
        _onOpenRecord: function (event) {
            var recordID = $(event.currentTarget).data('id');
            var fieldName = $(event.target).data('field');
            if (fieldName === 'actual_material_cost') {
                // Handle the click on actual_material_cost field
                event.preventDefault();
                event.stopPropagation();
                // Implement your desired action here
                // For example, show a message or perform custom logic
                console.log("Clicked on actual_material_cost field of record with ID:", recordID);
            } else {
                this._super.apply(this, arguments);
            }
        },
    });

});
