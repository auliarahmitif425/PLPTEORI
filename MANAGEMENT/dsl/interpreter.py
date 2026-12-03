"""Tahap 4: interpreter (parse tree DSL -> objek aturan) dan evaluator."""
from lark import Transformer


class RuleBuilder(Transformer):
    def start(self, c):
        return list(c)

    def check_statement(self, c):
        return c[0]

    def function_check(self, c):
        return {"scope": "function", "target": str(c[0]), "reqs": list(c[1:])}

    def call_check(self, c):
        return {"scope": "call", "target": str(c[0]), "reqs": list(c[1:])}

    def func_requirement(self, c):
        return c[0]

    def call_requirement(self, c):
        return c[0]

    def param_rule(self, c):
        return {"kind": "param", "name": str(c[0]), "type": str(c[1])}

    def variable_rule(self, c):
        return {"kind": "variable", "name": str(c[0]), "type": str(c[1])}

    def return_rule(self, c):
        return {"kind": "return", "type": str(c[0])}

    def operator_rule(self, c):
        return {"kind": "operator"}

    def arg_rule(self, c):
        return {"kind": "arg", "index": int(c[0]), "type": str(c[1])}


def execute_rules(dsl_tree):
    return RuleBuilder().transform(dsl_tree)


def compatible(actual, required):
    """Tipe sesuai, atau int diterima sebagai float (promosi numerik, PEP 484)."""
    return actual == required or (actual == "int" and required == "float")


NUM = {"int", "float"}


def _find_functions(info, target):
    """'hitung' -> semua fungsi bernama itu; 'Kelas.metode' -> hanya metode kelas tsb."""
    if "." in target:
        cls, name = target.split(".", 1)
        return [f for f in info["functions"].get(name, []) if f["class"] == cls]
    return info["functions"].get(target)


def _match_call(c, target):
    if "." in target:
        cls, name = target.split(".", 1)
        return c["callee"] == name and c.get("recv") == cls
    return c["callee"] == target


def _res(rule, status, detail, line=None):
    return {"rule": rule, "status": status, "detail": detail, "line": line}


def _eval_function(chk, info):
    out = []
    fns = _find_functions(info, chk["target"])
    for rq in chk["reqs"]:
        if rq["kind"] == "param":
            label = "FUNCTION %s PARAM %s TYPE %s" % (chk["target"], rq["name"], rq["type"])
        elif rq["kind"] == "variable":
            label = "FUNCTION %s VARIABLE %s TYPE %s" % (chk["target"], rq["name"], rq["type"])
        elif rq["kind"] == "operator":
            label = "FUNCTION %s REQUIRE NUMERIC OPERANDS" % chk["target"]
        else:
            label = "FUNCTION %s RETURN TYPE %s" % (chk["target"], rq["type"])
        if not fns:
            out.append(_res(label, "ERROR", "fungsi tidak ditemukan di source code"))
            continue
        fn = fns[0]
        ln = fn["line"]
        if rq["kind"] == "param":
            if rq["name"] not in fn["params"]:
                out.append(_res(label, "ERROR", "parameter tidak ditemukan", ln))
            elif fn["params"][rq["name"]] is None:
                out.append(_res(label, "FAIL", "parameter tanpa anotasi tipe", ln))
            elif fn["params"][rq["name"]] == rq["type"]:
                out.append(_res(label, "PASS", "anotasi = %s" % rq["type"], ln))
            else:
                out.append(_res(label, "FAIL", "anotasi = %s" % fn["params"][rq["name"]], ln))
        elif rq["kind"] == "variable":
            asg = fn["assigns"].get(rq["name"])
            if not asg:
                out.append(_res(label, "ERROR", "variabel tidak ditemukan", ln))
                continue
            known = [(t, l) for t, l in asg if t != "unknown"]
            types = {t for t, _ in known}
            desc = ", ".join("%s (baris %d)" % (t, l) for t, l in known)
            if not known:
                out.append(_res(label, "ERROR", "tipe tidak dapat ditentukan", asg[0][1]))
            elif types == {rq["type"]}:
                out.append(_res(label, "PASS", desc, known[0][1]))
            else:
                out.append(_res(label, "FAIL", "assignment: " + desc, known[0][1]))
        elif rq["kind"] == "operator":
            # operator yang operand-nya sudah 'invalid(...)' dilewati: sudah dilaporkan
            # oleh operator di dalamnya
            ops = [o for o in fn["ops"] if not (o[1].startswith("invalid") or o[2].startswith("invalid"))]
            known = [o for o in ops if "unknown" not in (o[1], o[2])]
            bad = [o for o in known if not (o[1] in NUM and o[2] in NUM)]
            if not ops:
                out.append(_res(label, "ERROR", "tidak ada operator biner di fungsi", ln))
            elif bad:
                out.append(_res(label, "FAIL", "operand non-numerik: " + ", ".join(
                    "%s %s %s (baris %d)" % (l, op, r, b) for op, l, r, b in bad), bad[0][3]))
            elif not known:
                out.append(_res(label, "ERROR", "tipe operand tidak dapat ditentukan", ops[0][3]))
            else:
                out.append(_res(label, "PASS", "%d operator, semua operand numerik" % len(known), known[0][3]))
        else:  # return
            rets = fn["returns"]
            known = [(t, l) for t, l in rets if t != "unknown"]
            bad = [(t, l) for t, l in known if not compatible(t, rq["type"])]
            if not rets:
                out.append(_res(label, "FAIL", "tidak ada return statement", ln))
            elif bad:
                out.append(_res(label, "FAIL", "return bertipe " + ", ".join(
                    "%s (baris %d)" % x for x in bad), bad[0][1]))
            elif not known:
                out.append(_res(label, "ERROR", "tipe return tidak dapat ditentukan", rets[0][1]))
            else:
                out.append(_res(label, "PASS", "return bertipe " + ", ".join(
                    "%s (baris %d)" % x for x in known), known[0][1]))
    return out


def _eval_call(chk, info):
    out = []
    calls = [c for c in info["calls"] if _match_call(c, chk["target"])]
    for rq in chk["reqs"]:
        label = "CALL %s ARG %d TYPE %s" % (chk["target"], rq["index"], rq["type"])
        if not calls:
            out.append(_res(label, "ERROR", "pemanggilan tidak ditemukan"))
            continue
        for c in calls:
            if rq["index"] > len(c["args"]):
                out.append(_res(label, "FAIL", "argumen ke-%d tidak ada" % rq["index"], c["line"]))
                continue
            t, src = c["args"][rq["index"] - 1]
            if t == "unknown":
                out.append(_res(label, "ERROR", "tipe %s tidak dapat ditentukan" % src, c["line"]))
            elif compatible(t, rq["type"]):
                note = " (int diterima sebagai float)" if t != rq["type"] else ""
                out.append(_res(label, "PASS", "%s bertipe %s%s" % (src, t, note), c["line"]))
            else:
                out.append(_res(label, "FAIL", "%s bertipe %s" % (src, t), c["line"]))
    return out


def evaluate_all(rules, info):
    results = []
    for chk in rules:
        results += _eval_function(chk, info) if chk["scope"] == "function" else _eval_call(chk, info)
    return results
