/** @odoo-module */

import { KanbanController } from "@web/views/kanban/kanban_controller";
import { registry } from '@web/core/registry';
import { kanbanView } from '@web/views/kanban/kanban_view';

export class MrpKanbanController extends KanbanController {
   
   setup() {
       super.setup();
   }

   OnTestClick() {
       this.actionService.doAction({
         type: 'ir.actions.act_window',
          res_model: 'mrp.production',
          name:'One Go Mo',
          view_mode: 'list,kanban,form,calendar,pivot,graph',
          view_type: 'form',
          domain:[['one_go_mo', '=', true]],
          views: [[false, "list"], [false, "kanban"], [false, "form"]],
          context: {
               'search_default_todo': true,
               'edit': 0,
               'create': 0,
               'delete': 0
         }
      });
   }
}

export const KanbanControllerView = {
      ...kanbanView,
      Controller: MrpKanbanController,
      buttonTemplate: "mrp.KanbanView.Buttons"
}
registry.category("views").add("button_in_kanban",KanbanControllerView );
