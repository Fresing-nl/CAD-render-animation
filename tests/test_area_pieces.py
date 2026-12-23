"""Task 0860g: outdoor pieces (``core/area_pieces.py``, ``core/area_shapes.py``) – a paved surface, a pad at any height and
angle, a quay edge, a fence – each on flat, sloping and stepped ground. Pure Python, no Blender."""
import json
import math
import random

import numpy as np
import pytest

from fresing_render.core import area_pieces as A
from fresing_render.core import area_shapes as H
from fresing_render.core import roads as R
from fresing_render.core import terrain as T
from fresing_render.core import water as WA
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S

GROUNDS = ("flat", "slope", "step", "hills")
LONG = 90.0


def ground(kind, step=0.5, size=140.0):
    """A site: level, 12 % up to the north-east, a terrace 2 m high through its middle, or hills."""
    t = T.Terrain.new(size, size, step)
    X, Y = t.grid(t.whole())
    if kind == "slope":
        t.base[:] = 0.1 * X + 0.066 * Y
    elif kind == "step":
        t.base[:] = np.where(X + 0.3 * Y > 0.0, 2.0, 0.0)
    elif kind == "hills":
        t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=0.0)
    t.refresh_all()
    t.take_dirty()
    return t


def drawn_ground(t, x, y):
    """The highest the ground's mesh can lie at the points: its quads cut along either diagonal."""
    i, j, u, v = t._fidx(np.asarray(x, float), np.asarray(y, float))
    a, b, c, d = t.h[j, i], t.h[j, i + 1], t.h[j + 1, i], t.h[j + 1, i + 1]
    one = np.where(u >= v, a + (b - a) * u + (d - b) * v, a + (d - c) * u + (c - a) * v)
    two = np.where(u + v <= 1, a + (b - a) * u + (c - a) * v, d + (c - d) * (1 - u) + (b - d) * (1 - v))
    return np.maximum(one, two)


def steepest(t, away=None):
    """The steepest step between neighbour points, only where ``away`` (a mask of the points) says so."""
    gx, gy = np.abs(np.diff(t.h, axis=1)) / t.step, np.abs(np.diff(t.h, axis=0)) / t.step
    if away is not None:
        gx, gy = gx * (away[:, 1:] & away[:, :-1]), gy * (away[1:] & away[:-1])
    return max(float(gx.max()), float(gy.max()))


def inside(outline, n, seed=1):
    rng = np.random.default_rng(seed)
    P = np.array(outline)
    q = rng.uniform(P.min(0), P.max(0), (n * 4, 2))
    return q[S._inside(q[:, 0], q[:, 1], outline)][:n]


def volume(m):
    """The volume a closed mesh holds (faces turned outwards: above 0)."""
    v = 0.0
    for p, _uv, _k, _m in m.faces():
        for i in range(1, len(p) - 1):
            v += float(np.dot(p[0], np.cross(p[i], p[i + 1])))
    return v / 6.0


def sound(m):
    """What every mesh must be: numbers, flat faces with an area, kinds that exist."""
    a = m.arrays()
    assert np.isfinite(a["co"]).all() and np.isfinite(a["uv"]).all()
    assert m.kinds() <= set(H.KIND_IDS) and a["loop_total"].sum() == len(a["co"]) == len(a["uv"])
    for p, _uv, _k, _m in m.faces():
        n = H._normal(*p)
        assert n is not None
        assert max(abs(sum(n[k] * (q[k] - p[0][k]) for k in range(3))) for q in p) < 1e-4


L_SHAPE = ((-24, -14), (22, -14), (22, 4), (4, 4), (4, 18), (-24, 18))


# -------------------------------------------------------------------------------------------------------- the surface

@pytest.mark.parametrize("kind", GROUNDS)
@pytest.mark.parametrize("drain", A.DRAINS)
@pytest.mark.parametrize("step", (0.25, 0.5, 1.0, 2.0))
def test_a_surface_lies_over_its_ground_everywhere(kind, drain, step):
    if step == 0.25 and kind != "step":
        pytest.skip("the finest grid once")
    t = ground(kind, step)
    s = A.add(t, A.surface(t, L_SHAPE, "asphalt", drain, pitch=12.0, edge="kerb"))
    q = inside(s.outline, 4000)
    top = s.z(q[:, 0], q[:, 1])
    under = top - drawn_ground(t, q[:, 0], q[:, 1])
    assert under.min() > 0.002                                       # no ground comes through the paving …
    assert under.max() < 0.02 + 2 * A.UNDER + 2 * s.fall * step             # … and it does not float
    assert A.problems(t, s.id) == [] or kind != "flat"
    d = S.poly_dist(*t.grid(t.whole()), [s.outline])
    banks = steepest(t, d < 60)
    assert banks <= {"step": 4.1 / step}.get(kind, 0.75) if kind != "flat" else banks < 0.36


@pytest.mark.parametrize("kind", GROUNDS)
def test_a_surface_mesh_is_whole(kind):
    t = ground(kind)
    for edge in A.EDGES:
        s = A.surface(t, L_SHAPE, "concrete", "channel", pitch=9.0, edge=edge, pid=f"s {edge}")
        s.gaps = ((10.0, 6.0), (100.0, 4.0)) if edge == "kerb" else ()
        m = H.mesh(t, s)
        sound(m)
        faces = list(m.faces())
        paved = [f for f in faces if f[2] in ("concrete", "drain")]
        assert sum(_plan_area(f[0]) for f in paved) == pytest.approx(S._area(s.outline), rel=1e-9)
        for p, _u, k, _m in paved:                                   # every corner on the formula's height
            assert H._normal(*p)[2] > 0.98
            for x, y, z in p:
                assert z == pytest.approx(float(s.z(x, y)), abs=1e-9)
            mid = np.mean(np.array(p), 0)                            # … and the middles too: no bend inside a face
            assert mid[2] == pytest.approx(float(s.z(mid[0], mid[1])), abs=1e-6)


def _plan_area(p):
    return abs(S._area([(x, y) for x, y, _z in p]))


def test_rain_runs_off_every_surface():
    """From any point the top falls until the rain is at a drain or over the edge."""
    for kind in GROUNDS:
        for drain in A.DRAINS:
            t = ground(kind)
            s = A.surface(t, L_SHAPE, "concrete", drain, pitch=10.0)
            q = inside(s.outline, 300)
            e = 0.05
            gx = (s.z(q[:, 0] + e, q[:, 1]) - s.z(q[:, 0] - e, q[:, 1])) / (2 * e)
            gy = (s.z(q[:, 0], q[:, 1] + e) - s.z(q[:, 0], q[:, 1] - e)) / (2 * e)
            fall = np.sqrt(gx * gx + gy * gy)
            if drain != "side":                                      # (on the line of a channel both sides cancel)
                v = s.across(q[:, 0], q[:, 1]) / s.pitch
                fall = fall[np.abs(v * 2 - np.round(v * 2)) > 0.05]
            assert fall.min() > 0.0149
            assert fall.max() < 0.0415                               # 2.5 % along the ground + 1.5 % to the drains


def test_a_surface_meets_the_point_it_is_given():
    t = ground("slope")
    s = A.surface(t, L_SHAPE, at=(22.0, -5.0, 1.25), drain="ridge")
    assert float(s.z(22.0, -5.0)) == pytest.approx(1.25, abs=1e-6)


def test_the_kerb_is_down_where_one_drives_in():
    t = ground("flat")
    s = A.surface(t, A.rectangle((0, 0), 40, 20), edge="kerb", gaps=((20.0, 6.0),))
    assert A.nearest(s.outline, 0.0, -12.0, True) == pytest.approx(20.0)
    m = H.mesh(t, s)
    x0 = s.outline[0][0]
    over = [(x - x0, z - float(s.z(x, max(y, -10.0)))) for x, y, z in m.V if y < -10.0 - 1e-6 and z > float(s.z(x, -10.0)) + 1e-6]
    assert max(h for x, h in over if 17.0 - 1e-3 <= x <= 23.0 + 1e-3) == pytest.approx(H.DROPPED, abs=1e-6)
    assert max(h for x, h in over) == pytest.approx(0.12, abs=1e-6)


def test_gravel_is_paint_only_with_a_frayed_edge():
    t = ground("hills")
    s = A.add(t, A.surface(t, L_SHAPE, "gravel"))
    assert H.mesh(t, s) is None and s.under == 0.0
    q = inside(s.outline, 500)
    assert (t.shares_at(q[:, 0], q[:, 1])[:, 1] > 0.6).all()
    assert np.allclose(t.shares.sum(0), 1.0, atol=1e-5)
    assert H.mesh(t, A.surface(t, L_SHAPE, "gravel", edge="kerb")).kinds() == {"kerb"}


# ------------------------------------------------------------------------------------------------------------ the pad

@pytest.mark.parametrize("kind", GROUNDS)
@pytest.mark.parametrize("turn", (0.0, 33.0, 90.0))
@pytest.mark.parametrize("step", (0.5, 1.0))
def test_a_pad_is_flat_and_its_banks_are_banks(kind, turn, step):
    t = ground(kind, step)
    p = A.add(t, A.pad(t, A.rectangle((5, -3), 24, 14, turn)))
    q = inside(p.outline, 2000)
    assert np.abs(t.height(q[:, 0], q[:, 1]) - p.plane[0]).max() < 1e-4
    w = A.work(t, p.id)
    assert w.cut == pytest.approx(w.fill, rel=0.6, abs=1.0)          # the middle height: about as much cut as fill
    if kind == "flat":
        assert w.cut == w.fill == 0.0 and np.abs(t.h).max() < 1e-4
    if kind in ("flat", "slope", "hills"):
        assert steepest(t) < 0.5 * math.sqrt(2) + 0.02                # never steeper than 1 : 2
    assert (t.keep(q[:, 0], q[:, 1]) == 0).all()


@pytest.mark.parametrize("z", (-5.0, 0.0, 4.0))
def test_a_pad_at_any_height(z):
    t = ground("slope")
    p = A.add(t, A.pad(t, A.rectangle((0, 0), 20, 12, 20), z=z, slope=0.03, down=20.0))
    ux, uy = A.unit(20.0)
    assert float(t.height(0.0, 0.0)) == pytest.approx(z, abs=1e-4)
    assert float(t.height(8 * ux, 8 * uy)) == pytest.approx(z - 0.24, abs=1e-4)
    assert steepest(t) < 0.76
    x0, y0, x1, y1 = p.bounds()
    X, Y = t.grid(t.whole())
    out = (X < x0) | (X > x1) | (Y < y0) | (Y > y1)
    assert (t.h[out] == t.base[out]).all()


def test_a_deep_pad_and_a_cut_off_bank_are_said():
    t = ground("flat")
    A.add(t, A.pad(t, A.rectangle((0, 0), 20, 12), z=-9.0))
    assert any("retaining wall" in w for w in A.problems(t, "ground pad 1"))
    A.change(t, "ground pad 1", bank=20.0)
    assert any("steep step" in w for w in A.problems(t, "ground pad 1"))


@pytest.mark.parametrize("kind", GROUNDS)
def test_a_building_on_its_pad(kind):
    t = ground(kind)
    ws = W.Workshop()
    S.add_building(ws, "hall", at=(0.0, 0.0), turn=25.0)
    b = S.buildings(ws)[0]
    S.set_level(ws, b, S.fit_level(t, b).level)
    b = S.buildings(ws)[0]
    A.add(t, A.pad_under(t, b))
    S.sync(t, ws)
    if kind != "step":
        assert steepest(t) < 0.5 * math.sqrt(2) + 0.05
    q = inside(b.polys[0], 500)
    assert np.abs(t.height(q[:, 0], q[:, 1]) - (b.level - S.STEP_DOWN)).max() < 0.02


# ----------------------------------------------------------------------------------------------------------- the quay

def _face(q, s, out):
    """(x, y) at ``s`` metres along a straight quay, ``out`` metres from its face (+ in the water)."""
    line = H._Line(q.points, q.closed)
    return np.array([line.place(v, -out if q.water == "left" else out) for v in np.atleast_1d(s)]).T


@pytest.mark.parametrize("kind", GROUNDS)
@pytest.mark.parametrize("step", (0.5, 1.0))
@pytest.mark.parametrize("toward", (-1, 1))
def test_a_quay_holds_the_ground_on_one_side(kind, step, toward):
    t = ground(kind, step)
    q = A.add(t, A.quay(t, ((-LONG / 2, 5), (LONG / 2, -5)), toward=(0, 40 * toward), depth=6.0, level=None))
    assert q.water == ("right" if toward < 0 else "left")
    s = np.linspace(q.run + 1, LONG - q.run - 1, 60)
    for out in (0.05, 0.5, 3.0, 12.0, 19.0):
        x, y = _face(q, s, out)
        assert np.abs(drawn_ground(t, x, y) - q.bed).max() < 0.02 or kind != "flat"
        assert (drawn_ground(t, x, y) <= q.bed + 0.02).all()          # nothing stands in the berth
    for back in (q.body + 0.05, 2.5 if step < 1 else 2.95):
        x, y = _face(q, s, -back)
        h = drawn_ground(t, x, y)
        assert (h <= q.top).all() and (h >= q.top - 0.08 - 0.3 * (step > 0.5)).all()      # level ground behind the wall
    m = H.mesh(t, q)
    sound(m)
    assert m.bounds()[1][2] == pytest.approx(q.top + 0.42 if H.fittings(q)["ladders"] else q.top + 0.57, abs=0.2)
    assert m.bounds()[0][2] <= q.bed - 1.0 + 1e-6


@pytest.mark.parametrize("wall", A.WALLS)
@pytest.mark.parametrize("step", (0.25, 0.5, 1.0, 2.0))
def test_the_grounds_step_hides_inside_the_wall(wall, step):
    """No steep ground is seen but under the wall: in front of its face and behind its back only banks."""
    t = ground("slope", step)
    q = A.add(t, A.quay(t, ((-45, 0), (0, 6), (45, 0)), toward=(0, 50), wall=wall))
    X, Y = t.grid(t.whole())
    gx = np.abs(np.diff(t.h, axis=1)) / t.step
    steep = np.argwhere(gx > 0.95)
    gy = np.abs(np.diff(t.h, axis=0)) / t.step
    steep_y = np.argwhere(gy > 0.95)
    assert len(steep_y) > 10
    ends = np.concatenate([np.stack([X[j, i:i + 2], Y[j, i:i + 2]], 1) for j, i in steep]
                          + [np.stack([X[j:j + 2, i], Y[j:j + 2, i]], 1) for j, i in steep_y])
    _d, _s, w, e, _L = q._where(ends[:, 0], ends[:, 1])
    assert w.max() <= 1e-6 and w.min() >= -q.body - 1e-6 and e.max() <= 1e-6


def test_the_quays_ends_run_into_a_slope():
    t = ground("flat")
    q = A.add(t, A.quay(t, ((-45, 0), (45, 0)), toward=(0, 40), top=0.0))
    x = np.linspace(-45, -45 + q.run, 9)
    want = q.front(np.linspace(0, q.run, 9))
    assert np.abs(t.height(x, np.full(9, 0.5)) - np.minimum(want, -0.02)).max() < 0.4
    assert want[0] == pytest.approx(q.top) and want[-1] == pytest.approx(q.bed)
    f = H.fittings(q)
    assert f["fenders"] and f["ladders"] and f["bollards"]
    low, _hi = H._fender_z(q)
    assert all(float(q.front(s)) < low for s in f["fenders"])
    assert all(abs(a - b) >= H.FENDER[0] / 2 + 0.5 for a in f["ladders"] for b in f["fenders"])


@pytest.mark.parametrize("closed_water", ("basin", "pier"))
def test_a_basin_and_a_pier(closed_water):
    t = ground("hills")
    P = A.rectangle((0, 0), 50, 30, 15)
    q = A.quay(t, P, toward=(0, 0) if closed_water == "basin" else (60, 60), closed=True, top=1.0, depth=5.0, berth=12.0)
    assert q.water == ("left" if closed_water == "basin" else "right")
    A.add(t, q)
    deep = t.height(*np.array([(0.0, 0.0)]).T)
    assert float(deep[0]) == pytest.approx(1.0 if closed_water == "pier" else -4.0, abs=1.5 if closed_water == "pier" else 1e-4)
    m = H.mesh(t, q)
    sound(m)
    f = H.fittings(q)
    assert len(f["bollards"]) >= 6
    line = H._Line(q.points, True)                                      # a bollard stands on the coping, on the land side
    tops = np.array([p for p, k in zip(_firsts(m), m.K) if k == "bollard"])
    _d, _s, w, _e, _L = q._where(tops[:, 0], tops[:, 1])
    assert w.max() < 0 and w.min() > -q.body - 0.1
    lad = np.array([p for p, k in zip(_firsts(m), m.K) if k == "ladder"])
    for s in f["ladders"]:                                             # drawn where the fittings say
        x, y = line.place(s)
        assert np.sqrt((lad[:, 0] - x) ** 2 + (lad[:, 1] - y) ** 2).min() < 0.5


def _firsts(m):
    return [p[0] for p, _u, _k, _m in m.faces()]


def test_the_walls_faces_look_outwards():
    t = ground("flat")
    for pts, closed, toward in ((((-40, 0), (40, 0)), False, (0, 9)), (((-40, 0), (40, 0)), False, (0, -9)),
                                (A.rectangle((0, 0), 60, 40), True, (0, 0)), (A.rectangle((0, 0), 60, 40), True, (90, 0))):
        q = A.quay(t, pts, toward=toward, closed=closed, top=0.0, kerb=0.0, bollards=0.0, fenders=0.0, ladders=0.0)
        m = H.mesh(t, q)
        for p, _u, k, _m in m.faces():
            n, mid = H._normal(*p), np.mean(np.array(p), 0)
            if k == "quay_wall" and abs(n[2]) < 0.1 and abs(mid[2] + 3.5) < 0.2:       # the wall's front
                _d, _s, w, _e, _L = q._where(np.array([mid[0] + 0.3 * n[0]]), np.array([mid[1] + 0.3 * n[1]]))
                assert w[0] > 0.29 or w[0] < -q.body - 0.29              # into the water, or into the land behind
            if k == "cope" and abs(n[2]) > 0.9:
                assert n[2] > 0
        q.kerb = 0.2
        full = H.mesh(t, q)
        k = H.Mesh()
        for p, u, kind, _m in full.faces():
            if kind == "quay_kerb":
                k.poly(p, u, kind)
        L = A.along(q.points, q.closed)[-1]
        assert k.N and _open_volume(k, q.top) == pytest.approx(0.2 * 0.2 * L, rel=0.12)


def _open_volume(m, z0):
    """The volume over the level ``z0`` under faces turned up minus those turned down."""
    v = 0.0
    for p, _u, _k, _m in m.faces():
        n = H._normal(*p)
        v += (np.mean([q[2] for q in p]) - z0) * _plan_area(p) * (1 if n[2] > 0 else -1)
    return v


def test_a_lake_fills_the_berth_and_stops_at_the_wall():
    t = ground("flat")
    q = A.add(t, A.quay(t, ((-45, 0), (45, 0)), toward=(0, -40), level=-1.5))
    assert q.top == pytest.approx(0.0)                                  # the ground's height along the line …
    assert A.quay(t, q.points, (0, -40), level=2.0).top == pytest.approx(3.0)     # … at least 1.0 m over the water
    assert A.problems(t, q.id) == []
    WA.add_body(t, WA.Lake(id="lake 1", seed=A.berth_point(q), level=q.level))
    body = WA.sync(t, {}).body("lake 1")
    X, Y = t.grid(body.win)
    _d, _s, w, e, _L = q._where(X[body.wet], Y[body.wet])
    assert body.wet.sum() * t.step ** 2 > 800 and not body.warnings
    assert w[e <= 0].min() > -q.body


def test_quay_words():
    t = ground("flat")
    q = A.add(t, A.quay(t, ((-10, 0), (10, 0)), toward=(0, 40), level=-1.5))
    assert any("too short" in w for w in A.problems(t, q.id))
    with pytest.raises(T.TerrainError, match="stands over the quay"):
        A.change(t, q.id, level=2.0)
    assert q.level == -1.5
    t.add_stamp(T.Pad(rect=(-5, -9, 5, -3)))
    assert any("machine's pad" in w for w in A.problems(t, q.id))


# ----------------------------------------------------------------------------------------------------------- the fence

RING = ((-30, -20), (28, -24), (34, 20), (-26, 26))


@pytest.mark.parametrize("kind", GROUNDS)
@pytest.mark.parametrize("style", A.FENCES)
@pytest.mark.parametrize("step", (0.5, 1.0))
def test_a_fence_follows_the_ground(kind, style, step):
    t = ground(kind, step)
    before = t.h.copy()
    f = A.add(t, A.Fence(points=RING, closed=True, style=style, gates=((29.0, 5.0, "swing", 0.3), (80.0, 6.0, "slide", 0.5))))
    assert (t.h == before).all()                                       # it never changes the ground
    line = H._Line(f.points, True)
    bays = H.bays(t, f)
    length = sum(b["s1"] - b["s0"] for b in bays)
    assert length == pytest.approx(line.length - 11.0, abs=1e-6)
    for b in bays:
        assert b["s1"] - b["s0"] <= f.post + 1e-6
        s = np.linspace(b["s0"], b["s1"], 40)
        x, y = np.array([line.place(v) for v in s]).T
        g = t.height(x, y)
        low = np.interp(s, *np.array(b["low"]).T)
        top = b["z0"] + (b["z1"] - b["z0"]) * (s - b["s0"]) / (b["s1"] - b["s0"])
        assert (low - g).min() > 0.0 and (low - g).max() < 0.15        # nobody gets under it, no wire in the ground
        assert (top - g).min() > f.height - 0.03                        # high enough everywhere
        if kind != "step":
            assert (top - g).max() < f.height + 0.75
    m = H.mesh(t, f)
    sound(m)
    want = {"fence_steel"} | ({"fence_wire"} if style == "mesh" else set())
    assert m.kinds() == want
    simple = H.mesh(t, f, "simple")
    sound(simple)
    assert simple.tris() < m.tris() and simple.kinds() == {"fence_steel", "fence_wire" if style == "mesh" else "fence_pales"}


@pytest.mark.parametrize("wide", (0.0, 0.5, 1.0))
def test_gates_open_over_the_ground(wide):
    t = ground("flat")
    f = A.Fence(points=((-30, 0), (30, 0)), gates=((10.0, 2.0, "swing", wide), (25.0, 5.0, "swing", wide), (45.0, 6.0, "slide", wide)))
    t.add_stamp(f)
    one, two, slide = (H.gate(t, f, g) for g in f.gates)
    assert len(one["leaves"]) == 1 and len(two["leaves"]) == 2 and len(slide["leaves"]) == 1
    for g, w in ((one, 2.0), (two, 5.0)):
        free = w - sum(L * abs(d[0]) for _p, d, L in g["leaves"])
        assert free == pytest.approx({0.0: 0.2, 1.0: w}.get(wide, free), abs=0.03)
        assert all(d[1] >= -1e-9 for _p, d, _L in g["leaves"])           # to the left of the line
    x = slide["leaves"][0][0][0]
    assert abs(x - (-30 + 42.0 - 0.05)) == pytest.approx(6.0 * wide, abs=1e-6)
    assert A.problems(t, f.id) == []


def test_fence_words():
    t = ground("slope")
    f = A.add(t, A.Fence(points=((-30, 0), (30, 0)), gates=((30.0, 6.0, "swing", 0.0),)))
    said = " / ".join(A.problems(t, f.id))
    assert "gap under it" in said and "hits the ground" in said
    t = ground("flat")
    R.add(t, R.new("street", ((0, -50), (0, 0), (3, 50))))
    A.add(t, A.Fence(points=((-30, 0), (30, 0))))
    assert any("crosses 'road 1' at 30 m without a gate" in w for w in A.problems(t, "fence 1"))
    A.change(t, "fence 1", gates=((30.0, 8.0, "slide", 0.0),))
    assert A.problems(t, "fence 1") == []
    with pytest.raises(T.TerrainError, match="between two corners"):
        A.change(t, "fence 1", gates=((2.0, 8.0, "slide", 0.0),))
    with pytest.raises(T.TerrainError, match="in each other"):
        A.change(t, "fence 1", gates=((20.0, 8.0, "slide", 0.0), (25.0, 4.0, "swing", 0.0)))


# --------------------------------------------------------------------------------------------- data, ids, only its tiles

def _all(t):
    A.add(t, A.pad(t, A.rectangle((-40, 40), 16, 10, 30)))
    A.add(t, A.surface(t, ((-10, 20), (30, 20), (30, 50), (-10, 50)), "asphalt", "channel", edge="kerb", gaps=((20.0, 6.0),)))
    A.add(t, A.surface(t, ((36, 20), (55, 20), (55, 44)), "gravel"))
    A.add(t, A.quay(t, ((-50, -20), (0, -24), (50, -20)), toward=(0, -60), depth=5.0))
    A.add(t, A.Fence(points=((-14, 16), (34, 16), (34, 54), (-14, 54)), closed=True, gates=((24.0, 6.0, "slide", 1.0),)))


@pytest.mark.parametrize("kind", GROUNDS)
def test_the_data_goes_round(kind):
    t = ground(kind)
    _all(t)
    d = A.read(t)
    assert json.loads(json.dumps(d)) == d and [x["kind"] for x in d] == ["ground_pad", "surface", "surface", "quay", "fence"]
    u = ground(kind)
    A.write(u, d)
    assert A.read(u) == d
    assert np.array_equal(u.h, t.h) and np.array_equal(u.shares, t.shares)
    v = T.from_store(T.store_text(t))
    assert np.array_equal(v.h, t.h) and np.array_equal(v.shares, t.shares) and A.read(v) == d
    for p in list(A.pieces(t))[::-1]:
        A.remove(t, p.id)
    assert np.array_equal(t.h, t.base) and np.array_equal(t.shares, t.paint)


def test_a_store_is_read_without_importing_the_module():
    """The app's terrain code does not know the pieces yet: the terrain finds their module by itself."""
    import subprocess
    import sys
    t = ground("flat", 2.0)
    _all(t)
    code = ("import sys; from fresing_render.core import terrain as T; assert 'fresing_render.core.area_pieces' not in sys.modules;"
            "t = T.from_store(sys.stdin.read()); print(len(t.stamps))")
    out = subprocess.run([sys.executable, "-c", code], input=T.store_text(t), capture_output=True, text=True)
    assert out.stdout.strip() == "5", out.stderr


def test_a_list_written_by_rules():
    t = ground("hills")
    new = A.write(t, [{"kind": "fence", "points": [[0, 0], [20, 0]]}, {"kind": "surface", "outline": [[0, 5], [20, 5], [20, 30]]},
                      {"kind": "surface", "outline": [[30, 5], [50, 5], [50, 30]], "surface": "gravel"}])
    assert [p.id for p in new] == ["fence 1", "surface 1", "surface 2"]
    was, h = A.read(t), t.h.copy()
    for bad, words in (([{"kind": "surface", "outline": [[60, 0], [61, 9], [55, 9]]}, {"kind": "pond"}], "no outdoor piece"),
                       ([{"kind": "fence", "id": "fence 1", "points": [[0, 0], [9, 9]]}], "are called"),
                       ([{"kind": "fence", "points": [[0, 0], [9, 9]]}, {"kind": "surface", "outline": [[0, 0], [1, 1]]}], "3 corners")):
        with pytest.raises(T.TerrainError, match=words):
            A.write(t, bad)
        assert A.read(t) == was and np.array_equal(t.h, h)


@pytest.mark.parametrize("kind", ("flat", "hills"))
def test_one_change_makes_only_its_tiles_and_its_mesh_again(kind):
    t = T.Terrain.new(300, 300, 0.5)
    if kind == "hills":
        t.hills(amp=3.0, scale=60.0, seed=2, keep_flat=0.0)
    _all(t)
    cache = {}
    first = A.sync(t, cache)
    assert sorted(first.changed) == ["fence 1", "quay 1", "surface 1"] and "surface 2" not in first.parts
    assert A.sync(t, cache).changed == [] and A.sync(t, cache).parts["quay 1"] is first.parts["quay 1"]
    t.take_dirty()
    old = t.stamp("surface 1").bounds()
    A.change(t, "surface 1", surface="concrete", outline=((-10, 22), (28, 20), (30, 50), (-10, 50)))
    dirty = t.take_dirty()
    now = t.stamp("surface 1").bounds()
    box = (min(old[0], now[0]) - 1, min(old[1], now[1]) - 1, max(old[2], now[2]) + 1, max(old[3], now[3]) + 1)
    side = T.TILE * t.step
    box = (box[0] - side, box[1] - side, box[2] + side, box[3] + side)     # (+ the tiles beside: their border normals)
    for tx, ty in dirty:
        assert tx * side <= box[2] and (tx + 1) * side >= box[0] and ty * side <= box[3] and (ty + 1) * side >= box[1]
    assert 0 < len(dirty) < len(t.tile_ids()) / 4
    second = A.sync(t, cache)
    assert "surface 1" in second.changed and "quay 1" not in second.changed
    assert second.parts["quay 1"] is first.parts["quay 1"]
    fresh = T.Terrain.from_data(*t.to_data())                           # … and the same ground as made in one go
    assert np.array_equal(fresh.h, t.h) and np.array_equal(fresh.shares, t.shares)
    A.remove(t, "surface 1")
    assert A.sync(t, cache).removed == ["surface 1"]


def test_a_hill_raised_beside_a_piece_gets_a_bank():
    t = ground("flat")
    p = A.add(t, A.pad(t, A.rectangle((0, 0), 20, 12)))
    assert p.reach < 3.0
    for _ in range(12):
        t.dab("raise", 22.0, 0.0, 14.0, 0.5)
    assert p.reach > 6.0
    assert float(np.abs(t.height(np.linspace(-10, 10, 20), np.zeros(20))).max()) < 1e-6
    assert steepest(t) < 1.05                                            # (the brush's own hill: 6 m over 14 m)
    fresh = T.Terrain.from_data(*t.to_data())
    assert np.array_equal(fresh.h, t.h)


def test_moving_takes_everything_along():
    t = ground("slope")
    s = A.add(t, A.surface(t, A.rectangle((-20, 0), 24, 14), "concrete", "channel"))
    d0 = [float(s.z(x, y)) - float(s.z(*s.at)) for x, y in s.outline]
    A.move(t, s.id, 30.0, 10.0, 40.0)
    assert s.at == pytest.approx((10.0, 10.0))
    assert [float(s.z(x, y)) - float(s.z(*s.at)) for x, y in s.outline] == pytest.approx(d0, abs=1e-4)
    X, Y = S._samples([s.outline], 0.5, 0.0)
    assert abs(float(np.mean(s.z(X, Y) - A._under(t, s, X, Y)))) < 0.02      # at the height of its new ground
    q = inside(s.outline, 1000)
    assert (s.z(q[:, 0], q[:, 1]) - drawn_ground(t, q[:, 0], q[:, 1])).min() > 0.002
    z = float(s.z(*s.at))
    A.move(t, s.id, 5.0, 0.0, fit=False)
    assert float(s.z(*s.at)) == pytest.approx(z, abs=1e-6)


def test_refused_in_words_and_nothing_changes():
    t = ground("flat")
    s = A.add(t, A.surface(t, L_SHAPE))
    was, h = A.read(t), t.h.copy()
    for settings, words in (({"outline": ((0, 0), (10, 10), (10, 0), (0, 10))}, "crosses itself"), ({"surface": "lava"}, "one of"),
                            ({"fall": 0.5}, "from 0 to 0.1"), ({"fall": float("nan")}, "number"), ({"colour": 3}, "no setting"),
                            ({"id": "x"}, "id stays"), ({"outline": ((0, 0), (1, 0))}, "3 corners"), ({"pitch": 0.5}, "2 m apart"),
                            ({"outline": "abc"}, "corners"), ({"plane": (0, 0)}, "three numbers"), ({"axis": (0, 0)}, "direction"),
                            ({"gaps": ((5000.0, 3.0),)}, "gap"), ({"gaps": (5.0,)}, "wrong kind"), ({"kerb": True}, "number")):
        with pytest.raises(T.TerrainError, match=words):
            A.change(t, s.id, **settings)
        assert A.read(t) == was and np.array_equal(t.h, h)
    with pytest.raises(T.TerrainError, match="already"):
        A.add(t, A.Fence(points=((0, 0), (9, 0)), id=s.id))
    with pytest.raises(T.TerrainError, match="crosses itself"):
        A.add(t, A.Quay(points=((0, 0), (20, 0), (20, 20), (10, -20))))


def test_random_pieces_on_random_ground():
    """A few hundred pieces of any size and place: never a word but a plain refusal, never a number that is none."""
    rng = random.Random(8)
    for k in range(60):
        t = ground(rng.choice(GROUNDS), rng.choice((0.5, 1.0, 2.0)), 100.0)
        for _ in range(4):
            n = rng.randint(3, 7)
            pts = [(rng.uniform(-60, 60), rng.uniform(-60, 60)) for _i in range(n)]
            try:
                kind = rng.choice(("pad", "surface", "quay", "fence"))
                if kind == "pad":
                    st = A.pad(t, A.hull(pts), z=rng.choice((None, rng.uniform(-8, 8))), slope=rng.uniform(0, 0.1), down=rng.uniform(0, 360))
                elif kind == "surface":
                    st = A.surface(t, pts, rng.choice(list(A.SURFACES)), rng.choice(A.DRAINS), pitch=rng.choice((0.0, 7.3)),
                                   edge=rng.choice(A.EDGES))
                elif kind == "quay":
                    st = A.quay(t, pts[:rng.randint(2, 4)], toward=(0, 0), wall=rng.choice(A.WALLS), depth=rng.uniform(1, 9))
                else:
                    st = A.Fence(points=pts, closed=rng.random() < 0.5, style=rng.choice(A.FENCES), id=A.new_id(t, "fence"))
                A.add(t, st)
            except T.TerrainError as e:
                assert str(e)[0].isupper() and len(str(e)) > 15
        for p in A.sync(t, {}).parts.values():
            sound(p)
        assert np.isfinite(t.h).all() and np.allclose(t.shares.sum(0), 1.0, atol=1e-5)
        for p in A.pieces(t):
            assert all(isinstance(w, str) for w in A.problems(t, p.id))
            if isinstance(p, A.Surface) and p.surface in A.SLABS and [q.KIND for q in A.pieces(t)].count("quay") == 0 \
                    and not any("lies on" in w for w in A.problems(t, p.id)) and [q.KIND for q in A.pieces(t)].count("surface") == 1:
                q = inside(p.outline, 400)
                ok = (np.abs(q) < 49).all(1)
                if ok.any():
                    assert (p.z(q[ok, 0], q[ok, 1]) - drawn_ground(t, q[ok, 0], q[ok, 1])).min() > 0.001
