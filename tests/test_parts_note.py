"""The examples of ``tasks/0903/PARTS-API.md`` are real (task 0903a): the type with its slots, the bumper that brings its lamps, the camera on the door."""
from __future__ import annotations

import importlib
import os
import re
import types

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                          # noqa: E402
from fresing_render.core.vehicles import modular, slots as SL, spec as S, truck_frame as F   # noqa: E402

NOTE = os.path.join(os.path.dirname(__file__), "..", "tasks", "0903", "PARTS-API.md")
TEXT = open(NOTE, encoding="utf-8").read()
EXAMPLES = re.findall(r"```python\n# (\w+)/(\w+)\.py\n(.*?)```", TEXT, re.S)


@pytest.fixture(scope="module")
def note():
    """The type and the parts of the note on the shelf."""
    got = []
    for folder, name, code in EXAMPLES:
        mod = types.ModuleType(f"fresing_render.core.vehicles.{'cab_parts' if folder == 'cab_parts' else 'cabs_first'}.{name}")
        mod.__package__ = mod.__name__.rpartition(".")[0]
        importlib.import_module(mod.__package__)
        exec(compile(code, name, "exec"), mod.__dict__)
        got.append(F.add(mod.MODULE))
    before = dict(S._DESIGNS) if hasattr(S, "_DESIGNS") else None
    for d in F.designs():
        if d.id == "truck_note_cab":
            S.register_design(d)
    yield {m.id: m for m in got}
    for m in got:
        F.drop(m.role, m.id)
    if before is not None:
        S._DESIGNS.clear(), S._DESIGNS.update(before)


def truck(**kw):
    sp = V.new("truck", design="truck_note_cab")
    return V.change(sp, **kw) if kw else sp


def model(sp, level="near", split=False):
    return modular.joined(F.FRAME.layout(sp).pieces(), F.FRAME.layout(sp).axle_list(), level, split, F.BUDGET)


def test_the_examples_are_right(note):
    assert set(note) == {"note_cab", "note_bumper", "note_round", "note_camera"}
    lay = F.FRAME.layout(truck())
    for split in (False, True):
        assert SL.check_type(note["note_cab"], lay.cab_values().at("near", split), F.modules("part")) == []
    for kw in ({"bumper": "note_bumper"}, {"mirrors": "note_camera"}):
        for f in F.FRAME.layout(truck(**kw)).parts:
            assert SL.check_part(f.part, f.slot, f.v, F.BUDGET) == [], f.part.id


def test_a_bumper_brings_its_lamps_and_moves_the_mount(note):
    a, b = truck(), truck(bumper="note_bumper")
    names = lambda sp: [p.name for p in model(sp).lamps]                                        # noqa: E731
    assert sorted(names(a)) == sorted(names(b))                                                 # its own are gone, the round ones are there
    assert "HEAD LAMP PLATE" in {p.name for p in model(b).parts} and "HEAD LAMP PLATE" not in {p.name for p in model(a).parts}
    la, lb = F.FRAME.layout(a), F.FRAME.layout(b)
    assert lb.seam.mounts["bumper"].at == (1.63, 0.0, .75) and la.seam.mounts["bumper"].at == (1.55, 0, .80)
    assert lb.size().front == pytest.approx(la.size().front + .08) and lb.empty == pytest.approx(la.empty + .06)
    assert "bumper_colour" in {f.id for f in V.fields(b)} - {f.id for f in V.fields(a)}
    c, said = V.change_said(b, bumper_colour="black", front=["bull_bar"])
    bar = next(p for p in F.FRAME.layout(c).pieces() if p.module.id == "bull_bar")
    assert said == [] and bar.at[0] == pytest.approx(1.63)
    assert V.why_not(a, "headlamps", "note_round") == "Round lamps: made for another shape of opening than this one"


def test_a_camera_opens_with_its_door(note):
    shut, wide = (model(truck(mirrors="note_camera", doors=d)) for d in ("closed", "driver"))
    at = lambda m, s: np.concatenate([p.V for p in m.parts if p.name == "CAMERA" and p.V[:, 1].mean() * s > 0]).mean(0)      # noqa: E731
    assert np.allclose(at(shut, 1) * [1, -1, 1], at(shut, -1), atol=1e-3)
    assert np.linalg.norm(at(shut, 1) - at(wide, 1)) > .3 and np.allclose(at(shut, -1), at(wide, -1))
    m = model(truck(mirrors="note_camera"), split=True)
    assert {p.node for p in m.parts if p.name.startswith("CAMERA")} == {"door_fl", "door_fr"}


def test_the_tables_are_the_code_s():
    assert {i for r in re.findall(r"^\| ((?:`\w+`(?:, )?)+) \|", TEXT, re.M) for i in re.findall(r"`(\w+)`", r)} >= set(SL.SLOTS)
    assert "12,000 close-up · 1,800 normal · 240 traffic" in TEXT and SL.LIMIT[:3] == (12000, 1800, 240)
