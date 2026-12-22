"""Task 0788 (prototype): the fingerprint of a source file, piece by piece.

``pieces(text)`` cuts a Python file into named pieces, each with a hash of its syntax tree (comments, blank lines and
line numbers do not count; docstrings do – they are tooltips):

- ``f`` / ``C.m``  a top-level function, a method (nested functions belong to the outer one)
- ``C``            a class without its methods (bases, properties, labels)
- ``=NAME``        a top-level statement that gives NAME a value (constants, lists, imports)
- ``*``            everything else at the top level (calls, if / try / for / with blocks): always counts
``line`` maps a code object's first line to its piece; ``names`` is every name, attribute and word a piece mentions.
"""
import ast
import hashlib
import re

_FN = (ast.FunctionDef, ast.AsyncFunctionDef)
_FILE = re.compile(r"[^/\\\s]+\.[A-Za-z0-9]{1,8}\Z")
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


def _h(*nodes):
    h = hashlib.blake2b(digest_size=8)
    for n in nodes:
        h.update((n if isinstance(n, str) else ast.dump(n)).encode("utf-8", "replace"))
        h.update(b"\0")
    return h.hexdigest()


def _words(nodes):
    out = set()
    for node in nodes:
        for n in ast.walk(node):
            if isinstance(n, ast.Name):
                out.add(n.id)
            elif isinstance(n, ast.Attribute):
                out.add(n.attr)
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 80:
                out.update(p for p in n.value.split(".") if _WORD.match(p))
                m = _FILE.search(n.value)
                if m:                                          # a file's name: "tests/data/test_x.step" -> "test_x.step"
                    out.add(m[0])
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                out.update(p for a in n.names for p in a.name.split("."))
            elif isinstance(n, ast.keyword) and n.arg:
                out.add(n.arg)
    return out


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


def pieces(text):
    """({piece: hash}, {first line: piece}, {piece: words})"""
    tree = ast.parse(text)
    parts, lines, words = {}, {}, {}

    def add(name, *nodes):
        parts.setdefault(name, []).extend(nodes)

    def spans(node, name):
        first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        for n in range(first, node.end_lineno + 1):
            lines[n] = name

    def cls(node, pre=""):
        name = pre + node.name
        spans(node, name)
        rest = [n for n in node.body if not isinstance(n, _FN + (ast.ClassDef,))]
        add(name, *node.bases, *node.keywords, *node.decorator_list, *rest)
        for n in node.body:
            if isinstance(n, _FN):
                add(f"{name}.{n.name}", n)
                spans(n, f"{name}.{n.name}")
            elif isinstance(n, ast.ClassDef):
                cls(n, name + ".")
    for i, node in enumerate(tree.body):
        if isinstance(node, _FN):
            add(node.name, node)
            spans(node, node.name)
        elif isinstance(node, ast.ClassDef):
            cls(node)
        elif i == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            add("=__doc__", node)
        else:
            names = _targets(node)
            for n in names:
                add("=" + n, node)
            if not names:
                add("*", node)
                # defs inside a top-level if / try: found by line, they belong to "*"
            spans(node, "=" + names[0] if names else "*")
    out = {}
    for k, nodes in parts.items():
        out[k] = _h(*nodes)
        words[k] = _words(nodes)
    return out, lines, words
