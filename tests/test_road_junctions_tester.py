"""Task 0629d: the independent tester's tests of crossings and roundabouts (``core/road_junctions.py``), written from
the brief and the design in ``tasks/0629-roads.md`` and ``tasks/0629/ROADS-API.md`` by someone who did not write the
code. Everything is checked from the outside: the ground's heights, the drawn triangles, the words of a refusal."""

import math
import random

import numpy as np
import pytest

from fresing_render.core import road_junctions as J
from fresing_render.core import roads as R
from fresing_render.core import terrain as T
from fresing_render.core import workshop_site

MM = 1e-3


# ---- helpers -----------------------------------------------------------------------------------------------------------

def ground(amp=4.0, seed=5, size=192, scale=60, centre=(0.0, 0.0)):
    t = T.Terrain.new(size, size, centre=centre)
    if amp:
        t.hills(amp=amp, scale=scale, seed=seed, keep_flat=0)
    return t


def slope(sx, sy, size=192):
    t = T.Terrain.new(size, size)
    ny, nx = t.h.shape
    t.base[:] = (sx * np.arange(nx)[None, :] + sy * np.arange(ny)[:, None]) * t.step
    t.refresh_all()
    return t


def ray(ang, d):
    a = math.radians(ang)
    return (d * math.cos(a), d * math.sin(a))


def cross(t, a="street", b="road", ang=90.0, L=80.0, ka=None, kb=None, at=(0.0, 0.0), bend=0.0):
    """Road A along x, road B through it at ``ang`` degrees."""
    x, y = at
    R.add(t, R.new(a, [(x - L, y), (x, y), (x + L, y + bend)], id="A", **(ka or {})))
    u = ray(ang, L)
    R.add(t, R.new(b, [(x - u[0], y - u[1]), (x + u[0], y + u[1])], id="B", **(kb or {})), cross=True)
    return J.junctions(t)[0]


def star(t, kinds, angles, L=80.0, bend=0.0, kw=None, **settings):
    """A roundabout with arms drawn from its middle, each bent ``bend`` m sideways."""
    j = J.add(t, "roundabout", (0, 0), **settings)
    for i, (k, a) in enumerate(zip(kinds, angles)):
        u, n = ray(a, 1.0), ray(a + 90, 1.0)
        mid = (u[0] * 0.4 * L + n[0] * bend, u[1] * 0.4 * L + n[1] * bend)
        R.add(t, R.new(k, [(0, 0), mid, ray(a, L)], id=f"r{i}", **(kw or {})))
    return j


def seam(t):
    """The largest step (m) between the two sides of any seam, across the whole corridor."""
    worst = 0.0
    for j in J.junctions(t):
        for a in j.geo().arms:
            w = a.half + a.prof.outer + 1.0
            o = np.linspace(-w, w, 301)
            p, q = (a.place(np.full(o.shape, a.m + e), o) for e in (-1e-6, 1e-6))
            worst = max(worst, float(np.abs(t.height_fine(p[:, 0], p[:, 1]) - t.height_fine(q[:, 0], q[:, 1])).max()))
    return worst


def was(t):
    return R.state(t), list(R.state(t)), t.h.copy(), [id(s) for s in t.stamps]


def unchanged(t, w):
    return (R.state(t) == w[0] and list(R.state(t)) == w[1] and np.array_equal(t.h, w[2])
            and [id(s) for s in t.stamps] == w[3])


def refused(t, call):
    """``call`` is refused in words, and nothing of the roads or the ground changed. Returns the words."""
    w = was(t)
    with pytest.raises(T.TerrainError) as e:
        call()
    assert unchanged(t, w)
    return str(e.value)


def triangles(m):
    q = m["faces"]
    F, mat = [q[:, [0, 1, 2]], q[:, [0, 2, 3]]], [m["mat"], m["mat"]]
    if "tris" in m:
        F.append(m["tris"])
        mat.append(m["tri_mat"])
    return m["co"], np.vstack(F), np.concatenate(mat)


def area2(P, F):
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    return (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])


def covered(P, F, x, y):
    """How many triangles lie over each point (seen from above), and the highest one's height there."""
    n, z = np.zeros(len(x), int), np.full(len(x), -1e9)
    F = F[np.abs(area2(P, F)) > 1e-7]                       # (a kerb's face stands upright: no area from above)
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    lo = np.minimum(np.minimum(a, b), c)[:, :2]
    hi = np.maximum(np.maximum(a, b), c)[:, :2]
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


def ribbon_faults(t, j, poke=0.06, n=2500):
    """What is wrong with the drawn junction and the roads' ribbons round it, in words ([] = nothing)."""
    out = []
    P, F, _mat = triangles(J.mesh(t, j))
    A = area2(P, F)
    if not np.isfinite(P).all():
        out.append("a height that is no number")
    if (A < -1e-3).any():
        out.append(f"{int((A < -1e-3).sum())} triangles face down (the largest {-0.5 * A.min():.2f} m2)")
    # the asphalt and the white blocks lie on the ground, away from the kerbs' steps
    m = J.mesh(t, j)
    flat = m["tris"][np.isin(m["tri_mat"], (0, J.MAT_WHITE))]
    c = sum(m["co"][flat[:, i]] for i in range(3)) / 3
    off = np.abs(c[:, 2] - R.LIFT - t.height_fine(c[:, 0], c[:, 1])) if len(c) else np.zeros(1)
    if off.max() > 0.02:
        out.append(f"asphalt {off.max():.2f} m off the ground")
    g = j.geo()
    rds = R.roads(t)
    parts = [(P, F)] + [triangles(q)[:2] for q in (R.mesh(r, rds, t) for r in rds) if q is not None]
    rng = np.random.default_rng(3)
    q, k = (g.core + 2) * np.sqrt(rng.random(n)), rng.random(n) * 2 * math.pi
    x, y = g.C[0] + q * np.cos(k), g.C[1] + q * np.sin(k)
    got = [covered(p, f, x, y) for p, f in parts]
    count, z = sum(c for c, _z in got), np.max([z for _c, z in got], axis=0)
    if (count > 1).any():
        i = int(np.argmax(count > 1))
        out.append(f"ribbons lie over each other at {int((count > 1).sum())} of {n} points, "
                   f"e.g. ({x[i] - g.C[0]:.2f}, {y[i] - g.C[1]:.2f}) from the middle")
    i, k = (np.floor((v - v0) / t.step).astype(int) for v, v0 in ((x, t.rect[0]), (y, t.rect[1])))
    ok = (i >= 0) & (k >= 0) & (i < t.shape[1] - 1) & (k < t.shape[0] - 1)
    tiles = {}
    hid = np.zeros(n, bool)
    for p in np.nonzero(ok)[0]:
        key = (int(i[p]) // T.TILE + t.tiles[0], int(k[p]) // T.TILE + t.tiles[1])
        if key not in tiles:
            tiles[key] = R.hidden_faces(t, rds, *key)
        hid[p] = tiles[key][k[p] % T.TILE, i[p] % T.TILE]
    if (hid & (count == 0)).any():
        out.append(f"the ground is hidden with no ribbon over it at {int((hid & (count == 0)).sum())} points")
    s = ok & ~hid & (count > 0)
    if s.any() and float((t.height(x[s], y[s]) - z[s]).max()) > poke:
        out.append(f"the ground comes {(t.height(x[s], y[s]) - z[s]).max():.3f} m through the ribbon")
    return out


def rebuilt_off(t):
    """The largest difference between the ground and the same settings saved, read back and worked out anew."""
    u = T.from_store(T.store_text(t))
    u.refresh_all()
    assert R.state(u) == R.state(t)
    return float(np.abs(u.h - t.h).max())


def steepest_round(t, j):
    """The steepest ground (rise per metre) in a roundabout's banks."""
    g = j.geo()
    X, Y = np.meshgrid(np.linspace(t.rect[0], t.rect[2], t.shape[1]), np.linspace(t.rect[1], t.rect[3], t.shape[0]))
    q = np.hypot(X - g.C[0], Y - g.C[1])
    G = np.hypot(*np.gradient(t.h, t.step))
    near = (q > g.Ro + g.prof.outer + 0.6) & (q < g.Ro + g.prof.outer + 25)
    for r in R.roads(t):                                    # (not where a road's own corridor lies)
        near &= ~r.locate(X, Y, far=r.outer + 8.0)[3]
    return float(G[near].max())


# ---- it holds: seams, ribbons, refusals ----------------------------------------------------------------------------------

LAYOUTS = {
    "street x lane, 40 degrees": lambda t: cross(t, "street", "lane", 40),
    "wide road x street, bent": lambda t: cross(t, "road", "street", 75, ka=dict(width=16.0, lanes=4), bend=30),
    "pavement on one road only": lambda t: cross(t, "yard", "street", 110, kb=dict(walk=4.0)),
    "one-lane roads, left": lambda t: cross(t, "lane", "farm", 60, ka=dict(drive="left"), kb=dict(drive="left")),
    "six arms of six kinds": lambda t: star(t, R.KIND_ORDER, range(0, 360, 60), radius=26.0),
    "the smallest roundabout": lambda t: star(t, ["lane"] * 3, (0, 120, 240), radius=8.0, ring=4.5),
    "the largest roundabout": lambda t: star(t, ["road", "street"], (10, 200), radius=60.0, L=90.0),
    "gently bent arms": lambda t: star(t, ["street", "road", "yard"], (0, 130, 250), bend=8.0, radius=18.0),
    "no road on it": lambda t: J.add(t, "roundabout", (3, 4)),
}


@pytest.mark.parametrize("name, amp", [(n, 14) for n in LAYOUTS] + [(n, 0) for n in list(LAYOUTS)[:3]])
def test_no_step_no_hole_no_overlap(name, amp):
    t = ground(amp)
    j = LAYOUTS[name](t)
    assert seam(t) < MM
    assert ribbon_faults(t, j, poke=0.12) == []             # (the poke itself: its own test at the end)
    assert rebuilt_off(t) < 1e-6


def test_far_from_the_origin():
    """Dutch grid coordinates: 155 km east, 463 km north."""
    c = (155000.0, 463000.0)
    t = ground(4, centre=c)
    j = cross(t, "street", "road", 70, at=c)
    for kind in ("crossing", "roundabout"):
        j = J.move(t, j.id, kind=kind)
        assert seam(t) < MM and ribbon_faults(t, j, poke=0.12) == [] and rebuilt_off(t) < 1e-6


def test_two_roads_that_cross_twice_and_a_t_junction_beside_a_crossing():
    t = ground()
    R.add(t, R.new("road", [(-85, 0), (85, 0)], id="A"))
    R.add(t, R.new("street", [(-60, -40), (0, 60), (60, -40)], id="B"), cross=True)
    assert len(J.junctions(t)) == 2 and seam(t) < MM
    R.add(t, R.new("yard", [(0, 4), (5, 40)], id="S", joins=("A", "")))
    assert seam(t) < MM
    at = J.junctions(t)[0].at
    assert "joins 'A' inside" in refused(t, lambda: R.drag_point(t, "S", 0, (at[0] + 3, 3.4)))
    assert "'S'" in refused(t, lambda: J.move(t, J.junctions(t)[0].id, at=(2.0, 0.0)))
    assert rebuilt_off(t) < 1e-6


def test_what_cannot_be_is_refused_in_words_and_nothing_changes():
    t = ground()
    cross(t)
    J.add(t, "roundabout", (55, 55), radius=12.0)
    assert "apart" in refused(t, lambda: J.add(t, "roundabout", (55, 32)))                   # touching
    assert "short" in refused(t, lambda: R.drag_point(t, "A", 0, (-6, 0)))                     # an arm too short
    assert "apart" in refused(t, lambda: R.add(t, R.new("lane", [(0, 0), ray(12, 60)], id="N")))   # a narrow angle
    assert refused(t, lambda: R.add(t, R.new("road", [(20, 55), (90, 56)], id="N"), cross=True))   # over the ring
    assert refused(t, lambda: J.move(t, "Crossing 1", at=(-79, 0)))
    assert refused(t, lambda: J.move(t, "Roundabout 1", kind="crossing"))
    assert refused(t, lambda: R.delete_point(t, "A", 1))
    assert refused(t, lambda: R.add(t, R.new("road", [(-60, -20), (40, 40), (40, -50), (-70, 60)], id="N"), cross=True))


def test_impossible_values_are_always_a_sentence():
    t = ground(0)
    cross(t)
    J.add(t, "roundabout", (55, 55))
    w = was(t)
    calls = [lambda v, k=k, i=i: J.move(t, i, **{k: v}) for i in ("Crossing 1", "Roundabout 1")
             for k in ("at", "kind", "radius", "ring", "corner", "splitters", "stops", "z", "follow")]
    calls += [lambda v: J.add(t, v, (0, 60)), lambda v: J.add(t, "roundabout", v), lambda v: J.remove(t, v),
              lambda v: J.add(t, "roundabout", (v, -60)),
              lambda v: R.drag_point(t, "A", 1, v), lambda v: R.drag_point(t, "A", 1, (v, 1)),
              lambda v: R.pin(t, "A", 1, v), lambda v: R.pin(t, "A", v, 1.0)]
    for call in calls:
        for v in (None, "x", float("nan"), float("inf"), [], {}, (1, 2, 3)):
            with pytest.raises(T.TerrainError):
                call(v)
            assert unchanged(t, w)


# ---- it holds: the same inputs, the same ground ----------------------------------------------------------------------------

@pytest.mark.parametrize("kind", J.KINDS)
def test_the_order_and_the_way_the_roads_are_drawn_do_not_matter(kind):
    A, B = [(-60, -8), (0, 0), (60, 6)], [(10, -60), (0, 0), (10, 60)]
    out = []
    for first, back in ((0, 1), (1, 1), (0, -1)):
        t = ground(6)
        two = [R.new("street", A[::back], id="A"), R.new("road", B[::back], id="B")]
        R.add(t, two[first])
        R.add(t, two[1 - first], cross=True)
        J.move(t, "Crossing 1", kind=kind)
        out.append(t.h.copy())
    assert np.abs(out[0] - out[1]).max() < 1e-5 and np.abs(out[0] - out[2]).max() < 1e-5


@pytest.mark.parametrize("kind", J.KINDS)
def test_moved_away_and_back_is_the_same_ground(kind):
    t = ground(8)
    j = J.move(t, cross(t).id, kind=kind)
    h = t.h.copy()
    J.move(t, j.id, at=(9, -4))
    assert np.abs(t.h - h).max() > 0.01 and seam(t) < MM
    J.move(t, j.id, at=(0, 0))
    assert np.abs(t.h - h).max() < 1e-6


# ---- it holds: the side driven on ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("drive", R.DRIVES)
@pytest.mark.parametrize("kind", J.KINDS)
def test_stop_lines_and_give_way_marks_lie_on_the_side_that_drives_in(kind, drive):
    t = ground(0)
    j = J.move(t, cross(t, "street", "street", 90, ka=dict(drive=drive), kb=dict(drive=drive)).id, kind=kind)
    m = J.mesh(t, j)
    c = m["co"][m["tris"][m["tri_mat"] == J.MAT_WHITE]].mean(1)[:, :2]
    ring = j.radius if kind == "roundabout" else 0.0
    for a in (0, 90, 180, 270):
        u = np.array(ray(a, 1.0))                                # out along the arm; driving in, the right hand is …
        right = c @ np.array([-u[1], u[0]])                      # … on the left looking out
        here = (c @ u > ring) & (np.abs(right) < 3.25)
        assert here.any()
        assert ((right[here] > 0) == (drive == "right")).all()


# ---- it holds: other things on the ground ------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", J.KINDS)
def test_under_a_pad_a_bump_a_building_and_over_the_edge(kind):
    t = ground(3)
    j = J.move(t, cross(t, "street", "road", 80, at=(70, 60), L=60).id, kind=kind)
    assert any("outside" in s for s in J.problems(t, j)) == (kind == "roundabout" or j.geo().core > 26)
    for st in (T.Bump(id="b"),
               T.Pad(id="pad", rect=(60.0, 50.0, 68.0, 58.0)),
               workshop_site.BuildingStamp(id="house", polys=(((72, 62), (84, 62), (84, 74), (72, 74)),), z=2.0)):
        t.add_stamp(st)
        assert seam(t) < MM
        assert not [f for f in ribbon_faults(t, j, poke=9.0) if "lie over" in f or "hidden" in f or "face down" in f]
    assert any("pad" in s for s in J.problems(t, j))
    assert rebuilt_off(t) < 1e-6


def test_the_ground_does_not_come_through_a_pavement_that_runs_out():
    """Where a street's pavement ends round the corner to a gravel track, it was drawn wider than the level ground there
    and lay on the bank (found by this file, settled)."""
    t = ground(4)
    j = cross(t, "track", "street", 90)
    assert ribbon_faults(t, j, poke=0.03) == []


# ---- it holds: long random sequences -------------------------------------------------------------------------------------------

def _step(rng, t, n):
    """One random thing a user may do, as a call (None: nothing to do it to)."""
    rds, js = R.roads(t), J.junctions(t)

    def near(p, d):
        return (p[0] + rng.uniform(-d, d), p[1] + rng.uniform(-d, d))

    op = rng.choice(["add", "add", "arm", "drag", "drag", "junction", "kind", "ring", "pin", "road kind", "width",
                     "remove", "insert", "delete", "join", "take off", "brush", "height"])
    if op == "add":
        c, a = near((0, 0), 35), rng.uniform(0, 180)
        u = ray(a, 88)
        pts = [(c[0] - u[0], c[1] - u[1]), near(c, 4), (c[0] + u[0], c[1] + u[1])]
        r = R.new(rng.choice(R.KIND_ORDER), pts, id=f"r{n}", drive=rng.choice(R.DRIVES))
        return lambda: R.add(t, r, cross=rng.random() < 0.9)
    if op in ("arm", "junction", "kind", "ring", "take off", "height"):
        if not js:
            return None
        j = rng.choice(js)
        call = {"arm": lambda: R.add(t, R.new(rng.choice(R.KIND_ORDER), [j.at, near(j.at, 90)], id=f"r{n}")),
                "junction": lambda: J.move(t, j.id, at=near(j.at, 15)),
                "kind": lambda: J.move(t, j.id, kind="roundabout" if j.kind == "crossing" else "crossing"),
                "ring": lambda: J.move(t, j.id, radius=rng.uniform(8, 30), ring=rng.uniform(4, 8)),
                "take off": lambda: J.remove(t, j.id), "height": lambda: J.move(t, j.id, follow=not j.follow)}
        return call[op]
    if op == "brush":
        p = near((0, 0), 60)

        def brush():
            t.dab("raise", p[0], p[1], 14.0, 0.8)
            R.fit_stale(t)
        return brush
    if not rds:
        return None
    r = rng.choice(rds)
    i = rng.randrange(len(r.points))
    call = {"drag": lambda: R.drag_point(t, r.id, i, near(r.points[i], 20), cross=True),
            "pin": lambda: R.pin(t, r.id, i, r.levels[0] + rng.uniform(-2, 2)),
            "road kind": lambda: R.move(t, r.id, **R.kind_settings(rng.choice(R.KIND_ORDER))),
            "width": lambda: R.move(t, r.id, width=rng.uniform(2.5, 12), kerb_h=rng.choice([0.0, 0.15]),
                                    walk=rng.uniform(0.8, 4)),
            "remove": lambda: R.remove(t, r.id),
            "insert": lambda: R.insert_point(t, r.id, i, near(r.points[i], 15), cross=True),
            "delete": lambda: R.delete_point(t, r.id, i),
            "join": lambda: R.join(t, r.id, rng.choice([0, -1]), rng.choice(rds).id)}
    return call[op]


@pytest.mark.parametrize("seed", range(4))
def test_long_random_sequences_keep_everything_together(seed):
    rng = random.Random(1000 + seed)
    t = ground(rng.choice([0, 5, 12]), seed=seed + 1)
    done = 0
    for n in range(26):
        call = _step(rng, t, n)
        if call is None:
            continue
        w = was(t)
        try:
            call()
            done += 1
        except T.TerrainError as e:
            assert len(str(e)) > 20
            assert unchanged(t, w), str(e)
            continue
        assert np.isfinite(t.h).all()
        for r in R.roads(t):
            assert r.nodes == J.nodes_of(t, r) and R.crossing(t, r) is None
        J.check(t)
        if all(j.follow for j in J.junctions(t)):
            assert seam(t) < MM
    assert done > 3
    assert rebuilt_off(t) < 1e-5


# ======================================================================================================================
# Faults found (each fails until it is settled)
# ======================================================================================================================

def test_a_point_can_be_deleted_from_a_road_that_ends_on_a_roundabout():
    """The road's stored junction still names the old point number: refused with a sentence about "8 numbers"."""
    t = ground(0)
    J.add(t, "roundabout", (0, 0))
    R.add(t, R.new("street", [(-80, 0), (-40, 5), (0, 0)], id="A"))
    R.delete_point(t, "A", 1)
    assert t.stamp("A").points == ((-80.0, 0.0), (0.0, 0.0)) and seam(t) < MM


def test_a_road_can_be_redrawn_off_its_crossing_with_fewer_points():
    t = ground(0)
    R.add(t, R.new("street", [(-80, 0), (-40, 0), (0, 0), (80, 0)], id="A"))
    R.add(t, R.new("road", [(0, -60), (0, 60)], id="B"), cross=True)
    R.move(t, "A", points=[(-80, 70), (80, 70)])
    assert J.junctions(t) == []


@pytest.mark.parametrize("ang, corner", [(40, 8.0), (60, 12.0), (75, 15.0)])
def test_a_larger_corner_radius_on_a_slanting_crossing(ang, corner):
    """Page: Corner radius. The kerbs stay standing in the drawn corner, or the asphalt hangs over the ground."""
    t = ground(0)
    j = J.move(t, cross(t, "street", "street", ang).id, corner=corner)
    g, m = j.geo(), J.mesh(t, j)
    a, b, c = (m["co"][m["tris"][m["tri_mat"] == 0][:, i], :2] for i in range(3))
    p = np.vstack([a * u + b * v + c * (1 - u - v) for u, v in ((.34, .33), (.1, .1), (.8, .1), (.1, .8), (.45, .45))])
    assert np.abs(t.height_fine(p[:, 0], p[:, 1]) - g.plane(p[:, 0], p[:, 1])).max() < 0.005


@pytest.mark.parametrize("r, d", [(17, 4), (17, 6), (18, 6)])
def test_a_street_that_bends_just_outside_a_roundabout(r, d):
    """A street may bend at 15 m without a warning; its splitter island then runs over the give-way blocks and into the
    ring, and the asphalt is drawn upside down."""
    t = ground(0)
    a = np.radians(np.arange(15, 91, 15))
    pts = [(0, 0), (d / 2, 0), (d, 0)] + [(d + r * math.sin(x), r - r * math.cos(x)) for x in a]
    pts += [(d + r, r + 20), (d + r, r + 45)]
    j = J.add(t, "roundabout", (0, 0))
    R.add(t, R.new("street", pts, id="A"))
    assert R.problems(t, t.stamp("A")) == []
    assert ribbon_faults(t, j) == []


def test_the_banks_follow_a_height_typed_for_a_roundabout():
    t = ground(0)
    R.add(t, R.new("street", [(-90, 0), (0, 0)], id="A"))
    j = J.add(t, "roundabout", (0, 0))
    J.move(t, j.id, z=4.0)
    assert j.reach > 2 * 4.0                                      # (a fill bank falls 1 : 2)
    assert steepest_round(t, j) < 0.8


def test_the_banks_follow_a_larger_roundabout():
    t = slope(0, 0.2)
    R.add(t, R.new("street", [(-90, 0), (0, 0), (90, 0)], id="A"))
    j = J.add(t, "roundabout", (0, 0))
    J.move(t, j.id, radius=40.0)
    u = slope(0, 0.2)
    R.add(u, R.new("street", [(-90, 0), (0, 0), (90, 0)], id="A"))
    k = J.add(u, "roundabout", (0, 0), radius=40.0)
    assert steepest_round(u, k) < 1.0
    assert steepest_round(t, j) < 1.0


def test_a_road_with_its_own_heights_gets_them_back():
    """Follow off = the heights are the user's. A crossing put on it, switched to and fro and taken away again leaves the
    road metres off, a little more at every switch."""
    t = ground(12, seed=3)
    R.add(t, R.new("road", [(-85, 0), (0, 0), (85, 0)], id="A"))
    R.pin(t, "A", 0, R.surface_z(t.stamp("A"), -85, 0))
    x = np.linspace(-80, 80, 81)
    before = [R.surface_z(t.stamp("A"), v, 0) for v in x]
    R.add(t, R.new("road", [(0, -85), (0, 85)], id="B"), cross=True)
    z = []
    for _ in range(3):
        J.move(t, J.junctions(t)[0].id, kind="roundabout")
        J.move(t, J.junctions(t)[0].id, kind="crossing")
        z.append(J.junctions(t)[0].z)
    drift = max(z) - min(z)
    R.remove(t, "B")
    off = max(abs(R.surface_z(t.stamp("A"), v, 0) - b) for v, b in zip(x, before))
    assert drift < 0.01 and off < 0.05, (z, off)


@pytest.mark.parametrize("x, z", [(-6, 1.0), (-20, 0.4)], ids=["on the crossing", "just past it"])
def test_a_height_pinned_beside_a_crossing_holds_or_is_answered_in_words(x, z):
    t = ground(0)
    R.add(t, R.new("road", [(-80, 0), (x, 0), (80, 0)], id="A"))
    R.add(t, R.new("road", [(0, -60), (0, 60)], id="B"), cross=True)
    try:
        R.pin(t, "A", 1, z)
    except T.TerrainError:
        return
    A = t.stamp("A")
    held = abs(R.surface_z(A, x, 0) - z) < 0.01
    said = [s for s in R.problems(t, A) if "steeper" not in s]
    assert held or said, R.surface_z(A, x, 0)


def test_a_road_drawn_over_a_roundabouts_kerb_is_refused_or_said():
    """17 m from the middle of a 28 m roundabout: the street's carriageway lies over the ring's edge."""
    t = ground(0)
    j = J.add(t, "roundabout", (0, 0))
    try:
        R.add(t, R.new("street", [(-80, 17), (80, 17)], id="C"))
    except T.TerrainError:
        return
    assert R.problems(t, t.stamp("C")) or J.problems(t, j)


def test_a_roundabouts_banks_do_not_bury_the_road_beside_it():
    """Two streets 24 m apart in 12 m hills, both fine; a roundabout on one puts 0.6 m of bank on the other."""
    t = ground(12, seed=1, scale=50)
    R.add(t, R.new("street", [(-90, 0), (90, 0)], id="A"))
    R.add(t, R.new("street", [(-90, 24), (90, 24)], id="C"))
    C = t.stamp("C")
    s = np.repeat(np.arange(2.0, C.line().length - 2, 0.5), 3)
    o = np.tile([-3.0, 0.0, 3.0], len(s) // 3)
    P = C.place(s, o)

    def off():
        return float(np.abs(t.height_fine(P[:, 0], P[:, 1]) - C.section(s, o)).max())
    assert off() < MM
    j = J.add(t, "roundabout", (0, 0))
    assert off() < MM or R.problems(t, C) or J.problems(t, j), off()


def test_a_road_removed_and_restored_is_the_same_ground():
    """``restore`` puts a road that was gone at the end of the list: where two roads' banks meet, the ground differs."""
    t = ground(8)
    R.add(t, R.new("street", [(-60, 0), (60, 0)], id="A"))
    R.add(t, R.new("road", [(-60, 14), (60, 14)], id="B"))
    s, h = R.state(t), t.h.copy()
    R.remove(t, "A")
    R.restore(t, s)
    assert np.abs(t.h - h).max() < 1e-6


def test_a_crossing_on_a_point_clicked_twice():
    """A point clicked twice on one spot is allowed (ROADS-API 1); a road across it is refused: "'A' and 'A' leave the
    crossing only 0 degrees apart"."""
    t = ground(0)
    R.add(t, R.new("street", [(-60, 0), (0, 0), (0, 0), (60, 0)], id="A"))
    R.add(t, R.new("road", [(1, -60), (1, 60)], id="B"), cross=True)
    assert len(J.junctions(t)) == 1


def test_a_road_drawn_to_a_road_is_the_same_as_one_drawn_from_it():
    got = []
    for pts in ([(0, 0), (0, 60)], [(0, 60), (0, 0)]):
        t = ground(0)
        R.add(t, R.new("street", [(-80, 0), (0, 0), (80, 0)], id="A"))
        R.add(t, R.new("street", pts, id="B"), cross=True)
        got.append(len(J.junctions(t)))
    assert got[0] == got[1]


def test_unpin_with_no_point_is_a_sentence_or_nothing():
    t = ground(0)
    R.add(t, R.new("street", [(-80, 0), (80, 0)], id="A"))
    try:
        R.unpin(t, "A", None)
    except T.TerrainError:
        pass


@pytest.mark.parametrize("to", [(28.0, 0.0), (28.0, 1.0)], ids=["on the line", "a metre beside it"])
def test_a_roundabout_can_be_moved_along_its_road_past_the_next_point(to):
    """The road's point 30 m further on stays before it: "A road cannot turn straight back on itself", or a hairpin."""
    t = ground(0)
    R.add(t, R.new("street", [(-80, 0), (0, 0), (80, 0)], id="A"))
    j = J.add(t, "roundabout", (-30, 0))
    J.move(t, j.id, at=to)
    assert R.problems(t, t.stamp("A")) == []
