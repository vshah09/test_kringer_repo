from odoo import models, fields, api
import math

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from itertools import combinations, accumulate
from collections import Counter,defaultdict
from functools import lru_cache
import io
import base64
import xlsxwriter
import time
from markupsafe import Markup





class MaterialNestingCalculator(models.Model):
    _name = 'material.nesting.calculator'
    _description = 'Material Nesting Calculator'

    name = fields.Char(string="Name", default="Water Jet Nesting", required=True)
    stock_length = fields.Float(string="Stock Length (inches)",default=144, required=True,copy=True)
    total_quantity = fields.Integer(string="Total Quantity", default=1, required=True,copy=True)
    scrap_allowance = fields.Float(string="Scrap Allowance (inches)", default=0.125,digits=(10, 3),copy=True)
    cut_length_ids = fields.One2many('material.nesting.line', 'plan_id', string="Cut Lengths", copy=True)
    result_ids = fields.One2many('material.nesting.result', 'plan_id', string="Results")
    total_bar_quantity = fields.Integer(string="Total used Bar", 
        compute='_compute_totals' )

    total_scrap_quantity = fields.Integer(string="Total Scrap Bar", 
        compute='_compute_totals' )

    excel_file = fields.Binary(string="Download Excel File", readonly=True)
    excel_filename = fields.Char(string="Excel Filename", default="NestingResults.xlsx")

    result_dhara = fields.Text()
    result_string = fields.Char(string="Result String")

    total_scrap_tolerance = fields.Float(string="Total Scrap Tolerance", default=0.0,digits=(10, 2),copy=True)

    @api.depends('result_ids.bar_number', 'result_ids.total_scrap')
    def _compute_totals(self):
        for record in self:
            # Calculate the total for bar_number
            bar_numbers = [int(bar) for bar in record.result_ids.mapped('bar_number') if bar.isdigit()]
            record.total_bar_quantity = sum(bar_numbers)

            # Calculate the total for total_scrap
            record.total_scrap_quantity = sum(record.result_ids.mapped('whole_scrap'))

    @api.model_create_multi
    def create(self, vals_list):
        res = super(MaterialNestingCalculator, self).create(vals_list)
        
        # Update the 'name' field with the record ID after creation
        
        for record in res:
            if not record.name or record.name :
                record.name = f"{record.name} - {record.id}"
        
        return res


    def generate_cut_combinations(self, cuts, stock_length):
            """
            Generate all possible combinations of cuts to fit stock bars.
            Optimize performance by avoiding unnecessary iterations and using memoization.
            :param cuts: List of tuples [(length, quantity, detail_name)]
            :param stock_length: The length of the stock bar to cut
            :return: List of combinations
            """
            # Use Counter to avoid expanding a large list
            cut_counts = Counter()
            for length, qty, _ in cuts:  # Ignore detail_name
                cut_counts[length] += qty

            # Memoize the recursive function to avoid recalculating the same states
            @lru_cache(None)
            def find_combinations(cut_counts_tuple, remaining_length):
                cut_counts = Counter(dict(cut_counts_tuple))
                
                # Base case: if no cuts are left or remaining length is non-positive
                if remaining_length <= 0 or not cut_counts:
                    return set()

                # Store result combinations to avoid repeated work
                combinations = set()

                for length, count in list(cut_counts.items()):
                    if length <= remaining_length:  # Can we fit this length?
                        # Generate combination for this cut
                        new_cut_counts = cut_counts.copy()
                        new_cut_counts[length] -= 1
                        if new_cut_counts[length] == 0:
                            del new_cut_counts[length]
                        
                        # Recurse with the new remaining length
                        sub_combinations = find_combinations(tuple(new_cut_counts.items()), remaining_length - length)
                        
                        # Add the current cut to all sub_combinations
                        for sub_combo in sub_combinations:
                            combinations.add(tuple(sorted((length,) + sub_combo)))
                        
                        # Also add the current cut as a single combination
                        combinations.add((length,))
                
                # valid_nests.append({'cuts': combinations, 'waste': remaining_length})
                return combinations

            # Generate combinations
            total_combinations = find_combinations(tuple(cut_counts.items()), stock_length)

          
            return list(total_combinations)
    


    def generate_cut_combinations_new(self, cuts, stock_length):
        """
        Generate all possible combinations of cuts to fit stock bars.
        Optimize performance by avoiding unnecessary iterations and using memoization.
        :param cuts: List of tuples [(length, quantity)]
        :param stock_length: The length of the stock bar to cut
        :return: List of combinations with minimal scrap
        """
        # Use Counter to count the available cuts
        cut_counts = Counter()
        for length, qty in cuts:
            cut_counts[length] += qty

        # Memoize the recursive function
        @lru_cache(None)
        def find_combinations(remaining_length):
            # Base case: no remaining length
            if remaining_length <= 0:
                return [], remaining_length
            
            best_combination = []
            min_scrap = remaining_length  # Start with the worst case (all scrap)

            for length in cut_counts:
                if cut_counts[length] > 0 and length <= remaining_length:
                    # Use this cut
                    cut_counts[length] -= 1
                    current_combination, scrap = find_combinations(remaining_length - length)

                    # Restore the cut count
                    cut_counts[length] += 1

                    # Include this cut in the combination
                    current_combination = [(length, 1)] + current_combination

                    # Calculate total scrap
                    # total_scrap = scrap + (remaining_length - length)

                    total_cuts_length = sum(length * qty for length, qty in current_combination)
                    total_scrap = remaining_length - total_cuts_length

                    # Check if this is a better combination
                    if total_scrap < min_scrap:
                        best_combination = current_combination
                        min_scrap = total_scrap

            return best_combination, min_scrap

        # Get the best combination and its scrap
        best_combination, min_scrap = find_combinations(stock_length)

        return best_combination


  
    def check_all_vals_exist(self,nest,rem_cuts):        
        rem_cuts_count = Counter(rem_cut[0] for rem_cut in rem_cuts)
    
        # Count occurrences in nest
        nest_count = Counter(nest)
        
        # Check if each value in nest exists in rem_cuts with at least the same count
        for val in nest_count:
            if nest_count[val] > rem_cuts_count[val]:
                return False
                
        return True


    def check_combinations(self, nest, rem_cuts):
        # Count occurrences in rem_cuts
        # rem_cuts_count = Counter(rem_cut[0] for rem_cut in rem_cuts)
        rem_cuts_count = Counter()
        for length, qty in rem_cuts:
            rem_cuts_count[length] += qty

        nest_count = Counter()
        for length, qty in nest:
            nest_count[length] += qty
        
        # # Count occurrences in nest`
        # nest_count = Counter(nest)`
        
        # Calculate how many full sets of nest can be made from rem_cuts
        min_combinations = float('inf')  # Start with a very high number
        
        for val in nest_count:
            if val in rem_cuts_count:
                # Calculate the maximum number of complete sets for this value
                max_sets_for_val = rem_cuts_count[val] // nest_count[val]
                min_combinations = min(min_combinations, max_sets_for_val)
            else:
                # If any value in nest is not in rem_cuts, return 0 combinations
                return 0
        
        return min_combinations

    def get_best_combination(self,required_cuts,stock_length):
        max_length = max(length for length, _ in required_cuts)
        rem_stock_length = stock_length - max_length

        updated_cuts = []

        for length, qty in required_cuts:
            if length == max_length:
                # Decrease the quantity by 1
                if qty > 1:
                    updated_cuts.append((length, qty - 1))
            else:
                updated_cuts.append((length, qty))

        combinations = self.generate_cut_combinations_new(updated_cuts, rem_stock_length)
        result = [(max_length, 1)] + combinations
        return result
    
    def remove_combination_from_cuts(self,combination, cuts):
        # Convert cuts to a dictionary for easier manipulation
        # cuts_dict = {length: qty for length, qty in cuts}
        cuts_dict = {}
        for length, qty in cuts:
            if length in cuts_dict:
                cuts_dict[length] += qty
            else:
                cuts_dict[length] = qty

        # Process the combination
        for length, qty in combination:
            if length in cuts_dict:
                # Reduce the quantity
                cuts_dict[length] -= qty

                # If quantity drops to zero or below, remove it from the dictionary
                if cuts_dict[length] <= 0:
                    del cuts_dict[length]

        # Convert back to a list of tuples
        remaining_cuts = [(length, qty) for length, qty in cuts_dict.items()]

        return remaining_cuts
    
    def add_detail_names_to_final_result(self,final_result2,required_cuts):
        detail_mapping = {}
        for length, qty, name in required_cuts:
            if length not in detail_mapping:
                detail_mapping[length] = []
            detail_mapping[length].append((qty, name))

       
        # Prepare the new nesting result
        # updated_nesting_result = []

        # for nesting in final_result2:
        #     updated_nesting = []
        #     for length, qty in nesting:
        #         # Find the corresponding detail names for this length
        #         if length in detail_mapping:                    
        #             for i, (req_qty, detail_name) in enumerate(detail_mapping[length]):
        #                 if req_qty >= qty:  # Ensure we have enough quantity
        #                     updated_nesting.append((length, qty, detail_name))
        #                     new_qty = req_qty - qty
        #                     detail_mapping[length][i] = (new_qty, detail_name)          
        #                     if new_qty == 0:
        #                         detail_mapping[length].pop(i)
        #                 else:
        #                     updated_nesting.append((length, req_qty, detail_name))    
        #                     detail_mapping[length].pop(i)    
        #                     qty = qty - req_qty                        
        #     updated_nesting_result.append(updated_nesting)
            
        updated_nesting_result = []

        j = 0
        for nesting in final_result2:
            j += 1
            updated_nesting = []
            for length, qty in nesting:
                # Find the corresponding detail names for this length
                nest_qty = qty
                if length in detail_mapping:                    
                    for i, (req_qty, detail_name) in enumerate(detail_mapping[length]):
                        if nest_qty > 0:
                            if req_qty >= nest_qty:  # Ensure we have enough quantity
                                updated_nesting.append((length, nest_qty, detail_name))
                                new_qty = req_qty - nest_qty
                                detail_mapping[length][i] = (new_qty, detail_name)          
                                if new_qty == 0:
                                    detail_mapping[length].pop(i)
                                break
                            else:
                                updated_nesting.append((length, req_qty, detail_name))    
                                detail_mapping[length].pop(i)    
                                nest_qty = nest_qty - req_qty                        
            updated_nesting_result.append(updated_nesting)

        # for nesting in final_result2:
        #     updated_nesting = []
        #     for length, qty in nesting:
        #         # Find the corresponding detail names for this length
        #         if length in detail_mapping:                    
        #             for i, (req_qty, detail_name) in enumerate(detail_mapping[length]):
        #                 if req_qty > qty:  # Ensure we have enough quantity
        #                     updated_nesting.append((length, qty, detail_name))
        #                     new_qty = req_qty - qty
        #                     detail_mapping[length][i] = (new_qty, detail_name)          
        #                     if new_qty == 0:
        #                         detail_mapping[length].pop(i)     
        #                     break                       
        #                 else:
        #                     updated_nesting.append((length, req_qty, detail_name))    
        #                     detail_mapping[length].pop(i)    
        #                     qty = qty - req_qty              
        #                     if qty <= 0:  
        #                         break
                        
                                    
        #     updated_nesting_result.append(updated_nesting)

        return updated_nesting_result



    def find_optimal_mix(self, required_cuts, stock_length):
        """
        Find the optimal mix of cut combinations to minimize stock usage and waste.
        :param required_cuts: List of tuples [(length, quantity, detail_name)]
        :param stock_length: Length of a stock bar
        :return: List of stock bar assignments with cuts and waste
        """
        # Create a lookup for detail names
        detail_lookup = []
        for length, qty, detail_name in required_cuts:
            detail_lookup.extend([(length, detail_name)] * qty)

        final_result2 = []

        cuts = []
        for length, qty, _ in required_cuts:
            cuts.append((length, qty))
        
        i = 0
        start_time = time.time()
        while len(cuts) > 0:
            combination = self.get_best_combination(cuts,stock_length)
                
            if combination:
                final_result2.append(combination)
                i+=1
                cuts = self.remove_combination_from_cuts(combination,cuts)

                possible_nest_count = self.check_combinations(combination, cuts)
                while possible_nest_count > 0:
                    final_result2.append(combination)
                    i+=1                    
                    cuts = self.remove_combination_from_cuts(combination,cuts)
                    possible_nest_count -= 1
     
        end_time = time.time()
        elapsed_time = end_time - start_time

        final_result3 = self.add_detail_names_to_final_result(final_result2,required_cuts)
        return final_result3
    # Advanced calculation
    def action_calculate_nesting(self):
        for record in self:
            record.result_ids.unlink()  # Clear previous results

            # Prepare required cuts with length, quantity, and detail_name
            required_cuts = [(line.length + record.scrap_allowance, line.total_quantity, line.detail_name) for line in record.cut_length_ids]
            
            record.common_calculation_for_nesting(record,required_cuts,"Advanced Result")

    ############### SEQ START #################################

    # Add the relationship to the new sequence table
    sequence_result_ids = fields.One2many(
        'material.nesting.sequence.result', 
        'plan_id', 
        string="Setup Optimized Results"
    )

    def action_calculate_optimized_setup_nesting(self):
        self.ensure_one()
        self.env['material.nesting.sequence.result'].search([('plan_id', '=', self.id)]).unlink()

        stock_len = self.stock_length
        scrap_adj = self.scrap_allowance

        # 1. Map requirements
        rem_cuts = []
        for line in self.cut_length_ids:
            rem_cuts.append({
                'length': line.length + scrap_adj,
                'qty': line.total_quantity,
                'name': line.detail_name
            })

        setup_count = 0
        while any(c['qty'] > 0 for c in rem_cuts):
            active_reqs = [c for c in rem_cuts if c['qty'] > 0]
            if not active_reqs:
                break

            # 2. GENERATE CANDIDATE PATTERNS (MEMORY SAFE)
            # Instead of ALL, we find high-repetition candidates
            best_pattern = None
            max_repeats = -1
            
            # Sort lengths by abundance to prioritize them
            sorted_unique_reqs = sorted(active_reqs, key=lambda x: x['qty'], reverse=True)
            
            # Strategy: For each unique length, try building a 'Master Pattern' 
            # where that length is the priority, then fill the rest.
            for root_req in sorted_unique_reqs:
                current_pattern = []
                temp_stock = stock_len
                
                # How many of this 'root' item can we fit?
                # We try to fit as many as we have available or what fits in the bar
                num_root = min(int(temp_stock // root_req['length']), int(root_req['qty']))
                if num_root > 0:
                    current_pattern.extend([root_req['length']] * num_root)
                    temp_stock -= (root_req['length'] * num_root)
                
                # Fill the remaining space with other abundant items
                for other_req in sorted_unique_reqs:
                    if temp_stock <= 0: break
                    if other_req['length'] == root_req['length']: continue # Already handled
                    
                    num_other = min(int(temp_stock // other_req['length']), int(other_req['qty']))
                    if num_other > 0:
                        current_pattern.extend([other_req['length']] * num_other)
                        temp_stock -= (other_req['length'] * num_other)
                
                # Evaluate this candidate
                if current_pattern:
                    p_counts = Counter(current_pattern)
                    possible_repeats = 999999
                    for p_len, p_qty in p_counts.items():
                        total_avail = sum(c['qty'] for c in active_reqs if c['length'] == p_len)
                        possible_repeats = min(possible_repeats, total_avail // p_qty)
                    
                    if possible_repeats > max_repeats:
                        max_repeats = possible_repeats
                        best_pattern = current_pattern
                    elif possible_repeats == max_repeats and best_pattern:
                        if sum(current_pattern) > sum(best_pattern):
                            best_pattern = current_pattern

            # 3. CREATE RESULT RECORDS
            if not best_pattern: break
            
            setup_count += 1
            pattern_map = Counter(best_pattern)
            setup_rec = self.env['material.nesting.sequence.result'].create({
                'plan_id': self.id,
                'sequence_number': setup_count,
                'pattern_repeat_qty': max_repeats,
                'total_scrap_per_bar': stock_len - sum(best_pattern),
                'cut_list_display': self._format_pattern_display(pattern_map, rem_cuts, scrap_adj)
            })

            # 4. DEDUCT AND LOG LINES
            self._process_deductions_and_lines(setup_rec, pattern_map, max_repeats, rem_cuts, scrap_adj)

        self.result_string = "Setup Optimized Result (Memory Safe)"

    # def action_calculate_optimized_setup_nesting(self):
    #     """
    #     Global Setup Optimizer: Finds the pattern that can be repeated the 
    #     most times across the entire requirement set.
    #     """
    #     self.ensure_one()
    #     # Cleanup previous results
    #     self.env['material.nesting.sequence.result'].search([('plan_id', '=', self.id)]).unlink()

    #     stock_len = self.stock_length
    #     scrap_adj = self.scrap_allowance

    #     # 1. Map requirements
    #     rem_cuts = []
    #     for line in self.cut_length_ids:
    #         rem_cuts.append({
    #             'length': line.length + scrap_adj,
    #             'qty': line.total_quantity,
    #             'name': line.detail_name
    #         })

    #     setup_count = 0
    #     while any(c['qty'] > 0 for c in rem_cuts):
    #         active_reqs = [c for c in rem_cuts if c['qty'] > 0]
    #         if not active_reqs:
    #             break

    #         # 2. GENERATE ALL POSSIBLE VALID PATTERNS
    #         all_possible_patterns = self._get_all_valid_patterns(active_reqs, stock_len)

    #         # 3. SELECT PATTERN WITH HIGHEST GLOBAL REPETITION
    #         best_pattern = None
    #         max_repeats = -1
            
    #         for pattern in all_possible_patterns:
    #             p_counts = Counter(pattern)
    #             # Calculate repeat potential for this pattern
    #             possible_repeats = 999999
    #             for p_len, p_qty in p_counts.items():
    #                 total_avail = sum(c['qty'] for c in active_reqs if c['length'] == p_len)
    #                 possible_repeats = min(possible_repeats, total_avail // p_qty)
                
    #             # Selection Criteria: 
    #             # Primary: Max repetitions
    #             # Secondary: Minimal scrap (sum of lengths)
    #             if possible_repeats > max_repeats:
    #                 max_repeats = possible_repeats
    #                 best_pattern = pattern
    #             elif possible_repeats == max_repeats and best_pattern:
    #                 if sum(pattern) > sum(best_pattern):
    #                     best_pattern = pattern

    #         if not best_pattern or max_repeats <= 0:
    #             # If no pattern can repeat (remainders), pick the first valid one
    #             best_pattern = all_possible_patterns[0]
    #             max_repeats = 1

    #         # 4. CREATE RESULT RECORDS
    #         setup_count += 1
    #         pattern_map = Counter(best_pattern)
            
    #         setup_rec = self.env['material.nesting.sequence.result'].create({
    #             'plan_id': self.id,
    #             'sequence_number': setup_count,
    #             'pattern_repeat_qty': max_repeats,
    #             'total_scrap_per_bar': stock_len - sum(best_pattern),
    #             'cut_list_display': self._format_pattern_display(pattern_map, rem_cuts, scrap_adj)
    #         })

    #         # 5. DEDUCT AND LOG LINES
    #         self._process_deductions_and_lines(setup_rec, pattern_map, max_repeats, rem_cuts, scrap_adj)

    #     self.result_string = "Global Setup Optimization Complete"

    def _get_all_valid_patterns(self, active_reqs, stock_len):
        """ Recursive search for all unique combinations fitting stock_len. """
        unique_lengths = sorted(list(set([r['length'] for r in active_reqs])), reverse=True)
        results = []

        def find_combos(remaining_len, current_combo, start_index):
            if current_combo:
                results.append(tuple(sorted(current_combo)))
            
            for i in range(start_index, len(unique_lengths)):
                l = unique_lengths[i]
                if l <= remaining_len:
                    current_combo.append(l)
                    find_combos(remaining_len - l, current_combo, i)
                    current_combo.pop()

        find_combos(stock_len, [], 0)
        return list(set(results))

    def _format_pattern_display(self, pattern_map, rem_cuts, scrap_adj):
        """ Fixes the 'missing attribute' error by providing HTML formatting. """
        display_parts = []
        for p_len, p_qty in pattern_map.items():
            # Get names associated with this specific length
            names = "/".join(list(set([c['name'] for c in rem_cuts if c['length'] == p_len])))
            display_parts.append(f"<b>{names}</b>: {p_len - scrap_adj}\" (x{p_qty})")
        return Markup("<br/>".join(display_parts))

    def _process_deductions_and_lines(self, setup_rec, pattern_map, repeat_count, rem_cuts, scrap_adj):
        """ Handles database persistence and requirement deduction. """
        for p_len, p_qty in pattern_map.items():
            total_to_deduct = p_qty * repeat_count
            
            self.env['material.nesting.sequence.line'].create({
                'sequence_result_id': setup_rec.id,
                'cut_length': p_len - scrap_adj,
                'qty_per_bar': p_qty,
                'cut_name': "/".join(list(set([c['name'] for c in rem_cuts if c['length'] == p_len])))
            })

            # Deduct from logic memory
            for c in rem_cuts:
                if c['length'] == p_len and total_to_deduct > 0:
                    take = min(c['qty'], total_to_deduct)
                    c['qty'] -= take
                    total_to_deduct -= take

    ############### SEQ END #################################


    # Same length' Group Calculation 
    def action_calculate_grouped_nesting(self):
        for record in self:
            record.result_ids.unlink()

            length_groups = defaultdict(int)
            for line in record.cut_length_ids:
                length = line.length + record.scrap_allowance
                length_groups[length] += line.total_quantity

            # Use blank detail name to simplify grouping
            required_cuts = [(length, qty, "") for length, qty in length_groups.items()]
            record.common_calculation_for_nesting(record,required_cuts,"Grouped by Same Length Result")
            
            
    def common_calculation_for_nesting(self,record,required_cuts,result_string):
            stock_length = record.stock_length

            # Find the optimal mix
            try:
                optimal_result = self.find_optimal_mix(required_cuts, stock_length)
            except Exception as e:
                raise ValidationError(f"Error: {e}")


            # Create results in the database
            for  result in optimal_result:
                # Generate a summarized cut_list with quantities and detail names
                cuts_summary = {}
                for length, _, detail_name in result:
                    key = (length, detail_name)  # Use a tuple of (length, detail_name) as the key
                    cuts_summary[key] = cuts_summary.get(key, 0) + 1

                cut_list = Markup("<br>".join([f"{length} ({det_no}-{qty})" for (length, det_no), qty in cuts_summary.items()]))

                bar_number = 1

              # Find the current maximum bar_number for this plan_id to continue counting
                existing_bars = self.env['material.nesting.result'].search([('plan_id', '=', record.id), ('cut_list', '=', cut_list)])
                if existing_bars:
                    # Get the maximum bar_number and increment by 1
                    bar_number = int(max(existing_bars.mapped('bar_number')) or 0) + 1

                    existing_bars.bar_number = str(bar_number)

                    existing_bars

                    
                else:
                    # If no records exist, start with bar_number 1
                    bar_number = "1"                                        
                    result_length = sum(item[0] for item in result)
                    waste = stock_length - result_length
                    nesting_result = self.env['material.nesting.result'].create({
                    'plan_id': record.id,
                    'bar_number': bar_number,
                    'cut_list': cut_list,
                    'total_scrap': waste
                    })

                    # Create a nesting result record
               
                    # Create detailed cuts
                    for length,_,detail_name in result:
                        existing_cut = self.env['material.nesting.bar.result'].search([
                            ('result_id', '=', nesting_result.id),
                            ('cut_length', '=', length - record.scrap_allowance),
                            ('cut_name', '=', detail_name)
                        ], limit=1)

                        if existing_cut:
                            existing_cut.quantity += 1
                        else:
                            self.env['material.nesting.bar.result'].create({
                                'result_id': nesting_result.id,
                                'cut_name': detail_name,
                                'cut_length': length - record.scrap_allowance,
                                'quantity': 1
                            })
                        self.result_string = result_string
            

    def find_best_len_to_fit(self,remaining_cuts,output,remaining_length):
    
        can_cut = any(cut_length <= remaining_length for cut_length,qty,detail_name in remaining_cuts)
        if not can_cut:
            return output
 
        min_scrap = remaining_length      
        i = -1      
        min_scrap_index = 0              
        for cut_len, qty,detail_name in remaining_cuts:      
            i += 1    
            cut_possible_qty = 0  
            scrap = 0
 
            if(cut_len > remaining_length ):
                continue
 
            if (cut_len*qty >= remaining_length):
                cut_possible_qty = math.floor(remaining_length / cut_len)
                scrap = (remaining_length % cut_len)
            else:
                cut_possible_qty = qty
                scrap = remaining_length - (cut_len*qty)
               
            if(scrap < min_scrap):
                min_scrap = scrap
                min_scrap_index = i
                total_cut_qty = cut_possible_qty
 
        if(min_scrap_index >= 0):
            output.append((remaining_cuts[min_scrap_index][0],total_cut_qty,remaining_cuts[min_scrap_index][2]))
            remaining_length = remaining_length - (remaining_cuts[min_scrap_index][0] * total_cut_qty)
 
            rem_cut_qty = remaining_cuts[min_scrap_index][1] - total_cut_qty
            if rem_cut_qty <= 0:
                remaining_cuts.pop(min_scrap_index)
            else:
                remaining_cuts[min_scrap_index] = (remaining_cuts[min_scrap_index][0], rem_cut_qty,remaining_cuts[min_scrap_index][2])
 
        can_cut = any(cut_length <= remaining_length for cut_length,qty,detail_name in remaining_cuts)  
        if(remaining_length > 0 and can_cut):
            output = self.find_best_len_to_fit(remaining_cuts,output,remaining_length)
            return output
   
       
 
        return output

    # Essex
    def action_calculate_nesting_2(self):

        for record in self:
            record.result_ids.unlink()

            required_cuts = [((line.length + record.scrap_allowance), line.total_quantity,line.detail_name) for line in record.cut_length_ids]
            stock_length = record.stock_length
            
            required_cuts = sorted(required_cuts, key=lambda x: x[0], reverse=True)

            nesting_list = []
        
            output_bar = []
            bar_length = stock_length
            rem_bar_length = bar_length
            rem_cuts = required_cuts 
                                
            output = []
            remaining_cuts = required_cuts 

            i=-1

            while len(remaining_cuts) > 0 :

                cut_len = remaining_cuts[0][0]
                qty = remaining_cuts[0][1]
                detail_name = remaining_cuts[0][2]

                i = 0  
                cuts_result = []  # To track the cuts for this cut length
                cut_count = 0
                remaining_length = stock_length
                
                # Try to cut as many pieces of this cut length as possible
                while cut_count < qty and remaining_length >= cut_len:
                    remaining_length -= cut_len  # Reduce the remaining length
                    cut_count += 1
                    cuts_result.append(cut_len)  # Track each successful cut

                # Add the result for this cut length if any pieces were cut
                if cuts_result:
                    output.append((cut_len, cut_count,detail_name))  # Append the cut length and the list of cuts
                    rem_cut_qty = qty - cut_count
                    if rem_cut_qty <= 0:
                        remaining_cuts.pop(i)
                    else:
                        remaining_cuts[i] = (remaining_cuts[i][0], rem_cut_qty,remaining_cuts[i][2])

                output = self.find_best_len_to_fit(remaining_cuts,output,remaining_length)
                nesting_list.append(output)

                output = []


                    # Generate a summarized cut_list with quantities and detail names
            cuts_summary = {}



            bar_number = 1  # Initialize the bar number counter

            j = 0
            for combination in nesting_list:
                j += 1
                # Generate the cut list string for the current combination
                cut_list = "<br>".join([f"{detail_name} - ({length} X {qty})" for length, qty, detail_name in combination])
                
                # Check if the combination already exists

                existing_bars = self.env['material.nesting.result'].search([('plan_id', '=', record.id), ('cut_list', '=', cut_list)])
                if existing_bars:
                    # Increment the bar number for the existing combination
                    bar_number = int(max(existing_bars.mapped('bar_number')) or 0) + 1

                    existing_bars.bar_number = bar_number

                else:
                    # Add a new combination and initialize its bar number

                    bar_number = 1
                    total_length = sum(length * qty for length, qty, detail_name in combination)
                    nesting_data = {
                        'plan_id': record.id,
                        'bar_number': str(bar_number),  # Use the tracked bar number
                        'cut_list': cut_list,
                        'total_scrap': round(record.stock_length - total_length, 3)  # You might need to calculate waste here
                    }

                    new_nesting = self.env['material.nesting.result'].create(nesting_data)
                
                    # Prepare the nesting data

                    for length1, qty1, detail_name1 in combination:
                        # Check if the record already exists before creating a new one
                        existing_bar_result = self.env['material.nesting.bar.result'].search([
                            ('result_id', '=', new_nesting.id),
                            ('cut_name', '=', detail_name1),
                            ('cut_length', '=', length1 - record.scrap_allowance),  # Adjust for scrap allowance
                            ('quantity', '=', qty1)
                        ], limit=1)
                        
                        if not existing_bar_result:
                            # Only create if it doesn't already exist
                            self.env['material.nesting.bar.result'].create({
                                'result_id': new_nesting.id,
                                'cut_name': detail_name1,
                                'cut_length': length1 - record.scrap_allowance,
                                'quantity': qty1
                            })
                        self.result_string = "Essex Result"
                        
    

            

    def generate_sectioned_excel(self):
        self.ensure_one()  # Ensure the method is called on a single record
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet("Nesting Results")

        # Define Excel formats
        bold_format = workbook.add_format({'bold': True})
        section_format = workbook.add_format({'bold': True, 'align': 'center','valign': 'center', 'font_color': 'green', 'underline': True})
        header_format = workbook.add_format({'bold': True, 'bg_color': '#D3D3D3', 'align': 'center'})
        cell_format = workbook.add_format({'align': 'left'})
        center_format = workbook.add_format({'bold': True, 'align': 'center', 'bg_color': '#D3D3D3','valign': 'center'})

        divider_format = workbook.add_format({
        'bg_color': '#808080',  # Light gray background color
        'bold': True,
        'align': 'center',
        'valign': 'vcenter'
    })





        row = 0
        worksheet.merge_range(row, 0, row, 2, f" {self.name}", center_format)
        row += 1
        worksheet.merge_range(row, 0, row, 2, f"STOCK LENGTH : {self.stock_length}", center_format)
        row += 2
        worksheet.merge_range(row, 0, row, 2, f"TOTAL BAR COUNT : {self.total_bar_quantity}", center_format)
        
        row += 2
        for index, result in enumerate(self.result_ids, start=1):
            # Add a section header for each result
             # Add a merged cell section header for each result

            worksheet.merge_range(row, 0, row, 2, '', divider_format)
            row += 1
            worksheet.merge_range(row, 0, row, 2, f"Sequence : {index}", center_format)
            row += 1
            worksheet.merge_range(row, 0, row, 2, f"Bar : {result.bar_number}", section_format)
            row += 2
            worksheet.write(row, 0, "Cuts in Bar", bold_format)
            worksheet.write(row, 1, result.cut_list_2.replace("<br>", ", "), cell_format)
            row += 1
            worksheet.write(row, 0, "Total Scrap (inches)", bold_format)
            worksheet.write(row, 1, result.total_scrap, cell_format)
            row += 2

            # Add table headers for detailed cuts
            worksheet.write(row, 0, "Detail Name", header_format)
            worksheet.write(row, 1, "Cut Length (inches)", header_format)
            worksheet.write(row, 2, "Quantity", header_format)
            row += 1

            # Add data rows for detailed cuts
            for cut in result.cut_ids:
                worksheet.write(row, 0, cut.cut_name, cell_format)
                worksheet.write(row, 1, cut.cut_length, cell_format)
                worksheet.write(row, 2, cut.quantity, cell_format)
                row += 1


            # Add some space before the next section
            row += 2

           

        # Close the workbook and save the file to binary field
        workbook.close()
        output.seek(0)
        self.excel_file = base64.b64encode(output.read())
        self.excel_filename = f"{self.name.replace(' ', '_')}_NestingResults.xlsx"
        output.close()

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content?model=material.nesting.calculator&id={self.id}&field=excel_file&filename_field=excel_filename&download=true',
            'target': 'new',
        }

    

  

 


class MaterialNestingLine(models.Model):
    _name = 'material.nesting.line'
    _description = 'Cut Length Line'

    plan_id = fields.Many2one('material.nesting.calculator', string="Nesting Plan")
    length = fields.Float(string="Length (inches)", required=True,digits=(10, 3))
    detail_name = fields.Char(string="Detail",required=True)  # Added this field
    

    unit_quantity = fields.Integer(string="Quantity", default=1)
    total_quantity = fields.Integer(
        string="Total Quantity",
        compute="_compute_total_quantity",
        store=True,
        help="Automatically calculated as unit quantity multiplied by 6."
    )

    @api.depends('unit_quantity','plan_id.total_quantity')
    def _compute_total_quantity(self):
        for record in self:
            record.total_quantity = record.unit_quantity * self.plan_id.total_quantity

class MaterialNestingResult(models.Model):
    _name = 'material.nesting.result'
    _description = 'Nesting Results'

    plan_id = fields.Many2one('material.nesting.calculator', string="Nesting Plan",ondelete='cascade')
    bar_number = fields.Char(string="Bar Number")
    cut_list = fields.Html(string="Cuts in Bar inner",sanitize=False)
    cut_list_2 = fields.Html(string="Cuts in Bar",compute="_compute_cut_list",sanitize=False)

    total_scrap = fields.Float(string="Total Scrap (inches)")
    cut_ids = fields.One2many('material.nesting.bar.result', 'result_id', string="Detailed Cuts")

    bar_visualization = fields.Html(string="-", compute="_compute_bar_visualization")
    whole_scrap = fields.Float(string="Total Bar Scrap (inches)",compute="_compute_total_scrap")
    
    @api.depends('total_scrap','bar_number')
    def _compute_total_scrap(self):
        for record in self:
         record.whole_scrap = record.total_scrap * float(record.bar_number)

    def _compute_cut_list(self):
        for record in self:
            # Creating the list of cuts in the desired format

            cut_list = Markup("<br>".join([
                f"{cut.cut_name} - ({cut.cut_length} X {cut.quantity})"
                for cut in record.cut_ids
            ]))
            # Assigning the value to the cut_list field
            record.cut_list_2 = cut_list

    @api.depends('cut_ids', 'total_scrap')
    def _compute_bar_visualization(self):
        for record in self:
            if not record.cut_ids:
                record.bar_visualization = "<p>No cuts available</p>"
                continue

            total_length = sum(record.cut_ids.mapped('cut_length'))
            scrap_length = round(record.total_scrap or 0, 3)  # Round scrap length to 3 decimal places
            bar_length = total_length + scrap_length

            if bar_length == 0:
                record.bar_visualization = "<p>Total bar length is zero</p>"
                continue

            # Assign unique colors for each unique detail name
            unique_details = record.cut_ids.mapped('cut_name')
            color_palette = ['#f4a261', '#2a9d8f', '#e76f51', '#264653', '#a8dadc', '#457b9d', '#1d3557']
            detail_color_map = {detail: color_palette[i % len(color_palette)] for i, detail in enumerate(unique_details)}

            # Generate the HTML visualization
            html = f'<div style="display: flex; border: 1px solid #000; height: 30px;">'
            for index, cut in enumerate(record.cut_ids, start=1):  # Use enumerate to get the index
                percentage = (cut.cut_length / bar_length) * 100
                color = detail_color_map.get(cut.cut_name, '#ccc')  # Default color if not found - {index} ({cut.cut_length} X {cut.quantity})
                # Dynamically adjust the font size
                font_size = "10px" if len(str(index)) > 2 else "11px"
                html += f"""
                    <div style="flex: {percentage}; background-color: {color}; border-right: 1px solid #000; text-align: center;">
                        <span style="font-size: {font_size}; color: #000;">
                            {cut.cut_length} ({cut.quantity})
                        </span>
                    </div>
                """
            # Add the scrap or leftover visualization
            if scrap_length > 0:
                percentage = (scrap_length / bar_length) * 100
                html += f"""
                    <div style="flex: {percentage}; background-color: #cccccc; text-align: center;">
                    
                    </div>
                """
            html += '</div>'


            record.bar_visualization = html

class MaterialNestingBarResult(models.Model):
    _name = 'material.nesting.bar.result'
    _description = 'Detailed Nesting Cuts Per Bar'

    result_id = fields.Many2one('material.nesting.result', string="Nesting Result", ondelete='cascade')
    cut_name = fields.Char(string="Cut Description")  # Description of the cut (e.g., "60-inch Cut")
    cut_length = fields.Float(string="Cut Length (inches)",digits=(10, 3))  # Length of the cut
    quantity = fields.Integer(string="Quantity")  # Quantity of cuts for this size

class MaterialNestingSequenceResult(models.Model):
    _name = 'material.nesting.sequence.result'
    _description = 'Setup Optimized Nesting Results'
    _order = 'sequence_number'

    plan_id = fields.Many2one('material.nesting.calculator', ondelete='cascade')
    sequence_number = fields.Integer(string="Setup #")
    pattern_repeat_qty = fields.Integer(string="Number of Bars to Cut")
    cut_list_display = fields.Html(string="Pattern Layout")
    total_scrap_per_bar = fields.Float(string="Scrap/Bar", digits=(10, 3))
    
    sequence_line_ids = fields.One2many(
        'material.nesting.sequence.line', 
        'sequence_result_id', 
        string="Detailed Cuts"
    )

class MaterialNestingSequenceLine(models.Model):
    _name = 'material.nesting.sequence.line'
    _description = 'Detailed Cuts in Sequence'

    sequence_result_id = fields.Many2one('material.nesting.sequence.result', ondelete='cascade')
    cut_name = fields.Char(string="Detail Name")
    cut_length = fields.Float(string="Length", digits=(10, 3))
    qty_per_bar = fields.Integer(string="Qty per Bar")