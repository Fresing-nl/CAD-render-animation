"""Task 0831a: the shapes and the rig of the small workshop cranes (``core/workshop_crane_light.py``) and of the jibs' chain
hoist – 200 random cranes of every kind: what cannot be made is said and fitted, closed solids inside the triangle budget,
joints right at both limits, the chain plumb, the hook where ``hook_point`` says, everything inside the envelope and the
zones. (No part through another: ``test_workshop_crane_light_through.py``.)
"""

import json
import math
import random

import numpy as np
import pytest

from fresing_render.core import workshop_crane as wc
from fresing_render.core import workshop_crane_kinds as wk
from fresing_render.core import workshop_crane_light as wl
from test_workshop_crane_kinds import closed_volume, inside, moved, points

KINDS = wl.KINDS
JOINTS = {"LIGHT": ["bridge", "trolley", "hoist"], "MONORAIL": ["trolley", "hoist"],
          "GANTRY_CASTORS": ["side", "bridge", "trolley", "hoist"], "JIB_PILLAR": ["bridge", "trolley", "hoist"],
          "JIB_WALL": ["bridge", "trolley", "hoist"]}


# ---------------------------------------------------------------------------------------------------------- helpers

def choices(kind, r):
    """Random choices, also outside of what is made."""
    u = r.uniform

    def spread(a, b):
        return math.exp(u(math.log(a), math.log(b)))

    kw = dict(kind=kind, hoist=r.choice(("CHAIN", "CHAIN", "HAND")), hook_low=r.choice((0.0, 0.3, 1.0, u(0.0, 3.0))))
    if kind in wk.JIBS:
        m = 90.0 if kind == "JIB_WALL" else 360.0
        kw.update(capacity_t=spread(0.07, 1.0), reach=u(1.8, 10.5), height=u(1.8, 6.0), slew_from=-r.choice((m, u(0.0, m), 0.0)),
                  slew_to=r.choice((m, u(0.0, m), 0.0)), bracket_on=r.choice(("walls", "columns")))
        return kw
    kw.update(capacity_t=spread(0.06, 3.6), height=u(1.6, 4.0 if r.random() < 0.7 else 8.5), length=u(0.5, 14.0 if r.random() < 0.7
                                                                                                  else 40.0),
              supports=r.choice(("HALL", "COLUMNS")), hang=r.choice((0.25, u(0.0, 2.2))), bay=u(0.8, 6.5), aside=u(0.0, 3.0))
    if kind == "LIGHT":
        kw.update(span=u(1.0, 10.5), girders=r.choice((1, 2)))
    if kind == "GANTRY_CASTORS":
        kw.update(span=u(1.8, 8.5), capacity_t=spread(0.2, 2.2), height=u(1.7, 5.2))
    return kw


def cranes(kind, n, seed):
    r = random.Random(seed)
    return [wc.fitted(wc.Crane(**choices(kind, r))) for _ in range(n)]


def places(c, **values):
    """{group: its matrix} with the joints at these values, worked out from the rig alone."""
    m = {"": np.eye(4), "runway": np.eye(4), "bridge": np.eye(4)}
    for j in wc.rig(c):
        o, d, v = np.array(j["origin"]), np.array(j["direction"]), values.get(j["key"], 0.0)
        if j["kind"] == "ROTATE":
            step = wc.T(*o) @ wc.R("z", math.degrees(v)) @ wc.T(*-o)
        else:
            step = wc.T(*(d * v))
        m[j["moves"]] = m[j["on"]] @ step
    m["rope"] = m["trolley"]
    return m


def corners_of(values):
    """Joint values at every corner of their limits, and somewhere between."""
    keys = list(values)
    out = [{k: values[k][(i >> n) & 1] for n, k in enumerate(keys)} for i in range(2 ** len(keys))]
    return out + [{k: 0.4 * a + 0.6 * b for k, (a, b) in values.items()}]


def feeds(c):
    return {f.key: f for f in wc.sizes(c).feeds}


def cable_mesh(f, value):
    return wc.tube(wl.feed_points(f, value), f.r, wl.SIDES)


# ------------------------------------------------------------------------------------------------------- the choices

def test_every_kind_starts_with_a_crane_that_can_be_made():
    for kind in KINDS:
        c = wl.start(kind)
        assert wc.problems(c) == [] and c.kind == kind and c.name == wl.NAMES[kind] and wc.fitted(c) == c
        assert wc.Crane.from_data(json.loads(json.dumps(c.to_data()))) == c
        ps = wc.parts(c)
        assert {"bridge", "trolley", "hook", "rope"} <= set(ps) <= set(wc.GROUPS) and "runway" in wc.group_names(c)
    for kind in wk.JIBS:                                         # a new jib has a chain hoist up to 1 t
        assert wk.start(kind).hoist == "CHAIN" and wk.start(kind, capacity_t=2.0).hoist == "ROPE"
        assert wk.start(kind, capacity_t=0.08).capacity_t == 0.08
        assert wc.fitted(wc.Crane(kind=kind, capacity_t=0.1)).hoist == "CHAIN"            # (no rope hoist that small)
        assert wc.fitted(wc.Crane(kind=kind, capacity_t=0.5)).hoist == "ROPE"             # a crane made before: as it was


def test_only_these_cranes_keep_the_new_choices():
    for kind in ("BRIDGE", *wk.GANTRIES):
        d = wc.fitted(wc.Crane(kind=kind, hoist="CHAIN", hang=1.0, aside=2.0)).to_data()
        assert not set(d) & set(wc.LIGHT_FIELDS), kind
    assert "hoist" not in wc.fitted(wc.Crane(kind="JIB_PILLAR", capacity_t=1.0)).to_data()
    d = wk.start("JIB_PILLAR").to_data()
    assert d["hoist"] == "CHAIN" and "hang" not in d and "aside" not in d


@pytest.mark.parametrize("kind", KINDS + wk.JIBS)
def test_what_cannot_be_made_is_said_and_fitted(kind):
    r = random.Random(831)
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
            for k in ("capacity_t", "hoist", "height", "length", "hook_low"):
                assert kind in wk.JIBS and k == "length" or getattr(f, k) == getattr(c, k), (k, c, f)
    assert asked > 8
    nan = float("nan")
    for bad in ({k: nan for k in ("capacity_t", "span", "length", "height", "hook_low", "bay", "hang", "aside", "reach")},
                dict(height=None, hoist=3, hang="x", aside=[], bay=-1.0, girders=nan)):
        f = wc.fitted(wc.Crane(kind=kind, **bad))
        assert wc.problems(f) == [], (kind, bad, f)


def test_the_girder_goes_with_load_and_span():
    """The track grows with the load and the span; two girders where one is not made for it."""
    def size(q, span, girders=1):
        return wc.sizes(wl.start("LIGHT", capacity_t=q, span=span, girders=girders, height=4.0)).main
    assert size(0.08, 2.0).h < size(0.5, 4.0).h < size(1.0, 6.0).h
    assert wl.start("LIGHT", capacity_t=0.5, span=4.0).girders == 1
    assert wl.start("LIGHT", capacity_t=3.2, span=4.0).girders == 2
    assert wl.start("LIGHT", capacity_t=2.0, span=9.0).girders == 2 and size(2.0, 9.0).rib > 0.0
    for girders in (1, 2):                                       # the tables themselves: longer never for more load
        for i in range(6):
            far = [wl.reach(i, q, girders) for q in np.linspace(0.08, 3.2, 40)]
            assert far == sorted(far, reverse=True)


def test_under_a_ceiling():
    for kind in KINDS:
        c = wl.start(kind, height=2.2)
        h = wl.height_under(c, 3.4)
        assert wc.envelope(wl.start(kind, height=h)).z_top <= 3.4 + 1e-9
        assert wc.envelope(wl.start(kind, height=h)).z_top > 3.38


# --------------------------------------------------------------------------------------------- shapes, rig, envelope

@pytest.mark.parametrize("kind", KINDS + wk.JIBS)
@pytest.mark.parametrize("part", range(2))
def test_two_hundred_cranes_are_closed_solids_inside_the_budget(kind, part):
    for c in cranes(kind, 200, 1)[part::2]:
        ps = wc.parts(c)
        s = wc.sizes(c)
        for g, pieces in ps.items():
            for p in pieces:
                assert all(x in wc.LOOKS or x in wc.FIXED for x in p.looks) and len(p.slots) == p.triangles > 0, p.name
                for m, k in zip(p._m, p._k):
                    assert np.isfinite(m.v).all(), (c, p.name)
                    shut, vol = closed_volume(m)
                    assert p.looks[k[0]] == "plate" or (shut and vol > 0.0), (c, p.name, p.looks[k[0]], shut, vol)
        assert 2_000 < sum(p.triangles for pp in ps.values() for p in pp) <= wc.BUDGET, c
        # --- the joints: limits the right way round, the hook where hook_point says, the chain plumb over it
        r = wc.rig(c)
        assert [j["key"] for j in r] == JOINTS[kind]
        lim = {j["key"]: j["limits"] for j in r}
        for k, (a, b) in lim.items():
            assert a <= 0.0 <= b and (b > a or k == "bridge"), (c, k, a, b)
        assert lim["hoist"][0] == 0.0 and lim["hoist"][1] >= 0.3 - 1e-9
        chain = ps["rope"][0]
        assert chain.chain["falls"] == s.falls == (1 if c.capacity_t <= 1.0 else 2)
        v = chain.mesh.v
        x0, y0, z0 = wc.hook_point(c)
        assert np.abs(v[:, :2].mean(axis=0) - (x0, y0)).max() < 1e-6
        assert v[~chain.moves, 2] == pytest.approx(s.z_rope) and v[chain.moves, 2] == pytest.approx(s.z_rope - s.block_gap)
        # the hook's bowl is right under hook_point: its lowest solid point there
        hook = ps["hook"][0].mesh.v
        assert hook[:, 2].min() == pytest.approx(z0 - 0.9 * s.hook_a, abs=0.004 + 0.1 * s.hook_a)
        for at in corners_of(lim):
            want = moved(np.array([[x0, y0, z0]]), places(c, **at)["hook"])[0]
            assert np.abs(np.asarray(wc.hook_point(c, **at)) - want).max() < 1e-6, (c, at)
            extra = {"side": at["side"]} if "side" in at else {}
            back = wc.hook_point(c, *wc.joint_values(c, want, **extra), **extra)
            assert np.abs(np.asarray(back) - want).max() < 1e-6, (c, at)
        assert wc.hook_point(c, hoist=lim["hoist"][1])[2] == pytest.approx(c.hook_low, abs=1e-6)
        # --- everything, everywhere, inside the envelope and the zones, nothing under the floor
        e, zs = wc.envelope(c), wc.zones(c)
        lines = {f.key: f for f in s.feeds}
        for at in corners_of(lim):
            m = places(c, **at)
            for g, pieces in ps.items():
                still = [p for p in pieces if getattr(p, "feed", None) is None and getattr(p, "carry", None) is None]
                v = moved(points(still), m[g])
                for p in pieces:
                    if getattr(p, "feed", None) is not None:
                        f = p.feed
                        v = np.concatenate((v, moved(cable_mesh(f, at[f.key]).v, m[g])))
                assert v[:, 2].min() > -0.0005 and v[:, 2].max() <= e.z_top + 1e-6, (c, g, at, v[:, 2].max(), e.z_top)
                hit = np.zeros(len(v), dtype=bool)
                for z in zs:
                    hit |= inside(v, z)
                assert hit.all(), (c, g, at, v[~hit].min(axis=0), v[~hit].max(axis=0), zs)
                assert v[:, 0].min() >= e.x0 - 1e-6 and v[:, 0].max() <= e.x1 + 1e-6, (c, g, at)
                if kind in wk.JIBS:
                    assert np.hypot(v[:, 0] - s.axis, v[:, 1]).max() <= e.radius + 1e-6, (c, g, at)
                else:
                    half = 0.0 if kind == "MONORAIL" else c.span / 2.0
                    assert -v[:, 1].min() <= half + e.below + 1e-6 and v[:, 1].max() <= half + e.above + 1e-6, (c, g, at)
        for f in lines.values():                                 # the cable: as long as it is, wherever the joint is
            for x in lim[f.key]:
                p = wl.feed_points(f, x)
                assert np.abs(p[0] - f.a).max() < 1e-9 and np.abs(p[-1] - (np.array(f.b) + np.array(f.way) * x)).max() < 1e-9
                long = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())
                assert 0.85 < long / (f.n * f.cable) < 1.12, (c, f.key, x, long, f.n * f.cable)


@pytest.mark.parametrize("kind", ("LIGHT", "MONORAIL", "GANTRY_CASTORS", "JIB_PILLAR", "JIB_WALL"))
@pytest.mark.parametrize("girders", (1, 2))
def test_every_capacity_plate_can_be_read(kind, girders):
    """Each plate lies on something and nothing of its own part is right before it (the light crane's bridge had its two
    plates inside: a blank sign)."""
    if girders == 2 and kind != "LIGHT":
        return
    c = (wl if kind in KINDS else wk).start(kind, hoist="CHAIN", girders=girders)
    n = 0
    for pieces in wc.parts(c).values():
        for p in pieces:
            solid = [m for m, k in zip(p._m, p._k) if p.looks[k[0]] != "plate"]
            for m, k in zip(p._m, p._k):
                if p.looks[k[0]] != "plate":
                    continue
                n += 1
                a, b, d = np.asarray(m.v, float)[np.asarray(m.t)[0]]
                out = np.cross(b - a, d - a)
                out /= np.linalg.norm(out)
                mid = np.asarray(m.v, float).mean(axis=0)
                wall = np.concatenate([np.asarray(x.v, float)[np.asarray(x.t)] for x in solid])
                assert not hits(mid, out, wall, 0.012), (kind, p.name, "something is before the plate")
                assert hits(mid, -out, wall, 0.004), (kind, p.name, "the plate lies on nothing")
    assert n >= 4


def hits(at, way, tri, far) -> bool:
    """Whether a ray meets one of the triangles within ``far``."""
    a, e, f = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    h = np.cross(way, f)
    det = np.einsum("ij,ij->i", e, h)
    ok = np.abs(det) > 1e-14
    a, e, f, h, det = a[ok], e[ok], f[ok], h[ok], det[ok]
    s = at - a
    u = np.einsum("ij,ij->i", s, h) / det
    q = np.cross(s, e)
    v = q @ way / det
    t = np.einsum("ij,ij->i", f, q) / det
    return bool(((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-7) & (t < far)).any())
