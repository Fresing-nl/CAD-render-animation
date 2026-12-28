"""Task 0861c: the live ground on the detailed ocean floor – that floor's patches, pebbles, shells and stones run on over it
(``blender/soil_finds.py``, ``ocean_floor._live_look_group`` / ``_live_things_group``)."""

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

from test_soil_app import at, film, live, registered, sc  # noqa: E402,F401
from fresing_render.blender import build, ocean_floor, place, soil, soil_draw, soil_example, soil_finds, surroundings, world  # noqa: E402
from fresing_render.core import soil as C  # noqa: E402


def test_what_is_dug_pressed_or_covered():
    """The picture's numbers against the ground read cell by cell, at any window and step."""
    n = C.TILE
    f = C.Field("Dry sand", cell=0.05)
    rng = np.random.default_rng(3)
    S, L = np.zeros((n, n), np.float32), np.zeros((n, n), np.float32)
    S[5:9, 5:20], S[20:30, 8:30], L[20:30, 8:30] = -0.3, 0.2, 0.2             # a pit; a heap on ground nothing dug
    S[32:36, 3:30], L[32:36, 3:30] = 0.1, 0.4                                 # and one over a pit
    f.put(0, 0, S, L, np.zeros((n, n), np.float32))
    f.put(-2, 1, *(rng.normal(0, 0.01, (n, n)).astype(np.float32) for _ in range(2)), np.zeros((n, n), np.float32))
    low = np.full((n, n, 5), np.inf, np.float32)
    low[12:15, :, 0], low[16:18, :, 0] = 0.0, 0.3                             # a skid on the ground; a part that went by above it
    prints = {(0, 0): low, (1, 0): low}
    for i0, j0, step in ((-2 * n - 7, -5, 1), (-2 * n - 7, -5, 3), (3, 4, 2), (-100, -100, 7)):
        got = soil_finds.lies(f, i0, j0, 40, 33, step, prints)
        s, l = f.read(i0, j0, 39 * step + 1, 32 * step + 1)
        assert np.array_equal(got[..., 0], s[::step, ::step]) and np.array_equal(got[..., 1], l[::step, ::step])
    got = soil_finds.lies(f, 0, 0, 2 * n, n, 1, prints)[..., 2]
    want = np.ones((n, 2 * n))
    want[5:9, 5:20] = want[32:36, 3:30] = want[12:15] = 0.0
    assert np.array_equal(got, want)


def _floor(sc, much=0.8, kind="GRAVEL"):  # noqa: F811
    s = sc.fresing
    s.background, s.sea_depth, s.sea_cutaway = "SEA", 6.0, True
    s.sea_floor, s.sea_floor_kind, s.sea_floor_much = True, kind, much
    world.apply(sc, s)
    root = build.model_roots(sc)[0]
    place.move(sc, [root], Matrix.Translation((0.0, 0.0, surroundings.seabed_z(sc))))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    eye = Vector((1.0, -4.0, surroundings.seabed_z(sc) + 3.0))
    cam.matrix_world = Matrix.LocRotScale(eye, (Vector((1.5, 0, eye.z - 3)) - eye).to_track_quat("-Z", "Y"), None)
    sc.camera = cam
    bpy.context.view_layer.update()
    soil_example.add_joints(sc)
    soil_example.add_parts(sc)
    film(sc)
    world.apply(sc, s)
    soil.run_of(sc).stale = True
    soil.refresh(sc)
    return soil.run_of(sc)


def _as_a_render():
    """The floor's trees draw what a render sees."""
    for n in [n for g in bpy.data.node_groups for n in g.nodes if n.bl_idname == "GeometryNodeIsViewport"]:
        flag = n.id_data.nodes.new("FunctionNodeInputBool")
        flag.boolean = False
        for to in [k.to_socket for k in n.outputs[0].links]:
            n.id_data.links.new(flag.outputs[0], to)


def _lying(sc, ob):  # noqa: F811
    """[(kind, x, y, z, size)] of what an object's modifier lays out, as a render sees it."""
    hidden, ob.hide_viewport = ob.hide_viewport, False
    bpy.context.view_layer.update()
    out = []
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance and i.parent is not None and i.parent.original == ob:
            m = np.array(i.matrix_world)
            out.append((i.object.name.split()[2], *m[:3, 3], np.linalg.norm(m[:3, 0])))
    ob.hide_viewport = hidden
    bpy.context.view_layer.update()
    return out


def _spots(rows, kinds=("pebble", "shell")) -> np.ndarray:
    return np.array([r[1:] for r in rows if r[0] in kinds]).reshape(-1, 4)


def test_the_floor_runs_on_over_the_live_ground(sc):  # noqa: F811
    r = _floor(sc)
    at(sc, 1)
    bed_ob = r.seabed()
    _as_a_render()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    def layer(ob, name):
        me, M = ob.evaluated_get(dg).data, ob.evaluated_get(dg).matrix_world
        co, v = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        me.attributes[name].data.foreach_get("vector", v)
        return co.reshape(-1, 3) @ np.array(M.to_3x3()).T + np.array(M.translation), v.reshape(-1, 3)
    x0, y0, x1, y1 = soil_draw.bed_rect(sc)
    for name in (ocean_floor.LOOK, ocean_floor.PLACE):
        P, v = layer(bed_ob, name)
        Q, w = layer(r.bed.ob, name)
        rim = (np.abs(P[:, 0] - np.clip(P[:, 0], x0, x1)) < 0.3) & (np.abs(P[:, 1] - np.clip(P[:, 1], y0, y1)) < 0.3)
        rim &= (P[:, 0] < x0 + 0.3) | (P[:, 0] > x1 - 0.3) | (P[:, 1] < y0 + 0.3) | (P[:, 1] > y1 - 0.3)
        near = np.linalg.norm(P[rim][:, None, :2] - Q[None, :, :2], axis=2)
        k, d = near.argmin(1), near.min(1)
        assert (d < 0.4).sum() > 30
        off = np.abs(v[rim] - w[k])[d < 0.4].max(1)
        assert np.median(off) < 0.06 and np.ptp(w, axis=0).max() > 0.2          # (the same patches, and there are patches)
        if len(r.pool.of):                                                     # the tiles where it is dug too
            ob = next(r.pool.obs[i] for i in r.pool.of.values())
            T, u = layer(ob, name)
            near = np.linalg.norm(T[::97, None, :2] - Q[None, :, :2], axis=2)
            assert np.median(np.abs(u[::97] - w[near.argmin(1)]).max(1)) < 0.08


def test_what_lay_there_lies_there_until_it_is_dug(sc):  # noqa: F811
    r = _floor(sc)
    at(sc, 1)
    finds = r.finds
    assert finds.on and finds.ob.hide_viewport and not finds.ob.hide_render
    first = _lying(sc, finds.ob)
    x0, y0, x1, y1 = soil_draw.bed_rect(sc)
    a = _spots(first)
    assert len(a) > 100 and (a[:, 0] > x0 - 0.6).all() and (a[:, 0] < x1 + 0.6).all()
    assert (a[:, 1] > y0 - 0.6).all() and (a[:, 1] < y1 + 0.6).all()
    # round the bed the floor's own things lie on
    things = next(o for o in surroundings.seabed_objects() if o.get(surroundings.TAG) == "stones")
    _as_a_render()
    own = np.array([q[1:3] for q in _lying(sc, things)]).reshape(-1, 2)
    near = np.maximum(np.maximum(x0 - own[:, 0], own[:, 0] - x1), np.maximum(y0 - own[:, 1], own[:, 1] - y1))
    assert (near > -0.1).all() and (near < 3.0).sum() > 100, (len(own), near.min(), int((near < 3.0).sum()))
    # the very things the floor has there when its clear way is not in the way
    ways = next(ob for ob in ocean_floor._objects() if ob.name == ocean_floor.WAYS)
    for v in ways.data.vertices:
        v.co.x += 1000.0
    ways.data.update()
    things.modifiers[soil_draw.CUT].show_viewport = False              # (what cuts them off at the bed)
    b = _spots(_lying(sc, things))
    off = np.linalg.norm(a[:, None, :2] - b[None, :, :2], axis=2)
    k = off.argmin(1)
    assert np.quantile(off.min(1), 0.95) < 0.002 and np.median(np.abs(a[:, 3] - b[k, 3])) < 1e-4


def test_dug_away_come_up_and_the_same_after_a_jump(sc):  # noqa: F811
    r = _floor(sc)
    at(sc, 1)
    before = _spots(_lying(sc, r.finds.ob))
    for k in range(2, 52):
        sc.frame_set(k)
    played = sorted(_lying(sc, r.finds.ob))
    pic = np.array(r.finds.im.pixels[:])
    after = _spots(played)
    level = surroundings.seabed_z(sc)
    f, h = r.sim.f, r.shift()
    S, L, _ = np.moveaxis(np.array([[*(v[0, 0] for v in f.read(int((x + h) // f.cell), int((y + h) // f.cell), 1, 1)), 0.0]
                                    for x, y in after[:, :2]]), 1, 0)
    up = L > 0.03
    z = after[:, 2] - level
    on, under = np.abs(z - S) < 0.13, np.abs(z) < 0.13                               # on the soil, or where it lay, buried
    assert (on | under)[up].mean() > 0.98 and (on & (S > 0.2)).sum() > 5             # (at a heap's steep side the cell beside)
    odd = ~up & (z < -0.13)
    assert odd.mean() < 0.01                                            # none hangs where the trench is
    dug = [b for b in before if f.at(np.array([b[0]]), np.array([b[1]]))[0] < -0.1]
    assert dug and all(np.linalg.norm(after[:, :3] - b[:3], axis=1).min() > 0.02 for b in dug)
    sc.frame_set(5)
    assert sorted(_lying(sc, r.finds.ob)) != played
    sc.frame_set(51)
    assert np.array_equal(np.array(r.finds.im.pixels[:]), pic)
    assert np.allclose([p[1:] for p in sorted(_lying(sc, r.finds.ob))], [p[1:] for p in played], atol=1e-5)
    # no crumbs: nothing comes up
    sc.fresing.soil.crumbs = False
    soil.refresh(sc)
    sc.frame_set(50)
    sc.frame_set(51)
    assert len(_lying(sc, r.finds.ob)) < len(played)


def test_a_plain_seabed_has_none(sc):  # noqa: F811
    r = _floor(sc)
    at(sc, 20)
    assert r.finds.on
    sc.fresing.sea_floor = False
    world.apply(sc, sc.fresing)
    soil.refresh(sc)
    r = soil.run_of(sc)
    at(sc, 20)
    assert not r.finds.on and r.finds.ob.hide_render and not _lying(sc, r.finds.ob)
    assert r.bed.ob.modifiers.get(soil_draw.FLOOR) is None and not r.pool.floor
    sc.fresing.sea_floor = True
    world.apply(sc, sc.fresing)
    soil.refresh(sc)
    at(sc, 20)
    assert soil.run_of(sc).finds.on and _lying(sc, soil.run_of(sc).finds.ob)
