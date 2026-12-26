"""Task 0877b: the fingerprint of a source file, piece by piece (from study 0788).

``pieces(text)`` cuts a Python file into named pieces, each with a hash of its syntax tree (comments, blank lines and
line numbers do not count; docstrings do - they are tooltips):

- ``f`` / ``C.m``  a top-level function, a method (nested functions belong to the outer one)
- ``C``            a class: its name, bases and what is neither a method nor a value
- ``C:x``          a value the class body gives (a property, a label)
- ``C#``           which methods and values the class has, the values in their order (not a Blender setting ``x: …Property(…)``:
                   those come every day and are found by name); of a data class or an enum the values themselves too
- ``=NAME``        a top-level statement that gives NAME a value (constants, lists, imports)
- ``f@``           what a function's head works out when the file loads: decorators, default values
- ``*``            everything else at the top level (calls, if / try / for / with blocks), and the order of the functions a
                   decorator of the app puts in a list
``line`` maps a code object's first line to its piece; ``refs`` says what a piece mentions:
(names, attributes, pairs "a.b", words in texts, imports {alias: (level, module, name)}).
"""
import ast
import hashlib
import re

PLAIN = {"property", "cache", "lru_cache", "contextmanager", "staticmethod", "classmethod", "wraps", "persistent", "dataclass",
         "abstractmethod", "total_ordering", "cached_property", "overload"}      # decorators that put nothing in a list
RECORDS = {"dataclass", "NamedTuple", "TypedDict", "Enum", "IntEnum", "StrEnum", "Flag", "IntFlag", "Structure"}
_FN = (ast.FunctionDef, ast.AsyncFunctionDef)
_FILE = re.compile(r"[^/\\\s]+\.[A-Za-z0-9]{1,8}\Z")
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


def _h(*nodes):
    h = hashlib.blake2b(digest_size=8)
    for n in nodes:
        h.update((n if isinstance(n, str) else ast.dump(n)).encode("utf-8", "replace"))
        h.update(b"\0")
    return h.hexdigest()


def _refs(nodes):
    names, attrs, pairs, texts, imp = set(), set(), set(), set(), {}
    for node in nodes:
        for n in ast.walk(node):
            if isinstance(n, ast.Name):
                names.add(n.id)
            elif isinstance(n, ast.Attribute):
                attrs.add(n.attr)
                v = n.value
                b = v.id if isinstance(v, ast.Name) else v.attr if isinstance(v, ast.Attribute) else ""
                pairs.add((b, n.attr))
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 80:
                texts.update(p for p in n.value.split(".") if _WORD.match(p))
                m = _FILE.search(n.value)
                if m:                                          # a file's name: "tests/data/test_x.step" -> "test_x.step"
                    texts.add(m[0])
            elif isinstance(n, ast.Import):
                for a in n.names:
                    imp[a.asname or a.name.split(".")[0]] = (0, a.name if a.asname else a.name.split(".")[0], "")
            elif isinstance(n, ast.ImportFrom):
                for a in n.names:
                    imp[a.asname or a.name] = (n.level, n.module or "", a.name)
            elif isinstance(n, ast.keyword) and n.arg:
                attrs.add(n.arg)
    return frozenset(names), frozenset(attrs), frozenset(pairs), frozenset(texts), imp


def _last(node):
    """The last name of a decorator or base: ``dataclasses.dataclass(frozen=True)`` -> "dataclass" """
    node = node.func if isinstance(node, ast.Call) else node
    return node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""


def _targets(node):
    if isinstance(node, ast.Assign):
        ts = node.targets
    elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        ts = [node.target]
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        return [(a.asname or a.name).split(".")[0] for a in node.names]
    else:
        return []
    out = []
    for t in ts:
        for n in ast.walk(t):
            if isinstance(n, ast.Name):
                out.append(n.id)
    return out


def pieces(text, refs=True):
    """({piece: hash}, {first line: piece}, {piece: refs})"""
    tree = ast.parse(text)
    parts, lines, out_refs, shape = {}, {}, {}, {}

    def add(name, *nodes):
        parts.setdefault(name, []).extend(nodes)

    def spans(node, name):
        first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        for n in range(first, node.end_lineno + 1):
            lines[n] = name

    def cls(node, pre=""):
        name = pre + node.name
        spans(node, name)
        add(name, *node.bases, *node.keywords, *node.decorator_list)
        sh, order = shape.setdefault(name + "#", ([], []))
        record = RECORDS & {_last(x) for x in (*node.bases, *node.decorator_list)}
        for n in node.body:
            if isinstance(n, _FN):
                add(f"{name}.{n.name}", n)
                head(f"{name}.{n.name}", n)
                spans(n, f"{name}.{n.name}")
                sh.append(n.name)
            elif isinstance(n, ast.ClassDef):
                cls(n, name + ".")
                sh.append(n.name)
            elif _targets(n) and not isinstance(n, (ast.Import, ast.ImportFrom)):
                for t in _targets(n):
                    add(f"{name}:{t}", n)
                    if not (isinstance(n, ast.AnnAssign) and isinstance(n.annotation, ast.Call)):
                        order.append(t)
                if record:
                    order.append(n)
                spans(n, f"{name}:{_targets(n)[0]}")
            else:
                add(name, n)
    def head(name, n):
        a = n.args
        x = [*n.decorator_list, *a.defaults, *(d for d in a.kw_defaults if d is not None)]
        if x:
            add(name + "@", *x)
    for i, node in enumerate(tree.body):
        if isinstance(node, _FN):
            add(node.name, node)
            head(node.name, node)
            spans(node, node.name)
        elif isinstance(node, ast.ClassDef):
            cls(node)
        elif i == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            add("=__doc__", node)
        else:
            names = _targets(node)
            for n in names:
                if isinstance(node, (ast.Import, ast.ImportFrom)):          # one import line = one piece per name
                    a = next(x for x in node.names if (x.asname or x.name).split(".")[0] == n)
                    one = ast.ImportFrom(node.module, [a], node.level) if isinstance(node, ast.ImportFrom) else ast.Import([a])
                    add("=" + n, one)
                else:
                    add("=" + n, node)
            if not names:
                add("*", node)
            spans(node, "=" + names[0] if names else "*")
    listed = [f"{_last(d)} {n.name}" for n in tree.body if isinstance(n, _FN) for d in n.decorator_list if _last(d) not in PLAIN]
    out = {k: _h(*nodes, *(listed if k == "*" else ())) for k, nodes in parts.items()}
    if len(listed) > 1 and "*" not in out:
        out["*"] = _h(*listed)
    for k, (names, order) in shape.items():
        out[k] = _h(*sorted(names), "", *order)
    if refs:
        out_refs = {k: _refs(nodes) for k, nodes in parts.items()}
    return out, lines, out_refs
