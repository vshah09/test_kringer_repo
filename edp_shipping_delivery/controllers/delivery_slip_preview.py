from odoo import http
from odoo.http import request

class DeliverySlipPreview(http.Controller):

    @http.route('/delivery_slip_preview/<int:document_id>', type='http', auth='user')
    def preview_delivery_slip(self, document_id, **kwargs):
        # Retrieve the document record
        document = request.env['stock.picking'].browse(document_id)

        # Prepare the data to be passed to the template
        docs = [document]  # Assuming docs is a list of documents

        # Render the template with the document data
        return request.render('stock.report_deliveryslip', {
            'docs': docs,
        })

