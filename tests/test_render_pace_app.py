"""Task 0567, the app's side: the standard in its own file (kept over a restart, nothing in the project), the Settings
section's values, a new queue job carries the standard or the question's row, a waiting job's value changed, a job of
an older app at full speed, when the queue is done (the queue's own choice, used once), the question's rows and the
expected time with the rests, the panel's words."""

from __future__ import annotations

import json
import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")

import fresing_render  # noqa: E402
from fresing_render.blender import estimate, queue, render_pace  # noqa: E402
from fresing_render.core import queue_store as qs  # noqa: E402
from fresing_render.core import render_pace as RP  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def pace_file(tmp_path, monkeypatch):
    path = str(tmp_path / "config" / "fresing_render_pace.json")
    monkeypatch.setenv(render_pace.STORE_ENV, path)
    return path


@pytest.fixture()
def store(tmp_path, monkeypatch, pace_file):
    monkeypatch.setattr(queue, "_RUNS", {})
    monkeypatch.setattr(queue, "_DELAY", {"when": 0.0, "project": "", "note": ""})
    path = str(tmp_path / "config" / "fresing_queue" / "queue.json")
    queue.use_store(path)
    yield path
    queue.use_store("", pc=None)


def _project():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def test_the_standard_lives_in_its_own_file(pace_file):
    assert render_pace.standard() == RP.DEFAULT_STANDARD               # nothing set: full speed, nothing at the end
    v = bpy.context.window_manager.fresing_render_pace
    v.quiet_on = True
    v.quiet_start_h, v.quiet_start_m, v.quiet_end_h = 22, 30, 7
    v.quiet_load = 60
    v.quiet_temp_on = True
    v.quiet_max_temp = 75
    v.when_done = "shutdown"
    saved = json.load(open(pace_file, encoding="utf-8"))
    assert saved["quiet_on"] is True and saved["quiet_start"] == "22:30" and saved["quiet_max_temp"] == 75
    assert saved["when_done"] == "shutdown"
    render_pace._CACHE.update(path="", value=None)                       # a restart reads the file again
    assert render_pace.standard()["quiet_load"] == 60
    assert v.quiet_on and v.quiet_end_h == 7 and v.when_done == "shutdown"
    v.temp_on = False                                                   # off = 0 in the file
    assert render_pace.standard()["max_temp"] == 0
    assert bpy.ops.fresing.render_pace_reset() == {"FINISHED"}
    assert render_pace.standard() == RP.DEFAULT_STANDARD


def test_question_rows_and_the_choice_of_a_render_that_starts(pace_file):
    render_pace.set_standard(load=70, quiet_on=True, quiet_load=50)
    rows = render_pace.question_rows("VIDEO")
    assert [r[0] for r in rows] == ["STANDARD", "FULL", "QUIET"]
    assert rows[0][1] == "70 % · quiet 22:00–07:00" and rows[2][1] == "50 % · 70 °C"
    assert render_pace.question_rows("PICTURE") == []                  # one frame: no rests
    assert render_pace.question_rows("QUEUE")[0][1] == "as each job is set"
    assert render_pace.for_new_job()["load"] == 70
    with render_pace.chosen("FULL"):
        assert RP.is_full(render_pace.for_new_job())
    with render_pace.chosen("QUIET"):
        assert render_pace.for_new_job()["load"] == 50 and not render_pace.for_new_job()["quiet_on"]
    assert render_pace.chosen_key() is None
    # a full standard offers only Full speed and Quiet
    render_pace.save(dict(RP.DEFAULT_STANDARD))
    assert [r[0] for r in render_pace.question_rows("VIDEO")] == ["STANDARD", "QUIET"]
    # the time with the rests: 1 h of rendering at 50 % (from a time outside any quiet hours)
    assert render_pace.paced(3600.0, RP.job_value({"load": 50}), start=time.time()) == pytest.approx(7200, rel=1e-3)
    assert render_pace.paced(3600.0, None) == 3600.0


def test_queue_jobs_keep_their_value(store, pace_file):
    sc = _project()
    render_pace.set_standard(quiet_on=True, quiet_load=60, quiet_max_temp=75, load=90)
    a = queue.add_job(sc, "STILL", quality="draft")
    with render_pace.chosen("FULL"):
        b = queue.add_job(sc, "STILL", quality="draft")
    data = qs.read(store)
    pa, pb = (qs.find(data, j.job_id)["pace"] for j in (a, b))
    assert pa["load"] == 90 and pa["quiet_on"] and pa["quiet_max_temp"] == 75
    assert RP.is_full(pb) and "when_done" not in pa                     # the end is the queue's, not a job's
    render_pace.set_standard(load=40)                                    # a job keeps what it was given
    assert queue.job_pace(sc.fresing.queue[0])["load"] == 90
    # the panel: the row's few words, the box's line
    assert queue.row_words(sc, sc.fresing.queue[0]).endswith(" · 90 % · quiet")
    assert not queue.row_words(sc, sc.fresing.queue[1]).endswith("quiet")
    # Change on a waiting job (the panel's menu)
    sc.fresing.queue_index = 1
    assert bpy.ops.fresing.queue_pace(key="QUIET") == {"FINISHED"}
    assert qs.find(qs.read(store), b.job_id)["pace"]["load"] == 60
    # the renderer gets each job's value
    jobs = [{k: j.get(k, "") if k != "pace" else j.get("pace") for k in queue._RUN_KEYS}
            for j in qs.pending(qs.read(store))]
    assert [j["pace"]["load"] for j in jobs] == [90, 60]
    # a job of an older app (no value): full speed, said in its box
    def old(d):
        d["jobs"][0].pop("pace")
    qs.edit(store, old)
    queue._PACES.clear()
    queue._PULLED["stamp"] = None
    assert queue.job_pace(sc.fresing.queue[0]) is None
    assert RP.short(queue.job_pace(sc.fresing.queue[0])) == "Full speed"


def test_when_the_queue_is_done(store, pace_file):
    sc = _project()
    queue.add_job(sc, "STILL", quality="draft")
    v = bpy.context.window_manager.fresing_render_pace
    assert v.queue_when_done == "nothing"
    render_pace.set_standard(when_done="sleep")
    assert queue.when_done() == "sleep" and v.queue_when_done == "sleep"   # the standard until the queue says
    v.queue_when_done = "shutdown"
    assert qs.read(store)["when_done"] == "shutdown" and queue.when_done() == "shutdown"
    assert render_pace.standard()["when_done"] == "sleep"               # the standard stays
    # the renderer's countdown: the panel shows it and Cancel ends it
    qdir = os.path.join(os.path.dirname(store), "runs", "r1")
    os.makedirs(qdir)
    with open(os.path.join(qdir, "status.json"), "w") as fh:
        json.dump({"running": False, "jobs": {}, "ending": {"what": "shutdown", "at": time.time() + 100}}, fh)
    qs.edit(store, lambda d: d.update(run={"dir": qdir, "pid": 1}))
    queue._ENDING.clear()
    assert queue.ending(sc)["what"] == "shutdown"
    assert bpy.ops.fresing.queue_end_cancel() == {"FINISHED"}
    assert os.path.exists(os.path.join(qdir, queue.CANCEL_END))
    assert queue.when_done() == "nothing"


def test_the_queue_estimate_counts_each_jobs_rests(store, pace_file, monkeypatch):
    sc = _project()
    a = sc.fresing.animations.add() if hasattr(sc.fresing, "animations") else None
    if a is None:
        pytest.skip("no animations")
    a.name = "Film"
    with render_pace.chosen("FULL"):
        queue.add_job(sc, "ANIMATION", animation="Film")
    monkeypatch.setattr(estimate, "video_seconds", lambda *a, **k: 3600.0 + 15.0)
    monkeypatch.setattr(queue, "job_size", lambda *a, **k: (100, 100))
    full = estimate.queue_seconds(sc)
    assert full == pytest.approx(3615.0)
    half = estimate.queue_seconds(sc, RP.job_value({"load": 50}))
    assert half == pytest.approx(7215.0, rel=1e-3)
    make = estimate.Make("QUEUE", "fresing.queue_start")
    assert estimate.paced(sc, make, full, "QUIET") == pytest.approx(3600 * 100 / 60 + 15, rel=1e-3)
