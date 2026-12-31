"""The film and the ground of a cable run (task 0879b): ``core/run_film.py``, ``core/run_ground.py``. No Blender; an invented machine."""

import math

import numpy as np
import pytest

from fresing_render.core import cable_run as C
from fresing_render.core import drive_plan, run_film as RF, run_ground as RG, soil as S
from fresing_render.core.drive_car import Tracked, TrackedSpec

SPEC = TrackedSpec("Invented", 7.0, 11.0, 9.0, 1.2, top=0.4, acc=0.1, spin=math.radians(4.0))


def machine():
    tool = C.Tool([C.Blade("chain", [(-1.0, 1), (-1.6, 1), (-1.6, -6), (-1.0, -6)], 0.8, cuts=1.05),
                   C.Blade("guide", [(-1.8, 1), (-4.5, 1), (-4.5, -6), (-1.8, -6)], 0.7)], mouth=(-4.5, 0.0))
    return C.Machine(SPEC, tool, cables=[C.Cable(1.5)])


def route():
    pts = [(0, 0), (30, 0), (60, 0), (60, 30), (60, 60)]
    return C.Route(pts, [C.Section(0, "In the water", 2.0, 0.08), C.Section(40, "Beach", 4.0, 0.05), C.Section(105, "Inland", 0.0, 0.1)], marks=(2,))


@pytest.fixture(scope="module")
def planned():
    run = C.work_out(route(), machine())
    assert not run.faults
    track = drive_plan.plan(run.drive(), Tracked(SPEC), fps=4.0)
    return run, track, RF.doing(run, track)


def test_the_run_on_its_own_clock(planned):
    run, track, clock = planned
    assert clock.s[0] == 0.0 and clock.s[-1] == pytest.approx(run.length, abs=0.05)
    xy = np.stack([np.interp(clock.s, run.s, run.xy[:, a]) for a in (0, 1)], 1)
    assert np.hypot(xy[:, 0] - track.x, xy[:, 1] - track.y).max() < 0.12            # the metre is where the machine is
    assert clock.depth.max() == pytest.approx(4.0, abs=0.01) and clock.depth[0] == 0.0 and clock.depth[-1] == 0.0
    turning = clock.what == "turn"
    assert turning.any() and clock.depth[turning].max() == 0.0 and np.allclose(clock.s[turning], 60.0, atol=0.01)
    d = np.abs(np.diff(clock.depth))
    assert d.max() < 0.06                                                          # it never jumps: 2 m a minute at 4 rows a second


def test_the_pieces_by_themselves(planned):
    run, _t, clock = planned
    takes = RF.takes_of(run)
    assert [t.view for t in takes].count("TOP") == 1 and takes == sorted(takes, key=lambda t: t.s0)
    assert all(a.s1 <= b.s0 + 1e-6 for a, b in zip(takes, takes[1:]))
    assert any(t.s0 <= 60 <= t.s1 for t in takes) and takes[-1].s1 == pytest.approx(run.length, abs=0.1)
    RF.checked(takes, run.length)


def test_time_races_between_the_pieces_and_nothing_jumps(planned):
    run, track, clock = planned
    takes = [RF.Take(0, 8, 4.0), RF.Take(50, 65, 6.0, "TOP")]
    sc = RF.schedule(clock, track.heading, takes, 25.0)
    assert sc.pieces[0] == (1, 100) and sc.pieces[1][1] - sc.pieces[1][0] + 1 == 150 and sc.pieces[1][1] == len(sc)
    assert (np.diff(sc.at) >= 0).all()
    film = RF.retimed(track, sc.at, 25.0)
    assert np.hypot(np.diff(film.x), np.diff(film.y)).max() < 1.05
    depth = np.interp(sc.at, clock.t, clock.depth)
    assert np.abs(np.diff(depth)).max() < 0.45
    assert np.abs(np.diff(film.heading)).max() < math.radians(6)
    between = sc.take < 0
    assert 35 < between.sum() < 80                                     # 42 m, the last ten in small steps: two or three seconds of film
    assert len(film) == len(sc) and film.seconds == pytest.approx((len(sc) - 1) / 25)
    turned = film.heading[sc.pieces[1][1] - 1] - film.heading[sc.pieces[1][0] - 1]
    assert abs(turned) == pytest.approx(math.pi / 2, abs=0.05)
    turning = np.abs(np.diff(film.heading)) > math.radians(0.5)          # … and it is seen turning: a second and more, softly
    assert turning.sum() > 25 and np.abs(np.diff(film.heading, 2)).max() < math.radians(0.9)
    # what is seen moving is what the speeds say
    v = np.hypot(np.gradient(film.x), np.gradient(film.y)) * 25
    k = slice(60, 95)                                                    # (driving: the tool went down before)
    assert np.abs(np.hypot(film.u, film.v)[k] - v[k]).max() < 0.25


def test_a_piece_that_starts_later_brings_the_way_before_it(planned):
    _r, track, clock = planned
    sc = RF.schedule(clock, track.heading, [RF.Take(30, 40, 4.0)], 25.0)
    assert sc.pieces[0][0] > 20 and sc.at[0] == 0.0 and (sc.take[:sc.pieces[0][0] - 1] == -1).all()
    with pytest.raises(C.RunError, match="no piece"):
        RF.schedule(clock, track.heading, [], 25.0)
    with pytest.raises(C.RunError, match="same metres"):
        RF.checked([RF.Take(0, 20, 3), RF.Take(5, 10, 3)], 100)


def test_the_way_to_a_piece_ends_in_small_steps(planned):
    """A metre a picture right before a piece left the soil in heaps across the slot: a ladder in the piece's first two seconds (29 Dec 2026)."""
    _r, track, clock = planned
    sc = RF.schedule(clock, track.heading, [RF.Take(30, 38, 4.0)], 25.0)
    a = sc.pieces[0][0] - 1
    s = np.interp(sc.at, clock.t, clock.s)
    near = (s[:a] > 30.0 - 0.8 * RF.RUN_IN)
    assert near.sum() > 12 and np.diff(s[:a + 1])[near].max() < 0.35
    assert np.diff(s[:a + 1])[s[:a] < 20.0].max() > 0.8                    # … and is quick before that


def test_the_camera_goes_along_and_stays_over_the_ground(planned):
    _r, track, clock = planned
    takes = [RF.Take(0, 8, 4.0), RF.Take(50, 65, 6.0, "TOP")]
    sc = RF.schedule(clock, track.heading, takes, 25.0)
    film = RF.retimed(track, sc.at, 25.0)
    P = np.stack([film.x, film.y, np.zeros(len(film))], 1)
    eye, look = RF.eyes(sc, P, film.heading, takes, (11, 9, 7), ground=lambda x, y: np.full(np.shape(x), 9.0))
    assert np.isfinite(eye).all() and eye[:, 2].min() >= 9.9
    a, b = sc.pieces[0]
    assert np.linalg.norm(np.diff(eye[a - 1:b], axis=0), axis=1).max() < 0.4           # it glides
    assert np.linalg.norm(look[a - 1:b, :2] - P[a - 1:b, :2], axis=1).max() < 4


# ---- the ground -----------------------------------------------------------------------------------------------------------


def test_sections_from_what_the_line_runs_over():
    s = np.arange(0, 301.0)
    got = RG.sections_at(s, s < 80, s > 205, np.where((s > 150) & (s < 200), 4.0, 0.0))
    assert [k for _a, k in got] == ["WATER", "BEACH", "GAP", "INLAND"] and [a for a, _k in got][:3] == [0.0, 80.0, 151.0]
    # a puddle and a tuft are no sections of their own
    got = RG.sections_at(s, (s < 80) | ((s > 100) & (s < 104)), (s > 210) & (np.abs(s - 230) > 2), 0 * s)
    assert [k for _a, k in got] == ["WATER", "BEACH", "INLAND"]
    assert RG.sections_at([0, 1], [False, False], [False, False], [0, 0]) == [(0.0, "BEACH")]


SHOES = [RG.Shoe(x, y, 1.2, 0.2) for x in (-4.2, 4.2) for y in (-3.6, -2.4, 2.4, 3.6)]


def film_of(poses, amount=1.0, pits=(), cell=0.1, slides=True):
    sim = S.Sim(S.Field("Dry sand", cell=cell))
    f = S.Film(sim, [[] for _ in poses], fps=25.0)
    f.after = RG.After(RG.Marks(SHOES, poses, amount), list(pits))
    return f


def test_turning_on_the_spot_churns_the_ground_and_going_straight_does_not():
    straight = np.array([(0.1 * k, 0.0, 0.0, 1.0) for k in range(60)])
    f = film_of(straight)
    f.work(59)
    assert not f.sim.f.tiles
    spot = np.array([(0.0, 0.0, math.radians(1.5) * k, 1.0) for k in range(60)])
    f = film_of(spot)
    f.work(59)
    r = np.hypot(4.2, 3.0)
    a = np.linspace(0, 2 * np.pi, 400)
    ring = f.sim.f.at(r * np.cos(a), r * np.sin(a))
    assert ring.std() > 0.01 and 0.03 < np.ptp(ring) < 0.6
    assert abs(f.sim.f.at(np.zeros(1), np.zeros(1))[0]) < 0.02                         # the middle stays as it was
    assert abs(f.sim.amount()) < 0.02 * (f.sim.packed ** 2) ** 0.5 + 0.05              # no soil won or lost
    high = max(float(t[0].max()) for t in f.sim.f.tiles.values())
    assert 0.04 < high < RG.MOST + 0.15


def test_a_bend_leaves_low_ridges_and_the_same_ones_every_time():
    R = 25.0
    h = np.radians(np.arange(0, 60, 0.6))
    poses = np.stack([R * np.sin(h), R * (1 - np.cos(h)), h, np.ones(len(h))], 1)
    f = film_of(poses)
    f.work(len(h) - 1)
    end = {q: t[0].copy() for q, t in f.sim.f.tiles.items()}
    high = max(float(t.max()) for t in end.values())
    assert 0.01 < high < 0.3
    f.work(10)
    f.work(len(h) - 1)                                      # back and on again: to the last bit
    assert end.keys() == f.sim.f.tiles.keys() and all(np.array_equal(end[q], f.sim.f.tiles[q][0]) for q in end)
    g = film_of(poses, amount=0.0)
    g.work(len(h) - 1)
    assert not g.sim.f.tiles


def test_a_bend_looks_much_the_same_where_the_film_races_on():
    """Its ridge once a picture, 0.95 m apart, was a row of rings."""
    R, along = 25.0, []
    for step in (0.1, 0.95):
        h = np.arange(0, 24.0, step) / R
        f = film_of(np.stack([R * np.sin(h), R * (1 - np.cos(h)), h, np.ones(len(h))], 1))
        f.work(len(h) - 1)
        a = np.arange(8.0, 14.0, 0.1) / R
        band = np.max([f.sim.f.at((R + o) * np.sin(a), R - (R + o) * np.cos(a)) for o in np.arange(3.8, 4.3, 0.05)], axis=0)
        along.append(band)
    slow, fast = along
    assert slow.min() > 0.0 and fast.min() > 0.4 * slow.min(), (slow.min(), fast.min())
    assert abs(fast.mean() / slow.mean() - 1.0) < 0.35, (slow.mean(), fast.mean())


def test_the_pit_opens_in_its_picture_and_its_sides_hold():
    still = np.array([(0.0, 0.0, 0.0, 0.0)] * 30)
    pit = RG.Pit(20.0, 0.0, 0.3, long=8.0, wide=4.0, deep=2.5, k=5)
    f = film_of(still, pits=[pit])
    f.work(4)
    assert not f.sim.f.tiles
    f.work(29)
    fl = f.sim.f
    assert fl.at(np.array([20.0]), np.array([0.0]))[0] == pytest.approx(-2.5, abs=0.06)
    c, s = math.cos(0.3), math.sin(0.3)
    v = np.linspace(-8, 8, 161)
    across = fl.at(20 - v * s, v * c)
    assert np.abs(across[np.abs(v) < 1.7] + 2.5).max() < 0.12 and abs(across[0]) < 0.01
    slope = np.degrees(np.arctan(np.abs(np.diff(across[::4])) / 0.4))
    assert 20 < slope.max() < 50
    assert f.sim.taken > 100 and abs(f.sim.amount()) < 0.01 * f.sim.taken
    at_once = film_of(still, pits=[pit])
    at_once.work(29)
    assert np.array_equal(at_once.sim.f.at(20 - v * s, v * c), across)


def test_the_pit_shows_what_lies_in_a_shut_slot():
    """A slot dug and shut again: where the pit was opened to its bottom nothing of it is left."""
    from fresing_render.core.soil import Slot, Tool
    b = np.array([(x, y, z) for x in (-0.4, 0.4) for y in (-0.5, 0.5) for z in (-2.0, 1.0)], float)
    t = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    sim = S.Sim(S.Field("Dry sand", cell=0.05), [Tool(b, t, cell=0.05, slot=Slot(within=4.0))])
    path = []
    for k in range(80):
        m = np.eye(4)
        m[0, 3] = 0.3 * k
        path.append([m])
    f = S.Film(sim, path)
    f.after = RG.After(None, [RG.Pit(8.0, 0.0, 0.0, long=5.0, wide=3.0, deep=2.0, k=70)])
    f.work(69)
    assert sim.f.at(np.array([8.0]), np.array([0.0]))[0] > -0.6
    f.work(79)
    assert sim.f.at(np.array([8.0]), np.array([0.0]))[0] == pytest.approx(-2.0, abs=0.08)
    p = sim.f.profile(np.array([8.0]), np.array([0.0]))
    assert not p.open[0]


def digging(n, step=0.3):
    from fresing_render.core.soil import Slot, Tool
    b = np.array([(x, y, z) for x in (-0.4, 0.4) for y in (-0.5, 0.5) for z in (-2.0, 1.0)], float)
    t = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    sim = S.Sim(S.Field("Dry sand", cell=0.05), [Tool(b, t, cell=0.05, slot=Slot(within=2.0))])
    path = []
    for k in range(n):
        m = np.eye(4)
        m[0, 3] = step * k
        path.append([m])
    return S.Film(sim, path)


def test_the_slot_is_dug_open_where_the_cables_come_out():
    """From its picture on the slot stands open to its bottom behind the tool, while that goes on; elsewhere it stays as it fell shut."""
    f = digging(80)
    f.after = RG.After(None, [], RG.Trench(21.0, 0.0, 0.0, 6.0, 1.6, 60, 90))
    f.work(59)
    x = np.arange(15.5, 17.0, 0.25)
    assert f.sim.f.at(x[:3], 0 * x[:3]).min() > -0.8        # shut by itself
    f.work(60)
    assert np.abs(f.sim.f.at(x, 0 * x) + 2.0).max() < 0.02
    for k in (66, 72, 79):
        f.work(k)
        y = np.arange(15.5, min(0.3 * k - 1.0, 20.5), 0.25)
        assert np.abs(f.sim.f.at(y, 0 * y) + 2.0).max() < 0.03, k
    assert f.sim.f.at(np.array([10.0]), np.array([0.0]))[0] > -0.6
    assert f.sim.f.at(np.array([18.0]), np.array([1.0]))[0] > -0.02                    # its walls stand
    g = digging(80)
    g.after = RG.After(None, [], RG.Trench(21.0, 0.0, 0.0, 6.0, 1.6, 60, 90))
    g.work(79)
    assert np.array_equal(f.sim.f.at(x, 0 * x), g.sim.f.at(x, 0 * x)) and f.after.key == g.after.key


def test_the_pit_leaves_no_edge_of_a_slot_that_stood_open():
    f = digging(80)
    f.after = RG.After(None, [RG.Pit(8.0, 0.0, 0.0, long=5.0, wide=3.0, deep=2.0, k=70)], RG.Trench(12.0, 0.0, 0.0, 8.0, 1.6, 40, 70))
    f.work(79)
    y = np.linspace(-0.8, 0.8, 33)
    for x in (6.0, 8.0, 10.0):
        assert not f.sim.f.profile(0 * y + x, y).open.any()
        assert np.ptp(f.sim.f.at(0 * y + x, y)) < 0.05


def test_the_floor_stands_right_under_the_cables_where_the_slot_went_deeper():
    f = digging(80)
    f.after = RG.After(None, [RG.Pit(8.0, 0.0, 0.0, long=5.0, wide=3.0, deep=1.94, k=79)], RG.Trench(12.0, 0.0, 0.0, 8.0, 1.6, 40, 79, 1.94))
    x = np.arange(6.0, 10.0, 0.05)
    f.work(60)
    assert np.abs(f.sim.f.at(x, 0 * x) + 1.94).max() < 0.004
    f.work(79)
    z = f.sim.f.at(x, 0 * x)
    assert -1.945 < z.min() and z.max() < -1.94 + RG.UNEVEN + 0.005


def test_the_open_bow_is_covered_by_a_low_bank():
    a = np.linspace(0, math.radians(120), 40)
    line = np.stack([3.0 * np.sin(a), 3.0 - 3.0 * np.cos(a)], 1)
    still = np.array([(0.0, 0.0, 0.0, 0.0)] * 40)
    f = film_of(still)
    f.after = RG.After(None, [], None, [RG.Bank(line, 0.85, 0.34, 10)])
    f.work(9)
    assert not f.sim.f.tiles
    f.work(39)
    assert f.sim.f.at(line[:, 0], line[:, 1]).min() > 0.18   # over the thickest cable there
    out = line * 1.0 + np.stack([np.sin(a), -np.cos(a)], 1) * 1.3
    assert np.abs(f.sim.f.at(out[:, 0], out[:, 1])).max() < 0.03
    assert abs(f.sim.amount()) < 0.05 * abs(f.sim.taken)


def test_torn_grass_lies_beside_the_slot_only_where_grass_was():
    s = np.linspace(0, 60, 241)
    left, right = np.stack([s, 0 * s + 0.5], 1), np.stack([s, 0 * s - 0.5], 1)
    t = RG.turf(left, right, s, 100 + s, lambda x, y: x > 30)
    assert len(t) > 100 and t.at[:, 0].min() > 30 and np.abs(t.at[:, 1]).min() > 0.5 and np.abs(t.at[:, 1]).max() < 2.0
    assert (t.k >= 100 + t.at[:, 0] - 1e-6).all() and (t.k <= 102 + t.at[:, 0]).all()
    again = RG.turf(left, right, s, 100 + s, lambda x, y: x > 30)
    assert np.array_equal(t.at, again.at)
    assert len(RG.turf(left, right, s, s, lambda x, y: x < -1)) == 0 and len(RG.turf(left, right, s, s, lambda x, y: x > 0, amount=0)) == 0


def test_the_pits_end_ahead_is_an_upright_wall_that_holds():
    """The machine stands right behind that end while the film looks into the pit: it is no slope, and it stays where it is."""
    still = np.array([(0.0, 0.0, 0.0, 0.0)] * 30)
    for along in (0.0, 0.3):
        c, s = math.cos(along), math.sin(along)
        f = film_of(still, pits=[RG.Pit(0.0, 0.0, along, long=8.0, wide=3.0, deep=2.2, k=5, face=True)], cell=0.05)

        def z(u, v=0.0, f=f, c=c, s=s):
            u = np.atleast_1d(np.asarray(u, float))
            return f.sim.f.at(u * c - v * s, u * s + v * c)
        for k in (5, 29):
            f.work(k)
            assert np.abs(z(np.arange(2.0, 3.9, 0.1)) + 2.2).max() < 0.05, (along, k)         # the floor up to its foot
            assert np.abs(z(np.arange(4.1, 8.0, 0.1))).max() < 0.01, (along, k)               # nothing of the ground ahead of it goes
        assert -1.7 < z(-5.0)[0] < -1.1                                                      # the other end slopes as before
        # it is drawn as one flat wall, not along the cells' corners
        i0, j0 = math.floor((4.0 * c) / 0.05) - 6, math.floor((4.0 * s) / 0.05) - 6
        dx, dy = f.sim.f.walls(i0, j0, 12, 12)
        x, y = np.meshgrid((np.arange(i0, i0 + 12) + 0.5) * 0.05, (np.arange(j0, j0 + 12) + 0.5) * 0.05)
        moved = np.hypot(dx, dy) > 1e-6
        assert moved.any() and np.abs(((x + dx) * c + (y + dy) * s)[moved] - 4.0).max() < 0.02, along


def test_the_guide_opens_its_own_way_where_the_tool_goes_in_again():
    """The guide goes 4 m behind what digs: where the tool goes in as it drives, the ground under it is whole. It is cut from there on, without a gap up
    to the slot, as deep as the guide goes, and not once more where it was dug."""
    n = 101
    poses = np.array([(0.1 * k, 0.0, 0.0) for k in range(n)])
    depth = np.minimum(0.02 * np.arange(n), 1.2)
    lead = RG.Lead(poses, depth, 0.1 * np.arange(n), [(-4.0, 0.0), (-3.0, 0.2), (-1.0, 0.4)], dig=-0.5, half=0.4)

    def film():
        f = film_of(np.zeros((n, 4)), cell=0.05)
        f.after = RG.After(None, [], lead=lead)
        return f
    f = film()
    f.work(30)                                              # it stands at 3.0 m, 0.6 m deep; the guide's mouth at -1.0 m
    at = f.sim.f.at(np.arange(-1.0, 1.8, 0.1), np.zeros(28))
    assert at.max() < -0.15 and at[0] == pytest.approx(-0.6, abs=0.05)
    assert np.abs(f.sim.f.at(np.arange(-1.0, 1.8, 0.1), np.full(28, 0.5))).max() < 0.01        # beside it the ground is whole, and its wall holds
    assert abs(f.sim.f.at(np.array([-4.3]), np.array([0.0]))[0]) < 0.01                        # nothing where it was still up
    assert lead.on[60] and not lead.on[n - 1]                                                # … and nothing more once the slot is dug that deep
    f.work(n - 1)
    x = np.arange(-3.5, 5.0, 0.1)
    g = film()
    g.work(n - 1)
    assert np.array_equal(f.sim.f.at(x, 0 * x), g.sim.f.at(x, 0 * x)) and f.after.key == g.after.key
    other = RG.After(None, [], lead=RG.Lead(poses, depth, 0.1 * np.arange(n), [(-4.0, 0.0), (-3.0, 0.2)], dig=-0.5, half=0.4))
    assert other.key != f.after.key


def test_the_slot_stays_open_round_the_guide_up_to_the_tool():
    f = digging(80)
    k = 60                                                 # it stands at 18 m; the guide would be 0.5 … 4 m behind it
    f.after = RG.After(None, [RG.Pit(10.0, 0.0, 0.0, long=8.0, wide=3.0, deep=2.0, k=k, face=True)], RG.Trench(18.0, 0.0, 0.0, 4.0, 1.6, k, 99, 2.0))
    for at in (k, 79):
        f.work(at)
        x = np.arange(9.0, 17.4, 0.1)
        assert np.abs(f.sim.f.at(x, 0 * x) + 2.0).max() < 0.05, at          # one level from the pit into the slot, no end wall between
        assert f.sim.f.at(np.array([15.0]), np.array([1.0]))[0] > -0.02
