from odoo import api, fields, models

class AttendanceVarianceReasons(models.Model):
    
    _name = 'attendance.variance.reasons'
    _description='It will give user option to add a reason why they started early/late or finished late'

    name = fields.Char('Reason')

    late_start = fields.Boolean(string='Late Start')
    early_start = fields.Boolean(string='Early Start')
    late_finish = fields.Boolean(string='Late Finish')

class LateStartReview(models.Model):
    _name = 'late.start.review'
    _description = 'Late Start Review'

    reason_id = fields.Many2one('attendance.variance.reasons', string='Reason',domain="[('late_start', '=', True)]")
    attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report', string='Attendance Report',readonly=True)
    review_status = fields.Selection([
        ('approved', 'Excused'),
        ('denied', 'Not Excused'),
    ], string='Review Status', default='approved')
    def action_save(self):
        self.attendance_report_id.got_late_early_start_flag_approval = True
        return
    def action_close(self):
        return 
    
class EarlyStartReview(models.Model):
    _name = 'early.start.review'
    _description = 'Early Start Review'

    reason_id = fields.Many2one('attendance.variance.reasons', string='Reason',domain="[('early_start', '=', True)]")
    attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report', string='Attendance Report',readonly=True)
    review_status = fields.Selection([
        ('approved', 'O.T Appvoed'),
        ('denied', 'O.T Denied'),
    ], string='Review Status', default='approved')

    def action_save(self):
        self.attendance_report_id.got_late_early_start_flag_approval = True
        return
    def action_close(self):
        return 
    
class LateFinishReview(models.Model):
    _name = 'late.finish.review'
    _description = 'Late Finish Review'

    reason_id = fields.Many2one('attendance.variance.reasons', string='Reason',domain="[('late_finish', '=', True)]")
    attendance_report_id = fields.Many2one('edp.hr.timesheet.attendance.report', string='Attendance Report',readonly=True)
    review_status = fields.Selection([
        ('approved', 'O.T Appvoed'),
        ('denied', 'O.T Denied'),
    ], string='Review Status', default='approved')

    def action_save(self):
        self.attendance_report_id.got_late_early_end_flag_approval = True
        return
    def action_close(self):
        return 