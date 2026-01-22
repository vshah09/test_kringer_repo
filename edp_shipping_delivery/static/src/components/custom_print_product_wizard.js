/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formView } from "@web/views/form/form_view";
import { FormController } from "@web/views/form/form_controller";
import { Component, useState, onWillUpdateProps ,onMounted,onWillStart,onRendered,onWillRender ,onWillPatch ,onPatched} from "@odoo/owl";


class PrintProductWizard extends FormController{
    setup(){
        super.setup()

        console.log("Custom Form controller for Product")
        // onMounted(  () => this.MountingTasks() )
        onMounted(()=>this.MountingTasks())
        onRendered(()=>this.RenderedTasks())
        onPatched(()=>this.onLabelClick())
    }
    RenderedTasks(){
        var checkboxes = document.querySelectorAll('input[type="checkbox"]');
        console.log("checkboxed at rendering")
        console.log(checkboxes)
        // this.onLabelClick()
    }
    MountingTasks(){

        // var checkboxes = document.querySelectorAll('input[type="checkbox"]');
        // console.log("checkboxed at mounting")
        // console.log(checkboxes)

        // var formCheckInputs = document.querySelectorAll('.form-check-input');
        // var self = this
        // formCheckInputs.forEach((ele)=>ele.addEventListener("click",self.onLabelClick.bind(self)));
        // formCheckInputs.forEach(function(input) {
        //     input.addEventListener('click', self.onLabelClick.bind(self));
        // });

        // var oContent = document.querySelector('o_form_view_container');
        // oContent.addEventListener('click', self.onLabelClick.bind(self));
        // const labelElement = document.getElementById('label');
        // const eles = document.getElementsByClassName('o_field_boolean_checkbox');
        // eles.forEach((ele)=>ele.addEventListener("click",this.onLabelClick.bind(this)));
        // labelElement.addEventListener("click", this.onLabelClick.bind(this));
        this.generateLabel()
    }
    onLabelClick(event) {
        
        console.log("Label 'Load barcode' clicked");
        // this.generateLabel()
        const container = document.getElementById('buttons-panel'); 

        // Get all checkboxes except the one with id="select_all"
        const checkboxes = document.querySelectorAll('input[type="checkbox"]:checked:not(#select_all)');

        // Get the count of checked checkboxes
        const checkedCount = checkboxes.length;
        console.log(checkboxes)
        console.log(checkedCount)
        if (container){
            container.innerHTML = ``
            if (checkedCount<6){
                for (let index = 0; index < checkedCount; index++) {
                    container.innerHTML+=
                    `<button id="buttons">${index+1}</button>`                        
                }
            }else{
                for (let index = 0; index < 5; index++) {
                    container.innerHTML+=
                        `<button id="buttons">${index+1}</button>`                        
                    }
                    container.innerHTML+=
                    
                    `<button id="buttons">&gt;</button>`
            }
            const buttons = document.querySelectorAll("button[id='buttons']")
            

            var self = this
            // for (let index = buttons; index < buttons.length; index++){
            //     // buttons[index].addEventListener('click', () => {
            //     //     // Your click event logic here
            //     //     console.log('Forward button clicked!');
            //     // });
            //     console.log("binding event")
            //     buttons[index].addEventListener("click",self.buttonclickevent.bind(self));
            // }
            buttons.forEach(button => {
                button.addEventListener('click', self.buttonclickevent.bind(self));
              });
        }
        // this.setproductinfo(1)
        // if (container){
        //     container.innerHTML = `
        //     <button id="buttons">button1</button>
        // `
        
        // }
        // JsBarcode(".barcode").init();
        // Add your custom logic here to react to the label click
    }
    buttonclickevent(event){
        const buttonText = event.target.textContent;
        console.log(`Clicked button text: ${buttonText}`);
        console.log("button clicked")
        console.log(this)
        var self = this
        if (buttonText == '>'){
            const checkboxes = document.querySelectorAll('input[type="checkbox"]:checked:not(#select_all)');
            const buttons = document.querySelectorAll("button[id='buttons']")
            const newButton = document.createElement('button');
            newButton.id = 'buttons';
            newButton.textContent = '<';
            const container = document.getElementById('buttons-panel'); 
            
            let firstbutton = 0
            if (buttons[0].textContent!='<'){
                container.prepend(newButton)
                newButton.addEventListener('click', self.buttonclickevent.bind(self));
            }
            else{
                firstbutton = 1
            }


            for (let index = 0; index < 5; index++) {
                buttons[firstbutton+index].textContent = +buttons[firstbutton+index].textContent + 1 
            }


            if (+buttons[firstbutton+4].textContent == checkboxes.length){
                const lastChild = container.lastElementChild;
                if (lastChild) {
                    container.removeChild(lastChild);
                }
            }
            
            
        }
        else if (buttonText == '<'){
            const checkboxes = document.querySelectorAll('input[type="checkbox"]:checked:not(#select_all)');
            const buttons = document.querySelectorAll("button[id='buttons']")
            const newButton = document.createElement('button');
            newButton.id = 'buttons';
            newButton.textContent = '>';
            const container = document.getElementById('buttons-panel'); 
            
            if (buttons[buttons.length-1].textContent!='>'){
                container.appendChild(newButton)
                newButton.addEventListener('click', self.buttonclickevent.bind(self));
            }

            for (let index = 0; index < 5; index++) {
                buttons[index+1].textContent = +buttons[index+1].textContent - 1 
            }

            if (+buttons[1].textContent == 1){
                const firstChild = container.firstChild;
                if (firstChild) {
                    container.removeChild(firstChild);
                }
            }
                    
        }
        else{
            this.setproductinfo(+buttonText);
        }
    }
    setproductinfo(id){
        const checkboxes = document.querySelectorAll('input[type="checkbox"]:checked:not(#select_all)');
        console.log("get the checjbox")
        console.log(checkboxes)
        const productdiv = document.getElementById('productinfo');
        if(checkboxes.lenght==0){
            productdiv.innerHTML = `
                <span style="font-size:9px;">
                        Customer Reference: Ref would appear here
                        <br>
                        Item: Product Name would appear here 
                        <br>
                        Quantity: Qty of the product would appear here
                        <br>
                    </span>`

        }
        else{

        
            var firstnode = checkboxes[id-1].parentNode.parentNode.parentNode
            console.log(firstnode)
            console.log("this is the first node")
            var product = firstnode.nextElementSibling.nextElementSibling
            var ref = product.nextElementSibling 
            var qty = ref.nextElementSibling

            const productdiv = document.getElementById('productinfo');
            var qty_value= '' 

            if(qty.lastChild.wholeText) {
                qty_value = qty.lastChild.wholeText
            }
            else{
                qty_value = qty.lastElementChild.lastElementChild.value 

            }
            productdiv.innerHTML = `
                <span style="font-size:9px;">
                            Customer Reference: ${ref.getAttribute('data-tooltip')}
                            <br>
                            Item: ${product.getAttribute('data-tooltip')}
                            <br>
                            Quantity: ${qty_value}
                            <br>
                </span>`
        }
        
    
    }
    
    generateLabel() {
        console.log("generating example")
        var ele = document.getElementById('json_dumps_dict');
        console.log("got dictionary")
        var dict = JSON.parse(ele.value)['dict'] 
        console.log("now reading iot dictionary")
        

        var checkboxes = document.querySelectorAll('input[type="checkbox"]');

        // Initialize a variable to store the selected value
        var selectedValue = null;

        
        
        let htmlContent = `
            <h5>${dict.job_name}</h5>
            <h5>${dict.company_name}</h5>
            <h6>ShipTo:${dict.ship_to}</h6>
            <h6>${dict.street}</h6>
            <h6>${dict.street2}</h6>
            <b id="productinfo">
                <span style="font-size:9px;">
                    Customer Reference: Ref would appear here
                    <br>
                    Item: Product Name would appear here 
                    <br>
                    Quantity: Qty of the product would appear here
                    <br>
                </span>
            </b>
            <div id="buttons-panel">
            </div>
            
            `

        // Get a reference to the receipt container wrapper by its ID
        const container = document.getElementById('container2');
        container.innerHTML = htmlContent;
        
    }
}

export const PrintProductFormView = {
    ...formView,
    Controller : PrintProductWizard,
}

registry.category('views').add('print_product_form_view',PrintProductFormView)