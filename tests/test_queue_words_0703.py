"""Task 0703 (0663 row 13, 0550 row 19, the owner's 0559 line): the render queue's words.

- after a restart a renderer that is gone left "RUNNING 5 %" in its status: no stale "5% done" / "50% done, Rendering
  frame 38" (it came back at every second look), a job stopped before the restart stays stopped;
- a failed row is one plain sentence, never the log's raw start-up lines ("00:00.051 color_management | Using OCIO=…");
- "Graphics card" only on a PC that has one;
- a job that has run keeps the size it was added with when Size changes (only a waiting job follows the settings);
- Render animation's line in the Make window says it started and how far it is.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import queue  # noqa: E402
from fresing_render.core import queue_store as qs  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(queue, "_RUNS", {})
    monkeypatch.setattr(queue, "_DELAY", {"when": 0.0, "project": "", "note": ""})
    path = str(tmp_path / "config" / "fresing_queue" / "queue.json")
    queue.use_store(path)
    yield path
    queue.use_store("", pc=None)


def _dead_pid() -> int:
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def _project(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    bpy.data.objects.new("Part", bpy.data.meshes.new("Part"))
    sc.fresing.out_folder = str(tmp_path / "out")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Alpha.blend"))
    queue.on_load(sc)
    return sc


def _gone_renderer(tmp_path, store, job_id, row_status="RUNNING"):
    """A renderer that rendered ``job_id`` and is gone (the app and the PC were restarted): its status still says
    RUNNING at 5 %, its log holds only Blender's start-up lines."""
    qdir = str(tmp_path / "runs" / "r1")
    os.makedirs(qdir)
    pid = _dead_pid()
    with open(os.path.join(qdir, "queue.json"), "w") as fh:
        json.dump({"jobs": [{"id": job_id, "kind": "TEST", "label": "Time test: Film"}], "store": store}, fh)
    with open(os.path.join(qdir, "status.json"), "w") as fh:
        json.dump({"pid": pid, "running": True, "jobs": {job_id: {"status": "RUNNING", "progress": 50.0,
                                                                   "message": "Rendering frame 38"}}}, fh)
    with open(os.path.join(qdir, "log.txt"), "w") as fh:
        fh.write("00:00.051 color_management | Using OCIO=/root/blender-5.2.3/datafiles/colormanagement/config.ocio\n"
                 "[Time test: Film] 50% Rendering frame 38\n")

    def change(d):
        qs.update(d, job_id, status=row_status, progress=50.0 if row_status == "RUNNING" else 0.0,
                  message="Rendering frame 38" if row_status == "RUNNING" else "Stopped")
        d["run"] = {"dir": qdir, "pid": pid}
    qs.edit(store, change)
    queue._RUNS.clear()                              # a new start of the app
    queue._ALIVE_CACHE.clear()
    return qdir


def test_no_stale_percent_after_a_restart(tmp_path, store):
    from fresing_render.blender import ui_motion
    sc = _project(tmp_path)
    job = queue.add_job(sc, "STILL", quality="draft")
    jid = job.job_id
    _gone_renderer(tmp_path, store, jid)
    for _ in range(3):                               # the panel's timer looks again and again
        queue.refresh(sc)
        row = next(j for j in sc.fresing.queue if j.job_id == jid)
        assert row.status == "FAILED" and row.progress == 0.0
        assert "done" not in ui_motion._queue_status(sc)[0]
    assert "OCIO" not in row.message and "color_management" not in row.message and " | " not in row.message
    assert row.message == ("The renderer stopped before this job was done – the app or the PC was closed, or "
                           "Blender stopped: start the queue again to render it")
    assert qs.find(qs.read(store), jid)["status"] == "FAILED"


def test_a_job_stopped_before_the_restart_stays_stopped(tmp_path, store):
    sc = _project(tmp_path)
    jid = queue.add_job(sc, "STILL", quality="draft").job_id
    _gone_renderer(tmp_path, store, jid, row_status="STOPPED")
    for _ in range(3):
        queue.refresh(sc)
        row = next(j for j in sc.fresing.queue if j.job_id == jid)
        assert row.status == "STOPPED", row.message


def test_a_failed_row_names_the_logs_real_error_only(tmp_path):
    qdir = str(tmp_path)
    with open(os.path.join(qdir, "log.txt"), "w") as fh:
        fh.write("00:00.051 color_management | Using OCIO=/x\nRead blend: /x.blend\nError: Out of memory in CUDA\n"
                 "Blender quit\n")
    assert queue.last_error(qdir) == "Error: Out of memory in CUDA"
    assert queue.died_words(qdir).endswith("(Error: Out of memory in CUDA): start the queue again to render it")
    assert queue.died_words(str(tmp_path / "none")).startswith("The renderer did not start")


class _Plan:
    def __init__(self, gpu):
        self.gpu = gpu


def test_graphics_card_only_on_a_pc_that_has_one(tmp_path, store, monkeypatch):
    from fresing_render.blender import render, render_pace
    monkeypatch.setattr(render, "LAST", {"plan": None})
    monkeypatch.setattr(render, "known_devices", lambda: None)
    assert render_pace.device_label() == "Graphics card"         # not known yet: the words of before
    qs.edit(store, lambda d: d.__setitem__("renders_on", "CPU"))  # the renderer noted it (queue_runner._note_device)
    assert render_pace.device_label() == "Processor"
    monkeypatch.setattr(render, "LAST", {"plan": _Plan(True)})   # this app's own last render comes first
    assert render_pace.device_label() == "Graphics card"
    monkeypatch.setattr(render, "LAST", {"plan": _Plan(False)})
    assert render_pace.device_label() == "Processor"


def test_the_renderer_notes_what_the_pc_renders_on(tmp_path, store, monkeypatch):
    from fresing_render import queue_runner
    from fresing_render.blender import render
    monkeypatch.setattr(render, "LAST", {"plan": _Plan(False)})
    queue_runner._note_device({"store": store}, qs, "fresing_render")
    assert qs.read(store)["renders_on"] == "CPU"
    monkeypatch.setattr(render, "LAST", {"plan": _Plan(True)})
    queue_runner._note_device({"store": store}, qs, "fresing_render")
    assert qs.read(store)["renders_on"] == "GPU"


def test_a_change_of_size_never_relabels_a_job_that_ran(tmp_path, store):
    sc = _project(tmp_path)
    job = queue.add_job(sc, "STILL", quality="final")
    jid = job.job_id
    first = queue.job_size(sc, job)
    qs.edit(store, lambda d: qs.update(d, jid, status="DONE", size=list(first)))
    queue.refresh(sc)
    sc.fresing.out_resolution = "4k" if sc.fresing.out_resolution != "4k" else "hd"
    row = next(j for j in sc.fresing.queue if j.job_id == jid)
    assert queue.job_size(sc, row) != first                     # the settings did change
    assert queue.shown_size(sc, row) == first                    # the done job keeps its size …
    assert f"{first[0]} × {first[1]}" in queue.job_facts(sc, row)
    assert "if started again" not in queue.job_facts(sc, row)
    qs.edit(store, lambda d: qs.update(d, jid, status="STOPPED"))
    queue.refresh(sc)
    row = next(j for j in sc.fresing.queue if j.job_id == jid)
    now = queue.job_size(sc, row)
    assert queue.job_facts(sc, row).endswith(f"{first[0]} × {first[1]} (if started again: {now[0]} × {now[1]})")
    wait = queue.add_job(sc, "STILL", quality="final")         # a waiting job follows the settings
    assert queue.shown_size(sc, wait) == now


def test_a_row_gets_shorter_words_rather_than_a_cut_name(tmp_path, store):
    sc = _project(tmp_path)
    job = queue.add_job(sc, "STILL", quality="draft")
    full = queue.row_words(sc, job)
    assert queue.row_words(sc, job, room=200) == full
    short = queue.row_words(sc, job, room=4)
    assert short == queue.state_words(sc, job) and len(short) < len(full)


def test_render_animation_says_it_started_and_how_far(tmp_path, store, monkeypatch):
    from fresing_render.blender import estimate, ui_video
    sc = _project(tmp_path)
    a = sc.fresing.animations.add()
    a.name = "Luff"
    monkeypatch.setattr(estimate, "active", lambda: False)
    text, _icon = ui_video.time_line(sc, a)
    assert text == "Render animation renders in the background (7 Render queue)"
    job = queue.add_job(sc, "ANIMATION", animation="Luff", quality="draft")
    text, _icon = ui_video.time_line(sc, a)
    assert text.startswith("Waiting in 7 Render queue (")
    monkeypatch.setattr(queue, "is_running", lambda scene: True)
    job.status, job.progress = "RUNNING", 23.0
    text, _icon = ui_video.time_line(sc, a)
    assert text.startswith("Rendering now: 23 %"), text
