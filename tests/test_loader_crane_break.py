"""An independent try at breaking the truck crane that lifts (task 0897b), by someone who did not write it: random yards and pinned cases, each looked at with
this file's own geometry – triangles of the drawn pieces against triangles, and the thing followed by its own eight corners. Nothing here asks the solver
whether it is right. The yards are the hardest few of a run of 1,000; faults that are still open are marked ``xfail(strict=True)``: the one who repairs one
takes its mark away."""
from __future__ import annotations

import functools
import math
import re
from collections import namedtuple
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils.bvhtree import BVHTree                                       # noqa: E402

import fresing_render                                                       # noqa: E402
from fresing_render.core import loader_crane_move as L                      # noqa: E402
from fresing_render.core import vehicles as V                               # noqa: E402
from fresing_render.core.vehicles import truck_frame as F                   # noqa: E402
from fresing_render.core.vehicles.cranes import _numbers as N               # noqa: E402
from fresing_render.core.vehicles.cranes import moving as M                 # noqa: E402

SIZES, PLACES, FPS, CELL = list(N.SIZES), ("behind_cab", "rear"), 25.0, .12
FACES = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
EDGES = np.array([(p, p | q) for q in (1, 2, 4) for p in range(8) if not p & q])
Box = namedtuple("Box", "name x y hx hy yaw low top")


def still_open(why):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=why)


# ------------------------------------------------------------------------------------------------ no endless films
class Numbers:
    """NumPy for the solver, with a stop: a step of more than 200,000 pictures (over two hours) is an endless one, and would take the machine's memory."""

    def __getattr__(self, name):
        return getattr(np, name)

    @staticmethod
    def linspace(a, b, n=50, *args, **kw):
        assert n < 200_000, f"an endless step: {n:,} pictures, {b / 3600:.0f} hours of film"
        return np.linspace(a, b, n, *args, **kw)


@pytest.fixture(autouse=True)
def _no_endless_films(monkeypatch):
    monkeypatch.setattr(L, "np", Numbers())


# ------------------------------------------------------------------------------------------------ the yard
def corners(b, less=0.0):
    c, s = math.cos(b.yaw), math.sin(b.yaw)
    return np.array([(b.x + p * c - q * s, b.y + p * s + q * c, z) for p in (less - b.hx, b.hx - less) for q in (less - b.hy, b.hy - less) for z in (b.low + less, b.top - less)])


def tree(P, T):
    return BVHTree.FromPolygons(np.asarray(P).tolist(), np.asarray(T).tolist())


def beside(a, b, gap=0.0):
    """Whether two turned boxes stand free of each other, seen from above."""
    P, Q = corners(a)[:, :2], corners(b)[:, :2]
    for y in (a.yaw, a.yaw + math.pi / 2, b.yaw, b.yaw + math.pi / 2):
        d = (math.cos(y), math.sin(y))
        if (P @ d).max() + gap <= (Q @ d).min() or (Q @ d).max() + gap <= (P @ d).min():
            return True
    return False


def joined(ps):
    P, T, n = [], [], 0
    for p in ps:
        P.append(p.V)
        T.append(p.T + n)
        n += len(p.V)
    return np.concatenate(P), np.concatenate(T)


@functools.lru_cache(maxsize=None)
def rig(size, at):
    """A crane, its pieces as Normal draws them, and a plain truck round it: a cab, a bed."""
    sp = V.change(V.new("truck", design="truck_site"), axles="8x4" if size in ("l", "xl") else "4x2", body="flat", crane="loader", crane_at=at, crane_size=size, crane_pose="moving",
                  crane_legs="auto")
    v = F.FRAME.layout(sp).crane_v
    c = M.crane_of(v)
    parts = {b: joined(ps) for b, ps in M.bodies(v, "near")[0].items()}
    front, back, mid = -c.axis[0] + .15, -(c.S.room + c.axis[0]) - .05, -c.y_mid
    deck = Box("Truck", back - 3.0 if at == "behind_cab" else front + 3.0, mid, 3.0, 1.25, 0, .16, .29)
    truck = [deck, Box("Truck", front + (1.0 if at == "behind_cab" else 7.1), mid, 1.0, 1.25, 0, -.5, 1.9)]
    return SimpleNamespace(size=size, at=at, c=c, parts=parts, truck=truck, ground=-c.frame_z, still=joined(M.still(v.at("near", False)).parts))


def yard(r, boxes=()):
    """The map of heights as the app takes it: what lies under the middle of every cell, and the edges of what is thinner."""
    h = L.Heights.flat(r.ground, r.c.S.main + r.c.longest + 2.5, CELL)
    h.names, h.own = ["Truck"], "Truck"
    for b in (*r.truck, *boxes):
        put_down(h, b)
        P = corners(b)
        h.edges(P[EDGES[:, 0]], P[EDGES[:, 1]], b.name == "Truck")
    return h


def put_down(h, b):
    X, Y = np.meshgrid(h.x0 + (np.arange(h.z.shape[0]) + .5) * h.cell - b.x, h.y0 + (np.arange(h.z.shape[1]) + .5) * h.cell - b.y, indexing="ij")
    c, s = math.cos(b.yaw), math.sin(b.yaw)
    in_ = (np.abs(X * c + Y * s) <= b.hx) & (np.abs(Y * c - X * s) <= b.hy) & (b.top > h.z)
    if b.name not in h.names:
        h.names.append(b.name)
    h.z[in_], h.who[in_] = b.top, h.names.index(b.name)


def thing_of(b, kg=100.0, **own):
    return L.Thing(b.name, b.x, b.y, b.low, b.hx, b.hy, b.top - b.low, b.yaw, kg, **own)


def small(r, x, y, **own):
    return thing_of(Box("Box", x, y, .5, .4, 0.0, r.ground, r.ground + .8), 200.0, **own)


def moved(t, m):
    """(n, 8, 3): the thing's corners at every picture."""
    P = corners(Box("", t.x, t.y, t.hx, t.hy, t.yaw, t.z, t.top))
    return np.einsum("nij,kj->nki", m.load[:, :3, :3], P) + m.load[:, None, :3, 3]


def refused(r, h, t, to, way=L.Way(), start=None) -> str:
    try:
        L.lift(r.c, h, start or L.ready_row(r.c), t, to, way, FPS)
    except L.No as e:
        return str(e)
    return ""


# ------------------------------------------------------------------------------------------------ what goes through what
PINS = {frozenset(q.split()) for q in ("column main", "column lift_barrel", "lift_barrel lift_rod", "lift_rod main", "main lift_barrel", "main link", "main outer", "main fold_barrel",
                                       "fold_barrel fold_rod", "fold_rod link", "fold_rod lever", "lever link", "lever outer", "link outer", "shackle hook")}


def boom(b):
    return b == "outer" or b[:3] in ("ext", "ram")


def hang_together(p, q):
    if frozenset((p, q)) in PINS or boom(p) and boom(q) or "shackle" in (p, q) and (boom(p) or boom(q)):
        return True
    return p[:3] in ("leg", "foo") and q[:3] in ("leg", "foo") and p.split("_")[1][0] == q.split("_")[1][0]


def hits(r, st, rows, still=(), load=None, crane=True):
    """{(one, other): [pictures]} of all that passes through something. ``still``: boxes; ``load(i)``: the thing's corners."""
    P, out = M.poses(r.c, st), {}
    fixed = [(b.name, (Q := corners(b, .003)).min(0), Q.max(0), tree(Q, FACES)) for b in still]
    for i in rows:
        W = {b: (p @ P[b][i][:3, :3].T + P[b][i][:3, 3], T) for b, (p, T) in r.parts.items()}
        if load is not None:
            W["load"] = load(i), FACES
        ends = {b: (p.min(0), p.max(0)) for b, (p, _T) in W.items()}
        made = {}

        def of(b):
            if b not in made:
                made[b] = tree(*W[b])
            return made[b]
        for k, p in enumerate(W):
            lo, hi = ends[p]
            for name, a, b, t in fixed:
                if (lo <= b).all() and (a <= hi).all() and t.overlap(of(p)):
                    out.setdefault((p, name), []).append(i)
            if lo[2] < r.ground - .005:
                out.setdefault((p, "the ground"), []).append(i)
            for q in list(W)[k + 1:] if crane else ["load"] if load is not None and p != "load" else []:
                a, b = ends[q]
                if (lo <= b).all() and (a <= hi).all() and not hang_together(p, q) and of(p).overlap(of(q)):
                    out.setdefault((p, q), []).append(i)
    return out


# ------------------------------------------------------------------------------------------------ random yards
HARDEST = (3, 15, 21, 24, 28, 31, 37, 42, 58, 59, 71, 80, 91, 93, 98, 106, 115, 120, 121, 128, 136, 146)       # the solver before 0897b's repairs failed in every one
Try = namedtuple("Try", "seed r boxes thing to way start motion why")


def tries_of(seed) -> list:
    """One yard; in it one to three things lifted one after another, from where the last lift left the crane."""
    out = []
    R = np.random.default_rng(seed)
    r = rig(SIZES[seed % 5], PLACES[seed // 5 % 2])
    c, g, reach = r.c, r.ground, r.c.S.main + r.c.longest
    legs = [Box("", x, s * c.y_out - c.y_mid, .5 + c.foot, .6, 0, 0, 1) for s, x in ((-1, c.front), (1, 0.0))]
    taken = [*r.truck, Box("", 0, 0, .8 * c.k + .2, .8 * c.k + .2, 0, 0, 1)]
    deck = r.truck[0]

    def spot(hx, hy, bed=False, far=reach * .85):
        for _ in range(60):
            yaw, d = R.uniform(-3, 3), R.uniform(2.6 + c.k, far)
            phi = math.pi * (r.at == "behind_cab") + R.uniform(-1, 1) * (1.75 if r.at == "behind_cab" else 3.0)
            b = Box("", d * math.cos(phi), d * math.sin(phi), hx, hy, yaw, 0, 1)
            if bed:
                b = Box("", deck.x + R.uniform(-1, 1) * (deck.hx - 1.2), deck.y, hx, hy, 0.0, 0, 1)
            if all(beside(b, q, .10) for q in (*(taken[1:] if bed else taken), *legs)):
                return b
        return None
    boxes, things = [], []
    for i in range(R.integers(0, 5)):
        wall = R.random() < .4
        b = spot(*(R.uniform(1, 3), .15) if wall else R.uniform(.3, 1.2, 2), far=reach)
        if b is not None:
            boxes.append(b._replace(name=f"{'Wall' if wall else 'Crate'} {i}", low=g, top=g + R.uniform(.3, 3.0)))
            taken.append(boxes[-1])
    for i in range(R.integers(1, 4)):
        kind = R.integers(5)
        hx, hy, high = ((R.uniform(.2, .7), R.uniform(.2, .5), R.uniform(.3, 1.2)), (R.uniform(.6, 1.1), .12, .3), (.8, .6, .04), (.25, .25, R.uniform(1.6, 2.4)), (.05, .04, .06))[kind]
        bed = R.random() < .3
        a = spot(hx, hy, bed)
        if a is not None:
            low = deck.top if bed else g
            things.append(a._replace(name=f"Thing {i}", low=low, top=low + high))
            taken.append(things[-1])
    st = L.ready_row(c)
    for i, a in enumerate(things):
        bed = R.random() < .3
        b = spot(a.hx, a.hy, bed)
        if b is None:
            continue
        others = [*boxes, *(q for q in things if q is not a)]
        stiff = bool(R.random() < .15)
        t = thing_of(a, float(c.capacity(math.hypot(a.x, a.y))) * R.uniform(.02, .3), rig=float(R.choice([0, 0, .4, 1.0])), stiff=stiff, wide=.4 * stiff)
        to = L.Place(b.x, b.y, deck.top if bed else g, b.yaw)
        way = L.Way(float(R.choice([.5, 1, 1, 1, 2])), float(R.choice([0, 0, 0, 1.5])), str(R.choice(["AUTO", "LEFT", "RIGHT"])), str(R.choice(["CALM", "LIVELY", ""])))
        try:
            m, why = L.lift(c, yard(r, others), st, t, to, way, FPS), ""
        except L.No as e:
            m, why = None, str(e)
        out.append(Try(seed, r, others, t, to, way, st, m, why))
        if m is not None:
            st = m.last
            things[i] = b._replace(name=a.name, low=to.z, top=to.z + t.high)
            taken.append(things[i])
    return out


@functools.lru_cache(maxsize=None)
def tries() -> tuple:
    return tuple(t for s in HARDEST for t in tries_of(s))


@pytest.fixture
def lifts(_no_endless_films):
    got = [t for t in tries() if t.motion is not None]
    assert len(got) >= .4 * len(tries()), "most of the yards are refused"
    return got


def told(bad):
    return f"{len(bad)}, for example " + "; ".join(map(str, bad[:4]))


def through(t, step=9):
    m, W = t.motion, moved(t.thing, t.motion)
    mid = W.mean(1, keepdims=True)
    W = mid + (W - mid) * (1 - .006 / np.maximum(np.ptp(W, axis=1, keepdims=True), .012))          # 3 mm less all round: it may touch
    got = hits(t.r, m.st, range(0, len(m), step), t.boxes, lambda i: W[i], crane=False)
    truck = hits(t.r, m.st, range(m.marks["leaves"], m.marks["stands"], step), t.r.truck, lambda i: W[i], crane=False)
    return [(t.seed, k, v[0]) for k, v in {**got, **{k: v for k, v in truck.items() if k[0] == "load"}}.items()]


def misplaced(t):
    """The thing stays, goes and ends as asked, and its ring is in the hook all the way."""
    m, W, q, out = t.motion, moved(t.thing, t.motion), t.motion.marks, []
    if np.abs(W[:q["leaves"] + 1] - W[0]).max() > 1e-4 or np.abs(W[q["stands"]:] - W[-1]).max() > 1e-4:
        out.append("it moves without the crane")
    want = corners(Box("", t.to.x, t.to.y, t.thing.hx, t.thing.hy, t.to.yaw, t.to.z, t.to.z + t.thing.high))
    if np.abs(W[-1] - want).max() > .004:
        out.append(f"it ends {np.abs(W[-1] - want).max():.3f} m off")
    S, on = M.seats(t.r.c, m.st), slice(q["leaves"], q["stands"] + 1)
    ring = (m.load @ [t.thing.x, t.thing.y, t.thing.top + m.slings, 1.0])[:, :3]
    if np.linalg.norm(ring[on] - S[on], axis=1).max() > .01 or not (m.held[on] == 1).all():
        out.append("its ring is not in the hook")
    if np.hypot(*(S[q["there"]:q["tight"] + 1, :2] - (t.thing.x, t.thing.y)).T).max() > .03 or np.hypot(*(S[q["stands"]:q["slack"] + 1, :2] - (t.to.x, t.to.y)).T).max() > .03:
        out.append("the hook is not over it")
    lean = np.degrees(np.linalg.norm(m.st.lean, axis=1))
    if lean.max() > {"": 0, "CALM": 3.6, "LIVELY": 9}[t.way.swing] or max(lean[[0, -1, q["leaves"], q["stands"]]]) > .25:
        out.append(f"it swings {lean.max():.1f} degrees")
    return [(t.seed, w) for w in out]


def past_limits(t):
    c, st, out = t.r.c, t.motion.st, []
    if st.ext.min() < -.001 or (st.ext + c.shortest).max() > c.longest + .001:
        out.append("an extension")
    rel = st.b - st.a
    if rel.min() < min(c.low_rel, c.fold[1] - c.fold[0]) - .002 or rel.max() > c.high_rel + .002 or st.a.max() > N.steepest(c.S) + .002:
        out.append("a boom")
    P = M.poses(c, st)
    for barrel, rod in (("lift_barrel", "lift_rod"), ("fold_barrel", "fold_rod")):
        Q = np.linalg.inv(P[barrel]) @ P[rod]
        X, B = Q[:, 0, :3] @ t.r.parts[rod][0].T + Q[:, 0, 3:], t.r.parts[barrel][0][:, 0]
        if X.min() < B.min() - .003 or X.min(1).max() > B.max() - .01:
            out.append(rod)
    P, Q = (M.poses(c, s) for s in (t.start.row(-1), st.row(0)))
    if max(np.abs(P[b] - Q[b]).max() for b in P) > .02:
        out.append("not from where the last lift left it")
    return [(t.seed, w) for w in out]


def shaky(c, st, speed):
    """Where a boom's, the extensions' or the column's speed changes by almost half its largest from one picture to the next."""
    out = []
    for k, most in (("slew", math.radians(22)), ("a", math.radians(14)), ("b", math.radians(20)), ("ext", .7)):
        d = np.abs(np.diff(getattr(st, k), 2)) * FPS / (most * speed)
        if d.max() > .45:
            out.append((k, int(d.argmax()), f"{d.max():.0%} of its largest speed in one picture"))
    return out


def thrown(t):
    a = np.linalg.norm(np.diff(moved(t.thing, t.motion).mean(1), 2, axis=0), axis=1) * FPS ** 2
    return [] if a.max() < 4 * t.way.speed ** 2 + .3 else [(t.seed, f"{a.max():.1f} m/s² at speed {t.way.speed:g}", int(a.argmax()))]


def test_yards_nothing_passes_through_what_stands_there_or_the_load(lifts):
    bad = [q for t in lifts for q in through(t)]
    assert not bad, told(bad)


def test_yards_the_thing_hangs_in_the_hook_and_ends_where_asked(lifts):
    bad = [q for t in lifts for q in misplaced(t)]
    assert not bad, told(bad)


def test_yards_the_limits_are_kept(lifts):
    bad = [q for t in lifts for q in past_limits(t)]
    assert not bad, told(bad)


@pytest.mark.parametrize("seed", [16, 51, 66, 110])
def test_a_boom_does_not_jerk_where_the_room_is_small(seed):
    """Where no smoothed angle fits, ``follow`` keeps the answer's steps of a whole degree: the main boom stopped, went and turned back from picture to picture."""
    bad = [q for t in tries_of(seed) if t.motion is not None for q in shaky(t.r.c, t.motion.st, t.way.speed)]
    assert not bad, bad


def test_yards_no_boom_shakes_and_no_load_is_thrown(lifts):
    bad = [(t.seed, *q) for t in lifts for q in shaky(t.r.c, t.motion.st, t.way.speed)] + [q for t in lifts for q in thrown(t)]
    assert not bad, told(bad)


# ------------------------------------------------------------------------------------------------ refusals
def odd(why):
    """What is wrong with a sentence, or ""."""
    if not re.match(r"[A-Z][^{}\[\]]{15,}$", why) or re.search(r"\bnan\b|\binf\b|None", why):
        return "no sentence"
    pair = {"Too near": (r"hang ([\d.]+) m.*closer than ([\d.]+) m", -1), "Too far": (r"is ([\d.]+) m from.*reaches ([\d.]+) m", 1)}.get(why.split(":")[0])
    if pair:
        got = re.search(pair[0], why)
        if not got:
            return "no distances"
        a, b = map(float, got.groups())
        return "" if (a - b) * pair[1] > 0 else "its two numbers are the same"
    if why.startswith("Too heavy"):
        a, b = re.search(r"weighs about ([\d.,]+ k?[gt])\b.*lifts about ([\d.,]+ k?[gt])\b", why).groups()
        return "" if a != b else "its two numbers are the same"
    return ""


def test_yards_refusals_do_not_contradict_themselves(lifts):
    bad = [(t.seed, odd(t.why), t.why) for t in tries() if t.why and odd(t.why)]
    assert not bad, told(bad)


@still_open("names the first place on the way out of reach, not the thing's or the place's own distance")
@pytest.mark.parametrize("which", ["thing", "place"])
def test_too_far_says_how_far_it_is(which):
    """30 m away: the first place on the way that is out of reach is named, not the thing, and "park the truck 0.2 m nearer" does not help."""
    r = rig("m", "behind_cab")
    t, to = small(r, -3, 3), L.Place(-3, -3.4, r.ground)
    t, to = (small(r, -30, 3), to) if which == "thing" else (t, L.Place(-30, 3, r.ground))
    why = refused(r, yard(r), t, to)
    assert why.startswith("Too far")
    assert float(re.search(r"park the truck ([\d.]+) m nearer", why)[1]) > 15 and not odd(why), why


def test_too_heavy_by_a_little_names_two_weights():
    r = rig("m", "behind_cab")
    t = small(r, -4, 3)
    h, ok, no = yard(r), 100.0, 20000.0
    while no - ok > 5:                                                       # the least that is too heavy
        kg = (ok + no) / 2
        ok, no = (ok, kg) if "Too heavy" in refused(r, h, replace(t, kg=kg), L.Place(-4, 3.2, r.ground)) else (kg, no)
    why = refused(r, h, replace(t, kg=no), L.Place(-4, 3.2, r.ground))
    assert "Too heavy" in why and not odd(why), why


@still_open("a height of 30 m is refused as Too near")
def test_a_height_that_was_asked_for_is_named_when_it_is_the_reason():
    r = rig("m", "behind_cab")
    t, to = small(r, -3, 3), L.Place(-3, -3.4, r.ground)
    assert refused(r, yard(r), t, to) == ""
    why = refused(r, yard(r), t, to, L.Way(height=30.0))
    assert why and not why.startswith("Too near") and re.search(r"high|height", why), why


def test_too_large_is_only_said_of_something_large():
    r = rig("s", "behind_cab")
    t = L.Thing("Bolt", -4.53, -4.22, r.ground, .03, .10, .06, 0.0, 20.0, rig=2.0)
    why = refused(r, yard(r), t, L.Place(0.0, -3.47, r.ground), L.Way(height=3.0))
    assert "too large" not in why, why


def test_impossible_things_are_refused_in_words():
    r = rig("m", "behind_cab")
    g, there = r.ground, L.Place(-3, -3.4, r.ground)
    roof = Box("Roof", -4, 3, 1.5, 1.5, 0, g + 3, g + 3.1)
    assert "'Roof'" in refused(r, yard(r, [roof]), small(r, -4, 3), there)
    assert "column" in refused(r, yard(r), small(r, 0, 0), there)
    assert "column" in refused(r, yard(r), small(r, -4, 3), L.Place(0, 0, g))
    assert "the ground" in refused(r, yard(r), small(r, -4, 3), L.Place(-4, 3.5, g - .5))
    assert "cab" in refused(r, yard(r), small(r, 5, 0), there)
    assert "Too heavy" in refused(r, yard(r), thing_of(Box("Safe", -4, 3, .5, .5, 0, g, g + 1), 9000.0), there)
    assert "Already there" in refused(r, yard(r), small(r, -4, 3), L.Place(-4, 3, g))


def test_odd_but_possible_things_are_lifted():
    r = rig("m", "behind_cab")
    g = r.ground
    ring = [Box(f"Wall {i}", -4 + 1.6 * x, 3.2 + 1.6 * y, .1 + 1.5 * abs(y), .1 + 1.5 * abs(x), 0, g, g + 2.5) for i, (x, y) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1)))]
    assert refused(r, yard(r, ring), small(r, -4, 3.2), L.Place(-3, -3.4, g)) == ""                     # walls all round
    nothing = L.Thing("Dot", -3, 3, g, 0.0, 0.0, 0.0)
    assert refused(r, yard(r), nothing, L.Place(-4, 3, g)) == ""
    assert refused(r, yard(r), small(r, -4, 3), L.Place(-4, 3, g, 1.5)) == ""                           # turned on the spot
    for fps in (2.0, 120.0):
        m = L.lift(r.c, yard(r), L.ready_row(r.c), small(r, -3, 3), L.Place(-3, -3.4, g), L.Way(), fps)
        assert all(np.isfinite(getattr(m.st, k)).all() for k in M.FIELDS) and 35 < len(m) / fps < 90


@pytest.mark.parametrize("size", SIZES)
def test_set_up_and_then_folded(size):
    """The two steps "Set up the crane" and "Fold the crane", nothing between: once 50 million pictures. The hook's end of the boom is free of the hook."""
    r = rig(size, "behind_cab")
    m = L.setup(r.c, yard(r))
    back = L.fold(r.c, yard(r), m.last)
    P, Q = M.poses(r.c, back.last), M.poses(r.c, L.ready_row(r.c))
    assert len(back) < 2000 and max(np.abs(P[b] - Q[b]).max() for b in P) < .004
    assert not shaky(r.c, m.st, 1) and not shaky(r.c, back.st, 1)


@still_open("set down as near as the crane gets, the empty hook has no way up again: Fold is refused, with nothing the user can do about it")
@pytest.mark.parametrize("size, near", [("xs", 1.6), ("s", 2.0), ("m", 2.0), ("l", 2.0), ("xl", 2.8)])
def test_after_a_lift_the_crane_can_fold(size, near):
    """A box put on the bed close behind the crane: the lift is done, so the crane has to come back from there, or the lift is what is refused."""
    r = rig(size, "behind_cab")
    h, deck = yard(r), r.truck[0]
    t = thing_of(Box("Box", -4.2, 3.2, .3, .3, 0, r.ground, r.ground + .5))
    to = L.Place(-near, deck.y, deck.top)
    try:
        m = L.lift(r.c, h, L.ready_row(r.c), t, to)
    except L.No:
        return
    put_down(h, Box("Box", to.x, to.y, .3, .3, 0, to.z, to.z + .5))
    try:
        assert L.is_folded(r.c, L.fold(r.c, h, m.last).last)
    except L.No as e:
        raise AssertionError(f"lifted, but: {e}") from None


# ------------------------------------------------------------------------------------------------ pinned hits
def test_a_leg_does_not_swing_through_what_was_set_down_beside_it():
    """A keg put down where a leg folds up again: refused, or the leg goes past it."""
    r = rig("l", "behind_cab")
    c, h = r.c, yard(r)
    t = thing_of(Box("Keg", -3.4, 1.4 + c.y_out - c.y_mid, .18, .18, 0, r.ground, r.ground + .95), 60.0)
    to = L.Place(.32 + .35 * c.foot, c.y_out - c.y_mid, r.ground)
    try:
        m = L.lift(c, h, L.ready_row(c), t, to)
        keg = Box("Keg", to.x, to.y, t.hx, t.hy, 0, to.z, to.z + t.high)
        put_down(h, keg)
        back = L.fold(c, h, m.last)
    except L.No:
        return                                                               # said in words: as good
    got = hits(r, back.st, range(0, len(back), 2), [keg], crane=False)
    assert not got, {k: v[0] for k, v in got.items()}


@pytest.mark.parametrize("swing, gap, speed", [("CALM", .05, 1.0), ("CALM", .05, 2.0), ("LIVELY", .10, 1.0), ("LIVELY", .15, 2.0)])
def test_a_load_does_not_swing_into_the_wall_beside_its_place(swing, gap, speed):
    r = rig("m", "behind_cab")
    g = r.ground
    wall = Box("Wall", -3, 4.5 + gap, 3, .1, 0, g, g + 2.5)
    t = small(r, -3, 2.4)
    m = L.lift(r.c, yard(r, [wall]), L.ready_row(r.c), t, L.Place(-3, 4, g), L.Way(speed=speed, swing=swing))
    W = moved(t, m)
    deep, low = W[:, :, 1].max(1) - (4.4 + gap), W[:, :, 2].min(1) < wall.top
    assert deep[low].max() < .003, f"{1000 * deep[low].max():.0f} mm into the wall"


def seen(r, high):
    """A truck's place with a fence of 10 cm beside it, between two rows of cells: the heights as the app reads them."""
    from fresing_render.blender import loader_crane as LC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        root = bpy.data.objects.new("Truck", None)
        fence = Box("Fence", -2.0, 3.48, 3.0, .05, 0, r.ground, r.ground + high)
        me = bpy.data.meshes.new("Fence")
        me.from_pydata((corners(fence) - [0, 0, r.ground]).tolist(), [], FACES.tolist())        # (the world's floor is at 0)
        for ob in (root, bpy.data.objects.new("Fence", me)):
            bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        W = np.eye(4)
        W[2, 3] = -r.ground
        return LC.places(bpy.context.scene, SimpleNamespace(crane=r.c, root=root), W, set(), LC._names), fence
    finally:
        fresing_render.unregister()


def test_a_fence_thinner_than_a_cell_is_seen():
    """A look down at the middle of each cell of 12 cm misses a fence of 10 cm between two rows of them: load and hook went through it."""
    r = rig("m", "behind_cab")
    h, fence = seen(r, 2.0)
    t = L.Thing("Pump", -1.5, 2.3, r.ground, .3, .3, .8, 0.0, 200.0)
    m = L.lift(r.c, h, L.ready_row(r.c), t, L.Place(-1.5, 4.8, r.ground))
    W = moved(t, m)
    got = hits(r, m.st, range(0, len(m), 3), [fence], lambda i: W[i], crane=False)
    assert not got, {k: v[0] for k, v in got.items()}


@still_open("what is thinner than a cell has no name: \"the boom cannot get over the ground\"")
def test_a_thin_wall_in_the_way_is_named():
    """The same with a rail of the truck itself."""
    r = rig("m", "behind_cab")
    h, _fence = seen(r, 3.0)
    why = refused(r, h, L.Thing("Pump", -1.5, 2.3, r.ground, .3, .3, .8, 0.0, 200.0), L.Place(-1.5, 4.8, r.ground))
    assert "'Fence'" in why, why


def test_a_leg_does_not_swing_down_through_the_thing_to_be_lifted():
    r = rig("l", "behind_cab")
    c = r.c
    t = thing_of(Box("Keg", .32 + .35 * c.foot, c.y_out - c.y_mid, .18, .18, 0, r.ground, r.ground + .95), 60.0)
    try:
        m = L.lift(c, yard(r), L.ready_row(c), t, L.Place(-3.4, 1.4 + c.y_out - c.y_mid, r.ground))
    except L.No:
        return                                                               # said in words: as good
    W = moved(t, m)
    got = {k: v for k, v in hits(r, m.st, range(0, m.marks["there"], 2), (), lambda i: W[i], crane=False).items() if k[1] == "load"}
    assert not got, {k: v[0] for k, v in got.items()}


# ------------------------------------------------------------------------------------------------ the crane against itself
def standing(c, rows):
    """States of a crane at work: (main boom, outer boom, share of the extensions, slewing, the hook's turn), degrees."""
    R = np.array(rows, float)
    st = L.still(L.ready_row(c), len(R) / FPS, FPS)
    st.a, st.b, st.ext, st.slew = np.radians(R[:, 0]), np.radians(R[:, 1]), R[:, 2] * (c.longest - c.shortest), np.radians(R[:, 3])
    st.yaw, st.legs, st.down = st.slew + np.radians(R[:, 4]), np.ones(len(R)), np.ones(len(R))
    return st


@pytest.mark.parametrize("size", [*SIZES[:-1], pytest.param("xl", marks=still_open("the XL's lift rod goes through its fold barrel, and through the column at a low boom"))])
def test_at_work_the_crane_does_not_go_through_itself(size):
    """At angles it works at, to the sides and over the bed."""
    r = rig(size, "behind_cab")
    top = math.degrees(r.c.up)
    rows = [(a, b, e, s, 40 * i) for i, (a, b, e, s) in enumerate((a, b, e, s) for a in (-10, 20, 45, 60) for b in (-60, -25, 5, top) for e in (.1, .7) for s in (110, 180, 250)
                                                                  if math.degrees(r.c.low_rel) < b - a < math.degrees(r.c.high_rel))]
    st = standing(r.c, rows)
    got = {k: v for k, v in hits(r, st, range(len(st))).items() if "the ground" not in k and not any(b[:3] in ("leg", "foo") for b in k)}
    assert not got, {k: f"{len(v)} of {len(rows)}, first at {rows[v[0]][:4]}" for k, v in got.items()}


@pytest.mark.parametrize("size", ["xl", *(pytest.param(z, marks=still_open("the lift cylinder's lower end goes through the oil tank over the bed")) for z in SIZES[:-1])])
def test_the_lift_cylinder_goes_past_the_oil_tank(size):
    """The tank stands still beside the column; the cylinder that lifts the main boom turns with it."""
    r = rig(size, "behind_cab")
    rows = [(a, a - 40, .3, s, 0) for a in (0, 30, 60) for s in range(90, 271, 15)]
    st = standing(r.c, rows)
    P, tank = M.poses(r.c, st)["lift_barrel"], tree(r.still[0] - [*r.c.axis[:2], 0.0], r.still[1])
    p, T = r.parts["lift_barrel"]
    got = [q[:4:3] for q, W in zip(rows, P) if tank.overlap(tree(p @ W[:3, :3].T + W[:3, 3], T))]
    assert not got, f"{len(got)} of {len(rows)} (main boom, slewed): {got[:12]}"


@still_open("Heights.copy shares its thin arrays")
def test_a_copy_of_the_heights_is_its_own():
    """``Heights.copy`` hands out the same ``thin`` arrays: an edge drawn into the copy stands in the first map too."""
    h = yard(rig("m", "behind_cab"))
    q = h.copy()
    q.edges(np.array([[-6.0, 5.0, 3.0]]), np.array([[-3.0, 5.0, 3.0]]), True)
    assert h.wider(0).max() < 2.5
