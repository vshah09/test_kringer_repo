# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request


class GetMatchingRecords(http.Controller):
    """This is a controller for fetching data from the specific field
        from backend
        get_matching_records:
                            this function fetch data from backend and return
                            the value in res to the js
    """

    # @http.route(['/matching/records'], type='json', auth="none")
    # def get_matching_records(self, **kwargs):
    #     print("self -----",self)
    #     print("**kwargs -----",kwargs)
    #     """summary:
    #                This is a route which is called from js to get data
    #                from backend
    #         Args:
    #             **kwargs:Which will have the values of model,field,value
    #             which is passed from js as args
    #         Return:
    #             This function returns res that have the values fetched
    #             from database
    #     """
    #     field = str(kwargs.get('field', ''))
    #     print("field",field)
    #     value = str(kwargs.get('value', ''))
    #     print("value",value)
    #     job_id = kwargs.get('resId')
        
    #     model = 'release_order'
    #     cr = request.cr
    #     print("cr -----",cr)
    #     res=[]
    #     if len(value) > 0:
    #         query = """SELECT %s FROM %s WHERE job_order_id=%s AND %s ~* '%s' GROUP BY %s LIMIT 15""" % (
    #             field, model,job_id,field, value, field)
    #         request.env.cr.execute(query)
    #         print("query -----",query)
    #         res = cr.fetchall()
    #     return res
    
    
    @http.route(['/matching/records'], type='json', auth="none")
    def get_matching_records(self, **kwargs):
        from odoo.http import request
        field = 'description'  # Fixed since only 'description' is allowed
        value = kwargs.get('value', '')
        job_id = kwargs.get('resId')

        model = 'release_order'
        cr = request.cr
        res = []

        if value and job_id:
            query = f"""
                SELECT {field} FROM {model}
                WHERE job_order_id = %s AND {field} ILIKE %s
                GROUP BY {field}
                LIMIT 15
            """
            try:
                
                cr.execute(query, (job_id, f"%{value}%"))
                res = cr.fetchall()
            except Exception as e:
                _logger.exception("Query execution failed: %s", e)
        return res
