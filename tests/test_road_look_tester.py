"""Task 0629d: the independent tester's tests of how crossings and roundabouts look in a country (``core/road_look.py``),
written from the outside by someone who did not write it. ``faults(t, j)`` says in words what a user would see wrong on one
junction; the cases below are layouts a user can draw."""

import math

import numpy as np
import pytest

from fresing_render.core import road_junctions as J
from fresing_render.core import road_look as L
from fresing_render.core import roads as R
from fresing_render.core import terrain as T

IDS = ("NL", "DE", "GB", "FR", "US")
FREE = 2.2                # m of asphalt a car needs beside an island


# ---- setting up --------------------------------------------------------------------------------------------------------

def ground(amp=0.0, seed=5, size=192, scale=60, centre=(0.0, 0.0)):
    t = T.Terrain.new(size, size, centre=centre)
    if amp:
        t.hills(amp=amp, scale=scale, seed=seed, keep_flat=0)
    return t


def ray(ang, d):
    a = math.radians(ang)
    return (d * math.cos(a), d * math.sin(a))


def cross(t, a="street", b="street", ang=90.0, L=80.0, ka=None, kb=None, at=(0.0, 0.0), ids="AB", end=False):
    """Road A along x, road B through it at ``ang`` degrees (``end``: B ends on it)."""
    x, y = at
    R.add(t, R.new(a, [(x - L, y), (x, y), (x + L, y)], id=ids[0], **(ka or {})))
    u = ray(ang, L)
    if end:                                          # a T: B's first point on A's middle
        j = J.add(t, "roundabout", at, radius=40.0)
        R.add(t, R.new(b, [(x, y), (x + u[0], y + u[1])], id=ids[1], **(kb or {})))
        return J.move(t, j.id, kind="crossing")
    R.add(t, R.new(b, [(x - u[0], y - u[1]), (x, y), (x + u[0], y + u[1])], id=ids[1], **(kb or {})), cross=True)
    return J.at_point(t, at)


def star(t, kinds, angles, L=80.0, bend=0.0, kw=None, at=(0.0, 0.0), **settings):
    """A roundabout with arms from its middle, each bent ``bend`` m sideways."""
    j = J.add(t, "roundabout", at, **settings)
    for i, (k, a) in enumerate(zip(kinds, angles)):
        u, n = ray(a, 1.0), ray(a + 90, 1.0)
        mid = (at[0] + u[0] * 0.4 * L + n[0] * bend, at[1] + u[1] * 0.4 * L + n[1] * bend)
        R.add(t, R.new(k, [at, mid, (at[0] + u[0] * L, at[1] + u[1] * L)], id=f"r{i}", **(kw or {})))
    return j


# ---- what is wrong, in words ---------------------------------------------------------------------------------------------

def was(t):
    return R.state(t), list(R.state(t)), t.h.copy(), [id(s) for s in t.stamps]


def unchanged(t, w):
    return (R.state(t) == w[0] and list(R.state(t)) == w[1] and np.array_equal(t.h, w[2])
            and [id(s) for s in t.stamps] == w[3])


def attempt(t, call):
    """The call done (True), or refused in words with nothing changed (False). Any other exception goes through."""
    w = was(t)
    try:
        call()
        return True
    except T.TerrainError as e:
        assert len(str(e)) > 15 and unchanged(t, w), f"refused, but the terrain changed: {e}"
        return False


def seam(t):
    worst = 0.0
    for j in J.junctions(t):
        for a in j.geo().arms:
            w = a.half + a.prof.outer + 1.0
            o = np.linspace(-w, w, 401)
            o = o[np.abs(np.abs(o) - a.half) > 1e-3]            # (not exactly on the kerb's face)
            p, q = (a.place(np.full(o.shape, a.m + e), o) for e in (-1e-6, 1e-6))
            worst = max(worst, float(np.abs(t.height_fine(p[:, 0], p[:, 1]) - t.height_fine(q[:, 0], q[:, 1])).max()))
    return worst


def cs(ps, C):
    """Loops of the world as one region round ``C``."""
    import manifold3d as M
    return M.CrossSection([np.array(p - C, np.float64) for p in ps], M.FillRule.EvenOdd)


def area2(P, F):
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    return (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])


def covered(P, F, x, y):
    """How many triangles lie over each point, and the highest one's height there."""
    n, z = np.zeros(len(x), int), np.full(len(x), -1e9)
    F = F[np.abs(area2(P, F)) > 1e-7]
    if not len(F):
        return n, z
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    lo, hi = np.minimum(np.minimum(a, b), c)[:, :2], np.maximum(np.maximum(a, b), c)[:, :2]
    for i0 in range(0, len(x), 500):
        X, Y = x[i0:i0 + 500, None], y[i0:i0 + 500, None]
        pi, k = np.nonzero((X >= lo[:, 0]) & (X <= hi[:, 0]) & (Y >= lo[:, 1]) & (Y <= hi[:, 1]))
        px, py, A, B, C = x[i0 + pi], y[i0 + pi], a[k], b[k], c[k]
        d = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
        u = ((px - A[:, 0]) * (C[:, 1] - A[:, 1]) - (py - A[:, 1]) * (C[:, 0] - A[:, 0])) / d
        v = ((B[:, 0] - A[:, 0]) * (py - A[:, 1]) - (B[:, 1] - A[:, 1]) * (px - A[:, 0])) / d
        ok = (u > 0) & (v > 0) & (u + v < 1)
        np.add.at(n, i0 + pi[ok], 1)
        np.maximum.at(z, i0 + pi[ok], (A[:, 2] + u * (B[:, 2] - A[:, 2]) + v * (C[:, 2] - A[:, 2]))[ok])
    return n, z


def plan_faults(t, j):
    """The shapes seen from above: what lies outside the kerb line, over an island, in a lane."""
    g, out = j.geo(), []
    look = g.look
    if look is None:
        return out
    C = g.C
    V = cs([J.outline_of(g)], C)
    decks = [cs([P], C) for P, _h, _top in look.decks]
    for (P, _h, top), D in zip(look.decks, decks):
        m = P.mean(axis=0) - C
        name = f"{'green' if top == L.MAT_GRASS else 'splitter'} island at ({m[0]:.1f}, {m[1]:.1f})"
        if (D - V).area() > 1e-3:
            out.append(f"{name}: {(D - V).area():.3f} m2 of it outside the kerb line")
        if g.round and (D ^ L._disc(g.Rc - 0.02)).area() > 0.01:
            out.append(f"{name}: {(D ^ L._disc(g.Rc - 0.02)).area():.2f} m2 of it on the ring")
    for i, a in enumerate(decks):
        for b in decks[i + 1:]:
            if (a ^ b).area() > 1e-3:
                out.append(f"two islands lie over each other ({(a ^ b).area():.2f} m2)")
    raised = L._join(decks)
    if g.round:
        raised = L._join([raised, L._disc(g.Ri - 0.02)])
    for ps, mat, _lift in look.flats:
        f = cs(ps, C)
        name = {L.MAT_CYCLE: "red path", J.MAT_WHITE: "white paint"}[mat]
        if (f - V).area() > 5e-3:
            out.append(f"{name}: {(f - V).area():.3f} m2 outside the kerb line")
        if (f ^ raised).area() > 5e-3:
            out.append(f"{name}: {(f ^ raised).area():.3f} m2 on a raised island")
    for a in g.arms:                                 # a car's room beside every island in the road
        worst = None
        for e in np.arange(a.rim - (g.Ro - g.Rc) + 0.5 if g.round else a.near, a.m, 0.25):
            o = np.arange(-a.half, a.half + 1e-9, 0.05)
            P = a.place(np.full(o.shape, e), o)
            hit = np.zeros(o.shape, bool)
            for Q, _h, _top in look.decks:
                hit |= L.inside(Q, P[:, 0], P[:, 1])
            for side in (hit, hit[::-1]):                 # (a verge's edge that grazes the kerb line)
                n = int(np.argmin(side)) if not side.all() else len(side)
                if n * 0.05 > 0.2:
                    out.append(f"'{a.road.id}': an island lies {n * 0.05:.2f} m into the road from its edge, {e:.1f} m out")
                side[:n] = False
            if not hit.any():
                continue
            k = np.nonzero(hit)[0]
            free = min((o[k[0]] + a.half), a.half - o[k[-1]])
            if free < FREE - 0.05 and (worst is None or free < worst[0]):
                worst = (free, e)
        if worst is not None:
            out.append(f"'{a.road.id}' ({a.road.width:g} m wide): an island leaves {worst[0]:.2f} m beside it, "
                       f"{worst[1]:.1f} m out")
    return out


def thing_faults(t, j):
    """Signs, lamps, bollards standing on a carriageway."""
    g, out = j.geo(), []
    got = g.look.things.arrays() if g.look is not None else None
    if got is None:
        return out
    TV, TF, TC, foot = got
    if not (np.isfinite(TV).all() and np.isfinite(foot).all() and TF.min() >= 0 and TF.max() < len(TV)):
        out.append("a sign with a corner that is no number or not there")
    F = np.unique(np.round(foot, 4), axis=0)
    x, y = F[:, 0], F[:, 1]
    d, _el, _l = g.field(x, y)
    on = np.zeros(len(F), bool)                      # on an island
    if g.round:
        on |= np.hypot(x - g.C[0], y - g.C[1]) < g.Rin
    for P, _h, _top in g.look.decks:                  # (a plate hangs a little beside its bollard)
        on |= L.inside(L.nudge(P, 0.12), x, y)
    bad = (d < 0.15) & ~on
    for r in R.roads(t):
        _s, o, over, near = r.locate(x, y, far=r.half)
        inside = near & (np.abs(o) < r.half) & (over <= 0) & ~on
        bad |= inside
    for q in J.junctions(t):
        if q is not j:
            bad |= q.geo().field(x, y)[0] < 0.0
    for p in F[bad]:
        out.append(f"a sign or lamp stands on the road at ({p[0] - g.C[0]:.1f}, {p[1] - g.C[1]:.1f}) from the middle")
    return out


def mesh_faults(t, j, poke=0.12, n=1500):
    out = []
    m = J.mesh(t, j)
    if m is None:
        return out
    P, N = m["co"], len(m["co"])
    if not np.isfinite(P).all():
        out.append("a corner that is no number")
    if not len(m["colour"]) == len(m["uv"]) == len(m["mark"]) == N or len(m["tris"]) != len(m["tri_mat"]) \
            or len(m["faces"]) != len(m["mat"]):
        out.append("lists of different lengths")
    for F in (m["faces"], m["tris"]):
        if len(F) and (F.min() < 0 or F.max() >= N):
            out.append("a face with a corner that is not there")
            return out
    flat = m["tris"][m["tri_mat"] != L.MAT_PAINT]
    A = area2(P, flat)
    if (A < -1e-3).any():
        out.append(f"{int((A < -1e-3).sum())} triangles face down (the largest {-0.5 * A.min():.3f} m2)")
    # what one drives and walks on lies once over every point; the paint lies just over it
    q = m["faces"]
    laid = np.isin(m["tri_mat"], (J.MAT_WHITE, L.MAT_CYCLE)) if j.country else np.zeros(len(m["tris"]), bool)
    base = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]], m["tris"][(m["tri_mat"] != L.MAT_PAINT) & ~laid]])
    g = j.geo()
    rds = R.roads(t)
    rng = np.random.default_rng(3)
    w, k = (g.core + 2) * np.sqrt(rng.random(n)), rng.random(n) * 2 * math.pi
    x, y = g.C[0] + w * np.cos(k), g.C[1] + w * np.sin(k)
    got = [covered(P, base, x, y)]
    ribs = [R.mesh(r, rds, t) for r in rds]
    for rb in ribs:
        if rb is not None:
            f = rb["faces"]
            got.append(covered(rb["co"], np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]), x, y))
    count, z = sum(c for c, _z in got), np.max([z for _c, z in got], axis=0)
    if (count > 1).any():
        i = int(np.argmax(count > 1))
        out.append(f"ribbons lie over each other at {int((count > 1).sum())} of {n} points, "
                   f"e.g. ({x[i] - g.C[0]:.2f}, {y[i] - g.C[1]:.2f}) from the middle")
    c, zl = covered(P, m["tris"][laid], x, y)
    z = np.maximum(z, zl)
    count = np.maximum(count, c > 0)                 # (an edge line lies in the asphalt, not over it)
    hid = np.zeros(n, bool)
    i, k = (np.floor((v - v0) / t.step).astype(int) for v, v0 in ((x, t.rect[0]), (y, t.rect[1])))
    ok = (i >= 0) & (k >= 0) & (i < t.shape[1] - 1) & (k < t.shape[0] - 1)
    tiles = {}
    for p in np.nonzero(ok)[0]:
        key = (int(i[p]) // T.TILE + t.tiles[0], int(k[p]) // T.TILE + t.tiles[1])
        if key not in tiles:
            tiles[key] = R.hidden_faces(t, rds, *key)
        hid[p] = tiles[key][k[p] % T.TILE, i[p] % T.TILE]
    if (hid & (count == 0)).any():
        b = int(np.argmax(hid & (count == 0)))
        out.append(f"a hole: the ground is hidden with nothing over it at {int((hid & (count == 0)).sum())} points, e.g. "
                   f"({x[b] - g.C[0]:.2f}, {y[b] - g.C[1]:.2f})")
    s = ok & ~hid & (count > 0)
    if s.any() and float((t.height(x[s], y[s]) - z[s]).max()) > poke:
        b = np.nonzero(s)[0][int(np.argmax(t.height(x[s], y[s]) - z[s]))]
        out.append(f"the ground comes {(t.height(x[s], y[s]) - z[s]).max():.3f} m through the ribbon at "
                   f"({x[b] - g.C[0]:.2f}, {y[b] - g.C[1]:.2f})")
    s = (c > 0) & (got[0][0] > 0)
    if s.any() and float((got[0][1][s] - zl[s]).max()) > 1e-4:
        out.append(f"paint lies {(got[0][1][s] - zl[s]).max():.4f} m under the road")
    return out


def faults(t, mesh=True):
    """Everything wrong with every junction of the terrain, in words ([] = nothing)."""
    out = []
    step = seam(t)
    if step > 1e-3:
        out.append(f"a step of {step * 1000:.1f} mm at a seam")
    for j in J.junctions(t):
        out += [f"{j.id}: {s}" for s in plan_faults(t, j) + thing_faults(t, j) + (mesh_faults(t, j) if mesh else [])]
    return out


# ---- it holds ------------------------------------------------------------------------------------------------------------

LAYOUTS = {
    "two streets, 40 degrees": lambda t: cross(t, ang=40),
    "two streets, 140 degrees": lambda t: cross(t, ang=140),
    "country road x street": lambda t: cross(t, "road", "street", 100),
    "lane x street with wide pavements": lambda t: cross(t, "lane", "street", 60, kb=dict(walk=6.0)),
    "yard x farm track": lambda t: cross(t, "yard", "farm", 70),
    "one-lane streets, 3 m and 2 m": lambda t: cross(t, ka=dict(width=3.0, lanes=1), kb=dict(width=2.0, lanes=1)),
    "20 m road x 6.5 m street": lambda t: cross(t, "road", "street", 80, ka=dict(width=20.0, lanes=4)),
    "a T of streets": lambda t: cross(t, ang=70, end=True),
    "six arms, bent": lambda t: star(t, ["street"] * 6, range(0, 360, 60), radius=24.0, bend=-6),
    "five arms of five kinds": lambda t: star(t, ["street", "road", "yard", "lane", "track"], (0, 70, 140, 215, 290),
                                              radius=22.0),
    "the smallest with one-lane arms": lambda t: star(t, ["lane"] * 3, (0, 120, 240), radius=8.0, ring=4.5),
    "120 m across": lambda t: star(t, ["street", "road"], (10, 200), radius=60.0, L=90.0),
    "no road on it": lambda t: J.add(t, "roundabout", (3, 4), radius=8.0, ring=4.5),
}


@pytest.mark.parametrize("i, name", list(enumerate(LAYOUTS)))
def test_layouts_on_sloping_ground(i, name):
    """Every layout as in the Netherlands and one more country, on hills."""
    t = ground(6)
    LAYOUTS[name](t)
    for cid in ("NL", IDS[1 + i % 4]):
        J.dress(t, cid)
        assert faults(t, mesh=cid == "NL" or i % 2 == 0) == [], cid


@pytest.mark.parametrize("cid", ("NL", "GB"))
def test_far_from_the_origin(cid):
    c = (155000.0, 463000.0)
    t = ground(4, centre=c)
    j = cross(t, ang=85, at=c)
    for kind in J.KINDS:
        j = J.move(t, j.id, kind=kind)
        J.dress(t, cid)
        assert faults(t) == []


@pytest.mark.parametrize("kind, cid", [("crossing", "NL"), ("roundabout", "NL"), ("roundabout", "US")])
def test_changes_after_dressing(kind, cid):
    """Moved, made the other kind, cycle paths by hand, a road made wider, narrower, another kind, dragged: right after
    each one – or refused in words with nothing changed."""
    t = ground(3)
    J.move(t, cross(t).id, kind=kind)
    J.dress(t, cid)

    def j():
        return J.junctions(t)[0]
    other = J.KINDS[1 - J.KINDS.index(kind)]
    steps = [lambda: J.move(t, j().id, at=(9.0, -5.0)), lambda: J.move(t, j().id, kind=other),
             lambda: J.move(t, j().id, cycle=True), lambda: J.move(t, j().id, zebra=True),
             lambda: J.move(t, j().id, kind="roundabout", radius=20.0, apron=5.0),
             lambda: (R.move(t, "A", **R.kind_settings("road")), J.redress(t, "A")),
             lambda: R.move(t, "A", width=13.0), lambda: R.move(t, "B", lanes=1, width=3.0),
             lambda: R.move(t, "B", points=((-10.0, -80.0), t.stamp("B").points[1], (20.0, 70.0)))]
    for i, step in enumerate(steps):
        attempt(t, step)
        assert faults(t, mesh=i in (1, 4, 8)) == [], i


@pytest.mark.parametrize("kind", J.KINDS)
def test_twice_back_and_forth_and_opened_again(kind):
    t = ground(6)
    J.move(t, cross(t, "street", "street", 80).id, kind=kind)
    plain, h = R.state(t), t.h.copy()
    J.dress(t, "NL")
    nl, m, hn = R.state(t), J.mesh(t, J.junctions(t)[0])["co"], t.h.copy()
    for cid in ("NL", "GB", "NL"):
        J.dress(t, cid)
    assert R.state(t) == nl and np.array_equal(t.h, hn) and np.array_equal(J.mesh(t, J.junctions(t)[0])["co"], m)
    u = T.from_store(T.store_text(t))
    u.refresh_all()
    assert np.abs(u.h - t.h).max() < 1e-6
    assert np.abs(J.mesh(u, J.junctions(u)[0])["co"] - m).max() < 1e-6
    J.dress(t, "")
    assert R.state(t) == plain and np.array_equal(t.h, h)


def test_impossible_values_are_a_sentence():
    t = ground()
    cross(t)
    J.dress(t, "NL")
    w = was(t)
    for v in ("XX", "nl", 5, ("NL",), float("nan")):
        with pytest.raises(T.TerrainError):
            J.dress(t, v)
    jid = J.junctions(t)[0].id
    for k in ("cycle", "zebra", "signs", "planting", "apron"):
        for v in (None, "x", float("nan"), float("inf"), [], {}, -1):
            with pytest.raises(T.TerrainError):
                J.move(t, jid, **{k: v})
    assert unchanged(t, w)


@pytest.mark.parametrize("gap, kinds, cid", [(36, "cc", "NL"), (45, "cc", "NL"), (45, "rc", "US"), (55, "rr", "NL"),
                                             (60, "rr", "GB")])
def test_two_junctions_near_each_other(gap, kinds, cid):
    t = two(gap, kinds)
    J.dress(t, cid)
    assert faults(t, mesh=False) == []


def two(gap, kinds):
    t = ground()
    R.add(t, R.new("street", [(-90, 0), (-gap / 2, 0), (gap / 2, 0), (90, 0)], id="A"))
    for i, x in enumerate((-gap / 2, gap / 2)):
        R.add(t, R.new("street", [(x, -80), (x, 0), (x, 80)], id=f"B{i}"), cross=True)
    for j, k in zip(list(J.junctions(t)), kinds):
        if k == "r":
            J.move(t, j.id, kind="roundabout")
    return t


# ---- what is wrong (22 Dec 2026) -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cid, a, width, end", [("US", "street", 7.0, False), ("US", "street", 8.0, False),
                                                ("DE", "street", 6.9, False), ("FR", "street", 6.9, True),
                                                ("NL", "road", 8.1, False)])
def test_an_island_beside_a_zebra_stays_on_the_junction(cid, a, width, end):
    """The outer island of a zebra sticks out past the junction's end (its nose at z[1] + 1.4, the arm ends at z[1] + 1.3
    rounded up): the asphalt's triangles fold, in the US over whole corners of the pavement."""
    t = ground()
    ang = 134 if a == "road" else 90
    cross(t, a, "street", ang, ka=dict(width=5.6) if a == "road" else dict(width=width), kb=dict(width=width), end=end)
    J.dress(t, cid)
    assert faults(t) == []


@pytest.mark.parametrize("end", (False, True))
@pytest.mark.parametrize("ang", (90, 75, 60, 45))
def test_the_blocks_lie_along_the_cycle_path(ang, end):
    """A Dutch crossing: the red path runs from corner to corner, the white blocks along both its edges."""
    t = ground()
    j = cross(t, ang=ang, end=end)
    J.dress(t, "NL")
    g = j.geo()
    red = L._join([cs(ps, g.C) for ps, mat, _l in g.look.flats if mat == L.MAT_CYCLE])
    near = L._grow(red, 0.8)
    white = [p for ps, mat, _l in g.look.flats if mat == J.MAT_WHITE for p in ps]
    if ang < L.CYCLE_ANGLE:                              # (so sharp: no cycle paths round it, they would lie on the lanes)
        assert not g.paths
        return
    blocks = [p for p in white if abs(L._area(p) - 0.45 * 0.45) < 0.02]
    assert len(blocks) > 20
    off = [p for p in blocks if (cs([p], g.C) - near).area() > 0.1]
    assert not off, f"{len(off)} of {len(blocks)} blocks lie away from the cycle path"


@pytest.mark.parametrize("gap, kinds", [(40, "cc"), (45, "rc"), (60, "rr")])
def test_two_junctions_get_what_fits(gap, kinds):
    """What does without cycle paths fits on both (shown here by hand): then the Netherlands may not be refused."""
    t = two(gap, kinds)
    for j in list(J.junctions(t)):
        want = L.settings("NL", j.kind, [r for r, _i in J.members(t, j)])
        J.move(t, j.id, **{**want, "cycle": False, "corner": 0.0})
    J.dress(two(gap, kinds), "NL")


@pytest.mark.parametrize("cid, radius, bend", [("DE", 40.0, -10), ("GB", 55.0, 5)])
def test_no_sign_on_a_large_ring(cid, radius, bend):
    """Arms that come in at a slant: the give-way sign stands on the ring itself."""
    t = ground()
    star(t, ["road"] * 3, (0, 120, 240), radius=radius, bend=bend)
    J.dress(t, cid)
    assert faults(t, mesh=False) == []


@pytest.mark.parametrize("cid", ("", "NL", "DE"))
@pytest.mark.parametrize("a, width", [("yard", 12.0), ("street", 8.0)])
def test_a_slant_t_on_a_wide_road_has_no_step(a, width, cid):
    """A street that ends at 50 degrees on a wider road: its pavement lies across that road beyond the crossing (also with
    no country)."""
    t = ground()
    cross(t, a, "street", 50, ka=dict(width=width), end=True)
    if cid:
        J.dress(t, cid)
    assert seam(t) < 1e-3


def test_a_road_made_gravel_loses_its_marks_at_once():
    """Only the surface changed: the drawn marks are those of before until the project is opened again."""
    t = ground()
    J.move(t, cross(t).id, kind="roundabout")
    J.dress(t, "DE")
    J.mesh(t, J.junctions(t)[0])
    R.move(t, "A", surface="paint")
    u = T.from_store(T.store_text(t))
    assert len(J.mesh(t, J.junctions(t)[0])["co"]) == len(J.mesh(u, J.junctions(u)[0])["co"])
