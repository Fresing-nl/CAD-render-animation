"""The examples of ``tasks/0905/TRAIN-API.md`` are real: each is read out of the note, put on the shelf, drawn at every level and used in a train
(task 0905a)."""
from __future__ import annotations

import importlib
import os
import re
import types

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                       # noqa: E402
from fresing_render.core.vehicles import consist as C, modular, spec, train_frame as F        # noqa: E402

NOTE = os.path.join(os.path.dirname(__file__), "..", "tasks", "0905", "TRAIN-API.md")
TEXT = open(NOTE, encoding="utf-8").read()
EXAMPLES = re.findall(r"```python\n# trains/(\w+)\.py\n(.*?)```", TEXT, re.S)
# (role, id) -> a vehicle that has it
USED = {("body", "shed"): ("container_60", {"body": "shed"}), ("head", "nose"): ("diesel_two_cabs", {"head": "nose"}), ("end", "hook"): ("open", {"front": "hook"}),
        ("gear", "short_goods"): ("open", {"gear": "short_goods"}), ("thing", "horn"): ("diesel_two_cabs", {"roof": ("horn",)}), ("load", "crates"): ("flat_stakes", {"loads": ("crates", ["crates", {"tonnes": 9}])})}


def modules_of(n):
    name, code = EXAMPLES[n]
    mod = types.ModuleType(f"fresing_render.core.vehicles.trains.note_{name}")
    mod.__package__ = "fresing_render.core.vehicles.trains"
    importlib.import_module(mod.__package__)
    exec(compile(code, name, "exec"), mod.__dict__)
    return mod.MODULES if hasattr(mod, "MODULES") else (mod.MODULE,)


def test_one_example_of_each_role():
    assert {m.role for n in range(len(EXAMPLES)) for m in modules_of(n)} == {"body", "head", "end", "gear", "thing", "load", "start", "unit"}


@pytest.mark.parametrize("n", range(len(EXAMPLES)))
def test_the_example_works(n):
    mods = modules_of(n)
    for m in mods:
        F.add(m)
    designs = [d for d in F.designs() if d.id == "rail_example_open"]
    for d in designs:
        spec.register_design(d)
    try:
        for m in mods:
            if m.role == "start":
                assert abs(F.FRAME.layout(C.vehicle(m.id)).tare - m.tare) < .05
            elif m.role == "unit":
                assert [C.Row(C.new(("unit", m.id, {"face": f}))).faults() for f in ("same", "back")] == [[], []]
            else:
                start, own = USED[m.role, m.id]
                sp = V.new(F.module("start", start).kind, design="rail_" + start, **own)
                assert V.problems(sp) == []
                mine = [p for p in F.FRAME.layout(sp).pieces() if p.module is m]
                assert mine
                for level, most in zip(("close", "near", "light"), F.BUDGET[mine[0].kind]):
                    assert 0 < sum(len(q.T) for q in modular.model_of(mine[0], level, False, F.BUDGET).parts) <= most
    finally:
        for m in mods:
            F.drop(m.role, m.id)
        for d in designs:
            spec._DESIGNS.pop(d.id, None) if hasattr(spec, "_DESIGNS") else None


def test_the_train_example_runs():
    code = next(c for c in re.findall(r"```python\n(.*?)```", TEXT, re.S) if "C.new(" in c)
    space = {}
    exec(code, space)
    assert space["row"].faults() == [] and C.read(space["text"]) == space["t"] and len(space["row"].cars) == 17


def test_the_table_of_limits_is_the_code_s():
    for kind in set(F.BUDGET) - {"whole"}:
        row = next(r for r in TEXT.splitlines() if r.startswith(f"| {kind} |") and r[-3:].strip(" |").isdigit())
        assert [int(c.replace(",", "")) for c in row.split("|")[2:6]] == [*F.BUDGET[kind], F.FAR[kind]]
    assert f"The whole vehicle {' · '.join(f'{n:,}' for n in F.BUDGET['whole'])} · 300" in TEXT


def test_the_words_of_the_couplings_are_the_code_s():
    said = re.search(r"In use: (.*?)\.\n", TEXT).group(1)
    assert set(re.findall(r"`(\w+)`", said)) == {j for m in F.modules("end") for j in m.joins}


def test_what_the_note_names_is_there():
    row = C.Row(C.new("electric", "open"))
    for name in re.findall(r"`row\.(\w+)", TEXT):
        assert hasattr(row, name), name
    for name in re.findall(r"`lay\.(\w+)", TEXT):
        assert hasattr(row.cars[0].lay, name), name
