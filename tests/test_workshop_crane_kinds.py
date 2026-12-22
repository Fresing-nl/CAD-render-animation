"""Task 0626a: the shapes and the rig of jib and gantry cranes (``core/workshop_crane_kinds.py``) – 200 random cranes of
every kind: what cannot be made is said and fitted, closed solids inside the triangle budget, joints right at both limits,
the hook where ``hook_point`` says, everything inside the envelope and the zones; and no part through another over the
whole travel. The overhead crane of 0617 stays as it was.
"""

import functools
import json
import math
import os
import random

import numpy as np
import pytest

pytest.importorskip("bpy")                                       # (mathutils' BVH trees)
from mathutils.bvhtree import BVHTree  # noqa: E402

from fresing_render.core import workshop_crane as wc  # noqa: E402
from fresing_render.core import workshop_crane_kinds as wk  # noqa: E402

KINDS = wc.KINDS[1:]
FROZEN = os.path.join(os.path.dirname(__file__), "data", "workshop_crane_frozen.json")


# ---------------------------------------------------------------------------------------------------------- helpers

def choices(kind, r):
    """Random choices, also outside of what is made."""
    u = r.uniform

    def spread(a, b):
        return math.exp(u(math.log(a), math.log(b)))

    kw = dict(kind=kind, control=r.choice(("PENDANT", "RADIO")), hook_low=r.choice((0.0, 0.5, 1.0, u(0.0, 3.0))))
    if kind in wk.JIBS:
        m = 90.0 if kind == "JIB_WALL" else 360.0
        kw.update(capacity_t=spread(0.2, 6.0), reach=u(1.8, 10.5), height=u(1.8, 8.0 if r.random() < 0.8 else 12.5),
                  bracket_on=r.choice(("walls", "columns")), slew_from=-r.choice((m, u(0.0, m), 0.0, min(m, 180.0))),
                  slew_to=r.choice((m, u(0.0, m), 0.0, min(m, 180.0))))
        return kw
    kw.update(capacity_t=spread(0.9, 55.0), span=u(3.5, 36.0), length=u(1.0, 60.0), girders=r.choice((1, 2)),
              walkway=r.choice(("AUTO", "YES", "NO")), pendant_at=u(-1.0, 1.0), keep_free=r.choice((0.0, 3.0)))
    if kind == "GANTRY":
        kw.update(height=u(2.3, 15.0), travel=r.choice(("RAILS", "RAILS", "TYRES")),
                  cant_low=r.choice((0.0, 0.0, u(0.5, 10.0))), cant_high=r.choice((0.0, 0.0, u(0.5, 10.0))))
    else:
        kw.update(rail_z=u(2.3, 15.0), supports=r.choice(("HALL", "COLUMNS", "BRACKETS")), bracket_out=0.4)
    return kw


def cranes(kind, n, seed):
    r = random.Random(seed)
    return [wc.fitted(wc.Crane(**choices(kind, r))) for _ in range(n)]


@functools.lru_cache(maxsize=4)
def _parts(data):
    return wc.parts(wc.Crane.from_data(json.loads(data)))


def closed_volume(m):
    """(is the mesh closed, its volume); corners at one place are one corner."""
    _, inv = np.unique(np.round(m.v / 1e-6).astype(np.int64), axis=0, return_inverse=True)
    t = inv.reshape(-1)[m.t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    e = np.concatenate((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]))
    n = int(inv.max()) + 1
    tri = m.v[m.t]
    vol = float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0)
    return np.array_equal(np.sort(e[:, 0] * n + e[:, 1]), np.sort(e[:, 1] * n + e[:, 0])), vol


def points(pieces):
    """Every corner of these pieces in the crane's frame (a piece with a place of its own: put there)."""
    out = [np.zeros((0, 3))]
    for p in pieces:
        v = p.mesh.v
        out.append(v if p.at is None else v @ p.at[:3, :3].T + p.at[:3, 3])
    return np.concatenate(out)


def solid(pieces):
    """(corners, triangles) of the pieces as one mesh."""
    n, ts = 0, [np.zeros((0, 3), dtype=int)]
    for p in pieces:
        ts.append(p.mesh.t + n)
        n += len(p.mesh.v)
    return points(pieces), np.concatenate(ts)


def first(c, value):
    """The matrix of the first joint at this value."""
    s = wc.sizes(c)
    if c.kind in wk.JIBS:
        at = wc.T(s.axis, 0.0, 0.0)
        return at @ wc.R("z", math.degrees(value)) @ np.linalg.inv(at)
    return wc.T(value, 0.0, 0.0)


def second(c, value):
    return wc.T(value, 0.0, 0.0) if c.kind in wk.JIBS else wc.T(0.0, value, 0.0)


def moved(v, m):
    return v @ m[:3, :3].T + m[:3, 3]


def inside(v, z):
    """Which of these points are inside a zone."""
    o = np.asarray(z.outline)
    x, y = v[:, 0], v[:, 1]
    odd = np.zeros(len(v), dtype=bool)
    for (x0, y0), (x1, y1) in zip(o, np.roll(o, -1, axis=0)):
        if y0 != y1:
            odd ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return odd & (v[:, 2] >= z.z0 - 1e-6) & (v[:, 2] <= z.z1 + 1e-6)


# ------------------------------------------------------------------------------------------------------- the choices

def test_every_kind_starts_with_a_crane_that_can_be_made():
    for kind in KINDS:
        c = wk.start(kind)
        assert wc.problems(c) == [] and c.kind == kind and c.name == wk.NAMES[kind]
        assert wc.fitted(c) == c
        d = json.loads(json.dumps(c.to_data()))
        assert wc.Crane.from_data(d) == c
        ps = wc.parts(c)
        assert {"runway", "bridge", "trolley", "hook", "rope"} <= set(ps) and set(ps) <= set(wc.GROUPS)
        assert wc.group_names(c)["bridge"] in ("Arm", "Gantry")
    assert wc.group_names(wc.Crane())["bridge"] == "Bridge"


@pytest.mark.parametrize("kind", KINDS)
def test_what_cannot_be_made_is_said_and_fitted(kind):
    """200 random choices: a crane is either made as asked for, or a plain sentence says why not and ``fitted`` gives one
    without problems."""
    r = random.Random(626)
    asked = 0
    for _ in range(200):
        c = wc.Crane(**choices(kind, r))
        f = wc.fitted(c)
        assert wc.problems(f) == [], (c, f, wc.problems(f))
        assert wc.fitted(f) == f, (c, f)
        said = wc.problems(c)
        asked += not said
        for text in said:
            assert text.endswith(".") and text[0].isupper() and "safe" not in text, text
        if not said:                                             # nothing to say = nothing changed
            for k in ("capacity_t", *wk._OWN[kind]):
                assert getattr(f, k) == getattr(c, k), (k, c, f)
    assert asked > 20
    nan = float("nan")
    for bad in (dict(capacity_t=nan, reach=nan, height=nan, span=nan, slew_from=nan, slew_to=nan, cant_low=nan, cant_high=nan,
                     hook_low=nan, length=nan, rail_z=nan), dict(reach="far", height=None, travel=3, cant_low=-1.0)):
        f = wc.fitted(wc.Crane(kind=kind, **bad))
        assert wc.problems(f) == [], (kind, bad, f)


def test_the_sentences_for_choices_outside():
    def said(**kw):
        return " ".join(wc.problems(wc.Crane(**kw)))
    assert "reach" in said(kind="JIB_PILLAR", reach=12.0, capacity_t=1.0)
    assert "capacity" in said(kind="JIB_PILLAR", capacity_t=10.0)
    assert "-90°" in said(kind="JIB_WALL", capacity_t=1.0, slew_from=-120.0, slew_to=90.0)
    assert "once round" in said(kind="JIB_PILLAR", capacity_t=1.0, slew_from=-300.0, slew_to=300.0)
    assert "span" in said(kind="GANTRY", span=40.0, capacity_t=5.0)
    assert "past the legs" in said(kind="GANTRY", span=12.0, capacity_t=5.0, height=6.0, cant_low=8.0)
    assert "rails or on tyres" in said(kind="GANTRY", travel="HOVER", height=6.0)


# --------------------------------------------------------------------------------------------- shapes, rig, envelope

@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("part", range(2))
def test_two_hundred_cranes_are_closed_solids_inside_the_budget(kind, part):
    for c in cranes(kind, 200, 1)[part::2]:
        ps = _parts(json.dumps(c.to_data()))
        s = wc.sizes(c)
        own = 0
        for g, pieces in ps.items():
            for p in pieces:
                assert all(x in wc.LOOKS or x in wc.FIXED for x in p.looks) and len(p.slots) == p.triangles > 0, p.name
                own += p.triangles if g != "runway" or kind in wk.JIBS else 0
                if g in ("trolley", "hook", "rope"):             # (0617's own shapes: its tests)
                    continue
                for m, k in zip(p._m, p._k):
                    assert np.isfinite(m.v).all(), (c, p.name)
                    shut, vol = closed_volume(m)
                    assert p.looks[k[0]] == "plate" or (shut and vol > 0.0), (c, p.name, shut, vol)
        assert 10_000 < own <= wc.BUDGET, (c, own)
        # --- the joints: limits the right way round, the hook where hook_point says, the rope plumb over it
        r = wc.rig(c)
        assert [j["key"] for j in r] == ["bridge", "trolley", "hoist"]
        (b0, b1), (t0, t1), (h0, h1) = (j["limits"] for j in r)
        assert b0 <= 0.0 <= b1 and t0 <= 0.0 < t1 and h0 == 0.0 and h1 >= 0.3 - 1e-9, (c, s.limits)
        rope = ps["rope"][0]
        v = rope.mesh.v
        x0, y0, z0 = wc.hook_point(c)
        assert np.abs(v[:, :2].mean(axis=0) - (x0, y0)).max() < 1e-6
        assert v[~rope.moves, 2] == pytest.approx(s.z_rope) and v[rope.moves, 2] == pytest.approx(s.z_rope - s.block_gap)
        for b, t, h in ((b0, t0, h1), (b1, t1, 0.0), (0.5 * (b0 + b1), 0.3 * t0 + 0.7 * t1, 0.5 * h1)):
            want = moved(moved(np.array([[x0, y0, z0 - h]]), second(c, t)), first(c, b))[0]
            assert np.abs(np.asarray(wc.hook_point(c, b, t, h)) - want).max() < 1e-6, (c, b, t, h)
            back = wc.hook_point(c, *wc.joint_values(c, want))
            assert np.abs(np.asarray(back) - want).max() < 1e-6, (c, b, t, h)
        assert wc.hook_point(c, 0.0, 0.0, h1)[2] == pytest.approx(c.hook_low, abs=1e-6)
        # --- everything, everywhere, inside the envelope and the zones, nothing under the floor
        e, zs = wc.envelope(c), wk.zones(c)
        places = [(points(ps["runway"]), None)] if "runway" in ps else []
        assert "runway" in ps or c.travel == "TYRES" or not c.runway, c
        for b in (b0, 0.4 * b0 + 0.6 * b1, b1):
            B = first(c, b)
            places.append((points(ps["bridge"] + ps.get("pendant", [])), B))
            for t in (t0, t1):
                M = B @ second(c, t)
                places += [(points(ps["trolley"] + ps["hook"]), M), (points(ps["hook"]), M @ wc.T(0.0, 0.0, -h1))]
        for i, (v, m) in enumerate(places):
            v = v if m is None else moved(v, m)
            assert v[:, 2].min() > -0.0005 and v[:, 2].max() <= e.z_top + 1e-6, (c, i)
            hit = np.zeros(len(v), dtype=bool)
            for z in zs:
                hit |= inside(v, z)
            assert hit.all(), (c, i, v[~hit].min(axis=0), v[~hit].max(axis=0))
            if m is None:
                continue
            assert v[:, 0].min() >= e.x0 - 1e-6 and v[:, 0].max() <= e.x1 + 1e-6, (c, i)
            if kind in wk.JIBS:
                assert np.hypot(v[:, 0] - s.axis, v[:, 1]).max() <= e.radius + 1e-6, (c, i)
            else:
                assert -v[:, 1].min() <= c.span / 2.0 + e.below + 1e-6, (c, i)
                assert v[:, 1].max() <= c.span / 2.0 + e.above + 1e-6, (c, i)


def test_the_wall_stays_whole():
    """Nothing of a wall jib is behind the wall's face, wherever its arm is."""
    for c in cranes("JIB_WALL", 40, 5):
        ps = wc.parts(c)
        assert points(ps["runway"])[:, 0].min() >= -1e-9
        v = points(ps["bridge"] + ps["trolley"] + ps["hook"] + ps.get("pendant", []))
        for b in np.radians(np.linspace(c.slew_from, c.slew_to, 7)):
            assert moved(v, first(c, b))[:, 0].min() > 0.02, (c, b)


# --------------------------------------------------------------------------------------- no part through another

class Body:
    """Pieces as one mesh, with a BVH tree for every place they were asked at."""

    def __init__(self, pieces):
        self.v, self.t = solid(pieces)

    def at(self, m):
        return BVHTree.FromPolygons((moved(self.v, m)).tolist(), self.t.tolist(), epsilon=0.0) if len(self.t) else None


def cuts(a, b):
    """How many triangle pairs of two trees cut each other (a wheel stands 0.4 mm over its rail: 0)."""
    return len(a.overlap(b)) if a is not None and b is not None else 0


def between_the_legs(c, t):
    """Whether the hook at this trolley value is clear of the legs' and sills' own width."""
    s = wc.sizes(c)
    r, half = wk._block_half(s), c.span / 2.0
    return abs(t) <= half - s.inner - r or abs(t) >= half + s.inner + r


def through(c, n=9):
    """[(what, where)]: the moving groups that cut another one, at places along the whole travel."""
    ps = wc.parts(c)
    s = wc.sizes(c)
    (b0, b1), (t0, t1), (_h0, h1) = (s.limits[k] for k in ("bridge", "trolley", "hoist"))
    one = np.eye(4)
    still = [("runway", Body(ps.get("runway", [])).at(one)), ("remote", Body(ps.get("remote", [])).at(one))]
    arm = Body(ps["bridge"] + ps.get("pendant", []))
    car, hook = Body(ps["trolley"]), Body(ps["hook"])
    a0, bad = arm.at(one), []
    jib = c.kind in wk.JIBS
    if cuts(hook.at(one), car.at(one)):
        bad.append(("hook in trolley",))
    for t in np.linspace(t0, t1, 5):
        T2 = second(c, t)
        if cuts(car.at(T2), a0):
            bad.append(("trolley in bridge", t))
        low = h1 if jib or between_the_legs(c, t) else max(0.0, min(h1, s.hook_high - wc.hook_clear(c)))
        for h in (0.0, low):
            if cuts(hook.at(T2 @ wc.T(0.0, 0.0, -h)), a0):
                bad.append(("hook in bridge", t, h))
    if wc.hook_clear(c):                                         # over the sill, from one end to the other
        up = wc.T(0.0, 0.0, -max(0.0, min(h1, s.hook_high - wc.hook_clear(c))))
        for t in np.linspace(t0, t1, 24):
            if cuts(hook.at(second(c, t) @ up), a0):
                bad.append(("hook over the sill", t))
    for b in np.linspace(b0, b1, n if jib else 3):
        B = first(c, b)
        moving = [("bridge", arm.at(B))]
        for t in (t0, t1):
            M = B @ second(c, t)
            moving += [("trolley", car.at(M))] + [("hook", hook.at(M @ wc.T(0.0, 0.0, -h))) for h in (0.0, 0.5 * h1, h1)]
        for what, tree in moving:
            for name, other in still:
                if cuts(tree, other):
                    bad.append((f"{what} in {name}", b))
    return bad


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("part", range(4))
def test_no_part_runs_through_another(kind, part):
    """200 random cranes of every kind (50 a piece): the arm or gantry, the trolley and the hook at both limits and
    between them, against the parts that stand still and against each other."""
    for c in cranes(kind, 200, 2)[part::4]:
        assert through(c) == [], c


# ----------------------------------------------------------------------------------------------- the overhead crane

def overhead():
    """What the overhead crane of 0617 is made of: triangles and bounds of every piece, joints, for 12 cranes."""
    out = {}
    for i, (span, q, g, kw) in enumerate((a, b, d, k) for a, b in ((6.0, 1.0), (15.0, 10.0), (28.0, 40.0)) for d in (1, 2)
                                         for k in (dict(), dict(supports="COLUMNS", control="RADIO"))):
        c = wc.fitted(wc.Crane(span=span, capacity_t=q, girders=g, **kw))
        out[str(i)] = {"data": c.to_data(), "joints": [[*j["origin"], *j["direction"], *j["limits"]] for j in wc.rig(c)],
                       "parts": {f"{k}/{p.name}": [p.triangles, *np.concatenate(p.bounds()).tolist()]
                                 for k, ps in wc.parts(c).items() for p in ps}}
    return out


def test_an_overhead_crane_stays_the_same():
    """The kinds came into the overhead crane's module: its choices, parts, triangles, bounds and joints are those the
    version before made (written with ``python tests/test_workshop_crane_kinds.py`` from the code before task 0626a)."""
    with open(FROZEN, encoding="utf-8") as fh:
        was = json.load(fh)
    now = overhead()
    assert set(was) == set(now)
    for k, w in was.items():
        n = now[k]
        assert {a: b for a, b in n["data"].items() if a in w["data"]} == w["data"]
        assert set(n["data"]) == set(w["data"])
        assert np.asarray(n["joints"]) == pytest.approx(np.asarray(w["joints"]), abs=1e-9)
        assert set(n["parts"]) == set(w["parts"])
        for name, row in w["parts"].items():
            assert n["parts"][name][0] == row[0], (k, name)
            assert n["parts"][name][1:] == pytest.approx(row[1:], abs=1e-6), (k, name)


if __name__ == "__main__":                                       # write the frozen overhead cranes again
    with open(FROZEN, "w", encoding="utf-8") as fh:
        json.dump(overhead(), fh, indent=0, sort_keys=True)
