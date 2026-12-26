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
    for name in ("CABLE COIL", "GUIDE SHEAVE", "INLET CHUTE", "CABLE ROLLER", "DECK ROLLER", "STERN CHUTE",
                 "TENSIONER.ASM"):
        assert name in text, name
    import make_test_lay as maker
    # the quadrant's 3 parts out, the inlet chute and its stand in (task 0716)
    assert maker.G.count_parts(maker.model()) - maker.G.count_parts(maker.model(lesson=True)) == 1
    n = maker.LESSON_NUMBERS
    assert n["guide_r"] > 10 * n["cable_diameter"] and n["inlet_r"] > 10 * n["cable_diameter"]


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
    lesson.run(sc, "lay", until=6)
    # step 7 (task 0716: before Build): the camera of the import does not see the touch-down, not even with the
    # cut-away ticked
    assert les.steps[6].function == "scene.camera" and les.steps[7].function == "animation.build"
    assert not lesson.is_done(sc, les.steps[6])
    sc.fresing.sea_cutaway = True
    import_cams = [o for o in sc.objects if o.type == "CAMERA"]
    assert import_cams and all(not L.sees(sc, c, L.touchdown(sc)) for c in import_cams)
    assert not lesson.is_done(sc, les.steps[6]) and "does not look at the touch-down" in les.steps[6].why(sc)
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
    # task 0716 (review 0667, cable 0535 #1): the camera comes before the first Build, so Build keeps the touch-down
    # camera – no Use camera needed after Save → Open → Build
    assert sc.camera is not None and sc.camera.name == L.CAMERA
    for f in (sc.frame_start, sc.frame_end):
        sc.frame_set(f)
        assert L.sees(sc, sc.camera, L.touchdown(sc)), f"frame {f}"


def _red_lines(sc):
    """The red lines of the lesson's cable: its row's problem and the bend box's lines under the MBR."""
    from fresing_render.blender import paths_sea
    from fresing_render.blender.lessons import lay as L
    it = L.cable(sc)
    b = paths_sea.bends(sc, it)
    return [t for t in ([it.problem] if it.problem else [])] + [k for k in ("wheel_low", "tdp_low") if b[k]]


def test_show_me_ends_with_no_red_line(blender):
    """Task 0716 (0665 row 7, 0663; owner's pick 2): the lesson's own cable passes its own bend check – every wheel it
    bends round is larger than its MBR (10 x Ø 120 = 1.2 m); nothing red at the end of the lesson."""
    from fresing_render.blender import lesson, paths_sea
    from fresing_render.blender.lessons import lay as L
    sc = _project()
    lesson.run(sc, "lay")
    assert all(lesson.is_done(sc, st) for st in lesson.LESSONS["lay"].steps)
    assert _red_lines(sc) == []
    b = paths_sea.bends(sc, L.cable(sc))
    assert b["mbr"] > 1.19 and b["wheel_r"] >= b["mbr"] and b["tdp_r"] >= b["mbr"], b
    for f in (sc.frame_start, sc.frame_end):
        sc.frame_set(f)
        assert _red_lines(sc) == [], f"frame {f}"


def test_step_4_waits_for_the_typed_layback(blender):
    """Task 0716 (0665 row 6): Into the sea with the 30 m default layback is not the lesson's step – it waits for the
    layback typed (and the sea's level and depth), and says what is off."""
    from fresing_render.blender import lesson
    from fresing_render.blender.lessons import lay as L
    les = lesson.LESSONS["lay"]
    sc = _project()
    lesson.run(sc, "lay", until=3)
    s = sc.fresing
    s.background = "SEA"
    s.water_level, s.sea_depth = L.DRAFT, L.DEPTH
    L._active(sc, L.cable(sc))
    assert bpy_ops().fresing.cable_sea_add() == {"FINISHED"}
    it = L.cable(sc)
    assert it.b_kind == "SEA" and abs(it.sea_layback - 30.0) < 1e-6 and L.LAYBACK != 30.0
    assert not lesson.is_done(sc, les.steps[3])
    assert f"layback {L.LAYBACK:g} m" in les.steps[3].why(sc)
    it.sea_layback = L.LAYBACK
    assert lesson.is_done(sc, les.steps[3]) and les.steps[3].why(sc) == ""
    s.sea_depth = 30.0
    assert not lesson.is_done(sc, les.steps[3]) and "water depth" in les.steps[3].why(sc)


def test_step_6_waits_for_12_m_min_for_10_s_named_lay(blender):
    """Task 0716 (0665 row 6): a Run motor step as Add a Run motor step leaves it (10 m/min, 5 s, in "Animation") is
    not the lay: the step waits for 12 m/min for 10 s in the animation named Lay, and says what is off."""
    from fresing_render.blender import lesson
    from fresing_render.blender.lessons import lay as L
    les = lesson.LESSONS["lay"]
    sc = _project()
    lesson.run(sc, "lay", until=5)
    L._active(sc, L.cable(sc))
    assert bpy_ops().fresing.cable_motor_step() == {"FINISHED"}
    a, b = L.motor_step(sc)
    assert not lesson.is_done(sc, les.steps[5])
    why = les.steps[5].why(sc)
    assert "Speed 12 m/min" in why and "Duration 10 s" in why and "name Lay" in why, why
    b.speed_mmin, b.duration = L.SPEED, L.SECONDS
    assert not lesson.is_done(sc, les.steps[5])
    a.name = L.ANIM
    assert lesson.is_done(sc, les.steps[5]) and les.steps[5].why(sc) == ""


def test_the_cameras_show_ship_cable_and_seabed(blender):
    """Task 0716 (0665 row 15, "show the whole lay"): the touch-down camera has the stern (the chute's top) and the
    touch-down in its picture; the camera "Whole lay" stands over the water and has the carousel, the stern and the
    touch-down in its picture – at the first and the last frame of the lay."""

    from fresing_render.blender import lesson
    from fresing_render.blender.lessons import lay as L
    from fresing_render.blender.tour_sets import lay as T
    import bpy
    sc = _project()
    lesson.run(sc, "lay")
    touch, whole = bpy.data.objects[L.CAMERA], bpy.data.objects[L.WHOLE]
    car = L.carousel_top(sc)
    for f in (sc.frame_start, sc.frame_end):
        sc.frame_set(f)
        tdp, top = L.touchdown(sc), L.stern(sc)
        assert L.sees(sc, touch, tdp) and T._inside(sc, touch, top), f"frame {f}"
        assert all(T._inside(sc, whole, p) for p in (car, top, tdp)), f"frame {f}"
    water = float(L.touchdown(sc)[2]) + L.DEPTH
    assert touch.matrix_world.translation.z < water - 5.0 < water + 5.0 < whole.matrix_world.translation.z


def test_the_lesson_explains_the_cable_lay_words_once(blender):
    """Task 0716 (0663: the cable-lay words explained once): carousel, tensioner, stern chute, touch-down, layback and
    MBR are each explained in the step where they first come up, and nowhere twice."""
    from fresing_render.blender import lesson
    les = lesson.LESSONS["lay"]
    text = [st.say + " " + st.more for st in les.steps]
    for words, said in (("the turning table the cable is coiled on", 0), ("caterpillar tracks", 0),
                        ("trough it leaves the ship over", 0), ("where it first touches the seabed", 3),
                        ("how far behind the chute", 3), ("smallest bend radius", 2)):
        assert [k for k, t in enumerate(text) if words in t] == [said], words


def bpy_ops():
    import bpy
    return bpy.ops
