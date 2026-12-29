"""The ironmongery of closed bodies (task 0893d): every thing has its fittings, nothing hangs in the air, everything within its number of triangles."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                       # noqa: E402
from fresing_render.core.vehicles import body_places as P, kit, modular, truck_frame as F   # noqa: E402

LEVELS = tuple(zip(("close", "near", "light"), F.BUDGET["body"]))
FITTINGS = {"door": ("SIDE DOOR", "SIDE DOOR SEAL", "SIDE DOOR FRAME", "SIDE DOOR HINGE", "DOOR BOWL", "DOOR CATCH", "DOOR KEEPER", "DRIP RAIL"),
            "double": ("LOCK BAR", "LOCK GUIDE", "LOCK CAM", "LOCK KEEPER", "LOCK HANDLE", "HANDLE CATCH"),
            "sliding": ("SLIDING LEAF", "SLIDE RAIL", "SLIDE CARRIER", "SLIDE STOP", "DOOR BOWL"),
            "shutter": ("SHUTTER", "SHUTTER GUIDE", "SHUTTER FOOT", "SHUTTER LOCK", "SHUTTER STRAP", "SHUTTER DRUM"),
            "hatch": ("SIDE FLAP", "SIDE FLAP SEAL", "SIDE DOOR HINGE", "FLAP CATCH"), "flap": ("SIDE FLAP", "FLAP RIB", "FLAP CATCH", "SIDE DOOR HINGE"),
            "window": ("WINDOW", "WINDOW FRAME", "WINDOW STAY", "WINDOW HINGE"), "vent": ("VENT FRAME", "VENT SLAT"), "lamp": ("WORK LAMP", "LAMP BRACKET"),
            "ladder": ("LADDER TROUGH", "LADDER RUNG"), "awning": ("AWNING CASE", "AWNING RAIL"), "step": ("STEP TREAD", "STEP EDGE", "STEP SIDE")}


def body(sp, level):
    return modular.model_of(next(p for p in F.FRAME.layout(sp).pieces() if p.kind == "body"), level, False, F.BUDGET)


def truck(**own):
    sp = V.change(V.new("truck", design="truck_town"), body=own.pop("body", "box"))
    return V.change(sp, **own) if own else sp


def one(sort, share=0, wall=None, **own):
    s = P.sort_of(sort)
    wall = wall or ("left" if "left" in s.walls else s.walls[0])
    return truck(body_places=[[sort, {"wall": wall, **({"open": share} if share else {}), **own}]])


def loose(parts, reach=.004) -> list:
    """The pieces (what hangs together by its triangles) no other piece comes near: (part, where)."""
    from mathutils.bvhtree import BVHTree
    at, tris, who, names, n = [], [], [], [], 0
    for p in parts:
        W, T = kit.weld(p.V, p.T, 1e-6)
        own = np.arange(len(W))
        while True:                                                          # the smallest number of each piece
            low = own.copy()
            m = own[T].min(1)
            for c in range(3):
                np.minimum.at(low, T[:, c], m)
            low = low[low]
            if (low == own).all():
                break
            own = low
        ids, own = np.unique(own, return_inverse=True)
        at.append(W), tris.append(T + n), who.append(own + len(names))
        names += [(p.name, W[own == k].mean(0)) for k in range(len(ids))]
        n += len(W)
    A, T, who = np.concatenate(at), np.concatenate(tris), np.concatenate(who)
    tree, of = BVHTree.FromPolygons(A.tolist(), T.tolist()), who[T[:, 0]]
    held = np.zeros(len(names), bool)
    for i, j in tree.overlap(tree):                                          # pieces that go into one another
        if of[i] != of[j]:
            held[of[i]] = held[of[j]] = True
    for v, k in zip(A, who):
        if not held[k]:
            for _co, _no, i, _d in tree.find_nearest_range(v, reach):
                if of[i] != k:
                    held[k] = held[of[i]] = True
    return [(m, tuple(np.round(c, 3))) for (m, c), h in zip(names, held) if not h]


@pytest.mark.parametrize("sort", [s.id for s in P.SORTS])
def test_every_thing_has_its_fittings(sort):
    names = {p.name for p in body(one(sort, 100 if sort == "step" else 0), "near").parts}
    assert set(FITTINGS[sort]) <= names, set(FITTINGS[sort]) - names
    if P.sort_of(sort).opens:
        for level, most in LEVELS:
            assert sum(len(p.T) for p in body(one(sort, 100), level).parts) <= most


@pytest.mark.parametrize("level", ("close", "near"))
@pytest.mark.parametrize("sort", [s.id for s in P.SORTS])
def test_nothing_hangs_in_the_air(sort, level):
    for share in (0, 100) if P.sort_of(sort).opens else (0,):
        assert loose(body(one(sort, share), level).parts) == [], share


@pytest.mark.parametrize("level", ("close", "near"))
@pytest.mark.parametrize("own", ({}, {"body_rear": "roller"}, {"body_rear": "roller", "body_open": "rear"}, {"body_open": "rear", "body_rails": "two", "body_rings": 12, "body_kick": .6, "body_lights": "strip", "body_partition": "door"},
                                 {"body": "reefer", "body_look": "steel", "body_open": "rear"}, {"body": "furniture", "body_look": "band", "body_side_doors": "two"}))
def test_nothing_of_a_body_hangs_in_the_air(own, level):
    assert loose(body(truck(**own), level).parts) == []


@pytest.mark.parametrize("seed", range(4))
def test_bodies_set_at_random_hold_together(seed):
    """Any choices with any things: within the triangles, nothing loose (the first sweep of this kind found six faults no picture had shown)."""
    import random
    rnd, made = random.Random(seed), 0
    while made < 5:
        kind = rnd.choice(("box", "reefer", "furniture"))
        sp = truck(body=kind)
        for f in F.module("body", kind).fields:
            if f.id != "places" and getattr(f, "options", None) and rnd.random() < .5:
                sp = V.change(sp, **{"body_" + f.id: rnd.choice(f.options).id})
        places = []
        for _ in range(rnd.choice((1, 3, 6, 9))):
            s = rnd.choice(P.SORTS)
            more = [*places, [s.id, {"wall": rnd.choice(s.walls), "at": round(rnd.uniform(.3, 5), 2), **({"open": rnd.choice((0, 30, 100))} if s.opens else {})}]]
            try:
                new = V.change(sp, body_places=more)
            except ValueError:
                continue
            if not V.problems(new):
                sp, places = new, more
        if V.problems(sp):
            continue
        made += 1
        said = {k: v for k, v in sp.items() if k.startswith("body")}
        for level, most in LEVELS:
            parts = body(sp, level).parts
            assert sum(len(p.T) for p in parts) <= most, (level, said)
            assert level == "light" or loose(parts) == [], (level, said)


def wide(sp, level) -> tuple:
    """(what the truck says, what its body measures over everything)."""
    return F.FRAME.layout(sp).size().width, 2 * max(float(np.abs(p.V[:, 1]).max()) for p in body(sp, level).parts)


@pytest.mark.parametrize("kind", ("box", "reefer", "furniture", "curtain", "beverage", "livestock"))
def test_the_width_that_is_said_is_what_is_there(kind):
    """Shut, for the road: hinges, holders and handles count (Regulation (EU) 2021/535, annex XIII, leaves out lamps and little else)."""
    for level, _most in LEVELS:
        said, there = wide(truck(body=kind), level)
        assert said - .03 < there < said + .001, (level, said, there)


@pytest.mark.parametrize("sort", [s.id for s in P.SORTS if "left" in s.walls])
def test_nothing_in_a_side_makes_the_truck_wider(sort):
    for kind in ("box", "reefer", "furniture"):
        sp = truck(body=kind, body_places=[[sort, {"wall": "left", "at": 2.4}], [sort, {"wall": "right", "at": 2.4}]])
        for level, _most in LEVELS:
            said, there = wide(sp, level)
            assert there < said + .001, (kind, level, said, there)


def test_what_is_folded_for_the_road_comes_out_with_the_doors():
    far = lambda sp, name: max(float(np.abs(p.V[:, 1]).max()) for p in body(sp, "close").parts if p.name == name)      # noqa: E731
    assert far(truck(body_open="rear"), "DOOR HOLDER") > far(truck(), "DOOR HOLDER") + .02
    assert far(one("door", 1), "GRAB HANDLE") > far(one("door"), "GRAB HANDLE") + .02


@pytest.mark.parametrize("kind", ["curtain", "beverage", "livestock"])
def test_new_width_has_its_own_shape(kind):
    sp = V.new("truck", design="truck_long_round", body=kind)
    p = next(p for p in F.FRAME.layout(sp).pieces() if p.kind == "body")
    assert p.module.version > 1 and f"body/{kind}.{p.module.version}" in sp["made"]
    assert f"/{kind}.1 " not in p.key


def test_changed_body_and_design_get_the_current_modules():
    for sp, changes in ((V.new("truck"), {"body": "livestock"}), (V.new("semi_reefer"), {"design": "semi_reefer_town"})):
        updated = V.change(sp, **changes)
        assert updated["made"] == V.version_now(updated)
        assert V.change({**updated, "made": 1}, dirt=.4)["made"] == 1
