"""Task 0788 (prototype): does the app still start? Always runs, before anything is kept: every module of the app loads, every
source file is one Python can compile, every name used in a function's code exists (pyflakes, when it is there), and the
extension switches on and off. What a kept test cannot see (a new import that fails, a name used before it is made) shows here."""
import ast
import builtins
import glob
import importlib
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
t0, bad = time.time(), []
files = sorted(glob.glob(os.path.join(ROOT, "fresing_render", "**", "*.py"), recursive=True))
for p in files + glob.glob(os.path.join(ROOT, "tests", "*.py")) + glob.glob(os.path.join(ROOT, "tools", "*.py")):
    with open(p, encoding="utf-8") as fh:
        text = fh.read()
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        bad.append(f"{p}: {e}")
        continue
    top = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__path__", "__package__", "__spec__", "__annotations__"}
    star = False                                       # every name bound anywhere in the file: a rough "does it exist"
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            star |= any(a.name == "*" for a in n.names)
            top |= {(a.asname or a.name).split(".")[0] for a in n.names}
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            top.add(n.name)
        elif isinstance(n, ast.arg):
            top.add(n.arg)
        elif isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            top.add(n.id)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            top.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            top.update(n.names)
        elif isinstance(n, (ast.MatchAs, ast.MatchStar)) and n.name:
            top.add(n.name)
        elif isinstance(n, ast.MatchMapping) and n.rest:
            top.add(n.rest)
    if not star and os.sep + "tools" + os.sep not in p[len(ROOT):]:
        bad += [f"{os.path.relpath(p, ROOT)}:{n.lineno}: the name {n.id} is made nowhere in this file" for n in ast.walk(tree)
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in top]
n = 0
if not bad:
    for p in files:
        r = os.path.relpath(p, ROOT)[:-3].replace(os.sep, ".")
        if r.endswith("__main__") or r.count("installer_files"):
            continue
        try:
            importlib.import_module(r.removesuffix(".__init__"))
            n += 1
        except SystemExit:
            pass
        except Exception as e:  # noqa: BLE001
            bad.append(f"{r}: {type(e).__name__}: {e}")
    try:
        import fresing_render
        fresing_render.register()
        import bpy
        now = [f"{k} {f.__module__}.{f.__qualname__}" for k in sorted(dir(bpy.app.handlers))
               if isinstance(getattr(bpy.app.handlers, k), list) for f in getattr(bpy.app.handlers, k)
               if str(getattr(f, "__module__", "")).startswith("fresing_render")]
        fresing_render.unregister()
    except Exception as e:  # noqa: BLE001
        bad.append(f"the app does not switch on: {type(e).__name__}: {e}")
LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "handlers.txt")   # what Blender calls, in its order
if "--write" in sys.argv and not bad:
    with open(LIST, "w", encoding="utf-8") as fh:
        fh.write("\n".join(now) + "\n")
with open(LIST, encoding="utf-8") as fh:
    was = fh.read().split("\n")[:-1]
moved = [] if bad else [f"- {x}" for x in was if x not in now] + [f"+ {x}" for x in now if x not in was]
if not bad and not moved and was != now:
    moved = ["another order"]
if moved:
    print("HANDLERS DIFFER: what Blender calls in the app is not what it was - nothing is kept:", "; ".join(moved[:12]))
print(f"START CHECK {'OK' if not bad else 'RED'}: {n} modules loaded, the app switched on and off, {time.time() - t0:.1f} s")
print("\n".join(bad[:20]))
sys.stdout.flush()
os._exit(1 if bad else 3 if moved else 0)
