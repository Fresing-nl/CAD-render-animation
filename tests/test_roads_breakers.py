"""Task 0629a – the independent tester's cases: trying to break ``core/roads.py`` and ``core/path_c2.py``.

Written from ``tasks/0629_prep/DESIGN.md`` and the brief (``tasks/0629-roads.md`` 0629a) by an agent that did not
write the code. Tests that fail are findings: nothing here is marked xfail. Pure Python + NumPy, no Blender.
"""

from __future__ import annotations

import time
import warnings

import numpy as np
import pytest

from fresing_render.core import path_c2 as C
from fresing_render.core import roads as R
from fresing_render.core import terrain as T


# ---- helpers -------------------------------------------------------------------------------------------------------

def _site(w=200.0, d=200.0, hills=0.0, **kw):
    t = T.Terrain.new(w, d, **kw)
    if hills:
        t.hills(amp=hills, scale=50, keep_flat=0)
    return t


def _finite(*arrays) -> bool:
    return all(np.isfinite(np.asarray(a, float)).all() for a in arrays)


def _snapshot(t):
    return t.h.copy(), t.shares.copy(), {r.id: R._settings(r) for r in R.roads(t)}


def _same(t, snap) -> bool:
    h, s, sett = snap
    now = {r.id: R._settings(r) for r in R.roads(t)}
    return np.array_equal(h, t.h) and np.array_equal(s, t.shares) and sett == now


def _full_refresh_equal(t) -> bool:
    """The ground as worked out piece by piece equals the ground worked out again everywhere."""
    h, s = t.h.copy(), t.shares.copy()
    t.refresh_all()
    return np.array_equal(h, t.h) and np.array_equal(s, t.shares)


def _end_on_main(side, main, k=-1):
    p = side.points[k]
    _s, o, a, _n = main.locate(np.array([p[0]]), np.array([p[1]]), far=1e9)
    return abs(float(o[0])), float(a[0])


def _mouth_step(t, side, inset=0.3, back=6.0, into=4.0):
    """The largest height jump between samples 1 cm apart on lines along the side road's carriageway, from ``back``
    metres before its joined end to ``into`` metres into the main road."""
    ln = side.line()
    c, tg, _k = ln.at(np.array([ln.length]))
    n = np.array([-tg[0, 1], tg[0, 0]])
    worst = 0.0
    for o in np.linspace(-(side.half - inset), side.half - inset, 9):
        d = np.linspace(-back, into, int(round((back + into) * 100)) + 1)
        x = c[0, 0] + tg[0, 0] * d + n[0] * o
        y = c[0, 1] + tg[0, 1] * d + n[1] * o
        worst = max(worst, float(np.abs(np.diff(t.height_fine(x, y))).max()))
    return worst


def _grade(road):
    ln = road.line()
    s = np.linspace(0.0, ln.length, 2001)
    z = road.z_centre(s)
    return float((np.abs(np.diff(z)) / np.diff(s)).max())


def _main_and_side(main_kind="road", side_kind="lane", hills=4.0, main_pts=((-80, 0), (80, 0)),
                   side_pts=((0, 70), (0, 10)), **side_kw):
    t = _site(hills=hills)
    R.add(t, R.new(main_kind, main_pts, id="m"))
    R.add(t, R.new(side_kind, side_pts, id="s", **side_kw))
    R.join(t, "s", -1, "m")
    return t


# ---- path_c2: the line ---------------------------------------------------------------------------------------------

def test_line_out_and_back_has_no_nan():
    """Three clicks out and straight back (0,0) → (50,0) → (0,0): the tangent at the turn is 0/0. The line must be
    refused in words or stay finite – never NaN tangents / curvature."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            ln = C.Line([(0, 0), (50, 0), (0, 0)])
        except ValueError:
            return
    assert _finite(ln.xy, ln.t, ln.k), "the line's tangents / curvature hold NaN"
    assert not np.isnan(ln.tightest())


def test_closed_loop_through_collinear_points_has_no_nan():
    """A loop (``closed=True``) through three points on one line: refused or finite, never NaN."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            ln = C.Line([(0, 0), (50, 0), (100, 0)], closed=True)
        except ValueError:
            return
    assert _finite(ln.xy, ln.t, ln.k)


def test_line_knot_s_has_one_station_per_clicked_point():
    """``knot_s`` is documented as 's at every clicked point'. Two clicks on one spot (consecutive) are one point
    of the curve, but the road's pins count the clicked points – one station each is needed."""
    ln = C.Line([(0, 0), (0, 0), (50, 0)])
    assert len(ln.knot_s) == 3


def test_line_loop_and_end_directions():
    """A loop ends on its first point, is refused with end directions, refuses two points; ``start_dir`` /
    ``end_dir`` clamp the end tangents (even pointing back), a zero direction is refused."""
    loop = C.Line([(0, 0), (40, 0), (40, 30), (0, 30)], closed=True)
    assert np.allclose(loop.xy[-1], loop.xy[0])
    assert np.allclose(loop.t[-1], loop.t[0], atol=1e-9)
    assert _finite(loop.xy, loop.t, loop.k)
    with pytest.raises(ValueError):
        C.Line([(0, 0), (40, 0), (40, 30)], closed=True, start_dir=(1, 0))
    with pytest.raises(ValueError):
        C.Line([(0, 0), (40, 0), (0, 0)], closed=True)       # last = first → two points
    ln = C.Line([(0, 0), (50, 0)], start_dir=(0, 1), end_dir=(0, -1))
    assert np.allclose(ln.t[0], (0, 1), atol=1e-9) and np.allclose(ln.t[-1], (0, -1), atol=1e-9)
    back = C.Line([(0, 0), (50, 0)], start_dir=(-1, 0))
    assert np.allclose(back.t[0], (-1, 0), atol=1e-9) and _finite(back.xy, back.t, back.k)
    with pytest.raises(ValueError):
        C.Line([(0, 0), (50, 0)], start_dir=(0, 0))
    with pytest.raises(ValueError):
        C.Line([(0, 0), (50, 0)], end_dir=(float("nan"), 1))


def test_line_tiny_span_next_to_long_one_is_finite():
    """Two clicks 2 µm apart (just above ``SAME``) beside a 50 m span: helpers, tangents and curvature stay
    finite."""
    for pts in ([(0, 0), (2e-6, 0), (50, 0)], [(0, 0), (50, 0), (50, 2e-6), (100, 0)]):
        ln = C.Line(pts)
        assert _finite(ln.xy, ln.t, ln.k, ln.s)


# ---- every refusal is a TerrainError, and a refusal changes nothing ------------------------------------------------

@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1.0, 0.0, 1e9, 61.0])
def test_bad_width_numbers_refused_and_nothing_changes(value):
    """Width NaN / inf / negative / 0 / huge through ``move`` on a joined side road: refused in words, the ground and
    every road's settings exactly as before."""
    t = _main_and_side()
    snap = _snapshot(t)
    with pytest.raises(T.TerrainError):
        R.move(t, "s", width=value)
    assert _same(t, snap)


@pytest.mark.parametrize("value", [None, "x", [1, 2]])
def test_bad_width_types_on_a_joined_road_are_terrain_errors(value):
    """Width None / a word / a list through ``move`` on a side road that is joined: must be a ``TerrainError`` (it is
    a TypeError today – ``_place`` reads ``road.outer`` before ``check`` runs), and nothing changes."""
    t = _main_and_side()
    snap = _snapshot(t)
    with pytest.raises(T.TerrainError):
        R.move(t, "s", width=value)
    assert _same(t, snap)


@pytest.mark.parametrize("value", [None, "abc", [(1, 2)], [("a", "b"), (1, 2)]])
def test_bad_points_through_move_are_terrain_errors(value):
    """Points None / a word / one point / words for numbers through ``move``: a ``TerrainError`` in words (today
    TypeError / ValueError / IndexError from ``_with_joins``), nothing changes."""
    t = _main_and_side()
    snap = _snapshot(t)
    with pytest.raises(T.TerrainError):
        R.move(t, "s", points=value)
    assert _same(t, snap)


@pytest.mark.parametrize("name,value", [("fill", "2"), ("cut", "1.5"), ("joins", None)])
def test_word_for_a_number_in_banks_or_joins_is_a_terrain_error(name, value):
    """``move(fill="2")`` / ``cut="1.5"`` pass ``check`` (it reads them with float()) and then break ``fit`` with a
    NumPy UFuncTypeError; ``joins=None`` a TypeError. All must be ``TerrainError``s, nothing changed."""
    t = _main_and_side()
    snap = _snapshot(t)
    with pytest.raises(T.TerrainError):
        R.move(t, "m", **{name: value})
    assert _same(t, snap)


@pytest.mark.parametrize("call", ["drag_none", "drag_words", "insert_none", "insert_words", "kind_list"])
def test_point_edits_with_bad_xy_are_terrain_errors(call):
    """``drag_point`` / ``insert_point`` with xy None or words, ``kind_settings`` with a list: TerrainError, not
    TypeError / ValueError."""
    t = _main_and_side()
    snap = _snapshot(t)
    with pytest.raises(T.TerrainError):
        {"drag_none": lambda: R.drag_point(t, "s", 0, None),
         "drag_words": lambda: R.drag_point(t, "s", 0, ("a", "b")),
         "insert_none": lambda: R.insert_point(t, "s", 1, None),
         "insert_words": lambda: R.insert_point(t, "s", 1, ("a", "b")),
         "kind_list": lambda: R.kind_settings([])}[call]()
    assert _same(t, snap)


def test_width_true_is_not_kept_as_a_bool():
    """``move(width=True)`` – a tick box value where a number belongs: refused, or stored as the number 1.0; today the
    road's width is the bool True (lanes refuse a bool, width does not)."""
    t = _main_and_side()
    try:
        R.move(t, "m", width=True)
    except T.TerrainError:
        return
    w = t.stamp("m").width
    assert not isinstance(w, bool) and isinstance(w, float)


@pytest.mark.parametrize("settings", [dict(lanes=0), dict(lanes=2.0), dict(drive="middle"), dict(surface=None),
                                      dict(slot=8), dict(follow=None), dict(levels=()), dict(kind="bogus"),
                                      dict(camber=0.5), dict(kerb_h=2.0), dict(middle=50.0), dict(fill=0)])
def test_other_impossible_settings_refused_and_nothing_changes(settings):
    """A handful of impossible settings through ``move``: refused in words, the ground and settings unchanged."""
    t = _main_and_side()
    snap = _snapshot(t)
    with pytest.raises(T.TerrainError):
        R.move(t, "m", refit=False, **settings)
    assert _same(t, snap)


def test_refused_join_deep_in_a_chain_changes_nothing():
    """A chain of 32 side roads (each joined to the one before: tier 32, the most allowed), then the root road joined
    to another road: every tier must go up one, so the deepest would be 33 – refused. All or nothing: today the
    refusal comes from ``_follow`` after the root and 31 side roads were already moved."""
    t = T.Terrain.new(260, 260, centre=(90, 90))
    R.add(t, R.new("lane", [(0, 0), (20, 0)], id="r0"))
    S, E = np.array([0.0, 0.0]), np.array([20.0, 0.0])
    for i in range(1, 33):
        M = (S + E) / 2
        d = (E - S) / np.sqrt(((E - S) ** 2).sum())
        n = np.array([-d[1], d[0]]) if i % 2 else np.array([d[1], -d[0]])
        R.add(t, R.new("lane", [tuple(M + n * 20), tuple(M)], id=f"r{i}"))
        R.join(t, f"r{i}", -1, f"r{i - 1}")
        r = t.stamp(f"r{i}")
        S, E = np.array(r.points[0]), np.array(r.points[-1])
    assert t.stamp("r32").tier == 32
    R.add(t, R.new("lane", [(-4, -40), (-4, 5)], id="z"))
    snap = _snapshot(t)
    with pytest.raises(T.TerrainError):
        R.join(t, "r0", 0, "z")
    assert _same(t, snap), "a refused join left the chain half moved"


# ---- the brief's cases ---------------------------------------------------------------------------------------------

def test_roads_along_tile_seams_leave_no_mark():
    """Roads exactly on the tile seams x = 0 and y = 32 m (tiles are 64 cells = 32 m): finite, the ground as worked
    out piecewise equals a full refresh, and removing them gives the ground back bit for bit."""
    t = _site(hills=4.0)
    base_h, base_s = t.h.copy(), t.shares.copy()
    R.add(t, R.new("street", [(-90, 32), (90, 32)], id="seam y"))
    R.add(t, R.new("lane", [(0, -90), (0, -20)], id="seam x"))
    R.add(t, R.new("track", [(-64, -90), (-64, 0)], id="seam x2"))
    assert _finite(t.h, t.shares)
    assert _full_refresh_equal(t)
    for rid in ("seam y", "seam x", "seam x2"):
        R.remove(t, rid)
    assert np.array_equal(base_h, t.h) and np.array_equal(base_s, t.shares)


def test_hairpin_tighter_than_the_width():
    """A hairpin whose legs lie 3 m apart (a street is 6.5 m wide): accepted with the 'folds over' problem in words,
    no NaN in the ground, the ribbon or the lane line; piecewise = full refresh."""
    t = _site(hills=4.0)
    r = R.add(t, R.new("street", [(0, 0), (30, 0), (30, 3), (0, 3)], id="hp"))
    assert _finite(t.h, t.shares)
    assert any("folds over" in p for p in R.problems(t, r))
    m = R.mesh(r, R.roads(t), t)
    assert _finite(m["co"], R.lane_line(r, 1), R.lane_line(r, -1))
    assert _full_refresh_equal(t)


def test_road_drawn_out_and_back_on_itself():
    """Two points on one spot, not consecutive: (0,0) → (50,0) → (0,0). The road lies on top of itself – refuse it
    in words (like a crossing), or at least nothing it hands on (lane line, curvature) may be NaN and ``problems``
    must say something. Today it is accepted, its lane line is NaN and ``problems`` is silent."""
    t = _site()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            r = R.add(t, R.new("lane", [(0, 0), (50, 0), (0, 0)], id="bf"))
        except T.TerrainError:
            return
        assert _finite(t.h, t.shares)
        assert _finite(R.lane_line(r, 1)), "the lane line the drive core reads is NaN"
        assert R.problems(t, r), "problems() says nothing about a road on top of itself"


def test_loop_back_through_the_first_point_is_refused_in_words():
    """Two points on one spot, not consecutive, the road crossing itself there: refused as a crossing, in words."""
    t = _site()
    snap = _snapshot(t)
    with pytest.raises(T.TerrainError, match="cross itself"):
        R.add(t, R.new("lane", [(0, 0), (40, 0), (40, 40), (0, 0), (0, -40)], id="d"))
    assert _same(t, snap)


def test_pin_on_a_doubled_point_lands_on_that_point():
    """Two clicks on one spot (consecutive) – (0,0), (0,0), (60,0) – and point 1 pinned at 3 m: the road must be 3 m
    high at (0, 0). Today the pin goes to the curve's knot 1, the far end (60, 0)."""
    t = _site()
    R.add(t, R.new("lane", [(0, 0), (0, 0), (60, 0)], id="d"))
    R.pin(t, "d", 1, 3.0)
    r = t.stamp("d")
    assert abs(R.surface_z(r, 0.0, 0.0) - 3.0) < 0.01, (R.surface_z(r, 0.0, 0.0), R.surface_z(r, 60.0, 0.0))


@pytest.mark.parametrize("pts", [[(-40, 0), (200, 0)], [(300, 300), (400, 300)], [(-40, 63.99), (40, 63.99)]])
def test_road_partly_or_wholly_off_the_area(pts):
    """A road half off the area, one wholly off it, one a hair inside the edge: no crash, no NaN, piecewise = full,
    and the off-area ones say so in words."""
    t = _site(100, 100, hills=3.0)
    r = R.add(t, R.new("road", pts, id="off"))
    assert _finite(t.h, t.shares)
    assert _full_refresh_equal(t)
    outside = pts[0][0] > 64 or pts[1][0] > 64
    assert outside == any("outside the ground area" in p for p in R.problems(t, r))


def test_join_to_its_own_end_and_to_itself_refused():
    """A road joined to itself; a side road joined at the very end of the main road and 2 m from it: refused in
    words, nothing changes."""
    t = _site()
    R.add(t, R.new("road", [(-80, 0), (80, 0)], id="m"))
    R.add(t, R.new("lane", [(80, 60), (80, 3)], id="e"))
    R.add(t, R.new("lane", [(78, 60), (78, 6)], id="e2"))
    snap = _snapshot(t)
    with pytest.raises(T.TerrainError, match="itself"):
        R.join(t, "m", -1, "m")
    with pytest.raises(T.TerrainError):
        R.join(t, "e", -1, "m")
    with pytest.raises(T.TerrainError):
        R.join(t, "e2", -1, "m")
    with pytest.raises(T.TerrainError):
        R.join(t, "e", 5, "m")
    assert _same(t, snap)


def test_move_joins_onto_itself_says_itself():
    """``move(joins=("", <own id>))`` is refused – with the sentence 'cannot join itself' (``check`` has it), not the
    misleading 'Join 's' along 's', not at or past its end'."""
    t = _main_and_side()
    with pytest.raises(T.TerrainError, match="itself"):
        R.move(t, "s", joins=("", "s"))


@pytest.mark.parametrize("main_kind", ["track", "farm"])
def test_join_to_a_painted_track_has_no_step(main_kind):
    """A lane joined to a gravel / farm track (a painted road, no ribbon): the end on the track, no step over
    2 cm in the side road's carriageway at the mouth; the track's ``mesh`` stays None."""
    t = _main_and_side(main_kind=main_kind, main_pts=((-80, -10), (0, 0), (80, 10)), side_pts=((10, 70), (5, 10)))
    s, m = t.stamp("s"), t.stamp("m")
    o, a = _end_on_main(s, m)
    assert a == 0.0 and o < m.half
    assert _mouth_step(t, s) <= 0.02
    assert R.mesh(m, R.roads(t), t) is None


def test_square_join_to_a_street_has_no_step():
    """A lane joined square to a street with kerbs: no step over 2 cm in its carriageway at the mouth."""
    t = _main_and_side(main_kind="street")
    assert _mouth_step(t, t.stamp("s")) <= 0.02


def test_skewed_join_to_a_street_has_no_kerb_step_in_the_mouth():
    """A lane meeting a street ~12° off square: the side road's end line is not parallel to the street's kerb, so a
    wedge of the street's 12 cm kerb lies inside the side road's carriageway in front of its end – the wheels
    (``height_fine``) meet a 12 cm step there. Promised: no step over 2 cm at the mouth."""
    t = _main_and_side(main_kind="street", main_pts=((-80, -10), (0, 0), (80, 10)), side_pts=((10, 70), (5, 10)))
    assert _mouth_step(t, t.stamp("s")) <= 0.02


def test_side_road_of_a_side_road_follows_its_main_road():
    """main ← side ← side-of-side; the main road moved 8 m and tilted: both side roads stay joined, each end on its
    main road's carriageway, no step at either mouth, piecewise = full."""
    t = _site(hills=4.0)
    R.add(t, R.new("street", [(-80, 0), (80, 0)], id="m"))
    R.add(t, R.new("street", [(0, 70), (0, 10)], id="s"))
    R.join(t, "s", -1, "m")
    R.add(t, R.new("lane", [(60, 40), (5, 40)], id="c"))
    R.join(t, "c", -1, "s")
    assert (t.stamp("s").tier, t.stamp("c").tier) == (1, 2)
    for pts in (((-80, -8), (80, -8)), ((-80, -8), (80, 12))):
        R.move(t, "m", points=pts)
        s, c, m = t.stamp("s"), t.stamp("c"), t.stamp("m")
        assert s.joins[1] == "m" and c.joins[1] == "s"
        for side, main in ((s, m), (c, s)):
            o, a = _end_on_main(side, main)
            assert a == 0.0 and o < main.half
        assert _mouth_step(t, c) <= 0.02
    assert _finite(t.h, t.shares)
    assert _full_refresh_equal(t)


@pytest.mark.parametrize("shift", [10.0, 20.0])
def test_main_road_moved_far_keeps_its_side_road(shift):
    """'A joined end always lies on its main road: when the main road moves, its side roads follow.' The main road
    dragged 10 or 20 m sideways: today the side road silently lets go of its join (``JOIN_SNAP``) and its end is
    left in the field. Promised: it follows (or the move is refused in words)."""
    t = _main_and_side(hills=0.0)
    try:
        R.move(t, "m", points=((-80, -shift), (80, -shift)))
    except T.TerrainError:
        return
    s, m = t.stamp("s"), t.stamp("m")
    assert s.joins[1] == "m", "the side road let go of its main road"
    o, a = _end_on_main(s, m)
    assert a == 0.0 and o < m.half


def test_main_road_widened_keeps_its_side_road_on_it():
    """The main road made twice as wide: the side road's end moves out to the new edge, no step at the mouth."""
    t = _main_and_side(main_kind="road", main_pts=((-80, -10), (0, 0), (80, 10)), side_pts=((10, 70), (5, 10)))
    R.move(t, "m", width=14.0)
    s, m = t.stamp("s"), t.stamp("m")
    o, a = _end_on_main(s, m)
    assert s.joins[1] == "m" and a == 0.0 and m.half - 0.2 < o < m.half
    assert _mouth_step(t, s) <= 0.02


def test_remove_a_road_others_join():
    """Removing the main road of a chain: its side road lets go (no exception), the side-of-side stays joined to the
    side road, no NaN, piecewise = full."""
    t = _site(hills=3.0)
    R.add(t, R.new("road", [(-80, 0), (80, 0)], id="m"))
    R.add(t, R.new("lane", [(0, 70), (0, 10)], id="s"))
    R.join(t, "s", -1, "m")
    R.add(t, R.new("lane", [(50, 40), (5, 40)], id="c"))
    R.join(t, "c", -1, "s")
    R.remove(t, "m")
    assert t.stamp("m") is None
    assert t.stamp("s").joins == ("", "") and t.stamp("c").joins == ("", "s")
    assert _finite(t.h, t.shares)
    assert _full_refresh_equal(t)
    R.remove(t, "nothing")                            # no such road: nothing happens


def test_cliff_no_nan():
    """A 20 m hard step (a raised disc) with roads over it, along its foot and beside it: finite ground, shares and
    fine heights; every bank reach ≤ 40 m; piecewise = full."""
    t = _site()
    t.dab("raise", 30, 0, 25, 20.0, hardness=1.0)
    assert t.h.max() == pytest.approx(20.0)
    for i, pts in enumerate(([(-80, 0), (80, 0)], [(-80, -25.5), (80, -25.5)], [(5, -60), (5, -40), (6, 80)])):
        try:
            r = R.add(t, R.new("street", pts, id=f"c{i}"))
        except T.TerrainError:
            continue                                  # a crossing refused in words is fine
        assert r.reach <= R.REACH_MAX
    rng = np.random.default_rng(3)
    X, Y = rng.uniform(-100, 100, 20000), rng.uniform(-100, 100, 20000)
    assert _finite(t.h, t.shares, t.height_fine(X, Y))
    for r in R.roads(t):
        assert _finite(R.mesh(r, R.roads(t), t)["co"])
    assert _full_refresh_equal(t)


def test_banks_never_reach_beyond_40_m():
    """A road pinned at 0 across a 30 m deep pit: the banks are cut off at 40 m past the corridor (said in words),
    nothing changes further away."""
    t = _site(260, 260)
    t.dab("lower", 0, 0, 40, 30.0, hardness=0.9)
    before = t.h.copy()
    R.add(t, R.new("road", [(-120, 0), (-60, 0), (60, 0), (120, 0)], id="v"))
    R.pin(t, "v", 1, 0.0)
    R.pin(t, "v", 2, 0.0)
    r = t.stamp("v")
    assert r.reach <= R.REACH_MAX
    X, Y = t.grid(t.whole())
    changed = t.h != before
    assert np.abs(Y[changed]).max() <= r.outer + R.REACH_MAX + 1.0
    assert any("40 m" in p for p in R.problems(t, r))


def test_kerb_is_a_real_step_and_paint_adds_up_to_one():
    """Every kind side by side over hills and a painted patch: the street's kerb is a ~12 cm step in
    ``height_fine`` within 1 cm; the shares add up to 1 everywhere (grid and ``shares_at``); every ribbon finite."""
    t = _site(hills=5.0)
    t.paint_dab(2, 10, 10, 20)
    for i, k in enumerate(R.KIND_ORDER):
        R.add(t, R.new(k, [(-90, -80 + 30 * i), (90, -75 + 30 * i)], id=k))
    assert np.abs(t.shares.sum(0) - 1).max() < 1e-5 and t.shares.min() >= 0
    rng = np.random.default_rng(0)
    sa = t.shares_at(rng.uniform(-100, 100, 40000), rng.uniform(-100, 100, 40000))
    assert np.abs(sa.sum(-1) - 1).max() < 1e-5
    r = t.stamp("street")
    c, tg, _k = r.line().at(np.array([90.0]))
    n = np.array([-tg[0, 1], tg[0, 0]])
    for side in (1, -1):
        o = np.array([r.half - 0.005, r.half + 0.005]) * side
        z = t.height_fine(c[0, 0] + n[0] * o, c[0, 1] + n[1] * o)
        assert z[1] - z[0] == pytest.approx(r.kerb_h, abs=0.005)
    for k in R.KIND_ORDER:
        m = R.mesh(t.stamp(k), R.roads(t), t)
        if m is not None:
            assert _finite(m["co"], m["uv"]) and m["faces"].max() < len(m["co"])
    for tx, ty in t.tile_ids():
        assert R.hidden_faces(t, R.roads(t), tx, ty).shape == (T.TILE, T.TILE)


def test_store_round_trip_and_later_moves_agree():
    """Three roads and two joins through ``store_text`` / ``from_store``: the same ground (grid and fine heights) and
    the same ground again after the same move on both."""
    t = _site(hills=4.0)
    R.add(t, R.new("street", [(-80, 0), (80, 0)], id="m"))
    R.add(t, R.new("lane", [(0, 70), (0, 10)], id="s"))
    R.join(t, "s", -1, "m")
    R.add(t, R.new("track", [(40, -70), (40, -8)], id="g"))
    R.join(t, "g", -1, "m")
    R.pin(t, "s", 0, 2.0)
    t2 = T.from_store(T.store_text(t))
    assert np.array_equal(t.h, t2.h) and np.array_equal(t.shares, t2.shares)
    rng = np.random.default_rng(1)
    X, Y = rng.uniform(-100, 100, 5000), rng.uniform(-100, 100, 5000)
    assert np.array_equal(t.height_fine(X, Y), t2.height_fine(X, Y))
    for tt in (t, t2):
        R.move(tt, "m", width=9.0)
    assert np.array_equal(t.h, t2.h) and np.array_equal(t.shares, t2.shares)


def test_same_calls_same_ground_and_move_back_leaves_no_mark():
    """The same calls on two fresh terrains give the same ground bit for bit; a road moved and moved back gives the
    ground back bit for bit; removing it leaves the hills bit for bit."""
    def build():
        t = _site(hills=5.0)
        R.add(t, R.new("road", [(-80, -60), (-20, 40), (30, -50), (80, 60)], id="a"))
        return t
    a, b = build(), build()
    assert np.array_equal(a.h, b.h) and np.array_equal(a.shares, b.shares)
    pts = a.stamp("a").points
    R.move(a, "a", points=((-80, -60), (-20, 30), (30, -50), (80, 60)), width=8.0)
    R.move(a, "a", points=pts, width=b.stamp("a").width)
    assert np.array_equal(a.h, b.h) and np.array_equal(a.shares, b.shares)
    R.remove(a, "a")
    assert np.array_equal(a.h, _site(hills=5.0).h)


def test_areas_cover_every_point_the_road_changes():
    """``areas()`` (what a later ``refresh_areas`` will work out) holds every grid point whose height or paint the
    road changed – a winding street over hills."""
    t = _site(hills=8.0)
    b, bs = t.h.copy(), t.shares.copy()
    r = R.add(t, R.new("street", [(-80, -60), (-20, 40), (30, -50), (80, 60)], id="a"))
    X, Y = t.grid(t.whole())
    changed = (t.h != b) | (t.shares != bs).any(0)
    inside = np.zeros(X.shape, bool)
    for a in r.areas():
        inside |= (X >= a[0]) & (X <= a[2]) & (Y >= a[1]) & (Y <= a[3])
    assert changed.any() and not (changed & ~inside).any()


def test_crossings_refused_in_words():
    """Two roads crossing square and at a shallow angle without a join: refused in words, nothing changes; a road
    lying on top of another (not crossing) is let through with a problem in words."""
    t = _site()
    R.add(t, R.new("road", [(-80, 0), (80, 0)], id="m"))
    snap = _snapshot(t)
    for pts in ([(0, -60), (0, 60)], [(-80, -3), (80, 3)]):
        with pytest.raises(T.TerrainError, match="crosses 'm'"):
            R.add(t, R.new("lane", pts, id="x"))
    assert _same(t, snap)
    r = R.add(t, R.new("lane", [(-60, 1), (60, 1)], id="on top"))
    assert any("on top of 'm'" in p for p in R.problems(t, r))


# ---- levels, pins, follow ------------------------------------------------------------------------------------------

def test_fit_stale_after_brushing_equals_a_fresh_road():
    """Brush dabs beside and under a road with ``follow`` on, then ``fit_stale``: the same ground bit for bit as the
    road added after the same dabs; a second ``fit_stale`` does nothing."""
    def dabs(t):
        t.dab("raise", 20, 9, 6, 2.0)
        t.dab("raise", 0, 4, 5, 1.0)
    a = _site(hills=4.0)
    R.add(a, R.new("road", [(-80, 0), (0, 5), (80, 0)], id="r"))
    dabs(a)
    assert R.fit_stale(a) == ["r"]
    assert R.fit_stale(a) == []
    b = _site(hills=4.0)
    dabs(b)
    R.add(b, R.new("road", [(-80, 0), (0, 5), (80, 0)], id="r"))
    assert np.array_equal(a.h, b.h) and np.array_equal(a.shares, b.shares)


def test_follow_off_brush_under_the_road_keeps_its_level():
    """``follow`` off: a 3 m raise under the road leaves the road's own height where it was (it is a setting)."""
    t = _site()
    R.add(t, R.new("road", [(-80, 0), (80, 0)], id="r", follow=False))
    z0 = R.surface_z(t.stamp("r"), 0, 0)
    t.dab("raise", 0, 0, 8, 3.0)
    assert R.fit_stale(t) == []
    assert R.surface_z(t.stamp("r"), 0, 0) == z0
    assert float(t.height(0.0, 0.0)) == pytest.approx(z0, abs=1e-6)


def test_feasible_pin_keeps_the_steepest_grade():
    """Flat ground, a 240 m country road (6 % at most), point 1 (80 m along) pinned 1 m up – reachable at 1.25 %.
    Promised: the levels stay within ``max_grade`` (only pins that need it may break it). Today: 8 %, and
    ``problems`` blames 'the heights you pinned'."""
    t = _site(260, 260)
    R.add(t, R.new("road", [(-120, 0), (-40, 0), (40, 0), (120, 0)], id="a"))
    R.pin(t, "a", 1, 1.0)
    r = t.stamp("a")
    assert R.surface_z(r, -40.0, 0.0) == pytest.approx(1.0, abs=0.005)
    assert _grade(r) <= r.max_grade * 1.05, f"{_grade(r) * 100:.1f} % on a road of {r.max_grade * 100:.0f} %"


def test_pinned_height_stays_when_a_point_is_dragged_with_follow_off():
    """A pin turns 'Follow the ground' off; then point 0 is dragged (the road gets shorter) and a point inserted.
    The pinned point must keep its height exactly (pins are exact) – today the stored levels are only stretched along
    the new length and the pin drifts by centimetres."""
    t = _site()
    R.add(t, R.new("lane", [(-80, 0), (-20, 0), (20, 0), (80, 0)], id="p"))
    R.pin(t, "p", 2, 4.0)
    R.drag_point(t, "p", 0, (-30, -60))
    r = t.stamp("p")
    i = r.pins[0][0]
    assert R.surface_z(r, *r.points[i]) == pytest.approx(4.0, abs=0.005)
    R.insert_point(t, "p", 1, (-25, -20))
    r = t.stamp("p")
    i = r.pins[0][0]
    assert R.surface_z(r, *r.points[i]) == pytest.approx(4.0, abs=0.005)


def test_deleting_the_pinned_point_takes_its_height_with_it():
    """Pin point 2 at 4 m (follow goes off), then delete point 2: the pin is gone – the 4 m hump it made must go
    too (nothing holds it any more, and Unpin can no longer reach it). Today the road keeps rising 4 m there."""
    t = _site()
    R.add(t, R.new("lane", [(-80, 0), (-20, 0), (20, 0), (80, 0)], id="p"))
    R.pin(t, "p", 2, 4.0)
    R.delete_point(t, "p", 2)
    r = t.stamp("p")
    assert r.pins == ()
    assert abs(R.surface_z(r, 20.0, 0.0)) < 0.5


def test_pins_follow_point_edits():
    """Pins move with their points on insert / delete; a joined end cannot be pinned; deleting the last but one point
    is refused in words."""
    t = _main_and_side(hills=0.0, side_pts=((0, 70), (0, 40), (0, 10)))
    R.pin(t, "s", 1, 2.0)
    R.insert_point(t, "s", 0, (0, 80))
    assert dict(t.stamp("s").pins).get(2) == 2.0
    R.delete_point(t, "s", 0)
    assert dict(t.stamp("s").pins).get(1) == 2.0
    with pytest.raises(T.TerrainError):
        R.pin(t, "s", len(t.stamp("s").points) - 1, 5.0)
    R.delete_point(t, "s", 1)
    with pytest.raises(T.TerrainError):
        R.delete_point(t, "s", 0)


def test_reversed_road_gets_the_same_heights():
    """The same four points clicked the other way round over the same hills: the road's height at the same places
    should not depend on which end was drawn first (within 5 cm). Today it differs by metres – the grade clip runs
    forward then backward."""
    zs = []
    for pts in ([(-120, 0), (-40, 5), (40, -5), (120, 0)], [(120, 0), (40, -5), (-40, 5), (-120, 0)]):
        t = _site(260, 260)
        t.hills(amp=6, scale=40, keep_flat=0)
        r = R.add(t, R.new("road", pts, id="a"))
        ln = r.line()
        xy = ln.at(np.linspace(0, ln.length, 41))[0]
        zs.append(np.array([R.surface_z(r, x, y) for x, y in sorted(map(tuple, xy))]))
    assert np.abs(zs[0] - zs[1]).max() <= 0.05, f"{np.abs(zs[0] - zs[1]).max():.2f} m apart"


# ---- lanes ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", R.KIND_ORDER)
@pytest.mark.parametrize("drive", R.DRIVES)
def test_lane_line_every_kind_and_side(kind, drive):
    """``lane_line`` on every kind both drive sides: lane 1 lies on the driven side of the drawn direction (right
    for "right"), lane -1 mirrored and drawn back to front, a lane that is not there refused in words, finite."""
    r = R.new(kind, [(0, 0), (50, 0)], drive=drive)
    one, back = R.lane_line(r, 1), R.lane_line(r, -1)
    assert _finite(one, back)
    assert one[0, 0] < one[-1, 0] and back[0, 0] > back[-1, 0]
    if r.lanes == 1:
        assert np.allclose(one[:, 1], 0.0)
    else:
        at = r.width / 4 if kind != "motorway" else 8.0                  # (0629e: a motorway's right-hand lane)
        want = -at if drive == "right" else at
        assert np.allclose(one[:, 1], want) and np.allclose(back[:, 1], -want)
    for bad in (0, 3, -3, None, True, 1.0) + ((2, -2) if r.lanes < 4 else ()):
        with pytest.raises(T.TerrainError):
            R.lane_offset(r, bad)


# ---- sizes ---------------------------------------------------------------------------------------------------------

def test_very_short_roads():
    """A 0.5 m road and a 10 µm road: accepted or refused in words; if accepted, finite ground and ribbon."""
    t = _site(hills=2.0)
    for i, pts in enumerate(([(0, -30), (0.5, -30)], [(0, -40), (1e-5, -40)])):
        try:
            r = R.add(t, R.new("lane", pts, id=f"short {i}"))
        except T.TerrainError:
            continue
        assert _finite(t.h, t.shares, R.mesh(r, R.roads(t), t)["co"], R.lane_line(r, 1))
    assert _full_refresh_equal(t)


def test_one_km_road_add_drag_remove_times():
    """A 1 km winding country road on a 1060 x 60 m strip of hills: add, drag a middle point, remove – finite, the
    ground back bit for bit, and each step under 3 s (measured 0.44 / 0.84 / 0.005 s on the web machine)."""
    t = T.Terrain.new(1060, 60)
    t.hills(amp=6, scale=80, keep_flat=0)
    before = t.h.copy()
    pts = [(-500 + 50 * i, 12 * np.sin(i * 0.7)) for i in range(21)]
    t0 = time.perf_counter()
    R.add(t, R.new("road", pts, id="L"))
    t_add = time.perf_counter() - t0
    assert t.stamp("L").line().length > 1000
    p2 = list(pts)
    p2[10] = (p2[10][0], p2[10][1] + 5)
    t0 = time.perf_counter()
    R.move(t, "L", points=tuple(p2))
    t_drag = time.perf_counter() - t0
    assert _finite(t.h, t.shares)
    t0 = time.perf_counter()
    R.remove(t, "L")
    t_rem = time.perf_counter() - t0
    assert np.array_equal(before, t.h)
    print(f"1 km road: add {t_add:.2f} s, drag {t_drag:.2f} s, remove {t_rem:.3f} s")
    assert t_add < 3.0 and t_drag < 3.0 and t_rem < 3.0
