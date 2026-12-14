"""Automatic project backups (task 0246): the timer, the save, the question at the start.

Every ``TICK`` seconds a timer looks whether a backup is due: the interval (Preferences, 5 min) has gone by since the
last backup, save or open, and something changed since then (a scene update counted by ``_on_change``). It then saves a
copy of the open project with ``wm.save_as_mainfile(copy=True, relative_remap=False)``: the open project keeps its
path, title, "unsaved" mark and undo, and the copy keeps the project's relative paths (``core/backups`` docstring).

Blender runs the save handlers for a copy too: ``saving()`` is True meanwhile, and the app's own save handlers
(``handlers.py``, ``usage.py``, ``project_lock.py``) return at once – no usage count, no "in use" stamp, no cable-read
pause.

No backup: switched off, the Client view, a long job (``queue.busy_job``), a render or the render queue, the test
tour or the demo being made, an import, the animation playing, a pick in the 3D view, too little free space; it is
tried again ``core.RETRY_SECONDS`` later. Never in a background Blender, nor with ``FRESING_NO_BACKUPS``; under
simulated events (real-app tests) only with ``FRESING_BACKUP_TEST``.
"""

from __future__ import annotations

import atexit
import os
import shutil
import time
from datetime import date, datetime

import bpy
from bpy.app.handlers import persistent

from ..core import backups as core

TICK = 10.0                              # seconds between looks (a due backup waits at most this long)
NO_ENV = "FRESING_NO_BACKUPS"
TEST_ENV = "FRESING_BACKUP_TEST"
QUIET_AFTER = 1.0                        # seconds: the scene updates our own message causes are not "a change"

QUESTION_SECONDS = 20.0          # task 0496: how long What's new waits after the start question was shown

_S = {
    "saving": False,                     # a backup is being written: the save handlers keep out
    "since": 0.0,                        # the last backup, save or open (time.time())
    "changes": 0,                        # scene updates counted since the start
    "base": 0,                           # ... at the last backup, save or open
    "quiet_until": 0.0,
    "retry_at": 0.0,
    "said": set(),                       # once-per-session messages already given ("space", "fallback:<folder>")
    "last": "",                          # the last backup's path (tests, the PC check)
    "last_reason": "",                   # why the last look made no backup ("" = it made one or was not due)
    "asked": False,                      # the start question was dealt with in this session
    "start_wait": 0,
    "start_mark": None,
    "shown_at": 0.0,
    "shown": "",                         # the backup the last start question was about (tests)
    "offered": set(),                    # task 0448: backups already asked about in this session (one question)
    "prev": None,                        # task 0448: the session before this start ({"project", "ended"})
}


# ---------------------------------------------------------------------------
# settings
# ---------------------------------------------------------------------------

def settings() -> tuple:
    """(on, minutes, keep_last, days) from Fresing's preferences (defaults without them)."""
    from . import prefs
    p = prefs.get()
    if p is None:
        return True, core.DEFAULT_MINUTES, core.DEFAULT_KEEP, core.DEFAULT_DAYS
    return (bool(p.backups_on), core.clamp(p.backup_minutes, core.RANGE_MINUTES),
            core.clamp(p.backup_keep, core.RANGE_KEEP), core.clamp(p.backup_days, core.RANGE_DAYS))


def custom_base() -> str:
    """Task 0525: the folder the user picked for backups (a share) – "" = the usual places."""
    from . import prefs
    p = prefs.get()
    return (getattr(p, "backup_folder", "") or "").strip() if p is not None else ""


def documents() -> str:
    from . import rule_sets
    return rule_sets.documents_dir()


def saving() -> bool:
    """Is a backup being written now? (The save handlers return at once while it is.)"""
    return _S["saving"]


def enabled_here() -> bool:
    if bpy.app.background or os.environ.get(NO_ENV):
        return False
    return not getattr(bpy.app, "use_event_simulate", False) or bool(os.environ.get(TEST_ENV))


# ---------------------------------------------------------------------------
# why not now
# ---------------------------------------------------------------------------

def _playing() -> bool:
    wm = bpy.context.window_manager
    for win in (wm.windows if wm else ()):
        if win.screen is not None and win.screen.is_animation_playing:
            return True
    return False


def wait_reason(scene) -> str:
    """Why a backup must wait now ("" = it may be made). Plain words for the message and the tests."""
    if scene is None or getattr(scene, "fresing", None) is None:
        return "no project"
    from . import compat
    if compat.blocked(scene):                    # task 0352: a project from a newer app is only looked at
        return "a project from a newer Fresing Render"
    try:
        from . import workspaces
        if workspaces.locked(scene):
            return "Client view"
    except Exception:  # noqa: BLE001
        pass
    from . import queue
    busy = queue.busy_job(scene)
    if busy:
        return busy
    for job in ("RENDER", "OBJECT_BAKE", "COMPOSITE"):
        try:
            if bpy.app.is_job_running(job):
                return "a render" if job == "RENDER" else "a bake"
        except (TypeError, ValueError):
            pass
    try:
        if queue.is_running(scene):
            return "the render queue"
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import ops_tour
        if ops_tour.progress_text():
            return "the Learning hub being made"
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import ops_demo
        if ops_demo.running():
            return "the demo project being made"
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import ops_import
        job = ops_import._ACTIVE_JOB
        if job is not None and not job.done:
            return "an import"
    except Exception:  # noqa: BLE001
        pass
    try:
        if _playing():
            return "the animation playing"
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import hover
        if hover.active():
            return "a pick in the 3D view"
    except Exception:  # noqa: BLE001
        pass
    return ""


def changed() -> bool:
    """Did anything change since the last backup, save or open?"""
    return _S["changes"] != _S["base"]


# ---------------------------------------------------------------------------
# folders
# ---------------------------------------------------------------------------

_FAILED: set = set()                     # folders that could not be written this session (no probe every 30 s)


def _writable(folder: str) -> bool:
    if folder in _FAILED:
        return False
    if not _try_write(folder):
        _FAILED.add(folder)
        return False
    return True


def _try_write(folder: str) -> bool:
    probe = os.path.join(folder, f".fresing-write-test-{os.getpid()}")
    try:
        os.makedirs(folder, exist_ok=True)
        with open(probe, "wb") as f:
            f.write(b"0")
    except OSError:
        return False
    try:
        os.remove(probe)
    except OSError:
        pass                             # a share that lets us write but not delete: the folder is still usable
    return True


def other_user(project_path: str):
    """Someone else has this project open (the "in use" file of project_lock): their work, their backups."""
    if not project_path:
        return None
    try:
        from . import project_lock
        return project_lock.other_user(project_path)
    except Exception:  # noqa: BLE001
        return None


def _fits(folder: str, project_path: str) -> bool:
    """Does a backup's full path stay under Windows' path limit in this folder?"""
    name = core.backup_name(core.project_name(project_path), datetime(2000, 1, 1), seconds=True)
    return len(os.path.join(folder, name)) <= core.MAX_PATH


def target_folder(project_path: str) -> tuple[str, str]:
    """(folder, note): where this project's backups go now; a note when it is the fallback (said once)."""
    docs = documents()
    base = custom_base()
    lost = ""
    if base and (not project_path or other_user(project_path) is None):
        mine = core.custom_folder(base, project_path)
        if (not project_path or _fits(mine, project_path)) and _try_write(mine):    # (a share may come back: no cache)
            return mine, ""
        lost = f"The backup folder {base} cannot be written: "
    if not project_path:
        folder = core.unsaved_folder(docs)
        if not _writable(folder):
            return "", f"Backups cannot be written to {folder}"
        return folder, (lost + f"backups go to {folder}") if lost else ""
    usual = core.folder_next_to(project_path)
    fb = core.fallback_folder(docs, project_path)
    other = other_user(project_path)
    if other is None and _fits(usual, project_path) and _writable(usual):
        return usual, (lost + f"backups go to {usual}") if lost else ""
    why = ("Someone else has this project open" if other is not None else
           "The folder next to the project cannot be written" if _fits(usual, project_path) else
           "The path next to the project is too long")
    if _writable(fb):
        return fb, (lost + f"backups go to {fb}") if lost else f"{why}: backups go to {fb}"
    return "", f"Backups cannot be written next to the project nor to {fb}"


def unsaved_name(scene=None) -> str:
    """Task 0291: a never-saved project's backups carry the name its first save proposes (the first model's)."""
    try:
        from . import project_name
        return core.unsaved_name(project_name.model_title(scene if scene is not None else bpy.context.scene))
    except Exception:  # noqa: BLE001 - a backup never fails over its name
        return core.UNSAVED_NAME


def project_size(project_path: str, folder: str) -> int:
    try:
        return os.path.getsize(project_path)
    except OSError:
        pass
    found = core.listing(folder, core.project_name(project_path) if project_path else None) if folder else []
    return found[0].size if found else 0


def _free(folder: str) -> int:
    try:
        return shutil.disk_usage(folder).free
    except OSError:
        return 1 << 62


def _say(scene, text: str) -> None:
    try:
        if scene is not None and getattr(scene, "fresing", None) is not None:
            _S["quiet_until"] = time.time() + QUIET_AFTER
            scene.fresing.last_message = text
    except Exception:  # noqa: BLE001
        pass
    print("Fresing Render (backups):", text)


def _once(scene, key: str, text: str) -> None:
    if key not in _S["said"]:
        _S["said"].add(key)
        _say(scene, text)


# ---------------------------------------------------------------------------
# the save
# ---------------------------------------------------------------------------

def write_copy(path: str) -> None:
    """Save the open project's working state to ``path`` without changing the open project."""
    _S["saving"] = True
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, relative_remap=False, check_existing=False)
    finally:
        _S["saving"] = False


def make(scene=None, force: bool = False, now: datetime | None = None, note: bool = True, label: str = "") -> str:
    """Make one backup of the open project now (``force``: also when nothing changed and not due; the waits for a
    long job etc. still hold). ``label``: why it is made (``core.LABELS``; "" = the timer, "automatic"). Returns the
    backup's path, or "" with the reason in ``_S["last_reason"]``."""
    scene = scene if scene is not None else bpy.context.scene
    _S["last_reason"] = ""
    if _S["saving"]:
        _S["last_reason"] = "a backup is being written"
        return ""
    on, _minutes, keep_last, days = settings()
    if not on and not force:
        _S["last_reason"] = "switched off"
        return ""
    why = wait_reason(scene)
    if why:
        _S["last_reason"] = why
        return ""
    project = bpy.data.filepath
    folder, fb_note = target_folder(project)
    if not folder:
        _S["last_reason"] = "no folder"
        _once(scene, "nofolder", fb_note)
        return ""
    if fb_note:
        _once(scene, "fallback:" + folder, fb_note)
    size = project_size(project, folder)
    if not core.enough_space(_free(folder), size):
        _S["last_reason"] = "not enough free space"
        _once(scene, "space", f"No backup: less than {core.size_text(int(core.FREE_FACTOR * size))} free on the disk "
                              f"of {folder}")
        return ""
    when = now or datetime.now()
    name = core.project_name(project) if project else unsaved_name(scene)
    path = core.free_name(folder, name, when, label)
    changes_before = _S["changes"]
    t0 = time.perf_counter()
    try:
        write_copy(path)
    except Exception as exc:  # noqa: BLE001 - a failed backup must never stop the work
        fb = core.fallback_folder(documents(), project) if project else ""
        path = ""
        if fb and folder != fb and _writable(fb):            # e.g. a path Windows finds too long: the app folder
            _FAILED.add(folder)
            folder = fb
            path = core.free_name(folder, name, when, label)
            try:
                write_copy(path)
                _once(scene, "fallback:" + folder, f"Backups go to {folder} (next to the project: {exc})")
            except Exception as exc2:  # noqa: BLE001
                exc, path = exc2, ""
        if not path:
            _S["last_reason"] = f"could not save: {exc}"
            _once(scene, "error", f"A backup could not be saved: {exc}")
            return ""
    _S["seconds"] = time.perf_counter() - t0
    _S["since"], _S["base"], _S["last"] = time.time(), changes_before, path
    core.clean(folder, name, keep_last, days, when.date())
    if note:
        _say(scene, f"Backup saved {when.strftime('%H:%M')}")
    return path


def tick() -> str:
    """One look of the timer: a backup when due. Returns the path made or ""."""
    on, minutes, _k, _d = settings()
    if not on or not enabled_here():
        return ""
    now = time.time()
    if now < _S["retry_at"]:
        return ""
    if not core.due(now, _S["since"], minutes) or not changed():
        return ""
    path = make()
    if not path:
        _S["retry_at"] = now + core.RETRY_SECONDS
    return path


def _timer():
    try:
        tick()
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (backups):", exc)
    return TICK


# ---------------------------------------------------------------------------
# what the project's backups are
# ---------------------------------------------------------------------------

def project_backups(project_path: str | None = None) -> list:
    path = bpy.data.filepath if project_path is None else project_path
    return core.all_backups(path, documents(), custom_base())


def saved_mtime(project_path: str) -> float | None:
    try:
        return os.path.getmtime(project_path) if project_path else None
    except OSError:
        return None


def state_path() -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), core.STATE_FILE)


def _replace(src: str, dst: str) -> None:
    """Copy ``src`` over ``dst`` through a temporary file next to it; a name Windows still holds for a moment (a virus
    scan) is tried again for up to 3 s."""
    tmp = dst + ".fresing-restore"
    try:
        shutil.copyfile(src, tmp)
        for i in range(31):
            try:
                os.replace(tmp, dst)
                break
            except PermissionError:
                if i == 30:
                    raise
                time.sleep(0.1)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    # the restored project is the newest: its backups are not "newer" any more – also when the backups' times come
    # from a file server's clock ahead of this PC's, or a disk that stores times in 2 s steps
    newest = max((b.mtime for b in project_backups(dst)), default=0.0)
    t = max(time.time(), newest + core.NEWER_MARGIN + 1.0)
    os.utime(dst, (t, t))


def restore(backup_path: str) -> str:
    """Put a backup back. A saved project: the open working state is first kept as a backup itself, then the backup
    replaces the project file and the project opens. An unsaved project: the backup is copied to
    ``Documents\\Fresing Render\\Recovered projects`` and opens from there. Returns the file that opened."""
    if not os.path.isfile(backup_path):
        raise FileNotFoundError(backup_path)
    project = bpy.data.filepath
    if project and other_user(project) is not None:
        raise RuntimeError("someone else has this project open: save your work under another name (File > Save As)")
    if project:
        folder = os.path.dirname(backup_path)
        name = core.project_name(project)
        keep = core.free_name(folder, name, datetime.now(), core.BEFORE_RESTORE)
        write_copy(keep)                 # the work as it is now, in case the backup was the wrong one
        _replace(backup_path, project)
        target = project
    else:
        out = core.recovered_folder(documents())
        os.makedirs(out, exist_ok=True)
        stamp = datetime.fromtimestamp(os.path.getmtime(backup_path)).strftime("%Y-%m-%d %H-%M")
        target = os.path.join(out, f"Recovered project {stamp}.blend")
        n = 2
        while os.path.exists(target):
            target = os.path.join(out, f"Recovered project {stamp} ({n}).blend")
            n += 1
        shutil.copyfile(backup_path, target)
        try:
            core.mark_handled(state_path(), [backup_path])
        except OSError:
            pass
    bpy.ops.wm.open_mainfile(filepath=target)
    return target


def before_model_update(scene=None) -> str:
    """Task 0525: a backup labelled "before model update", made just before a model update changes the project (when
    backups are on and one can be made now – a model update never waits for it, nor fails over it)."""
    try:
        if not settings()[0] or not enabled_here():
            return ""
        return make(scene, force=True, note=False, label=core.BEFORE_MODEL_UPDATE)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (backups):", exc)
        return ""


def keep_unsaved_work(scene=None) -> str:
    """Update without saving (task 0316): one backup of the work as it is now, when backups are on, and every backup
    the next start would offer for it marked as dealt with – the user chose not to keep these changes, so the start
    asks nothing (they stay in Fresing > Restore a backup…). A saved project: its backups newer than the saved file;
    a project never saved: the unsaved backups of this session. Returns the backup's path or ""."""
    if not settings()[0]:
        return ""
    path = make(scene, force=True, note=False, label=core.BEFORE_APP_UPDATE)
    project = bpy.data.filepath
    if project:
        mt = saved_mtime(project) or 0.0
        names = [b.path for b in project_backups(project) if b.mtime > mt]
    else:
        names = [b.path for b in core.listing(core.unsaved_folder(documents()), None)
                 if b.mtime >= _S.get("opened_at", 0.0)]
    if path:
        names.append(path)
    if names:
        try:
            core.mark_handled(state_path(), names)
        except OSError as exc:
            print("Fresing Render (backups): could not note the backup as dealt with:", exc)
    return path


# ---------------------------------------------------------------------------
# the question at the start
# ---------------------------------------------------------------------------

def offer() -> tuple:
    """(backup, saved_mtime) to ask about now, or (None, None). A saved project: its newest backup when it is newer
    than the file. No project: an unsaved project's backup from the last 24 h not dealt with yet."""
    project = bpy.data.filepath
    found = project_backups(project)
    if project:
        if other_user(project) is not None:          # their backups are their unsaved work: never offered here
            return None, None
        mt = saved_mtime(project)
        if mt is None:
            return None, None
        return core.newest_newer(found, mt, core.load_state(state_path())["handled"]), mt
    b = core.unsaved_offer(found, time.time(), core.load_state(state_path())["handled"])
    return b, None


def crash_offer() -> tuple:
    """Task 0448 (0455 row 2): (project, backup) when the session before this start did not end cleanly and the
    project open then has a backup newer than its saved file – asked at the start, before any project is open. Else
    (None, None)."""
    prev = _S.get("prev") or {}
    project = prev.get("project", "")
    if bpy.data.filepath or prev.get("ended", True) or not project or not os.path.isfile(project):
        return None, None
    if other_user(project) is not None or _still_running(prev.get("pid", 0)):
        return None, None             # (a second app window started while the first runs: nothing stopped)
    b = core.crash_offer(prev, project_backups(project), saved_mtime(project),
                         core.load_state(state_path())["handled"])
    return (project, b) if b is not None else (None, None)


def _still_running(pid) -> bool:
    """The app of that session still runs (another window of this user) – project_lock's check of a Blender."""
    try:
        pid = int(pid or 0)
        if not pid or pid == os.getpid():
            return False
        from . import project_lock
        return bool(project_lock._window_alive(pid))
    except Exception:  # noqa: BLE001
        return False


def restore_project(project: str, backup_path: str) -> str:
    """Open ``project`` with its backup (no project open yet – the start question after a sudden stop): the saved
    file is kept as a backup first, then the backup replaces it and the project opens."""
    if not os.path.isfile(backup_path) or not os.path.isfile(project):
        raise FileNotFoundError(backup_path if not os.path.isfile(backup_path) else project)
    if other_user(project) is not None:
        raise RuntimeError("someone else has this project open: open it later, or save the backup under another "
                           "name from Fresing > Restore a backup…")
    folder = os.path.dirname(backup_path)
    keep = core.free_name(folder, core.project_name(project),
                          datetime.fromtimestamp(saved_mtime(project) or time.time()), core.BEFORE_RESTORE)
    shutil.copy2(project, keep)          # the saved project, in case the backup was the wrong one
    _replace(backup_path, project)
    bpy.ops.wm.open_mainfile(filepath=project)
    return project


def note_session(project: str | None = None, ended: bool | None = None) -> dict:
    """Remember the open project / a clean end in the state file (never in a background run or a test without
    backups). Returns the session before."""
    if not enabled_here():
        return {"project": "", "ended": True}
    try:
        return core.note_session(state_path(), project=project, ended=ended)
    except OSError as exc:
        print("Fresing Render (backups): could not note the session:", exc)
        return {"project": "", "ended": True}


def _at_exit() -> None:
    """Python ends with the app (Quit, the window's X, an update's restart): a clean end. A killed app never gets
    here, so the next start knows to offer the project's backup."""
    note_session(ended=True)


def _welcome_open() -> bool:
    """Task 0496 (0483 B7 row 17): the backup question comes FIRST – it no longer waits for the welcome or What's new;
    ``welcome.py`` waits for the question (``question_open``)."""
    return False


def question_open() -> bool:
    """True while the start question is still to be asked, or was asked a moment ago (20 s): What's new and the
    welcome wait for it, so the questions come one at a time."""
    try:
        if not enabled_here():
            return False
        if not _S["asked"]:
            b, _mt = offer()
            _project, pb = crash_offer()
            return (b is not None and b.path not in _S["offered"]) or (pb is not None and pb.path not in _S["offered"])
        return bool(_S["shown"]) and time.time() - _S.get("shown_at", 0.0) < QUESTION_SECONDS
    except Exception:  # noqa: BLE001
        return False


def ask(force: bool = False) -> bool:
    """Show the start question when there is something to ask – ONE question (task 0448, 0440 row 25): at the start
    the work never saved and the backup of the project open when the app stopped come together; a backup already
    asked about in this session is not asked about again. Returns True when it was shown."""
    b, _mt = offer()
    project, pb = crash_offer()
    if b is not None and b.path in _S["offered"]:
        b = None
    if pb is not None and pb.path in _S["offered"]:
        project, pb = None, None
    if b is None and pb is None:
        return False
    scene = bpy.context.scene
    try:
        from . import workspaces
        if scene is not None and workspaces.locked(scene) and not force:
            return False
    except Exception:  # noqa: BLE001
        pass
    from . import welcome
    kw = welcome._window_override()
    if kw is None:
        return False
    try:
        with bpy.context.temp_override(**kw):
            _show(path=b.path if b is not None else "", project=project or "",
                  project_backup=pb.path if pb is not None else "")
        _S["shown"] = pb.path if pb is not None else b.path
        _S["shown_at"] = time.time()
        _S["offered"].update(x.path for x in (b, pb) if x is not None)
        return True
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (backups): could not ask:", exc)
        return False


def _show(**kw) -> None:
    """The question's window (a function of its own: the tests count the questions)."""
    bpy.ops.fresing.backup_offer("INVOKE_DEFAULT", **kw)


def _start_timer():
    """After a project opened (and once at the start for unsaved work): ask, when the welcome is out of the way."""
    try:
        if _S["asked"] or not enabled_here():
            return None
        wm = bpy.context.window_manager
        if wm is None or not wm.windows:
            return 1.0
        if _welcome_open():
            _S["start_wait"] += 1
            return 1.0 if _S["start_wait"] < 600 else None
        _S["asked"] = True
        ask()
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (backups):", exc)
    return None


def _schedule_question(first: float = 2.0) -> None:
    _S["asked"] = False
    _S["start_wait"] = 0
    if bpy.app.timers.is_registered(_start_timer):
        bpy.app.timers.unregister(_start_timer)
    if enabled_here():
        bpy.app.timers.register(_start_timer, first_interval=first)


# ---------------------------------------------------------------------------
# handlers
# ---------------------------------------------------------------------------

def restart_clock() -> None:
    _S["since"], _S["base"], _S["retry_at"] = time.time(), _S["changes"], 0.0


@persistent
def _on_change(_scene=None, _depsgraph=None):
    if not _S["saving"] and time.time() >= _S["quiet_until"]:
        _S["changes"] += 1


@persistent
def _on_save(_dummy=None):
    if _S["saving"]:
        return
    restart_clock()                      # a manual save restarts the 5 minutes
    try:                                 # an unsaved project saved as a project: its unsaved backups are dealt with
        if _S.get("was_unsaved") and bpy.data.filepath:
            folder = core.unsaved_folder(documents())
            mine = [b.path for b in core.listing(folder, None) if b.mtime >= _S.get("opened_at", 0)]
            if mine:
                core.mark_handled(state_path(), mine)
    except Exception:  # noqa: BLE001
        pass
    _S["was_unsaved"] = not bpy.data.filepath
    if bpy.data.filepath:
        note_session(project=bpy.data.filepath)


@persistent
def _on_load(_dummy=None):
    restart_clock()
    _S["opened_at"] = time.time()
    _S["was_unsaved"] = not bpy.data.filepath
    _S["start_mark"] = None
    note_session(project=bpy.data.filepath)          # task 0448: the project open now ('' = none)
    if bpy.data.filepath:
        _schedule_question()


_HANDLERS = (("depsgraph_update_post", _on_change), ("save_post", _on_save), ("load_post", _on_load))


def register() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    restart_clock()
    _S["opened_at"] = time.time()
    _S["was_unsaved"] = True
    if _S["prev"] is None:                # task 0448: once per app start – how the session before it ended
        _S["prev"] = note_session(ended=False)
        if enabled_here():
            atexit.register(_at_exit)
    if not bpy.app.background and not bpy.app.timers.is_registered(_timer):
        bpy.app.timers.register(_timer, first_interval=TICK, persistent=True)
    _schedule_question(first=3.0)        # unsaved work of a session that stopped (or the project of the command line)


def unregister() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    for fn in (_timer, _start_timer):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)


def today() -> date:
    return date.today()
