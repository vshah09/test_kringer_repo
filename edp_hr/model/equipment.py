from odoo import  api,models,_,fields
import re
from bs4 import BeautifulSoup




class MaintenanceRequest(models.Model):
    _inherit = 'maintenance.request'



    
    @api.onchange('equipment_id')
    def _onchange_equipmet_id(self):

        for record in self:
          record.description = record.equipment_id.note
    
    

    def _prepare_maintenance_request_vals(self, date):
        vals = super()._prepare_maintenance_request_vals(date)  # Call the original method
        vals['description'] = self.note  # Add extra description
        return vals

    def get_unchecked_checkboxes(self,description):

        if description:
            soup = BeautifulSoup(description, 'html.parser')
            

            # Find all list items (checkboxes)
            list_items = soup.find_all('li')

            # Extract unchecked checkboxes
            unchecked_checkboxes = []
            for item in list_items:

            # Check if the item has the class 'o_checked'
                if 'o_checked' not in item.get('class', []):
                    unchecked_checkboxes.append(item.text)

            if len(unchecked_checkboxes)>0  :
               
                message_request = """
                <p><strong>you have to do  maintenance for {} the following points:</strong></p>
                <ul>
                """.format(self.equipment_id._get_html_link())

                for checkbox in unchecked_checkboxes:
                    message_request += '<li class="o_checked">{}</li>'.format(checkbox)

                message_request += """
                 </ul>"""

                next_requests = self.env['maintenance.request'].search([('stage_id.done', '=', False),
                                                    ('equipment_id', '=', self.equipment_id.id),
                                                    ('maintenance_type', '=', 'corrective'),
                                                    ('description', '=', message_request),
                                                    ])
                if not next_requests:
                    self._create_new_coorectivr_request(fields.Datetime.now(),self.equipment_id,message_request)
                    

        
        return 


    def _prepare_corrective_maintenance_request_vals(self, date,equipment,message):
        self.ensure_one()
        return {
            'name': _('Corrective Maintenance - %s', equipment.name),
            'request_date': date,
            'schedule_date': date,
            'category_id': equipment.category_id.id,
            'equipment_id': equipment.id,
            'maintenance_type': 'corrective',
            'user_id': equipment.technician_user_id.id,
            'maintenance_team_id': equipment.maintenance_team_id.id,
            'duration': equipment.maintenance_duration,
            'company_id': self.company_id.id or self.env.company.id,
            'description':message
           
        }

    def _create_new_coorectivr_request(self, date,equipment,message):
        self.ensure_one()
        vals = self._prepare_corrective_maintenance_request_vals(date,equipment,message)
        maintenance_requests = self.env['maintenance.request'].create(vals)
        return maintenance_requests


    def write(self, vals):
       

            if vals.get('stage_id'):
              stage_id = self.env['maintenance.stage'].browse(vals['stage_id'])
              if stage_id.name == 'Maintenance Needed':
               self.get_unchecked_checkboxes(self.description)

            return super(MaintenanceRequest, self).write(vals)