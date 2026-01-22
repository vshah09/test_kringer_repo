/** @odoo-module **/

import { user } from "@web/core/user";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { KanbanController } from "@web/views/kanban/kanban_controller";
import { onWillStart } from "@odoo/owl";

patch(KanbanController.prototype, {
  setup() {
    super.setup();
    this.notification = useService("notification");
    this.actionService = useService("action");
    onWillStart(async () => {
      this.isOneGoMoUser = await user.hasGroup("verts_v16_kringer_order.group_one_go_mo");
    });
  },
});
