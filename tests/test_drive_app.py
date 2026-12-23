"""Drives in Blender without a window (task 0846c): a thing on its path, the Drive step's length and keys, Stop, the ground,
two drives at once, model update, copy, Save As, undo, the line's dots. The mouse in a window: tools/ui_test_drive.py; the sums:
tests/test_drive_edit.py, tests/test_drive_core.py."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, drive as DR, drive_dots as DD, drive_view as V, lock,  # noqa: E402
                                    surroundings, workspaces)
from fresing_render.core import drive as D, drive_models  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(step=""):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    if step:
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
        scene = bpy.context.scene
        workspaces.switch(scene, "All functions")
        return scene, build.model_roots(scene)[0]
    return scene, None


def ground(name, x0, y0, x1, y1, z0=0.0, slope=0.0, up=0.0):
    """A flat floor, or one that rises ``slope`` per metre along x from ``up`` on."""
    me = bpy.data.meshes.new(name)
    xs = sorted({x0, min(max(up, x0), x1), x1})
    v = [(x, y, z0 + slope * max(x - up, 0.0)) for x in xs for y in (y0, y1)]
    me.from_pydata(v, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(xs) - 1)])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def trolley(scene, x=0.0, y=0.0):
    ob = surroundings.add_prop(scene, "TOOL_TROLLEY")
    ob.location.x, ob.location.y = x, y
    bpy.context.view_layer.update()
    return ob


def built(scene, item):
    a, b = DR.add_step(scene, item)
    got = animation.bake(scene, a)
    return a, b, got


def foot(scene, item, frame):
    """The middle of its feet and its heading at a frame, read from Blender."""
    scene.frame_set(frame)
    ob = item.thing.evaluated_get(bpy.context.evaluated_depsgraph_get())
    G = np.array(ob.matrix_world) @ np.linalg.inv(DR.standing(item, np.array(ob.matrix_world)))
    return G


S_CURVE = [(0, 0), (4, 0), (8, 3), (12, 3)]


def test_a_prop_drives_its_path_and_stands_where_it_stood_after_stop():
    scene, _ = fresh()
    ob = trolley(scene)
    was = ob.matrix_world.copy()
    x, y, *_r = DR.home_place(scene, DR.add(scene, ob, S_CURVE), ob)
    item = DR.active(scene)
    assert abs(x) < 0.5 and abs(y) < 0.5
    a, b, got = built(scene, item)
    tr = DR.track_of(scene, item, animation.fps_of(a))
    assert b.duration == pytest.approx(tr.seconds, abs=0.05) and got["warnings"] == []
    f0 = animation.frame_of(a, b.start)
    for i in (0, len(tr) // 3, len(tr) - 1):
        G = foot(scene, item, f0 + i)
        assert np.allclose(G[:2, 3], (tr.x[i], tr.y[i]), atol=1e-3) and abs(G[2, 3] - 0.0) < 0.02
        assert math.cos(math.atan2(G[1, 0], G[0, 0]) - tr.heading[i]) > 0.99999
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    assert np.allclose(np.array(ob.matrix_world), np.array(was), atol=1e-6) and item.home == ""


def test_a_machine_climbs_a_ramp_and_leans_with_it():
    scene, root = fresh("test_crane_a")
    ground("ramp", -60, -60, 90, 60, slope=0.1, up=20.0)
    item = DR.add(scene, root, [(0, 0), (45, 0)], 0.0)
    a, b, got = built(scene, item)
    end = animation.frame_of(a, b.start) + len(DR.track_of(scene, item, animation.fps_of(a))) - 1
    G = foot(scene, item, end)
    assert G[2, 3] == pytest.approx(2.5, abs=0.05)
    assert math.degrees(math.asin(G[2, 0])) == pytest.approx(math.degrees(math.atan(0.1)), abs=0.3)
    item.ride = "UPRIGHT"
    animation.bake(scene, a)
    G = foot(scene, item, end)
    assert abs(G[2, 0]) < 1e-4 and G[2, 3] > 2.5
