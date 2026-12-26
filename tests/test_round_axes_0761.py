"""Task 0761: "is the part round all the way about this axis?" – the same answer as before, far cheaper, once per mesh.

Before 0761 Draw cable route ran ``core.paths.is_round`` over the whole mesh once per round face axis (up to 400) at
every new face under the mouse: minutes on a big part, ~4 s on a frame of 18,600 triangles. Now:

* ``is_round`` gives the same answer with a windowed count of the covered bins (the old facets x bins product is
  kept below as ``old_is_round``, frozen, and compared on hundreds of made-up shapes and axes);
* ``round_axes`` throws out every axis the part cannot be round about by a quick look at its outline and runs the
  exact test on the rest – the same answers as ``is_round`` axis by axis, never an axis dropped that is round;
* ``blender/round_parts.py`` keeps the answer per mesh (dropped when the mesh changes, never saved), works it out
  in steps, and a mouse move never works it out on a big mesh (``WAIT``);
* on the invented frame of ``pccheck/big_part.py`` (10 x 10 holes: ~18,600 triangles) moving the mouse over a dozen
  of its faces after the first click works the frame out once, not once per face (this failed before 0761).
"""

import math
import os
import subprocess
import sys

import numpy as np
import pytest

from fresing_render.core import paths as P

# ---------------------------------------------------------------------------
# the old exact test, frozen (core/paths.py at 0.2.593)
# ---------------------------------------------------------------------------


def old_is_round(verts, centre, axis, tris=None) -> bool:
    v = np.asarray(verts, dtype=np.float64).reshape(-1, 3)
    if len(v) < 6:
        return False
    a = P._unit(np.asarray(axis, dtype=np.float64).reshape(3))
    u, w = P._square(a)
    rel = v - np.asarray(centre, dtype=np.float64).reshape(3)
    z = rel @ a
    x, y = rel @ u, rel @ w
    rho = np.hypot(x, y)
    big = float(rho.max())
    if not big > 0.0 or not np.isfinite(big) or not np.isfinite(z).all():
        return False
    phi = np.arctan2(y, x)
    z0, z1 = float(z.min()), float(z.max())
    slices = 1 if z1 - z0 < 1e-9 * big else P.ROUND_SLICES
    thick = (z1 - z0) / slices
    edge = 1e-6 * (z1 - z0) + 1e-9 * big
    t = None if tris is None else np.asarray(tris).reshape(-1, 3).astype(np.int64)
    if t is not None and len(t):
        return _old_outside(t, np.stack([x, y], axis=1), z, rho, phi, z0, thick, slices, edge)
    far, whole = np.zeros(slices), np.zeros(slices, dtype=bool)
    for k in range(slices):
        here = (z >= z0 + k * thick - edge) & (z <= z0 + (k + 1) * thick + edge)
        if not here.any():
            continue
        far[k] = float(rho[here].max())
        if not far[k] > 1e-9 * big:
            continue
        ang = np.sort(phi[here][rho[here] >= far[k] * (1.0 - P.ROUND_TOL)])
        gap = max(float(np.diff(ang).max()) if len(ang) > 1 else 0.0, float(ang[0] - ang[-1]) + 2.0 * math.pi)
        whole[k] = gap <= P.ROUND_GAP
    if not whole.any():
        return False
    return bool((whole | (far <= far[whole].max() * (1.0 + P.ROUND_TOL))).all())


def _old_outside(t, flat, z, rho, phi, z0, thick, slices, edge) -> bool:
    corners = rho[t]
    mids = np.stack([np.linalg.norm(0.5 * (flat[t[:, k]] + flat[t[:, (k + 1) % 3]]), axis=1) for k in range(3)], axis=1)
    low = np.minimum(corners.min(axis=1), mids.min(axis=1))
    high = corners.max(axis=1)
    turn = 2.0 * np.pi
    d = np.mod(phi[t] - phi[t[:, :1]] + np.pi, turn) - np.pi
    start, wide = phi[t[:, 0]] + d.min(axis=1), d.max(axis=1) - d.min(axis=1)
    bins = 72
    pad = 0.5 * turn / bins
    mid = (np.arange(bins) + 0.5) * turn / bins
    lo = z0 + thick * np.arange(slices)
    zt = z[t]
    over = (zt.min(axis=1)[:, None] <= lo[None, :] + thick + edge) & (zt.max(axis=1)[:, None] >= lo[None, :] - edge)
    outer = np.where(over, high[:, None], 0.0).max(axis=0)
    reach = over & (low[:, None] >= P.ROUND_BAND * outer[None, :]) & (wide[:, None] < np.pi)
    cover = np.zeros((slices, bins))
    for k in range(0, len(t), 20000):
        part = slice(k, k + 20000)
        inside = np.mod(mid[None, :] - start[part, None] + pad, turn) <= wide[part, None] + 2.0 * pad
        cover += reach[part].T.astype(np.float32) @ inside.astype(np.float32)
    there = outer > 0.0
    if not there.any():
        return False
    good = (cover > 0.0).mean(axis=1) >= P.ROUND_SHARE
    return bool(good[there].mean() >= P.ROUND_SLICES_SHARE)


# ---------------------------------------------------------------------------
# made-up shapes (numpy meshes)
# ---------------------------------------------------------------------------

def tube(r=1.0, length=2.0, n=48, rings=6, sweep=2 * math.pi, start=0.0, r_in=0.0, caps=True):
    """A cylinder (or a sector of ``sweep``) along z from 0 to ``length``: its outside (and inside when ``r_in``)."""
    pts, tris = [], []

    def ring_surface(radius, flip):
        base = len(pts)
        cols = n + 1 if sweep < 2 * math.pi - 1e-9 else n
        for i in range(rings + 1):
            for j in range(cols):
                a = start + sweep * j / n
                pts.append((radius * math.cos(a), radius * math.sin(a), length * i / rings))
        for i in range(rings):
            for j in range(n):
                j2 = (j + 1) % cols
                a, b, c, d = base + i * cols + j, base + i * cols + j2, base + (i + 1) * cols + j2, base + (i + 1) * cols + j
                tris.extend([(a, b, c), (a, c, d)] if not flip else [(a, c, b), (a, d, c)])
    ring_surface(r, False)
    if r_in > 0.0:
        ring_surface(r_in, True)
    if caps:
        for zc in (0.0, length):
            base = len(pts)
            pts.append((0.0, 0.0, zc))
            for j in range(n + 1):
                a = start + sweep * j / n
                pts.append((r * math.cos(a), r * math.sin(a), zc))
            for j in range(n):
                tris.append((base, base + 1 + j, base + 2 + j))
    return np.array(pts, dtype=float), np.array(tris, dtype=np.int64)


def block(lo, hi):
    """A box's 12 triangles."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    v = np.array([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], dtype=float)
    f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
         (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return v, np.array(f, dtype=np.int64)


def join(*parts):
    vs, ts, base = [], [], 0
    for v, t in parts:
        vs.append(v)
        ts.append(t + base)
        base += len(v)
    return np.concatenate(vs), np.concatenate(ts)


def shapes(rng):
    """(name, verts, tris, turn, shift) – rollers, sheaves, sectors, lugs, plates, bars, thin discs; each also turned
    and moved (its own axis is z through its origin: after the move the axis ``turn @ z`` through ``shift``)."""
    out = [("roller", *tube()), ("disc", *tube(r=1.0, length=0.02, rings=1)),
           ("hollow", *tube(r=1.0, r_in=0.6)), ("sector 330", *tube(sweep=math.radians(330))),
           ("sector 300", *tube(sweep=math.radians(300))), ("sector 345", *tube(sweep=math.radians(345))),
           ("half", *tube(sweep=math.pi)), ("coarse", *tube(n=10, rings=2)),
           ("roller + lug", *join(tube(), block((0.9, -0.1, 1.8), (1.4, 0.1, 2.0)))),
           ("roller + bracket", *join(tube(), block((-1.2, -1.2, -0.3), (1.2, 1.2, 0.0)))),
           ("roller + long arm", *join(tube(), block((0.0, -0.1, 0.8), (3.0, 0.1, 1.2)))),
           ("plate", *block((-1.5, -1.0, 0.0), (1.5, 1.0, 0.05))), ("bar", *block((-0.2, -0.2, 0.0), (0.2, 0.2, 2.0))),
           ("two rollers", *join(tube(), (tube()[0] + (0.0, 0.0, 2.5), tube()[1])))]
    for k in range(10):                     # random rollers with random lugs and notches
        v, t = tube(r=float(rng.uniform(0.2, 2.0)), length=float(rng.uniform(0.01, 3.0)), n=int(rng.integers(12, 80)),
                    rings=int(rng.integers(1, 8)), sweep=float(rng.choice([2 * math.pi, rng.uniform(5.0, 6.28)])))
        if rng.random() < 0.6:
            r = float(np.abs(v[:, :2]).max())
            lug = block((r * 0.9, -0.05, 0.0), (r * float(rng.uniform(1.0, 1.6)), 0.05, float(v[:, 2].max())))
            v, t = join((v, t), lug)
        out.append((f"random {k}", v, t))
    res = [(n, v, t, np.eye(3), np.zeros(3)) for n, v, t in out]
    for name, v, t in out:
        q = rng.normal(size=4)
        q /= np.linalg.norm(q)
        w, x, y, z = q
        rot = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        shift = rng.normal(size=3) * 5.0
        res.append((name + " turned", v @ rot.T + shift, t, rot, shift))
    return res


def axes_for(v, rot, shift, rng):
    """The true axis, axes beside it, tilted ones and some at random: (centres, directions)."""
    zdir = rot @ np.array([0.0, 0.0, 1.0])
    span = float(np.ptp(v, axis=0).max())
    cs, ds = [shift], [zdir]
    for s in (1e-4, 1e-3, 0.02, 0.1, 0.4):
        cs.append(shift + rot @ np.array([s * span, 0.0, 0.0]))
        ds.append(zdir)
    for deg in (0.5, 3.0, 20.0, 90.0):
        a = math.radians(deg)
        cs.append(shift)
        ds.append(rot @ np.array([math.sin(a), 0.0, math.cos(a)]))
    for _k in range(4):
        cs.append(v[int(rng.integers(len(v)))])
        d = rng.normal(size=3)
        ds.append(d / np.linalg.norm(d))
    return np.array(cs), np.array(ds)


@pytest.fixture(scope="module")
def cases():
    rng = np.random.default_rng(761)
    return [(name, v, t, rot, *axes_for(v, rot, shift, rng)) for name, v, t, rot, shift in shapes(rng)]


def test_is_round_gives_the_old_answer_on_every_shape_and_axis(cases):
    seen = {True: 0, False: 0}
    for name, v, t, _rot, cs, ds in cases:
        for c, d in zip(cs, ds):
            for tris in (t, None):
                old = old_is_round(v, c, d, tris)
                new = P.is_round(v, c, d, tris)
                assert new == old, f"{name}: {new} instead of {old} about {c}, {d} ({'tris' if tris is not None else 'corners'})"
                seen[old] += 1
    assert seen[True] > 40 and seen[False] > 200, seen          # (the shapes ask both answers often)


def test_round_axes_drops_no_round_axis_and_gives_is_rounds_answers(cases):
    dropped = 0
    for name, v, t, _rot, cs, ds in cases:
        job = P.RoundAxes(v, t, cs, ds)
        got = job.run()
        want = [old_is_round(v, c, d, t) for c, d in zip(cs, ds)]
        assert list(got) == want, name
        kept = np.zeros(len(cs), dtype=bool)
        kept[job.left] = True
        assert not (~kept & np.array(want)).any(), f"{name}: a round axis thrown out by the quick look"
        dropped += job.dropped
    assert dropped > 100                                        # the quick look does throw out most of the others


def test_round_axes_in_small_steps_gives_the_same_answers(cases):
    name, v, t, _rot, cs, ds = cases[8]
    big_v = np.concatenate([v + (0.0, 0.0, 3.0 * k) for k in range(40)])
    big_t = np.concatenate([t + len(v) * k for k in range(40)])
    want = P.RoundAxes(big_v, big_t, cs, ds).run()
    job = P.RoundAxes(big_v, big_t, cs, ds)
    steps = 0
    while not job.step(0.0):            # one piece per step
        steps += 1
        assert steps < 100000
    assert steps > 3 and list(job.full) == list(want)


def test_axis_reaches_is_the_plain_sum(cases):
    """``axis_reaches`` measures only the boxes of points that can reach furthest: the same as every point."""
    for name, v, _t, _rot, cs, ds in cases:
        ds = ds / np.linalg.norm(ds, axis=1, keepdims=True)
        want = np.array([np.linalg.norm((v - c) - np.outer((v - c) @ d, d), axis=1).max() for c, d in zip(cs, ds)])
        assert np.allclose(P.axis_reaches(v, cs, ds), want, rtol=1e-12, atol=1e-12), name
    rng = np.random.default_rng(5)
    v = rng.normal(size=(50_000, 3)) * (3.0, 1.0, 0.02)
    cs, ds = rng.normal(size=(40, 3)), rng.normal(size=(40, 3))
    ds /= np.linalg.norm(ds, axis=1, keepdims=True)
    want = np.array([np.linalg.norm((v - c) - np.outer((v - c) @ d, d), axis=1).max() for c, d in zip(cs, ds)])
    assert np.allclose(P.axis_reaches(v, cs, ds), want, rtol=1e-12, atol=1e-12)
    assert list(P.axis_reaches(np.zeros((0, 3)), cs, ds)) == [0.0] * 40


def test_a_mesh_with_no_points_or_no_axes():
    assert list(P.round_axes(np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3)), np.zeros((0, 3)))) == []
    v, t = tube()
    assert list(P.round_axes(v, t, np.zeros((1, 3)), np.array([[0.0, 0.0, 1.0]]))) == [True]


# ---------------------------------------------------------------------------
# in Blender: kept per mesh, in steps, never at a mouse move on a big mesh
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import drawn, hover, ops_drawn, ops_import, paths, round_parts  # noqa: E402

HERE = os.path.dirname(__file__)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def mesh_object(v, t, axes, name="Part"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in f) for f in t])
    me["fr_axes"] = [float(x) for x in np.asarray(axes, dtype=float).reshape(-1)]
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def test_the_answer_is_kept_per_mesh_and_looked_at_again_when_the_mesh_changes():
    round_parts.forget()
    v, t = tube()
    axes = [[0, 0, 0, 0, 0, 1, 1.0], [0.5, 0, 0, 0, 0, 1, 0.0], [0, 0, 0, 1, 0, 0, 0.0]]
    ob = mesh_object(v, t, axes)
    e = round_parts.of(ob.data)
    assert list(e.full) == [True, False, False] and round_parts.ready(ob.data)
    assert round_parts.of(ob.data) is e                             # kept: nothing worked out again
    copy = bpy.data.objects.new("Copy", ob.data)                    # a copy shares the mesh and the answer
    assert round_parts.of(copy.data) is e
    ob.data.vertices[0].co.x += 0.5                                  # the mesh changed: looked at again
    assert not round_parts.ready(ob.data)
    assert round_parts.of(ob.data) is not e
    round_parts.forget()
    assert not round_parts.ready(ob.data)


def test_a_mouse_move_on_a_big_mesh_works_nothing_out_and_the_steps_do(monkeypatch):
    round_parts.forget()
    v, t = tube(n=400, rings=100)               # ~80,000 triangles: past round_parts.SMALL
    assert len(t) > round_parts.SMALL
    axes = [[0, 0, 0, 0, 0, 1, 1.0]] + [[0.01 * k, 0.3, 0.5, 0, 1, 0, 0.0] for k in range(30)]
    ob = mesh_object(v, t, axes, "Big")
    built = []
    real = P.RoundAxes
    monkeypatch.setattr(P, "RoundAxes", lambda *a: built.append(1) or real(*a))
    assert round_parts.of(ob.data, ops_drawn.HOVER_BUDGET) is round_parts.WAIT
    assert round_parts.of(ob.data, ops_drawn.HOVER_BUDGET) is round_parts.WAIT
    assert built == []                          # the mouse moves did not even read the mesh
    steps = 0
    while not round_parts.advance(ob.data, ops_drawn.STEP_BUDGET):
        steps += 1
        assert steps < 10000
    assert built == [1] and steps >= 1          # the first step only reads it
    e = round_parts.of(ob.data, ops_drawn.HOVER_BUDGET)
    want = [old_is_round(v, a[:3], a[3:6], t) for a in np.asarray(axes, dtype=float)]
    assert list(e.full) == want and want[0]


def test_paths_axis_of_is_the_old_choice():
    """``_axis_of`` takes the axis it took before: a round one nearest the clicked radius, else the biggest."""
    round_parts.forget()
    v, t = join(tube(r=1.0), (tube(r=0.3, length=0.5)[0] + (0.0, 0.0, 2.0), tube(r=0.3, length=0.5)[1]))
    axes = [[0, 0, 0, 0, 0, 1, 1.0], [0.6, 0, 0, 1, 0, 0, 0.2], [0, 0, 2.0, 0, 0, 1, 0.3]]
    ob = mesh_object(v, t, axes, "Steps")
    bpy.context.view_layer.update()
    origin, axis = paths._axis_of(ob, None)
    assert np.allclose(origin, (0, 0, 0)) and np.allclose(np.abs(axis), (0, 0, 1))


# ---------------------------------------------------------------------------
# the invented frame of 18,600 triangles: a dozen faces under the mouse, the frame worked out once
# ---------------------------------------------------------------------------

def make_big_part(path, holes, strips):
    from fresing_render.importer import runner
    script = os.path.join(os.path.dirname(fresing_render.__file__), "pccheck", "big_part.py")
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))
    r = subprocess.run([runner.python_executable() if not bpy.app.background else sys.executable, script, path,
                        str(holes), str(strips)], capture_output=True, text=True, env=env, timeout=600)
    assert r.returncode == 0, r.stderr[-500:]


@pytest.fixture(scope="module")
def frame(tmp_path_factory):
    folder = str(tmp_path_factory.mktemp("bigpart"))
    step = os.path.join(folder, "big_part.step")
    make_big_part(step, 10, 1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    ops_import.use_cache_root(os.path.join(folder, "cache"))
    sc = bpy.context.scene
    sc.fresing.out_folder = folder
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    bpy.context.view_layer.update()
    ob = next(o for o in sc.objects if o.get("fr_name") == "BIG FRAME")
    return sc, ob


def face_click(ob, f):
    """What the picker hands ``click_does`` for the face ``f`` under the mouse (``_hover_what``)."""
    n, starts, tris, co = hover._mesh(ob.data)
    pts = co[tris[int(starts[f]):int(starts[f + 1])].reshape(-1)].astype(float)
    w = np.array(ob.matrix_world)
    loc = pts.mean(axis=0) @ w[:3, :3].T + w[:3, 3]
    a, b, c = pts[:3] @ w[:3, :3].T
    nrm = np.cross(b - a, c - a)
    return int(starts[f]), tuple(loc), tuple(nrm / (np.linalg.norm(nrm) or 1.0))


def test_mouse_moves_over_an_everyday_frame_work_it_out_once(frame, monkeypatch):
    sc, ob = frame
    ob.data.calc_loop_triangles()
    assert 12_000 < len(ob.data.loop_triangles) < 30_000 and len(ob.data["fr_axes"]) // 7 >= 100
    round_parts.forget()
    looks = []
    real_is_round, real_job = P.is_round, P.RoundAxes
    monkeypatch.setattr(P, "is_round", lambda *a, **k: looks.append("is_round") or real_is_round(*a, **k))
    monkeypatch.setattr(P, "RoundAxes", lambda *a: looks.append("mesh") or real_job(*a))
    n, starts, _tris, _co = hover._mesh(ob.data)
    faces = list(range(0, len(starts) - 1, max(1, (len(starts) - 1) // 12)))[:12]
    clicks = [(ob.name, 0, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))]

    def move(f):
        return ops_drawn.click_does(sc, clicks, ob, *face_click(ob, f), budget=ops_drawn.HOVER_BUDGET)[0]

    # each move works for about 20 ms ('wait' = the neutral words); how many the frame takes depends on the machine
    # (task 0791: twelve were not enough on a busy GitHub runner). Every move gets on with it, so it ends
    moves = 0
    while not round_parts.ready(ob.data):
        move(faces[moves % len(faces)])
        moves += 1
        assert moves < 500, "the moves over the frame never finish it"
    # from then on every move has its answer at once (the frame is kept)
    answers = [move(f) for f in faces]
    assert {"end", "wheel"} >= set(answers), answers
    # before 0761: 120 whole-mesh looks per face (one per round face axis) – ~4 s per face on this frame
    assert looks == ["mesh"], looks


def test_the_frame_ends_the_cable_and_its_holes_are_not_wheels(frame):
    """The same answers as before 0761 on the frame: a flat face ends the cable; a hole's wall is round (a wheel)."""
    sc, ob = frame
    round_parts.forget()
    e = round_parts.of(ob.data)
    want = [old_is_round(*_world_axes(ob, k), _tris(ob)) for k in range(len(e.axes))]
    assert list(e.full) == want
    assert not any(want)                        # a plate with holes is round about none of them
    assert drawn.end_cap_hit(ob, face_click(ob, 0)[1]) is None


def _tris(ob):
    from fresing_render.blender import flex
    return flex._mesh_arrays(ob.data)[1]


def _world_axes(ob, k):
    from fresing_render.blender import flex
    v = flex._mesh_arrays(ob.data)[0]
    e = round_parts.of(ob.data)
    return v, e.axes[k, :3], e.d[k]


def test_a_route_along_the_frame_looks_at_none_of_its_holes(frame, monkeypatch):
    """A cable drawn from the frame's top to its far end, over nothing: refused, as before 0761 – without working out
    the outline of each of the frame's holes it lies over (90 outlines, 6 s, before 0761)."""
    from mathutils import Vector
    sc, ob = frame
    round_parts.forget()
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    cell = (hi.x - lo.x) / 11.0
    dg = bpy.context.evaluated_depsgraph_get()
    a = hover.cast(sc, dg, Vector((lo.x + cell * 1.5, lo.y + 0.75, hi.z + 1.0)), Vector((0.0, 0.0, -1.0)))
    b = hover.cast(sc, dg, Vector((lo.x + cell * 9.5, lo.y + 0.75, hi.z + 1.0)), Vector((0.0, 0.0, -1.0)))
    assert a[0] == ob and b[0] == ob
    outlines = []
    real = P._outline
    monkeypatch.setattr(P, "_outline", lambda *x, **k: outlines.append(1) or real(*x, **k))
    with pytest.raises(paths.PathError, match="cannot be drawn"):
        paths.draw_cable(sc, drawn.spot(*a), [], drawn.spot(*b))
    assert len(outlines) <= 4, len(outlines)
