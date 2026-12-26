"""Task 0445: the render queue says what it is doing – B1 rows 7 / 8 and the "−" tooltip, B2 row 5, B4 rows 4, 11, 15,
18, B5 row 7. Each test names its row; every one fails on the main of 1 Dec 2026."""

import json
import os
from types import SimpleNamespace

import pytest

from fresing_render.core import queue_words as qw

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import ops_motion, queue, states  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


# ---------------------------------------------------------------------------
# the words (no Blender)
# ---------------------------------------------------------------------------


def test_row_words_say_the_time_left_and_the_place():
    assert qw.row_state("RUNNING", 23, 360) == "23 % · 6 min"
    assert qw.row_state("RUNNING", 23, None) == "23 %"
    assert qw.row_state("RUNNING", 40, 30) == "40 % · < 1 min"
    assert qw.row_state("RUNNING", 40, 30, stopping=True) == "40 % · stopping"
    assert qw.row_state("WAITING", 0, None, 1) == "next"
    assert qw.row_state("WAITING", 0, None, 2) == "2nd"
    assert qw.row_state("WAITING", 0, None, 11) == "11th"
    assert qw.row_state("DONE", 100, None) == "Done"
    assert qw.facts("Draft", (480, 270)) == "Draft · 480 × 270"
    assert qw.short_facts("Draft", (480, 270)) == "Draft 270p"


def test_time_left_from_the_runners_line_or_the_rate():
    assert qw.left_from_message("Frame 3 of 90 on GPU (4.1 s per frame, about 16 min left)") == 960
    assert qw.left_from_message("Frame 3 of 90 on CPU (4.1 s per frame, about 1.5 h left)") == 5400
    assert qw.left_from_message("Rendering image") is None
    assert qw.left_from_rate((0.0, 5.0), (60.0, 15.0)) == pytest.approx(510)
    assert qw.left_from_rate((0.0, 5.0), (60.0, 5.5)) is None          # a picture at 5 %: no guess


def test_waiting_words_name_what_it_waits_behind():
    """B1 row 7: a Time test sat at "0 %" behind a lesson's picture with no word why."""
    assert qw.behind_words(["STILL"], 360, True) == ("Waiting behind 1 picture – the one rendering now has about "
                                                     "6 min left")
    assert qw.behind_words(["STILL", "STILL", "ANIMATION"], None, False) == (
        "Waiting behind 2 pictures and 1 video – Start queue renders them in order")
    assert qw.behind_words([], None, True) == "Next to render"
    assert "next Start queue" in qw.behind_words(["STILL"], 60, True, in_run=False)


# ---------------------------------------------------------------------------
# the operators and the panel's words (Blender as a module)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(tmp_path, monkeypatch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    monkeypatch.setattr(queue, "_RUNS", {})
    monkeypatch.setattr(queue, "_RUN_IDS", {})
    monkeypatch.setattr(queue, "_DELAY", {"when": 0.0, "project": "", "note": ""})
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    a = sc.fresing.animations.add()
    a.name = "Luff"
    yield sc
    queue.cancel_delay()


def _run_folder(scene, tmp_path, running_ids):
    """A queue folder as the runner leaves it: these jobs were taken at its start."""
    qdir = str(tmp_path / "q")
    os.makedirs(qdir, exist_ok=True)
    jobs = [j for j in scene.fresing.queue if j.job_id in running_ids]
    with open(os.path.join(qdir, "queue.json"), "w") as fh:
        json.dump({"jobs": [{"id": j.job_id, "kind": j.kind, "shot": j.shot, "animation": j.animation,
                             "camera": "", "quality": j.quality, "label": j.label} for j in jobs]}, fh)
    with open(os.path.join(qdir, "status.json"), "w") as fh:
        json.dump({"pid": 1, "running": True, "jobs": {j.job_id: {"status": j.status} for j in jobs}}, fh)
    scene.fresing.queue_dir = qdir
    return qdir


def test_adding_says_where_the_job_is(scene):
    """B2 row 5 / B1 row 8: a click gave no answer where the user clicked."""
    s = scene.fresing
    queue.add_job(scene, "STILL", shot="x", quality="draft")
    assert bpy.ops.fresing.queue_add(kind="ANIMATION", name="Luff", start=False) == {"FINISHED"}
    assert "Added to 7 Render queue – 1 job before it" in s.last_message
    assert s.queue[s.queue_index].animation == "Luff", "the new row is selected, so it shows"


def test_a_second_click_adds_no_copy(scene):
    """B1 row 8, B2 row 5, B4 row 11's double click: two or three copies of one Time test / video."""
    s = scene.fresing
    assert bpy.ops.fresing.queue_add(kind="TEST", name="Luff", start=False) == {"FINISHED"}
    assert bpy.ops.fresing.queue_add(kind="TEST", name="Luff", start=False) == {"FINISHED"}
    assert len(s.queue) == 1
    assert s.last_message.startswith("Already in the queue (place 1)")
    assert bpy.ops.fresing.queue_add(kind="TEST", name="Luff", start=False, again=True) == {"FINISHED"}
    assert len(s.queue) == 2, "asked for on purpose: a second copy"


def test_start_while_running_is_no_error(scene, monkeypatch):
    """B1 row 8: Make > Queue said "Report: Error – The queue is already running"."""
    queue.add_job(scene, "STILL", shot="x", quality="draft")
    queue.add_job(scene, "STILL", shot="y", quality="draft")
    monkeypatch.setattr(queue, "is_running", lambda sc: True)
    monkeypatch.setattr(queue, "in_run", lambda sc, j: True)
    assert bpy.ops.fresing.queue_start() == {"CANCELLED"}
    assert scene.fresing.last_message == "The queue is running – 2 jobs left"
    assert bpy.ops.fresing.queue_start_now() == {"CANCELLED"}
    assert "Error" not in scene.fresing.last_message


def test_a_video_can_wait_for_the_night(scene):
    """B4 row 4: with 22:00 set, Render animation started the video at once – now it asks, and Later adds it."""
    queue.add_job(scene, "STILL", shot="x", quality="draft")
    assert bpy.ops.fresing.queue_start_later(seconds=3600) == {"FINISHED"}
    clock = queue.delay_clock()
    op = SimpleNamespace(start=True, when="ASK", kind="ANIMATION")
    assert ops_motion._asks(op, scene), "Render animation asks: now or with the others"
    assert not ops_motion._asks(SimpleNamespace(start=True, when="NOW", kind="ANIMATION"), scene)
    assert bpy.ops.fresing.queue_add(kind="ANIMATION", name="Luff", start=True, when="LATER") == {"FINISHED"}
    assert not scene.fresing.queue_dir, "nothing started"
    assert queue.delay_pending()
    assert scene.fresing.last_message.endswith(f"It starts with the others at {clock}")
    tip = ops_motion.FRESING_OT_queue_add.description(bpy.context, SimpleNamespace(kind="ANIMATION", start=False,
                                                                                    when="ASK"))
    assert "without starting it" in tip


def test_minus_removes_a_waiting_job_after_stop_now(scene, tmp_path):
    """B4 row 11: after Stop now, "−" on a waiting job did nothing – the status sync put it back."""
    s = scene.fresing
    queue.add_job(scene, "STILL", shot="One", quality="draft")
    queue.add_job(scene, "STILL", shot="Two", quality="draft")
    ids = [j.job_id for j in s.queue]
    _run_folder(scene, tmp_path, ids)
    assert not queue.is_running(scene)                # stopped
    s.queue_index = 1
    assert bpy.ops.fresing.queue_remove() == {"FINISHED"}
    queue.sync(scene)
    assert [j.job_id for j in s.queue] == [ids[0]], "it does not come back"
    assert ops_motion.FRESING_OT_queue_remove.__doc__, "the − has a tooltip of its own"


def test_each_row_says_quality_size_and_time_left(scene, tmp_path, monkeypatch):
    """B4 row 15 + B1 row 7: quality and size on every row; time left; what a waiting job waits behind."""
    s = scene.fresing
    w, h = queue.render.picture_size(s).width, queue.render.picture_size(s).height
    first = queue.add_job(scene, "STILL", shot="One", quality="final")
    queue.add_job(scene, "STILL", shot="Two", quality="draft")
    ids = [j.job_id for j in s.queue]
    _run_folder(scene, tmp_path, ids)
    monkeypatch.setattr(queue, "is_running", lambda sc: True)
    first = s.queue[0]
    first.status, first.progress = "RUNNING", 40.0
    first.message = "Frame 4 of 10 on CPU (4.0 s per frame, about 6 min left)"
    second = s.queue[1]
    assert queue.row_words(scene, first) == f"Final {h}p · 40 % · 6 min"
    assert queue.job_facts(scene, first) == f"Final · {w} × {h}"
    assert queue.row_words(scene, second) == f"Draft {h // 2}p · 2nd"
    assert queue.job_facts(scene, second) == f"Draft · {w // 2} × {h // 2}"
    assert queue.waiting_words(scene, second) == ("Waiting behind 1 picture – the one rendering now has about 6 min "
                                                  "left")
    late = queue.add_job(scene, "STILL", shot="Three", quality="draft")      # added after the start
    assert "next Start queue" in queue.waiting_words(scene, late)


def test_start_now_stop_and_all_scenes_say_what_they_do(scene, monkeypatch):
    """B4 row 18: Start now dropped the 22:00 plan silently; Stop after this frame showed nothing; All scenes twice
    added every scene twice."""
    s = scene.fresing
    states.save_shot(scene, "Hero")
    states.save_shot(scene, "Side")
    assert bpy.ops.fresing.queue_add(kind="ALL_SHOTS") == {"FINISHED"}
    assert bpy.ops.fresing.queue_add(kind="ALL_SHOTS") == {"FINISHED"}
    assert len(s.queue) == 2
    assert "already waiting" in s.last_message
    assert bpy.ops.fresing.queue_start_later(seconds=3600) == {"FINISHED"}
    clock = queue.delay_clock()
    tip = ops_motion.FRESING_OT_queue_start_now.description(bpy.context, None)
    assert f"the start at {clock} is dropped" in tip
    assert bpy.ops.fresing.queue_start_now() == {"FINISHED"}
    assert f"the start at {clock} is dropped" in s.last_message
    monkeypatch.setattr(queue, "is_running", lambda sc: True)
    assert bpy.ops.fresing.queue_stop() == {"FINISHED"}
    assert queue.stopping(scene)
    assert s.last_message == "Stopping after this frame…"
    queue.kill(scene)


def test_the_queue_redraws_every_window(monkeypatch):
    """B5 row 7: the Make window (a window of its own) kept "0 %" until the mouse moved."""
    tagged = []

    class Area:
        def __init__(self, name):
            self.type, self.name = "VIEW_3D", name

        def tag_redraw(self):
            tagged.append(self.name)

    wins = [SimpleNamespace(screen=SimpleNamespace(areas=[Area("main")])),
            SimpleNamespace(screen=SimpleNamespace(areas=[Area("make window")]))]
    fake = SimpleNamespace(context=SimpleNamespace(window_manager=SimpleNamespace(windows=wins),
                                                   screen=wins[0].screen))
    monkeypatch.setattr(queue, "bpy", fake)
    queue._redraw()
    assert tagged == ["main", "make window"]
