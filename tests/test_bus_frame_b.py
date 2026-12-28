"""The independent tester's checks of the buses put together from parts (task 0888a) – written from the brief, not from the code's own tests.
"Two things in one place" is measured on the drawn shapes where they stand (triangle against triangle), never asked from the layout.
More buses than the file's share: ``FRESING_BUSES=0:1250`` (and 1250:2500 … side by side)."""
from __future__ import annotations

import collections
import json
import math
import os
import random
import re
from functools import lru_cache

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from mathutils import Vector                                         # noqa: E402
from mathutils.bvhtree import BVHTree                                # noqa: E402

from fresing_render.core import drive_trailer as T, vehicles as V    # noqa: E402
from fresing_render.core.vehicles import assembly, bus_frame as F, modular  # noqa: E402

TYPES = [d.id for d in V.designs_of("bus", False)]
FROM, TO = (int(q) for q in os.environ.get("FRESING_BUSES", "0:60").split(":"))
DEEP = .011                                                          # m: deeper than this into each other is not "touching"


def bus(t, **choices):
    sp = V.new("bus", design="bus_" + t)
    return V.change(sp, **choices) if choices else sp


# --------------------------------------------------------------------------------------------- a user at random
def value(rnd, f):
    if f.sort == "one":
        return rnd.choice(f.options).id
    if f.sort == "number":
        return None if rnd.random() < .15 else round(rnd.uniform(f.lo, f.hi), rnd.choice((1, 2, 3)))
    if f.sort == "text":
        return rnd.choice(("", "7", "N12 Am Hafen", "Dienstfahrt", "1204"))
    out = []
    for _ in range(rnd.choice((0, 1, 1, 2, 2, 3, 4, 5))):
        o = rnd.choice(f.options)
        own = {g.id: (rnd.choice(g.ids()) if g.sort == "one" else rnd.randint(int(g.lo), int(g.hi)) if g.step == 1 else round(rnd.uniform(g.lo, g.hi), 1)) for g in o.fields if rnd.random() < .6}
        out.append([o.id, own] if own else o.id)
    return out


def wild(seed, steps=8):
    """(the bus, the sentences it was refused with, the sentences of what gave way)."""
    rnd, no, said = random.Random(seed), [], []
    sp = V.random_spec(seed, {"design": rnd.choice(TYPES)}) if rnd.random() < .35 else V.new("bus", design=rnd.choice(TYPES))
    for _ in range(rnd.randrange(steps)):
        ch = {"design": rnd.choice(TYPES)} if rnd.random() < .12 else {f.id: value(rnd, f) for f in rnd.sample(list(V.fields(sp)), rnd.choice((1, 1, 1, 2)))}
        try:
            sp, q = V.change_said(sp, **ch)
            said += q
        except ValueError as e:
            no.append(str(e))
    return sp, no, said


# --------------------------------------------------------------------------------------------- the drawn shapes
Drawn = collections.namedtuple("Drawn", "n id role name V T lo hi piece")
_made: dict = {}


def drawn(lay, open_=False, level="near") -> list:
    out = []
    for n, p in enumerate(lay.pieces()):
        if p.kind == "hull":
            continue
        k = p.key, level, open_
        if k not in _made:
            _made[k] = [(q.name, np.asarray(q.V, float), np.asarray(q.T)) for q in modular.model_of(p, level, open_, F.BUDGET).parts if len(q.V)]
        for name, P, tris in _made[k]:
            w = P * [*p.turn, 1] + p.at
            out.append(Drawn(n, p.module.id, p.module.role, name, w, tris, w.min(0), w.max(0), p))
    return out


def tree(d):
    return BVHTree.FromPolygons(d.V.tolist(), d.T.tolist())


def inside(bv, point) -> bool:
    o, way, n = Vector(point), Vector((.1234, .9012, .4153)).normalized(), 0
    while n < 60:
        hit = bv.ray_cast(o, way)
        if hit[0] is None:
            break
        n, o = n + 1, hit[0] + way * 1e-5
    return n % 2 == 1


def meet(A, B, deep=DEEP) -> list:
    """The pairs of A and B that stand in one place: (a, b, how deep their boxes overlap)."""
    out = []
    if not A or not B:
        return out
    lo, hi = np.array([b.lo for b in B]), np.array([b.hi for b in B])
    for a in A:
        d = np.minimum(a.hi, hi) - np.maximum(a.lo, lo)
        for j in np.nonzero(d.min(1) > deep)[0]:
            b = B[j]
            if a.n == b.n:
                continue
            ta, tb = tree(a), tree(b)
            if ta.overlap(tb) or inside(ta, b.V[0]) or inside(tb, a.V[0]):
                out.append((f"{a.id} {a.name}", f"{b.id} {b.name}", round(float(d[j].min()), 3)))
    return out


FURNITURE = {"toilet", "kitchen", "wheelchair", "luggage"}
ON_ROOF = {"aircon", "antenna", "batteries", "battery_small", "gas_bottles", "hydrogen_bottles", "hatch", "rails", "arm"}
WHEELS = {"TYRE", "RIM", "HUB", "BRAKE DRUM", "WHEEL NUTS", "WHEEL COVER"}


def faults(sp) -> dict:
    """{what kind of fault: the worst of it} of one bus."""
    lay = F.FRAME.layout(sp)
    P = drawn(lay, True)
    of = lambda f: [q for q in P if f(q)]                             # noqa: E731
    seats, things, stairs = of(lambda q: q.role == "seat"), of(lambda q: q.id in FURNITURE), of(lambda q: q.id == "stairs")
    wheels, housing = of(lambda q: q.name in WHEELS), of(lambda q: q.name in ("WHEEL BOX", "WHEEL HOUSING"))
    doors, mirrors = of(lambda q: q.role == "door"), of(lambda q: q.role == "mirror")
    roof, joint = of(lambda q: q.id in ON_ROOF), of(lambda q: q.id == "bellows")
    chair = of(lambda q: q.id == "driver" and q.name in ("SEAT", "BENCH"))
    floors = of(lambda q: q.id in ("floor", "deck") and q.name == "FLOOR")
    got = {"a seat in a wheel": meet(seats, wheels), "a seat in the box over a wheel": meet(seats, housing),
           "a thing inside in a wheel": meet(things, wheels + housing), "the stairs in a wheel": meet(stairs, wheels),
           "a seat in a door": meet(seats, of(lambda q: q.role == "door" and q.name == "DOOR STEP")), "seats in things, the stairs or the driver": meet(seats, things + stairs + chair),
           "things inside in each other": meet(things, things + stairs + chair), "seats in seats": meet(seats, seats, .02),
           "roof things in each other": meet(roof, roof), "a roof thing over the joint": meet(roof, joint),
           "the driver in a floor": meet(chair, floors), "an open door in a mirror": meet(doors, mirrors)}
    axles = [(q, mid) for q in of(lambda q: q.role == "shape" and q.id == "axle") if len(mid := q.V[abs(q.V[:, 1]) < .39])]      # (the gangway between the boxes over the wheels: further out it lies in them)
    got["an axle above the floor"] = [("axle", q.name, round(float(mid[:, 2].max() - f.hi[2]), 3)) for q, mid in axles for f in floors
                                      if f.id == "floor" and f.lo[0] < q.lo[0] and q.hi[0] < f.hi[0] and mid[:, 2].max() > f.hi[2] + .005]
    lamps, frames = of(lambda q: q.name == "SIDE MARKER"), of(lambda q: q.id == "advert")
    got["an advertising frame over a side marker lamp"] = [("advert", "SIDE MARKER", 0.0) for q in lamps for a in frames
                                                           if abs(a.lo[1] - q.lo[1]) < .1 and (np.minimum(a.hi, q.hi) - np.maximum(a.lo, q.lo))[[0, 2]].min() > .01]
    return {k: max(v, key=lambda x: x[2]) for k, v in got.items() if v}


KINDS = ("a seat in a wheel", "a seat in the box over a wheel", "a thing inside in a wheel", "the stairs in a wheel", "a seat in a door", "seats in things, the stairs or the driver", "things inside in each other",
         "seats in seats", "roof things in each other", "a roof thing over the joint", "the driver in a floor", "an open door in a mirror", "an axle above the floor", "an advertising frame over a side marker lamp")


@lru_cache(None)
def census():
    """Every random bus once: what is wrong on how many, the sentences, what was wrong in the layout."""
    found, texts, odd = collections.defaultdict(list), set(), []
    for seed in range(FROM, TO):
        sp, no, said = wild(seed)
        texts |= {(t, seed) for t in no + said}
        lay = F.FRAME.layout(sp)
        if V.problems(sp) or V.read(V.write(sp)) is None or not V.title(sp):
            odd.append((seed, V.problems(sp)))
        for n, b in enumerate(lay.bodies):                           # every side covered once
            for side in (1, -1):
                area = sum((c.x0 - c.x1) * (c.z1 - c.z0) for c in lay.cells if c.body == n and c.side == side)
                if abs(area - (b.x0 - b.x1) * (lay.level.edge - lay.level.skirt)) > .02:
                    odd.append((seed, "side", n, side))
        widths, fill = {b.id: b.widths for b in lay.level.bands}, {b.id for b in lay.level.bands if b.fill}          # (a city bus: the last bay of a stretch takes what is over)
        odd += [(seed, c.what, c.x0 - c.x1) for c in lay.cells if c.what in ("window", "panel") and (not .349 < c.x0 - c.x1 < 1.5 * widths[c.band][0] + .30 if c.band in fill else min(abs(c.x0 - c.x1 - w) for w in widths[c.band]) > .003)]
        tyres = [q for q in drawn(lay) if q.name == "TYRE"]
        odd += [(seed, "door in a wheel", g.slot) for g in lay.gaps for q in tyres if g.x0 > q.lo[0] and g.x1 < q.hi[0]]
        for k, v in faults(sp).items():
            found[k].append((seed, sp["design"], v))
    return found, texts, odd


def test_random_buses_are_whole():
    assert census()[2] == []


@pytest.mark.parametrize("kind", KINDS)
def test_nothing_stands_in_one_place(kind):
    got = census()[0].get(kind, [])
    assert not got, f"{len(got)} of {TO - FROM} buses: {got[:3]}"


@pytest.mark.parametrize("t", [q[4:] for q in TYPES])
def test_a_bus_as_it_comes_has_nothing_in_a_wheel(t):
    got = {k: v for k, v in faults(bus(t)).items() if "wheel" in k}
    assert not got, got


def test_every_sentence_reads_as_one():
    codes = {f.id for t in TYPES for f in V.fields(V.new("bus", design=t)) if "_" in f.id}
    bad = sorted({t for t, _s in census()[1] if not (t[0].isupper() or t[0].isdigit()) or re.search(r"\b(None|nan|inf)\b|[a-z]_[a-z]|\d\.\d{4}|(?<![a-z])'[a-z]", t) or any(c in t for c in codes)})
    assert bad == []


# --------------------------------------------------------------------------------------------- what gives way
@pytest.mark.parametrize("t", ("coach", "double_coach"))
def test_another_drive_does_not_empty_the_bus(t):
    """An untouched coach that gets batteries: a third axle or fewer seats, never no seat at all."""
    sp, said = V.change_said(bus(t), power="battery")
    assert F.FRAME.layout(sp).seats > 20, said


def test_the_batteries_go_to_the_roof_without_losing_the_rest():
    sp = bus("city", energy_at="rear", on_roof=["hatch"], rim="cover", mirror="cameras", inside=["luggage"])
    new, said = V.change_said(sp, energy_at="roof")
    assert (new["rim"], new["mirror"], new["inside"]) == ("cover", "cameras", ["luggage"]), said


def test_a_hatch_does_not_move_the_batteries():
    new, said = V.change_said(bus("city"), on_roof=["hatch"])
    assert new["energy_at"] == "roof", said


# --------------------------------------------------------------------------------------------- texts of others
GARBAGE = (None, True, 0, -1, 3.0, 3.5, float("nan"), float("inf"), 10 ** 30, "4", "x", [], {}, [1], {"a": 1})


def test_a_text_with_garbage_never_stops_it():
    for t in TYPES:
        sp = V.new("bus", design=t)
        for f in V.fields(sp):
            for v in GARBAGE:
                q = V.read(json.dumps({**sp, f.id: v}))
                assert isinstance(V.problems(q), list) and V.title(q) and F.FRAME.layout(q).pieces()
    for k, v in (("kind", [1]), ("kind", 5), ("design", {"a": 1}), ("design", None), ("trailer", {"kind": [1]}), ("trailer", 5)):
        q = V.read(json.dumps({**V.new("bus", design="bus_city"), k: v}))
        assert q is None or V.problems(q) is not None and V.title(q)


@pytest.mark.parametrize("i", ("batteries", "advert", "hydrogen_bottles", "gas_bottles"))
def test_a_number_of_its_own_with_garbage_is_drawn_or_said(i):
    t, name, drive = {"batteries": ("city", "on_roof", "battery"), "advert": ("city", "at_side", "battery"), "hydrogen_bottles": ("regional", "on_roof", "hydrogen"), "gas_bottles": ("regional", "on_roof", "gas")}[i]
    sp = bus(t, power=drive)
    for g in F.module("thing", i).fields or ():
        for v in GARBAGE:
            q = V.read(json.dumps({**sp, name: [[i, {g.id: v}]]}))
            if not V.problems(q):
                for p in F.FRAME.layout(q).pieces():
                    if p.module.id == i:
                        for level in ("close", "near", "light"):
                            assert modular.model_of(p, level, False, F.BUDGET).parts, (v, level)


# --------------------------------------------------------------------------------------------- the halves
BENDS = (("articulated", "l1"), ("articulated", "l2"), ("articulated", "l3"), ("old_city", "l2"))


@pytest.mark.parametrize("t,length", BENDS)
def test_the_halves_do_not_touch_when_it_bends(t, length):
    sp = bus(t, length=length, doors="four", open="all")
    lay = F.FRAME.layout(sp)
    P = [q for q in drawn(lay, True) if q.id != "bellows"]                                        # (only the folds bend)
    for k, b in enumerate(lay.bodies[1:], 1):
        mine, before = ([q for q in P if lay.body_at(q.piece.at[0] - .01 * (q.id == "turntable_rear")) == n] for n in (k, k - 1))
        for bend in (54, -54):
            a = math.radians(bend)
            turn = np.array(((math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1)))
            c = np.array((b.joint, 0, 0))
            bent = [q._replace(V=(w := (q.V - c) @ turn + c), lo=w.min(0), hi=w.max(0)) for q in mine]
            assert meet(before, bent, .005) == [], (k, bend)


@pytest.mark.parametrize("traffic", ("right", "left"))
def test_wheels_and_doors_hang_on_the_right_half(traffic):
    out = -1 if traffic == "right" else 1
    for t, length in BENDS:
        lay = F.FRAME.layout(bus(t, length=length, doors="four", traffic=traffic))
        for p in lay.pieces():
            k = lay.body_at(p.at[0])
            if p.module.role == "door":
                assert p.node == ("body" if k == 0 else f"body_{k + 1}")
                m = modular.placed(modular.model_of(p, "near", True, F.BUDGET), p)
                for name, d in m.doors.items():
                    if not name.startswith("leaf"):
                        assert (d.how, d.far) == ("z", 54.0) and abs(d.pivot[0] - lay.bodies[k].joint) < 1e-6 and d.pivot[1] == 0
                        continue
                    assert d.pivot[1] * out > 0 and d.on == ("" if k == 0 else p.node)
                    if lay.door.id == "swing_in":                    # a leaf turns from its frame into the bus
                        mid, a = (p.at[0] + p.at[0] - p.v.length) / 2, math.radians(d.far)
                        s = 1 if mid > d.pivot[0] else -1
                        assert s * math.sin(a) * out < 0, (t, name, d.far)
        for a in lay.axle_list():
            assert a.wheels["L"].endswith(("fl", "rl", "l3", "l4"))


@pytest.mark.parametrize("t,length", BENDS)
def test_it_drives_round_and_back(t, length):
    front, rears = F.for_drive(bus(t, length=length))
    assert len(rears) == (2 if length == "l3" else 1)
    k = abs(front.spec.chassis.bends()[1])
    for way in (1, -1):
        f = T.Follower(front, rears, 0, 0, 0)
        x = y = h = 0.0
        for _ in range(1200):                                        # 120 m round on full lock, no joint at its end
            h += way * .1 * k
            x, y = x + .1 * math.cos(h - way * .05 * k), y + .1 * math.sin(h - way * .05 * k)
            f.step(x, y, h)
            assert not any(f.jammed)
        assert all(-way * a > 0 for a in f.angles) and max(map(abs, f.angles)) < math.radians(51)
    f, back = T.Follower(front, rears, 0, 0, 0, [.02] * len(rears)), 0.0
    while not any(f.jammed) and back < 60:                           # straight back: it folds, and stops at its end
        back += .1
        f.step(-back, 0, 0)
    assert 8 < back < 30 and max(map(abs, f.angles)) <= math.radians(54) + 1e-6


# --------------------------------------------------------------------------------------------- the levels
def test_every_part_keeps_its_limit():
    most, kinds = {}, dict(zip(modular.LEVELS, range(3)))
    for t in TYPES:
        for i in {s.id for s in F.module("bus", t[4:]).steps[:1]}:
            for p in F.FRAME.layout(V.new("bus", design=t, length=i)).pieces():
                if p.kind != "hull":
                    for level, n in kinds.items():
                        q = modular.model_of(p, level, False, F.BUDGET) if (p.key, level) not in most else None
                        if q is not None:
                            most[p.key, level] = (sum(len(x.T) for x in q.parts) - 60 * len(q.lamps) - F.BUDGET[p.kind][n], p.module.id, t)
    assert [(k[1], v) for k, v in most.items() if v[0] > 0] == []


@pytest.mark.parametrize("t,rear", (("city", None), ("articulated", None), ("double_coach", None), ("city", "bike_rack"), ("coach", "ski_box")))
def test_the_far_shape_is_as_large_as_the_bus(t, rear):
    lay = F.FRAME.layout(bus(t, **({"at_rear": [rear]} if rear else {})))
    w, z = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR), lay.size()
    P = w.far["V"]
    assert len(P) // 3 + len(w.far["lamp_T"]) <= 300
    lo, hi = P.min(0), P.max(0)
    assert np.allclose((lo[0], hi[0], hi[1] - lo[1], hi[2]), (z.rear, z.front, z.width, z.height), atol=.06), (lo, hi, z)
