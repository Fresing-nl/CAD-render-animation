"""A PC-check line may not read a list item (a group, a joint …) of a project it has closed since: ``ctx.fresh`` frees the
project, and reading the item after it stops Blender now and then (task 0922c: ``looks.plain_steel``, a crash in one run of
several). Read in the code, no Blender."""

SECS = 6      # until a run has recorded it (task 1022)
import ast
import glob
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTS = {"groups", "joints", "shots", "animations", "steps"}


def dead_reads(source: str) -> list:
    """[(line, name)] of the items read after a later ``fresh(...)`` / ``open_mainfile(...)`` of the same function."""
    out = []
    for fn in ast.walk(ast.parse(source)):
        if not isinstance(fn, ast.FunctionDef):
            continue
        closes = [n.lineno for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                  and n.func.attr in ("fresh", "open_mainfile", "read_homefile")]
        sets, items = {}, set()
        for n in ast.walk(fn):
            if not isinstance(n, ast.Assign):
                continue
            for t in n.targets:
                for name in ast.walk(t):
                    if isinstance(name, ast.Name):
                        sets.setdefault(name.id, []).append(n.lineno)
            v = n.value
            got = v.func.value if isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr == "get" else \
                v.value if isinstance(v, ast.Subscript) else None
            if isinstance(got, ast.Attribute) and got.attr in LISTS and isinstance(n.targets[0], ast.Name):
                items.add((n.targets[0].id, n.lineno))
        for n in ast.walk(fn):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
                before = [k for k in sets.get(n.value.id, []) if k <= n.lineno]
                if before and (n.value.id, max(before)) in items and any(max(before) < c < n.lineno for c in closes):
                    out.append((n.lineno, n.value.id))
    return sorted(set(out))


def test_it_finds_one():
    code = "def line(ctx):\n    s = ctx.fresh(A)\n    g = s.groups.get('x')\n    ok = g.name\n    ctx.fresh(B)\n    return g.name\n"
    assert dead_reads(code) == [(6, "g")]


def test_no_line_reads_an_item_of_a_closed_project():
    bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, "fresing_render", "pccheck", "**", "*.py"), recursive=True)):
        with open(path, encoding="utf-8") as fh:
            bad += [f"{os.path.relpath(path, ROOT)}:{n} {name}" for n, name in dead_reads(fh.read())]
    assert not bad, bad
