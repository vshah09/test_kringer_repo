from odoo import models, fields, api, _
import json
import logging
_logger = logging.getLogger(__name__)
import math






class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _default_country_id(self):
        return self.env.company.currency_id.id
   #       domain=['|', ('login', '=', 'tstarnes@kringerind.com'), ('login', '=', '1720')]
    # )
   
    currency_id = fields.Many2one('res.currency', 'Currency', default=_default_country_id)
    programer_id = fields.Many2one('res.users',"Program Manager" , domain=[('is_manager', '=', True)])
    
    due_date = fields.Date("Due Date")
    quote_sent_date = fields.Date("Quotation Sent Date", copy=False, tracking=True)

    fob_selection = fields.Selection([
        ('kringer','KRINGER INDUSTRIAL'),
        ('customer','CUSTOMER'),
    ],default='kringer')
  
    fob_field = fields.Char(string='F.O.B')
    
    quote_note = fields.Html(
        string="Quote Note",
        compute="_compute_quote_note",
        default="""
            <div>
              <p><strong>Terms:</strong> Net 2 Months</p>
              <p><strong>Duration:</strong> Quoted Price is valid for 30 days from listed date.</p>
              <p><strong>Fund:</strong> CAD Currency</p>
              <p><strong>Taxes:</strong> All taxes extra, where applicable</p>
              <p><strong>F.O.B:</strong> KRINGER INDUSTRIAL</p>
              <p><strong>Fixtures:</strong> Any build fixtures produced may only be held for 1 year from the time of PO at KRINGER INDUSTRIAL</p>
              <p><strong>Delivery:</strong> Delivery is subject to verification at the time of order.<br />
                 No work is to begin until a PO or Letter of Intent has been approved by KRINGER INDUSTRIAL
              </p>
              <p>
                KRINGER INDUSTRIAL requests performance information, user corrective actions, and failure report summaries for analyzing, and consideration in future designs, to ensure continuous improvement, and improve user satisfaction.
              </p>
              <p>Should you have any questions regarding this matter, please contact this writer.</p>
            </div>
        """,
        store=True,
        readonly=False
    )
    
    @api.depends('payment_term_id', 'currency_id', 'fob_selection','fob_field')
    def _compute_quote_note(self):
        for rec in self:
            rec.quote_note = f"""
                <div>
                  <p><strong>Terms:</strong> Net {rec.payment_term_id.name or ''}</p>
                  <p><strong>Duration:</strong> Quoted Price is valid for 30 days from listed date.</p>
                  <p><strong>Fund:</strong> {rec.currency_id.name or ''} Currency</p>
                  <p><strong>Taxes:</strong> All taxes extra, where applicable</p>
                  <p><strong>F.O.B:</strong> {rec.fob_field or ''}</p>
                  <p><strong>Fixtures:</strong> Any build fixtures produced may only be held for 1 year from the time of PO at KRINGER INDUSTRIAL</p>
                  <p><strong>Delivery:</strong> Delivery is subject to verification at the time of order.<br />
                     No work is to begin until a PO or Letter of Intent has been approved by KRINGER INDUSTRIAL
                  </p>
                  <p>
                    KRINGER INDUSTRIAL requests performance information, user corrective actions, and failure report summaries for analyzing, and consideration in future designs, to ensure continuous improvement, and improve user satisfaction.
                  </p>
                  <p>Should you have any questions regarding this matter, please contact this writer.</p>
                </div>
            """
    

    @api.onchange('fob_selection')
    def _onchnage_liquid_selection(self):
        for rec in self:
           

            if rec.fob_selection == 'kringer':

                rec.fob_field = "KRINGER INDUSTRIAL"
            else:
                rec.fob_field = rec.partner_id.name

           
    

       


    @api.model
    def default_get(self, default_fields):
        res = super(SaleOrder, self).default_get(default_fields)

        res['user_id'] = self.env.user.id
        res['note'] = """
            <div>
            <p>All plastic and foam have a thickness tolerance +/- 10%</p>
            <p><i>**Quoted pricing is subject to verification at the time of customer release, all material pricing is to be re-assessed at this time due to the volatility of the supply chain and materials market.</i></p>
            </div>
            """

        return res

    # @api.model
    # def create(self, vals):
    #     # changing the engineer name field in sale order screen and also changing the display name of the field to name only
    #     res = super(SaleOrder, self).create(vals)
    #     if res.engineer_id:
    #         if res.engineer_id.display_name != res.engineer_id.name:
    #             res.engineer_id.write({
    #                 'display_name': res.engineer_id.name,
    #             })
    #     return res
    
    @api.model_create_multi
    def create(self, vals_list):
        # changing the engineer name field in sale order screen and also changing the display name of the field to name only
        records = super(SaleOrder, self).create(vals_list)
        
        for res in records:
            if res.engineer_id:
                if res.engineer_id.display_name != res.engineer_id.name:
                    res.engineer_id.write({
                        'display_name': res.engineer_id.name,
                    })
        return records
    
    
    
    def action_quotation_sent(self):
         
        for record in self:
            record.quote_sent_date = fields.Date.context_today(self)
         
         
        
        return super().action_quotation_sent()
    
    def get_total_hours(self):

                total_hours = 0
                
                for line in self.order_line:
                
                    total_hours += line.total_job_hours

                # Set the total job hours for the job order
                return math.ceil(total_hours)