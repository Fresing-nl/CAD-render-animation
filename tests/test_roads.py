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
    R.add(t, R.new("street", [(0, -16), (5, 30), (20, 60)], id="side"))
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

    def walk(mm):                                                   # the pavement's area: the mouth opens it
        co = mm["co"]
        q = co[mm["faces"]][:, :, :2]
        d1, d2 = q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]
        return float((0.5 * np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]))[mm["mat"] == R.MAT_WALK].sum())
    assert walk(m) < walk(full) - 5.0 and (m["mark"] == 0).any()


def test_lane_lines_and_mesh():
    t = flat()
    r = R.add(t, R.new("road", [(-40, 0), (0, 10), (40, 0)], id="r"))
    right = R.lane_line(r, 1)
    s, o, a, near = r.locate(right[:, 0], right[:, 1])
    assert np.allclose(o, -r.width / 4, atol=1e-3)
    m = R.mesh(r)
    assert m["co"].shape[1] == 3 and m["faces"].max() < len(m["co"]) and set(m["mat"]) == {R.MAT_ASPHALT}
    assert R.mesh(R.new("track", [(-40, 0), (40, 0)])) is None


# ---- task 0629a: the line's loops and end directions (DRIVE-API §6) ------------------------------------------------

def test_a_loop_closes_smoothly_and_is_c2_at_its_first_point():
    import math
    pts = [(20 * math.cos(a), 20 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    ln = C.Line(pts, closed=True)
    assert np.array_equal(ln.xy[0], ln.xy[-1]) and len(ln.knot_s) == 8
    r = np.sqrt((ln.xy ** 2).sum(1))
    assert r.max() - r.min() < 0.05
    assert abs(ln.k[0] - ln.k[-1]) < 1e-9 and np.allclose(ln.t[0], ln.t[-1])
    with pytest.raises(ValueError):
        C.Line([(0, 0), (1, 0)], closed=True)
    with pytest.raises(ValueError):
        C.Line(pts, closed=True, start_dir=(1, 0))


def test_end_directions_clamp_the_ends():
    ln = C.Line([(0, 0), (20, 0), (40, 10)], start_dir=(0, 3), end_dir=(1, 0))
    assert np.allclose(ln.t[0], (0, 1)) and np.allclose(ln.t[-1], (1, 0))
    free = C.Line([(0, 0), (20, 0), (40, 10)])
    assert abs(free.k[0]) < 1e-9 and abs(free.k[-1]) < 1e-9          # natural ends: no bend at the end
    with pytest.raises(ValueError):
        C.Line([(0, 0), (20, 0)], start_dir=(0, 0))


def test_at_gives_place_direction_and_bend():
    ln = C.Line([(0, 0), (50, 0)])
    xy, tg, k = ln.at(np.array([-5.0, 25.0, 80.0]))
    assert np.allclose(xy, [(0, 0), (25, 0), (50, 0)]) and np.allclose(tg, [(1, 0)] * 3) and np.allclose(k, 0)


def test_points_on_one_spot_count_once():
    a = C.Line([(0, 0), (0, 0), (10, 0), (10, 0), (20, 5)])
    b = C.Line([(0, 0), (10, 0), (20, 5)])
    assert np.array_equal(a.xy, b.xy)
    with pytest.raises(ValueError):
        C.Line([(3, 3), (3, 3)])


# ---- task 0629a: kinds, lanes, paint ------------------------------------------------------------------------------

def test_the_kinds_of_the_owner():
    assert list(R.KINDS) == ["yard", "lane", "road", "street", "track", "farm", "motorway"]      # (0629e: the last)
    for k in R.KINDS:
        r = R.new(k, [(-30, 0), (30, 0)], id=k)
        r.check()
        assert r.drive == "right"
    with pytest.raises(T.TerrainError):
        R.new("autobahn", [(0, 0), (10, 0)])
    with pytest.raises(T.TerrainError):
        R.new("road", [(0, 0), (10, 0)], colour="red")


def test_a_farm_track_has_grass_in_the_middle_and_gravel_wheel_tracks():
    t = flat()
    r = R.add(t, R.new("farm", [(-40, 0), (40, 0)], id="f"))
    sh = t.shares_at(np.zeros(3), np.array([0.0, 1.0, 3.0]))
    assert sh[0, r.middle_slot] == pytest.approx(1.0)
    assert sh[1, r.slot] == pytest.approx(1.0, abs=1e-6)
    assert sh[2, r.shoulder_slot] == pytest.approx(1.0, abs=1e-6)
    assert np.allclose(sh.sum(-1), 1.0)
    assert R.mesh(r) is None


def test_lanes_follow_the_driving_side():
    t = flat()
    r = R.add(t, R.new("road", [(-40, 0), (40, 0)], id="r"))
    assert R.lane_offset(r, 1) == pytest.approx(-r.width / 4) and R.lane_offset(r, -1) == pytest.approx(r.width / 4)
    R.move(t, "r", drive="left")
    assert R.lane_offset(r, 1) == pytest.approx(r.width / 4)
    back = R.lane_line(r, -1)
    assert back[0, 0] > back[-1, 0]                                  # driven the other way
    one = R.add(t, R.new("lane", [(-40, 30), (40, 30)], id="l"))
    assert R.lane_offset(one, 1) == 0.0
    for bad in (0, 2, True):
        with pytest.raises(T.TerrainError):
            R.lane_offset(one, bad)
    with pytest.raises(T.TerrainError):
        R.move(t, "r", drive="middle")


# ---- task 0629a: crossings are refused, overlaps are named ---------------------------------------------------------

def test_two_roads_crossing_without_a_join_are_refused_in_words():
    t = flat()
    R.add(t, R.new("road", [(-50, 0), (50, 0)], id="a"))
    before = t.h.copy()
    with pytest.raises(T.TerrainError, match="crosses 'a'"):
        R.add(t, R.new("road", [(0, -50), (0, 50)], id="b"))
    assert t.stamp("b") is None and np.array_equal(t.h, before)
    b = R.add(t, R.new("road", [(0, 10), (0, 50)], id="b"))
    with pytest.raises(T.TerrainError, match="crosses 'a'"):
        R.drag_point(t, "b", 0, (0, -30))
    assert t.stamp("b").points == b.points


def test_a_road_crossing_itself_is_refused():
    t = flat()
    with pytest.raises(T.TerrainError, match="cannot cross itself"):
        R.add(t, R.new("lane", [(-40, -40), (40, 40), (40, -40), (-40, 40)], id="x"))


def test_a_road_on_top_of_another_is_named():
    t = flat()
    R.add(t, R.new("road", [(-50, 0), (50, 0)], id="a"))
    b = R.add(t, R.new("road", [(-50, 4), (50, 4)], id="b"))
    assert any("on top of 'a'" in p for p in R.problems(t, b))


# ---- task 0629a: joins ------------------------------------------------------------------------------------------------

def _tee(t):
    R.add(t, R.new("street", [(-50, 0), (50, 0)], id="main"))
    R.add(t, R.new("street", [(0, 6), (0, 50)], id="side"))
    R.join(t, "side", 0, "main")
    return t.stamp("main"), t.stamp("side")


def _mouth_step(t, main, side):
    """The largest height step across a side road's mouth: along the main road's edge, as wide as the side road."""
    p = np.array(side.points[0])
    s, o, a, near = main.locate(p[None, 0], p[None, 1])
    _xy, tg, _k = main.line().at(s)
    w = np.linspace(-side.half + 0.2, side.half - 0.2, 21)
    xs, ys = p[0] + tg[0, 0] * w, p[1] + tg[0, 1] * w
    s, o, a, near = main.locate(xs, ys)
    return float(np.abs(t.height_fine(xs, ys) - main.section(s, np.clip(o, -main.half, main.half))).max())


def test_join_refusals_in_words():
    t = flat()
    main, side = _tee(t)
    with pytest.raises(T.TerrainError, match="cannot join itself"):
        R.join(t, "side", 1, "side")
    with pytest.raises(T.TerrainError, match="joins 'main'|already joins"):
        R.join(t, "main", 0, "side")
    with pytest.raises(T.TerrainError, match="no road 'gone'"):
        R.join(t, "side", -1, "gone")
    R.add(t, R.new("lane", [(80, 0), (80, 50)], id="far"))
    with pytest.raises(T.TerrainError, match="past its end|from 'main'"):
        R.join(t, "far", 0, "main")
    R.add(t, R.new("lane", [(-30, 40), (-30, 8)], id="near"))
    with pytest.raises(T.TerrainError, match="end"):
        R.join(t, "near", 0, "main")                                     # its START is far away
    R.join(t, "near", -1, "main")
    assert t.stamp("near").joins == ("", "main")


def test_a_joined_end_follows_its_main_road():
    t = site()
    R.add(t, R.new("street", PTS, id="main"))
    R.add(t, R.new("street", [(0, -12), (5, 30), (20, 60)], id="side"))
    R.join(t, "side", 0, "main")
    main, side = t.stamp("main"), t.stamp("side")
    assert _mouth_step(t, main, side) < 0.02
    R.move(t, "main", points=tuple((x, y - 4) for x, y in PTS), width=8.0)
    assert side.joins[0] == "main"
    s, o, a, near = main.locate(np.array([side.points[0][0]]), np.array([side.points[0][1]]))
    assert abs(abs(float(o[0])) - (main.half - R.JOIN_IN)) < 1e-4
    assert _mouth_step(t, main, side) < 0.02
    R.drag_point(t, "side", 0, (15, -20))                                # a joined end slides along its road
    s, o, a, near = main.locate(np.array([side.points[0][0]]), np.array([side.points[0][1]]))
    assert abs(abs(float(o[0])) - (main.half - R.JOIN_IN)) < 1e-4 and float(s[0]) > 0


def test_removing_a_main_road_lets_its_side_roads_go():
    t = flat()
    main, side = _tee(t)
    R.remove(t, "main")
    side = t.stamp("side")
    assert side.joins == ("", "") and side.ends == ((), ()) and side.tier == 0 and side.pins == ()
    R.add(t, R.new("street", [(-50, 0), (50, 0)], id="main"))
    R.join(t, "side", 0, "main")
    R.unjoin(t, "side", 0)
    assert t.stamp("side").joins == ("", "")


def test_side_roads_of_side_roads_and_both_ends_joined():
    t = flat()
    main, side = _tee(t)
    R.add(t, R.new("lane", [(-1, 25), (-30, 25)], id="twig"))
    R.join(t, "twig", 0, "side")
    assert t.stamp("twig").tier == 2 and t.stamp("twig").order > side.order
    R.add(t, R.new("lane", [(20, 6), (25, 30), (30, 6)], id="loop"))
    R.join(t, "loop", 0, "main")
    R.join(t, "loop", -1, "main")
    lp = t.stamp("loop")
    assert lp.joins == ("main", "main") and lp.tier == 1
    R.move(t, "main", width=9.0)
    assert _mouth_step(t, t.stamp("main"), t.stamp("side")) < 0.02
    with pytest.raises(T.TerrainError):
        R.join(t, "main", 0, "twig")


def test_a_join_to_a_gravel_track():
    t = flat()
    R.add(t, R.new("track", [(-50, 0), (50, 0)], id="g"))
    R.add(t, R.new("road", [(0, 5), (0, 50)], id="r"))
    R.join(t, "r", 0, "g")
    assert _mouth_step(t, t.stamp("g"), t.stamp("r")) < 0.02
    assert R.mesh(t.stamp("g"), R.roads(t)) is None and R.mesh(t.stamp("r"), R.roads(t)) is not None


# ---- task 0629a: pins, points, follow --------------------------------------------------------------------------------

def test_pin_turns_follow_off_and_unpin_keeps_it():
    t = site()
    R.add(t, R.new("road", PTS, id="r"))
    R.pin(t, "r", 2, 4.0)
    r = t.stamp("r")
    assert not r.follow and dict(r.pins) == {2: 4.0}
    assert float(r.z_centre(np.array([r.line().knot_s[2]]))[0]) == pytest.approx(4.0, abs=0.02)
    R.unpin(t, "r", 2)
    assert r.pins == () and not r.follow
    with pytest.raises(T.TerrainError):
        R.pin(t, "r", 99, 1.0)
    main, side = _tee(flat_t := flat())
    with pytest.raises(T.TerrainError, match="lies on 'main'"):
        R.pin(flat_t, "side", 0, 3.0)


def test_insert_and_delete_points_carry_pins_and_joins():
    t = flat()
    main, side = _tee(t)
    R.pin(t, "side", 1, 0.5)
    R.insert_point(t, "side", 1, (0, 25))
    assert dict(t.stamp("side").pins)[2] == 0.5 and t.stamp("side").joins[0] == "main"
    R.delete_point(t, "side", 1)
    assert dict(t.stamp("side").pins)[1] == 0.5
    R.insert_point(t, "side", 1, (0, 25))
    R.delete_point(t, "side", 0)                                         # the joined end goes: so does its join
    side = t.stamp("side")
    assert side.joins == ("", "") and side.points[0] == (0.0, 25.0) and dict(side.pins) == {1: 0.5}
    R.insert_point(t, "side", 0, (0, 12))
    assert len(t.stamp("side").points) == 3


def test_a_road_keeps_two_points():
    t = flat()
    R.add(t, R.new("lane", [(-20, 0), (20, 0)], id="l"))
    with pytest.raises(T.TerrainError, match="two points"):
        R.delete_point(t, "l", 0)


# ---- task 0629a: the pad, saving ------------------------------------------------------------------------------------

def test_a_road_across_the_pad_is_named():
    t = flat()
    t.add_stamp(T.Pad(rect=(-5, -5, 5, 5), z=0.5))
    r = R.add(t, R.new("yard", [(-40, 0), (40, 0)], id="y"))
    assert any("pad" in p for p in R.problems(t, r))
    assert float(t.height_fine(np.array([0.0]), np.array([0.0]))[0]) == pytest.approx(0.5)


def test_store_round_trip_with_three_roads_and_a_join():
    t = site()
    R.add(t, R.new("street", PTS, id="main"))
    R.add(t, R.new("street", [(0, -12), (5, 30), (20, 60)], id="side"))
    R.join(t, "side", 0, "main")
    R.add(t, R.new("farm", [(-100, 60), (-20, 70)], id="farm"))
    u = T.from_store(T.store_text(t))
    assert np.array_equal(u.h, t.h) and np.array_equal(u.shares, t.shares)
    for rid in ("main", "side", "farm"):
        assert u.stamp(rid).to_data() == t.stamp(rid).to_data()
    R.move(u, "main", width=7.5)                                         # the copy still works the same
    R.move(t, "main", width=7.5)
    assert np.array_equal(u.h, t.h)


# ---- task 0629a: the golden heights ---------------------------------------------------------------------------------

GOLDEN = __import__("pathlib").Path(__file__).parent / "data" / "roads_golden.json"


def golden_site():
    t = site(amp=10.0)
    R.add(t, R.new("road", PTS, id="road"))
    R.add(t, R.new("street", [(-60, 60), (0, 40), (60, 60)], id="main"))
    R.add(t, R.new("street", [(5, 30), (10, 0), (8, -14)], id="side"))
    R.join(t, "side", 0, "main")
    R.add(t, R.new("track", [(-110, 0), (-80, 70)], id="track"))
    return t


def golden_values(t):
    xs = np.linspace(-115, 115, 47)
    ys = np.linspace(-75, 75, 31)
    X, Y = np.meshgrid(xs, ys)
    out = {"grid": t.height_fine(X, Y).round(9).ravel().tolist()}
    for r in R.roads(t):
        ln = r.line()
        out[r.id] = {"levels": [round(v, 9) for v in r.levels], "reach": r.reach,
                     "points": [list(p) for p in r.points], "length": round(ln.length, 9)}
    return out


def test_golden_heights_do_not_move():
    """A change that moves the ground of a fixed road on a fixed site fails here. On purpose: write it again with
    ``PYTHONPATH=. python tests/test_roads.py --write`` and say why in the report."""
    import json
    want = json.loads(GOLDEN.read_text())
    got = golden_values(golden_site())
    assert set(got) == set(want)
    assert np.allclose(got["grid"], want["grid"], rtol=0, atol=1e-6)
    for rid in got:
        if rid == "grid":
            continue
        assert np.allclose(got[rid]["levels"], want[rid]["levels"], rtol=0, atol=1e-6), rid
        assert np.allclose(got[rid]["points"], want[rid]["points"], rtol=0, atol=1e-9), rid
        assert got[rid]["reach"] == pytest.approx(want[rid]["reach"], abs=1e-6)


if __name__ == "__main__":
    import json
    import sys
    if "--write" in sys.argv:
        GOLDEN.write_text(json.dumps(golden_values(golden_site())) + "\n")
        print("wrote", GOLDEN)


# ---- task 0629a: Stamp.areas / Terrain.refresh_areas ---------------------------------------------------------------

def test_a_diagonal_road_refreshes_its_corridor_only_and_the_ground_is_exact():
    t = T.Terrain.new(260, 260)
    t.hills(amp=6.0, scale=60, seed=2, keep_flat=0)
    t.take_dirty()
    R.add(t, R.new("road", [(-120, -120), (0, -10), (120, 120)], id="d"))
    first = set(t.take_dirty())
    R.drag_point(t, "d", 1, (5, -20))
    moved = set(t.take_dirty())
    assert len(moved) < 0.8 * len(t.tile_ids()) and len(first) < 0.8 * len(t.tile_ids())
    h = t.h.copy()
    t.refresh_all()                                                   # every point worked out from scratch
    assert np.array_equal(h, t.h)
    t.remove_stamp("d")
    h = t.h.copy()
    t.refresh_all()
    assert np.array_equal(h, t.h)
    assert T.Stamp.areas(T.Pad()) == [T.Pad().bounds()]


def test_a_roads_kind_comes_back_from_the_store():
    """Task 0629c: the stamp's own kind ("road") was written over it, so every road read back was a "yard"."""
    t = T.Terrain(step=1.0, tiles=(-1, -1, 1, 1))
    for n, kind in enumerate(R.KIND_ORDER):
        R.add(t, R.new(kind, ((-50.0, 20.0 * n - 50.0), (50.0, 20.0 * n - 50.0)), id=f"r{n}"))
    u = T.Terrain.from_data(*t.to_data())
    assert [r.kind for r in R.roads(u)] == list(R.KIND_ORDER)
    assert [st.to_data() for st in u.stamps] == [st.to_data() for st in t.stamps]
