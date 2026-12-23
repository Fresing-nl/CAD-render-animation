"""Task 0767 (0757 points 1, 6 – 9): fewer clicks.

Cameras get a useful name at once and are renamed in their list (the places that name them follow); a new animation
step starts the way most steps are wanted (a typed time switches its rule); a mechanism's drive joint follows its
name; a scissor lift without ends says so; Add drum can turn only the drum's parts.
"""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, cameras, joints, linkages, spool  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
LINKAGE = os.path.join(HERE, "data", "test_linkage_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _fresh(tmp_path, step=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    if step:
        assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    return sc


def ob(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


# ---------------------------------------------------------------------------
# 1. cameras
# ---------------------------------------------------------------------------

def _looking_at(target: Vector, eye: Vector) -> Matrix:
    """A camera's world matrix at ``eye`` looking at ``target`` (its -Z towards it)."""
    d = (target - eye).normalized()
    return (eye, d.to_track_quat("-Z", "Y").to_matrix().to_4x4())


def test_new_camera_names_count_on_and_say_what_they_look_at(tmp_path):
    sc = _fresh(tmp_path, CRANE)
    part = next(o for o in build.iter_parts(sc))
    unit = cameras.unit_of(part)
    assert unit and unit != "?"
    centre = part.matrix_world @ (sum((Vector(c) for c in part.bound_box), Vector()) / 8)
    eye, rot = _looking_at(centre, centre + Vector((6.0, -8.0, 4.0)))
    m = Matrix.Translation(eye) @ rot
    seen = cameras.looked_at(bpy.context, m)
    assert seen, "the view looked straight at a part and named nothing"
    first = cameras.new_name(sc, seen)
    assert first.startswith("Camera ") and first.endswith(cameras.NAME_DASH + seen)
    # numbers go on from the cameras there are (the import made one), never twice
    n0 = len(cameras.fr_cameras(sc))
    assert first.startswith(f"Camera {n0 + 1}")
    cam = cameras.add_camera(sc, "FRONT", name=first)
    assert cameras.new_name(sc, "Hook").startswith(f"Camera {n0 + 2}" + cameras.NAME_DASH)
    assert cameras.new_name(sc, "") == f"Camera {n0 + 2}"
    long = cameras.new_name(sc, "x" * 90)
    assert len(long.encode("utf-8")) <= 63 and long.endswith("\u2026")
    # a camera from the view without a window: no crash, the old way never named it "My view"
    assert "My view" not in cam.name


def test_renaming_a_camera_in_its_list_follows_everywhere(tmp_path):
    sc = _fresh(tmp_path, CRANE)
    cam = cameras.add_camera(sc, "SIDE", name="Camera 9")
    other = cameras.add_camera(sc, "TOP", name="Top camera")
    s = sc.fresing
    job = s.queue.add()
    job.camera = "Camera 9"
    s.instructions.camera = "Camera 9"
    s.anim_restore_camera = "Camera 9"
    # the list's row is the scene's camera; a click on a row looks through that camera
    rows = list(bpy.data.collections[cameras.COLLECTION].objects)
    sc.camera = other
    assert s.cameras_index == rows.index(other)
    s.cameras_index = rows.index(cam)
    assert sc.camera == cam
    # a double-click renames it (the list shows fresing_camera_name)
    cam.fresing_camera_name = "  Camera 9 \u2013  Boom tip "
    assert cam.name == "Camera 9 \u2013 Boom tip"
    assert job.camera == cam.name and s.instructions.camera == cam.name and s.anim_restore_camera == cam.name
    # a name another object has is refused, with a reason; nothing changes
    cam.fresing_camera_name = "Top camera"
    assert cam.name == "Camera 9 \u2013 Boom tip" and "already" in s.last_message
    # the list shows only the app's cameras
    ul = bpy.types.FRESING_UL_cameras
    stub = type("Stub", (), {"bitflag_filter_item": 1 << 30})()
    flags, _order = ul.filter_items(stub, bpy.context, bpy.data.collections[cameras.COLLECTION], "objects")
    assert all(bool(f) == bool(o.get("fr_camera")) for f, o in zip(flags, rows))


# ---------------------------------------------------------------------------
# 2. new animation steps
# ---------------------------------------------------------------------------

def test_new_camera_steps_cut_from_camera_to_camera(tmp_path):
    sc = _fresh(tmp_path, CRANE)
    c1 = cameras.add_camera(sc, "FRONT", name="Camera A")
    c2 = cameras.add_camera(sc, "SIDE", name="Camera B")
    sc.camera = c1
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    assert bpy.ops.fresing.block_add(kind="CAMERA") == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    first = a.blocks[-1]
    assert first.camera_mode == "CUT" and first.camera == c1
    assert bpy.ops.fresing.block_add(kind="CAMERA") == {"FINISHED"}
    second = a.blocks[-1]
    assert second.camera_mode == "CUT"          # task 0851a
    order = [c for c in cameras.fr_cameras(sc) if not c.get("fr_anim_camera")]
    assert second.camera == order[(order.index(c1) + 1) % len(order)]
    sc.camera = c2                         # looked through another camera: the next step goes there
    assert bpy.ops.fresing.block_add(kind="CAMERA") == {"FINISHED"}
    assert a.blocks[-1].camera_mode == "CUT" and (second.camera == c2 or a.blocks[-1].camera == c2)


def test_a_typed_time_switches_the_rule(tmp_path):
    sc = _fresh(tmp_path, CRANE)
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    for _k in range(2):
        assert bpy.ops.fresing.block_add(kind="CAD") == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    b = a.blocks[-1]
    assert b.start_rule == "AFTER"                 # the + button: after the one above, as before
    b.start_typed = 7.5
    assert b.start_rule == "AT" and b.start == pytest.approx(7.5)
    b.length_rule = "WHOLE"
    b.duration_typed = 3.0
    assert b.length_rule == "OWN" and b.duration == pytest.approx(3.0)
    # an old step keeps everything: reading the shown times changes nothing
    c = a.blocks[0]
    rule, start = c.start_rule, c.start
    assert c.start_typed == pytest.approx(start) and c.start_rule == rule


def test_lead_steps_go_from_0_then_carry_on_back(tmp_path):
    from fresing_render.blender import lead_motions
    sc = _fresh(tmp_path, CRANE)
    lm = sc.fresing.lead_motions.add()
    lm.name = "Boom up"
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    assert bpy.ops.fresing.block_add(kind="LEAD") == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    b1 = a.blocks[-1]
    assert b1.lead == "Boom up"
    assert (b1.lead_use_from, b1.lead_from, b1.lead_to) == (False, 0.0, 100.0)
    assert bpy.ops.fresing.block_add(kind="LEAD") == {"FINISHED"}
    b2 = a.blocks[-1]
    assert b2.lead_use_from and b2.lead_from == pytest.approx(100.0) and b2.lead_to == pytest.approx(0.0)
    assert lead_motions is not None


# ---------------------------------------------------------------------------
# 3. – 4. mechanisms
# ---------------------------------------------------------------------------

def _scissor(sc):
    arms = [ob(sc, f"LIFT.ARM.{s}.{i}") for i in (1, 2, 3) for s in ("IN", "OUT")]
    return linkages.create(sc, "SCISSOR", [[a] for a in arms] + [[ob(sc, "LIFT.PLATFORM.ASM")]],
                           base=ob(sc, "LIFT.BASE.ASM"))


def test_the_drive_joint_follows_the_mechanisms_name(tmp_path):
    sc = _fresh(tmp_path, LINKAGE)
    m = _scissor(sc)
    j = linkages.input_joint(sc, m)
    old = j.name
    assert old == linkages.drive_name(m.name)
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    st = a.blocks.add()
    st.kind, st.joint = "JOINT", old
    m.name = "Lift A"
    j = linkages.input_joint(sc, m)
    assert j.name == "Lift A drive" and st.joint == "Lift A drive"
    # a name the user typed for the joint stays
    j.name = "Main ram"
    m.name = "Lift B"
    assert linkages.input_joint(sc, m).name == "Main ram"


def test_a_scissor_without_ends_says_so(tmp_path):
    sc = _fresh(tmp_path, LINKAGE)
    m = _scissor(sc)
    assert linkages.has_ends(sc, m)
    j = linkages.input_joint(sc, m)
    j.use_limits = False                           # (open slots: no end found)
    assert not linkages.has_ends(sc, m)
    before = joints.get_value(j)
    assert bpy.ops.fresing.mechanism_height(target="HIGH") == {"CANCELLED"}
    assert joints.get_value(j) == pytest.approx(before)
    sc.fresing.joints_index = 0
    assert bpy.ops.fresing.mechanism_drive_joint(limits=True) == {"FINISHED"}
    assert sc.fresing.joints[sc.fresing.joints_index].name == j.name
    from fresing_render.blender import panels
    assert panels.is_open("FRESING_PT_joints")


# ---------------------------------------------------------------------------
# 5. Add drum
# ---------------------------------------------------------------------------

def _winch(sc):
    """A made-up winch: root > WINCH (assembly) > barrel, flange, coil (round about x), frame (a box), motor (a
    cylinder beside the drum)."""
    root = bpy.data.objects.new("ROOT", None)
    root[build.PROP_ROOT], root[build.PROP_KIND], root[build.PROP_NAME] = True, "assembly", "ROOT"
    winch = bpy.data.objects.new("WINCH", None)
    winch[build.PROP_KIND], winch[build.PROP_NAME] = "assembly", "WINCH"
    for o in (root, winch):
        sc.collection.objects.link(o)
    winch.parent = root
    made = {}
    for name, kind, size, loc in (("BARREL", "cyl", (0.3, 1.0), (0, 0, 0)), ("FLANGE", "cyl", (0.5, 0.05), (0.5, 0, 0)),
                                  ("COIL", "cyl", (0.35, 0.9), (0, 0, 0)), ("FRAME", "box", (1.6, 0.2), (0, 0, -0.8)),
                                  ("MOTOR", "cyl", (0.15, 0.5), (0, 0.9, -0.3))):
        if kind == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=size[0], depth=size[1], location=loc,
                                                rotation=(0, math.pi / 2, 0))
        else:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, scale=(size[0], size[0] / 2, size[1]))
        o = bpy.context.active_object
        o.name = name
        o[build.PROP_KIND], o[build.PROP_NAME] = "part", name
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        mw = o.matrix_world.copy()
        o.parent = winch
        o.matrix_world = mw
        made[name] = o
    bpy.context.view_layer.update()
    return winch, made


def test_drum_parts_are_the_round_ones_on_its_axis(tmp_path):
    sc = _fresh(tmp_path)
    winch, p = _winch(sc)
    axis = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    hold, drum, other = spool.drum_parts(sc, p["BARREL"], axis)
    assert hold is winch
    assert {o.name for o in drum} == {"BARREL", "FLANGE", "COIL"}
    assert {o.name for o in other} == {"FRAME", "MOTOR"}
    # a drum that is its own sub-assembly (all of it round): nothing to ask
    for n in ("FRAME", "MOTOR"):
        bpy.data.objects.remove(p[n])
    _h, drum, other = spool.drum_parts(sc, p["BARREL"], axis)
    assert not other and len(drum) == 3


def test_only_the_drums_parts_turn(tmp_path):
    sc = _fresh(tmp_path)
    winch, p = _winch(sc)
    axis = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    j = spool._make_joint(sc, p["BARREL"], axis)
    moved = {o.name for o in joints.members(j)}
    assert moved == {"BARREL", "FLANGE", "COIL"}
    frame_at = p["FRAME"].matrix_world.copy()
    joints.set_value(j, math.radians(90))
    bpy.context.view_layer.update()
    assert (p["FRAME"].matrix_world.translation - frame_at.translation).length < 1e-6
    joints.remove(sc, j)
    # task 0768: never the whole winch – a sub-assembly too big to look at turns the barrel alone
    was = spool.ROUND_CHECK_MOST
    spool.ROUND_CHECK_MOST = 2
    try:
        j = spool._make_joint(sc, p["BARREL"], axis)
    finally:
        spool.ROUND_CHECK_MOST = was
    assert {o.name for o in joints.members(j)} == {"BARREL"}
