"""The examples of ``tasks/0891/MACHINE-API.md`` are real: read out of the note, put on the shelf together, drawn at every level and moved (task 0891a)."""
from __future__ import annotations

import importlib
import os
import re
import types

import pytest

bpy = pytest.importorskip("bpy")

import machine_hits as H                                                 # noqa: E402
from fresing_render.core import vehicles as V                           # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, modular, spec as SP      # noqa: E402

NOTE = os.path.join(os.path.dirname(__file__), "..", "tasks", "0891", "MACHINE-API.md")
TEXT = open(NOTE, encoding="utf-8").read()
EXAMPLES = re.findall(r"```python\n# (\w+)/(\w+)\.py\n(.*?)```", TEXT, re.S)


@pytest.fixture
def shelf(monkeypatch):
    mine = []
    for folder, name, code in EXAMPLES:
        mod = types.ModuleType(f"fresing_render.core.vehicles.{folder}.note_{name}")
        mod.__package__ = mod.__name__.rpartition(".")[0]
        importlib.import_module(mod.__package__)
        exec(compile(code, name, "exec"), mod.__dict__)
        mine += getattr(mod, "MODULES", None) or (mod.MODULE,)
    for m in mine:
        F.add(m)
    monkeypatch.setattr(SP, "_DESIGNS", {**SP._DESIGNS})
    SP._DESIGNS.update({d.id: d for d in F.designs() if d.id == "machine_yard_hauler"})
    yield {m.id: m for m in mine}
    for m in mine:
        F.drop(m.role, m.id)


def test_the_examples_make_a_machine_that_works(shelf):
    assert set(shelf) == {"strobe", "carpet_pole", "tilt_arm", "tilt_beam", "yard_hauler", "tipping_bin", "bin_frame", "bin_box"}
    sp = V.new("forklift", design="machine_yard_hauler", things=["strobe", "beacon"])
    assert V.problems(sp) == [] and F.FRAME.title(sp).startswith("Yard hauler, 3 t")
    for more in ({}, {"to_raise": 35.0}, {"to_raise": 62.0, "size": "5", "to_steer": 30.0}, {"arm_long": 2.6}):
        q = F.FRAME.layout(V.change(sp, **more))
        assert q.clashes == [] and H.hits(q) == []
    for p in (p for p in q.pieces() if p.module in shelf.values()):
        n = [sum(len(t.T) for t in modular.model_of(p, level, False, F.BUDGET).parts) for level in ("close", "near", "light")]
        assert n[0] >= n[1] >= n[2] > 0
    assert "at most 3 m" in F.FRAME.why_not(sp, "arm_long", 3.5)
    assert V.problems(F.starts("yard_hauler")["yard_3t"][1]) == []


def test_the_pole_goes_on_a_forklift_of_its_size(shelf):
    m = F.module("machine", "forklift")
    from dataclasses import replace
    F.drop("machine", "forklift")
    F.add(replace(m, has={**m.has, "tool": ("forks", "carpet_pole")}))
    try:
        sp = V.new("forklift", design="machine_forklift", size="3_5", tool="carpet_pole")
        assert F.FRAME.layout(sp).clashes == [] and H.hits(F.FRAME.layout(sp)) == []
        assert "made for machines up to 6 t" in F.FRAME.why_not(V.change(sp, tool="forks", size="16"), "tool", "carpet_pole")
    finally:
        F.drop("machine", "forklift")
        F.add(m)


def test_the_bin_tips_with_its_cylinder(shelf):
    from dataclasses import replace
    m = F.module("machine", "forklift")
    F.drop("machine", "forklift")
    F.add(replace(m, has={**m.has, "tool": ("forks", "tipping_bin")}))
    try:
        for size in ("2", "5"):
            for tip in (0.0, 25.0, 50.0):
                q = F.FRAME.layout(V.new("forklift", design="machine_forklift", size=size, tool="tipping_bin", to_tip_bin=tip, to_lift=1.0))
                assert q.clashes == [] and H.hits(q) == [] and q.state.value["bin"] == -tip
    finally:
        F.drop("machine", "forklift")
        F.add(m)


def test_the_table_of_limits_is_the_code_s():
    for word, kind in (("| body |", "body"), ("| cab |", "cab"), ("| weight |", "weight"), ("| tool |", "tool"), ("| drive |", "drive"), ("| arm (", "arm"), ("| wheel |", "wheel"), ("| leg (", "leg"), ("| cylinder (", "ram"), ("| chain, ", "line"), ("| axle |", "axle"), ("| thing |", "thing")):
        row = next(r for r in TEXT.splitlines() if r.startswith(word))
        assert [int(c.replace(",", "")) for c in row.split("|")[2:6]] == [*F.BUDGET[kind], F.FAR[kind]], word
