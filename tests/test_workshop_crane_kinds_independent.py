"""Independent tests of the jib and gantry cranes (task 0626a), written from the brief and
``tasks/0626/KINDS-API.md`` by someone who did not write the code. It found
eight faults; the tests that showed them stay here as plain tests."""
from __future__ import annotations

import itertools
import json
import math
import random
from dataclasses import replace

import bpy  # noqa: F401  (before mathutils)
import addon_utils
import numpy as np
import pytest
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import fresing_render
from fresing_render.core import workshop_crane as core
from fresing_render.core import workshop_crane_kinds as kinds
from fresing_render.core import workshop_crane_light as light

JIBS = ("JIB_PILLAR", "JIB_WALL")
GANTRIES = ("GANTRY", "SEMI_GANTRY")
NEW = JIBS + GANTRIES
KEYS = ("bridge", "trolley", "hoist")
RAYS = [Vector(d).normalized() for d in ((0.137, 0.291, 0.947), (0.911, -0.223, -0.345), (-0.301, -0.887, 0.351))]


# ----------------------------------------------------------------------------------------------------------------------
# helpers: shapes at their joint values, how deep one goes into another
# ----------------------------------------------------------------------------------------------------------------------

class Body:
    """One closed mesh of a piece."""

    def __init__(self, name, v, t):
        self.name, self.v, self.t = name, v, t
        self.lo, self.hi = v.min(axis=0), v.max(axis=0)
        self._tree = None

    @property
    def tree(self):
        if self._tree is None:
            self._tree = BVHTree.FromPolygons(self.v.tolist(), self.t.tolist())
        return self._tree

    def at(self, m):
        return Body(self.name, self.v @ m[:3, :3].T + m[:3, 3], self.t)


def bodies(pieces, names=None) -> list:
    """The meshes the pieces were put together from (each by itself, so parts of one piece stay apart)."""
    out = []
    for p in pieces:
        if names is not None and p.name not in names:
            continue
        for m, k in zip(p._m, p._k):
            if p.looks[k[0]] == "plate":
                continue
            used, inv = np.unique(m.t.reshape(-1), return_inverse=True)
            v = m.v[used]
            if p.at is not None:
                v = v @ p.at[:3, :3].T + p.at[:3, 3]
            out.append(Body(p.name, v, inv.reshape(-1, 3)))
    return out


def _in(p, tree) -> float:
    for d in RAYS:
        n, o = 0, Vector(p)
        while n < 200:
            hit = tree.ray_cast(o, d)
            if hit[0] is None:
                break
            n, o = n + 1, hit[0] + d * 1e-6
        if n % 2 == 0:
            return 0.0
    return tree.find_nearest(Vector(p))[3]


def depth(a: Body, b: Body) -> float:
    """How deep a corner or an edge point of one lies inside the other (m)."""
    if not ((a.lo < b.hi) & (a.hi > b.lo)).all():
        return 0.0
    pairs, best = a.tree.overlap(b.tree), 0.0
    for x, y, k in ((a, b, 0), (b, a, 1)):
        if pairs:
            tri = x.v[x.t[sorted({p[k] for p in pairs})[:200]]]
            pts = np.concatenate([(tri * (1 - f) + np.roll(tri, -1, axis=1) * f).reshape(-1, 3)
                                  for f in np.linspace(0.0, 0.9, 10)])
        else:
            pts = x.v[:1]
        pts = pts[((pts > y.lo) & (pts < y.hi)).all(axis=1)]
        if len(pts) > 300:
            pts = pts[np.linspace(0, len(pts) - 1, 300).astype(int)]
        best = max([best, *(_in(p, y.tree) for p in pts)])
    return best


def worst(a: list, b: list) -> tuple:
    """(deepest mm, name, name) of any body of ``a`` in any body of ``b``."""
    return max(((round(depth(x, y) * 1000, 1), x.name, y.name) for x in a for y in b), default=(0.0, "", ""))


def moves(c, b=0.0, t=0.0, h=0.0) -> dict:
    """{group: 4 x 4} – where the joints put each group."""
    s = core.sizes(c)
    if c.kind in JIBS:
        at = core.T(s.axis, 0.0, 0.0)
        one = at @ core.R("z", math.degrees(b)) @ np.linalg.inv(at)
        two = one @ core.T(t, 0.0, 0.0)
    else:
        one = core.T(b, 0.0, 0.0)
        two = one @ core.T(0.0, t, 0.0)
    still = np.eye(4)
    return {"runway": still, "remote": still, "bridge": one, "pendant": one, "trolley": two, "rope": two,
            "hook": two @ core.T(0.0, 0.0, -h)}


def corners(piece, m, h=0.0):
    v = piece.mesh.v.copy()
    if piece.at is not None:
        v = v @ piece.at[:3, :3].T + piece.at[:3, 3]
    if piece.moves is not None:
        v[np.asarray(piece.moves, bool), 2] -= h
    return v @ m[:3, :3].T + m[:3, 3]


def in_polygon(p, outline, tol) -> np.ndarray:
    """Which of the points (n, 2) lie in the polygon or within ``tol`` of its border."""
    poly = np.asarray(outline, float)
    ok, near = np.zeros(len(p), bool), np.zeros(len(p), bool)
    for a, b in zip(poly, np.roll(poly, 1, axis=0)):
        d = b - a
        side = (a[1] > p[:, 1]) != (b[1] > p[:, 1])
        with np.errstate(all="ignore"):
            ok ^= side & (p[:, 0] < d[0] * (p[:, 1] - a[1]) / d[1] + a[0])
        if d @ d > 0:
            u = np.clip(((p - a) @ d) / (d @ d), 0.0, 1.0)
            near |= np.linalg.norm(p - (a + u[:, None] * d), axis=1) < tol
    return ok | near


def outside_zones(c, tol=2e-3) -> dict:
    """{(group, piece): (low corner, high corner) of what lies in no zone} over the travel."""
    zs, lim, out = kinds.zones(c), core.sizes(c).limits, {}
    for group, pieces in core.parts(c).items():
        still, car = group in ("runway", "remote"), group in ("trolley", "hook", "rope")
        for p, b, t, h in itertools.product(pieces, (0.0,) if still else np.linspace(*lim["bridge"], 5),
                                            lim["trolley"] if car else (0.0,), lim["hoist"] if group == "hook" else (0.0,)):
            v = corners(p, moves(c, b, t, h)[group])
            ok = np.zeros(len(v), bool)
            for z in zs:
                ok |= (v[:, 2] >= z.z0 - tol) & (v[:, 2] <= z.z1 + tol) & in_polygon(v[:, :2], z.outline, tol)
            if not ok.all():
                out[group, p.name] = (v[~ok].min(axis=0).round(3).tolist(), v[~ok].max(axis=0).round(3).tolist())
    return out


def crane(kind, **kw):
    return core.fitted(core.Crane(kind=kind, **kw))


# ======================================================================================================================
# choices: odd ones, extremes
# ======================================================================================================================

def test_wrong_choices_are_put_right():
    """NaN, None, texts, lists, negative and huge numbers for every choice: ``from_data`` always gives a crane that can
    be made (what a damaged project or another tool may hold), also with a kind that is none."""
    odd = [float("nan"), float("inf"), -float("inf"), None, "abc", [1], {}, -5, 1e30, True, (), 0]
    names = [n for n in core.Crane.__dataclass_fields__ if not n.startswith("colour") and n not in ("kind", "name")]
    for kind in NEW:
        for name, v in itertools.product(names, odd):
            c = core.Crane.from_data({"kind": kind, name: v})
            assert c.kind == kind and core.problems(c) == [], (kind, name, v)
            assert core.Crane.from_data(json.loads(json.dumps(c.to_data()))) == c, (kind, name, v)
    for v in odd:
        assert core.Crane.from_data({"kind": v}).kind == "BRIDGE", v


def test_the_choices_of_one_kind_as_another():
    for a, b in itertools.permutations(core.KINDS, 2):
        data = (light.start(a) if a in light.KINDS else kinds.start(a) if a != "BRIDGE" else core.fitted(core.Crane())).to_data()
        c = core.Crane.from_data({**data, "kind": b})
        assert c.kind == b and core.problems(c) == [] and core.fitted(c) == c, (a, b)
        assert core.parts(c)


def _random(kind, r) -> dict:
    return dict(
        capacity_t=r.choice((0, 0.25, 1, 5, 50, 99, r.uniform(0, 50))), reach=r.choice((0, 2, 10, r.uniform(2, 10))),
        span=r.choice((0, 4, 35, 99, r.uniform(4, 35))), height=r.choice((0, 2, 4, 20, 99, r.uniform(2, 12))),
        rail_z=r.choice((0, 4, 99, r.uniform(2, 12))), control=r.choice(("RADIO", "PENDANT")),
        hook_low=r.choice((0, 99, -5)), cant_low=r.choice((0, -1, 99, r.uniform(0, 10))),
        cant_high=r.choice((0, 99, r.uniform(0, 10))), travel=r.choice(kinds.TRAVELS), girders=r.choice((1, 2)),
        length=r.choice((0, 1, 30, 200)), slew_from=r.choice((0, -90, -180, -360, -999, 90)),
        slew_to=r.choice((5, 0, 90, 180, 360, -90)), pendant_at=r.uniform(-2, 2),
        walkway=r.choice(("AUTO", "YES", "NO")), supports=r.choice(("HALL", "COLUMNS", "BRACKETS")))


@pytest.mark.parametrize("kind", ["JIB_PILLAR", "JIB_WALL", "SEMI_GANTRY"])
def test_a_fitted_crane_can_be_made_and_stays(kind):
    r = random.Random(3)
    for _ in range(800):
        c = crane(kind, **(kw := _random(kind, r)))
        assert core.problems(c) == [] and core.fitted(c) == c, kw


LONG_LOW = dict(capacity_t=50, span=35, girders=1, height=4, length=1, cant_low=10, cant_high=10)


def test_a_fitted_gantry_can_be_made_and_stays():
    c = crane("GANTRY", **LONG_LOW)
    assert core.problems(c) == []
    assert core.fitted(c) == c


# ======================================================================================================================
# parts through each other
# ======================================================================================================================

JIB_CASES = [(k, q, reach, h) for k in JIBS for q, reach, h in ((0.25, 10, 2), (5, 2, 12), (5, 10, 3), (0.25, 2, 12))]


@pytest.mark.parametrize("kind,q,reach,h", JIB_CASES)
def test_a_jib_at_its_extremes_turns_free(kind, q, reach, h):
    """Arm, trolley, hook and pendant pass the pillar, brackets, switch box and remote at every angle – sectors that
    cross ±180°, one-sided, a whole turn – and a wall jib never reaches behind the wall's face."""
    for a, b in ((-360, 0), (-170, 190), (0, 5), (0, 360)):
        c = crane(kind, capacity_t=q, reach=reach, height=h, slew_from=a, slew_to=b,
                  control="PENDANT" if a else "RADIO", hook_low=0)
        ps, lim = core.parts(c), core.sizes(c).limits
        still = bodies(ps["runway"]) + bodies(ps.get("remote", []))
        # (what turns in the pillar's or the brackets' bearings is fixed there: only what reaches out is asked)
        out = {"bridge": bodies(ps["bridge"], {"Arm"}), "trolley": bodies(ps["trolley"]), "hook": bodies(ps["hook"]),
               "pendant": bodies(ps.get("pendant", []))}
        for slew in np.linspace(*lim["bridge"], 5):
            for t, hoist in ((lim["trolley"][0], lim["hoist"][1]), (lim["trolley"][1], 0.0)):
                m = moves(c, slew, t, hoist)
                for group in ("trolley", "hook", "pendant"):
                    d = worst([x.at(m[group]) for x in out[group]], still)
                    assert d[0] < 2.0, (c, slew, t, hoist, d)
                if kind == "JIB_WALL":
                    for g in ("bridge", "trolley", "hook", "pendant"):
                        for p in ps.get(g, []):
                            assert corners(p, m[g])[:, 0].min() > 0.0, (c, slew, g, p.name)


GANTRY_CASES = [dict(capacity_t=50, span=4, height=2.5), dict(capacity_t=1, span=35, height=2.5, cant_low=99),
                dict(capacity_t=50, span=35, height=20, cant_low=99, cant_high=99, girders=2, walkway="YES"),
                dict(capacity_t=10, span=4, height=20, cant_high=0.1, girders=2, walkway="YES"),
                dict(capacity_t=1, span=4, height=2.5, cant_low=99, cant_high=99, length=1)]


@pytest.mark.parametrize("travel", kinds.TRAVELS)
@pytest.mark.parametrize("case", range(len(GANTRY_CASES)))
def test_a_gantrys_hook_and_trolley_run_free(case, travel):
    """The trolley over its whole way, the hook up and – away from the legs – down: nothing through the legs, sills,
    reel, power pack, tyres, ladder, walkway or railing."""
    c = crane("GANTRY", travel=travel, control="RADIO", **GANTRY_CASES[case])
    ps, s = core.parts(c), core.sizes(c)
    near = {"Legs", "Sills", "Tyres", "Cable reel", "Power pack", "Travel drives", "Ladder", "Landing", "Walkway",
            "Handrail", "Girders"}
    still, car, hook = bodies(ps["bridge"], near), bodies(ps["trolley"]), bodies(ps["hook"])
    for t in np.linspace(*s.limits["trolley"], 7):
        for h in (0.0, s.limits["hoist"][1]):
            m = moves(c, 0.0, t, h)
            if h and abs(abs(t) - c.span / 2.0) < s.inner + 1.0:
                continue                                          # the hook is not lowered onto a sill
            d = worst([x.at(m["hook"]) for x in hook], [b for b in still if b.name != "Girders"])
            assert d[0] < 2.0, (c, t, h, d)
        d = worst([x.at(moves(c, 0.0, t)["trolley"]) for x in car], [b for b in still if b.name != "Girders"])
        assert d[0] < 2.0, (c, t, d)


@pytest.mark.parametrize("case", range(len(GANTRY_CASES)))
def test_a_gantry_passes_between_its_legs_at_hook_clear(case):
    """With the seat at ``hook_clear`` or higher the hook goes from one cantilever's end to the other."""
    for travel in kinds.TRAVELS:
        c = crane("GANTRY", travel=travel, control="RADIO", **GANTRY_CASES[case])
        s, ps = core.sizes(c), core.parts(c)
        if not max(c.cant_low, c.cant_high):
            assert core.hook_clear(c) == 0.0
            continue
        h = max(0.0, s.hook_high - core.hook_clear(c))
        still = bodies(ps["bridge"], {"Legs", "Sills", "Tyres", "Cable reel", "Power pack", "Travel drives", "Ladder"})
        for t in np.linspace(*s.limits["trolley"], 21):
            d = worst([x.at(moves(c, 0.0, t, h)["hook"]) for x in bodies(ps["hook"])], still)
            assert d[0] < 2.0, (c, t, d)


def _pendant_through_cabinet(**kw) -> tuple:
    c = crane(control="PENDANT", **kw)
    ps = core.parts(c)
    return worst(bodies(ps["pendant"]), bodies(ps["bridge"], {"Bridge electrics"}))


@pytest.mark.parametrize("kw", [dict(capacity_t=10, span=12, height=6, length=24, girders=2, pendant_at=-0.6),
                                dict(capacity_t=10, span=12, height=6, length=24, girders=2, pendant_at=-0.55),
                                dict(capacity_t=10, span=12, height=6, length=24, girders=2, pendant_at=-0.65)])
def test_the_pendant_misses_the_cabinet(kw):
    assert _pendant_through_cabinet(kind="GANTRY", **kw)[0] < 6.0


@pytest.mark.parametrize("kind", ["SEMI_GANTRY", "BRIDGE"])
def test_the_pendant_misses_the_cabinet_on_the_others(kind):
    """The same places on the kinds that move the cabinet to the other side."""
    for at in (-0.65, -0.6, -0.55, -0.3, 0.3, 0.55, 0.6, 0.65):
        d = _pendant_through_cabinet(kind=kind, capacity_t=10, span=12, rail_z=6, length=24, girders=2, pendant_at=float(at))
        assert d[0] < 6.0, (at, d)


@pytest.mark.parametrize("kind", GANTRIES)
def test_the_trolley_passes_the_conductor_line(kind):
    c = crane(kind, capacity_t=50, span=4, girders=1, rail_z=6, height=6, control="RADIO")
    ps, lim = core.parts(c), core.sizes(c).limits["trolley"]
    line, car = bodies(ps["bridge"], {"Bridge electrics"}), bodies(ps["trolley"], {"Trolley frame"})
    for t in np.linspace(*lim, 21):
        pairs = [(x.at(moves(c, 0.0, t)["trolley"]), y) for x in car for y in line]
        cut = [(x.name, y.name) for x, y in pairs
               if ((np.minimum(x.hi, y.hi) - np.maximum(x.lo, y.lo)) > 1.5e-3).all() and x.tree.overlap(y.tree)]
        assert not cut, (t, cut)


# ======================================================================================================================
# the numbers against the shapes
# ======================================================================================================================

def test_hook_point_and_joint_values_go_both_ways():
    r = random.Random(8)
    for kind in NEW:
        for _ in range(60):
            c = crane(kind, **_random(kind, r))
            lim = core.sizes(c).limits
            for _ in range(5):
                p = core.hook_point(c, *(r.uniform(*lim[k]) for k in KEYS))
                assert np.allclose(core.hook_point(c, *core.joint_values(c, p)), p, atol=1e-6), (c, p)
                v = core.joint_values(c, [r.uniform(-60, 60) for _ in range(3)])
                assert all(lim[k][0] - 1e-9 <= x <= lim[k][1] + 1e-9 for k, x in zip(KEYS, v)), (c, v)


@pytest.mark.parametrize("kind,a,b,x,y", [("JIB_WALL", -90, 90, -3.5, 0.0), ("JIB_PILLAR", 0, 90, -3.0, -3.0)])
def test_joint_values_of_a_point_outside_the_sector_are_the_nearest(kind, a, b, x, y):
    c = core.fitted(kinds.start(kind, slew_from=a, slew_to=b))
    lim = core.sizes(c).limits

    def off(q, t):
        return math.hypot(*(np.array(core.hook_point(c, q, t, 0.0))[:2] - (x, y)))

    nearest = min(off(q, t) for q in np.linspace(*lim["bridge"], 46) for t in np.linspace(*lim["trolley"], 25))
    assert off(*core.joint_values(c, (x, y, 1.0))[:2]) < nearest + 0.05


ZONE_CASES = [("JIB_PILLAR", dict(capacity_t=5, reach=10, height=12, slew_from=-170, slew_to=190, control="PENDANT")),
              ("JIB_PILLAR", dict(capacity_t=0.25, reach=2, height=2, slew_from=0, slew_to=360, control="RADIO")),
              ("JIB_WALL", dict(capacity_t=5, reach=2, height=3, control="RADIO")),
              ("JIB_WALL", dict(capacity_t=1, reach=10, height=12, slew_from=0, slew_to=5, control="PENDANT")),
              ("GANTRY", dict(capacity_t=50, span=35, height=20, cant_low=99, control="PENDANT", girders=2)),
              ("GANTRY", dict(capacity_t=1, span=4, height=6, cant_high=99, travel="TYRES", control="PENDANT")),
              ("SEMI_GANTRY", dict(capacity_t=50, span=12, rail_z=8, supports="COLUMNS", control="PENDANT"))]


@pytest.mark.parametrize("kind,kw", ZONE_CASES)
def test_every_part_is_in_a_zone(kind, kw):
    assert outside_zones(crane(kind, **kw)) == {}


@pytest.mark.parametrize("kind", GANTRIES)
def test_the_remotes_stand_is_in_a_zone(kind):
    assert outside_zones(kinds.start(kind, control="RADIO")) == {}


@pytest.mark.parametrize("q", [1, 10])
def test_a_low_cranes_pendant_is_in_a_zone(q):
    assert outside_zones(crane("SEMI_GANTRY", capacity_t=q, span=35, girders=1, rail_z=0, control="PENDANT")) == {}


def test_the_envelope_holds_a_small_gantrys_pendant():
    c = crane("GANTRY", capacity_t=10, span=4, girders=2, height=2.5, walkway="NO", control="PENDANT")
    x = max(corners(p, np.eye(4))[:, 0].max() for p in core.parts(c)["pendant"])
    assert x + core.sizes(c).limits["bridge"][1] <= core.envelope(c).x1 + 1e-4


def test_budget_at_the_extremes():
    for kind, kw in ZONE_CASES + [("GANTRY", k) for k in GANTRY_CASES]:
        ps = core.parts(crane(kind, **kw))
        n = sum(p.triangles for g, pp in ps.items() for p in pp if g != "runway" or kind in JIBS)
        assert n < 40_000, (kind, kw, n)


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
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def mods():
    from fresing_render.blender import build, joints, workshop_crane as wc
    return wc, joints, build


def upd():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def put(sc, root, *values):
    wc, joints, _ = mods()
    for k, v in zip(KEYS, values):
        joints.set_value(wc.joint(sc, root, k), v)
    upd()


def values(sc, root) -> list:
    wc, joints, _ = mods()
    return [joints.get_value(wc.joint(sc, root, k)) for k in KEYS]


def drawn(ob):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    ev.to_mesh_clear()
    m = np.array(ob.matrix_world)
    return v.reshape(-1, 3).astype(float) @ m[:3, :3].T + m[:3, 3]


def check(sc, root):
    """Every part of the crane is drawn where the core's shape is at the joints' values; limits, hook and rope too."""
    from fresing_render.blender import crane_chain
    wc, joints, _ = mods()
    upd()
    c, have = wc.crane_of(root), wc.objects(root)
    v, r, parts = values(sc, root), np.array(root.matrix_world), core.parts(c)
    assert {k for k in have if "/" in k} == {f"{g}/{p.name}" for g, pp in parts.items() for p in pp}
    m = moves(c, *v)
    for g, pp in parts.items():
        for p in pp:
            want = corners(p, r @ m[g], 0.0) if p.moves is None else corners(p, m[g], v[2]) @ r[:3, :3].T + r[:3, 3]
            ob = have[f"{g}/{p.name}"]
            if crane_chain.told(ob).get("what") in ("feed", "carry"):
                continue                                         # (a trailing cable: test_workshop_crane_light_blender.py)
            with crane_chain.plain([ob]):                        # (a jib's chain, task 0831a: its tubes, not its links)
                assert np.abs(drawn(ob) - want).max() < 5e-4, (c.kind, g, p.name)
    for k, spec in zip(KEYS, core.rig(c)):
        j = wc.joint(sc, root, k)
        lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
        assert j.kind == spec["kind"] and j.use_limits and (lo, hi) == pytest.approx(spec["limits"], abs=1e-4)
    assert np.allclose(np.array(wc.hook_point(sc, root)), (r @ (*core.hook_point(c, *v), 1.0))[:3], atol=2e-4)
    if r[2, 2] > 0.9999:                                         # (rope_reach reads world heights: an upright crane)
        low, axis = wc.rope_reach(root)
        assert abs(low - axis) < 1e-3
    assert joints.free_moves(sc) == {}


def start(kind, **kw):
    return core.fitted(core.Crane(**kw)) if kind == "BRIDGE" else core.fitted(kinds.start(kind, **kw))


PLACE = Matrix.Translation((3, -2, 0.5)) @ Matrix.Rotation(2.0, 4, "Z") @ Matrix.Rotation(0.3, 4, "X") @ Matrix.Scale(2.5, 4)


def test_through_every_kind_and_back(scene):
    """One crane at a turned, tilted place (a scale is left out), remade through the kinds with its joints anywhere: the
    parts, limits, hook and rope are right each time, trolley and hoist keep name and value, nothing piles up."""
    wc, joints, _ = mods()
    r = random.Random(4)
    root = wc.make(scene, start("JIB_WALL"), at=PLACE)
    check(scene, root)
    first = {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "shape_keys", "collections", "images")}
    was = "JIB_WALL"
    for kind in ("JIB_PILLAR", "GANTRY", "SEMI_GANTRY", "BRIDGE", "JIB_PILLAR", "JIB_WALL", "BRIDGE", "GANTRY", "JIB_WALL"):
        lim = core.sizes(wc.crane_of(root)).limits
        put(scene, root, *(r.uniform(*lim[k]) for k in KEYS))
        v0, n0 = values(scene, root), [wc.joint(scene, root, k).name for k in KEYS]
        wc.remake(scene, root, start(kind))
        check(scene, root)
        lim = core.sizes(wc.crane_of(root)).limits
        want = [min(max(v, lim[k][0]), lim[k][1]) for v, k in zip(v0, KEYS)]
        same = (was in JIBS) == (kind in JIBS)
        assert values(scene, root) == pytest.approx(want if same else [0.0, *want[1:]], abs=1e-4), (was, kind)
        n1 = [wc.joint(scene, root, k).name for k in KEYS]
        assert n0[1:] == n1[1:] and (n0[0] == n1[0] or not same) and len(scene.fresing.joints) == 3
        was = kind
    assert {k: len(getattr(bpy.data, k)) for k in first} == first
    wc.remove(scene, root)
    assert not any(len(getattr(bpy.data, k)) for k in first) and not len(scene.fresing.joints)
    assert not [m.name for m in bpy.data.materials if "plate" in m.name]


def test_names_the_user_gave_stay(scene):
    wc, _, _ = mods()
    root = wc.make(scene, start("JIB_PILLAR"))
    wc.objects(root)["bridge/Arm"].name = "My beam"
    wc.joint(scene, root, "bridge").name = "Swing"
    wc.joint(scene, root, "hoist").name = "Up down"
    wc.remake(scene, root, start("JIB_WALL", capacity_t=1))
    assert wc.objects(root)["bridge/Arm"].name == "My beam"
    assert wc.joint(scene, root, "bridge").name == "Swing" and wc.joint(scene, root, "hoist").name == "Up down"
    wc.remake(scene, root, start("GANTRY"))
    assert wc.joint(scene, root, "hoist").name == "Up down"
    check(scene, root)


@pytest.mark.parametrize("kind,to", [("JIB_PILLAR", "JIB_PILLAR"), ("JIB_WALL", "GANTRY"), ("GANTRY", "GANTRY"),
                                     ("SEMI_GANTRY", "JIB_WALL")])
def test_a_sub_assembly_deleted_by_hand_comes_back(scene, kind, to):
    wc, _, _ = mods()
    for group in ("runway", "bridge", "trolley", "hook"):
        root = wc.make(scene, start(kind), at=PLACE)
        upd()
        put(scene, root, 0.3, 0.3, 0.4)
        bpy.data.objects.remove(wc.objects(root)[group], do_unlink=True)
        upd()
        wc.remake(scene, root, start(to))
        check(scene, root)
        assert values(scene, root)[1:] == pytest.approx([0.3, 0.4], abs=1e-5)
        wc.remove(scene, root)
        assert not len(bpy.data.objects) and not len(scene.fresing.joints)


@pytest.mark.parametrize("kind,kw,to,kw2", [("JIB_WALL", {}, "JIB_WALL", dict(capacity_t=3, reach=6)),
                                            ("JIB_PILLAR", {}, "JIB_PILLAR", dict(reach=6)),
                                            ("GANTRY", {}, "SEMI_GANTRY", {})])
def test_lead_motion_pose_and_animation_after_a_remake(scene, tmp_path, kind, kw, to, kw2):
    """The crane's lead motion, a saved pose and a built animation still work with the crane made again."""
    from fresing_render.blender import animation, lead_motions, states, swing
    wc, joints, _ = mods()
    scene.fresing.out_folder = str(tmp_path)
    root = wc.make(scene, start(kind, **kw))
    upd()
    pick, place = ((2.2, -1.5, 0.9), (2.2, 1.5, 1.0)) if kind in JIBS else ((6, -1.5, 1), (12, 1.5, 1))
    lm = wc.lift_and_move(scene, root, Vector(pick), Vector(place), seconds=1.0)
    put(scene, root, 0.7, 0.4, 0.6)
    states.save_pose(scene, "P")
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "L", "25", 0
    lead_motions.add_step(scene, a, lm, 0, 100, start=0, seconds=1.0)
    animation.bake(scene, a)
    scene.frame_set(12)
    wc.remake(scene, root, start(to, **kw2))
    with swing.straight(scene):                      # (a new crane's load swings while built, task 0803c)
        check(scene, root)
    lm = lead_motions.find(scene, wc.LIFT_AND_MOVE)
    assert lead_motions.problems(scene, lm) == []
    animation.bake(scene, scene.fresing.animations[0])
    scene.frame_set(scene.frame_end)
    upd()
    lm = lead_motions.find(scene, wc.LIFT_AND_MOVE)
    assert {r.joint for r in lm.rows} == {wc.joint(scene, root, k).name for k in KEYS}
    with swing.straight(scene):
        check(scene, root)
    animation.clear_keys(scene)
    assert states.apply_pose(scene, "P")
    upd()
    assert values(scene, root) == pytest.approx([0.7, 0.4, 0.6], abs=1e-4)
    check(scene, root)


def _load(sc, root, to_joint=None):
    """A part of another model hanging in the crane's hook by a joint of the user's own."""
    wc, joints, build = mods()
    model = bpy.data.objects.new("Load model", None)
    me = bpy.data.meshes.new("Load")
    me.from_pydata([(0, 0, 0), (0.2, 0, 0), (0, 0.2, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new("Load", me)
    for o, kind, uid in ((model, "assembly", "L"), (ob, "part", "L/1")):
        sc.collection.objects.link(o)
        o[build.PROP_KIND], o[build.PROP_UID], o[build.PROP_NAME] = kind, uid, o.name
    model[build.PROP_ROOT] = True
    ob.parent = model
    upd()
    ob.matrix_world = Matrix.Translation(wc.hook_point(sc, root))
    for k in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
        build.set_mat(ob, k, ob.matrix_basis)
    upd()
    joints.create(sc, "ROTATE", [ob], wc.hook_point(sc, root), (0, 0, 1), name="Load turn",
                  base=wc.objects(root)["hook"] if to_joint is None else model)
    if to_joint is not None:
        joints.set_follows(sc, joints.find(sc, "Load turn"), to_joint, 1.0)
    upd()
    return ob


def test_a_load_on_the_hook_stays_when_the_joints_stay(scene):
    wc, joints, _ = mods()
    root = wc.make(scene, start("JIB_PILLAR"))
    ob = _load(scene, root)
    wc.remake(scene, root, start("JIB_PILLAR", capacity_t=3))
    assert joints.find(scene, "Load turn") is not None
    gap = ob.matrix_world.translation - wc.hook_point(scene, root)
    put(scene, root, 1.0, 0.5, 1.0)
    assert (ob.matrix_world.translation - wc.hook_point(scene, root)).length == pytest.approx(gap.length, abs=1e-3)


@pytest.mark.parametrize("kind,to,kw", [("JIB_WALL", "JIB_WALL", dict(capacity_t=3)), ("JIB_PILLAR", "GANTRY", {})])
def test_a_load_on_the_hook_stays_when_the_joints_are_made_again(scene, kind, to, kw):
    wc, joints, _ = mods()
    root = wc.make(scene, start(kind))
    _load(scene, root)
    wc.remake(scene, root, start(to, **kw))
    assert joints.find(scene, "Load turn") is not None
    # … and it still rides on the hook, wherever the crane goes
    upd()
    ob = joints.members(joints.find(scene, "Load turn"))[0]
    lim = core.sizes(wc.crane_of(root)).limits
    gap = ob.matrix_world.translation - wc.hook_point(scene, root)
    put(scene, root, 0.0, lim["trolley"][1], 0.5 * lim["hoist"][1])
    assert (ob.matrix_world.translation - wc.hook_point(scene, root) - gap).length < 1e-3


def test_a_follower_of_the_crane_keeps_following(scene):
    wc, joints, _ = mods()
    root = wc.make(scene, start("JIB_WALL"))
    _load(scene, root, wc.joint(scene, root, "trolley").name)
    assert joints.leader(scene, joints.find(scene, "Load turn")) is not None
    wc.remake(scene, root, start("JIB_WALL", capacity_t=3))
    assert joints.leader(scene, joints.find(scene, "Load turn")) is not None


@pytest.mark.parametrize("kind", NEW)
def test_two_cranes_saved_and_opened_again(scene, tmp_path, kind):
    """Rope and hook at both hoist limits, beside a second crane that stays put, saved, opened, remade, removed."""
    wc, joints, _ = mods()
    root = wc.make(scene, start(kind, capacity_t=5, cant_high=3, girders=2, hook_low=0),
                   at=Matrix.Translation((5, 30, 0)) @ Matrix.Rotation(1.1, 4, "Z"))
    other = wc.make(scene, start(kind))
    upd()
    assert len({j.name for j in scene.fresing.joints}) == 6
    lim = core.sizes(wc.crane_of(root)).limits
    for h in lim["hoist"]:
        put(scene, root, lim["bridge"][1], lim["trolley"][1], h)
        check(scene, root)
    assert values(scene, other) == pytest.approx([0, 0, 0], abs=1e-6)
    v, name = values(scene, root), root.name
    path = str(tmp_path / "cranes.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    root = bpy.data.objects[name]
    assert values(sc, root) == pytest.approx(v, abs=1e-5)
    check(sc, root)
    wc.remake(sc, root, start("GANTRY" if kind in JIBS else "JIB_WALL"))
    check(sc, root)
    for r in list(wc.cranes(sc)):
        wc.remove(sc, r)
    assert not any(len(x) for x in (bpy.data.objects, bpy.data.meshes, bpy.data.collections, bpy.data.images))


def test_lift_and_move_keeps_the_hook_free(scene):
    """The hook along the lead motion, between and past the legs: never through the crane."""
    from fresing_render.core import lead_motions as lm
    wc, _, _ = mods()
    for travel, cants in (("RAILS", (3, 3)), ("TYRES", (3, 3)), ("RAILS", (0, 3))):
        root = wc.make(scene, start("GANTRY", capacity_t=25, span=8, height=3, length=30, travel=travel, control="RADIO",
                                    cant_low=cants[0], cant_high=cants[1]))
        c = wc.crane_of(root)
        ps, lim = core.parts(c), core.sizes(c).limits
        still = bodies(ps["bridge"], {"Legs", "Sills", "Tyres", "Cable reel", "Power pack", "Travel drives", "Ladder"})
        hook = bodies(ps["hook"])
        for t0, t1 in ((lim["trolley"][0], lim["trolley"][1]), (0.0, lim["trolley"][1])):
            ends = [Vector(core.hook_point(c, b, t, lim["hoist"][1] if abs(t) < 1 else lim["hoist"][1] * 0.6))
                    for b, t in ((1.0, t0), (15.0, t1))]
            rows = wc.lift_rows(scene, root, *ends)
            names = {wc.joint(scene, root, k).name: k for k in KEYS}
            for pct in range(0, 101, 5):
                v = {names[n]: x for n, x in lm.values(rows, pct).items()}
                d = worst([x.at(moves(c, 0.0, v["trolley"], v["hoist"])["hook"]) for x in hook], still)
                assert d[0] < 2.0, (travel, cants, pct, v, d)
        wc.remove(scene, root)


def test_a_load_stays_where_it_is_when_the_crane_is_removed(scene):
    wc, joints, _ = mods()
    root = wc.make(scene, start("JIB_WALL"))
    ob = _load(scene, root)
    put(scene, root, 0.3, 0.5, 1.0)
    upd()
    at = ob.matrix_world.copy()
    wc.remove(scene, root)
    upd()
    assert not len(scene.fresing.joints) and ob.parent == bpy.data.objects["Load model"]
    assert max(abs(a - b) for ra, rb in zip(ob.matrix_world, at) for a, b in zip(ra, rb)) < 1e-5
