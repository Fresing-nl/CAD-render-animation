"""Task 0840a: things that float (core/floaters.py) – no Blender. The numbers behind each check: tasks/0840/FLOAT-API.md."""
import math
from dataclasses import replace

import numpy as np
import pytest

import steady
from fresing_render.core import floaters as F
from fresing_render.core import sea as S
from fresing_render.core import sea_types as T

BOX = (6.06, 2.44, 2.59)
LOADED = dict(name="Container", size=BOX, mass=12300.0, cg=(0.0, 0.0, -0.645))       # 10 t in a 20 ft container
EMPTY = dict(name="Empty container", size=BOX, mass=2300.0)
PALLET = dict(name="Pallet", size=(1.2, 0.8, 0.144), mass=25.0)
BUOY = dict(name="Buoy", size=(1.6, 1.6, 2.2), mass=900.0, cg=(0.0, 0.0, -0.7), cd=0.8)
BLOCK = dict(name="Block", size=(1.0, 1.0, 1.0), mass=1500.0)
SPAR = dict(name="Spar", size=(1.0, 1.0, 8.0), mass=5000.0, cg=(0.0, 0.0, -2.5))
MIX = [LOADED, EMPTY, PALLET, BUOY, BLOCK, SPAR]


def wave(period, amp, lam=0.0, current=(0.0, 0.0)):
    om = 2.0 * math.pi / period
    return S.as_drawn([(amp, 1.0, 0.0, om * om / F.G, 0.3, om)], lam=lam, current=current)


def north_sea(**kw):
    return S.drawn(replace(T.type_spec("NORTH_SEA"), **kw))


def line(n, gap=60.0):
    return np.arange(n)[:, None] * [gap, 0.0]


def sim_of(specs, sea):
    return F.Sim(F.Bodies(specs), sea)


# ---- the cut ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("q, d", [((0.3, 0.5, 1.0), 0.2), ((0.0, 0.0, 1.0), -0.4), ((0.02, 0.4, -0.9), 0.7),
                                  ((-0.8, 0.02, 0.5), -0.9), ((0.7, 0.7, 0.0), 0.3), ((0.2, 0.3, 0.4), 2.0)])
def test_a_box_cut_by_the_water_is_exact(q, d):
    n = 200
    g = (np.arange(n) + 0.5) / n * 2.0 - 1.0
    u = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
    wet = u @ np.array(q) < d
    share, mom = F.cut(np.array([q]), np.array([d]))
    assert share[0] == pytest.approx(wet.mean(), abs=4e-3)
    assert mom[0] == pytest.approx((u * wet[:, None]).mean(0), abs=4e-3)


def test_a_tilted_box_in_still_water_gets_no_sideways_push():
    """The study's 54 rectangles gave one (its false drift). Here it is zero however it lies."""
    sim = sim_of([LOADED] * 40, F.Sea())
    r = np.random.default_rng(4)
    s = sim.start(line(40), R=F.rotation(*r.uniform(-3, 3, (3, 40))), z=r.uniform(-1.0, 1.0, 40))
    after = sim.step(s, 0.0, 1e-3)
    # what body + the water that moves along got (that water is heavier across the box: a tilted one does slide off)
    got = sim.b.mass[:, None] * after.vel + F._times(after.water[0], after.vel)
    assert np.abs(got[:, :2]).max() < 1e-3 * np.abs(got[:, 2]).max()


# ---- lying in still water ----------------------------------------------------------------------------------------

def test_how_things_lie():
    b = F.Bodies([LOADED, PALLET, BLOCK, dict(size=(6.0, 1.0, 1.0), mass=3000.0), dict(BUOY, volume=1.6 * 1.6 * 2.2 * 0.785)])
    lie = F.lying(b)
    assert lie.draught[0] == pytest.approx(12300 / (F.RHO * BOX[0] * BOX[1]), rel=1e-3)
    assert lie.freeboard[0] == pytest.approx(BOX[2] - lie.draught[0], rel=1e-3)
    assert lie.draught[1] == pytest.approx(25 / (F.RHO * 0.96), rel=1e-2)
    assert list(lie.sinks) == [False, False, True, False, False]
    assert (lie.tilt[[0, 1, 2, 4]] == 0.0).all()
    # a square log half under water floats edge up
    roll = math.degrees(math.atan2(lie.R[3, 2, 1], lie.R[3, 2, 2]))
    assert abs(abs(roll) - 45.0) < 0.5
    # a cylinder in its box lies deeper than the box would
    assert lie.draught[4] == pytest.approx(900 / (F.RHO * 2.56 * 0.785), rel=1e-2)


def test_a_top_heavy_container_turns_over():
    lie = F.lying(F.Bodies([dict(LOADED, cg=(0.0, 0.0, 1.0))]))
    assert lie.tilt[0] > math.radians(60.0)


def test_a_still_sea_leaves_them_still():
    sim = sim_of([LOADED, EMPTY, PALLET, BUOY, SPAR], F.Sea())
    s = sim.start(line(5), yaw=0.4)
    P, R, _ = sim.run(s, 30 * 30, 30)
    assert np.abs(P - s.pos).max() < 1e-6 and np.abs(R - s.R).max() < 1e-6


def test_a_still_sea_ends_still():
    """No energy from nothing: thrown in from 3 m any way up and spinning, it only gets calmer."""
    sim = sim_of([LOADED, EMPTY, PALLET, BUOY, BLOCK], F.Sea(floor=-8.0))
    r = np.random.default_rng(2)
    s = sim.start(line(5), R=F.rotation(*r.uniform(-3, 3, (3, 5))), z=np.full(5, 3.0))
    s.turn[:] = r.uniform(-1, 1, (5, 3))
    b = sim.b
    top = 0.0
    for k, s in enumerate(sim.frames(s, 90 * 30, 30)):
        move = 0.5 * b.mass * (s.vel ** 2).sum(-1) + 0.5 * (b.inertia * s.turn ** 2).sum(-1)
        if k == 0:
            start = move + b.mass * F.G * 6.0
        top = np.maximum(top, move / start)
    assert (top < 1.0).all()
    assert np.abs(s.vel).max() < 0.05 and np.abs(s.turn).max() < 0.02 and sim.clamped == 0


# ---- the water --------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["NORTH_SEA", "SHALLOW", "SEVERE_STORM"])
def test_the_water_is_read_as_it_is_drawn(name):
    drawn = S.drawn(T.type_spec(name))
    r = np.random.default_rng(1)
    x, y, t = r.uniform(-500, 500, 50), r.uniform(-500, 500, 50), 33.0
    sea = F.Sea(drawn)
    h, hx, hy, kept = sea.surface(x, y, t)
    assert np.abs(h - drawn.height(x, y, t)).max() < 1e-9
    assert np.abs(np.array([hx, hy]) - drawn.slope(x, y, t)).max() < 1e-9
    for deep in (0.0, 1.5):
        v, _ = sea.below(np.full(50, deep), kept)
        assert np.abs(v.T - drawn.velocity(x, y, t, -deep)).max() < 1e-9


@pytest.mark.parametrize("name", ["NORTH_SEA", "SHALLOW"])
def test_how_a_drop_of_water_speeds_up(name):
    """The acceleration + what is carried along = the change of speed on the drop's own way, by differences."""
    sea = F.Sea(S.drawn(T.type_spec(name)))
    x, y, t, e = np.array([3.0, 40.0, -90.0]), np.array([1.0, 2.0, 60.0]), 7.0, 1e-3
    z = sea.surface(x, y, t)[0] - 0.4

    def speed(x, y, z, t):
        h, _, _, kept = sea.surface(x, y, t)
        return sea.below(h - z, kept)
    v, a = speed(x, y, z, t)
    carried, grad, _, _ = sea.along(x, y, np.full(3, 0.4), t, np.ones((3, len(sea.amp))), (x, y))
    d = v * e
    change = (speed(*(np.array([x, y, z]) + d.T), t + e)[0] - speed(*(np.array([x, y, z]) - d.T), t - e)[0]) / (2 * e)
    assert np.abs(change - a - carried).max() < 1e-3
    for i in range(3):
        d = np.zeros((3, 1))
        d[i] = e
        g = (speed(*(np.array([x, y, z]) + d), t)[0] - speed(*(np.array([x, y, z]) - d), t)[0]) / (2 * e)
        assert np.abs(g - grad[:, :, i]).max() < 1e-4


@pytest.mark.parametrize("name", ["GLASSY", "HARBOUR", "FJORD"])
def test_deep_under_short_waves_nothing_moves(name):
    """Waves of centimetres and a body metres deep: exp(-k z) and its counterpart in shallow water stay numbers."""
    drawn = S.drawn(T.type_spec(name))
    sea = F.Sea(drawn)
    kept = sea.surface(np.zeros(4), np.zeros(4), 5.0)[3]
    v, a = sea.below(np.array([3.0, 3.5, 6.0, 9.0]), kept)
    assert np.hypot(*(v[:, :2] - drawn.current).T).max() < 0.2 and np.abs(a).max() < 0.2
    sim = sim_of([SPAR, dict(BLOCK, mass=3000.0)], F.Sea(drawn, floor=-9.0))
    P, _, s = sim.run(sim.start(line(2)), 15 * 25, 25)
    assert P[-1, 1, 2] == pytest.approx(-8.5, abs=0.01) and np.abs(s.vel).max() < 0.5


def test_another_wave_does_what_the_seas_own_does():
    """A wave handed over by ``more`` (a passing ship's) = the same wave as a row of the sea."""
    a, k = 0.8, 2.0 * math.pi / 126.0
    om = math.sqrt(F.G * k)

    def other(x, y, t):
        p = k * x + 0.3 - om * t
        return a * np.sin(p), a * om * np.sin(p), 0.0, k
    ends = []
    for sea in (F.Sea(S.as_drawn([(a, 1.0, 0.0, k, 0.3, om)])), F.Sea(more=[other])):
        sim = sim_of([LOADED, PALLET, BUOY], sea)
        ends.append(sim.run(sim.start(line(3)), 30 * 25, 25)[0])
    off = np.abs(ends[0] - ends[1]).max((0, 1))          # it swings 0.8 m each way; a wrong drift would show in x
    assert off[0] < 0.3 and off[2] < 0.01


RIPPLE = 0.2, 12.0                                       # m high, m long: a ship's wave, short beside the container


def both(current, way=0.0):
    """The same wave, riding on the water of a ``current``, as a row of the sea and by ``more``; ``way`` rad."""
    a, k = RIPPLE[0], 2.0 * math.pi / RIPPLE[1]
    dx, dy, w0 = math.cos(way), math.sin(way), math.sqrt(F.G * k)
    w = w0 + k * (dx * current[0] + dy * current[1])                     # as it passes a point that stands still

    def other(x, y, t):
        s = a * np.sin(k * (dx * x + dy * y) + 0.3 - w * t)
        return s, w0 * s * dx, w0 * s * dy, k
    return (F.Sea(S.as_drawn([(a, dx, dy, k, 0.3, w)], current=current)),
            F.Sea(S.as_drawn((), current=current), more=[other]))


@pytest.mark.parametrize("current", [(0.0, 0.0), (1.0, 0.0), (-1.5, 0.0), (0.0, 1.5), (0.6, -0.8)])
def test_another_wave_in_a_current_moves_the_water_as_the_seas_own(current):
    """Task 0866f: its upward speed and acceleration were taken at a point that stands still, not going with the water."""
    x, y = np.random.default_rng(1).uniform(-30.0, 30.0, (2, 200))
    seen = []
    for sea in both(current, 0.4):
        h, hx, hy, kept = sea.surface(x, y, 7.3)
        seen.append([h, hx, hy, *np.hstack(sea.below(np.full(200, 0.5), kept)).T])
    off = np.abs(np.array(seen[0]) - np.array(seen[1])).max(1)
    assert off.max() < 2e-3, off                                         # m, m/s, m/s^2; 0.1 m/s before the repair


@pytest.mark.parametrize("current", [(0.0, 0.0), (0.5, 0.0), (1.0, 0.0), (1.5, 0.0), (-1.5, 0.0), (0.0, 1.5)])
def test_another_wave_in_a_current_moves_a_box_as_the_seas_own(current):
    """Review 0865a, finding 8: at 1 m/s the container's pitch fell from 15.5 to 9.9 degrees."""
    swings, went = [], []
    for sea in both(current):
        sim = sim_of([LOADED], sea)
        P, R, _ = sim.run(sim.start([[0.0, 0.0]], yaw=1.2), 40 * 25, 25)
        roll, pitch, _ = np.degrees(F.euler(R[300:, 0]))
        swings.append([np.ptp(P[300:, 0, 2]), np.ptp(roll), np.ptp(pitch)])
        went.append(P[-1, 0, :2] - P[0, 0, :2])
    assert np.abs(np.array(swings[1]) / swings[0] - 1.0).max() < 0.04, swings
    assert np.abs(went[0] - went[1]).max() < 0.5, went                   # of 60 m at 1.5 m/s


# ---- drift: what the study had wrong ------------------------------------------------------------------------------

@pytest.mark.parametrize("lam", [0.0, 0.9])
def test_a_small_thing_drifts_as_the_water_does(lam):
    """Stokes: a^2 w k at the surface. The study's pallet made half of it."""
    period, amp = 6.0, 0.5
    om = 2.0 * math.pi / period
    stokes = amp * amp * om ** 3 / F.G
    sim = sim_of([PALLET, LOADED], F.Sea(wave(period, amp, lam)))
    s = sim.start(line(2), yaw=[0.0, math.pi / 2])
    P, _, _ = sim.run(s, 90 * 30, 30)
    drift = (P[-1] - P[30 * 30])[:, 0] / 60.0
    assert 0.8 * stokes < drift[0] < 1.25 * stokes
    assert 0.45 * stokes < drift[1] < 1.3 * stokes       # 0.8 m deep: 0.9 of it at most, and it takes its time


def test_the_push_of_a_wave_is_the_power_it_loses():
    """Head-on at the container's own pitch period, held by a soft spring: the mean push = the power it takes out of the
    wave / the wave's speed (Stokes' small drag left aside), and less than a wall gets that sends the whole wave back."""
    period, amp = 2.55, 0.1
    c = F.G * period / (2.0 * math.pi)
    sim = sim_of([LOADED], F.Sea(wave(period, amp)))
    s = sim.start([[0.0, 0.0]])
    k = 1.5 * 12300.0 * (2.0 * math.pi / 40.0) ** 2
    out, power = [], []
    for i in range(110 * 60):
        got = {}
        s = sim.step(s, i / 60.0, watch=got)
        s.vel[:, :2] -= k * s.pos[:, :2] / (1.5 * 12300.0) / 60.0
        if i >= 50 * 60:
            out.append(s.pos[0, 0])
            power.append(got["power"][0])
    push, lost = k * np.mean(out), np.mean(power) / c
    assert push == pytest.approx(lost, rel=0.2)
    assert push < 0.5 * F.RHO * F.G * amp * amp * 6.06


@pytest.mark.parametrize("seed", [107, 7])
def test_the_container_at_beaufort_4(seed):
    """The owner's pick: within +-11 degrees 95 % of the time (+-1). And without wind or current it drifts under
    0.15 m/s (the study: 0.28). 24 containers of 10 t cargo spread over the sea, beam on at the start."""
    sea = F.Sea(S.drawn(replace(S.from_wind(4.0, chop=0.5), seed=seed)))
    sim = sim_of([LOADED] * 24, sea)
    s = sim.start(np.random.default_rng(3).uniform(-4000, 4000, (24, 2)), yaw=math.pi / 2)
    P, R, _ = sim.run(s, 100 * 30, 30)
    roll = np.degrees(np.abs(F.euler(R[900:])[0]))
    assert 10.0 < np.percentile(roll, 95) < 12.0
    drift = np.hypot(*((P[-1] - P[900]) / 70.0)[:, :2].T)
    assert 0.03 < drift.mean() < 0.15
    assert sim.clamped == 0


def test_the_container_on_the_north_sea_type():
    sim = sim_of([LOADED] * 12, F.Sea(north_sea(current=(0.0, 0.0))))
    s = sim.start(np.random.default_rng(5).uniform(-3000, 3000, (12, 2)))
    P, _, _ = sim.run(s, 80 * 30, 30)
    assert np.hypot(*((P[-1] - P[600]) / 60.0)[:, :2].T).mean() < 0.15


# ---- current, wind, shallow water, ground, line -----------------------------------------------------------------------

def test_a_current_takes_them_along():
    sim = sim_of([PALLET, BUOY, LOADED], F.Sea(S.as_drawn((), current=(0.5, -0.2))))
    s = sim.start(line(3))
    assert np.abs(s.vel[:, :2] - [0.5, -0.2]).max() < 1e-12
    s.vel[:] = 0.0
    for s in sim.frames(s, 60 * 30, 30):
        pass
    assert np.abs(s.vel[:, :2] - [0.5, -0.2]).max() < 0.07


def test_the_wind_blows_a_light_one_faster():
    sim = sim_of([LOADED, EMPTY], F.Sea(wind=(10.0, 0.0)))
    for s in sim.frames(sim.start(line(2), yaw=math.pi / 2), 90 * 30, 30):
        pass
    assert 0.1 < s.vel[0, 0] < s.vel[1, 0] < 1.5


def test_too_heavy_sinks_and_lies_there():
    sea = F.Sea(S.drawn(T.type_spec("SHALLOW")))
    assert sea.depth == 8.0
    sim = sim_of([BLOCK], sea)
    s = sim.start([[0.0, 0.0]])
    P, R, s = sim.run(s, 60 * 30, 30)
    bottom = P[:, 0, 2] - 0.5
    assert np.abs(bottom[-900:] + 8.0).max() < 0.01 and bottom.min() > -8.01
    assert np.abs(P[-1] - P[-900]).max() < 0.02
    assert np.abs(P[1:, 0, 2] - P[:-1, 0, 2]).max() * 30 < 4.0           # it falls, it does not shoot down


def test_the_ground_may_slope():
    sim = sim_of([BLOCK], F.Sea(floor=lambda x, y: -3.0 - 0.2 * x))
    P, _, s = sim.run(sim.start([[5.0, 0.0]]), 30 * 30, 30)
    assert P[-1, 0, 2] - 0.5 == pytest.approx(-4.0, abs=0.25)
    assert np.abs(P[-1] - P[-300]).max() < 0.03


def test_aground_in_water_shallower_than_the_draught():
    sim = sim_of([LOADED, SPAR], F.Sea(S.drawn(replace(T.type_spec("SHALLOW"), depth=1.2, hs=0.5)), wind=(8.0, 0.0)))
    P, R, _ = sim.run(sim.start(line(2)), 60 * 30, 30)
    assert np.isfinite(P).all() and np.abs(P[..., 2]).max() < 6.0


def test_small_and_thin_things_lie_flat_on_the_ground():
    """Not in it, not on an edge: a 5 cm bar, a 5 cm cube and a plate, put in askew."""
    sim = sim_of([dict(size=(2.0, 0.05, 0.05), mass=39.0), dict(size=(0.05,) * 3, mass=1.0),
                  dict(size=(1.0, 1.0, 0.05), mass=390.0)], F.Sea(floor=-3.0))
    P, R, s = sim.run(sim.start(line(3), R=F.rotation(np.full(3, 0.4), 0.3)), 15 * 25, 25)
    assert np.abs(P[-1, :, 2] + 2.975).max() < 1e-3 and np.sort(np.abs(R[-1, :, 2]))[:, 2].min() > 0.999
    assert P[..., 2].min() > -2.98 and np.abs(s.vel).max() < 0.01


def test_on_the_ground_it_does_not_creep():
    """Long things went 1 mm/s for ever: the solver's few rounds leave a rest, and that is not a motion."""
    sim = sim_of([dict(size=(12.0, 0.5, 0.5), mass=9000.0), dict(size=(2.0, 0.05, 0.05), mass=39.0), LOADED, BLOCK],
                 F.Sea(floor=lambda x, y: 5.0 + 0.2 * y))
    s = sim.start(line(4), R=F.rotation(np.full(4, 0.3), 0.1, 0.4), z=np.full(4, 7.5))
    _, _, a = sim.run(s, 25 * 25, 25)
    _, _, b = sim.run(a, 10 * 25, 25)
    assert np.abs(b.pos - a.pos).max() < 1e-4 and np.abs(b.R - a.R).max() < 1e-4


def test_on_a_steep_slope_it_slides_on_a_gentle_one_it_stays():
    for slope, slides in ((0.4, False), (1.0, True)):
        sim = sim_of([BLOCK], F.Sea(floor=lambda x, y: -5.0 - slope * x))
        _, _, s = sim.run(sim.start([[0.0, 0.0]]), 15 * 25, 25)
        assert (np.hypot(*s.vel[0, [0, 2]]) > 0.5) == slides


def test_put_in_where_the_ground_is_higher():
    sim = sim_of([LOADED], F.Sea(floor=0.5))
    P, _, _ = sim.run(sim.start([[0.0, 0.0]]), 50, 25)
    assert np.abs(P[:, 0, 2] - (0.5 + 0.65)).max() < 1e-3


def test_it_sinks_as_fast_as_its_drag_lets_it():
    """Archimedes against the drag, also deep down where it makes no waves any more."""
    mass = 1100.0 * float(np.prod(BOX))
    sim = sim_of([dict(size=BOX, mass=mass)], F.Sea())
    _, _, s = sim.run(sim.start([[0.0, 0.0]]), 40 * 25, 25)
    assert -s.vel[0, 2] == pytest.approx(math.sqrt(2.0 * 75.0 * BOX[2] * F.G / F.RHO), rel=0.02)


def test_spinning_in_the_air_it_gains_nothing():
    sim = sim_of([dict(EMPTY, cd_air=0.0), dict(size=(0.1, 0.1, 5.0), mass=20.0, cd_air=0.0)], F.Sea())
    s = sim.start(line(2), z=[2000.0, 2000.0])
    s.turn[:] = (3.0, 2.0, 2.0)
    I = sim.b.inertia

    def has(s):
        return np.concatenate([F._out(s.R, I * s.turn), (I * s.turn ** 2).sum(-1)[:, None]], -1)
    _, _, e = sim.run(s, 8 * 25, 25)
    a, b = has(s), has(e)
    assert np.sqrt(((a - b)[:, :3] ** 2).sum(-1) / (a[:, :3] ** 2).sum(-1)).max() < 0.02
    assert b[:, 3] == pytest.approx(a[:, 3], rel=1e-6)


@pytest.mark.parametrize("mass", [20.0, 100.0, 300.0])
def test_a_line_holds_a_light_float_down(mass):
    sim = sim_of([dict(size=(1.0,) * 3, mass=mass, tie=dict(point=(0, 0, -10), length=7, at=(0, 0, -0.5)))], F.Sea())
    P, _, _ = sim.run(sim.start([[0.0, 0.0]]), 20 * 25, 25)
    assert 7.0 < P[-1, 0, 2] - 0.5 + 10.0 < 7.08


def test_beyond_its_line_it_is_hauled_in_not_shot():
    sim = sim_of([dict(BUOY, tie=dict(point=(100.0, 0.0, -10.0), length=2.0))], F.Sea())
    fast = [np.abs(s.vel).max() for s in sim.frames(sim.start([[0.0, 0.0]]), 70 * 25, 25)]
    assert max(fast) < 5.0 and fast[-1] < 0.3


def test_which_way_its_axes_point_makes_no_difference():
    """The same container drawn with its z axis down, or with x and y the other way round: the same film."""
    sea = F.Sea(north_sea(), wind=(6.0, 2.0))
    flip, quarter = np.diag([1.0, -1.0, -1.0]), F.rotation(yaw=math.pi / 2)
    x, y, z = LOADED["size"]
    films = []
    for spec, turn in ((LOADED, np.eye(3)), (dict(LOADED, cg=(0.0, 0.0, 0.645)), flip),
                       (dict(LOADED, size=(y, x, z)), quarter)):
        sim = sim_of([spec], sea)
        P, R, _ = sim.run(sim.start([[0.0, 0.0]], R=[turn]), 20 * 25, 25)
        films.append((P, R @ turn.T))
    for P, R in films[1:]:
        assert np.abs(P - films[0][0]).max() < 1e-6 and np.abs(R - films[0][1]).max() < 1e-6


def test_a_tied_one_stays_near_its_point():
    tie = lambda i, k: dict(k, tie=dict(point=(60.0 * i, 0.0, -35.0), length=40.0, at=(k["size"][0] / 2, 0.0, 0.0)))
    sim = sim_of([tie(i, k) for i, k in enumerate([LOADED, PALLET, BUOY])], F.Sea(north_sea(), wind=(12.0, 0.0)))
    s = sim.start(line(3))
    P, R, s = sim.run(s, 90 * 30, 30)
    at = P + np.einsum("fnij,nj->fni", R, sim.b.tie_at)
    far = np.sqrt(((at - sim.b.tie_point) ** 2).sum(-1))
    assert far.max() < 42.0 and far[-1].min() > 35.0


# ---- let go, hit, wrong, same ----------------------------------------------------------------------------------------

def test_hanging_then_let_go():
    sim = sim_of([LOADED, BUOY], F.Sea(north_sea()))
    s = sim.start(line(2))
    hang = lambda t: ([0], [[0.0, 0.0, 4.0 - t]], [np.eye(3)], [[0.0, 0.0, -1.0]], [[0.0, 0.0, 0.0]]) if t < 3.0 else None
    P, _, _ = sim.run(s, 40 * 30, 30, held=hang)
    assert P[60, 0, 2] == pytest.approx(2.0, abs=1e-9) and P[0, 0, 2] == 4.0
    assert abs(P[-300:, 0, 2].mean() - F.lying(sim.b).z[0]) < 0.5


def test_a_hit_keeps_the_momentum():
    sim = sim_of([LOADED, PALLET], F.Sea(north_sea()))
    s = sim.step(sim.start(line(2)), 0.0)
    before = s.copy()
    hit = np.array([4000.0, -900.0, 100.0])
    sim.push(s, 0, hit, s.pos[0] + [0.0, 1.0, 0.0])
    sim.push(s, 1, -hit * 1e-3, s.pos[1])
    A = s.water[0]
    got = sim.b.mass[:, None] * (s.vel - before.vel) + F._times(A, s.vel - before.vel)
    assert np.abs(got[0] - hit).max() < 1e-8 and np.abs(got[1] + hit * 1e-3).max() < 1e-9
    assert (s.turn[0] != before.turn[0]).any() and np.abs(s.turn[1] - before.turn[1]).max() < 1e-9


def test_a_hit_before_the_first_step():
    """The water that moves along counts at once, or the next step makes momentum from nothing."""
    speeds = []
    for first in (False, True):
        sim = sim_of([LOADED], F.Sea())
        s = sim.start([[0.0, 0.0]])
        s = sim.step(s, 0.0) if first else s
        sim.push(s, -1, (0.0, 12300.0, 0.0), s.pos[0])
        speeds.append(s.vel[0, 1])
    assert speeds[0] == pytest.approx(speeds[1], rel=1e-6) and speeds[0] < 0.95


def test_picking_some_and_angles_there_and_back():
    b = F.Bodies([dict(LOADED, tie=dict(point=(0, 0, 5), length=3)), PALLET, BUOY])
    assert b.take([True, False, True]).names == ["Container", "Buoy"] == b.take([0, 2]).names
    r = np.random.default_rng(0).uniform(-1.5, 1.5, (3, 20))
    assert np.abs(np.array(F.euler(F.rotation(*r))) - r).max() < 1e-12


def test_one_without_a_number_stops_with_its_name():
    sim = sim_of([PALLET, dict(BUOY, name="Buoy 7")], F.Sea(north_sea()))
    s = sim.start(line(2))
    s.vel[1, 0] = math.nan
    with pytest.raises(FloatingPointError, match="Buoy 7") as e:
        sim.run(s, 30, 30)
    assert "Pallet" not in str(e.value)


@pytest.mark.parametrize("spec, words", [
    (dict(size=BOX), "weight must be a number"), (dict(size=BOX, mass=0.0), "more than 0"),
    (dict(size=(1.0, 1.0), mass=1.0), "size must be 3 numbers"), (dict(size=(1.0, 1.0, math.nan), mass=1.0), "size"),
    (dict(size=(1.0, 1.0, 1e-4), mass=1.0), "between"), (dict(size=(1, 1, 1), mass=5, volume=2.0), "volume"),
    (dict(size=(1, 1, 1), mass=5, volume=0.0), "volume"), (dict(size=(1, 1, 1), mass=5, tie=(0, 0, 0)), "line needs"),
    (dict(size=(1, 1, 1), mass=5, tie=dict(point=(0, 0, 0), length=1, at=(5, 0, 0))), "line's place"),
    (dict(size=(1, 1, 1), mass=5, cg=(0, 0, 2)), "centre of gravity"), (dict(size=(1, 1, 1), mass="x"), "weight"),
    (dict(size=(1, 1, 1), mass=5, tie=dict(point=(0, 0, 0))), "line's length")])
def test_a_wrong_one_is_refused_in_words(spec, words):
    with pytest.raises(ValueError, match=words) as e:
        F.Bodies([PALLET, dict(spec, name="Crate 3")])
    assert str(e.value).startswith("Crate 3: ")


def test_the_same_film_twice_alone_and_among_others():
    sea = F.Sea(north_sea(), wind=(9.0, 0.0), floor=lambda x, y: np.where(x < 260.0, -7.0, -2.0))
    turns = dict(size=(6.0, 1.0, 1.0), mass=3000.0)                          # turns over when put in
    small, long = dict(size=(0.05,) * 3, mass=0.1), dict(size=(300.0, 40.0, 10.0), mass=6e7)
    specs = MIX + [turns, small, long, dict(PALLET, tie=dict(point=(225, 0, -7), length=6)), LOADED, SPAR]
    xy, yaw = line(12, 25.0), np.linspace(0.0, 3.0, 12)

    def film(pick):
        sim = sim_of([specs[i] for i in pick], sea)
        P, R, _ = sim.run(sim.start(xy[pick], yaw=yaw[pick]), 90, 30, t=12.0)
        return P, R
    every = np.arange(12)
    P, R = film(every)
    P2, R2 = film(every)
    assert np.array_equal(P, P2) and np.array_equal(R, R2)
    for pick in (np.array([5]), np.array([7, 2, 0]), every[::-1]):
        Pp, Rp = film(pick)
        assert np.array_equal(P[:, pick], Pp) and np.array_equal(R[:, pick], Rp)


def test_no_blow_up_in_the_severe_storm():
    spec = T.type_spec("SEVERE_STORM")
    sim = sim_of(MIX, F.Sea(S.drawn(spec), wind=(S.bft_to_ms(spec.wind_bft), 0.0)))
    fastest = 0.0
    for s in sim.frames(sim.start(line(6)), 60 * 30, 30):
        fastest = max(fastest, float(np.abs(s.vel).max()))
    assert fastest < 14.0 and sim.clamped == 0
    assert np.abs(np.einsum("nij,nkj->nik", s.R, s.R) - np.eye(3)).max() < 1e-9


def test_frame_rates_and_nobody():
    sim = sim_of([], F.Sea(north_sea()))
    P, R, _ = sim.run(sim.start(np.zeros((0, 2))), 3, 25)
    assert P.shape == (4, 0, 3) and R.shape == (4, 0, 3, 3)
    ends = []
    for fps in (24, 60):
        sim = sim_of([LOADED], F.Sea(wave(6.0, 0.5)))
        ends.append(sim.run(sim.start([[0.0, 0.0]]), 20 * fps, fps)[0][-1, 0])
    assert np.abs(ends[0] - ends[1]).max() < 0.02


def test_it_costs_no_more_than_the_study():
    """0.6 ms a body a frame for 100 bodies on 64 waves (measured 0.3 – 0.4 on the web machine)."""
    kinds = [EMPTY, LOADED, PALLET, dict(size=(1.75, 0.45, 0.25), mass=85.0), BUOY]
    sim = sim_of([kinds[i % 5] for i in range(100)], F.Sea(north_sea(), wind=(9.0, 0.0)))
    s = sim.start(line(100, 12.0))
    took, yard = steady.best(lambda: sim.run(s, 8, 30), 5)
    assert steady.scaled(took, yard) / 8 / 100 < 0.6e-3
