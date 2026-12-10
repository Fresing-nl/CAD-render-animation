"""Task 0617 – the overhead crane, tested by an agent that did not write it.

Written from the brief (tasks/0617-workshop-crane.md) and the promises in the docstrings of
``core/workshop_crane.py`` and ``blender/workshop_crane.py`` – not from the author's tests. Plain tests hold today;
a test under a comment "Was FAULT n: …" shows a fault that was found (18 in all) and has been fixed since: the marks
``xfail(strict=True)`` they carried came off as each fix went in. FAULT 1–16 were found on the first code and fixed while this file was written: their
tests are plain now, each under a comment "Was FAULT n: …" with what was measured. FAULT 17 and 18 are still open.

How pieces are compared: the core's shapes are triangle meshes at the rig's zero. A moving group is shifted by its
joint values (bridge +x, trolley +y, hook −z) and tested against the others with Blender's BVH trees; how deep one
solid is inside another = the distance to the other's surface of a corner that three skew rays all call "inside".
"""
from __future__ import annotations

import itertools
import json
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import workshop_crane as core  # noqa: E402

NAN = float("nan")
INF = float("inf")


# ----------------------------------------------------------------------------------------------------------------------
# helpers without Blender's data
# ----------------------------------------------------------------------------------------------------------------------

def crane(**kw) -> core.Crane:
    return core.fitted(core.Crane(**kw))


def piece(ps: dict, group: str, name: str):
    return next(p for p in ps[group] if p.name == name)


def look_verts(p, look: str) -> np.ndarray:
    """The corners of a piece's triangles with this look."""
    if look not in p.looks:
        return np.zeros((0, 3))
    return p.mesh.v[p.mesh.t[p.slots == p.looks.index(look)].reshape(-1)]


def group_mesh(pieces) -> tuple:
    """(corners, triangles, the piece's name per triangle) of several pieces as one mesh."""
    vs, ts, names, off = [], [], [], 0
    for p in pieces:
        vs.append(p.mesh.v)
        ts.append(p.mesh.t + off)
        names += [p.name] * len(p.mesh.t)
        off += len(p.mesh.v)
    return np.concatenate(vs), np.concatenate(ts), names


def solids(v: np.ndarray, t: np.ndarray, tol: float = 1e-6) -> list:
    """The connected pieces of a mesh (corners welded by place): (closed?, signed volume, triangles, low, high)."""
    key = np.round(v / tol).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    tw = inv.reshape(-1)[t]
    parent = np.arange(tw.max() + 1)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b, c in tw.tolist():
        ra = find(a)
        parent[find(b)] = ra
        parent[find(c)] = ra
    roots = np.array([find(a) for a in tw[:, 0].tolist()])
    flat = (tw[:, 0] == tw[:, 1]) | (tw[:, 1] == tw[:, 2]) | (tw[:, 0] == tw[:, 2])
    out = []
    for r in np.unique(roots):
        sel = (roots == r) & ~flat
        if not sel.any():
            continue
        tt, tri = tw[sel], v[t[sel]]
        count = {}
        for a, b in np.concatenate((tt[:, [0, 1]], tt[:, [1, 2]], tt[:, [2, 0]])).tolist():
            count[(a, b)] = count.get((a, b), 0) + 1
        closed = all(count.get((b, a), 0) == n for (a, b), n in count.items())
        vol = float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0)
        pts = tri.reshape(-1, 3)
        out.append((closed, vol, len(tt), pts.min(axis=0), pts.max(axis=0)))
    return out


def tree(v: np.ndarray, t: np.ndarray) -> BVHTree:
    return BVHTree.FromPolygons(v.tolist(), t.tolist(), epsilon=0.0)


_RAYS = [Vector(d).normalized() for d in ((0.137, 0.291, 0.947), (0.911, -0.223, -0.345), (-0.301, -0.887, 0.351))]


def inside_depth(points: np.ndarray, tr: BVHTree) -> np.ndarray:
    """How deep each point is inside the solids of ``tr`` (0 = outside): inside only when rays along three skew
    directions all cross the surface an odd number of times."""
    out = np.zeros(len(points))
    for i, p in enumerate(points.tolist()):
        p = Vector(p)
        for d in _RAYS:
            n, o = 0, p.copy()
            while n < 200:
                hit = tr.ray_cast(o, d)
                if hit[0] is None:
                    break
                n += 1
                o = hit[0] + d * 1e-6
            if n % 2 == 0:
                break
        else:
            near = tr.find_nearest(p)
            out[i] = near[3] if near[0] is not None else 0.0
    return out


def _edge_points(v: np.ndarray, t: np.ndarray, tris: list, step: float = 0.01, cap: int = 1500) -> tuple:
    """Points along the edges of these triangles, about ``step`` apart, and the triangle each lies on."""
    tri = v[t[tris]]
    a, b = tri.reshape(-1, 3), np.roll(tri, -1, axis=1).reshape(-1, 3)
    n = np.clip(np.ceil(np.linalg.norm(b - a, axis=1) / step), 2, 48).astype(int)
    pts, own = [], []
    for k, (p, q, m) in enumerate(zip(a, b, n.tolist())):
        pts.append(p + (q - p) * (np.arange(1, m) / m)[:, None])
        own += [tris[k // 3]] * (m - 1)
    pts, own = np.concatenate(pts), np.array(own)
    if len(pts) > cap:
        sel = np.linspace(0, len(pts) - 1, cap).astype(int)
        pts, own = pts[sel], own[sel]
    return pts, own


def deepest(a: tuple, b: tuple, shift=(0.0, 0.0, 0.0), tb: BVHTree | None = None) -> tuple:
    """(depth in m, the two pieces' names) of the deepest point of ``a`` (moved by ``shift``) inside ``b`` or of
    ``b`` inside ``a``; (0.0, None) when they do not cut each other. The points: the corners of the triangles that
    cut each other and, when no corner is inside (a thin bar right through a box), points along their edges."""
    va = a[0] + np.asarray(shift, dtype=float)
    ta = tree(va, a[1])
    tb = tb or tree(b[0], b[1])
    pairs = ta.overlap(tb)
    if not pairs:
        return 0.0, None
    ia, ib = sorted({i for i, _ in pairs}), sorted({j for _, j in pairs})
    of_a, of_b = {}, {}
    for i, j in pairs:
        of_a.setdefault(i, set()).add(b[2][j])
        of_b.setdefault(j, set()).add(a[2][i])
    pa, pb = np.unique(a[1][ia].reshape(-1)), np.unique(b[1][ib].reshape(-1))
    da, db = inside_depth(va[pa], tb), inside_depth(b[0][pb], ta)
    best = (0.0, None)
    if len(da) and da.max() > best[0]:
        k = pa[da.argmax()]
        i = next(i for i in ia if k in a[1][i])
        best = (float(da.max()), (a[2][i], sorted(of_a[i])))
    if len(db) and db.max() > best[0]:
        k = pb[db.argmax()]
        j = next(j for j in ib if k in b[1][j])
        best = (float(db.max()), (b[2][j], sorted(of_b[j])))
    if best[0] < 0.001:
        ea, own_a = _edge_points(va, a[1], ia)
        eb, own_b = _edge_points(b[0], b[1], ib)
        da, db = inside_depth(ea, tb), inside_depth(eb, ta)
        if da.max() > best[0]:
            i = int(own_a[da.argmax()])
            best = (float(da.max()), (a[2][i], sorted(of_a[i])))
        if db.max() > best[0]:
            j = int(own_b[db.argmax()])
            best = (float(db.max()), (b[2][j], sorted(of_b[j])))
    return best


def touching(a: tuple, b: tuple, shift=(0.0, 0.0, 0.0)) -> int:
    """How many triangle pairs of the two meshes cut each other."""
    return len(tree(a[0] + np.asarray(shift, dtype=float), a[1]).overlap(tree(b[0], b[1])))


# ======================================================================================================================
# the core: choices
# ======================================================================================================================

RANGE = [dict(span=span, capacity_t=q, girders=g, rail_z=rz, supports=sup, control=ctl, walkway=walk)
         for (span, q, g), (rz, sup, ctl, walk) in zip(
             itertools.product((5.0, 9.0, 16.0, 24.0, 35.0), (1.0, 3.2, 10.0, 20.0, 50.0), (1, 2)),
             itertools.cycle(((2.5, "HALL", "PENDANT", "AUTO"), (6.5, "COLUMNS", "RADIO", "YES"),
                              (30.0, "HALL", "PENDANT", "NO"), (9.0, "COLUMNS", "PENDANT", "AUTO"))))]


def test_the_whole_range_builds_finite_meshes_inside_the_budget():
    """Spans 5–35 m, 1–50 t, one and two girders, every rail height, supports, control and walkway: shapes without
    an exception, without NaN, every triangle's corners there, every triangle a look, inside the triangle budget."""
    for kw in RANGE:
        c = crane(**kw)
        ps = core.parts(c)
        assert set(ps) <= set(core.GROUPS) and {"runway", "bridge", "trolley", "hook", "rope"} <= set(ps), kw
        assert ("pendant" in ps) == (c.control == "PENDANT"), kw
        own = 0
        for group, pieces in ps.items():
            assert pieces, (kw, group)
            for p in pieces:
                m = p.mesh
                assert len(m.t) > 0 and np.isfinite(m.v).all(), (kw, group, p.name)
                assert m.t.min() >= 0 and m.t.max() < len(m.v), (kw, group, p.name)
                assert len(p.slots) == len(m.t) and 0 <= p.slots.min() and p.slots.max() < len(p.looks), (kw, p.name)
                assert all(look in core.LOOKS or look in core.FIXED for look in p.looks), (kw, p.name, p.looks)
                assert p.triangles == len(m.t)
                own += p.triangles if group != "runway" else 0
        run = sum(p.triangles for p in ps["runway"])
        assert 10_000 < own <= core.BUDGET, (kw, own)
        assert run <= core.BUDGET_RUNWAY * c.length, (kw, run, c.length)
    c = crane(span=12.0)
    assert core.triangles(c) == sum(p.triangles for ps in core.parts(c).values() for p in ps)


def test_runway_false_leaves_only_the_runway_out():
    with_, without = core.parts(crane()), core.parts(crane(runway=False))
    assert "runway" in with_ and "runway" not in without
    for group in without:
        for a, b in zip(with_[group], without[group]):
            assert a.name == b.name and np.array_equal(a.mesh.v, b.mesh.v) and np.array_equal(a.mesh.t, b.mesh.t)


def test_parts_twice_give_the_same_arrays():
    c = core.Crane(span=22.0, capacity_t=32.0, walkway="YES", supports="COLUMNS")
    a, b = core.parts(c), core.parts(c)
    assert list(a) == list(b)
    for group in a:
        assert [p.name for p in a[group]] == [p.name for p in b[group]]
        for p, q in zip(a[group], b[group]):
            assert np.array_equal(p.mesh.v, q.mesh.v) and np.array_equal(p.mesh.t, q.mesh.t)
            assert np.array_equal(p.slots, q.slots) and p.looks == q.looks


def test_fitted_brings_every_choice_into_its_range():
    c = core.fitted(core.Crane(span=400.0, capacity_t=0.0, rail_z=-3.0, girders=7, supports="SKY", control="VOICE",
                               walkway="MAYBE", kind="GANTRY", bay=99.0, pendant_at=5.0, length=0.1, hook_low=-4.0))
    s = core.sizes(c)
    assert c.span == 35.0 and c.capacity_t == 1.0 and c.rail_z == 2.5 and c.girders == 2
    assert (c.supports, c.control, c.walkway, c.kind) == ("HALL", "PENDANT", "AUTO", "BRIDGE")
    assert c.bay == 12.0 and c.pendant_at == 1.0 and c.length == pytest.approx(s.min_length)
    assert 0.0 <= c.hook_low <= 0.3                               # down to the floor (the hook's own body above it)
    assert core.problems(c) == []
    assert core.problems(core.Crane(span=400.0)) and core.problems(core.Crane(capacity_t=80.0))
    assert core.problems(core.Crane(girders=3)) and core.problems(core.Crane(rail_z=1.0))
    assert core.problems(core.Crane(length=0.5)) and core.problems(core.Crane(hook_low=20.0))
    for kw in RANGE:
        if kw["rail_z"] >= 6.5:
            assert core.problems(crane(**kw)) == [], kw
    high = crane(hook_low=99.0)                                 # a lowest hook near the top: 0.3 m of hoist
    s = core.sizes(high)
    assert high.hook_low == pytest.approx(s.hook_high - 0.3) and s.limits["hoist"] == pytest.approx((0.0, 0.3))
    assert core.problems(high) == [] and core.parts(high)["hook"]


def test_from_data_takes_old_new_and_odd_data():
    """Saved data: keys of a newer app are left out, missing keys take their start value, strings and wrong types
    never raise, every value lands in its range."""
    d = core.Crane(span=9.0, capacity_t=3.2, girders=1, control="RADIO", name="Bay 2").to_data()
    assert core.Crane.from_data(d).to_data() == core.fitted(core.Crane(**{k: v for k, v in d.items()
                                                                          if k != "version"})).to_data()
    assert json.loads(json.dumps(d)) == d                                    # plain data
    assert core.Crane.from_data({}) == core.fitted(core.Crane())
    assert core.Crane.from_data(None) == core.fitted(core.Crane())
    old = {"span": 9.0, "capacity_t": 5.0}                                    # an old project: few keys
    assert core.Crane.from_data(old).span == 9.0 and core.Crane.from_data(old).control == "PENDANT"
    new = dict(d, jib_radius=4.0, version=99, slewing={"a": 1})               # a newer app's keys
    assert core.Crane.from_data(new).to_data() == core.Crane.from_data(d).to_data()
    odd = {"span": "12", "capacity_t": "5.5", "girders": "1", "rail_z": None, "supports": 7, "control": ["x"],
           "walkway": {}, "bay": "wide", "length": [3], "hook_low": "low", "kind": "GANTRY", "pendant_at": "0.2"}
    c = core.Crane.from_data(odd)                    # (a number typed as a text: read, or the start value – both fine)
    assert c.span in (12.0, 15.0) and c.capacity_t in (5.5, 10.0) and c.girders in (1, 2)
    assert c.pendant_at in (0.2, 0.85)
    assert (c.rail_z, c.kind, c.supports, c.control, c.walkway) == (6.5, "BRIDGE", "HALL", "PENDANT", "AUTO")
    assert core.problems(c) == []
    for key, v, want in (("span", -1e30, 5.0), ("span", 1e30, 35.0), ("capacity_t", 1e30, 50.0),
                         ("capacity_t", -1e30, 1.0), ("rail_z", 1e30, 30.0), ("girders", 10 ** 9, 2),
                         ("girders", -5, 1)):
        assert getattr(core.Crane.from_data({key: v}), key) == want, (key, v)
    core.parts(c)                                                             # and it can be built


def test_capacity_text_reads_like_a_plate():
    assert [core.capacity_text(t) for t in (1.0, 3.2, 10.0, 12.5, 12.35, 50.0)] == [
        "1 t", "3.2 t", "10 t", "12.5 t", "12.35 t", "50 t"]


def test_from_runway_follows_the_rails():
    c = core.from_runway((-4.0, 6.0), 2.0, 32.0, 7.0, capacity_t=5.0)
    assert c.span == 10.0 and c.length == 30.0 and c.rail_z == 7.0 and c.capacity_t == 5.0
    c = core.from_runway((6.0, -4.0), 32.0, 2.0, 7.0)                         # the other way round
    assert c.span == 10.0 and c.length == 30.0
    c = core.from_runway((0.0, 0.5), 0.0, 1.0, 7.0)                           # far too small: brought in range
    assert c.span == 5.0 and c.length >= core.sizes(c).min_length and core.problems(c) == []


# ======================================================================================================================
# the core: sizes, rig, hook and rope
# ======================================================================================================================

def test_sizes_look_like_real_cranes():
    """Bigger loads: a bigger hook, wheels and rope pull; longer spans: deeper girders (brief: real sizes)."""
    hooks = [core.sizes(core.Crane(capacity_t=q)).hook_a for q in (1, 3.2, 5, 10, 20, 32, 50)]
    assert hooks == sorted(hooks) and len(set(hooks)) == len(hooks)
    assert 0.05 < core.sizes(core.Crane(capacity_t=5.0)).hook_a < 0.08       # DIN 15401 no. 2.5–4: 56–71 mm
    assert 0.16 < core.sizes(core.Crane(capacity_t=50.0)).hook_a < 0.24
    for g in (1, 2):
        depth = [core.sizes(core.Crane(span=sp, girders=g)).girder_h for sp in (5, 10, 15, 20, 25, 30, 35)]
        assert depth == sorted(depth) and depth[-1] > 2.0 * depth[0], (g, depth)
        wheels = [core.sizes(core.Crane(capacity_t=q, girders=g)).wheel_d for q in (1, 5, 10, 20, 50)]
        assert wheels == sorted(wheels) and wheels[-1] > wheels[0]
    for q in (1.0, 3.2, 10.0, 20.0, 32.0, 50.0):
        s = core.sizes(core.Crane(capacity_t=q))
        assert s.falls in (2, 4, 8) and len(core.reeving(s)) == s.falls
        pull_t = q / s.falls
        assert 0.005 <= s.rope_d <= 0.032 and s.sheave_d >= 16.0 * s.rope_d, (q, s.rope_d, s.sheave_d)
        # a 1770 N/mm2 rope breaks at about 0.5 d2 kN (d in mm): at least 3.5 x the pull of one fall
        assert 0.5 * (s.rope_d * 1000.0) ** 2 >= 3.5 * pull_t * 9.81, (q, s.falls, s.rope_d)


def test_the_rig_is_three_stacked_slides_with_limits():
    for kw in RANGE[::3]:
        c = crane(**kw)
        s, rig = core.sizes(c), core.rig(c)
        assert [j["key"] for j in rig] == ["bridge", "trolley", "hoist"]
        assert [j["kind"] for j in rig] == ["SLIDE"] * 3
        assert [(j["on"], j["moves"]) for j in rig] == [("runway", "bridge"), ("bridge", "trolley"),
                                                         ("trolley", "hook")]
        assert [j["direction"] for j in rig] == [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, -1.0)]
        assert len({j["name"] for j in rig}) == 3 and all(j["name"].startswith(c.name) for j in rig)
        for j in rig:
            lo, hi = j["limits"]
            assert math.isfinite(lo) and math.isfinite(hi) and lo <= j["start"] <= hi and hi > lo, (kw, j)
            assert tuple(j["limits"]) == tuple(s.limits[j["key"]])
        assert s.limits["bridge"][0] == 0.0 and s.limits["hoist"][0] == 0.0
        assert s.limits["trolley"][0] == pytest.approx(-s.limits["trolley"][1])       # the hook's way is centred
        assert s.limits["trolley"][1] > 0.25 * c.span - 1.0, (kw, s.limits)           # and most of the span
        assert s.limits["hoist"][1] == pytest.approx(s.hook_high - c.hook_low)        # down to hook_low, no further


def test_hook_point_and_rope_length_follow_the_joints():
    c = crane(span=18.0, capacity_t=16.0)
    s = core.sizes(c)
    x, y, z = core.hook_point(c)
    assert (x, y, z) == (s.park, 0.0, s.hook_high)
    assert core.hook_point(c, 3.0, -2.0, 1.5) == (x + 3.0, -2.0, z - 1.5)
    assert core.hook_point(c, hoist=s.limits["hoist"][1])[2] == pytest.approx(c.hook_low)
    assert core.rope_length(c, 0.0) == pytest.approx(s.block_gap) and s.block_gap > 0.2
    assert core.rope_length(c, 2.5) - core.rope_length(c, 0.0) == pytest.approx(2.5)
    assert core.rope_value(0.0) > 0.01                                        # never a number near 0 (CLAUDE.md s. 8)
    assert core.rope_value(3.0) - core.rope_value(1.0) == pytest.approx(2.0 / core.ROPE_KEY)


def test_the_hook_hangs_under_the_trolley_and_its_seat_is_in_the_hook():
    for kw in RANGE[::2]:
        c = crane(**kw)
        s, ps = core.sizes(c), core.parts(c)
        hp = core.hook_point(c)
        block = piece(ps, "hook", "Hook block")
        hook = look_verts(block, "hook")
        trolley = np.concatenate([p.mesh.v for p in ps["trolley"]])
        assert trolley[:, 0].min() < hp[0] < trolley[:, 0].max() and trolley[:, 1].min() < hp[1] < trolley[:, 1].max()
        assert hook[:, 2].min() < hp[2] < hook[:, 2].max(), kw                # the seat lies inside the hook's height
        assert abs((hook[:, 0].min() + hook[:, 0].max()) / 2.0 - hp[0]) < s.hook_a, kw
        assert abs((hook[:, 1].min() + hook[:, 1].max()) / 2.0 - hp[1]) < s.hook_a, kw
        assert block.mesh.v[:, 2].max() < trolley[:, 2].max(), kw             # the block is below the trolley's top
        assert block.mesh.v[:, 2].max() <= s.z_rope + 1e-9, kw                # and below where the falls hang from


def test_every_fall_is_straight_and_ends_on_the_block_at_every_hoist_value():
    """The rope's shapes: one tube per fall with two rings – the top one stays, the lower one goes down with the
    hook (``moves``) – so a fall can only be straight; its length is ``rope_length``."""
    for q, g in ((1.0, 1), (5.0, 2), (10.0, 2), (16.0, 1), (32.0, 2), (50.0, 2), (50.0, 1)):
        c = crane(capacity_t=q, girders=g, span=20.0, rail_z=12.0)
        s, ps = core.sizes(c), core.parts(c)
        rope = piece(ps, "rope", "Hoist rope")
        v, mv = rope.mesh.v, rope.moves
        assert len(ps["rope"]) == 1 and mv.dtype == bool and len(mv) == len(v)
        ring = len(v) // (2 * s.falls)
        assert len(v) == 2 * ring * s.falls and mv.sum() == ring * s.falls
        block = piece(ps, "hook", "Hook block").mesh.v
        for h in (0.0, 0.37, s.limits["hoist"][1]):
            w = v - np.outer(mv, (0.0, 0.0, h))
            for f in range(s.falls):
                i0, i1, i2 = 2 * ring * f, 2 * ring * f + ring, 2 * ring * (f + 1)
                top, low = w[i0:i1], w[i1:i2]
                assert not mv[i0:i1].any() and mv[i1:i2].all()
                assert np.ptp(top[:, 2]) < 1e-9 and np.ptp(low[:, 2]) < 1e-9          # two flat rings
                assert top[:, 2].mean() == pytest.approx(s.z_rope)
                assert top[:, 2].mean() - low[:, 2].mean() == pytest.approx(core.rope_length(c, h))
                a, b = top.mean(axis=0), low.mean(axis=0)
                lean = math.degrees(math.atan2(math.hypot(b[0] - a[0], b[1] - a[1]), a[2] - b[2]))
                assert lean < 4.0, (q, g, h, f, lean)                 # (8 falls lean ~3 deg at the top: FAULT 15)
                # the lower end is inside the block's own outline, at its sheaves
                lo, hi = block.min(axis=0), block.max(axis=0)
                assert lo[0] - 1e-6 <= b[0] <= hi[0] + 1e-6 and lo[1] - 1e-6 <= b[1] <= hi[1] + 1e-6, (q, g, f)
                assert lo[2] - h < b[2] < hi[2] - h, (q, g, f, h)
        # the falls come in pairs round a sheave: rope centre lines one sheave diameter apart
        ends = np.array([b for _, b in core.reeving(s)])
        assert np.ptp(ends[:, 1]) == pytest.approx(s.sheave_d)


# ======================================================================================================================
# the core: shapes
# ======================================================================================================================

def test_the_shape_kit_makes_closed_solids_facing_out():
    m4 = core.T(0.3, -0.2, 1.0) @ core.R("x", 35.0)
    kit = {
        "box": core.box(0, 1, 0, 2, 0, 3), "box chamfer": core.box(-1, 1, -1, 1, 0, 0.5, chamfer=0.05),
        "box turned": core.box(0, 1, 0, 2, 0, 3).at(m4),
        "box mirrored": core.box(0, 1, 0, 2, 0, 3).at(core.SC(-1, 1, 1)),
        "cyl": core.cyl(0.2, 0.0, 0.5), "cyl chamfer": core.cyl(0.2, 0.0, 0.5, 16, chamfer=0.02),
        "ring": core.ring(0.3, 0.2, 0.0, 0.1), "ngon": core.ngon(0.1, 6, 0.0, 0.05), "bolt": core.bolt(0.02),
        "tube": core.tube(((0, 0, 0), (0, 0, 1), (0.5, 0, 1.5)), 0.05),
        "prism": core.prism(((0, 0), (1, 0), (1, 1), (0.5, 0.4), (0, 1)), 0.0, 0.3),
        "I": core.prism(core.i_outline(0.4, 0.2, 0.01, 0.02), 0.0, 2.0),
        "rounded": core.prism(core.rounded(0.4, 0.2, 0.05), 0.0, 0.1),
        "lathe": core.lathe(((0.0, 0.0), (0.2, 0.0), (0.1, 0.3), (0.0, 0.3))),
        "ext_x": core.ext_x(((0, 0), (1, 0), (0, 1)), 0.0, 2.0),
        "ext_y": core.ext_y(((0, 0), (1, 0), (0, 1)), 0.0, 2.0),
        "wheel": core._wheel(0.315, 0.07), "sheave": core._sheave(0.4, 0.014, 0.04), "motor": core._motor(0.1, 0.3),
        "gearbox": core._gearbox(0, 0.4, 0, 0.3, 0, 0.5), "cover": core._cover(0.1, 0.01),
    }
    for name, m in kit.items():
        assert np.isfinite(m.v).all(), name
        found = solids(m.v, m.t)
        assert found, name
        for closed, vol, n, lo, hi in found:
            assert closed, (name, n)
            assert vol > 0.0, (name, vol)
    assert solids(core.box(0, 1, 0, 2, 0, 3).v, core.box(0, 1, 0, 2, 0, 3).t)[0][1] == pytest.approx(6.0)
    can = core.cyl(1.0, 0.0, 1.0, 64)
    assert solids(can.v, can.t)[0][1] == pytest.approx(math.pi, rel=0.01)


@pytest.mark.parametrize("kw", [dict(), dict(girders=1), dict(span=35.0, capacity_t=50.0, walkway="YES"),
                                dict(span=5.0, capacity_t=1.0, girders=1, control="RADIO")])
def test_the_moving_parts_are_solids_facing_out(kw):
    """Every closed piece of the bridge, the trolley, the block and the pendant has its faces outward (a positive
    volume): an inside-out piece renders dark and is read wrongly by the clash check."""
    ps = core.parts(crane(**kw))
    for group in ("bridge", "trolley", "hook", "pendant"):
        for p in ps.get(group, ()):
            found = solids(p.mesh.v, p.mesh.t)
            assert found, (group, p.name)
            for closed, vol, n, lo, hi in found:          # (a rope lying in a sheave's groove welds into an open piece)
                assert not closed or vol > -1e-9, (group, p.name, vol, n, lo.round(3).tolist(), hi.round(3).tolist())


# Was FAULT 6: the end stops' gussets on the runway beams are inside-out (8 closed pieces of 12 triangles, look 'red',
# volume -0.0007 m3 each at 15 m / 10 t). Found on the first code, fixed by the author during the test session.
def test_the_runway_is_solids_facing_out():
    ps = core.parts(crane())
    for p in ps["runway"]:
        bad = [(round(vol, 6), n) for closed, vol, n, lo, hi in solids(p.mesh.v, p.mesh.t) if closed and vol < -1e-9]
        assert not bad, (p.name, bad)


def test_the_capacity_plates_read_from_outside():
    """Both plates face away from the girder, their text is not mirrored and not upside down."""
    for kw in (dict(), dict(girders=1), dict(girders=1, span=30.0, capacity_t=20.0), dict(span=30.0, capacity_t=50.0)):
        c = crane(**kw)
        s = core.sizes(c)
        g = piece(core.parts(c), "bridge", "Girders")
        assert "plate" in g.looks and g.mesh.uv is not None, kw
        tris = np.nonzero(g.slots == g.looks.index("plate"))[0]
        assert len(tris) >= 2, kw
        sides = set()
        for ti in tris:
            p, uv = g.mesh.v[g.mesh.t[ti]], np.asarray(g.mesh.uv[ti], dtype=float).reshape(3, 2)
            n = np.cross(p[1] - p[0], p[2] - p[0])
            n /= np.linalg.norm(n)
            d = np.linalg.solve(np.array([uv[1] - uv[0], uv[2] - uv[0]]), np.array([p[1] - p[0], p[2] - p[0]]))
            assert abs(n[0]) > 0.99, kw                                        # on the girder's side face
            assert n[0] * (p[:, 0].mean() - s.park) > 0.0, kw                  # facing away from the bridge's middle
            assert d[0] @ np.cross((0.0, 0.0, 1.0), n) > 0.0, kw               # u runs to the reader's right
            assert d[1][2] > 0.0, kw                                           # v runs up
            sides.add(n[0] > 0)
        assert sides == {True, False}, kw                                     # one plate on each side


# ======================================================================================================================
# the core: the crane on its runway, the trolley on its bridge
# ======================================================================================================================

FIT = [dict(span=span, capacity_t=q, girders=g, rail_z=rz, supports=sup, length=length)
       for (span, q, g), (rz, sup, length) in zip(
           itertools.product((5.0, 12.0, 25.0, 35.0), (1.0, 10.0, 50.0), (1, 2)),
           itertools.cycle(((6.5, "HALL", 30.0), (14.0, "COLUMNS", 0.0), (9.0, "HALL", 12.0))))]


def test_the_bridge_fits_between_the_end_stops_over_its_whole_travel():
    """At both limits the bridge's buffers stand at the end stops (never through them, never far short), nothing of
    the crane passes the runway's ends, and a runway as short as it may be still gives a travel."""
    for kw in FIT:
        c = crane(**kw)
        s, ps = core.sizes(c), core.parts(c)
        lo, hi = s.limits["bridge"]
        length = c.length
        assert length >= s.min_length and hi >= 0.0, kw
        rubber = look_verts(piece(ps, "bridge", "End carriages"), "rubber")
        stops = look_verts(piece(ps, "runway", "Runway beams"), "red")
        assert len(rubber) and len(stops), kw
        gap0 = rubber[:, 0].min() + lo - stops[stops[:, 0] < length / 2][:, 0].max()
        gap1 = stops[stops[:, 0] > length / 2][:, 0].min() - (rubber[:, 0].max() + hi)
        assert -1e-6 <= gap0 <= 0.2 and -1e-6 <= gap1 <= 0.2, (kw, gap0, gap1)
        moving = np.concatenate([p.mesh.v for g in ("bridge", "trolley", "hook", "rope", "pendant") if g in ps
                                 for p in ps[g]])
        beams = np.concatenate([p.mesh.v for p in ps["runway"]])
        assert moving[:, 0].min() + lo >= -1e-6 and moving[:, 0].max() + hi <= length + 1e-6, kw
        assert beams[:, 0].min() >= -0.02 and beams[:, 0].max() <= length + 0.02, kw   # (end plates: 6 mm)
        assert beams[:, 2].min() >= -1e-6, kw                                 # nothing of the runway under the floor
    for kw in (dict(), dict(span=35.0, capacity_t=50.0), dict(span=5.0, capacity_t=1.0, girders=1)):
        c = crane(length=0.0, **kw)                                           # the shortest runway: still a travel
        s = core.sizes(c)
        assert c.length == pytest.approx(s.min_length) and 0.4 <= s.limits["bridge"][1] <= 0.6, (kw, s.limits)


def test_the_bridge_wheels_stand_on_the_runway_rails():
    for kw in FIT:
        c = crane(**kw)
        s, ps = core.sizes(c), core.parts(c)
        rail = look_verts(piece(ps, "runway", "Runway rails"), "rail")
        assert rail[:, 2].max() == pytest.approx(c.rail_z, abs=1e-9), kw      # rail_z = the top of the rail
        for side in (-1.0, 1.0):                                              # the rails' centres: the span apart
            y = rail[rail[:, 1] * side > 0][:, 1]
            assert (y.min() + y.max()) / 2.0 == pytest.approx(side * c.span / 2.0, abs=1e-9), kw
        steel = look_verts(piece(ps, "bridge", "End carriages"), "steel")
        over = steel[np.abs(np.abs(steel[:, 1]) - c.span / 2.0) <= s.rail[0] / 2.0 + 0.0101]
        for side in (-1.0, 1.0):                                              # a wheel tread on both rails
            tread = over[over[:, 1] * side > 0][:, 2].min() - c.rail_z
            assert 0.0 <= tread <= 0.001, (kw, side, tread)                    # touching (TOUCH), never inside
        # at both ends of the travel the wheels are still over the rail
        wheels_x = over[over[:, 2] < c.rail_z + 0.01][:, 0]
        assert rail[:, 0].min() <= wheels_x.min() and wheels_x.max() + s.limits["bridge"][1] <= rail[:, 0].max(), kw


def test_the_crab_stays_on_its_rails_and_between_the_end_carriages():
    for kw in FIT:
        c = crane(**kw)
        s, ps = core.sizes(c), core.parts(c)
        lo, hi = s.limits["trolley"]
        trolley = np.concatenate([p.mesh.v for p in ps["trolley"]])
        inside = c.span / 2.0 - s.ec_w / 2.0                                  # the end carriages' inner faces
        assert trolley[:, 1].max() + hi <= inside and trolley[:, 1].min() + lo >= -inside, (kw, lo, hi)
        if c.girders == 1:
            continue
        frame = piece(ps, "trolley", "Trolley frame")
        rails = piece(ps, "bridge", "Crab rails")
        rail, red = look_verts(rails, "rail"), look_verts(rails, "red")
        steel = look_verts(frame, "steel")
        on = steel[np.abs(np.abs(steel[:, 0] - s.park) - s.gauge / 2.0) <= s.t_rail[0] / 2.0 + 0.0101]
        tread = on[:, 2].min() - rail[:, 2].max()
        assert 0.0 <= tread <= 0.001, (kw, tread)                             # the crab's wheels on the rail tops
        assert s.t_wheelbase / 2.0 + hi <= rail[:, 1].max() and -s.t_wheelbase / 2.0 + lo >= rail[:, 1].min(), kw
        rubber = look_verts(frame, "rubber")
        gap1 = red[red[:, 1] > 0][:, 1].min() - (rubber[:, 1].max() + hi)
        gap0 = rubber[:, 1].min() + lo - red[red[:, 1] < 0][:, 1].max()
        assert -1e-6 <= gap0 <= 0.3 and -1e-6 <= gap1 <= 0.3, (kw, gap0, gap1)


@pytest.mark.parametrize("kw", [dict(), dict(girders=1), dict(span=8.0, length=10.0, rail_z=5.0, supports="COLUMNS",
                                                              bay=5.0),
                                dict(span=30.0, capacity_t=50.0, walkway="YES"),
                                dict(span=6.0, capacity_t=2.0, girders=1)])
def test_the_hook_runs_clear_of_the_bridge_and_the_trolley(kw):
    """Nothing of the bridge (or the pendant) reaches where the block and the hook travel, at the hook's highest
    place and lower, anywhere along the trolley's way; the block does not touch its own trolley."""
    c = crane(**kw)
    s, ps = core.sizes(c), core.parts(c)
    hook = group_mesh(ps["hook"])
    fixed = group_mesh(ps["bridge"] + ps.get("pendant", []) + ps["runway"])
    lo, hi = s.limits["trolley"]
    for y in np.linspace(lo, hi, 5):
        for h in (0.0, 0.4, s.limits["hoist"][1]):
            assert touching(hook, fixed, (0.0, y, -h)) == 0, (kw, y, h)
    trolley = group_mesh(ps["trolley"])
    for h in (0.0, 0.05, s.limits["hoist"][1]):
        assert touching(hook, trolley, (0.0, 0.0, -h)) == 0, (kw, h)
    # the bridge itself does not cut its runway, wherever it stands
    bridge = group_mesh(ps["bridge"] + ps.get("pendant", []))
    runway = group_mesh(ps["runway"])
    for x in (0.0, s.limits["bridge"][1] / 2.0, s.limits["bridge"][1]):
        assert touching(bridge, runway, (x, 0.0, 0.0)) == 0, (kw, x)


def _trolley_sweep(c: core.Crane, others=("bridge",), step: float = 0.5, around=None) -> tuple:
    """The deepest cut between the trolley and the bridge's groups ``others`` over the trolley's travel."""
    s, ps = core.sizes(c), core.parts(c)
    trolley = group_mesh(ps["trolley"])
    fixed = group_mesh([p for g in others for p in ps[g]])
    tb = tree(fixed[0], fixed[1])
    lo, hi = s.limits["trolley"]
    if around is not None:
        lo, hi = max(lo, around - 0.6), min(hi, around + 0.6)
    worst = (0.0, None, 0.0)
    for y in [*np.arange(lo, hi, step).tolist(), hi]:
        depth, who = deepest(trolley, fixed, (0.0, y, 0.0), tb)
        if depth > worst[0]:
            worst = (depth, who, y)
    return worst


@pytest.mark.parametrize("kw", [dict(), dict(span=8.0, length=10.0, rail_z=5.0, supports="COLUMNS", bay=5.0),
                                dict(span=35.0, capacity_t=50.0, walkway="YES")])
def test_the_crab_crosses_the_bridge_without_cutting_it(kw):
    """The start crane, the tour's example and the biggest: the crab runs from stop to stop through nothing."""
    depth, who, y = _trolley_sweep(crane(**kw), ("bridge", "pendant"))
    assert depth < 0.002, (kw, round(depth, 4), who, round(y, 2))


# Was FAULT 2: on many double-girder cranes the crab's 'Hoist drive' runs through the bridge's cabinet 'Bridge
# electrics' (12 m / 20 t: corners 57–85 mm inside at trolley -2.8 … -2.3 m, the app's clash check says 150 mm; 22 m /
# 50 t: 0.12 at -3.9 m; 6 m / 16 t: 0.14 m; 6 m / 2 t with a walkway: 85 mm). Found on the first code, fixed by the
# author during the test session.
@pytest.mark.parametrize("kw", [dict(span=12.0, capacity_t=20.0), dict(span=22.0, capacity_t=50.0),
                                dict(span=6.0, capacity_t=16.0), dict(span=6.0, capacity_t=2.0, walkway="YES")])
def test_the_crab_crosses_the_bridge_without_cutting_it_other_sizes(kw):
    depth, who, y = _trolley_sweep(crane(**kw))
    assert depth < 0.002, (kw, round(depth, 4), who, round(y, 2))


# Was FAULT 3: a single-girder crane's trolley runs through the pendant's arm and cable where it passes them (12 m / 5
# t: 32 mm at trolley 4.2 m, pendant at 4.34 m; 12 m / 20 t: 95 mm; 28 m / 10 t: 23 mm; the app's clash check on 12 m
# / 5 t: 'Hoist drive x Pendant: frames 122-128, 36.6 mm deep'). Found on the first code, fixed by the author during
# the test session.
def test_the_hoist_passes_the_pendant():
    c = crane(span=12.0, capacity_t=5.0, girders=1)
    pendant_y = piece(core.parts(c), "pendant", "Pendant").mesh.v[:, 1].mean()
    depth, who, y = _trolley_sweep(c, ("pendant",), step=0.1, around=pendant_y)
    assert depth < 0.002, (round(depth, 4), who, round(y, 2))


# Was FAULT 17 (small): single girder, 5 m span at 8–50 t (rolled girder): a bracket of the bridge's conductor line
# ('Bridge electrics', 8 mm plate) cut the trolley's side plate ('Trolley frame') where it passes: 4.1 mm deep (5.1 at
# 20 t), e.g. 5 m / 10 t at trolley -0.19 m. Found by the independent test, fixed by the author after its report (the
# brackets lie on top of the girder's flange now).
@pytest.mark.parametrize("q", [10.0, 50.0])
def test_the_monorail_trolley_passes_the_conductor_lines_brackets(q):
    c = crane(span=5.0, capacity_t=q, girders=1)
    ps = core.parts(c)
    frame = group_mesh([piece(ps, "trolley", "Trolley frame")])
    line = group_mesh([piece(ps, "bridge", "Bridge electrics")])
    lo, hi = core.sizes(c).limits["trolley"]
    worst = max(deepest(frame, line, (0.0, float(y), 0.0)) for y in np.arange(lo, hi + 1e-9, 0.1))
    assert worst[0] < 0.002, (q, round(worst[0], 4), worst[1])


# Was FAULT 18 (small): double girder with a walkway at 50 t and 5–8 m span: at the end of the trolley's travel the
# crab's frame plate was 2.4–2.6 mm inside the walkway's 'Handrail' (5 m: trolley -0.37 m; 8 m: +-1.87 m). Found by the
# independent test, fixed by the author after its report (the handrail's ends close outside where the crab passes).
@pytest.mark.parametrize("span", [5.0, 8.0])
def test_the_crab_stops_short_of_the_handrail(span):
    c = crane(span=span, capacity_t=50.0, walkway="YES")
    ps = core.parts(c)
    assert core.sizes(c).walkway
    frame = group_mesh(ps["trolley"])
    rail = group_mesh([piece(ps, "bridge", "Handrail"), piece(ps, "bridge", "Walkway")])
    lo, hi = core.sizes(c).limits["trolley"]
    worst = max(deepest(frame, rail, (0.0, y, 0.0)) for y in (lo, hi))
    assert worst[0] < 0.002, (span, round(worst[0], 4), worst[1])


# Was FAULT 4: single girder with a shallow rolled girder (5 m at 1–10 t, 8 m at 1 t): the tube of the trolley's
# collector arm ('Trolley electrics') goes right through the bridge's conductor line ('Bridge electrics') at every
# trolley position: 20–38 triangle pairs cut, the tube 27 mm (5 m / 1 t), 17 mm (8 m / 1 t), 6 mm (5 m / 10 t) inside;
# 12 m / 5 t is clear. Found on the first code, fixed by the author during the test session.
@pytest.mark.parametrize("kw", [dict(span=5.0, capacity_t=1.0), dict(span=8.0, capacity_t=1.0),
                                dict(span=5.0, capacity_t=10.0)])
def test_the_collector_arm_is_outside_the_conductor_line(kw):
    c = crane(girders=1, **kw)
    ps = core.parts(c)
    arm = group_mesh([piece(ps, "trolley", "Trolley electrics")])
    line = group_mesh([piece(ps, "bridge", "Bridge electrics")])
    for y in (core.sizes(c).limits["trolley"][0], 0.0):
        depth, who = deepest(arm, line, (0.0, y, 0.0))
        assert touching(arm, line, (0.0, y, 0.0)) == 0 and depth < 0.002, (kw, y, round(depth, 4), who)


def test_the_collector_arm_is_outside_the_conductor_line_on_other_cranes():
    for kw in (dict(span=12.0, capacity_t=5.0, girders=1), dict(span=25.0, capacity_t=16.0, girders=1), dict(),
               dict(span=8.0, capacity_t=3.2)):
        ps = core.parts(crane(**kw))
        arm = group_mesh([piece(ps, "trolley", "Trolley electrics")])
        line = group_mesh([piece(ps, "bridge", "Bridge electrics")])
        assert touching(arm, line) == 0, kw


# Was FAULT 5 (small): single girder: the trolley wheels' flanges start 4 mm inside the edge of the girder's lower
# flange (xw = bl/2 - tread/2 - 0.004): corners of the wheels lie 1 mm inside the flange's edge and 11.6 mm (rolled) /
# 13.6 mm (box) below its top – in the steel. Found on the first code, fixed by the author during the test session.
@pytest.mark.parametrize("kw", [dict(span=12.0, capacity_t=5.0), dict(span=30.0, capacity_t=20.0)])
def test_the_monorail_wheels_do_not_cut_the_girder(kw):
    c = crane(girders=1, **kw)
    s = core.sizes(c)
    steel = look_verts(piece(core.parts(c), "trolley", "Trolley frame"), "steel")
    over = np.abs(steel[:, 0] - s.park) < s.girder_bl / 2.0 - 1e-4            # inside the lower flange's edges
    inside = steel[over & (steel[:, 2] > s.z_gb + 1e-4) & (steel[:, 2] < s.z_trail - 1e-4)]    # and in its thickness
    assert len(inside) == 0, (kw, len(inside), round(float(s.z_trail - inside[:, 2].min()), 4))


# ======================================================================================================================
# the core: faults in the choices
# ======================================================================================================================

# Was FAULT 1: big single-girder cranes on a low rail put the hook under the floor and problems() says nothing (35 m,
# 50 t, rail 2.5 m: hook_high -0.72 m, hook_low -1.02 m; 25 m / 50 t: -0.04; 22 m / 40 t: 0.25 with hook_low -0.05).
# Found on the first code, fixed by the author during the test session.
@pytest.mark.parametrize("kw", [dict(span=35.0, capacity_t=50.0, girders=1, rail_z=2.5),
                                dict(span=25.0, capacity_t=50.0, girders=1, rail_z=2.5),
                                dict(span=35.0, capacity_t=50.0, girders=1, rail_z=3.0)])
def test_the_hook_never_goes_below_the_floor(kw):
    c = crane(**kw)
    s = core.sizes(c)
    ok = c.hook_low >= 0.0 and s.hook_high >= c.hook_low and s.limits["hoist"][1] >= 0.0
    assert ok or core.problems(c), (kw, round(s.hook_high, 3), round(c.hook_low, 3), s.limits["hoist"])


# Was FAULT 1b: fitted() is not stable on those cranes: fitted(fitted(c)) != fitted(c) (hook_low -1.018 -> 0.0 for 35
# m / 50 t / single / rail 2.5 m), so a remake with the stored choices changes the crane. Found on the first code,
# fixed by the author during the test session.
def test_fitted_twice_is_fitted_once():
    for kw in (dict(span=35.0, capacity_t=50.0, girders=1, rail_z=2.5),
               dict(span=20.0, capacity_t=50.0, girders=1, rail_z=2.5)):
        c = crane(**kw)
        assert core.fitted(c) == c, (kw, c.hook_low, core.fitted(c).hook_low)


def test_fitted_twice_is_fitted_once_in_the_normal_range():
    for kw in RANGE:
        if kw["rail_z"] >= 6.5:
            c = crane(**kw)
            assert core.fitted(c) == c, kw


# Was FAULT 14: hook_low 0 is allowed and means the hook's SEAT on the floor: the hook's body is then under it (10 t:
# -0.08 m, 50 t: -0.18 m, 1 t single: -0.03). Found on the first code, fixed by the author during the test session.
def test_the_hook_body_stays_above_the_floor_at_hook_low_0():
    for kw in (dict(hook_low=0.0), dict(hook_low=0.0, capacity_t=50.0)):
        c = crane(**kw)
        s = core.sizes(c)
        body = piece(core.parts(c), "hook", "Hook block").mesh.v[:, 2].min() - s.limits["hoist"][1]
        assert body >= -1e-6, (kw, round(body, 3))


# Was FAULT 12: NaN / inf / wrong types in saved data: from_data keeps a NaN span, capacity_t or length and an inf
# length as they are (parts() then raises ValueError / OverflowError; problems() says nothing about the length);
# {'girders': inf} raises OverflowError; from_data([1, 2]) / 'abc' / 3 AttributeError. Found on the first code, fixed
# by the author during the test session.
@pytest.mark.parametrize("data", [{"span": NAN}, {"length": NAN}, {"capacity_t": NAN}, {"girders": INF},
                                  {"length": INF}, [1, 2], "abc", 3])
def test_from_data_never_raises(data):
    c = core.Crane.from_data(data)
    assert all(math.isfinite(getattr(c, k)) for k in ("span", "length", "rail_z", "capacity_t", "hook_low", "bay"))
    assert core.problems(c) == []


def test_a_very_long_runway_is_held_to_something_that_can_be_drawn():
    """No upper end to ``length`` is written down; whatever it is given, the shapes come out finite and the runway
    stays inside its budget per metre."""
    c = crane(length=400.0)
    ps = core.parts(c)
    assert sum(p.triangles for p in ps["runway"]) <= core.BUDGET_RUNWAY * c.length
    assert all(np.isfinite(p.mesh.v).all() for p in ps["runway"])


# Was FAULT 12b: a NaN rail height (or pendant_at, hook_low, bay) passes from_data / fitted, and parts() then makes
# meshes with NaN corners without an error (rail_z: 15 pieces) – make() would put them in the project. Found on the
# first code, fixed by the author during the test session.
@pytest.mark.parametrize("key", ["rail_z", "pendant_at", "hook_low", "bay"])
def test_nan_never_reaches_a_mesh(key):
    c = core.Crane.from_data({key: NAN})
    assert math.isfinite(getattr(c, key)), (key, getattr(c, key))
    for pieces in core.parts(c).values():
        for p in pieces:
            assert np.isfinite(p.mesh.v).all(), (key, p.name)


# Was FAULT 15 (brief: 'the falls stay plumb'): with 8 falls (above 20 t) four of them go from the upper sheaves at
# u_mid to the block at u_in / u_out: 27–35 mm sideways, 3.1 deg at the hook's highest place. Found on the first code,
# fixed by the author during the test session.
def test_the_falls_are_plumb():
    for q in (5.0, 10.0, 32.0, 50.0):
        s = core.sizes(core.Crane(capacity_t=q))
        for top, low in core.reeving(s):
            assert math.hypot(top[0] - low[0], top[1] - low[1]) < 1e-6, (q, s.falls, top, low)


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
    addon_utils.enable("cycles", default_set=True)
    return bpy.context.scene


def mods():
    from fresing_render.blender import build, clash, joints, workshop_crane as wc
    return wc, joints, build, clash


def upd() -> None:
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def world_verts(ob) -> np.ndarray:
    """The corners of the mesh as drawn (shape keys, drivers), in the world."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    ev.to_mesh_clear()
    m = np.array(ob.matrix_world)
    return v.reshape(-1, 3).astype(float) @ m[:3, :3].T + m[:3, 3]


def under(ob, root) -> bool:
    while ob is not None:
        if ob == root:
            return True
        ob = ob.parent
    return False


def set_joints(sc, root, **values) -> None:
    wc, joints, _, _ = mods()
    for key, v in values.items():
        joints.set_value(wc.joint(sc, root, key), v)
    upd()


def values_of(sc, root) -> list:
    wc, joints, _, _ = mods()
    return [joints.get_value(wc.joint(sc, root, k)) for k in ("bridge", "trolley", "hoist")]


def rope_gap(sc, root) -> float:
    """How far the drawn rope's lower end is from where it belongs: on the block's sheave axis, which is one fall's
    length (``core.rope_length``) below the rope's top, and moves with the block."""
    wc, joints, _, _ = mods()
    have = wc.objects(root)
    c = wc.crane_of(root)
    h = joints.get_value(wc.joint(sc, root, "hoist"))
    rope = world_verts(have["rope/Hoist rope"])
    return abs((rope[:, 2].max() - rope[:, 2].min()) - core.rope_length(c, h))


def block_top_to_rope_end(root) -> float:
    wc, _, _, _ = mods()
    have = wc.objects(root)
    return float(world_verts(have["hook/Hook block"])[:, 2].max() - world_verts(have["rope/Hoist rope"])[:, 2].min())


def counts() -> dict:
    return dict(objects=len(bpy.data.objects), meshes=len(bpy.data.meshes), keys=len(bpy.data.shape_keys),
                collections=len(bpy.data.collections), joints=len(bpy.context.scene.fresing.joints))


def expected_world(root, c: core.Crane, bridge=0.0, trolley=0.0, hoist=0.0) -> dict:
    """{object key: the core's corners moved by the joint values, in the world}."""
    shift = {"runway": (0.0, 0.0, 0.0), "bridge": (bridge, 0.0, 0.0), "pendant": (bridge, 0.0, 0.0),
             "trolley": (bridge, trolley, 0.0), "rope": (bridge, trolley, 0.0), "hook": (bridge, trolley, -hoist)}
    m = np.array(root.matrix_world)
    out = {}
    for group, pieces in core.parts(c).items():
        for p in pieces:
            v = p.mesh.v + np.asarray(shift[group])
            if p.moves is not None:
                v = v - np.outer(p.moves, (0.0, 0.0, hoist))
            out[f"{group}/{p.name}"] = v @ m[:3, :3].T + m[:3, 3]
    return out


# ----------------------------------------------------------------------------------------------------------------------
# make
# ----------------------------------------------------------------------------------------------------------------------

def test_make_gives_a_model_with_three_limited_slide_joints(scene):
    wc, joints, build, clash = mods()
    root = wc.make(scene)
    upd()
    c = wc.crane_of(root)
    s = core.sizes(c)
    assert wc.cranes(scene) == [root] and wc.is_crane(root) and root in build.model_roots(scene)
    have = wc.objects(root)
    for key in ("runway", "bridge", "trolley", "hook", "bridge/Girders", "bridge/End carriages",
                "trolley/Trolley frame", "hook/Hook block", "rope/Hoist rope", "pendant/Pendant",
                "runway/Runway beams", "runway/Runway rails"):
        assert key in have, (key, sorted(have))
    assert all(under(ob, root) for ob in have.values())
    assert {f"{g}/{p.name}" for g, ps in core.parts(c).items() for p in ps} == {k for k in have if "/" in k}
    js = [wc.joint(scene, root, k) for k in ("bridge", "trolley", "hoist")]
    assert all(j is not None for j in js) and len(scene.fresing.joints) == 3
    assert [j.name for j in js] == [spec["name"] for spec in core.rig(c)]
    for j, key in zip(js, ("bridge", "trolley", "hoist")):
        assert j.kind == "SLIDE" and j.use_limits, key
        assert (j.slide_min, j.slide_max) == pytest.approx(s.limits[key], abs=1e-5), key
        assert joints.get_value(j) == pytest.approx(0.0, abs=1e-6)
    # stacked: the trolley's joint rides on the bridge's, the hoist's on the trolley's
    assert under(js[1].frame, js[0].motion) and under(js[2].frame, js[1].motion)
    assert not under(js[0].frame, js[1].motion)
    assert joints.free_moves(scene) == {}
    # the parts are parts of the model: the app's own lists see them, the rope is left out of the clash check
    parts = [ob for ob in build.iter_parts(scene) if ob.type == "MESH"]
    assert {ob.name for ob in parts} >= {ob.name for k, ob in have.items() if "/" in k}
    uids = [ob[build.PROP_UID] for ob in have.values()] + [root[build.PROP_UID]]
    assert len(set(uids)) == len(uids)
    clashing = {ob.name for ob in clash.objects(scene)}
    assert have["rope/Hoist rope"].name not in clashing and have["hook/Hook block"].name in clashing
    for key, ob in have.items():
        if ob.type == "MESH":
            assert ob.material_slots and all(sl.material is not None for sl in ob.material_slots), key


def test_only_the_choices_are_saved(scene):
    """A project stores the crane's choices (JSON on the root) – nothing worked out: no arrays, no long texts."""
    wc, _, _, _ = mods()
    root = wc.make(scene, core.Crane(span=12.0, capacity_t=5.0, girders=1))
    upd()
    stored = json.loads(root[wc.TAG])
    assert stored == wc.crane_of(root).to_data() and stored["span"] == 12.0 and stored["girders"] == 1
    assert set(stored) == set(core.Crane().to_data())
    assert len(root[wc.TAG]) < 600
    for ob in [root, *wc.objects(root).values()]:
        holders = [ob] + ([ob.data] if ob.type == "MESH" else [])
        for holder in holders:
            for k in holder.keys():
                v = holder[k]
                size = len(v) if hasattr(v, "__len__") else 1
                assert size <= 64 or (holder is root and k == wc.TAG), (holder.name, k, size)
    for key, ob in wc.objects(root).items():
        assert isinstance(ob[wc.PART], str) and ob[wc.PART] == key
    # and the two keys are in the project's list of saved fields: the choices as a choice, the marks as names
    import pathlib
    fields = json.loads((pathlib.Path(__file__).parent / "data" / "compat" / "fields.json").read_text(encoding="utf-8"))

    def kind_of(node, key):
        if isinstance(node, dict):
            if key in node and isinstance(node[key], dict) and "kind" in node[key]:
                return node[key]["kind"]
            return next((k for k in (kind_of(v, key) for v in node.values()) if k), None)
        return None

    assert kind_of(fields, wc.TAG) == "choice" and kind_of(fields, wc.PART) == "name"


def test_the_drawn_crane_is_the_cores_crane_at_any_place_and_any_joint_values(scene):
    """A crane made turned and moved: every part is where the core's shapes are, at the rig's zero, at the limits
    and in between; the joints move along the crane's own axes; hook_point is the hook's seat."""
    wc, joints, _, _ = mods()
    at = Matrix.Translation((30.0, 10.0, 2.0)) @ Matrix.Rotation(math.radians(37.0), 4, "Z")
    root = wc.make(scene, core.Crane(span=10.0, capacity_t=5.0, girders=1, length=16.0), at=at)
    upd()
    c = wc.crane_of(root)
    lim = core.sizes(c).limits
    have = wc.objects(root)
    assert np.allclose(np.array(root.matrix_world), np.array(at), atol=1e-6)
    for b, t, h in ((0.0, 0.0, 0.0), (lim["bridge"][1], lim["trolley"][0], lim["hoist"][1]),
                    (lim["bridge"][1] / 3.0, lim["trolley"][1], 1.234), (0.0, lim["trolley"][1], 0.0)):
        set_joints(scene, root, bridge=b, trolley=t, hoist=h)
        assert values_of(scene, root) == pytest.approx([b, t, h], abs=1e-5)
        for key, want in expected_world(root, c, b, t, h).items():
            got = world_verts(have[key])
            assert len(got) == len(want), key
            assert np.abs(got - want).max() < 2e-4, (key, (b, t, h), float(np.abs(got - want).max()))
        seat = np.array(at) @ np.array((*core.hook_point(c, b, t, h), 1.0))
        assert np.allclose(np.array(wc.hook_point(scene, root)), seat[:3], atol=1e-4)
        hook = world_verts(have["hook/Hook block"])
        assert np.linalg.norm(hook.mean(axis=0)[:2] - seat[:2]) < 0.5 and hook[:, 2].min() < seat[2] < hook[:, 2].max()
    assert joints.free_moves(scene) == {}


def test_the_joints_stop_at_their_limits(scene):
    """A value beyond a limit is held at the limit, and there the moving parts stand at – not through – the fixed
    ones: the bridge between the end stops and inside the runway, the trolley between the end carriages, the hook
    at its lowest height above the floor."""
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(span=9.0, capacity_t=10.0, length=14.0, rail_z=5.0))
    upd()
    c = wc.crane_of(root)
    s, ps = core.sizes(c), core.parts(c)
    have = wc.objects(root)
    set_joints(scene, root, bridge=1e6, trolley=1e6, hoist=1e6)
    assert values_of(scene, root) == pytest.approx([s.limits[k][1] for k in ("bridge", "trolley", "hoist")], abs=1e-5)
    stops = look_verts(piece(ps, "runway", "Runway beams"), "red")
    carriages = world_verts(have["bridge/End carriages"])
    moving = np.concatenate([world_verts(ob) for k, ob in have.items()
                             if ob.type == "MESH" and not k.startswith("runway")])
    assert carriages[:, 0].max() <= stops[stops[:, 0] > c.length / 2][:, 0].min() + 1e-4
    assert moving[:, 0].max() <= c.length + 1e-4
    trolley = np.concatenate([world_verts(ob) for k, ob in have.items() if k.startswith("trolley/")])
    assert trolley[:, 1].max() <= carriages[:, 1].max() - s.ec_w + 1e-4      # short of the +y end carriage
    assert world_verts(have["hook/Hook block"])[:, 2].min() >= 0.0
    assert wc.hook_point(scene, root).z == pytest.approx(c.hook_low, abs=1e-4)
    assert rope_gap(scene, root) < 1e-4
    set_joints(scene, root, bridge=-1e6, trolley=-1e6, hoist=-1e6)
    assert values_of(scene, root) == pytest.approx([s.limits[k][0] for k in ("bridge", "trolley", "hoist")], abs=1e-5)
    carriages = world_verts(have["bridge/End carriages"])
    moving = np.concatenate([world_verts(ob) for k, ob in have.items()
                             if ob.type == "MESH" and not k.startswith("runway")])
    assert carriages[:, 0].min() >= stops[stops[:, 0] < c.length / 2][:, 0].max() - 1e-4
    assert moving[:, 0].min() >= -1e-4
    trolley = np.concatenate([world_verts(ob) for k, ob in have.items() if k.startswith("trolley/")])
    assert trolley[:, 1].min() >= carriages[:, 1].min() + s.ec_w - 1e-4
    assert wc.hook_point(scene, root).z == pytest.approx(s.hook_high, abs=1e-4)
    assert joints.free_moves(scene) == {}


# ----------------------------------------------------------------------------------------------------------------------
# the rope
# ----------------------------------------------------------------------------------------------------------------------

def rope_driver(root):
    wc, _, _, _ = mods()
    keys = wc.objects(root)["rope/Hoist rope"].data.shape_keys
    drivers = list(keys.animation_data.drivers) if keys is not None and keys.animation_data else []
    return drivers[0].driver if drivers else None


def test_the_rope_follows_the_hook_by_a_simple_driver(scene):
    """At many hoist values the drawn rope ends on the block's sheave axis; what moves it is a driver Blender runs
    with "Auto Run Python Scripts" off (a simple expression on the hoist joint's value) – no handler, no Python."""
    wc, joints, _, _ = mods()
    root = wc.make(scene)
    upd()
    c = wc.crane_of(root)
    s = core.sizes(c)
    d = rope_driver(root)
    assert d is not None and d.type == "SCRIPTED" and d.is_simple_expression and d.is_valid, d and d.expression
    assert "." not in d.expression.replace("0.", "").replace(".0", "") and "(" not in d.expression, d.expression
    hoist = wc.joint(scene, root, "hoist")
    assert [v.targets[0].id for v in d.variables] == [hoist.motion]
    gap0 = block_top_to_rope_end(root)                                        # the sheave axis below the block's top
    assert 0.0 < gap0 < 0.6
    top0 = world_verts(wc.objects(root)["rope/Hoist rope"])[:, 2].max()
    for h in (0.0, 0.0004, 0.001, 0.013, 0.2, 1.0, 2.5, s.limits["hoist"][1] - 0.001, s.limits["hoist"][1]):
        set_joints(scene, root, hoist=h)
        assert rope_gap(scene, root) < 2e-4, (h, rope_gap(scene, root))
        assert block_top_to_rope_end(root) == pytest.approx(gap0, abs=2e-4), h
        rope = world_verts(wc.objects(root)["rope/Hoist rope"])
        assert rope[:, 2].max() == pytest.approx(top0, abs=1e-5), h           # the upper ends stay on the trolley
        want = expected_world(root, c, 0.0, 0.0, h)["rope/Hoist rope"]
        assert np.abs(rope - want).max() < 2e-4, h                            # every fall straight between its ends
    # the rope rides with the bridge and the trolley
    set_joints(scene, root, bridge=3.0, trolley=-2.0, hoist=1.5)
    want = expected_world(root, c, 3.0, -2.0, 1.5)["rope/Hoist rope"]
    assert np.abs(world_verts(wc.objects(root)["rope/Hoist rope"]) - want).max() < 2e-4


def test_the_rope_follows_after_a_remake_and_after_save_and_reopen(scene, tmp_path):
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(span=12.0, capacity_t=5.0, girders=1), at=(3.0, 2.0, 0.0))
    upd()
    for kw in (dict(span=20.0, capacity_t=32.0, girders=2, rail_z=10.0),
               dict(span=8.0, capacity_t=2.0, girders=1, rail_z=4.0), dict(capacity_t=50.0, rail_z=12.0)):
        wc.remake(scene, root, core.Crane(**kw))
        upd()
        c = wc.crane_of(root)
        for h in (0.0, 1.7, core.sizes(c).limits["hoist"][1]):
            set_joints(scene, root, hoist=h)
            want = expected_world(root, c, *values_of(scene, root))["rope/Hoist rope"]
            assert np.abs(world_verts(wc.objects(root)["rope/Hoist rope"]) - want).max() < 3e-4, (kw, h)
        d = rope_driver(root)
        assert d is not None and d.is_simple_expression and d.is_valid, kw
    wc.lift_and_move(scene, root, (8.0, 0.0, 1.0), (18.0, 4.0, 1.5))
    set_joints(scene, root, bridge=3.0, trolley=1.0, hoist=2.5)
    name, data, hook = root.name, wc.crane_of(root).to_data(), wc.hook_point(scene, root).copy()
    path = str(tmp_path / "crane.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    upd()
    root = bpy.data.objects[name]
    c = wc.crane_of(root)
    assert wc.cranes(sc) == [root] and c.to_data() == data
    assert values_of(sc, root) == pytest.approx([3.0, 1.0, 2.5], abs=1e-5)
    assert (wc.hook_point(sc, root) - hook).length < 1e-5
    assert [lm.name for lm in sc.fresing.lead_motions] == [wc.LIFT_AND_MOVE]
    d = rope_driver(root)
    assert d is not None and d.is_simple_expression and d.is_valid
    for h in (2.5, 0.0, 4.0):
        set_joints(sc, root, hoist=h)
        want = expected_world(root, c, 3.0, 1.0, h)["rope/Hoist rope"]
        assert np.abs(world_verts(wc.objects(root)["rope/Hoist rope"]) - want).max() < 3e-4, h
    wc.remake(sc, root, core.Crane(span=9.0, capacity_t=16.0))               # and it can still be changed
    upd()
    set_joints(sc, root, hoist=1.0)
    assert rope_gap(sc, root) < 3e-4 and joints.free_moves(sc) == {}


# ----------------------------------------------------------------------------------------------------------------------
# remake, remove
# ----------------------------------------------------------------------------------------------------------------------

REMAKES = [dict(girders=1), dict(girders=2, control="RADIO"), dict(span=5.0, capacity_t=1.0, girders=1),
           dict(span=35.0, capacity_t=50.0, girders=2, walkway="YES", supports="COLUMNS"),
           dict(span=35.0, capacity_t=50.0, girders=1, rail_z=12.0), dict(capacity_t=12.5),
           dict(capacity_t=3.2, walkway="YES"), dict()]


def test_remake_changes_the_crane_in_place_and_leaks_nothing(scene):
    """Single <-> double, pendant <-> radio, tiny <-> huge, again and again: the same objects under the same names,
    the same three joints, no more objects / meshes / shape keys / collections than at the start."""
    wc, joints, _, _ = mods()
    root = wc.make(scene)
    upd()
    names = {k: ob.name for k, ob in wc.objects(root).items()}
    pointers = {k: ob.as_pointer() for k, ob in wc.objects(root).items()}
    always = set(pointers)                                         # (crab rails, pendant: not on every crane)
    joint_names = [j.name for j in scene.fresing.joints]
    start = counts()
    for _ in range(2):
        for kw in REMAKES:
            assert wc.remake(scene, root, core.Crane(**kw)) == root
            upd()
            c = wc.crane_of(root)
            assert (c.span, c.capacity_t, c.girders) == (kw.get("span", 15.0), kw.get("capacity_t", 10.0),
                                                         kw.get("girders", 2))
            assert c.name == "Overhead crane"                                  # the crane keeps its name
            have = wc.objects(root)
            assert {k for k in have if "/" in k} == {f"{g}/{p.name}" for g, ps in core.parts(c).items() for p in ps}, kw
            assert [j.name for j in scene.fresing.joints] == joint_names, kw
            assert all(under(ob, root) for ob in have.values()), kw
            always &= set(have)
    assert counts() == start
    after = wc.objects(root)
    assert {k: ob.name for k, ob in after.items()} == names
    assert len(always) >= 15 and {"bridge/Girders", "hook/Hook block", "rope/Hoist rope", "bridge", "hook"} <= always
    assert {k: after[k].as_pointer() for k in always} == {k: pointers[k] for k in always}      # the very same objects
    assert [m.name for m in bpy.data.meshes if m.users == 0] == []
    assert joints.free_moves(scene) == {}
    c = wc.crane_of(root)
    want = expected_world(root, c)
    for key, ob in after.items():
        if ob.type == "MESH":
            assert np.abs(world_verts(ob) - want[key]).max() < 2e-4, key


def test_another_span_height_or_capacity_makes_no_new_objects(scene):
    """Brief: remake in place – no new objects on a change of span or height."""
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(walkway="NO"))
    upd()
    pointers = {k: ob.as_pointer() for k, ob in wc.objects(root).items()}
    frames = [(j.name, j.frame.as_pointer(), j.motion.as_pointer()) for j in scene.fresing.joints]
    for kw in (dict(span=22.0), dict(span=22.0, rail_z=11.0), dict(span=9.0, rail_z=4.0, capacity_t=5.0),
               dict(length=40.0)):
        kw = dict(kw, walkway="NO")                      # ("AUTO" adds a walkway and its handrail on the bigger ones)
        wc.remake(scene, root, core.Crane(**kw))
        upd()
        assert {k: ob.as_pointer() for k, ob in wc.objects(root).items()} == pointers, kw
        assert [(j.name, j.frame.as_pointer(), j.motion.as_pointer()) for j in scene.fresing.joints] == frames, kw
        c = wc.crane_of(root)
        want = expected_world(root, c)
        for key, ob in wc.objects(root).items():
            if ob.type == "MESH":
                assert np.abs(world_verts(ob) - want[key]).max() < 2e-4, (kw, key)


def test_remake_brings_the_joint_values_inside_the_new_limits(scene):
    wc, joints, _, _ = mods()
    root = wc.make(scene)
    upd()
    lim = core.sizes(wc.crane_of(root)).limits
    set_joints(scene, root, bridge=lim["bridge"][1], trolley=lim["trolley"][0], hoist=lim["hoist"][1])
    wc.remake(scene, root, core.Crane(span=5.0, length=8.0, rail_z=3.0, capacity_t=1.0))
    upd()
    c = wc.crane_of(root)
    new = core.sizes(c).limits
    assert new["bridge"][1] < lim["bridge"][1] and new["trolley"][0] > lim["trolley"][0]
    assert new["hoist"][1] < lim["hoist"][1]
    assert values_of(scene, root) == pytest.approx([new["bridge"][1], new["trolley"][0], new["hoist"][1]], abs=1e-5)
    for key in ("bridge", "trolley", "hoist"):
        j = wc.joint(scene, root, key)
        assert j.use_limits and (j.slide_min, j.slide_max) == pytest.approx(new[key], abs=1e-5)
    assert rope_gap(scene, root) < 2e-4
    want = expected_world(root, c, *values_of(scene, root))
    for key in ("hook/Hook block", "bridge/Girders", "trolley/Trolley frame"):
        assert np.abs(world_verts(wc.objects(root)[key]) - want[key]).max() < 2e-4, key
    # values inside the new limits are kept
    set_joints(scene, root, bridge=1.0, trolley=0.5, hoist=0.7)
    wc.remake(scene, root, core.Crane(span=20.0, capacity_t=20.0))
    upd()
    assert values_of(scene, root) == pytest.approx([1.0, 0.5, 0.7], abs=1e-5)


def test_remove_takes_the_crane_out(scene):
    wc, joints, build, _ = mods()
    before = counts()
    root = wc.make(scene, core.Crane(girders=1))
    upd()
    wc.remake(scene, root, core.Crane(capacity_t=20.0))
    upd()
    wc.remove(scene, root)
    upd()
    assert counts() == before
    assert wc.cranes(scene) == [] and build.model_roots(scene) == []
    assert [o.name for o in bpy.data.objects] == [] and [m.name for m in bpy.data.meshes] == []
    assert joints.free_moves(scene) == {}
    again = wc.make(scene)                                                    # and a new one can be made at once
    upd()
    assert again.name == "Overhead crane" and len(scene.fresing.joints) == 3


# Was FAULT 11: remove() leaves the rope's id in the scene's no-clash list (scene['fr_no_clash'] == ['fr-
# crane/1/rope/Hoist rope'] after it is gone). Found on the first code, fixed by the author during the test session.
def test_remove_leaves_no_scene_keys(scene):
    wc, _, _, clash = mods()
    before = list(scene.get(clash.NO_CLASH) or [])
    root = wc.make(scene)
    upd()
    wc.remove(scene, root)
    assert list(scene.get(clash.NO_CLASH) or []) == before


# Was FAULT 7: remake with runway=False deletes the 'Runway' sub-assembly the bridge's joint hangs on: the bridge is
# no longer under its root (a crane at x = 10: girders jump from x 11.05 to 1.05; hook_point is 10 m off the hook).
# Found on the first code, fixed by the author during the test session.
def test_remake_without_the_runway_keeps_the_crane_on_its_root(scene):
    wc, _, _, _ = mods()
    root = wc.make(scene, core.Crane(), at=(10.0, 5.0, 0.0))
    upd()
    x0 = world_verts(wc.objects(root)["bridge/Girders"])[:, 0].min()
    c = wc.crane_of(root)
    c.runway = False
    wc.remake(scene, root, c)
    upd()
    have = wc.objects(root)
    assert "runway/Runway beams" not in have
    assert all(under(ob, root) for ob in have.values()), [k for k, ob in have.items() if not under(ob, root)]
    assert world_verts(have["bridge/Girders"])[:, 0].min() == pytest.approx(x0, abs=1e-4)
    hook = world_verts(have["hook/Hook block"])
    seat = wc.hook_point(scene, root)
    assert abs(hook[:, 0].mean() - seat.x) < 0.5 and abs(hook[:, 1].mean() - seat.y) < 0.5


def test_a_crane_made_without_its_runway(scene):
    """A second crane on a runway another crane already has: no runway parts, still three joints, still on its root."""
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(runway=False), at=(10.0, 5.0, 0.0))
    upd()
    have = wc.objects(root)
    assert not [k for k in have if k.startswith("runway/")]
    assert all(under(ob, root) for ob in have.values()) and len(scene.fresing.joints) == 3
    c = wc.crane_of(root)
    set_joints(scene, root, bridge=2.0, trolley=1.0, hoist=1.0)
    want = expected_world(root, c, 2.0, 1.0, 1.0)
    for key, ob in have.items():
        if ob.type == "MESH":
            assert np.abs(world_verts(ob) - want[key]).max() < 2e-4, key
    assert joints.free_moves(scene) == {}


# Was FAULT 8: remake with another colour stores it but does not repaint: the parts stay in the group 'Crane paint'
# (RAL 1003) and an unused group 'Crane paint RAL 5010' is added; a crane MADE with RAL 5010 is blue. Found on the
# first code, fixed by the author during the test session.
def test_remake_with_another_colour_repaints_the_crane(scene):
    wc, _, build, _ = mods()
    blue = wc.make(scene, core.Crane(colour="RAL 5010"), at=(0.0, 40.0, 0.0))
    root = wc.make(scene)
    upd()
    c = wc.crane_of(root)
    c.colour = "RAL 5010"
    wc.remake(scene, root, c)
    upd()
    assert wc.crane_of(root).colour == "RAL 5010"
    a, b = wc.objects(root)["bridge/Girders"], wc.objects(blue)["bridge/Girders"]
    assert a.get(build.PROP_GROUP) == b.get(build.PROP_GROUP)
    assert a.material_slots[0].material == b.material_slots[0].material


# ----------------------------------------------------------------------------------------------------------------------
# several cranes
# ----------------------------------------------------------------------------------------------------------------------

def test_two_cranes_keep_apart(scene):
    wc, joints, build, _ = mods()
    one = wc.make(scene, core.Crane())
    two = wc.make(scene, core.Crane(girders=1, capacity_t=5.0, span=10.0),
                  at=Matrix.Translation((30.0, 10.0, 2.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Z"))
    upd()
    assert set(wc.cranes(scene)) == {one, two}
    assert one[build.PROP_NAME] != two[build.PROP_NAME] and one.users_collection != two.users_collection
    names = [j.name for j in scene.fresing.joints]
    assert len(names) == 6 and len(set(names)) == 6
    uids = [ob[build.PROP_UID] for r in (one, two) for ob in [r, *wc.objects(r).values()]]
    assert len(set(uids)) == len(uids)
    assert not set(wc.objects(one).values()) & set(wc.objects(two).values())
    # the second crane's joints move along ITS axes (turned a quarter), the first does not move
    hook1 = wc.hook_point(scene, one).copy()
    p0 = wc.hook_point(scene, two).copy()
    block = wc.objects(two)["hook/Hook block"]
    m0 = world_verts(block).mean(axis=0)
    for key, v, want in (("bridge", 4.0, (0.0, 4.0, 0.0)), ("trolley", 1.5, (-1.5, 4.0, 0.0)),
                         ("hoist", 2.0, (-1.5, 4.0, -2.0))):
        set_joints(scene, two, **{key: v})
        assert np.allclose(np.array(wc.hook_point(scene, two) - p0), want, atol=1e-4), key
        assert np.allclose(world_verts(block).mean(axis=0) - m0, want, atol=1e-4), key
    assert (wc.hook_point(scene, one) - hook1).length < 1e-6
    assert values_of(scene, one) == pytest.approx([0.0, 0.0, 0.0], abs=1e-6)
    # removing the first keeps the second working
    wc.remove(scene, one)
    upd()
    assert wc.cranes(scene) == [two] and len(scene.fresing.joints) == 3
    assert all(wc.joint(scene, two, k) is not None for k in ("bridge", "trolley", "hoist"))
    set_joints(scene, two, hoist=3.0)
    assert rope_gap(scene, two) < 2e-4
    assert np.allclose(np.array(wc.hook_point(scene, two) - p0), (-1.5, 4.0, -3.0), atol=1e-4)
    # a third crane takes free names
    three = wc.make(scene, core.Crane(), at=(0.0, -40.0, 0.0))
    upd()
    names = [j.name for j in scene.fresing.joints]
    assert len(set(names)) == 6 and three[build.PROP_NAME] != two[build.PROP_NAME]
    uids = [ob[build.PROP_UID] for r in (two, three) for ob in [r, *wc.objects(r).values()]]
    assert len(set(uids)) == len(uids)
    assert joints.free_moves(scene) == {}


def test_odd_names_still_give_a_working_crane(scene):
    wc, joints, build, _ = mods()
    made = [wc.make(scene, core.Crane(name=name, span=6.0, capacity_t=2.0, girders=1, length=8.0),
                    at=(0.0, 12.0 * i, 0.0))
            for i, name in enumerate(("Crane hall B " * 7, 'Crane "A" \\ [1]', ""))]
    upd()
    names = [j.name for j in scene.fresing.joints]
    assert len(names) == 9 and len(set(names)) == 9
    assert made[2][build.PROP_NAME] == "Overhead crane"
    for root in made:
        p0 = wc.hook_point(scene, root).copy()
        set_joints(scene, root, bridge=1.0, trolley=0.5, hoist=1.2)
        assert np.allclose(np.array(wc.hook_point(scene, root) - p0), (1.0, 0.5, -1.2), atol=1e-4)
        assert rope_gap(scene, root) < 2e-4
        y = 12.0 * made.index(root)
        lm = wc.lift_and_move(scene, root, (2.0, y, 1.0), (5.0, y + 1.0, 1.0))
        assert len({r.joint for r in lm.rows}) == 3
    assert joints.free_moves(scene) == {}


def test_a_stored_text_that_is_no_crane_reads_as_the_start_crane(scene):
    wc, _, _, _ = mods()
    root = wc.make(scene)
    for bad in ("not json", "", "null", "{}", '{"span": "wide", "girders": 1}', '{"jib": 3}'):
        root[wc.TAG] = bad
        c = wc.crane_of(root)
        assert core.problems(c) == [] and c.span == 15.0, bad


# Was FAULT 12c: crane_of() on a stored text that is JSON but no dict ('[1, 2]', '3') raises AttributeError; '{"span":
# NaN}' gives a crane with span nan. Found on the first code, fixed by the author during the test session.
@pytest.mark.parametrize("bad", ["[1, 2]", "3", '{"span": NaN}', '{"length": Infinity}'])
def test_a_stored_text_that_is_json_but_no_crane(scene, bad):
    wc, _, _, _ = mods()
    root = wc.make(scene)
    root[wc.TAG] = bad
    c = wc.crane_of(root)
    assert core.problems(c) == [] and math.isfinite(c.span) and math.isfinite(c.length)


# ----------------------------------------------------------------------------------------------------------------------
# the user changes things by hand
# ----------------------------------------------------------------------------------------------------------------------

def moves_right(sc, root) -> None:
    """The three joints move the hook, the block and the rope as the core says."""
    wc, _, _, _ = mods()
    c = wc.crane_of(root)
    set_joints(sc, root, bridge=0.0, trolley=0.0, hoist=0.0)
    p0 = wc.hook_point(sc, root).copy()
    set_joints(sc, root, bridge=2.0, trolley=1.0, hoist=1.7)
    assert np.allclose(np.array(wc.hook_point(sc, root) - p0), (2.0, 1.0, -1.7), atol=1e-4)
    want = expected_world(root, c, 2.0, 1.0, 1.7)
    have = wc.objects(root)
    for key in ("bridge/Girders", "trolley/Trolley frame", "hook/Hook block", "rope/Hoist rope"):
        assert np.abs(world_verts(have[key]) - want[key]).max() < 3e-4, key


@pytest.mark.parametrize("key", ["trolley", "bridge"])
def test_a_joint_the_user_removed_comes_back_at_remake(scene, key):
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(), at=(3.0, 2.0, 0.0))
    upd()
    joints.remove(scene, wc.joint(scene, root, key))
    upd()
    assert wc.joint(scene, root, key) is None
    wc.remake(scene, root, wc.crane_of(root))
    upd()
    assert len(scene.fresing.joints) == 3 and len({j.name for j in scene.fresing.joints}) == 3
    lim = core.sizes(wc.crane_of(root)).limits
    j = wc.joint(scene, root, key)
    assert j is not None and j.kind == "SLIDE" and j.use_limits
    assert (j.slide_min, j.slide_max) == pytest.approx(lim[key], abs=1e-5)
    moves_right(scene, root)
    assert joints.free_moves(scene) == {}


# Was FAULT 9: the user removes the hoist joint, remake brings the joint back but not the rope's driver (0 drivers on
# its shape keys): at hoist 1.7 m the rope ends 1.7 m above the block (7.56 against 6.06 + 0.20). Found on the first
# code, fixed by the author during the test session.
def test_the_hoist_joint_the_user_removed_comes_back_with_its_rope(scene):
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(), at=(3.0, 2.0, 0.0))
    upd()
    joints.remove(scene, wc.joint(scene, root, "hoist"))
    upd()
    wc.remake(scene, root, wc.crane_of(root))
    upd()
    assert wc.joint(scene, root, "hoist") is not None and len(scene.fresing.joints) == 3
    set_joints(scene, root, hoist=1.7)
    assert rope_gap(scene, root) < 2e-4, rope_gap(scene, root)
    assert rope_driver(root) is not None


def test_a_joint_the_user_renamed_is_still_the_cranes(scene):
    wc, joints, _, _ = mods()
    root = wc.make(scene)
    upd()
    j = wc.joint(scene, root, "hoist")
    old = j.name
    j.name = "My hoist"
    joints.rename(scene, j, old)
    upd()
    wc.remake(scene, root, core.Crane(girders=1, rail_z=9.0))
    upd()
    assert sorted(x.name for x in scene.fresing.joints) == ["My hoist", "Overhead crane bridge",
                                                            "Overhead crane trolley"]
    assert wc.joint(scene, root, "hoist").name == "My hoist"
    moves_right(scene, root)
    lm = wc.lift_and_move(scene, root, (5.0, -3.0, 1.0), (15.0, 3.0, 1.0))
    assert [r.joint for r in lm.rows].count("My hoist") == 2


@pytest.mark.parametrize("key", ["bridge/Girders", "rope/Hoist rope", "hook/Hook block"])
def test_a_part_the_user_deleted_comes_back_at_remake(scene, key):
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(), at=(3.0, 2.0, 0.0))
    upd()
    n = len(wc.objects(root))
    bpy.data.objects.remove(wc.objects(root)[key], do_unlink=True)
    upd()
    wc.remake(scene, root, wc.crane_of(root))
    upd()
    have = wc.objects(root)
    assert len(have) == n and key in have and all(under(ob, root) for ob in have.values())
    assert len(scene.fresing.joints) == 3
    moves_right(scene, root)
    assert rope_driver(root) is not None and rope_driver(root).is_simple_expression


# Was FAULT 10: the user deletes a sub-assembly (the empty 'Trolley', 'Hook block' or 'Bridge'), remake makes it again
# but 7 / 1 / 14 objects are no longer under the root, a fourth joint ('… trolley 2', '… hoist 2', '… bridge 2')
# appears and the parts stand still when the crane moves. Found on the first code, fixed by the author during the test
# session.
@pytest.mark.parametrize("key", ["trolley", "hook", "bridge"])
def test_a_sub_assembly_the_user_deleted_comes_back_at_remake(scene, key):
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(), at=(3.0, 2.0, 0.0))
    upd()
    bpy.data.objects.remove(wc.objects(root)[key], do_unlink=True)
    upd()
    wc.remake(scene, root, wc.crane_of(root))
    upd()
    have = wc.objects(root)
    assert all(under(ob, root) for ob in have.values()), [k for k, ob in have.items() if not under(ob, root)]
    assert len(scene.fresing.joints) == 3, [j.name for j in scene.fresing.joints]
    moves_right(scene, root)


# ----------------------------------------------------------------------------------------------------------------------
# where the crane goes
# ----------------------------------------------------------------------------------------------------------------------

def test_make_at_a_point_or_a_matrix(scene):
    wc, _, _, _ = mods()
    a = wc.make(scene, core.Crane(runway=False), at=(1.0, 2.0, 3.0))
    b = wc.make(scene, core.Crane(runway=False), at=Vector((4.0, 5.0, 6.0)))
    m = Matrix.Translation((7.0, 8.0, 9.0)) @ Matrix.Rotation(1.0, 4, "Z")
    c = wc.make(scene, core.Crane(runway=False), at=m)
    d = wc.make(scene, core.Crane(runway=False))
    upd()
    assert a.matrix_world.translation == Vector((1.0, 2.0, 3.0))
    assert b.matrix_world.translation == Vector((4.0, 5.0, 6.0))
    assert np.allclose(np.array(c.matrix_world), np.array(m), atol=1e-6)
    assert np.allclose(np.array(d.matrix_world), np.eye(4), atol=1e-6)
    seat = np.array(core.hook_point(wc.crane_of(a))) + (1.0, 2.0, 3.0)
    assert np.allclose(np.array(wc.hook_point(scene, a)), seat, atol=1e-5)


# Was FAULT 13: make(at=...) says 'a point or a 4 x 4 matrix' but a NumPy 4 x 4 (what the core's own T() gives) or a
# nested list raises TypeError in mathutils.Vector. Found on the first code, fixed by the author during the test
# session.
@pytest.mark.parametrize("kind", ["numpy", "list"])
def test_make_at_a_matrix_that_is_no_mathutils_matrix(scene, kind):
    wc, _, _, _ = mods()
    m = core.T(5.0, 0.0, 0.0)
    root = wc.make(scene, core.Crane(runway=False), at=m if kind == "numpy" else m.tolist())
    upd()
    assert root.matrix_world.translation.x == pytest.approx(5.0)


# Was FAULT 13b: make(at=a matrix with a scale) is taken as it is: hook_point then moves twice as far as the hook
# (bridge 2 m: seat +4 m, block +2 m), and the rope passes the block (hoist 1.7 m at scale 2: the rope ends at 11.72
# m, the block's top is at 13.82 m). Found on the first code, fixed by the author during the test session.
def test_make_at_a_scaled_matrix(scene):
    wc, _, _, _ = mods()
    root = wc.make(scene, core.Crane(), at=Matrix.Scale(2.0, 4))
    upd()
    block = wc.objects(root)["hook/Hook block"]
    p0, m0 = wc.hook_point(scene, root).copy(), world_verts(block).mean(axis=0)
    set_joints(scene, root, bridge=2.0, trolley=1.0, hoist=1.7)
    seat, moved = np.array(wc.hook_point(scene, root) - p0), world_verts(block).mean(axis=0) - m0
    assert np.allclose(seat, moved, atol=1e-3), (seat.round(3).tolist(), moved.round(3).tolist())


def test_make_in_a_scene_that_is_not_the_one_shown(scene):
    wc, joints, build, _ = mods()
    other = bpy.data.scenes.new("Other hall")
    root = wc.make(other, core.Crane(span=8.0, capacity_t=3.2))
    upd()
    assert wc.cranes(other) == [root] and wc.cranes(scene) == []
    assert len(other.fresing.joints) == 3 and len(scene.fresing.joints) == 0
    assert all(wc.joint(other, root, k) is not None for k in ("bridge", "trolley", "hoist"))
    assert all(ob.name in other.objects for ob in wc.objects(root).values())


# ----------------------------------------------------------------------------------------------------------------------
# the lead motion
# ----------------------------------------------------------------------------------------------------------------------

def play(sc, root, lm, at) -> list:
    wc, _, _, _ = mods()
    lm.position = at
    upd()
    return [values_of(sc, root), np.array(wc.hook_point(sc, root))]


def test_lift_and_move_takes_the_hook_from_pick_to_place(scene):
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(), at=(3.0, 2.0, 0.0))
    upd()
    s = core.sizes(wc.crane_of(root))
    pick, place = (8.0, 0.0, 1.0), (18.0, 4.0, 1.5)
    lm = wc.lift_and_move(scene, root, pick, place)
    assert lm.name == wc.LIFT_AND_MOVE and lm.seconds == pytest.approx(12.0)
    names = {wc.joint(scene, root, k).name for k in ("bridge", "trolley", "hoist")}
    assert {r.joint for r in lm.rows} == names
    assert np.allclose(play(scene, root, lm, 0.0)[1], pick, atol=1e-3)        # the seat over the pick point
    assert np.allclose(play(scene, root, lm, 100.0)[1], place, atol=1e-3)     # and at the place point
    top = play(scene, root, lm, 50.0)
    assert top[0][2] == pytest.approx(0.5, abs=1e-3)                          # travels 0.5 m below its highest
    assert top[1][2] == pytest.approx(s.hook_high - 0.5, abs=1e-3)
    heights = []
    for at in range(0, 101, 4):
        vals, seat = play(scene, root, lm, float(at))
        for key, v in zip(("bridge", "trolley", "hoist"), vals):
            assert s.limits[key][0] - 1e-5 <= v <= s.limits[key][1] + 1e-5, (at, key, v)
        heights.append(seat[2])
        assert rope_gap(scene, root) < 3e-4, at
        if 28 <= at <= 72:                                                    # across: high, never lower than the ends
            assert seat[2] >= s.hook_high - 0.5 - 1e-3, at
        if at <= 24:                                                          # going up: still over the pick point
            assert np.allclose(seat[:2], pick[:2], atol=1e-3), at
    assert max(heights) == pytest.approx(s.hook_high - 0.5, abs=1e-3) and min(heights) >= 1.0 - 1e-3
    assert joints.free_moves(scene) == {}


def test_lift_and_move_with_points_the_crane_cannot_reach(scene):
    """Outside the reach, equal points, above the hook's highest place, an odd ``clear``: never an error, the joints
    stay inside their limits and every lead motion gets its own name."""
    wc, joints, _, _ = mods()
    root = wc.make(scene, core.Crane(), at=(3.0, 2.0, 0.0))
    upd()
    s = core.sizes(wc.crane_of(root))
    lim = s.limits
    made = []
    for pick, place, kw in (((-50.0, -50.0, -5.0), (500.0, 80.0, 100.0), {}), ((8.0, 2.0, 1.0), (8.0, 2.0, 1.0), {}),
                            ((8.0, 2.0, 50.0), (12.0, 2.0, 60.0), {}),
                            ((8.0, 0.0, 1.0), (18.0, 4.0, 1.5), dict(clear=-2.0)),
                            ((8.0, 0.0, 1.0), (18.0, 4.0, 1.5), dict(clear=99.0)),
                            ((8.0, 0.0, 1.0), (18.0, 4.0, 1.5), dict(seconds=0.0))):
        lm = wc.lift_and_move(scene, root, pick, place, **kw)
        made.append(lm.name)
        assert lm.seconds > 0.0
        for at in (0.0, 13.0, 50.0, 87.0, 100.0):
            vals, seat = play(scene, root, scene.fresing.lead_motions[lm.name], at)
            assert all(math.isfinite(v) for v in vals), (pick, at)
            for key, v in zip(("bridge", "trolley", "hoist"), vals):
                assert lim[key][0] - 1e-5 <= v <= lim[key][1] + 1e-5, (pick, at, key, v)
    assert len(set(made)) == len(made) and made[0] == wc.LIFT_AND_MOVE
    first = scene.fresing.lead_motions[made[0]]                               # outside: stopped at the limits
    assert play(scene, root, first, 0.0)[0] == pytest.approx([lim["bridge"][0], lim["trolley"][0],
                                                              lim["hoist"][1]], abs=1e-4)
    assert play(scene, root, first, 100.0)[0] == pytest.approx([lim["bridge"][1], lim["trolley"][1], 0.0], abs=1e-4)
    above = scene.fresing.lead_motions[made[2]]                               # above the top: the hook stays up
    assert play(scene, root, above, 0.0)[0][2] == pytest.approx(0.0, abs=1e-5)
    # after the crane is removed the lead motions that are left raise nothing
    wc.remove(scene, root)
    upd()
    for lm in scene.fresing.lead_motions:
        lm.position = 50.0
    upd()


# Was FAULT 16 (small): lift_and_move with a NaN in a point makes a lead motion whose rows are NaN: moving its slider
# sets the crane's joints to NaN. Found on the first code, fixed by the author during the test session.
def test_lift_and_move_with_a_nan_point(scene):
    wc, _, _, _ = mods()
    root = wc.make(scene, core.Crane(runway=False))
    upd()
    try:
        lm = wc.lift_and_move(scene, root, (NAN, 0.0, 1.0), (18.0, 4.0, 1.5))
    except ValueError:
        return                                                                # a plain refusal is fine
    for at in (0.0, 50.0, 100.0):
        assert all(math.isfinite(v) for v in play(scene, root, lm, at)[0]), at


def test_the_example_stands_over_what_is_in_the_project(scene):
    """The tour's crane: over the project's parts (none here: a 2 m box on the floor), its lead motion from one
    side to the other, the slider at 0 % with the hook over the pick point."""
    wc, joints, _, _ = mods()
    root, lm, pick, place = wc.set_up_example(scene)
    upd()
    c = wc.crane_of(root)
    s = core.sizes(c)
    assert (c.capacity_t, c.girders, c.supports) == (10.0, 2, "COLUMNS") and core.problems(c) == []
    assert lm.name == wc.LIFT_AND_MOVE and lm.position == 0.0
    assert pick.x < -1.0 and place.x > 1.0                                    # either side of the box
    assert np.allclose(np.array(wc.hook_point(scene, root)), np.array(pick), atol=1e-3)
    assert np.allclose(play(scene, root, lm, 100.0)[1], np.array(place), atol=1e-3)
    # the box (2 m high) stands under the hook's travel height and between the runway's columns
    assert s.hook_high - 0.5 > 2.0 + 0.5
    beams = world_verts(wc.objects(root)["runway/Runway beams"])
    assert beams[:, 0].min() < -1.0 and beams[:, 0].max() > 1.0 and beams[:, 1].min() < -1.0 and beams[:, 1].max() > 1.0
    assert joints.free_moves(scene) == {}
