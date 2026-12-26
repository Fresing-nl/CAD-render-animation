"""Looks, facts and families found by their files (task 0915): a new vehicle task changes no shared line. No Blender window."""
from __future__ import annotations

import types

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                 # noqa: E402
from fresing_render.core.vehicles import bake, looks, modular, train_space, truck_frame as F, truck_space                 # noqa: E402
from fresing_render.core.vehicles.modular import Fact                 # noqa: E402


@pytest.fixture
def looks_back():
    kept = dict(looks.PLAIN), dict(looks.GLASS), dict(looks.GRAIN), dict(looks.OWN), looks.UNDER, dict(looks.FROM)
    yield
    for d, was in zip((looks.PLAIN, looks.GLASS, looks.GRAIN, looks.OWN), kept[:4]):
        d.clear(), d.update(was)
    looks.UNDER = kept[4]
    looks.FROM.clear(), looks.FROM.update(kept[5])


def test_every_look_says_five_numbers_and_stands_once():
    assert {"base", "chassis", "loads", "machines", "trailers", "vans"} <= set(looks.files())
    assert len(set(looks.KEYS)) == len(looks.KEYS) and {"body", "plate", "tarp", "glass", "black", "mark_blue", "van_trim", "sand", "brick"} <= set(looks.KEYS)
    for k, (colour, *rest) in looks.PLAIN.items():
        assert len(colour) == 3 and len(rest) == 4 and all(0 <= c <= 1 for c in colour), k
    assert set(looks.GRAIN) | set(looks.OWN) | set(looks.UNDER) - {"rubber"} <= set(looks.PLAIN)


def test_a_new_look_is_a_file(looks_back):
    looks.take("slate", types.SimpleNamespace(LOOKS={"slate": ((.1, .1, .12), .6, 0, 0, 0)}, GRAIN={"slate": (30.0, .5, .01, 2.0)}, UNDER=("slate",)))
    assert looks.row("slate") == (((.1, .1, .12), .6, 0, 0, 0), (30.0, .5, .01, 2.0), None, True)
    looks.take("again", types.SimpleNamespace(LOOKS={"sand": looks.PLAIN["sand"]}))                     # the same numbers: no harm
    with pytest.raises(ValueError, match=r"'sand' stands in looks/other\.py and in looks/loads\.py"):
        looks.take("other", types.SimpleNamespace(LOOKS={"sand": ((.4, .3, .2), .9, 0, 0, 0)}))
    with pytest.raises(ValueError, match="'body'"):
        looks.take("other", types.SimpleNamespace(LOOKS={"body": ((.4, .3, .2), .9, 0, 0, 0)}))


def test_a_kept_shape_knows_its_looks_by_name(tmp_path, monkeypatch):
    path = str(tmp_path / "a.npz")
    mat = np.array([looks.KEYS.index(k) for k in ("black", "sand", "body")], "i2")
    bake.save(path, {"meta": {"size": 1}, "near": {"mat": mat}})
    assert bake.load(path)["near"]["mat"].tolist() == mat.tolist() and bake.load(path)["meta"] == {"size": 1}
    monkeypatch.setattr(looks, "KEYS", ("sand", "slate", *(k for k in looks.KEYS if k != "sand")))      # the next version: one more, another order
    assert [looks.KEYS[i] for i in bake.load(path)["near"]["mat"]] == ["black", "sand", "body"]
    monkeypatch.setattr(looks, "KEYS", ("black", "body"))                                               # an older one: it does not know it
    assert bake.load(path) is None


def test_a_new_fact_is_a_line_in_a_file():
    assert {"floor", "rear_open", "crane_at"} <= set(F.SHELF.said) and F.FACTS["floor"] == F.SHELF.said["floor"].what
    lay = F.FRAME.layout(V.new("truck", body="drop_side"))
    m = F.Thing("found_probe", "Probe", asks=("floor", "metres_free", "not_yet"))
    F.SHELF.say("metres_free", Fact("the bed less a metre", lambda q: q.bed - 1, 5.0))
    F.SHELF.say("not_yet", Fact("something the layout does not know", lambda q: q.nothing_of_the_kind, 0))
    try:
        got = modular.values(m, {}, lay.facts())
        assert got.floor == modular.plain_number(lay.floor_at) and got.metres_free == pytest.approx(lay.bed - 1)
        with pytest.raises(AttributeError):
            got.not_yet
        assert modular.values(m, {}, lay.facts(floor=.5)).floor == .5                                    # what the layout says itself goes first
        with pytest.raises(ValueError, match="there already"):
            F.SHELF.say("frame_z", Fact("again", lambda q: 0))
    finally:
        for n in ("metres_free", "not_yet"):
            F.SHELF.facts.pop(n), F.SHELF.said.pop(n)


def test_every_fact_said_in_a_file_is_known_of_a_finished_vehicle():
    for name in V.found("SHELF"):
        frame = getattr(V, name)
        said = frame.SHELF.said
        assert all(f.what and callable(f.how) for f in said.values())
        for d in frame.designs()[:1] if said and hasattr(frame, "designs") else ():
            lay = d.frame.layout(V.new(d.kind, design=d.id))
            for n, f in said.items():
                assert modular._known(n, {"@": (frame.SHELF, lay)}), (name, n)


def test_the_families_are_found_and_one_of_every_design_is_all_right():
    """What git cannot tell after a merge: that every kind still can be made (0915: no bus could)."""
    assert set(V.found("SHELF")) >= {"bus_frame", "machine_frame", "trailer_frame", "train_frame", "truck_frame", "van_frame"}
    assert truck_space.Layout is type(F.FRAME.layout(V.new("truck")))
    for k in V.kinds():
        for d in V.designs_of(k.id, offered=False):
            if d.frame is not None:
                sp = V.new(k.id, design=d.id)
                assert V.problems(sp) == [], d.id
                assert d.size(sp).length > 1 and d.frame.layout(sp).pieces(), d.id
                assert .3 < train_space.weight_of(sp) < 900, d.id                                       # (a wagon carries any of them)
