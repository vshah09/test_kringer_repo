
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):

    _logger.info("\n\n Into Pre Migrate script of Kringer Order  \n\n")

    # custom_module_list = ('edp_purchase_module',
    #                       'edp_jobs',
    #                       'edp_job_reports',
    #                       'edp_mrp_extended',
    #                       'edp_shipping_delivery',
    #                       'edp_timesheet_attendance',
    #                       'edp_project',
    #                       'edp_cost_analysis',
    #                       'edp_bom_support_task',
    #                       'edp_bom_summary',
    #                       'edp_product',
    #                       'base_user_role',
    #                       'edp_sales_module',
    #                       'verts_v16_workcenter',
    #                       'edp_job_planning'
    #                       )

    cr.execute("""DELETE from ir_ui_view where id in (
                    select res_id from ir_model_data where model = 'ir.ui.view' and module in 
                    (           'edp_purchase_module',
                                'edp_jobs',
                                'edp_job_reports',
                                'edp_mrp_extended',
                                'edp_shipping_delivery',
                                'edp_timesheet_attendance',
                                'edp_project',
                                'edp_cost_analysis',
                                'edp_bom_support_task',
                                'edp_bom_summary',
                                'edp_product',
                                'base_user_role',
                                'edp_sales_module',
                                'verts_v16_workcenter',
                                'verts_v16_kringer_order',
                                'verts_v16_kringer_product',
                                'edp_job_planning',
                                'edp_hr',
                                'edp_nesting'
                                )
                )""")
    
    _logger.info("Deleted %s custom views ", cr.rowcount)

    
    # noupdate_module_list = ('hr.employee',
    #                         'product.template',
    #                         'res.partner',
    #                         'uom.uom',
    #                         'hr.department',
    #                         'hr.job',
    #                         'uom.category',
    #                         'prep.operation',
    #                         'product.category',
    #                         'hr.contract.type',
    #                         'formula.type',
    #                         'vehicle.type')

    cr.execute("""update ir_model_data set noupdate = true where module = 'kringer_master_data' and model 
                    in ('hr.employee',
                        'product.template',
                        'res.partner',
                        'uom.uom',
                        'hr.department',
                        'hr.job',
                        'uom.category',
                        'prep.operation',
                        'product.category',
                        'hr.contract.type',
                        'formula.type',
                        'vehicle.type'
                )""")
    
    _logger.info("Updated %s records for no update parameter on ir model data for kringer master",cr.rowcount)

    _logger.info("\n pre_init kringer order END \n")
    
   
    
