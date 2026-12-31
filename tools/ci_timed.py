"""Which tests hold a speed limit, and how it is measured (task 1022).

    python3 tools/ci_timed.py              # every one in the suite and the real-app tests, a Markdown table
    python3 tools/ci_timed.py --clock      # only those that read the clock: red when the machine is slow

A value read from a timer (``time.perf_counter()``, ``steady.since(…)`` …), also through names and the file's own helpers,
that is compared with ``<`` or ``>`` in an ``assert``, a ``check(…)`` or an ``if`` that fails the test is a speed limit (one
in a helper of ANOTHER file is not seen). ``kind``:

- ``count``: ``steady.steps`` – the work counted, the same on every machine
- ``steady``: processor time on ``tests/steady.py``'s yardstick
- ``cpu``: processor time as it is – a slow machine makes it longer
- ``clock``: the clock – a slow or a busy machine makes it longer

``tools/ci_layout.py`` asks ``by_the_clock``: a file with a ``cpu`` or ``clock`` limit runs alone on its machine. Until
task 1022 every file that named a timer did, 110 of 212 only to wait for something (``while … time.time() < end``).
"""

from __future__ import annotations

import ast
import functools
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CLOCK = {"perf_counter", "perf_counter_ns", "monotonic", "monotonic_ns", "time", "time_ns", "timeit", "default_timer"}
CPU = {"process_time", "process_time_ns", "thread_time", "thread_time_ns"}
WORDS = re.compile(r"\b(?:import|from) time(?:it)?\b|\btime(?:it)?\.\w|perf_counter|monotonic|process_time|thread_time|\bsteady\.")
STEADY = {"best", "since", "scaled", "Clock", "start", "timed", "own_cpu", "yard"}
RANK = {"clock": 3, "cpu": 2, "steady": 1, "count": 1, "": 0}
THROUGH = {"min", "max", "sum", "round", "float", "int", "abs", "sorted", "list", "tuple", "median", "mean", "zip", "enumerate",
           "append", "extend", "setdefault", "get", "values", "items", "total_seconds"}      # what hands a time on; n = f(t) does not
ASSERTS = {"assertLess", "assertLessEqual", "assertGreater", "assertGreaterEqual"}
CHECKS = {"check", "_check", "ok"}
ORDER = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)
FUNC = (ast.FunctionDef, ast.AsyncFunctionDef)


def _imports(tree) -> dict:
    """{a name in this file: "time.", "timeit." or a timer's own name}: import time as t, from time import perf_counter as pc."""
    out = {"time": "time.", "_time": "time.", "timeit": "timeit."}
    for x in ast.walk(tree):
        if isinstance(x, ast.Import):
            out.update({a.asname or a.name: a.name + "." for a in x.names if a.name in ("time", "timeit")})
        elif isinstance(x, ast.ImportFrom) and x.module in ("time", "timeit"):
            out.update({a.asname or a.name: a.name for a in x.names if a.name in CLOCK | CPU})
        elif isinstance(x, ast.ImportFrom) and x.module == "steady":
            out.update({a.asname or a.name: "steady." + a.name for a in x.names if a.name in STEADY | {"steps"}})
    return out


def _timer(f, names: dict) -> str:
    """The kind of the timer ``f`` names ("" = none): time.perf_counter, pc, steady.best …"""
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
        if names.get(f.value.id, "").endswith("."):
            return "cpu" if f.attr in CPU else "clock" if f.attr in CLOCK else ""
        if f.value.id == "steady":
            return "count" if f.attr == "steps" else "steady" if f.attr in STEADY else ""
    if isinstance(f, ast.Name) and not names.get(f.id, ".").endswith("."):
        if names[f.id].startswith("steady."):
            return "count" if names[f.id].endswith(".steps") else "steady"
        return "cpu" if names[f.id] in CPU else "clock"
    return ""


def _kind(node, marks: dict, names: dict) -> str:
    """How the value of ``node`` was timed, "" when it was not. The yardstick outranks a timer inside its own call."""
    best = ""
    todo = [node]
    while todo:
        x = todo.pop()
        k, more = "", None
        if isinstance(x, ast.Call):
            k = _timer(x.func, names)
            if k in ("steady", "count"):
                best = best or k
                continue                                  # steady.best(lambda: …), steady.start(time.thread_time)
            called = x.func.id if isinstance(x.func, ast.Name) else x.func.attr if isinstance(x.func, ast.Attribute) else ""
            k = k or marks.get(called, "")
            more = [x.func.value] if isinstance(x.func, ast.Attribute) else []
            more += [*x.args, *(w.value for w in x.keywords)] if called in THROUGH else []
        elif isinstance(x, ast.Subscript) and (key := _key(x)):       # S["took"], not all of S
            k, more = marks.get(key) or marks.get(key.split("[")[0], ""), []
        elif isinstance(x, ast.Name):
            k = marks.get(x.id, "") or _timer(x, names) or max((v for n, v in marks.items() if n.startswith(x.id + "[")),
                                                               key=RANK.get, default="")
        elif isinstance(x, ast.Attribute):                # self.took; clock = time.perf_counter
            k = marks.get("." + x.attr, "") or _timer(x, names)
        if RANK[k] > RANK[best]:
            best = k
        todo.extend(ast.iter_child_nodes(x) if more is None else more)
    return best


def _key(x) -> str:
    """``S["took"]`` -> "S[took]" ("" = no such thing): one entry of a dictionary is not all of it."""
    return f"{x.value.id}[{x.slice.value}]" if (isinstance(x.value, ast.Name) and isinstance(x.slice, ast.Constant)
                                                and isinstance(x.slice.value, str)) else ""


def _targets(target):
    """The names a value goes to: a name, ``self.took`` as ".took", ``d["s"]`` as "d[s]"."""
    if isinstance(target, ast.Subscript) and (key := _key(target)):
        return [key]
    if isinstance(target, ast.Attribute):
        return ["." + target.attr]
    if isinstance(target, (ast.Subscript, ast.Starred)):
        return _targets(target.value)
    if isinstance(target, (ast.Tuple, ast.List)):
        return [n for e in target.elts for n in _targets(e)]
    return [target.id] if isinstance(target, ast.Name) else []


def _mark(walk: list, marks: dict, names: dict, rounds: int = 4) -> None:
    """Follow the timed values through assignments, lists, ``with`` and what the file's own functions return. ``walk``: the
    nodes of one function."""
    nodes = [x for x in walk if isinstance(x, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.NamedExpr, ast.For, ast.comprehension,
                                                         ast.withitem, ast.Call, *FUNC))]

    def put(where, k):
        for n in where if k else ():
            if RANK[k] > RANK[marks.get(n, "")]:
                marks[n] = k
    for _ in range(rounds):                               # a name used before the line that sets it (a loop, a helper)
        had = dict(marks)
        for x in nodes:
            if isinstance(x, ast.Assign) and isinstance(x.value, ast.Dict) and isinstance(x.targets[0], ast.Name):
                for n, v in zip(x.value.keys, x.value.values):
                    if isinstance(n, ast.Constant):
                        put([f"{x.targets[0].id}[{n.value}]"], _kind(v, marks, names))
            elif isinstance(x, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.NamedExpr)) and x.value is not None:
                put([n for t in (x.targets if isinstance(x, ast.Assign) else [x.target]) for n in _targets(t)],
                    _kind(x.value, marks, names))
            elif isinstance(x, (ast.For, ast.comprehension)):
                put(_targets(x.target), _kind(x.iter, marks, names))
            elif isinstance(x, ast.withitem) and x.optional_vars is not None:
                put(_targets(x.optional_vars), _kind(x.context_expr, marks, names))
            elif isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr in ("append", "extend"):
                at = x.func.value                         # d.append(took), d.setdefault("a", []).append(took)
                while isinstance(at, ast.Call) and isinstance(at.func, ast.Attribute):
                    at = at.func.value
                put(_targets(at), max((_kind(a, marks, names) for a in x.args), key=RANK.get, default=""))
            elif isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr == "update":
                for w in x.keywords if isinstance(x.func.value, ast.Name) else ():      # NUMBERS.update(took_s=…)
                    put([f"{x.func.value.id}[{w.arg}]"], _kind(w.value, marks, names))
            elif isinstance(x, FUNC) and not x.name.startswith("test"):
                got = [_kind(r.value, marks, names) for r in ast.walk(x) if isinstance(r, (ast.Return, ast.Yield)) and r.value is not None]
                put([x.name], max(got, key=RANK.get, default=""))
        if marks == had:
            return


def _fails(body) -> bool:
    """Does this branch end the test: raise …, pytest.fail(…)?"""
    return any(isinstance(y, ast.Raise) or isinstance(y, ast.Call) and isinstance(y.func, ast.Attribute) and y.func.attr == "fail"
               for x in body for y in ast.walk(x))


def limits(text: str) -> list[tuple[str, int, str, str]]:
    """[(function, line, kind, the comparison)] of every speed limit in a test's source."""
    if not WORDS.search(text):
        return []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    names = _imports(tree)
    out, shared = [], {}                                  # shared: helpers, fixtures, self.x and globals of the file

    def outer(node):                                      # functions and methods, not those inside another function
        for x in ast.iter_child_nodes(node):
            if isinstance(x, FUNC):
                yield x
            elif isinstance(x, ast.ClassDef):
                yield from outer(x)
    fns = list(outer(tree))
    globals_ = {n for x in tree.body if isinstance(x, (ast.Assign, ast.AnnAssign))
                for t in (x.targets if isinstance(x, ast.Assign) else [x.target]) for n in _targets(t)}
    lines, walks = text.split("\n"), {}
    words = {id(fn): "\n".join(lines[fn.lineno - 1:fn.end_lineno]) for fn in fns}

    def timed(fn) -> bool:                                # can it hold a timed value at all? Then its nodes are listed, once
        w = words[id(fn)]
        if not (any(n in w for n in timers) or any(k.split("[")[0].strip(".") in w for k in shared)):
            return False
        walks.setdefault(id(fn), list(ast.walk(fn)))
        return True
    timers = {*names, "steady"}
    for _ in range(3):                                    # a helper of a helper
        had = dict(shared)
        for fn in filter(timed, fns):
            own = {k: v for k, v in shared.items() if k not in {a.arg for a in fn.args.args}}
            _mark(walks[id(fn)], own, names)
            shared.update({k: v for k, v in own.items() if k.split("[")[0] in globals_ or k.startswith(".") or
                           k == fn.name and not k.startswith("test")})
        if shared == had:
            break
    for fn in filter(timed, fns):
        walk = walks[id(fn)]
        fixtures = {a.arg for a in fn.args.args}
        marks = {k: v for k, v in shared.items() if k not in fixtures or k in {f.name for f in fns}}
        _mark(walk, marks, names)
        if not marks and not any(_timer(x, names) for x in walk if isinstance(x, (ast.Attribute, ast.Name))):
            continue
        found, kept = [], {}                              # kept: fast = took < 2
        for x in walk:
            if isinstance(x, ast.Assign) and isinstance(x.value, (ast.Compare, ast.BoolOp, ast.UnaryOp)):
                kept.update({n: x.value for t in x.targets for n in _targets(t)})
        for x in walk:
            tests = []
            if isinstance(x, ast.Assert):
                tests = [x.test]
            elif isinstance(x, ast.If) and (_fails(x.body) or _fails(x.orelse)):
                tests = [x.test]
            elif isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id in CHECKS:
                tests = x.args[1:2]
            elif isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr in ASSERTS and len(x.args) > 1:
                found.append((x, max((_kind(a, marks, names) for a in x.args[:2]), key=RANK.get)))
            tests += [kept[y.id] for t in tests for y in ast.walk(t) if isinstance(y, ast.Name) and y.id in kept]
            found += [(c, max((_kind(a, marks, names) for a in (c.left, *c.comparators)), key=RANK.get)) for t in tests
                      for c in ast.walk(t) if isinstance(c, ast.Compare) and any(isinstance(o, ORDER) for o in c.ops)]
        for c, k in found:
            said = " ".join(ast.unparse(c).split()) if k else ""
            if k and "mtime" not in said:                 # the age of a file is no speed
                out.append((fn.name, c.lineno, k, said))
    return sorted(set(out), key=lambda r: r[1])


@functools.lru_cache(maxsize=None)
def _by_the_clock(path: str, _mtime: int) -> bool:
    with open(path, encoding="utf-8") as fh:
        return any(k in ("clock", "cpu") for _, _, k, _ in limits(fh.read()))


def by_the_clock(path: str) -> bool:
    """Has this test file a limit that a slow or a busy machine can break?"""
    return _by_the_clock(path, os.stat(path).st_mtime_ns)


def main(argv=None) -> int:
    only = "--clock" in (sys.argv[1:] if argv is None else argv)
    print("| Test | How | The limit |\n| --- | --- | --- |")
    n = 0
    for f in sorted(glob.glob(os.path.join(ROOT, "tests", "test_*.py")) + glob.glob(os.path.join(ROOT, "tools", "ui_test_*.py"))):
        with open(f, encoding="utf-8") as fh:
            for name, line, kind, words in limits(fh.read()):
                if only and kind not in ("clock", "cpu"):
                    continue
                n += 1
                print(f"| {os.path.relpath(f, ROOT)}:{line} {name} | {kind} | `{words[:110].replace('|', '/')}` |")
    print(f"\n{n} speed limits")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
