odoo.define('edp_cost_analysis.tree_view_expand', function (require) {
    "use strict";

    const ListController = require('web.ListController');
    const patchMixin = require('web.patchMixin');

    patchMixin(ListController.prototype, 'edp_cost_analysis.tree_view_expand', {
        setup() {
            this._super(...arguments);
        },
        async willStart() {
            const result = await this._super(...arguments);
            if (this.props.viewType === 'list') {
                this.props.arch.attrs.default_group_by = 'job_order_id';
            }
            return result;
        },
    });
});
