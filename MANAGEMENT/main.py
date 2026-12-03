import sys
from treesitter.parser import read_source, parse_source
from treesitter.extractor import extract_info
from dsl.parser import read_rules, parse_dsl
from dsl.interpreter import execute_rules, evaluate_all
from reports.result import generate_report

src_path = sys.argv[1] if len(sys.argv) > 1 else "simple_order_management.py"
dsl_path = sys.argv[2] if len(sys.argv) > 2 else "rules/numeric.dsl"

# 1. Parse Python dengan Tree-sitter
source = read_source(src_path)
cst = parse_source(source)
print("has_error:", cst.root_node.has_error)

# 2. Ekstraksi informasi dari CST
program_info = extract_info(cst, source)

# 3. Baca dan parse DSL dengan Lark
dsl_code = read_rules(dsl_path)
dsl_tree = parse_dsl(dsl_code)
print("\n--- PARSE TREE DSL (Lark) ---")
print(dsl_tree.pretty())

# 4. Interpret dan evaluasi
rules = execute_rules(dsl_tree)
results = evaluate_all(rules, program_info)

# 5. Laporan
generate_report(results)
