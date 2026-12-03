from lark import Lark
import os

_GRAMMAR = os.path.join(os.path.dirname(__file__), "grammar.lark")


def read_rules(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def parse_dsl(dsl_code):
    """Tahap 3: parse DSL dengan Lark (LALR(1)) -> parse tree DSL."""
    parser = Lark.open(_GRAMMAR, parser="lalr")
    return parser.parse(dsl_code)
