from odoo import api, fields, models

class barcode_printer_list(models.Model):
    _name = 'barcode.printer.list'
    _description = "barcode printer list"

     
    name        =   fields.Char("Printer Name",required=True)
    code        =   fields.Char("Printer Code",required=True)
    # location_id =   fields.Many2one('ews.location',string="Printer Location")
    
    activated  =   fields.Boolean("Active",default=True)