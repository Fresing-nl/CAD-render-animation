"""Task 0639a: the background "Workshop with overhead crane" worked out round a machine (core/bg_workshop.py). No
Blender."""

from __future__ import annotations

import json
import random

import pytest

import steady
from fresing_render.core import bg_workshop as B
from fresing_render.core import surroundings as S
from fresing_render.core import workshop as W
from fresing_render.core import workshop_crane as C
from fresing_render.core import workshop_runway as R

# the machines of tasks/0639_prep/DESIGN.md §4 (w, d, h) -> (length, width, eaves), capacity, notes
TABLE = {"bench": ((1.2, 0.8, 1.4), (30, 15, 7.0), 5, 0), "test mill": ((2.5, 2.2, 2.8), (30, 15, 7.0), 10, 0),
         "frame": ((8.0, 4.0, 4.0), (36, 15, 8.5), 20, 0), "big": ((14.0, 9.0, 9.0), (42, 20, 13.5), 32, 0),
         "too wide": ((10.0, 34.0, 6.0), (42, 36.5, 10.5), 32, 1)}
ROWS = list(TABLE)


def box(size, at=(3.0, -2.0, 0.0)):
    w, d, h = size
    return (at[0] - w / 2, at[1] - d / 2, at[2]), (at[0] + w / 2, at[1] + d / 2, at[2] + h)


@pytest.mark.parametrize("level", [0.0, -0.9])
@pytest.mark.parametrize("name", ROWS)
def test_the_hall_of_each_machine(name, level):
    size, hall, cap, notes = TABLE[name]
    lo, hi = box(size, (3.0, -2.0, level))
    p = B.plan(lo, hi)
    assert p.hall == pytest.approx(hall) and p.capacity_t == cap and len(p.notes) == notes
    assert W.room_level(p.ws, B.ROOM) == level == p.level                     # the floor at the machine's lowest point
    # nothing is wrong with it: no door, bracket, column or lamp in another's way
    assert [q.sentence() for q in W.check(p.ws)] == []
    assert p.crane.made and p.crane.carried == "columns" and p.crane.crane.capacity_t == cap
    s = C.sizes(p.crane.crane)
    assert s.hook_high >= size[2] + B.CLEAR_OVER - 1e-6                       # over the machine with a load on it
    # the machine between the load bay and the welding bays, in the middle across
    (ox, oy), (L, wide, _e) = p.origin, p.hall
    assert ox + B.LOAD_BAY + B.AISLE_X <= lo[0] + 1e-6 and hi[0] <= ox + L - B.WELD_BAYS - B.AISLE_X + 1e-6
    assert oy + wide / 2 == pytest.approx((lo[1] + hi[1]) / 2) and lo[1] - oy > 1.0
    # the open door is the end wall's, and the largest: Lift and move picks up there
    doors = [o for o in p.ws.openings if o.kind != "window"]
    big = max(doors, key=lambda o: o.width * o.height)
    assert big.wall == B.END_WALL and big.open == 1.0 and [o.open for o in doors].count(0.0) == len(doors) - 1


@pytest.mark.parametrize("detailed", [False, True])
@pytest.mark.parametrize("name", ROWS)
def test_the_contents_stand_clear(name, detailed):
    lo, hi = box(TABLE[name][0])
    p = B.plan(lo, hi)
    at = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])
    got = B.contents(p.ws, B.ROOM, lo, hi, at, detailed)
    have = {sh.mat for sh in got}
    assert {"weld_curtain", "steel_plate", "steel_bar", "rack_blue", "bottle_grey", "bottle_red", "bench_top"} <= have
    keep = ((hi[0] - lo[0]) / 2 + B.KEEP, (hi[1] - lo[1]) / 2 + B.KEEP, 1e6)
    assert B.KEEP == 1.2 and not any(S.overlaps_keepout(sh, keep) for sh in got)
    sp = B.spot(p.ws, B.ROOM)
    for sh in got:                                                            # inside the walls, off every way
        x0, x1, y0, y1, z0, _z1 = S.footprint(sh)
        x0, x1, y0, y1 = sp.box([(x + at[0], y + at[1]) for x in (x0, x1) for y in (y0, y1)])
        assert x0 >= sp.gap - 1e-6 and x1 <= sp.length - sp.gap + 1e-6 and z0 >= -0.06      # (a beam on the floor)
        assert y0 >= sp.gap - 1e-6 and y1 <= sp.width - sp.gap + 1e-6
        assert not any(x0 < b - 1e-6 and x1 > a + 1e-6 and y0 < d - 1e-6 and y1 > c + 1e-6 for a, b, c, d in sp.no), sh
    yard, = B.yard(p.ws, at)
    x0, x1, y0, y1, _z0, z1 = S.footprint(yard)
    assert z1 == pytest.approx(0.0) and x1 + at[0] < p.origin[0] and x1 - x0 == pytest.approx(B.YARD)
    assert len(B.contents(p.ws, B.ROOM, lo, hi, at, True)) >= len(B.contents(p.ws, B.ROOM, lo, hi, at, False))


def test_any_machine_gets_a_hall_without_a_fault():
    rng = random.Random(639)
    for _ in range(120):
        size = (rng.uniform(0.2, 60), rng.uniform(0.2, 34), rng.uniform(0.2, 14))
        p = B.plan(*box(size, (rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-3, 2))))
        assert [q.sentence() for q in W.check(p.ws)] == [], size


def test_a_machine_no_crane_spans_gets_a_hall_round_it():
    lo, hi = box((10.0, 50.0, 5.0))
    p = B.plan(lo, hi)
    assert p.crane is None and p.capacity_t == 0.0 and "no workshop crane spans it" in p.notes[0]
    assert p.origin[1] < lo[1] and p.origin[1] + p.hall[1] > hi[1] and not W.check(p.ws)
    p = B.plan(*box((20.0, 10.0, 30.0)))                                      # taller than the usual limit
    assert p.hall[2] >= 34.0 and p.crane is not None


def test_the_plan_is_quick():
    def go():
        for name in ROWS:
            B.plan(*box(TABLE[name][0]))
    assert steady.scaled(*steady.best(go)) / len(ROWS) < 0.05


def test_the_choices():
    lo, hi = box(TABLE["test mill"][0])
    a, b = B.plan(lo, hi, {"size": "HALL"}), B.plan(lo, hi, {"size": "nothing of the kind"})
    assert B.same(a.ws, b.ws) and set(B.RULES) >= {"HALL"}
    p = B.plan(lo, hi, {"floor_gap": 0.25, "capacity_t": 3.2, "weather": "new"})
    assert p.level == pytest.approx(lo[2] - 0.25) and p.capacity_t == 3.2 and p.ws.weather == "new"


def test_a_change_in_the_maker_is_seen_and_the_apps_own_is_not():
    p = B.plan(*box(TABLE["test mill"][0]))
    ws = W.from_data(json.loads(json.dumps(W.to_data(p.ws))))                 # as stored in the project and read back
    assert B.touched(ws) is False
    ws.weather = "new"                                                        # the panel's Floor row
    assert B.touched(ws) is False
    ws.rooms[0].eaves += 0.5
    assert B.touched(ws) is True
    ws.rooms[0].eaves -= 0.5
    assert B.touched(ws) is False
    ws.openings.pop()
    assert B.touched(ws) is True
    assert B.touched(W.rectangle(20, 12)) is None and B.touched(None) is None  # the user's own workshop; none


def test_a_later_version_with_a_new_setting_does_not_read_it_as_a_change():
    """The record holds the settings as made: one that a later version adds gets its start value on both sides."""
    data = json.loads(json.dumps(W.to_data(B.plan(*box(TABLE["bench"][0])).ws)))
    del data["rooms"][0]["parapet"]                                           # as if ``parapet`` came after this hall
    del data[B.KEY]["made"]["rooms"][0]["parapet"]
    assert B.touched(W.from_data(data)) is False
    data[B.KEY]["made"] = "?"                                                 # a record nobody can read
    assert B.touched(W.from_data(data)) is True


def test_a_room_of_the_users_own_is_furnished_with_what_fits():
    ws = W.example()
    room = B.room_with(ws, 13.0, 11.0)
    assert room == "hall" and B.room_with(ws, 33.0, 11.0) != "hall" and B.room_with(ws, -5.0, 0.0) is None
    lo, hi = (11.0, 9.0, 0.0), (15.0, 12.0, 3.0)
    got = B.contents(ws, room, lo, hi, (13.0, 10.5, 0.0))
    assert got and not any(S.overlaps_keepout(sh, (3.2, 2.7, 1e6)) for sh in got)
    small = W.rectangle(6, 5, 3)
    assert B.contents(small, "r1", (2, 2, 0), (3, 3, 1), (2.5, 2.5, 0)) == []


def test_the_layout_for_its_picture():
    lay = S.build(S.CRANE_HALL, (3.0, 2.0, 2.5), "DETAILED")
    assert set(lay.parts) == {"floor", "shell", "structure", "contents"} and lay.extent > 40
    assert S.CRANE_HALL in S.BUILT and S.CRANE_HALL not in S.HALL_KINDS and S.KIND[S.CRANE_HALL].number == 11


def _faces(sh):
    """The upright and top faces of a straight box or bar: (axis, side, place, box in the other two axes)."""
    if isinstance(sh, S.Box) and abs(sh.rot) < 1e-9:
        lo = (sh.x - sh.sx / 2, sh.y - sh.sy / 2, sh.z)
        hi = (sh.x + sh.sx / 2, sh.y + sh.sy / 2, sh.z + sh.sz)
    elif isinstance(sh, S.Beam) and sum(abs(a - b) > 1e-9 for a, b in zip(sh.p0, sh.p1)) == 1 and sh.p0[2] == sh.p1[2]:
        along = 0 if sh.p0[0] != sh.p1[0] else 1
        half = [sh.w / 2, sh.w / 2, sh.h / 2]
        half[along] = 0.0
        lo = tuple(min(a, b) - h for a, b, h in zip(sh.p0, sh.p1, half))
        hi = tuple(max(a, b) + h for a, b, h in zip(sh.p0, sh.p1, half))
    else:
        return
    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        flat = (lo[o[0]], hi[o[0]], lo[o[1]], hi[o[1]])
        yield ax, 1, hi[ax], flat
        if ax < 2:
            yield ax, -1, lo[ax], flat


def test_no_two_things_share_a_face_that_is_seen():
    """Two faces in one plane render black (the rack's column in its foot, two screens' feet at a corner)."""
    ws = B.plan((-1.0, -1.0, 0.0), (1.0, 1.0, 2.0)).ws
    sp = B.spot(ws, B.ROOM)
    both, seen = [], 0
    faces = [(k, i, f) for k, _most, shapes in B._groups(sp, False) if k not in ("bench", "trolley")
             for i, sh in enumerate(shapes) for f in _faces(sh)]
    for n, (ka, ia, a) in enumerate(faces):
        for kb, ib, b in faces[n + 1:]:
            if (ka, ia) == (kb, ib) and a[0] == b[0] or a[:2] != b[:2] or abs(a[2] - b[2]) > 2e-4:
                continue
            seen += 1
            w = min(a[3][1], b[3][1]) - max(a[3][0], b[3][0])
            h = min(a[3][3], b[3][3]) - max(a[3][2], b[3][2])
            if w > 0.002 and h > 0.002:
                both.append((ka, kb, a, b))
    assert seen > 10 and not both, both[:4]
