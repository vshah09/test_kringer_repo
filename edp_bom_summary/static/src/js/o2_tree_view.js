/** @odoo-module */
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { ListRenderer } from "@web/views/list/list_renderer";
import { X2ManyField, x2ManyField } from "@web/views/fields/x2many/x2many_field";

import { onMounted ,onWillPatch ,onPatched} from "@odoo/owl";

export class CustomListRenderer extends ListRenderer {
    setup() {
        super.setup();
        this.DeleteFields();
        // this.rpc = useService('rpc');
        // this.resizing = false;
        // this.preventReorder = false;
        onPatched(  () => this.DeleteFields() )
        onWillPatch(  () => this.DeleteFields() )
        onMounted(  () => this.DeleteFields() )


        this.actionService = useService("action"); // Get action service
        // this.rpc = useService("rpc"); // If still needed elsewhere
        // this.rootRef = useRef("root");
        // onWillStart( async () => this.DeleteFields() );
        // onWillRender( () => { this.DeleteFields(); });
        // onUpdated(()=>{
        // console.log("it is updated");      
        // })

    }
    // /**
    //  *
    //  * @override
    //  */
    
    // onGlobalClick(ev){
    //     super.onGlobalClick(ev);
    //     console.log(ev)
    //     console.log(ev.target)
        
    //     console.log(this.props)
    //     console.log(this.props.list.records[7])
    //     console.log(this.props.list.records[7].fields)
    //     console.log(this.props.list.records[7].fields['is_enable'])
    //     console.log(this.props.list.records[7].data['is_enable'])
    //     this.props.list.records[7].data['is_enable'] = !this.props.list.records[7].data['is_enable']
    //     console.log("it is working when we click")
    //     console.log(ev.target.type)
    //     console.log(ev.target.checked)
    //     let checkbox = document.getElementById("boolean_checkbox");
    //     if (ev.target === checkbox || ev.target.getAttribute("for") === "boolean_checkbox") {
    //             // Toggle the checkbox's disabled state
    //             checkbox.disabled = !checkbox.disabled;
    //         }
    //     if (ev.target.type === "checkbox") {
    //         console.log("it is checkbox")
    //         ev.target.checked = !ev.target.checked;
    //     }
    // }

    async onCellClicked(record, column, ev) {
                
        if (record.data['cost_rate_type'] == 'inbound_freight'){
            const action = this.env.services.action
            const actionPromise  = action.doAction({
                name: "Cost Breakdown",
                type: "ir.actions.act_window",
                res_model: "inbound.freight.wizard",
                target: "new",
                views: [[false, "form"]],
                'context' : {
                    'default_cost_chart_id': record.data['id'],
                }
                    // context: { is_modal: true, default_lead_type: leadType },
            });
        }
        
        if (this.isInlineEditable(record) && column['name'] == 'is_enable' && (ev.target.checked === undefined) ){
            record.update({ ['is_enable']: !record.data['is_enable'] });
        }
        // console.log("this would be called when cell is clicked ::: fun onCellClicked")
        // console.log(column)
        // console.log(record)
        // console.log(record.value)
        // record.value = !record.value
        // console.log(ev)
        // console.log(ev.target)
        // console.log(ev.target.checked)
        // console.log(ev.target.special_click)
        // console.log(this.props.list.model.multiEdit)
        // console.log(record.selected)
        // console.log()
        super.onCellClicked(record, column, ev);
    }
    DeleteFields =  () => {
        const checkboxes = document.querySelectorAll('input[type="checkbox"]');

        // checkboxes.forEach((checkbox) => {
        //     checkbox.removeAttribute('disabled');
        // });

        const thElement = document.querySelector('th.o_list_controller.o_list_actions_header');

        if (thElement) { thElement.remove();
        }else {
            // console.log('Element not found.');
        }

        const tdElement = document.querySelector('td[data-tooltip="Vehicle Type"]');
            
            if (tdElement) {        
                // console.log("found td and removing")
                const nextTd = tdElement.nextElementSibling;

                if (nextTd) {
                    // console.log(nextTd)
                    const nextNextTd = nextTd.nextElementSibling;
                    if (nextNextTd){
                        if (nextNextTd.getAttribute('name')!=="vehicle_type_id"){
                            nextNextTd.remove();
                        }
                    }
                    if (nextTd.getAttribute('name')!=="vehicle_type_id"){
                        nextTd.remove();
                    } 
                }
                // tdElement.nextElementSibling.style.border = '1px solid #ccc'; // 1px solid border with a gray color (#ccc)
                // tdElement.nextElementSibling.style.padding = '5px'; 
                tdElement.nextElementSibling.classList.add('styled-td-element-many2one');
                // nextTd.parentNode.replaceChild(newTdElement, nextTd);

            }

        const Inbound_freight_element = document.querySelector('td[data-tooltip="Inbound Freight"]');    
        if(Inbound_freight_element){
            let count = 0;
            let nextSibling = Inbound_freight_element.nextElementSibling;

            while (nextSibling) {
                if (nextSibling.tagName === 'TD') {
                count++;
                }
                nextSibling = nextSibling.nextElementSibling;
            }
            const nextTd1 = Inbound_freight_element.nextElementSibling;
            if (nextTd1){
                // console.log(nextTd1)
                const nextNextTd2 = nextTd1.nextElementSibling;
                if (nextNextTd2){
                    // console.log(nextNextTd2)
                    if (count!=3){
                        // nextNextTd2.remove();
                    } 
                }
            }
        }
        const table = document.querySelector('table'); // Replace 'table' with the actual selector for your table

            if (table) {
                const rows = table.querySelectorAll('tr');

                rows.forEach(row => {
                const tdToRemove = row.querySelector('td:nth-child(4)');

                if (tdToRemove) {
                    // Hide the fourth column by setting its display style to "none"
                    tdToRemove.style.display = 'none';
                    // console.log(row)
                    // console.log(tdToRemove.attributes)
                    if (tdToRemove.getAttribute('name')!=="open_inbound_freight"){
                        // tdToRemove.remove()
                    } 
                    
                }
                });
    // const table = document.querySelector('table');
                const FirstColumnHeaders = table.querySelectorAll('th:nth-child(1)');
                const thirdColumnHeaders = table.querySelectorAll('th:nth-child(3)');
                const fourthColumnHeaders = table.querySelectorAll('th:nth-child(4)');
                const FirstColumnCells = table.querySelectorAll('td:nth-child(1)');
                const thirdColumnCells = table.querySelectorAll('td:nth-child(3)');
                const fourthColumnCells = table.querySelectorAll('td:nth-child(4)');

                FirstColumnHeaders.forEach((header) => {
                    header.style.width = '100px';
                });

                thirdColumnHeaders.forEach((header) => {
                    header.style.width = '30px';
                    });
                
                fourthColumnHeaders.forEach((header) => {
                header.style.width = '20px';
                });

                FirstColumnCells.forEach((cell) => {
                    cell.style.width = '100px';
                    // cell.classList.add('boolean-element');                    
                });

                thirdColumnCells.forEach((cell) => {
                    cell.style.width = '30px';
                    // cell.classList.add('boolean-element');                    
                    });

                fourthColumnCells.forEach((cell) => {
                    cell.style.width = '20px';
                });

                const divElements = document.querySelectorAll('.o-checkbox');
                divElements.forEach((ele)=>{
                    ele.classList.add('boolean-element');
                });
                const boolean_cells = document.querySelectorAll('td[name="is_enable"]');   
                if (boolean_cells.length >10){
                    for(let index=0;index<boolean_cells.length;index++){
                        // const indices=[5,12,13,14]
                        // if (indices.includes(index)){
                        if (boolean_cells[index].querySelector('div[name="is_enable"]')){
                            let prev_ele = boolean_cells[index].previousElementSibling
                            if (prev_ele.className.includes('o_list_number')){
                                prev_ele.remove()
                            }
                        } else {
                            boolean_cells[index].remove()
                        }

                    }
                } 
            }
  
        
        // console.log("it is working for delete fields")
        }      
}
export class CustomOne2Many extends X2ManyField {
    static components = {
        ...X2ManyField.components,
        ListRenderer: CustomListRenderer,
    };
}

export const CustomOne2ManyComponent = {
    ...x2ManyField,
    component: CustomOne2Many,
};

registry.category("fields").add("custom_o2m_widget", CustomOne2ManyComponent);
