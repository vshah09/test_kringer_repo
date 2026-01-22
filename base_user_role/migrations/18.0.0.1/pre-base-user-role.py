
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):

    _logger.info("\n\n Into Pre Migrate script of Base User role  \n\n")



    cr.execute("""update ir_model_data set noupdate = true where module = 'base_user_role' and model 
                    ='ir.model.access'""")
    cr.execute("""update ir_model_data set noupdate = true where module = 'base_user_role' and model 
                    ='res.users.role'""")
    
    _logger.info("Updated %s records for no update parameter on ir model data for base user role",cr.rowcount)

    _logger.info("\n pre_init base user role END \n")
    
   
    
