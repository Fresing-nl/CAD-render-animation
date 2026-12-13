"""The test tour's files read without importing them (task 0585d3; the tour itself needs Blender).

The tour is ``blender/tour.py`` (the framework) and one file per set in ``blender/tour_sets/<set>.py``: its
``@tour_set(...)`` build and its ``stop(...)`` calls. ``tour.py`` puts the sets and the stops in their ``order=`` once
every file is read; the readers here give the same order: by ``order=`` (none = last), then file by file in name
order (``tour.py`` first), then as written. Used by the CI planner, the PC check's line list, the precheck, the
function list's check, the assets registry and ``tools/tour_versions.py``.
"""

from __future__ import annotations

import ast
import os

TOUR = "tour.py"
SETS_DIR = "tour_sets"


def blender_dir(path: str = "") -> str:
    """The folder that holds ``tour.py``: ``path`` is that folder, ``tour.py`` itself, or '' for this package's."""
    if not path:
        return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "blender")
    return os.path.dirname(path) if path.endswith(".py") else path


def paths(path: str = "") -> list[str]:
    """``tour.py`` and every set file, in the order the tour reads them (files that are missing are left out)."""
    d = blender_dir(path)
    out = [os.path.join(d, TOUR)] if os.path.isfile(os.path.join(d, TOUR)) else []
    sd = os.path.join(d, SETS_DIR)
    if os.path.isdir(sd):
        out += [os.path.join(sd, f) for f in sorted(os.listdir(sd)) if f.endswith(".py") and not f.startswith("_")]
    return out


def sources(path: str = "") -> list[tuple[str, str]]:
    """[(file name relative to the blender folder, its text)] in reading order."""
    d = blender_dir(path)
    out = []
    for p in paths(d):
        with open(p, encoding="utf-8") as fh:
            out.append((os.path.relpath(p, d).replace(os.sep, "/"), fh.read()))
    return out


def _str(node, names: dict):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        return names.get(node.id)
    return None


def _num(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    return None


def _key(item: dict) -> tuple:
    return (item["order"] is None, item["order"] or 0.0, item["file_index"], item["position"])


def read(srcs) -> dict:
    """Everything in the tour's files: ``srcs`` = [(name, text)] (``sources()``) or one text (a single ``tour.py``).

    {"names": {module-level name: its text}, "funcs": {name: (FunctionDef, file name, text)},
     "sets": [{"id", "title", "models", "added", "changed", "order", "build", "deco", "file", "src"}],
     "stops": [{"id", "set", "since", "changed", "order", "call", "file", "src"}]} – sets and stops in tour order."""
    if isinstance(srcs, str):
        srcs = [(TOUR, srcs)]
    trees = [(name, src, ast.parse(src)) for name, src in srcs]
    names: dict = {}
    for _n, _s, tree in trees:
        for node in tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                    and isinstance(node.value.value, str):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        names[t.id] = node.value.value
    funcs, sets, stops = {}, [], []
    for fi, (fname, src, tree) in enumerate(trees):
        for pos, node in enumerate(tree.body):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs[node.name] = (node, fname, src)
                for d in node.decorator_list:
                    if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "tour_set" and d.args:
                        sid = _str(d.args[0], names)
                        if sid is None:
                            continue
                        kw = {k.arg: k.value for k in d.keywords if k.arg}
                        sets.append({"id": sid, "title": _str(d.args[1], names) if len(d.args) > 1 else "",
                                     "models": [m for m in (_str(a, names) for a in d.args[2:]) if m],
                                     "added": _str(kw.get("added"), names) or "",
                                     "changed": _str(kw.get("changed"), names) or "",
                                     "order": _num(kw.get("order")), "build": node, "deco": d, "file": fname,
                                     "src": src, "file_index": fi, "position": pos})
            call = node.value if isinstance(node, ast.Expr) else None
            if isinstance(call, ast.Call) and getattr(call.func, "id", "") == "stop" and call.args:
                st = _str(call.args[0], names)
                if st is None:
                    continue
                kw = {k.arg: k.value for k in call.keywords if k.arg}
                a = call.args[2] if len(call.args) > 2 else kw.get("set")
                stops.append({"id": st, "set": _str(a, names) or "", "since": _str(kw.get("since"), names) or "",
                              "changed": _str(kw.get("changed"), names) or "", "order": _num(kw.get("order")),
                              "call": call, "file": fname, "src": src, "file_index": fi, "position": pos})
    return {"names": names, "funcs": funcs, "sets": sorted(sets, key=_key), "stops": sorted(stops, key=_key)}


def stops(path: str = "") -> list[tuple[str, str]]:
    """[(stop id, its set id)] in tour order."""
    return [(s["id"], s["set"]) for s in read(sources(path))["stops"]]


def sets(path: str = "") -> list[str]:
    """The set ids in tour order."""
    return [s["id"] for s in read(sources(path))["sets"]]
