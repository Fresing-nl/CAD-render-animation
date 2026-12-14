"""0668 H: task 0567 'when the queue is done' – what _when_done lets through.
Run: ~/venv/bin/python -m pytest -q tasks/0668/H_outputs/test_h_0567_when_done.py"""
import os
import pytest

bpy = pytest.importorskip("bpy")
from fresing_render import queue_runner  # noqa: E402
from fresing_render.core import queue_store as qs  # noqa: E402


def _store(tmp_path, change):
    store = str(tmp_path / "store" / "queue.json")
    os.makedirs(os.path.dirname(store), exist_ok=True)
    qs.edit(store, change)
    return store


def test_a_failed_job_still_shuts_down(tmp_path):
    """Guide 120-queue.md: 'never after Stop, a failed job, …'."""
    store = _store(tmp_path, lambda d: d.update(run={"pid": os.getpid()}))
    status = {"jobs": {"a": {"status": "DONE"}, "b": {"status": "FAILED", "message": "Out of memory"}}}
    what = queue_runner._when_done({"when_done": "shutdown", "store": store}, qs, status, lambda: False)
    print("failed job ->", what)
    assert what == "shutdown"          # the PC shuts down although a job failed


def test_jobs_still_waiting_for_a_later_start_do_not_keep_the_pc_on(tmp_path):
    """A single Render animation started while a delayed start waits (queue.start(only=…)) ends with
    the queue's 'Shut down' choice; the other jobs still WAIT in the PC queue (the in-app delay is
    not in the file) – the PC shuts down before 22:00."""
    def change(d):
        qs.add(d, {"id": "film", "status": "DONE", "project": "/p/a.blend"})
        qs.add(d, {"id": "night1", "status": "WAITING", "project": "/p/a.blend"})
        qs.add(d, {"id": "night2", "status": "WAITING", "project": "/p/b.blend"})
        d["run"] = {"pid": os.getpid()}
    store = _store(tmp_path, change)
    print("pending in the PC queue:", [j["id"] for j in qs.pending(qs.read(store))])
    status = {"jobs": {"film": {"status": "DONE"}}}
    what = queue_runner._when_done({"when_done": "shutdown", "store": store}, qs, status, lambda: False)
    print("jobs still waiting ->", what)
    assert qs.pending(qs.read(store)) and what == "shutdown"


def test_a_time_test_with_the_standard_shut_down(tmp_path, monkeypatch):
    """Settings standard 'Shut down' (meant for the night): a Time test or Make > Video started at day goes
    through queue.start(only=…) -> _launch writes when_done() = the standard; the runner does not look at the
    job's kind -> the PC shuts down 2 min after a 20 s Time test."""
    from fresing_render.blender import queue, render_pace
    monkeypatch.setattr(render_pace, "when_done_standard", lambda: "shutdown")
    monkeypatch.setenv("FRESING_QUEUE_STORE", str(tmp_path / "pcq" / "queue.json"))
    os.makedirs(tmp_path / "pcq", exist_ok=True)
    print("pc_mode:", queue.pc_mode(), "| when_done() for a new queue:", queue.when_done())
    store = _store(tmp_path, lambda d: d.update(run={"pid": os.getpid()}))
    q = {"when_done": queue.when_done(), "store": store,
         "jobs": [{"id": "t", "kind": "TEST", "label": "Time test"}]}
    what = queue_runner._when_done(q, qs, {"jobs": {"t": {"status": "DONE"}}}, lambda: False)
    print("time test ->", what)
    assert what == "shutdown"
