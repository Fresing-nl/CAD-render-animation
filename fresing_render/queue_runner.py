"""Background renderer for the render queue (see blender/queue.py).

Started by the app as:
    blender --background --python queue_runner.py -- <queue folder> <package name>
or, with Blender as a Python module (tests):
    python queue_runner.py <queue folder> <package name>
"""

import importlib
import json
import os
import re
import sys
import time
import traceback


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    return argv[0], argv[1]


def _keep_awake() -> None:
    """Windows: no sleep while the queue renders (released automatically when the process ends)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    except Exception:
        pass


AFTER_QUIET = 3 * 3600                   # s: an earlier renderer silent this long is taken for gone (task 0551a)


def main() -> int:
    qdir, package = _args()
    _keep_awake()
    import bpy

    import addon_utils
    if "cycles" not in bpy.context.preferences.addons:
        addon_utils.enable("cycles", default_set=False)
    pkg = importlib.import_module(package)
    if not hasattr(bpy.types.Scene, "fresing"):
        pkg.register()
    queue = importlib.import_module(package + ".blender.queue")
    qs = importlib.import_module(package + ".core.queue_store")
    qw = importlib.import_module(package + ".core.queue_words")
    words = importlib.import_module(package + ".core.picture_file").words

    with open(os.path.join(qdir, "queue.json"), encoding="utf-8") as fh:
        q = json.load(fh)
    import platform
    status = {"pid": os.getpid(), "host": platform.node(), "running": True, "started": time.time(), "jobs": {}}
    for job in q["jobs"]:
        status["jobs"][job["id"]] = {"status": "WAITING", "progress": 0.0, "message": "Waiting", "output": ""}

    def write(tries=5):
        """``tries`` x 0.2 s while the app reads the file (Windows refuses the replace then). The last write (the
        queue has ended) tries for a minute: a lost one left 'running' and the app failed finished jobs."""
        tmp = os.path.join(qdir, "status.json.tmp")
        for _ in range(tries):
            try:
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(status, fh, indent=1)
                os.replace(tmp, os.path.join(qdir, "status.json"))
                return True
            except PermissionError:          # Windows: the app is reading it right now
                time.sleep(0.2)
            except OSError:                  # a share that is away for a moment
                time.sleep(0.2)
        return False

    def note_done(job_id, out, msg):
        """done_<job>.json: the app trusts it even when a later status write is lost (0068 row 19h)."""
        path = os.path.join(qdir, f"done_{job_id}.json")
        for _ in range(25):
            try:
                with open(path + ".tmp", "w", encoding="utf-8") as fh:
                    json.dump({"output": out, "message": msg}, fh)
                os.replace(path + ".tmp", path)
                return
            except OSError:
                time.sleep(0.2)

    def should_stop() -> bool:
        return os.path.exists(os.path.join(qdir, "stop"))

    def stopped_alone(job_id) -> bool:
        """Task 0551a: the Client view stopped its own project's jobs only (``stop_<job>``); the others go on."""
        return os.path.exists(os.path.join(qdir, "stop_" + job_id))

    def to_store(job_id, st):
        """Task 0515: the PC's one queue keeps how each job ended, also when the app is closed."""
        if not q.get("store"):
            return
        try:
            qs.edit(q["store"], lambda d: qs.update(d, job_id, status=st["status"], message=st["message"],
                                                    output=st.get("output", ""), progress=st["progress"]))
        except Exception:  # noqa: BLE001 - the app reads status.json too
            traceback.print_exc()

    start_at = float(q.get("start_at") or 0.0)
    if start_at > time.time():           # task 0515: the app was closed, the later start was kept
        clock = time.strftime("%H:%M", time.localtime(start_at))
        for st in status["jobs"].values():
            st["message"] = f"Waits for the start at {clock}"
        write()
        print(f"Waiting for the start at {clock}", flush=True)
        while time.time() < start_at and not should_stop():
            time.sleep(min(5.0, max(0.1, start_at - time.time())))
        for st in status["jobs"].values():
            st["message"] = "Waiting"

    after = q.get("after") or {}
    if after.get("dir"):                 # task 0551a: the app closed while a render ran – this one waits for it
        pid = int(after.get("pid", 0) or 0)
        for st in status["jobs"].values():
            st["message"] = "Waits for the render before it"
        write()
        print("Waiting for the render before it", flush=True)
        # its own status must still name it and it must still write (a crashed one's number can go to another
        # program; a frame never takes AFTER_QUIET without a line in its log)
        while (not should_stop() and queue._status_says_running(after["dir"], pid)
               and queue._pid_alive_os(pid) and time.time() - queue._last_write(after["dir"]) < AFTER_QUIET):
            time.sleep(5.0)
        for st in status["jobs"].values():
            st["message"] = "Waiting"

    write()
    # task 0852g: Stop stops the job that renders (or is about to: none has begun yet); the others stay "waiting"
    begun = should_stop()                # stopped while it waited for its time: nothing had begun, all stay waiting

    def left(job, st):
        nonlocal begun
        if begun:
            st.update(status="WAITING", progress=0.0, message="Waiting")
        else:
            st.update(status="STOPPED", message=qw.stopped_words(job.get("kind", "")))
        begun = True
        write()
        to_store(job["id"], st)

    for job in q["jobs"]:
        st = status["jobs"][job["id"]]
        if should_stop():
            left(job, st)
            continue
        if os.path.exists(os.path.join(qdir, "skip_" + job["id"])):     # taken out of the list in the app
            st.update(status="STOPPED", message="Removed from the queue")
            write()
            continue
        if stopped_alone(job["id"]):
            left(job, st)
            continue
        begun = True
        project = job.get("project") or ""
        blend = job.get("blend") or q.get("blend") or ""
        name = job.get("name") or qs.project_name(project)
        if project and not project.startswith(qs.UNSAVED) and not os.path.isfile(project):
            # task 0515: moved or deleted before its turn – this job fails alone, the others go on
            st.update(status="FAILED", progress=0.0, message=qs.missing_project_words(name, project))
            print(f"[{job['label']}] {st['message']}", flush=True)
            write()
            to_store(job["id"], st)
            continue
        if not blend or not os.path.isfile(blend):
            if project and os.path.isfile(project):
                blend = project              # no copy of it was made: its saved file (opened, never written)
            else:
                st.update(status="FAILED", progress=0.0,
                          message=f"The queue's copy of '{name}' is gone: open the project and add the job again")
                write()
                to_store(job["id"], st)
                continue
        st.update(status="RUNNING", message=qw.OPENING, progress=0.0)
        write()
        last = [0.0, qw.OPENING]

        def progress(pct, msg, st=st):
            st["progress"] = round(float(pct), 1)
            st["message"] = msg
            print(f"[{job['label']}] {pct:.0f}% {msg}", flush=True)
            kind = re.sub(r"[\d.]+", "", msg)     # task 0852g: another kind of line shows at once (the first picture)
            if time.time() - last[0] > 1.0 or kind != last[1]:
                last[:] = time.time(), kind
                write()

        try:
            # every job starts from the saved project, so jobs do not affect each other
            bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)
            res = queue.run_job(bpy.context.scene, dict(job, _status=st), progress,
                                lambda jid=job["id"]: should_stop() or stopped_alone(jid))
            out, msg = res if isinstance(res, tuple) else (res, "Saved " + os.path.basename(res))
            if not isinstance(res, tuple) and out:   # task 0516: "Saved to <project> – for the customer: <file>"
                _out = importlib.import_module(package + ".core.customer")
                if _out.is_customer_folder(os.path.dirname(out)):
                    msg = _out.saved_words(out)
            if queue.NAME_NOTE:                      # task 0849: "Saved film_002.mp4 (film.mp4 is open in …)"
                msg += f" ({queue.NAME_NOTE[-1]})"
            if job.get("also_dir") and job.get("kind") != "TEST" and out and os.path.exists(out):
                try:                                 # task 0272: "Also save a copy to" another export place
                    _loc = importlib.import_module(package + ".core.locations")
                    _loc.copy_output(out, job["also_dir"])
                    msg += " (and a copy)"
                except Exception as exc:  # noqa: BLE001 - the output itself is saved
                    msg += f" (the copy to {job['also_dir']} failed: {words(exc)})"
            st.update(status="DONE", progress=100.0, message=msg, output=out)
            note_done(job["id"], out, msg)
        except queue.Stopped as exc:                 # task 0849: with its reason when the disk is full
            st.update(status="STOPPED", message=str(exc) or qw.stopped_words(job.get("kind", "")))
            if str(exc):
                print(f"[{job['label']}] {exc}", flush=True)
        except Exception as exc:
            traceback.print_exc()
            st.update(status="FAILED", message=f"Not finished: {words(exc)}" if isinstance(exc, OSError)
                      else str(exc) or exc.__class__.__name__)
        write()
        to_store(job["id"], st)
        _note_device(q, qs, package)
    status["running"] = False
    status["finished"] = time.time()
    what = _when_done(q, qs, status, should_stop)
    why = _keep_on(q, what) if what in ("sleep", "shutdown") else ""
    if why:                                  # task 0703: an open Fresing window with unsaved work or a long job
        print(f"When the queue is done: the PC stays on – {why}", flush=True)
        status["ending"] = {"what": what, "at": time.time(), "over": True, "result": "kept on", "why": why}
        _used_up(q, qs)
        what = "nothing"
    elif what in ("sleep", "shutdown"):
        status["ending"] = {"what": what, "at": time.time() + 120}
    write(tries=300)
    try:                                     # the copy of the project is not needed any more
        bpy.ops.wm.read_homefile(use_empty=True)
        if q.get("blend"):                   # the copy made at the start (other projects' copies: the app tidies)
            os.remove(q["blend"])
    except Exception:
        pass
    if what in ("sleep", "shutdown"):
        _end_the_queue(qdir, q, qs, status, write, what)
    return 0


def _note_device(q, qs, package) -> None:
    """Task 0703 (0663 row 13): the PC queue keeps what this PC renders on – "GPU" or "CPU" – so the job's box says
    "Graphics card" only on a PC that has one."""
    if not q.get("store"):
        return
    try:
        plan = importlib.import_module(package + ".blender.render").LAST.get("plan")
    except Exception:  # noqa: BLE001
        return
    if plan is None:
        return
    on = "GPU" if plan.gpu else "CPU"
    try:
        data = qs.read(q["store"])
        if data.get("renders_on") != on:
            qs.edit(q["store"], lambda d: d.__setitem__("renders_on", on))
    except Exception:  # noqa: BLE001 - only words depend on it
        pass


def _when_done(q, qs, status, should_stop) -> str:
    """Task 0567: sleep / shut down only after the WHOLE queue: not after Stop, not while another renderer runs or
    waits. The PC queue's own choice wins (it can be changed while this one renders), else the one the queue started
    with. Task 0703 (review 0668 H2 – H4): never after a failed job, never after a start of one job alone (Render
    animation, Time test, Current view: ``alone``) or a run of Time tests only, never while other jobs still wait in
    the PC queue (the night's jobs waiting for a later start)."""
    if q.get("alone"):
        print("When the queue is done: only this job was started – the PC stays on", flush=True)
        return "nothing"
    if q.get("jobs") and all(j.get("kind") == "TEST" for j in q["jobs"]):
        print("When the queue is done: only a time test – the PC stays on", flush=True)
        return "nothing"
    what = q.get("when_done") or "nothing"
    store = q.get("store")
    data = None
    if store:
        try:
            data = qs.read(store)
            if data.get("when_done") in ("nothing", "sleep", "shutdown"):
                what = data["when_done"]
        except Exception:  # noqa: BLE001
            data = None
    if what not in ("sleep", "shutdown"):
        return "nothing"
    if store and data is None:               # independent review of 0703: other jobs could not be looked at
        print("When the queue is done: the render queue's file could not be read – the PC stays on", flush=True)
        return "nothing"
    if should_stop():
        print("When the queue is done: it was stopped – the PC stays on", flush=True)
        return "nothing"
    if any(st.get("status") == "STOPPED" and "Removed" not in st.get("message", "")
           for st in status["jobs"].values()):
        print("When the queue is done: a job was stopped – the PC stays on", flush=True)
        return "nothing"
    if any(st.get("status") == "FAILED" for st in status["jobs"].values()):
        print("When the queue is done: a job failed – the PC stays on", flush=True)
        return "nothing"
    if data is not None and _another_run(qs, data):
        print("When the queue is done: another render runs or starts – the PC stays on", flush=True)
        return "nothing"
    if data is not None:
        mine = {j.get("id") for j in q.get("jobs", [])} | set(status["jobs"])
        if any(j.get("status") == "WAITING" and j.get("id") not in mine for j in data.get("jobs", [])) or any(
                st.get("status") == "WAITING" for st in status["jobs"].values()):
            print("When the queue is done: other jobs still wait in the render queue – the PC stays on", flush=True)
            return "nothing"
    return what


def _package() -> str:
    return __package__ or _args()[1]


def _alive(pid: int) -> bool:
    from importlib import import_module
    return import_module(_package() + ".blender.queue")._pid_alive_os(int(pid))


def _apps_dir(q) -> str:
    """Task 0703: the folder where the open Fresing windows keep their notes (beside the PC queue's file)."""
    if q.get("apps_dir"):
        return q["apps_dir"]
    if q.get("store"):
        from importlib import import_module
        RP = import_module(_package() + ".core.render_pace")
        return os.path.join(os.path.dirname(q["store"]), RP.OPEN_APPS)
    return ""


def _keep_on(q, what, alive=None) -> str:
    """Why the PC stays on (an open Fresing window with unsaved work or a long job), '' = it may sleep / shut down.
    Without the windows' folder a shut-down is never risked: nothing could be checked."""
    from importlib import import_module
    RP = import_module(_package() + ".core.render_pace")
    folder = _apps_dir(q)
    if not folder:
        return "it could not be checked whether a Fresing Render window has unsaved work" if what == "shutdown" \
            else ""
    try:
        return RP.open_apps_keep_on(folder, what, alive or _alive, expect=(q.get("app_pid") or 0,))
    except Exception as exc:  # noqa: BLE001 - never risk a shut-down on a check that broke
        print("When the queue is done: the open windows could not be checked:", exc, flush=True)
        return "the open Fresing Render windows could not be checked" if what == "shutdown" else ""


def _used_up(q, qs) -> None:
    """This queue's choice is used up: the next one starts from the standard."""
    if q.get("store"):
        try:
            qs.edit(q["store"], lambda d: d.pop("when_done", None))
        except Exception:  # noqa: BLE001
            pass


def _another_run(qs, data) -> bool:
    """The PC queue names another renderer than this one, or one is being started (task 0567: a queue started during
    the 2-minute warning must not be put to sleep or shut down)."""
    run = data.get("run") or {}
    other = run.get("pid") and int(run.get("pid") or 0) != os.getpid()
    st = data.get("starting") or {}
    return bool(other or (st and time.time() - float(st.get("time", 0) or 0) < qs.STARTING_FOR))


def _end_the_queue(qdir, q, qs, status, write, what) -> None:
    """The 2-minute warning, then sleep or shut down (Windows; elsewhere a log line). The app's Cancel ends it."""
    from importlib import import_module
    package = _args()[1]
    RP = import_module(package + ".core.render_pace")
    cancel = os.path.join(qdir, "cancel_end")

    def said(words):
        print(words, flush=True)

    def cancelled():
        if os.path.exists(cancel):
            return True
        if q.get("store"):                   # a new queue started during the warning: it ends the warning
            try:
                if _another_run(qs, qs.read(q["store"])):
                    print("When the queue is done: a new render started – the PC stays on", flush=True)
                    return True
            except Exception:  # noqa: BLE001
                pass
        return False
    why = {"words": ""}

    def keep_on():                           # task 0703: asked during the warning and right before Windows is asked
        why["words"] = _keep_on(q, what)
        return why["words"]
    done = RP.end_queue(what, cancelled, log=said, keep_on=keep_on)
    status["ending"] = dict(status.get("ending") or {}, over=True, result=done)
    if done == "kept on":
        status["ending"]["why"] = why["words"]
    write(tries=25)
    if done in ("cancelled", "kept on", "sleep", "shutdown", "would sleep", "would shutdown"):
        _used_up(q, qs)


if __name__ == "__main__":
    code = main()
    if "--" not in sys.argv:            # module mode: exit with the code; Blender exits by itself
        sys.exit(code)
