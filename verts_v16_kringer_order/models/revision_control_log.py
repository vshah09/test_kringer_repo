# -*- coding: utf-8 -*-

from odoo import models, fields, api


class RevisionControlLog(models.Model):
    _name = 'revision.control.log'
    _description="Revision Control Log"

    job_order_id = fields.Many2one('job.order', "Job Order")
    detail_no = fields.Char("Detail No")
    bom_revision_no = fields.Char("Bom Revision No")
    revision_type = fields.Many2one('revision.type', 'Revision Type')
    revision_description = fields.Text("Revision Description")
    customer_driven = fields.Boolean("Customer Driven")
    revision_date = fields.Datetime("Revision Date")
    user_id = fields.Many2one('res.users', 'Revised By')
    bom_id = fields.Many2one("mrp.bom","Bom")


class RevisionType(models.Model):
    _name = 'revision.type'
    _description="Revision Type"

    name = fields.Char("Name")
