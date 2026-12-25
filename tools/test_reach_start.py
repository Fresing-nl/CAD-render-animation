"""Task 0877b: the load check of tools/test_reach.py (from study 0788) – does the app still start? It always runs, before
any result is kept: what a kept test cannot see (an import that fails, a name used before it is made) shows here.

Every source file compiles and uses no name that is made nowhere in it; every module of the app loads; the extension
switches on and off. Prints START_CHECK {"bad": [...], "handlers": [...], "data": {...}} – ``handlers`` = what Blender
calls in the app, in its order: a record made with another list is not used. ``data`` {"file:NAME": hash} = what every
module holds once the app is on: a line anywhere that changes another file's table, or a ``register()`` that puts its
function into another module's list or a Blender menu, shows here and nowhere in the code of the test that meets it."""
import ast
import builtins
import glob
import hashlib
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


class _Text:
    """A value as text that is the same in every process: no memory address, no folder of the machine; a function, class
    or module by its name; an object by its class and what it holds."""

    MOST = 60000                                      # pieces of one value: a longer table is cut there, with its length

    def __init__(self, root):
        self.root, self.b, self.n, self.open = root, None, 0, set()

    def of(self, v) -> str:
        self.b, self.n, self.open = hashlib.blake2b(digest_size=6), 0, set()
        self.put(v, 0)
        return self.b.hexdigest()

    def say(self, x):
        self.n += 1
        self.b.update(x.encode("utf-8", "replace") + b"\0")

    def put(self, v, deep):
        if v is None or isinstance(v, (bool, int, float, complex, bytes)):
            return self.say(repr(v))
        if isinstance(v, str):
            return self.say("'" + v.replace(self.root, "."))
        if callable(v) and hasattr(v, "__qualname__"):
            return self.say(f"{getattr(v, '__module__', '')}.{v.__qualname__}")
        if id(v) in self.open or deep > 12 or self.n > self.MOST:
            return self.say(f"{type(v).__qualname__} …")
        self.open.add(id(v))
        try:
            self.say(type(v).__qualname__)
            if isinstance(v, dict):
                self.say(str(len(v)))
                for k, x in list(v.items()):
                    self.put(k, deep + 1)
                    self.put(x, deep + 1)
            elif isinstance(v, (set, frozenset)):
                inner = []
                for x in v:
                    t = _Text(self.root)
                    inner.append(t.of(x))
                self.say(" ".join(sorted(inner)))
            elif isinstance(v, (list, tuple)):
                self.say(str(len(v)))
                for x in v:
                    self.put(x, deep + 1)
            elif hasattr(v, "tobytes") and hasattr(v, "shape"):
                self.say(f"{v.shape} {getattr(v, 'dtype', '')}")
                if not getattr(getattr(v, "dtype", None), "hasobject", True):
                    self.b.update(v.tobytes())
            elif type(v).__name__ == "_PropertyDeferred":      # a Blender setting that is only declared
                self.put(v.function, deep + 1)
                self.put(v.keywords, deep + 1)
            elif type(v).__module__.startswith("fresing_render"):
                held = dict(getattr(v, "__dict__", {}))
                held.update((s, getattr(v, s)) for c in type(v).__mro__ for s in _slots(c) if hasattr(v, s))
                self.put(held, deep + 1)
            elif type(v).__name__ == "Pattern":
                self.put(v.pattern, deep + 1)
        finally:
            self.open.discard(id(v))


def _slots(c):
    s = c.__dict__.get("__slots__", ())
    return (s,) if isinstance(s, str) else [x for x in s if x not in ("__dict__", "__weakref__")]


# not in ``data``: the source files' own text (every change would show), and the app's big lists that nearly every task adds
# to – who reads those as a list always runs (test_reach_pick.py is_guard, READERS), and an entry's own code counts anyway
LEFT_OUT = {"fresing_render/" + f + ":" + n for f, names in {
    "blender/registry.py": "_TEXTS", "core/functions/__init__.py": "FUNCTIONS TASK_WORKSPACES", "blender/tour.py": "SETS STOPS",
    "core/assets_registry.py": "_CODE _CURRENT", "blender/panels.py": "ORDER TITLE PARENT", "core/places.py": "PLACES",
    "blender/steps/__init__.py": "_BY_NUMBER", "blender/props.py": "BLOCK_KINDS", "blender/units_fields.py": "TWINS _NAMES",
    "pccheck/checks.py": "LINES"}.items() for n in names.split()}


def data(root: str) -> dict:
    """{"fresing_render/core/units.py:KINDS": hash, …, "<file>:<function>": the Blender menus it was put into}"""
    import types

    import bpy
    out, text = {}, _Text(root)
    where = {}
    for name, m in sorted(sys.modules.items()):
        f = getattr(m, "__file__", None) or ""
        if not name.startswith("fresing_render") or not f.startswith(root + os.sep):
            continue
        where[name] = os.path.relpath(f, root).replace(os.sep, "/")
        for k, v in list(vars(m).items()):
            if k.startswith("__") or isinstance(v, (types.ModuleType, types.FunctionType, types.BuiltinFunctionType, type)):
                continue
            try:
                out[f"{where[name]}:{k}"] = text.of(v)
            except Exception:  # noqa: BLE001 – a value that cannot be read is no reason to stop
                pass
    for k in LEFT_OUT:
        out.pop(k, None)
    menus: dict = {}
    for k in dir(bpy.types):
        for g in getattr(getattr(getattr(bpy.types, k, None), "draw", None), "_draw_funcs", None) or ():
            f = where.get(getattr(g, "__module__", ""))
            if f:
                menus.setdefault(f"{f}:{g.__qualname__}", []).append(k)
    out.update((k, text.of(sorted(v))) for k, v in menus.items() if k not in out)
    return out


def check(root: str) -> tuple[list[str], list[str], dict]:
    bad, now, held = [], [], {}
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
        return bad, now, held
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
        held = data(root)
        fresing_render.unregister()
    except Exception as e:  # noqa: BLE001
        bad.append(f"the app does not switch on: {type(e).__name__}: {e}")
    return bad, now, held


def main(root: str) -> None:
    bad, now, held = check(root)
    print("\nSTART_CHECK " + json.dumps({"bad": [b.replace(root + os.sep, "") for b in bad][:40], "handlers": now, "data": held}))
    sys.stdout.flush()
    os._exit(1 if bad else 0)
