"""Prep 0630 prototype checks (branch prep/0630-buildings-outdoors only): buildings of one workshop on the terrain."""
import math
import time

import numpy as np
import pytest

from fresing_render.core import terrain as T
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S


def _site():
    ws = W.rectangle(26.0, 20.0, 7.0, "pitched", 10.0, name="Hall")     # the machine's hall, level 0, at 0 … 26
    S.add_building(ws, "office", at=(50.0, 10.0), turn=0.0, level=0.0)
    S.add_building(ws, "store", at=(15.0, 50.0), turn=30.0, level=0.0)
    t = T.Terrain.new(140, 140, 0.5, centre=(25, 20))
    t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=0.0, centre=(25, 20))
    return ws, t


def test_buildings_are_the_wall_groups():
    ws, _t = _site()
    bs = S.buildings(ws)
    assert len(bs) == 3
    assert sorted(round(b.area) for b in bs) == [96, 160, 520]
    hall = max(bs, key=lambda b: b.area)
    kinds = sorted(d.kind for d in hall.doors)
    assert kinds == ["door", "roller"]                 # both on the outside wall
    for d in hall.doors:                               # pointing away from the room: the wall AB at y = 0 -> -y
        assert d.out[1] == pytest.approx(-1.0)


def test_an_inside_door_gets_no_apron():
    ws = W.example()
    hall = S.buildings(ws)
    assert len(hall) == 1
    ids = {d.id for d in hall[0].doors}
    assert "o15" not in ids                            # the double door between hall and shop
    assert {"o1", "o2", "o3", "o4", "o10", "o14"} <= ids


def test_fit_level_balances_cut_and_fill_and_the_ground_follows():
    ws, t = _site()
    t0 = time.perf_counter()
    for b in S.buildings(ws):
        if b.area < 500:                               # the hall (machine) stays at 0
            f = S.fit_level(t, b)
            assert abs(f.cut - f.fill) < 0.05 * max(f.cut + f.fill, 1.0)
            S.set_level(ws, b, f.level)
    done = S.sync(t, ws)
    took = time.perf_counter() - t0
    assert len(done["added"]) == 3 and took < 3.0
    for b in S.buildings(ws):
        X, Y = S._samples(b.polys, 0.25, b.wall_half + S.MARGIN - 0.3)
        H = t.height(X, Y)
        # everywhere round the walls and under the building: the ground under the floor
        assert float(np.max(H)) <= b.level - 0.02 - 0.01 + 1e-4      # at most an apron's top, never the floor
        assert float(np.min(H)) >= b.level - S.STEP_DOWN - 0.02


def test_aprons_on_their_slope_and_the_ground_never_above_them():
    ws, t = _site()
    S.sync(t, ws)
    hall = max(S.buildings(ws), key=lambda b: b.area)
    for a in S.aprons(hall):
        c = a.corners()
        xs = np.linspace(0.05, 0.95, 9)
        P = [(c[0][0] + (c[2][0] - c[0][0]) * u, c[0][1] + (c[2][1] - c[0][1]) * v) for u in xs for v in xs]
        X = np.array([p[0] for p in P]); Y = np.array([p[1] for p in P])
        s, _t = a.local(X, Y)
        top = a.z0 + (a.z1 - a.z0) * s / a.depth
        assert np.all(t.height(X, Y) <= top + 1e-6)
        assert np.all(t.height(X, Y) >= top - 0.06)
    roller = next(a for a in S.aprons(hall) if a.depth == 6.0)
    assert roller.z1 < roller.z0


def test_move_a_building_moves_only_its_stamp_and_leaves_no_mark():
    ws, t = _site()
    before = t.h.copy()
    S.sync(t, ws)
    store = min(S.buildings(ws), key=lambda b: b.area)
    S.move_building(ws, store, 8.0, -4.0, turn=15.0)
    done = S.sync(t, ws)
    assert done["moved"] == [f"bld {store.id}"] and not done["added"] and not done["removed"]
    S.remove_building = None
    # take every building away: the user's ground comes back bit for bit
    ws2 = W.Workshop()
    S.sync(t, ws2)
    assert np.array_equal(t.h, before)


def test_a_yard_follows_the_ground_within_its_grade():
    ws, t = _site()
    poly = [(-2.0, -14.0), (28.0, -14.0), (28.0, -1.0), (-2.0, -1.0)]
    plane = S.fit_yard(t, poly, at=(13.0, -1.0, -0.02 - S.STEP_DOWN + 0.13))
    yid = S.add_yard(ws, poly, "asphalt", plane)
    assert math.hypot(plane[1], plane[2]) <= S.YARD_GRADE + 1e-9
    S.sync(t, ws)
    p = S.site_parts(ws)[f"yard {yid}"]
    assert len(p.N) >= 2 + 4
    X = np.array([5.0, 20.0]); Y = np.array([-8.0, -5.0])
    c, gx, gy = plane
    assert np.allclose(t.height(X, Y), c + gx * X + gy * Y - 0.01, atol=0.02)


def test_mixed_levels_are_named():
    ws, _t = _site()
    hall = max(S.buildings(ws), key=lambda b: b.area)
    ws.room(hall.rooms[0]).more["level"] = 1.0
    ws.walls.append(W.Wall("wx", ws.walls[0].a, ws.walls[0].a, 0.3)) if False else None
    assert not S.problems(ws)                          # one room: one level
    ex = W.example()
    ex.room("shop").more["level"] = 0.5
    assert "different levels" in S.problems(ex)[0]


def test_the_store_survives_with_building_stamps():
    ws, t = _site()
    S.sync(t, ws)
    t2 = T.from_store(T.store_text(t))
    assert np.array_equal(t2.h, t.h)


def test_part_levels_name_every_part():
    ws, _t = _site()
    office = [b for b in S.buildings(ws) if b.name == "Office"][0]
    S.set_level(ws, office, 2.0)
    names = W.part_names(ws, "full")
    lv = S.part_levels(ws, names)
    assert lv[f"roof {office.rooms[0]}"] == 2.0
    assert lv[f"wall {office.walls[0]}"] == 2.0
    assert all(v in (0.0, 2.0) for v in lv.values())


def test_a_second_fit_gives_the_same_level():
    ws, t = _site()
    office = [b for b in S.buildings(ws) if b.name == "Office"][0]
    f1 = S.fit_level(t, office)
    S.set_level(ws, office, f1.level)
    S.sync(t, ws)
    office = [b for b in S.buildings(ws) if b.name == "Office"][0]
    f2 = S.fit_level(t, office, own=f"bld {office.id}")
    assert f2.level == pytest.approx(f1.level, abs=1e-3)
    f3 = S.fit_level(t, office)                       # without leaving its own stamp out it reads its own ground
    assert abs(f3.level - f1.level) > 0.005           # (R4: measured 1.396 -> 1.407 m – the aprons are read)
