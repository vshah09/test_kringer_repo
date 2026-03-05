from odoo import api,fields,models,_ 
from odoo.exceptions import UserError
from collections import Counter
class PrepLabourCalculation(models.TransientModel):
    _name= "prep.labour.calculation.wizard"
    _description ="This will show the calculation used for different prep operations"
    bom_id = fields.Many2one('mrp.bom', "Bom Id")
    # engineering_task = fields.Char(string="Engineering Task")
    # hour = fields.Float(string="Hour",default=1)
    
    product_qty = fields.Float(string="Product Qty")
    labour_rate_cad = fields.Float(string="Labour Rate (CAD)")
    material_markup = fields.Float(string="Material Markup %")
    labour_markup = fields.Float(string="Labour Markup %")
    commission =  fields.Float(string="Commissions Rate %")
    duty_cost_per =  fields.Float(string="Duty Rate %")
    freight_rate_per_load = fields.Float(string="Freight Cost/Load")
    brokergae_cost_per_load = fields.Float(string="Brokerage Cost/Load")
    total_truck_loads = fields.Float(string="Total Truck Loads")
    
    prep_labour_cost_total = fields.Float(string="Prep Labour Cost")
    assembly_labour_cost_total = fields.Float(string="Assembly Labour Cost")
    material_cost_total = fields.Float(string="Material Cost")
    mateiral_markup_cost_total = fields.Float(string="Material Markup Cost")
    labour_markup_cost_total = fields.Float(string="Labour Markup Cost")

    commission_cost_total = fields.Float(string="Commission Cost")
    actual_freight_cost = fields.Float(string="Actual Freight Cost")
    freight_cost = fields.Float(string="Freight Cost")
    duty_cost =  fields.Float(string="Duty Cost")
    brokerage_cost = fields.Float(string="Brokerage Cost")
    basic_selling_price =  fields.Float(string="Basic Selling Cost")


    prep_labour_line_ids = fields.One2many('prep.labour.calculation.lines.wizard', 'bom_id')
    assembly_labour_line_ids = fields.One2many('assembly.labour.calculation.lines.wizard', 'bom_id')
    material_cost_line_ids = fields.One2many('material.cost.calculation.lines.wizard', 'bom_id')
    material_markup_cost_line_ids = fields.One2many('material.markup.cost.calculation.lines.wizard', 'bom_id')
    labour_markup_cost_line_ids = fields.One2many('labour.markup.cost.calculation.lines.wizard', 'bom_id')
    commission_cost_line_ids = fields.One2many('commission.cost.calculation.lines.wizard', 'bom_id')

    basic_selling_price_line_ids = fields.One2many('basic.selling.price.cost.calculation.lines.wizard' ,'bom_id')
    duty_cost_line_ids = fields.One2many('basic.selling.price.cost.calculation.lines.wizard' ,'bom_id')


    @api.model
    def default_get(self,default_fields):
        res = super(PrepLabourCalculation, self).default_get(default_fields)
        
        mrp_bom_id = self.env.context.get('parent_id')
        res['bom_id']=self.env['mrp.bom'].search([('id','=',mrp_bom_id)],limit=1)
        mrp_bom_id=res['bom_id']

        res['product_qty']=mrp_bom_id.product_qty
        res['labour_rate_cad']=mrp_bom_id.currency_configuration_ids.filtered(lambda ccid: ccid.currency_id.name == 'CAD').labour_rate
        res['material_markup'] = mrp_bom_id.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'material_markup').rate
        res['labour_markup']=mrp_bom_id.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'labour_markup').rate
        res['commission'] = mrp_bom_id.summary_cost_chart_ids.filtered(lambda sdtid: sdtid.cost_rate_type == 'commission_rate').rate
        res['duty_cost_per'] = mrp_bom_id.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'duty_cost_per').rate
        res['freight_rate_per_load'] = mrp_bom_id.summary_cost_chart_ids.filtered(lambda sdtid: sdtid.cost_rate_type == 'freight_cost_per_load').rate
        res['brokergae_cost_per_load'] = mrp_bom_id.summary_cost_chart_ids.filtered(lambda sdtid: sdtid.cost_rate_type == 'brokerage_cost_per_load').rate
        res['total_truck_loads'] = mrp_bom_id.summary_cost_chart_ids.filtered(lambda sdtid: sdtid.cost_rate_type == 'total_truck_loads').rate
        res['actual_freight_cost'] = mrp_bom_id.summary_cost_chart_ids.filtered(lambda sdtid: sdtid.cost_rate_type == 'actual_freight').rate
        res['freight_cost'] = res['actual_freight_cost'] * res['total_truck_loads'] / res['product_qty']
        res['brokerage_cost'] = res['total_truck_loads'] * res['brokergae_cost_per_load'] / res['product_qty']


        res['prep_labour_cost_total'] = 0
        res['assembly_labour_cost_total'] = 0
        res['material_cost_total'] = 0
        res['mateiral_markup_cost_total'] = 0
        res['labour_markup_cost_total'] = 0
        res['commission_cost_total']=0

        prep_lines = [(5,0,0)]
        assembly_lines = [(5,0,0)]
        material_cost_lines = [(5,0,0)]
        material_markup_cost_lines = [(5,0,0)]
        labour_markup_cost_lines = [(5,0,0)]
        commission_cost_lines=[(5,0,0)]
        basic_selling_price_lines = [(5,0,0)]

        prep_lines_dict={}
        assembly_vals = {
                'name' : 'Individual Detail Based Cost',
                'display_type' : 'line_section'
        }
        assembly_lines.append((0,0,assembly_vals))
        for mrp_bom_line in mrp_bom_id.bom_line_ids:

            unit_quantity = mrp_bom_line.unit_quantity
            total_quantity = mrp_bom_line.product_qty
            prep_labour_cost=0

            # prep_vals = {
            #     'name' : mrp_bom_line.product_id.name+' - Detail No ' + mrp_bom_line.detail_no,
            #     'display_type' : 'line_section'
            # }
            # prep_lines.append((0,0,prep_vals))
            for prep_operation in mrp_bom_line.bom_prep_operation_line_ids:
                run_time_cal = (prep_operation.run_time * unit_quantity) 
                setup_time_cal = prep_operation.setup_time / mrp_bom_id.product_qty
                operation_name = prep_operation.name
                if prep_operation.prep_sequence==0:
                    continue
                prep_vals = {
                    'name': mrp_bom_line.detail_no,
                    'operation_name':operation_name,
                    'Unit_Qty':unit_quantity,
                    # 'Total_Qty':total_quantity,
                    'run_time':prep_operation.run_time,
                    'effective_run_time': run_time_cal,
                    'setup_time':prep_operation.setup_time,
                    'setup_time_per_piece':setup_time_cal,
                    'qty_totals': run_time_cal + setup_time_cal,
                    'total_hours_per_piece':(run_time_cal +  setup_time_cal)/60,
                    'total_hours': (run_time_cal +  setup_time_cal)*mrp_bom_id.product_qty/60,
                    'cad_cost' : ((run_time_cal +  setup_time_cal)/60)*res['labour_rate_cad']

                } 
                prep_labour_cost += prep_vals['cad_cost']
                
                if operation_name not in prep_lines_dict:
                    prep_lines_dict[operation_name]=[prep_vals]
                else:
                    prep_lines_dict[operation_name].append(prep_vals)
                # prep_lines.append((0,0,prep_vals))
        

            # Assembly cost adding vals
            assembly_run_time = mrp_bom_line.assembly_labour * unit_quantity
            assembly_setup_time = mrp_bom_line.assembly_setup_time/mrp_bom_id.product_qty
            assembly_labour_cost = ((assembly_run_time + mrp_bom_line.assembly_setup_time)/60)*res['labour_rate_cad']
            assembly_vals = {
                    'name': mrp_bom_line.detail_no,
                    'Unit_Qty':unit_quantity,
                    'assembly_labour':mrp_bom_line.assembly_labour,
                    'effective_run_time': assembly_run_time,
                    'support_time':mrp_bom_line.assembly_setup_time,
                    'setup_time_per_piece':assembly_setup_time,
                    'qty_totals': assembly_run_time + assembly_setup_time,
                    'total_hours_per_piece':(assembly_run_time + assembly_setup_time)/(60),
                    'total_hours': (assembly_run_time +  assembly_setup_time)*mrp_bom_id.product_qty/60,
                    'cad_cost' : ((assembly_run_time + assembly_setup_time)/60)*res['labour_rate_cad']
                } 
            assembly_lines.append((0,0,assembly_vals))

            bom_line_freight_cost = (mrp_bom_line.freight_rate * mrp_bom_line.no_truck_loads) + (mrp_bom_line.pallet_rate * mrp_bom_line.pallet_count)

            # Material cost values
            material_cost_vals={
                'name': mrp_bom_line.detail_no,
                'total_cost' : mrp_bom_line.total_cost,
                'exchange_buy_rate' : mrp_bom_line.exchange_buy_rate,
                'total_cost_cad' : mrp_bom_line.total_cost_cad,
                'cad_cost': mrp_bom_line.total_cost_cad / mrp_bom_id.product_qty,
                # 'cad_cost': mrp_bom_line.cost_cad_piece #Without Freight Cost Allocation
                'freight_cost_allocation': bom_line_freight_cost
            }
            material_cost = mrp_bom_line.total_cost_cad / mrp_bom_id.product_qty
            material_cost_lines.append((0,0,material_cost_vals))

            # Material Markup Cost calculation
            material_markup_cost = material_cost * res['material_markup'] / 100
            material_markup_cost_vals={
                'name': mrp_bom_line.detail_no,
                'material_cost' :material_cost,
                'cad_cost': material_markup_cost
            }
            material_markup_cost_lines.append((0,0,material_markup_cost_vals))
            
            
            labour_markup_cost = (prep_labour_cost+ assembly_labour_cost) * res['labour_markup'] / 100
            labour_markup_cost_vals={
                'name': mrp_bom_line.detail_no,
                'prep_labour_cost' :prep_labour_cost,
                'assembly_labour_cost' :assembly_labour_cost,
                'cad_cost': labour_markup_cost
            }
            labour_markup_cost_lines.append((0,0,labour_markup_cost_vals))

            # Commision Cost Calculation
            commission_cost = ( prep_labour_cost + assembly_labour_cost + material_cost + material_markup_cost )* res['commission'] / 100
            commission_cost_vals={
                'name': mrp_bom_line.detail_no,
                'prep_labour_cost' :prep_labour_cost,
                'assembly_labour_cost' :assembly_labour_cost,
                'material_cost' :material_cost,
                'material_markup_cost' :material_markup_cost,
                'cad_cost': commission_cost
            }
            commission_cost_lines.append((0,0,commission_cost_vals))

            res['prep_labour_cost_total'] += prep_labour_cost
            res['assembly_labour_cost_total'] += assembly_labour_cost 
            res['material_cost_total'] += material_cost
            res['mateiral_markup_cost_total'] += material_markup_cost
            res['labour_markup_cost_total'] += labour_markup_cost
            res['commission_cost_total'] += commission_cost
            res['freight_cost'] += bom_line_freight_cost

        prep_vals_total = Counter()
        for operation in prep_lines_dict:
            
            prep_vals = {
                'name' : operation,
                'display_type' : 'line_section'
            }
            prep_lines.append((0,0,prep_vals))
            prep_vals_subtotal = Counter()
            for prep_vals in prep_lines_dict[operation]:
                prep_lines.append((0,0,prep_vals))
                prep_vals_subtotal.update(prep_vals)
            prep_vals_subtotal['name']='Subtotal'
            prep_lines.append((0,0,prep_vals_subtotal))
            prep_vals_total.update(prep_vals_subtotal)
        prep_vals_total['name']='Total'

        prep_vals = {
                'name' : 'Total Prep Labour',
                'display_type' : 'line_section'
        }
        prep_lines.append((0,0,prep_vals))
        
        prep_lines.append((0,0,prep_vals_total))
        
        
        assembly_vals = {
                'name' : 'Operations Cost',
                'display_type' : 'line_section'
        }
        assembly_lines.append((0,0,assembly_vals))
        
        for operation in mrp_bom_id.operation_ids:
            assembly_run_time = operation.time_cycle
            total_time = assembly_run_time + operation.setup_time/mrp_bom_id.product_qty
            assembly_vals = {
                        'name': operation.name,
                        'Unit_Qty':1,
                        'assembly_labour':assembly_run_time,
                        'effective_run_time': assembly_run_time,
                        'support_time':operation.setup_time,
                        'setup_time_per_piece':operation.setup_time/mrp_bom_id.product_qty,
                        'qty_totals': total_time,
                        'total_hours_per_piece':total_time/60,
                        'total_hours': mrp_bom_id.product_qty*total_time/60,
                        'cad_cost' : ((total_time)/60)*res['labour_rate_cad']
                    } 
            assembly_lines.append((0,0,assembly_vals))

        assembly_vals = {
                'name' : 'Total ',
                'display_type' : 'line_section'
        }
        assembly_lines.append((0,0,assembly_vals))

        res['prep_labour_line_ids']=prep_lines
        res['assembly_labour_line_ids']=assembly_lines
        res['material_cost_line_ids']=material_cost_lines
        res['material_markup_cost_line_ids']=material_markup_cost_lines
        res['labour_markup_cost_line_ids']=labour_markup_cost_lines
        res['commission_cost_line_ids']=commission_cost_lines
        res['duty_cost'] = ( res['prep_labour_cost_total'] + res['assembly_labour_cost_total'] + res['material_cost_total'] + res['mateiral_markup_cost_total'] + res['commission_cost_total'] +res['freight_cost'])* res['duty_cost_per'] /100
        
        
        basic_selling_price_lines.append((0,0,{'operation': 'Prep Labour' ,'cost': res['prep_labour_cost_total']}))
        basic_selling_price_lines.append((0,0,{'operation': 'Assembly Labour','cost':res['assembly_labour_cost_total']  }))
        basic_selling_price_lines.append((0,0,{'operation': 'Material Cost','cost':res['material_cost_total'] }))
        basic_selling_price_lines.append((0,0,{'operation': 'Material Markup','cost': res['mateiral_markup_cost_total']}))
        basic_selling_price_lines.append((0,0,{'operation': 'Labour Markup','cost': res['labour_markup_cost_total']}))
        basic_selling_price_lines.append((0,0,{'operation': 'Commissions','cost': res['commission_cost_total']  }))
        basic_selling_price_lines.append((0,0,{'operation': 'Freight Cost','cost': res['freight_cost'] }))
        
        res['duty_cost_line_ids'] = basic_selling_price_lines.copy()

        basic_selling_price_lines.append((0,0,{'operation': 'Duty Cost','cost': res['duty_cost'] }))
        basic_selling_price_lines.append((0,0,{'operation': 'Brokerage Cost','cost': res['brokerage_cost'] }))
        
        inbound_freight_rate = 0
        # inbound_freight = mrp_bom_id.summary_cost_chart_ids.filtered(lambda sdtid: sdtid.cost_rate_type == 'inbound_freight')
        
        # if inbound_freight:
        #     basic_selling_price_lines.append((0,0,{'operation': 'Inbound Freight Cost','cost': inbound_freight.rate}))
        #     inbound_freight_rate = inbound_freight.rate
        
        res['basic_selling_price'] = res['prep_labour_cost_total'] + res['assembly_labour_cost_total'] + res['material_cost_total'] + res['mateiral_markup_cost_total'] +res['labour_markup_cost_total']   + res['commission_cost_total'] +res['freight_cost'] + res['duty_cost'] + res['brokerage_cost'] + inbound_freight_rate
        
        if mrp_bom_id.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'include_engineering_cost').is_enable:

            engineering_task_cost =  mrp_bom_id.summary_detail_table_ids.filtered(lambda sdtid: sdtid.summary_detail_type == 'engineering_task').cad_cost
            basic_selling_price_lines.append((0,0,{'operation': 'Engineering Task Cost','cost': engineering_task_cost}))
            res['basic_selling_price'] += engineering_task_cost

        if mrp_bom_id.summary_cost_chart_ids.filtered(lambda sccid: sccid.cost_rate_type == 'include_shop_cost').is_enable: 
            
            shop_floor_task_cost = mrp_bom_id.summary_detail_table_ids.filtered(lambda sdtid: sdtid.summary_detail_type == 'shop_floor_task').cad_cost
            basic_selling_price_lines.append((0,0,{'operation': 'Shop Floor Task Cost','cost': shop_floor_task_cost}))
            res['basic_selling_price'] += shop_floor_task_cost

        res['basic_selling_price_line_ids'] = basic_selling_price_lines

        return res
   


class EngineeringTaskLines(models.TransientModel):
    _name='prep.labour.calculation.lines.wizard'
    _description = "prep.labour.calculation.lines.wizard"

    # Operation Name, Run Time, Setup/piece, Total Min, Total Hours, Total Hours/piece
    # Drill, 100, 20, 120, 2, 2
    # Saw Cut, 200, 40, 240, 4, 4

    bom_id = fields.Many2one('prep.labour.calculation.lines.wizard', "Bom Id")
    display_type = fields.Selection([
        ('line_section', "Section"),
        ('line_note', "Note")], default=False, help="Technical field for UX purpose.")

    name=fields.Char(string="Operation")
    operation_name=fields.Char(string="Operation Name")
    Unit_Qty = fields.Float(string="Unit Quantity")
    
    run_time = fields.Float(string="Run Time")
    effective_run_time = fields.Float(string="Run Time Prep Labour")
    setup_time = fields.Float(string="SetUp(t)")
    setup_time_per_piece = fields.Float(string="SetUp Time/piece")
    qty_totals = fields.Float(string="Qty Totals")
    total_hours =  fields.Float(string="Total Hours")
    total_hours_per_piece =  fields.Float(string="Total Hours/Piece")
    cad_cost = fields.Float(string='Cad Cost')


class AssemblyLabourLines(models.TransientModel):
    _name='assembly.labour.calculation.lines.wizard'

    display_type = fields.Selection([
        ('line_section', "Section"),
        ('line_note', "Note")], default=False, help="Technical field for UX purpose.")
    bom_id = fields.Many2one('prep.labour.calculation.lines.wizard', "Bom Id")
    # display_type = fields.Selection([
    #     ('line_section', "Section"),
    #     ('line_note', "Note")], default=False, help="Technical field for UX purpose.")

    name=fields.Char(string="Details")
    # operation_name=fields.Char(string="Operation Name")
    Unit_Qty = fields.Float(string="Unit Quantity")
    Total_Qty = fields.Float(string="Total Quantity")
    
    assembly_labour = fields.Float(string="Asesembly Labour")
    effective_run_time = fields.Float(string="Run Time")
    # effective_run_time = fields.Float(string="Run Time Prep Labour")
    support_time = fields.Float(string="SetUp(t)")
    setup_time_per_piece = fields.Float(string="SetUp Time/piece")
    qty_totals = fields.Float(string="Qty Totals")
    total_hours =  fields.Float(string="Total Hours")
    total_hours_per_piece =  fields.Float(string="Total Hours/Piece")
    cad_cost = fields.Float(string='Cad Cost')

    # @api.model
    # def on_row_clicked(self):
    #     print("Row click function")
    #     print(self)
    # # Check if the current user has the required access rights to open the wizard
    #     if not self.env.user.has_group('your_module.group_wizard_access'):
    #         raise UserError("You don't have the required access rights to open the wizard.")

    # # Create and open the wizard
    #     wizard = self.env['your_module.wizard'].create({})
    #     return {
    #         'name': 'Wizard',
    #         'type': 'ir.actions.act_window',
    #         'res_model': 'your_module.wizard',
    #         'res_id': wizard.id,
    #         'view_mode': 'form',
    #         'target': 'new',
    #     }



class MateiralCostLines(models.TransientModel):
    _name='material.cost.calculation.lines.wizard'
    _description = "material.cost.calculation.lines.wizard"

    bom_id = fields.Many2one('prep.labour.calculation.lines.wizard', "Bom Id")
    name = fields.Char(string="Details")
    total_cost = fields.Float(string='Total Cost')
    exchange_buy_rate = fields.Float(string='Exchnage Buy Rate')
    total_cost_cad = fields.Float(string='total Cost(CAD)')
    cad_cost = fields.Float(string='Cad Cost')
    freight_cost_allocation = fields.Float(string='Freight Cost Allocation')

class MateiralMarkupCostLines(models.TransientModel):
    _name='material.markup.cost.calculation.lines.wizard'
    _description = "material.markup.cost.calculation.lines.wizard"

    bom_id = fields.Many2one('prep.labour.calculation.lines.wizard', "Bom Id")
    name=fields.Char(string="Details")
    material_cost = fields.Float(string='Material Cost')
    cad_cost = fields.Float(string='Cad Cost')
    
class LabourMarkupCostLines(models.TransientModel):
    _name='labour.markup.cost.calculation.lines.wizard'
    _description = "labour.markup.cost.calculation.lines.wizard"

    bom_id = fields.Many2one('prep.labour.calculation.lines.wizard', "Bom Id")
    name=fields.Char(string="Details")
    prep_labour_cost = fields.Float(string='Prep Labour Cost')
    assembly_labour_cost = fields.Float(string='Assembly Labour Cost')
    labour_markup_cost = fields.Float(string='Labour Markup Cost')
    cad_cost = fields.Float(string='Cad Cost')

class CommisionsCostLines(models.TransientModel):
    _name='commission.cost.calculation.lines.wizard'
    _description = "commission.cost.calculation.lines.wizard"

    bom_id = fields.Many2one('prep.labour.calculation.lines.wizard', "Bom Id")
    name=fields.Char(string="Details")
    prep_labour_cost = fields.Float(string='Prep Labour Cost')
    assembly_labour_cost = fields.Float(string='Assembly Labour Cost')
    material_cost = fields.Float(string='Material Cost')
    material_markup_cost = fields.Float(string='Material Markup Cost')
    cad_cost = fields.Float(string='Cad Cost')

class BasicSellingPriceCostLines(models.TransientModel):
    _name='basic.selling.price.cost.calculation.lines.wizard'
    _description = "basic.selling.price.cost.calculation.lines.wizard"

    bom_id = fields.Many2one('prep.labour.calculation.lines.wizard', "Bom Id")
    operation=fields.Char(string="Operation")
    cost = fields.Float(string='Cost')
    

