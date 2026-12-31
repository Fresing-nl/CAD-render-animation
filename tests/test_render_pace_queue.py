"""Task 0567: the render queue paces its frames with the limits each job carries (a fake renderer, a fake clock and a
fake nvidia-smi), Stop works during a rest, the status line says why it rests, the time left counts the rests, a job
of an older app renders at full speed, and the renderer's end of the queue (sleep / shut down only after the whole
queue, not after Stop; on Linux only a log line)."""

from __future__ import annotations

import json
import os
import subprocess
import time
import types

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import callouts, queue  # noqa: E402
from fresing_render.core import render_pace as RP  # noqa: E402


def _at(h, m=0, day=15):
    return time.mktime((2026, 12, day, h, m, 0, 0, 0, -1))


class FakeTime:
    def __init__(self, t0):
        self.t = t0
        self.slept = 0.0

    def clock(self):
        return self.t

    def sleep(self, s):
        self.t += s
        self.slept += s


@pytest.fixture()
def fake(monkeypatch):
    ft = FakeTime(_at(21, 55))
    monkeypatch.setitem(queue.PACE_IO, "clock", ft.clock)
    monkeypatch.setitem(queue.PACE_IO, "sleep", ft.sleep)
    monkeypatch.setitem(queue.PACE_IO, "gpu", lambda: None)
    anim = types.SimpleNamespace(video="PNG", fin_logo="NONE", fin_title_on=False, fin_end_on=False, fin_captions=False)
    frames = {"n": 0, "each": 12.0}

    def setup(scene, job, progress):
        return {"anim": anim, "frames": 40, "device": "GPU", "size": types.SimpleNamespace(width=4, height=4),
                "name": "film", "quality": "draft"}

    def render_frame(scene, setup_, f, final, say=None):
        ft.t += frames["each"]
        frames["n"] += 1
        open(final, "wb").close()
        return frames["each"], 0.0

    # This fake PNG renderer runs without the add-on registered, so it has no labels or weld symbols.
    monkeypatch.setattr(callouts, "any_labels", lambda scene: False)
    monkeypatch.setattr(queue, "_setup_animation", setup)
    monkeypatch.setattr(queue, "_render_frame", render_frame)
    monkeypatch.setattr(queue, "keep_frames", lambda *a, **k: None)
    monkeypatch.setattr(queue, "fingerprint", lambda *a, **k: "x")
    return ft, frames


def _job(tmp_path, pace):
    job = {"id": "j1", "kind": "ANIMATION", "out_dir": str(tmp_path), "piece": []}
    if pace is not None:
        job["pace"] = pace
    return job


def test_a_film_rests_after_each_frame_and_switches_at_the_quiet_hours(fake, tmp_path):
    ft, frames = fake
    pace = RP.job_value({"load": 100, "quiet_on": True, "quiet_load": 50, "quiet_max_temp": 0})
    said = []
    t0 = ft.t
    queue.render_animation(bpy.context.scene, _job(tmp_path, pace), lambda pct, msg: said.append(msg), lambda: False)
    assert frames["n"] == 40
    busy = 40 * 12.0
    # 21:55 → 22:00 at full speed (25 frames of 12 s), then a rest as long as each frame
    wall = ft.t - t0
    expected = RP.wall_seconds(busy, 0, t0, pace)
    assert wall == pytest.approx(expected, abs=12.0 + 1e-6)         # no rest after the last frame
    assert any("resting – quiet hours, 50 %" in m for m in said)
    assert not any("resting" in m for m in said[:20])                 # before 22:00 no rests
    assert said[-1].startswith("Frame 40 of 40")


def test_the_time_left_counts_the_rests(fake, tmp_path):
    ft, frames = fake
    ft.t = _at(12)
    said = []
    queue.render_animation(bpy.context.scene, _job(tmp_path, RP.job_value({"load": 50})),
                           lambda pct, msg: said.append(msg), lambda: False)
    first = next(m for m in said if m.startswith("Frame 1 of 40"))
    # 39 frames left of 12 s at 50 %: about 16 min (7.8 min of rendering)
    assert "about 16 min left" in first, first


def test_stop_during_a_rest_ends_at_once(fake, tmp_path):
    ft, frames = fake
    ft.t = _at(12)
    stop = {"at": None}

    def should_stop():
        if frames["n"] >= 3 and stop["at"] is None:
            stop["at"] = ft.t
        return frames["n"] >= 3

    with pytest.raises(queue.Stopped):
        queue.render_animation(bpy.context.scene, _job(tmp_path, RP.job_value({"load": 40})), lambda *a: None,
                               should_stop)
    assert frames["n"] == 3 and ft.t - stop["at"] <= 1.0


def test_a_job_of_an_older_app_renders_at_full_speed(fake, tmp_path):
    ft, frames = fake
    t0 = ft.t
    queue.render_animation(bpy.context.scene, _job(tmp_path, None), lambda *a: None, lambda: False)
    assert ft.slept == 0 and ft.t - t0 == pytest.approx(40 * 12.0)
    assert queue.pacer_for({"pace": RP.job_value({})}, None, None) is None


def test_the_temperature_wait_before_a_frame(fake, tmp_path, monkeypatch):
    ft, frames = fake
    ft.t = _at(12)
    temps = iter([84.0, 83.0, 80.0, 76.0])
    monkeypatch.setitem(queue.PACE_IO, "gpu", lambda: {"temp": next(temps, 60.0)})
    said = []
    queue.render_animation(bpy.context.scene, _job(tmp_path, RP.job_value({"max_temp": 80})),
                           lambda pct, msg: said.append(msg), lambda: False)
    assert ft.slept == pytest.approx(30.0)                            # 84 → 76 °C: three reads 10 s apart
    assert any("waiting for the card to cool: 84 °C" in m for m in said)


def _runner(tmp_path, when, stop=False, store=None):
    qdir = str(tmp_path / "q")
    os.makedirs(qdir)
    blend = str(tmp_path / "p.blend")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    q = {"blend": blend, "when_done": when, "apps_dir": str(tmp_path / RP.OPEN_APPS),   # task 0703: no window open
         "jobs": [{"id": "a", "kind": "STILL", "shot": "X", "animation": "", "camera": "", "quality": "draft",
                   "label": "Image: X", "out_dir": str(tmp_path)}]}
    if store:
        q["store"] = store
    with open(os.path.join(qdir, "queue.json"), "w") as fh:
        json.dump(q, fh)
    open(os.path.join(qdir, "skip_a"), "w").close()               # nothing to render: the queue ends at once
    if stop:
        open(os.path.join(qdir, "stop"), "w").close()
    env = dict(os.environ, PYTHONPATH=os.path.dirname(queue.PACKAGE_DIR))
    res = subprocess.run(queue.runner_command(qdir), env=env, cwd=qdir, timeout=120, capture_output=True, text=True)
    log = open(os.path.join(qdir, "log.txt")).read() if os.path.exists(os.path.join(qdir, "log.txt")) else ""
    return queue.read_status(qdir), res.stdout + log


def test_when_the_queue_is_done_on_linux_only_a_log_line(tmp_path):
    st, out = _runner(tmp_path, "shutdown")
    assert st["ending"]["what"] == "shutdown" and st["ending"]["over"] is True
    assert st["ending"]["result"] == "would shutdown"
    assert "nothing happens here" in out


def test_stop_keeps_the_pc_on(tmp_path):
    st, out = _runner(tmp_path, "sleep", stop=True)
    assert "ending" not in st and "it was stopped" in out


def test_the_pc_queue_choice_wins_and_is_used_up(tmp_path):
    from fresing_render.core import queue_store as qs
    store = str(tmp_path / "store" / "queue.json")
    os.makedirs(os.path.dirname(store))
    qs.edit(store, lambda d: d.update(when_done="nothing"))
    st, out = _runner(tmp_path, "shutdown", store=store)
    assert "ending" not in st
    qs.edit(store, lambda d: d.update(when_done="sleep"))
    st, out = _runner(tmp_path / "b", "nothing", store=store)
    assert st["ending"]["result"] == "would sleep"
    assert "when_done" not in qs.read(store)


def test_a_new_render_during_the_warning_keeps_the_pc_on():
    """The reviewer's case: the queue ends, its 2-minute warning runs, and a new queue starts meanwhile (the store
    names another renderer, or one is being started): the old renderer's warning ends, nothing sleeps or shuts down."""
    from fresing_render import queue_runner
    from fresing_render.core import queue_store as qs
    me = os.getpid()
    assert not queue_runner._another_run(qs, {"run": {"pid": me}})
    assert not queue_runner._another_run(qs, {})
    assert queue_runner._another_run(qs, {"run": {"pid": me + 1}})
    assert queue_runner._another_run(qs, {"run": {"pid": me}, "starting": {"time": time.time()}})
    assert not queue_runner._another_run(qs, {"run": {"pid": me}, "starting": {"time": time.time() - 3600}})
