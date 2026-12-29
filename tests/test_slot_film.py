"""Task 0920: the deep, narrow slot with everything round it – the plain box on two tracks of test_slot_box.step (tools/make_test_slot_box.py)
from the beach into the sea: its chain on a boom that tilts, the cable shoe behind it, the cable, two thinner ones beside it over bare arcs of
this test, the water, the tracks beside the slot."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import soil  # noqa: E402
from fresing_render.blender import slot_example as X  # noqa: E402
from fresing_render.blender import tour as _tour  # noqa: E402,F401  (before a file of its sets)
from fresing_render.blender.tour_sets import slot as tour  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def more_cables(sc):
    """Two thinner cables beside the example's one, through the same shoe: over bare copies of its arc, 0.17 m to the left and right."""
    from mathutils import Vector

    from fresing_render.blender import paths_ground
    arc = X.named(sc, "CABLE ARC")
    m = X.build.model_roots(sc)[0].matrix_world
    for k, y in enumerate((0.17, -0.17)):
        ob = arc.copy()
        ob.name, ob[X.build.PROP_UID] = f"bare arc {k + 1}", f"{arc[X.build.PROP_UID]} bare {k + 1}"
        arc.users_collection[0].objects.link(ob)
        ob.matrix_world = arc.matrix_world.copy()
        ob.matrix_world.translation += m.to_3x3() @ Vector((0.0, y, 0.0))
        bpy.context.view_layer.update()
        top = tuple(m @ Vector((X.REAR[0], y, X.REAR[1] + X.SEAT)))
        paths_ground.add_next(sc, paths_ground.lays(sc)[-1], [(ob, top)], 0.10, "LAND", f"Cable {k + 2}")


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    """(scene, what ``set_up`` gives, the numbers of its last picture)"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    assert "FINISHED" in bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", X.MODEL), quality="draft")
    sc = bpy.context.scene
    got = X.set_up(sc, **X.SHORT)
    more_cables(sc)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    yield sc, got, X.result(sc)
    from fresing_render.blender import moving_water
    moving_water.forget()
    soil._RUNS.clear()
    fresing_render.unregister()


def test_the_test_model_is_the_same_twice():
    with open(os.path.join(HERE, "data", X.MODEL), "rb") as a, open(os.path.join(HERE, "..", "fresing_render", "data", X.MODEL), "rb") as b:
        assert a.read() == b.read()


def test_the_chain_was_ticked_with_the_defaults_of_a_slot(film):
    _sc, got, _r = film
    row = got["row"]
    assert row.slot and row.slot_own and row.slot_heaps == "BOTH" and abs(row.slot_up - 10.0) < 1e-6


def test_the_slot_and_the_cables_in_it(film):
    sc, _got, r = film
    assert r["cables"] == 3 and not tour.say(r), tour.say(r)
    assert abs(r["deep"] - r["chain"]) < 0.2                                             # as deep as the chain's lowest tooth
    level = r["at"] > 3.9
    assert np.percentile(np.abs(r["lies"][level]), 95) < 0.03                            # 3 cm (the brief)
    run = soil.run_of(sc)
    assert not run.said and not run.refused and not run.fault and not run.deep


def test_it_shuts_over_the_cables(film):
    """Behind the shoe it is open, further back they lie under metres of soil."""
    _sc, _got, r = film
    level = r["at"] > 3.9
    assert r["cover"][level].min() < 0.0                                                  # seen where it is still open
    deep = r["cover"][r["at"] > 1.0]
    assert (deep > 1.0).mean() > 0.3


def test_the_tracks_stand_on_the_ground_beside_it(film, monkeypatch):
    from fresing_render.blender import ops_track_ride, tracks
    sc, got, _r = film
    every = tracks.items
    monkeypatch.setattr(tracks, "items", lambda s: [i for i in every(s) if i.name != X.CHAIN])
    r = ops_track_ride.test_check(sc, got["rig"], [sc.frame_start + 100, sc.frame_end])
    assert r["sinks"] < 0.05 and r["hangs"] < 0.05, r


def test_the_sea_has_no_hole_over_the_slot(film):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from fresing_render.blender import moving_water, surroundings, wading
    sc, _got, _r = film
    sc.frame_set(sc.frame_end)
    soil.sync_for_render(sc)
    moving_water.prepare(sc)
    sc.frame_set(sc.frame_end)
    sea = wading.sea_object(sc)
    tree = BVHTree.FromObject(sea, bpy.context.evaluated_depsgraph_get())
    nose = X.named(sc, "NOSE WHEEL")
    m = nose.matrix_world @ (sum((Vector(c) for c in nose.bound_box), Vector()) / 8.0)
    d = X.named(sc, "BOX").matrix_world.to_3x3().col[0]
    inv, level = sea.matrix_world.inverted(), surroundings.waterline(sc)
    run = soil.run_of(sc)
    n = 0
    for k in np.arange(0.0, 6.0, 0.5):
        at = m - d * k
        if float(run.look.t.height(at.x, at.y)) > level - 0.2:
            continue                                                                    # (the beach: dry there)
        hit = tree.ray_cast(inv @ Vector((at.x, at.y, level + 20.0)), inv.to_3x3() @ Vector((0, 0, -1)))[0]
        assert hit is not None, f"a hole in the sea {k} m behind the nose"
        assert abs((sea.matrix_world @ hit).z - level) < 1.0
        n += 1
    assert n >= 4


def test_a_jump_shows_what_playing_shows(film):
    sc, _got, _r = film

    def ground(f):
        sc.frame_set(f)
        soil.sync_for_render(sc)
        sc.frame_set(f)
        return {q: np.stack(t[:2]).copy() for q, t in soil.run_of(sc).sim.f.tiles.items()}
    want = ground(sc.frame_end - 5)
    ground(50)
    got = ground(sc.frame_end - 5)
    assert want.keys() == got.keys() and all(np.array_equal(want[q], got[q]) for q in want)


def drawn(item):
    """The chain as the view draws it now, in its own place (x, y = its loop)."""
    from fresing_render.blender import chain_make
    ev = item.run.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        m, p = np.array(ev.matrix_world), v.reshape(-1, 3).astype(float)
    finally:
        ev.to_mesh_clear()
    f = chain_make.place_now(item)
    return (p @ m[:3, :3].T + m[:3, 3] - f[:3, 3]) @ f[:3, :3]


def test_the_chain_is_seen_running_the_right_way_round(film):
    """Task 0920, second lot: its places over ten pictures. It stood still: no step ran it."""
    from mathutils.kdtree import KDTree

    from fresing_render.blender import chain_make, tracks
    sc, _got, _r = film
    item = tracks.find(sc, X.CHAIN)
    m, _st = chain_make.solved(item)
    a, b = (np.array(c[:2], float) for c in chain_make.item_centres(item))                 # head wheel, nose wheel
    along = (b - a) / np.linalg.norm(b - a)
    ahead = np.array(X.named(sc, "BOX").matrix_world.to_3x3().col[0]) @ chain_make.place_now(item)[:3, :3]
    front = ahead[:2] - along * (ahead[:2] @ along)
    front /= np.linalg.norm(front)
    far = np.linalg.norm(b - a)

    def runs(f):
        """(the points of the side that digs, those of the other side) of picture f between the wheels: along the boom, off it, across"""
        sc.frame_set(f)
        v = drawn(item)
        u, w = (v[:, :2] - a) @ along, (v[:, :2] - a) @ front
        q = np.stack([u, w, v[:, 2]], 1)[(u > 1.0) & (u < far - 1.0)]
        return q[q[:, 1] > 0.0], q[q[:, 1] < 0.0]

    def went(p, q):
        """How far along the boom p went to lie on q, as an eye sees it: the shift within 0.15 m that fits best"""
        t = KDTree(len(q))
        for i, x in enumerate(q):
            t.insert(x, i)
        t.balance()
        p = p[(p[:, 0] > 1.3) & (p[:, 0] < far - 1.3)][::17]
        shifts = np.arange(-30, 31) * 0.005
        return float(shifts[np.argmin([np.mean([t.find(x + (s, 0.0, 0.0))[2] for x in p]) for s in shifts])])
    was, steps = None, []
    for f in range(sc.frame_end - 40, sc.frame_end - 30):
        now = runs(f)
        assert min(len(now[0]), len(now[1])) > 500
        if was is not None:
            steps.append([went(p, q) for p, q in zip(was, now)])
        was = now
    steps = np.array(steps)
    assert np.allclose(steps[:, 0], -0.06, atol=1e-3), steps                              # 1.5 m/s: the side that digs carries the soil up
    assert np.allclose(steps[:, 1], 0.06, atol=1e-3), steps                               # and the other one goes down
    share = np.abs(steps) / m.pitch
    assert (np.abs(share - np.round(share)) > 0.2).all()                                 # never by about whole links: it is seen to run


def test_build_says_when_the_chain_stands_still_or_seems_to(film):
    from fresing_render.blender import chain_make, tracks
    sc, _got, _r = film
    anim = sc.fresing.animations[sc.fresing.animations_index]
    item = tracks.find(sc, X.CHAIN)
    n = sc.frame_end
    assert chain_make.after_build(sc, n) == []
    run = next(b for b in anim.blocks if b.kind == "MOTOR")
    m, _st = chain_make.solved(item)
    from fresing_render.blender import paths
    fc = next(f for f in paths._fcurves(sc.fresing.joints[item.joint].motion) if "fr_value" in f.data_path)
    keep = [tuple(k.co) for k in fc.keyframe_points]

    def speed(v):                                                                        # (as the step's keys would be at this speed)
        for k, (x, y) in zip(fc.keyframe_points, keep):
            k.co = x, y * v / 1.5
        fc.update()
        return chain_make.after_build(sc, n)
    try:
        said = speed(m.pitch * 25.0 * 1.02)
        assert len(said) == 1 and "seems to stand still" in said[0] and "m/s it is seen running" in said[0], said
        assert speed(0.4 * m.pitch * 25.0) == []
        said = speed(0.0)
        assert len(said) == 1 and "digs but stands still" in said[0] and "Add a Run motor step" in said[0], said
    finally:
        speed(1.5)
    assert run.speed_mmin == pytest.approx(90.0)
