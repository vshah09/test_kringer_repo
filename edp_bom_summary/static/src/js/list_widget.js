/** @odoo-module **/

import DraggableO2mColumn from '@essex_weld_custom_view/js/list_widget';
import session from 'web.session';
import { FormRenderer } from 'web.FormRenderer';

// Extend DraggableRenderer with custom row click behavior
DraggableO2mColumn.DraggableRenderer.include({
    events: _.extend({}, DraggableO2mColumn.DraggableRenderer.prototype.events, {
        'click tbody tr td': '_onRowCellClicked',
    }),

    _onRowCellClicked: function (ev) {
        // Store the session value based on the clicked cell's class
        session.prepOperationColumn = $(ev.target).hasClass('prep_operations');
    },
});

// Extend FormRenderer to activate the correct tab based on session state
FormRenderer.include({
    async _activateFirstVisibleTab(tabs) {
        // Check the session variable to decide which tab to autofocus
        const activateTab = tabs.filter(tab => tab.node.attrs.name === 'prep_labour_page');
        
        if (activateTab.length !== 0) {
            // Set autofocus based on session value
            activateTab[0].node.attrs.autofocus = session.prepOperationColumn ? 'autofocus' : false;
        }

        // Call the original _activateFirstVisibleTab method
        await this._super(...arguments);

        // Reset the session state after handling tab focus
        session.prepOperationColumn = false;
    }
});
