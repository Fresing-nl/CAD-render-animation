"""The examples of ``tasks/0888/BUS-API.md`` are real: each is read out of the note, put on the shelf and drawn at every level (task 0888a)."""
from __future__ import annotations

import importlib
import os
import re
import types

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                       # noqa: E402
from fresing_render.core.vehicles import bus_frame as F, modular, spec as S      # noqa: E402

NOTE = os.path.join(os.path.dirname(__file__), "..", "tasks", "0888", "BUS-API.md")
TEXT = open(NOTE, encoding="utf-8").read()
EXAMPLES = re.findall(r"```python\n# (\w+)/(\w+)\.py\n(.*?)```", TEXT, re.S)


def modules_of(folder, name, code) -> tuple:
    mod = types.ModuleType(f"fresing_render.core.vehicles.{folder}.note_{name}")
    mod.__package__ = mod.__name__.rpartition(".")[0]
    importlib.import_module(mod.__package__)
    exec(compile(code, name, "exec"), mod.__dict__)
    return getattr(mod, "MODULES", None) or (mod.MODULE,)


def test_the_examples_make_a_bus():
    """All of them together: the type of the first with the parts of the others."""
    assert [e[:2] for e in EXAMPLES] == [("buses", "shuttle"), ("buses", "shuttle_parts"), ("bus_inside", "shuttle")]
    made = [m for e in EXAMPLES for m in modules_of(*e)]
    for m in made:
        F.add(m)
    d = next(d for d in F.designs() if d.id == "bus_shuttle")
    S.register_design(d)
    try:
        sp = V.new("bus", design="bus_shuttle", front="shuttle", window="shuttle", door="shuttle", seat="shell", power="fuel", on_roof=["heat_pump"])
        for step in ("l1", "l2", "l3"):
            q = V.change(sp, length=step)
            assert V.problems(q) == []
            ps = F.FRAME.layout(q).pieces()
            for m in made:
                assert m.role in ("bus", "power") or any(p.module is m for p in ps), m.id
            for p in {p.key: p for p in ps if p.module in made}.values():
                count = [sum(len(x.T) for x in modular.model_of(p, level, False, F.BUDGET).parts) for level in ("close", "near", "light")]
                assert count[0] >= count[1] >= count[2] > 0
                assert all(n <= most + 60 * 2 for n, most in zip(count, F.BUDGET[p.kind]))
    finally:
        S.unregister_design("bus_shuttle")
        for m in made:
            F.drop(m.role, m.id)


def test_the_last_example_runs():
    code = re.findall(r"## Asking a bus\n\n```python\n(.*?)```", TEXT, re.S)[0]
    exec(compile(code, "asking", "exec"), {})


def test_the_table_of_limits_is_the_code_s():
    for word, kind in (("| front |", "front"), ("| rear |", "rear"), ("| a bay |", "side"), ("| a door |", "door"), ("| two seats |", "seat"), ("| a thing |", "thing")):
        row = [r for r in TEXT.splitlines() if r.startswith(word)][-1]
        assert [int(c.replace(",", "")) for c in row.split("|")[2:6]] == [*F.BUDGET[kind], F.FAR[kind]], \
            f"'{kind}': the table in tasks/0888/BUS-API.md and BUDGET in core/vehicles/bus_frame.py differ; the note goes to main with its code"
