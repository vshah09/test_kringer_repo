odoo.define('edp_sales_module.custom_tree_view', function (require) {
    "use strict";

    var ListView = require('web.ListView');

    ListView.include({
        _renderBodyCell: function (record, node, index, options) {
            // Call the parent method
            this._super.apply(this, arguments);

            // Hide delete icon for specific records
            if (record.data.display_type === 'line_section') {
                var rowEl = this.$('tbody tr[data-id="' + record.id + '"]');
                rowEl.find('.o_data_row_delete_button').hide();
            }
        },
    });
});
