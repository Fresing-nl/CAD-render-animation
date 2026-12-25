"""Task 0852g: Stop now stops only the job that renders, Start queue leaves stopped and failed jobs out until Render
again, a film's first picture says how far it is, a Time test gives a rough time first, waiting films say how long they
take and the queue when it is ready, a lesson's renders leave the queue when the app closes."""

import json
import os
import re
import sys
import time

import pytest
import queue_wait

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")

import fresing_render  # noqa: E402
from fresing_render.blender import animation, estimate, lesson, queue  # noqa: E402
from fresing_render.core import estimate as E, queue_store as qs, queue_words as qw  # noqa: E402

NOW = 1_800_000_000.0


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def store(tmp_path, monkeypatch):
    for name in ("_RUNS", "_RUN_IDS", "_GUESS", "_EXPECT", "_EXPECT_SENT", "_PASSED"):
        monkeypatch.setattr(queue, name, {})
    monkeypatch.setattr(queue, "_ADDED", [])
    monkeypatch.setattr(queue, "_DELAY", {"when": 0.0, "project": "", "note": ""})
    estimate.forget()
    path = str(tmp_path / "config" / "fresing_queue" / "queue.json")
    queue.use_store(path)
    yield path
    queue.cancel_delay()
    sc = bpy.context.scene
    if queue.is_running(sc):
        queue.kill(sc)
    queue.use_store("", pc=None)
    estimate.forget()


def project(tmp_path, name="Alpha", film=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    sc.fresing.use_gpu = False
    sc.fresing.out_folder = str(tmp_path / "out")
    if film:
        assert bpy.ops.fresing.camera_add() == {"FINISHED"}
        assert bpy.ops.fresing.anim_add() == {"FINISHED"}
        a = film_of(sc)
        b = a.blocks.add()
        b.kind, b.start, b.duration = "CAMERA", 0.0, 2.0
        a.fps, a.out_resolution, a.quality, a.video = "24", "preview", "draft", "MP4"
    (tmp_path / name).mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / name / f"{name}.blend"))
    return bpy.context.scene


def film_of(sc):
    return sc.fresing.animations[sc.fresing.animations_index]


def states(sc, store):
    """The list's states, after checking the PC's file says the same."""
    out = [j.status for j in sc.fresing.queue]
    assert [j["status"] for j in qs.read(store)["jobs"]] == out
    return out


def fake_run(tmp_path, sc, store, jobs, alive, monkeypatch, start_at=0.0):
    """A renderer that says ``jobs`` = [(status, message)], one per row; ``alive`` = [True] (its Stop ends it)."""
    qdir = str(tmp_path / "run")
    os.makedirs(qdir, exist_ok=True)
    rows = list(sc.fresing.queue)
    with open(os.path.join(qdir, "queue.json"), "w", encoding="utf-8") as fh:
        json.dump({"jobs": [{"id": j.job_id} for j in rows], "start_at": start_at}, fh)
    with open(os.path.join(qdir, "log.txt"), "w", encoding="utf-8") as fh:
        fh.write("Fresing\n")
    say_status(qdir, rows, jobs)
    qs.edit(store, lambda d: d.update(run={"pid": 4242, "dir": qdir, "project": "", "label": ""}))
    monkeypatch.setattr(queue, "_pid_alive", lambda pid, qdir="": pid == 4242 and alive[0])
    monkeypatch.setattr(queue, "_kill_pid", lambda pid: alive.__setitem__(0, False))
    return qdir


def say_status(qdir, rows, jobs):
    with open(os.path.join(qdir, "status.json"), "w", encoding="utf-8") as fh:
        json.dump({"pid": 4242, "running": True, "started": time.time(), "jobs": {
            j.job_id: {"status": st, "progress": 30.0 if st == "RUNNING" else 0.0, "message": msg, "output": ""}
            for j, (st, msg) in zip(rows, jobs)}}, fh)


# --------------------------------------------------------------------------- Stop now, Start queue, Render again

def test_stop_now_stops_only_the_job_that_renders(tmp_path, store, monkeypatch):
    sc = project(tmp_path)
    for q in ("draft", "standard", "final"):
        queue.add_job(sc, "STILL", quality=q)
    alive = [True]
    fake_run(tmp_path, sc, store, [("RUNNING", "Rendering"), ("WAITING", "Waiting"), ("WAITING", "Waiting")], alive,
             monkeypatch)
    queue.refresh(sc)
    assert sc.fresing.queue[0].status == "RUNNING"
    queue.kill(sc)
    assert states(sc, store) == ["STOPPED", "WAITING", "WAITING"]
    assert sc.fresing.queue[0].message == "Stopped – Render again renders it"
    for _ in range(2):                                   # looked at again: they stay so
        queue._PULLED["stamp"] = None
        queue.refresh(sc)
        assert states(sc, store) == ["STOPPED", "WAITING", "WAITING"]
    assert [j["id"] for j in qs.pending(qs.read(store))] == [j.job_id for j in sc.fresing.queue][1:]
    assert queue.left_out_words(sc) == "1 stopped job is left out: Render again on a row renders it"
    assert qs.read(store)["jobs"][0]["status"] in qs.PENDING, "its copy of the project is kept"


def test_stop_before_the_first_job_said_running(tmp_path, store, monkeypatch):
    """Blender still starts: the first job is the one he stops; while it waits for its time, none is."""
    sc = project(tmp_path)
    for q in ("draft", "final"):
        queue.add_job(sc, "STILL", quality=q)
    fake_run(tmp_path, sc, store, [("WAITING", "Waiting")] * 2, [True], monkeypatch)
    queue.kill(sc)
    assert states(sc, store) == ["STOPPED", "WAITING"]
    assert queue.again(sc, sc.fresing.queue[0].job_id)
    monkeypatch.setattr(queue, "_RUNS", {})
    fake_run(tmp_path, sc, store, [("WAITING", "Waits for the start at 22:00")] * 2, [True], monkeypatch,
             start_at=time.time() + 3600)
    queue.kill(sc)
    assert states(sc, store) == ["WAITING", "WAITING"]


def test_start_leaves_stopped_and_failed_out(tmp_path, store):
    sc = project(tmp_path)
    for q in ("draft", "standard", "final"):
        queue.add_job(sc, "STILL", quality=q)
    for j, st in zip(sc.fresing.queue, ("STOPPED", "STOPPED", "FAILED")):
        j.status = st
        queue.store_set(j.job_id, status=st)
    assert queue.left_out(sc) == (2, 1)
    with pytest.raises(RuntimeError, match="2 stopped jobs and 1 failed job are left out"):
        queue.start(bpy.context)
    with pytest.raises(RuntimeError, match="Render again"):
        queue.schedule(sc, 600)


def test_render_again_waits_once_more(tmp_path, store, monkeypatch):
    sc = project(tmp_path)
    for q in ("draft", "final"):
        queue.add_job(sc, "STILL", quality=q)
    first, second = (j.job_id for j in sc.fresing.queue)
    alive = [True]
    qdir = fake_run(tmp_path, sc, store, [("FAILED", "no"), ("RUNNING", "Rendering")], alive, monkeypatch)
    queue.refresh(sc)
    assert sc.fresing.queue[0].status == "FAILED"
    queue.store_set(first, status="FAILED")
    assert not queue.again(sc, second), "one that renders is not taken back"
    started = []
    monkeypatch.setattr(queue, "start", lambda context, only=None: started.append(only))
    assert bpy.ops.fresing.queue_again(job_id=first) == {"FINISHED"}
    assert not started and "next Start queue" in sc.fresing.last_message
    queue.refresh(sc)                                    # that renderer still says FAILED: it counts no more
    assert sc.fresing.queue[0].status == "WAITING" and qs.read(store)["jobs"][0]["status"] == "WAITING"
    assert not queue.in_run(sc, sc.fresing.queue[0]) and queue.in_run(sc, sc.fresing.queue[1])
    # nothing renders: only this one starts, the others wait
    say_status(qdir, list(sc.fresing.queue), [("FAILED", "no"), ("STOPPED", "")])
    alive[0] = False
    queue.store_set(second, status="STOPPED")
    queue.pull(sc, force=True)
    assert bpy.ops.fresing.queue_again(job_id=second) == {"FINISHED"}
    assert started == [{second}]
    assert [j.status for j in sc.fresing.queue] == ["WAITING", "WAITING"]


def test_a_renderer_that_died_leaves_the_rest_waiting(tmp_path, store, monkeypatch):
    sc = project(tmp_path)
    for q in ("draft", "final"):
        queue.add_job(sc, "STILL", quality=q)
    fake_run(tmp_path, sc, store, [("RUNNING", "Rendering"), ("WAITING", "Waiting")], [False], monkeypatch)
    queue.refresh(sc)
    assert [j.status for j in sc.fresing.queue] == ["FAILED", "WAITING"]
    assert "Render again renders it" in sc.fresing.queue[0].message


def test_stop_now_and_start_again_for_real(tmp_path, store):
    """The renderer itself: Stop now in the first of two pictures, Start queue renders only the second."""
    sc = project(tmp_path, film=True)
    a = film_of(sc)
    queue.add_job(sc, "ANIMATION", animation=a.name, quality="draft")
    queue.add_job(sc, "STILL", quality="draft")
    sc.fresing.queue[1].quality = "draft"
    sc.fresing.out_resolution = "preview"
    bpy.ops.wm.save_mainfile()
    queue_wait.start(queue, bpy.context)
    film, still = sc.fresing.queue[0].job_id, sc.fresing.queue[1].job_id
    t0, seen = time.monotonic(), []
    while time.monotonic() - t0 < 240:
        queue.refresh(sc)
        j = sc.fresing.queue[0]
        seen.append((j.progress, j.message))
        if j.message.startswith("Rendering picture") and "%" in j.message or j.progress > 0:
            break
        time.sleep(0.1)
    n = queue._frames_of(sc, sc.fresing.queue[0])
    assert re.match(rf"Rendering picture 1 of {n}, \d+ %$", seen[-1][1]), seen[-3:]
    assert re.match(r"picture 1 · \d+ %$", queue.state_words(sc, sc.fresing.queue[0]))
    queue.kill(sc)
    assert states(sc, store) == ["STOPPED", "WAITING"]
    queue_wait.start(queue, bpy.context)
    assert queue_wait.until_done(queue, sc, each=lambda: queue.refresh(sc)), queue.log_tail(sc)
    queue.refresh(sc)
    assert {j.job_id: j.status for j in sc.fresing.queue} == {film: "STOPPED", still: "DONE"}, queue.log_tail(sc)


# --------------------------------------------------------------------------- the first picture

def test_the_first_picture_says_how_far_it_is(tmp_path, store):
    said = []
    with queue._Watch(said.append) as w:
        assert w.stats in bpy.app.handlers.render_stats
        for line in ("Fra:1 Mem:80M | Scene | Initializing",
                     "Fra:1 Mem:80M | Time:00:01.00 | Remaining:00:03.00 | Mem:9M | Scene | Sample 12/128",
                     "Fra:1 Mem:80M | Time:00:01.10 | Remaining:00:03.00 | Mem:9M | Scene | Sample 16/128"):
            w.stats(line)
    assert said[0] is None and len(said) == 2 and said[1] == pytest.approx(12 / 128), "at most once a second"
    assert w.stats not in bpy.app.handlers.render_stats


def test_picture_words():
    assert qw.picture_line(1, 240, None) == "Rendering picture 1 of 240 – reading the model"
    assert qw.picture_line(1, 240, 0.4) == "Rendering picture 1 of 240, 40 %"
    assert qw.picture_state(qw.OPENING, 0) == "starting"
    assert qw.picture_state(qw.picture_line(1, 240, None), 0) == "picture 1"
    assert qw.row_state("RUNNING", 0, None, message=qw.picture_line(1, 240, 0.4)) == "picture 1 · 40 %"
    assert qw.row_state("RUNNING", 23, 360, message="Frame 55 of 240").startswith("23 %")


# --------------------------------------------------------------------------- the Time test, the times

def test_the_time_test_says_a_rough_time_first(tmp_path, store, monkeypatch):
    """For real: the tiny picture is done before the first of the two whole ones begins."""
    sc = project(tmp_path, film=True)
    a = film_of(sc)
    job = queue.add_job(sc, "TEST", animation=a.name, quality="draft")
    plain = {"id": job.job_id, "kind": "TEST", "shot": "", "camera": "", "animation": a.name, "quality": "draft",
             "out_dir": str(tmp_path / "out"), "label": job.label, "watermark": False, "piece": [0, 0]}
    os.makedirs(plain["out_dir"], exist_ok=True)
    said = []
    _path, msg = queue.time_test(sc, plain, lambda p, m: said.append((p, m)), lambda: False)
    texts = [m for _p, m in said]
    rough = next(i for i, m in enumerate(texts) if m.startswith("Rough: about "))
    whole = next(i for i, m in enumerate(texts) if "frame 1" in m.lower() or "picture 1" in m.lower())
    assert rough <= whole, texts
    assert E.rough_of_test(texts[-1]) or any(E.rough_of_test(m) for m in texts[rough:]), "it stays beside the line"
    assert "s per frame" in msg and "Rough" not in msg, "the exact one"


def test_a_rough_time_reads_as_rough():
    text = E.rough_words(1020, 126)
    assert text == "Rough: about 17 min for 126 frames"
    assert E.test_progress(5, 180, text + " – picture 1 of 2") \
        == "rough: about 17 min for the video. Exact time: frame 1 of 2 – 3 min left"
    assert E.test_progress(5, 180) == "frame 1 of 2 – 3 min left"


def _tested(sc, per=10.0):
    """A finished Time test of the film: ``per`` seconds a frame."""
    a = film_of(sc)
    t = queue.add_job(sc, "TEST", animation=a.name, quality="draft")
    w, h = queue.job_size(sc, t)
    msg = f"{per:.1f} s per frame on CPU: about 8 min for 49 frames at {w}x{h}"
    t.status, t.message = "DONE", msg
    queue.store_set(t.job_id, status="DONE", message=msg)
    return a


def test_a_waiting_film_says_its_time_and_the_queue_when_it_is_ready(tmp_path, store):
    sc = project(tmp_path, film=True)
    a = film_of(sc)
    queue.add_job(sc, "ANIMATION", animation=a.name, quality="draft")
    film = sc.fresing.queue[0].job_id
    row = lambda: next(j for j in sc.fresing.queue if j.job_id == film)  # noqa: E731
    assert queue.expected(sc, row()) is None and queue.ready_words(sc) == ""
    assert "Time test" in queue.expected_words(sc, row())
    _tested(sc)
    queue._EXPECT.clear()
    n = queue._frames_of(sc, row())
    assert queue.expected(sc, row()) == pytest.approx(E.START + 10.0 * n)
    took = queue.expected_paced(sc, row())
    assert E.short(took) in queue.row_words(sc, row()) and queue.expected_words(sc, row()).startswith("Takes about")
    want = time.strftime("%H:%M", time.localtime(time.time() + took))
    if time.localtime().tm_sec < 55:
        assert queue.ready_words(sc) == f"Ready about {want} if started now"
    queue.add_job(sc, "STILL", quality="final")              # nobody knows its time yet
    assert "without 1 job whose time is not known" in queue.ready_words(sc)
    # another project's list shows the time too: its own project wrote it down
    queue.store_expected(sc)
    assert next(j for j in qs.read(store)["jobs"] if j["id"] == film)["expect"]["s"] == round(E.START + 10.0 * n)
    other = project(tmp_path, "Beta")
    queue._EXPECT.clear()
    queue.pull(other, force=True)
    theirs = next(j for j in other.fresing.queue if j.job_id == film)
    assert not queue.is_own(other, theirs) and queue.expected(other, theirs) == round(E.START + 10.0 * n)
    assert E.short(queue.expected_paced(other, theirs)) in queue.row_words(other, theirs)


def test_a_changed_film_has_no_old_time(tmp_path, store):
    sc = project(tmp_path, film=True)
    a = _tested(sc)
    queue.add_job(sc, "ANIMATION", animation=a.name, quality="draft")
    film = sc.fresing.queue[-1]
    assert queue.expected(sc, film)
    a[animation.TEST_OLD] = queue.last_time_test(sc, a.name).job_id      # what a changed step does
    queue._EXPECT.clear()
    assert queue.expected(sc, film) is None


def test_ready_words():
    clock = time.strftime("%H:%M", time.localtime(NOW + 3600))
    assert qw.ready_words(NOW, 3600) == f"Ready about {clock}"
    assert qw.ready_words(NOW, 3600, 2, False) \
        == f"Ready about {clock} if started now, without 2 jobs whose time is not known"
    assert " on " in qw.ready_words(NOW, 30 * 3600)
    assert qw.left_out_words(2, 0) == "2 stopped jobs are left out" and qw.left_out_words(0, 0) == ""


# --------------------------------------------------------------------------- a lesson's renders

def test_closing_the_app_in_a_lesson_takes_its_renders_out(tmp_path, store, monkeypatch):
    sc = project(tmp_path)
    queue.add_job(sc, "STILL", quality="draft")              # his own, before the lesson
    mine = sc.fresing.queue[0].job_id
    monkeypatch.setitem(lesson._S, "jobs_before", {mine})
    monkeypatch.setitem(lesson._S, "job_ids", None)
    queue.add_job(sc, "STILL", quality="final")              # the lesson's queue step
    assert len(qs.read(store)["jobs"]) == 2
    assert sys.modules["fresing_render.blender.lesson"] is lesson
    queue.at_exit()
    assert [j["id"] for j in qs.read(store)["jobs"]] == [mine]
    monkeypatch.setitem(lesson._S, "jobs_before", None)
    assert queue.lesson_jobs_out() == 0 and len(qs.read(store)["jobs"]) == 1, "no lesson: nothing goes"
