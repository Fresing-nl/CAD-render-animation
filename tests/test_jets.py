"""How water flies (task 0898c, ``core/jets.py`` and ``core/jets_wet.py``): reach against published numbers, no Blender."""

SECS = 10      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

from fresing_render.core import jets as J
from fresing_render.core import jets_wet as W

# Published reach of real nozzles, still air. Read from the makers' tables as search results quote them (the documents themselves
# could not be opened on the test machine):
#   Angus LMS30          https://www.scribd.com/document/183935061/6424-1-LMS30-pdf
#   Unifire Force 50/80  https://unifire.com/wp-content/uploads/2024/01/Unifire-Complete-Product-Catalog-Spread-2024.pdf
#   AWG Turbo 2130       https://www.rescue-tec.de (AWG turbo nozzle 2130, 40/80/130 l/min)
PUBLISHED = [("Angus LMS30", "MONITOR", 3000, 7, 32, 73), ("Unifire Force 50", "MONITOR", 2000, 10, 32, 65),
             ("Unifire Force 80", "MONITOR", 5000, 10, 32, 85), ("AWG 2130, 40 l/min", "HOSE", 40, 6, 30, 15),
             ("AWG 2130, 80 l/min", "HOSE", 80, 6, 30, 22), ("AWG 2130, 130 l/min", "HOSE", 130, 6, 30, 27)]


def still(spec, rise=30.0, height=1.5, wind=(0, 0, 0)):
    M = np.eye(4)
    M[:3, :3], M[2, 3] = J.aim(0, rise), height
    return J.Way(M[None], wind=wind)


def far(spec, rise, height=1.5, wind=(0, 0, 0)):
    p = J.Paths(spec, still(spec, rise, height, wind))
    p.need(0, 0)
    x = p.P[0, 0]
    i = int(np.flatnonzero((x[1:, 2] <= 0) & (x[:-1, 2] > 0))[0])
    f = x[i, 2] / (x[i, 2] - x[i + 1, 2])
    return float(x[i, 0] + (x[i + 1, 0] - x[i, 0]) * f)


@pytest.mark.parametrize("name, kind, flow, bar, rise, metres", PUBLISHED)
def test_reach_is_the_published_one(name, kind, flow, bar, rise, metres):
    got = far(J.Spec(kind, flow, bar, J.KINDS[kind].spread), rise)
    assert abs(got - metres) < 0.15 * metres, f"{name}: {got:.1f} m, published {metres} m"


def test_more_pressure_farther_and_wind_counts():
    s = J.preset("MONITOR")
    a = [far(J.Spec("MONITOR", 3000, b, 2.4), 32) for b in (3, 5, 8, 12)]
    assert a == sorted(a) and a[0] < 0.75 * a[-1]
    calm = far(s, 32)
    assert far(s, 32, wind=(-8, 0, 0)) < 0.9 * calm < calm < 0.95 * far(s, 32, wind=(8, 0, 0))
    best = max(range(10, 80, 5), key=lambda r: far(s, r))
    assert 30 <= best <= 45


@pytest.mark.parametrize("kind", ["MONITOR", "HOSE", "FOAM", "BURST", "CONE", "CURTAIN"])
@pytest.mark.parametrize("rise", [60, 90])
def test_steep_water_comes_down_again(kind, rise):
    k = J.KINDS[kind]
    p = J.Paths(J.Spec(kind, k.flow, 2 * k.bar, k.spread), still(J.Spec(kind, k.flow, 2 * k.bar, k.spread), rise, 4.0))
    p.need(0, 0)
    assert (p.P[0, :, -1, 2] < 0).all(), f"{p.last:.1f} s are not enough"


def test_no_part_of_a_picture_hangs_on_which_was_asked_first():
    s = J.preset("MONITOR")
    M = np.tile(np.eye(4), (100, 1, 1))
    for e in range(100):
        M[e, :3, :3], M[e, :3, 3] = J.aim(e * 0.5, 25), (e * 0.1, 0, 3)
    way = lambda: J.Way(M, fps=25.0)
    a, b = J.Paths(s, way()), J.Paths(s, way())
    for e in range(100):
        a.need(e, e)
    b.need(70, 71)
    b.need(0, 99)
    assert np.array_equal(a.P, b.P) and np.array_equal(a.V, b.V)


def test_water_flies_on_where_it_was_sent():
    """The nozzle turns away; water let go before keeps its direction."""
    s = J.preset("MONITOR")
    M = np.tile(np.eye(4), (50, 1, 1))
    for e in range(50):
        M[e, :3, :3], M[e, 2, 3] = J.aim(0 if e < 20 else 90, 25), 3
    p = J.Paths(s, J.Way(M, fps=25.0))
    p.need(0, 49)
    early, late = p.P[10, 0, 30], p.P[40, 0, 30]
    assert abs(early[1]) < 0.05 * early[0] and abs(late[0]) < 0.05 * late[1]


@pytest.mark.parametrize("kind", J.ORDER)
def test_every_kind_draws_something_sound(kind):
    s = J.preset(kind)
    p = J.Paths(s, still(s, J.KINDS[kind].height, 2.0))
    p.need(0, 0)
    h = J.on_plane(p, 0.0)
    pic = J.picture(p, h, lambda x, y: np.zeros(np.shape(x)), 20.0)
    again = J.picture(p, h, lambda x, y: np.zeros(np.shape(x)), 20.0)
    flat = [np.asarray(a) for part in vars(pic).values() for a in (part if isinstance(part, tuple) else (part,)) if a is not None]
    flat2 = [np.asarray(a) for part in vars(again).values() for a in (part if isinstance(part, tuple) else (part,)) if a is not None]
    assert sum(a.size for a in flat) > 100
    assert all(np.isfinite(a).all() for a in flat if a.dtype.kind == "f")
    assert all(np.array_equal(a, b) for a, b in zip(flat, flat2))


def test_aimer_and_back():
    s = J.preset("MONITOR")
    for want in (20.0, 45.0, 60.0):
        rise = J.rise_for(s, want, -3.0)
        assert abs(far(s, rise, 3.0) - want) < 1.0, (want, rise)
    top = J.rise_for(s, 500.0, -3.0)
    assert 30 < top < 45
    assert J.rise_for(s, 45.0, -3.0, high=True) > 45


def test_aim_and_angles():
    for t, r in ((0, 0), (30, 20), (-120, -40), (170, 80)):
        z = J.aim(t, r)[:, 2]
        assert np.allclose(J.angles(z), (t, r), atol=1e-6)


def test_marks_are_read_or_refused():
    a = J.mark("BAR", (0, 1, 2), (0, 0, -1), across=(0, 1, 0), name="Rear bar", width=2.0)
    got = J.read_marks(J.marks([a, J.mark("MIST", (1, 0, 0), (1, 0, 0))]))
    assert [g["kind"] for g in got] == ["BAR", "MIST"] and got[0]["name"] == "Rear bar" and got[0]["spec"].width == 2.0
    for bad in ("", "nonsense", "[1, 2]", '{"kind": "TEA"}', '{"kind": "BAR", "at": [0, 0]}'):
        assert not J.read_marks(bad)
    with pytest.raises(ValueError):
        J.mark("TEA", (0, 0, 0), (1, 0, 0))


# ---- the wet ground ------------------------------------------------------------------------------------------------

def floor(body, o, d, far, any_body=False):
    z = np.where(d[2] < 0, o[:, 2] / -min(d[2], -1e-9), np.inf)
    n = np.tile([0.0, 0, 1], (len(o), 1))
    return (z, n, np.zeros(len(o), int)) if any_body else (z, n)


def test_a_driving_bar_wets_a_lane_without_gaps():
    s = J.preset("BAR")
    E = 101
    M = np.tile(np.eye(4), (E, 1, 1))
    M[:, :3, :3] = J.aim(0, -70)
    M[:, 0, 3], M[:, 2, 3] = np.arange(E) * 0.12, 0.4                        # 3 m/s
    p = J.Paths(s, J.Way(M, fps=25.0))
    p.need(0, E - 1)
    h = J.on_plane(p, 0.0)
    if h.on.max() < 0:
        h.on[h.age < J.NONE / 2] = 0
    got = W.patches(W.spots(p, h), floor)
    assert len(got) == 1
    q = got[0]
    v = q.values(5.0)
    lane = (np.abs(q.P[:, 1]) < 1.0) & (q.P[:, 0] > 0.6) & (q.P[:, 0] < 11.0)
    assert (v[lane, 0] > 0.5).mean() > 0.97, "the lane has gaps"
    # Both wet edges vary along the drive, including after the truck has left.
    for sign in (-1, 1):
        across = sign * q.P[:, 1]
        rim = [across[(v[:, 0] > .45) & (np.abs(q.P[:, 0] - x) < q.size)].max() for x in np.arange(1, 11, .1)]
        assert np.ptp(rim) > .05
    ahead = q.P[:, 0] > 8.0
    assert q.values(2.0)[ahead, 0].max() < 0.05, "wet before the truck was there"
    a, b = q.values(2.0)[:, 0], q.values(4.0)[:, 0]
    assert (b >= a - 1e-6).all()


def test_wet_grows_and_stays_within_its_size():
    s = J.preset("HOSE")
    p = J.Paths(s, still(s, 20))
    p.need(0, 0)
    h = J.on_plane(p, 0.0)
    h.on[h.age < J.NONE / 2] = 0
    got = W.patches(W.spots(p, h), floor)
    assert got and sum(len(q.P) for q in got) <= 2 * W.MOST_CELLS and sum(len(q.cell) for q in got) <= 2 * W.MOST_EVENTS
    area = [sum(float((q.values(t)[:, 0] > 0.5).sum()) * q.size ** 2 for q in got) for t in (1, 4, 20)]
    assert area[0] <= area[1] <= area[2] and 0.3 < area[2] < 60
    assert math.isfinite(area[2])


def test_strands_share_each_short_interval_of_steady_flow():
    for kind in ("MONITOR", "BAR"):
        s = J.preset(kind)
        p = J.Paths(s, still(s))
        rate = J.lumps(p)["body"]
        _, _, _, tau, _, ray = J._sent(p, rate, 2, 1, 1)
        # With one release per ray per group, no ray waits more than two groups.
        gaps = [np.diff(tau[ray == r]).max() for r in range(p.R)]
        assert max(gaps) * rate < 2 * p.R + 1


def test_a_short_hit_runs_down_before_it_feeds_the_pool():
    # A pulse high on a vertical wall. The wall is x=0, floor z=0.
    def room(body, o, d, far, any_body=False):
        if d[0] < -0.5:
            return o[:, 0], np.tile([1., 0, 0], (len(o), 1))
        return floor(body, o, d, far, any_body)
    at = np.array([[0., 0., 2.4]])
    s = W.Spots(np.array([1.]), np.array([.18]), at, np.array([[1., 0, 0]]), np.array([.38]),
                np.array([95.]), np.array([0]), at)
    hits = W.run_off(s, room)
    wall, ground = sorted(W.patches(hits, room), key=lambda p: p.up)
    first = hits.t0[1:].min()
    assert not ground.values(first)[:, 0].any()
    foot = (wall.P[:, 2] > 0) & (wall.P[:, 2] < .15)
    assert foot.any() and wall.values(first + .04)[foot, 0].max() > .5
    assert ground.values(first + 1)[:, 1].sum() > ground.values(first + .02)[:, 1].sum()
    # A running highlight moves after shutoff, then leaves just the stain.
    sheen = wall.values(first + .04)[foot, 1]
    assert sheen.max() > .1 and not np.array_equal(sheen, wall.values(first + .12)[foot, 1])
    drained = wall.values(first + 6)[foot]
    assert drained[:, 0].max() > .5 and drained[:, 1].max() == 0
    band = np.abs(wall.P[:, 2] - 1.) < wall.size / 2
    wet = wall.values(first + 1)[band, 0][np.argsort(wall.P[band, 1])] > .5
    assert np.count_nonzero(np.diff(wet.astype(int)) == 1) >= 2


def test_every_bar_fan_contributes_and_thins_at_the_edges():
    s = J.preset("BAR")
    p = J.Paths(s, still(s, -70, .35))
    p.need(0, 0)
    h = J.on_plane(p, 0)
    h.on[:] = 0
    spots = W.spots(p, h)
    assert len(spots) == p.R
    assert np.allclose(np.sort(spots.p[:, 1]), np.sort(h.at[0, :, 1]))
    road, = W.patches(spots, floor)
    v = road.values(.2)[:, 0]
    assert (v[np.abs(road.P[:, 1]) < 1.0] > .8).any()
    assert ((v > .05) & (v < .85) & (abs(road.P[:, 1]) > 1.2)).sum() > 5


def test_a_dribble_never_swells_wider_than_the_full_stream():
    s = J.preset("MONITOR")
    p = J.Paths(s, J.Way(still(s, -8., 4.).M, on=[.03]))
    p.need(0, 0)
    points, faces, _ = J._tube(p, J.on_plane(p, 0.), 1.)
    assert faces.size
    rings = points.reshape(-1, J.SIDES, 3)
    radii = np.linalg.norm(rings - rings.mean(axis=1, keepdims=True), axis=2)
    assert radii[0].mean() < .35 * s.opening
    assert radii[:12].max() < .5 * s.opening


def test_last_drops_fall_from_the_lip_under_gravity():
    s = J.preset("MONITOR")
    on = J.levels(s.kind, True, [(0., False)], 101, 25.)
    p = J.Paths(s, J.Way(np.repeat(still(s, 0, 4.).M, len(on), axis=0), on=on))
    p.need(0, 100)
    h = J.on_plane(p, 0.)
    ground = J.Ground(0, 0, 1, np.zeros((1, 1)), 0.)
    def drips(t):
        pic = J.picture(p, h, ground, t)
        near = (np.abs(pic.P[:, 0]) < .10) & (pic.P[:, 2] < 3.98) & (pic.P[:, 2] > 3.45)
        return dict(zip(pic.key[near], pic.V[near, 2]))
    a, b = drips(2.2), drips(2.24)
    assert any(abs(b[i] - a[i] + J.G * .04) < .001 for i in a.keys() & b.keys())
    assert not drips(2.9)
