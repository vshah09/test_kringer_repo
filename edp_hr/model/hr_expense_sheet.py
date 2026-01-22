# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.


from odoo import fields, models, api,_

class HrExpense(models.Model):
    _inherit = "hr.expense"

    # tip_amount = fields.Monetary("Tip Amount")

    # @api.onchange('tip_amount')
    # def _tip_amount_onchange_(self):
    #     for expense in self:
    #         expense.total_amount += expense.tip_amount
   
    

    
   




    
class HrExpenseSheet(models.Model):
    _inherit = "hr.expense.sheet"

    email_cc_per  = fields.Many2one('res.users', 'Email CC person',  copy=False,)


    

    def action_submit_sheet(self):
        res = super().action_submit_sheet()
        # Send email to manager using the email template
        for expense in self:
         if expense.state == 'submit':
              company = self.env['res.company'].search([('id', '=', self.env.company.id)], limit=1)
              company_email = company.email

              email_values = {
                        'subject': f"New Expense Report from {expense.employee_id.name}",
                        'email_from': company_email,  # Company email
                        'email_to': expense.user_id.email, 
                        'email_cc':expense.email_cc_per.employee_id.work_email,
                           # Recipient's email
                        'body_html': f"""
                          <p>Hello {expense.user_id.name},</p>

                          <p>{expense.employee_id.name} has submitted a new Expense. Below are the details:</p>

                          <ul>
                              <li><strong>Employee Name:</strong> {expense.employee_id.name}</li>
                              <li><strong>Total Amount:</strong> {expense.total_amount}</li>
                              <li><strong>Currency:</strong> {expense.currency_id.name}</li>
                          </ul>

                          <p>Please review and approve Expense Report in the system.</p>

                          <p>Best regards,<br/>
                          Kringer Industrial</p>
                      """,
                          # Auto delete the email after sending
                        }
                        # Create mail.mail record
              mail = self.env['mail.mail'].create(email_values)
                    # Send the email
              mail.send()
            
               

        return res