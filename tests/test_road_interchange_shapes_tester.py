"""Task 0629f: the independent tester's tests of the thirteen interchange shapes, written from the brief by someone who did
not write the code. Measured from what is drawn (``meshes()``: every face, straight up and down) and from the ground.

    OMP_NUM_THREADS=1 ~/venv/bin/python -m pytest -q tests/test_road_interchange_shapes_tester.py
"""

from __future__ import annotations

import functools
import json
import math
import time

import numpy as np
import pytest
import steady

from fresing_render.core import road_decks as D
from fresing_render.core import road_interchange as I
from fresing_render.core import road_junctions as J
from fresing_render.core import road_look as L
from fresing_render.core import roads as R
from fresing_render.core import terrain as T

FREE = {"road": {"GB": 5.3, "DE": 4.7, "FR": 4.85, "US": 4.9}, "rail": {}, "water": {}}      # m under a bridge, by country
ELSE = {"road": 5.5, "rail": 7.4, "water": 9.1}


# ---- measuring what is drawn -------------------------------------------------------------------------------------------

def triangles(m):
    F = m["faces"]
    return (m["co"][np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]], m["tris"]])],
            np.concatenate([m["mat"], m["mat"], m["tri_mat"]]))


class Faces:
    """Triangles that lie more or less flat: ``at(X)`` = (which point, its height) for every one straight over or under it."""
    CELL = 8.0

    def __init__(self, P):
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        size = np.linalg.norm(n, axis=1)
        self.P = P = P[(np.abs(n[:, 2]) > 0.7 * size) & (size > 1e-7)]
        a, b = (np.floor(f(P[:, :, :2], 1) / self.CELL).astype(int) for f in (np.min, np.max))
        w = b - a + 1
        i, j = self._each(w[:, 0] * w[:, 1])
        key = (a[i, 0] + j % w[i, 0]) * 100003 + a[i, 1] + j // w[i, 0]
        o = np.argsort(key, kind="stable")
        self.key, self.i = key[o], i[o]

    @staticmethod
    def _each(n):
        i = np.repeat(np.arange(len(n)), n)
        return i, np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)

    def at(self, X):
        c = np.floor(X[:, :2] / self.CELL).astype(int)
        k = c[:, 0] * 100003 + c[:, 1]
        a, b = np.searchsorted(self.key, k, "left"), np.searchsorted(self.key, k, "right")
        out = [(np.zeros(0, int), np.zeros(0))]
        for part in np.array_split(np.arange(len(X)), int((b - a).sum() // 4_000_000) + 1):
            p, j = self._each((b - a)[part])
            p = part[p]
            A, B, C = np.moveaxis(self.P[self.i[a[p] + j]], 1, 0)
            x, y = X[p, 0] - C[:, 0], X[p, 1] - C[:, 1]
            u0, v0, u1, v1 = A[:, 0] - C[:, 0], A[:, 1] - C[:, 1], B[:, 0] - C[:, 0], B[:, 1] - C[:, 1]
            det = u0 * v1 - u1 * v0
            u, v = (x * v1 - u1 * y) / det, (u0 * y - x * v0) / det
            m = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
            out.append((p[m], (u * A[:, 2] + v * B[:, 2] + (1 - u - v) * C[:, 2])[m]))
        return tuple(np.concatenate(q) for q in zip(*out))


def spread(P, dens=0.6):
    """Points all over the triangles, about ``dens`` a square metre."""
    rng = np.random.default_rng(1)
    area = 0.5 * np.abs(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, 2])
    i = np.repeat(np.arange(len(P)), np.maximum(rng.poisson(area * dens), area > 0.05))
    u, v = rng.random((2, len(i)))
    u, v = np.where(u + v > 1, 1 - u, u)[:, None], np.where(u + v > 1, 1 - v, v)[:, None]
    return P[i, 0] + u * (P[i, 1] - P[i, 0]) + v * (P[i, 2] - P[i, 0])


def edges(P, step):
    """Points along every edge of the triangles."""
    A, B = np.concatenate([P[:, 0], P[:, 1], P[:, 2]]), np.concatenate([P[:, 1], P[:, 2], P[:, 0]])
    n = np.minimum(np.ceil(np.linalg.norm(B - A, axis=1) / step).astype(int), 40) + 1
    i, j = Faces._each(n)
    return np.unique(np.round(A[i] + (B - A)[i] * (j / (n[i] - 1.0).clip(1))[:, None], 3), axis=0)


class Drawn:
    def __init__(self, iv):
        self.iv = iv
        ribbon, bridges = iv.meshes()
        P, mat = triangles(ribbon)
        self.road = Faces(P[np.isin(mat, (R.MAT_ASPHALT, D.MAT_WHITE))])
        self.steel, self.stone = P[mat == L.MAT_PAINT], P[:0]
        if bridges is not None:
            Q, mat = triangles(bridges)
            self.steel, self.stone = np.concatenate([self.steel, Q[mat == L.MAT_PAINT]]), Q[mat == D.MAT_CONCRETE]
        self.X = spread(self.road.P)
        self.stones = edges(self.stone, 0.5) if len(self.stone) else self.X[:0]

    def over(self, X, lo, hi):
        """[(m over a road, x, y)] of the points of X that are lo … hi over one, the lowest first."""
        p, z = self.road.at(X)
        h = X[p, 2] - z
        m = (h > lo) & (h < hi)
        i = np.argsort(h[m])
        return np.column_stack([h[m][i], X[p[m]][i, :2]]).round(2).tolist()

    def need(self):
        """m that must be free: the country's, or less where ``problems`` says how much there is."""
        said = any("free under its bridges" in w for w in I.problems(TINY, self.iv))
        rule = FREE[self.iv.below].get(self.iv.country, ELSE[self.iv.below])
        return min(rule, self.iv.layout().free) if said else rule


TINY = T.Terrain.new(40, 40, 1.0)


@functools.lru_cache(maxsize=None)
def drawn(form, **kw):
    iv = I.Interchange(form=form, **kw)
    iv.check()
    return Drawn(iv)


PLAIN = [(f, {}) for f in I.SHAPES]
MORE = [("cloverleaf", {"angle": 50.0}), ("cloverleaf", {"angle": 140.0, "drive": "left", "country": "GB"}),
        ("cloverleaf", {"angle": 60.0, "lanes": 3, "lanes2": 4}), ("flyovers", {"angle": 80.0}),
        ("flyovers", {"below": "water", "lanes": 4, "lanes2": 3}), ("half_beside", {"angle": 60.0}),
        ("half_across", {"angle": 130.0}), ("half_across", {"angle": 60.0, "top": "motorway"}),
        ("stack", {"angle": 60.0, "level": "half"}), ("turbine", {"angle": 100.0, "below": "rail"}),
        ("lights", {"size": 0.75}), ("flyovers", {"angle": 70.0}), ("flyovers", {"lanes": 4, "lanes2": 4}), ("diamond", {"angle": 60.0, "width2": 20.0, "level": "down"}),
        ("round", {"angle": 60.0, "drive": "left", "country": "GB"}), ("y", {"angle": 50.0, "up": 5.9}),
        ("one_side", {"angle": 120.0, "drive": "left", "lanes": 4}), ("trumpet", {"up": 14.0, "size": 2.5})]
every = pytest.mark.parametrize("form,kw", PLAIN + MORE,
                                ids=[f + "".join(f"-{v}" for v in k.values()) for f, k in PLAIN + MORE])


@every
def test_no_pier_and_no_wall_on_a_road(form, kw):
    """Concrete between 20 cm and 4 m over a road stands on it (a column goes all the way down)."""
    d = drawn(form, **kw)
    got = d.over(d.stones, 0.2, 4.0)
    assert len(got) == 0, f"{len(got)} points, the lowest (m over the road, x, y): {got[0]}"


@every
def test_no_rail_across_a_road(form, kw):
    """Steel – guard rails, railings, signs – stands beside the roads: none 20 cm to 4 m over one (9 points forgiven)."""
    d = drawn(form, **kw)
    got = d.over(edges(d.steel, 1.0), 0.2, 4.0)
    assert len(got) < 10, f"{len(got)} points, one in the middle (m over the road, x, y): {got[len(got) // 2]}"


def test_too_small_for_its_bridge_is_refused():
    for form, size in (("lights", 0.5), ("diamond", 0.55)):
        with pytest.raises(T.TerrainError, match="would (stand|lie) on the bridge"):
            I.Interchange(form=form, size=size).layout()


@every
def test_free_height_under_every_bridge(form, kw):
    """From every road up to the lowest concrete over it, crossbeams too: the country's number, or a sentence that says less."""
    d = drawn(form, **kw)
    got = d.over(d.stones, 4.0, d.need() - 0.05)
    assert not got, f"{d.need():.2f} m needed, {got[0][0]} m free at {got[0][1:]} ({len(got)} points)"


@every
def test_no_step_between_two_lanes(form, kw):
    """Two pavements side by side (another one half a metre further) lie at one height: no step of 12 cm to 2.6 m."""
    d = drawn(form, **kw)
    p, z = d.road.at(d.X + [0.0, 0.5, 0.0])
    h = np.full(len(d.X), np.inf)
    np.minimum.at(h, p, np.abs(z - d.X[p, 2]))
    m = (h > 0.12) & (h < 2.6)
    assert m.sum() < 5, f"{m.sum()} points, up to {h[m].max():.2f} m, at {d.X[m][h[m].argmax()].round(1).tolist()}"


@pytest.mark.parametrize("form,kw", PLAIN + [("stack", {"angle": 60.0}), ("y", {"up": 14.0}), ("half_beside", {"size": 0.5})])
def test_no_slip_road_is_too_steep(form, kw):
    """Read off the drawn surface over 10 m along every slip road, on a plane that slopes 2 % itself: 6 % – or a sentence."""
    iv = I.Interchange(form=form, gx=0.014, gy=-0.014, **kw)
    iv.check()
    P, mat = triangles(iv.meshes()[0])
    road = Faces(P[np.isin(mat, (R.MAT_ASPHALT, D.MAT_WHITE))])
    worst = (0.0, "")
    for s in iv.layout().slips:
        q = np.arange(s.span[0] + 0.3, s.span[1] - 0.3, 2.0)
        P = s.place(q, 0.5 * (s.of("left", q) - s.of("right", q)))
        want = iv.plane(P[:, 0], P[:, 1]) + s.of("h", q)
        p, z = road.at(P)
        o = np.argsort(-np.abs(z - want[p]))                    # (of several roads over one place: its own, the last written)
        h = np.full(len(q), np.nan)
        h[p[o]] = z[o]
        seen = np.isfinite(h)
        assert np.abs(h - want)[seen].max() < 0.05 and seen.mean() > 0.6
        way = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        g = np.abs(h[5:] - h[:-5]) / (way[5:] - way[:-5])
        worst = max(worst, (float(np.nanmax(g)), s.name))
    assert worst[0] < 0.0605 or any("slip road climbs" in w for w in I.problems(TINY, iv)), worst


# ---- on the ground -----------------------------------------------------------------------------------------------------

def site(w, d=None, ground=None, step=2.0):
    t = T.Terrain.new(w, d or w, step)
    if ground is not None:
        n, m = t.h.shape
        X, Y = np.meshgrid((np.arange(m) - (m - 1) / 2) * step, (np.arange(n) - (n - 1) / 2) * step)
        t.base[:] = ground(X, Y)
        t.refresh_all()
    return t


def was(t):
    return R.state(t), list(R.state(t)), t.h.copy(), t.shares.copy()


def attempt(t, call):
    """Do it: None, or the words of a refusal that left ground and roads bit for bit. Any other exception fails the test."""
    w = was(t)
    try:
        call()
    except T.TerrainError as e:
        assert R.state(t) == w[0] and list(R.state(t)) == w[1] and np.array_equal(t.h, w[2]) and np.array_equal(t.shares, w[3]), \
            f"refused ('{e}'), but something changed"
        assert len(str(e)) > 25 and (str(e)[0].isupper() or str(e)[0] == "'"), str(e)
        return str(e)
    return None


def crossing(angle=90.0, kind="motorway", top="second", half=1100.0, w=2240, ground=None, more=()):
    """A motorway 'A1' along x and a road 'B' across it at ``angle``, one on a bridge over the other."""
    t = site(w, ground=ground)
    c, s = round(math.cos(math.radians(angle)), 9), round(math.sin(math.radians(angle)), 9)
    a = R.new("motorway", [(-half, 0), (half, 0)], id="A1", over=() if top == "second" else ("B",))
    b = R.new(kind, [(-half * c, -half * s), *more, (half * c, half * s)], id="B", over=("A1",) if top == "second" else ())
    for r in (a, b) if top == "second" else (b, a):
        R.add(t, r)
    return t


def ground_faults(t, iv):
    """[(what, how many points, m, x, y)]: ground over a road, in a bridge's deck, or missing under a road on no bridge."""
    d, out = Drawn(iv), []
    X, z = d.X, d.X[:, 2]
    v = t.height_fine(X[:, 0], X[:, 1]) - z
    bridge = np.zeros(len(X), bool)
    if len(d.stone):
        p, c = Faces(d.stone).at(X)
        bridge[p[(c > z[p] - 4.5) & (c < z[p] + 0.05)]] = True
    inner = np.zeros(len(X), bool)
    for s in iv.layout().mains + iv.layout().slips:
        n, sc, o, a = s.locate(X[:, 0], X[:, 1], s.wide)
        m = (np.abs(o) < s.edge(sc, o) - 0.3) & (a < 1e-6) & (np.abs(iv.plane(X[n, 0], X[n, 1]) + s.of("h", sc) - z[n]) < 0.1)
        for a0, b0, *_ in s.decks:
            inner[n[m & (sc > a0 + 2) & (sc < b0 - 2)]] = True
    for what, m in (("ground over a road", ~bridge & (v > 0.05)), ("nothing under a road", ~bridge & (v < -0.4)),
                    ("ground in a bridge", inner & (v > -1.0))):
        if m.sum() > 2:                                         # (one or two at a kerb: 0629e's roundabouts)
            i = np.nonzero(m)[0][np.abs(v[m]).argmax()]
            out.append((what, int(m.sum()), round(float(v[i]), 2), *X[i, :2].round(1).tolist()))
    return out


def seams(t, iv):
    """[words] where a road on an end does not meet the drawn interchange: 3 cm in height across its width, its direction."""
    out, face = [], Faces(triangles(iv.meshes()[0])[0])
    for r in R.roads(t):
        for k in (0, 1):
            if r.joins[k] != iv.id:
                continue
            o = np.array([-0.95, 0.0, 0.95]) * r.half
            s = np.full(3, 0.0 if k == 0 else r.line().length)
            P, z = r.place(s, o), r.section(s, o)
            far = r.place(np.array([1.0 if k == 0 else s[0] - 1.0]), np.zeros(1))[0] - P[1]
            into = np.array([P[2, 1] - P[0, 1], P[0, 0] - P[2, 0]]) / np.hypot(*(P[2] - P[0]))
            into = -into if into @ far > 0 else into
            p, h = face.at(P + 0.05 * into)
            off = [min(np.abs(h[p == i] - z[i]), default=9.0) for i in range(3)]
            way = iv.ports()[int(r.dirs[k][2])].out
            if max(off) > 0.03 or abs(into @ np.array(way) + 1) > 1e-5:
                out.append(f"{r.id} end {k}: {np.round(off, 3).tolist()} m, {into @ np.array(way):.4f}")
    return out


GROUND = {"6 % aslant": lambda X, Y: 0.0424 * (X + Y), "hills": lambda X, Y: 6 * np.sin(X / 130) * np.cos(Y / 170),
          "hollow": lambda X, Y: -15 * np.exp(-((X - 200) ** 2 + Y ** 2) / 200 ** 2)}


@pytest.mark.parametrize("form,ground", [("diamond", "6 % aslant"), ("half_beside", "hills"), ("y", "hollow"),
                                         ("round", "6 % aslant"),
                                         ("trumpet", "hills")])
def test_no_ground_on_a_road_and_none_in_a_bridge(form, ground):
    b = I.needs(form, 80, level="half")
    t = site(16 * math.ceil((2 * max(map(abs, b)) + 100) / 16), ground=GROUND[ground])
    iv = I.add(t, form, (0, 0), speed=80)
    assert ground_faults(t, iv) == []


@pytest.mark.parametrize("z", [-20.0, 60.0])
def test_piers_stand_on_the_ground_wherever_it_lies(z):
    """Flat ground at -20 m: the column goes from the road's level up to the deck, not from a fixed height over the deck."""
    t = site(1600, 800, ground=lambda X, Y: 0 * X + z)
    iv = I.add(t, "diamond", (0, 0), speed=80)
    P, mat = triangles(iv.meshes()[1])
    stone = P[mat == D.MAT_CONCRETE][:, :, 2]
    top = iv.z + iv.layout().up
    assert stone.max() < top + 0.5, f"concrete up to {stone.max():.1f} m, the bridge's road lies at {top:.1f} m"
    assert stone.min() < z < stone.max()


@pytest.mark.parametrize("form", ["stack", "trumpet"])
def test_level_ground_is_not_called_uneven(form):
    """``problems`` on flat ground: no "The ground is too uneven here … level the ground"."""
    b = I.needs(form, 80, level="half")
    t = site(16 * math.ceil((2 * max(map(abs, b)) + 100) / 16))
    iv = I.add(t, form, (0, 0), speed=80)
    assert not [w for w in I.problems(t, iv) if "uneven" in w]


# ---- on two roads that cross -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("angle,kind,top,form", [(60.0, "motorway", "motorway", "cloverleaf"),
                                                (105.0, "road", "second", "half_across")])
def test_put_on_two_roads_and_taken_off_again(angle, kind, top, form):
    """Their angle and which one is on top are taken over, the seams are smooth, and afterwards all is as it was."""
    t = crossing(angle, kind, top)
    w = was(t)
    fits = I.fits(t, (8, 5), speed=80)
    assert [d["why"] for d in fits if d["form"] == form] == [None]
    size = [d["long"] * d["wide"] for d in fits if d["why"] is None]
    assert size == sorted(size)
    iv = I.add(t, form, (8, 5), speed=80)
    assert abs(iv.angle - angle) < 0.01 and iv.top == top and math.dist(iv.at, (0, 0)) < 0.01
    assert len(R.roads(t)) == 4 and seams(t, iv) == []
    I.remove(t, iv.id)
    assert sorted(r.id for r in R.roads(t)) == ["A1", "B"]
    assert np.abs(t.h - w[2]).max() < 0.02


def test_a_curved_side_road_comes_back_as_it_was():
    """The side road swings 150 m to and fro; the diamond lies straight on it; taken off, the bends are there again."""
    t = site(2200)
    R.add(t, R.new("motorway", [(-1080, 0), (1080, 0)], id="A1"))
    R.add(t, R.new("road", [(-450, -1000), (-150, -500), (0, 0), (150, 500), (300, 1000)], id="B", over=("A1",)))
    old, h = t.stamp("B").line().xy.copy(), t.h.copy()
    iv = I.add(t, "diamond", (0, 0), speed=80)
    assert seams(t, iv) == []
    I.remove(t, iv.id)
    _s, o, *_ = t.stamp("B").locate(old[:, 0], old[:, 1], far=1e9)
    assert np.abs(o).max() < 0.1 and np.abs(t.h - h).max() < 0.1, \
        f"the road lies up to {np.abs(o).max():.1f} m beside its old place, the ground {np.abs(t.h - h).max():.1f} m off"


def test_the_ground_comes_back_where_a_road_passes_over_further_on():
    """A third road over 'B', 900 m from the interchange: after put on and taken off the ground is the same everywhere."""
    t = crossing(half=1080.0, w=2200)
    R.add(t, R.new("road", [(-300, 900), (300, 900)], id="C", over=("B",)))
    w = was(t)
    I.remove(t, I.add(t, "cloverleaf", (0, 0), speed=80).id)
    assert R.state(t) == w[0]
    d = np.abs(t.h - w[2])
    assert d.max() < 0.02, f"{d.max():.2f} m, {int((d > 0.02).sum())} points; the roads now in the order {list(R.state(t))}"


@pytest.mark.parametrize("what", ["roundabout", "crossing", "side road"])
def test_a_junction_far_out_on_the_side_road(what):
    """700 m from the motorway a roundabout, a crossing or a side road: what "What fits here" calls fitting can be put down."""
    t = crossing(kind="road", half=1080.0, w=2200)
    if what == "side road":
        R.add(t, R.new("road", [(0, 700), (300, 700)], id="S", joins=("B", "")))
    else:
        R.add(t, R.new("road", [(-300, 700), (300, 700)], id="C"), cross=True)
        if what == "roundabout":
            J.move(t, J.junctions(t)[0].id, kind="roundabout")
    assert next(d for d in I.fits(t, (0, 0), speed=80) if d["form"] == "lights")["why"] is None
    assert attempt(t, lambda: I.add(t, "lights", (0, 0), speed=80)) is None


# ---- two interchanges, change after change, speed ----------------------------------------------------------------------

def test_two_interchanges_close_together():
    """130 m of motorway between them: each change keeps the seams or is refused in words; the lanes change on both."""
    t = site(2960, 800)
    R.add(t, R.new("motorway", [(-1450, 0), (1450, 0)], id="A1"))
    a, b = (I.add(t, "lights", (x, 0), speed=80) for x in (-720, 720))
    for kw in ({"size": 1.1}, {"lanes": 4}, {"at": (690.0, 0.0)}, {"up": 10.0}, {"size": 2.5}, {"speed": 120}, {"turn": 2.0},
               {"form": "round"}, {"form": "cloverleaf"}):
        attempt(t, lambda kw=kw: I.move(t, b.id, **kw))
        a, b = t.stamp(a.id), t.stamp(b.id)
        assert seams(t, a) + seams(t, b) == [], kw
        assert a.lanes == b.lanes and all(r.lanes == 2 * a.lanes for r in R.roads(t)), kw


def test_a_refused_shape_is_explained_with_what_the_user_sees():
    """A diamond at 40 degrees, a 20 m wide side road, "One road goes down": words about the interchange, not its inside."""
    t = site(1600)
    why = attempt(t, lambda: I.add(t, "diamond", (0, 0), speed=80, angle=40.0, width2=20.0, level="down"))
    assert why is None or ("diamond" in why.lower() and "draw it further" not in why), why


def test_too_near_is_said_as_it_is():
    """A second interchange that would lie on the first: the words are about the two – nobody pinned a height."""
    t = site(2960, 800)
    R.add(t, R.new("motorway", [(-1450, 0), (1450, 0)], id="A1"))
    I.add(t, "lights", (-600, 0), speed=80)
    why = attempt(t, lambda: I.add(t, "lights", (600, 0), speed=80))
    assert why and "Interchange 1" in why and "pinned" not in why, why


@pytest.mark.parametrize("kind,seed", [("motorway", 4), ("road", 11)])
def test_change_after_change(kind, seed):
    """Ten changes of any setting, roads on all ends: words or smooth seams; saved and read back the same to the bit."""
    rng = np.random.default_rng(seed)
    t = crossing(75.0, kind, ground=GROUND["hills"])
    I.add(t, "cloverleaf" if kind == "motorway" else "diamond", (0, 0), speed=80, id="X")
    some = {"form": list(I.SHAPES), "size": [0.5, 0.8, 1.0, 1.2, 2.5], "angle": [30.0, 60.0, 75.0, 120.0, 150.0],
            "lanes": [2, 3, 4], "lanes2": [2, 3, 4], "width2": [5.0, 12.0, 20.0], "top": list(I.TOPS),
            "level": list(I.LEVELS), "speed": [80, 100],
            "below": ["road", "rail", "water"], "up": [0.0, 5.0, 5.9, 8.0, 14.0], "turn": [0.0, 3.0, 180.0], "z": [-3.0, 3.0],
            "at": [(0.0, 0.0), (20.0, 10.0), (-60.0, -40.0)], "drive": ["left", "right"], "country": ["GB", "DE", ""]}
    for k in rng.choice(list(some), 10):
        v = some[k][rng.integers(len(some[k]))]
        attempt(t, lambda k=k, v=v: I.move(t, "X", **{k: v}))
        assert seams(t, t.stamp("X")) == [], (k, v)
    meta, arrays = t.to_data()
    back = T.Terrain.from_data(json.loads(json.dumps(meta)), arrays)
    assert R.state(back) == R.state(t) and np.array_equal(back.h, t.h)
    assert attempt(t, lambda: I.remove(t, "X")) is None and I.interchanges(t) == []


@pytest.mark.parametrize("form", ["turbine", "stack"])
def test_one_change_of_the_largest_shapes_takes_a_second(form):
    """The brief's number: at most 1 s in the core on the 4-core web machine (this thread's processor time on the yardstick, the
    best of three; numpy's helper threads have a test of their own below). A choice asked for the first time (another height: how large the bends must be is looked for) may take twice that."""
    b = I.needs(form, 80, level="half", up=8.0)
    t = site(16 * math.ceil((2.3 * max(map(abs, b)) + 100) / 16))
    iv, x = I.add(t, form, (0, 0), speed=80), iter((4.0, 8.0, 12.0))
    with steady.Clock(time.thread_time) as c:
        I.move(t, iv.id, up=8.0)
    first = c.scaled
    I.move(t, iv.id, up=0.0, size=1.1)
    moved = steady.scaled(*steady.best(lambda: I.move(t, iv.id, at=(next(x), 0.0)), clock=time.thread_time))
    y = iter((1.12, 1.14, 1.16))
    sized = steady.scaled(*steady.best(lambda: I.move(t, iv.id, size=next(y)), clock=time.thread_time))
    assert moved <= 1.0 and sized <= 1.15 and first <= 2.0, (moved, sized, first)


def test_one_change_works_the_layout_out_a_few_times_only(monkeypatch):
    """The work behind the second, counted: a new choice is looked for in a few drafts, a place or a size is one layout, and a
    slip road's bend is worked out once however often its place is asked."""
    from fresing_render.core import interchange_layout as Y
    from fresing_render.core import road_course as K
    made, init = [], Y.Layout.__init__
    monkeypatch.setattr(Y.Layout, "__init__", lambda self, iv, k=1.0, draft=False, deep=0.0: (made.append(draft), init(self, iv, k, draft, deep))[1])
    for kw in ({"angle": 90.0}, {"angle": 75.0}):            # (75 degrees: no room once it is larger)
        Y._RULE.clear()
        Y._FORKS.clear()
        K._end.cache_clear()
        made.clear()
        I.Interchange(form="turbine", speed=80, up=8.0, **kw).layout()
        assert 1 <= len(made) <= 10, (kw, made)
    got = K._end.cache_info()
    assert got.hits > got.misses, got
    made.clear()
    I.Interchange(form="turbine", speed=80, up=8.0, angle=75.0, size=1.1).layout()
    assert made == [False]


def test_a_layout_wakes_no_helper_threads():
    """One ``@`` over a few thousand rows or one ``linalg.inv`` wakes numpy's helper threads, and they spin on through all that
    follows: 2 s of work read 5 s of processor time, and four at once on four cores took 10 s on the clock instead of 1.5."""
    from fresing_render.core import interchange_layout as Y
    Y._RULE.clear()
    Y._FORKS.clear()
    Y._least.cache_clear()
    time.sleep(0.5)                                          # (whoever is awake from the test before goes to sleep)
    a, b = time.process_time(), time.thread_time()
    I.Interchange(form="turbine", speed=80, up=8.0, angle=88.0).layout()
    own = time.thread_time() - b
    assert time.process_time() - a - own < 0.25 * own


@pytest.mark.parametrize("n", [2, 3, 4, 9, 60, 200])
def test_the_matrix_solved_by_hand_is_the_inverse(n):
    from fresing_render.core import interchange_layout as Y
    A, w, H = Y._least(n)
    G = np.linalg.inv((A * w[:, None]).T @ A)
    assert np.abs(H - G).max() < 1e-8 * np.abs(G).max()
