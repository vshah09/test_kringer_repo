// odoo.define('edp_bom_summary.summary_detail_group', function (require) {
//     'use strict';

//     var core = require('web.core');
//     var _t = core._t;

//     $(document).ready(function () {
//         // Get the group element by its ID
//         var $group = $('#summary_detail_group');

//         // Attach a click event handler to the string element within the group
//         $group.find('.o_group_header span').on('click', function () {
//             // Perform your desired action here
//             console.log('Group string clicked');

//             // You can also trigger a specific action by using Odoo's framework
//             // Example: Trigger an action that opens a specific view
//             core.bus.trigger('do_action', {
//                 type: 'ir.actions.act_window',
//                 res_model: 'your.model',
//                 views: [[false, 'form']],
//                 target: 'new',
//             });
//         });
//     });
// });

odoo.define('edp_bom_summary.summary_detail_group', function (require) {
    'use strict';

    var core = require('web.core');
    var bus = require('web.core').bus;
    var _t = core._t;

    $(document).ready(function () {
        // Get the group element by its ID
        var $group = $('#summary_detail_group');

        // Attach a click event handler to the string element within the group
        $group.find('.o_group_header span').on('click', function () {
            // Perform your desired action here
            console.log('Group string clicked');

            // Trigger an action using Odoo's framework (updated for Odoo 18)
            bus.trigger('do_action', {
                type: 'ir.actions.act_window',
                res_model: 'your.model',
                views: [[false, 'form']],
                target: 'new',
            });
        });
    });
});
