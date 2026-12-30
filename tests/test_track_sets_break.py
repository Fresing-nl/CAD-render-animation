"""The independent tester's attempts to break a machine on track sets (task 0868a). Written from the brief by an agent that
did not write the code: every place is worked out here (own turns, own grounds, the real points of the links as Blender
draws them), never with the module's own ``stands``. Without Blender first, then the test model in Blender."""

import math
import os
import sys
import time

import numpy as np
import pytest
import steady

from fresing_render.core import track_ride as T

SINK = 0.03                                                    # the brief: no track floats or sinks more than 3 cm


# --------------------------------------------------------------------------------------------------------- own geometry

def outline(cx, length=2.4, r=0.35):
    a = np.radians(np.arange(90, 0, -15))
    nose = [(length / 2 + r * math.sin(t), r - r * math.cos(t)) for t in a]
    return [(cx - u, z) for u, z in nose] + [(cx - length / 2, 0.0), (cx + length / 2, 0.0)] + \
        [(cx + u, z) for u, z in nose[::-1]]


CORNERS = ((3, 2.5), (3, -2.5), (-3, 2.5), (-3, -2.5))         # front left, front right, rear left, rear right


def machine(at=CORNERS, dy=(0.6, -0.6), piv=(0.0, 0.0, 0.8), half=0.25, length=2.4, side=None, **k):
    sets = []
    for x, y in at:
        s = T.Set((x + piv[0], y + piv[1], piv[2]), [T.Track(y + d, half, outline(x, length)) for d in dy])
        if side is not None:
            s.side = side
        sets.append(s)
    return T.Machine(sets, **k)


def turn(tilt, side):
    ct, st, cs, ss = math.cos(tilt), math.sin(tilt), math.cos(side), math.sin(side)
    return np.array([[ct, 0, -st], [0, 1, 0], [st, 0, ct]]) @ np.array([[1, 0, 0], [0, cs, -ss], [0, ss, cs]])


def under(t):
    """Points on a track's underside, every 5 cm along it."""
    at = []
    for a, b in zip(t.shape, t.shape[1:]):
        n = max(int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.05), 1)
        at += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return np.array([(x, t.y + w, z) for x, z in at + [t.shape[-1]] for w in np.linspace(-t.half, t.half, 5)])


def world(m, r, k, i, pts):
    piv, R = np.array(m.sets[i].pivot, float), r.place[k]
    q = (pts - piv) @ turn(r.tilt[k, i], r.side[k, i]).T + piv + [0.0, 0.0, r.slide[k, i]]
    return q @ R[:3, :3].T + R[:3, 3]


ROUND = [(d * math.cos(a), d * math.sin(a)) for d in np.arange(0.01, 0.42, 0.01)
         for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)]


def depth(f, P):
    """How deep points lie in the ground ``f``: the shortest way out into the open (a wall counts by the way sideways)."""
    out = f(P[:, 0], P[:, 1]) - P[:, 2]
    w = np.flatnonzero(out > 0.01)
    Q, best = P[w], out[w].copy()
    for a, b in ROUND if len(w) else ():
        h = np.maximum(f(Q[:, 0] + a, Q[:, 1] + b) - Q[:, 2], 0.0)
        best = np.minimum(best, np.sqrt(a * a + b * b + h * h))
    out[w] = best
    return out


def look(m, r, f, step=8, first=0):
    """[(deepest point, least gap, set, track, frame)] – metres."""
    out = []
    for k in range(first, len(r.place), step):
        for i, s in enumerate(m.sets):
            for j, t in enumerate(s.tracks):
                d = float(depth(f, world(m, r, k, i, under(t))).max())
                out.append((d, -d, i, j, k))
    return out


def deepest(rows):
    return max(rows)


def said(r):
    return {(i, k) for _what, i, a, b, _most in r.ends for k in range(a, b + 1)}


def unsaid(rows, r):
    """The highest track over the ground at a moment nothing is said about its set."""
    known = said(r)
    return max(((gap, i, j, k) for _d, gap, i, j, k in rows if (i, k) not in known), default=(-9.0, 0, 0, 0))


def line(length, speed=1.0, y=0.0, sign=1.0):
    n = int(round(length / speed * 25)) + 1
    return np.stack([sign * np.linspace(0.0, length, n), np.full(n, y)], 1), np.zeros(n)


def go(m, f, way, z0=None):
    xy, heading = way
    cast = lambda p, _z: np.asarray(f(p[:, 0], p[:, 1]) + 0.0 * p[:, 0], float)                                # noqa: E731
    with np.errstate(all="ignore"):
        return T.ride(m, xy, heading, T.Raster(cast), f(xy[:, 0], xy[:, 1]) + 0 * xy[:, 0] if z0 is None else z0)


def own_runs(m, r, i, j):
    """The way of a track's own foot point, measured along the track."""
    s = m.sets[i]
    t = s.tracks[j]
    foot = np.array([[np.mean([x for x, z in t.shape if z < 1e-6]), t.y, 0.0]])
    n = len(r.place)
    P = np.array([world(m, r, k, i, foot)[0] for k in range(n)])
    X = np.array([r.place[k][:3, :3] @ turn(r.tilt[k, i], r.side[k, i])[:, 0] for k in range(n)])
    return np.r_[0.0, np.cumsum(np.einsum("ni,ni->n", np.diff(P, axis=0), 0.5 * (X[1:] + X[:-1])))]


def flat(x, _y):
    return 0.0 * x


def rough(x, y):
    return 0.1 * np.sin(0.8 * x + 0.3 * y) + 0.05 * np.sin(0.7 * y - 0.4 * x)


def hills(x, y):
    return 0.25 * np.sin(0.5 * x + 0.3 * y) + 0.15 * np.sin(0.6 * y - 0.2 * x)


def beach(x, y):
    return 0.12 * np.sin(0.9 * x) * np.cos(0.7 * y) + 0.05 * np.sin(2.3 * x + 1.1 * y) + 0.02 * np.sin(5 * x - 3 * y)


# ----------------------------------------------------------------------------------------------- without Blender: it holds

SHAPES = {"plain": {}, "three tracks": dict(dy=(0.8, 0.0, -0.8)), "one track": dict(dy=(0.0,)),
          "pivot ahead": dict(piv=(0.9, 0.0, 0.8)), "pivot beside": dict(piv=(0.0, 0.5, 0.8)), "level": dict(level=True, stroke=0.6),
          "two sets": dict(at=((3, 0), (-3, 0)), dy=(2.0, -2.0)), "six sets": dict(at=[(x, y) for x in (4, 0, -4) for y in (2.5, -2.5)])}


@pytest.mark.parametrize("name", SHAPES)
def test_flat_floor(name):
    m = machine(**SHAPES[name])
    r = go(m, flat, line(10))
    assert abs(r.place[:, 2, 3]).max() < 1e-6 and abs(r.tilt).max() < 1e-7 and not r.ends
    assert all(np.abs(q - r.place[:, :1, 3]).max() < 1e-6 for q in r.run)


def test_the_way_of_a_track_in_100_m():
    m = machine()
    r = go(m, flat, line(100, 8.0))
    assert all(abs(q[-1] - 100.0).max() < 1e-3 for q in r.run)
    r = go(m, rough, line(6))
    for i, s in enumerate(m.sets):
        for j in range(len(s.tracks)):
            assert np.abs(own_runs(m, r, i, j) - r.run[i][:, j]).max() < 1e-3


@pytest.mark.parametrize("slope", [(0.0, 1 / 8), (1 / 8, 0.0), (0.09, -0.08)])
def test_a_slope_is_exact_and_never_trembles(slope):
    m = machine()
    f = lambda x, y: slope[0] * x + slope[1] * y                                                               # noqa: E731
    r = go(m, f, line(10))
    d = [q[0] for q in look(m, r, f, 25)]
    assert max(d) < 1e-3 and min(d) > -1e-3 and not r.ends
    for v in (r.tilt, r.side, r.slide, r.place[:, 2, 3]):
        assert np.abs(np.diff(v, 2, axis=0)).max() < 1e-6


GROUNDS = {"a step under one set": lambda x, y: 0.30 * ((x > 8) & (y > 0)), "a step": lambda x, y: 0.15 * (x > 8),
           "a trench edge along it": lambda x, y: -2.0 * (y > 3.4) + 0 * x, "a narrow trench": lambda x, y: -2.0 * ((x > 8) & (x < 9.2)),
           "a narrow trench at an angle": lambda x, y: -2.0 * ((x > 8 + 0.5 * y) & (x < 9.1 + 0.5 * y)),
           "rough": rough, "a crest": lambda x, y: -0.12 * np.maximum(x - 8, 0) + 0 * y}


@pytest.mark.parametrize("name", GROUNDS)
def test_over(name):
    m, f = machine(), GROUNDS[name]
    r = go(m, f, line(16))
    rows = look(m, r, f, 5)
    assert deepest(rows)[0] < SINK, deepest(rows)
    assert unsaid(rows, r)[0] < SINK, unsaid(rows, r)


def test_the_same_machine_mirrored_backwards_far_away_and_standing():
    m, way = machine(), line(8)
    f = lambda x, y: rough(x, y) + 0.2 * (y > 4.2)                                                             # noqa: E731
    a = go(m, f, way)
    b, other = go(m, lambda x, y: f(x, -y), way), [1, 0, 3, 2]
    assert max(abs(a.tilt - b.tilt[:, other]).max(), abs(a.side + b.side[:, other]).max(), abs(a.slide - b.slide[:, other]).max()) < 1e-6
    b = go(m, f, (way[0][::-1], way[1]))
    assert max(abs(a.tilt - b.tilt[::-1]).max(), abs(a.slide - b.slide[::-1]).max()) < 1e-6
    b = go(m, lambda x, y: f(x - 500, y + 300), (way[0] + [500, -300], way[1]))
    assert max(abs(a.tilt - b.tilt).max(), abs(a.slide - b.slide).max()) < 1e-6
    x = np.r_[np.linspace(0, 4, 100), np.full(100, 4.0), np.linspace(4, 0, 100)]
    b = go(m, f, (np.stack([x, 0 * x], 1), 0 * x))
    assert all(np.ptp(v[100:200], axis=0).max() < 1e-9 for v in (b.tilt, b.side, b.slide, b.place))
    assert np.abs(b.place[0] - b.place[-1]).max() < 1e-6 and all(abs(q[-1]).max() < 1e-6 for q in b.run)


@pytest.mark.parametrize("n", [1, 2, 3])
def test_a_drive_of_almost_nothing(n):
    m = machine()
    r = go(m, rough, (np.stack([0.01 * np.arange(n), 0.0 * np.arange(n)], 1), np.zeros(n)))
    assert len(r.place) == n and deepest(look(m, r, rough, 1))[0] < SINK


def test_a_turn_on_the_spot():
    m, h = machine(), np.linspace(0.0, 1.5 * math.pi, 800)
    r = go(m, flat, (np.zeros((800, 2)), h))
    for i, s in enumerate(m.sets):
        assert r.run[i][-1] == pytest.approx([-t.y * h[-1] for t in s.tracks], abs=1e-3)
    r = go(m, rough, (np.zeros((800, 2)), h))
    rows = look(m, r, rough, 20)
    assert deepest(rows)[0] < SINK and unsaid(rows, r)[0] < SINK


# ------------------------------------------------------------------------------------------------ without Blender: it breaks

@pytest.fixture(scope="module")
def edge():
    """A trench's edge crossed at an angle, 2 m deep."""
    m = machine()
    f = lambda x, y: -2.0 * (y > 4.5 - 0.15 * x)                                                               # noqa: E731
    return m, f, go(m, f, line(20, 0.5))


def test_trench_edge_at_an_angle_presses_no_track_into_the_ground(edge):
    m, f, r = edge
    d = deepest(look(m, r, f, 6))
    assert d[0] < SINK, d


def test_trench_edge_at_an_angle_nothing_jumps(edge):
    """At 0.5 m/s (20 mm a frame) no set goes up or down more than 50 mm from one frame to the next."""
    _m, _f, r = edge
    d = np.abs(np.diff(r.slide, axis=0))
    assert d.max() < 0.05, (d.max(), np.unravel_index(d.argmax(), d.shape))


def test_a_wide_trench_right_across_is_named():
    """4 m wide, 2 m deep: both front sets hang over it, then both rear ones."""
    m = machine()
    f = lambda x, y: -2.0 * ((x > 10) & (x < 14)) + 0 * y                                                      # noqa: E731
    r = go(m, f, line(18, 0.5))
    rows = look(m, r, f, 10)
    air = {(i, k) for what, i, a, b, _most in r.ends if what == "air" for k in range(a, b + 1)}
    whole = {(i, k): min(q[1] for q in rows if (q[2], q[4]) == (i, k)) for _d, _g, i, _j, k in rows if i < 2}
    missed = {q: round(v, 2) for q, v in whole.items() if v > 0.3 and q not in air}
    assert not missed, missed


def test_no_track_hangs_unsaid_on_gentle_hills():
    m = machine()
    r = go(m, hills, line(10))
    top = unsaid(look(m, r, hills, 5), r)
    assert top[0] < SINK, top


def test_no_side_tilt_a_hanging_track_is_said():
    m = machine(side=0.0)
    r = go(m, hills, line(10))
    top = unsaid(look(m, r, hills, 5), r)
    assert top[0] < SINK, top


def test_no_stroke_on_a_flat_floor_nothing_is_at_its_end():
    assert not go(machine(stroke=0.0), flat, line(5)).ends


def test_pivot_far_from_the_middle_rests_on_both_its_tracks():
    """What lies beyond the track's ends is no bank: the set stands on one track's edge, out of balance."""
    m = machine(piv=(-1.1, 0.0, 0.8))
    r = go(m, beach, line(8))
    top = unsaid(look(m, r, beach, 4), r)
    assert top[0] < SINK, top


def test_a_turn_on_the_spot_against_a_step():
    m = machine()
    f = lambda x, y: 0.30 * ((x > 3) & (x < 7) & (y > 1.5))                                                    # noqa: E731
    r = go(m, f, (np.zeros((1200, 2)), np.linspace(0.0, 1.5 * math.pi, 1200)))
    rows = look(m, r, f, 4)
    # (4 cm: one corner in one frame, 3 cm past the block's edge – the ground is read every 10 cm)
    assert deepest(rows)[0] < 0.045 and unsaid(rows, r)[0] < SINK, (deepest(rows), unsaid(rows, r))


def test_past_the_end_of_all_ground_it_keeps_its_height():
    """NaN = nothing there (the module's own words). It may hang; it may not go anywhere."""
    m = machine()
    way = line(20)
    r = go(m, lambda x, y: np.where(x < 6, 0.0, np.nan), way, z0=np.zeros(len(way[1])))
    z = r.place[:, 2, 3]
    assert -5.0 < z.min() and z.max() < 0.5, (z.min(), z.max())


# ------------------------------------------------------------------------------------------------------------- in Blender

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, copy, drive as DR, joints, ops_track_ride as OPS,  # noqa: E402
                                    track_ride as TR, tracks, workspaces)

MODEL = os.path.join(os.path.dirname(__file__), "data", "test_tracksets.step")
U = "TEST.TRACKSETS#1"


@pytest.fixture(scope="module")
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    workspaces.switch(bpy.context.scene, "All functions")
    return bpy.context.scene


def part(scene, u=U):
    return next(o for o in scene.objects if o.get(build.PROP_UID) == u)


@pytest.fixture(scope="module")
def saved(addon, tmp_path_factory):
    scene = fresh()
    OPS.example(scene, part(scene))
    path = str(tmp_path_factory.mktemp("break") / "machine.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    return bpy.context.scene, TR.active(bpy.context.scene)


def place(ob):
    bpy.context.view_layer.update()
    return np.array(ob.matrix_world, float)


def put(ob, M):
    ob.matrix_world = M @ ob.matrix_world
    bpy.context.view_layer.update()


def sheet(f, x0=-14.0, x1=26.0, y0=-10.0, y1=10.0, step=0.25, at=(0.0, 0.0)):
    X, Y = np.meshgrid(np.arange(x0, x1 + 1e-6, step), np.arange(y0, y1 + 1e-6, step))
    nx, ny = X.shape[1], X.shape[0]
    i = np.arange((ny - 1) * nx).reshape(ny - 1, nx)[:, :-1].ravel()
    me = bpy.data.meshes.new("Ground")
    me.from_pydata(np.stack([X, Y, f(X + at[0], Y + at[1]) + 0 * X], -1).reshape(-1, 3).tolist(), [],
                   np.stack([i, i + 1, i + nx + 1, i + nx], -1).tolist())
    ob = bpy.data.objects.new("Ground", me)
    ob.location = (*at, 0.0)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def links():
    """{track: every point of its links as Blender draws them now}."""
    scene, dg, out = bpy.context.scene, bpy.context.evaluated_depsgraph_get(), {}
    for it in tracks.items(scene):
        rows = []
        for o in tracks.parts_of(scene, it):
            e = o.evaluated_get(dg)
            co = np.empty(len(e.data.vertices) * 3, np.float32)
            e.data.vertices.foreach_get("co", co)
            M = np.array(e.matrix_world, float)
            rows.append(co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3])
        out[it.name] = np.concatenate(rows)
    return out


def build_drive(scene, rig, points, speed=0.8):
    item = DR.add(scene, rig.top, points)
    item.speed = speed
    anim, _step = DR.add_step(scene, item)
    return item, anim, animation.bake(scene, anim)["warnings"]


def stands(scene, f, n=4):
    """(deepest point, highest track, how far a link on the ground slides in one frame) – metres, from the drawn links."""
    sunk = high = slip = -9.0
    for k in np.linspace(1, scene.frame_end - 1, n).astype(int):
        scene.frame_set(int(k))
        now = links()
        scene.frame_set(int(k) + 1)
        nxt = links()
        for name, P in now.items():
            d = depth(f, P)
            low = d > d.max() - 0.003
            sunk, high = max(sunk, d.max()), max(high, -d.max())
            slip = max(slip, np.abs(nxt[name][low] - P[low]).max())
    return sunk, high, slip


def holds(scene, f, n=4):
    got = stands(scene, f, n)
    assert got[0] < SINK and got[1] < SINK and got[2] < 0.01, got


def test_built_twice_saved_opened_stopped(saved, tmp_path):
    scene, rig = opened(saved)
    sheet(rough)
    rest = {o.name: place(o) for o in scene.objects if o.type == "MESH"}
    _it, anim, words = build_drive(scene, rig, [(0, 0), (7, 1)])
    k = scene.frame_end // 2
    assert not words
    holds(scene, rough)
    scene.frame_set(k)
    first = links()
    same = lambda: max(np.abs(P - first[n]).max() for n, P in links().items()) < 1e-6                          # noqa: E731
    animation.bake(scene, anim)
    scene.frame_set(k)
    assert same()
    path = str(tmp_path / "built.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    scene, rig = opened(path)
    scene.frame_set(k)
    assert same()
    animation.clear_keys(scene)
    assert max(np.abs(place(bpy.data.objects[n]) - M).max() for n, M in rest.items()) < 1e-6
    animation.bake(scene, scene.fresing.animations[0])
    scene.frame_set(k)
    assert same()


def test_60_s_of_film_and_100_m(saved):
    scene, rig = opened(saved)
    _it, _a, words = build_drive(scene, rig, [(0, 0), (100, 0)], 5.0)
    scene.frame_set(scene.frame_end)
    way = place(rig.top)[0, 3]
    assert not words and way == pytest.approx(100.0, abs=1e-3)
    assert all(abs(joints.get_value(j) - way) < 1e-3 for k, j in TR.joints_of(scene, rig).items() if k.endswith(".run"))
    scene, rig = opened(saved)
    sheet(rough, x1=60, step=0.5)
    mark = steady.start()
    build_drive(scene, rig, [(0, 0), (45, 0)], 0.75)
    assert scene.frame_end >= 1500 and steady.since(mark) < 20.0


@pytest.mark.parametrize("how", ["500 m away and turned", "mirrored across", "drawn twice as large"])
def test_a_machine_placed_another_way(addon, saved, how):
    at, a, k = (0.0, 0.0), 0.0, 1.0
    if how.startswith("500"):
        scene, rig = opened(saved)
        at, a = (500.0, -300.0), 0.6
        put(rig.top, Matrix.Translation((*at, 0)) @ Matrix.Rotation(a, 4, "Z"))
    else:
        scene = fresh()
        k = 2.0 if "large" in how else 1.0
        put(part(scene), Matrix.Scale(2.0, 4) if k > 1 else Matrix.Scale(-1.0, 4, (0, 1, 0)))
        OPS.example(scene, part(scene))
        rig = TR.active(scene)
    f = lambda x, y: k * rough((x - at[0]) / k, (y - at[1]) / k)                                               # noqa: E731
    sheet(f, x0=-14 * k, x1=18 * k, y0=-14 * k, y1=14 * k, step=0.25 * k, at=at)
    _it, _a, words = build_drive(scene, rig, [at, (at[0] + 6 * k * math.cos(a), at[1] + 6 * k * math.sin(a))], 0.8 * k)
    assert not words
    holds(scene, f, 3)


def test_two_machines_and_two_drives_one_after_the_other(saved):
    scene, rig = opened(saved)
    copy.paste(scene, [rig.top])
    one, two = TR.rigs(scene)
    put(two.top, Matrix.Translation((0, 14, 0)))
    sheet(rough, y1=30)
    x, y = TR.place_now(scene, two)[:2, 3]
    way = DR.add(scene, two.top, [(x, y), (x + 5, y + 1)])
    way.speed = 0.8
    DR.add_step(scene, way)
    a = DR.add(scene, one.top, [(0, 0), (4, 0)])
    b = DR.add(scene, one.top, [(4, 0), (8, 0)])
    a.speed = b.speed = 0.8
    DR.add_step(scene, a)
    anim, _step = DR.add_step(scene, b)
    assert not animation.bake(scene, anim)["warnings"]
    holds(scene, rough, 6)
    j = next(j for k, j in TR.joints_of(scene, one).items() if k.endswith(".run"))
    run = []
    for k in range(1, scene.frame_end + 1, 10):
        scene.frame_set(k)
        run.append(joints.get_value(j))
    assert np.diff(run).min() > -0.01 and np.diff(run).max() < 0.8 / 2.5 * 1.2          # it goes on from where it was


def test_it_stands_on_its_ground_before_its_drive_begins(saved):
    """The drive starts at 3 s: until then the machine waits on the rough ground with its sets as they are at the drive's start."""
    scene, rig = opened(saved)
    sheet(rough)
    item = DR.add(scene, rig.top, [(0, 0), (4, 0)])
    item.speed = 0.8
    anim, step = DR.add_step(scene, item)
    step.start_rule, step.start = "AT", 3.0
    animation.bake(scene, anim)
    first = int(round(step.start * 25)) + 1
    assert first > 50
    deep = {}
    for k in (1, first - 1, first):
        scene.frame_set(k)
        deep[k] = round(max(float(depth(rough, P).max()) for P in links().values()), 3)
    assert max(deep.values()) < SINK, deep


def test_inside_a_bigger_model_and_renamed(addon):
    scene = fresh()
    big = bpy.data.objects.new("Big", None)
    scene.collection.objects.link(big)
    big[build.PROP_KIND] = "root"
    part(scene).parent = big
    big.matrix_world = Matrix.Translation((3, 2, 0)) @ Matrix.Rotation(0.4, 4, "Z")
    bpy.context.view_layer.update()
    OPS.example(scene, part(scene))
    rig = TR.active(scene)
    for n, j in enumerate(list(TR.joints_of(scene, rig).values())):
        j.name = f"J{n}"
    for t in tracks.items(scene):
        t.name = "Z " + t.name
    assert not TR.why_not(scene, rig)
    sheet(rough, y0=-14, y1=20)
    x, y = TR.place_now(scene, rig)[:2, 3]
    _it, _a, words = build_drive(scene, rig, [(x, y), (x + 5, y + 2.5)])
    assert not words
    holds(scene, rough, 3)


@pytest.mark.parametrize("key", ["s0.tilt", "s0.side", "s1.lift", "s0.t0.run"])
def test_a_joint_removed_by_hand_is_said(saved, key):
    """Without one of its joints Build may refuse or warn, but not stay silent."""
    scene, rig = opened(saved)
    sheet(rough)
    joints.remove(scene, TR.joints_of(scene, rig)[key])
    _it, _a, words = build_drive(scene, rig, [(0, 0), (4, 0)])
    assert words, f"{key} is gone, Build says nothing, the links: {stands(scene, rough, 3)}"


def test_scaled_after_its_set_up(saved):
    """Either it is said (set it up again) or it still stands on the ground."""
    scene, rig = opened(saved)
    put(rig.top, Matrix.Scale(2.0, 4))
    f = lambda x, y: 2.0 * rough(x / 2, y / 2)                                                                 # noqa: E731
    sheet(f, x0=-28, x1=36, y0=-20, y1=20, step=0.5)
    told = TR.why_not(scene, rig) or [n.text for n in TR.notes(scene, rig)]
    _it, _a, words = build_drive(scene, rig, [(0, 0), (10, 0)], 1.6)
    got = stands(scene, f, 3)
    assert told or words or (got[0] < SINK and got[1] < SINK), got


def test_ground_below_zero_that_ends_beside_it(saved):
    """The way lies on firm ground 3 m down, the left tracks have nothing under them: it does not climb onto air."""
    scene, rig = opened(saved)
    sheet(lambda x, y: -3.0 + 0 * x, y1=2.0)
    put(rig.top, Matrix.Translation((0, 0, -3)))
    item, _a, _words = build_drive(scene, rig, [(0, 0), (6, 0)])
    ride = TR.RIDES[item.name][1]
    assert ride.place[:, 2, 3].max() < -2.9, (ride.place[:, 2, 3].max(), math.degrees(ride.place[0, 1, 2]))


def test_no_stroke_in_the_panel_on_a_flat_floor(saved):
    scene, rig = opened(saved)
    rig.stroke = 0.0
    TR.set_up(scene, rig)
    _it, _a, words = build_drive(scene, TR.active(scene), [(0, 0), (3, 0)])
    assert not words, words
