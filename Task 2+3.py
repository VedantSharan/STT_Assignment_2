import re
import os
import subprocess

class CFGAnalyzer:
    def __init__(self):
        self.blocks = {}
        self.edges = []
        self.leaders = set()
        self.instructions = []
        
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
    
    def escape_dot_label(self, text):
        """Escape special characters for DOT labels"""
        # Escape backslashes, quotes, and other special characters
        escaped = text.replace('\\', '\\\\')
        escaped = escaped.replace('"', '\\"')
        escaped = escaped.replace('\n', '\\n')
        escaped = escaped.replace('\r', '\\r')
        escaped = escaped.replace('\t', '\\t')
        escaped = escaped.replace('<', '\\<')
        escaped = escaped.replace('>', '\\>')
        escaped = escaped.replace('|', '\\|')
        escaped = escaped.replace('{', '\\{')
        escaped = escaped.replace('}', '\\}')
        escaped = escaped.replace('[', '\\[')
        escaped = escaped.replace(']', '\\]')
        return escaped
    
    def identify_leaders(self):
        """Identify leaders using the three rules"""
        if not self.instructions:
            return []
        
        self.leaders = set()
        
        # Rule 1: First instruction is a leader
        self.leaders.add(0)
        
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
        # In simple C code, branch targets are typically after {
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
                # Last block goes until end
                block_instructions = self.instructions[start_idx:]
            else:
                # Block goes until next leader (exclusive)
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
                # For if statements, connect to possible next blocks
                if i + 2 < len(block_ids):
                    true_branch = block_ids[i + 1]
                    false_branch = block_ids[i + 2]
                    self.edges.append((block_id, true_branch, "true"))
                    self.edges.append((block_id, false_branch, "false"))
            
            elif 'for' in block_instr or 'while' in block_instr:
                # For loops, connect to next block and create back edge
                if i + 1 < len(block_ids):
                    loop_body = block_ids[i + 1]
                    self.edges.append((block_id, loop_body, "loop"))
                    # Find exit block and create back edge
                    if i + 2 < len(block_ids):
                        self.edges.append((loop_body, block_id, "back"))
        
        return self.edges
    
    def generate_dot_file(self, dot_filename):
        """Generate DOT format file for Graphviz"""
        with open(dot_filename, 'w') as f:
            f.write('digraph CFG {\n')
            f.write('  node [shape=rectangle, fontname="Courier", fontsize=10];\n')
            f.write('  rankdir=TB;\n\n')
            
            # Add nodes with actual code as labels
            for block_id, instructions in self.blocks.items():
                # Format label with block ID and instructions
                label_lines = [f"{block_id}:"]
                for instr in instructions:
                    if instr:  # Only add non-empty instructions
                        label_lines.append(f"  {instr}")
                
                # Join with newlines and escape properly
                label_text = "\\n".join(label_lines)
                escaped_label = self.escape_dot_label(label_text)
                
                f.write(f'  {block_id} [label="{escaped_label}"];\n')
            
            f.write('\n')
            
            # Add edges with labels
            for from_block, to_block, label in self.edges:
                escaped_label = self.escape_dot_label(label)
                if label:
                    f.write(f'  {from_block} -> {to_block} [label="{escaped_label}"];\n')
                else:
                    f.write(f'  {from_block} -> {to_block};\n')
            
            f.write('}\n')
        
        print(f"-  DOT file generated: {dot_filename}")
    
    def render_cfg_image(self, dot_filename, output_format="png"):
        """Render DOT file to image using system Graphviz"""
        base_name = os.path.splitext(dot_filename)[0]
        output_filename = f"{base_name}.{output_format}"
        
        try:
            cmd = ['dot', f'-T{output_format}', dot_filename, '-o', output_filename]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"-  Successfully generated: {output_filename}")
                return True
            else:
                print(f"Graphviz error: {result.stderr}")
                # Print the problematic line for debugging
                self.debug_dot_file(dot_filename)
                return False
                
        except FileNotFoundError:
            print("Error: Graphviz 'dot' command not found. Please install Graphviz.")
            print("On Ubuntu/Debian: sudo apt-get install graphviz")
            return False
    
    def debug_dot_file(self, dot_filename):
        """Print DOT file contents for debugging"""
        print(f"\nDebugging {dot_filename}:")
        print("=" * 50)
        with open(dot_filename, 'r') as f:
            for i, line in enumerate(f, 1):
                print(f"{i:3}: {line.rstrip()}")
        print("=" * 50)
    
    def calculate_complexity_metrics(self):
        """Calculate cyclomatic complexity metrics"""
        N = len(self.blocks)  # Number of nodes
        E = len(self.edges)   # Number of edges
        CC = E - N + 2        # Cyclomatic Complexity
        
        return {
            'nodes': N,
            'edges': E,
            'cyclomatic_complexity': CC
        }
    
    def analyze_program(self, c_file_path):
        """Complete analysis pipeline"""
        print()
        print(f">> ANALYZING: {c_file_path}")
        print()
        
        # Parse program
        instructions = self.parse_c_program(c_file_path)
        print(f"-  Found {len(instructions)} instructions")
        
        # Form basic blocks
        blocks = self.form_basic_blocks()
        print(f"-  Created {len(blocks)} basic blocks")
        
        # Build CFG edges
        edges = self.build_cfg_edges()
        print(f"-  Created {len(edges)} CFG edges")
        
        # Calculate metrics
        metrics = self.calculate_complexity_metrics()
        print(f"-  Cyclomatic Complexity: {metrics['cyclomatic_complexity']}")
        
        # Generate base name for output files
        base_name = os.path.splitext(c_file_path)[0]
        
        # Generate DOT file
        dot_file = f"{base_name}.dot"
        self.generate_dot_file(dot_file)
        
        # Render to PNG
        success = self.render_cfg_image(dot_file, "png")
        
        if success:
            # Also render to PDF
            self.render_cfg_image(dot_file, "pdf")
        else:
            print("Skipping PDF generation due to PNG generation failure")
        
        # Print detailed information
        print(f"\nBasic Blocks:")
        for block_id, instructions in blocks.items():
            print(f"  {block_id}: {instructions}")
        
        print(f"\nCFG Edges:")
        for edge in edges:
            print(f"  {edge[0]} -> {edge[1]} [{edge[2]}]")
        
        return blocks, edges, metrics

def main():
    """Main function to analyze all test programs"""
    analyzer = CFGAnalyzer()
    
    # Analyze all three test programs
    test_files = ["test1.c", "test2.c", "test3.c"]
    all_metrics = []
    
    for test_file in test_files:
        if os.path.exists(test_file):
            blocks, edges, metrics = analyzer.analyze_program(test_file)
            metrics['program'] = test_file
            all_metrics.append(metrics)
            print()
        else:
            print(f"Warning: {test_file} not found. Skipping.")
    
    # Print summary table
    if all_metrics:
        print()
        print("-->  SUMMARY METRICS TABLE")
        print()
        print(f"{'Program':<15} {'Nodes (N)':<10} {'Edges (E)':<10} {'Cyclomatic Complexity':<25}")
        print("-"*80)
        
        for metrics in all_metrics:
            print(f"{metrics['program']:<15} {metrics['nodes']:<10} {metrics['edges']:<10} {metrics['cyclomatic_complexity']:<25}")

if __name__ == "__main__":
    main()