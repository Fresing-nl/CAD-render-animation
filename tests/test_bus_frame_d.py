"""Cut from test_bus_frame.py by task 0888b (pieces of at most 5 minutes): whole buses drawn – triangles, lamps and size of every type, every part in the
place it was given, and what moves on a node of its own."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import lamps as L, vehicles as V             # noqa: E402
from fresing_render.core.vehicles import assembly, bus_frame as F, bus_space as B, far, kit, modular  # noqa: E402
from bus_shapes import drawn_once, over  # noqa: E402,F401

SPLIT_FROM = "test_bus_frame"                                        # a lane run that picks that file picks this one too
TYPES = sorted(t.id for t in F.modules("bus"))


@pytest.fixture(scope="session")
def kept(tmp_path_factory) -> str:
    """Where the drawn shapes stay for all tests of this run: the same front is drawn once."""
    return str(tmp_path_factory.mktemp("shapes"))


def bus(t="city", **choices):
    sp = V.new("bus", design="bus_" + t)
    return V.change(sp, **choices) if choices else sp


def layout(sp) -> B.Layout:
    return F.FRAME.layout(sp)


@lru_cache(None)
def _span(key, level):
    m = modular.model_of(_PIECE[key], level, False, F.BUDGET)
    return np.array([np.min([p.V.min(0) for p in m.parts], 0), np.max([p.V.max(0) for p in m.parts], 0)]) if m.parts else None


_PIECE: dict = {}


def span(p, level="near"):
    _PIECE.setdefault(p.key, p)
    q = _span(p.key, level)
    if q is None:
        return None
    a = q * [*p.turn, 1] + p.at
    return a.min(0), a.max(0)


SMALL = [t for t in TYPES if not t.startswith(("double", "old"))]      # (the double-deckers and the old ones: test_bus_frame_f.py)


@pytest.mark.parametrize("t", SMALL)
def test_every_part_keeps_its_limit(t):
    assert over(t) == []


@pytest.mark.parametrize("t", SMALL)
def test_a_whole_bus_keeps_the_rules(t, kept):
    whole(t, kept)


def whole(t, kept):
    big = max(F.module("bus", t).steps, key=lambda s: (s.length <= 18.75, s.length))
    sp = bus(t, length=big.id)
    lay, size = layout(sp), V.design_of(sp).size(sp)
    large = lay.articulated or lay.level.upper
    ps = lay.pieces()
    assert sum(kit.triangles(modular.model_of(p, "close", False, F.BUDGET).parts) for p in {p.key: p for p in ps}.values()) < 160000
    w = assembly.put_together(ps, lay.axle_list(), lay.size(), F.BUDGET, F.FAR, kept)
    for level, most in (("near", 60000), ("light", 6000)):
        assert 0 < sum(len(w.shapes[r.shape].data[level]["T"]) for r in w.rows["body"] if level in w.shapes[r.shape].data) <= most
    assert len(w.far["V"]) // 3 + len(w.far["lamp_T"]) <= far.LIMIT and np.isfinite(w.far["V"]).all()
    lamps = w.lamps["body"]
    assert L.check(lamps) == [] and len({p.name for p in lamps}) == len(lamps)
    low = [p for p in lamps if not p.name.startswith(("stop_high", "turn_high"))]           # (R48 lets a bus have these a second time, high up)
    assert L.places(low, size.width / 2) == []
    assert {"front_position", "indicator", "tail", "stop", "reversing", "rear_fog", "plate", "dipped", "main", "side_marker", "outline_front", "outline_rear"} <= {p.kind for p in lamps}
    assert min(p.at[0] for p in lamps if p.kind == "tail") < size.rear + .1 and max(p.at[0] for p in lamps if p.kind == "dipped") > size.front - .20
    lo, hi = np.min([span(p)[0] for p in ps if span(p)], 0), np.max([span(p)[1] for p in ps if span(p)], 0)
    assert abs(lo[0] - size.rear) < .08 and size.front - .02 < hi[0] < size.front + .39 and hi[2] < size.height + .01 and -.02 < lo[2] < .02
    F_ = w.far["V"]
    assert F_[:, 0].min() > size.rear - .05 and F_[:, 0].max() < size.front + .05 and F_[:, 2].max() < size.height + .02
    assert size.length <= (18.75 if large and lay.articulated else 15.0)


def test_a_part_stays_in_the_place_it_was_given():
    """Every bay, door, seat and thing fills the room of the layout and no more, on every type – measured on the drawn shape."""
    for t in TYPES:
        lay = layout(bus(t))
        for p in lay.pieces():
            if p.kind not in ("side", "door", "seat", "roof", "floor", "thing", "inside") or p.module.role == "mirror" or p.module.id in ("driver", "pole", "shield") or p.module.role == "thing" and p.module.where == "rear":
                continue
            a, b = span(p)
            long = getattr(p.v, "length", None) or (lay.said["pitch"] if p.kind == "seat" else 9)
            if p.turn[0] < 0:                                        # facing back: its room lies the other way
                a, b = [2 * p.at[0] - b[0], *a[1:]], [2 * p.at[0] - a[0], *b[1:]]
            assert b[0] <= p.at[0] + .012 and a[0] >= p.at[0] - long - .012, (t, p.module.id, p.at[0], a[0], b[0], long)
            assert max(-a[1], b[1]) <= lay.bus.width / 2 + .03


def test_what_moves_has_its_own_node_and_the_rear_half_goes_along(kept):
    sp = bus("articulated", doors="four")
    lay = layout(sp)
    args = (lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR, kept)
    w, whole = assembly.put_together(*args, split=True), assembly.put_together(*args)
    leaves = {f"leaf_{q}_{g.number}" for g in lay.gaps for q in "ab"}
    covers = {p.prefix + n + p.tag for p in lay.pieces(True) for o in getattr(p.module, "opens", ()) for n in o.nodes}      # (tests/test_bus_open.py)
    assert len(leaves) == 8 and set(w.rows) - covers == {"body", "body_2", "steer", *leaves, *(n for a in lay.axle_list() for n in a.wheels.values())}
    doors, on = w.meta["doors"], w.meta["on"]
    assert doors["body_2"]["how"] == "z" and doors["body_2"]["far"] == 54.0 and doors["body_2"]["on"] == "body" and abs(doors["body_2"]["pivot"][0] + 7.65) < 1e-6
    assert on == {"wheel_l3": "body_2", "wheel_r3": "body_2"} and {doors[n]["on"] for n in leaves} == {"", "body_2"} | ({"body"} & {doors[n]["on"] for n in leaves})
    assert all((doors[f"leaf_a_{g.number}"]["on"] == "body_2") == (g.body == 1) for g in lay.gaps)
    for g in lay.gaps:                                                 # both leaves swing into the bus, the front one at the front end
        a, b = doors[f"leaf_a_{g.number}"], doors[f"leaf_b_{g.number}"]
        assert g.x0 - .1 < a["pivot"][0] <= g.x0 and g.x1 <= b["pivot"][0] < g.x1 + .1 and a["pivot"][1] < -1.2
        for d, s in ((a, -1), (b, 1)):
            r = math.radians(d["far"])
            assert s * math.sin(r) > .9, "the free end of the closed leaf goes to +y, into the bus"
    for level in ("near", "light"):
        n = sum(len(whole.shapes[r.shape].data[level]["T"]) for r in whole.rows["body"] if level in whole.shapes[r.shape].data)
        k = sum(len(a["T"]) for rows in w.rows.values() for r in rows for a in [w.shapes[r.shape].data.get(f"{level}:{r.part}" if r.part else level)] if a)
        assert abs(k - n) < .06 * n
    # straight, every piece of the rear half stands where the whole bus has it
    P = np.concatenate([w.shapes[r.shape].data["near:body" if "near:body" in w.shapes[r.shape].data else "near"]["V"] * [*r.turn, 1] + r.at for r in w.rows["body_2"] if "near:body" in w.shapes[r.shape].data]) + doors["body_2"]["pivot"]
    assert abs(P[:, 0].min() - lay.x_rear) < .08 and P[:, 0].max() <= lay.bodies[1].x0 + .01

# 0888e uses these same expensive ends. Share them with the drawings above.
def filled(t):
    lay = layout(bus(t, people="full", seed=3))
    ps = [p for p in lay.pieces() if p.kind != "hull"]
    for level, most in zip(("close", "near", "light"), (400000 if lay.articulated or lay.level.upper else 300000, 60000, 6000)):
        m = modular.joined(ps, lay.axle_list(), level, False, F.BUDGET)
        assert any(p.name == "PERSON" for p in m.parts)
        assert 0 < kit.triangles(m.parts) <= most, (t, level, kit.triangles(m.parts))


@pytest.mark.parametrize("t", SMALL)
def test_the_whole_bus_full_of_people_keeps_its_limit(t):
    filled(t)
