import re
import os
import subprocess
from collections import defaultdict

class ReachingDefinitionsAnalyzer:
    def __init__(self):
        self.blocks = {}
        self.edges = []
        self.definitions = {}  # D1 -> (var, instruction)
        self.gen_sets = defaultdict(set)
        self.kill_sets = defaultdict(set)
        self.in_sets = defaultdict(set)
        self.out_sets = defaultdict(set)
        self.definition_counter = 1
        
    def parse_c_program(self, filename):
        """Parse C program and extract instructions"""
        with open(filename, 'r') as f:
            content = f.read()
        
        # Remove comments and extra whitespace
        content = re.sub(r'//.*', '', content)
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
        
        # Extract lines containing actual code
        lines = []
        in_multiline_comment = False
        
        for line in content.split('\n'):
            line = line.strip()
            if not line:
                continue
                
            # Handle multiline comments
            if '/*' in line:
                in_multiline_comment = True
            if '*/' in line:
                in_multiline_comment = False
                continue
            if in_multiline_comment:
                continue
                
            # Skip preprocessor directives for now
            if line.startswith('#'):
                continue
                
            lines.append(line)
        
        # Simple tokenization - split on semicolons, braces, etc.
        self.instructions = []
        for line in lines:
            # Split complex lines into individual statements
            statements = re.split(r'[;{}]', line)
            for stmt in statements:
                stmt = stmt.strip()
                if stmt and not stmt.startswith('#'):
                    self.instructions.append(stmt)
        
        return self.instructions
    
    def identify_leaders(self):
        """Identify leaders using the three rules"""
        if not self.instructions:
            return []
        
        self.leaders = set()
        self.leaders.add(0)  # Rule 1: First instruction
        
        for i, instr in enumerate(self.instructions):
            # Rule 2: Targets of branches/loops are leaders
            if self.is_branch_target(instr):
                self.leaders.add(i)
            
            # Rule 3: Instructions after branches/loops are leaders
            if self.is_branch_instruction(self.instructions[i]):
                if i + 1 < len(self.instructions):
                    self.leaders.add(i + 1)
        
        return sorted(self.leaders)
    
    def is_branch_instruction(self, instruction):
        """Check if instruction is a branch (if, for, while, switch)"""
        branch_keywords = ['if', 'for', 'while', 'switch', 'else']
        return any(keyword in instruction for keyword in branch_keywords)
    
    def is_branch_target(self, instruction):
        """Check if instruction is a branch target (simplified)"""
        return '{' in instruction or 'case' in instruction or 'default' in instruction
    
    def form_basic_blocks(self):
        """Form basic blocks from identified leaders"""
        leaders = self.identify_leaders()
        if not leaders:
            return {}
        
        self.blocks = {}
        
        for i in range(len(leaders)):
            block_id = f"B{i}"
            start_idx = leaders[i]
            
            if i == len(leaders) - 1:
                block_instructions = self.instructions[start_idx:]
            else:
                end_idx = leaders[i + 1]
                block_instructions = self.instructions[start_idx:end_idx]
            
            # Clean up instructions
            clean_instructions = []
            for instr in block_instructions:
                instr = instr.replace('{', '').replace('}', '').strip()
                if instr:
                    clean_instructions.append(instr)
            
            self.blocks[block_id] = clean_instructions
        
        return self.blocks
    
    def build_cfg_edges(self):
        """Build control flow edges between basic blocks"""
        self.edges = []
        block_ids = list(self.blocks.keys())
        
        for i, block_id in enumerate(block_ids):
            block_instr = ' '.join(self.blocks[block_id])
            
            # Default sequential flow
            if i < len(block_ids) - 1:
                next_block = block_ids[i + 1]
                self.edges.append((block_id, next_block, ""))
            
            # Branching logic
            if 'if' in block_instr or 'switch' in block_instr:
                if i + 2 < len(block_ids):
                    true_branch = block_ids[i + 1]
                    false_branch = block_ids[i + 2]
                    self.edges.append((block_id, true_branch, "true"))
                    self.edges.append((block_id, false_branch, "false"))
            
            elif 'for' in block_instr or 'while' in block_instr:
                if i + 1 < len(block_ids):
                    loop_body = block_ids[i + 1]
                    self.edges.append((block_id, loop_body, "loop"))
                    if i + 2 < len(block_ids):
                        self.edges.append((loop_body, block_id, "back"))
        
        return self.edges
    
    def identify_definitions(self):
        """Identify all assignment statements and give them unique IDs"""
        self.definitions = {}
        self.definition_counter = 1
        
        for block_id, instructions in self.blocks.items():
            for instr in instructions:
                # Simple pattern matching for assignment statements
                if '=' in instr and 'if' not in instr and 'for' not in instr and 'while' not in instr:
                    # Extract variable name (simple approach)
                    var_match = re.match(r'([a-zA-Z_][a-zA-Z_0-9]*)\s*=', instr)
                    if var_match:
                        var_name = var_match.group(1)
                        def_id = f"D{self.definition_counter}"
                        self.definitions[def_id] = (var_name, instr)
                        self.definition_counter += 1
        
        return self.definitions
    
    def compute_gen_kill_sets(self):
        """Compute GEN and KILL sets for each basic block"""
        # Reset sets
        self.gen_sets = defaultdict(set)
        self.kill_sets = defaultdict(set)
        
        # First pass: compute GEN sets
        for block_id, instructions in self.blocks.items():
            gen_set = set()
            for instr in instructions:
                # Check if this instruction matches any definition
                for def_id, (var, def_instr) in self.definitions.items():
                    if instr == def_instr:
                        gen_set.add(def_id)
            self.gen_sets[block_id] = gen_set
        
        # Second pass: compute KILL sets
        for block_id, instructions in self.blocks.items():
            kill_set = set()
            block_vars = set()
            
            # Find all variables defined in this block
            for def_id in self.gen_sets[block_id]:
                var_name = self.definitions[def_id][0]
                block_vars.add(var_name)
            
            # Kill all definitions of the same variables from other blocks
            for def_id, (var_name, _) in self.definitions.items():
                if var_name in block_vars and def_id not in self.gen_sets[block_id]:
                    kill_set.add(def_id)
            
            self.kill_sets[block_id] = kill_set
        
        return self.gen_sets, self.kill_sets
    
    def get_predecessors(self, block_id):
        """Get all predecessors of a basic block"""
        predecessors = []
        for from_block, to_block, _ in self.edges:
            if to_block == block_id:
                predecessors.append(from_block)
        return predecessors
    
    def format_set(self, s):
        """Format a set as sorted string for table display"""
        return "{" + ", ".join(sorted(s)) + "}"
    
    def solve_dataflow_equations(self):
        """Iteratively solve dataflow equations until convergence"""
        # Initialize all sets
        self.in_sets = defaultdict(set)
        self.out_sets = defaultdict(set)
        
        changed = True
        iteration = 0
        
        print("\nITERATIVE DATAFLOW ANALYSIS:")
        print("=" * 120)
        
        while changed:
            changed = False
            iteration += 1
            
            print(f"\nIteration {iteration}:")
            print("-" * 120)
            
            # Print table header
            print(f"{'Basic-Block':<12} {'gen[B]':<25} {'kill[B]':<25} {'in[B]':<25} {'out[B]':<25}")
            print("-" * 120)
            
            for block_id in self.blocks.keys():
                # Compute IN[B] = ∪ OUT[P] for all predecessors P of B
                old_in = self.in_sets[block_id].copy()
                old_out = self.out_sets[block_id].copy()
                
                predecessors = self.get_predecessors(block_id)
                new_in = set()
                for pred in predecessors:
                    new_in |= self.out_sets[pred]
                
                self.in_sets[block_id] = new_in
                
                # Compute OUT[B] = GEN[B] ∪ (IN[B] - KILL[B])
                self.out_sets[block_id] = self.gen_sets[block_id] | (new_in - self.kill_sets[block_id])
                
                # Check for changes
                if old_in != self.in_sets[block_id] or old_out != self.out_sets[block_id]:
                    changed = True
                
                # Print row in table format
                gen_str = self.format_set(self.gen_sets[block_id])
                kill_str = self.format_set(self.kill_sets[block_id])
                in_str = self.format_set(self.in_sets[block_id])
                out_str = self.format_set(self.out_sets[block_id])
                
                print(f"{block_id:<12} {gen_str:<25} {kill_str:<25} {in_str:<25} {out_str:<25}")
        
        print(f"\nConverged after {iteration} iterations")
        return self.in_sets, self.out_sets
    
    def analyze_program(self, c_file_path):
        """Complete Reaching Definitions Analysis pipeline"""
        print(f"\n\n{c_file_path.upper()}")
        print()
        
        # Parse and build CFG
        self.parse_c_program(c_file_path)
        self.form_basic_blocks()
        self.build_cfg_edges()
        
        print(f"-   Created {len(self.blocks)} basic blocks")
        print(f"-   Created {len(self.edges)} CFG edges")
        
        # Identify definitions
        definitions = self.identify_definitions()
        print(f"-   Identified {len(definitions)} definitions")
        
        # Print definition mapping
        print("\nDEFINITION MAPPING:")
        print("-" * 60)
        for def_id, (var, instr) in definitions.items():
            print(f"{def_id}: {var} = ...  ({instr})")
        
        # Compute GEN and KILL sets
        gen_sets, kill_sets = self.compute_gen_kill_sets()
        
        print("\nINITIAL GEN AND KILL SETS:")
        print("-" * 60)
        print(f"{'Block':<8} {'gen[B]':<25} {'kill[B]':<25}")
        print("-" * 60)
        for block_id in self.blocks.keys():
            gen_str = self.format_set(gen_sets[block_id])
            kill_str = self.format_set(kill_sets[block_id])
            print(f"{block_id:<8} {gen_str:<25} {kill_str:<25}")
        
        # Solve dataflow equations
        in_sets, out_sets = self.solve_dataflow_equations()
        
        # Print final results
        print("\nFINAL REACHING DEFINITIONS:")
        print("=" * 120)
        print(f"{'Basic-Block':<12} {'gen[B]':<25} {'kill[B]':<25} {'in[B]':<25} {'out[B]':<25}")
        print("-" * 120)
        for block_id in self.blocks.keys():
            gen_str = self.format_set(gen_sets[block_id])
            kill_str = self.format_set(kill_sets[block_id])
            in_str = self.format_set(in_sets[block_id])
            out_str = self.format_set(out_sets[block_id])
            print(f"{block_id:<12} {gen_str:<25} {kill_str:<25} {in_str:<25} {out_str:<25}")
        
        # Interpretation
        print("\nINTERPRETATION OF RESULTS:")
        print("-" * 60)
        self.interpret_results()
        
        return definitions, gen_sets, kill_sets, in_sets, out_sets
    
    def interpret_results(self):
        """Interpret the results and identify variables with multiple reaching definitions"""
        print("Variables with multiple possible reaching definitions:")
        print()
        
        # Track variables and their reaching definitions at each block
        for block_id in self.blocks.keys():
            reaching_vars = defaultdict(set)
            
            # For each definition in IN[B], track which variable it defines
            for def_id in self.in_sets[block_id]:
                var_name = self.definitions[def_id][0]
                reaching_vars[var_name].add(def_id)
            
            # Print variables with multiple reaching definitions
            for var_name, def_set in reaching_vars.items():
                if len(def_set) > 1:
                    def_list = ", ".join(sorted(def_set))
                    print(f"- In {block_id}: variable '{var_name}' has multiple reaching definitions: {def_list}")
            
            # If no variables with multiple definitions in this block
            if not any(len(def_set) > 1 for def_set in reaching_vars.values()):
                print(f"- In {block_id}: No variables have multiple reaching definitions")

def main():
    """Main function to perform RDA on all test programs"""
    analyzer = ReachingDefinitionsAnalyzer()
    
    test_files = ["test1.c", "test2.c", "test2.c", "test3.c"]
    
    for test_file in test_files:
        if os.path.exists(test_file):
            analyzer.analyze_program(test_file)
            print("\n" + "=" * 120 + "\n")
        else:
            print(f"Warning: {test_file} not found. Skipping.")

if __name__ == "__main__":
    main()