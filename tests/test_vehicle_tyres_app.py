"""Tyres that squash (task 0847e), in Blender without a window: the drawn tyre stands flat on the ground and nowhere in it, whatever its
wheel's turn; the nodes are the sums; Round changes nothing; Stop leaves nothing behind; tracks, twins, a tyre of several parts; the clash
check and the 3D page. The sums: tests/test_vehicle_tyres.py."""

import math

import numpy as np
import pytest
from test_vehicle_ride_app import addon, drives, floor, fresh, mesh, ridge  # noqa: F401 - the module's fixture

import bpy
from fresing_render.blender import animation, build, clash, vehicle_ride as RD, vehicle_rig as VR, vehicle_tyres as VT
from fresing_render.core import vehicle_rig as V, vehicle_tyres as T

SPLIT_FROM = "test_vehicle_ride_app"


def points(me) -> np.ndarray:
    co = np.empty(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).astype(float)


def drawn(ob) -> np.ndarray:
    """A part's points in the world, as Blender draws it at this frame."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    W = np.array(ev.matrix_world, float)
    return points(ev.data) @ W[:3, :3].T + W[:3, 3]


def tyres_of(scene, rig) -> dict:
    """{wheel key: its tyre parts}, by the look at their shapes."""
    w = VT.Wheels(scene, rig, VR.spec(rig))
    return {k: [t.ob for t in ts] for k, ts in w.tyres.items()}


def test_a_tyre_stands_flat_on_the_ground_and_the_nodes_are_the_sums():
    scene, root, rig = fresh()
    floor()
    ridge(12.0, 3.0, 0.06)
    VT.put(rig, T.NORMAL)
    a, _b = drives(scene, root, [(0, 0), (28, 0)])
    got = animation.bake(scene, a)
    assert not got["warnings"]
    f0, ride = RD.LAST[rig.uid]
    assert 0.015 < ride.squash < 0.03                                  # a car's tyre gives 2 cm
    obs = tyres_of(scene, rig)
    assert len(VT.dressed(scene)) == 4 and {o.name for v in obs.values() for o in v} == {o.name for o in VT.dressed(scene)}
    wide = []
    for f in (1, 30, 63, 64, 100):                                     # standing, rolling, on the bump, after it
        scene.frame_set(f)
        for key, (ob,) in obs.items():
            P = drawn(ob)
            i = min(max(f - f0, 0), len(ride.contact[key][0]) - 1)
            x = P[:, 0].mean()
            if x < 11.0 or x > 16.5:                                   # on the flat
                low = P[:, 2].min()
                assert -0.0015 < low < 0.003, (f, key, low)
                on = P[P[:, 2] < low + 0.004]
                long = np.ptp(on[:, 0])
                assert 0.12 < long < 0.40, (f, key, long)              # the flat's length
                wide.append(np.ptp(P[P[:, 2] < 0.12][:, 1]) - np.ptp(P[P[:, 2] > 0.60][:, 1]))
            # the nodes against the sums, at the points of the CAD part
            t = next(t for t in VT.Wheels(scene, rig, VR.spec(rig)).tyres[key])
            ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            reach, up = ride.contact[key][0][i], ride.contact[key][1][i]
            n = np.linalg.inv(np.array(ev.matrix_world, float)[:3, :3]) @ up
            want = T.shaped(points(ob.data), t.hub, t.axle, t.look, reach, V.unit(n), T.bulge_of(t.look, 0.05))
            assert np.abs(points(ev.data)[:len(want)] - want).max() < 1e-4, (f, key)
    assert min(wide) > 0.006                                           # it bulges beside the ground, not at the top


def test_round_is_as_before_and_stop_leaves_nothing_behind():
    scene, root, rig = fresh()
    floor()
    a, _b = drives(scene, root, [(0, 0), (20, 0)])
    parts = {o.name: (len(o.modifiers), sorted(o.keys())) for o in scene.objects if o.type == "MESH"}
    animation.bake(scene, a)
    f0, one = RD.LAST[rig.uid]
    assert not VT.dressed(scene) and one.squash == 0.0 and "FR tyre 1" not in bpy.data.node_groups
    scene.frame_set(40)
    high = float(root.matrix_world.translation.z)
    animation.clear_keys(scene)
    before = VR.spec(rig)
    VT.put(rig, T.SOFT)
    assert VT.get(rig) == T.SOFT and not VR.is_stale(rig)              # the joints stay as they are
    animation.bake(scene, a)
    scene.frame_set(40)
    low = float(root.matrix_world.translation.z)
    f0, two = RD.LAST[rig.uid]
    assert abs((high - low) - two.squash) < 2e-3 and two.squash > 0.03
    n = len(bpy.data.meshes)
    animation.bake(scene, a)                                           # twice is the same
    assert len(VT.dressed(scene)) == 4 and len(bpy.data.meshes) == n
    animation.clear_keys(scene)
    assert {o.name: (len(o.modifiers), sorted(o.keys())) for o in scene.objects if o.type == "MESH"} == parts
    assert not [m for m in bpy.data.meshes if m.name.startswith(VT.MESH)] and "FR tyre 1" not in bpy.data.node_groups
    VT.put(rig, T.ROUND)
    assert VR.spec(rig) == before


def test_it_rolls_without_slipping_on_its_flat():
    scene, root, rig = fresh()
    floor()
    VT.put(rig, T.NORMAL)
    a, _b = drives(scene, root, [(0, 0), (25, 0)])
    animation.bake(scene, a)
    f0, ride = RD.LAST[rig.uid]
    j = VR.joints_of(scene, rig)["1L.roll"]
    from fresing_render.blender import joints
    turn, way = [], []
    for f in (50, 90):
        scene.frame_set(f)
        turn.append(joints.get_value(j))
        way.append(float(root.matrix_world.translation.x))
    r = (way[1] - way[0]) / (turn[1] - turn[0])
    assert abs(r - T.rolling(0.36, ride.squash)) < 5e-4 and r < 0.3555


def test_twin_tyres_of_a_truck_bulge_without_touching():
    scene, root, rig = fresh("test_truck")
    floor()
    VT.put(rig, T.SOFT)
    a, _b = drives(scene, root, [(0, 0), (25, 0)])
    animation.bake(scene, a)
    w = VT.Wheels(scene, rig, VR.spec(rig))
    twins = {k: ts for k, ts in w.tyres.items() if ts[0].look.apart > 0}
    assert len(twins) == 2 and all(len(ts) == 2 for ts in twins.values())
    scene.frame_set(60)
    for ts in twins.values():
        spans = sorted((float(P[:, 1].min()), float(P[:, 1].max())) for P in (drawn(t.ob) for t in ts))
        assert spans[1][0] - spans[0][1] > 0.1 * ts[0].look.gap > 0.0
        assert all(-0.002 < drawn(t.ob)[:, 2].min() < 0.003 for t in ts)


def test_a_tyre_of_several_parts_and_one_that_hides_with_others():
    """The tread and the wall are parts of their own: both are pressed flat; keys that show and hide them stay."""
    import bmesh
    scene, root, rig = fresh()
    floor()
    key, (ob,) = next(iter(tyres_of(scene, rig).items()))
    look = VT.Wheels(scene, rig, VR.spec(rig)).tyres[key][0]
    # its left half gets a part of its own below the same joint
    half = ob.copy()
    half.data = ob.data.copy()
    half.name, half["fr_uid"] = "Half tyre", "half-tyre"
    scene.collection.objects.link(half)
    for o, side in ((ob, 1.0), (half, -1.0)):
        o.data = o.data.copy()
        bm = bmesh.new()
        bm.from_mesh(o.data)
        axle, hub = look.axle, look.hub
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if side * float((np.array(f.calc_center_median()) - hub) @ axle) < -1e-4],
                         context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    for name in ("data", "made"):
        sp = VR._load(getattr(rig, name))
        d = sp["axles"][int(key[0]) - 1]["sides"][key[1]]
        d["wheel"]["parts"].append("half-tyre")
        setattr(rig, name, VR._text(sp))
    VT.put(rig, T.NORMAL)
    a, _b = drives(scene, root, [(0, 0), (25, 0)])
    got = animation.bake(scene, a)
    assert not got["warnings"] and len(VT.dressed(scene)) == 5
    scene.frame_set(50)
    for o in (ob, half):
        assert -0.0015 < drawn(o)[:, 2].min() < 0.003


def test_wheels_in_a_track_stay_round():
    scene, root, rig = fresh()
    floor()
    VT.put(rig, T.NORMAL)
    t = scene.fresing.tracks.add()
    t.enabled = False
    t.wheels.add().joint = VR.joints_of(scene, rig)["1L.roll"].name
    a, _b = drives(scene, root, [(0, 0), (20, 0)])
    got = animation.bake(scene, a)
    assert not VT.dressed(scene) and any("stay round: its wheels run in a track" in w for w in got["warnings"])
    _f0, ride = RD.LAST[rig.uid]
    assert ride.squash == 0.0
    scene.frame_set(40)
    assert all(abs(drawn(o)[:, 2].min()) < 0.004 for (o,) in tyres_of(scene, rig).values())


def test_the_clash_check_and_the_page():
    from fresing_render.blender import web3d, web3d_drawn
    scene, root, rig = fresh()
    floor()
    VT.put(rig, T.SOFT)
    a, _b = drives(scene, root, [(0, 0), (20, 0)])
    animation.bake(scene, a)
    ob = VT.dressed(scene)[0]
    me = ob[clash.CLASH_MESH]
    P = points(me)
    t = next(t for ts in VT.Wheels(scene, rig, VR.spec(rig)).tyres.values() for t in ts if t.ob == ob)
    _a, q = T.round_of(P, t.hub, t.axle)
    _f0, ride = RD.LAST[rig.uid]
    assert 0.36 - 3 * ride.squash < q.max() < 0.36 - ride.squash      # as small as it ever gets, and no smaller
    assert "flat of 4 tyres" in VT.web_left_out(scene)[0]
    scene.frame_set(30)
    assert not web3d_drawn.is_drawn(ob) and not web3d_drawn.shaped(ob)
    assert ob in web3d.light_targets(scene)


def test_the_buttons_and_the_tick():
    from fresing_render.blender import vehicle_blur as VB
    scene, root, rig = fresh()
    floor()
    scene.fresing.vehicle_rigs_index = 0 if hasattr(scene.fresing, "vehicle_rigs_index") else None
    assert bpy.ops.fresing.vehicle_tyres(air="SOFT") == {"FINISHED"} and VT.get(rig) == T.SOFT
    assert bpy.ops.fresing.vehicle_tyres(air="ROUND") == {"FINISHED"} and VT.get(rig) == T.ROUND
    a, b = drives(scene, root, [(0, 0), (20, 0)])
    r = scene.render
    r.motion_blur_position, r.motion_blur_shutter = "CENTER", 0.3
    animation.bake(scene, a)
    assert not VB.apply(scene, 20) and not r.use_motion_blur            # off, unless ticked
    b.drive_blur = True
    assert a.stale if hasattr(a, "stale") else True
    animation.bake(scene, a)
    (f0, last), = VB.frames(scene)
    assert VB.apply(scene, f0 + 3) and r.use_motion_blur and r.motion_blur_position == "START" and r.motion_blur_shutter == VB.SHUTTER
    assert not VB.apply(scene, last) and not r.use_motion_blur and r.motion_blur_position == "CENTER"
    assert r.motion_blur_shutter == pytest.approx(0.3)
    VB.apply(scene, f0 + 3)
    animation.clear_keys(scene)
    assert not r.use_motion_blur and not VB.frames(scene) and VB.WAS not in scene
    animation.bake(scene, a)                                           # the user's own motion blur is not ours to switch
    r.use_motion_blur = True
    assert VB.apply(scene, f0 + 3) and r.motion_blur_position == "CENTER"
    VB.apply(scene, last)
    animation.clear_keys(scene)
    assert r.use_motion_blur
    words = VB.why(scene, scene.fresing.drives[0], 25)
    assert "from 20 km/h" in words and "backwards" in words


def test_a_crossing_a_bend_and_two_drives_in_a_row():
    """Bends, a second drive and a pause between: every key is there, in order, and the tyres stand on the floor all the way."""
    scene, root, rig = fresh()
    floor()
    VT.put(rig, T.NORMAL)
    a, _b = drives(scene, root, [(0, 0), (10, 0), (18, 8)])
    drives(scene, root, [(18, 8), (18, 20)])
    animation.bake(scene, a)
    ob = VT.dressed(scene)[0]
    from bpy_extras import anim_utils
    bag = anim_utils.action_get_channelbag_for_slot(ob.animation_data.action, ob.animation_data.action_slot)
    curves = [c for c in bag.fcurves if VT.MOD in c.data_path]
    assert len(curves) == 4
    for c in curves:
        x = [q.co[0] for q in c.keyframe_points]
        assert x == sorted(set(x))
    for f in range(1, scene.frame_end, 17):
        scene.frame_set(f)
        for (o,) in tyres_of(scene, rig).values():
            assert -0.002 < drawn(o)[:, 2].min() < 0.006, f


def test_the_shading_goes_along_with_the_shape():
    """Normals: on the flat they look at the ground, at the top they are the CAD part's own, on the walls they follow the bulge."""
    scene, root, rig = fresh()
    floor()
    VT.put(rig, T.SOFT)
    a, _b = drives(scene, root, [(0, 0), (20, 0)])
    animation.bake(scene, a)
    scene.frame_set(1)
    ob = VT.dressed(scene)[0]
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    P, W = drawn(ob), np.array(ob.matrix_world, float)[:3, :3]
    N = np.empty(3 * len(me.loops), np.float32)
    me.corner_normals.foreach_get("vector", N)
    N = N.reshape(-1, 3) @ W.T
    v, f = np.empty(len(me.loops), np.int32), np.empty(len(me.polygons), np.int32)
    me.loops.foreach_get("vertex_index", v)
    me.polygons.foreach_get("loop_total", f)
    F = np.empty(3 * len(me.polygons), np.float32)
    me.polygons.foreach_get("normal", F)
    F = np.repeat(F.reshape(-1, 3) @ W.T, f, axis=0)
    area = np.empty(len(me.polygons), np.float32)
    me.polygons.foreach_get("area", area)
    area = np.repeat(area, f)
    tread = (P[v][:, 2] < 0.003) & (F[:, 2] < -0.99)
    assert tread.sum() > 20 and N[tread][:, 2].mean() < -0.97
    off = np.degrees(np.arccos(np.clip((N * F).sum(1), -1, 1)))
    assert np.average(off, weights=area) < 6.0 and np.average(off > 25.0, weights=area) < 0.02


def test_up_a_ramp_and_along_a_side_slope():
    """The flat lies on the ground's own slope, both ways – measured square to it."""
    for along, side in ((0.18, 0.0), (0.0, 0.12), (0.1, 0.08)):
        scene, root, rig = fresh()
        n = 60.0
        mesh("slope", [(x, y, along * x + side * y) for x in (-n, n) for y in (-n, n)], [(0, 2, 3, 1)])
        bpy.context.view_layer.update()
        VT.put(rig, T.NORMAL)
        a, _b = drives(scene, root, [(0, 0), (22, 0)])
        animation.bake(scene, a)
        up = np.array([-along, -side, 1.0]) / math.sqrt(1 + along ** 2 + side ** 2)
        for f in (1, 50, 80):
            scene.frame_set(f)
            for key, (o,) in tyres_of(scene, rig).items():
                high = drawn(o) @ up
                assert -0.004 < high.min() < 0.004, (along, side, f, key, high.min())
                assert (high < high.min() + 0.004).sum() > 60, (along, side, f, key)


def test_a_wheel_of_one_part():
    """Tyre, rim and disc in one mesh, as the library's vehicles have them: only the tyre's outside gives way."""
    scene, root, rig = fresh()
    floor()
    VT.put(rig, T.NORMAL)
    sp = VR.spec(rig)
    names = {VR._uid(o): o for o in VR.parts_below(root)}
    ob = None
    for i, s, d in V.stations(sp):
        ids = d["wheel"]["parts"]
        tyre = next(names[u] for u in ids if "Tyre" in names[u].name)
        rim = next(names[u] for u in ids if "Rim" in names[u].name)
        P, Q = points(tyre.data), points(rim.data)
        M = np.linalg.inv(np.array(tyre.matrix_world)) @ np.array(rim.matrix_world)
        F = [tuple(p.vertices) for p in tyre.data.polygons] + [tuple(v + len(P) for v in p.vertices) for p in rim.data.polygons]
        me = bpy.data.meshes.new("Wheel in one")
        me.from_pydata(np.vstack([P, Q @ M[:3, :3].T + M[:3, 3]]).tolist(), [], F)
        tyre.data = me
        rim.data = bpy.data.meshes.new("nothing")
        ob, k, r_in = tyre, len(P), points(me)
    a, _b = drives(scene, root, [(0, 0), (20, 0)])
    got = animation.bake(scene, a)
    assert not got["warnings"] and len(VT.dressed(scene)) == 4
    scene.frame_set(1)
    P = drawn(ob)
    assert -0.0015 < P[:, 2].min() < 0.003
    ev = points(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)[:len(r_in)]
    assert np.abs(ev[k:] - r_in[k:]).max() < 1e-5                       # the rim is as drawn
    assert np.abs(ev[:k] - r_in[:k]).max() > 0.01


def test_a_build_that_fails_leaves_nothing_for_the_next(monkeypatch):
    scene, root, rig = fresh()
    floor()
    VT.put(rig, T.NORMAL)
    a, b = drives(scene, root, [(0, 0), (20, 0)])
    from fresing_render.blender import vehicle_drive as VD

    def fails(*_a):
        raise RuntimeError("half way")
    with monkeypatch.context() as m:
        m.setattr(VD, "_said", fails)
        try:
            animation.bake(scene, a)
        except RuntimeError:
            pass
    b.enabled = False
    other = scene.fresing.animations.add()
    other.name = "Nothing drives"
    animation.bake(scene, a)
    assert not VT.dressed(scene)
