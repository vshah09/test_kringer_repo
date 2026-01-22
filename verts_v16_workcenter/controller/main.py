# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request, Response
import json


class GanttViewIdController(http.Controller):


    # Get response of gantt view click on work center

    @http.route('/workcenter_gantt_view_id', auth='public', type="http")
    def get_gantt_view_id(self):
        """
        The function returns the ID of a specific view in a JSON response.
        :return: a JSON response containing the ID of a specific view.
        """

        response_data = {'view_id': http.request.env.ref('verts_v16_workcenter.mrp_workcenter_view_from_gantt_view').id}
        return Response(json.dumps(response_data), content_type='application/json')
