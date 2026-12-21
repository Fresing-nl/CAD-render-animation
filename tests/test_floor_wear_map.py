"""Task 0621e: the wear map of a maker workshop (``core/floor_wear.wear_map``) – lanes from every door a truck or a
person comes through and none from a window, dust along every wall, the same seed = the same map, a room inside a
room. No Blender.

    ~/venv/bin/python -m pytest -q tests/test_floor_wear_map.py
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import floor_wear as F
from fresing_render.core import workshop as W


def _inside(spec, metres):
    (cx, cy), (nx, ny) = spec["centre"], spec["inner"]
    return cx + nx * metres, cy + ny * metres


def _traffic(m, x, y):
    return m.at(x, y)[0]


@pytest.fixture(scope="module")
def ex():
    ws = W.example()
    return ws, F.wear_map(ws)


def test_the_map_covers_the_workshop_with_cells_of_a_quarter_metre(ex):
    ws, m = ex
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    assert m.cell == F.MAP_CELL
    assert m.x0 <= min(xs) - 0.9 and m.y0 <= min(ys) - 0.9
    w, h = m.size
    assert m.x0 + w >= max(xs) + 0.9 and m.y0 + h >= max(ys) + 0.9
    assert m.px.dtype == np.float32 and m.px.shape[2] == 4
    assert float(m.px.min()) >= 0.0 and float(m.px.max()) <= 1.0


def test_a_lane_from_every_door_a_truck_or_a_person_comes_through(ex):
    ws, m = ex
    for o in ws.openings:
        if o.kind == "window":
            continue
        s = W.opening_spec(ws, o.id)
        k = F.DOOR_TRAFFIC[o.kind]
        assert _traffic(m, *_inside(s, 1.0)) >= 0.8 * k, (o.id, o.kind, m.at(*_inside(s, 1.0)))
        if k >= F.TRUCKS:            # a truck lane runs well into the room and carries tyre marks
            x, y = _inside(s, 6.0)
            assert _traffic(m, x, y) >= 0.6 * k, (o.id, o.kind)
            assert abs(m.across_m(*_inside(s, 4.0))) < 0.3, (o.id, "the tyre marks follow the lane's middle")


def test_a_door_between_two_rooms_has_a_lane_on_both_sides(ex):
    ws, m = ex
    o = next(o for o in ws.openings if o.wall == "wBE")             # the double door between hall and shop
    s = W.opening_spec(ws, o.id)
    assert _traffic(m, *_inside(s, 2.0)) > 0.4 and _traffic(m, *_inside(s, -2.0)) > 0.4


def test_no_lane_from_a_window():
    ws = W.example()
    without = F.wear_map(ws)
    ws.openings.append(W.Opening("w_extra", "wAB", 15.0, 3.0, 1.2, 1.0, "window"))
    with_window = F.wear_map(ws)
    assert np.array_equal(without.px[..., 0], with_window.px[..., 0])
    # … while a roller door there brings a lane
    ws.openings[-1] = W.Opening("w_extra", "wAB", 15.0, 4.0, 4.5, 0.0, "roller")
    with_door = F.wear_map(ws)
    assert _traffic(with_door, 15.0, 2.0) > _traffic(without, 15.0, 2.0) + 0.4


def test_the_most_wear_is_just_inside_a_truck_door(ex):
    ws, m = ex
    s = W.opening_spec(ws, "o1")                                     # the roller door in the hall's long wall
    near, far = _traffic(m, *_inside(s, 0.8)), _traffic(m, *_inside(s, 9.0))
    assert near > far and near > 0.9


def test_dust_along_every_wall_of_every_room(ex):
    ws, m = ex
    for info in W.layout(ws):
        o = info.outline
        cx, cy = np.mean(np.asarray(o, float), axis=0)
        for i in range(len(o)):
            (ax, ay), (bx, by) = o[i - 1], o[i]
            L = math.hypot(bx - ax, by - ay)
            best = 0.0
            for t in np.linspace(0.1, 0.9, 9):
                px, py = ax + t * (bx - ax), ay + t * (by - ay)
                ix, iy = (cx - px), (cy - py)
                n = math.hypot(ix, iy)
                best = max(best, m.at(px + 0.3 * ix / n, py + 0.3 * iy / n)[1])
            assert best > 0.35, (info.room.id, i, L, best)
    # … and none in the middle of a room
    assert m.at(13.0, 6.0)[1] < 0.02


def test_spills_near_the_walls_never_in_a_lane(ex):
    ws, m = ex
    spill, traffic = m.px[..., 2], m.px[..., 0]
    assert spill.max() > 0.4
    assert float(spill[traffic > 0.9].max(initial=0.0)) < 0.1


def test_the_same_seed_gives_the_same_map_another_seed_other_stains():
    ws = W.example()
    a, b, c = F.wear_map(ws, seed=3), F.wear_map(ws, seed=3), F.wear_map(ws, seed=4)
    assert np.array_equal(a.px, b.px)
    assert np.array_equal(a.px[..., 0], c.px[..., 0])               # the lanes are the workshop's
    assert not np.array_equal(a.px[..., 2], c.px[..., 2])           # the stains the seed's


def _room_in_a_room() -> W.Workshop:
    ws = W.Workshop(name="Hall with an office in it")
    for k, p in {"A": (0.0, 0.0), "B": (30.0, 0.0), "C": (30.0, 20.0), "D": (0.0, 20.0),
                 "P": (18.0, 12.0), "Q": (26.0, 12.0), "R": (26.0, 17.0), "S": (18.0, 17.0)}.items():
        ws.nodes[k] = p
    for a, b in (("A", "B"), ("B", "C"), ("C", "D"), ("D", "A")):
        ws.walls.append(W.Wall(f"w{a}{b}", a, b, 0.3))
    for a, b in (("P", "Q"), ("Q", "R"), ("R", "S"), ("S", "P")):
        ws.walls.append(W.Wall(f"w{a}{b}", a, b, 0.15))
    ws.openings.append(W.Opening("o1", "wAB", 10.0, 5.0, 5.0, 0.0, "roller"))
    ws.openings.append(W.Opening("o2", "wPQ", 4.0, 1.0, 2.1, 0.0, "door"))
    ws.sync_rooms()
    return ws


def test_a_room_inside_a_room():
    ws = _room_in_a_room()
    infos = W.layout(ws)
    inner = [r for r in infos if r.inside is not None]
    assert len(infos) == 2 and len(inner) == 1
    m = F.wear_map(ws)
    # the office's door has a lane on both sides: into the office and out into the hall
    s = W.opening_spec(ws, "o2")
    assert _traffic(m, *_inside(s, 1.0)) > 0.2 and _traffic(m, *_inside(s, -1.0)) > 0.2
    # dust on both sides of the office's walls
    assert m.at(22.0, 12.0 + 0.3)[1] > 0.35 and m.at(22.0, 12.0 - 0.3)[1] > 0.35
    # the hall's aisle runs along the hall but not through the office (no truck comes into an office: no aisle)
    assert _traffic(m, 19.5, 15.0) < 0.05 and _traffic(m, 24.5, 15.0) < 0.05
    assert min(_traffic(m, x, 10.0) for x in (4.0, 8.0, 12.0)) > 0.6


def test_no_corners_no_map():
    assert F.wear_map(W.Workshop(name="empty")) is None


def test_the_halls_formula_is_untouched():
    """0637's ``traffic`` and ``stains`` give what they gave before this task (a few points)."""
    hall = F.Hall(14.0, 8.0, 3.0, 2.0)
    got = [round(F.traffic(x, y, hall), 6) for x, y in ((0, 0), (-13, 2), (5, 4.5), (-6, -3))]
    assert got == [0.45, 1.0, 0.137013, 0.7]
    assert round(F.stains(0, 7.5, hall), 6) == 0.85


# ---------------------------------------------------------------------------- task 0725: the machine on the floor

def _hall_middle_machine(ws, w=3.0, d=2.5, turn=0.0):
    room = next(r for r in W.layout(ws) if r.room.id == "hall")
    xs = [p[0] for p in room.outline]
    ys = [p[1] for p in room.outline]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    c, s = math.cos(turn), math.sin(turn)
    return (cx, cy), [(cx + c * x - s * y, cy + s * x + c * y)
                      for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def _most_under(m, poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    pts = [(x, y) for x in np.linspace(min(xs), max(xs), 13) for y in np.linspace(min(ys), max(ys), 11)
           if F._inside(poly, np.array(x), np.array(y))]
    return max(m.at(x, y)[0] for x, y in pts)


def test_the_truck_aisle_keeps_clear_of_the_machine():
    """0666 B 0621e-2: the truck aisle ran under the machine (traffic 0.66 there, the room's mean 0.15)."""
    ws = W.example()
    (cx, cy), poly = _hall_middle_machine(ws)
    bare = F.wear_map(ws)
    assert _most_under(bare, poly) > 0.6, "the example's aisle runs through the hall's middle"
    m = F.wear_map(ws, machines=[poly])
    assert _most_under(m, poly) < 0.05
    # within KEEP_CLEAR of the footprint no truck lane either
    assert max(m.at(cx + dx, cy + dy)[0] for dx in (-2.4, 0.0, 2.4) for dy in (-2.1, 0.0, 2.1)) < 0.1
    # the aisle is still there – beside the machine, as busy as before
    row = [max(m.at(x, y)[0] for y in np.arange(0.5, 21.5, 0.25)) for x in (4.0, 8.0, 18.0, 22.0)]
    assert min(row) >= 0.6, row
    # no tyre marks under the machine
    assert abs(m.across_m(cx, cy)) >= F.ACROSS - 1e-3


def test_a_turned_machine_and_no_machine():
    ws = W.example()
    _c, poly = _hall_middle_machine(ws, 6.0, 2.0, math.radians(35.0))
    m = F.wear_map(ws, machines=[poly])
    assert _most_under(m, poly) < 0.05
    bare = F.wear_map(ws)
    assert np.array_equal(F.wear_map(ws, machines=[]).px, bare.px)
    assert np.array_equal(F.wear_map(ws, machines=None).px, bare.px)


def test_a_machine_filling_the_room_ends_the_aisle_before_it():
    """No room beside it: the aisle ends before the machine (it never runs under it)."""
    ws = W.example()
    room = next(r for r in W.layout(ws) if r.room.id == "hall")
    ys = [p[1] for p in room.outline]
    poly = [(11.0, min(ys) + 0.3), (15.0, min(ys) + 0.3), (15.0, max(ys) - 0.3), (11.0, max(ys) - 0.3)]
    m = F.wear_map(ws, machines=[poly])
    assert _most_under(m, poly) < 0.05
    assert max(m.at(5.0, y)[0] for y in np.arange(0.5, 21.5, 0.25)) > 0.6      # the aisle up to it
