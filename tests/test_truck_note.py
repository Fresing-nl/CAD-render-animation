"""The examples of ``tasks/0883/TRUCK-API.md`` are real: each is read out of the note, put on the shelf and drawn at every level (task 0883a)."""
from __future__ import annotations

import importlib
import os
import re
import types

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                       # noqa: E402
from fresing_render.core.vehicles import modular, truck_frame as F   # noqa: E402

NOTE = os.path.join(os.path.dirname(__file__), "..", "tasks", "0883", "TRUCK-API.md")
TEXT = open(NOTE, encoding="utf-8").read()
EXAMPLES = re.findall(r"```python\n# (\w+)/(\w+)\.py\n(.*?)```", TEXT, re.S)


def test_one_example_of_each():
    assert [e[0] for e in EXAMPLES] == ["cabs", "chassis", "chassis", "bodies", "cranes"]


@pytest.mark.parametrize("n", range(len(EXAMPLES)))
def test_the_example_works(n):
    folder, name, code = EXAMPLES[n]
    mod = types.ModuleType(f"fresing_render.core.vehicles.{folder if folder != 'cabs' else 'chassis'}.note_{name}")
    mod.__package__ = mod.__name__.rpartition(".")[0]
    importlib.import_module(mod.__package__)
    exec(compile(code, name, "exec"), mod.__dict__)
    m = mod.MODULE
    old = F.module(m.role, m.id)
    F.drop(m.role, m.id) if old else None
    F.add(m)
    try:
        sp = V.new("truck", design="truck_long_round")
        if m.role in ("body", "crane", "axles"):
            sp = V.change(sp, body=m.id if m.role == "body" else "flat")
            sp = V.change(sp, **{m.role: m.id})
        elif m.role == "thing":
            sp = V.change(sp, left=[m.id])
        assert V.problems(sp) == []
        assert m.role == "axles" or any(p.module is m for p in F.FRAME.layout(sp).pieces())
        for p in F.FRAME.layout(sp).pieces():
            if p.module is m:
                count = [sum(len(q.T) for q in modular.model_of(p, level, False, F.BUDGET).parts) for level in ("close", "near", "light", "distant")]
                assert count[0] >= count[1] >= count[2] >= count[3] > 0
    finally:
        F.drop(m.role, m.id)
        F.add(old) if old else None


def test_the_table_of_limits_is_the_code_s():
    for word, kind in (("| cab |", "cab"), ("| body |", "body"), ("| crane |", "crane"), ("| a thing |", "thing")):
        row = next(r for r in TEXT.splitlines() if r.startswith(word))
        assert [int(c.replace(",", "")) for c in row.split("|")[2:7]] == [*F.BUDGET[kind], F.FAR[kind]]
