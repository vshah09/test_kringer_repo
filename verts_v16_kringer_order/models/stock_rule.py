# -*- coding: utf-8 -*-

from collections import defaultdict

from odoo import api, models, SUPERUSER_ID, _
from odoo.tools import float_compare


class StockRule(models.Model):
    _inherit = 'stock.rule'

    @api.model
    def _run_manufacture(self, procurements):
        productions_values_by_company = defaultdict(list)
        for procurement, rule in procurements:
            if float_compare(procurement.product_qty, 0, precision_rounding=procurement.product_uom.rounding) <= 0:
                # If procurement contains negative quantity, don't create a MO that would be for a negative value.
                continue
            procurement.values['origin'] = procurement.origin 
            bom = rule._get_matching_bom(procurement.product_id, procurement.company_id, procurement.values)
            productions_values_by_company[procurement.company_id.id].append(rule._prepare_mo_vals(*procurement, bom))

        for company_id, productions_values in productions_values_by_company.items():
            # create the MO as SUPERUSER because the current user may not have the rights to do it (mto product launched by a sale for example)
            productions = self.env['mrp.production'].with_user(SUPERUSER_ID).sudo().with_company(company_id).create(productions_values)
            productions.filtered(lambda p: (not p.orderpoint_id and p.move_raw_ids) or \
                                           (p.move_dest_ids.procure_method != 'make_to_order' and not p.move_raw_ids and not p.workorder_ids)).action_confirm()
            for production in productions:
                origin_production = production.move_dest_ids and production.move_dest_ids[
                    0].raw_material_production_id or False
                orderpoint = production.orderpoint_id
                if orderpoint and orderpoint.create_uid.id == SUPERUSER_ID and orderpoint.trigger == 'manual':
                    production.message_post(
                        body=_('This production order has been created from Replenishment Report.'),
                        message_type='comment',
                        subtype_xmlid='mail.mt_note')
                elif orderpoint:
                    production.message_post_with_source(
                        'mail.message_origin_link',
                        render_values={'self': production, 'origin': orderpoint},
                        subtype_xmlid='mail.mt_note')
                elif origin_production:
                    production.message_post_with_source('mail.message_origin_link', render_values={'self': production, 'origin': origin_production},subtype_xmlid='mail.mt_note')
        return True

    def _get_matching_bom(self, product_id, company_id, values):
        res = super(StockRule, self)._get_matching_bom(product_id, company_id, values)
        sale_order = self.env['sale.order'].search([('name', '=', values.get("origin"))])
        if sale_order:
            line_mrp_bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', product_id.product_tmpl_id.id),
                                                       ('sale_order_id', '=', sale_order.id)], limit=1)
            if line_mrp_bom:
                return line_mrp_bom
        if values.get('bom_line_id'):
            bom_line = self.env['mrp.bom.line'].browse(int(values.get('bom_line_id')))
            mrp_bom = self.env['mrp.bom'].search([('parent_bom_id', '=', bom_line.bom_id.id),('product_tmpl_id', '=', product_id.product_tmpl_id.id)], limit=1)
            if mrp_bom:
                return mrp_bom
        return res

    def _prepare_mo_vals(self, product_id, product_qty, product_uom, location_id, name, origin, company_id, values, bom):
        res = super()._prepare_mo_vals(product_id, product_qty, product_uom, location_id, name, origin, company_id, values, bom)
        production = self.env['mrp.production'].search([('name', '=', origin)], limit=1)
        if production:
            res['kringer_priority'] = production.kringer_priority
            # res['product_qty'] = production.product_qty
            res['release_order_id'] = production.release_order_id.id
            res['job_order_id'] = production.job_order_id.id
        return res


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _set_product_qty(self):
        return True
