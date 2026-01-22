from odoo import http
from odoo.http import request

class MyController(http.Controller):
    @http.route('/web/test_button', type='json', auth="user")
    def delete_record_and_redirect(self, record_id):
        # Call the server-side method to delete the record and get the flag
        model = request.env['edp.hr.timesheet.attendance.report'].browse(int(record_id))
        result = model.test_button()
        # Check the flag to determine if the record has been deleted
        if result.get('deleted_record'):
            # Redirect the user to another view after successful deletion
            # redirect_url = '/web#id=%s&view_type=form&model=my.model' % result['record_id']
            return request.redirect('web?db=odoo_db_1#cids=1&action=menu')

        # If the record is not deleted, return a response indicating success
        return {'success': True}
