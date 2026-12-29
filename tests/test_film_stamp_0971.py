"""Stop the crane film, edit one render input and compare with a fresh film (0971)."""

import random

import pytest

bpy = pytest.importorskip("bpy")
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from test_film_stamp_0964 import addon, board, crane, film_stamp, finish, job, queue, write_png  # noqa: E402, F401

SPLIT_FROM = "test_film_stamp_0964"
CASES = ("weights", "parent", "curve", "generated", "file", "float", "large", "nodes",
         "samples", "easing", "blend", "driver", "marker", "compositor", "strip")


def motion(ob):
    for frame, x in [(1, 0), (5, 4)]:
        ob.delta_location.x = x
        ob.keyframe_insert("delta_location", index=0, frame=frame)
    ad = ob.animation_data
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves[0]


def empty(sc, name):
    ob = bpy.data.objects.new(name, None)
    sc.collection.objects.link(ob)
    return ob


def example(sc, tmp, kind):
    """Make the same starting film on each open. Return the single edit."""
    bpy.context.view_layer.update()
    cam = sc.camera
    at = cam.matrix_world @ Vector((0, 0, -4))
    if kind in ("file", "float", "large"):
        if kind == "file":
            im = bpy.data.images.load(write_png(tmp / "sign.png", (255, 0, 0)))
        else:
            size = 4001 if kind == "large" else 32
            im = bpy.data.images.new("Picture", size, size, float_buffer=kind == "float")
        board(sc, "Sign", im, at).rotation_euler = cam.rotation_euler

        def paint(blue):
            pixels = np.zeros((len(im.pixels) // 4, 4), np.float32)
            pixels[:, 3] = 1
            pixels[:, 2 if blue else 0] = 1
            im.pixels.foreach_set(pixels.ravel())
            im.update()
        if kind != "file":
            paint(False)
        return paint
    if kind == "curve":
        cu = bpy.data.curves.new("Line", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.12
        ob = bpy.data.objects.new("Line", cu)
        sc.collection.objects.link(ob)
        ob.location, ob.rotation_euler = at, cam.rotation_euler
        pts = cu.splines.new("POLY").points
        pts.add(3)
        for p, (x, y) in zip(pts, [(-1, -1), (-1, 1), (1, 1), (1, -1)]):
            p.co = (x, y, 0, 1)

        def swap(v):
            i = int(v * 3)
            pts[i].co, pts[i + 1].co = pts[i + 1].co.copy(), pts[i].co.copy()
        return swap
    bpy.ops.mesh.primitive_cube_add(size=1.2, location=at)
    ob = bpy.context.object
    if kind == "generated":
        ob["fr_test"] = True
        pts = ob.data.vertices

        def rearrange(v):
            i = int(v * 4)
            pts[i].co.x, pts[7 - i].co.x = pts[7 - i].co.x, pts[i].co.x
            ob.data.update()
        return rearrange
    if kind == "weights":
        group = ob.vertex_groups.new(name="Move")
        group.add(list(range(8)), 0, "REPLACE")
        mod = ob.modifiers.new("Move", "DISPLACE")
        mod.vertex_group, mod.direction, mod.strength = group.name, "X", 6
        return lambda v: group.add(list(range(8)), v, "REPLACE")
    if kind == "parent":
        parents = [empty(sc, f"Moving {i}") for i in range(3)]
        for i, parent in enumerate(parents):
            motion(parent)
            parent.animation_data.action_influence = (i + 1) / 3
        ob.parent = empty(sc, "Fixed")
        return lambda v: setattr(ob, "parent", parents[int(v * 3)])
    if kind == "driver":
        target = empty(sc, "Target")
        target.parent = empty(sc, "Moving")
        motion(target.parent)
        d = ob.driver_add("delta_location", 0).driver
        d.type = "AVERAGE"
        var = d.variables.new()
        var.type = "TRANSFORMS"
        t = var.targets[0]
        t.id, t.transform_type = target, "LOC_X"
        return lambda v: setattr(t, "transform_space", "LOCAL_SPACE" if v > 0.5 else "TRANSFORM_SPACE")
    if kind == "marker":
        other = cam.copy()
        sc.collection.objects.link(other)
        other.location.x += 3
        sc.timeline_markers.new("First", frame=1).camera = cam
        marker = sc.timeline_markers.new("Switch", frame=2)
        marker.camera = other
        return lambda v: setattr(marker, "frame", 3 + int(v * 3))
    if kind == "nodes":
        tree = bpy.data.node_groups.new("Move", "GeometryNodeTree")
        for direction in ("INPUT", "OUTPUT"):
            tree.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
        socket = tree.interface.new_socket(name="Shift", in_out="INPUT", socket_type="NodeSocketFloat")
        inp = tree.nodes.new("NodeGroupInput")
        move = tree.nodes.new("GeometryNodeTransform")
        tree.links.new(inp.outputs[0], move.inputs[0])
        tree.links.new(inp.outputs[1], move.inputs["Translation"])
        tree.links.new(move.outputs[0], tree.nodes.new("NodeGroupOutput").inputs[0])
        mod = ob.modifiers.new("Shift", "NODES")
        mod.node_group = tree

        def shift(v):
            getattr(mod.properties.inputs, socket.identifier).value = v * 4
            ob.update_tag()
        return shift
    if kind in ("compositor", "strip"):
        other = bpy.data.scenes.new("Insert")
        other.render.engine = "CYCLES"
        other.cycles.samples = 1
        other.cycles.use_denoising = False
        other.render.resolution_x = other.render.resolution_y = 32
        other.collection.objects.link(cam)
        insert = ob.copy()
        other.collection.objects.link(insert)
        other.camera = cam
        other.world = bpy.data.worlds.new("Insert")
        other.world.color = (1, 0, 0)
        other.world.use_nodes = True
        background = other.world.node_tree.nodes["Background"].inputs["Color"]
        background.default_value = (1, 0, 0, 1)
        if kind == "strip":
            sc.sequence_editor_create().strips.new_scene("Insert", other, 1, 1)
            return lambda v: setattr(background, "default_value", (0, 0, v, 1))
        else:
            tree = bpy.data.node_groups.new("Insert", "CompositorNodeTree")
            sc.compositing_node_group = tree
            tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            layer = tree.nodes.new("CompositorNodeRLayers")
            layer.scene = other
            tree.links.new(layer.outputs[0], tree.nodes.new("NodeGroupOutput").inputs[0])
        return lambda v: setattr(insert, "hide_render", True)
    fc = motion(ob)
    if kind == "samples":
        fc.convert_to_samples(1, 6)
        return lambda v: setattr(fc.sampled_points[1].co, "y", v * 5)
    if kind == "easing":
        k = fc.keyframe_points[0]
        k.interpolation, k.easing = "QUAD", "EASE_IN"
        return lambda v: setattr(k, "easing", "EASE_OUT" if v > 0.5 else "EASE_IN_OUT")
    assert kind == "blend"
    ad = ob.animation_data
    action, ad.action = ad.action, None
    strip = ad.nla_tracks.new().strips.new("Slide", 1, action)
    return lambda v: setattr(strip, "blend_in", 4 * v)


@pytest.mark.parametrize("kind", CASES)
def test_resume(tmp_path, monkeypatch, kind):
    project = finish(*crane(tmp_path), tmp_path)
    rendered = []
    real = queue._render_frame

    def record(scene, setup, f, *args):
        real_result = real(scene, setup, f, *args)
        rendered.append(f)
        return real_result

    monkeypatch.setattr(queue, "_render_frame", record)

    def run(name, stop=False):
        sc = project.open()
        edit = example(sc, tmp_path, kind)
        if not stop:
            edit(0.7)
        rendered.clear()
        queue.render_animation(sc, job(tmp_path, name), lambda *_: None, lambda: stop and len(rendered) == 3)

    def pictures(name):
        return [p.read_bytes() for p in sorted(tmp_path.glob(f"*32x32_draft_{name}/frame_*.png"))]

    with pytest.raises(queue.Stopped):
        run("resume", True)
    before = pictures("resume")
    assert len(before) == 3
    run("resume")
    made = rendered.copy()
    run("fresh")
    fresh = pictures("fresh")
    assert len(fresh) == 6
    assert before != fresh[:3], kind
    assert pictures("resume") == fresh, made
    assert made == list(range(1, 7))


def test_100_changes(tmp_path):
    project = finish(*crane(tmp_path), tmp_path)
    rng = random.Random(971)
    kinds = ["weights", "generated", "nodes", "samples", "blend", "marker", "driver", "easing", "parent", "curve"] * 10
    rng.shuffle(kinds)
    for kind in kinds:
        sc = project.open()
        edit = example(sc, tmp_path, kind)
        setup = queue._setup_animation(sc, job(tmp_path, "changes"), lambda *_: None)
        first = queue.fingerprint(sc, setup)
        assert film_stamp.same(first, queue.fingerprint(sc, setup)), kind
        v = rng.uniform(0.1, 0.99)
        edit(v)
        assert not film_stamp.same(first, queue.fingerprint(sc, setup)), (kind, v)
