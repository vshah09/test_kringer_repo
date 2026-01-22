from odoo import http
from odoo.http import request

class DocumentPreviewController(http.Controller):

    @http.route('/order_quotation_preview/<int:document_id>', type='http', auth='user')
    def preview_purchase_order_RFQ(self, document_id, **kwargs):
        # Retrieve the document record
        document = request.env['purchase.order'].browse(document_id)

        # Prepare the data to be passed to the template
        docs = [document]  # Assuming docs is a list of documents

        # Render the template with the document data
        return request.render('edp_purchase_module.request_for_quotation_pdf_template', {
            'docs': docs,
        })

    @http.route('/sale_order_quotation_preview/<int:document_id>', type='http', auth='user')
    def preview_RFQ(self, document_id, **kwargs):
        # Retrieve the document record
        document = request.env['sale.order'].browse(document_id)

        # Prepare the data to be passed to the template
        docs = [document]  # Assuming docs is a list of documents

        # Render the template with the document data
        return request.render('sale.report_saleorder', {
            'docs': docs,
        })

class PoPreviewController(http.Controller):
    
    @http.route('/purchase_order_preview/<int:document_id>', type='http', auth='user')
    def preview_purchase_order(self, document_id, **kwargs):
        # Retrieve the document record
        document = request.env['purchase.order'].browse(document_id)

        # Prepare the data to be passed to the template
        docs = [document]  # Assuming docs is a list of documents

        # Render the template with the document data
        return request.render('edp_purchase_module.purchase_order_pdf_template', {
            'docs': docs,
        })