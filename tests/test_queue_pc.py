"""One render queue for the PC (task 0515, user tests V9): two projects' jobs in one list, the later start kept when
another project is opened, a moved or deleted project's job fails alone, an older project's own queue moves in once,
moving and removing other projects' jobs, an undo of Add, the first save of an unsaved project, the renderer that
waits for the start when the app closes."""

import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")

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
    queue.cancel_delay()
    sc = bpy.context.scene
    if queue.is_running(sc):
        queue.kill(sc)
    queue.use_store("", pc=None)


def project(tmp_path, name, save=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    if save:
        folder = tmp_path / name
        folder.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / f"{name}.blend"))
    return bpy.context.scene


def rows(sc):
    return [(queue.project_label(j), j.status) for j in sc.fresing.queue]


def test_two_projects_one_queue_the_start_kept_a_missing_project_fails_alone(tmp_path, store):
    a = project(tmp_path, "Alpha")
    queue.add_job(a, "STILL", quality="draft")
    copy = queue.snapshot(a)                     # what the timer does right after an Add
    assert os.path.isfile(copy) and "copies" in copy
    assert qs.read(store)["jobs"][0]["blend"] == copy
    bpy.ops.wm.save_mainfile()
    b = project(tmp_path, "Beta")
    assert rows(b) == [("Alpha", "WAITING")]                 # the other project's job is in the list
    assert not queue.is_own(b, b.fresing.queue[0]) and queue.several_projects(b) is False
    queue.add_job(b, "STILL", quality="draft")
    assert rows(b) == [("Alpha", "WAITING"), ("Beta", "WAITING")] and queue.several_projects(b)
    assert queue.job_size(b, b.fresing.queue[0]) == queue.job_size(b, b.fresing.queue[1])   # kept when added
    queue.schedule(b, 3600)
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "Alpha" / "Alpha.blend"))
    a = bpy.context.scene
    assert queue.delay_pending(), "opening another project keeps the later start"
    assert rows(a) == [("Alpha", "WAITING"), ("Beta", "WAITING")]
    queue.cancel_delay()
    os.remove(str(tmp_path / "Beta" / "Beta.blend"))         # deleted before its turn
    qdir = queue.start(bpy.context)
    assert os.path.dirname(qdir) == queue.runs_root()
    t0 = time.time()
    while queue.is_running(a) and time.time() - t0 < 400:
        time.sleep(1.0)
        queue.refresh(a)
    queue.refresh(a)
    assert rows(a) == [("Alpha", "DONE"), ("Beta", "FAILED")], [j.message for j in a.fresing.queue]
    assert "moved or deleted before its turn" in a.fresing.queue[1].message
    assert os.path.isfile(a.fresing.queue[0].output)
    stored = {j["id"]: j["status"] for j in qs.read(store)["jobs"]}
    assert sorted(stored.values()) == ["DONE", "FAILED"]   # the renderer wrote how each ended
    queue.tidy_copies()
    assert not os.path.exists(copy)                         # the copy of a job that rendered goes


def test_an_older_projects_queue_moves_in_once(tmp_path, store):
    queue.use_store(store, pc=False)                        # an app before 0.2.37x: the queue lives in the project
    sc = project(tmp_path, "Old")
    queue.add_job(sc, "STILL", quality="draft")
    queue.add_job(sc, "TEST", quality="draft", animation="x")
    for j in sc.fresing.queue:
        j.project = ""                                      # as an older app saved them
    bpy.ops.wm.save_mainfile()
    queue.use_store(store)
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "Old" / "Old.blend"))
    sc = bpy.context.scene
    assert sc.fresing.last_message == qs.moved_in_words(2)
    assert rows(sc) == [("Old", "WAITING"), ("Old", "WAITING")]
    assert all(j.project for j in sc.fresing.queue)
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "Old" / "Old.blend"))      # never twice (not saved since)
    assert len(bpy.context.scene.fresing.queue) == 2 and len(qs.read(store)["jobs"]) == 2


def test_move_and_remove_other_projects_jobs_undo_of_add(tmp_path, store):
    a = project(tmp_path, "Alpha")
    queue.add_job(a, "STILL", quality="draft")
    bpy.ops.wm.save_mainfile()
    b = project(tmp_path, "Beta")
    queue.add_job(b, "STILL", quality="draft")
    queue.add_job(b, "STILL", quality="final")
    s = b.fresing
    s.queue_index = 2
    assert bpy.ops.fresing.queue_move(step=-1) == {"FINISHED"}
    assert bpy.ops.fresing.queue_move(step=-1) == {"FINISHED"}
    assert [qs.project_name(j["project"]) for j in qs.read(store)["jobs"]] == ["Beta", "Alpha", "Beta"]
    assert s.queue_index == 0 and s.queue[0].quality == "final"
    assert bpy.ops.fresing.queue_move(step=-1) == {"CANCELLED"}
    s.queue_index = 1                                        # Alpha's job: removed from Beta
    assert bpy.ops.fresing.queue_remove() == {"FINISHED"}
    assert [qs.project_name(j["project"]) for j in qs.read(store)["jobs"]] == ["Beta", "Beta"]
    # an undo of an Add takes the job out of the PC queue too (the undo handler: push, then pull)
    gone = s.queue[1].job_id
    s.queue.remove(1)
    queue.push(b)
    queue.pull(b, force=True)
    assert gone not in {j["id"] for j in qs.read(store)["jobs"]} and len(s.queue) == 1


def test_the_first_save_takes_its_jobs_along(tmp_path, store):
    sc = project(tmp_path, "x", save=False)
    queue.add_job(sc, "STILL", quality="draft")
    assert qs.read(store)["jobs"][0]["project"].startswith(qs.UNSAVED)
    (tmp_path / "x").mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "x" / "Named.blend"))
    j = qs.read(store)["jobs"][0]
    assert qs.same_project(j["project"], str(tmp_path / "x" / "Named.blend")) and j["name"] == "Named"
    assert queue.is_own(bpy.context.scene, bpy.context.scene.fresing.queue[0])


def test_the_renderer_waits_for_the_start_when_the_app_closes(tmp_path, store):
    sc = project(tmp_path, "Alpha")
    queue.add_job(sc, "STILL", quality="draft")
    queue.snapshot(sc)
    when = time.time() + 3600
    queue.schedule(sc, 3600)
    from fresing_render.blender import ops_queue_pc
    assert ops_queue_pc.waiting_words().startswith("1 job waits for ")
    queue._EXE["background"] = False                         # as in the app
    try:
        queue.at_exit()                                      # Python ends: the start is kept
    finally:
        queue._EXE["background"] = True
    run = qs.read(store)["run"]
    assert run["pid"] and run["start_at"] == pytest.approx(when, abs=2)
    t0 = time.time()
    while time.time() - t0 < 60:
        st = queue.read_status(run["dir"])
        if st.get("jobs"):
            break
        time.sleep(0.5)
    job = next(iter(st["jobs"].values()))
    assert st["running"] and job["status"] == "WAITING" and job["message"].startswith("Waits for the start at ")
    queue.refresh(sc)
    assert queue.is_running(sc)
    queue.kill(sc)
    assert sc.fresing.queue[0].status == "STOPPED" and qs.read(store)["jobs"][0]["status"] == "STOPPED"


def test_a_change_to_a_waiting_job_of_this_project_reaches_the_pc_queue(tmp_path, store):
    """A script (or an undo) that sets a waiting row's quality after Add: the renderer gets it (found by
    ui_test_app.py on GitHub – the picture rendered at Final)."""
    a = project(tmp_path, "Alpha")
    queue.add_job(a, "STILL", quality="final")
    a.fresing.queue[-1].quality = "draft"
    queue.refresh(a)
    assert qs.read(store)["jobs"][0]["quality"] == "draft"
    qs.edit(store, lambda d: qs.update(d, d["jobs"][0]["id"], status="DONE"))
    queue.pull(a, force=True)
    a.fresing.queue[-1].quality = "final"                    # a rendered job is never changed again
    queue.refresh(a)
    assert qs.read(store)["jobs"][0]["quality"] == "draft"
