import sys, json
sys.path.insert(0, "/home/user/CAD-render-animation/tests")
import pytest
bpy = pytest.importorskip("bpy")
from mathutils import Vector
from test_camera_path_curve import addon, scene, _anim, ob  # noqa
from fresing_render.blender import animation, joints, build


def test_record_after_hand_key_on_idle_joint(scene):
    sc = scene
    a = _anim(sc)
    names = sorted({o.get(build.PROP_NAME) for o in sc.objects if o.get(build.PROP_NAME)})
    other = next(n for n in names if n.endswith(".ASM") and n != "BOOM.ASM")
    j2 = joints.create(sc, "SLIDE", [ob(sc, other)], Vector((0, 0, 0)), Vector((1, 0, 0)))
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    print("\nafter Build: sure =", json.loads(sc["fr_anim_built"]).get("sure"), "joint", j2.name, "on", other)
    sc.frame_set(20)
    ok, msg = animation.set_hand_key(sc, j2)
    print("I on a joint no step moves:", ok, "sure =", json.loads(sc["fr_anim_built"]).get("sure"))
    animation.clear_keys(sc)
    print("Stop: CLEAR_STATS =", animation.CLEAR_STATS)
