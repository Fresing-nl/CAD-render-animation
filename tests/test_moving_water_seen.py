"""Task 0862c, round 2: what the water sees of a part lies where the part is (``core/moving_water_seen.py``), foam lies right up to it,
and the tick "Show what the water sees"."""

from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import moving_water as MW
from fresing_render.core import moving_water_look as L
from fresing_render.core import moving_water_seen as S
from fresing_render.core import moving_water_things as MT
from test_moving_water import at, box, cylinder, flat, wheel
from test_moving_water_app import blender_app, ready, site, thing, tick  # noqa: F401 - fixtures
from test_moving_water_look import pipe

DX, DEEP, MID = 0.1, 0.8, (3.03, 2.02)


def rock(a=0.6, b=0.45, c=0.6, n=24):
    """An egg, its middle a little under the water: its flanks hang over the bed."""
    u, v = np.meshgrid(np.arange(n) * 2 * np.pi / n, np.linspace(0, np.pi, n // 2 + 1)[1:-1])
    pts = np.stack([a * np.cos(u) * np.sin(v), b * np.sin(u) * np.sin(v), -c * np.cos(v)], -1).reshape(-1, 3)
    m = len(pts)
    tri = [t for j in range(n // 2 - 2) for i in range(n) for k in [(i + 1) % n]
           for t in ((j * n + i, j * n + k, (j + 1) * n + k), (j * n + i, (j + 1) * n + k, (j + 1) * n + i))]
    tri += [(m, (i + 1) % n, i) for i in range(n)] + [(m + 1, m - n + i, m - n + (i + 1) % n) for i in range(n)]
    return np.concatenate([pts, [(0, 0, -c), (0, 0, c)]]), np.array(tri)


def mushroom():
    """A stem with a wide cap that dips 15 cm into the water."""
    P, T = cylinder(0.25, -2, 1)
    Q, U = cylinder(0.75, -0.15, 0.4)
    return P, T, Q, U


def tyre(r=0.55, hole=0.3, w=0.36, n=48):
    """A tyre without its rim, its axle along y."""
    P, T = pipe(r, r - hole, -w / 2, w / 2, n)
    return P[:, [0, 2, 1]] * (1, -1, 1), T


def closed(P, T, M, X, Y):
    """How much of the water's depth (bed at -DEEP, water at 0) a shape closes at the places X, Y: upright rays."""
    P = P @ M[:3, :3].T + M[:3, 3]
    d, n = X[0, 1] - X[0, 0], len(X)
    ray, z, sg = MT._rays(P, T, X[0, 0] - d / 2 + d * 0.5013, Y[0, 0] - d / 2 + d * 0.4991, d, n, n)
    r, a, b, _k = MT._pieces(ray, z, sg, 1e-4)
    return np.bincount(r, np.clip(np.minimum(b, 0) - np.maximum(a, -DEEP), 0, None), n * n).reshape(n, n) / DEEP


def off(real, got, d):
    """The largest way from one outline to the other (m)."""
    def rim(m):
        e = m.copy()
        e[1:-1, 1:-1] &= ~(m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:])
        return np.argwhere(e)
    A, B = rim(real), rim(got)
    D = np.sqrt(((A[:, None] - B[None]) ** 2).sum(-1))
    return float(max(D.min(0).max(), D.min(1).max()) * d)


@pytest.mark.parametrize("name", ["pile", "pipe", "rock", "wheel", "overhang"])
@pytest.mark.parametrize("moves", [False, True])
def test_the_water_sees_the_shape_where_it_is(name, moves):
    n, d = 200, 0.02
    X, Y = np.meshgrid(MID[0] + (np.arange(n) - n / 2 + 0.5) * d, MID[1] + (np.arange(n) - n / 2 + 0.5) * d)
    z, kw = 0.0, {}
    if name == "pile":
        P, T = cylinder(0.35, -2, 2)
    elif name == "pipe":
        P, T = pipe(0.3, 0.01, -2, 2)
    elif name == "rock":
        (P, T), z = rock(), -0.35
    elif name == "wheel":
        (P, T), z, kw = tyre(), -DEEP + 0.55, dict(wheel=0.55, axle=(0, 1, 0))
    else:
        A, B, C, D = mushroom()
        P, T = np.concatenate([A, C]), np.concatenate([B, D + len(A)])
    if name == "overhang":
        real = np.maximum(closed(A, B, at(*MID), X, Y), closed(C, D, at(*MID), X, Y))
    elif name in ("pipe", "wheel"):                           # (both are full to the water)
        real = closed(*(cylinder(0.3, -2, 2) if name == "pipe" else wheel(0.55, 0.36)), at(*MID, z), X, Y)
    else:
        real = closed(P, T, at(*MID, z), X, Y)
    p = flat(70, 40, DX, DEEP, U=1.2, manning=0.03, fps=25)
    th = MW.Thing(P, T, name, **kw)
    way = [at(MID[0] - 0.04 * (12 - k) * moves, MID[1], z) for k in range(13)]
    p.start([(th, way[0])])
    for M in way[1:]:
        p.frame([(th, M)])
    seen = p.at(S.share(p), X, Y)
    assert off(real > 0.5, seen > 0.5, d) <= DX
    # and as much of it: what is under water, as a volume
    a, b = float(real.sum()) * d * d * DEEP, float((S.share(p) * p.h0).sum()) * DX * DX
    assert abs(a - b) < 0.12 * a, (a, b)


def test_a_wheel_is_closed_over_its_dish_and_a_hoop_or_paddles_are_not():
    axle = np.array((0.0, 1.0, 0.0))
    V, T = MT.turned(*tyre(), np.zeros(3), axle)
    full = np.pi * 0.55 ** 2 * 0.36
    assert abs((V[T[:, 0]] * np.cross(V[T[:, 1]], V[T[:, 2]])).sum() / 6 - full) < 0.03 * full
    V, T = MT.turned(*tyre(hole=0.5), np.zeros(3), axle)      # a hoop: water goes through it
    ring = np.pi * (0.55 ** 2 - 0.5 ** 2) * 0.36
    assert (V[T[:, 0]] * np.cross(V[T[:, 1]], V[T[:, 2]])).sum() / 6 < 1.6 * ring
    P, T = box(1.0, 0.3, -0.05, 0.05)
    assert MT.turned(P, T, np.zeros(3), axle) is None         # one board across the axle


def test_a_wave_at_one_side_takes_the_wall_only_there():
    """A rock whose top stands little over the water: the wave before it runs over that end, the other end stays a wall."""
    p = flat(80, 40, DX, DEEP, U=2.0, manning=0.03, fps=25)
    P, T = box(1.4, 0.8, -2, 0.12)
    th = MW.Thing(P, T, "Slab")
    p.start([(th, at(3, 2))])
    for _ in range(40):
        p.frame([(th, at(3, 2))])
    row = p.al[20, 23:37]
    assert np.ndim(p._crest()) == 2
    assert row[:3].min() < 0.6 and row[8:12].min() > 0.9, row


def test_the_foam_lies_right_up_to_the_part_and_the_wave_before_it_is_glass():
    p = flat(90, 40, DX, DEEP, U=2.0, manning=0.03, fps=25)
    th = MW.Thing(*rock(), "Rock")
    M = at(3, 2, -0.35)
    p.start([(th, M)])
    for _ in range(50):
        p.frame([(th, M)])
    pic = p.picture()
    e = np.maximum(pic["foam"], L.edge(p, pic))
    front, back = e[17:25, 10:23], e[14:28, 36:50]
    assert (front > 0.1).mean() < 0.1 and (back > 0.1).mean() > 0.2, ((front > 0.1).mean(), (back > 0.1).mean())
    # over its flank the water is as deep as beside it: no light ring of shallow water round a rock
    flank = (p.Tw > 0.3) & (p.pier < 0.5)
    j, i = np.nonzero(flank)
    assert len(j) and pic["depth"][j, i].min() > 0.4 * DEEP


def test_boxes_are_the_closed_cells():
    p = flat(60, 40, DX, DEEP, fps=25)
    assert not len(S.boxes(p)[0])
    P, T, Q, U = mushroom()
    a, b = MW.Thing(P, T, "Stem"), MW.Thing(Q, U, "Cap")
    p.start([(a, at(*MID)), (b, at(*MID))])
    k, lo, hi = S.boxes(p)
    assert (k == S.CLOSED).sum() >= 12 and (k == S.RAISED).sum() > 50
    red = k == S.CLOSED
    assert abs(((hi - lo)[red, 0] * (hi - lo)[red, 1]).sum() - np.pi * 0.25 ** 2) < 0.02
    assert (hi[red, 2] > 0).all() and (hi[k == S.RAISED, 2] < 0).all()
    V, Qd = S.mesh(lo, hi)
    assert len(V) == 8 * len(k) and Qd.max() == len(V) - 1


@pytest.mark.parametrize("name", ["rock", "wheel"])
def test_the_hollow_behind_a_part_is_no_deeper_than_its_speed_allows(name):
    """2 m/s can pull water down by about v2 / 2g = 0.2 m (it was 0.5 behind a rock); filling it makes no water."""
    p = flat(110, 60, DX, DEEP, U=2.0, manning=0.03, fps=25)
    P, T = rock(0.8, 0.585) if name == "rock" else wheel(0.55, 0.36)
    th = MW.Thing(P, T, name, **({} if name == "rock" else dict(wheel=0.55, axle=(0, 1, 0))))
    M = at(4, 3, -0.35) if name == "rock" else at(4, 3, -0.25, np.pi / 2)
    p.start([(th, M)])
    low, made, fill = [], [], p._well_up

    def both(dt):
        a = float(p.h.sum(dtype=np.float64))
        fill(dt)
        made.append(abs(float(p.h.sum(dtype=np.float64)) - a))
    p._well_up = both
    for k in range(60):
        p.frame([(th, M)])
        low.append(np.where(p.pier > 0.3, 0, p.level() - p.s0)[20:40, 36:62].min())
    assert -0.36 < np.mean(low[30:]) < -0.1, np.mean(low[30:])
    assert max(made) < 1e-3 and p.h.min() >= 0


def test_a_wave_before_a_part_does_not_wet_its_whole_top():
    p = flat(80, 40, DX, DEEP, U=2.0, manning=0.03, fps=25)
    th = MW.Thing(*box(1.4, 1.4, -2, 0.1), "Slab")
    M = at(3, 2)
    w = L.Wet(th, L.Skin(th, [M], -DEEP, 0.4))
    p.start([(th, M)])
    for k in range(30):
        p.frame([(th, M)])
        w.look(p, next(iter(p.wins)), M, k)
    V, line, _under = w.now(lambda f: M, 29, 25)
    top = V[:, 2] > 0.095
    assert (line[top & (V[:, 0] > 2.95)] < 0).all() and (line[top & (V[:, 0] < 2.35)] > 0).any()


def test_a_wall_ends_at_the_water_also_when_the_river_lies_low():
    p = flat(60, 40, DX, DEEP, fps=25)
    p.b0, p.s0 = p.b0 - 3, p.s0 - 3
    p.start([(MW.Thing(*cylinder(0.35, -5, 2), "Pile"), at(*MID))])
    k, lo, hi = S.boxes(p)
    assert (k == S.CLOSED).any() and np.abs(hi[k == S.CLOSED, 2] - (S.OVER - 3)).max() < 0.02


def test_the_tick_shows_the_shapes_and_makes_nothing(site):  # noqa: F811
    import bpy

    from fresing_render.blender import moving_water_seen as V
    scene, pile = site
    tick(pile)
    ready(scene)
    mw = scene.fresing.moving_water
    assert not mw.seen
    before = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.materials))
    mw.seen = True
    got = V.shapes(scene)
    assert [g[0] for g in got].count(S.CLOSED) == 1
    P = next(g[1] for g in got if g[0] == S.CLOSED)
    assert all(a.flags.c_contiguous for g in got for a in V.arrays(g))        # (the card's buffers take nothing else)
    middle = np.array(pile.matrix_world.translation)[:2]
    assert np.abs((P.min(0) + P.max(0))[:2] / 2 - middle).max() < 0.06
    assert before == (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.materials))
    mw.seen = False
