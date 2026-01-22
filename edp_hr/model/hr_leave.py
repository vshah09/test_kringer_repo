# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models,_


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    @api.model_create_multi
    def create(self, vals_list):
                res = super().create(vals_list)

                for holiday in res:


                  if  holiday.state == 'confirm':

                    company = self.env['res.company'].search([('id', '=', self.env.company.id)], limit=1)
                    company_email = company.email

                    default_from = self.env["ir.config_parameter"].sudo().get_param("mail.default.from", "noreply@kringerind.com")
                    
                    email_values = {
                        'subject': f"New Leave Request from {holiday.employee_id.name}",
                        'email_from': company_email,  # Company email
                        'email_to': holiday.holiday_status_id.responsible_ids.email,    # Recipient's email
                        'body_html': f"""
                          <p>Dear {holiday.holiday_status_id.responsible_ids.name},</p>

                          <p>{holiday.employee_id.name} has submitted a new leave request. Below are the details:</p>

                          <ul>
                              <li><strong>Employee Name:</strong> {holiday.employee_id.name}</li>
                              <li><strong>Leave Type:</strong> {holiday.holiday_status_id.name}</li>
                              <li><strong>Start Date:</strong> {holiday.date_from.date()}</li>
                              <li><strong>End Date:</strong> {holiday.date_to.date()}</li>
                              <li><strong>Number of Days:</strong> {holiday.duration_display}</li>
                              <li><strong>Reason:</strong> {holiday.display_name}</li>
                          </ul>

                          <p>Please review and approve the leave request in the system.</p>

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

                   

       
             
   


    def action_validate(self,check_state=True):
      res = super(HrLeave, self).action_validate()
      for record in self:
        message = record.display_name + " has been approved  - " + (record.second_approver_id.name if record.second_approver_id else "")
        body_message = (
            f"Your Vacation Time Off: {record.duration_display} Days "
            f"({record.date_from.date()} to {record.date_to.date()}) has been approved"
        )        
        record.notify_user(record.employee_id.user_id.id,message)
        record.notify_user_notification(record.employee_id.user_id.id,message,record,body_message)

      return res

    def action_refuse(self):
         res = super(HrLeave, self).action_refuse()
         for record in self:
                body_message = (
                      f"Your Vacation Time Off: {record.duration_display} Days "
                      f"({record.date_from.date()} to {record.date_to.date()}) has been refused"
                  )

                message = record.display_name + " has been refused"
                record.notify_user(record.employee_id.user_id.id,message)
                record.notify_user_notification(record.employee_id.user_id.id,message,record,body_message)


         return res


    def notify_user(self, user_id, message_body):
        
            user = self.env['res.users'].browse(user_id)
           

            channel = self.env['discuss.channel'].channel_get(
            [user.partner_id.id])
            channel_id = self.env['discuss.channel'].browse(channel["id"])
            channel_id.message_post(
            body=(message_body),
            message_type='comment',
            subtype_xmlid='mail.mt_comment',)

    def notify_user_notification(self, user_id, message_body,record,body_message):
                    user = self.env['res.users'].browse(user_id)
      
      
                    company = self.env['res.company'].search([('id', '=', self.env.company.id)], limit=1)
                    company_email = company.email

                    default_from = self.env["ir.config_parameter"].sudo().get_param("mail.default.from", "noreply@kringerind.com")
                    
                    email_values = {
                        'subject': record.display_name,
                        'email_from': company_email,  # Company email
                        'email_to': user.partner_id.email,    # Recipient's email
                        'body_html': f"""
                          <p>Dear {user.partner_id.name},</p>

                          <p>{body_message} 

                          <p>Best regards,<br/>
                          {record.holiday_status_id.responsible_ids.name}</p>
                      """,
                          # Auto delete the email after sending
                        }
                        # Create mail.mail record
                    mail = self.env['mail.mail'].create(email_values)
                    # Send the email
                    mail.send()
      
      
      
        # user = self.env['res.users'].browse(user_id)
           
        # msg = self.message_post(body=message_body, subtype_id=self.env.ref('mail.mt_note').id,)
        # print("Message",msg)

        # self.env['mail.notification'].create({
        #         'mail_message_id': msg.id, 
        #         'res_partner_id': user.partner_id.id,
        #         'notification_type': 'inbox',
        #         'notification_status': 'sent',
        #     })


            
    


            
