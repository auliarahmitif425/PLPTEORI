import tree_sitter_python as tsp
from tree_sitter import Language, Parser

src = open("simple_order_management.py", "rb").read()
tree = Parser(Language(tsp.language())).parse(src)
print(tree.root_node)