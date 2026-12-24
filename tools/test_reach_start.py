"""Task 0877b: the load check of tools/test_reach.py (from study 0788) – does the app still start? It always runs, before
any result is kept: what a kept test cannot see (an import that fails, a name used before it is made) shows here.

Every source file compiles and uses no name that is made nowhere in it; every module of the app loads; the extension
switches on and off. Prints START_CHECK {"bad": [...], "handlers": [...]} – ``handlers`` = what Blender calls in the app,
in its order: a record made with another list is not used."""
import ast
import builtins
import glob
import importlib
import json
import os
import sys

ALWAYS_THERE = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__path__", "__package__", "__spec__", "__annotations__"}


def unknown_names(text: str) -> list[tuple[int, str]]:
    """[(line, name)] of names that are read but made nowhere in the file (rough: any place in the file will do)."""
    tree = ast.parse(text)
    made, star = set(ALWAYS_THERE), False
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            star |= any(a.name == "*" for a in n.names)
            made |= {(a.asname or a.name).split(".")[0] for a in n.names}
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            made.add(n.name)
        elif isinstance(n, ast.arg):
            made.add(n.arg)
        elif isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            made.add(n.id)
        elif isinstance(n, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and n.name:
            made.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            made.update(n.names)
        elif isinstance(n, ast.MatchMapping) and n.rest:
            made.add(n.rest)
        elif isinstance(n, (ast.TypeVar, ast.ParamSpec, ast.TypeVarTuple)):
            made.add(n.name)
    if star:
        return []
    said = {i for i, ln in enumerate(text.split("\n"), 1) if "noqa: F821" in ln}      # its author says so
    return [(n.lineno, n.id) for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in made and n.lineno not in said]


def check(root: str) -> tuple[list[str], list[str]]:
    bad, now = [], []
    app = sorted(glob.glob(os.path.join(root, "fresing_render", "**", "*.py"), recursive=True))
    for p in app + sorted(glob.glob(os.path.join(root, "tests", "*.py")) + glob.glob(os.path.join(root, "tools", "*.py"))):
        r = os.path.relpath(p, root)
        try:
            with open(p, encoding="utf-8") as fh:
                names = unknown_names(fh.read())
        except (SyntaxError, UnicodeDecodeError, ValueError) as e:
            bad.append(f"{r}: {e}")
            continue
        if not r.startswith("tools"):
            bad += [f"{r}:{n}: the name {x} is made nowhere in this file" for n, x in names]
    if bad:
        return bad, now
    for p in app:
        m = os.path.relpath(p, root)[:-3].replace(os.sep, ".")
        if m.endswith("__main__") or "installer_files" in m:
            continue
        try:
            importlib.import_module(m.removesuffix(".__init__"))
        except SystemExit:
            pass
        except Exception as e:  # noqa: BLE001
            bad.append(f"{m}: {type(e).__name__}: {e}")
    try:
        import fresing_render
        fresing_render.register()
        import bpy
        lists = bpy.app.handlers
        now = [f"{k} {f.__module__}.{f.__qualname__}" for k in sorted(dir(lists)) if isinstance(getattr(lists, k), list)
               for f in getattr(lists, k) if str(getattr(f, "__module__", "")).startswith("fresing_render")]
        fresing_render.unregister()
    except Exception as e:  # noqa: BLE001
        bad.append(f"the app does not switch on: {type(e).__name__}: {e}")
    return bad, now


def main(root: str) -> None:
    bad, now = check(root)
    print("\nSTART_CHECK " + json.dumps({"bad": [b.replace(root + os.sep, "") for b in bad][:40], "handlers": now}))
    sys.stdout.flush()
    os._exit(1 if bad else 0)
