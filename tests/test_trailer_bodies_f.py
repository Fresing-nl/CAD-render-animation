"""The open and bulk bodies of trailers, their loads and frames (task 0884f): sizes they are sold in, what opens, what fits on what."""
from __future__ import annotations

SECS = 20      # until a run has recorded it (task 1022)

import bpy                                          # noqa: F401 – first: it brings mathutils
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, parts as P, spec, trailer_frame as F
from fresing_render.core.vehicles.trailer_loads import containers as C

NEW = ("semi_flat_boards", "semi_flat_coil", "semi_container_pull", "semi_container_side", "semi_container_tank", "semi_tipper_72", "semi_tipper_82", "semi_tipper_96", "semi_tipper_105", "semi_tipper_silo",
       "trailer_tipper_three", "semi_tank_food", "semi_tank_chemical", "semi_tank_gas", "semi_timber_short", "semi_timber_pull", "trailer_timber", "semi_glass", "semi_walls", "trailer_swap")


def trailer(i, **choices):
    return V.new(spec.design(i).kind, design=i, **choices)


def layout(sp):
    return F.FRAME.layout(sp)


def box(sp, kind, *names):
    """What the parts of one role take up: x, y, z from … to (in detail as near)."""
    p = next(p for p in layout(sp).pieces() if p.kind == kind)
    parts = [q for q in modular.placed(modular.model_of(p, "near", False, F.BUDGET), p).parts if len(q.T) and (not names or q.name in names)]
    return np.min([q.V.min(0) for q in parts], 0), np.max([q.V.max(0) for q in parts], 0)


@pytest.mark.parametrize("i", NEW)
def test_a_start_is_what_it_says_and_waits_for_the_owner(i):
    """Everything its text asks for fits, on the road without a permit (but the one that is pulled out), and it is not offered yet."""
    d, sp = spec.design(i), trailer(i)
    assert not d.offered and V.problems(sp) == [] and spec.legal(sp) == []
    for name, want in F.STARTS[i].items():
        have = sp.get(name) if sp.get(name) is not None else V.value(sp, name)
        assert have == want or isinstance(want, (tuple, list)) or have == pytest.approx(want), (name, want, have)
    assert (sp["permit"] == "yes") == (i == "semi_timber_pull")
    assert V.read(V.write(sp)) == sp


# --------------------------------------------------------------------------------------------- what opens
STATES = [(i, n, o) for i, n in (("semi_flat_boards", "boards"), ("semi_container_side", "cranes"), ("semi_container_pull", "doors"), ("trailer_swap", "doors"), ("trailer_swap", "swap_legs"), ("semi_tipper_silo", "tip"),
                                 ("trailer_tipper_three", "tip3"), ("semi_tank_food", "cabinet"), ("semi_tank_gas", "cabinet"), ("semi_glass", "hood"), ("semi_glass", "well_gate"), ("semi_walls", "presses"))
          for o in V.field_of(trailer(i), n).ids()[1:]]


@pytest.mark.parametrize("i,name,option", STATES)
def test_parts_that_open_stand_where_the_whole_one_has_them(i, name, option):
    """Drawn in one piece and drawn in parts that ``pose`` opens: the same places; every one of them has a name and moves."""
    sp = trailer(i, **{name: option})
    whole, split = F.make(sp, "light"), F.make(sp, "light", split=True)
    share = F.pose(sp)
    assert share and set(share) - {"legs"}, "nothing opens"
    known = {n for n in split.doors}
    named = {m["node"]: m["name"] for m in layout(sp).moves()}
    away = {n for n in share if n in known}
    assert away and all(len(named[n]) > 5 and named[n][0].isupper() for n in away)
    opened = [q for q in P.opened(split.parts, split.doors, share) if q.node in away]
    nodes = {q.node for q in opened}
    lo, hi = (np.array([f([getattr(q.V, g)(0) for q in opened if q.node == n], 0) for n in sorted(nodes)]) for f, g in ((np.min, "min"), (np.max, "max")))
    was = [q for q in whole.parts if q.node in nodes]
    lo2, hi2 = (np.array([f([getattr(q.V, g)(0) for q in was if q.node == n], 0) for n in sorted(nodes)]) for f, g in ((np.min, "min"), (np.max, "max")))
    assert lo == pytest.approx(lo2, abs=.002) and hi == pytest.approx(hi2, abs=.002)
    closed = [q for q in split.parts if q.node in nodes]
    for n in nodes:
        a, b = np.vstack([q.V for q in closed if q.node == n]), np.vstack([q.V for q in opened if q.node == n])
        assert np.abs(a - b).max() > .08, n


def test_the_three_way_body_tips_where_it_says():
    """To the left its right side goes up and its left boards hang down; to the rear the board at the rear lets the load out."""
    still, left, right, rear = (box(trailer("trailer_tipper_three", tip3=t), "body", "BRIDGE FLOOR") for t in ("level", "left", "right", "rear"))
    assert left[1][2] > still[1][2] + 1.0 and left[0][1] > still[0][1] + .3
    assert right[1][2] == pytest.approx(left[1][2], abs=.01) and right[1][1] == pytest.approx(-left[0][1], abs=.01)
    assert rear[1][2] > still[1][2] + 3.0
    assert np.ptp([still[0][1], still[1][1]]) > 2.3


def test_the_cranes_reach_out_over_the_road_and_their_legs_stand_on_it():
    sp = trailer("semi_container_side", cranes="out")
    lo, hi = box(sp, "body", "FOOT PLATE")
    assert abs(lo[2]) < .03 and hi[1] > 2.2
    lo, hi = box(sp, "body", "CHAIN")
    c40 = box(sp, "load")
    assert (lo[1] + hi[1]) / 2 > 1.9 and hi[2] > c40[1][2] and lo[0] < c40[0][0] and hi[0] > c40[1][0]       # at its two ends, higher than it is


def test_a_swap_body_stands_on_its_legs():
    sp = trailer("trailer_swap", swap_legs="down")
    lo, _hi = box(sp, "load", "SWAP LEG FOOT")
    assert abs(lo[2]) < .02


# --------------------------------------------------------------------------------------------- what fits on what
def test_the_frame_pulls_out_as_far_as_its_container_asks():
    assert layout(trailer("semi_container_pull")).pull == pytest.approx(1.524)
    for load in ("c40", "c20"):
        sp = trailer("semi_container_pull", load=load)
        assert layout(sp).pull == 0 and V.design_of(sp).size(sp).length < 12.5
    short, long = layout(trailer("semi_container_pull", load="c40")), layout(trailer("semi_container_pull"))
    assert long.at.axles[0] - short.at.axles[0] == pytest.approx(1.524)


@pytest.mark.parametrize("i,long,high", [("c20", 6.058, 2.591), ("c30", 9.125, 2.591), ("c40", 12.192, 2.591), ("c45", 13.716, 2.896), ("tank20", 6.058, 2.591)])
def test_containers_are_iso_668(i, long, high):
    sp = trailer("semi_container_long", load=i)
    lo, hi = box(sp, "load")
    assert hi[0] - lo[0] == pytest.approx(long, abs=.05) and hi[2] - lo[2] == pytest.approx(high, abs=.03) and hi[1] - lo[1] == pytest.approx(2.438, abs=.03)
    if i in ("c40", "c20"):
        tall = trailer("semi_container_long", load=i, load_tall="high")
        assert np.subtract(*box(tall, "load")[::-1])[2] == pytest.approx(2.896, abs=.02) and V.design_of(tall).size(tall).height <= 4.0


@pytest.mark.parametrize("i,load", [("semi_container_long", "c20"), ("semi_container_long", "c40"), ("trailer_swap", "swap")])
def test_the_doors_of_a_box_open_round_to_its_sides(i, load):
    """At no moment of the way does a leaf stand in its own box."""
    sp = trailer(i, load=load)
    split = F.make(sp, "near", split=True)
    lo, hi = box(sp, "load", "CONTAINER WALL", "SWAP SIDE")
    for n, side in (("door_rl", 1), ("door_rr", -1)):
        for share in (.2, .4, .6, .8, 1.0):
            pts = np.vstack([q.V for q in P.opened(split.parts, split.doors, {n: share}) if q.node == n])
            beside = pts[pts[:, 0] > lo[0] + .06]
            assert not len(beside) or (beside[:, 1] * side).min() > hi[1] - .03, (n, share)
        assert pts[:, 0].max() > lo[0] + 1.0


@pytest.mark.parametrize("size", ("715", "745", "782"))
def test_swap_bodies_are_en_284(size):
    sp = trailer("trailer_swap", load_size=size)
    lo, hi = box(sp, "load", "SWAP SILL")
    assert hi[0] - lo[0] == pytest.approx(float(size) / 100, abs=.01)
    lo, hi = box(sp, "load", "SWAP CASTING")
    assert hi[0] - lo[0] - .178 == pytest.approx(5.853, abs=.002) == pytest.approx(C.GRID, abs=.002)


def test_a_neck_goes_into_the_tunnel():
    """No part of a 40 ft container's floor is where the frame's neck is."""
    m = modular.model_of(next(p for p in layout(trailer("semi_container_long")).pieces() if p.kind == "load"), "close", False, F.BUDGET)
    low = [q for q in m.parts if q.V[:, 2].min() < .11 and q.V[:, 0].max() > -3.3 and np.abs(q.V[:, 1]).min() < .52 and q.V[:, 1].min() < .52 < q.V[:, 1].max() + 9]
    assert [q.name for q in low if (np.abs(q.V[q.T].mean(1)[:, 1]) < .5)[(q.V[q.T].mean(1)[:, 0] > -3.2) & (q.V[q.T].mean(1)[:, 2] < .10)].any()] == []


def test_what_does_not_fit_is_said():
    """A sentence, never a load in the air or through a roof."""
    for i, wish, word in (("semi_glass", {"load_height": 3.3, "body_height": 3.0}, "roof"), ("semi_glass", {"load_length": 9.6}, "room for"), ("semi_flat_long", {"load": "coils"}, "well"), ("semi_flat_long", {"load": "logs"}, "stakes"),
                          ("semi_flat_long", {"load": "glass"}, "upright"), ("semi_flat_boards", {"load": "block", "load_width": 2.5}, "between the boards")):
        try:
            sp, said = V.change_said(trailer(i), **wish)
        except ValueError as e:
            said, sp = [str(e)], None
        assert any(word in t for t in said), (i, wish, said)
        assert sp is None or V.problems(sp) == []


def test_loads_stand_on_what_carries_them():
    """Coils in the trough, the rack on the ledges, logs on the bunks: none floats, none sinks in."""
    lo, _ = box(trailer("semi_flat_coil"), "load", "COIL")
    sp = trailer("semi_flat_coil")
    assert layout(sp).floor - .42 < lo[2] < layout(sp).floor - .05
    for i in ("semi_glass", "semi_walls"):
        lay = layout(trailer(i))
        lo, hi = box(trailer(i), "load")
        assert lo[2] == pytest.approx(lay.floor, abs=.005) and lay.floor <= .40 and hi[1] < .72
        assert lay.A.id == "arm" and lay.drive()["axles"][0]["track"] > 1.9
    sp = trailer("semi_timber_short")
    lo, hi = box(sp, "load", "LOG")
    assert -.005 < lo[2] - layout(sp).floor - .17 < .06 and hi[1] < 1.2


def test_a_weight_is_that_of_the_thing():
    """A coil of 1.44 x 1.25 m weighs about 12.5 t, a full 40 ft container never more than its axles carry; empty ones weigh what they weigh."""
    m = F.module("load", "coils")
    one = layout(trailer("semi_flat_coil", load_number=1))
    assert m.mass(one.load_v()) == pytest.approx(12.5, abs=1.5)
    empty, full = (layout(trailer("semi_container_long", load_inside=k)).weight for k in ("none", "pallets"))
    assert empty == pytest.approx(3.8, abs=.6) and full >= 19


@pytest.mark.parametrize("role,ids", [("body", ("boards", "bunks", "side_cranes", "tipper_three", "tipper_silo", "tank_food", "tank_chemical", "tank_gas", "inloader_closed", "inloader_open", "tank_fuel", "tank_silo", "tipper_round", "tipper_box")),
                                      ("load", ("c20", "c30", "c40", "c45", "tank20", "swap", "logs", "stems", "coils", "glass", "concrete"))])
def test_each_can_be_had_in_more_than_one_way(role, ids):
    """Two or more looks, sizes or contents each (task 0884: "two or three looks")."""
    for i in ids:
        m = F.module(role, i)
        ways = sum(len(f.options) if f.sort == "one" else 3 for f in (*m.fields, *m.states)) + (3 if role == "body" and m.height else 0)
        assert ways >= 2, i
