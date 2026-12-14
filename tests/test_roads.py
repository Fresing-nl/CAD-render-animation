"""Prep 0629 prototype: roads as terrain stamps (``core/roads.py``, ``core/path_c2.py``). Written from the design
(``tasks/0629_prep/DESIGN.md``); the build task's independent tester adds its own."""

import numpy as np
import pytest

from fresing_render.core import path_c2 as C
from fresing_render.core import roads as R
from fresing_render.core import terrain as T

PTS = [(-100, -40), (-60, -30), (-20, -20), (20, -18), (60, -30), (100, -38)]


def site(amp=8.0):
    t = T.Terrain.new(240, 160)
    t.hills(amp=amp, scale=60, seed=5, keep_flat=0)
    t.take_dirty()
    return t


def flat():
    t = T.Terrain.new(120, 120)
    t.take_dirty()
    return t


# ---- the line ------------------------------------------------------------------------------------------------------

def test_line_goes_through_its_points_and_is_the_same_every_time():
    a = C.Line(PTS)
    b = C.Line([tuple(p) for p in PTS])
    assert np.array_equal(a.xy, b.xy) and np.array_equal(a.k, b.k)
    for p, s in zip(PTS, a.knot_s):
        q = np.array([np.interp(s, a.s, a.xy[:, 0]), np.interp(s, a.s, a.xy[:, 1])])
        assert np.hypot(*(q - p)) < 1e-9
    assert np.allclose(np.hypot(a.t[:, 0], a.t[:, 1]), 1.0)


def test_helper_points_keep_a_long_straight_straight():
    pts = [(0, 0), (100, 0), (106, 6), (106, 12)]          # a long straight into a tight corner
    P, idx = C.helpers(pts)
    assert (idx == -1).sum() == 3 and list(idx[idx >= 0]) == [0, 1, 2, 3]
    with_h = C.Line(pts)
    bow = np.abs(with_h.xy[(with_h.xy[:, 0] > 5) & (with_h.xy[:, 0] < 95), 1]).max()
    assert bow < 0.15                                   # DRIVE-API §7.1: 9.5 cm left


# ---- shape -----------------------------------------------------------------------------------------------------------

def test_carriageway_is_the_roads_own_surface_with_its_crown():
    t = flat()
    r = R.add(t, R.new("road", [(-40, 0), (40, 0)], id="r"))
    z = t.height_fine(np.array([0.0, 0.0, 0.0]), np.array([0.0, 1.75, 3.5]))
    assert z[0] == pytest.approx(0.0, abs=1e-9)
    assert z[1] == pytest.approx(-r.camber * 1.75, abs=1e-9)
    assert z[2] == pytest.approx(-r.camber * 3.5, abs=1e-9)


def test_a_kerb_is_a_real_step_on_the_fine_points():
    t = flat()
    r = R.add(t, R.new("street", [(-40, 0), (40, 0)], id="s"))
    y = np.array([r.half - 0.01, r.half + 0.01])
    z = t.height_fine(np.zeros(2), y)
    assert z[1] - z[0] == pytest.approx(r.kerb_h, abs=1e-3)


def test_remove_and_move_leave_no_mark():
    t = site()
    h0, p0 = t.h.copy(), t.shares.copy()
    R.add(t, R.new("road", PTS, id="r"))
    assert not np.array_equal(t.h, h0)
    R.move(t, "r", points=tuple((x, y + 30) for x, y in PTS))
    t.remove_stamp("r")
    assert np.array_equal(t.h, h0) and np.array_equal(t.shares, p0)


def test_grade_stays_within_the_kinds_limit_on_hills():
    t = site(amp=14.0)
    r = R.add(t, R.new("road", PTS, id="r"))
    ln = r.line()
    z = r.z_centre(ln.s)
    grade = np.abs(np.diff(z)) / np.diff(ln.s)
    assert grade.max() <= r.max_grade * 1.05


def test_a_pin_holds_its_height():
    t = site()
    r = R.add(t, R.new("road", PTS, id="r", pins=((2, 3.0),)))
    s2 = r.line().knot_s[2]
    assert float(r.z_centre(np.array([s2]))[0]) == pytest.approx(3.0, abs=0.02)


def test_banks_have_their_slopes_and_end_on_the_ground():
    t = flat()
    t.dab("lower", 0, 0, 60, 4.0)                       # a valley the road crosses on a fill
    t.dab("raise", 0, 0, 1, 0.0)
    r = R.add(t, R.new("yard", [(-40, 0), (40, 0)], id="y", pins=((0, 0.0), (1, 0.0)), max_grade=0.002))
    zc = float(r.z_centre(np.array([40.0]))[0])
    ze = float(r.outer_z(np.array([40.0]))[0])
    g = float(R.ground_under(t, r, np.array([0.0]), np.array([r.outer + 1.0]))[0])
    assert g < ze - 1.0                                  # the ground is well below: a fill bank
    z1 = float(t.height_fine(np.array([0.0]), np.array([r.outer + 1.0]))[0])
    assert z1 == pytest.approx(ze - 1.0 / r.fill, abs=1e-6)
    far = r.outer + r.reach + 1.5
    zf = float(t.height_fine(np.array([0.0]), np.array([far]))[0])
    assert zf == pytest.approx(float(R.ground_under(t, r, np.array([0.0]), np.array([far]))[0]), abs=1e-9)
    assert zc > ze


def test_a_brush_beside_the_road_moves_the_bank_not_the_road():
    t = site()
    r = R.add(t, R.new("road", PTS, id="r"))
    levels = r.levels
    ln = r.line()
    i = len(ln.s) // 2
    nx, ny = -ln.t[i, 1], ln.t[i, 0]
    px, py = ln.xy[i] + np.array([nx, ny]) * (r.outer + 3.0)
    before = float(t.height(px, py))
    t.dab("raise", px, py, 2.0, 1.0)
    assert r.levels == levels and r._stale
    assert float(t.height(px, py)) != before
    assert R.fit_stale(t) == ["r"] and not r._stale


def test_paint_asphalt_on_the_carriageway_gravel_on_the_shoulder():
    t = flat()
    r = R.add(t, R.new("road", [(-40, 0), (40, 0)], id="r"))
    sh = t.shares_at(np.array([0.0, 0.0, 0.0]), np.array([0.0, r.half + r.shoulder / 2, r.outer + 3]))
    assert sh[0, r.slot] == pytest.approx(1.0) and sh[1, r.shoulder_slot] == pytest.approx(1.0)
    assert sh[2, 0] == pytest.approx(1.0)
    assert np.allclose(sh.sum(-1), 1.0)


def test_keep_clears_the_corridor_and_the_reach():
    t = flat()
    r = R.add(t, R.new("road", [(-40, 0), (40, 0)], id="r"))
    y = np.array([0.0, r.outer + 1.0, r.outer + 3.0, r.outer + 6.0])
    k0 = r.keep(np.zeros(4), y)
    k4 = r.keep(np.zeros(4), y, reach=4.0)
    assert k0[0] == 0 and k0[2] == 1 and k4[2] == 0 and k4[3] == 1


def test_the_same_calls_give_the_same_ground():
    a, b = site(), site()
    R.add(a, R.new("road", PTS, id="r"))
    R.add(b, R.new("road", PTS, id="r"))
    assert np.array_equal(a.h, b.h) and np.array_equal(a.shares, b.shares)


# ---- saving ----------------------------------------------------------------------------------------------------------

def test_store_round_trip_and_refusals():
    t = site()
    R.add(t, R.new("street", PTS, id="s"))
    u = T.from_store(T.store_text(t))
    assert np.array_equal(u.h, t.h)
    assert set(u.stamp("s").to_data()) == set(t.stamp("s").to_data())
    assert "_line" not in t.stamp("s").to_data() and "order" not in t.stamp("s").to_data()
    with pytest.raises(T.TerrainError):
        t.move_stamp("s", width=0.2)
    with pytest.raises(T.TerrainError):
        t.move_stamp("s", markings="zebra")
    assert t.stamp("s").width == R.KINDS["street"].width


# ---- joins -----------------------------------------------------------------------------------------------------------

def test_a_side_road_joins_without_a_step():
    t = site()
    main = R.add(t, R.new("street", PTS, id="main"))
    R.add(t, R.new("street", [(0, 0), (5, 30), (20, 60)], id="side"))
    R.join(t, "side", 0, "main")
    side = t.stamp("side")
    assert side.order > main.order and side.joins[0] == "main"
    # along the mouth, the side road's surface meets the main road's within 2 cm
    p = np.array(side.points[0])
    ln = side.line()
    d = ln.t[0]
    across = np.array([-d[1], d[0]])
    xs = p[0] + across[0] * np.linspace(-2.5, 2.5, 11)
    ys = p[1] + across[1] * np.linspace(-2.5, 2.5, 11)
    z_side = t.height_fine(xs, ys)
    s, o, a, near = main.locate(xs, ys)
    z_main = main.section(s, np.clip(o, -main.half, main.half))     # its carriageway: the kerb drops here
    assert np.abs(z_side - z_main).max() < 0.02
    m = R.mesh(main, R.roads(t))
    full = R.mesh(main, [])
    assert len(m["faces"]) < len(full["faces"]) and (m["mark"] == 0).any()


def test_lane_lines_and_mesh():
    t = flat()
    r = R.add(t, R.new("road", [(-40, 0), (0, 10), (40, 0)], id="r"))
    right = R.lane_line(r, 1)
    s, o, a, near = r.locate(right[:, 0], right[:, 1])
    assert np.allclose(o, -r.width / 4, atol=1e-3)
    m = R.mesh(r)
    assert m["co"].shape[1] == 3 and m["faces"].max() < len(m["co"]) and set(m["mat"]) == {R.MAT_ASPHALT}
    assert R.mesh(R.new("track", [(-40, 0), (40, 0)])) is None
