"""Task 0535: the lesson "Lay vessel" (``blender/lessons/lay.py``) and its learning set's model.

The lesson's three ways (View, Show me, Build it yourself) are compared in ``tests/test_lessons.py``; here: the model
without the quadrant, steps done another way (as a user may do them), what does NOT count, and the project after Save →
Open → Build again."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
STEP = os.path.join(HERE, "data", "test_lay_lesson.step")


def test_the_lesson_model_is_the_lay_line_without_the_quadrant():
    with open(os.path.join(ROOT, "fresing_render", "data", "test_lay_lesson.step"), "rb") as a, open(STEP, "rb") as b:
        assert a.read() == b.read(), "copy tests/data/test_lay_lesson.step to fresing_render/data/"
    with open(STEP, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    with open(os.path.join(HERE, "data", "test_lay.step"), encoding="utf-8", errors="replace") as fh:
        full = fh.read()
    assert "QUADRANT" in full and "QUADRANT" not in text
    for name in ("CABLE COIL", "GUIDE SHEAVE", "CABLE ROLLER", "DECK ROLLER", "STERN CHUTE", "TENSIONER.ASM"):
        assert name in text, name
    import make_test_lay as maker
    assert maker.G.count_parts(maker.model()) - maker.G.count_parts(maker.model(lesson=True)) == 3


@pytest.fixture(scope="module")
def blender():
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


def _project(lid="lay"):
    from fresing_render.blender import lesson
    return lesson.new_project(lid)


def test_the_steps_done_another_way_count_and_what_does_not_count(blender):
    import math

    from mathutils import Vector

    from fresing_render.blender import joints, lesson, paths
    from fresing_render.blender.lessons import lay as L
    les = lesson.LESSONS["lay"]
    sc = _project()
    lesson.run(sc, "lay", until=1)
    # a user's joint on the arm whose arrow points DOWN the post: it still slews the arm
    arm = next(o for o in sc.objects if o.get("fr_name") == L.ARM)
    root = L._root(sc)
    pivot = root.matrix_world @ (Vector(paths.LAY_PIVOT) * 0.001)
    j = joints.create(sc, "ROTATE", [arm], pivot, Vector((0.0, 0.0, -1.0)), name="My arm")
    assert lesson.is_done(sc, les.steps[1]) and L.arm_joint(sc).name == "My arm"
    # a joint about a lying axis does not count, and the card says why
    joints.set_axis(sc, j, pivot, Vector((1.0, 0.0, 0.0)))
    assert not lesson.is_done(sc, les.steps[1]) and "standing axis" in les.steps[1].why(sc)
    joints.set_axis(sc, j, pivot, Vector((0.0, 0.0, -1.0)))
    lesson.run(sc, "lay", until=7)
    # step 8: the camera of the import does not see the touch-down, not even with the cut-away ticked
    assert not lesson.is_done(sc, les.steps[7])
    sc.fresing.sea_cutaway = True
    import_cams = [o for o in sc.objects if o.type == "CAMERA"]
    assert import_cams and all(not L.sees(sc, c, L.touchdown(sc)) for c in import_cams)
    assert not lesson.is_done(sc, les.steps[7]) and "does not look at the touch-down" in les.steps[7].why(sc)
    # the cut-away ticked after Build does not take the built lay off
    assert sc.fresing.anim_baked == L.ANIM
    lesson.run(sc, "lay")
    assert all(lesson.is_done(sc, st) for st in les.steps)
    assert sc.fresing.anim_baked == L.ANIM and sc.camera.name == L.CAMERA
    assert abs(math.degrees(L.AIM)) > 10


def test_the_tensioners_grip_and_the_carousel_turns_in_the_lay(blender):
    from fresing_render.blender import joints, lesson, paths, spool
    from fresing_render.blender.lessons import lay as L
    sc = _project()
    lesson.run(sc, "lay")
    it = L.cable(sc)
    assert len(list(paths.items(sc))) == 1 and it.b_kind == "SEA"
    assert L.grips(sc) == ["Tensioner 1", "Tensioner 2"]
    sp = next(x for x in sc.fresing.spools if x.cable == it.name)
    turn = joints.find(sc, spool.find(sc, sp.name).joint)
    a, b = [], []
    for f in (sc.frame_start, sc.frame_end):
        sc.frame_set(f)
        a.append(joints.get_value(turn))
        b.append(joints.get_value(joints.find(sc, it.joint)))
        assert L.sees(sc, sc.camera, L.touchdown(sc)), f"frame {f}: the touch-down is not in the picture"
    assert abs(b[1] - b[0] - 2.0) < 1e-3 and abs(a[1] - a[0]) > 1e-4
    assert [j.kind for j in sc.fresing.queue] == ["STILL"] and sc.fresing.queue[0].quality == "draft"


def test_the_lesson_project_survives_save_open_and_build_again(blender, tmp_path):
    bpy = blender
    from fresing_render.blender import lesson
    from fresing_render.blender.lessons import lay as L
    sc = _project()
    lesson.run(sc, "lay")
    path = str(tmp_path / "Lay vessel é.blend")
    assert bpy.ops.wm.save_as_mainfile(filepath=path) == {"FINISHED"}
    assert bpy.ops.wm.open_mainfile(filepath=path) == {"FINISHED"}
    sc = bpy.context.scene
    les = lesson.LESSONS["lay"]
    assert all(lesson.is_done(sc, st) for st in les.steps if st.function != "animation.build")
    with bpy.context.temp_override(scene=sc):
        assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    assert sc.fresing.anim_baked == L.ANIM and L.grips(sc) == ["Tensioner 1", "Tensioner 2"]
    # Build puts back the camera it remembered at the first Build (the import's, CLAUDE.md section 8): the touch-down
    # camera is still there and Use camera makes it the active one again
    assert bpy.data.objects.get(L.CAMERA) is not None
    with bpy.context.temp_override(scene=sc):
        assert bpy.ops.fresing.camera_activate(name=L.CAMERA) == {"FINISHED"}
    for f in (sc.frame_start, sc.frame_end):
        sc.frame_set(f)
        assert L.sees(sc, sc.camera, L.touchdown(sc)), f"frame {f}"
