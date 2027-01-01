"""1023d – measure the actual drawn spans, independently of the tangent solver."""
import numpy as np
import pytest

from fresing_render.lifting_model import classes as C, equipment as E, rope_way


@pytest.mark.parametrize("name", C.names())
def test_pitch_diameters(name):
    data = E.reeving(name)
    assert min(data["head_r"], data["block_r"], *(g["r"] for g in data["guides"])) >= 10 * data["rope_d"]


@pytest.mark.parametrize("name", C.names())
def test_tangency_in_motion(name):
    pytest.importorskip("bpy")
    from tools import build_check as tool
    c = C.CLASSES[name]
    layout = C.layout(name)
    data = E.reeving(name)
    for i, pose in enumerate(rope_way.poses(c, layout)):
        pose["Slew"] = (37 * i) % 360 - 180
        room = C.hook_point(layout, pose)[2]
        if room < 0:
            continue
        pose["Hoist"] = min(room, layout.pts["hmax"]) * (i % 5) / 4
        pieces = []
        ropes = tool._reeve(layout, data, c.hook_falls, C.motions(layout, pose), pieces, mesh=False)
        for line in ropes:
            for (a, _, end), (b, start, _) in zip(line.contacts, line.contacts[1:]):
                span = line.path[start] - line.path[end]
                span /= np.linalg.norm(span)
                for wheel, index in ((a, end), (b, start)):
                    if not wheel.r:
                        continue
                    normal = (line.path[index] - wheel.centre) / wheel.r
                    assert abs(normal @ span) < 1e-6, (name, pose, wheel.name)
                    assert np.cross(wheel.axis, normal) @ span > .99
                if a.role == "drum":
                    assert abs(span @ a.axis) < np.sin(np.radians(2))
            for wheel, start, end in line.contacts:
                arc = line.path[start:end + 1] - wheel.centre
                if len(arc) > 1:
                    # Keep the original 12 degree chord limit even on the
                    # shortest guide wrap at the opposite end of the stroke.
                    assert np.max(np.linalg.norm(np.diff(arc, axis=0), axis=1)) <= 2 * wheel.r * np.sin(np.radians(6)) + 1e-9
                    assert np.all(np.cross(arc[:-1], arc[1:]) @ wheel.axis >= -1e-10), (pose, wheel.name)


@pytest.mark.parametrize("name,pose", [
    ("AT-40", {"Luff": 82., "Telescope": 7100.}),
    ("CC-750", {"Luff": -30., "Jib": -35.}),
    ("KB-20", {"Main boom": 55., "Knuckle": 40., "Extension": 1430.}),
])
def test_blender_follows_the_moving_axles(name, pose):
    _check_drawing(name, 0, [({}, .02), (dict(pose, Slew=115., Hoist=780.), .075)])


@pytest.mark.parametrize("name", C.names())
def test_web_rope_across_the_boom_range(name):
    """1023j: compare each rope to Blender throughout the boom limits, including reverse bends."""
    from fresing_render.core import lifting_reeve as rv
    c = C.CLASSES[name]
    poses = rope_way.poses(c, C.layout(name))
    for which in range(rv.from_data(E.reeving(name), c.hook_falls).ropes):
        states = [(dict(pose, Slew=(i * 37) % 360 - 180, Hoist=780.), .02 + .01 * (i % 6))
                  for i, pose in enumerate(poses)]
        _check_drawing(name, which, states)


def _check_drawing(name, which, states):
    """Check Blender's evaluated vertices after moving the existing hooks.
    No callbacks, re-reeving, or use of the pose in the nodes."""
    bpy = pytest.importorskip("bpy")
    from mathutils import Matrix
    from fresing_render.blender import lifting_rope as drawing, web3d_rope
    from fresing_render.core import web3d_rope as page
    from fresing_render.core import lifting_reeve as rv

    layout = C.layout(name)
    data = E.reeving(name)
    spec = rv.from_data(data, C.CLASSES[name].hook_falls)
    coll = bpy.context.scene.collection
    obs = []
    trees = []

    def empty():
        ob = bpy.data.objects.new("Test joint", None)
        obs.append(ob)
        coll.objects.link(ob)
        return ob

    try:
        coil = empty()
        frames, targets, joints = {}, {}, {}
        hoist = layout.joint("Hoist")
        axes = [("drum", data["drum"]["joint"], data["drum"]["centre"]),
                ("head", hoist["rides_on"], hoist["point"]),
                ("block", "Hoist", np.array(layout.hook_point) + [0, 0, data["block_above_hook"]])]
        axes += [(f"guide {i}", g["joint"], g["centre"]) for i, g in enumerate(data["guides"], 1)]
        for key, joint, point in axes:
            frames[key] = C.M4(t=np.asarray(point) / 1000)
            targets[key] = empty()
            joints[key] = joint
        bpy.context.view_layer.update()
        tube = drawing._tube_tree("Test tube", spec.rope_d/2)
        trees.append(tube)
        pts = rv.path(spec, None, None, rope=which, frames=frames)
        rope = drawing._draw_rope("Test rope", pts, {k: (m, joints[k]) for k, m in frames.items()},
                                  targets, 1., tube, coll, spec, which, coil)
        obs.append(rope)
        trees.append(rope.modifiers["FR rope tangents"].node_group)
        bpy.context.view_layer.update()
        surface = rope.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        assert len(surface.vertices) == 8 * len(pts)
        assert sum(e.use_edge_sharp for e in surface.edges) >= 16  # two end caps
        assert "fr_arc" not in surface.attributes and "fr_wheel" not in surface.attributes
        rope.modifiers["FR rope tube"].show_viewport = False
        # Bind once, then move the carriers and winding independently of the web entry.
        world, group, hooks = web3d_rope.line(rope)
        carriers = [h.object for h in hooks]
        places = [np.array(ob.matrix_world) for ob in carriers]
        entry = page.entry(world, group, list(range(len(hooks))), places, spec.rope_d/2, 8, (1, 1, 1), 0, 0)
        assert web3d_rope._wheels(rope, entry, group, places, {coil: len(hooks)})
        for state, extra in states:
            M = C.motions(layout, state)
            now = {}
            for key, joint in joints.items():
                m = M[joint].copy()
                m[:3, 3] /= 1000
                targets[key].matrix_world = Matrix(m.tolist())
                now[key] = m @ frames[key]
            coil.scale = (spec.drum_r + spec.rope_d + extra, spec.drum_r + spec.rope_d + extra, -1.)
            bpy.context.view_layer.update()
            drawn = rope.evaluated_get(bpy.context.evaluated_depsgraph_get())
            actual = np.array([v.co[:] for v in drawn.data.vertices])
            path = rv.path(spec, None, None, rope=which, drum_out=coil.scale.x - spec.rope_d/2, frames=now)
            expected = np.array([(now[k] @ np.r_[p, 1])[:3] for k, p in path])
            np.testing.assert_allclose(actual, expected, atol=.0001, rtol=0)
            line = page.points(entry, [np.array(ob.matrix_world) for ob in carriers + [coil]])
            assert np.linalg.norm(line - actual, axis=1).max() < .0001
    finally:
        for ob in reversed(obs):
            mesh = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if mesh is not None:
                bpy.data.meshes.remove(mesh)
        for ng in trees:
            bpy.data.node_groups.remove(ng)


@pytest.mark.parametrize("name,seat", [
    ("AT-40", 177.6103), ("AT-100", 280), ("AT-250", 360), ("AT-500", 468),
    ("CC-100", 298.8971), ("CC-300", 378), ("CC-750", 504), ("CC-1600", 612),
    ("KB-20", 90), ("KB-50", 114.6324), ("KB-100", 147.5), ("KB-200", 172.0221),
])
def test_original_hook_fits_below_larger_sheaves(name, seat):
    """The rigging measures the forging. Keep its original seat and clear the rim above the shank."""
    pytest.importorskip("OCP")
    from fresing_render.lifting_model import hooks
    s = hooks.spec_of(C.CLASSES[name])
    z = hooks.sizes(s)
    assert z.a == pytest.approx(seat, abs=.0001)
    top = z.zc + (.30 if s.kind == "single" else .32) * z.a + .36 * z.a
    assert top < s.axle - z.flange
