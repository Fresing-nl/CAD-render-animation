import sys
sys.path.insert(0, "/home/user/CAD-render-animation/tests")
import pytest
bpy = pytest.importorskip("bpy")
from mathutils import Vector
from test_camera_path_curve import addon, scene, _anim  # noqa
from fresing_render.blender import animation, cameras


def _state(sc, f):
    sc.frame_set(f)
    c = sc.camera
    return round(c.data.lens, 1), tuple(round(v, 2) for v in c.matrix_world.to_euler())


def test_make_curve_on_a_zoom(scene):
    sc = scene
    a = _anim(sc)
    start = sc.camera
    far = cameras.add_camera(sc, "FRONT", name="Close up")
    sc.camera = start
    far.data.lens = 120.0
    bpy.context.view_layer.update()
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration = "CAMERA", "MOVE", 0.0, 4.0
    b.camera = far
    a.blocks_index = len(a.blocks) - 1
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    end = animation.frame_of(a, 4.0)
    print("\nMove to, end frame: lens, turn =", _state(sc, end))
    print(bpy.ops.fresing.path_make_curve(), sc.fresing.last_message)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    print("as a curve, end frame: lens, turn =", _state(sc, end))
