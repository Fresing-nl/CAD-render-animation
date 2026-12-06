import math, os, pytest
bpy = pytest.importorskip("bpy")
import addon_utils
from mathutils import Vector
import fresing_render
from fresing_render.blender import build, joint_show, joints
LUFFER_C = "/home/user/CAD-render-animation/tests/data/test_cylinder_c.step"
P0 = Vector((0.3, 0.6, 1.8)); Y = Vector((0, 1, 0))

@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()

def wedge_mid(sh, o, d):
    a = Vector(sh.fill[1]) - o; b = Vector(sh.fill[-1]) - o
    return a, b

def test_wedge_depends_on_value_when_clicked(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=LUFFER_C, quality="draft") == {"FINISHED"}
    arm = next(o for o in sc.objects if o.get(build.PROP_NAME) == "ARM.ASM")
    joints.create(sc, "ROTATE", [arm], P0, Y, name="Luff")
    j = sc.fresing.joints["Luff"]
    j.use_limits = True
    j.rot_min, j.rot_max = math.radians(-10), math.radians(60)
    sc.fresing.joints_index = 0
    o, d = joints.axis_world(j)
    sh0 = joint_show._arrow(); a0, _ = wedge_mid(sh0, o, d)
    joint_show.clear()
    for deg in (30, 60, -10):
        joints.set_value(j, math.radians(deg)); bpy.context.view_layer.update()
        joint_show.show(sc, "joint", "Luff")
        sh = joint_show._arrow(); a, _ = wedge_mid(sh, o, d)
        print(f"clicked at {deg} deg: the -10 deg limit edge of the wedge turned by {math.degrees(a0.angle(a)):.2f} deg")
        joint_show.clear()
