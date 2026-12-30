"""Which tests hold a speed limit, and how it is measured (task 1022).

    python3 tools/ci_timed.py              # every one in the suite and the real-app tests, a Markdown table
    python3 tools/ci_timed.py --clock      # only those that read the clock: red when the machine is slow

A value read from a timer (``time.perf_counter()``, ``steady.since(…)`` …), also through names and the file's own helpers,
that is compared with ``<`` or ``>`` in an ``assert`` or a ``check(…)`` is a speed limit. ``kind``:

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
CLOCK = {"perf_counter", "perf_counter_ns", "monotonic", "time", "timeit"}
CPU = {"process_time", "thread_time"}
WORDS = re.compile(r"\btime(?:it)?\.\w|perf_counter|monotonic|process_time|thread_time|\bsteady\.")
STEADY = {"best", "since", "scaled", "Clock", "start", "timed", "own_cpu", "yard"}
RANK = {"clock": 3, "cpu": 2, "steady": 1, "count": 1, "": 0}


def _call_kind(call: ast.Call) -> str:
    f = call.func
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
        if f.value.id.strip("_") in ("time", "timeit"):
            return "cpu" if f.attr in CPU else "clock" if f.attr in CLOCK else ""
        if f.value.id == "steady":
            return "count" if f.attr == "steps" else "steady" if f.attr in STEADY else ""
    if isinstance(f, ast.Name):
        return "cpu" if f.id in CPU else "clock" if f.id in (CLOCK | {"clock"}) - {"time", "timeit"} else ""
    return ""


def _kind(node, marks: dict) -> str:
    """How the value of ``node`` was timed, "" when it was not. The yardstick outranks a timer inside its own call."""
    best = ""
    todo = [node]
    while todo:
        x = todo.pop()
        k = ""
        if isinstance(x, ast.Call):
            k = _call_kind(x)
            if k in ("steady", "count"):
                best = best or k
                continue                                  # steady.best(lambda: …), steady.start(time.thread_time)
            if not k and isinstance(x.func, ast.Name):
                k = marks.get(x.func.id, "")
        elif isinstance(x, ast.Name):
            k = marks.get(x.id, "")
        if RANK[k] > RANK[best]:
            best = k
        todo.extend(ast.iter_child_nodes(x))
    return best


def _names(target):
    return [y.id for y in ast.walk(target) if isinstance(y, ast.Name)]


def _mark(tree, marks: dict) -> None:
    """Follow the timed values through assignments, lists, ``with`` and what the file's own functions return."""
    nodes = [x for x in ast.walk(tree) if isinstance(x, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.For, ast.comprehension,
                                                         ast.withitem, ast.Call, ast.FunctionDef))]
    for _ in range(4):                                    # a name used before the line that sets it (a loop, a helper)
        had = dict(marks)
        for x in nodes:
            if isinstance(x, (ast.Assign, ast.AugAssign, ast.AnnAssign)) and x.value is not None:
                k = _kind(x.value, marks)
                for n in [n for t in (x.targets if isinstance(x, ast.Assign) else [x.target]) for n in _names(t)] if k else ():
                    marks[n] = k if RANK[k] > RANK[marks.get(n, "")] else marks[n]
            elif isinstance(x, (ast.For, ast.comprehension)) and (k := _kind(x.iter, marks)):
                marks.update({n: k for n in _names(x.target)})
            elif isinstance(x, ast.withitem) and isinstance(x.optional_vars, ast.Name) and (k := _kind(x.context_expr, marks)):
                marks[x.optional_vars.id] = k
            elif (isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr in ("append", "extend")
                  and isinstance(x.func.value, ast.Name) and (k := _kind(x, marks))):
                marks[x.func.value.id] = k
            elif isinstance(x, ast.FunctionDef) and not x.name.startswith("test"):
                got = [_kind(r.value, marks) for r in ast.walk(x) if isinstance(r, (ast.Return, ast.Yield)) and r.value is not None]
                if k := max(got, key=RANK.get, default=""):
                    marks[x.name] = k
        if marks == had:
            return


def limits(text: str) -> list[tuple[str, int, str, str]]:
    """[(function, line, kind, the comparison)] of every speed limit in a test's source."""
    if not WORDS.search(text):
        return []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    lines = text.split("\n")                             # ast.get_source_segment splits the whole text at every call

    def words_of(fn) -> str:
        return "\n".join(lines[fn.lineno - 1:fn.end_lineno])
    out = []
    top = {}
    for x in tree.body:                                   # helpers and constants of the file, before its tests
        if (isinstance(x, ast.FunctionDef) and not x.name.startswith("test")
                and WORDS.search(words_of(x))):
            own: dict = {}
            _mark(x, own)
            got = [_kind(r.value, own) for r in ast.walk(x) if isinstance(r, (ast.Return, ast.Yield)) and r.value is not None]
            if k := max(got, key=RANK.get, default=""):
                top[x.name] = k
    for fn in [x for x in ast.walk(tree) if isinstance(x, ast.FunctionDef)]:
        words = words_of(fn)
        if not WORDS.search(words) and not any(k in words for k in top):
            continue
        marks = dict(top)
        _mark(fn, marks)
        for x in ast.walk(fn):
            tests = [x.test] if isinstance(x, ast.Assert) else x.args[1:2] if (
                isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id in ("check", "_check", "ok")) else []
            for c in [c for t in tests for c in ast.walk(t) if isinstance(c, ast.Compare)]:
                if any(isinstance(o, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for o in c.ops) and (k := _kind(c, marks)):
                    out.append((fn.name, c.lineno, k, " ".join((ast.get_source_segment(text, c) or "").split())))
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
