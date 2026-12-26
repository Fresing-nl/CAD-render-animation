"""Independent tests of the small workshop cranes and the chain hoist (task 0831a), written from the brief and
``tasks/0831/LIGHT-API.md`` by someone who did not write the code. Shapes are measured as solids (what two parts share, in
mm³), so a part that lies wholly inside another one is found too."""
from __future__ import annotations

import itertools
import json
import math
import random
from dataclasses import fields, replace

import bpy  # noqa: F401  (before mathutils)
import addon_utils
import manifold3d
import numpy as np
import pytest
from mathutils import Matrix, Vector

import fresing_render
from fresing_render.core import workshop_crane as core
from fresing_render.core import workshop_crane_kinds as kinds
from fresing_render.core import workshop_crane_light as light

JIBS = kinds.JIBS
ALL = light.KINDS + JIBS


# ----------------------------------------------------------------------------------------------------------------------
# helpers: the parts as solids at their joint values
# ----------------------------------------------------------------------------------------------------------------------

def crane(kind, **kw):
    return core.fitted(core.Crane(kind=kind, **kw))


def keys(c) -> list:
    return [j["key"] for j in core.rig(c)]


def _shells(m):
    """The mesh's shells, each (corners, triangles) with corners at one place made one."""
    _, first, inv = np.unique(np.round(m.v / 1e-7).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    v, t = m.v[first], inv.reshape(-1)[m.t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    up = list(range(len(v)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i

    for a, b, c in t.tolist():
        a = root(a)
        up[root(b)] = a
        up[root(c)] = a
    of = np.array([root(i) for i in t[:, 0]])
    for k in np.unique(of):
        used, i = np.unique(t[of == k], return_inverse=True)
        yield v[used], i.reshape(-1, 3)


class Solid:
    """One closed shell of a part. ``goes``: how much of its cable's way it takes along (a carrier), else None."""

    def __init__(self, group, piece, look, v, t, goes=None):
        self.group, self.piece, self.look, self.v, self.t, self.goes = group, piece, look, v, t, goes
        self.name = f"{group}/{piece.name}"
        self.lo, self.hi, self._m = v.min(axis=0), v.max(axis=0), None

    @property
    def m(self):
        if self._m is None:
            self._m = manifold3d.Manifold(manifold3d.Mesh64(self.v.astype(np.float64), self.t.astype(np.uint64)))
        return self._m


def solids(c) -> list:
    """Every shell of the crane at the rig's zero, the trailing cables left out (``at`` draws them)."""
    out = []
    for group, pieces in core.parts(c).items():
        for p in pieces:
            if getattr(p, "feed", None) is not None:
                continue
            n = 0
            for m, k in zip(p._m, p._k):
                goes = float(p.carry["share"][n]) if getattr(p, "carry", None) is not None else None
                n += len(m.v)
                if p.looks[k[0]] == "plate":                     # (a flat sign, no solid)
                    continue
                for v, t in _shells(m):
                    if p.at is not None:
                        v = v @ p.at[:3, :3].T + p.at[:3, 3]
                    out.append(Solid(group, p, p.looks[k[0]], v, t, goes))
    return out


def groups(c, at) -> dict:
    """{group: 4 x 4}: where the joints at the values ``at`` put each group, from the note's words alone."""
    b, t, h, side = (at.get(k, 0.0) for k in ("bridge", "trolley", "hoist", "side"))
    if c.kind in JIBS:
        axis = core.T(core.sizes(c).axis, 0.0, 0.0)
        low, one = np.eye(4), axis @ core.R("z", math.degrees(b)) @ np.linalg.inv(axis)
        two = one @ core.T(t, 0.0, 0.0)
    elif c.kind == "MONORAIL":
        low = one = np.eye(4)
        two = core.T(t, 0.0, 0.0)
    else:
        low = core.T(0.0, side, 0.0)
        one = low @ core.T(b, 0.0, 0.0)
        two = one @ core.T(0.0, t, 0.0)
    return {"runway": low, "remote": np.eye(4), "bridge": one, "pendant": one, "trolley": two, "rope": two,
            "hook": two @ core.T(0.0, 0.0, -h)}


def move(v, m):
    return v @ m[:3, :3].T + m[:3, 3]


def at(c, parts, values) -> list:
    """The crane's solids with the joints at these values, its trailing cables too."""
    where, feeds, out = groups(c, values), {f.key: f for f in core.sizes(c).feeds}, []
    for p in parts:
        v = p.v
        if p.goes is not None:
            f = feeds[p.piece.carry["key"]]
            v = v + p.goes * values[f.key] * np.asarray(f.way)
        if p.piece.moves is not None:                            # a fall of the chain: its lower ring
            v = v.copy()
            v[p.v[:, 2] < (p.lo[2] + p.hi[2]) / 2.0, 2] -= values["hoist"]
        out.append(Solid(p.group, p.piece, p.look, move(v, where[p.group]), p.t, p.goes))
    for group, pieces in core.parts(c).items():
        for p in pieces:
            if getattr(p, "feed", None) is not None:
                tube = core.tube(light.feed_points(p.feed, values[p.feed.key]), p.feed.r, light.SIDES)
                out += [Solid(group, p, "cable", move(v, where[group]), t, 1.0) for v, t in _shells(tube)]
    return out


def shared(a: Solid, b: Solid) -> float:
    """What the two share, mm³ (0 when it is thinner than 0.5 mm any way)."""
    if not ((a.lo < b.hi - 1e-5) & (a.hi > b.lo + 1e-5)).all():
        return 0.0
    both = a.m ^ b.m
    if both.volume() < 1e-12:
        return 0.0
    box = np.array(both.bounding_box())
    return both.volume() * 1e9 if (box[3:] - box[:3]).min() > 0.0005 else 0.0


def _by_design(a, b) -> bool:
    if {(a.name, a.look), (b.name, b.look)} == {("trolley/Chain hoist", "steel"), ("rope/Hoist rope", "rope")}:
        return True                                              # the chain comes out of its guide
    of = [(getattr(x.piece, "feed", None) or None) and x.piece.feed.key or
          (getattr(x.piece, "carry", None) or {}).get("key") for x in (a, b)]
    if of[0] is None or of[0] != of[1]:
        return False
    return "cable" in (a.look, b.look) or a.goes == b.goes       # the cable in its carriers, the pieces of one carrier


def through(c, places) -> list:
    """[(mm³, part, part, joint values)]: what runs through what, of parts that move against each other."""
    parts, bad = solids(c), []
    for values in places:
        now = at(c, parts, values)
        lo, hi = np.array([p.lo for p in now]), np.array([p.hi for p in now])
        near = ((lo[:, None] < hi[None]) & (hi[:, None] > lo[None])).all(axis=2)
        for i, j in zip(*np.nonzero(np.triu(near, 1))):
            a, b = now[i], now[j]
            if (a.group == b.group and a.goes is None and b.goes is None) or _by_design(a, b):
                continue
            v = shared(a, b)
            if v:
                bad.append((round(v, 1), f"{a.name} {a.look}", f"{b.name} {b.look}",
                            {k: round(float(x), 3) for k, x in values.items()}))
    return sorted(bad, key=lambda x: -x[0])


def places(c, r, n=2) -> list:
    """Every corner of the joints' limits and ``n`` places between them."""
    lim = core.sizes(c).limits
    return ([dict(zip(keys(c), v)) for v in itertools.product(*(lim[k] for k in keys(c)))]
            + [{k: r.uniform(*lim[k]) for k in keys(c)} for _ in range(n)])


EXTREMES = [
    ("LIGHT", dict(capacity_t=3.2, span=1.2, length=0, height=1.75, girders=1, hang=0.05, hook_low=0)),
    ("LIGHT", dict(capacity_t=3.2, span=1.2, length=0, height=1.9, girders=2, supports="COLUMNS", hoist="HAND", bay=0)),
    ("LIGHT", dict(capacity_t=0.08, span=10, length=9, height=1.9, girders=2, hang=0.05, bay=9)),
    ("LIGHT", dict(capacity_t=1.01, span=10, length=0, height=8, girders=1, supports="COLUMNS", hook_low=99)),
    ("MONORAIL", dict(capacity_t=3.2, length=0, height=1.75, hang=0.05, hook_low=0)),
    ("MONORAIL", dict(capacity_t=3.2, length=0, height=1.9, supports="COLUMNS", hoist="HAND", hook_low=99)),
    ("MONORAIL", dict(capacity_t=0.08, length=12, height=8, supports="COLUMNS", bay=9)),
    ("GANTRY_CASTORS", dict(capacity_t=2, span=2, length=0, height=1.75, aside=0, hook_low=0)),
    ("GANTRY_CASTORS", dict(capacity_t=2, span=2, length=9, height=1.9, aside=10, hoist="HAND", hook_low=0)),
    ("GANTRY_CASTORS", dict(capacity_t=0.25, span=8, length=9, height=5)),
    ("JIB_PILLAR", dict(capacity_t=1, reach=2, height=2, slew_from=-10, slew_to=350, hook_low=0)),
    ("JIB_PILLAR", dict(capacity_t=0.08, reach=2, height=2, slew_from=-360, slew_to=0, hoist="HAND", hook_low=0)),
    ("JIB_WALL", dict(capacity_t=1, reach=2, height=2, bracket_on="columns", hook_low=0)),
    ("JIB_WALL", dict(capacity_t=0.08, reach=10, height=2, hook_low=0)),
]


def extreme(kind, kw):
    return crane(kind, **{"hoist": "CHAIN", **kw})


# ======================================================================================================================
# choices
# ======================================================================================================================

ODD = [float("nan"), float("inf"), -float("inf"), None, "abc", "3", [1], {}, (), -5, 0, True, 1e30, -1e30]


@pytest.mark.parametrize("kind", ALL)
def test_wrong_choices_are_put_right(kind):
    """What a damaged project may hold in any field: always a crane that can be made (a huge length: the next test)."""
    for name, v in itertools.product([f.name for f in fields(core.Crane) if f.name != "kind"], ODD):
        if name == "length" and v == 1e30:
            continue
        c = core.Crane.from_data({"kind": kind, "hoist": "CHAIN", name: v})
        assert c.kind == kind and core.problems(c) == [] and core.fitted(c) == c, (name, v)
        assert core.Crane.from_data(json.loads(json.dumps(c.to_data()))) == c, (name, v)
        assert core.zones(c) and core.envelope(c)


@pytest.mark.parametrize("kind", ALL)
def test_a_huge_length_is_put_right(kind):
    """The supports are not laid out for the length asked before it is brought inside (1e7 m took 3 s and 0.4 GB)."""
    c = core.Crane.from_data({"kind": kind, "hoist": "CHAIN", "length": 1e30})
    assert core.problems(c) == [] and (kind in JIBS or c.length == light.LENGTH)


@pytest.mark.parametrize("kind,q", [("LIGHT", 0.08), ("LIGHT", 3.2), ("MONORAIL", 0.08), ("MONORAIL", 3.2),
                                    ("JIB_PILLAR", 0.08), ("JIB_WALL", 0.08)])
def test_the_smallest_and_largest_load_as_blender_stores_them(kind, q):
    """A number field of Blender holds 32 bits: 3.2 comes back as 3.2000000477, 0.08 as 0.0799999982."""
    c = (light if kind in light.KINDS else kinds).start(kind, capacity_t=q)
    assert core.problems(replace(c, capacity_t=float(np.float32(q)))) == []


@pytest.mark.parametrize("kind", ALL)
def test_a_fitted_crane_can_be_made_and_stays(kind):
    r = random.Random(7)
    for _ in range(500):
        kw = dict(capacity_t=r.choice((0, 0.08, 1, 1.01, 3.2, 99, r.uniform(0, 4))), span=r.choice((0, 99, r.uniform(1, 11))),
                  length=r.choice((0, 99, r.uniform(0, 31))), height=r.choice((0, 1.75, 1.9, 99, r.uniform(1, 9))),
                  hang=r.choice((0, 9, r.uniform(0, 2))), bay=r.choice((0, 99, r.uniform(0, 7))), hook_low=r.choice((0, 99, 1)),
                  aside=r.choice((0, 99, 1)), girders=r.choice((1, 2)), hoist=r.choice(light.HOISTS), reach=r.uniform(1, 11),
                  supports=r.choice(("HALL", "COLUMNS")), slew_from=-r.uniform(0, 400), slew_to=r.uniform(0, 400))
        c = crane(kind, **kw)
        assert core.problems(c) == [] and core.fitted(c) == c, kw
        for k, (a, b) in core.sizes(c).limits.items():
            assert a <= 0.0 <= b and (b - a > 0.05 or (k == "bridge" and kind == "MONORAIL")), (kw, k, a, b)


def test_a_garage_and_low_rooms():
    """6 x 3.5 x 2.6 m takes a hung light crane whose hook reaches 1.5 m; ``height_under`` ends right under the ceiling, or
    outside of what is made – which is said."""
    c = crane("LIGHT", capacity_t=0.5, span=2.6, length=5.6, hang=0.05, hook_low=0.1, hoist="CHAIN")
    c = core.fitted(replace(c, height=light.height_under(c, 2.6)))
    e = core.envelope(c)
    assert e.z_top <= 2.6 + 1e-9 and c.span + e.below + e.above < 3.5 and e.x1 - e.x0 < 6.0
    assert core.sizes(c).hook_high >= 1.5
    r = random.Random(2)
    for kind in light.KINDS:
        for ceiling in np.linspace(2.0, 3.0, 11):
            c = crane(kind, capacity_t=r.uniform(0.08, 3.2), span=r.uniform(1.2, 8), length=6, hang=r.uniform(0.05, 0.5),
                      hoist=r.choice(("CHAIN", "HAND")), supports=r.choice(("HALL", "COLUMNS")), hook_low=0)
            asked = replace(c, height=light.height_under(c, float(ceiling)))
            assert core.sizes(asked).z_top == pytest.approx(ceiling, abs=0.002)
            fits = light.RANGES[kind]["height"][0] <= asked.height
            assert (core.problems(asked) == []) == fits, asked
            if fits:
                assert core.envelope(core.fitted(asked)).z_top <= ceiling + 1e-9


# ======================================================================================================================
# shapes
# ======================================================================================================================

@pytest.mark.parametrize("n", range(len(EXTREMES)))
def test_an_extreme_crane_is_solid_and_runs_free(n):
    """Closed solids inside the budget, nothing through another at every corner of the travel and between, nothing under
    the floor or over ``z_top``, every part in a zone."""
    c = extreme(*EXTREMES[n])
    s, zones = core.sizes(c), core.zones(c)
    assert sum(p.triangles for pp in core.parts(c).values() for p in pp) <= 40_000
    parts = solids(c)
    for p in parts:
        assert p.m.status() == manifold3d.Error.NoError and p.m.volume() > 0.0, p.name
    where = places(c, random.Random(n))
    assert through(c, where) == []
    for values in where:
        for p in at(c, parts, values):
            assert p.lo[2] > -1e-4 and (c.kind in JIBS or p.hi[2] < s.z_top + 1e-4), (p.name, values)
            ok = np.zeros(len(p.v), bool)
            for z in zones:
                ok |= (p.v[:, 2] > z.z0 - 1e-3) & (p.v[:, 2] < z.z1 + 1e-3) & _inside(p.v[:, :2], z.outline)
            assert ok.all(), (p.name, values, p.v[~ok][0])


def _inside(p, outline, tol=1e-3):
    poly = np.asarray(outline, float)
    ok, near = np.zeros(len(p), bool), np.zeros(len(p), bool)
    for a, b in zip(poly, np.roll(poly, 1, axis=0)):
        d = b - a
        with np.errstate(all="ignore"):
            ok ^= ((a[1] > p[:, 1]) != (b[1] > p[:, 1])) & (p[:, 0] < d[0] * (p[:, 1] - a[1]) / d[1] + a[0])
        if d @ d > 0:
            u = np.clip(((p - a) @ d) / (d @ d), 0.0, 1.0)
            near |= np.linalg.norm(p - (a + u[:, None] * d), axis=1) < tol
    return ok | near


@pytest.mark.parametrize("q,reach", [(0.08, 9), (0.25, 10), (1, 10)])
def test_a_low_pillar_jibs_cable_passes_the_switch_box(q, reach):
    """2 m high with a long arm: the loops, pushed together over the pillar, come lower than the switch box's top."""
    c = crane("JIB_PILLAR", capacity_t=q, reach=reach, height=2, hoist="CHAIN", slew_from=0, slew_to=360)
    t = core.sizes(c).limits["trolley"][0]
    assert through(c, [dict(bridge=math.radians(a), trolley=t, hoist=0.0) for a in (135, 150, 165)]) == []


@pytest.mark.parametrize("q,span", [(0.08, 10), (0.25, 10), (0.5, 10)])
def test_the_wheels_of_a_light_cranes_trolley_do_not_overlap(q, span):
    """A small load on a long bridge: big wheels (the track's) in a short trolley (the load's)."""
    c = light.start("LIGHT", capacity_t=q, span=span, height=3)
    wheels = [p for p in solids(c) if p.name == "trolley/Trolley frame" and p.look == "rubber"]
    assert len(wheels) == 4 * c.girders
    assert [round(shared(a, b)) for a, b in itertools.combinations(wheels, 2) if shared(a, b)] == []


@pytest.mark.parametrize("q", [0.08, 1, 3.2])
def test_the_bolts_of_the_electric_hoist_show(q):
    """The bolts in the end of its gear case are not wholly inside it."""
    c = light.start("LIGHT", capacity_t=q, span=3, height=3, hoist="CHAIN")
    mine = [p for p in solids(c) if p.name == "trolley/Chain hoist"]
    case = [p for p in mine if p.look == "trolley"]
    bolts = [p for p in mine if p.look == "steel" and (p.hi - p.lo).max() < 0.0125 and len(p.v) == 12]
    assert len(bolts) == 4
    hidden = [b for b in bolts if max((b.m ^ x.m).volume() for x in case) > 0.99 * b.m.volume()]
    assert len(hidden) == 0


@pytest.mark.parametrize("n", range(len(EXTREMES)))
def test_nothing_floats(n):
    """Every part hangs on, stands on or touches others (4.5 mm: a pillar jib's head turns 4 mm clear of
    its pillar, as in 0626a) down to the floor or up to the ceiling."""
    c = extreme(*EXTREMES[n])
    parts = at(c, solids(c), {k: 0.0 for k in keys(c)})
    hung = c.kind in ("LIGHT", "MONORAIL") and c.supports == "HALL"
    top = core.sizes(c).z_top if hung else 0.0
    held = [p.hi[2] > top - 1e-3 if hung else p.lo[0] < 1e-3 if c.kind == "JIB_WALL" and p.group == "runway" else p.lo[2] < 1e-3
            for p in parts]
    todo = [i for i, x in enumerate(held) if x]
    assert todo
    while todo:
        a = parts[todo.pop()]
        for j, b in enumerate(parts):
            if not held[j] and ((a.lo < b.hi + 0.0045) & (a.hi > b.lo - 0.0045)).all() and a.m.min_gap(b.m, 0.01) <= 0.0045:
                held[j] = True
                todo.append(j)
    assert [p.name for p, x in zip(parts, held) if not x] == []


@pytest.mark.parametrize("kind", ALL)
def test_hook_point_and_joint_values_go_both_ways(kind):
    r = random.Random(3)
    for _ in range(60):
        c = crane(kind, capacity_t=r.uniform(0.08, 3), span=r.uniform(1.2, 10), length=r.uniform(1, 20), height=r.uniform(1.75, 6),
                  reach=r.uniform(2, 10), hoist=r.choice(("CHAIN", "HAND")), aside=r.uniform(0, 5), slew_from=-90, slew_to=90)
        lim = core.sizes(c).limits
        for v in places(c, r, 4):
            side = {"side": v["side"]} if "side" in v else {}
            p = core.hook_point(c, v.get("bridge", 0.0), v["trolley"], v["hoist"], **side)
            assert np.allclose(core.hook_point(c, *core.joint_values(c, p, **side), **side), p, atol=1e-6), (c, v)
            far = core.joint_values(c, [r.uniform(-40, 40) for _ in range(3)], **side)
            assert all(lim[k][0] - 1e-9 <= x <= lim[k][1] + 1e-9 for k, x in zip(("bridge", "trolley", "hoist"), far))


# ======================================================================================================================
# in Blender
# ======================================================================================================================

@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    sc.fresing.props_detail = "LIGHT"
    return sc


def mods():
    from fresing_render.blender import crane_chain, joints, workshop_crane as wc
    return wc, joints, crane_chain


def upd():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def start(kind, **kw):
    return core.fitted(core.Crane()) if kind == "BRIDGE" else (light if kind in light.KINDS else kinds).start(kind, **kw)


def put(sc, root, values):
    wc, joints, _ = mods()
    for k, v in values.items():
        joints.set_value(wc.joint(sc, root, k), v)
    upd()


def values(sc, root) -> dict:
    wc, joints, _ = mods()
    return {k: joints.get_value(wc.joint(sc, root, k)) for k in keys(wc.crane_of(root))}


def anywhere(r, c) -> dict:
    lim = core.sizes(c).limits
    return {k: r.choice((*lim[k], r.uniform(*lim[k]))) for k in keys(c)}


def drawn(ob, world=True):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    ev.to_mesh_clear()
    v = v.reshape(-1, 3).astype(float)
    return move(v, np.array(ob.matrix_world)) if world else v


def wrong(sc, root) -> list:
    """What is not where the core says, at the joints' values: parts, chain, cables, carriers, limits, hook."""
    wc, joints, chain = mods()
    upd()
    c, have, v, out = wc.crane_of(root), wc.objects(root), values(sc, root), []
    s, place = core.sizes(c), np.array(root.matrix_world)
    feeds, where, parts = {f.key: f for f in getattr(s, "feeds", None) or ()}, groups(c, v), core.parts(c)
    if {k for k in have if "/" in k} != {f"{g}/{p.name}" for g, pp in parts.items() for p in pp}:
        out.append("other parts than the core's")
    for g, pp in parts.items():
        for p in pp:
            ob, want = have.get(f"{g}/{p.name}"), p.mesh.v.copy()
            if ob is None:
                continue
            with chain.plain([ob]):
                got = drawn(ob)
            if p.at is not None:
                want = move(want, p.at)
            if p.moves is not None:
                want[np.asarray(p.moves, bool), 2] -= v["hoist"]
            if getattr(p, "carry", None) is not None:
                f = feeds[p.carry["key"]]
                want = want + np.outer(p.carry["share"] * v[f.key], f.way)
            if getattr(p, "feed", None) is not None:
                want = light.feed_points(p.feed, v[p.feed.key])
                got = got.reshape(-1, light.SIDES, 3).mean(axis=1)[::chain.FINE // light.PER]
            want = move(want, place @ where[g])
            if got.shape != want.shape:
                out.append(f"{g}/{p.name}: {len(got)} corners, not {len(want)}")
            elif np.abs(got - want).max() > 5e-4:
                out.append(f"{g}/{p.name}: {np.abs(got - want).max() * 1000:.1f} mm off")
    for spec in core.rig(c):
        j = wc.joint(sc, root, spec["key"])
        lim = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
        if j.kind != spec["kind"] or not j.use_limits or lim != pytest.approx(spec["limits"], abs=1e-4):
            out.append(f"joint {spec['key']}: {lim}, not {spec['limits']}")
    want = move(np.array([core.hook_point(c)]), place @ where["hook"])[0]
    if np.abs(np.array(wc.hook_point(sc, root)) - want).max() > 2e-4:
        out.append("hook_point")
    return out


TURNED = Matrix.Translation((3, -2, 0.5)) @ Matrix.Rotation(2.0, 4, "Z") @ Matrix.Rotation(0.3, 4, "X") @ Matrix.Scale(2.5, 4)


@pytest.mark.parametrize("seed", range(3))
def test_through_the_kinds_with_parts_deleted_by_hand(scene, seed):
    """One crane at a turned, tilted place, remade from kind to kind with its joints anywhere; now and then a sub-assembly is
    deleted by hand first. Joints both kinds have keep their value; after ``remove`` nothing is left."""
    wc, joints, _ = mods()
    r = random.Random(seed)
    root = wc.make(scene, start("LIGHT"), at=TURNED)
    for i in range(9):
        was = wc.crane_of(root)
        put(scene, root, anywhere(r, was))
        before = values(scene, root)
        gone = r.choice((None, "runway", "bridge", "trolley", "hook"))
        if gone:
            bpy.data.objects.remove(wc.objects(root)[gone], do_unlink=True)
            upd()
        kind = r.choice(core.KINDS if i % 3 == 0 else ALL)
        kw = dict(hoist=r.choice(light.HOISTS), capacity_t=r.choice((0.1, 1, 3)), supports=r.choice(("HALL", "COLUMNS")))
        wc.remake(scene, root, start(kind, **(kw if kind in ALL else {})))
        assert wrong(scene, root) == [], (was.kind, gone, kind, kw)
        lim, now = core.sizes(wc.crane_of(root)).limits, values(scene, root)
        assert len(scene.fresing.joints) == len(now)
        for k in set(now) & set(before):
            turned = k == "bridge" and (kind in JIBS) != (was.kind in JIBS)
            assert now[k] == pytest.approx(0.0 if turned else min(max(before[k], lim[k][0]), lim[k][1]), abs=1e-4), (k, kind)
    wc.remove(scene, root)
    assert not len(scene.fresing.joints)
    assert not any(len(x) for x in (bpy.data.objects, bpy.data.meshes, bpy.data.collections, bpy.data.images))


@pytest.mark.parametrize("kind", ALL)
def test_a_copy_saved_opened_and_one_of_them_removed(scene, tmp_path, kind):
    """A copy with the joints anywhere, both moved by themselves, saved and opened again, then either one removed."""
    from fresing_render.blender import copy as app_copy
    wc, _, _ = mods()
    r = random.Random(kind)
    root = wc.make(scene, start(kind, hoist="CHAIN"), at=Matrix.Translation((4, 1, 0.3)) @ Matrix.Rotation(1.1, 4, "Z"))
    put(scene, root, first := anywhere(r, wc.crane_of(root)))
    app_copy.paste(scene, [root])
    other = next(x for x in wc.cranes(scene) if x != root)
    put(scene, root, second := anywhere(r, wc.crane_of(root)))
    names = root.name, other.name
    path = str(tmp_path / "two.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    root, other = (bpy.data.objects[n] for n in names)
    assert wrong(sc, root) == [] and wrong(sc, other) == []
    assert values(sc, other) == pytest.approx(first, abs=1e-4) and values(sc, root) == pytest.approx(second, abs=1e-4)
    wc.remove(sc, root)
    assert wrong(sc, other) == []
    wc.remove(sc, other)
    assert not len(sc.fresing.joints) and not any(len(x) for x in (bpy.data.objects, bpy.data.meshes, bpy.data.collections))


@pytest.mark.parametrize("kind,to", [("LIGHT", "MONORAIL"), ("MONORAIL", "MONORAIL"), ("GANTRY_CASTORS", "LIGHT")])
@pytest.mark.parametrize("change", ["original", "copy"])
def test_changing_a_crane_leaves_its_copy_alone(scene, kind, to, change):
    """Copy and original share their meshes: a remake of the one may not draw the other's parts again."""
    from fresing_render.blender import copy as app_copy
    wc, _, _ = mods()
    root = wc.make(scene, start(kind))
    app_copy.paste(scene, [root])
    other = next(x for x in wc.cranes(scene) if x != root)
    a, b = (root, other) if change == "original" else (other, root)
    wc.remake(scene, a, start(to, capacity_t=2.0, hoist="HAND"))
    assert wrong(scene, a) == []
    assert wrong(scene, b) == []


@pytest.mark.parametrize("kind", light.KINDS)
@pytest.mark.parametrize("hoist", ["CHAIN", "HAND"])
def test_the_chain_stays_on_a_load_that_swings(scene, kind, hoist):
    """A film of the trolley with a lively load on two falls, 0.25 m under the hoist (where the chain bag hangs beside it):
    the chain's ends stay on the hook and the hoist, the hook block passes the bag, the cable follows."""
    from fresing_render.blender import animation
    wc, joints, chain = mods()
    c = start(kind, hoist=hoist, capacity_t=2.0, height=5.0, length=8.0)
    root = wc.make(scene, c, at=Matrix.Translation((3, -2, 0.5)) @ Matrix.Rotation(2.0, 4, "Z"))
    put(scene, root, {"hoist": 0.25})
    have, parts = wc.objects(root), solids(c)
    rope, low = have[wc.ROPE], np.asarray(core.parts(c)["rope"][0].moves, bool)
    bag, block = ([p for p in parts if p.piece.name == n] for n in ("Chain bag", "Hook block"))

    def ends():
        v = drawn(rope)
        return np.concatenate([move(v[k], np.linalg.inv(np.array(have[n].matrix_world)))
                               for k, n in ((low, "hook"), (~low, "trolley"))])

    first, j = ends(), wc.joint(scene, root, "trolley")
    wc.joint(scene, root, "hoist").swing = "LIVELY"
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Swing", "25", 1.5
    for name, to, t, d in ((wc.joint(scene, root, "hoist").name, 0.25, 0.0, 0.04),
                           (j.name, 0.5 * core.sizes(c).limits["trolley"][1], 0.1, 1.2)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.to_dist = "JOINT", name, t, d, to
    lean = 0.0
    for f in range(1, animation.bake(scene, a)["frames"] + 1, 4):
        scene.frame_set(f)
        assert np.abs(ends() - first).max() < 5e-4, f
        up = have["hook"].matrix_world.to_3x3().col[2].angle(Vector((0, 0, 1)))
        lean = max(lean, math.degrees(up))
        to_bag = np.linalg.inv(np.array(have["trolley/Chain bag"].matrix_world)) @ np.array(have["hook/Hook block"].matrix_world)
        for x in block:
            x = Solid(x.group, x.piece, x.look, move(x.v, to_bag), x.t)
            assert not any(shared(x, y) for y in bag), f
    assert lean > 3.0
    animation.clear_keys(scene, forget=True)
    assert wrong(scene, root) == []
