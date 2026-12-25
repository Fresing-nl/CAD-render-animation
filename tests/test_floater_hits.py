"""Task 0840c: floating things bump into ships, quays, piles and each other (core/floater_hits.py), and a ship's own waves
rock them (core/floater_waves.py) – no Blender. How deep one thing lies in another is worked out here from plain boxes and
half planes, never with the code under test. The numbers: tasks/0840/FLOAT-API.md, "Hits"."""
import math

import numpy as np
import pytest

from fresing_render.core import floater_hits as H
from fresing_render.core import floater_waves as FW
from fresing_render.core import floaters as F
from fresing_render.core import wake as W
from vessel_hulls import block_box, moved, shape

FPS = 25
BOX = dict(name="Container", size=(6.06, 2.44, 2.59), mass=12300.0, cg=(0.0, 0.0, -0.645))
PALLET = dict(name="Pallet", size=(1.2, 0.8, 0.144), mass=25.0)
CRATE = dict(name="Crate", size=(1.6, 1.2, 1.1), mass=600.0)
MOST = 0.02                                       # m: the owner's rule


def skin(size, cg, n=7):
    """Points all over a box, from its centre of gravity."""
    g = np.stack(np.meshgrid(*[np.linspace(-0.5, 0.5, n)] * 3, indexing="ij"), -1).reshape(-1, 3)
    return g[(np.abs(g) == 0.5).any(-1)] * size - np.array(cg)


def in_box(p, lo, hi):
    """How deep the points lie in an upright box (m, < 0: outside)."""
    return float(np.minimum(p - lo, hi - p).min(-1).max())


def in_each_other(b, i, j, P, R):
    deep = -1e9
    for a, c in ((i, j), (j, i)):
        q = ((skin(b.size[a], b.cg[a]) @ R[a].T + P[a]) - P[c]) @ R[c] + b.cg[c]
        deep = max(deep, float((b.size[c] / 2.0 - np.abs(q)).min(-1).max()))
    return deep


def film(specs, xy, obstacles=(), sea=None, seconds=8.0, vel=None, yaw=0.0, fps=FPS, **kw):
    b = F.Bodies(specs)
    sim = F.Sim(b, sea or F.Sea())
    s = sim.start(xy, yaw=yaw)
    if vel is not None:
        s.vel[:] = vel
    hits = H.Hits(sim, obstacles, **kw)
    P, R, V = [], [], []
    for q in sim.frames(s, int(seconds * fps), fps, after=hits):
        P.append(q.pos.copy()), R.append(q.R.copy()), V.append(q.vel.copy())
    return b, np.array(P), np.array(R), np.array(V), hits


def quay(**kw):
    """A wall along x, its front at y = -4, its top 2 m over the water (block_box stands on z = 0)."""
    return H.Obstacle("the quay", [moved(block_box(60.0, 6.0, 8.0), 0.0, -7.0, -6.0)], (-4.0, 4.0), **kw)


def deepest(b, P, R, lo, hi, own=lambda f, p: p):
    return max(in_box(own(f, skin(b.size[i], b.cg[i]) @ R[f, i].T + P[f, i]), lo, hi)
               for f in range(len(P)) for i in range(len(b)))


# ---- a wall, a pile, a quay's top --------------------------------------------------------------------------------------

@pytest.mark.parametrize("yaw", [0.0, 0.4, 1.2])
def test_a_container_drifts_into_the_quay_and_bounces_off(yaw):
    b, P, R, V, hits = film([BOX], [(0.0, 0.0)], [quay()], vel=[(0.4, -2.0, 0.0)], yaw=yaw)
    assert hits.log and hits.log[0][1] == 0 and hits.log[0][2] == "the quay"
    assert deepest(b, P, R, [-30.0, -10.0, -6.0], [30.0, -4.0, 2.0]) < MOST
    assert np.abs(V[:, 0]).max() < 2.1 and not hits.overlapping and not hits.squeezed


def test_a_pile():
    a = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    ring = np.column_stack([0.4 * np.cos(a), 0.4 * np.sin(a)])
    V = np.concatenate([np.column_stack([ring, np.full(32, z)]) for z in (-8.0, 3.0)])
    T = np.array([q for i in range(32) for q in ((i, (i + 1) % 32, 32 + i), ((i + 1) % 32, 32 + (i + 1) % 32, 32 + i))])
    b, P, R, _v, hits = film([BOX], [(0.0, 3.0)], [H.Obstacle("a pile", [(V, T)], (-4.0, 4.0))], vel=[(0.0, -2.0, 0.0)], yaw=0.1)
    assert hits.log
    # the pile's points in the container
    pile = np.concatenate([np.column_stack([ring, np.full(32, z)]) for z in np.linspace(-2.0, 2.0, 41)])
    deep = max(float((b.size[0] / 2.0 - np.abs((pile - P[f, 0]) @ R[f, 0] + b.cg[0])).min(-1).max()) for f in range(len(P)))
    assert deep < MOST


def test_let_go_over_the_quay_it_lies_on_it():
    b = F.Bodies([CRATE])
    sim = F.Sim(b, F.Sea())
    s = sim.start([(0.0, -7.0)], z=[4.0])
    hits = H.Hits(sim, [quay()])
    for q in sim.frames(s, 200, FPS, after=hits):
        pass
    assert abs(q.pos[0, 2] - (2.0 + 0.55)) < MOST and np.abs(q.vel).max() < 0.05
    assert F.euler(q.R[0]) == pytest.approx((0.0, 0.0, 0.0), abs=0.01)


def test_a_quay_drawn_as_a_sheet_carries_too():
    """Only a deck of two triangles and a front wall, no bottom, no back – as the app's own quay is drawn."""
    P = np.array([(-30, -40, 2), (30, -40, 2), (30, -4, 2), (-30, -4, 2), (-30, -4, -6), (30, -4, -6)], float)
    T = np.array([(0, 1, 2), (0, 2, 3), (3, 2, 5), (3, 5, 4)])
    b = F.Bodies([CRATE, CRATE])
    sim = F.Sim(b, F.Sea())
    s = sim.start([(0.0, -20.0), (0.0, -3.0)], z=[4.0, 0.0])
    s.vel[1] = (0.0, -1.5, 0.0)
    hits = H.Hits(sim, [H.Obstacle("the quay", [(P, T)], (-4.0, 4.0), region=(-25.0, -30.0, 25.0, 10.0))])
    for q in sim.frames(s, 200, FPS, after=hits):
        assert (skin(b.size[1], b.cg[1]) @ q.R[1].T + q.pos[1])[:, 1].min() > -4.0 - MOST
    assert abs(q.pos[0, 2] - (2.0 + 0.55)) < MOST and np.abs(q.vel[0]).max() < 0.05


def test_a_dock_basin_stays_open():
    """Four walls round a container: it floats inside (``keep``), and hits them from there."""
    walls = [moved(block_box(20.0, 2.0, 6.0), 0.0, y, -4.0) for y in (-6.0, 6.0)] + \
            [moved(block_box(2.0, 14.0, 6.0), x, 0.0, -4.0) for x in (-10.0, 10.0)]
    dock = H.Obstacle("the dock", walls, (-3.0, 3.0), keep=[(0.0, 0.0)])
    b, P, R, _v, hits = film([BOX, PALLET], [(0.0, 0.0), (5.0, 2.0)], [dock], vel=[(2.0, 1.5, 0.0), (-1.0, 1.0, 0.0)],
                             yaw=[0.4, 0.0], seconds=12.0)
    assert hits.log and not hits.overlapping
    for lo, hi in (([-10, -7, -4], [10, -5, 2]), ([-10, 5, -4], [10, 7, 2]), ([-11, -7, -4], [-9, 7, 2]), ([9, -7, -4], [11, 7, 2])):
        assert deepest(b, P, R, np.array(lo, float), np.array(hi, float)) < MOST
    assert max(in_each_other(b, 0, 1, p, r) for p, r in zip(P, R)) < MOST


# ---- each other --------------------------------------------------------------------------------------------------------

def test_two_containers_hit_and_keep_their_momentum():
    b = F.Bodies([BOX, BOX, PALLET])
    sim = F.Sim(b, F.Sea())
    s = sim.start([(0.0, 0.0), (3.0, 4.6), (0.0, -3.0)], yaw=[0.0, 0.7, 0.3])
    s.vel[:] = [(0.0, 1.5, 0.0), (0.0, -1.5, 0.0), (0.0, 0.8, 0.0)]
    hits, lost, pushed = H.Hits(sim), [], []

    def momentum(q):
        """With the water that moves along (its added mass, the solver's own ``water``)."""
        return b.mass[:, None] * q.vel + F._times(q.water[0], q.vel)

    def after(q, t):
        a = momentum(q)
        hits(q, t)
        d = momentum(q) - a
        lost.append(np.abs(d.sum(0)).max()), pushed.append(np.abs(d).max())
    P, R = [], []
    for q in sim.frames(s, 200, FPS, after=after):
        P.append(q.pos.copy()), R.append(q.R.copy())
    assert max(pushed) > 5000.0 and max(lost) < 1e-6 * max(pushed)
    assert {(a, n) for _t, a, n, _v in hits.log} >= {(0, "Container")}
    assert max(in_each_other(b, i, j, p, r) for p, r in zip(P, R) for i in range(3) for j in range(i)) < MOST


def test_alone_as_among_others_that_it_never_meets():
    wall = quay()
    _b, P, _r, _v, _h = film([BOX], [(0.0, 0.0)], [wall], vel=[(0.0, -1.5, 0.0)], seconds=6.0)
    _b, Q, _r, _v, _h = film([BOX, CRATE], [(0.0, 0.0), (25.0, 30.0)], [wall], vel=[(0.0, -1.5, 0.0), (0.0, 0.0, 0.0)], seconds=6.0)
    assert np.abs(P[:, 0] - Q[:, 0]).max() < 1e-9


def test_the_same_film_every_time():
    a, b = (film([BOX, CRATE], [(0.0, 0.0), (1.0, 3.0)], [quay()], vel=[(0.0, -1.5, 0.0), (0.0, -2.0, 0.0)], yaw=[0.3, 1.0])
            for _ in (0, 1))
    assert np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2]) and a[4].log == b[4].log


def test_hits_off_is_todays_film():
    sim = F.Sim(F.Bodies([BOX]), F.Sea())
    plain = [q.pos.copy() for q in sim.frames(sim.start([(0.0, 20.0)]), 50, FPS)]
    s = sim.start([(0.0, 20.0)])
    assert np.array_equal(plain, [q.pos.copy() for q in sim.frames(s, 50, FPS, after=H.Hits(sim, [quay()]))])


# ---- a ship ------------------------------------------------------------------------------------------------------------

def test_a_ship_pushes_it_aside():
    """10 knots, and the container's points seen from the ship never lie in her box-shaped hull."""
    n = FPS * 14
    x = np.linspace(-38.0, 34.0, n)
    path = H.Path(np.column_stack([x, 0 * x, 0 * x]), np.broadcast_to(np.eye(3), (n, 3, 3)), FPS)
    ship = H.Obstacle("the tug", [moved(block_box(32.0, 10.0, 6.0), 0.0, 0.0, -3.0)], (-4.0, 4.0), path)
    b, P, R, V, hits = film([BOX], [(0.0, 4.2)], [ship], seconds=14.0, yaw=0.5)
    assert hits.log[0][2] == "the tug"
    # (frame f of the film = the path's row f)
    deep = deepest(b, P[:n], R[:n], [-16.0, -5.0, -3.0], [16.0, 5.0, 3.0],
                   lambda f, p: p - [x[f], 0.0, 0.0])
    assert deep < MOST
    assert np.abs(V).max() < 1.4 * (x[1] - x[0]) * FPS                     # (never flung off)


def squeeze(last, seconds=16.0):
    n = int(FPS * seconds) + 1
    y = np.linspace(12.0, last, n)
    ship = H.Obstacle("the ship", [moved(block_box(80.0, 8.0, 8.0), 0.0, 0.0, -4.0)], (-4.0, 4.0),
                      H.Path(np.column_stack([0 * y, y, 0 * y]), np.broadcast_to(np.eye(3), (n, 3, 3)), FPS))
    return y, film([BOX], [(0.0, 0.0)], [quay(), ship], seconds=seconds, yaw=0.5)


def test_between_ship_and_quay_with_room():
    """The ship's side ends 2.7 m from the quay, the container is 2.44 m wide: it turns along the wall and lies there."""
    y, (b, P, R, V, hits) = squeeze(-4.0 + 2.7 + 4.0)
    assert not hits.squeezed and np.abs(V).max() < 1.5
    assert deepest(b, P, R, [-30.0, -10.0, -6.0], [30.0, -4.0, 2.0]) < MOST
    assert deepest(b, P, R, [-40.0, -4.0, -4.0], [40.0, 4.0, 4.0], lambda f, p: p - [0.0, y[f], 0.0]) < MOST


def test_between_ship_and_quay_without_room_it_does_not_fly_off():
    y, (_b, P, _r, V, hits) = squeeze(-4.0 + 1.5 + 4.0)
    assert 0 in hits.squeezed
    _t, deep, names = hits.squeezed[0]
    assert 0.2 < deep < 1.0 and set(names) == {"the quay", "the ship"}
    assert np.abs(V).max() < 1.0 and np.abs(P[:, 0, 0]).max() < 3.0 and abs(P[-1, 0, 2] - P[0, 0, 2]) < 0.5


# ---- found by the independent tester of task 0840c ---------------------------------------------------------------------

def test_equal_containers_in_line_do_not_go_into_each_other():
    """Side against side exactly in line, a ship pushes the row: the edges of one lie in the side faces of the next."""
    t = np.arange(8 * FPS + 1) / FPS
    path = H.Path(np.column_stack([-9.0 + 2.0 * t, 0.0 * t, 0.0 * t]), np.repeat(np.eye(3)[None], len(t), 0), FPS)
    ship = H.Obstacle("the boat", [moved(block_box(20.0, 12.0, 6.0), -10.0, 0.0, -3.0)], (-4.0, 4.0), path=path)
    b, P, R, V, hits = film([dict(BOX, name="C%d" % i) for i in range(3)], [(-6.0 + 2.6 * i, 0.0) for i in range(3)],
                            [ship], yaw=math.pi / 2.0)
    assert max(in_each_other(b, i, i + 1, P[f], R[f]) for f in range(len(P)) for i in range(2)) < MOST
    assert P[-1, 0, 0] < P[-1, 1, 0] < P[-1, 2, 0] and not hits.squeezed


def test_fast_hits_corner_on():
    rng = np.random.default_rng(3)
    for k in range(6):
        yaw, off = rng.uniform(-3.0, 3.0, 2), rng.uniform(-1.5, 1.5)
        b, P, R, V, hits = film([BOX, dict(CRATE, name="B")], [(0.0, 0.0), (6.5, off)], seconds=1.5,
                                vel=[(0.0, 0.0, 0.0), (-6.0, 0.0, 0.0)], yaw=yaw, fps=60)
        assert hits.log and max(in_each_other(b, 0, 1, P[f], R[f]) for f in range(len(P))) < MOST, k


def test_a_round_rubbing_strip_is_seen():
    a = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    for r in (0.15, 0.3, 0.6):
        ring = np.column_stack([r * np.cos(a), 0.0 * a, 0.1 + r * np.sin(a)])
        P = np.r_[ring + (0.0, -3.0, 0.0), ring + (0.0, 3.0, 0.0), [[0.0, -3.0, 0.1], [0.0, 3.0, 0.1]]]
        n = np.arange(24)
        m = (n + 1) % 24
        T = np.r_[np.c_[n, m, 24 + n], np.c_[m, 24 + m, 24 + n], np.c_[m, n, 0 * n + 48], np.c_[24 + n, 24 + m, 0 * n + 49]]
        ob = H.Obstacle("hull", [moved(block_box(11.0, 6.0, 5.0), -5.5, 0.0, -3.0), (P, T)], (-6.0, 8.0))
        assert abs(ob.distance(np.array([[r, 0.0, 0.1]]))[0][0]) < MOST, r


def test_shapes():
    g = np.random.default_rng(1).normal(size=(4000, 3))
    g *= 1.5 / np.sqrt((g * g).sum(-1))[:, None]
    s = H.shape(g)
    assert (g @ s.N.T - s.c).max() < MOST and len(s.V) <= 260        # a ball buoy 3 m across
    with pytest.raises(ValueError):
        H.shape([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]])


def test_a_mesh_drawn_twice_once_inside_out_is_an_obstacle():
    P, T = block_box(4.0, 4.0, 4.0)
    P = np.asarray(P, float) - (0.0, 0.0, 2.0)
    ob = H.Obstacle("x", [(P, T), (P, np.asarray(T)[:, ::-1])], (-4.0, 4.0))
    assert ob.distance(np.array([[0.0, 0.0, 0.0]]))[0][0] < -1.5


def test_held_takes_numbers_as_well_as_yes_and_no():
    for held in ([1], [False, True]):
        b, P, R, V, hits = film([BOX, dict(BOX, name="B")], [(0.0, 0.0), (6.3, 0.0)], seconds=1.0,
                                vel=[(2.0, 0.0, 0.0), (0.0, 0.0, 0.0)], held=lambda t, held=held: held)
        assert hits.log and np.abs(P[:, 1, :2] - P[0, 1, :2]).max() < 1e-6 and V[-1, 0, 0] < 0.2


def test_her_waves_do_not_jolt_when_she_turns_back():
    """Where she comes back beside her own way the picture changes over from her older waves to the new ones at once; as
    a push on the water that was a jump of 8 cm in 1/60 s."""
    t = np.arange(1, 1801) / 30.0
    psi = np.clip((t - 20.0) / 18.0, 0.0, 1.0) * math.pi
    x, y = np.cumsum(5.144 * np.cos(psi)) / 30.0 - 60.0, np.cumsum(5.144 * np.sin(psi)) / 30.0
    waves = FW.ShipWaves(W.track(t, x, y, psi, 0.0 * t + 5.144, 0.0 * t, (0.0, 0.0)), W.Hull(length=32.0, hb=6.0))
    assert len(waves.p.layers) > 1
    X, Y = np.array([38.37]), np.array([30.21])
    h = np.array([float(waves.height(X, Y, 35.5 + i / 60.0)[0]) for i in range(180)])
    assert np.abs(h).max() > 0.05 and np.abs(np.diff(h, n=2)).max() < 0.01


def test_what_starts_in_a_ship_is_said_and_passes_through():
    ship = H.Obstacle("the ship", [moved(block_box(30.0, 8.0, 8.0), 0.0, 0.0, -4.0)], (-4.0, 4.0))
    _b, _p, _r, V, hits = film([BOX], [(0.0, 3.0)], [ship], seconds=2.0)
    assert hits.overlapping == {("Container", "the ship")} and np.abs(V).max() < 0.5


def test_nothing_in_the_way_is_no_obstacle():
    assert not H.Obstacle("a bridge", [moved(block_box(30.0, 8.0, 2.0), 0.0, 0.0, 20.0)], (-4.0, 4.0))


# ---- the ship's own waves ---------------------------------------------------------------------------------------------

def sailing(kn=10.0, seconds=24.0, length=32.0, beam=12.0, x0=-60.0):
    t = np.arange(1, int(seconds * FPS) + 1) / FPS
    u = kn * 1852.0 / 3600.0
    return FW.ShipWaves(W.track(t, x0 + u * t, 0 * t, 0 * t, 0 * t + u, 0 * t, (0.0, 0.0)), W.Hull(length=length, hb=beam / 2.0))


def test_the_waves_are_the_ones_drawn():
    ship = sailing()
    x, y = np.meshgrid(np.linspace(-60.0, 40.0, 60), np.linspace(-40.0, 40.0, 50))
    for t in (4.0, 11.0, 19.0):
        drawn = W.fields(ship.p, x, y, t, ship.hull)["kelvin"]
        assert np.abs(ship.height(x, y, t) - drawn).max() < 1e-9


def test_a_time_per_place_is_the_same_as_one_by_one():
    ship = sailing()
    x, y, t = np.array([0.0, 5.0, 9.0]), np.array([12.0, -15.0, 20.0]), np.array([12.0, 13.0, 15.0])
    for p in ship.parts:
        together = np.array(p(x, y, t))
        one = np.array([[float(np.ravel(v)[0]) for v in p(x[i:i + 1], y[i:i + 1], float(t[i]))] for i in range(3)]).T
        assert np.abs(together - one).max() < 1e-12


def test_a_container_beside_her_way_rocks():
    """32 m long at 10 knots, 25 m off her line: 2 … 6 degrees, and it stays where it is. Without her waves: nothing."""
    ship = sailing()
    sea = F.Sea(more=ship.parts)
    sim = F.Sim(F.Bodies([BOX]), sea)
    lean, last = 0.0, None
    s = sim.start([(0.0, 25.0)])
    begin = s.pos.copy()
    for q in sim.frames(s, 24 * FPS, FPS):
        lean, last = max(lean, math.degrees(math.acos(min(1.0, float(q.R[0, 2, 2]))))), q
    assert 2.0 < lean < 6.0 and np.abs(last.pos - begin)[0, :2].max() < 1.0


def test_a_ship_that_lies_still_makes_none():
    t = np.arange(1, 101) / FPS
    assert FW.ShipWaves(W.track(t, 0 * t, 0 * t, 0 * t, 0 * t, 0 * t, (0.0, 0.0)), W.Hull(length=32.0, hb=6.0)).parts == ()
