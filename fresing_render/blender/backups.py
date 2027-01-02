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
import hashlib
import marshal
import os
import shutil
import time
from datetime import date, datetime

import bpy
from bpy.app.handlers import persistent

from ..core import backups as core
from ..core import blend_file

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
    "disk": None,                        # task 0983: the project's file as this window opened or saved it
    "before": None,                      # task 0983: the file as it was before the save that runs now
    "save_failed": False,                # … and whether the last save reached the disk
    "own": [],                           # task 0983: the backups made here of the work that is open now
    "where": {},                         # task 0706: (project, backup folder) -> the folder its last backup went to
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


def temp_base() -> str:
    """Task 0706: Blender's own temp folder – where it writes its autosave files and quit.blend (Preferences > File
    Paths > Temporary Files, else the system's)."""
    import tempfile
    try:
        own = bpy.path.abspath(bpy.context.preferences.filepaths.temporary_directory or "")
    except Exception:  # noqa: BLE001
        own = ""
    return own if own and os.path.isdir(own) else tempfile.gettempdir()


def stand_in(path: str | None = None) -> bool:
    """Task 0706 (0663): is the open file only a stand-in for work never saved – a backup opened in Recovered
    projects, Blender's autosave or quit.blend? Then the first Save asks where, and outputs and backups go as for a
    project never saved."""
    path = bpy.data.filepath if path is None else path
    if not path:
        return False
    name = os.path.basename(path)
    if (core.autosave_pid(name) is None and name.lower() != core.QUIT and core.WORD not in name
            and os.path.normcase(os.path.basename(os.path.dirname(path))) != os.path.normcase(core.RECOVERED)):
        return False                                 # (every output asks: no folder lookups for a usual project)
    try:
        return core.is_stand_in(path, documents(), temp_base())
    except Exception:  # noqa: BLE001
        return False


def project_file() -> str:
    """The open project's file as outputs, backups and the session see it: '' for a project never saved and for a
    stand-in (``stand_in``)."""
    path = bpy.data.filepath
    return "" if not path or stand_in(path) else path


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
    from . import review_try
    if review_try.blocked(scene):                # task 0777: a backup never holds a tried value
        return "a try is open"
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
    if base and project_path and other_user(project_path) is None:      # task 0706: never-saved work stays here
        mine = core.custom_folder(base, project_path)
        if _fits(mine, project_path) and _try_write(mine):    # (a share may come back: no cache)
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


def shown_folder(project_path: str) -> str:
    """Task 0706 (0668 E 4): where this project's backups go, for the Settings page – never a probe or a folder made
    on drawing (an unreachable share would stall every redraw): the folder the last backup of this project went to,
    else the first choice as it would be tried."""
    key = (project_path, custom_base())
    got = _S["where"].get(key)
    if got:
        return got
    base = key[1]
    if base and project_path:
        return core.custom_folder(base, project_path)
    return core.folder_next_to(project_path) if project_path else core.unsaved_folder(documents())


def unsaved_name(scene=None) -> str:
    """Task 0291: a never-saved project's backups carry the name its first save proposes (the first model's)."""
    try:
        from . import project_name
        return core.unsaved_name(project_name.model_title(scene if scene is not None else bpy.context.scene))
    except Exception:  # noqa: BLE001 - a backup never fails over its name
        return core.UNSAVED_NAME


def project_size(project_path: str, folder: str) -> int:
    """How big a backup of it will be about: the saved file, or its newest backup where that is bigger (task 0983: a big
    model came in since the save)."""
    try:
        saved = os.path.getsize(project_path)
    except OSError:
        saved = 0
    found = core.listing(folder, core.project_name(project_path) if project_path else None) if folder else []
    return max(saved, found[0].size if found else 0)


_UNKNOWN_SPACE = 1 << 62


def _free(folder: str) -> int:
    try:
        return shutil.disk_usage(folder).free
    except OSError:
        return _UNKNOWN_SPACE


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

@persistent
def _forget_save(*_args):
    _S.pop("just_saved", None)


def _scene_state():
    """Scene properties can change by script without a dirty mark or a graph update.
    Refuse to reuse a save when the values cannot be compared by value."""
    def values(group):
        return {k: v.to_dict() if hasattr(v, "to_dict") else v for k, v in group.items()} if group else {}

    try:
        scenes = [(sc.session_uid, sc.name, sc.frame_current, values(sc), values(sc.bl_system_properties_get()))
                  for sc in bpy.data.scenes]
        # Direct ID-property edits (including object notes) need not tag Blender's
        # dependency graph. Store values, never live references into Blender.
        # Hash one object at a time. marshal v2 encodes primitive types by value
        # (no reference numbers). Nothing is deserialized or stored in the project.
        digest = hashlib.sha256(marshal.dumps(scenes, 2))
        for ob in bpy.data.objects:
            digest.update(marshal.dumps((ob.session_uid, tuple(ob.items())), 2))
        for text in bpy.data.texts:
            digest.update(marshal.dumps((text.session_uid, text.as_string()), 2))
        return _S["changes"], digest.digest()
    except (AttributeError, ReferenceError, TypeError, ValueError, RuntimeError):
        return None  # e.g. live datablock references


def _remember_save():
    """One backup in this turn of Blender's event loop, after a checked project save only."""
    disk = _S["disk"]
    if disk in (None, UNKNOWN) or not project_file():
        return
    state = _scene_state()
    if state is not None:
        if not bpy.app.timers.is_registered(_forget_save):
            bpy.app.timers.register(_forget_save, first_interval=0.0)
        _S["just_saved"] = disk, state


def _copy_saved(part):
    """Use only the bytes we checked after Save. A changed or unavailable file means
    Blender must write the open work instead. The caller still checks and publishes the part."""
    if "just_saved" not in _S:
        return False
    try:
        # Flush a pending edit (e.g. a script moved an object just before asking for a backup).
        bpy.context.view_layer.update()
        saved = _S.pop("just_saved", None)
        if not saved or bpy.data.is_dirty or save_failed():
            return False
        disk, state = saved
        project = project_file()
        if not project or disk != _S["disk"] or core.file_key(project) != disk[0] or state != _scene_state():
            return False
        shutil.copyfile(project, part)
        if core.checksum(part) == disk[3]:
            return True
    except (OSError, RuntimeError, ReferenceError, AttributeError):
        pass
    _away(part)
    return False


def _full_place(folder):
    """Keep live tiles in recovery copies if there is ample disk space. As in Blender autosave,
    a full tile takes precedence over the stored terrain. Normal project saves stay compact."""
    from . import maker_terrain as mt, make_place, queue
    terrains = mt._terrains()
    if not terrains or not all(coll.get(make_place.PART) and mt.META in coll for _, coll in terrains):
        return False
    mb, _ = queue._app_memory_mb()
    available = _free(folder)
    if not mb or available == _UNKNOWN_SPACE or available < max(2048, 2 * mb) * 1024**2:
        return False
    # Incomplete tiles still need the compact store. Never omit it in a damaged project.
    for scene, coll in terrains:
        t = mt.current(scene)
        tiles = mt._tile_map(coll)
        if t is None or any(not mt._full(tiles.get(key)) for key in t.tile_ids()):
            return False
    return True


def keeping_place():
    return _S.get("full_place", False)


def write_copy(path: str, again=None) -> str:
    """Save the open project's working state to ``path`` without changing the open project. Never over a file that is
    there (task 0983: a backup written over another one is that one's work gone); ``again()`` gives another name when a
    second window took this one meanwhile. Returns the path it got."""
    if os.path.lexists(path) and again is None:
        raise RuntimeError(f"{os.path.basename(path)} is already there")
    part = core.part_file(os.path.dirname(path))
    try:
        _away(part)
        copied = _copy_saved(part)
        _S["saving"] = True
        if not copied:
            _S["full_place"] = _full_place(os.path.dirname(part))
            extra = {"compress": True} if keeping_place() else {}
            result = bpy.ops.wm.save_as_mainfile(filepath=part, copy=True, relative_remap=False, check_existing=False, **extra)
            if "FINISHED" not in result or not os.path.isfile(part) or not os.path.getsize(part):
                raise RuntimeError(f"Blender could not save the backup to {path}")
            # A copied file was read back byte for byte against the already checked save.
            # A new Blender write can say FINISHED on a full disk and needs its own block check.
            wrong = blend_file.problem(part)
            if wrong:
                raise RuntimeError(f"the backup could not be written whole ({wrong}): is the disk full?")
        for i in range(5):
            try:
                core.place_new(part, path)
                break
            except FileExistsError:
                if again is None or i == 4:
                    raise RuntimeError(f"{os.path.basename(path)} is already there") from None
                path = again()
    finally:
        _S["saving"] = False
        _S.pop("full_place", None)
        _away(part)
    _S["own"].append(path)
    try:
        core.forget_handled(state_path(), path)
    except OSError as exc:
        print("Fresing Render (backups): could not note the new backup:", exc)
    return path


def make(scene=None, force: bool = False, now: datetime | None = None, note: bool = True, label: str = "",
         closing: bool = False) -> str:
    """Make one backup of the open project now (``force``: also when nothing changed and not due; the waits for a
    long job etc. still hold – not when the app is ``closing``: there is no later). ``label``: why it is made (``core.LABELS``; "" = the timer, "automatic"). Returns the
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
        from . import compat
        if not closing or getattr(scene, "fresing", None) is None or compat.blocked(scene):
            _S["last_reason"] = why
            return ""
    project = project_file()                         # task 0706: a stand-in counts as never saved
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
        path = write_copy(path, lambda: core.free_name(folder, name, when, label))
    except Exception as exc:  # noqa: BLE001 - a failed backup must never stop the work
        fb = core.fallback_folder(documents(), project) if project else ""
        path = ""
        if fb and folder != fb and _writable(fb):            # e.g. a path Windows finds too long: the app folder
            _FAILED.add(folder)
            folder = fb
            path = core.free_name(folder, name, when, label)
            try:
                path = write_copy(path, lambda: core.free_name(folder, name, when, label))
                _once(scene, "fallback:" + folder, f"Backups go to {folder} (next to the project: {exc})")
            except Exception as exc2:  # noqa: BLE001
                exc, path = exc2, ""
        if not path:
            _S["last_reason"] = f"could not save: {exc}"
            _once(scene, "error", f"A backup could not be saved: {exc}")
            return ""
    _S["seconds"] = time.perf_counter() - t0
    _S["since"], _S["base"], _S["last"] = time.time(), changes_before, path
    _S["where"][(project, custom_base())] = folder
    core.clean(folder, name, keep_last, days, when.date(), just_made=path, own=None if project else _S["own"])
    core.sweep_parts(folder)
    if note:
        _say(scene, f"Backup saved {when.strftime('%H:%M')}")
    return path


def after_make() -> None:
    """Let the first view draw before a waiting automatic save. Keep the original deadline and change count."""
    _S["retry_at"] = max(_S["retry_at"], time.time() + 2.)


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
    path = project_file() if project_path is None else project_path
    return core.all_backups(path, documents(), custom_base())


def saved_mtime(project_path: str) -> float | None:
    try:
        return os.path.getmtime(project_path) if project_path else None
    except OSError:
        return None


def state_path() -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), core.STATE_FILE)


def save_off(project: str = "") -> str:
    """Task 0983: why the project's own file must not be written now ("" = it may): wherever Save is off – a project
    opened read-only or from a newer app (``compat.blocked``), a value being tried, someone else has it open, a file that
    is read-only on the disk. ``project`` = '': only what holds for the open work."""
    from . import compat, review_try
    note = compat.blocked() or review_try.blocked()
    if note:
        return note
    if project and other_user(project) is not None:
        return "someone else has this project open: save your work under another name (File > Save As)"
    if project and os.path.isfile(project) and not os.access(project, os.W_OK):
        return f"{os.path.basename(project)} is read-only: save your work under another name (File > Save As)"
    return ""


def _disk(project: str):
    """Missing is distinct from unreadable. A sync can preserve every stat field."""
    try:
        st = os.stat(project)
    except (FileNotFoundError, NotADirectoryError, ValueError):
        return None
    digest = core.checksum(project)
    after = os.stat(project)
    if (st.st_size, st.st_ino, st.st_mtime_ns) != (after.st_size, after.st_ino, after.st_mtime_ns):
        raise OSError(f"{os.path.basename(project)} changed while it was being read")
    return core.file_key(project), st.st_size, st.st_mtime_ns, digest


UNKNOWN = ("?", 0, 0, None)                 # what lies on the disk is not certainly what is open


def _disk_now(project: str):
    try:
        return _disk(project) if project else None
    except OSError:
        return UNKNOWN


def _same_disk(a, b) -> bool:
    """A late timestamp from a server is harmless. Only the bytes prove equality."""
    return a not in (None, UNKNOWN) and b not in (None, UNKNOWN) and a[:2] == b[:2] and a[3] == b[3]


def _check_kept(project, now, kept):
    """Read back what we actually put aside and check again for a save during the copy."""
    if core.checksum(kept) != now[3]:
        raise RuntimeError(f"The copy of {os.path.basename(project)} differs from the original. Your project is as it was")
    if not _same_disk(_disk(project), now):
        raise RuntimeError(f"{os.path.basename(project)} was saved by someone else a moment ago. It is as they "
                           "saved it: open it again first")


def keep_changed(target: str) -> str:
    """Before a save over the open project's own file: somebody else saved it since it was opened here (they opened and
    closed it meanwhile): that version is kept as a backup "before Save", and the message says so. Returns its path, ""
    when the file is the one this window knows; raises when it cannot be kept."""
    if _S["saving"] or not target:
        return ""
    if not project_file() or core.file_key(target) != core.file_key(bpy.data.filepath):
        _S["before"] = _disk_now(target)          # Save As over another project
        return ""
    now = _S["before"] = _disk(target)            # one read for both preservation and rollback
    if now is None or _same_disk(now, _S["disk"]):
        return ""
    folder = target_folder(target)[0]
    if not folder:
        raise RuntimeError(f"{os.path.basename(target)} was changed on the disk since you opened it, and that version "
                           "could not be kept")
    kept = core.copy_new(target, core.free_name(folder, core.project_name(target), core.when_of(now[2] / 1e9),
                                                core.BEFORE_SAVE))
    _check_kept(target, now, kept)
    was = "as it was on the disk" if _S["disk"] in (None, UNKNOWN) else "changed by someone else since you opened it"
    _S["tell"] = (f"{os.path.basename(target)}, {was}, is kept as {os.path.basename(kept)} "
                  "(Fresing > Restore a backup…)")
    _S["disk"] = now                             # (kept: a save that fails and is tried again makes no second copy)
    return kept


def before_save(target: str) -> str:
    """Asked before every save: why it must not be written ("" = go on to keep_changed)."""
    if _S["saving"] or not target:
        return ""
    _forget_save()
    _S["save_failed"] = False
    _S["before"] = None
    s = getattr(bpy.context.scene, "fresing", None)
    if s is not None and s.last_message.startswith((NOT_SAVED, UNREAD)):
        s.last_message = ""                      # (it is stored in the project: not in the file that is whole again)
    if core.is_own_backup(target):
        return (f"Not saved: {os.path.basename(target)} is a backup and would be cleaned up with your work in it – use "
                "Save As… to keep it as a project")
    return ""


def save_failed() -> bool:
    """Did the last save not reach the disk? (Blender may have said FINISHED: ``_broken_save``.)"""
    return bool(_S["save_failed"])


def _open(path: str) -> None:
    """Open a project file in this window."""
    bpy.ops.wm.open_mainfile(filepath=path)


def _put(src: str, dst: str) -> None:
    """Copy ``src`` over ``dst`` through a temporary file next to it."""
    tmp = core.part_file(os.path.dirname(dst))
    try:
        shutil.copyfile(src, tmp)
        core.rename_soon(tmp, dst)
    finally:
        _away(tmp)


def _away(path: str) -> None:
    if os.path.lexists(path):
        try:
            os.remove(path)
        except OSError:
            pass


def _put_and_open(source: str, project: str, folder: str) -> tuple:
    """Task 0983: open ``project`` with the content of ``source``. The copy that takes the project's place is opened
    first by a second Blender (``open_check``): one that does not open changes nothing. The file it replaces is kept in
    ``folder`` as a backup "before Restore"; when the opening fails after all, that file is put back. Returns (the kept
    file's path or "", was that file the one this window opened or saved last)."""
    from . import open_check
    from ..core import compat as core_compat
    file = os.path.realpath(project) if os.path.islink(project) else project       # (a link stays a link)
    core.sweep_parts(os.path.dirname(file))
    tmp = core.part_file(os.path.dirname(file))
    kept, mine = "", False
    try:
        shutil.copyfile(source, tmp)
        if os.path.getsize(tmp) != os.path.getsize(source):
            raise RuntimeError(f"{os.path.basename(source)} could not be copied whole. Your project is as it was")
        wrong = open_check.problem(tmp)
        if wrong:
            raise RuntimeError(f"{os.path.basename(source)} does not open ({wrong}). Your project is as it was")
        if core_compat.is_newer(open_check.FORMAT[0]):
            raise RuntimeError(f"{os.path.basename(source)} was made by a newer Fresing Render: update the app first. "
                               "Your project is as it was")
        why = save_off(project)                  # (the look took some seconds: someone may have opened it)
        if why:
            raise RuntimeError(why)
        now = _disk(project)
        if now is not None:
            mine = _same_disk(now, _S["disk"])
            kept = core.copy_new(project, core.free_name(folder, core.project_name(project),
                                                         core.when_of(now[2] / 1e9), core.BEFORE_RESTORE))
            _check_kept(project, now, kept)
        elif _disk(project) is not None:
            raise RuntimeError(f"{os.path.basename(project)} was saved by someone else a moment ago. It is as they "
                               "saved it: open it again first")
        core.rename_soon(tmp, file)
    finally:
        _away(tmp)
    # the restored project is the newest: its backups are not "newer" any more – also when the backups' times come
    # from a file server's clock ahead of this PC's (``NEWER_MARGIN`` covers a disk that stores times in 2 s steps). Not
    # later than that: a backup made right after this one would look older than the project (task 0983, random order 40)
    newest = max((b.mtime for b in project_backups(project)), default=0.0)
    t = max(time.time(), newest)
    try:
        os.utime(file, (t, t))
    except OSError as exc:                       # a share that lets nobody set times: the project is restored all the same
        print("Fresing Render (backups): could not date the restored project:", exc)
    try:
        _open(project)
    except Exception as exc:
        if kept:
            try:
                _put(kept, file)
                shutil.copystat(kept, file)
            except OSError:
                raise RuntimeError(f"{exc}. {os.path.basename(project)} now holds the backup; your project as it was is "
                                   f"kept as {kept}") from exc
            if mine:
                _S["disk"] = _disk_now(project)
        raise
    return kept, mine


def restore(backup_path: str) -> str:
    """Keep the open work as a backup first. For a saved project the chosen backup
    replaces the project file and the project opens. An unsaved project: the backup is copied to
    ``Documents\\Fresing Render\\Recovered projects`` and opens from there. Returns the file that opened. Task 0983:
    refused wherever Save is off, and the project's file is replaced only by a backup that opens (``_put_and_open``)."""
    if not os.path.isfile(backup_path):
        raise FileNotFoundError(backup_path)
    project = project_file()
    why = save_off(project)
    if why:
        raise RuntimeError(why)
    folder = os.path.dirname(backup_path) if project else core.unsaved_folder(documents())
    if not project:
        os.makedirs(folder, exist_ok=True)
    name = core.project_name(project) if project else unsaved_name()

    def keep():
        return core.free_name(folder, name, datetime.now(), core.BEFORE_RESTORE)
    _forget_save()                      # always capture the live window before replacing a project
    kept = write_copy(keep(), keep)      # no cleanup here: it could remove the chosen backup
    if project:
        on_disk, mine = _put_and_open(backup_path, project, folder)
        if on_disk and mine:
            # Even a "clean" window can have scripted edits. Compare the two real copies.
            try:
                if core.checksum(kept) == core.checksum(on_disk):
                    _away(on_disk)
            except OSError:
                pass                     # uncertain: keep both
        return project
    target = _open_recovered(backup_path)
    _mark([backup_path, kept])           # neither is a crash to offer next time
    return target


def _mark(paths) -> None:
    """Note backups and autosaves as dealt with (after the work is open: one that did not open is asked about again)."""
    paths = [p for p in paths if p]
    try:
        if paths:
            core.mark_handled(state_path(), paths)
    except OSError as exc:
        print("Fresing Render (backups): could not note the backup as dealt with:", exc)


def open_unsaved(path: str) -> str:
    """Open the backup of work never saved as a new file (its first Save asks where) – whatever project is open here, it is
    not that one's (task 0983). Work that is open must be kept first (``keep_open_work``)."""
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    target = _open_recovered(path)
    _mark([path])
    return target


def is_unsaved_backup(path: str) -> bool:
    return bool(path) and core.file_key(os.path.dirname(path)) == core.file_key(core.unsaved_folder(documents()))


def recover_quit() -> set:
    """Blender's own Recover Last Session (its quit.blend). The file opens under its project's name but was never saved
    there: it counts as work that is not saved (closing asks, a backup is made), and what lies on the disk under that name
    is kept before the first Save writes over it (task 0983)."""
    res = bpy.ops.wm.recover_last_session()
    if "FINISHED" in res:
        _S["disk"] = UNKNOWN if bpy.data.filepath else None
        _not_saved("Recover Last Session")
    return res


def _not_saved(message: str) -> None:
    """Blender then knows that the open work is not in its file."""
    def push():
        try:
            wm = bpy.context.window_manager
            if bpy.app.background or not wm.windows:
                bpy.ops.ed.undo_push(message=message)
            else:
                with bpy.context.temp_override(window=wm.windows[0]):
                    bpy.ops.ed.undo_push(message=message)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render (backups):", exc)
        _S["changes"] += 1
        return None
    if bpy.app.background:
        push()
    else:
        bpy.app.timers.register(push, first_interval=0.3)


def _open_recovered(source: str) -> str:
    """Open a copy of work whose project is not there, or not certain, as a new file; no copy is left when it does not
    open."""
    target = _recovered_copy(source)
    try:
        _open(target)
    except Exception:
        _away(target)
        raise
    return target


def keep_open_work() -> str:
    """Task 0983: Recover Last Session opens another file in this window: work that is open and not saved is kept as a
    backup first (a project's with its backups, never-saved work in Documents). Returns its path ("" = nothing open that
    is not saved); raises when it cannot be kept – then nothing else is opened."""
    if not bpy.data.is_dirty:
        return ""
    why = save_off()
    if why:
        raise RuntimeError(f"the work that is open now is not saved. {why}")
    project = project_file()
    folder = target_folder(project)[0]
    if not folder:
        raise RuntimeError("the work that is open now is not saved, and no backup of it could be made: save it first")
    os.makedirs(folder, exist_ok=True)

    def keep():
        return core.free_name(folder, core.project_name(project) if project else unsaved_name(), datetime.now(),
                              core.BEFORE_RESTORE)
    return write_copy(keep(), keep)


def _recovered_copy(source: str) -> str:
    """Copy a backup or autosave of work never saved to ``Documents\\Fresing Render\\Recovered projects`` (a free
    name); its first Save asks where (task 0706)."""
    out = core.recovered_folder(documents())
    os.makedirs(out, exist_ok=True)
    stamp = core.when_of(os.path.getmtime(source)).strftime("%Y-%m-%d %H-%M")
    target = os.path.join(out, f"Recovered project {stamp}.blend")
    n = 2
    while os.path.lexists(target):
        target = os.path.join(out, f"Recovered project {stamp} ({n}).blend")
        n += 1
    return core.copy_new(source, target)


def open_autosave(path: str, project: str = "") -> str:
    """Task 0706 (0663): open Blender's own autosave of the last session. ``project``: the saved project it certainly
    holds (``core.autosave_project``) – the saved file is kept as a backup first, then the autosave replaces it and the
    project opens; no project, or not certain which: it opens as a recovered copy (its first Save asks where). Returns
    the file that opened."""
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    key = core.autosave_key(path, os.path.getmtime(path))
    if project and os.path.isfile(project):
        folder = target_folder(project)[0] or core.fallback_folder(documents(), project)
        os.makedirs(folder, exist_ok=True)
        target = restore_project(project, path, keep_folder=folder)
    else:
        target = _open_recovered(path)
    _mark([key])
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
    path = make(scene, force=True, note=False, label=core.BEFORE_APP_UPDATE, closing=True)
    project = project_file()
    if project:
        mt = saved_mtime(project) or 0.0
        names = [b.path for b in project_backups(project) if b.mtime > mt]
    else:
        names = list(_S["own"])                      # (not another window's: task 0983)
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
    if stand_in():                                   # task 0706: a recovered copy is not a project of its own
        return None, None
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


def autosave_offer(at_start: bool = True):
    """Task 0706 (0663): after a session that did not end cleanly, Blender's own autosave of that app (by its process
    number) when it is newer than the app's newest backup of the work and than the saved project: (path, closed at),
    else None. ``closed at`` = Blender's crash file's time when there is one, else the autosave's."""
    prev = _S.get("prev") or {}
    pid = prev.get("pid", 0)
    if (at_start and bpy.data.filepath) or prev.get("ended", True) or not pid or _still_running(pid):
        return None
    found = core.autosaves(temp_base(), pid)
    if not found:
        return None
    path, mt = found[0]
    if core.autosave_key(path, mt) in set(core.load_state(state_path())["handled"]):
        return None
    project = prev.get("project", "")            # (whether it holds that project's work: ``autosave_project``)
    if project and os.path.isfile(project):
        if other_user(project) is not None:
            return None
        mine = project_backups(project)
        saved = saved_mtime(project)
    else:
        mine = core.listing(core.unsaved_folder(documents()), None)
        saved = None
    newest = mine[0].mtime if mine else None
    if not core.autosave_newer(mt, newest, saved):
        return None
    return path, core.crash_time(temp_base(), mt) or mt


def autosave_project(path: str) -> str:
    """Task 0983: the saved project (there now) an autosave of the last session certainly holds, else ''."""
    try:
        project = core.autosave_project(_S.get("prev") or {}, path, os.path.getmtime(path))
    except OSError:
        return ""
    return project if project and os.path.isfile(project) else ""


def last_work():
    """The first of ``last_works``, or None."""
    return next(iter(last_works()), None)


def last_works() -> list:
    """Task 0706 (0663): the newest copy of the last session's work when Blender's quit.blend is not there – the
    splash's Recover Last Session. (kind, path, project, mtime): kind "autosave" (Blender's, of any app – the newest),
    "project" (the app's backup of the project open then, newer than its saved file) or "unsaved" (work never saved,
    from the last 24 h); newest first. An autosave's project is '' when it is not certain (task 0983)."""
    prev = _S.get("prev") or {}
    project = prev.get("project", "")
    if not (project and os.path.isfile(project)) or other_user(project) is not None:
        project = ""
    pid = prev.get("pid", 0)
    mine = core.autosaves(temp_base(), pid) if pid else []
    found = []
    if mine:
        found.append(("autosave", mine[0][0], autosave_project(mine[0][0]) if project else "", mine[0][1]))
    elif not project:
        others = core.autosaves(temp_base())
        if others and time.time() - others[0][1] <= core.UNSAVED_HOURS * 3600:
            found.append(("autosave", others[0][0], "", others[0][1]))
    if project:
        b = core.newest_newer(project_backups(project), saved_mtime(project) or 0.0)
        if b is not None:
            found.append(("project", b.path, project, b.mtime))
        if found and found[0][0] == "autosave" and found[0][3] <= (saved_mtime(project) or 0.0) + core.NEWER_MARGIN:
            found.pop(0)                  # the saved project is newer than its autosave
    else:
        u = core.listing(core.unsaved_folder(documents()), None)
        if u and time.time() - u[0].mtime <= core.UNSAVED_HOURS * 3600:
            found.append(("unsaved", u[0].path, "", u[0].mtime))
    return sorted(found, key=lambda x: x[3], reverse=True)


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


def restore_project(project: str, backup_path: str, keep_folder: str = "") -> str:
    """Open ``project`` with its backup (no project open yet – the start question after a sudden stop): the saved
    file is kept as a backup first (in the backup's folder, or ``keep_folder``), then the backup replaces it and the
    project opens."""
    if not os.path.isfile(backup_path) or not os.path.isfile(project):
        raise FileNotFoundError(backup_path if not os.path.isfile(backup_path) else project)
    if other_user(project) is not None:
        raise RuntimeError("someone else has this project open: open it later, or save the backup under another "
                           "name from Fresing > Restore a backup…")
    if not os.access(project, os.W_OK):
        raise RuntimeError(f"{os.path.basename(project)} is read-only: the backup stays in Fresing > Restore a backup…")
    _put_and_open(backup_path, project, keep_folder or os.path.dirname(backup_path))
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
    if _S.get("passed_on") or not enabled_here():
        return
    try:                                         # task 0983: another window of this app may still run
        if core.last_session_of(core.load_state(state_path()))["pid"] != os.getpid():
            return                               # it noted its project after us
        prev = _S.get("prev") or {}
        if prev.get("project") and not prev.get("ended", True) and _still_running(prev.get("pid", 0)):
            core.put_session(state_path(), prev)
            return
    except OSError as exc:
        print("Fresing Render (backups): could not note the session:", exc)
    note_session(ended=True)


def keep_session() -> None:
    """Task 0821: the app could not be opened again: this session goes on, with a clean end of its own."""
    from . import project_lock
    project_lock.take_back()
    if _S.pop("passed_on", None):
        note_session(project=project_file(), ended=False)


def pass_on_session() -> None:
    """Task 0821: this start only opens the app again after a crash (``app_layout``): the next one must see the session
    that crashed, not this one – it asks the question about its backups.

    Task 0832: it also lets the project go. The next app is started before this one has closed, and on a slow PC it
    looked first: the project was "in use" by this closing window, so no question about its backups came."""
    from . import project_lock
    project_lock.hand_over()
    if not enabled_here() or _S["prev"] is None:
        return
    try:
        core.put_session(state_path(), _S["prev"])
        _S["passed_on"] = True
    except OSError as exc:
        print("Fresing Render (backups): could not pass the last session on:", exc)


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
            auto = autosave_offer()
            return ((b is not None and b.path not in _S["offered"]) or (pb is not None and pb.path not in _S["offered"])
                    or (auto is not None and auto[0] not in _S["offered"]))
        return bool(_S["shown"]) and time.time() - _S.get("shown_at", 0.0) < QUESTION_SECONDS
    except Exception:  # noqa: BLE001
        return False


def ask(force: bool = False) -> bool:
    """Show the start question when there is something to ask – ONE question (task 0448, 0440 row 25): at the start
    the work never saved and the backup of the project open when the app stopped come together; a backup already
    asked about in this session is not asked about again. Returns True when it was shown."""
    b, _mt = offer()
    project, pb = crash_offer()
    auto = autosave_offer()                          # task 0706: Blender's own autosave, newer than both
    if b is not None and b.path in _S["offered"]:
        b = None
    if pb is not None and pb.path in _S["offered"]:
        project, pb = None, None
    if auto is not None and auto[0] in _S["offered"]:
        auto = None
    if b is None and pb is None and auto is None:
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
            kw = {"path": b.path if b is not None else "", "project": project or "",
                  "project_backup": pb.path if pb is not None else ""}
            if auto is not None:
                kw.update(autosave=auto[0], closed_at=float(auto[1]), autosave_project=autosave_project(auto[0]))
            _show(**kw)
        _S["shown"] = auto[0] if auto is not None else (pb.path if pb is not None else b.path)
        _S["shown_at"] = time.time()
        _S["offered"].update(x.path for x in (b, pb) if x is not None)
        if auto is not None:
            _S["offered"].add(auto[0])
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
        from . import app_layout
        if app_layout.opening():           # task 0821: this start only opens the app again; that one asks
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
    _forget_save()                      # even changes inside the timer's quiet period count here
    if not _S["saving"] and time.time() >= _S["quiet_until"]:
        _S["changes"] += 1


NOT_SAVED, UNREAD = "NOT SAVED: ", "The save could not be checked: "


def _rescue(project: str) -> str:
    """A copy of the open work in Documents, when its own place could not take it: Blender's own "Save changes before
    closing?" goes on to the next project or closes the app, whatever the save did. Listed and offered as this project's
    newest backup. Returns its path, "" when that cannot be written either."""
    folder = core.fallback_folder(documents(), project)
    try:
        os.makedirs(folder, exist_ok=True)
        core.sweep_parts(folder)

        def name():
            return core.free_name(folder, core.project_name(project), datetime.now())
        return write_copy(name(), name)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render (backups): the work could not be kept in Documents either:", exc)
        return ""


def _broken_save(path: str) -> bool:
    """Task 0983: on a full disk Blender says "saved" for a project file that stops half way. Then the file as it was saved
    last (Blender's own ``.blend1``) goes back in its place, and the message says that nothing was saved. A file that only
    cannot be read back now is left alone: it may be whole."""
    if not path:
        return False
    name, put_back, wrong, away = os.path.basename(path), False, "", ""
    try:
        wrong = blend_file.damage(path, seconds=3.0)
    except OSError as exc:
        away = exc.strerror or str(exc)
    if not wrong and not away:
        return False
    if wrong:
        was = _S["before"]
        try:
            if was not in (None, UNKNOWN) and was[0] == core.file_key(path) and core.checksum(path + "1") == was[3]:
                core.rename_soon(path + "1", path)
                put_back = True
        except OSError as exc:
            print("Fresing Render (backups): could not put the saved file back:", exc)
    _S["disk"] = UNKNOWN if away else _disk_now(path)
    _S["save_failed"] = True
    _S["changes"] += 1
    _not_saved("Not saved")
    kept = _rescue(path)
    kept = f"Your work is kept as {kept}. " if kept else ""
    if away:
        text = (f"{UNREAD}{name} cannot be read now ({away}). It may be whole. {kept}Save again, or use Save As…")
    else:
        text = (f"{NOT_SAVED}{name} could not be written whole ({wrong}) – is the disk full? "
                + ("The file is as it was before. " if put_back else "") + kept
                + "Make room and save again, or use Save As…")
    _say(bpy.context.scene, text)
    _warn(text)
    return True


def _warn(text: str) -> None:
    """A small window with a plain message (from a timer: also after Blender's own save)."""
    if bpy.app.background:
        return

    def show():
        try:
            win = next(iter(bpy.context.window_manager.windows), None)
            if win is not None:
                def draw(menu, _context):
                    for line in text.split(". "):
                        menu.layout.label(text=line)
                with bpy.context.temp_override(window=win, screen=win.screen):
                    bpy.context.window_manager.popup_menu(draw, title="Not saved", icon="ERROR")
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render (backups):", exc)
        return None
    bpy.app.timers.register(show, first_interval=0.2)


@persistent
def _on_save(filepath=None, *_args):
    _forget_save()
    if _S["saving"]:
        return
    if isinstance(filepath, str) and filepath and (
            not bpy.data.filepath or core.file_key(filepath) != core.file_key(bpy.data.filepath)):
        return                           # task 0983: a copy (the render queue's): the project itself is not saved by it
    disk = _disk_now(bpy.data.filepath)
    if _broken_save(bpy.data.filepath):
        return
    restart_clock()                      # a manual save restarts the 5 minutes
    # A sync during the block check must not become our saved state.
    _S["disk"] = disk if _same_disk(disk, _disk_now(bpy.data.filepath)) else UNKNOWN
    said = _S.pop("tell", "")
    if said:
        _say(bpy.context.scene, said)
    try:                                 # an unsaved project saved as a project: its unsaved backups are dealt with
        if _S.get("was_unsaved") and project_file():
            mine = list(_S["own"])       # (not another window's: task 0983)
            if mine:
                core.mark_handled(state_path(), mine)
            _S["own"] = []
    except Exception:  # noqa: BLE001
        pass
    _S["was_unsaved"] = not project_file()
    if project_file():
        note_session(project=project_file())
        _remember_save()


@persistent
def _on_load(_dummy=None):
    _forget_save()
    restart_clock()
    _S["disk"] = _disk_now(bpy.data.filepath)
    _S["save_failed"] = False
    _S["own"] = []
    _S["opened_at"] = time.time()
    _S["was_unsaved"] = not project_file()
    _S["start_mark"] = None
    note_session(project=project_file())             # task 0448: the project open now ('' = none, or a stand-in)
    if project_file():
        _schedule_question()


_HANDLERS = (("depsgraph_update_post", _on_change), ("save_post", _on_save), ("load_post", _on_load),
             ("undo_pre", _forget_save), ("redo_pre", _forget_save), ("save_post_fail", _forget_save))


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
    _forget_save()
    for fn in (_timer, _start_timer, _forget_save):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)


def today() -> date:
    return date.today()
