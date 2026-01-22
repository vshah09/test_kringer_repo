from odoo import api, models, fields
from odoo.addons.web.controllers.utils import clean_action
from datetime import datetime
from odoo.exceptions import UserError









class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    release_order_id = fields.Many2one('release.order', related='production_id.release_order_id',store=True)
    job_order_id = fields.Many2one('job.order',related='production_id.job_order_id',string='Job Order',store=True)
    sale_order_id = fields.Many2one('sale.order',related='job_order_id.sale_order_id',string='Sale Order')
    partner_id = fields.Many2one('res.partner',related='job_order_id.sale_order_id.partner_id',string='Customer')
    programer_id = fields.Many2one('res.users',related='job_order_id.sale_order_id.programer_id',string='Program manager')
    due_date = fields.Datetime( string="Due Date",related='job_order_id.sale_order_id.commitment_date')
    due_date_as_char = fields.Char(string="Due Date", compute='_compute_due_date_as_char', store=True)


    mrp_bom_line_id = fields.One2many('mrp.bom.line', related='production_id.bom_id.bom_line_ids', string='BOM Lines')
    detail_no = fields.Char(string='Detail No',related='mrp_bom_line_id.detail_no',store=True)
    mo_name = fields.Char(string='WO MO',related='production_id.name',store=True)
    priority = fields.Selection([('0', 'Very Low'), ('1', 'Low'), ('2', 'Normal'), ('3', 'High')], string='Priority',readonly=True,related='job_order_id.priority')

    component_state = fields.Selection([
        ('waiting', 'Waiting for components'),
        ('partially', 'Partially available'),
        ('fully', 'Full available')], string='Component state',
        compute='_compute_component_state', store=True,
        default='waiting', copy=False, readonly=True, recursive=True, index=True)
    
    total_built_qty = fields.Float(string='Total built Qty',help='The number of product that will be all calulated with damaged pieces ')


    @api.depends('due_date')
    def _compute_due_date_as_char(self):
        for record in self:
            if record.due_date:
                # Format the date and time as a string (adjust the format as needed)
                formatted_date_time = record.due_date.strftime('%m/%d/%Y %H:%M:%S')
                record.due_date_as_char = formatted_date_time
            else:
                record.due_date_as_char = ''


    



# ---Getting Work Order Name
    def name_get(self):
        res = []
        for wo in self:


              res.append((wo.id, "%s - %s - %s - %s" % (wo.detail_no, wo.name,wo.workcenter_id.name, wo.product_id.name)))
        return res
#  open workcenter click on the tree view's button for assign amploye to the workcenter
    def open_workcenter(self):
        workcenter_id = self.workcenter_id.id
        view_id = self.env.ref('edp_job_planning.mrp_workcenter_view_from_gantt_view').id
        
        return {
            'name': self.workcenter_id.name,
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mrp.workcenter',
            'view_id': view_id,
            'res_id': workcenter_id,
            'target': 'new',
        }

    @api.depends('move_raw_ids.product_id.qty_available')
    def _compute_component_state(self):
        # stock available then state change
    
        for workorder in self:
         
         stocks = workorder.move_raw_ids

         if stocks:
            for stock in stocks:

                if stock.product_id.qty_available <= 0 : 
                        workorder.component_state = 'waiting'

                if  stock.product_id.qty_available > 0 and stock.product_id.qty_available < workorder.qty_production : 
                        workorder.component_state = 'partially'

                if stock.product_id.qty_available > 0 and stock.product_id.qty_available  >= workorder.qty_production: 
                        workorder.component_state = 'fully'

    

    def action_back(self):
                action = self.env["ir.actions.actions"]._for_xml_id("mrp.mrp_workcenter_kanban_action")
                action['name'] = 'Work Centers Overview'
                action['target'] = 'main'
                action['view_id'] = 'mrp.mrp_workcenter_kanban'
                action['context'] = {
                    'no_breadcrumbs': True,
                }
                return clean_action(action, self.env)

    def stop_running_workorder_timers(self):
        domain = [('user_id', '=', self.env.user.id), ('date_end', '=', False)]
        self.env['mrp.workcenter.productivity'].search(domain, limit=None)._close()
        
        
    def change_expected_duration(self):
        for work_order in self:
            
            if work_order.mrp_bom_line_id.bom_id.parent_bom_id:
            
                bom_line = self.env['mrp.bom.line'].search([
                            ('bom_id', '=', work_order.mrp_bom_line_id.bom_id.parent_bom_id.id),
                            ('detail_no', '=', work_order.detail_no)  # Ensure this field exists in your model
                        ], limit=1)
                bom_prep_operation_line_ids = bom_line.bom_prep_operation_line_ids.filtered(lambda r: r.prep_sequence > 0 and r.name == work_order.name )
                
                for bom_prep_operation_line in bom_prep_operation_line_ids:
             
             
                    run_time = bom_prep_operation_line.run_time * bom_line.unit_quantity
                    setup_time =  (bom_prep_operation_line.setup_time/ work_order.mrp_bom_line_id.bom_id.parent_bom_id.product_qty)
                    
                    expected = work_order.qty_production * (run_time + setup_time)
                    work_order.duration_expected = expected
    
    def button_start(self):
        self.stop_running_workorder_timers()
        res = super().button_start()
        
        employee = self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)

        if employee:
            # Get last attendance record of employee (most recent check_in)
            last_attendance = self.env['hr.attendance'].search(
                [('employee_id', '=', employee.id)],
                order="check_in desc",
                limit=1
            )

            if not last_attendance or last_attendance.check_out:
                # No attendance OR last one is closed → create new check-in
                self.env['hr.attendance'].create({
                    'employee_id': employee.id,
                    'check_in': fields.Datetime.now(),
                })
            else:
                # Last attendance is still open (no check_out) → do nothing
                pass
        
        return res
    
    
    def find_is_general_employee(self,employee_id):
         is_general_employee = False
         parent_name = employee_id.department_id.parent_id.name if employee_id.department_id.parent_id else ""
         if parent_name and "Assembly" in parent_name:
                is_general_employee = True
         if not employee_id:
            is_general_employee = False

         return is_general_employee
    
    
    
    def button_pending(self):
        self.ensure_one()

        # Check if current user belongs to "General Employee" group
        is_general_employee = self.find_is_general_employee(self.env.user.employee_id)  # replace with real group XML ID
        if is_general_employee:
            # Block pause for general employees
            raise UserError("You are not allowed to pause this timer. Please start a new work order timer, or check out if your shift has ended.")
        else:
            # Managers / other roles can pause
            self.end_previous()
            