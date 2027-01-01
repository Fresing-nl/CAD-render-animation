"""Task 0905h: the inside of metro cars and trams at the level "Full" – what a camera in the car would see at once, and the faults the reading found."""

SECS = 198      # until a run has recorded it (task 1022)
import functools

import bpy  # noqa: F401  (first: the package needs its mathutils)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, train_frame as F
from fresing_render.core.vehicles.trains import saloon
from fresing_render.core.vehicles.trains.saloon.eyes import plan_of

CARS = ("rail_metro_mid", "rail_metro_tube", "rail_tram_mid", "rail_tram_old")


@functools.lru_cache(None)
def body(design, level="full", **own):
    sp = V.new(V.design(design).kind, design=design, seed=2, **{"body_people": "none", **own})
    piece = next(p for p in F.FRAME.layout(sp).pieces() if p.kind == "body")
    saloon.JOINED[0] = False
    try:
        return piece.module.make.__wrapped__(piece.v.at(level, False)), plan_of(sp)[0], piece
    finally:
        saloon.JOINED[0] = True


def corners(m, *names):
    """The corner points of every triangle of the parts so named."""
    return np.concatenate([p.V[p.T] for p in m.parts if p.name.startswith(names)] or [np.zeros((0, 3, 3))])


def cuts(m, lo, hi, skip=()):
    """The names of parts with a triangle whose box reaches into this box and whose middle or a corner lies in it."""
    out = set()
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    for p in m.parts:
        Q = p.V[p.T]
        P = np.concatenate([Q, Q.mean(1, keepdims=True)], 1)
        if p.name not in skip and ((P > lo) & (P < hi)).all(2).any():
            out.add(p.name)
    return out


@pytest.mark.parametrize("design", CARS)
def test_the_inside_is_there_whole(design):
    """Under its limit without being made plainer, every look known, no broken number, nothing outside the shell."""
    m, P, piece = body(design)
    assert 150_000 < kit.triangles(m.parts) < .98 * F.BUDGET.full["body"]
    known = {p.mat for p in m.parts if p.mat.startswith("room_")}
    from fresing_render.core.vehicles.looks import saloon as K
    assert known <= set(K.LOOKS) | set(K.GLASS) and len(known) > 12
    assert all(np.isfinite(p.V).all() and np.isfinite(p.N).all() for p in m.parts)
    assert not {p.name for p in m.parts if p.mat.startswith("room_") and (np.abs(p.V[:, 0]).max() > P.L + .02 or np.abs(p.V[:, 1]).max() > P.S.w + .02)}
    assert not {p.name for p in m.parts if p.mat.startswith("room_") and (p.V[:, 2].min() < P.foot - .02 or p.V[:, 2].max() > P.high + .02)}          # (the locks of the ceiling's lids lay 3 m under the car)
    assert {q.name for q in m.lamps} >= {"inside_00", "inside_01"} and {p.lamp for p in m.parts} >= {"inside_00:face", "inside_01:face"}


@pytest.mark.parametrize("design", CARS)
def test_one_can_walk_in(design):
    """From every door to the middle of the car a person's width is free, but for the post there; so is the aisle."""
    m, P, _p = body(design)
    f = P.bed
    for x, h in P.doors:
        for k in (1, -1):
            y = sorted((k * .30, k * (P.S.half(f + 1) - .42)))
            got = cuts(m, (x - h + .16, y[0], f + .06), (x + h - .16, y[1], f + 1.55))
            assert not got, (x, k, got)
    for x in np.arange(-P.L + .5, P.L - .5, .25):
        if all(abs(x - q) > .25 for q, _h in P.doors):
            got = cuts(m, (x - .12, -.16, f + .06), (x + .12, .16, f + 1.70))
            assert not got, (round(float(x), 2), got)


@pytest.mark.parametrize("design", CARS)
def test_wheels_stay_under_the_floor_or_in_a_box(design):
    """The round-tunnel metro's wheels came through its floor and stood in a doorway; the low tram's guards reached into the box."""
    m, P, piece = body(design)
    v = piece.v
    r = .37 if "tube" in design else {"rail_metro_mid": .42, "rail_tram_mid": .30, "rail_tram_old": .33}[design]
    offsets = (1.025, -1.025) if "tube" in design else {"rail_metro_mid": (1.04, -1.04), "rail_tram_mid": (.925, -.925), "rail_tram_old": (.9, -.9)}[design]
    lids = corners(m, "ROOM FLOOR", "ROOM WHEEL BOX", "ROOM STEP")
    for x in {v.front_x, v.rear_x}:
        for q in offsets:
            if abs(x + q) > P.L - .3:
                continue
            for y in (.69, .76):
                up = lids.reshape(-1, 3)
                near = up[(np.abs(up[:, 0] - x - q) < r) & (np.abs(np.abs(up[:, 1]) - y) < .02)]
                top = 2 * r + .028 + .035                                        # its flange, and the springs down
                assert not len(near) or near[:, 2].min() > (top if P.housings() else r) - .001, (x + q, near[:, 2].min())
            if P.housings():
                assert any(a < x + q - .2 and x + q + .2 < b for a, b, _y, _z in P.housings())
            if "tube" in design:
                assert all(abs(x + q - d) > h + .2 for d, h in P.doors), "a wheel stands in a doorway"


def test_the_old_trams_steps_lie_open():
    """They lay under a solid floor."""
    for level in ("full", "close"):
        m, P, _p = body("rail_tram_old", level)
        half = P.S.half(P.bed) - .1
        for x, h in P.doors:
            Q = corners(m, "ROOM FLOOR", "FLOOR")
            Q = Q[np.abs(Q[:, :, 2] - P.bed).max(1) < .02]
            c = np.array([x, half - .15])
            A, B, C = (Q[:, i, :2] for i in range(3))
            s = lambda a, b: (b[:, 0] - a[:, 0]) * (c[1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[0] - a[:, 0])          # noqa: E731
            d = np.stack([s(A, B), s(B, C), s(C, A)], 1)
            assert not ((d >= 0).all(1) | (d <= 0).all(1)).any(), (level, x)


@pytest.mark.parametrize("design", CARS)
def test_straps_hang_on_a_rail(design):
    m, P, _p = body(design)
    rails, straps = corners(m, "ROOM RAIL").reshape(-1, 3), [p for p in m.parts if p.name == "ROOM STRAP"]
    assert straps
    V = np.concatenate([p.V for p in straps])
    top = V[V[:, 2] > V[:, 2].max() - .004]
    assert top[:, 0].min() > rails[:, 0].min() and top[:, 0].max() < rails[:, 0].max()


@pytest.mark.parametrize("design,choice", [("rail_metro_mid", "across"), ("rail_metro_mid", "empty"), ("rail_tram_mid", "along"), ("rail_tram_short", "mixed"), ("rail_tram_old", "along")])
def test_every_way_to_furnish_it(design, choice):
    m, _P, _p = body(design, body_inside=choice)
    seats = [p for p in m.parts if p.name.startswith("ROOM SEAT")]
    assert bool(seats) == (choice != "empty") and kit.triangles(m.parts) < F.BUDGET.full["body"]


def test_the_other_levels_hold_nothing_of_it():
    for design in CARS:
        m, _P, _p = body(design, "close")
        assert not [p.name for p in m.parts if p.mat.startswith("room_")] and kit.triangles(m.parts) <= F.BUDGET["body"][0]


def test_a_ticket_box_and_the_straps_hang_on_something():
    """The old tram's box hung .27 m beside its post, the last straps .17 m beyond their rail."""
    m, P, _p = body("rail_tram_old", "close")
    box, posts = corners(m, "TICKET MACHINE").reshape(-1, 3), corners(m, "GRAB POST").reshape(-1, 3)
    lo, hi = box[:, :2].min(0) - .002, box[:, :2].max(0) + .002
    assert len(box) and ((posts[:, :2] > lo) & (posts[:, :2] < hi)).all(1).any()                                  # its back lies against the post
    for design in CARS:
        m, P, _p = body(design, "close")
        strap = corners(m, "STRAP").reshape(-1, 3)
        assert not len(strap) or np.abs(strap[:, 0]).max() < P.L - .3, design                                      # (its rail ends there)


@pytest.mark.parametrize("design", CARS)
def test_nothing_gapes_over_the_doors(design):
    """Over the round-tunnel metro's doors a strip a hand wide had no cover: one saw black."""
    m, P, _p = body(design)
    from mathutils.bvhtree import BVHTree
    ps = [p for p in m.parts if len(p.T)]
    at = np.cumsum([0] + [len(p.V) for p in ps])
    own = np.concatenate([[i] * len(p.T) for i, p in enumerate(ps)])
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in ps]).tolist(), np.concatenate([p.T + a for p, a in zip(ps, at)]).tolist())
    for x, h in P.doors:
        for k in (1, -1):
            for y in np.arange(.60, P.S.half(P.door_z[1]) - .02, .02):                     # straight up beside the door
                hit = tree.ray_cast((x + .1, k * y, P.bed + 1.4), (0, 0, 1))
                name = ps[own[hit[2]]].name if hit[0] is not None else "nothing"
                assert name not in ("nothing", "BODY BACK", "ROOF SKIN", "ROOF BACK", "ROOM CEILING GROUND"), (design, x, k, round(float(y), 2), name)


@pytest.mark.parametrize("design", CARS)
def test_no_part_is_drawn_twice_in_the_same_place(design):
    """The small metro's thin floor lay twice in one place: its pictures from below were black there."""
    m, _P, _p = body(design)
    seen, twice = {}, []
    for p in m.parts:
        if not len(p.T):
            continue
        c = np.round(p.V[p.T].mean(1), 4) + 0.0
        k = (p.name, c[np.lexsort(c.T)].tobytes())
        twice += [k] * (k in seen)
        seen[k] = 1
    assert not twice, (design, len(twice), sorted({k[0] for k in twice}))
