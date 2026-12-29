"""The open and tipping bodies (task 0883h): every choice draws at every level within its limits, is as large as it says, moves on its hinge, and
says where a load stands."""
from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                # noqa: E402
from fresing_render.core.vehicles import kit, looks, modular, truck_frame as F   # noqa: E402

BODIES = ("flat", "drop_side", "tipper", "tipper_three", "hook_lift", "skip_loader", "container", "swap", "timber", "beavertail", "long_goods")
LEVELS = ("close", "near", "light")


def truck(body, cab="long_round", **own):
    sp = V.change(V.new("truck", design="truck_" + cab, seed=3), body=body)
    for k, x in own.items():
        sp = V.change(sp, **{k if k in ("permit", "tyre") else "body_" + k: x})
    return sp


def low_town():
    return V.change(V.change(V.new("truck", design="truck_town", seed=3), body="container", height="low"), body_kind="high")


def piece(sp):
    return next(p for p in F.FRAME.layout(sp).pieces() if p.kind == "body")


def span(m):
    P = np.concatenate([p.V for p in m.parts])
    return P.min(0), P.max(0)


def states(i):
    """The body as it comes, then every other choice, one at a time."""
    fields = F.module("body", i).fields
    return [{}] + [{f.id: o.id} for f in fields if f.sort == "one" for o in f.options[1:]] + [{f.id: x} for f in fields if f.sort == "number" for x in (f.lo, f.hi)]


@pytest.mark.parametrize("i", BODIES)
def test_every_choice_draws_as_large_as_it_says(i):
    for own in states(i):
        if own == {"kind": "high"}:
            sp = low_town()                                               # only the lowest frame takes a high container
        elif own == {"panels": 1}:
            sp = truck(i, length=4.0, **own)                              # no board is longer than 4 m
        else:
            sp = truck(i, **({"permit": "yes"} if own.get("width", 0) and own["width"] > 2.55 else {}), **own)
        assert V.problems(sp) == [], own
        p = piece(sp)
        count = []
        for level in LEVELS:
            m = modular.model_of(p, level, False, F.BUDGET)
            n = sum(len(q.T) for q in m.parts)
            count.append(n)
            assert 0 < n <= F.BUDGET["body"][LEVELS.index(level)] * 1.02, (own, level, n)
            assert {q.mat for q in m.parts} <= set(looks.KEYS)
            assert all(np.isfinite(q.V).all() and np.isfinite(q.N).all() for q in m.parts)
            if level != "light":
                lo, hi = span(m)
                assert hi[2] <= p.module.high(p.v) + .03 and max(hi[1], -lo[1]) * 2 <= p.module.width(p.v) + .03, (own, level, hi)
                assert -lo[0] <= p.v.length + p.module.reach(p.v) + .05, (own, level, -lo[0] - p.v.length)
                assert lo[2] >= -F.FRAME.layout(sp).frame_z - .02, (own, "under the road", lo[2])
        assert count[0] >= count[1] >= count[2]
        assert 12 * len(m.boxes) + sum(len(q.T) for q in m.far) <= F.FAR["body"], own


@pytest.mark.parametrize("i", BODIES)
def test_more_posts_on_a_longer_body_never_a_stretched_one(i):
    least, most, _step, _usual = F.module("body", i).length
    if most - least < 1.5:
        return
    lay = F.FRAME.layout(truck(i))
    m, p = F.module("body", i), piece(truck(i))
    a, b = (len(m.make(modular.Values(m, {**p.v._got, "length": L, "bed": L}, "near")).parts) for L in (least, most))
    assert b > a and lay is not None


def test_what_opens_turns_on_its_hinge():
    for i, own, node in (("drop_side", {"sides": "open"}, "side_l1"), ("tipper", {"pose": "up"}, "tip"), ("tipper_three", {"pose": "left"}, "tip"), ("tipper_three", {"pose": "rear"}, "tip"),
                         ("container", {"doors": "open"}, "body_door_l"), ("swap", {"doors": "open"}, "body_door_r"), ("hook_lift", {"doors": "open"}, "roll_door_l"), ("beavertail", {"ramps": "down"}, "ramp_l")):
        shut, open_ = (modular.model_of(piece(truck(i, **o)), "near", False, F.BUDGET) for o in ({}, own))
        assert node in shut.doors or i == "tipper_three" or i == "tipper", i
        at = [np.concatenate([q.V for q in m.parts if q.node == node]).mean(0) for m in (shut, open_)]
        assert np.linalg.norm(at[1] - at[0]) > .3, (i, node)


def test_the_tipped_side_is_the_low_one():
    for side, s in (("left", 1), ("right", -1)):
        m = modular.model_of(piece(truck("tipper_three", pose=side)), "near", False, F.BUDGET)
        rim = np.concatenate([q.V for q in m.parts if q.node == "tip" and q.name == "BRIDGE SILL"])
        assert rim[rim[:, 1] * s > .5][:, 2].mean() < rim[rim[:, 1] * s < 0][:, 2].mean() - .8


def test_a_body_at_work_is_no_truck_on_the_road():
    for i, own in (("tipper", {"pose": "up"}), ("hook_lift", {"pose": "setting"}), ("beavertail", {"ramps": "down"}), ("swap", {"legs": "down"})):
        a, b = truck(i), truck(i, **own)
        assert not F.FRAME.layout(a).at_work and F.FRAME.layout(b).at_work and V.problems(b) == []
    assert F.FRAME.layout(truck("beavertail", ramps="down")).size().length > F.FRAME.layout(truck("beavertail")).size().length + 2


def test_set_down_things_stand_on_the_road():
    for i, own, name in (("hook_lift", {"pose": "setting"}, "ROLL WHEEL"), ("skip_loader", {"pose": "setting"}, "SKIP FOOT"), ("swap", {"legs": "down"}, "SWAP LEG FOOT"), ("beavertail", {"ramps": "down"}, "RAMP BEAM"), ("beavertail", {"ramps": "down"}, "PROP ROLLER")):
        sp = truck(i, **own)
        low = min(q.V[:, 2].min() for q in modular.model_of(piece(sp), "close", False, F.BUDGET).parts if q.name == name)
        assert abs(low + F.FRAME.layout(sp).frame_z) < .07, (i, name, low)


def test_the_floor_says_where_a_load_stands():
    for i, own in (("flat", {}), ("drop_side", {}), ("beavertail", {}), ("long_goods", {}), ("timber", {"cargo": "empty"}), ("container", {"kind": "none"}), ("swap", {})):
        sp = truck(i, **own)
        lay = F.FRAME.layout(sp)
        f = lay.floor()
        assert f.front > f.rear and 2 < f.width < 2.6 and f.strong and f.each > 0
        assert all(f.rear <= x <= f.front and abs(y) < f.width / 2 for x, y in f.strong), i
        m = modular.model_of(piece(sp), "near", False, F.BUDGET)
        x, z = lay.body_front, lay.frame_z
        for a, b in f.strong[:4]:                                             # something is there, right under a load's foot
            near = [q for q in m.parts if (q.V[:, 0].min() + x - .4 <= a <= q.V[:, 0].max() + x + .4) and q.V[:, 1].min() - .1 <= b <= q.V[:, 1].max() + .1 and abs(q.V[:, 2].max() + z - f.z) < .06]
            assert near, (i, a, b, f.z)
    assert F.FRAME.layout(truck("tipper")).floor() is None


def test_a_truck_saved_before_looks_the_same():
    """Task 0893c gave these bodies their settings: with none of them set, every shape is what it was. What a body says about its size may be more honest."""
    import json
    import os
    import truck_open_prints as T
    old = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "truck_bodies_open.json")))
    now = T.prints()
    assert set(now) == set(old) and len(old) > 250
    for k, was in old.items():
        assert now[k][:-3] == was[:-3], k
        assert all(-.005 <= a - b <= .75 for a, b in zip(now[k][-3:-1], was[-3:-1])) and now[k][-1] >= was[-1] - .005, (k, now[k], was)


def test_loads_lie_inside():
    for i in ("drop_side", "tipper", "tipper_three", "hook_lift", "flat", "long_goods"):
        fields = {f.id: f for f in F.module("body", i).fields}
        for o in fields["cargo"].options[1:]:
            with kit.at_level("near"):
                p = piece(truck(i, cargo=o.id))
                m = p.module.make(p.v.at("near", False))
            for q in m.parts:
                if q.name.startswith(("LOAD S", "LOAD G", "LOAD A", "LOAD R", "PALLET", "GOODS", "DRUM", "PIPE", "STEEL B")) and q.name not in ("LOAD STRAP", "LOAD RATCHET"):
                    assert q.V[:, 0].min() >= -p.v.length - .02 and q.V[:, 0].max() <= .01 and np.abs(q.V[:, 1]).max() <= 1.26, (i, o.id, q.name)
