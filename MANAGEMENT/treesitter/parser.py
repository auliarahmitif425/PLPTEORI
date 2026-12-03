import tree_sitter_python as tsp
from tree_sitter import Language, Parser


def read_source(path):
    with open(path, "rb") as f:
        return f.read()


def parse_source(source: bytes):
    """Tahap 1: parse source code Python menjadi CST (Tree-sitter)."""
    parser = Parser(Language(tsp.language()))
    return parser.parse(source)
