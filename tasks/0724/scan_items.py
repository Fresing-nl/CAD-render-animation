"""Task 0724: finds an item of a Blender list (``b = a.blocks[i]``, also through a small helper) that is still used after
the same list got ``.add()`` / ``.remove()`` / ``.move()`` / ``.clear()`` – the "Duplicate step" crash. python3 scan_items.py"""
import ast, glob, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fresing_render")
mods = {f: ast.parse(open(f, encoding="utf-8").read()) for f in glob.glob(ROOT + "/**/*.py", recursive=True)}
OPS = {"add", "remove", "move", "clear"}


def coll(n):      # the list's name in  x.<name>[i] / x.<name>.get(k)
    if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute) and not isinstance(n.slice, ast.Slice):
        return n.value.attr
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and isinstance(n.func.value, ast.Attribute):
        return n.func.value.attr
    if isinstance(n, ast.IfExp):
        return coll(n.body) or coll(n.orelse)
    if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "next" and n.args and isinstance(n.args[0], ast.GeneratorExp):
        it = n.args[0].generators[0].iter
        return it.attr if isinstance(it, ast.Attribute) else None


lists = {n.func.value.attr for t in mods.values() for n in ast.walk(t) if isinstance(n, ast.Call)
         and isinstance(n.func, ast.Attribute) and n.func.attr == "add" and not n.args and isinstance(n.func.value, ast.Attribute)}
gives, grows = {}, {}
for f, t in mods.items():
    for fn in ast.walk(t):
        if isinstance(fn, ast.FunctionDef):
            for n in ast.walk(fn):
                if isinstance(n, ast.Return) and n.value is not None and coll(n.value) in lists:
                    gives.setdefault(fn.name, set()).add(coll(n.value))
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in OPS \
                        and isinstance(n.func.value, ast.Attribute) and n.func.value.attr in lists:
                    grows.setdefault(fn.name, set()).add(n.func.value.attr)
COMMON = {"execute", "invoke", "modal", "draw", "add", "get", "apply", "remove", "update", "run", "build", "create", "set", "main"}
hits = 0
for f, t in sorted(mods.items()):
    for fn in ast.walk(t):
        if not isinstance(fn, ast.FunctionDef):
            continue
        ev = []
        for n in ast.walk(fn):
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                c = coll(n.value)
                if c not in lists and isinstance(n.value, ast.Call):
                    nm = getattr(n.value.func, "id", None) or getattr(n.value.func, "attr", None)
                    c = next(iter(gives.get(nm, ())), None) if nm not in COMMON | {"add"} else None
                ev.append((n.end_lineno, 1, "set", n.targets[0].id, c if c in lists else None))
            elif isinstance(n, ast.For) and isinstance(n.target, ast.Name):
                ev.append((n.lineno, 1, "set", n.target.id, None))
            if isinstance(n, ast.Call):
                nm = getattr(n.func, "id", None) or getattr(n.func, "attr", None)
                if isinstance(n.func, ast.Attribute) and nm in OPS and isinstance(n.func.value, ast.Attribute):
                    ev.append((n.end_lineno, 2, "chg", n.func.value.attr, nm))
                elif nm in grows and nm not in COMMON:
                    for c in grows[nm]:
                        ev.append((n.end_lineno, 2, "chg", c, nm + "()"))
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                ev.append((n.lineno, 0, "use", n.id, None))
        held, stale, said = {}, {}, set()
        for ln, _o, what, a, b in sorted(ev, key=lambda e: e[:2]):
            if what == "set":
                held.pop(a, None), stale.pop(a, None)
                if b:
                    held[a] = b
            elif what == "chg":
                for v, c in held.items():
                    if c == a:
                        stale.setdefault(v, (ln, a, b))
            elif a in stale and a not in said and ln > stale[a][0]:
                said.add(a); hits += 1
                print(f"{os.path.relpath(f, ROOT)}:{ln} {fn.name}: '{a}' used after {stale[a][1]} .{stale[a][2]} at {stale[a][0]}")
print(hits, "places;", len(lists), "lists")
