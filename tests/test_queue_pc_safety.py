"""The PC's one render queue made safe (task 0551a, review 0551 "0515" #1–8, "0514" #4, 0552 F7): two unsaved projects
keep their own jobs, jobs follow Save As, an undo never brings back a job another window removed, only one app starts
the renderer, the Client view touches only its own project's jobs, the later start is kept while a render still runs,
the renderer's copy has no thumbnail, and the memory is said before a renderer starts."""

import os
import subprocess
import sys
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
    from fresing_render.blender import lock
    lock.ON[0] = False
    sc = bpy.context.scene
    for run in list(queue._RUNS.values()):
        if run["pid"]:
            queue._kill_pid(run["pid"])
    if queue.is_running(sc):
        queue.kill(sc)
    queue.use_store("", pc=None)


def new_project(tmp_path, name, save=True, model=False):
    """File > New (or a saved project): something in it to tell the projects apart."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    if model:
        assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    else:
        bpy.data.objects.new(name, bpy.data.meshes.new(name))
    sc.fresing.out_folder = str(tmp_path / f"out_{name}")
    if save:
        folder = tmp_path / name
        folder.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / f"{name}.blend"))
    queue.on_load(bpy.context.scene)                 # load_post (the handler runs it in the app)
    return bpy.context.scene


def ids(path):
    return [j["id"] for j in qs.read(path)["jobs"]]


def test_two_unsaved_projects_keep_their_own_jobs(tmp_path, store):
    """Review 0551, 0515 #1 (``test_unsaved.py``): every unsaved project of a session was '<unsaved <session>>' – the
    second one listed the first one's job as its own and pointed it at its own copy (a picture of the wrong model)."""
    a = new_project(tmp_path, "ModelA", save=False)
    ja = queue.add_job(a, "STILL", quality="draft").job_id
    copy_a = queue.snapshot(a)
    assert copy_a and os.path.isfile(copy_a)
    b = new_project(tmp_path, "ModelB", save=False)
    assert not queue.is_own(b, b.fresing.queue[0]), "project A's job is B's own"
    jb = queue.add_job(b, "STILL", quality="draft").job_id
    copy_b = queue.snapshot(b)
    d = qs.read(store)
    assert qs.find(d, ja)["blend"] == copy_a and qs.find(d, jb)["blend"] == copy_b and copy_a != copy_b
    assert qs.find(d, ja)["project"] != qs.find(d, jb)["project"]
    assert queue.several_projects(b)


def test_save_as_takes_the_jobs_along(tmp_path, store):
    """Review 0551, 0515 #4 (``test_saveas.py``): after Save As the jobs stayed with the old file."""
    sc = new_project(tmp_path, "Crane")
    job = queue.add_job(sc, "STILL", quality="draft")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Crane v2.blend"))       # File > Save As
    sc = bpy.context.scene
    j = qs.find(qs.read(store), job.job_id)
    assert qs.same_project(j["project"], str(tmp_path / "Crane v2.blend")) and j["name"] == "Crane v2"
    assert queue.is_own(sc, sc.fresing.queue[0])
    # a copy saved by the queue itself (save as copy) changes nothing
    queue.snapshot(sc)
    assert qs.same_project(qs.find(qs.read(store), job.job_id)["project"], str(tmp_path / "Crane v2.blend"))


def test_an_undo_never_brings_back_a_job_another_window_removed(tmp_path, store):
    """Review 0551, 0515 #6 (``test_resurrect.py``); an undo of this app's own Remove still brings its job back."""
    sc = new_project(tmp_path, "Alpha")
    job = queue.add_job(sc, "STILL", quality="draft")
    jid = job.job_id
    saved = {k: getattr(job, k) for k in ("job_id", "kind", "label", "quality", "status", "project")}
    qs.edit(store, lambda d: qs.remove(d, [jid]))         # another app window removes it
    queue.refresh(sc)                                     # the 2 s timer
    assert [r.job_id for r in sc.fresing.queue] == []
    r = sc.fresing.queue.add()                            # Ctrl+Z of something done since the Add restores the row
    for k, v in saved.items():
        setattr(r, k, v)
    queue.push(sc)
    queue.pull(sc, force=True)
    assert jid not in ids(store) and len(sc.fresing.queue) == 0
    # this app's own Remove, then its undo: the job comes back
    job = queue.add_job(sc, "STILL", quality="draft")
    saved = {k: getattr(job, k) for k in ("job_id", "kind", "label", "quality", "status", "project")}
    sc.fresing.queue_index = 0
    assert bpy.ops.fresing.queue_remove() == {"FINISHED"}
    assert saved["job_id"] not in ids(store)
    r = sc.fresing.queue.add()
    for k, v in saved.items():
        setattr(r, k, v)
    queue.push(sc)
    assert saved["job_id"] in ids(store)


def _sleeper():
    """Another app (a Python process stands in for it: the check asks for a Blender or a Python)."""
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])


def test_only_one_app_window_starts_the_renderer(tmp_path, store):
    """Review 0551, 0515 #5: two app windows' later starts at the same clock both started a renderer; a pid 0 read
    while the renderer started was kept."""
    sc = new_project(tmp_path, "Alpha")
    queue.add_job(sc, "STILL", quality="draft")
    other = _sleeper()
    try:
        qs.edit(store, lambda d: d.__setitem__("starting", {"pid": other.pid, "host": queue._host(),
                                                            "time": time.time()}))
        with pytest.raises(RuntimeError, match="Another app window is starting"):
            queue.start(bpy.context)
        assert qs.read(store)["run"] is None and not os.path.isdir(queue.runs_root())
    finally:
        other.kill()
        other.wait()
    queue._ALIVE_CACHE.clear()
    # the other app died while it started: this one may start (and its stamp goes once it has)
    qs.edit(store, lambda d: d.__setitem__("run", {"dir": str(tmp_path / "r1"), "pid": 0}))
    assert queue._run_of(sc)["pid"] == 0 and str(tmp_path / "r1") not in queue._RUNS   # never kept with pid 0
    qs.edit(store, lambda d: d.__setitem__("run", None))
    qdir = queue._start_pc(bpy.context, start_at=time.time() + 3600)
    d = qs.read(store)
    assert "starting" not in d and d["run"]["dir"] == qdir and d["run"]["pid"]
    with pytest.raises(RuntimeError, match="already running"):
        queue.start(bpy.context)


def two_projects(tmp_path):
    a = new_project(tmp_path, "Alpha")
    ja = queue.add_job(a, "STILL", quality="draft").job_id
    bpy.ops.wm.save_mainfile()
    b = new_project(tmp_path, "Beta")
    jb = queue.add_job(b, "STILL", quality="draft").job_id
    jb2 = queue.add_job(b, "STILL", quality="final").job_id
    return b, ja, jb, jb2


def client_view(on=True):
    from fresing_render.blender import lock, workspaces
    lock.ON[0] = on
    return workspaces


def test_the_client_view_touches_only_its_own_projects_jobs(tmp_path, store, monkeypatch):
    """Review 0551, 0515 #7: in the Client view Remove, Move, Start and Stop reached every project's jobs – a
    customer could remove or stop the owner's other night renders."""
    b, ja, jb, jb2 = two_projects(tmp_path)
    s = b.fresing
    ws = client_view()
    monkeypatch.setattr(ws, "locked", lambda scene: True)
    assert queue.client_view(b) and not queue.may_change(b, s.queue[0]) and queue.may_change(b, s.queue[1])
    s.queue_index = 0                                     # Alpha's job
    assert bpy.ops.fresing.queue_remove() == {"CANCELLED"} and ja in ids(store)
    assert bpy.ops.fresing.queue_move(step=1) == {"CANCELLED"} and ids(store) == [ja, jb, jb2]
    s.queue_index = 2                                     # Beta's second job: moves among Beta's own only
    assert bpy.ops.fresing.queue_move(step=-1) == {"FINISHED"} and ids(store) == [ja, jb2, jb]
    assert bpy.ops.fresing.queue_move(step=-1) == {"CANCELLED"} and ids(store) == [ja, jb2, jb]
    qs.edit(store, lambda d: qs.update(d, ja, status="DONE"))
    queue.pull(b, force=True)
    assert bpy.ops.fresing.queue_remove(finished=True) == {"FINISHED"} and ja in ids(store)
    qs.edit(store, lambda d: qs.update(d, ja, status="WAITING"))
    queue.pull(b, force=True)
    qdir = queue._start_pc(bpy.context, start_at=time.time() + 3600)       # Start: its own jobs only
    run = [j["id"] for j in queue._queued_jobs(qdir)]
    assert sorted(run) == sorted([jb, jb2]) and qs.find(qs.read(store), ja)["status"] == "WAITING"
    pid = queue.current(b)[0]
    queue.kill(b)
    # task 0791: killed is not gone yet – the next Start would hear "already running" until the program has ended
    queue._PROCS[pid].wait(timeout=30)
    # a renderer started outside the Client view with every project's jobs: Stop there stops its own jobs only
    client_view(False)
    queue._ALIVE_CACHE.clear()
    qdir = queue._start_pc(bpy.context, start_at=time.time() + 3600)
    client_view(True)
    assert queue.stop_own(b)
    assert sorted(f for f in os.listdir(qdir) if f.startswith("stop")) == sorted([f"stop_{jb}", f"stop_{jb2}"])
    assert bpy.ops.fresing.queue_stop(now=True) == {"FINISHED"} and queue.is_running(b)    # the others go on
    assert s.last_message == queue.OWN_STOP_WORDS
    client_view(False)


def test_the_renderer_stops_one_projects_jobs_and_goes_on(tmp_path):
    """The runner's side of the Client view's Stop: a job with ``stop_<id>`` ends Stopped, the next one renders."""
    qdir = tmp_path / "run"
    qdir.mkdir()
    import json
    json.dump({"blend": "", "project": "", "jobs": [{"id": "a", "label": "A", "project": ""},
                                                     {"id": "b", "label": "B", "project": str(tmp_path / "gone.blend")}],
               "store": ""}, open(qdir / "queue.json", "w"))
    (qdir / "stop_a").touch()
    cmd = queue.runner_command(str(qdir), exe="")
    env = dict(os.environ, PYTHONPATH=os.path.dirname(queue.PACKAGE_DIR))
    subprocess.run(cmd, cwd=str(qdir), env=env, timeout=240, capture_output=True)
    st = queue.read_status(str(qdir))["jobs"]
    assert st["a"]["status"] == "STOPPED" and st["a"]["message"].startswith("Stopped")
    assert st["b"]["status"] == "FAILED" and "moved or deleted" in st["b"]["message"]      # b was looked at


def test_the_later_start_is_kept_while_a_render_still_runs(tmp_path, store):
    """Review 0551, 0515 #2: with a renderer still running at Ctrl+Q, "Keep the start and quit" started nothing and
    said nothing. Now the later start's renderer waits for it, then renders the rest."""
    sc = new_project(tmp_path, "Alpha")
    first = queue.add_job(sc, "STILL", quality="draft").job_id
    later = queue.add_job(sc, "STILL", quality="final").job_id
    queue.schedule(sc, 7200)                             # the night's start, then one job rendered now
    busy = queue._start_pc(bpy.context, only={first}, start_at=time.time() + 3600)    # (stands in: it waits)
    t0 = time.time()
    while not queue.read_status(busy) and time.time() - t0 < 60:
        time.sleep(0.3)
    assert queue.is_running(sc) and queue.delay_pending()
    from fresing_render.blender import ops_queue_pc
    qdir = ops_queue_pc.keep_and_quit(True)
    assert qdir and qdir != busy
    q = queue._queued_jobs(qdir)
    assert [j["id"] for j in q] == [later] and first not in {j["id"] for j in q}
    run = qs.read(store)["run"]
    assert run["dir"] == qdir and run["after"]["dir"] == busy
    t0 = time.time()
    while time.time() - t0 < 60:
        st = queue.read_status(qdir)
        if st.get("jobs"):
            break
        time.sleep(0.5)
    assert st["running"]
    assert "renders after" not in queue.renderer_busy_words("22:00") and "22:00" in queue.renderer_busy_words("22:00")
    queue.kill(sc)                                       # Stop now stops both
    t0 = time.time()
    while (queue._pid_alive_os(int(run["pid"])) or queue._pid_alive_os(int(run["after"]["pid"]))) and \
            time.time() - t0 < 30:
        time.sleep(0.3)
    assert not queue._pid_alive_os(int(run["pid"])) and not queue._pid_alive_os(int(run["after"]["pid"]))


def test_the_renderers_copy_has_no_thumbnail(tmp_path, store):
    """0552 F7: the copy was saved with its thumbnail – the 3D view drawn once more, 20.7 of 22.8 s at 100k."""
    sc = new_project(tmp_path, "Alpha")
    prefs = bpy.context.preferences
    assert prefs.filepaths.file_preview_type != "NONE"
    dirty = prefs.is_dirty
    control = str(tmp_path / "control.blend")            # a copy as Blender saves one: with its thumbnail
    bpy.ops.wm.save_as_mainfile(filepath=control, copy=True, compress=False)
    assert b"TEST" in open(control, "rb").read()[:4096]
    queue.add_job(sc, "STILL", quality="draft")
    copy = queue.snapshot(sc)
    qdir = queue._start_pc(bpy.context, start_at=time.time() + 3600)
    blend = queue._queued_jobs(qdir)[0]["blend"]
    for f in (copy, blend):
        data = open(f, "rb").read()
        assert data[:7] == b"BLENDER" and b"TEST" not in data[:4096]        # the thumbnail block is near the start
    assert prefs.filepaths.file_preview_type != "NONE" and prefs.is_dirty == dirty


def test_the_memory_is_said_before_a_renderer_starts(tmp_path, store, monkeypatch):
    """0552 F7: Start now started a renderer that needed the project's memory a second time – a 16 GB PC ran out."""
    sc = new_project(tmp_path, "Alpha")
    queue.add_job(sc, "STILL", quality="draft")
    monkeypatch.setenv("FRESING_QUEUE_FREE_MB", "10")
    words = queue.memory_words(sc)
    assert words.startswith("This project needs about ") and "more memory than the PC has free" in words
    monkeypatch.setenv("FRESING_QUEUE_FREE_MB", "100000000")
    assert queue.memory_words(sc) == ""
    # another project's job: its copy's size x the measured factor
    big = tmp_path / "big.blend"
    big.write_bytes(b"0" * (3 * 2 ** 20))
    qs.edit(store, lambda d: qs.add(d, {"id": "other", "project": str(big), "blend": str(big)}))
    sc.fresing.queue.clear()
    queue._MEM["peak_at_load"] = 1e12                    # the open project: what the app holds now
    need = queue.memory_need_mb(sc)
    assert need >= 3 * queue.MEMORY_FACTOR + queue.RENDERER_MB - 0.5
    assert qs.memory_words(9000, 1000).startswith("This project needs about 8 GB more")
    assert qs.memory_words(900, None) == "" and qs.memory_words(0, 10) == ""


def test_a_damaged_queue_file_is_said_once_and_its_jobs_kept(tmp_path, store):
    sc = new_project(tmp_path, "Alpha")
    for _ in range(2):
        queue.add_job(sc, "STILL", quality="draft")
    open(store, "w").close()                             # cut off
    queue.pull(sc, force=True)
    assert len(sc.fresing.queue) == 2 and "last good copy" in sc.fresing.last_message
    queue.add_job(sc, "STILL", quality="draft")
    assert len(ids(store)) == 3


def test_the_e_mail_clips_buffer_is_what_blender_takes():
    """Review 0551, 0514 #4: 2 x 3,500 kbps = 7,000 was asked; Blender 5.2.3 takes at most 2,000."""
    assert bpy.types.FFmpegSettings.bl_rna.properties["buffersize"].hard_max == queue.BUFFER_MAX
