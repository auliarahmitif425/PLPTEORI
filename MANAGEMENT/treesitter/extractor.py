"""Tahap 2: traversal CST dan ekstraksi informasi tipe numerik.

Inferensi tipe sengaja sederhana (cukup untuk int / float / str):
- literal: integer -> int, float -> float, string -> str
- identifier: tipe dari anotasi parameter atau assignment pertama
- self.x / obj.x: tipe atribut dari assignment di __init__ kelas terkait
- binary_operator: int dan float -> float (int / int -> float)
- selain itu -> "unknown"
"""

NUM = {"int", "float"}


def txt(node):
    return node.text.decode()


def line(node):
    return node.start_point[0] + 1


def callee_name(call):
    f = call.child_by_field_name("function")
    if f.type == "identifier":
        return txt(f)
    if f.type == "attribute":
        return txt(f.child_by_field_name("attribute"))
    return txt(f)


def infer(n, env, attrs, sigs):
    t = n.type
    if t == "integer":
        return "int"
    if t == "float":
        return "float"
    if t == "string":
        return "str"
    if t == "list":
        return "list"
    if t == "dictionary":
        return "dict"
    if t == "parenthesized_expression":
        return infer(n.named_children[0], env, attrs, sigs)
    if t == "identifier":
        return env.get(txt(n), "unknown")
    if t == "attribute":
        obj = n.child_by_field_name("object")
        attr = txt(n.child_by_field_name("attribute"))
        if obj.type == "identifier":
            cls = env.get(txt(obj), "unknown")
            return attrs.get(cls, {}).get(attr, "unknown")
        return "unknown"
    if t == "binary_operator":
        l = infer(n.child_by_field_name("left"), env, attrs, sigs)
        r = infer(n.child_by_field_name("right"), env, attrs, sigs)
        op = txt(n.child_by_field_name("operator"))
        if "unknown" in (l, r):
            return "unknown"
        if l in NUM and r in NUM:
            return "float" if ("float" in (l, r) or op == "/") else "int"
        if l == "str" and r == "str" and op == "+":
            return "str"
        return "invalid(%s %s %s)" % (l, op, r)
    if t == "call":
        return sigs.get(callee_name(n), "unknown")
    return "unknown"


def params_of(fn):
    """List (nama, anotasi atau None); 'self' ikut tercatat tanpa anotasi."""
    out = []
    p = fn.child_by_field_name("parameters")
    for c in p.named_children:
        if c.type == "identifier":
            out.append((txt(c), None))
        elif c.type == "typed_parameter":
            out.append((txt(c.named_children[0]), txt(c.child_by_field_name("type"))))
    return out


def extract_info(tree, source):
    root = tree.root_node
    classes = [c for c in root.named_children if c.type == "class_definition"]
    class_names = {txt(c.child_by_field_name("name")) for c in classes}

    # Pass 1: tipe return (signature) dan atribut kelas dari __init__
    sigs = {n: n for n in class_names}          # memanggil kelas -> objek kelas
    attrs = {n: {} for n in class_names}
    methods = [m for c in classes for m in c.child_by_field_name("body").named_children
               if m.type == "function_definition"]
    funcs = [n for n in root.named_children if n.type == "function_definition"]
    for f in methods + funcs:
        rt = f.child_by_field_name("return_type")
        if rt is not None:
            sigs[txt(f.child_by_field_name("name"))] = txt(rt)

    for c in classes:
        cname = txt(c.child_by_field_name("name"))
        for m in c.child_by_field_name("body").named_children:
            if m.type == "function_definition" and txt(m.child_by_field_name("name")) == "__init__":
                env = {"self": cname}
                env.update({k: v for k, v in params_of(m) if v})
                stack = [m.child_by_field_name("body")]
                while stack:
                    x = stack.pop(0)
                    if x.type == "assignment":
                        L = x.child_by_field_name("left")
                        if L.type == "attribute" and txt(L.child_by_field_name("object")) == "self":
                            attrs[cname][txt(L.child_by_field_name("attribute"))] = infer(
                                x.child_by_field_name("right"), env, attrs, sigs)
                    stack.extend(x.named_children)

    # Pass 2: isi fungsi (variabel, return) dan semua pemanggilan
    functions, calls = {}, []

    def walk(n, fn, env, cname):
        t = n.type
        if t == "class_definition":
            cname = txt(n.child_by_field_name("name"))
        if t == "function_definition":
            ps = params_of(n)
            rt = n.child_by_field_name("return_type")
            fn = {"name": txt(n.child_by_field_name("name")), "class": cname,
                  "line": line(n), "params": dict(ps),
                  "return_ann": txt(rt) if rt is not None else None,
                  "assigns": {}, "returns": [], "ops": []}
            functions.setdefault(fn["name"], []).append(fn)
            env = {k: v for k, v in ps if v}
            if cname:
                env["self"] = cname
        elif t == "assignment" and fn is not None:
            L = n.child_by_field_name("left")
            if L.type == "identifier":
                ty = infer(n.child_by_field_name("right"), env, attrs, sigs)
                v = txt(L)
                fn["assigns"].setdefault(v, []).append((ty, line(n)))
                env.setdefault(v, ty)          # tipe deklarasi = assignment pertama
        elif t == "for_statement" and fn is not None:
            L = n.child_by_field_name("left")
            if L.type == "identifier":
                env.setdefault(txt(L), "unknown")
        elif t == "return_statement" and fn is not None:
            ex = n.named_children[0] if n.named_children else None
            fn["returns"].append((infer(ex, env, attrs, sigs) if ex is not None else "None", line(n)))
        elif t == "binary_operator" and fn is not None:
            # dicatat untuk aturan REQUIRE NUMERIC OPERANDS
            fn["ops"].append((txt(n.child_by_field_name("operator")),
                              infer(n.child_by_field_name("left"), env, attrs, sigs),
                              infer(n.child_by_field_name("right"), env, attrs, sigs),
                              line(n)))
        elif t == "call":
            args = n.child_by_field_name("arguments").named_children
            fnode = n.child_by_field_name("function")
            recv = (infer(fnode.child_by_field_name("object"), env, attrs, sigs)
                    if fnode.type == "attribute" else None)   # kelas penerima: order.x() -> "Order"
            calls.append({"callee": callee_name(n), "recv": recv, "line": line(n),
                          "in": fn["name"] if fn else "<module>",
                          "args": [(infer(a, env, attrs, sigs), txt(a)) for a in args]})
        for ch in n.named_children:
            walk(ch, fn, env, cname)

    walk(root, None, {}, None)
    return {"classes": attrs, "functions": functions, "calls": calls}
