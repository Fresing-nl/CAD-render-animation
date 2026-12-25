"""The examples of ``tasks/0884/TRAILER-API.md`` are real: each is read out of the note, put on the shelf and drawn at every level (task 0884a)."""
from __future__ import annotations

import importlib
import os
import re
import types

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                       # noqa: E402
from fresing_render.core.vehicles import modular, spec, trailer_frame as F      # noqa: E402

NOTE = os.path.join(os.path.dirname(__file__), "..", "tasks", "0884", "TRAILER-API.md")
TEXT = open(NOTE, encoding="utf-8").read()
EXAMPLES = re.findall(r"```python\n# (\w+)/(\w+)\.py\n(.*?)```", TEXT, re.S)


def _run(folder, name, code):
    mod = types.ModuleType(f"fresing_render.core.vehicles.{folder}.note_{name}")
    mod.__package__ = mod.__name__.rpartition(".")[0]
    importlib.import_module(mod.__package__)
    exec(compile(code, name, "exec"), mod.__dict__)
    return mod


def _forget():
    for f in (F._options, F._things, F._one, F._several, F._own, F._of):
        f.cache_clear()
    F.FRAME.layout.cache_clear() if hasattr(F.FRAME.layout, "cache_clear") else None


def test_one_example_of_each():
    assert [e[0] for e in EXAMPLES] == ["trailer_bodies", "trailer_extras", "trailer_loads", "trailer_chassis", "designs"]


@pytest.mark.parametrize("n", range(4))
def test_the_example_works(n):
    m = _run(*EXAMPLES[n]).MODULE
    assert F.module(m.role, m.id) is None
    F.add(m)
    _forget()
    try:
        sp = V.new("semi_flat", design="semi_flat_long")
        sp = V.change(sp, **({"right": [m.id]} if m.role == "thing" else {m.role: m.id}))
        assert V.problems(sp) == []
        lay = F.FRAME.layout(sp)
        mine = [p for p in lay.pieces() if p.module is m]
        assert mine
        size = lay.size()
        for p in mine:
            count = [sum(len(q.T) for q in modular.model_of(p, level, False, F.BUDGET).parts) for level in ("close", "near", "light")]
            assert count[0] >= count[1] >= count[2] > 0
            P = np.concatenate([q.V for q in modular.placed(modular.model_of(p, "near", False, F.BUDGET), p).parts])
            assert P[:, 0].min() > size.rear - .02 and P[:, 0].max() < size.front + .02 and np.abs(P[:, 1]).max() < size.width / 2 + .02 and 0 < P[:, 2].min() and P[:, 2].max() < size.height + .02
    finally:
        F.drop(m.role, m.id)
        _forget()


def test_the_start_works():
    d = _run(*EXAMPLES[4]).DESIGN
    try:
        lay = F.FRAME.layout({"fmt": spec.FORMAT, "kind": d.kind, "design": d.id})
        assert not lay.clashes and lay.n == 2 and [p[0] for p in lay.places() if p[1] == "left"][0] == "tool_box"
    finally:
        F.STARTS.pop(d.id)


def test_the_table_of_limits_is_the_code_s():
    for kind in ("wheel", "axle", "frame", "front", "legs", "body", "load", "thing", "edge", "lamps"):
        row = next(r for r in TEXT.splitlines() if r.startswith(f"| {kind} | ") and r.count("|") == 6)
        assert [int(c.replace(",", "")) for c in row.split("|")[2:6]] == [*F.BUDGET[kind], F.FAR[kind]], kind


def test_what_the_note_says_there_is_is_there():
    sp = V.new("semi_flat", design="semi_flat_step")
    lay = F.FRAME.layout(sp)
    for name in re.findall(r"`lay\.(\w+)", TEXT):
        assert hasattr(lay, name), name
    assert set(re.findall(r"`(\w+)`", TEXT.partition("**Steering** (")[2].partition(": the names of")[0])) - {"steering", "steered"} == set(F.STEERING)
    assert lay.drive()["steering"]["lines"] == [1, 2]
