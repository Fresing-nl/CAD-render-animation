"""Task 0639d: the small workshop of the background "Workshop with overhead crane" (core/bg_workshop_small.py). No Blender."""

from __future__ import annotations

SECS = 49      # until a run has recorded it (task 1022)

import math
import random

import pytest

import steady
from fresing_render.core import bg_workshop as B
from fresing_render.core import bg_workshop_small as SM
from fresing_render.core import surroundings as S
from fresing_render.core import workshop as W
from fresing_render.core import workshop_small as SMALL
from fresing_render.core import workshop_stands as ST

SIZE = {"size": "SMALL"}
# (w, d, h) -> (length, width inside, eaves), t
TABLE = {"bench machine": ((1.2, 0.8, 1.4), (5.0, 4.6, 3.1), 0.5), "test mill": ((2.5, 2.2, 2.8), (6.1, 6.0, 4.7), 2.0),
         "turned": ((0.8, 2.4, 1.5), (5.4, 4.6, 3.1), 1.0)}


def box(size, at=(3.0, -2.0, 0.0)):
    w, d, h = size
    return (at[0] - w / 2, at[1] - d / 2, at[2]), (at[0] + w / 2, at[1] + d / 2, at[2] + h)


def _keep(sp, lo, hi, m=0.0):
    x0, x1, y0, y1 = sp.box([(x, y) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])])
    return x0 - m, x1 + m, y0 - m, y1 + m


@pytest.mark.parametrize("level", [0.0, -0.9])
@pytest.mark.parametrize("name", list(TABLE))
def test_the_room_of_each_machine(name, level):
    size, room, cap = TABLE[name]
    lo, hi = box(size, (3.0, -2.0, level))
    p = B.plan(lo, hi, SIZE)
    assert p.hall == pytest.approx(room) and p.capacity_t == cap and p.notes == []
    assert B.record(p.ws)["size"] == "SMALL" and B.touched(p.ws) is False and W.room_level(p.ws, B.ROOM) == level
    assert [q.sentence() for q in W.check(p.ws)] == []
    c = p.crane.crane
    assert c.kind == "LIGHT" and p.crane.carried == "roof" and c.capacity_t == cap
    assert SM.hook_high(p.crane) >= size[2] + SM.CLEAR_OVER - 1e-6
    # room to walk round it, and more along the bench wall
    sp = B.spot(p.ws, B.ROOM)
    x0, x1, y0, y1 = _keep(sp, lo, hi)
    assert min(x0, y0, sp.length - x1) - sp.gap >= SM.WALK - 1e-6
    assert sp.width - sp.gap - y1 >= SM.WALK + SM.BENCH_WALL - 1e-6
    # one roller door, open, in the end wall at x = 0, and a personnel door
    doors = {o.kind: o for o in p.ws.openings if o.kind != "window"}
    assert set(doors) == {"roller", "door"} and doors["roller"].wall == B.END_WALL and doors["roller"].open == 1.0
    assert sp.to(*W.opening_spec(p.ws, doors["roller"].id)["centre"])[0] == pytest.approx(0.0, abs=1e-6)


@pytest.mark.parametrize("size", [(8.0, 4.0, 4.0), (2.0, 2.0, 3.2), (4.0, 1.6, 1.0)])
def test_a_machine_too_big_gets_the_hall_and_the_line_says_so(size):
    lo, hi = box(size)
    p = B.plan(lo, hi, SIZE)
    assert p.notes[0] == SM.NEEDS_HALL == "Your machine needs the crane hall."
    assert B.same(p.ws, B.plan(lo, hi).ws) and B.record(p.ws)["size"] == "HALL" and p.hall[0] >= 30.0


def test_the_hall_stays_the_start_also_for_a_small_machine():
    p = B.plan(*box((1.2, 0.8, 1.4)))
    assert p.hall == pytest.approx((30, 15, 7.0)) and B.record(p.ws)["size"] == "HALL"


@pytest.mark.parametrize("detailed", [False, True])
@pytest.mark.parametrize("name", list(TABLE))
def test_what_stands_in_it(name, detailed):
    lo, hi = box(TABLE[name][0])
    p = B.plan(lo, hi, SIZE)
    sp = B.spot(p.ws, B.ROOM)
    keep = _keep(sp, lo, hi, B.KEEP)
    stands = {k for k, _n, sh in B._groups(sp, detailed) if B._stands(sp, sh, keep)}
    assert {"workbench", "shelf", "cabinet"} <= stands
    at = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])
    got = B.contents(p.ws, B.ROOM, lo, hi, at, detailed)
    assert got and not {"weld_curtain", "steel_bar", "bottle_red"} & {sh.mat for sh in got}
    half = ((hi[0] - lo[0]) / 2 + B.KEEP, (hi[1] - lo[1]) / 2 + B.KEEP, 1e6)
    assert not any(S.overlaps_keepout(sh, half) for sh in got)
    # nothing stands where the crane runs
    crane = [(ST._world(p.crane.matrix, z.outline), z.z0) for z in SMALL.spaces(p.crane.crane)]
    for sh in got:
        x0, x1, y0, y1, _z0, z1 = S.footprint(sh)
        for pts, z0 in crane:
            xs, ys = [q[0] - at[0] for q in pts], [q[1] - at[1] for q in pts]
            assert z1 < z0 or x1 < min(xs) or x0 > max(xs) or y1 < min(ys) or y0 > max(ys), (sh.mat, z1, z0)


def test_any_small_machine_gets_a_room_without_a_fault():
    rng = random.Random(6391)
    for i in range(60):
        w = rng.uniform(0.2, 6.0)
        d = min(SM.MOST_AREA / w - 1e-3, rng.uniform(0.2, 6.0))
        size = (w, d, rng.uniform(0.2, 2.98)) if i % 2 else (d, w, rng.uniform(0.2, 2.98))
        lo, hi = box(size, (rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-3, 2)))
        p = B.plan(lo, hi, SIZE)
        assert [q.sentence() for q in W.check(p.ws)] == [] and p.notes == [] and p.hall[2] <= SM.EAVES[1], size
        sp = B.spot(p.ws, B.ROOM)
        assert any(k == "workbench" and B._stands(sp, sh, _keep(sp, lo, hi, B.KEEP)) for k, _n, sh in B._groups(sp, False)), size


def test_a_floor_gap_under_a_tall_machine_is_said():
    p = B.plan(*box((2.0, 2.0, 2.95)), {**SIZE, "floor_gap": 0.6})
    assert p.hall[2] == SM.EAVES[1] and p.notes and "hook" in p.notes[0] and p.level == pytest.approx(-0.6)


def test_the_yard_lies_outside_the_open_door():
    for name in TABLE:
        lo, hi = box(TABLE[name][0])
        p = B.plan(lo, hi, SIZE)
        yard, side = B.yard(p.ws, (0.0, 0.0, 0.0))
        sp = B.spot(p.ws, B.ROOM)
        x, _y = sp.to(yard.x, yard.y)
        assert x < -B.YARD / 2 + 0.01 and math.isfinite(x)
        # … and along the front wall, under the personnel door's step, never under the room
        x0, x1, y0, y1, _z0, _z1 = S.footprint(side)
        at = [sp.to(a, b) for a in (x0, x1) for b in (y0, y1)]
        t = W.opening_spec(p.ws, "o2")["thickness"]
        assert max(v for _u, v in at) == pytest.approx(-t / 2, abs=0.01) and min(v for _u, v in at) < -8
        assert min(u for u, _v in at) == pytest.approx(-t / 2, abs=0.01) and max(u for u, _v in at) > sp.length + 8


def test_the_plan_is_quick():
    lo, hi = box(TABLE["test mill"][0])
    assert steady.scaled(*steady.best(lambda: B.plan(lo, hi, SIZE))) < 0.25
