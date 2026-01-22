/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formView } from "@web/views/form/form_view";
import { FormController } from "@web/views/form/form_controller";
import { Component, useState, onWillUpdateProps ,onMounted,onWillStart,onRendered,onWillRender ,onWillPatch ,onPatched} from "@odoo/owl";


class PrintBarcodeWizard extends FormController{
    setup(){
        super.setup()
        console.log(this.props.record)
        console.log(this.props)

        console.log("Custom Form controller for barcode")
        // onMounted(  () => this.MountingTasks() )
        onMounted(()=>this.MountingTasks())

    }
    MountingTasks(){
        const labelElement = document.getElementById('label');
        labelElement.addEventListener("click", this.onLabelClick.bind(this));
        // labelElements.forEach((labelElement) => {
        //     if (labelElement.textContent.trim() === "Load barcode") {
        //         // Add an event listener for the "click" event
        //         labelElement.addEventListener("click", this.onLabelClick.bind(this));
        //     }
        // });
        this.loadBarcodeLibrary().then(() => {
            // Barcode library is loaded, now proceed with generating the receipt and updating the barcode
            this.generateReceipt();
            this.update_barcode();
          });
        // this.loadBarcodeLibrary()
        // this.generateReceipt()
        // this.update_barcode()

    }
    onLabelClick(event) {
        
        console.log("Label 'Load barcode' clicked");
        console.log(this.props)
        // console.log(this.props.record)
        console.log(this)
        console.log("Form data:", this.props.fields); 
        console.log("Form view document:", document);
        
        const jobOrderInput = document.getElementById('job_order_id');

        // Get the value of the input field
        const jobOrderValue = jobOrderInput.value;

        // Now you have the value of the input field, you can use it as needed
        console.log('Job Order Value:', jobOrderValue);
        this.generateReceipt()
        this.update_barcode()
        // JsBarcode(".barcode").init();
        // Add your custom logic here to react to the label click
    }
    async loadBarcodeLibrary() {
        return fetch('https://cdn.jsdelivr.net/npm/jsbarcode@3.11.0/dist/JsBarcode.all.min.js')
            .then(response => response.text())
            .then(scriptCode => {
                const script = document.createElement('script');
                script.innerHTML = scriptCode;
                document.head.appendChild(script);
            });
    }
    update_barcode(){
        
        console.log("adding the barcode")
        let canvas = document.getElementById("barcodeCanvas");
        console.log(canvas)
        let barcode_number = document.getElementsByName('pallet_name')[0].innerText
        console.log(barcode_number)
        
        if(barcode_number==''){
            console.log("we will try by id")
            barcode_number = document.getElementById("pallet_name").value;
        }
        if (barcode_number.length < 7) {
            // Calculate how many 'o' characters need to be added
            var oCount = 7 - barcode_number.length;
            
            // Add 'o' characters to the beginning of the input value
            barcode_number = '0'.repeat(oCount) + barcode_number;
          }
        console.log(barcode_number)
            
        JsBarcode(canvas, "0099"+barcode_number, {
            format: 'UPC',
            width : 1,
            height: 60,
            textAlign: "center",
            font:'Times New Roman',
            fontSize:16,
            fontOptions: "bold"
          });
        console.log("added the barcode")
    }
    generateReceipt() {
        var ele = document.getElementById('json_dumps_dict');
        var dict = {};
        // # check if dictionary is empty
        if (ele){
            console.log("got dictionary")
            dict = JSON.parse(ele.value)['dict'] 
        }
        
        console.log("generating receipt")
        // const restaurantName = "Restaurant Name";
        // const address = "Address, City, State, Zip";
        // const phone = "Phone: (123) 456-7890";

        // Assume you have a list of items with their names and prices
        const soldItems = [
            { name: 'Item 1', price: '$10.00' },
            { name: 'Item 2', price: '$15.00' },
            { name: 'Item 3', price: '$8.50' },
            // Add more items as needed
        ];
        let jobOrderInput = document.getElementById('job_order_id').value;
        if (jobOrderInput == ""){
            jobOrderInput = "JO----"
        }
        var radiogroup = document.querySelector('[aria-label="Packaging"]');
        var radioButtons = radiogroup.querySelectorAll('input[type="radio"]');

        // Initialize a variable to store the selected value
        var selectedValue = null;

        // Loop through the radio buttons
        radioButtons.forEach(function(radioButton) {
        if (radioButton.checked) {
            // If a radio button is checked, set the selected value
            selectedValue = radioButton.getAttribute("data-value").toUpperCase();
        }
        });
        let palletname = document.getElementsByName('pallet_name')[0].innerText
        if (palletname==''){
            palletname = document.getElementById("pallet_name").value;
        }
        let barcodeData = "99"+palletname
        
        let htmlContent = `
            <h1>${jobOrderInput}</h1>
            <div id="barcode">
                <svg id="barcodeCanvas"></svg>
                <div class="barcode-info">
                    <div>${selectedValue}</div>
                    <div><h2>${palletname}<h2></div>
                </div>
            </div>`;

        htmlContent += `
            <table class="BOM">
                <tr>
                    <th><b>Detail No</b></th>
                    <th><b>Description</b></th>
                    <th><b>Ops</b></th>
                    <th><b>Total Qty</b></th>
                </tr>`
        if (jobOrderInput == ""){
            htmlContent += `
                <tr>
                    <td rowspan="2">Det 1</td>
                    <td rowspan="2">5</td>
                    <td rowspan="2">
                        <div>
                            Demo product description
                            </div>
                            <div>
                                <div>
                                    <span>L:10</span>
                                </div> 
                            <div>
                                <span>W:10</span>
                                </div>
                            </div>
                        </td>
                        <td rowspan="2" >SC</td>
                            <td rowspan="2">5</td>
                        </tr>
                        <tr></tr>
                    </table>`;
                }else{
                    console.log("adding the actual data for the table");
                    var numericJobOrderValue = jobOrderInput.replace(/^JO*/, '');
                    var actualJobOrderValue = parseInt(numericJobOrderValue, 10);
                    for (var i = 0; i < Object.keys(dict).length; i++) {
                        if (dict[i].job_order_name == jobOrderInput){htmlContent += `
                        <tr>
                            <td rowspan="2">${dict[i].detail_no}</td>
                            
                            <td rowspan="2">
                                <div>
                                ${dict[i].description}
                                </div>
                                <div>
                                    <div>
                                        <span>L:${dict[i].length}</span>
                                    </div> 
                                    <div>
                                        <span>W:${dict[i].width}</span>
                                    </div>
                                </div>
                            </td>
                            <td rowspan="2" >${dict[i].prep_operation}</td>
                            <td rowspan="2">${dict[i].product_qty}</td>
                        </tr>
                        <tr></tr>`;
                        }   
                    }   
                        htmlContent += `</table>`;
                }
        

        // Get a reference to the receipt container wrapper by its ID
        const container = document.getElementById('container');
        container.innerHTML = htmlContent;
        
        
    }
}

export const PrintBarcodeFormView = {
    ...formView,
    Controller : PrintBarcodeWizard,
}

registry.category('views').add('print_barcode_form_view',PrintBarcodeFormView)