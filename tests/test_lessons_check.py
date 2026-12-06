"""Task 0446: the lessons are framed, they play, they check what the user built (AI user tests B1, B3, B5, B6 and the
0436 pilot – the row each test answers is in its name or docstring). bpy module; no window, so the view's framing is
checked on its numbers with a perspective of the main 3D view's size.
"""

import math
import time

import pytest

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def blender():
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    from fresing_render.blender import lesson
    lesson.stop(forget=True)
    fresing_render.unregister()


@pytest.fixture
def les(blender):
    from fresing_render.blender import highlight, lesson
    yield lesson
    lesson.stop(forget=True)
    lesson._remove_handlers()
    highlight.clear()


def _settle(lesson, sc):
    lesson.tick(sc, now=time.time() + lesson.DONE_PAUSE + 0.1)


# ---------------------------------------------------------------------------
# 1. framing: B1 row 4, pilot 6, B3 row 5
# ---------------------------------------------------------------------------

VIEW = (1600, 1000)          # the main 3D view, px
FREE = 1300                  # its width the side panel leaves
P00 = 50 / 36                # viewport lens 50 mm on its 72 mm sensor: 1 / tan(half the width's angle)


def _view_rotation():
    from mathutils import Euler
    return Euler((math.radians(62), 0.0, math.radians(38)), "XYZ").to_quaternion()     # from the front right, above


def _project(points, loc, dist, rot):
    """Screen points (px) of world points for a view at ``loc`` / ``dist`` / ``rot`` (Blender's 3D view)."""
    from mathutils import Vector
    w, h = VIEW
    p11 = P00 * w / h
    eye = loc + rot @ Vector((0, 0, dist))
    inv = rot.inverted()
    out = []
    for p in points:
        q = inv @ (p - eye)
        assert q.z < 0, "a part is behind the eye"
        out.append(((q.x * P00 / -q.z + 1) / 2 * w, (q.y * p11 / -q.z + 1) / 2 * h))
    return out


def _card_size(lesson, st, k, n):
    lines = lesson.card_lines(st, False, "wait", "BUILD", k, n)
    return max(7.2 * len(t) for t, _k in lines) + 20, sum(19 if kind != "title" else 22 for _t, kind in lines) + 20


@pytest.mark.parametrize("lesson_id", ["crane", "mill"])
def test_the_view_frames_each_steps_parts_and_the_card_stays_off_them(les, lesson_id):
    """Every step that names parts: the framed parts are big on screen, inside the free view, and the card's box does
    not cover their screen box (B1 row 4: the model a speck under the card; B3 row 5: the card over the pin)."""
    from mathutils import Vector
    lesson = les
    L = lesson.LESSONS[lesson_id]
    sc = lesson.new_project(lesson_id)
    rot = _view_rotation()
    right = rot @ Vector((1, 0, 0))
    checked = 0
    for i, st in enumerate(L.steps):
        targets = [st.parts] if st.parts else []
        if i == 0:
            targets.append(lesson._model_names(sc))                  # the lesson's start: the whole model
        for names in targets:
            obs = lesson._part_objects(lesson.part_names(sc, names))
            assert obs, (st.title, names)
            c, r = lesson.bounds(obs)
            loc, dist = lesson.frame_numbers(c, r, VIEW, FREE, (P00, P00 * VIEW[0] / VIEW[1]), right)
            pts = _project([o.matrix_world @ Vector(v) for o in obs for v in o.bound_box], loc, dist, rot)
            box = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
            assert box[0] >= 0 and box[2] <= FREE and box[1] >= 0 and box[3] <= VIEW[1], (st.title, box)
            assert box[2] - box[0] > 0.2 * FREE or box[3] - box[1] > 0.3 * VIEW[1], ("a speck", st.title, box)
            w, h = _card_size(lesson, st, i + 1, len(L.steps))
            x, y = lesson.place_card(box, (w, h), (FREE, VIEW[1]))
            assert not (x < box[2] and x + w > box[0] and y < box[3] and y + h > box[1]), (st.title, box, (x, y, w, h))
            assert x >= 0 and x + w <= FREE, (st.title, x, w)
            checked += 1
        if st.do is not None and i < len(L.steps) - 1:
            lesson.do(sc, st)
    assert checked >= 5


def test_a_subassemblys_parts_are_found_for_the_card(les):
    """The card knew only meshes named as the step's parts: 'TROLLEY.ASM' (an empty) had no box, the card sat in the
    corner with no line to the trolley."""
    lesson = les
    sc = lesson.new_project("crane")
    names = lesson.part_names(sc, ["TROLLEY.ASM"])
    assert names and all(bpy.data.objects[n].type == "MESH" for n in names)
    assert any(bpy.data.objects[n].get("fr_name") == "TROLLEY" for n in names)


# ---------------------------------------------------------------------------
# 2. Show me plays: B1 row 5, pilot 4
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("lesson_id", ["crane", "mill"])
def test_show_me_plays_the_built_animation_or_says_to(les, monkeypatch, lesson_id):
    lesson = les
    L = lesson.LESSONS[lesson_id]
    k = L.index_of("animation.build")
    assert L.steps[k].play
    sc = lesson.new_project(lesson_id)
    lesson.start(sc, lesson_id, "SHOW", at=k)
    played = []
    monkeypatch.setattr(lesson, "play", lambda scene: played.append(scene.name) or True)
    assert lesson.do_step(sc)
    assert played == [sc.name] and lesson._S["told"] == ""
    lesson.stop(forget=True)
    # it cannot play (no window): the card says to press Build & play
    sc = lesson.new_project(lesson_id)
    lesson.start(sc, lesson_id, "SHOW", at=k)
    monkeypatch.setattr(lesson, "play", lambda scene: False)
    assert lesson.do_step(sc)
    assert "Build & play" in lesson._S["told"]
    lines = lesson.card_lines(L.steps[k], False, "done", "SHOW", k + 1, len(L.steps), told=lesson._S["told"])
    assert any("Press Build & play" in t for t, _kind in lines)


def test_the_next_step_stops_the_playing_animation_first(les, monkeypatch):
    lesson = les
    sc = lesson.new_project("crane")
    k = lesson.LESSONS["crane"].index_of("poses.exploded_views")
    lesson.start(sc, "crane", "SHOW", at=k)
    stopped = []
    monkeypatch.setattr(lesson, "stop_playing", lambda: stopped.append(1))
    assert lesson.do_step(sc) and stopped == [1]


def test_show_me_shows_the_explode(les):
    """Pilot row 5: Explode, save and Reset pose ran in one go – nothing came apart on screen. Show me's short move
    shows the exploded view coming apart (task 0480c: a view of the window), then puts the crane back."""
    from fresing_render.blender.lessons import crane
    lesson = les
    sc = lesson.new_project("crane")
    L = lesson.LESSONS["crane"]
    k = L.index_of("poses.exploded_views")
    lesson.run(sc, "crane", until=k + 1)
    st = L.steps[k]
    assert st.show is not None
    obs = [ob for ob in sc.objects if ob.get("fr_name")]
    rest = {ob.name: ob.matrix_world.translation.copy() for ob in obs}

    def moved():
        bpy.context.view_layer.update()
        return max((ob.matrix_world.translation - rest[ob.name]).length for ob in obs)
    st.show(sc, 0.5)
    assert moved() > 0.05
    st.show(sc, 1.0)
    assert moved() < 1e-4 and crane._SHOWN == {}


# ---------------------------------------------------------------------------
# 3. the joints point the right way: B3 rows 2 + 5, pilot 1, B6 known row
# ---------------------------------------------------------------------------

def _boom_centre_z(sc):
    from fresing_render.blender.lessons import crane
    return crane._mesh_centre(sc, "BOOM").z


def test_lift_follows_the_joints_arrow_as_set_value_moves_it(les):
    from mathutils import Vector

    from fresing_render.blender import joints, tour
    from fresing_render.blender.lessons import crane
    lesson = les
    sc = lesson.new_project("crane")
    lesson.run(sc, "crane", until=2)
    pin = tour._ob(sc, "BOOM.PIN").matrix_world.translation.copy()
    for d in ((0, -1, 0), (0, 1, 0)):
        j = joints.create(sc, "ROTATE", [tour._ob(sc, "BOOM.ASM")], pin, Vector(d), name="Try")
        z0 = _boom_centre_z(sc)
        joints.set_value(j, math.radians(10))
        bpy.context.view_layer.update()
        dz = _boom_centre_z(sc) - z0
        joints.set_value(j, 0.0)
        bpy.context.view_layer.update()
        assert (crane.lift(sc, j) > 0) == (dz > 0) and abs(dz) > 0.1, (d, dz, crane.lift(sc, j))
        joints.remove(sc, j)


def test_a_boom_joint_that_turns_it_down_is_refused_then_flipped(les):
    """B3 row 2 (+ pilot 1): Build it yourself, a joint on the boom's pin whose arrow points the other way was taken,
    and Build & play swung the boom down through the base."""
    from mathutils import Vector

    from fresing_render.blender import joints, tour
    from fresing_render.blender.lessons import crane
    lesson = les
    sc = lesson.new_project("crane")
    lesson.start(sc, "crane", "BUILD", at=2)
    pin = tour._ob(sc, "BOOM.PIN").matrix_world.translation.copy()
    joints.create(sc, "ROTATE", [tour._ob(sc, "BOOM.ASM")], pin, Vector((0, 1, 0)), name="Mine")
    lesson.tick(sc)
    lesson.tick(sc, now=time.time() + 5)
    assert lesson.state()["step"] == 2 and lesson.state()["phase"] == "wait"
    assert "Flip" in lesson._S["why"] and "Mine" in lesson._S["why"]
    assert any("Not yet:" in t for t, _k in lesson.card_lines(lesson.step(), False, "wait", "BUILD", 3, 12,
                                                              why=lesson._S["why"]))
    assert lesson.do_step(sc)                                # Do it for me flips the user's joint
    j = sc.fresing.joints["Mine"]
    assert len(sc.fresing.joints) == 1 and crane.lift(sc, j) > 0
    # the boom's step goes up whatever the arrow: the angle follows the joint
    lesson.stop(forget=True)
    sc = lesson.new_project("crane")
    k = lesson.LESSONS["crane"].index_of("animation.joint_step")
    lesson.run(sc, "crane", until=k + 1)
    assert crane._has_joint_step(sc)
    b = [b for a in sc.fresing.animations for b in a.blocks if b.kind == "JOINT"][0]
    b.to_angle = -crane.BOOM_UP
    assert not crane._has_joint_step(sc) and "down" in crane._step_why(sc)


def test_a_joint_step_on_the_trolley_does_not_count_as_the_booms(les):
    """Pilot 1: '+ > Move joint' went to done at once with the trolley's joint and no 35°."""
    from fresing_render.blender.lessons import crane
    lesson = les
    sc = lesson.new_project("crane")
    k = lesson.LESSONS["crane"].index_of("animation.joint_step")
    lesson.run(sc, "crane", until=k)
    s = sc.fresing
    s.joints_index = s.joints.find("Trolley")
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    a = s.animations[s.animations_index]
    a.blocks[len(a.blocks) - 1].joint = "Trolley"
    assert not crane._has_joint_step(sc)
    assert "another joint" in crane._step_why(sc)


def test_the_trolley_must_run_along_the_boom(les):
    """Pilot 1 / B3 row 5: a click on the boom's top face gave a slide pointing up – the lesson said done and the
    trolley lifted off the boom. Only along the boom, out to its tip, counts; the text says which face."""
    from mathutils import Vector

    from fresing_render.blender import joints, tour
    from fresing_render.blender.lessons import crane
    lesson = les
    L = lesson.LESSONS["crane"]
    k = L.index_of("joints.stack")
    assert "flat end" in L.steps[k].say
    sc = lesson.new_project("crane")
    lesson.start(sc, "crane", "BUILD", at=k)
    t = tour._ob(sc, "TROLLEY.ASM")
    j = joints.create(sc, "SLIDE", [t], t.matrix_world.translation.copy(), Vector((0, 0, 1)),
                      base=tour._ob(sc, "BOOM.ASM"), name="Up")
    lesson.tick(sc)
    assert lesson.state()["phase"] == "wait" and "along the boom" in lesson._S["why"]
    joints.flip(sc, j)
    joints.set_axis(sc, j, joints.axis_world(j)[0], -crane.boom_direction(sc))     # along, but in to the pin
    lesson.tick(sc)
    assert lesson.state()["phase"] == "wait" and "Flip" in lesson._S["why"]
    assert lesson.do_step(sc)                                                       # Do it for me puts it right
    assert crane.trolley_out(sc) and len([x for x in sc.fresing.joints if x.kind == "SLIDE"]) == 1


def test_mill_axes_must_point_as_the_lesson_says_and_the_way_covers_follow_y(les):
    """B5 row 5: the learning mill's way covers stood still (the saddle ran into them); pilot 1: any axis counted."""
    from mathutils import Vector

    from fresing_render.blender import joints, tour, waycover
    from fresing_render.blender.lessons import mill
    lesson = les
    sc = lesson.new_project("mill")
    lesson.start(sc, "mill", "BUILD", at=2)
    made = {}
    for name, part, d in mill.AXES:
        o = tour._ob(sc, part)
        dd = (0, 0, -1) if name == "Z" else d                          # Z pointing down
        made[name] = joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(dd), name="My " + name).name
    lesson.tick(sc)
    assert lesson.state()["step"] == 2 and "Flip" in lesson._S["why"] and "My Z" in lesson._S["why"]
    assert len(sc.fresing.waycovers) == 0                              # not before the axes are right
    joints.flip(sc, sc.fresing.joints[made["Z"]])
    lesson.tick(sc)                                                    # the lesson adds the covers on the user's Y
    assert lesson.state()["phase"] == "done"
    covers = {c.name: c.axis for c in sc.fresing.waycovers}
    assert covers == {"Y front": "My Y", "Y back": "My Y"}
    # they follow Y
    y = sc.fresing.joints["My Y"]
    sec = tour._ob(sc, "WAY COVER Y FRONT 3")
    before = sec.matrix_world.translation.copy()
    joints.set_value(y, 0.2)
    bpy.context.view_layer.update()
    assert (sec.matrix_world.translation - before).length > 0.01
    joints.set_value(y, 0.0)
    assert waycover.TEST_MILL_COVERS[0][0] in covers


def test_mill_view_show_me_and_build_it_yourself_all_have_the_way_covers(les):
    lesson = les
    sc = lesson.new_project("mill")
    lesson.run(sc, "mill", until=3)                                     # View's recipe up to the axes
    assert len(sc.fresing.waycovers) == 2


def test_mill_cut_steps_must_plunge_down_and_run_along_x(les):
    """Pilot 1 for the mill (B6 known row): step 11 accepted any second Move joint step."""
    from fresing_render.blender.lessons import mill
    lesson = les
    sc = lesson.new_project("mill")
    L = lesson.LESSONS["mill"]
    k = L.index_of("animation.joint_step")
    lesson.run(sc, "mill", until=k)
    s = sc.fresing
    a = s.animations[0]
    s.animations_index = 0
    for joint in ("Y", "Y"):                                           # two steps, the wrong joint
        s.joints_index = s.joints.find(joint)
        assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
        b = a.blocks[len(a.blocks) - 1]
        b.joint, b.use_from, b.to_dist = joint, True, 0.05
    assert mill._joint_steps(sc) >= 2 and not mill._cut_done(sc) and "Z" in mill._cut_why(sc)
    for joint, to in (("Z", 0.025), ("X", 0.06)):                     # Z UP: still not the plunge
        s.joints_index = s.joints.find(joint)
        assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
        b = a.blocks[len(a.blocks) - 1]
        b.joint, b.use_from, b.to_dist = joint, True, to
    assert not mill._cut_done(sc)
    b = [b for b in a.blocks if b.joint == "Z"][0]
    b.to_dist = -0.025
    assert mill._cut_done(sc)


def test_mill_cut_card_says_it_is_sped_up(les):
    """B6 row 7: a 25 mm deep slot in one pass at ~2,000 mm/min – numbers an apprentice must not copy."""
    from fresing_render.blender.lessons import mill
    st = mill.MILL.steps[mill.MILL.index_of("animation.joint_step")]
    assert f"about {mill.SPEED_UP} x faster" in st.say and 15 <= mill.SPEED_UP <= 30
    # task 0530 (C5): the real cut's feed per tooth and depth per pass on the card, its numbers worked out
    assert "0.05 mm per tooth" in st.say and "5 mm depth per pass" in st.say
    assert "3,820 rpm" in st.more and "760 mm/min" in st.more and "5 passes of 5 mm" in st.more
    assert f"about {mill.REAL_SECONDS} s" in st.more and 30 <= mill.REAL_SECONDS <= 45


def test_mill_own_use_as_workpiece_hides_the_finished_part(les):
    """B6 row 3: the user's own Use as workpiece left FINISHED PART inside the block (stripes after the cut)."""
    from fresing_render.blender import logic, machining, tour
    from fresing_render.blender.lessons import mill
    lesson = les
    sc = lesson.new_project("mill")
    L = lesson.LESSONS["mill"]
    k = L.index_of("milling.workpiece")
    lesson.start(sc, "mill", "BUILD", at=k)
    stock = tour._ob(sc, mill.STOCK)
    machining.set_workpiece(sc, stock)                                 # the user's own click (the button's work)
    assert not mill._workpiece_done(sc)                                # the finished part still shows
    lesson.tick(sc)                                                    # the lesson hides it
    assert lesson.state()["phase"] == "done"
    assert logic.is_hidden(tour._ob(sc, "FINISHED PART")) and mill._workpiece_done(sc)


def test_mill_raw_steel_step_picks_the_blocks_group(les):
    """B6 row 12: step 6 pointed at More materials… while another group was picked."""
    from fresing_render.blender.lessons import mill
    lesson = les
    sc = lesson.new_project("mill")
    L = lesson.LESSONS["mill"]
    k = L.index_of("looks.materials")
    lesson.run(sc, "mill", until=k)
    own = sc.fresing.groups.find(mill._stock_group(sc).name)
    sc.fresing.groups_index = (own + 1) % len(sc.fresing.groups)      # another group picked
    lesson.start(sc, "mill", "BUILD")
    assert lesson.state()["step"] == k
    assert sc.fresing.groups[sc.fresing.groups_index].name == mill._stock_group(sc).name
    # Raw steel given to another group: the card says so
    other = (sc.fresing.groups_index + 1) % len(sc.fresing.groups)
    sc.fresing.groups_index = other
    sc.fresing.groups[other].material = "steel_raw"
    assert "the block's group" in mill._raw_why(sc)


def test_mill_picture_is_a_draft_named_on_the_card_and_only_when_you_do_it(les):
    """B1 row 7 + B5 row 8: a Final 1920 x 1080 picture put in the queue without a word, and View's project brought it
    too (a time test waited behind it)."""
    from fresing_render.blender.lessons import mill
    lesson = les
    sc = lesson.new_project("mill")
    lesson.run(sc, "mill")                                              # View
    assert len(sc.fresing.queue) == 0
    L = lesson.LESSONS["mill"]
    k = L.index_of("queue.still")
    lesson.start(sc, "mill", "SHOW")
    assert lesson.state()["step"] == k
    assert lesson.do_step(sc)
    jobs = [j for j in sc.fresing.queue if j.kind == "STILL"]
    assert len(jobs) == 1 and jobs[0].quality == "draft" and jobs[0].label == mill.STILL_LABEL
    assert lesson._S["told"].startswith("A Draft picture of the cut is in the render queue")


# ---------------------------------------------------------------------------
# 4. Build it yourself after Show me: B1 row 9
# ---------------------------------------------------------------------------

def test_build_it_yourself_after_show_me_says_where_it_goes_on_and_can_start_again(les):
    lesson = les
    sc = lesson.new_project("crane")
    L = lesson.LESSONS["crane"]
    lesson.start(sc, "crane", "SHOW", at=9)
    assert lesson.came_from() == ""
    assert bpy.ops.fresing.lesson_mode(mode="BUILD") == {"FINISHED"}
    text = lesson.came_from()
    assert text.startswith(f"Goes on from step 10 – {L.steps[9].title}") and "Start again yourself" in text
    lines = lesson.card_lines(lesson.step(), False, "wait", "BUILD", 10, 12, came=text)
    assert any("Goes on from step 10" in t for t, _k in lines)
    assert bpy.ops.fresing.lesson_restart("EXEC_DEFAULT") == {"FINISHED"}
    sc = bpy.context.scene
    assert lesson.state()["mode"] == "BUILD" and lesson.state()["step"] == 1 and len(sc.fresing.joints) == 0
    assert lesson.came_from() == ""


# ---------------------------------------------------------------------------
# 5. the weather pointer (B1 "seen once")
# ---------------------------------------------------------------------------

def test_the_weather_step_points_at_grey_sea(les):
    from fresing_render.blender.lessons import weather
    from fresing_render.core import weather as wcore
    st = weather.WEATHER.steps[weather.WEATHER.index_of("scene.weather_presets")]
    assert st.point.get("button") == "fresing.weather_preset"
    assert st.point.get("text") == wcore.PRESETS[weather.PRESET][0] == "Grey sea"      # task 0452: one name each
    assert "Grey sea" in st.say
