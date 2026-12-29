"""Task 0852h: Render animation, Ctrl+F12, Start queue and Start later look for clashes by themselves first.

The clash model (tools/make_test_clash.py): arm A ends 6.0 mm inside arm B. The render itself is not started here:
``queue.start`` / ``queue.schedule`` are counted."""

import json
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, clash, film_check, joints, panels, queue, tour, turntable  # noqa: E402
from fresing_render.core import film_check as F  # noqa: E402
from test_clash import MODEL, arms, load, named  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def started(monkeypatch):
    """The renders that start: [job ids]."""
    monkeypatch.setenv(film_check.ENV_TEST, "1")
    monkeypatch.setenv("FRESING_NO_ESTIMATE", "1")
    out = []

    def start(context, only=None):
        out.append(sorted(j.animation or j.kind for j in context.scene.fresing.queue
                          if j.status == "WAITING" and (only is None or j.job_id in only)))
        return "/nowhere"
    monkeypatch.setattr(queue, "start", start)
    monkeypatch.setattr(queue, "schedule", lambda scene, seconds: out.append("later"))
    film_check.RUN["job"] = None
    film_check._NOTES.clear()
    yield out
    film_check.RUN["job"] = None


@pytest.fixture()
def checks(monkeypatch):
    """How many clash checks ran."""
    n = []
    real = clash.Check.steps

    def steps(self):
        n.append(self.scene.fresing.anim_baked)
        yield from real(self)
    monkeypatch.setattr(clash.Check, "steps", steps)
    return n


@pytest.fixture()
def scene(tmp_path):
    sc = load(tmp_path)
    arms(sc)
    return sc


def clean(sc, name="Short of it", deg=30.0):
    """A film without a clash: arm A turns part of the way, away from the others."""
    a = arms(sc, name)
    a.blocks.remove(1)
    a.blocks[0].to_angle = math.radians(deg)
    return a


def press(idname, **props):
    """A click on a button: its ``invoke`` (Blender as a Python module has no window and calls ``execute`` instead)."""
    from types import SimpleNamespace
    from fresing_render.blender import ops_motion
    cls = getattr(ops_motion, "FRESING_OT_" + idname)
    op = getattr(bpy.ops.fresing, idname)
    values = {p.identifier: p.default for p in op.get_rna_type().properties
              if p.identifier != "rna_type" and hasattr(p, "default")}
    values.update(props)
    me = SimpleNamespace(bl_idname=cls.bl_idname, report=lambda kind, text: None, **values)
    me.execute = lambda context: op("EXEC_DEFAULT", **props)
    return cls.invoke(me, bpy.context, None)


def click(name="Arms meet"):
    return press("queue_add", kind="ANIMATION", name=name, start=True)


def test_words():
    assert F.question(3, 0.0381, "TOOL", "WORKPIECE") == "3 clashes, worst 38.1 mm: TOOL in WORKPIECE"
    assert F.question(1, 0.006, "A", "B", "Luff") == "'Luff': 1 clash, 6.0 mm: A in B"
    assert F.total_time(1.0, 0.5) is None and F.total_time(10.0, 0.01) is None
    assert F.total_time(10.0, 0.1) == pytest.approx(100.0)
    assert F.left_words(None) == "" and F.left_words(21) == ", about 20 s left"
    assert F.left_words(200) == ", about 3 min left"
    assert F.in_piece(5, 9, (0, 0)) and F.in_piece(5, 9, (9, 20)) and not F.in_piece(5, 9, (10, 20))


def test_a_clash_asks_before_the_render_and_render_anyway_is_remembered(scene, started, checks):
    sc, s = scene, scene.fresing
    animation.bake(sc, s.animations[0])
    click()
    assert started == [] and len(s.queue) == 0 and checks == ["Arms meet"]      # 0852h: it rendered straight away
    job = film_check.RUN["job"]
    assert job.phase == "ASK" and film_check.line(sc) == s.last_message
    assert s.last_message.startswith("1 clash, 6.0 mm: ARM.") and " in ARM." in s.last_message
    assert bpy.ops.fresing.film_check_anyway() == {"FINISHED"}
    assert started == [["Arms meet"]] and film_check.RUN["job"] is None
    s.queue.clear()
    click()                                                                      # nothing changed: not asked again
    assert len(started) == 2 and len(checks) == 1
    s.queue.clear()
    sc.frame_set(17)                                                             # another frame shown is no change
    click()
    assert len(started) == 3 and len(checks) == 1
    s.queue.clear()
    s.clash.depth = 0.002                                                        # another clash depth is
    click()
    assert len(started) == 3 and len(checks) == 2 and film_check.RUN["job"].phase == "ASK"


@pytest.mark.parametrize("change", ["step", "part", "hidden"])
def test_a_change_asks_again(scene, started, checks, change):
    sc, s = scene, scene.fresing
    animation.bake(sc, s.animations[0])
    click()
    bpy.ops.fresing.film_check_anyway()
    s.queue.clear()
    if change == "step":
        s.animations[0].blocks[1].to_angle *= 0.999      # the app marks no Build as old for this
    elif change == "part":
        named(sc, "POST").location.x += 0.01
    else:
        named(sc, "POST").hide_render = True
    click()
    assert len(started) == 1 and len(checks) == 2


def test_the_fingerprints_hold_on_every_frame(scene, started):
    sc, s = scene, scene.fresing
    a = s.animations[0]
    animation.bake(sc, a)
    one = (film_check.key_of(sc), film_check.steps_key(sc, a))
    for f in (1, 13, 40):
        sc.frame_set(f)
        assert (film_check.key_of(sc), film_check.steps_key(sc, a)) == one
    animation.bake(sc, a)
    assert (film_check.key_of(sc), film_check.steps_key(sc, a)) == one


def test_look_goes_to_the_worst_clash_and_renders_nothing(scene, started):
    sc, s = scene, scene.fresing
    click()                                                                      # not built yet: it builds it
    assert s.anim_baked == "Arms meet"
    panels.fold_sections()
    sc.frame_set(1)
    assert bpy.ops.fresing.film_check_look() == {"FINISHED"}
    assert started == [] and s.clash.rows_index == 0 and sc.frame_current == sc.frame_end
    assert set(clash.red_names()) == {named(sc, "ARM.A").name, named(sc, "ARM.B").name}
    assert panels.is_open("FRESING_PT_clash") and panels.is_open("FRESING_PT_animation")
    assert s.anim_baked == "Arms meet"


def test_no_clash_goes_on_without_a_click_and_the_project_stays_as_it_was(scene, started, checks):
    sc, s = scene, scene.fresing
    clean(sc)
    click("Short of it")
    assert started == [["Short of it"]] and checks == ["Short of it"]
    assert not s.anim_baked                                                      # nothing was built before: nor now
    assert "not checked" not in s.last_message
    s.queue.clear()
    animation.bake(sc, s.animations["Arms meet"])
    click("Short of it")                                                         # known: built, compared, not checked
    assert len(started) == 2 and s.anim_baked == "Arms meet" and checks == ["Short of it"]
    s.queue.clear()
    animation.bake(sc, s.animations["Short of it"])
    before = len(checks)
    click("Short of it")
    assert len(started) == 3 and len(checks) == before


def test_without_the_check(scene, started, monkeypatch):
    sc, s = scene, scene.fresing
    job = film_check.Job(sc, [("Arms meet", (0, 0))], "FRESING_OT_queue_add",
                         {"kind": "ANIMATION", "name": "Arms meet", "start": True})
    animation.bake(sc, s.animations[0])
    film_check.RUN["job"] = job
    job.gen = film_check.work(sc, job)
    job.progress = next(p for p in job.gen if p)                                 # (past its Build)
    clash.runtime(sc).update(running=True, film=True)
    assert queue.busy_job(sc) == "Clash check"
    assert F.line(0.42, 21, False).endswith("then it renders")
    assert bpy.ops.fresing.film_check_skip() == {"FINISHED"}
    assert started == [["Arms meet"]] and film_check.RUN["job"] is None and not clash.runtime(sc).get("running")


def test_a_long_check_goes_on_beside_the_render(scene, started):
    sc, s = scene, scene.fresing
    animation.bake(sc, s.animations[0])
    job = film_check.Job(sc, [("Arms meet", (0, 0))], "FRESING_OT_queue_add",
                         {"kind": "ANIMATION", "name": "Arms meet", "start": True})
    film_check.RUN["job"] = job
    job.gen, job.long = film_check.work(sc, job), True
    job.progress = next(p for p in job.gen if p)                                 # (past its Build)
    clash.runtime(sc).update(running=True, film=True, beside=False)
    assert bpy.ops.fresing.film_check_skip() == {"FINISHED"}
    assert started == [["Arms meet"]] and film_check.RUN["job"] is job and job.gen is not None
    assert queue.busy_job(sc) == ""                                              # the start is not refused
    for _p in job.gen:
        pass
    film_check._halt(job)
    film_check._next(bpy.context, job)
    assert job.phase == "ASK" and s.last_message.startswith("'Arms meet': 1 clash")
    assert film_check.anyway_text(job) == "Let it render"
    bpy.ops.fresing.film_check_anyway()
    assert len(started) == 1 and film_check.RUN["job"] is None                   # not a second render


def test_start_queue_and_start_later_check_every_film_once(scene, started, checks):
    sc, s = scene, scene.fresing
    clean(sc)
    for n in ("Short of it", "Arms meet"):
        bpy.ops.fresing.queue_add(kind="ANIMATION", name=n, start=False)
    assert checks == []                                                          # adding alone checks nothing
    press("queue_start")
    assert checks == ["Short of it", "Arms meet"] and started == []
    assert s.last_message.startswith("'Arms meet': 1 clash")
    bpy.ops.fresing.film_check_anyway()
    assert started == [["Arms meet", "Short of it"]] and not s.anim_baked
    press("queue_start_later", seconds=5.0)
    assert started[-1] == "later" and len(checks) == 2 and film_check.RUN["job"] is None


def test_cancel_renders_nothing(scene, started):
    sc, s = scene, scene.fresing
    click()
    assert bpy.ops.fresing.film_check_cancel() == {"FINISHED"}
    assert started == [] and len(s.queue) == 0 and not s.anim_baked and film_check.RUN["job"] is None


def test_what_is_never_asked(scene, started, checks):
    sc, s = scene, scene.fresing
    a = s.animations.add()
    a.name = "Standing"
    b = a.blocks.add()
    b.kind, b.duration = "CAMERA", 1.0
    click("Standing")
    assert "clash" not in s.last_message
    s.animations["Arms meet"][turntable.TAG] = True
    click()
    del s.animations["Arms meet"][turntable.TAG]
    press("queue_add", kind="TEST", name="Arms meet", start=True)
    s.queue.clear()
    bpy.ops.fresing.queue_add("EXEC_DEFAULT", kind="ANIMATION", name="Arms meet", start=True)      # a script
    assert len(started) == 4 and checks == []


def test_only_the_piece_that_renders_counts(scene, started, checks):
    sc, s = scene, scene.fresing
    a = s.animations[0]
    a.piece_on, a.piece_from, a.piece_to = True, 0.0, 0.8                        # arm A is still far from B
    assert queue.piece_of(a)[0]
    click()
    assert started == [["Arms meet"]] and len(checks) == 1
    s.queue.clear()
    a.piece_on = False
    click()
    assert len(started) == 1 and film_check.RUN["job"].phase == "ASK"


def test_a_check_that_fails_never_stops_the_render(scene, started, monkeypatch):
    sc, s = scene, scene.fresing

    def broken(self):
        raise ValueError("a bad mesh")
        yield 0.0
    monkeypatch.setattr(clash.Check, "steps", broken)
    click()
    assert started == [["Arms meet"]] and film_check.RUN["job"] is None


def test_keys_of_your_own_are_never_moved_for_a_check(scene, started, checks, monkeypatch):
    monkeypatch.setattr(animation, "hand_moves", lambda sc, a: ["Arm A: your key moves"])
    click()
    assert started == [["Arms meet"]] and checks == [] and not scene.fresing.anim_baked


def test_the_answer_is_kept_with_the_project(scene, started, checks, tmp_path):
    sc, s = scene, scene.fresing
    animation.bake(sc, s.animations[0])
    click()
    bpy.ops.fresing.film_check_anyway()
    path = str(tmp_path / "p.blend")
    s.queue.clear()
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    click()
    assert len(started) == 2 and len(checks) == 1
    rec = json.loads(bpy.context.scene.fresing.animations[0][film_check.RECORD])
    assert rec["ok"] and rec["n"] == 1


def test_check_for_clashes_counts_too(scene, started, checks):
    sc, s = scene, scene.fresing
    animation.bake(sc, s.animations[0])
    assert bpy.ops.fresing.clash_check() == {"FINISHED"}
    click()
    assert len(checks) == 1 and film_check.RUN["job"].phase == "ASK"


def test_another_project_drops_the_question(scene, started):
    click()
    assert film_check.RUN["job"] is not None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert film_check.RUN["job"] is None


def test_a_longer_arm_from_a_new_model_is_checked_again(tmp_path):
    """Task 0937 (0933b 7): the new model's arm has as many points under the same name. The check's "no clashes" stood, and
    the film with a clash was rendered without a question."""
    import subprocess
    import sys

    tools = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
    for n, length in (("short", 450.0), ("long", 700.0)):                       # (short: it ends beside arm B)
        code = f"import sys; sys.path.insert(0, {tools!r}); import make_test_clash as m; m.LEN_A = {length}; " \
               f"m.build({str(tmp_path / (n + '.step'))!r})"
        subprocess.run([sys.executable, "-c", code], check=True, capture_output=True)
    sc = load(tmp_path, str(tmp_path / "short.step"))
    a = arms(sc)
    animation.bake(sc, a)
    clash.check(sc)
    assert film_check.note_check(sc, fresh=True)["n"] == 0 and film_check.record_of(sc, a.name) is not None
    points = {o.name: len(o.data.vertices) for o in clash.objects(sc)}
    assert bpy.ops.fresing.import_step(filepath=str(tmp_path / "long.step"), quality="draft",
                                       update_root=next(o.name for o in sc.objects if o.get("fr_cache"))) == {"FINISHED"}
    animation.bake(sc, a)
    assert {o.name: len(o.data.vertices) for o in clash.objects(sc)} == points
    assert film_check.record_of(sc, a.name, fresh=True) is None, "the old result still counts"
    assert not clash.state(sc)["checked"], "the panel still says No clashes"
    clash.check(sc)
    assert film_check.note_check(sc, fresh=True)["n"] == 1
    assert film_check.record_of(sc, a.name) is not None
