"""Task 0862a: water that moves round things – the solver (``core/moving_water.py``, ``core/moving_water_things.py``).
Shapes, the app's own river, films. What is measured and what does not fit: ``tasks/0862/WATER-API.md``."""

import math

import numpy as np
import pytest

from fresing_render.core import moving_water as MW
from fresing_render.core import terrain as T
from fresing_render.core import water as W
from fresing_render.core.moving_water import F, Film, Patch, Thing, lay, without

import steady


# ---- shapes ---------------------------------------------------------------------------------------------------------

def cylinder(r, z0, z1, n=32):
    a = np.arange(n) * 2 * np.pi / n
    pts = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], 1) for z in (z0, z1)])
    tri = [t for i in range(n) for j in [(i + 1) % n] for t in ((i, j, n + j), (i, n + j, n + i))]
    tri += [t for i in range(1, n - 1) for t in ((0, i + 1, i), (n, n + i, n + i + 1))]
    return pts, np.array(tri)


def wheel(r, w, n=32):
    pts, tri = cylinder(r, -w / 2, w / 2, n)
    return pts[:, [0, 2, 1]] * (1, -1, 1), tri


def box(sx, sy, z0, z1, deck=True):
    pts = np.array([(x, y, z) for z in (z0, z1) for y in (-sy / 2, sy / 2) for x in (-sx / 2, sx / 2)], float)
    tri = [(0, 2, 1), (1, 2, 3)] + ([(4, 5, 6), (5, 7, 6)] if deck else [])
    for a, b, c, d in ((0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)):
        tri += [(a, b, c), (a, c, d)]
    return pts, np.array(tri)


def at(x, y, z=0.0, turn=0.0, lean=0.0):
    M = np.eye(4)
    c, s = math.cos(turn), math.sin(turn)
    k, q = math.cos(lean), math.sin(lean)
    M[:3, :3] = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]) @ np.array([[k, 0, q], [0, 1, 0], [-q, 0, k]])
    M[:3, 3] = x, y, z
    return M


def flat(n, m, dx, h, U=0.0, manning=0.0, cls=Patch, **kw):
    """A straight channel: n x m cells, h deep, flowing at U along x (it falls just as much as its bed holds it back)."""
    X = (np.arange(n) + 0.5) * dx
    s = np.broadcast_to(-(manning * U / h ** (2 / 3)) ** 2 * X, (m, n)).astype(F)
    return cls(0, 0, dx, s - F(h), s, np.full((m, n + 1), U), np.zeros((m + 1, n)), manning=manning, **kw)


def under_water(p, thing, M, M0=None):
    d = thing.dip(p, thing.place(M), None if M0 is None else thing.place(M0), 1 / 24)
    return 0.0 if d is None else float(d.T.sum()) * p.dx ** 2


def sound(p):
    """Every number is a number, no water below nothing."""
    for A in (p.h, p.u, p.v, p.foam, p.cloud, *p.c, p.drops.x, p.drops.w, p.drops.r, p.waves.z if p.waves else p.h):
        assert np.isfinite(A).all()
    assert p.h.min() >= 0


# ---- how much of a cell a thing takes up ----------------------------------------------------------------------------

def test_a_pile_takes_up_the_same_water_wherever_it_stands():
    p = flat(60, 60, 0.1, 0.6)
    pile = Thing(*cylinder(0.4, -2, 1))
    want = 0.5 * 32 * 0.4 ** 2 * math.sin(2 * math.pi / 32) * 0.6
    got = [under_water(p, pile, at(3 + 0.0137 * k, 3 + 0.0071 * k)) for k in range(30)]
    assert max(got) - min(got) < 0.005 * want
    assert got[0] == pytest.approx(want, rel=0.01)


def test_nothing_jumps_from_cell_to_cell_when_a_thing_creeps():
    p = flat(60, 60, 0.1, 0.6)
    pile = Thing(*cylinder(0.4, -2, 1))
    was = None
    for k in range(80):
        d = pile.dip(p, at(3 + 0.002 * k, 3), None, 0.0)
        now = np.zeros((60, 60))
        now[d.win] = d.T
        if was is not None:
            assert np.abs(now - was).max() < 0.03 * 0.6      # 2 mm of way: at most 2 % of a cell's edge, 3 % of its depth
        was = now


def test_a_box_that_turns_keeps_its_volume():
    p = flat(60, 60, 0.1, 0.6)
    b = Thing(*box(1.0, 0.7, -0.4, 0.5))
    got = [under_water(p, b, at(3, 3, 0, turn=0.1 * k)) for k in range(16)]
    assert min(got) > 0.28 * 0.985 and max(got) < 0.28 * 1.015


def test_a_wheel_s_spin_changes_nothing():
    p = flat(60, 60, 0.05, 0.4)
    w = Thing(*wheel(0.4, 0.25, 12), wheel=0.4, axle=(0, 1, 0))         # twelve corners: a coarse tread
    still = w.dip(p, w.place(at(1.5, 1.5)), None, 0.0).T
    for k in range(1, 6):
        d = w.dip(p, w.place(at(1.5, 1.5, 0, lean=0.37 * k)), None, 0.0).T
        assert d.shape == still.shape and np.abs(d - still).max() < 1e-6


def test_an_open_hull_keeps_the_water_out_until_its_rim_goes_under():
    """Left for the build by study 0796: an open hull without a deck counted as its skin only."""
    p = flat(80, 60, 0.1, 1.5)
    decked, open_ = Thing(*box(3, 1.5, -0.4, 0.6)), Thing(*box(3, 1.5, -0.4, 0.6, deck=False))
    assert under_water(p, decked, at(4, 3)) == pytest.approx(1.8, rel=0.01)
    assert under_water(p, open_, at(4, 3)) == pytest.approx(1.8, rel=0.01)
    assert under_water(p, open_, at(4, 3, lean=0.05)) == pytest.approx(1.8, rel=0.02)
    # its rim under water: it is full, only its bottom sheet is left of it
    assert under_water(p, open_, at(4, 3, -0.7)) < 0.02
    # and nothing jumps on the way down
    way = [under_water(p, open_, at(4, 3, -0.005 * k)) for k in range(141)]
    assert np.abs(np.diff(way)).max() < 0.2 * 4.5


def test_a_thing_that_is_no_shape_is_not_there():
    p = flat(30, 30, 0.1, 0.5)
    ok = Thing(*box(0.5, 0.5, -1, 1))
    for M in (None, np.full((4, 4), np.nan), np.zeros((4, 4)), np.eye(3), at(1e9, 0)):
        assert ok.place(M) is None
    none = Thing(np.zeros((0, 3)), np.zeros((0, 3), int))
    bad = Thing([(0, 0, 0), (1, 0, 0), (np.nan, 1, 0)], [(0, 1, 2), (0, 1, 9)])
    p.start([(ok, None), (none, at(1, 1)), (bad, at(1, 1))])
    p.frame([(ok, None), (none, at(1, 1)), (bad, at(1, 1))])
    assert not p.awake


# ---- water that behaves as water ------------------------------------------------------------------------------------

def test_a_closed_box_keeps_every_drop():
    p = flat(80, 80, 0.05, 0.4, closed=True)
    w = Thing(*wheel(0.4, 0.25), wheel=0.4, axle=(0, 1, 0))
    p.start([(w, at(3.2, 2.0))])
    V = p.water()
    drops = 0
    for f in range(72):
        a = (f + 1) / 72 * 4 * math.pi
        p.frame([(w, at(2 + 1.2 * math.cos(a), 2 + 1.2 * math.sin(a)))])
        drops = max(drops, len(p.drops.r))
        assert abs(p.water() - V) < 1e-6 * V
    sound(p)
    assert drops > 500


def test_a_dam_breaks_as_the_book_says():
    """Ritter 1892: a dam break on a dry flat bed."""
    n, dx, h0 = 300, 0.02, 0.3
    s = np.where(np.arange(n) * dx < 3, h0, 0).astype(F) * np.ones((5, 1), F)
    p = Patch(0, 0, dx, np.zeros((5, n), F), s, manning=0, closed=True, waves=False)
    p.awake = True
    for _ in range(12):
        p.frame()
    t, c, x = 0.5, math.sqrt(MW.G * h0), (np.arange(n) + 0.5) * dx - 3
    book = np.clip((2 * c - x / t) ** 2 / (9 * MW.G), 0, h0)
    book[x > 2 * c * t], book[x < -c * t] = 0, h0
    assert np.abs(p.h[2] - book).mean() < 0.006


@pytest.mark.parametrize("U", (0.6, 1.2))
def test_water_piles_up_in_front_of_a_pile_and_dips_behind_it(U):
    n, m, dx = 90, 60, 0.1
    p = flat(n, m, dx, 0.6, U, 0.025, waves=False)
    pile = Thing(*cylinder(0.4, -3, 2))
    M = [(pile, at(3.0, 3.03))]
    p.start(M)
    rise, dip, through = [], [], []
    for f in range(24 * 6):
        p.frame(M, spray=False)
        if f > 48:
            d = p.surface() - p.s0
            rise.append(d[28:32, 24:26].max())
            dip.append(d[28:32, 34:38].min())
            through.append((p.u[:, 30] * p.h[:, 29])[p.al[:, 30] > 0.9].sum() * dx)
    v2 = U * U / (2 * MW.G)
    assert 0.8 * v2 < np.mean(rise) < 1.7 * v2                    # the book: v2 / 2g, a little more in shallow water
    assert np.mean(dip) < -0.4 * v2
    assert abs(np.mean(through)) < 0.03 * U * 0.6 * 0.8           # nothing runs through it


def test_the_v_behind_a_fast_thing_in_shallow_water():
    """Faster than its own waves (Froude 1.75): the V's arms lie at asin(1 / Fr) = 34.9 degrees."""
    U, h, n, m, dx = 3.0, 0.3, 240, 160, 0.1
    p = flat(n, m, dx, h)
    b = Thing(*box(1.0, 0.5, -0.1, 1))
    p.start([(b, at(5, 8))])
    x = 5
    for f in range(1, 105):
        x = 5 + U * f / 24
        p.frame([(b, at(x, 8))], spray=False)
    s = np.abs(p.surface() - p.s0)
    back = np.arange(4, 10.5, 0.5)
    out = [(s[84:, int((x + 0.5 - d) / dx)].argmax() + 4.5) * dx for d in back]
    assert math.degrees(math.atan(np.polyfit(back, out, 1)[0])) == pytest.approx(34.9, abs=3.0)


def test_the_v_behind_a_thing_in_deep_water():
    """Kelvin: 19.5 degrees whatever the speed – the small waves' own work."""
    U, n, m, dx = 2.0, 220, 140, 0.1
    p = flat(n, m, dx, 4.0)
    b = Thing(*box(1.0, 0.5, -0.12, 1))
    x = 4
    p.start([(b, at(x, 7))])
    for f in range(1, 24 * 7):
        x = 4 + U * f / 24
        p.frame([(b, at(x, 7))], spray=False)
    s = np.abs(p.surface() - p.s0)
    back, out = np.arange(4, 12, 0.25), []
    for d in back:
        r = s[74:, int((x + 0.5 - d) / dx)]
        out.append((np.nonzero(r > 0.35 * r.max())[0].max() + 4.5) * dx)
    assert 14 < math.degrees(math.atan(np.polyfit(back, out, 1)[0])) < 24


def test_a_cable_makes_a_ring_never_a_wave():
    """The study's cable of 10 cm raised a wave of 35 cm."""
    for dx, v in ((0.1, 1.0), (0.05, 3.0)):
        p = flat(int(8 / dx), int(3 / dx), dx, 1.2)
        cable = Thing(*cylinder(0.05, -2, 1, 12))
        p.start([(cable, at(1, 1.5))])
        high = []
        for f in range(1, 40):
            p.frame([(cable, at(1 + f * v / 24, 1.5))], spray=False)
            high.append(np.abs(np.where(p.Tw > 0, 0, p.surface() - p.s0)).max())
        assert 0.001 < max(high) < 0.4 * v * v / (2 * MW.G) + 0.01      # (far under what a wall would raise)
        assert max(high) < 0.13


def test_a_thing_that_creeps_does_not_make_the_water_flicker():
    p = flat(80, 80, 0.05, 0.6, closed=True)
    pile = Thing(*cylinder(0.3, -1, 1))
    p.start([(pile, at(1.5, 2))])
    was, worst = None, 0
    for k in range(60):
        p.frame([(pile, at(1.5 + 0.1 * k / 24, 2))], spray=False)
        s = np.where(p.Tw > 0, 0, p.surface())
        if was is not None:
            worst = max(worst, np.abs(s - was)[(p.Tw == 0) & (tw == 0)].max())
        was, tw = s, p.Tw
    assert worst < 0.006


# ---- the app's own river --------------------------------------------------------------------------------------------

RECT = (-8, -6, 6, 7)


def river(shift=0.0, step=0.5):
    t = T.Terrain.new(80, 40, step=step)
    W.add_body(t, W.River(points=((-38, -6), (-10, 2 + shift), (12, -3), (38, 5)), levels=(-.2, -.25, -.32, -.4), width=8,
                          depth=1.0, id="river 1"))
    return t


def mesh_and_edge(t, p):
    """The largest gap between the app's water mesh and the patch along the patch's border (m), and how many edges."""
    pts, tri, _ = W.surface_mesh(t, W.sync(t).body("river 1"))
    x0, y0, x1, y1 = p.rect
    X, Y = x0 + np.arange(p.nx + 1) * p.dx, y0 + np.arange(p.ny + 1) * p.dx
    z = p.picture()["z"]
    worst, n = 0.0, 0
    for face in pts[tri].astype(float):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            A, B = face[a], face[b]
            for ax, val, line, row in ((0, x0, Y, z[:, 0]), (0, x1, Y, z[:, -1]), (1, y0, X, z[0]), (1, y1, X, z[-1])):
                o = 1 - ax
                if abs(A[ax] - val) < 1e-6 and abs(B[ax] - val) < 1e-6:
                    k = (line >= min(A[o], B[o]) - 1e-9) & (line <= max(A[o], B[o]) + 1e-9)
                    if k.any():
                        worst = max(worst, np.abs(A[2] + (B[2] - A[2]) * (line[k] - A[o]) / (B[o] - A[o]) - row[k]).max())
                        n += 1
    return worst, n


def test_the_patch_lies_in_the_app_s_river_without_a_step():
    t = river()
    p = lay(t, W.sync(t), "river 1", (-8.1, -5.9, 6.2, 7.0), 0.11)
    assert p.dx == pytest.approx(0.1) and p.rect == (-8, -6, 6, 7)
    pile = Thing(*cylinder(0.4, -3, 2))
    p.start([(pile, at(-3, 1))])
    for _ in range(36):
        p.frame([(pile, at(-3, 1))])
    assert np.abs(p.picture()["z"] - p.edge_app).max() > 0.02      # the water does move …
    gap, n = mesh_and_edge(t, p)
    assert n > 40 and gap < 1e-6                                   # … and its border is the river's own surface


def test_an_empty_patch_is_the_river_and_the_river_stands():
    t = river()
    p = lay(t, W.sync(t), "river 1", RECT, 0.1)
    for _ in range(3):
        p.frame()
    assert not p.awake and np.array_equal(p.picture()["z"], p.edge_app)
    assert np.hypot(p.uc, p.vc).max() > 0.5                        # it flows (the pattern drifts) …
    assert p.c[0].any() and not p.picture()["foam"].any() and not p.picture()["stir"].any()
    for _ in range(48):                                            # … and worked out step by step it stays what it is
        p.awake, p.calm, p.empty = True, 0, 0
        p.frame()
    assert np.abs(p.h - p.h0).max() < 0.0005 and np.abs(p.u - p.u0).max() < 0.01


def test_after_the_last_thing_left_the_water_is_the_river_again():
    t = river()
    p = lay(t, W.sync(t), "river 1", RECT, 0.1)
    pile = Thing(*cylinder(0.4, -3, 2))
    p.start([(pile, at(-3, 1))])
    for _ in range(24):
        p.frame([(pile, at(-3, 1))])
    jump = 0
    for k in range(24 * 18):
        was = p.surface()
        p.frame()
        if not p.awake:
            jump = np.abs(p.surface() - was).max()
            break
    assert not p.awake and k > 24 * 4 and jump < 0.003
    assert np.array_equal(p.picture()["z"], p.edge_app)


def test_a_river_edited_later():
    """Left for the build by study 0796: the hole in the river's mesh was cut once, and the patch kept the old river."""
    t = river()
    p = lay(t, W.sync(t), "river 1", RECT, 0.25)
    pile = Thing(*cylinder(0.4, -3, 2))
    film = Film(p, [pile], {f: [at(-3, 1)] for f in range(1, 6)}, settle=0.25)
    film.at(5)
    same = lay(t, W.sync(t), "river 1", RECT, 0.25)
    assert film.set_water(same) is False and film.todo(5) == 0     # nothing changed: nothing is thrown away
    t2 = river(shift=1.0)
    q = lay(t2, W.sync(t2), "river 1", RECT, 0.25)
    assert film.set_water(q) is True and film.todo(5) > 5
    film.at(5)
    assert mesh_and_edge(t2, film.patch)[0] < 1e-6
    for tt in (t, t2):                                             # the river's mesh has its hole again, exactly the rect
        pts, tri, _ = W.surface_mesh(tt, W.sync(tt).body("river 1"))
        left = without(pts, tri, [p.rect])
        a, b = pts[:, 0], pts[:, 1]
        area = lambda f: 0.5 * np.abs((a[f[:, 1]] - a[f[:, 0]]) * (b[f[:, 2]] - b[f[:, 0]])        # noqa: E731
                                      - (a[f[:, 2]] - a[f[:, 0]]) * (b[f[:, 1]] - b[f[:, 0]])).sum()
        mid = pts[left].mean(1)
        assert not ((mid[:, 0] > -8) & (mid[:, 0] < 6) & (mid[:, 1] > -6) & (mid[:, 1] < 7)).any()
        assert 14 * 7 < area(tri) - area(left) <= 14 * 13 + 1e-3
        gone = np.setdiff1d(np.arange(len(tri)), [i for i, f in enumerate(tri) if (left == f).all(1).any()])
        assert pts[tri[gone]][..., 0].min() >= -8 - 1e-6 and pts[tri[gone]][..., 0].max() <= 6 + 1e-6


def test_a_window_that_misses_the_water_is_refused_in_words():
    t = river()
    w = W.sync(t)
    with pytest.raises(W.WaterError, match="outside the ground"):
        lay(t, w, "river 1", (500, 500, 510, 510), 0.1)
    with pytest.raises(W.WaterError, match="no water there"):
        lay(t, w, "pond 9", RECT, 0.1)
    with pytest.raises(W.WaterError, match="size above 0"):
        lay(t, w, "river 1", RECT, float("nan"))


def test_a_pond():
    t = T.Terrain.new(40, 40, step=0.5)
    W.add_body(t, W.Pond(outline=((-8, -8), (8, -8), (8, 8), (-8, 8)), level=-0.3, id="pond 1"))
    p = lay(t, W.sync(t), "pond 1", (-9, -9, 9, 9), 0.25)
    hook = Thing(*box(0.6, 0.6, 0, 1))
    p.start([(hook, at(0, 0, 0.5))])
    assert not p.awake
    for k in range(48):
        p.frame([(hook, at(0, 0, 0.5 - 0.5 * k / 24))])
    d = p.picture()["z"] - p.edge_app
    assert 0.005 < np.abs(d).max() < 0.2                           # a ring
    assert np.abs(d[0]).max() == np.abs(d[:, -1]).max() == 0
    sound(p)


# ---- the ground, the cloud, the foam --------------------------------------------------------------------------------

def test_a_rut_fills_by_itself():
    """The ground is read at every picture (0861's ruts): a trench dug from the pond into its bank runs full."""
    n, dx = 60, 0.1
    X = (np.arange(n) + 0.5) * dx * np.ones((40, 1))
    bed = np.where(X < 3, -0.6, 0.25).astype(F)                    # a pond, and a flat bank 25 cm over the water
    p = Patch(0, 0, dx, bed, np.zeros((40, n), F), manning=0.03, closed=True)
    p.start()
    V = p.volume()
    rut = bed.copy()
    rut[18:22, 28:50] = -0.15
    p.frame(bed=rut)
    assert p.h[18:22, 40:50].max() < 0.01                          # not at once
    for _ in range(24 * 20):                                       # (it sloshes to and fro in the rut for a while)
        p.frame()
    assert abs(p.volume() - V) < 1e-5 * V                          # the water in it is the pond's
    deep = p.h[19:21, 32:48]
    assert deep.min() > 0.08 and np.abs(p.level()[19:21, 32:48] - p.level()[20, 5]).max() < 0.03
    assert p.h[5:12, 35:].max() == 0                               # and the bank beside it is dry
    with pytest.raises(ValueError, match="one height per cell"):
        p.ground(np.zeros((3, 3)))


def test_the_cloud_goes_with_the_water_and_none_is_lost():
    p = flat(60, 30, 0.1, 0.5, 1.0, 0.02)
    soil = np.zeros((30, 60), F)
    soil[13:17, 10:14] = 2.0
    whole = float(soil.sum()) * 0.01
    p.frame(cloud=soil)
    fell = float(p.settled.sum()) * 0.01
    for k in range(47):
        p.frame()
        fell += float(p.settled.sum(dtype=np.float64)) * 0.01
        now = float(p.cloud.sum(dtype=np.float64)) * 0.01
        assert now + fell + p.cloud_out == pytest.approx(whole, rel=1e-4)
    J, I = np.mgrid[0:30, 0:60]
    assert (p.cloud * I).sum() / p.cloud.sum() == pytest.approx(11.5 + 20, abs=1.0)      # 2 s at 1 m/s
    assert 0.05 * whole < fell < 0.2 * whole
    for _ in range(24 * 6):
        p.frame()
    assert not p.cloud.any() and p.cloud_out > 0.7 * whole


def test_foam_only_where_water_breaks_and_gone_after_two_seconds():
    M = lambda k: [(b, at(1.5 + min(k, 40) / 24 * v, 2))]         # noqa: E731
    b = Thing(*box(0.6, 0.6, -0.6, 1))
    seen = {}
    for v, gain in ((0.2, 1), (2.0, 1), (2.0, 0)):
        p = flat(80, 40, 0.1, 0.5, foam=gain, closed=True)
        p.start(M(0))
        for k in range(1, 41):
            p.frame(M(k), spray=False)
        seen[v, gain] = float(p.foam.max())
        if gain and v > 1:
            p.u, p.v = p.u * 0, p.v * 0                            # the water stands: nothing breaks any more
            p.h = p.h0 * (1 - MW.FULL * p.al)
            for _ in range(48):
                p.frame(M(40), spray=False)
            assert p.foam.max() < 0.2 * seen[v, gain]
    assert seen[0.2, 1] < 0.02 and seen[2.0, 1] > 0.12 and seen[2.0, 0] == 0


def test_spray_flies_and_falls_back():
    p = flat(80, 40, 0.1, 0.5, closed=True)
    w = Thing(*wheel(0.5, 0.3), wheel=0.5, axle=(0, 1, 0))
    p.start([(w, at(1.5, 2))])
    most = 0
    for k in range(1, 30):
        p.frame([(w, at(1.5 + 3 * k / 24, 2, 0, lean=6 * k / 24))])
        most = max(most, len(p.drops.r))
    z = p.picture()["spray"][0]
    assert most > 100 and len(z) == len(p.drops.r)
    assert z[:, 2].max() < 3
    for _ in range(40):
        p.frame([(w, at(1.5 + 3 * 29 / 24, 2))])
    assert len(p.drops.r) == 0
    q = flat(80, 40, 0.1, 0.5, closed=True, spray=0)
    q.start([(w, at(1.5, 2))])
    for k in range(1, 20):
        q.frame([(w, at(1.5 + 3 * k / 24, 2))])
    assert len(q.drops.r) == 0


# ---- tools that race, stop, leave and come back ---------------------------------------------------------------------

def test_a_tool_that_races_stops_leaves_and_comes_back():
    p = flat(80, 60, 0.1, 0.5, 0.8, 0.03)
    b = Thing(*box(0.8, 0.5, -0.5, 1))
    p.start([(b, at(2, 3))])
    places = [at(2 + 0.5 * k, 3) for k in range(10)]               # 12 m/s, out over the side …
    places += [at(40, 3)] * 5 + [None] * 5                         # … away, gone …
    places += [at(4, 3)] * 5                                       # … suddenly there
    places += [at(4 + (k % 2), 3) for k in range(10)]              # … to and fro, a metre a picture
    places += [at(4, 3, 0, turn=2.5 * k) for k in range(8)] + [at(4, 3, 5)] * 5 + [at(4, 3)] * 10
    for M in places:
        p.frame([(b, M)])
        sound(p)
        assert np.abs(p.surface() - p.s0).max() < 1.5
    assert p.nsub < 200


def test_a_step_of_a_whole_second_does_not_blow_up():
    p = flat(60, 40, 0.1, 0.5, 1.0, 0.03, fps=1.0)
    b = Thing(*box(0.8, 0.5, -0.5, 1))
    p.start([(b, at(1, 2))])
    for k in range(1, 6):
        p.frame([(b, at(1 + k * 0.9, 2))])
        sound(p)
        assert np.abs(p.surface() - p.s0).max() < 0.8


# ---- a film ---------------------------------------------------------------------------------------------------------

def _way(n=40):
    return {f: [at(1.5 + 0.06 * f, 2, turn=0.02 * f), at(4, 1.2, 1.5 - 0.06 * f)] for f in range(1, n + 1)}


def _film(**kw):
    p = flat(70, 40, 0.1, 0.5, 0.6, 0.03)
    return Film(p, [Thing(*box(0.8, 0.5, -0.5, 1)), Thing(*cylinder(0.3, -0.2, 1))], _way(), settle=0.5, **kw)


def _same(a, b):
    return all(np.array_equal(x, y) for x, y in
               zip((a["z"], a["foam"], a["c1"], a["cloud"], *a["spray"]), (b["z"], b["foam"], b["c1"], b["cloud"], *b["spray"])))


def _soil(f):
    c = np.zeros((40, 70), F)
    c[20, 10 + f] = 0.3
    return c


def _dug(f):
    X = (np.arange(70) + 0.5) * 0.1
    bed = np.broadcast_to(-(0.03 * 0.6 / 0.5 ** (2 / 3)) ** 2 * X, (40, 70)).astype(F) - F(0.5)
    if f > 15:
        bed = bed.copy()
        bed[10:14, 20:40] -= 0.01 * min(f - 15, 20)
    return bed


def test_a_jump_gives_what_playing_gives():
    played, jumped = _film(ground=_dug, cloud=_soil), _film(ground=_dug, cloud=_soil, keep_mb=8)
    pictures = {f: played.at(f) for f in range(1, 41)}
    for f in (40, 12, 13, 33, 1, 20, 40):                          # there and back, with little kept
        assert _same(jumped.at(f), pictures[f]), f
    assert _same(played.at(17), pictures[17]) and played.todo(23) == 0


def test_what_a_film_keeps_has_a_limit():
    """Left for the build by study 0796: kept pictures were never thrown away."""
    film = _film(keep_mb=4)
    for f in range(1, 41):
        film.at(f)
        assert film.size_mb() <= 4.0
    assert 2 < len(film.kept) < 30
    assert film.todo(40) == 0 and max(film.todo(f) for f in range(1, 41)) <= 16      # never far from a kept one
    tiny = _film(keep_mb=0.0)                                      # less than one picture: it still works
    want = film.at(9)
    assert _same(tiny.at(9), want) and len(tiny.kept) == 1


def test_a_changed_key_throws_away_only_what_comes_after_it():
    film = _film()
    film.at(40)
    way = _way()
    assert film.set_path(way) is None and film.todo(40) == 0
    way[30] = [at(5, 2), way[30][1]]
    assert film.set_path(way) == 30
    assert film.todo(29) == 0 and film.todo(30) == 1
    fresh = _film()
    fresh.set_path(way)
    assert _same(film.at(35), fresh.at(35))
    way[1] = [at(1, 2), way[1][1]]
    assert film.set_path(way) == 1 and film.todo(1) > 1
    assert film.set_path({}) is None


def test_a_film_is_worked_out_in_small_bites():
    film, whole = _film(), _film()
    bites = 1
    while not film.work(20, 0.0):
        bites += 1
    assert bites == 12 + 20
    assert _same(film.at(20), whole.at(20))


def test_someone_else_moved_the_patch_and_the_film_notices():
    film = _film()
    want = film.at(10)
    film.patch.frame([])
    assert _same(film.at(10), want)
    assert _same(film.at(12), _film().at(12))


# ---- speed ----------------------------------------------------------------------------------------------------------

def test_a_picture_takes_at_most_25_ms_at_ten_centimetres():
    """The brief's limit on the web machine: a window of 14 x 13 m of the app's river with a pile in it."""
    t = river()
    p = lay(t, W.sync(t), "river 1", RECT, 0.1)
    pile = Thing(*cylinder(0.4, -3, 2))
    p.start([(pile, at(-3, 1))])
    k = [0]

    def picture():
        k[0] += 1
        p.frame([(pile, at(-3 + k[0] / 48, 1))])
    for _ in range(12):
        picture()
    took, yard = steady.best(picture, 24)
    assert steady.scaled(took, yard) < 0.025
