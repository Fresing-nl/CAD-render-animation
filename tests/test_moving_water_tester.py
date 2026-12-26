"""Task 0862a, the independent tester's checks of ``core/moving_water.py`` / ``core/moving_water_things.py`` – written by
someone who did not write the solver, with shapes, helpers and numbers of its own. First what tries to break it at the
window's border and with things that lean, turn, stand on footings or are listed twice; then what must hold."""

import math

import numpy as np
import pytest

from fresing_render.core import terrain as T
from fresing_render.core import water as W
from fresing_render.core.moving_water import F, Film, Patch, Thing, lay

G = 9.81


def prism(corners, z0, z1):
    """An upright solid over a convex outline (anticlockwise)."""
    n = len(corners)
    pts = np.array([(x, y, z) for z in (z0, z1) for x, y in corners], float)
    tri = [f for i in range(n) for j in [(i + 1) % n] for f in ((i, j, n + j), (i, n + j, n + i))]
    return pts, np.array(tri + [f for i in range(1, n - 1) for f in ((0, i + 1, i), (n, n + i, n + i + 1))])


def pile(r, z0, z1, n=24):
    return prism([(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)], z0, z1)


def block(a, b, z0, z1):
    return prism([(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)], z0, z1)


def tyre(r, w):
    pts, tri = pile(r, -w / 2, w / 2)
    return Thing(pts[:, [0, 2, 1]] * (1, -1, 1), tri, wheel=r, axle=(0, 1, 0))


def both(*meshes):
    pts, tri, n = [], [], 0
    for p, t in meshes:
        pts.append(p)
        tri.append(t + n)
        n += len(p)
    return np.concatenate(pts), np.concatenate(tri)


def tub(a, b, z0, z1):
    """An open boat of single sheets: a bottom and four sides."""
    pts, tri = block(a, b, z0, z1)
    return pts, np.array([f for f in tri if not (f >= 4).all()])


def casing(ro, ri, z0, z1, n=24):
    """A pipe standing up, open at both ends."""
    ring = [[(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
            for r in (ro, ri) for z in (z0, z1)]
    tri = []
    for i in range(n):
        j = (i + 1) % n
        for a, b, c, d in ((i, j, n + j, n + i), (2 * n + j, 2 * n + i, 3 * n + i, 3 * n + j),
                           (j, i, 2 * n + i, 2 * n + j), (n + i, n + j, 3 * n + j, 3 * n + i)):
            tri += [(a, b, c), (a, c, d)]
    return np.array(sum(ring, []), float), np.array(tri)


def put(x, y, z=0.0, yaw=0.0, pitch=0.0, roll=0.0):
    def turn(i, j, a):
        M = np.eye(4)
        M[i, i] = M[j, j] = math.cos(a)
        M[i, j], M[j, i] = -math.sin(a), math.sin(a)
        return M
    M = turn(0, 1, yaw) @ turn(2, 0, pitch) @ turn(1, 2, roll)
    M[:3, 3] = x, y, z
    return M


def stream(nx, ny, dx, h, U=0.0, n=0.03, x0=0.0, y0=0.0, **kw):
    fall = (n * U / h ** (2 / 3)) ** 2
    s = np.broadcast_to(-fall * dx * (np.arange(nx) + 0.5), (ny, nx)).astype(F)
    return Patch(x0, y0, dx, s - F(h), s, np.full((ny, nx + 1), U), np.zeros((ny + 1, nx)), manning=n, **kw)


def taken(p, thing, M):
    """m3 of water the thing takes the place of."""
    d = thing.dip(p, thing.place(M), None, 0.0)
    return 0.0 if d is None else float(d.T.sum()) * p.dx ** 2


def off(p):
    """How far the drawn water beside the things is off the app's."""
    return np.where((p.Tw == 0) & (p.h0 > 0.05), p.surface() - p.s0, 0)


def ground(*bodies):
    t = T.Terrain.new(80, 40, step=0.5)
    for b in bodies:
        W.add_body(t, b)
    return t, W.sync(t)


def river(**kw):
    return W.River(**{**dict(points=((-38, 0), (38, 0)), levels=(-.2, -.4), width=8, depth=1.0, id="river 1"), **kw})


# ---- the window's border --------------------------------------------------------------------------------------------

def test_a_still_pile_on_the_border_the_river_comes_in_at():
    """What flows in there cannot leave the closed cell: it must not pile up."""
    p = stream(60, 40, 0.1, 0.5, 0.8)
    M = [(Thing(*pile(0.4, -9, 3)), put(0.2, 2))]
    p.start(M)
    for _ in range(48):
        p.frame(M, spray=False)
    assert p.h.max() < 2.0


def test_a_thing_that_comes_in_with_the_river():
    v = 0.5
    p = stream(60, 40, 0.1, 0.5, 0.8)
    b = Thing(*block(0.8, 0.5, -9, 3))
    p.start([(b, put(-1, 2))])
    high = 0
    for k in range(1, 100):
        p.frame([(b, put(-1 + v * k / 24, 2))], spray=False)
        high = max(high, np.abs(off(p)).max())
        assert high < 0.3, f"{high:.2f} m at x = {-1 + v * k / 24:.2f} m"      # (v2 / 2g is 1 cm)


# ---- things that lean, turn, stand on something, are there twice ----------------------------------------------------

def test_one_thing_in_two_places():
    """Four wheels or ten piles of one mesh: one ``Thing`` listed twice, both standing still in still water."""
    p = stream(80, 40, 0.1, 0.6)
    t = Thing(*pile(0.4, -3, 2))
    M = [(t, put(2, 2)), (t, put(6, 2))]
    p.start(M)
    for _ in range(3):
        p.frame(M)
    assert np.abs(off(p)).max() < 0.001 and len(p.drops.r) == 0


@pytest.mark.parametrize("camber", (0.0, 0.01))
def test_a_wheel_that_makes_a_u_turn(camber):
    """Half a degree of camber: near half a turn the unspun wheel must not whirl about its own axle."""
    p = stream(80, 80, 0.1, 0.3)
    w = tyre(0.4, 0.3)
    r, seen = 2.0, []
    M = lambda k: put(4 + r * math.sin(math.radians(k)), 4 - r * math.cos(math.radians(k)), 0.2, math.radians(k), 0, camber)  # noqa: E731,E501
    p.start([(w, M(170))])
    for k in range(171, 191):
        p.frame([(w, M(k))])
        seen.append(p.marks[0][1].speed)
    assert max(seen) < 1.5 * (r + 0.4) * math.radians(1) * 24 and len(p.drops.r) < 50


def test_a_pile_that_leans_over_slowly():
    """3 degrees a second: its water must not change by a fifth from one picture to the next, nor throw up a wave."""
    p = stream(80, 60, 0.1, 1.5)
    t = Thing(*pile(0.4, -3, 3))
    way = [put(4, 3, 0, 0, 0.002 * k) for k in range(80)]
    V = np.array([taken(p, t, M) for M in way])
    p.start([(t, way[0])])
    high = 0
    for M in way:
        p.frame([(t, M)], spray=False)
        high = max(high, np.abs(off(p)).max())
    assert np.abs(np.diff(V)).max() < 0.02 * V[0] and high < 0.04


def test_a_deep_pile_leans_where_it_leans():
    """What is under the ground must not move the hole it makes in the water."""
    p = stream(100, 60, 0.1, 1.5)
    for deep in (0.2, 5.0, 20.0):
        d = Thing(*pile(0.4, -deep, 4)).dip(p, put(5, 3, -1.5, 0, 0.08), None, 0.0)
        x = (np.arange(d.win[1].start, d.win[1].stop) + 0.5) * p.dx
        assert (d.T.sum(0) * x).sum() / d.T.sum() == pytest.approx(5 + 0.75 * math.tan(0.08), abs=0.03), deep


@pytest.mark.parametrize("how", ("pitch", "roll"))
def test_an_open_boat_that_leans_stays_dry_while_its_rim_is_out_of_the_water(how):
    p = stream(90, 60, 0.1, 1.5)
    a, b, rim = 6.0, 2.0, 0.5
    boat = Thing(*tub(a, b, -0.4, rim))
    half = a / 2 if how == "pitch" else b / 2
    for lean in np.arange(0, 0.5, 0.02):
        if rim * math.cos(lean) - half * math.sin(lean) < 0.06:                # the lowest edge, over the water
            break
        assert taken(p, boat, put(4.5, 3, **{how: lean})) == pytest.approx(a * b * 0.4, rel=0.06), lean
    assert lean > 0.1


def test_an_open_boat_hit_by_a_wave_fills_once():
    """Found by the tester, fixed by the author: it flipped between empty and full from one picture to the next."""
    s = np.where(np.arange(160) < 40, 2.0, 1.0).astype(F) * np.ones((40, 1), F)
    p = Patch(0, 0, 0.1, np.zeros((40, 160), F), s, manning=0.03, closed=True)
    M = [(Thing(*tub(3, 1.4, -0.3, 0.3)), put(9, 2, 1.0))]
    p.start(M)
    p.awake, V = True, []
    for _ in range(100):
        p.frame(M, spray=False)
        V.append(sum(float(d.T.sum()) * p.dx ** 2 for _, d in p.marks))
    V = np.array(V)
    assert V[0] == pytest.approx(1.26, rel=0.02) and V[-1] < 0.02               # full, and it stays full
    assert np.abs(np.diff(V)).max() < 0.1 and np.diff(V).max() < 1e-6


def test_an_open_pipe_that_leans_stays_open():
    """Water stands in it: it takes up its wall, not its inside."""
    p = stream(80, 60, 0.1, 1.5)
    t = Thing(*casing(0.6, 0.45, -2, 2))
    area = 12 * math.sin(math.pi / 12) * (0.6 ** 2 - 0.45 ** 2)
    for lean in (0, 0.1, 0.2, 0.3):
        assert taken(p, t, put(4, 3, 0, 0, lean)) == pytest.approx(area * 1.5 / math.cos(lean), rel=0.08), lean


def test_a_closed_shell_keeps_the_water_out_at_every_lean():
    """A pontoon of plates, hollow inside (the author's: nothing may count as its open end)."""
    p = stream(80, 60, 0.1, 1.5)
    (a, f), (b, g) = block(4, 2, -0.5, 0.7), block(3.9, 1.9, -0.45, 0.65)
    t = Thing(*both((a, f), (b, g[:, ::-1])))
    for lean in np.arange(0, 0.3, 0.02):
        assert taken(p, t, put(4, 3, 0, 0.2, lean)) == pytest.approx(4.0, rel=0.02), lean


def test_a_pier_on_its_footing_is_still_there():
    """Two solids in one mesh, one on the other, the lower one under the river's bed."""
    p = stream(80, 60, 0.1, 0.6, 1.0)
    pier, foot = block(1, 1, -0.7, 1), block(2, 2, -1.5, -0.7)
    for mesh in (pier, both(foot, pier)):
        p.start([(Thing(*mesh), put(4, 3))])
        assert p.al.sum() * p.dx ** 2 == pytest.approx(1.0, abs=0.1)


def test_a_block_that_falls_in_splashes():
    p = stream(60, 60, 0.1, 1.0)
    b = Thing(*block(1, 1, 0, 1))
    p.start([(b, put(3, 3, 1.5))])
    most = 0
    for k in range(1, 20):
        p.frame([(b, put(3, 3, max(1.5 - 6 * k / 24, -0.5)))])                 # 6 m/s
        most = max(most, len(p.drops.r))
    assert most > 50


# ---- rivers that are not one straight run ---------------------------------------------------------------------------

@pytest.mark.parametrize("what", ("two rivers meet", "a fall of 3 m"))
def test_a_river_worked_out_with_nothing_in_it_stays_the_river(what):
    if what == "a fall of 3 m":
        t, w = ground(river(points=((-38, 0), (-1, 0), (0, 0), (38, 0)), levels=(2, 1.9, -1.1, -1.2)))
    else:
        t, w = ground(river(points=((-38, -6), (-10, 2), (12, -3), (38, 5)), levels=(-.2, -.25, -.32, -.4)),
                      river(points=((-20, 18), (-3, 0)), levels=(-.1, -.25), width=4, id="river 2"))
    p = lay(t, w, "river 1", (-8, -6, 6, 8), 0.125)
    for _ in range(72):
        p.awake, p.calm, p.empty = True, 0, 0                                   # as if something stood far off
        p.frame()
    assert np.abs(p.picture()["z"] - p.edge_app).max() < 0.03 and p.foam.max() < 0.1


def test_a_steep_river_stands_and_its_border_is_the_app_s():
    t, w = ground(river(levels=(3.8, -3.8)))
    p = lay(t, w, "river 1", (-8, -6, 6, 6), 0.125)
    for _ in range(36):
        p.awake, p.calm, p.empty = True, 0, 0
        p.frame()
    assert np.abs(p.h - p.h0).max() < 0.002
    M = [(Thing(*pile(0.4, -9, 9)), put(-3, 0))]
    p.start(M)
    for _ in range(36):
        p.frame(M)
    z = p.picture()["z"]
    assert np.abs(z - p.edge_app).max() > 0.1
    for e in (np.s_[0], np.s_[-1], np.s_[:, 0], np.s_[:, -1]):
        assert np.array_equal(z[e], p.edge_app[e])


# ---- what must hold -------------------------------------------------------------------------------------------------

def test_still_water_round_still_odd_things_stands_still():
    odd = both(block(0.5, 0.5, -0.3, 0.4), pile(0.3, -1, 0.1), block(0.1, 1.4, -0.2, -0.1))
    p = stream(80, 60, 0.1, 0.8)
    M = [(Thing(*odd), put(2, 3, 0, 0.3, 0.2, 0.1)), (Thing(*pile(0.4, -3, 3)), put(4, 3, 0, 0, 0.4, 0.2)),
         (Thing(*tub(2, 1, -0.3, 0.02)), put(6, 3, 0, 0.2))]
    p.start(M)
    for _ in range(72):
        p.frame(M)
    assert np.abs(off(p)).max() < 1e-5 and np.abs(p.u).max() < 1e-4 and not p.foam.any() and not len(p.drops.r)


def test_a_closed_box_with_everything_in_it_loses_nothing():
    p = stream(80, 60, 0.05, 0.4, closed=True)
    things = [tyre(0.4, 0.3), Thing(*block(0.6, 0.4, -1, 1)), Thing(*pile(0.03, -1, 1, 8)), Thing(*tub(1, 0.5, -.15, .12))]

    def places(k):
        return list(zip(things, (put(2 + 1.2 * math.cos(k / 8), 1.5 + math.sin(k / 8)), put(2 + math.sin(k / 5), 1.5, 0, k / 9),
                                 put(1 + k / 60, 0.7), put(3, 2.4, 0.1 * math.sin(k / 4)))))
    p.start(places(0))
    V, soil, fell, bed, most = p.water(), 0.0, 0.0, p.b0, 0
    for k in range(1, 90):
        bed = bed + (0.02 * math.sin(k / 7) * np.exp(-((p.X - 40) ** 2 + (p.Y - 30) ** 2) / 60)).astype(F)
        c = np.zeros((60, 80), F)
        c[k % 60, (7 * k) % 80] = 1
        soil += 1.0
        p.frame(places(k), bed=bed, cloud=c)
        fell += float(p.settled.sum(dtype=np.float64))
        most = max(most, len(p.drops.r))
        assert p.water() == pytest.approx(V, rel=1e-6)
        assert float(p.cloud.sum(dtype=np.float64)) + fell == pytest.approx(soil, rel=1e-5)
    assert most > 300


def test_a_wall_of_water_three_metres_high():
    s = np.where(np.arange(100) < 30, 3.0, 0.2).astype(F) * np.ones((30, 1), F)
    p = Patch(0, 0, 0.1, np.zeros((30, 100), F), s, manning=0.03, closed=True)
    things = [(Thing(*block(0.8, 0.5, -1, 5)), put(5, 1.5)), (Thing(*tub(1.5, 0.8, -0.1, 0.3)), put(8, 1.5, 0.2))]
    p.start(things)
    p.awake = True
    V = p.water()
    for _ in range(48):
        p.frame(things)
        z = p.picture()["z"]
        assert np.isfinite(z).all() and p.h.min() >= 0 and z.max() < 3 + 3.0
        assert max(np.abs(p.u).max(), np.abs(p.v).max()) < 2 * math.sqrt(G * 3) * 1.05
    assert p.water() == pytest.approx(V, rel=1e-6)


def test_a_river_dammed_from_bank_to_bank():
    p = stream(120, 30, 0.1, 0.6, 1.0, waves=False)
    M = [(Thing(*block(0.6, 9, -9, 3)), put(6, 1.5))]
    p.start(M)
    for _ in range(24 * 6):
        p.frame(M, spray=False)
    d = off(p)[15]
    assert 0.03 < d[50:56].mean() < 0.3 and -0.3 < d[64:70].mean() < -0.03
    assert np.abs(p.u[9:21, 60]).max() < 1e-3                                   # nothing runs through the dam


def test_shapes_and_places_of_every_kind_take_up_what_they_should():
    p = stream(60, 60, 0.1, 1.5)
    pts, tri = block(1, 1, -1, 1)
    M = put(3, 3)
    shear = np.eye(4)
    shear[0, 1] = 0.5
    feet = np.diag([0.3048, 0.3048, 0.3048, 1])
    for q, f, m in ((pts, tri[:, ::-1], M), (pts, tri, M @ np.diag([-1.0, 1, 1, 1])), (pts, tri, M @ shear),
                    (pts + (5000, -3000, 0), tri, put(-4997, 3003)), (pts / 0.3048 + (900, 0, 0), tri, put(3 - 900 * .3048, 3) @ feet),
                    (np.concatenate([pts, pts]), np.concatenate([tri, tri + 8]), M)):
        assert taken(p, Thing(q, f), m) == pytest.approx(1.0, rel=0.005)
    assert taken(p, Thing(*tub(1, 1, -1, 1)), M) == pytest.approx(1.0, rel=0.005)
    assert taken(p, Thing(*casing(0.6, 0.45, -3, 2)), M) == pytest.approx(0.49 * 1.5, rel=0.03)


def test_five_kilometres_away_it_is_the_same_water():
    out = []
    for x0, y0 in ((0, 0), (5000, -5000)):
        p = stream(60, 40, 0.1, 0.6, 0.8, x0=x0, y0=y0)
        b = Thing(*block(0.8, 0.5, -3, 2))
        p.start([(b, put(x0 + 2, y0 + 2))])
        for k in range(1, 24):
            p.frame([(b, put(x0 + 2 + 0.05 * k, y0 + 2, 0, 0.1 * k))])
        out.append(p.surface())
    assert np.abs(out[0] - out[1]).max() < 1e-3


# ---- a film ---------------------------------------------------------------------------------------------------------

def _film(path, **kw):
    p = stream(50, 40, 0.1, 0.5, 0.6)
    bed = p.b_ref.copy()

    def dug(f):
        b = bed.copy()
        b[10:14, 20:40] -= F(0.01 * min(max(f - 5, 0), 20))
        return b

    def soil(f):
        c = np.zeros(bed.shape, F)
        c[20, (10 + f) % 50] = 0.3
        return c
    return Film(p, [Thing(*block(0.8, 0.5, -.5, 1)), tyre(0.4, 0.3)], path, **{**dict(settle=0.3, ground=dug, cloud=soil), **kw})


def _path(a, b, shift=0.0):
    """Not from frame 1; the wheel is not there at first and goes away for a while."""
    return {f: [put(1.5 + 0.08 * (f - a) + shift * (f > 4), 2, 0, 0.05 * f),
                None if f - a < 5 or 12 < f - a < 16 else put(4 - 0.12 * (f - a), 3, -.1, 0, 0.3 * f, 0.03)] for f in range(a, b + 1)}


def _alike(a, b):
    return a["mix"] == b["mix"] and all(np.array_equal(a[k], b[k]) for k in ("z", "depth", "foam", "stir", "cloud", "c1", "c2")) \
        and all(np.array_equal(x, y) for x, y in zip(a["spray"], b["spray"]))


def test_any_order_gives_the_same_film():
    path = _path(-7, 18)
    film = _film(path)
    want = {f: film.at(f) for f in range(-7, 23)}                               # also past the last place given
    assert max(len(w["spray"][2]) for w in want.values()) > 20
    for mb in (2.0, 0.0):
        other = _film(path, keep_mb=mb)
        for f in (22, -40, 3, 11, 10, 19, -7):
            assert _alike(other.at(f), want[max(f, -7)]), (mb, f)
            assert other.size_mb() <= mb or len(other.kept) == 1
    other = _film(path)
    other.at(12)
    assert other.set_path(_path(-7, 18, 0.3)) == 5
    moved = _film(_path(-7, 18, 0.3))
    assert _alike(other.at(16), moved.at(16)) and not _alike(other.at(16), want[16])
    assert other.set_path(path) == 5 and _alike(other.at(16), want[16]) and _alike(other.at(2), want[2])


def test_a_path_with_holes_in_it():
    """A frame that is not given: the last place before it (or a refusal in words) – never a bare KeyError."""
    path = _path(1, 8)
    del path[4]
    try:
        film = _film(path)
        film.at(6)
    except KeyError as e:
        pytest.fail(f"KeyError: {e}")
    except ValueError:
        pass


def test_a_cloud_that_is_no_number_does_not_stay_in_the_water():
    p = stream(30, 30, 0.1, 0.5)
    c = np.zeros((30, 30), F)
    c[5, 5] = np.nan
    try:
        p.frame(cloud=c)
    except ValueError:
        return                                                                 # refused in words, as the ground is
    assert np.isfinite(p.cloud).all()


# ---- second round: holds that run full, open pipes that lean --------------------------------------------------------

def beside(m, x, y=0.0):
    return m[0] + np.array([x, y, 0.0]), m[1]


def in_water(p):
    return float(p.Tw.sum()) * p.dx ** 2


def test_a_ship_with_a_small_wet_pocket_still_floats():
    """A 0.3 m pocket on her stern lies with its edge under water; her own hold has its rim 1 m above it."""
    p = stream(160, 80, 0.1, 1.5)
    t = Thing(*both(tub(10, 3, -.5, 1.), beside(tub(.3, .3, -.5, -.1), 5.15)))
    p.start([(t, put(8, 4))])
    assert in_water(p) == pytest.approx(15, rel=0.05)


def test_two_boats_in_one_mesh_and_only_one_of_them_full():
    p = stream(160, 60, 0.1, 1.5)
    t = Thing(*both(tub(3, 1.4, -.4, .5), beside(tub(3, 1.4, -.4, -.1), 0, 3)))
    p.start([(t, put(8, 1.5))])
    assert in_water(p) == pytest.approx(1.68, rel=0.05)


@pytest.mark.parametrize("ro, ri, long", [(0.3, 0.25, 8), (0.6, 0.45, 4), (0.6, 0.45, 8)])
def test_an_open_pipe_stays_open_at_every_lean(ro, ri, long):
    p = stream(140, 60, 0.1, 1.5)
    t = Thing(*casing(ro, ri, -long / 2, long / 2))
    for a in np.arange(0, 0.5, 0.02):
        true = math.pi * (ro * ro - ri * ri) * 1.5 / math.cos(a)
        assert taken(p, t, put(7, 3, 0, 0, a)) < 1.2 * true, f"lean {a:.2f}"


def test_a_wave_at_a_pile_does_not_fill_a_boat_far_behind_it():
    p = stream(200, 60, 0.1, 0.8, 2.5)
    b = Thing(*tub(3, 1.4, -.3, .3))
    M = [(b, put(15, 3)), (Thing(*block(1, 1.5, -9, 3)), put(4, 3))]
    p.start(M)
    for _ in range(24):
        p.frame(M, spray=False)
    assert not any(v for (who, _n), v in p.full.items() if who is b)


def test_a_boat_that_was_away_comes_back_empty():
    p = stream(80, 60, 0.1, 1.5)
    t = Thing(*tub(4, 2, -.4, .5))
    p.start([(t, put(4, 3))])
    a = in_water(p)
    for M in [put(4, 3, -1)] * 30 + [None] * 2 + [put(4, 3)]:
        p.frame([(t, M)], spray=False)
    assert in_water(p) == pytest.approx(a, rel=0.05)
