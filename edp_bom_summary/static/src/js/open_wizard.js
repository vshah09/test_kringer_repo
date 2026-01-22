// odoo.define('edp_bom_summary.open_wizard', function (require) {
//     "use strict";
    
//     var core = require('web.core');
//     var Model = require('web.Model');
//     console.log("Open WIzard is loaded")

//     var FormController = require('web.FormController');
//     var ExtendFormController = FormController.include({
//         saveRecord: function(){
//             console.log("This function would be triggered when someone will click on the form save")
//             var res = this._super.apply(this,arguments);
//             this.do_notify('success','record saved')
//             return res;
//         }
//     })




//     function openWizard(recordId) {
//         console.log("It is triggering js code")
//         // Perform necessary actions to open the wizard using the recordId
//         // For example, you can use the Odoo Model to call the server-side method
//         var model = new Model('your.model.name');
//         model.call('open_wizard', [recordId])
//             .then(function (result) {
//                 // Handle the result if needed
//             });
//     }

//     return {
//         openWizard: openWizard,
//     };
// });

/** @odoo-module **/

import { FormController } from 'web.FormController';
import { Model } from 'web.Model';
import { core } from 'web.core';

const _t = core._t;

console.log("Open Wizard is loaded");

const ExtendFormController = FormController.include({
    saveRecord: function () {
        console.log("This function would be triggered when someone clicks on the form save");
        const res = this._super.apply(this, arguments);
        this.do_notify(_t('Success'), _t('Record saved'));
        return res;
    }
});

function openWizard(recordId) {
    console.log("It is triggering JS code to open the wizard");
    // Perform necessary actions to open the wizard using the recordId
    // Use the Odoo Model to call the server-side method
    const model = new Model('your.model.name');
    model.call('open_wizard', [recordId])
        .then(function (result) {
            // Handle the result from the server-side function if needed
            console.log(result);
        }).catch(function (error) {
            console.error('Error opening wizard:', error);
        });
}

export { openWizard };

