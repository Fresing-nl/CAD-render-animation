"""The examples of ``tasks/0890/SHIP-API.md`` are real: each is read out of the note, put on the shelf, set on a ship and drawn at every level (task 0890a)."""
from __future__ import annotations

import os
import re
import types

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import boats as B                          # noqa: E402
from fresing_render.core.boats import ship_frame as F, spec as SP     # noqa: E402
from fresing_render.core.vehicles import kit                         # noqa: E402

TEXT = open(os.path.join(os.path.dirname(__file__), "..", "tasks", "0890", "SHIP-API.md"), encoding="utf-8").read()
EXAMPLES = {name: (folder, code) for folder, name, code in re.findall(r"```python\n# (\w+)/(\w+)\.py\n(.*?)```", TEXT, re.S)}


def _load(name):
    folder, code = EXAMPLES[name]
    mod = types.ModuleType(f"fresing_render.core.boats.{folder}.{name}")
    mod.__package__ = f"fresing_render.core.boats.{folder}"
    exec(compile(code, name, "exec"), mod.__dict__)
    return mod


def _drawn(sp, ids):
    """Every level of the ship, its new modules inside their rooms and their limits."""
    L = F.FRAME.layout(sp)
    assert [c.text for c in L.clashes] == [] and B.problems(sp) == []
    assert set(ids) <= {p.module.id for p in L.pieces()}
    for p in L.pieces():
        if p.module.id not in ids:
            continue
        count = [kit.triangles(F.model_of(p, level).parts) for level in F.LEVELS[:3]]
        assert count[0] >= count[1] >= count[2] > 0
        assert all(n <= most for n, most in zip(count, F.BUDGET[p.kind])), (p.module.id, count)
    for level, most in (("light", 8000), ("far", 400)):
        assert kit.triangles(F.make(sp, level).parts) <= most


def test_one_example_of_each():
    assert list(EXAMPLES) == ["note_house", "note_thing", "note_boat", "note_ship"]


@pytest.mark.parametrize("name", ["note_house", "note_thing"])
def test_a_module_on_a_big_ship(name):
    m = _load(name).MODULE
    F.add(m)
    try:
        sp = B.new("cargo", design="general_cargo")
        sp = B.change(sp, house=m.id) if m.role == "house" else B.change(sp, load="none", stands=[m.id])
        _drawn(sp, [m.id])
    finally:
        F.drop(m.role, m.id)


def test_a_boat_by_its_lines():
    made = _load("note_boat").MODULES
    for m in made:
        F.add(m)
    try:
        for length in (13, 14.4, 17):
            sp = B.new("small", design="work_boat", length=length)
            sp, _said = B.change_said(sp, hull="note_boat", house="note_wheelhouse", cranes=[], ends=[], load="none", drive="screws", drive_count=1, beam=round(length / 2.9, 2))
            assert sp["hull"] == "note_boat" and sp["house"] == "note_wheelhouse"
            _drawn(sp, ["note_boat", "note_wheelhouse"])
    finally:
        for m in made:
            F.drop(m.role, m.id)


def test_a_type():
    d = _load("note_ship").DESIGN
    SP.register_design(d)
    try:
        for length in (70, 90, 130):
            _drawn(B.new("cargo", design=d.id, length=length), [])
        for seed in range(6):
            assert B.problems(B.random_spec(seed, {"design": (d.id,)})) == []
    finally:
        SP.unregister_design(d.id)
        F._TYPES.pop(d.id)


def test_the_table_of_limits_is_the_code_s():
    rows = {r.split("|")[1].strip(): r for r in TEXT.splitlines() if r.startswith("| ")}
    for kind, most in F.BUDGET.items():
        assert [int(c.replace(",", "")) for c in rows[kind].split("|")[2:5]] == list(most), kind


def test_every_unit_the_note_names_is_there():
    line = next(r for r in TEXT.splitlines() if "The ready ones:" in r)
    assert sorted(re.search(r"The ready ones: `([a-z_ ]+)`", line)[1].split()) == sorted(m.id for m in F.modules("unit"))
