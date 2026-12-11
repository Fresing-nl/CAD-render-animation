"""The PC check's line files read without importing them (task 0585d1; the lines need Blender).

The lines are ``pccheck/lines/<area>.py`` (one file per area), the Heavy lines ``pccheck/heavy.py``; ``pccheck/checks.py``
keeps the shared helpers and, when it is imported, loads the area files and sorts every line by its ``order=``. The
readers here give the same order for the Full lines: by ``order=`` (none = last), then file by file, then as written.
Used by the CI planner, the precheck's declared lines and the function list's check.
"""

from __future__ import annotations

import ast
import os

LINES_DIR = "lines"
FILES = ("checks.py", "heavy.py")        # read besides the area files (a line may still stand in one of them)
BIG = 10 ** 9


def pccheck_dir(path: str = "") -> str:
    """The folder that holds ``checks.py``: ``path`` is that folder, a file in it, or '' for this package's."""
    if not path:
        return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pccheck")
    return os.path.dirname(path) if path.endswith(".py") else path


def paths(path: str = "") -> list[str]:
    """``checks.py``, the area files in name order, then ``heavy.py`` (files that are missing are left out)."""
    d = pccheck_dir(path)
    out = [os.path.join(d, "checks.py")]
    ld = os.path.join(d, LINES_DIR)
    if os.path.isdir(ld):
        out += [os.path.join(ld, f) for f in sorted(os.listdir(ld)) if f.endswith(".py") and not f.startswith("_")]
    out.append(os.path.join(d, "heavy.py"))
    return [p for p in out if os.path.isfile(p)]


def sources(path: str = "") -> list[tuple[str, str]]:
    """[(file name relative to the pccheck folder, its text)] in reading order."""
    d = pccheck_dir(path)
    out = []
    for p in paths(d):
        with open(p, encoding="utf-8") as fh:
            out.append((os.path.relpath(p, d).replace(os.sep, "/"), fh.read()))
    return out


def _const(node):
    return node.value if isinstance(node, ast.Constant) else None


def declared(srcs) -> list[dict]:
    """Every ``@line(...)`` of the given [(name, source text)] as {id, modes (names like 'F', 'H'), requires, order,
    file}, in the PC check's order: by ``order=`` (none = last), then file by file, then as written."""
    rows = []
    for k, (name, text) in enumerate(srcs):
        for node in ast.walk(ast.parse(text)):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dec in node.decorator_list:
                if not (isinstance(dec, ast.Call) and getattr(dec.func, "id", "") == "line" and dec.args
                        and isinstance(_const(dec.args[0]), str)):
                    continue
                kw = {x.arg: x.value for x in dec.keywords}
                modes = dec.args[3] if len(dec.args) > 3 else kw.get("modes")
                names = [getattr(e, "id", "") for e in getattr(modes, "elts", [])] if modes is not None else ["F"]
                req = dec.args[4] if len(dec.args) > 4 else kw.get("requires")
                reqs = [e.value for e in getattr(req, "elts", []) if isinstance(e, ast.Constant)] if req is not None else []
                order = _const(kw.get("order"))
                rows.append({"id": dec.args[0].value, "modes": names, "requires": reqs, "file": name,
                             "order": order if isinstance(order, int) and order else 0, "_k": (k, dec.lineno)})
    rows.sort(key=lambda r: (r["order"] or BIG, r["_k"]))
    for r in rows:
        del r["_k"]
    return rows
