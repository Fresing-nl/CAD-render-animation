"""Lessons (task 0230): Show me and Build it yourself on the crane and the mill.

* without Blender: the lessons are read from their files (the precheck's way) and every link of the function list
  points at the step that teaches it; a broken link is refused; the card never covers the part;
* in Blender: every step's ``done`` is false before its ``do`` and true after; View (the tour's recipe), Show me and
  Build it yourself make the same project for each set; a step done another way counts; where the lesson is follows
  the scene; a function's lesson opens at its step; nothing runs without a lesson.
"""

import os

import pytest

from fresing_render.core import functions

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LESSONS = os.path.join(ROOT, "fresing_render", "blender", "lessons")


# ---------------------------------------------------------------------------
# without Blender
# ---------------------------------------------------------------------------

def test_the_lessons_are_read_without_blender_and_every_link_is_right():
    steps = functions.read_lessons(LESSONS)
    assert {"crane", "mill", "weather"} <= set(steps)        # task 0304: + the Basics and Workspaces chapters
    assert len(steps["crane"]) == 21 and 10 <= len(steps["mill"]) <= 14 and len(steps["weather"]) == 5
    assert steps["crane"][-2:] == ["motion.colleague_notes", "motion.film_ai"]
    assert steps["crane"][0] == steps["mill"][0] == steps["weather"][0] == "import.step"
    linked = {f.id: f.lesson for f in functions.FUNCTIONS.values() if f.lesson}
    for fid, link in linked.items():
        name, _, k = link.partition(":")
        assert steps[name][int(k) - 1] == fid, (fid, link)
    # every function a step teaches is linked to one of its steps (the learning list's Show me opens it)
    for name, fids in steps.items():
        for fid in fids:
            assert fid in functions.FUNCTIONS and functions.FUNCTIONS[fid].lesson, (name, fid)
    found = functions.problems(lessons={k: len(v) for k, v in steps.items()}, lesson_steps=steps)
    assert [p for p in found if "lesson" in p] == []


def test_a_broken_lesson_link_is_refused():
    steps = {"crane": ["import.step", "looks.light_look", "no.such"]}
    f = functions.Function(id="joints.rotate", title="Rotate joint", family="motion", panel="FRESING_PT_motion",
                           button="fresing.joint_pick_axis", since="0.2.0", lesson="crane:2")
    g = functions.Function(id="looks.light_look", title="Light look", family="scene", panel="FRESING_PT_scene",
                           button="fresing.light_look", since="0.2.0", lesson="crane:9")
    text = " | ".join(functions.problems([f, g], lessons={"crane": 3}, lesson_steps=steps, duplicates=[]))
    assert "joints.rotate: lesson step 'crane:2' teaches 'looks.light_look', not this function" in text
    assert "looks.light_look: lesson step 'crane:9' does not exist" in text
    assert "lesson 'crane' step 3: the function 'no.such' is not in" in text


def test_the_precheck_reads_the_lessons():
    got = functions.read_repo(ROOT)
    assert {k: got["lessons"][k] for k in ("crane", "mill", "weather")} == {
        "crane": 21, "mill": len(got["lesson_steps"]["mill"]), "weather": 5}
    assert functions.problems(**got) == []


def test_claude_md_has_the_lesson_rule():
    with open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8") as fh:
        text = fh.read()
    assert "Lesson step" in text and "blender/lessons/" in text


# ---------------------------------------------------------------------------
# in Blender
# ---------------------------------------------------------------------------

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


def test_the_card_never_covers_the_part(blender):
    from itertools import product

    from fresing_render.blender import lesson
    region, size = (1200, 800), (320, 120)
    for x0, y0, w, h in product((0, 100, 500, 900, 1100), (0, 300, 700), (50, 400, 1150), (40, 500, 790)):
        box = (x0, y0, min(1200, x0 + w), min(800, y0 + h))
        cx, cy = lesson.place_card(box, size, region)
        overlap = cx < box[2] and cx + size[0] > box[0] and cy < box[3] and cy + size[1] > box[1]
        fits = box[2] - box[0] < region[0] - size[0] - 100 or box[3] - box[1] < region[1] - size[1] - 100
        assert not overlap or not fits, (box, (cx, cy))
        assert 0 <= cx and cx + size[0] <= region[0]               # never under the side panel (region = free view)


def fingerprint(scene) -> dict:
    """What a lesson makes, in plain values: the same for View, Show me and Build it yourself."""
    from fresing_render.blender import machining
    from fresing_render.core import studio
    s = scene.fresing
    joints = sorted((j.name, j.kind, tuple(sorted(m.obj.get("fr_name", "") for m in j.members if m.obj)))
                    for j in s.joints)
    anims = [(a.name, a.start_shot, [(b.kind, b.joint, round(b.start, 3), round(b.duration, 3),
                                      round(b.to_angle, 4), round(b.to_dist, 5), b.wx_preset,
                                      round(b.wx_lightning, 4)) for b in a.blocks])
             for a in s.animations]
    m = machining.settings(scene)
    return {"joints": joints, "shots": sorted(sh.name for sh in s.shots if not sh.get("fr_queue_only")), "anims": anims,
            "cameras": sorted(o.name for o in scene.objects if o.get("fr_camera")),
            "queue": sorted((j.kind, j.quality) for j in s.queue), "product": studio.look_matches("PRODUCT", s),
            "waycovers": sorted((c.name, c.axis, len(c.sections)) for c in s.waycovers),
            "baked": s.anim_baked, "bits": sorted(ob.name for _it, ob in machining.bits(scene)),
            "workpiece": m.workpiece.name if m.workpiece else "", "chips": m.chips,
            "materials": sorted((g.name, g.material) for g in s.groups),
            "weather": (s.weather.enabled, s.weather.preset, s.background),
            "leads": [(lm.name, round(lm.position, 3), [(r.joint, round(r.v0, 5), round(r.v1, 5), round(r.start, 3),
                                                         round(r.end, 3), r.stage) for r in lm.rows])
                      for lm in s.lead_motions]}


def _show_me_to_the_end(bpy, scene, lesson):
    """Show me as the timer runs it: point, the target 'seen' late (no window here), do, wait, Next."""
    import time
    guard = 0
    while lesson.step() is not None:
        guard += 1
        assert guard < 40
        st = lesson.step()
        assert lesson.state()["phase"] == "point"
        now = time.time()
        lesson.tick(scene, now=now + lesson.SHOW_LATEST + 0.1)
        assert lesson.state()["phase"] == "done", (st.title, lesson.state())
        lesson.tick(scene, now=now + 30)                       # no Play on: it waits
        assert lesson.state()["phase"] == "done"
        assert bpy.ops.fresing.lesson_next() == {"FINISHED"}


def _build_to_the_end(scene, lesson):
    import time
    guard = 0
    while lesson.step() is not None:
        guard += 1
        assert guard < 40
        k = lesson.state()["step"]
        lesson.tick(scene, now=time.time() + 30)               # not done yet: it waits
        assert lesson.state()["step"] == k and lesson.state()["phase"] == "wait"
        assert lesson.do_step(scene), lesson.state()           # Do it for me
        lesson.tick(scene, now=time.time() + lesson.DONE_PAUSE + 0.1)
        assert lesson.state()["step"] > k or lesson.step() is None


@pytest.mark.parametrize("lesson_id", ["crane", "mill", "weather", "lay", "winch", "film",
                                       "drums", "tensioner", "into_sea", "ship_at_sea", "parts"])
def test_view_show_me_and_build_it_yourself_make_the_same_project(blender, lesson_id, tmp_path, monkeypatch):
    bpy = blender
    from fresing_render.blender import highlight, lesson
    from fresing_render.core import practice
    monkeypatch.setenv("FRESING_PRACTICE_DIR", str(tmp_path))     # task 0766: the practice path's ticks
    les = lesson.LESSONS[lesson_id]
    assert lesson.handlers_left() == [] and highlight.handlers_left() == []
    # View: the tour's recipe; every step's done is false before its do and true after
    sc = lesson.new_project(lesson_id)
    assert lesson.first_not_done(sc, les) == 1
    for k, st in enumerate(les.steps[1:], 1):
        assert not lesson.is_done(sc, st), f"step {k + 1} '{st.title}' counts as done before it was done"
        lesson.do(sc, st)
        assert lesson.is_done(sc, st), f"step {k + 1} '{st.title}': done() is false after do()"
        assert lesson.first_not_done(sc, les) == k + 1
    only_yours = [st for st in les.steps if not st.view]     # View leaves them out (task 0446: the mill's picture)
    sc = lesson.new_project(lesson_id)
    lesson.run(sc, lesson_id)
    assert all(not lesson.is_done(sc, st) for st in only_yours)
    view = fingerprint(sc)
    # Show me
    sc = lesson.new_project(lesson_id)
    lesson.start(sc, lesson_id, "SHOW")
    assert lesson.state()["step"] == 1 and lesson.handlers_left() != []
    _show_me_to_the_end(bpy, sc, lesson)
    show = fingerprint(sc)
    lesson.stop(forget=True)
    kept = practice.read(str(tmp_path))["done"]
    assert kept[lesson_id]["mode"] == "SHOW" and not practice.ticked({"done": kept}, lesson_id)
    # Build it yourself with Do it for me
    sc = lesson.new_project(lesson_id)
    lesson.start(sc, lesson_id, "BUILD")
    _build_to_the_end(sc, lesson)
    build = fingerprint(sc)
    lesson.stop(forget=True)
    assert practice.ticked(practice.read(str(tmp_path)), lesson_id), "the end of Build it yourself gives the tick"
    assert show == build
    if only_yours:                                             # the mill: View has no queued picture
        assert view["queue"] == [] and show["queue"] == [("STILL", "draft")]
        view["queue"] = show["queue"]
    assert view == show
    assert lesson.handlers_left() == [] and highlight.handlers_left() == []
    assert lesson.KEY not in bpy.context.scene


def test_a_step_done_another_way_counts_and_the_lesson_follows_the_scene(blender):
    import time

    from mathutils import Vector

    from fresing_render.blender import joints, lesson, states, tour
    sc = lesson.new_project("crane")
    lesson.start(sc, "crane", "BUILD")
    lesson.do_step(sc)                                       # the light look
    lesson.tick(sc, now=time.time() + 5)
    assert lesson.state()["step"] == 2
    # the boom's joint made another way: an axis along -Y through the boom's origin, not the pin's click (+Y turns the
    # boom down: task 0446 refuses it, tests/test_lessons_check.py)
    boom = tour._ob(sc, "BOOM.ASM")
    joints.create(sc, "ROTATE", [boom], boom.matrix_world.translation.copy(), Vector((0, -1, 0)), name="My boom")
    lesson.tick(sc)
    assert lesson.state()["phase"] == "done"
    lesson.tick(sc, now=time.time() + 5)
    assert lesson.state()["step"] == 4                       # past "Let the app look for joints" too: there is one
    lesson.do_step(sc)                                       # trolley
    lesson.tick(sc, now=time.time() + 5)
    assert lesson.state()["step"] == 5
    from fresing_render.blender import review_marks          # task 0779: any motion's own Test move counts
    review_marks.refresh(sc)
    key = next(r["key"] for r in review_marks.S["rows"] if r["name"] != "Boom")
    assert bpy_ops().fresing.review_go(key=key) == {"FINISHED"} and bpy_ops().fresing.review_move() == {"FINISHED"}
    lesson.tick(sc)
    lesson.tick(sc, now=time.time() + 5)
    # a camera from another view (Front) and a scene saved under the user's own name count too
    assert bpy_ops().fresing.camera_add(view="FRONT") == {"FINISHED"}
    lesson.tick(sc)
    lesson.tick(sc, now=time.time() + 5)
    states.save_shot(sc, "Mine")
    lesson.tick(sc)
    lesson.tick(sc, now=time.time() + 5)
    assert lesson.state()["step"] == 8
    # taking something away in the scene (as undo does) moves the lesson back to that step
    sc.fresing.shots.remove(0)
    lesson._after_undo()
    assert lesson.state()["step"] == 7 and lesson.state()["phase"] == "wait"
    lesson.stop(forget=True)


def bpy_ops():
    import bpy
    return bpy.ops


def test_a_function_opens_its_lesson_at_its_step(blender):
    bpy = blender
    from fresing_render.blender import lesson
    les, k = lesson.of_function("animation.joint_step")
    assert les.id == "crane" and les.steps[k].function == "animation.joint_step" and k == 9
    assert lesson.of_function("looks.decals") == (None, -1)
    lesson.open_lesson("crane", "SHOW", at=k)
    sc = bpy.context.scene
    assert lesson.state()["step"] == k and lesson.state()["phase"] == "point"
    assert lesson.first_not_done(sc, les) == k
    assert sc[lesson.KEY] == "crane"
    lesson.stop()
    # the project remembers the lesson (saved half-way and opened again: its panel offers to go on)
    assert sc.get(lesson.KEY) == "crane"
    assert bpy.ops.fresing.lesson_resume(mode="BUILD") == {"FINISHED"}
    assert lesson.state()["step"] == k and lesson.state()["mode"] == "BUILD"
    assert bpy.ops.fresing.lesson_stop() == {"FINISHED"}
    assert lesson.KEY not in sc and lesson.handlers_left() == []


def test_every_function_of_the_list_opens_its_lesson_at_its_own_step(blender):
    """Task 0447 (B1 row 10): a learning-list item opens its lesson AT its step, not at an earlier one – each linked
    function in turn, in one project that follows the lesson (the steps before it are done for you)."""
    from fresing_render.blender import lesson
    from fresing_render.core import functions as F
    for lid in ("crane",):
        sc = lesson.new_project(lid)
        linked = sorted(((F.FUNCTIONS[f.function].id, lesson.of_function(f.function)[1]) for f in lesson.LESSONS[lid].steps
                         if lesson.of_function(f.function)[0] is not None), key=lambda t: t[1])
        assert len(linked) == len(lesson.LESSONS[lid].steps)
        for fid, k in linked:
            if k == 0:
                continue
            lesson.start(sc, lid, "BUILD", at=k)
            assert lesson.state()["step"] == k, (fid, k, lesson.state())
            lesson.stop(forget=True)


def test_a_step_that_fails_says_why_and_stays(blender):
    from fresing_render.blender import lesson, tour
    sc = lesson.new_project("crane")
    lesson.start(sc, "crane", "BUILD", at=3)
    pin = tour._ob(sc, "BOOM.ASM")
    pin["fr_name"] = "SOMETHING ELSE"                        # the part the step needs is gone (a model update)
    assert not lesson.do_step(sc)
    assert lesson.state()["step"] == 3 and "BOOM.ASM" in lesson.state()["failed"]
    lesson.stop(forget=True)


class _Layout:
    """A stand-in layout that records what a menu draws (Blender as a module draws no menus)."""

    def __init__(self, out):
        self.out = out
        self.operator_context = ""

    def operator(self, idname, **kw):
        self.out.append(idname)
        return type("Op", (), {})()

    def __getattr__(self, name):
        return lambda *a, **k: None


def test_the_fresing_menu_draws_with_learn_under_the_test_tour(blender):
    from fresing_render.blender import ui_topbar
    out = []
    menu = type("M", (), {"layout": _Layout(out)})()
    ui_topbar.TOPBAR_MT_fresing.draw(menu, blender.context)
    assert out[:4] == ["fresing.tour_take", "fresing.learn_lessons", "fresing.search", "fresing.whats_new"], out   # 0537c


def test_a_hint_that_names_flip_points_at_flip(blender):
    """Task 0766 (helper B): "click Flip" while the frame stayed on Add slide joint – the frame follows the hint."""
    from fresing_render.blender import lesson
    t = lesson.why_target("'X' turns the boom down: click Flip (beside Axis, 4 Motion > Joints > Set-up)")
    assert t["button"] == "fresing.joint_flip" and t["fold"] == "fr_joint_setup"
    t = lesson.why_target("click its face (the eyedropper beside Axis, 4 Motion > Joints > Set-up)")
    assert t["button"] == "fresing.joint_pick_axis"
    assert lesson.why_target("Not yet: the slider is not at the stop") is None


def test_a_job_of_another_project_is_not_this_lessons_picture(blender, tmp_path):
    """Task 0766 (helper B): the render queue is the PC's one list – a picture another project queued made the
    crane's and the mill's "add a picture to the queue" steps count as done before they were shown."""
    from fresing_render.blender import lesson, queue
    sc = lesson.new_project("crane")
    queue.use_store(str(tmp_path / "queue.json"), pc=True)
    try:
        other = sc.fresing.queue.add()
        other.project = str(tmp_path / "another project.blend")
        assert lesson.own_jobs(sc) == []
        mine = sc.fresing.queue.add()
        mine.project = queue.project_ident(create=True)
        assert len(lesson.own_jobs(sc)) == 1
    finally:
        sc.fresing.queue.clear()
        queue.use_store("", pc=None)


def test_a_lesson_that_is_left_takes_its_own_renders_out_of_the_queue(blender, tmp_path, monkeypatch):
    """Task 0851b (0830c row 21): a lesson's renders stayed in the PC's one queue ("2 waiting" in a new project)."""
    bpy = blender
    from fresing_render.blender import lesson, queue
    monkeypatch.setenv("FRESING_PRACTICE_DIR", str(tmp_path))
    queue.use_store(str(tmp_path / "queue.json"), pc=True)
    try:
        sc = lesson.new_project("mill")
        queue.add_job(sc, "STILL")                       # another project's job, waiting in the one queue
        other = sc.fresing.queue[0].job_id
        queue.qs.edit(queue.store_path(), lambda d: queue.qs.find(d, other).update(project="another.blend"))
        queue.pull(sc, force=True)
        lesson.start(sc, "mill", "SHOW")
        _show_me_to_the_end(bpy, sc, lesson)
        assert len(sc.fresing.queue) == 2                # the lesson's picture
        queue.add_job(sc, "STILL")                       # his own, after the lesson's end
        mine = sc.fresing.queue[-1].job_id
        lesson.stop(forget=True)
        assert [j.job_id for j in sc.fresing.queue] == [other, mine]
        assert [j["id"] for j in queue.qs.view(queue.store_path())["jobs"]] == [other, mine]
    finally:
        lesson.stop(forget=True)
        sc.fresing.queue.clear()
        queue.use_store("", pc=None)
