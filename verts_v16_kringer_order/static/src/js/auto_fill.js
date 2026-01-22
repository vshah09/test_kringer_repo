/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";
import { useInputField } from "@web/views/fields/input_field_hook";
import { Component, useRef } from "@odoo/owl";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

/*
 * We define this module for getting data from controller and pass to frontend
 *
 */
export class FieldAutoFill extends Component {
  static template = "verts_v16_kringer_order.FieldAutoFill";

  static props = {
    ...standardFieldProps,
    type: { type: String, optional: true },
  };

  static defaultProps = {
    type: "char",
  };

  setup() {
    this.dialog = useService("dialog");
    this.input = useRef("input_data");
    useInputField({
      getValue: () => this.props.record.data[this.props.name] || "",
      refName: "input_data",
    });
  }

  /**
   *
   * @param {MouseEvent} ev
   */
  _onKeyup(ev) {
    console.log(ev);
    console.log(this);
    var value = ev.currentTarget.value;
    var model = this.env.model.env.searchModel.resModel;
    var resId = this.env.model.config.resId;
    var self = this;
    if (this.props.type === "char") {
      rpc("/matching/records", {
        model: model,
        field: this.props.name,
        value: value,
        resId:resId,
      }).then(function (result) {
        if (result.length > 0) {
          self.input.el.nextSibling.style.display = "block";
          var table = self.input.el.nextSibling;
          table.innerHTML = "<tbody>";
          for (var i = 0; i < result.length; i++) {
            table.innerHTML += `<tr><td>${result[i]}</td></tr>`;
          }
          table.innerHTML += "</tbody>";
        } else {
          self.input.el.nextSibling.style.display = "none";
        }
      });
    } else {
      this.dialog.add(AlertDialog, {
        title: "Alert",
        body: "Only Supported for 'char' type please change field type to 'char'",
      });
      return false;
    }
  }

  /*
   * Function to add data to the input field from the table which will
   * display values
   */
  _onTableRowClicked(ev) {
    this.input.el.value = ev.target.textContent;
    this.input.el.nextSibling.style.display = "none";
  }
}
registry.category("fields").add("auto_fill", { component: FieldAutoFill });
