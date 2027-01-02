"""How tightly a machine may turn while it lays cables along one line (task 0879a, ``core/cable_run.py``): invented machines, no
Blender."""

import math

import numpy as np
import pytest

from fresing_render.core import cable_run as C
from fresing_render.core import drive as D
from fresing_render.core import drive_plan
from fresing_render.core.drive_car import Tracked, TrackedSpec
from tests import steady

SPEC = TrackedSpec("Invented", 7.0, 11.0, 9.0, 1.2, top=0.4, acc=0.1, spin=math.radians(4.0))


def upright(front, rear, thick=0.7, cuts=1.0, low=-6.0, **kw):
    """A tool that is the same at every depth: a chain in front, a guide that ends ``rear`` metres behind."""
    return C.Tool([C.Blade("chain", [(-front, 1), (-front - 0.6, 1), (-front - 0.6, low), (-front, low)], thick, cuts=cuts),
                   C.Blade("guide", [(-front - 0.8, 1), (-rear, 1), (-rear, low), (-front - 0.8, low)], thick)], **{"mouth": (-rear, 0.0), **kw})


def slanted(**kw):
    return C.Tool([C.Blade("chain", [(-6.0, 1), (-7.2, 1), (-12.2, -6), (-11.0, -6)], 0.7, cuts=1.0),
                   C.Blade("guide", [(-7.4, 1), (-8.4, 1), (-14.4, -5.9), (-12.4, -5.9)], 0.7)], **{"mouth": (-14.4, 0.0), **kw})


def machine(tool=None, **kw):
    return C.Machine(SPEC, tool or upright(3.0, 5.0), **{"cables": [C.Cable(3.0)], "outlines": [C.Outline("machine", C.box(7, 8, 5))], **kw})


def arc(radius, turn, lead=40.0, sign=1.0):
    """Straight, a bend, straight, as points evenly apart (else the curve draws the longest spans straight)."""
    h = 0.5
    a = np.linspace(0, turn, max(int(math.ceil(radius * turn / h)), 1) + 1)
    p = np.stack([lead + radius * np.sin(a), radius * (1 - np.cos(a))], axis=1)
    e = np.array([math.cos(turn), math.sin(turn)])
    n = int(math.ceil(lead / h)) + 1
    q = np.concatenate([np.linspace([0, 0], [lead, 0], n)[:-1], p, p[-1] + np.linspace(0, lead, n)[1:, None] * e])
    return q * (1.0, sign)


def kinds(run):
    return sorted({f.kind for f in run.faults})


# ---- the smallest turn -------------------------------------------------------------------------------------------------


def test_tool_up_turns_on_the_spot_or_as_the_machine_does():
    assert C.smallest_turn(machine(), 0.0).radius == 0.0
    assert C.smallest_turn(machine(smallest=12.0), 0.0).radius == 12.0
    assert C.smallest_turn(machine(against=False), 0.0).radius == 3.5


def test_tool_down_is_the_circle_on_which_its_corner_touches_the_wall():
    t = C.smallest_turn(machine(), 3.0)
    R = t.radius
    # by hand: the slot's outer wall is cut at 3 m behind and 0.5 m out, the guide's rear corner is 5 m behind and 0.35 m out
    assert math.hypot(3.0, R + 0.5) == pytest.approx(math.hypot(5.0, R + 0.35), abs=1e-9)
    assert t.part == "guide" and t.left == pytest.approx(t.right)
    assert C.smallest_turn(machine(), 3.0, gives=0.10).radius < 0.7 * R


def test_deeper_is_longer():
    tool = upright(3.0, 5.0)
    tool.blades[1] = C.Blade("guide", [(-3.8, -6), (-4.6, -6), (-9.0, 0), (-3.8, 0)], 0.7)       # a cable guide that comes down in a slope
    r = [C.smallest_turn(machine(tool), d).radius for d in (1.0, 3.0, 6.0)]
    assert r[0] < 0.7 * r[1] and r[1] < 0.7 * r[2]
    pinned = machine(C.Tool(slanted().blades, mouth=(-14.4, 0.0, -5.9), pin=(-6.0, 1.0)))
    r = [C.smallest_turn(pinned, d).radius for d in (1.0, 3.0, 6.0)]
    assert all(math.isfinite(v) and v > 20.0 for v in r)
    for d in (0.5, 2.0, 6.0):
        blades, mouth = pinned.tool.at(d)
        assert min(b.outline[:, 1].min() for b in blades) == pytest.approx(-d, abs=1e-6)
        assert np.hypot(mouth[0] + 6.0, 0) < 12.0


def test_no_room_goes_straight_on_only_and_a_tool_beside_the_middle_differs_left_and_right():
    t = C.smallest_turn(machine(upright(3.0, 5.0, thick=1.0)), 3.0)
    assert math.isinf(t.radius) and "straight on" in t.words
    tool = upright(3.0, 5.0)
    tool.blades[1].y = 0.10
    t = C.smallest_turn(machine(tool), 3.0)
    assert t.left < t.right


def test_what_cannot_work_is_said():
    assert C.problems(machine(), 3.0) == []
    assert "Backwards" in C.problems(machine(), 3.0, backwards=True)[0]
    tool = upright(3.0, 5.0)
    tool.blades[1].outline = tool.blades[1].outline - (0.0, 0.5)
    assert "deeper" in C.problems(machine(tool), 3.0)[0]
    with pytest.raises(C.RunError, match="deep at most"):
        C.smallest_turn(machine(upright(3.0, 5.0, most=4.0)), 5.0)


def test_a_blade_from_a_parts_own_points():
    rng = np.random.default_rng(1)
    p = rng.uniform((-5, -0.3, -4), (-4, 0.3, 1), (4000, 3))
    b = C.blade_from(np.vstack([p, [(-5, -0.3, -4), (-4, 0.3, -4), (-4, 0.3, 1), (-5, 0.3, 1)]]), "box")
    assert b.thickness == pytest.approx(0.6) and len(b.outline) == 4


# ---- the whole line ----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("sign", (1.0, -1.0))
@pytest.mark.parametrize("tool", (upright(3.0, 5.0), slanted(), upright(-2.0, 3.0), upright(14.0, 18.0)))
def test_the_line_agrees_with_the_smallest_turn(tool, sign):
    m = machine(tool, cables=[])
    R = C.smallest_turn(m, 4.0).radius
    turn = min(1.2, 60.0 / R + 0.3)
    fits = C.work_out(C.Route(arc(1.02 * R, turn, sign=sign), [C.Section(depth=4.0)]), m)
    assert not fits.faults
    # (a tool that reaches over the turning point needs more for an S than for one bend: there the plain circle fits)
    tight = C.work_out(C.Route(arc(0.6 * R, turn, sign=sign), [C.Section(depth=4.0)]), m)
    assert kinds(tight) == ["tool"]
    f = tight.faults[0]
    # (the curve through the points bends a little tighter where the arc begins)
    assert 0.85 * 0.6 * R < f.radius < 1.01 * 0.6 * R and f.needs == pytest.approx(R, rel=0.01) and 35 < f.s < 50 + 0.6 * R * turn


def test_how_far_it_stands_in_the_wall_is_right():
    m = machine(cables=[])
    run = C.work_out(C.Route(arc(20.0, 1.5), [C.Section(depth=3.0)]), m)
    by = max(f.by for f in run.faults)
    assert by == pytest.approx(math.hypot(5.0, 20.35) - math.hypot(3.0, 20.5), abs=0.006)


def test_an_s_bend_a_short_bend_and_one_right_after_the_start():
    m = machine(cables=[])
    R = C.smallest_turn(m, 5.0).radius
    a = arc(1.05 * R, 0.5, lead=0.0)
    s_bend = np.vstack([a, a[-1] + (a[-1] - a[::-1])[1:]])
    assert not C.work_out(C.Route(s_bend, [C.Section(depth=5.0)]), m).faults
    b = arc(0.5 * R, 0.5, lead=0.0)
    run = C.work_out(C.Route(b, [C.Section(depth=5.0)]), m)
    assert run.faults and run.faults[0].s0 < 1.0
    # a bend much tighter than the rule, but shorter than the room it uses: it fits
    assert not C.work_out(C.Route(arc(0.4 * R, 0.02), [C.Section(depth=5.0)]), m).faults


def test_a_cable_is_too_tight_before_the_tool_is():
    m = machine(cables=[C.Cable(2.0, "thin"), C.Cable(90.0, "stiff")])
    R = C.smallest_turn(m, 3.0).radius
    assert R < 80
    run = C.work_out(C.Route(arc(80.0, 0.8), [C.Section(depth=3.0)]), m)
    assert {(f.kind, f.name) for f in run.faults} == {("cable", "stiff")}
    assert any("before the machine" in f.words for f in run.faults) and any("in the slot" in f.words for f in run.faults)


def test_the_slot_and_the_cables_lie_beside_the_driven_line():
    run = C.work_out(C.Route(arc(60.0, 1.5), [C.Section(depth=3.0)]), machine())
    sp = run.spans[0]
    i = int(np.searchsorted(sp.s, 40 + 60.0 * 1.2))
    assert sp.slot_beside[i] == pytest.approx(60 - math.hypot(60, 3), abs=0.002)
    assert sp.cables_beside[i] == pytest.approx(60 - math.hypot(60, 5), abs=0.002)
    assert np.hypot(*(sp.walls[i, 0] - sp.walls[i, 1])) == pytest.approx(1.0)
    assert np.allclose(sp.pit, [(-5.0, 0.0), (-3.0, 0.0)], atol=1e-4)


def test_the_depth_changes_on_a_slope_and_in_the_ground_while_it_stands():
    q = [C.Section(0, "In the water", 2.0), C.Section(50, "Beach", 4.0), C.Section(100, "Dune gap", 0.0), C.Section(120, "Inland", 3.0)]
    run = C.work_out(C.Route([(0, 0), (200, 0)], q), machine())
    at = lambda s: float(np.interp(s, run.s, run.depth))
    assert (at(49), at(60), at(75), at(110), at(150)) == pytest.approx((2.0, 3.0, 4.0, 0.0, 3.0), abs=1e-6)
    assert [round(float(p.s[0])) for p in run.spans] == [0, 120]
    assert run.gaps[0].slot == pytest.approx(20 + 3 - 5) and run.gaps[0].cable == pytest.approx(20.0)
    assert [f.kind for f in run.findings] == [] or all(not f.fault for f in run.findings)
    assert [s.soil for s in q] == ["Wet sand", "Dry sand", "Dry sand", "Clay"]


def test_a_tool_that_goes_down_while_it_drives_stands_deeper_than_it_dug():
    run = C.work_out(C.Route([(0, 0), (100, 0)], [C.Section(0, depth=1.0), C.Section(30, depth=4.0)]), machine(upright(3.0, 9.0)))
    f = [f for f in run.findings if f.kind == "undug"]
    assert f and not f[0].fault and f[0].by == pytest.approx(0.6, abs=0.1) and 30 < f[0].s < 70


# ---- what it swings over, digs through ---------------------------------------------------------------------------------


def test_the_rear_swings_out_over_a_fence():
    m = machine()
    route = C.Route([(0, 0), (50, 0), (50, 50)], [C.Section(depth=0.0)], marks=(1,))
    far = math.hypot(8, 5)
    near = C.Thing("fence", [(30, -far + 0.3), (70, -far + 0.3)])
    run = C.work_out(route, m, [near])
    f = [f for f in run.faults if f.kind == "over"]
    assert len(f) == 1 and f[0].s == pytest.approx(50.0) and "rear" in f[0].words and f[0].by == pytest.approx(0.21, abs=0.02)
    assert not C.work_out(route, m, [C.Thing("fence", [(30, -far - 0.1), (70, -far - 0.1)])]).faults
    assert C.work_out(route, m, [C.Thing("fence", [(30, -far - 0.1), (70, -far - 0.1)], keep=0.5)]).faults


def test_a_crane_high_enough_passes_over_and_an_area_is_an_area():
    m = machine(outlines=[C.Outline("crane", C.reach(0, 0, 15.0), under=4.0)])
    route = C.Route([(0, 0), (80, 0)])
    low, high = (C.Thing("wall", [(40, 10), (40, 20)], height=h) for h in (2.0, 5.0))
    f = C.work_out(route, m, [low]).findings[0]
    assert not f.fault and "2.0 m above" in f.words
    assert C.work_out(route, m, [high]).faults
    assert C.work_out(route, machine(), [C.Thing("dune", [(-90, -90), (190, -90), (190, 90), (-90, 90)], closed=True)]).faults


def test_an_older_cable_in_the_ground_is_only_hit_by_the_tool():
    cable = C.Thing("older cable", [(50, -40), (50, 40)], width=0.1, buried=1.5)
    deep, flat = (C.work_out(C.Route([(0, 0), (100, 0)], [C.Section(depth=d)]), machine(), [cable]) for d in (3.0, 1.0))
    assert [f.kind for f in deep.faults] == ["digs"] and deep.faults[0].at[0] == pytest.approx(50.0, abs=0.7)
    assert not flat.faults


def test_a_line_that_crosses_itself_digs_through_its_own_cables():
    a = np.linspace(0, 1.75 * math.pi, 60)
    loop = np.vstack([[(-60, 0), (-30, 0)], np.stack([80 * np.sin(a), 80 - 80 * np.cos(a)], axis=1)])
    out = loop[-1] + np.arange(1, 5)[:, None] * 40 * np.array([math.cos(a[-1]), math.sin(a[-1])])
    run = C.work_out(C.Route(np.vstack([loop, out]), [C.Section(depth=3.0)]), machine())
    f = [f for f in run.faults if f.kind == "crosses"]
    assert len(f) == 1 and f[0].s > 440 and f[0].by < 60


# ---- mending -----------------------------------------------------------------------------------------------------------


def wide(R=60.0):
    """A line with one corner that is too tight, room on both sides, and points of its own far away."""
    return [(0, 0), (60, 0), (120, 0), (125, 5), (125, 60), (125, 120), (180, 150), (260, 190)]


@pytest.mark.parametrize("keep", (False, True))
def test_rounded_until_it_fits(keep):
    m = machine()
    # (through its own points there is room for bends of about 40 m, not for the 53 m of a slot that gives nothing)
    g = 0.1 if keep else 0.0
    route = C.Route(wide(), [C.Section(depth=4.0, gives=g), C.Section(200, "Inland", 3.0, gives=g)])
    before = C.work_out(route, m)
    assert before.faults
    done = C.mend(route, m, keep_points=keep, beside=60.0)
    assert not done.run.faults and not done.left and done.done
    if keep:
        for p in route.points:
            assert np.hypot(*(done.run.xy - p).T).min() < 0.03
        assert done.route.own.sum() == len(route.points)
    assert done.run.xy[0] == pytest.approx(route.points[0]) and done.run.xy[-1] == pytest.approx(route.points[-1])
    # the section starts at the same place as before
    a, b = before.place(200.0)[0], done.run.place(done.route.sections[1].start)[0]
    assert math.dist(a, b) < 3.0


def test_what_does_not_fit_is_refused_in_words_and_left_as_it_was():
    m = machine()
    route = C.Route(wide(), [C.Section(depth=4.0)])
    done = C.mend(route, m, beside=1.0)
    assert done.left and "beside yours" in done.left[0] and "Lift" in done.left[0]
    assert np.array_equal(done.route.points, route.points) and done.run.faults
    left = C.mend(route, m, keep_points=True, beside=60.0).left
    assert any("between the points" in w for w in left) and all("between the points" in w or "stays as it is" in w for w in left)
    done = C.mend(C.Route([(0, 0), (150, 0), (150, 150)], [C.Section(depth=4.0)]), machine(upright(3.0, 5.0, thick=1.0)))
    assert "straight on" in done.left[0]


def test_lift_turn_lower_with_what_is_missing():
    m = machine()
    route = C.Route([(0, 0), (150, 0), (150, 150)], [C.Section(depth=4.0)])
    done = C.mend(route, m, how="lift", keep_points=True)
    assert not done.run.faults and done.route.marks == (1,) and len(done.run.spans) == 2
    g = done.run.gaps[0]
    assert g.turn == pytest.approx(math.pi / 2) and g.slot == pytest.approx(3.0) and g.cable > 2 * 5 / math.sqrt(2)
    assert "3.0 m of slot" in done.done[0]
    with pytest.raises(C.RunError, match="on the spot"):
        C.mend(route, machine(against=False), how="lift")


def test_a_drawn_round_bend_gets_one_corner():
    a = np.linspace(0, math.pi / 2, 10)
    p = np.vstack([[(0, 0), (50, 0)], np.stack([100 + 20 * np.sin(a), 20 - 20 * np.cos(a)], axis=1), [(120, 70), (120, 120)]])
    done = C.mend(C.Route(p, [C.Section(depth=4.0)]), machine(), how="lift")
    assert not done.run.faults and len(done.route.marks) == 1
    assert done.route.points[done.route.marks[0]] == pytest.approx((120, 0), abs=1.0)


def test_only_the_place_that_was_clicked():
    p = [(0, 0), (100, 0), (105, 5), (105, 100), (110, 105), (250, 105)]
    m = machine()
    route = C.Route(p, [C.Section(depth=4.0)])
    n = len({round(f.s / 40) for f in C.work_out(route, m).faults})
    done = C.mend(route, m, how="lift", at=100.0)
    assert n >= 2 and len(done.route.marks) == 1 and done.run.faults


# ---- track speeds, the drive -------------------------------------------------------------------------------------------


def test_track_speeds():
    m = machine()
    run = C.mend(C.Route([(0, 0), (150, 0), (150, 150)], [C.Section(depth=4.0, speed=0.05), C.Section(200, "Inland")]), m, how="lift").run
    v = run.speeds()
    assert max(np.abs(v.left).max(), np.abs(v.right).max()) <= 60 * SPEC.top + 1e-9
    assert (np.diff(v.t) >= 0).all() and list(dict.fromkeys(v.doing)) == ["down", "drive", "up", "turn"]
    spin = v.doing == "turn"
    assert np.allclose(v.left[spin], -v.right[spin]) and v.right[spin].max() > 0
    # the turn is really turned, the metres are really driven
    whole = np.trapezoid((v.right - v.left)[spin], v.t[spin]) / 60 / SPEC.gauge
    assert whole == pytest.approx(math.pi / 2, rel=1e-6)
    assert v.at(60.0 + 4.0 * 30)[0] == pytest.approx(3.0)
    bend = C.work_out(C.Route(arc(40.0, 1.5)), m).speeds()
    i = int(np.searchsorted(bend.s, 40 + 30))
    assert bend.right[i] == pytest.approx(24.0, rel=1e-3) and bend.left[i] / bend.right[i] == pytest.approx(36.5 / 43.5, rel=2e-3)


@pytest.mark.parametrize("back", (False, True))
def test_the_drive_tool_drives_the_same(back):
    tool = upright(3.0, 5.0)
    if back:
        tool = C.Tool([C.Blade("chain", [(3.6, 1), (3.0, 1), (3.0, -6), (3.6, -6)], 0.7, cuts=1.0, edge="both")], mouth=(3.6, 0))
    m = machine(tool)
    q = [C.Section(depth=4.0, speed=0.2), C.Section(60, "Dune gap", 0.0), C.Section(80, "Inland", 3.0)]
    run = C.work_out(C.Route([(0, 0), (100, 0), (100, 60), (120, 160)], q, marks=(1,), backwards=back), m)
    tr = drive_plan.plan(run.drive(), Tracked(SPEC), fps=5.0)
    v = run.speeds()
    assert tr.seconds == pytest.approx(v.t[-1], rel=0.02)
    assert np.hypot(tr.x[-1] - run.xy[-1, 0], tr.y[-1] - run.xy[-1, 1]) < 0.02
    assert abs(D.wrap(tr.heading[-1] - run.heading[-1])) < math.radians(0.5)
    d = np.array([np.hypot(*(run.xy - (x, y)).T).min() for x, y in zip(tr.x[::20], tr.y[::20])])
    assert d.max() < 0.1
    left = 60 * (tr.u - tr.r * SPEC.gauge / 2)
    assert np.abs(left).max() <= 60 * SPEC.top * 1.001
    assert (np.sign(v.left[v.doing == "drive"].mean()) < 0) == back


def test_backwards_the_leading_edge_must_dig():
    route = C.Route([(0, 0), (100, 0)], [C.Section(depth=3.0)], backwards=True)
    run = C.work_out(route, machine())
    assert [f.kind for f in run.faults] == ["undug"] and "Backwards" in run.faults[0].words
    front = C.Tool([C.Blade("chain", [(3.6, 1), (3.0, 1), (3.0, -6), (3.6, -6)], 0.7, cuts=1.0, edge="back"),
                    C.Blade("guide", [(5.0, 1), (4.0, 1), (4.0, -6), (5.0, -6)], 0.7)], mouth=(5.0, 0))
    run = C.work_out(replace_points(route), machine(front))
    assert not run.faults and run.heading[0] == pytest.approx(math.pi)
    assert run.spans[0].slot[0] == pytest.approx((-3.0, 0.0)) and run.spans[0].cables[0] == pytest.approx((-5.0, 0.0))


def replace_points(route):
    return C.Route(route.points, route.sections, backwards=True)


# ---- refused, and quick ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("make, says", (
    (lambda: C.Route([(0, 0)]), "at least two"),
    (lambda: C.Route([(0, 0), (math.nan, 1)]), "not a number"),
    (lambda: C.Route([(0, 0), (1, 1)], marks=(7,)), "no such point"),
    (lambda: C.Section(depth=-1), "0 or more"),
    (lambda: C.Section(soil="Cheese"), "no soil"),
    (lambda: C.Blade("chain", [(0, 0), (1, 0), (1, 1)], 0.8, cuts=0.5), "slot of only"),
    (lambda: C.Tool([]), "no part"),
    (lambda: C.Machine(None, upright(3, 5)), "tracks"),
    (lambda: C.mend(C.Route([(0, 0), (9, 0)]), machine(), how="paint"), "rounded"),
))
def test_refused_in_words(make, says):
    with pytest.raises(C.RunError, match=says):
        make()


def test_two_kilometres_within_two_seconds():
    x = np.linspace(0, 1950, 40)
    p = np.stack([x, 60 * np.sin(x / 150.0)], axis=1)
    q = [C.Section(0, "In the water", 3.0), C.Section(500, "Beach", 5.0), C.Section(900, "Dune gap", 2.0), C.Section(1200, "Inland", 5.0)]
    things = [C.Thing("fence", [(300, 100), (1700, 100)]), C.Thing("dune foot", np.stack([x, 80 + 5 * np.sin(x / 9)], axis=1)),
              C.Thing("older cable", [(700, -500), (700, 500)], buried=1.0)]
    m = machine(slanted(), outlines=[C.Outline("machine", C.box(7, 8, 5)), C.Outline("crane", C.reach(0, 0, 14.0))],
                cables=[C.Cable(3.0, f"cable {i}", side=0.1 * i) for i in range(5)])
    route = C.Route(p, q)
    assert C.work_out(route, m, things).length > 2000
    took, yard = steady.best(lambda: (C.work_out(route, m, things).speeds()), 3)
    assert steady.scaled(took, yard) < 2.0


def test_it_says_that_it_is_no_calculation():
    assert "no calculation" in C.work_out(C.Route([(0, 0), (9, 0)]), machine()).notes[0]


def test_a_bend_beside_another_is_tried_again_when_that_one_is_wider():
    """From the last bend to the first: the second only fits once the first is rounded, and it reaches to where the tool goes deeper."""
    route = C.Route([(0, 0), (70, 4), (130, 0), (160, 22), (180, 60), (215, 75), (300, 80)],
                    [C.Section(0, "In the water", 2.0, gives=0.05), C.Section(90, "Beach", 4.0, gives=0.05), C.Section(180, "Dune gap", 5.0, gives=0.05),
                     C.Section(250, "Inland", 3.0)])
    tool = C.Tool([C.Blade("chain", [(-5.0, 1), (-5.8, 1), (-6.8, -6), (-6.0, -6)], 0.7, cuts=1.0),
                   C.Blade("cable guide", [(-6.0, 1), (-7.6, 1), (-8.4, -6), (-7.0, -6)], 0.7)], mouth=(-8.4, 0.0))
    m = C.Machine(TrackedSpec("Invented", 7.0, 11.0, 9.0, 1.2, top=0.4, acc=0.1, spin=0.07), tool, cables=[C.Cable(3.0)])
    assert len([f for f in C.work_out(route, m).faults if f.tight]) >= 2
    done = C.mend(route, m)
    assert not done.left and not done.run.faults and len([w for w in done.done if "wide now" in w]) == 2


@pytest.mark.parametrize("ease", [None, 0.1])
def test_wide_guide_on_the_straights_of_a_lifted_turn(ease):
    m = machine()
    m.tool.blades[1].thickness = 1.2
    route = C.Route([(0, 0), (60, 0), (60, 60)], [C.Section(depth=2, eases=ease)], (1,))
    run = C.work_out(route, m)
    assert [f.kind for f in run.faults] == ["width", "width"]
    assert all(not f.tight and "too narrow" in f.words and "100 mm" in f.words for f in run.faults)
    assert run.faults[1].s0 == pytest.approx(60)
    assert run.gaps[0].start == pytest.approx(57)
    assert run.gaps[0].end == pytest.approx(60)
    assert not C.work_out(route, machine()).faults


def test_lowering_onto_the_first_leg_marks_the_return_not_the_first_leg():
    route = C.Route([(0, 0), (100, 0), (100, 0.3), (0, 0.3)], [C.Section(depth=2)], (1, 2))
    hits = [f for f in C.work_out(route, machine()).faults if f.kind == "crosses"]
    assert hits and all(f.s >= 100 and "Move" in f.words for f in hits)
    assert not any(f.kind == "crosses" for f in C.work_out(route, machine(cables=[])).faults)
