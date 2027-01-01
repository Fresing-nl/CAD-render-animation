"""Render queue: stills and animations rendered by a separate Blender in the background.

Starting the queue saves a copy of the project with the jobs into a queue folder
(next to the renders) and starts ``queue_runner.py`` in a background Blender. The
runner keeps going when the app is closed, so a queue can run overnight. It
writes ``status.json``; the app reads it every few seconds while it is open.

    <render folder>/_queue/<time>/
        <project>.blend   copy of the project at the moment the queue started
        queue.json        the jobs
        status.json       written by the runner
        stop              created by the Stop button
        log.txt           runner output

Task 0515 (user tests V9): ONE queue for the PC. In the app (``pc_mode()``) the jobs live in
``<config>/fresing_queue/queue.json`` (``core/queue_store.py``), with every project's jobs in one list; a project's
``scene.fresing.queue`` is only the list as shown (``pull`` fills it, ``push`` hands its own removals and undo back).
Each job carries its project's file and a copy of the project made when it was added (``snapshot``); the renderer's
folders are ``<config>/fresing_queue/runs/<time>/``. A later start is kept when projects are opened or closed, and
when the app closes (``at_exit`` / ``spawn_waiting``: the renderer is started then and waits for the time).
In a background Blender (tests, the PC check, the self-test) each open file keeps its own queue as before, unless a
test turns the PC queue on (``use_store``).
"""

from __future__ import annotations

import contextlib
import errno
import functools
import hashlib
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from types import SimpleNamespace

import bpy

from ..core import picture_file, video_file
from ..core import render_pace as RP
from ..core import queue_store as qs
from ..core import queue_words as qw
from ..server.parts import OUTSIDE
from . import render, server_link

RUNNER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "queue_runner.py")
PACKAGE = __package__.rsplit(".", 1)[0]
_POLL_SECONDS = 2.0


class Stopped(Exception):
    """The job stopped; its text, when it has one, says why (task 0849: the disk is full)."""


# ---------------------------------------------------------------------------
# the PC's one queue (task 0515)
# ---------------------------------------------------------------------------

_MODE = {"pc": None, "path": ""}           # use_store() in tests; None = by itself (the app: on)
_SESSION = uuid.uuid4().hex[:8]
_MIRRORED: set = set()                     # job ids the shown list held after its last pull
_PULLED = {"stamp": None, "scene": ""}
_DIRTY: set = set()                        # projects with jobs added since their last copy
_IDENT = {"last": "", "uid": ""}           # the open project's key at its load / last save; an unsaved one's own id
_REMOVED_HERE: set = set()                 # task 0551a: job ids this app took out (an undo of that may bring one back)
_RUN = {"last": None}                      # the store's run as last read (kept while the file is busy)
_EXE = {"path": ""}                        # Blender's program, kept for when the app closes (no bpy then)
_EXTRA: dict = {}                          # task 0534: job id -> an INSTRUCTIONS job's plain data (view, steps, form)
_ADDED: list = []                          # task 0852g: job ids this app added (a lesson's go when the app closes)
_GUESS: dict = {}                          # task 0852g: job id -> (what it was for, s) measured at Start queue
_EXPECT: dict = {}                         # task 0852g: job id -> (monotonic time, s | None) as last worked out
_EXPECT_SENT: dict = {}                    # task 0852g: job id -> what this app wrote into the PC queue
_PACES: dict = {}                          # task 0567: job id -> the graphics-card limits it was given (this app)


# 1013e. Blender writes even SKIP_SAVE collections, and libraries.write (Copy)
# and recovery files bypass save_pre. A PC row in the scene is only an anonymous
# handle for the UIList and Blender undo. Its contents live here until load.
_ROWS: dict = {}
_SLOTS: dict = {}            # current handle per job, reused across moves and list rebuilds
_SAVING: dict = {}
_LOCAL_CHANGES: set = set()  # jobs added or removed here since opening this file


class QueueRow:
    """The same row API for the PC panel and a background project's own saved jobs."""

    def __getattribute__(self, key):
        if key in type(self).__annotations__:
            row = _ROWS.get(self.get("_queue_slot"))
            if row is not None:
                return getattr(row, key)
        value = super().__getattribute__(key)
        if key == "project" and not value and not pc_mode():
            return project_ident()      # a project-only row follows its file through Save As and moves
        return value

    def __setattr__(self, key, value):
        if key in type(self).__annotations__:
            row = _ROWS.get(self.get("_queue_slot"))
            if row is not None:
                # Blender undoes a rename or a change to the shot by restoring
                # the previous handle. Progress updates need no undo history.
                if key in (*qs.SPEC_KEYS, "piece_first", "piece_last") and getattr(row, key) != value:
                    row = SimpleNamespace(**vars(row))
                    self["_queue_slot"] = _remember(row.job_id, row)
                setattr(row, key, value)
                return
        super().__setattr__(key, value)


def _remember(jid, values):
    slot = _SLOTS[jid] = uuid.uuid4().hex
    _ROWS[slot] = values
    return slot


def _new_row(s, jid):
    row = s.queue.add()
    if not pc_mode():
        return row
    if jid not in _SLOTS:
        _remember(jid, SimpleNamespace(**{key: getattr(row, key) for key in type(row).__annotations__}))
    row["_queue_slot"] = _SLOTS[jid]
    return _ROWS[_SLOTS[jid]]


def before_save():
    """Leave no panel rows in any local scene, even for an automatic backup."""
    for scene in bpy.data.scenes:
        if scene.library is not None:
            continue
        s = scene.fresing
        if pc_mode():
            slots = [j.get("_queue_slot") for j in s.queue]
            if slots or s.queue_dir or s.queue_pid:
                _SAVING[scene.session_uid] = slots, s.queue_dir, s.queue_pid
                s.queue.clear()
                s.property_unset("queue_dir")
                s.property_unset("queue_pid")
        else:
            _discard_foreign(scene)


def after_save():
    """Restore the same view even when Save failed or the store is busy. Never push an empty view."""
    if not _SAVING:
        return
    try:
        for scene in bpy.data.scenes:
            if scene.session_uid not in _SAVING:
                continue
            slots, folder, pid = _SAVING[scene.session_uid]
            s = scene.fresing
            if folder:
                s.queue_dir = folder
            if pid:
                s.queue_pid = pid
            for slot in slots:
                if slot in _ROWS:
                    s.queue.add()["_queue_slot"] = slot
    except Exception:
        # A partial restore cannot count as Remove. Repopulate at the next poll.
        _MIRRORED.clear()
        _PULLED.update(stamp=None, scene="")
        raise
    finally:
        _SAVING.clear()


def _discard_foreign(scene):
    """Background projects keep their own rows, including old ones without a project."""
    jobs = scene.fresing.queue
    for i in reversed(range(len(jobs))):
        job = jobs[i]
        if job.get("_queue_slot"):
            jobs.remove(i)
        elif job.is_property_set("project"):
            if job.project and not qs.same_project(job.project, project_ident()):
                jobs.remove(i)
            else:
                job.property_unset("project")


def loaded():
    """An old mirror is never a source of jobs, even if queue.json is temporarily busy."""
    _SAVING.clear()
    _ROWS.clear()
    _SLOTS.clear()
    for scene in bpy.data.scenes:
        if scene.library is None:
            if pc_mode():
                scene.fresing.queue.clear()
                scene.fresing.property_unset("queue_dir")
                scene.fresing.property_unset("queue_pid")
            else:
                _discard_foreign(scene)


def use_store(path: str = "", pc: bool | None = True) -> None:
    """Tests: the PC queue in ``path`` (pc=None, path='': back to the default)."""
    _MODE.update(pc=pc, path=path)
    _MIRRORED.clear()
    _REMOVED_HERE.clear()
    _LOCAL_CHANGES.clear()
    _PULLED.update(stamp=None, scene="")
    _RUN["last"] = None


def pc_mode() -> bool:
    """One queue for the whole PC: in the app always; in a background Blender only when a test asks for it."""
    if _MODE["pc"] is not None:
        return bool(_MODE["pc"])
    return not bpy.app.background             # FRESING_QUEUE_STORE (real-app tests) only moves its file


def store_path() -> str:
    if _MODE["path"]:
        return _MODE["path"]
    env = os.environ.get("FRESING_QUEUE_STORE")
    if env:
        return env
    if _MODE.get("default"):                     # worked out once (when Python ends, bpy cannot be asked)
        return _MODE["default"]
    try:
        cfg = bpy.utils.user_resource("CONFIG")
    except Exception:  # noqa: BLE001
        cfg = ""
    if not cfg:
        import tempfile
        cfg = tempfile.gettempdir()
    _MODE["default"] = os.path.join(cfg, "fresing_queue", "queue.json")
    return _MODE["default"]


def register_runtime() -> None:
    """At the add-on's start: what at_exit needs once bpy is gone; the window's note for the renderer (task 0703)."""
    _EXE.update(path=bpy.app.binary_path or "", background=bool(bpy.app.background))
    if pc_mode():
        store_path()
        apps_dir()
        if not bpy.app.background and not bpy.app.timers.is_registered(_app_tick):
            bpy.app.timers.register(_app_tick, first_interval=1.0, persistent=True)
        if not bpy.app.background:
            # Blender turns the add-ons off before Python ends (their unregister takes handlers.py's exit step away):
            # the note's own exit step stays, so a closed window leaves no note behind (measured, task 0703)
            import atexit
            atexit.unregister(drop_app)
            atexit.register(drop_app)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0703 (review 0668 H1): the renderer asks the open windows before it sleeps or shuts the PC down. Blender does
# not answer Windows' "may I close?", so a shut-down would close this window with unsaved work without a question.
# Every few seconds this window writes whether it has unsaved work or a long job running (core/render_pace.py).
# ---------------------------------------------------------------------------------------------------------------------

APP_TICK = 5.0                               # s between two looks (the note is written when it changed, or every
_APP = {"last": None, "at": 0.0, "dir": ""}  # RP.APP_EVERY s: a note older than RP.APP_STALE keeps the PC on)


def apps_dir() -> str:
    """The folder of the open windows' notes, beside the PC queue's file (worked out once: at exit bpy is gone)."""
    if not _APP["dir"] or _MODE["path"] or os.environ.get("FRESING_QUEUE_STORE"):
        _APP["dir"] = os.path.join(os.path.dirname(store_path()), RP.OPEN_APPS)
    return _APP["dir"]


def app_pid() -> int:
    """This window's pid for the renderer: it must find this window's note before a shut-down (0 in a background
    Blender, which has no window and writes no note)."""
    return 0 if bpy.app.background or not pc_mode() else os.getpid()


def app_state() -> tuple[bool, str, str]:
    """(unsaved work, the long job running or '', the project's file) of this window."""
    dirty = bool(bpy.data.is_dirty)
    busy = ""
    try:
        if bpy.app.is_job_running("RENDER"):
            busy = "a render (F12)"
        elif bpy.app.is_job_running("OBJECT_BAKE"):
            busy = "a bake"
    except Exception:  # noqa: BLE001
        pass
    if not busy:
        try:
            busy = busy_job(bpy.context.scene)
        except Exception:  # noqa: BLE001
            busy = ""
    return dirty, busy, bpy.data.filepath


def note_app(force: bool = False) -> bool:
    """Write this window's note when it changed (or a minute went by, or ``force``). True when written."""
    if not pc_mode():
        return False
    state = app_state()
    now = time.time()
    if not force and state == _APP["last"] and now - _APP["at"] < RP.APP_EVERY:
        return False
    if RP.write_app_note(apps_dir(), os.getpid(), *state, now=now):
        _APP.update(last=state, at=now, fails=0)
        return True
    _APP["fails"] = _APP.get("fails", 0) + 1     # the renderer reads it right now: the next look writes it
    if _APP["fails"] == 6:                       # half a minute of refusals: say so once (the PC then stays on)
        print("Fresing Render: the note for the render queue could not be written in", apps_dir(), flush=True)
    return False


def _app_tick():
    try:
        note_app()
    except Exception:  # noqa: BLE001 - a look that failed: the next one tries again
        pass
    return APP_TICK


def drop_app() -> None:
    """The window closes (at exit; no bpy needed)."""
    if _APP["dir"]:
        RP.drop_app_note(_APP["dir"], os.getpid())


def runs_root() -> str:
    return os.path.join(os.path.dirname(store_path()), "runs")


def project_ident(create: bool = False) -> str:
    """The open project's key in the PC queue: its file, or '<unsaved …>' until it is saved. Task 0551a (review 0551,
    0515 #1): every unsaved project has a key of its own – made at its first job (``create``) and forgotten when
    another project (or File > New) is opened – so a second unsaved project never takes the first one's jobs, nor
    points them at its own copy. Kept in this app, not in the scene: an undo of that first Add would take it away."""
    if bpy.data.filepath:
        return os.path.abspath(bpy.data.filepath)
    if not _IDENT["uid"] and create:
        _IDENT["uid"] = f"{_SESSION}-{uuid.uuid4().hex[:8]}"
        _IDENT["last"] = f"{qs.UNSAVED}{_IDENT['uid']}>"
    return f"{qs.UNSAVED}{_IDENT['uid'] or _SESSION + '-none'}>"


def _model_stem(scene) -> str:
    stem = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
    if not stem and scene is not None:          # not saved yet: name the renders after the model
        from . import build
        roots = build.model_roots(scene)
        src = roots[0].get(build.PROP_SOURCE, "") if roots else ""
        stem = os.path.splitext(os.path.basename(src))[0]
    return stem or "project"


def is_own(scene, job) -> bool:
    """The job belongs to the open project (rows of other projects are shown, never edited from here)."""
    if not pc_mode():
        return True
    proj = getattr(job, "project", "") if not isinstance(job, dict) else job.get("project", "")
    return not proj or qs.same_project(proj, project_ident())


def project_label(job) -> str:
    """The name of a job's project in the list ("crane", "unsaved project")."""
    proj = job.get("project", "") if isinstance(job, dict) else getattr(job, "project", "")
    if not proj:
        return qs.project_name(bpy.data.filepath)
    stored = store_job(job.get("id") if isinstance(job, dict) else job.job_id) if pc_mode() else None
    return qs.project_name(proj, (stored or {}).get("name", ""))


_SEVERAL = {"key": None, "yes": False}


def several_projects(scene) -> bool:
    """The list holds jobs of more than one project (then every row names its project). Worked out once per list
    (task 0551a: every row asks it – it walked the whole list per row)."""
    s = scene.fresing
    key = (scene.name, len(s.queue), _PULLED["stamp"], s.queue[0].job_id if len(s.queue) else "")
    if _SEVERAL["key"] != key:
        _SEVERAL.update(key=key, yes=len({qs.project_key(j.project) for j in s.queue}) > 1)
    return _SEVERAL["yes"]


def store_job(job_id: str):
    """A job as the PC queue has it, read-only (None outside the PC queue, when it is not there, or the file is
    busy)."""
    if not pc_mode():
        return None
    try:
        return qs.lookup(store_path(), job_id)
    except qs.Busy:
        return None


def client_view(scene) -> bool:
    """The Client view's lock is on in this project (task 0551a, review 0551 0515 #7: there the queue's buttons act on
    this project's own jobs only)."""
    if not pc_mode() or scene is None:
        return False
    try:
        from . import lock, workspaces
        return bool(lock.ON[0]) and bool(workspaces.locked(scene))
    except Exception:  # noqa: BLE001
        return False


def may_change(scene, job) -> bool:
    """Can this job be removed, moved, started or stopped from here? Any project's – except in the Client view, which
    touches only its own project's jobs."""
    return not client_view(scene) or is_own(scene, job)


CLIENT_WORDS = "In the Client view only this project's own jobs can be changed – this one is another project's"


def _job_dict(scene, job) -> dict:
    """A row of the open project as the PC queue keeps it: what it renders, where, and the project's name."""
    from . import locations
    ident = job.project or project_ident()
    return {"id": job.job_id, "project": ident, "name": qs.project_name(ident, _model_stem(scene)),
            "session": _SESSION, "kind": job.kind, "shot": job.shot, "animation": job.animation,
            "camera": job.camera, "quality": job.quality, "watermark": bool(job.watermark), "scheme": job.scheme,
            "piece": [job.piece_first, job.piece_last] if job.piece_first else [], "label": job.label,
            "size": list(job_size(scene, job) or []) or None, "out_dir": _out_dir(scene),
            "finished_dir": render.finished_dir(scene), "also_dir": locations.also_dir(scene),
            "status": job.status, "progress": float(job.progress),
            "message": job.message, "output": job.output,
            **({"pace": _PACES[job.job_id]} if job.job_id in _PACES else {}),
            **({"instructions": _EXTRA[job.job_id]} if job.job_id in _EXTRA else {})}


def _row_dict(job) -> dict:
    """A row of an older project's own queue, for moving it into the PC queue."""
    return {"id": job.job_id, "kind": job.kind, "shot": job.shot, "animation": job.animation, "camera": job.camera,
            "quality": job.quality, "watermark": bool(job.watermark), "scheme": job.scheme,
            "piece": [job.piece_first, job.piece_last] if job.piece_first else [], "label": job.label,
            "status": job.status, "progress": float(job.progress), "message": job.message, "output": job.output}


def _fill(row, j: dict) -> None:
    """One shown row from the PC queue (set only what differs: the panel draws from these)."""
    piece = j.get("piece") or [0, 0]
    vals = {"job_id": j["id"], "kind": j.get("kind", "STILL"), "label": j.get("label", ""), "shot": j.get("shot", ""),
            "camera": j.get("camera", ""), "animation": j.get("animation", ""), "quality": j.get("quality", ""),
            "status": j.get("status", "WAITING"), "progress": float(j.get("progress", 0.0)),
            "message": j.get("message", ""), "output": j.get("output", ""), "watermark": bool(j.get("watermark")),
            "scheme": j.get("scheme", ""), "piece_first": int(piece[0]) if piece else 0,
            "piece_last": int(piece[1]) if len(piece) > 1 else 0, "project": j.get("project", "")}
    for k, v in vals.items():
        try:
            if getattr(row, k) != v:
                setattr(row, k, v)
        except (TypeError, ValueError):
            pass


def pull(scene, force: bool = False) -> bool:
    """The shown list = the PC queue (every project's jobs, in their order). True when it changed."""
    if not pc_mode() or scene is None or _SAVING:
        return False
    path = store_path()
    stamp = qs.stamp(path)
    if not force and _PULLED["stamp"] == stamp and _PULLED["scene"] == scene.session_uid:
        return False
    try:
        data = qs.view(path)                       # task 0551a: read-only, no copy; a busy file keeps the list
    except qs.Busy:
        return False
    note = qs.take_note(path)
    if note:
        scene.fresing.last_message = note
    s = scene.fresing
    sel = s.queue[s.queue_index].job_id if 0 <= s.queue_index < len(s.queue) else ""
    ids = [j["id"] for j in data["jobs"]]
    if [r.job_id for r in s.queue] != ids or any(r.get("_queue_slot") not in _ROWS for r in s.queue):
        s.queue.clear()
        for j in data["jobs"]:
            _fill(_new_row(s, j["id"]), j)
    else:
        for row, j in zip(s.queue, data["jobs"]):
            slot = _SLOTS[j["id"]] = row["_queue_slot"]
            _fill(_ROWS[slot], j)
    if sel in ids and s.queue_index != ids.index(sel):
        s.queue_index = ids.index(sel)
    elif s.queue_index >= len(ids) and ids:
        s.queue_index = len(ids) - 1
    _MIRRORED.clear()
    _MIRRORED.update(ids)
    _PULLED.update(stamp=stamp, scene=scene.session_uid)
    return True


def _edited(data: dict, rows: dict, own_ids: set) -> dict:
    """What the open project changed on its own waiting rows since they were written (a script or an undo setting
    the quality, the shot …): {job id: changed fields}. The renderer's fields (status, progress …) never go this way."""
    out = {}
    for jid in own_ids:
        r = rows.get(jid)
        j = qs.find(data, jid)
        if r is None or j is None or j.get("status") not in qs.PENDING:
            continue
        mine = _row_dict(r)
        vals = {k: mine[k] for k in qs.SPEC_KEYS
                if mine[k] != (j.get(k) if k != "piece" else list(j.get("piece") or []))}
        if vals:
            out[jid] = vals
    return out


def after_undo(scene):
    """Undo can predate the first pull or a job arriving from another window.
    Only a local Add or Remove can explain a missing job. Keep this true even
    when the store is busy now and the timer has to do the next push."""
    if scene is None or _SAVING:
        return
    _MIRRORED.intersection_update(_LOCAL_CHANGES | {r.job_id for r in scene.fresing.queue})
    push(scene)
    pull(scene, force=True)
    if current(scene)[1]:
        sync(scene)


def push(scene, others: bool = False) -> list[str]:
    """The open project's own changes to the shown list go into the PC queue: rows taken out (the Remove buttons,
    an undo of an Add) leave it, rows an undo of a Remove brought back return. ``others``: rows of other projects
    taken out count too (the Remove buttons; never after an undo, which can bring back a list from before another
    project's job came in). Returns the ids taken out."""
    if not pc_mode() or scene is None or _SAVING:
        return []
    # A newly active scene may never have shown the queue. An empty panel
    # here does not mean Remove, even if the previous scene showed every job.
    if _PULLED["scene"] and _PULLED["scene"] != scene.session_uid:
        return []
    path = store_path()
    s = scene.fresing
    try:
        data = qs.view(path)
    except qs.Busy:                                # tried again at the next look (the timer)
        return []
    rows = {r.job_id: r for r in s.queue}
    own_in_store = {j["id"] for j in data["jobs"] if is_own(scene, j)}
    if others and client_view(scene):              # task 0551a: the Client view takes out its own jobs only
        others = False
    takeable = {j["id"] for j in data["jobs"]} if others else own_in_store
    gone = sorted((_MIRRORED & takeable) - rows.keys())
    # task 0551a (review 0551, 0515 #6): the store is the truth – a row an undo brought back returns only when this
    # app took it out (an undo of its own Remove); a job another window removed, or that ended there, stays out
    back = [r for r in s.queue if is_own(scene, r) and r.job_id not in own_in_store and r.job_id not in _MIRRORED
            and r.job_id in _REMOVED_HERE and qs.find(data, r.job_id) is None]
    edited = _edited(data, rows, own_in_store)
    if not gone and not back and not edited:
        return []
    new = [_job_dict(scene, r) for r in back]

    def change(d):
        qs.remove(d, gone)
        for j in new:
            qs.add(d, j)
        for jid, vals in edited.items():
            j = qs.find(d, jid)
            if j is not None and j.get("status") in qs.PENDING:
                j.update(vals)
    try:
        qs.edit(path, change)
    except qs.Busy:
        return []
    _LOCAL_CHANGES.update(gone)
    _REMOVED_HERE.update(gone)
    _REMOVED_HERE.difference_update(j["id"] for j in new)
    _MIRRORED.difference_update(gone)
    _MIRRORED.update(j["id"] for j in new)
    for jid in gone:
        skip(scene, jid)
    if new:
        _DIRTY.add(project_ident())
        _snapshot_soon()
    _PULLED["stamp"] = None
    return gone


def refresh(scene) -> None:
    """push, pull and the running renderer's progress: what the panel shows (the timer, a load, an undo)."""
    if not pc_mode() or scene is None or _SAVING:
        return
    push(scene)
    pull(scene)
    if current(scene)[1]:
        sync(scene)
    store_expected(scene)


def store_set(job_id: str, **fields) -> None:
    if pc_mode():
        qs.edit(store_path(), lambda d: qs.update(d, job_id, **fields))


# ---------------------------------------------------------------------------
# task 0567: the graphics card while rendering – each job's limits, what happens when the queue is done
# ---------------------------------------------------------------------------

def job_pace(job) -> dict | None:
    """The limits a job carries (None: a job made before 0.2 of this task – full speed)."""
    jid = job.get("id") if isinstance(job, dict) else job.job_id
    if isinstance(job, dict) and "pace" in job:
        return job.get("pace")
    if pc_mode():
        got = store_job(jid)
        if got is not None:
            return got.get("pace")
    return _PACES.get(jid)


def set_pace(scene, job_ids, pace: dict) -> int:
    """A waiting job's limits changed (the queue panel): only jobs not rendering. Returns how many changed."""
    from ..core import render_pace as RP
    pace = RP.job_value(pace)
    ids = {j.job_id for j in scene.fresing.queue if j.job_id in set(job_ids) and j.status in qs.PENDING
           and may_change(scene, j)}
    for jid in ids:
        _PACES[jid] = dict(pace)
    if pc_mode() and ids:
        def change(d):
            for j in d["jobs"]:
                if j["id"] in ids and j.get("status") in qs.PENDING:
                    j["pace"] = dict(pace)
        qs.edit(store_path(), change)
        _PULLED["stamp"] = None
    return len(ids)


WHEN_KEY = "when_done"                      # the PC queue's file: this queue's choice (gone once it was done)


def when_done() -> str:
    """What happens when the queue is done: this queue's choice, else the user's standard. No bpy needed when the
    standard was read before (the app may be closing)."""
    if pc_mode():
        try:
            data = qs.view(store_path())
            if data.get(WHEN_KEY) in ("nothing", "sleep", "shutdown"):
                return data[WHEN_KEY]
        except Exception:  # noqa: BLE001
            pass
    elif _WHEN["value"]:
        return _WHEN["value"]
    try:
        from . import render_pace
        return render_pace.when_done_standard()
    except Exception:  # noqa: BLE001
        return "nothing"


_WHEN = {"value": ""}                       # outside the PC queue (a background Blender): this session's choice


def set_when_done(what: str) -> None:
    what = what if what in ("nothing", "sleep", "shutdown") else "nothing"
    if not pc_mode():
        _WHEN["value"] = what
        return
    qs.edit(store_path(), lambda d: d.__setitem__(WHEN_KEY, what))
    _PULLED["stamp"] = None


_ENDING: dict = {}
CANCEL_END = "cancel_end"                   # a file in the renderer's folder: the app's Cancel of sleep / shut down


def ending(scene) -> dict:
    """The renderer that ended the queue and now waits to put the PC to sleep or shut it down: {"what", "at", "dir"}
    or {}."""
    qdir = scene.fresing.queue_dir if scene is not None else ""
    if pc_mode():
        run = _store_run() or {}
        qdir = run.get("dir") or qdir
    if not qdir:
        return {}
    hit = _ENDING.get(qdir)
    if hit is None or time.time() - hit[0] > 1.0:            # the panel asks at every redraw
        hit = (time.time(), read_status(qdir).get("ending") or {})
        _ENDING.clear()
        _ENDING[qdir] = hit
    end = hit[1]
    if end.get("what") in ("sleep", "shutdown") and not end.get("over") and end.get("at", 0) > time.time() - 5:
        return dict(end, dir=qdir)
    return {}


def kept_on(scene) -> str:
    """Task 0703: why the last queue's end kept the PC on (unsaved work, a long job …), '' when it did not or it is
    more than 12 hours ago."""
    qdir = scene.fresing.queue_dir if scene is not None else ""
    if pc_mode():
        run = _store_run() or {}
        qdir = run.get("dir") or qdir
    if not qdir:
        return ""
    hit = _KEPT.get(qdir)
    if hit is None or time.time() - hit[0] > 2.0:            # the panel asks at every redraw
        hit = (time.time(), read_status(qdir).get("ending") or {})
        _KEPT.clear()
        _KEPT[qdir] = hit
    end = hit[1]
    if end.get("result") == "kept on" and time.time() - float(end.get("at", 0) or 0) < 12 * 3600:
        return end.get("why", "")
    return ""


_KEPT: dict = {}


def cancel_ending(scene) -> bool:
    """Cancel the sleep / shut-down the queue's end started: the renderer reads the file; Windows' own shut-down is
    aborted here too (``shutdown /a``), in case the renderer cannot."""
    end = ending(scene)
    if not end:
        return False
    try:
        with open(os.path.join(end["dir"], CANCEL_END), "w", encoding="ascii") as fh:
            fh.write("cancel\n")
    except OSError:
        pass
    if end["what"] == "shutdown" and sys.platform == "win32":
        from ..core import render_pace as RP
        RP._run_windows(RP.abort_command())
    return True


def remove_jobs(scene, ids) -> None:
    """Take jobs out of the PC queue (any project's – the Client view: its own only); a running renderer leaves them
    out. Raises qs.Busy (a RuntimeError) when the queue's file cannot be read."""
    ids = set(ids)
    if client_view(scene):
        ids = {r.job_id for r in scene.fresing.queue if r.job_id in ids and is_own(scene, r)}
    for jid in ids:
        skip(scene, jid)
    if pc_mode():
        qs.edit(store_path(), lambda d: qs.remove(d, ids))
        _LOCAL_CHANGES.update(ids)
        _REMOVED_HERE.update(ids)
        _MIRRORED.difference_update(ids)
        pull(scene, force=True)
        tidy_copies()
    else:
        s = scene.fresing
        for i in reversed(range(len(s.queue))):
            if s.queue[i].job_id in ids:
                s.queue.remove(i)


def move_job(scene, job_id: str, step: int) -> bool:
    """Move a job up (-1) or down (+1) the PC queue (any project's: the order they render in)."""
    if not pc_mode():
        s = scene.fresing
        ids = [j.job_id for j in s.queue]
        if job_id not in ids:
            return False
        i = ids.index(job_id)
        k = i + step
        if not 0 <= k < len(ids):
            return False
        s.queue.move(i, k)
        s.queue_index = k
        return True
    if client_view(scene):                       # task 0551a: among its own jobs; the others keep their places
        own = {r.job_id for r in scene.fresing.queue if is_own(scene, r)}
        if job_id not in own:
            return False
        moved = qs.edit(store_path(), lambda d: qs.move_among(d, job_id, step, own))
    else:
        moved = qs.edit(store_path(), lambda d: qs.move(d, job_id, step))
    if moved:
        pull(scene, force=True)
        ids = [j.job_id for j in scene.fresing.queue]
        if job_id in ids:
            scene.fresing.queue_index = ids.index(job_id)
    return bool(moved)


def on_load(scene) -> None:
    """A project was opened (load_post): its list shows the PC queue (task 0350d: an older project's own rows are not moved in)."""
    if not pc_mode() or scene is None:
        return
    _MIRRORED.clear()
    _REMOVED_HERE.clear()
    _LOCAL_CHANGES.clear()
    _PULLED.update(stamp=None, scene="")
    _IDENT["uid"] = ""                                            # task 0551a: a new unsaved project, a new key
    note_loaded()
    _IDENT["last"] = project_ident()
    films = films_in_project(scene)                               # task 0769: a demo kit's films, once
    if films and bpy.data.filepath:
        n = hand_in(films, scene)
        if n:
            scene.fresing.last_message = qs.films_in_words(n)
    pull(scene, force=True)
    if current(scene)[1]:
        sync(scene)


FILMS = "fr_queue_films"          # task 0769: on a demo kit's project – its films for the PC's queue (JSON rows)


def films_of(scene, project: str, kit: str) -> list[dict]:
    """A demo kit's build (a background Blender, its own list): the waiting jobs its stages added, as the PC queue keeps
    them – rendering ``project`` (the file the build saves), ``handed`` = the kit."""
    out = []
    for job in scene.fresing.queue:
        if job.status != "WAITING":
            continue
        d = _job_dict(scene, job)
        d.update(project=project, name=qs.project_name(project, _model_stem(scene)), blend="", session="", handed=kit or "demo",
                 status="WAITING", progress=0.0, message="Waiting", output="")
        out.append(d)
    return out


def hand_in(rows, scene=None) -> int:
    """A demo kit's films into this PC's queue, once (``qs.hand_in``). With ``scene`` (the kit's project just opened)
    they render this file, into its own folders – wherever it was moved to. Returns how many came in."""
    if not pc_mode() or not rows:
        return 0
    rows = [dict(r) for r in rows if isinstance(r, dict) and r.get("id")]
    if scene is not None:
        from . import locations
        ident = project_ident()
        for r in rows:
            r.update(project=ident, name=qs.project_name(ident, _model_stem(scene)), out_dir=_out_dir(scene),
                     finished_dir=render.finished_dir(scene), also_dir=locations.also_dir(scene))
    try:
        n = qs.edit(store_path(), lambda d: qs.hand_in(d, rows))
    except qs.Busy:
        return 0                                     # (the next open hands them in)
    _PULLED["stamp"] = None
    return int(n or 0)


def films_in_project(scene) -> list[dict]:
    raw = scene.get(FILMS) if scene is not None else None
    if not raw:
        return []
    try:
        rows = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return rows if isinstance(rows, list) else []


def snapshot(scene=None) -> str:
    """The open project's copy for its jobs that have not rendered yet (made when a job is added): its jobs render it
    even when the project is closed or changed later. Returns the copy's path ('' when none was made)."""
    scene = scene or bpy.context.scene
    if not pc_mode() or scene is None:
        return ""
    ident = project_ident()
    data = qs.view(store_path())
    if not any(j.get("status") in qs.PENDING for j in qs.of_project(data, ident)):
        _DIRTY.discard(ident)
        return ""
    from . import compat
    from . import review_try
    if compat.blocked(scene) or busy_job(scene) or review_try.blocked(scene):   # 0777: no copy with a tried value
        return ""
    root = os.path.join(_out_dir(scene), "_queue", "copies")
    folder = new_queue_dir(root)
    blend = os.path.join(folder, f"{render._safe(_model_stem(scene))}.blend")
    save_copy(scene, blend)
    try:
        unused = qs.edit(store_path(), lambda d: qs.point_at(d, ident, blend))
    except qs.Busy:
        _remove_copies([blend])                      # made again at the next look
        raise
    _DIRTY.discard(ident)
    _remove_copies(unused)
    return blend


def _snapshot_tick():
    if not _DIRTY or project_ident() not in _DIRTY:
        return None
    try:
        scene = bpy.context.scene
        if busy_job(scene):
            return 5.0                               # a House bake changes the project for a while
        snapshot(scene)
    except qs.Busy:
        return 5.0                                   # the queue's file is held by another program: again soon
    except Exception as exc:  # noqa: BLE001 - the job then renders the saved file
        print("Fresing Render: the queue's copy of the project was not made:", exc)
        _DIRTY.discard(project_ident())
    return None


def _snapshot_soon() -> None:
    if bpy.app.background or not pc_mode():
        return                                       # no timers run there: start() makes the copy
    if not bpy.app.timers.is_registered(_snapshot_tick):
        bpy.app.timers.register(_snapshot_tick, first_interval=0.2)


def _live_blends() -> set[str]:
    """Copies the renderer that runs now reads."""
    run = _store_run() or {}
    qdir = run.get("dir", "")
    if not qdir or not _pid_alive(int(run.get("pid", 0) or 0), qdir):
        return set()
    return {j.get("blend", "") for j in _queued_jobs(qdir)}


def _remove_copies(paths) -> None:
    live = _live_blends()
    for p in paths:
        if not p or p in live or os.sep + "copies" + os.sep not in p:
            continue                                 # only the queue's own copies, never a project
        try:
            os.remove(p)
            if os.path.exists(p + OUTSIDE):          # task 0878a
                os.remove(p + OUTSIDE)
            os.rmdir(os.path.dirname(p))
        except OSError:
            pass


def tidy_copies() -> None:
    """Copies no job that still has to render uses any more."""
    if not pc_mode():
        return
    try:
        data = qs.view(store_path())
    except qs.Busy:
        return
    _remove_copies(qs.unused_copies(data, {j.get("blend", "") for j in data["jobs"]}))


def waiting_count() -> int:
    if not pc_mode():
        return 0
    try:
        return len(qs.pending(qs.view(store_path())))
    except qs.Busy:
        return 0


# ---------------------------------------------------------------------------
# jobs (UI side)
# ---------------------------------------------------------------------------


def add_job(scene, kind: str, shot: str = "", animation: str = "", quality: str = "", camera: str = "",
            scheme: str = "", extra: dict | None = None):
    """``scheme``: a paint scheme the job renders in (task 0074); the open project keeps its colours. ``extra``: an
    INSTRUCTIONS job's plain data (task 0534: the view, the form's choices and the steps)."""
    s = scene.fresing
    jid = uuid.uuid4().hex[:8]
    job = _new_row(s, jid)
    job.job_id = jid
    job.kind = kind
    job.shot = shot
    job.animation = animation
    job.camera = camera
    job.scheme = scheme
    if kind in ("ANIMATION", "TEST"):
        anim = s.animations.get(animation)
        job.quality = quality or (anim.quality if anim else "preview")
    else:
        job.quality = quality or s.quality
    job.watermark = bool(s.wm_on) and kind not in ("TEST", "INSTRUCTIONS")
    _ADDED.append(job.job_id)
    if extra is not None:
        _EXTRA[job.job_id] = dict(extra)
    if kind in ("ANIMATION", "TEST"):
        job.piece_first, job.piece_last = piece_of(s.animations.get(animation))
    relabel(job)
    job.status = "WAITING"
    if pc_mode():
        job.project = project_ident(create=True)  # a project-only row travels with its file, even after a move
    from . import render_pace                    # task 0567: the graphics card's limits this job keeps
    _PACES[job.job_id] = render_pace.for_new_job()
    s.queue_index = len(s.queue) - 1
    if pc_mode():
        entry = _job_dict(scene, job)
        try:
            qs.edit(store_path(), lambda d: qs.add(d, entry))
        except qs.Busy:                              # task 0551a: never a row the PC queue does not have
            s.queue.remove(len(s.queue) - 1)
            s.queue_index = min(s.queue_index, max(0, len(s.queue) - 1))
            raise
        _MIRRORED.add(job.job_id)
        _LOCAL_CHANGES.add(job.job_id)
        _PULLED["stamp"] = None
        _DIRTY.add(project_ident())
        _snapshot_soon()                             # copy-on-add: the job renders the project as it is now
    return job


def piece_of(anim) -> tuple[int, int]:
    """Task 0513 (V2): (first, last) frame of the animation's From – to piece; (0, 0) for the whole film."""
    if anim is None or not anim.piece_on:
        return 0, 0
    from ..core import estimate
    from . import animation
    fps = animation.fps_of(anim)
    frames = animation.frame_of(anim, animation.length_seconds(anim))
    first, last = estimate.piece_frames(anim.piece_from, anim.piece_to, fps, frames)
    return (0, 0) if estimate.is_whole(first, last, frames) else (first, last)


def piece_label(job) -> str:
    """" (12.0 – 14.5 s)" for a job that renders a piece, '' for the whole film."""
    if not job.piece_first:
        return ""
    from ..core import estimate
    from . import animation
    scene = getattr(job, "id_data", bpy.context.scene)
    anim = scene.fresing.animations.get(job.animation) if isinstance(scene, bpy.types.Scene) else None
    fps = animation.fps_of(anim) if anim is not None else 25
    frames = animation.frame_of(anim, animation.length_seconds(anim)) if anim is not None else job.piece_last + 1
    if not piece_fits(job.piece_first, job.piece_last, frames):
        return " (this piece no longer fits the film)"
    a, b = estimate.piece_seconds(job.piece_first, job.piece_last, fps, frames)
    return f" ({a:.1f} – {b:.1f} s)"


QUEUE_ONLY = "fr_queue_only"     # on a hidden saved scene or camera made by "Add image" (not in any list)


FLOOR_PIN = "fr_floor_z"         # on a hidden saved scene: the floor of the built animation (task 0060)


SHOT_FRAME = "fr_frame"          # on a hidden saved scene: the frame "Add image" was clicked at (bug hunt 0118 row 6)


SHOT_FILM = "fr_film"            # on a hidden saved scene: the built animation whose frame it shows (task 0952)


SHOT_DRIVES = "fr_queue_drives"  # derived from just the drives used in this film


def _drive_mark(scene, film):
    s = scene.fresing
    a = s.animations.get(film) or s.animations.get(s.anim_baked)
    steps = []
    for b in a.blocks if a else ():
        if b.enabled and b.kind == "DRIVE":
            it = s.drives.get(b.drive)
            path = (it.data, it.speed, it.radius, it.ride, tuple(it.front), it.thing.name if it.thing else "") if it else None
            steps.append((b.start, b.duration, a.fps, path))
    return hashlib.sha256(repr(steps).encode()).hexdigest() if steps else ""


def mark_view(scene, shot) -> None:
    """``shot`` was stored by "Current view" (or "Every weather"): hidden from the scene list, with the frame shown and, in a
    built animation, which one and where its video has the floor."""
    shot[QUEUE_ONLY] = True
    shot[SHOT_FRAME] = scene.frame_current       # sea, vessel motion, rain move by frame (0118 row 6)
    floor_z = animation_floor_z(scene)           # the video's floor under this frame (task 0060)
    if floor_z is not None:
        shot[FLOOR_PIN] = floor_z
    if scene.fresing.anim_baked:
        shot[SHOT_FILM] = scene.fresing.anim_baked
        shot[SHOT_DRIVES] = _drive_mark(scene, scene.fresing.anim_baked)


def animation_floor_z(scene):
    """World z of the floor a video of the built animation has: under the lowest point of the model at frame 1
    (the video places its floor once, when it starts). None when no animation is built. Puts the timeline and
    the cached size of the model back as they were."""
    s = scene.fresing
    if not s.anim_baked:
        return None
    from . import logic
    here = scene.frame_current
    old = (s.bounds_valid, tuple(s.bounds_min), tuple(s.bounds_max))
    try:
        if here != 1:
            scene.frame_set(1)
        mn, _mx = logic.update_bounds(scene)
        return float(mn[2]) - s.floor_offset
    finally:
        if here != 1:
            scene.frame_set(here)
        s.bounds_min, s.bounds_max, s.bounds_valid = old[1], old[2], old[0]


def view_camera(scene):
    """Freeze the current framing, including an ordinary camera the user can still move or zoom."""
    cam = scene.camera
    if cam is None:
        return None
    from . import cameras
    bpy.context.view_layer.update()
    data = cam.data.copy()
    if data.animation_data is not None:
        data.animation_data_clear()
    name = "Queue camera"
    n = 2
    while name in bpy.data.objects:
        name = f"Queue camera {n}"
        n += 1
    data.name = name
    ob = bpy.data.objects.new(name, data)
    ob.matrix_world = cam.matrix_world.copy()
    ob[QUEUE_ONLY] = True
    cameras.collection(scene).objects.link(ob)
    try:
        ob.hide_set(True)
    except RuntimeError:
        pass
    return ob


def tidy_queue_only(scene) -> None:
    """Remove hidden "Add image" scenes and cameras that no job uses any more. The PC queue (task 0515): rows taken
    out of the list (the Remove buttons) leave it first."""
    if pc_mode():
        push(scene, others=True)
        tidy_copies()
    s = scene.fresing
    used = {j.shot for j in s.queue if is_own(scene, j)}
    for shot in [x for x in s.shots if x.get(QUEUE_ONLY)]:
        if shot.name not in used:
            s.shots.remove(list(s.shots).index(shot))
    cams = {x.camera.name for x in s.shots if x.camera is not None}
    for ob in [o for o in bpy.data.objects if o.get(QUEUE_ONLY) and o.type == "CAMERA"]:
        if ob.name not in cams and ob is not scene.camera:
            data = ob.data
            bpy.data.objects.remove(ob)
            if data is not None and data.users == 0:
                bpy.data.cameras.remove(data)


def relabel(job) -> None:
    """The job's name in the list, from what it renders (also after a rename: bug hunt row 17c)."""
    if job.kind in ("ANIMATION", "TEST"):
        label = f"{'Time test' if job.kind == 'TEST' else 'Animation'}: {job.animation}{piece_label(job)}"
    elif job.kind == "INSTRUCTIONS":                # task 0534
        data = _EXTRA.get(job.job_id) or (store_job(job.job_id) or {}).get("instructions") or {}
        label = f"Assembly instructions: {data.get('view') or job.label.split(': ', 1)[-1] or 'exploded view'}"
    else:
        label = f"Image: {job.shot or job.camera or 'current view'}"
    if job.scheme:
        label += f" in {job.scheme}"
    if job.watermark:
        label += " (with watermark)"
    job.label = label


def last_time_test(scene, animation: str):
    """The newest time test of an animation in the queue list, or None."""
    for job in reversed(scene.fresing.queue):
        if job.kind == "TEST" and job.animation == animation and is_own(scene, job):
            return job
    return None


# ---------------------------------------------------------------------------
# what the queue says about its jobs (task 0445; the words are in core/queue_words.py)
# ---------------------------------------------------------------------------

_FIRST_SEEN: dict[str, tuple[float, float]] = {}     # job id -> (time, %) when its progress was first seen moving


def find_same(scene, kind: str, animation: str = "", shot: str = ""):
    """A job of the same render that is still waiting or rendering (a second click adds no copy), or None. Pictures of
    the current view are each a new view: never the same. Another piece of the film (task 0513) is another render."""
    piece = piece_of(scene.fresing.animations.get(animation)) if animation else (0, 0)
    for j in scene.fresing.queue:
        if j.status not in ("WAITING", "RUNNING") or j.kind != kind or j.scheme or not is_own(scene, j):
            continue
        if kind in ("ANIMATION", "TEST") and j.animation == animation and (j.piece_first, j.piece_last) == piece:
            return j
        if kind == "STILL" and shot and j.shot == shot:
            return j
    return None


def pending(scene) -> list:
    """The jobs Start queue still renders, in their order."""
    return [j for j in scene.fresing.queue if j.status in qw.PENDING]


def place_of(scene, job) -> int:
    """1 = the first job the queue renders next (or is rendering); 0 = not pending."""
    for n, j in enumerate(pending(scene), 1):
        if j.job_id == job.job_id:
            return n
    return 0


_RUN_IDS: dict[str, set] = {}                         # queue folder -> the job ids its queue.json names (never changes)


def in_run(scene, job) -> bool:
    """The running queue took this job when it started (a job added later waits for the next Start)."""
    _pid, qdir = current(scene)
    if not qdir:
        return False
    ids = _RUN_IDS.get(qdir)
    if ids is None:
        ids = {q.get("id") for q in _queued_jobs(qdir)}
        if ids:                                      # read once it is written (the panel draws often)
            _RUN_IDS[qdir] = ids
    return job.job_id in ids and job.job_id not in _passed(qdir)


_PASSED: dict[str, tuple[float, set]] = {}            # queue folder -> (monotonic time, ids) looked at once a second


def _passed(qdir: str) -> set:
    """Jobs the renderer in ``qdir`` leaves out, though it took them: taken back with Render again, or stopped alone
    in the Client view (task 0852g)."""
    hit = _PASSED.get(qdir)
    if hit is None or time.monotonic() - hit[0] > 1.0:
        try:
            names = os.listdir(qdir)
        except OSError:
            names = []
        hit = (time.monotonic(), {n.split("_", 1)[1] for n in names if n.startswith(("again_", "stop_"))})
        _PASSED.clear()
        _PASSED[qdir] = hit
    return hit[1]


def stopping(scene) -> bool:
    """Stop after this frame was pressed and the queue has not stopped yet."""
    _pid, qdir = current(scene)
    return bool(qdir) and os.path.exists(os.path.join(qdir, "stop")) and is_running(scene)


def time_left(job) -> float | None:
    """Seconds left on a rendering job: the runner's own frame line, else from how fast its progress moves."""
    if job.status != "RUNNING":
        _FIRST_SEEN.pop(job.job_id, None)
        return None
    left = qw.left_from_message(job.message)
    if left is not None:
        return left
    now = (time.time(), float(job.progress))
    first = _FIRST_SEEN.setdefault(job.job_id, now)
    return qw.left_from_rate(first, now)


def job_size(scene, job) -> tuple[int, int] | None:
    """The size the job saves (Draft = half), as it would render now; None when it cannot be told."""
    from ..core import presets
    s = scene.fresing
    if not is_own(scene, job):                       # task 0515: another project's job – its size when it was added
        size = (store_job(job.job_id) or {}).get("size")
        return (int(size[0]), int(size[1])) if size and len(size) == 2 else None
    pct = render.QUALITY.get(job.quality, render.QUALITY["final"])[1]
    try:
        if job.kind == "INSTRUCTIONS":                # task 0534: the steps' pictures
            from . import instructions
            data = _EXTRA.get(job.job_id) or {}
            return instructions.picture_size(int(data.get("per_page", 1) or 1), job.quality or "draft")
        if job.kind in ("ANIMATION", "TEST"):
            anim = s.animations.get(job.animation)
            if anim is None:
                return None
            size = presets.compute(anim.out_format, anim.out_resolution, "auto", 300, 0.0, 1920, 1080)
            pct = 100                                # an animation renders its frames at 100 % (_setup_animation)
        else:
            vals = {k: getattr(s, k) for k in ("out_format", "out_resolution", "out_orientation", "out_dpi",
                                               "out_use_bleed", "out_bleed_mm", "out_custom_w", "out_custom_h")}
            shot = s.shots.get(job.shot) if job.shot else None
            if shot is not None and shot.output:     # a saved scene renders at its own Picture settings
                try:
                    vals.update({k: v for k, v in json.loads(shot.output).items() if k in vals})
                except ValueError:
                    pass
            size = presets.compute(vals["out_format"], vals["out_resolution"], vals["out_orientation"],
                                   int(vals["out_dpi"]), vals["out_bleed_mm"] if vals["out_use_bleed"] else 0.0,
                                   int(vals["out_custom_w"]), int(vals["out_custom_h"]))
    except (AttributeError, KeyError, TypeError, ValueError):
        return None
    return size.width * pct // 100, size.height * pct // 100


def shown_size(scene, job) -> tuple[int, int] | None:
    """The size a row shows (task 0703, 0550 row 19): a job that has rendered (running, done, stopped, failed) keeps the
    size it was started with – a later change of Size never relabels it; a waiting job shows the size it would render
    now."""
    if job.status != "WAITING":
        size = (store_job(job.job_id) or {}).get("size") if pc_mode() else None
        if size and len(size) == 2:
            return int(size[0]), int(size[1])
    return job_size(scene, job)


def job_facts(scene, job) -> str:
    """"Draft · 480 × 270" (row 15: quality and size on every row). A stopped or failed job whose Size was changed
    since it started says what it renders when started again: "Draft · 480 × 270 (if started again: 960 × 540)"."""
    q = job.quality or "final"
    name = "EEVEE" if q == "eevee" else render.QUALITY_NAMES.get(q, q.title())
    size = shown_size(scene, job)
    text = qw.facts(name, size)
    if job.status == "WAITING" and job.piece_first and is_own(scene, job) and not _frames_of(scene, job):
        return text + " – this piece no longer fits. Choose From – to again and add a new job"
    if job.status in ("STOPPED", "FAILED") and is_own(scene, job):
        now = job_size(scene, job)
        if now and size and tuple(now) != tuple(size):
            text += f" (if started again: {now[0]} × {now[1]})"
    return text


def state_words(scene, job) -> str:
    """"23 % · 6 min", "2nd", "Done"."""
    return qw.row_state(job.status, job.progress, time_left(job), place_of(scene, job) if job.status == "WAITING"
                        else 0, job.status == "RUNNING" and stopping(scene), job.message)


def left_words(scene, job) -> str:
    """The state with its "left": "23 % · 6 min left" ("picture 1 · 40 %" has no time to say yet, task 0852g)."""
    text = state_words(scene, job)
    timed = job.status == "RUNNING" and " · " in text and not text.endswith(("stopping", "%"))
    return text + (" left" if timed else "")


# ---------------------------------------------------------------------------
# task 0852g: the time a waiting job takes, and when the queue is ready
# ---------------------------------------------------------------------------

def _expect_key(scene, job) -> str:
    """What an expected time belongs to: another quality, size or number of frames asks for another one."""
    size = job_size(scene, job) or (0, 0)
    n = _frames_of(scene, job)
    return f"{job.quality}|{size[0]}x{size[1]}|{n}"


def _frames_of(scene, job) -> int:
    if job.kind not in ("ANIMATION", "TEST"):
        return 1
    a = scene.fresing.animations.get(job.animation)
    if a is None:
        return 0
    from . import animation
    frames = animation.frame_of(a, animation.length_seconds(a))
    if job.piece_first:
        if not piece_fits(job.piece_first, job.piece_last, frames):
            return 0
        return job.piece_last - job.piece_first + 1
    return frames


def note_guess(scene, job, seconds: float | None) -> None:
    """The time of a job as measured when Start queue was pressed (without the graphics card's rests)."""
    if seconds and is_own(scene, job):
        _GUESS[job.job_id] = (_expect_key(scene, job), float(seconds))
        _EXPECT.pop(job.job_id, None)


def _work_out(scene, job) -> float | None:
    if not is_own(scene, job):                       # another project's job: what its own project worked out
        return float(((store_job(job.job_id) or {}).get("expect") or {}).get("s") or 0) or None
    key = _expect_key(scene, job)
    if job.kind == "ANIMATION":
        a, size = scene.fresing.animations.get(job.animation), job_size(scene, job)
        if a is None or size is None:
            return None
        from . import animation, estimate
        piece = (job.piece_first, job.piece_last) if job.piece_first else (0, 0)
        per = estimate._test_per_frame(scene, a, job.quality, size[0], size[1], piece)
        if per is not None:                          # its own Time test
            return estimate.E.START + per * _frames_of(scene, job)
        test = last_time_test(scene, job.animation)
        if test is not None and a.get(animation.TEST_OLD) == test.job_id:
            return None                              # a step changed since: no old number
    guess = _GUESS.get(job.job_id)
    if guess is not None and guess[0] == key:
        return guess[1]
    kept = (store_job(job.job_id) or {}).get("expect") or {}
    return float(kept.get("s") or 0) or None if kept.get("key") == key else None


def expected(scene, job) -> float | None:
    """Seconds a waiting job takes by its film's finished Time test (or the measurement at Start queue), None when
    nothing says it; without the graphics card's rests. Kept 2 s: every row asks at every redraw."""
    if job.piece_first and is_own(scene, job) and not _frames_of(scene, job):
        return None
    hit = _EXPECT.get(job.job_id)
    now = time.monotonic()
    if hit is None or not 0 <= now - hit[0] < 2.0:
        try:
            secs = _work_out(scene, job)
        except (AttributeError, KeyError, TypeError, ValueError):
            secs = None
        hit = _EXPECT[job.job_id] = (now, secs)
    return hit[1]


def expected_paced(scene, job, start: float | None = None) -> float | None:
    """``expected`` with the rests of the job's own graphics-card limits (a picture and a Time test have none)."""
    secs = expected(scene, job)
    if secs is None or job.kind != "ANIMATION":
        return secs
    from . import estimate, render_pace
    return render_pace.paced(secs, job_pace(job), start, cpu=estimate.E.START)


def expected_words(scene, job) -> str:
    """The line in the box of a waiting film: "Takes about 17 min"; without a Time test, how to get to know it."""
    from ..core import estimate as E
    secs = expected_paced(scene, job)
    if secs is not None:
        return f"Takes {E.words(secs)}"
    return "Time not known yet: a Time test of this film says it" if job.kind == "ANIMATION" else ""


def ready_words(scene) -> str:
    """When the whole queue is done: "Ready about 05:40" while it runs or waits for its time, "… if started now"
    before; jobs whose time is not known are said apart. '' when no job's time is known."""
    running, delayed = is_running(scene), delay_pending()
    now = time.time()
    t = now + (delay_remaining() if delayed and not running else 0.0)
    known = without = 0
    for j in pending(scene):
        if j.status == "RUNNING":
            secs = time_left(j)
            if secs is None:
                whole = expected_paced(scene, j, t)
                secs = None if whole is None else whole * (1.0 - min(100.0, j.progress) / 100.0)
        elif running and not in_run(scene, j):
            continue
        else:
            secs = expected_paced(scene, j, t)
        if secs is None:
            without += 1
        else:
            known += 1
            t += secs
    if not known:
        return ""
    return qw.ready_words(now, t - now, without, running or delayed)


def store_expected(scene) -> None:
    """The open project's expected times go into the PC queue: its rows show them in other projects too."""
    if not pc_mode() or scene is None:
        return
    new = {}
    for j in scene.fresing.queue:
        if j.status != "WAITING" or not is_own(scene, j):
            continue
        secs = expected(scene, j)
        val = {"s": round(secs), "key": _expect_key(scene, j)} if secs else None
        if _EXPECT_SENT.get(j.job_id) != val and (store_job(j.job_id) or {}).get("expect") != val:
            new[j.job_id] = val
        _EXPECT_SENT[j.job_id] = val
    if not new:
        return
    try:
        qs.edit(store_path(), lambda d: [qs.update(d, jid, expect=v) for jid, v in new.items()])
    except qs.Busy:
        for jid in new:
            _EXPECT_SENT.pop(jid, None)
        return
    _PULLED["stamp"] = qs.stamp(store_path())        # the list shows nothing else than before


def left_out(scene) -> tuple[int, int]:
    """(stopped, failed) jobs Start queue leaves out (task 0852g; the Client view: its own)."""
    rows = [j.status for j in scene.fresing.queue if j.status in qs.LEFT_OUT and may_change(scene, j)]
    return rows.count("STOPPED"), rows.count("FAILED")


def left_out_words(scene) -> str:
    """"2 stopped jobs are left out: Render again on a row renders it" ('' when none)."""
    text = qw.left_out_words(*left_out(scene))
    return f"{text}: {qw.AGAIN} on a row renders it" if text else ""


def nothing_words(scene) -> str:
    """Why Start queue has nothing to do."""
    out = qw.left_out_words(*left_out(scene))
    if out:
        return f"Nothing is waiting – {out}: press {qw.AGAIN} on a row"
    return "Nothing to render: add images or animations to the queue first"


def row_words(scene, job, room: int | None = None) -> str:
    """The right-hand side of a queue row: "Draft 540p · 23 % · 6 min", "Final 1080p · 2nd" (short: the side panel is
    narrow; the box under the list says it in full). ``room`` (task 0703, 0663 row 13 "E-mai…"): the characters left
    beside the job's name – the words get shorter (no graphics-card words, then the state alone) so the name is not
    cut."""
    q = job.quality or "final"
    name = "EEVEE" if q == "eevee" else render.QUALITY_NAMES.get(q, q.title())
    from ..core import render_pace as RP           # task 0567: the graphics card's limits, in the fewest words
    pace = RP.tiny(job_pace(job)) if job.status in qs.PENDING or job.status == "RUNNING" else ""
    state = state_words(scene, job)
    text = f"{qw.short_facts(name, shown_size(scene, job))} · {state}"
    if job.status == "WAITING":                    # task 0852g: how long it takes, before the graphics card's words
        from ..core import estimate as E
        took = E.short(expected_paced(scene, job))
        if took:
            forms = ([f"{text} · {took} · {pace}"] if pace else []) + [f"{text} · {took}", f"{state} · {took}", took, state]
            return forms[0] if room is None else next((f for f in forms if len(f) <= room), forms[-1])
    forms = ([text + f" · {pace}"] if pace else []) + [text, state]
    if room is None:
        return forms[0]
    return next((f for f in forms if len(f) <= room), forms[-1])


def waiting_words(scene, job) -> str:
    """The line under a waiting job in the box: "Waiting behind 1 picture – the one rendering now has 6 min left"."""
    if job.status != "WAITING":
        return ""
    jobs = pending(scene)
    ahead = []
    for j in jobs:
        if j.job_id == job.job_id:
            break
        ahead.append(j)
    running = is_running(scene)
    rendering = [j for j in ahead if j.status == "RUNNING"]
    if running:                                      # the running queue renders only what it took at its start
        ahead = [j for j in ahead if j.status == "RUNNING" or in_run(scene, j)]
    return qw.behind_words([j.kind for j in ahead], time_left(rendering[0]) if rendering else None, running,
                           in_run(scene, job) if running else True)


def left_count(scene) -> int:
    """Jobs the running queue still has to render (the one rendering included)."""
    return sum(1 for j in scene.fresing.queue if j.status in ("WAITING", "RUNNING") and in_run(scene, j))


# Runtime state of the queues this session started, one per queue folder (task 0070, bug hunt 0068 row 4). Kept
# outside the scene so undo cannot make the app forget a running renderer, and per project: start A's queue, open B
# and start B's, reopen A, and A still shows its own jobs running; Stop now in B stops only B.
#   _RUNS[queue folder] = {"pid", "dir", "killed", "project" (normcase path, '' unsaved), "label" (file name)}
_RUNS: dict[str, dict] = {}
_ALIVE_CACHE: dict[int, tuple[float, bool]] = {}


def _run_of(scene) -> dict | None:
    """The run of the open project: the folder the scene names, else the newest run started from this file (its
    queue_pid/queue_dir may not have been saved: starting a queue does not make the file dirty). The PC queue
    (task 0515): the renderer started last, whichever project started it."""
    if pc_mode():
        run = _store_run() or {}
        if not run.get("dir"):
            return None
        pid = int(run.get("pid", 0) or 0)
        known = _RUNS.get(run["dir"])
        if known is not None:
            return known
        info = {"pid": pid, "dir": run["dir"], "killed": False, "project": run.get("project", ""),
                "label": run.get("label", "")}
        if pid:                                  # task 0551a (0515 #5): never keep a pid 0 read while it starts
            _RUNS[run["dir"]] = info
        return info
    qdir = scene.fresing.queue_dir
    if qdir and qdir in _RUNS:
        return _RUNS[qdir]
    key = _project_key()
    runs = [r for r in _RUNS.values() if r["project"] == key]
    if not key:                              # an unsaved project: only a run that is still going
        runs = [r for r in runs if r["pid"] and not r["killed"]]        # (a stopped one's jobs came into the next new project: 0879b)
    if not runs:
        return None
    live = [r for r in runs if r["pid"]]
    return (live or runs)[-1]


def _store_run():
    """The renderer the PC queue names (read-only); the last one read while its file is busy."""
    try:
        _RUN["last"] = qs.view(store_path()).get("run")
    except qs.Busy:
        pass
    return _RUN["last"]


def _ours(scene) -> bool:
    return _run_of(scene) is not None


def belongs_here(scene) -> bool:
    """A queue this session started for the open project is still going (used when a project is opened)."""
    if pc_mode():
        return is_running(scene)
    run = _run_of(scene)
    return bool(run and run["pid"])


def current(scene) -> tuple[int, str]:
    run = _run_of(scene)
    if run is not None and run["pid"]:
        return run["pid"], run["dir"]
    if pc_mode():
        return 0, run["dir"] if run is not None else ""
    s = scene.fresing
    return s.queue_pid, s.queue_dir


def other_runs(scene) -> list[dict]:
    """Queues this session started for other projects that are still rendering (one graphics card: a second
    runner makes both slower)."""
    if pc_mode():                                # one queue: Start never starts a second renderer
        return []
    mine = _run_of(scene)
    return [r for r in _RUNS.values() if r is not mine and r["pid"] and _pid_alive(r["pid"], r["dir"])]


def describe_others(scene) -> str:
    """'Another queue is still rendering (crane.blend): both share the graphics card' or ''."""
    runs = other_runs(scene)
    if not runs:
        return ""
    names = ", ".join(r["label"] or "an unsaved project" for r in runs)
    return (f"Another render queue of this app is still rendering ({names}): two queues share the graphics card, "
            "so both take longer")


def is_running(scene) -> bool:
    pid, qdir = current(scene)
    if not pid:
        return False
    return _pid_alive(pid, qdir)


def _pid_alive(pid: int, qdir: str = "") -> bool:
    """Cheap enough to call from panel drawing (cached for a second)."""
    if pid <= 0:
        return False
    proc = _PROCS.get(pid)
    if proc is not None:                     # started by this session: ask the process object
        return proc.poll() is None
    hit = _ALIVE_CACHE.get(pid)
    if hit is not None and time.time() - hit[0] < 1.0:
        return hit[1]
    alive = _status_says_running(qdir, pid) and _pid_alive_os(pid)
    _ALIVE_CACHE[pid] = (time.time(), alive)
    return alive


def _status_says_running(qdir: str, pid: int) -> bool:
    """The runner writes its pid and running=False when it ends; a reused pid is not ours."""
    if not qdir:
        return False
    st = read_status(qdir)
    if not st:
        return os.path.isfile(os.path.join(qdir, "queue.json"))     # just started, no status yet
    return bool(st.get("running")) and int(st.get("pid", 0)) == pid


def _pid_alive_os(pid: int) -> bool:
    """True if ``pid`` is a running Blender (or Python, in tests) process. This app's own number never counts: a
    stale pid that happens to be ours must not show "running", and Stop now must not end the app (0068 row 19g)."""
    if pid <= 0 or pid == os.getpid():
        return False
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel32.GetExitCodeProcess.restype = wintypes.BOOL
        kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                        ctypes.POINTER(wintypes.DWORD)]
        kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        handle = kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != 259:  # STILL_ACTIVE
                return False
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            if not kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                return False
            from .. import winexe
            exe = os.path.basename(buf.value).lower()
            return winexe.is_blender_program(exe) or exe.startswith("python")
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:                                   # a finished child that was never waited for
        pid_done, _ = os.waitpid(pid, os.WNOHANG)
        return pid_done == 0
    except ChildProcessError:
        return True
    except OSError:
        return True


def queue_root() -> str:
    return os.path.join(render.default_output_dir(bpy.context.scene), "_queue")


PACKAGE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def runner_command(queue_dir: str, exe: str | None = None) -> list[str]:
    from .. import winexe
    exe = bpy.app.binary_path if exe is None else exe
    if exe and winexe.is_blender_program(exe):          # "Fresing Render.exe" too (task 0177)
        return [exe, "--background", "--python", RUNNER, "--", queue_dir, PACKAGE]
    # Blender as a Python module (tests): run the runner with this Python and import the
    # package by its folder name (Blender's "bl_ext" namespace only exists inside Blender)
    return [sys.executable, RUNNER, queue_dir, os.path.basename(PACKAGE_DIR)]


def _out_dir(scene) -> str:
    return render.default_output_dir(scene)


def new_queue_dir(root: str) -> str:
    """A folder name no other start can share: the time plus a random part (two starts in the same second, or two
    PCs on one share, used to get one folder). An existing folder is refused, never reused (0068 row 2)."""
    os.makedirs(root, exist_ok=True)
    qdir = os.path.join(root, time.strftime("%Y-%m-%d_%H%M%S") + "_" + uuid.uuid4().hex[:6])
    os.makedirs(qdir)                        # FileExistsError (an OSError) rather than sharing a folder
    return qdir


def start(context, only=None) -> str:
    """Save a snapshot of the project with the waiting jobs and start the runner. Returns the queue folder.
    ``only``: job IDs to start (the new job of Render animation / Time test while a delayed start waits for the
    others, 0068 row 5); None = every waiting job (task 0852g: a stopped or failed one waits for ``again``)."""
    scene = context.scene
    if pc_mode():
        return _start_pc(context, only)
    s = scene.fresing
    from . import compat
    if compat.blocked(scene):                    # task 0352: its copy would be rendered by an older app
        raise RuntimeError(compat.blocked(scene))
    from . import review_try
    review_try.gate(scene, "The render queue")   # task 0777: its copy would hold the tried value
    if is_running(scene):
        raise RuntimeError("The queue is already running")
    busy = busy_job(scene)
    if busy:                                 # its temporary state would be copied and rendered (0118 row 11)
        raise RuntimeError(busy_note(busy))
    waiting = [j for j in s.queue if j.status == "WAITING" and (only is None or j.job_id in only)]
    if not waiting:
        raise RuntimeError(nothing_words(scene))
    out_dir = _out_dir(scene)
    os.makedirs(out_dir, exist_ok=True)
    root = os.path.join(out_dir, "_queue")
    live = live_queue_for(root, {j.job_id for j in waiting})
    if live:                                 # e.g. started before the app was restarted: never render them twice
        _adopt(scene, live)
        raise RuntimeError("These jobs are already being rendered by a queue started at "
                           f"{time.strftime('%H:%M', time.localtime(live['started']))}"
                           + (f" on {live['host']}" if live["host"] and live["host"] != _host() else "")
                           + ": wait for it or stop it first")
    _tidy_old_queues(root)
    qdir = new_queue_dir(root)
    blend = os.path.join(qdir, f"{render._safe(_model_stem(scene))}.blend")
    from . import locations
    also = locations.also_dir(scene)             # task 0272: "Also save a copy to" – the runner copies each output
    jobs = []
    for j in waiting:
        j.status = "WAITING"
        j.progress = 0.0
        j.message = "Waiting"
        jobs.append({"id": j.job_id, "kind": j.kind, "shot": j.shot, "animation": j.animation,
                     "camera": j.camera, "quality": j.quality, "out_dir": out_dir, "label": j.label,
                     "finished_dir": render.finished_dir(scene),
                     "watermark": bool(j.watermark), "scheme": j.scheme, "also_dir": also,
                     "piece": [j.piece_first, j.piece_last] if j.piece_first else [],
                     "blend": blend, "project": j.project, "name": qs.project_name(j.project),
                     "pace": _PACES.get(j.job_id), "instructions": _EXTRA.get(j.job_id)})
    s.queue_dir = qdir
    there = server_link.queue_keys()             # task 0878a: {} = this PC renders
    save_copy(scene, blend)
    with open(os.path.join(qdir, "queue.json"), "w", encoding="utf-8") as fh:
        json.dump({"blend": blend, "project": bpy.data.filepath, "host": _host(), "started": time.time(),
                   "jobs": jobs, "when_done": when_done(), "alone": only is not None,
                   "apps_dir": apps_dir(),
                   "app_pid": app_pid(), **there}, fh, indent=1)
    proc = _spawn(qdir)
    s.queue_pid = proc.pid
    _RUNS[qdir] = {"pid": proc.pid, "dir": qdir, "killed": False, "project": _project_key(),
                   "label": os.path.basename(bpy.data.filepath)}
    ensure_polling()
    return qdir


def save_copy(scene, blend: str) -> None:
    """The project saved as a copy for the renderer (never shown in a file browser): '//…' settings made absolute (bug
    hunt row 18), and no thumbnail – task 0551a (0552 F7): the thumbnail is the 3D view drawn once more, 20.7 of
    22.8 s at 100,000 parts. The preference is put back as it was, unchanged for Blender's own saving of them."""
    prefs = bpy.context.preferences
    fp = getattr(prefs, "filepaths", None)
    old = getattr(fp, "file_preview_type", None)
    dirty = prefs.is_dirty
    undo = _absolute_paths(scene)
    from . import units_choice
    units_undo = units_choice.stamp_job()         # task 0705: the job carries the user's units
    try:
        if old is not None and old != "NONE":
            fp.file_preview_type = "NONE"
        bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True, compress=False, relative_remap=True)
        server_link.write_outside(blend)          # task 0878a: nothing without a server set up
    finally:
        units_choice.unstamp_job(units_undo)
        for owner, key, value in undo:
            owner[key] = value
        if old is not None and fp.file_preview_type != old:
            fp.file_preview_type = old
            prefs.is_dirty = dirty


def _spawn(qdir: str, exe: str | None = None) -> subprocess.Popen:
    """Start the background renderer on ``qdir``: its own process group, so it keeps going when the app closes. A run for
    the render server: the program that sends it there takes the renderer's place (task 0878a)."""
    env = dict(os.environ)
    there = server_link.goes_there(qdir)
    cmd = server_link.command(qdir) if there else runner_command(qdir, exe)
    if cmd[0] == sys.executable and not there:
        # Blender as a Python module: only the folder that holds this package (Blender's own
        # script folders on sys.path would shadow the real bpy module)
        env["PYTHONPATH"] = os.path.dirname(PACKAGE_DIR)
    kwargs = {}
    if sys.platform == "win32":
        # its own process group without a window: keeps running when the app closes
        kwargs["creationflags"] = (getattr(subprocess, "CREATE_NO_WINDOW", 0)
                                   | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    else:
        kwargs["start_new_session"] = True
    with open(os.path.join(qdir, "log.txt"), "a" if there else "w", encoding="utf-8") as log:   # the child keeps its own handle
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, cwd=qdir, **kwargs)
    _PROCS[proc.pid] = proc
    return proc


_RUN_KEYS = ("id", "kind", "shot", "animation", "camera", "quality", "out_dir", "finished_dir", "label", "watermark",
             "scheme",
             "also_dir", "piece", "blend", "project", "name", "pace", "instructions", "dirs")


def _alive_any(pid: int, qdir: str = "") -> bool:
    """A renderer (``qdir``: its folder) or another app (no folder) still lives."""
    return _pid_alive(pid, qdir) if qdir else _pid_alive_os(pid)


def _claim(path: str, after_run: bool = False) -> None:
    """Task 0551a (review 0551, 0515 #5): who starts the renderer is decided under the store's lock – two app windows
    at the same clock both started one. Raises RuntimeError with the reason when another one starts it."""
    why = qs.edit(path, lambda d: qs.claim_start(d, os.getpid(), _host(), time.time(), _alive_any, after_run))
    if why:
        raise RuntimeError(why)


def _unclaim(path: str) -> None:
    try:
        qs.edit(path, lambda d: qs.end_start(d, os.getpid()))
    except Exception:  # noqa: BLE001 - it runs out by itself (STARTING_FOR)
        pass


def own_only(scene, only=None):
    """The Client view starts its own project's jobs only (task 0551a); elsewhere ``only`` as it is."""
    if not client_view(scene):
        return only
    own = {r.job_id for r in scene.fresing.queue if is_own(scene, r)}
    return own if only is None else set(only) & own


def _start_pc(context, only=None, start_at: float = 0.0) -> str:
    """Start queue with the PC's one queue (task 0515): every project's waiting jobs, in the list's order. The open
    project's jobs render a copy made now (as before); other projects' jobs the copy made when they were added (or,
    without one, the project's saved file). ``start_at``: the renderer waits for that time (the app closes)."""
    scene = context.scene
    if is_running(scene):
        raise RuntimeError("The queue is already running")
    push(scene)
    alone = only is not None                     # task 0703: one job started by itself never sleeps / shuts down
    only = own_only(scene, only)
    path = store_path()
    if not qs.pending(qs.read(path), only):
        raise RuntimeError(nothing_words(scene))
    ident = project_ident()
    if any(qs.same_project(j.get("project", ""), ident) for j in qs.pending(qs.read(path), only)):
        from . import compat
        if compat.blocked(scene):                # task 0352: its copy would be rendered by an older app
            raise RuntimeError(compat.blocked(scene))
        from . import review_try
        review_try.gate(scene, "The render queue")   # task 0777: its copy would hold the tried value
        busy = busy_job(scene)
        if busy:                                 # its temporary state would be copied and rendered (0118 row 11)
            raise RuntimeError(busy_note(busy))
    _claim(path)
    try:
        jobs = qs.pending(qs.read(path), only)   # as they are now that this app starts it
        if not jobs:
            raise RuntimeError(nothing_words(scene))
        own = [j for j in jobs if qs.same_project(j.get("project", ""), ident)]
        blend = ""
        if own:
            _tidy_old_queues(os.path.join(_out_dir(scene), "_queue"))
        _tidy_runs(runs_root())
        qdir = new_queue_dir(runs_root())
        if own:
            blend = os.path.join(qdir, f"{render._safe(_model_stem(scene))}.blend")
            out_dir = _out_dir(scene)
            os.makedirs(out_dir, exist_ok=True)
            from . import locations
            also = locations.also_dir(scene)
            fin = render.finished_dir(scene)        # task 0516: finished outputs to the customer folder
            rows = {r.job_id: r for r in scene.fresing.queue}
            for j in own:                            # the open project: its renders go where it says now
                j.update(blend=blend, dirs=qs.started_into(j, out_dir), out_dir=out_dir, finished_dir=fin, also_dir=also)
                row = rows.get(j["id"])              # task 0703: the size it renders now (its row keeps it)
                size = job_size(scene, row) if row is not None else None
                if size:
                    j["size"] = list(size)
            save_copy(scene, blend)
        return _launch(qdir, jobs, blend, start_at, scene, alone=alone)
    except BaseException:
        _unclaim(path)
        raise


def _launch(qdir: str, jobs: list[dict], blend: str, start_at: float = 0.0, scene=None, exe: str | None = None,
            after: dict | None = None, alone: bool = False) -> str:
    """Write the run's queue.json, mark its jobs waiting in the PC queue and start the renderer (no bpy needed: the
    app may be closing). ``after``: the renderer still running ({"dir", "pid"}) – this one waits for it to end.
    ``alone`` (task 0703): one job started by itself (Render animation, Time test, Current view) – the queue's end
    never sleeps or shuts down the PC for it."""
    path = store_path()
    there = server_link.queue_keys(ending=scene is None)     # task 0878a: {} = this PC renders
    run_jobs = [{k: j.get(k, "") if k not in ("pace", "instructions") else j.get(k) for k in _RUN_KEYS} for j in jobs]
    with open(os.path.join(qdir, "queue.json"), "w", encoding="utf-8") as fh:
        json.dump({"blend": blend, "project": "", "host": _host(), "started": time.time(), "jobs": run_jobs,
                   "store": path, "start_at": float(start_at or 0.0), "after": after or {},
                   "when_done": when_done(), "alone": bool(alone), "apps_dir": apps_dir(),
                   "app_pid": app_pid(), **there}, fh, indent=1)
    ids = {j["id"] for j in jobs}
    msg = "Waiting" if not start_at else f"Waits for the start at {time.strftime('%H:%M', time.localtime(start_at))}"
    me = os.getpid()

    proc = _spawn(qdir, exe)                     # the store names a renderer only once it runs (independent review)

    sizes = {j["id"]: j["size"] for j in jobs if j.get("size")}
    places = {j["id"]: {k: j.get(k, "") for k in ("out_dir", "finished_dir", "also_dir", "dirs")}
              for j in jobs if j.get("dirs")}

    def change(d):
        for j in d["jobs"]:
            if j["id"] in ids:
                j.update(places.get(j["id"], {}))    # task 0952: the job knows where its pictures are
                j.update(status="WAITING", progress=0.0, message=msg)
                if j["id"] in sizes:                 # task 0703: the size this start renders
                    j["size"] = sizes[j["id"]]
        d["run"] = {"dir": qdir, "pid": proc.pid, "host": _host(), "started": time.time(), "start_at": start_at}
        if after:
            d["run"]["after"] = dict(after)
        qs.end_start(d, me)
    for n in range(3):                           # it runs now: never an error for it (the poll follows it anyway)
        try:
            qs.edit(path, change)
            break
        except qs.Busy as exc:
            if n == 2:
                print("Fresing Render: the renderer runs, the queue's file could not say so yet:", exc)
    _RUNS[qdir] = {"pid": proc.pid, "dir": qdir, "killed": False, "project": "", "label": ""}
    if scene is not None:
        s = scene.fresing
        s.queue_pid, s.queue_dir = proc.pid, qdir
        _PULLED["stamp"] = None
        pull(scene)
        sync(scene)
        ensure_polling()
    return qdir


KEEP_RUNS = 20                               # the newest renderer folders kept (their logs)


def _tidy_runs(root: str) -> None:
    """Old renderer folders of the PC queue: the newest KEEP_RUNS stay (their logs), older ended ones go."""
    if not os.path.isdir(root):
        return
    names = sorted(os.listdir(root), reverse=True)[KEEP_RUNS:]
    for name in names:
        qd = os.path.join(root, name)
        if os.path.isdir(qd) and _finished(qd):
            shutil.rmtree(qd, ignore_errors=True)


def spawn_waiting(when: float, exe: str | None = None) -> str:
    """The app closes while a later start waits and the user keeps it (task 0515 point 2): the renderer starts now
    and waits for the time by itself. Reads only the PC queue's file – no bpy (also called when Python ends).
    Returns its folder ('' when nothing waits)."""
    path = store_path()
    data = qs.read(path)
    run = data.get("run") or {}
    after, taken = busy_run(run)
    jobs = [j for j in qs.pending(data) if j["id"] not in taken]
    if not jobs:
        return ""
    _claim(path, after_run=after is not None)
    try:
        root = runs_root()
        _tidy_runs(root)
        qdir = new_queue_dir(root)
        return _launch(qdir, jobs, "", when, None, exe or _EXE["path"] or None, after=after)
    except BaseException:
        _unclaim(path)
        raise


def busy_run(run) -> tuple[dict | None, set]:
    """Task 0551a (review 0551, 0515 #2): a renderer still running when the app closes – ({"dir", "pid"}, the ids it
    still renders itself), or (None, set()). The later start's renderer waits for it, then renders the rest."""
    run = run or {}
    pid, qdir = int(run.get("pid", 0) or 0), run.get("dir", "")
    if not pid or not qdir or not _pid_alive(pid, qdir):
        return None, set()
    st = read_status(qdir).get("jobs", {})
    taken = {q.get("id") for q in _queued_jobs(qdir)
             if not skipped(qdir, q.get("id", "")) and st.get(q.get("id"), {}).get("status", "WAITING")
             in ("WAITING", "RUNNING")}
    return {"dir": qdir, "pid": pid}, taken


def renderer_busy_words(clock: str) -> str:
    """The quit question's line while a render still runs (task 0551a)."""
    return (f"A render is still running: the jobs that wait start after it, at {clock} at the earliest – "
            "the PC must stay on")


def at_exit() -> None:
    """Python ends with the app: a later start that still waits is kept – the renderer waits for it (the window's
    close button cannot ask; File > Quit and Ctrl+Q ask first, fresing.queue_quit)."""
    try:
        drop_app()                           # task 0703: this window's note for the renderer goes with it
    except Exception:  # noqa: BLE001
        pass
    try:
        lesson_jobs_out()
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: the lesson's renders stay in the queue:", exc)
    try:
        if not _DELAY["when"] or not pc_mode() or _EXE.get("background", True):
            return
        spawn_waiting(_DELAY["when"])
        _DELAY["when"] = 0.0
    except Exception as exc:  # noqa: BLE001 - never stop the app from closing
        print("Fresing Render: the later start was not kept:", exc)


def lesson_jobs_out() -> int:
    """Task 0852g (0851b left it): the app closes while a lesson runs – the jobs its queue steps added that have not
    rendered leave the PC's queue, as when the lesson is ended. No bpy (Python is ending)."""
    lesson = sys.modules.get(__package__ + ".lesson")
    ids = lesson.jobs_at_exit() if lesson is not None and pc_mode() else set()
    if not ids:
        return 0
    out = {j["id"] for j in qs.read(store_path())["jobs"] if j["id"] in ids and j.get("status") in qs.PENDING}
    return len(qs.edit(store_path(), lambda d: qs.remove(d, out))) if out else 0


def _host() -> str:
    import platform
    return platform.node()


def live_queue_for(root: str, job_ids, project: str | None = None) -> dict | None:
    """A queue folder under ``root`` that is still rendering any of ``job_ids`` of this project (``project``: the
    normcase path, default the open one; a copy saved under another name has the same job IDs): on this PC its
    runner is alive; on another PC (a shared folder) it wrote in the last 15 minutes.
    {"dir", "pid", "host", "started"} or None."""
    project = _project_key() if project is None else project
    if not os.path.isdir(root) or not job_ids:
        return None
    for name in sorted(os.listdir(root), reverse=True):
        qd = os.path.join(root, name)
        try:
            with open(os.path.join(qd, "queue.json"), encoding="utf-8") as fh:
                q = json.load(fh)
        except (OSError, ValueError):
            continue
        if not {j.get("id") for j in q.get("jobs", [])} & set(job_ids):
            continue
        made_from = q.get("project") or ""
        if (os.path.normcase(os.path.abspath(made_from)) if made_from else "") != project:
            continue
        st = read_status(qd)
        host = st.get("host") or q.get("host") or ""
        pid = int(st.get("pid", 0) or 0)
        info = {"dir": qd, "pid": pid, "host": host, "started": float(st.get("started") or q.get("started") or 0)}
        if not st:                               # just started, no status yet: live for a minute
            if time.time() - _last_write(qd) < 60:
                return info
            continue
        if not st.get("running"):
            continue
        if host and host != _host():
            if time.time() - _last_write(qd) < 15 * 60:
                return info
        elif _PROCS.get(pid) is not None and _PROCS[pid].poll() is None or _pid_alive_os(pid):
            return info
    return None


def _adopt(scene, live: dict) -> None:
    """Follow a live queue of this project found on disk (this PC): the panel shows its jobs running again."""
    if not live["pid"] or (live["host"] and live["host"] != _host()):
        return
    run = _RUNS.setdefault(live["dir"], {"pid": live["pid"], "dir": live["dir"], "killed": False,
                                         "project": _project_key(), "label": os.path.basename(bpy.data.filepath)})
    run["pid"] = live["pid"]
    scene.fresing.queue_dir, scene.fresing.queue_pid = live["dir"], live["pid"]
    ensure_polling()


def find_live(scene) -> bool:
    """When a project is opened: a queue of its jobs still rendering on this PC (started before the app was
    restarted, or its folder not saved in the file) is followed again. True when one was found."""
    s = scene.fresing
    ids = {j.job_id for j in s.queue if j.status in ("WAITING", "RUNNING")}
    if not ids:
        return False
    try:
        live = live_queue_for(os.path.join(_out_dir(scene), "_queue"), ids)
    except OSError:
        return False
    if live and live["pid"] and (not live["host"] or live["host"] == _host()):
        _adopt(scene, live)
        return True
    return False


def _last_write(qdir: str) -> float:
    """Newest change of the runner's files in ``qdir`` (the log grows with every frame)."""
    newest = 0.0
    for f in ("status.json", "log.txt", "queue.json"):
        try:
            newest = max(newest, os.path.getmtime(os.path.join(qdir, f)))
        except OSError:
            pass
    return newest


# ---------------------------------------------------------------------------
# delayed start (task 0050): "Start in ..." / "Start at ..."
# ---------------------------------------------------------------------------

# one delayed start per open project; kept only in this session (not in the file)
_DELAY = {"when": 0.0, "project": "", "note": ""}
_DELAY_TICK = 30.0                      # the timer looks this often; the panel text refreshes about once a minute


def _project_key() -> str:
    return os.path.normcase(os.path.abspath(bpy.data.filepath)) if bpy.data.filepath else ""


def delay_pending() -> bool:
    return bool(_DELAY["when"])


def delay_remaining() -> float:
    """Seconds until the delayed start (0 when none is set)."""
    return max(0.0, _DELAY["when"] - time.time()) if _DELAY["when"] else 0.0


def delay_clock() -> str:
    """The clock time of the delayed start, e.g. '18:30' ('' when none is set)."""
    return time.strftime("%H:%M", time.localtime(_DELAY["when"])) if _DELAY["when"] else ""


def seconds_until_clock(hour: int, minute: int, now: float | None = None) -> float:
    """Seconds from now to the next HH:MM (today, or tomorrow when it has passed)."""
    now = time.time() if now is None else now
    lt = time.localtime(now)
    target = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, int(hour), int(minute), 0, 0, 0, -1))
    if target <= now:
        target = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + 1, int(hour), int(minute), 0, 0, 0, -1))
    return target - now


def describe_delay() -> str:
    """'Starts in 2 h 14 min - at 18:30' for the panel."""
    secs = delay_remaining()
    mins = int(secs // 60) + (1 if secs % 60 else 0)
    h, m = divmod(mins, 60)
    left = f"{h} h {m:02d} min" if h else f"{m} min" if m else "under a minute"
    return f"Starts in {left} - at {delay_clock()}"


def schedule(scene, seconds: float) -> None:
    """Start the queue by itself after ``seconds`` (the app must stay open)."""
    if is_running(scene):
        raise RuntimeError("The queue is already running")
    if not any(j.status == "WAITING" for j in scene.fresing.queue):
        raise RuntimeError(nothing_words(scene))
    _DELAY.update(when=time.time() + max(0.0, float(seconds)), project=_project_key(), note="")
    if bpy.app.timers.is_registered(_delay_tick):
        bpy.app.timers.unregister(_delay_tick)
    bpy.app.timers.register(_delay_tick, first_interval=min(_DELAY_TICK, max(0.2, float(seconds))), persistent=True)
    keep_awake(True)                         # Windows must not sleep before the start (0068 row 19e)


def cancel_delay(note: str = "") -> None:
    _DELAY.update(when=0.0, project="", note=note)
    if bpy.app.timers.is_registered(_delay_tick):
        bpy.app.timers.unregister(_delay_tick)
    keep_awake(False)


def project_saved() -> None:
    """save_post: the open project now has this file name (first Save, or Save As). A delayed start follows it
    instead of taking it for another project (0068 row 1); so does the run the scene names."""
    if _DELAY["when"]:
        _DELAY["project"] = _project_key()
    new = project_ident()
    old, _IDENT["last"] = _IDENT["last"], new
    if pc_mode() and old and not qs.same_project(old, new) and not _still_open(old):
        # task 0515: its jobs follow its first save; task 0551a (review 0551, 0515 #4): and every Save As – the old
        # file keeps none of them (unless another app window still has it open)
        name = qs.project_name(new)
        try:
            qs.edit(store_path(), lambda d: qs.rekey(d, old, new, name))
        except qs.Busy:
            _IDENT["last"] = old                 # tried again at the next save
            return
        # Save As also applies to the versions an undo can bring back.
        for j in _ROWS.values():
            if qs.same_project(j.project, old):
                j.project = new
        _PULLED["stamp"] = None
    try:
        run = _RUNS.get(bpy.context.scene.fresing.queue_dir)
    except AttributeError:
        run = None
    if run is not None:
        run["project"], run["label"] = _project_key(), os.path.basename(bpy.data.filepath)


def _still_open(path: str) -> bool:
    """Another app window (or someone else) has this project open now: its jobs stay with it."""
    if not path or path.startswith(qs.UNSAVED):
        return False
    try:
        from . import project_lock
        return project_lock.other_user(path) is not None
    except Exception:  # noqa: BLE001
        return False


# ---------------------------------------------------------------------------
# memory before a renderer starts (task 0551a, 0552 F7: at 100,000 parts the renderer's copy needed the project's 7 GB
# a second time, and a 16 GB PC killed the app)
# ---------------------------------------------------------------------------

MEMORY_FACTOR = 5.0          # MB a project needs opened and worked out, per MB of its uncompressed .blend (measured
#                              on the web machine: 4.7 – 4.8 for meshes of 2,000 and 10,000 parts – the bulk of a big
#                              model; a small project with packed pictures needs less)
RENDERER_MB = 400            # the renderer's own Blender before a project is opened (measured 276 MB, + Cycles)
_MEM = {"peak_at_load": 0.0}


def _app_memory_mb() -> tuple[float, float]:
    """(memory this app uses now, the most it has used), MB. Windows: the working set and its peak
    (GetProcessMemoryInfo, as pccheck.heavy); Linux: VmRSS / VmHWM. (0, 0) when it cannot be told."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class COUNTERS(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(COUNTERS), wintypes.DWORD]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            c = COUNTERS()
            c.cb = ctypes.sizeof(COUNTERS)
            if psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
                # Windows trims the working set (a window made small): its private memory counts too
                return (max(c.WorkingSetSize, c.PagefileUsage) / 2 ** 20,
                        max(c.PeakWorkingSetSize, c.PeakPagefileUsage) / 2 ** 20)
        except Exception:  # noqa: BLE001
            pass
        return 0.0, 0.0
    now = peak = 0.0
    try:
        with open("/proc/self/status", encoding="utf-8") as fh:
            for ln in fh:
                if ln.startswith("VmRSS:"):
                    now = int(ln.split()[1]) / 1024
                elif ln.startswith("VmHWM:"):
                    peak = int(ln.split()[1]) / 1024
    except (OSError, ValueError):
        pass
    return now, peak


def note_loaded() -> None:
    """A project was opened: a new top of the app's memory from here on is this project's own."""
    _MEM["peak_at_load"] = _app_memory_mb()[1]


def _own_mb() -> float:
    """The open project's memory: the app's top since the project was opened when it set one (a render in the app,
    a Build), else what the app holds now."""
    now, peak = _app_memory_mb()
    return peak if peak > _MEM["peak_at_load"] + 1.0 else now


def _free_mb() -> float | None:
    env = os.environ.get("FRESING_QUEUE_FREE_MB", "").strip()       # tests
    if env.isdigit():
        return float(env)
    from ..core import clash_pool
    free = clash_pool.free_memory()
    return free / 2 ** 20 if free else None


def memory_need_mb(scene, only=None) -> float:
    """The memory the renderer needs for the jobs it would start (one project open at a time: the biggest)."""
    if not pc_mode():
        return _own_mb()
    try:
        jobs = qs.pending(qs.view(store_path()), own_only(scene, only))
    except qs.Busy:
        return 0.0
    ident, need = project_ident(), 0.0
    for j in jobs:
        if qs.same_project(j.get("project", ""), ident):
            mb = _own_mb()
        else:
            src = j.get("blend") or j.get("project", "")
            try:
                mb = os.path.getsize(src) / 2 ** 20 * MEMORY_FACTOR + RENDERER_MB
            except OSError:
                mb = 0.0
        need = max(need, mb)
    return need


def memory_words(scene, only=None) -> str:
    """'' when the renderer fits in the PC's free memory, else the words that say so before it starts."""
    try:
        return qs.memory_words(memory_need_mb(scene, only), _free_mb())
    except Exception:  # noqa: BLE001 - never stop a start over a guess
        return ""


_AWAKE = {"on": False}


def _set_execution_state(flags: int) -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(flags))
    except Exception:  # noqa: BLE001
        pass


def keep_awake(on: bool) -> None:
    """Windows: no sleep while a delayed start waits (the runner keeps the PC awake once it renders). Called on the
    app's main thread (where Blender's timers run), cleared when the delay ends either way."""
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
    if on == _AWAKE["on"]:
        return
    _AWAKE["on"] = on
    _set_execution_state(ES_CONTINUOUS | ES_SYSTEM_REQUIRED if on else ES_CONTINUOUS)


def delay_lost(why: str = "") -> None:
    """A project is being closed or opened. Task 0515 (user tests V9): the later start is kept – it belongs to the
    PC's one queue, not to a project (before 0515 it was cancelled here)."""
    return None


def take_note() -> str:
    note, _DELAY["note"] = _DELAY["note"], ""
    return note


def start_delayed_now(context) -> str:
    """Do what Start queue does, now; the delay ends either way. Returns the queue folder."""
    cancel_delay()
    return start(context)


def delay_waits_for_run(scene) -> bool:
    """The delayed start is due but another render of this project is still going: it starts when that ends."""
    return delay_pending() and delay_remaining() <= 0 and is_running(scene)


def _redraw() -> None:
    """Every window that can show the queue: the main window's side panel and the Make window, which is a window of
    its own (0456 row 7: its progress stood still until the mouse moved)."""
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
    except Exception:  # noqa: BLE001 - a window that is closing
        pass


redraw = _redraw


def busy_job(scene) -> str:
    """The long job that is changing this project for a while (bug hunt 0118 row 11): "House bake", "Web 3D export"
    or "Clash check" while it runs, else "". Its temporary objects, weather and hiding must never reach the queue's
    copy of the project (nor a saved file)."""
    if scene is None:
        return ""
    try:
        from . import rebake
        if rebake.running(scene):
            return "Cable re-bake"
    except Exception:                                # noqa: BLE001
        pass
    try:
        from . import ops_ground_drag
        if ops_ground_drag.RUNNING["op"] is not None:                        # task 0797: a thing is held by the mouse
            return "Drag over the ground"
        from . import drive_view
        if drive_view.STATE["hold"] is not None or drive_view.STATE["tool"] is not None:     # task 0846c
            return "Path in the view"
        from . import make_place
        if make_place.job() is not None and make_place.job().putting:            # task 0863c
            return "Making of the place"
    except Exception:                                # noqa: BLE001
        pass
    for mod, label in (("ops_house", "House bake"), ("web3d", "Web 3D export"), ("clash", "Clash check"),
                       ("quick_look", "Quick look"), ("review_marks", "Check of the motions")):
        try:
            module = importlib.import_module(f"{__package__}.{mod}")
            rt = module.runtime(scene)
            if rt.get("running") and not rt.get("beside"):    # (task 0852h: the check beside a render changes nothing
                return label                                 # between two of its steps)
        except Exception:                            # noqa: BLE001 - a module that cannot load runs nothing
            continue
    return ""


def busy_note(busy: str) -> str:
    return (f"The {busy} is running and has changed the project for a while: start the queue when it is done "
            f"(or Cancel it first)")


def warn_busy_save(scene) -> str:
    """Before Ctrl+S: a long job's temporary state goes into the file. Blender cannot stop the save; say so."""
    busy = busy_job(scene)
    if not busy:
        return ""
    note = (f"Saved while the {busy} runs: the file holds its temporary state. Save again when it is done "
            f"(the {busy} puts the project back at its end)")
    try:
        scene.fresing.last_message = note
    except Exception:                                # noqa: BLE001
        pass
    print("Fresing Render:", note)
    return note


def _delay_tick():
    if not _DELAY["when"]:
        return None
    if time.time() < _DELAY["when"]:
        _redraw()
        return min(_DELAY_TICK, max(0.2, _DELAY["when"] - time.time()))
    scene = bpy.context.scene
    if is_running(scene) or busy_job(scene):         # e.g. a Time test started during the day, a House bake (0118
        _redraw()                                    # row 11): start after it
        return _DELAY_TICK / 3
    try:
        qdir = start_delayed_now(bpy.context)
        scene.fresing.last_message = f"Queue started on time ({qdir})"
    except (RuntimeError, OSError) as exc:           # already running, emptied, or the folder is not writable
        _DELAY["note"] = f"The delayed start did not start the queue: {exc}"
        scene.fresing.last_message = _DELAY["note"]
    _redraw()
    return None


_PROCS: dict[int, subprocess.Popen] = {}

PATH_KEYS = ("hdri_path", "light_hdri_path", "brand_logo", "brand_font")    # file settings of scene.fresing


def _absolute_paths(scene) -> list:
    """Make every '//…' file setting absolute for the queue's copy (it is saved in another folder, and Blender only
    remaps its own file paths). Written as ID properties, so no world rebuild runs. Returns what to put back."""
    if not bpy.data.filepath:
        return []
    undo = []

    def fix(owner, key):
        val = owner.get(key)
        if isinstance(val, str) and val.startswith("//"):
            undo.append((owner, key, val))
            owner[key] = os.path.normpath(bpy.path.abspath(val))

    s = scene.fresing
    for key in PATH_KEYS:
        fix(s, key)
    for anim in s.animations:
        fix(anim, "music_file")
        for card in anim.cards:
            fix(card, "path")
    for shot in s.shots:                         # a saved scene keeps its 360° photo in its world settings
        try:
            data = json.loads(shot.world or "{}")
        except ValueError:
            continue
        changed = False
        for key in ("hdri_path", "light_hdri_path"):
            val = data.get(key)
            if isinstance(val, str) and val.startswith("//"):
                data[key] = os.path.normpath(bpy.path.abspath(val))
                changed = True
        if changed:
            undo.append((shot, "world", shot.world))
            shot["world"] = json.dumps(data)
    return undo


def skip(scene, job_id: str) -> None:
    """A waiting job was taken out of the list while the queue runs: the runner leaves it out (bug hunt row 17a)."""
    _pid, qdir = current(scene)
    if qdir:
        try:
            open(os.path.join(qdir, f"skip_{job_id}"), "w").close()
        except OSError:
            pass


def skipped(qdir: str, job_id: str) -> bool:
    return bool(qdir) and os.path.exists(os.path.join(qdir, f"skip_{job_id}"))


TIDY_AFTER = 24 * 3600                       # a queue folder untouched this long is certainly not running


def _finished(qd: str) -> bool:
    """May this queue folder's project copy go? Only when its runner has ended: the status says so, or the runner
    was on this PC and is gone, or nothing was written for a day. A queue that has just started (no status yet) or
    runs on a colleague's PC from the same shared folder is kept (0068 row 2)."""
    if time.time() - _last_write(qd) > TIDY_AFTER:
        return True
    st = read_status(qd)
    if not st:
        return False                         # just started (or the status is being written)
    if not st.get("running"):
        return True
    host = st.get("host", "")
    if host and host != _host():
        return False
    pid = int(st.get("pid", 0) or 0)
    if not host and not any(r["dir"] == qd for r in _RUNS.values()):
        return False                         # an older runner on an unknown PC: wait for the day to pass
    return not _pid_alive_os(pid) and not (_PROCS.get(pid) is not None and _PROCS[pid].poll() is None)


def _tidy_old_queues(root: str) -> None:
    """Remove project copies left by queues that have ended (they can be big on a share)."""
    if not os.path.isdir(root):
        return
    for name in os.listdir(root):
        qd = os.path.join(root, name)
        if not os.path.isdir(qd):
            continue
        if not _finished(qd):
            continue                         # a queue that may still be running
        for f in os.listdir(qd):
            if f.endswith((".blend", ".blend1", ".blend" + OUTSIDE)):
                try:
                    os.remove(os.path.join(qd, f))
                except OSError:
                    pass


def stop_own(scene) -> bool:
    """Task 0551a (review 0551, 0515 #7): Stop in the Client view while the renderer also has other projects' jobs –
    only this project's jobs stop (the one rendering after its frame, the waiting ones are left out); the others go
    on. False when this is not the case (then Stop stops the whole renderer, as everywhere else)."""
    if not client_view(scene):
        return False
    _pid, qdir = current(scene)
    if not qdir or not is_running(scene):
        return False
    queued = {q.get("id") for q in _queued_jobs(qdir)}
    own = {r.job_id for r in scene.fresing.queue if is_own(scene, r)}
    if not queued - own:
        return False
    for jid in queued & own:
        try:
            open(os.path.join(qdir, f"stop_{jid}"), "w").close()
        except OSError:
            pass
    return True


OWN_STOP_WORDS = "This project's jobs stop after this frame – other projects' jobs go on rendering"


def stop(scene) -> None:
    _pid, qdir = current(scene)
    if stop_own(scene):
        return
    for d in (qdir, _after_dir()):
        if d:
            try:
                open(os.path.join(d, "stop"), "w").close()
            except OSError:
                pass


def _after_dir() -> str:
    """The renderer a waiting renderer waits for (task 0551a: the app closed while a render ran)."""
    if not pc_mode():
        return ""
    return ((_store_run() or {}).get("after") or {}).get("dir", "")


def _kill_pid(pid: int) -> None:
    proc = _PROCS.get(pid)
    try:
        if proc is not None:
            proc.kill()
            proc.wait(timeout=3.0)               # task 0852g: Start queue / Render again right after works
        elif pid and _pid_alive_os(pid):          # checked: it is a Blender, not a reused number
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=10,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            else:
                os.kill(pid, 15)
    except Exception:
        pass


def kill(scene) -> None:
    """Stop at once (the frame being rendered is lost). Task 0852g (owner's answer 2): only the job that renders is
    stopped, the others stay waiting. The Client view with other projects' jobs in the renderer: only this project's
    jobs stop, after this frame (``stop_own``)."""
    s = scene.fresing
    pid, qdir = current(scene)
    if stop_own(scene):
        return
    after = ((_store_run() or {}).get("after") or {}) if pc_mode() else {}
    apid = int(after.get("pid", 0) or 0)
    # independent review: only while its own status still names it – Windows hands out a number again quickly
    alive_after = bool(apid) and _pid_alive(apid, after.get("dir", ""))
    if qdir and not alive_after and server_link.goes_there(qdir) and _pid_alive(pid, qdir):
        # task 0878a: the server must hear it; the program here ends by itself then. A second click ends it at once
        first = not os.path.exists(os.path.join(qdir, "stop_now"))
        if first:
            open(os.path.join(qdir, "stop_now"), "w").close()
            stop(scene)
            return
    stop(scene)
    _kill_pid(pid)
    if alive_after:
        _kill_pid(apid)
        server_link.leave(after.get("dir", ""))
    if qdir:
        server_link.leave(qdir)              # task 0937: the program that would tell the server is gone
    one = _rendering_id(qdir) or (_rendering_id(after.get("dir", "")) if alive_after else "")
    # (looked at now that it is gone: it may just have gone on to the next job)
    run = _run_of(scene)
    if run is not None:                      # only this project's run: another project's queue keeps going
        run["killed"], run["stopped"] = True, one
    for j in s.queue:
        if j.status == "RUNNING" or j.status == "WAITING" and j.job_id == one:
            j.status = "STOPPED"
            j.message = qw.stopped_words(j.kind)
        elif j.status == "WAITING":
            j.progress, j.message = 0.0, "Waiting"
    if pc_mode():
        try:
            qs.edit(store_path(), lambda d: qs.stop_one(d, one))
        except qs.Busy:                          # the list says it already; the store follows at the next look
            return
        _PULLED["stamp"] = qs.stamp(store_path())


def _rendering_id(qdir: str) -> str:
    """The job a renderer renders, or is about to when none has begun yet ('' while it waits for its time, or when it
    was between two jobs)."""
    jobs = _queued_jobs(qdir)
    info = read_status(qdir).get("jobs", {})
    states = {q.get("id"): info.get(q.get("id"), {}).get("status", "WAITING") for q in jobs}
    now = next((jid for jid, st in states.items() if st == "RUNNING"), "")
    if now or any(st != "WAITING" for st in states.values()):
        return now
    try:
        with open(os.path.join(qdir, "queue.json"), encoding="utf-8") as fh:
            q = json.load(fh)
    except (OSError, ValueError):
        return ""
    if float(q.get("start_at") or 0) > time.time() or (q.get("after") or {}).get("dir"):
        return ""
    return next((jid for jid in states if not skipped(qdir, jid)), "")


def again(scene, job_id: str) -> bool:
    """Render again (task 0852g): a stopped or failed job waits once more; a film goes on where it stopped (its
    pictures are kept). A renderer that still runs has passed it: it renders at the next start. Raises qs.Busy."""
    row = next((j for j in scene.fresing.queue if j.job_id == job_id), None)
    if row is None or row.status not in qs.LEFT_OUT or not may_change(scene, row):
        return False
    qdir = current(scene)[1]
    if qdir:                                 # its old end, in that renderer's files, counts no more
        try:
            open(os.path.join(qdir, f"again_{job_id}"), "w").close()
        except OSError:
            pass
        _PASSED.pop(qdir, None)
    if pc_mode() and not qs.edit(store_path(), lambda d: qs.again(d, job_id)):
        pull(scene, force=True)              # another window was first
        return False
    row.status, row.progress, row.message, row.output = "WAITING", 0.0, "Waiting", ""
    if pc_mode():
        _PULLED["stamp"] = None
        if is_own(scene, row):
            _DIRTY.add(project_ident())      # it renders the project as it is now
            _snapshot_soon()
    return True


def read_status(qdir: str) -> dict:
    try:
        with open(os.path.join(qdir, "status.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def log_tail(qdir: str, lines: int = 6) -> str:
    try:
        with open(os.path.join(qdir, "log.txt"), encoding="utf-8", errors="replace") as fh:
            tail = fh.read().splitlines()[-lines:]
        return " | ".join(t.strip() for t in tail if t.strip())
    except OSError:
        return ""


_NOISE = ("color_management", "using ocio", "read prefs", "read blend", "blender 5.", "blender quit",
          "warning", "cuew initialization")
_ERROR = ("error", "out of memory", "memoryerror", "traceback", "exception", "killed", "segmentation", "crash",
          "cannot", "could not", "failed")


def last_error(qdir: str) -> str:
    """The last line of the renderer's log that says what went wrong ('' when none does): never Blender's start-up
    lines ("00:00.051 color_management | Using OCIO=…", 0663 row 13)."""
    try:
        with open(os.path.join(qdir, "log.txt"), encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()[-60:]
    except OSError:
        return ""
    for line in reversed(lines):
        text = line.strip()
        low = text.lower()
        if text and any(w in low for w in _ERROR) and not any(n in low for n in _NOISE):
            return text if len(text) <= 120 else text[:117] + "…"
    return ""


def died_words(qdir: str) -> str:
    """Task 0703 (0663 row 13): a job whose renderer stopped before it was done – one plain sentence (the log's raw
    lines stay in Open log)."""
    if not os.path.exists(os.path.join(qdir, "log.txt")):
        return f"The renderer did not start: {qw.AGAIN} tries once more (Open log says more if it happens again)"
    err = last_error(qdir)
    return ("The renderer stopped before this job was done – the app or the PC was closed, or Blender stopped"
            + (f" ({err})" if err else "") + f": {qw.AGAIN} renders it")


def _done_note(qdir: str, job_id: str) -> dict:
    """The runner writes done_<job>.json when a job has finished: a lost last status write cannot turn it into
    'Failed'."""
    try:
        with open(os.path.join(qdir, f"done_{job_id}.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _queued_jobs(qdir: str) -> list[dict]:
    try:
        with open(os.path.join(qdir, "queue.json"), encoding="utf-8") as fh:
            return json.load(fh).get("jobs", [])
    except (OSError, ValueError):
        return []


@functools.lru_cache(maxsize=64)
def _stopped_count(qdir, folder, first, last):
    """Count once per run, never on every timer tick. The renderer publishes only checked PNGs."""
    from ..core.words import plural
    try:
        n = sum(first <= (f := _frame_number(name)) <= last and name == f"frame_{f:04d}.png"
                for name in os.listdir(folder))
    except OSError:
        return ""
    return f"{plural(n, 'picture')} {'is' if n == 1 else 'are'} there, {last - first + 1 - n} to go"


def _stopped_message(qdir, info, message):
    film = info.get("film")
    if (isinstance(film, list) and len(film) == 3 and isinstance(film[0], str)
            and all(isinstance(v, int) for v in film[1:]) and 1 <= film[1] <= film[2]):
        count = _stopped_count(qdir, *film)
        if count:
            return f"{count}. {message}"
    return message


def sync(scene) -> bool:
    """Copy the runner's status into the job list. Returns True while the runner is going."""
    s = scene.fresing
    pid, qdir = current(scene)
    if not qdir:
        return False
    run = _run_of(scene)
    if run is not None and run["pid"]:      # after an undo (or a reopen) the scene may have lost these
        s.queue_pid, s.queue_dir = pid, qdir
    st = read_status(qdir)
    jobs_info = st.get("jobs", {})
    known = {j.job_id for j in s.queue}
    queued = _queued_jobs(qdir)
    for qj in ([] if pc_mode() else queued):  # jobs the scene lost (undo) are shown again (PC queue: pull does)
        if qj["id"] not in known and qj["id"] in jobs_info and not skipped(qdir, qj["id"]):
            j = s.queue.add()
            j.job_id, j.kind, j.label = qj["id"], qj["kind"], qj.get("label", "")
            j.shot, j.animation, j.camera, j.quality = qj["shot"], qj["animation"], qj["camera"], qj["quality"]
            j.watermark = bool(qj.get("watermark"))
            if qj.get("piece"):
                j.piece_first, j.piece_last = (int(x) for x in qj["piece"][:2])
    killed = bool(run and run["dir"] == qdir and run["killed"])
    alive = is_running(scene)
    if not alive and not killed and st.get("server") and st.get("running"):
        alive = _pick_up(scene, run, qdir)       # task 0878a: the PC was off, the server went on
    for j in s.queue:
        info = jobs_info.get(j.job_id)
        if not info or os.path.exists(os.path.join(qdir, f"again_{j.job_id}")):    # task 0852g: it waits once more
            continue
        status = info.get("status", j.status)
        done = _done_note(qdir, j.job_id)
        if done:                             # the runner's own note per finished job (0068 row 19h)
            info = dict(info, status="DONE", progress=100.0, message=done.get("message", ""),
                        output=done.get("output", ""))
            status = "DONE"
        if killed and (status == "RUNNING" or status == "WAITING" and j.job_id == run.get("stopped")):
            status = "STOPPED"                   # task 0852g: only the job that rendered; the others wait
            info = dict(info, message=qw.stopped_words(j.kind))
        elif status == "WAITING" and not alive:      # the renderer ended before its turn: it waits for the next start
            if j.status == "WAITING":
                j.progress, j.message = 0.0, "Waiting"
            continue
        if not alive and status == "RUNNING" and not killed:
            # task 0703 (0663 row 13): the renderer is gone (closed with the app, the PC restarted, a crash) – its last
            # status still says "RUNNING 5 %". A row that already ended keeps its end; one that has none fails once,
            # in plain words, and its old progress goes (the header said "5% done" with nothing running)
            if j.status in ("DONE", "FAILED", "STOPPED"):
                continue
            j.status, j.progress = "FAILED", 0.0
            j.message = _stopped_message(qdir, info, died_words(qdir))
            continue
        j.status = status
        j.progress = float(info.get("progress", j.progress))
        j.message = info.get("message", j.message)
        if status in ("STOPPED", "FAILED"):
            j.message = _stopped_message(qdir, info, j.message)
        j.output = info.get("output", j.output)
    if not alive:
        proc = _PROCS.pop(pid, None)
        if proc is not None:
            try:
                proc.wait(timeout=0)
            except Exception:
                pass
        if pid:
            s.queue_pid = 0
            for r in _RUNS.values():
                if r["pid"] == pid:
                    r["pid"] = 0
            # the runner died while rendering, or before it wrote anything (bug hunt row 17e): then its first job says
            # so and the others stay waiting (task 0852g)
            first = "" if jobs_info or killed else next((qj["id"] for qj in queued
                                                         if not skipped(qdir, qj["id"])), "")
            for j in s.queue:
                if j.status == "RUNNING" or j.status == "WAITING" and j.job_id == first:
                    j.status = "STOPPED" if killed else "FAILED"
                    j.message = qw.stopped_words(j.kind) if killed else died_words(qdir)
                    if j.status == "FAILED":
                        j.progress = 0.0
    if pc_mode():
        _ends_to_store(s)
    return alive


def _pick_up(scene, run: dict | None, qdir: str) -> bool:
    """Task 0878a: the program that follows a render on the server goes on (``server_link.pick_up``)."""
    pid = server_link.pick_up(qdir, _spawn, _pid_alive_os, _host())
    if pid > 0:
        if run is not None:
            run["pid"] = pid
        scene.fresing.queue_pid = pid
        if pc_mode():
            def change(d):
                if (d.get("run") or {}).get("dir") == qdir:
                    d["run"]["pid"] = pid
            try:
                qs.edit(store_path(), change)
            except qs.Busy:                      # (each window finds the number in the run's status too)
                pass
        ensure_polling()
    return pid != 0


def _ends_to_store(s) -> None:
    """Jobs that ended (the renderer's own note, Stop now, a renderer that died) are kept in the PC queue too – the
    renderer writes them itself; this is for a write it lost and for a renderer that never got to it."""
    try:
        data = qs.view(store_path())
    except qs.Busy:
        return
    ends = {}
    for j in s.queue:
        if j.status in ("DONE", "FAILED", "STOPPED"):
            st = qs.find(data, j.job_id)
            if st is not None and ((st.get("status"), st.get("output", "")) != (j.status, j.output)
                                   or j.kind == "ANIMATION" and j.status in qs.LEFT_OUT and st.get("message") != j.message):
                ends[j.job_id] = {"status": j.status, "message": j.message, "output": j.output,
                                  "progress": float(j.progress)}
    if ends:
        def change(d):
            for jid, vals in ends.items():
                qs.update(d, jid, **vals)
        try:
            qs.edit(store_path(), change)
        except qs.Busy:
            return
        _PULLED["stamp"] = qs.stamp(store_path())     # the list already shows it

def _poll():
    try:
        scene = bpy.context.scene
        if pc_mode():                                # task 0515: the list follows the PC queue all the time
            before = _PULLED["stamp"]
            refresh(scene)
            if _PULLED["stamp"] != before or is_running(scene):
                _redraw()
            return _POLL_SECONDS
        alive = sync(scene)
        _redraw()                                    # every window (0456 row 7)
    except Exception:
        return _POLL_SECONDS
    return _POLL_SECONDS if alive else None


def ensure_polling() -> None:
    if not bpy.app.timers.is_registered(_poll):
        bpy.app.timers.register(_poll, first_interval=_POLL_SECONDS, persistent=True)


# ---------------------------------------------------------------------------
# rendering a job (runner side, inside the background Blender)
# ---------------------------------------------------------------------------


def schemes_to_queue(scene, which: str = "TICKED") -> list[str]:
    """The paint schemes "Every paint scheme" renders in: all, or the ticked ones (task 0074)."""
    return [sch.name for sch in scene.fresing.schemes if which == "ALL" or sch.queue_on]


def add_in_schemes(scene, kind: str, schemes, animation: str = "", shot: str = "") -> list:
    """One job per paint scheme (task 0074): an animation, or a picture of a saved scene. Returns the jobs."""
    return [add_job(scene, kind, animation=animation, shot=shot, scheme=name) for name in schemes]


def _apply_job_scheme(scene, job: dict, progress) -> None:
    """The job's paint scheme, set in the queue's copy of the project only (the open project keeps its look)."""
    name = job.get("scheme")
    if not name:
        return
    from . import logic
    if scene.fresing.schemes.get(name) is None:      # never a render in other colours under this scheme's name
        raise RuntimeError(f"The paint scheme '{name}' was deleted")
    logic.apply_scheme(scene, name)
    progress(0, f"Paint scheme: {name}")


def _with_scheme(path: str, scheme: str) -> str:
    """``picture.png`` -> ``picture_<scheme>.png`` (a free name): one file per scheme, side by side."""
    if not scheme or not path or not os.path.isfile(path):
        return path
    stem, ext = os.path.splitext(path)
    new = f"{stem}_{render._safe(scheme)}{ext}"
    k = 2
    while os.path.exists(new):
        new = f"{stem}_{render._safe(scheme)}_{k}{ext}"
        k += 1
    os.replace(path, new)
    return new


PACE_IO = {"clock": None, "sleep": None, "gpu": None}   # tests and the PC check: a fake clock / nvidia-smi


def pacer_for(job: dict, progress, should_stop):
    """Task 0567: the graphics card's limits of ``job`` as a pacer (None: full speed – a job of an older app, or no
    limits). Stop works during a rest at once; the job's status line says when it rests and why."""
    from ..core import render_pace as RP
    pace = job.get("pace")
    if not pace or RP.is_full(pace):
        return None
    line = {"pct": 0.0, "msg": ""}

    def stop():
        if should_stop():
            raise Stopped()
        return False

    def say(words):
        if words:
            progress(line["pct"], (line["msg"] + " – " if line["msg"] else "") + words)
        elif line["msg"]:
            progress(line["pct"], line["msg"])

    def log(text):
        print(text.strip(), flush=True)

    p = RP.Pacer(pace, log=log, clock=PACE_IO["clock"] or time.time, sleep=PACE_IO["sleep"] or time.sleep,
                 gpu=PACE_IO["gpu"] or RP.read_gpu, stop=stop, say=say)
    p.line = line
    return p


def _note(pacer, pct: float, msg: str) -> None:
    if pacer is not None:
        pacer.line.update(pct=pct, msg=msg)


NAME_NOTE: list[str] = []        # why the job's file got the next free name (task 0849); the runner says it


def run_job(scene, job: dict, progress, should_stop):
    """Returns the output path, or (output path, message) for a time test."""
    from . import states
    NAME_NOTE.clear()
    s = scene.fresing
    s.out_folder = job["out_dir"]
    if job["kind"] == "STILL":
        from ..core import customer as outputs   # task 0516: a finished picture goes to the customer folder
        s.out_folder = outputs.folder_for("STILL", job.get("quality") or s.quality, job["out_dir"],
                                          job.get("finished_dir", ""))
        if job.get("shot"):
            if s.shots.get(job["shot"]) is None:          # bug hunt row 17d: never a picture of something else
                raise RuntimeError(f"The saved scene '{job['shot']}' was deleted")
            film, frame = (s.shots[job["shot"]].get(k) for k in (SHOT_FILM, SHOT_FRAME))
            saved = s.shots[job["shot"]].get(SHOT_DRIVES)
            drive_changed = film and saved is not None and saved != _drive_mark(scene, film)
            if not film or not states.show_film_frame(scene, job["shot"], film, int(frame),
                                                      say=lambda text: progress(0, text)):
                if film and not drive_changed:
                    NAME_NOTE.append(f"'{film}' was changed since this picture was added: the parts stand as they did "
                                     "then, what follows them is worked out for that pose alone")
                    progress(0, NAME_NOTE[-1])
                for w in states.apply_shot(scene, job["shot"]):
                    progress(0, w)
                if frame is not None:             # the sea, vessel motion, rain and snow of the frame it was added at
                    scene.frame_set(int(frame))
                pin = s.shots[job["shot"]].get(FLOOR_PIN)
                if pin is not None:               # a frame of a built animation: the video's floor (task 0060)
                    scene["fr_floor_pin_z"] = float(pin)
            if drive_changed:
                NAME_NOTE.append(f"A drive in '{film}' changed since this picture was added. Check the position of the moving parts")
                progress(0, NAME_NOTE[-1])
        if job.get("camera"):
            cam = bpy.data.objects.get(job["camera"])
            if cam is not None:
                scene.camera = cam
        _apply_job_scheme(scene, job, progress)  # after the saved scene: its own colours give way (task 0074)
        from . import soil                       # task 0861b: the live ground at this frame
        soil.prepare(scene, progress)
        if should_stop():
            raise Stopped()
        from . import machining, moving_water    # milling (task 0027): the cut at this frame
        machining.prepare(scene, progress)
        moving_water.prepare(scene, progress)    # task 0862b: the water round the parts at this frame
        pacer = pacer_for(job, progress, should_stop)        # task 0567: one frame – the temperature guard only
        if pacer is not None:
            _note(pacer, 5, "Before the picture")
            pacer.guard()
        progress(5, "Rendering image")
        with _Watch(lambda part: progress(5 + 90 * part, f"Rendering the picture, {part * 100:.0f} %") if part
                    else None):
            info = render.render_still(scene, s, job.get("quality") or s.quality,
                                       watermark=bool(job.get("watermark")))
        return _with_scheme(info["path"], job.get("scheme", ""))
    if job["kind"] == "INSTRUCTIONS":                # task 0534: a picture per step + the PDF
        from ..core import customer as outputs
        from . import instructions
        data = job.get("instructions") or {}
        out = outputs.folder_for("INSTRUCTIONS", job.get("quality") or "draft", job["out_dir"],
                                 job.get("finished_dir", ""))
        opts = dict(data, quality=job.get("quality") or data.get("quality") or "draft")
        if job.get("scale"):                          # the test tour's / tests' small pictures
            opts["scale"] = float(job["scale"])
        try:
            path = instructions.make(scene, opts, out, progress, should_stop)
        except (OSError, picture_file.Broken) as exc:     # task 0849
            why = picture_file.words(exc)
            if why != picture_file.FULL:
                raise
            raise Stopped(f"Stopped: {why} ({drive_words(out)}). Make room, then {qw.AGAIN}: the instructions are "
                          "made again") from exc
        return path, instructions.done_words(path, instructions.LAST.get("steps", 0))
    _apply_job_scheme(scene, job, progress)
    if job["kind"] == "TEST":
        return time_test(scene, job, progress, should_stop)
    return render_animation(scene, job, progress, should_stop)


EEVEE_SAMPLES_ENV = "FRESING_EEVEE_SAMPLES"    # task 0882: fewer samples for the scaled-down PC check only


def _setup_animation(scene, job: dict, progress) -> dict:
    """Bake the animation and set up engine, size and files exactly as for the real render."""
    from ..core import presets
    from . import animation, world

    s = scene.fresing
    anim = s.animations.get(job["animation"])
    if anim is None:
        raise RuntimeError(f"Animation '{job['animation']}' not found")
    progress(0, qw.BUILDING)
    info = animation.bake(scene, anim)
    for w in info["warnings"]:
        progress(0, w)
    # Build puts the start scene's own looks back: the job's paint scheme goes over them again (bug hunt 0118 row 1)
    _apply_job_scheme(scene, job, progress)
    from . import soil                               # task 0861b: the live ground at the frame shown
    soil.prepare(scene, progress)
    from . import machining, section             # milling (task 0027): read the bits' motion of this animation
    machining.prepare(scene, progress)
    section.sync_for_render(scene)               # cut-away in step on the main thread (bug hunt 0118 row 15)
    from . import ground_pieces                      # task 0800: the terrain's tufts, stones, clods near the camera
    ground_pieces.sync_for_render(scene)
    from . import rails                              # task 0904b: the stones of railway tracks near the camera
    rails.sync_for_render(scene)
    from . import shore_maps                         # task 0842b: the waves on the terrain's own coast
    shore_maps.sync_for_render(scene)
    from . import moving_water                       # task 0862b: the water that moves round parts, frame by frame from here
    moving_water.prepare(scene, progress)
    quality = job.get("quality") or anim.quality
    size = presets.compute(anim.out_format, anim.out_resolution, "auto", 300, 0.0, 1920, 1080)
    if job.get("scale"):                         # the automatic test tour (task 0059): small frames
        import dataclasses
        k = float(job["scale"])
        size = dataclasses.replace(size, width=max(16, round(size.width * k / 2) * 2),
                                   height=max(16, round(size.height * k / 2) * 2))
    r = scene.render
    r.resolution_x, r.resolution_y = size.width, size.height
    from . import video                          # task 0018: square / upright videos: crop or extend the framing
    video.apply_shape_fit(scene, anim.shape_fit, anim.out_format)
    if quality == "eevee":
        from . import round_edges
        round_edges.off()
        r.engine = "BLENDER_EEVEE"
        try:
            scene.eevee.taa_render_samples = int(os.environ.get(EEVEE_SAMPLES_ENV) or 64)
        except AttributeError:
            pass
        device = "EEVEE"
    else:
        device = render.apply_quality(scene, quality, s.use_gpu)
        render.apply_motion_settings(scene)   # animation frames: less time on light bouncing around
        from . import maker_lamps             # task 0820c: the hall's lamps, for a camera that stays in the hall
        maker_lamps.sync_for_film(scene, info["frames"])
        r.use_persistent_data = True          # keep the scene on the GPU between frames
    r.resolution_percentage = 100
    world.apply(scene, s)
    from . import ship_moves
    ship_moves.check_water(scene)               # Fit can move the sea after Build
    floor = bpy.data.objects.get(world.FLOOR_NAME)
    if quality == "eevee" and floor is not None and s.floor == "SHADOW":
        floor.hide_render = True              # EEVEE has no shadow catcher
    composite = s.background == "COLOR"
    if composite:
        r.film_transparent = True
    im = r.image_settings
    try:
        im.media_type = "IMAGE"
    except (AttributeError, TypeError):
        pass
    im.file_format = "PNG"
    im.color_mode = "RGBA"
    im.color_depth = "8"
    stem = render._safe(os.path.splitext(os.path.basename(bpy.data.filepath))[0] or "animation")
    if job.get("scheme"):                        # task 0074: the same video in every paint scheme, side by side
        stem += "_" + render._safe(anim.name) + "_" + render._safe(job["scheme"])
        anim_part = ""
    else:
        anim_part = "_" + render._safe(anim.name)
    from . import close_up                       # task 0918: what stands close to the camera, shot by shot of the whole film
    close = close_up.Film(scene, anim, info["frames"], (size.width, size.height))
    if close.shots and any(close.plans):
        print(f"Close-up: {close.words()} ({close.seconds:.1f} s)", flush=True)
    return {"anim": anim, "frames": info["frames"], "quality": quality, "size": size, "device": device, "close": close,
            "composite": composite, "color": tuple(render.linear_to_srgb(c) for c in s.background_color[:3]),
            "name": f"{stem}{anim_part}_{size.width}x{size.height}_{quality}"}


class _Watch:
    """While one picture renders: how far it is, from Blender's own render line ("Sample 12/128"), to ``say(part)`` –
    None before the first sample, then 0 … 1 about once a second (task 0852g: a film said "Opening project, 0 %" until
    its first picture was done). EEVEE says no samples: only the first word."""

    def __init__(self, say):
        self.say, self.last, self.part = say, 0.0, -1.0

    def __enter__(self):
        if self.say is not None:
            self.say(None)
            bpy.app.handlers.render_stats.append(self.stats)
        return self

    def __exit__(self, *_exc):
        if self.stats in bpy.app.handlers.render_stats:
            bpy.app.handlers.render_stats.remove(self.stats)
        return False

    def stats(self, *args):
        from ..core import render_time
        st = render_time.read(next((a for a in args if isinstance(a, str)), ""))
        if st.sample < 1 or not st.samples:
            return
        part, now = min(1.0, st.sample / st.samples), time.time()
        if part >= self.part + 0.01 and now - self.last >= 1.0:
            self.part, self.last = part, now
            self.say(part)


def _render_frame(scene, setup: dict, f: int, final: str, say=None) -> tuple[float, float]:
    """Render frame ``f`` to ``final``. Returns (seconds rendering, seconds saving). ``say(part)``: ``_Watch``."""
    r = scene.render
    t0 = time.time()
    if (close := setup.get("close")) is not None:
        close.at(f)
    scene.frame_set(f)
    from . import vehicle_blur
    vehicle_blur.apply(scene, f)              # task 0847e: motion blur in the frames of a drive that has the tick
    target = final[:-4] + ".tmp.png"          # a frame cut off by "Stop now" never looks finished
    part = final[:-4] + ".part.png"
    r.filepath = target
    try:
        with _Watch(say):
            render.write_frame(scene)
        t1 = time.time()
        picture_file.when_free(picture_file.check, target)    # task 0849: Blender says nothing when the disk is full
        if setup["composite"]:
            render._composite_over_color(target, setup["color"], part, "PNG")
            picture_file.when_free(picture_file.check, part)
            picture_file._remove(target)
            target = part
        picture_file.when_free(os.replace, target, final)
    except Exception as exc:
        full = full_or(exc, os.path.dirname(final))      # (asked before the broken file gives its room back)
        for p in (target, part):
            picture_file._remove(p)
        if full is exc:
            raise
        raise full from exc
    t2 = time.time()
    print(f"frame {f}: render {t1 - t0:.1f} s, save {t2 - t1:.1f} s", flush=True)
    return t1 - t0, t2 - t1


def full_or(exc: Exception, folder: str) -> Exception:
    """``exc``, or "the disk is full" when ``folder`` has no room left (Blender itself does not say, task 0849)."""
    if isinstance(exc, Stopped) or isinstance(exc, OSError) and exc.errno is not None:
        return exc
    free = video_file.free_at(folder)
    if free is not None and free < video_file.KEEP_FREE:
        return OSError(errno.ENOSPC, os.strerror(errno.ENOSPC), folder)
    return exc


def broken_frames(paths: list[str], size, progress=None, should_stop=None) -> list[str]:
    """The frames that are there but cannot be opened, or have another size (task 0849: a disk that got full, also in a
    job started before this version). They are read on every core; Stop is asked in between."""
    from concurrent.futures import ThreadPoolExecutor

    def bad(path):
        try:
            picture_file.when_free(picture_file.check, path, size)
            return False
        except picture_file.Broken:
            return True
    out, step = [], 64
    with ThreadPoolExecutor(max_workers=max(1, min(16, os.cpu_count() or 1))) as pool:
        for i in range(0, len(paths), step):
            if should_stop is not None and should_stop():
                raise Stopped()
            some = paths[i:i + step]
            out += [p for p, b in zip(some, pool.map(bad, some)) if b]
            if progress is not None and len(paths) > step:
                progress(0, f"Looking at the frames that are there: {min(i + step, len(paths))} of {len(paths)}")
    return out


def _guard_room(folder: str) -> None:
    """Before a frame: a disk with next to nothing left stops the job here, before a frame is cut off. Some shares say
    0 bytes free and take files all the same: a file of that size is tried first."""
    free = video_file.free_at(folder)
    if free is None or free >= video_file.KEEP_FREE:
        return
    trial = picture_file._part_of(os.path.join(folder, "x"))
    try:
        with open(trial, "xb") as fh:
            fh.write(os.urandom(1024 * 1024) * (video_file.KEEP_FREE // (1024 * 1024)))
            fh.flush()
            os.fsync(fh.fileno())
    except OSError as exc:
        if exc.errno in picture_file._NO_FLUSH:
            return
        exc.filename = exc.filename or folder
        raise
    finally:
        picture_file._remove(trial)


def drive_words(folder: str) -> str:
    """"D:" / "\\\\server\\share"; elsewhere the folder's name."""
    return os.path.splitdrive(os.path.abspath(folder))[0] or f"'{os.path.basename(os.path.abspath(folder))}'"


def render_animation(scene, job: dict, progress, should_stop) -> str:
    """The film or the piece, whole (task 0849). A disk that is full stops the job with the reason; the frames made so
    far stay and the next Start goes on from them."""
    try:
        return _film(scene, job, progress, should_stop)
    except (OSError, picture_file.Broken) as exc:
        why = picture_file.words(exc)
        if why == picture_file.FULL:
            where = next((p for p in (getattr(exc, "filename2", None), getattr(exc, "filename", None))
                          if isinstance(p, str)), job["out_dir"])
            raise Stopped(f"Stopped: {why} ({drive_words(where)}). The frames made so far are kept – make room, then "
                          f"{qw.AGAIN}: it goes on where it stopped") from exc
        raise RuntimeError(f"Not finished: {why}. The frames made so far are kept – {qw.AGAIN} goes on where it "
                           "stopped") from exc


@contextlib.contextmanager
def _picture_settings(scene, job, progress):
    """The film worker and the time test share the same lifetime, including failed setup."""
    from . import close_up, round_edges
    setup = None
    try:
        setup = _setup_animation(scene, job, progress)
        yield setup
    finally:
        round_edges.off()
        if setup is None:
            close_up.drop()
        elif (close := setup.get("close")) is not None:
            close.end()


def _film(scene, job: dict, progress, should_stop) -> str:
    with _picture_settings(scene, job, progress) as setup:
        return _film_frames(scene, job, setup, progress, should_stop)


def _film_frames(scene, job: dict, setup: dict, progress, should_stop) -> str:
    anim, f_end, device = setup["anim"], setup["frames"], setup["device"]
    size = setup["size"]
    p0, p1 = job_piece(job, f_end)
    folder = os.path.join(job["out_dir"], f"{setup['name']}_{job['id']}")
    os.makedirs(folder, exist_ok=True)
    print_ = fingerprint(scene, setup)
    n = p1 - p0 + 1
    done, busy, msg = 0, 0.0, ""
    pacer = pacer_for(job, progress, should_stop)     # task 0567: rests after a frame, the temperature, quiet hours
    share = job.get("share")                      # task 0878a, on the server: other cards render this film too

    def quit_():
        if should_stop():
            raise Stopped()
    # one card at a time, and only the first of a run: it may throw frames away
    with share.look(folder, p0, p1, quit_) if share is not None else contextlib.nullcontext(True) as first_look:
        if first_look:
            keep_frames(folder, print_, f_end, progress)
            bring_frames(job, folder, print_, p0, p1, progress, should_stop)
            there = [p for p in (os.path.join(folder, f"frame_{f:04d}.png") for f in range(p0, p1 + 1))
                     if os.path.exists(p)]
            broken = broken_frames(there, (size.width, size.height), progress, should_stop)
            picture_file.take_away(broken)        # task 0849: rendered again
            if broken:
                progress(0, f"{len(broken)} broken {'frame is' if len(broken) == 1 else 'frames are'} rendered again")
    # Only final names in this folder now belong to this film. The runner saves
    # the actual range with progress, even if the open project changes later.
    if "_status" in job:
        job["_status"]["film"] = [folder, p0, p1]
    todo = [f for f in range(p0, p1 + 1) if not os.path.exists(os.path.join(folder, f"frame_{f:04d}.png"))]
    made_bytes = 0
    room = _room_left(folder, size, len(todo), n)     # a warning, never a block (task 0849)
    if room:
        progress(0, f"Room on {drive_words(folder)} – {room}")
    for f in (share.film(p0, p1, lambda f: os.path.join(folder, f"frame_{f:04d}.png")) if share is not None
              else range(p0, p1 + 1)):
        if should_stop():
            raise Stopped()
        final = os.path.join(folder, f"frame_{f:04d}.png")
        if os.path.exists(final):              # resume after a stop (a piece reuses the film's frames too)
            continue
        if pacer is not None:
            pacer.guard()
        _guard_room(folder)
        k = f - p0

        def say(part, k=k, first=done == 0):         # task 0852g
            pct = 95.0 * (k + (part or 0.0)) / n
            if first:
                progress(pct, qw.picture_line(k + 1, n, part))
            elif part:                               # the words stay: the time per frame and the time left
                progress(pct, msg)
        r_s, w_s = _render_frame(scene, setup, f, final, say)
        done += 1
        if done % 10 == 1 or room:                # what the frames really take
            made_bytes = max(made_bytes, _size_of(final))
            room = _room_left(folder, size, len(todo) - done, n, made_bytes)
        busy += r_s + w_s
        per = busy / done                       # rendering only: the rests are counted by the limits below
        left = paced_left(per * (len(todo) - done), pacer)
        if share is not None:
            share.per = per
        pct = 95.0 * (f - p0 + 1) / n
        msg = (f"Frame {f - p0 + 1} of {n} on {device} ({per:.1f} s per frame, about {_duration(left)} left)")
        if room:
            msg += f" – room on {drive_words(folder)} – {room}"
        progress(pct, msg)
        if pacer is not None and done < len(todo):   # no rest after the last frame: the video is made on the CPU
            _note(pacer, pct, msg)
            rest = pacer.after_frame(r_s)
            if rest > 0:
                print(f"frame {f}: rest {rest:.1f} s ({_rest_reason(pacer)})", flush=True)
    if pacer is not None and pacer.summary():
        print(pacer.summary(), flush=True)
    if (close := setup.get("close")) is not None:
        close.end()
    if share is not None and not share.last(p0, p1, lambda f: os.path.join(folder, f"frame_{f:04d}.png")):
        return None                               # another card has the last frames, or makes the video
    if anim.video == "MP4":
        from . import video
        for w in video.warnings_for(scene, anim):
            progress(96, w)
        fin = video.finishing_for_animation(scene, anim, bool(job.get("watermark")))
        steps = video.captions_of(anim, scene)
        piece = (p0, p1) != (1, f_end)
        if piece:                                 # task 0513: a piece is a check – no cards or music
            video.for_piece(fin, p0, int(anim.fps))
        from . import callouts                    # task 0025: where the labels are in every frame
        if callouts.any_labels(scene):           # labels, or weld symbols in renders (task 0320)
            progress(95, "Working out where the labels go")
            fps = int(anim.fps)
            fin.label_px = callouts.C.font_px(size.height, scene.fresing.callout_size)
            fin.label_track = callouts.track_for_animation(
                scene, anim, f_end, fps, (size.width, size.height), fin.font, first=p0, last=p1,
                progress=lambda part: progress(95 + part, "Working out where the labels go"), should_stop=should_stop)
            if should_stop():
                raise Stopped()
        from . import video_lift                  # task 0613d: a multi-crane lift: each crane's share in every frame
        fin.lift_track = video_lift.track(scene, anim, f_end, p0, p1, say=lambda text: progress(96, text))
        progress(96, "Making the video" + (" with cards, logo, captions or watermark" if fin.active else ""))
        from ..core import estimate
        mp4 = folder + estimate.piece_suffix(p0, p1, int(anim.fps), f_end) + ".mp4"
        from ..core import customer as outputs   # task 0516: the finished video (not Draft, not a piece) to the customer
        if not piece and outputs.is_finished("ANIMATION", setup["quality"]) and job.get("finished_dir"):
            os.makedirs(job["finished_dir"], exist_ok=True)
            mp4 = os.path.join(job["finished_dir"], os.path.basename(mp4))
        return encode_mp4(folder, mp4, size.width, size.height, int(anim.fps),
                          white_under=scene.fresing.background == "TRANSPARENT", finishing=fin,
                          steps=steps, last=p1, first=p0)
    from . import callouts
    if callouts.any_labels(scene):
        NAME_NOTE.append("Labels and weld symbols only go into MP4 videos, not into PNG frames")
        progress(96, NAME_NOTE[-1])
    if job.get("watermark") or anim.fin_logo != "NONE" or anim.fin_title_on or anim.fin_end_on or anim.fin_captions:
        progress(96, "Logo, cards, captions and watermark only go into MP4 videos, not into PNG frames")
    if getattr(anim, "fin_lift", False):          # task 0613d
        from . import video_lift
        if video_lift.has_lift(scene, anim):
            progress(96, "Each crane's share only goes into MP4 videos, not into PNG frames")
    return folder


def _size_of(path: str) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def _room_left(folder: str, size, to_make: int, frames: int, frame_bytes: float = 0.0) -> str:
    """"about 3 GB needed, 1.2 GB free" when the rest of a film will not fit, else ''."""
    need = video_file.film_bytes(size.width, size.height, to_make, frames, frame_bytes)
    return video_file.room_words(need, video_file.free_at(folder))


def room_words(scene, only=None) -> str:
    """Before the queue starts (task 0849): '' when the open project's waiting videos fit where they go, else "The
    videos need more room than D: has: about 3 GB needed, 1.2 GB free". Other projects' jobs say it at their turn."""
    from . import animation
    try:
        out_dir, need = _out_dir(scene), 0
        dirs = {j["id"]: qs.started_into(j, out_dir) for j in qs.view(store_path())["jobs"]} if pc_mode() else {}
        for j in scene.fresing.queue:
            if (j.kind != "ANIMATION" or j.status != "WAITING" or only is not None and j.job_id not in only
                    or not is_own(scene, j)):
                continue
            anim, size = scene.fresing.animations.get(j.animation), job_size(scene, j)
            if anim is None or size is None:
                continue
            total = animation.frame_of(anim, animation.length_seconds(anim))
            if j.piece_first and not piece_fits(j.piece_first, j.piece_last, total):
                continue
            p0, p1 = job_piece({"piece": [j.piece_first, j.piece_last]}, total)
            need += video_file.film_bytes(size[0], size[1], p1 - p0 + 1 - _frames_there({"id": j.job_id, "out_dir": out_dir,
                                                                                   "dirs": dirs.get(j.job_id)}, p0, p1),
                                          p1 - p0 + 1)
        words = video_file.room_words(need, video_file.free_at(out_dir)) if need else ""
    except Exception as exc:  # noqa: BLE001 - never stop a start over a guess
        print("Fresing Render: the room for the videos could not be worked out:", exc)
        return ""
    return f"The videos may not fit on {drive_words(out_dir)} – {words}" if words else ""


def _frames_there(job: dict, first: int, last: int) -> int:
    """The frames a job that was stopped made before."""
    return max((sum(first <= _frame_number(f) <= last for f in names) for _p, names in qs.film_folders(job)), default=0)


FINGERPRINT = qs.FINGERPRINT
PATHS_BACK: dict[str, str] = {}               # task 0878a, on the server: a file there -> as the project said it


def _as_said(val):
    """``val`` with the server's own paths as the project had them on the PC: the stamp is the same on both."""
    if isinstance(val, str):
        return PATHS_BACK.get(val, val)
    if isinstance(val, dict):
        return {k: _as_said(v) for k, v in val.items()}
    return type(val)(_as_said(v) for v in val) if type(val) in (list, tuple) else val


def paced_left(seconds: float, pacer) -> float:
    """Task 0567: the time left with the job's rests (quiet hours from the clock now on)."""
    if pacer is None or seconds <= 0:
        return seconds
    from ..core import render_pace as RP
    return RP.wall_seconds(seconds, 0.0, pacer.clock(), pacer.c)


def _rest_reason(pacer) -> str:
    from ..core import render_pace as RP
    return RP.resting_words(pacer.c, pacer.clock()).split(" – ", 1)[-1]


def fingerprint(scene, setup: dict) -> str:
    """What the frames of a built animation depend on (``film_stamp.py``, task 0937): a job started again after a stop
    keeps its frames only when this is unchanged (bug hunt row 8). Leaves the scene at frame 1."""
    from . import film_stamp
    return film_stamp.of(scene, setup)


def _scene_settings(s):
    from ..core import surroundings as S
    from . import states
    for key in states.WORLD_KEYS + ("camera_blur",):
        if key == "weather":                     # task 0109: the Weather & time panel
            yield key, tuple((w, states._plain(getattr(s.weather, w))) for w in states.WEATHER_KEYS)
        elif key == "vessel_work":               # task 0154: what the vessel does
            yield key, tuple((w, states._plain(getattr(s.vessel_work, w))) for w in states.VESSEL_WORK_KEYS)
        elif hasattr(s, key):
            yield key, states._plain(getattr(s, key))
    if s.background in S.SEA_KINDS:              # task 0866d: the ocean type, the floor, the cut-away
        yield "sea", json.dumps(states.sea_data(s), sort_keys=True)
    if s.true_colours:                           # task 0855a (an older project adds nothing)
        yield "colours", (s.true_colours, s.exposure_auto)
    if getattr(s, "round_edges", False):         # task 0855b (off adds nothing: older jobs keep their stamp)
        yield "round_edges", True
    if s.env_look == "REAL":                     # task 0638 (a plain one adds nothing: older jobs keep their stamp)
        yield "env_look", s.env_look
        if s.background == "QUAY":               # task 0815
            yield "env_things", s.env_things
            if not s.quay_cars:                  # task 0836g
                yield "quay_cars", 0
        from . import ship
        if ship.shown(s) and ship.data_of(s):    # task 0837b (today's ship adds nothing)
            yield "ship", ship.text_of(s)
    if s.background == "SHOWROOM":               # task 0643: the stand and the brand kit on its walls
        from . import showroom_looks
        yield "stand", json.dumps(_as_said(showroom_looks.key_of(s.id_data)))
    for g in s.groups:
        yield "group " + g.name, (g.material, states._plain(g.color))


def _fcurves(act):
    """The F-curves of an action, slot by slot (Blender 5 keeps them in channel bags)."""
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.append(list(bag.fcurves))
    if not out and hasattr(act, "fcurves"):
        out.append(list(act.fcurves))
    return out


def _frame_number(name: str) -> int:
    """frame_0012.png -> 12; anything else -> 0."""
    if not (name.startswith("frame_") and name.endswith(".png")) or name.endswith((".tmp.png", ".part.png")):
        return 0
    digits = name[6:-4]
    return int(digits) if digits.isascii() and digits.isdigit() else 0


def _film_note(folder: str) -> str:
    try:
        with open(os.path.join(folder, FINGERPRINT), encoding="utf-8") as fh:
            return fh.read().strip()
    except (OSError, UnicodeError):
        return ""


def keep_frames(folder: str, print_: str, f_end: int, progress=None) -> None:
    """Frames already in ``folder`` are kept only when they were made from the same animation and settings, and only
    up to its last frame; anything else is deleted before rendering (bug hunt row 8)."""
    path = os.path.join(folder, FINGERPRINT)
    old = _film_note(folder)
    frames = [f for f in os.listdir(folder) if _frame_number(f)]
    from . import film_stamp
    other = not film_stamp.same(old, print_)
    if other:
        drop = frames
        if drop and progress is not None:
            progress(0, f"The animation or its settings changed since the last run: rendering all "
                        f"{f_end} frames again")
    else:
        drop = [f for f in frames if _frame_number(f) > f_end]
    # task 0952: one that cannot go stops the job. It stayed there and was called new, for the text was written all the same
    picture_file.take_away(os.path.join(folder, f) for f in drop)
    if other:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(print_ + "\n")


def bring_frames(job: dict, folder: str, print_: str, first: int, last: int, progress=None, should_stop=None) -> int:
    """Task 0952: the project has another name or place since this job's last start, so its pictures lie in a folder of the
    old name. Those of this very film come into ``folder`` (a second name of the same file, no room; a copy where the drive
    has no such names). Their old folder is only read: it can be another project's by now. How many came."""
    from . import film_stamp
    missing = {f"frame_{f:04d}.png" for f in range(first, last + 1)} - set(os.listdir(folder))
    n = 0
    for path, names in qs.film_folders(job) if missing else ():
        try:
            if os.path.samefile(path, folder):
                continue
        except OSError:
            continue
        before = _film_note(path)
        if not before or not film_stamp.same(before, print_):
            continue
        # A second renderer can replace the source film while we copy. Even a power cut
        # must leave unverified pictures outside the destination's numbered frames.
        with tempfile.TemporaryDirectory(dir=folder, prefix=".fr") as stage:
            taken = []
            for name in names:
                if name not in missing:
                    continue
                if should_stop is not None and should_stop():
                    raise Stopped()
                if picture_file.same_file(os.path.join(path, name), os.path.join(stage, name)):
                    taken.append(name)
                    if progress is not None and len(taken) % 25 == 1:
                        progress(0, f"Taking over the pictures made before from '{os.path.basename(path)}'")
            if _film_note(path) != before:
                continue
            for name in taken:
                target = os.path.join(folder, name)
                if not os.path.exists(target):
                    picture_file.when_free(os.replace, os.path.join(stage, name), target)
                    n += 1
                missing.discard(name)
        if not missing:
            break
    return n


def time_test(scene, job: dict, progress, should_stop) -> tuple[str, str]:
    """Render the first frame and one from the middle with the real settings.

    The first frame includes loading the model onto the graphics card; the middle one is
    what every further frame costs. Returns (the middle frame, the estimate)."""
    with _picture_settings(scene, job, progress) as setup:
        return _time_test(scene, job, setup, progress, should_stop)


def _time_test(scene, job: dict, setup: dict, progress, should_stop) -> tuple[str, str]:
    f_end, size = setup["frames"], setup["size"]
    p0, p1 = job_piece(job, f_end)                # task 0513: a piece counts only its own frames
    n = p1 - p0 + 1
    folder = os.path.join(job["out_dir"], "_time_tests")
    os.makedirs(folder, exist_ok=True)
    rough, load = _rough_time(scene, setup, p0, n, progress) if n > 1 else ("", 0.0)
    if should_stop():
        raise Stopped()

    def say(of, base):                                # task 0852g: the rough time stays in the line with the progress
        def line(part):
            words = qw.picture_line(of, 2, part)
            progress(base + 45 * (part or 0.0), f"{rough} – r{words[1:]}" if rough else words)
        return line
    first = os.path.join(folder, f"{setup['name']}_{job['id']}_frame_{p0:04d}.png")
    r1, s1 = _render_frame(scene, setup, p0, first, say(1, 5))
    if n < 2:
        _finish_test(scene, job, p0, first, size)
        return first, f"Time test: {r1 + s1:.0f} s for the only frame"
    if should_stop():
        raise Stopped()
    mid = max(p0 + 1, p0 + (n - 1) // 2)              # the whole film: (frames + 1) // 2, as before
    path = os.path.join(folder, f"{setup['name']}_{job['id']}_frame_{mid:04d}.png")
    r2, s2 = _render_frame(scene, setup, mid, path, say(2, 50))
    _finish_test(scene, job, mid, path, size)         # task 0514 (V4): the logo and labels as the video has them
    try:
        os.remove(first)
    except OSError:
        pass
    per = r2 + s2
    total = load + r1 + s1 + per * (n - 1)            # (the tiny pictures had loaded the model already)
    msg = (f"{per:.1f} s per frame on {setup['device']}: about {_duration(total)} for {n} frames "
           f"at {size.width}x{size.height}")
    return path, msg


def _rough_time(scene, setup: dict, frame: int, n: int, progress) -> tuple[str, float]:
    """Task 0852g: a rough time within a minute, from two tiny pictures (a quarter of the size, 16 samples) – the
    exact one needs two whole pictures. Returns ("Rough: about 17 min for 126 frames", the seconds loading the model
    took); ("", 0) when it cannot be measured."""
    from . import estimate
    progress(2, "A tiny picture first, for a rough time")
    size, q = setup["size"], setup["quality"]
    if (close := setup.get("close")) is not None:
        close.at(frame)
    scene.frame_set(frame)
    t0 = time.time()
    sp = estimate.measure(scene, q, size.width, size.height, video=True)
    # The tiny measurement restores the project. The next frame is full size again.
    from . import round_edges
    round_edges.for_quality(scene, q)
    if sp is None:
        return "", 0.0
    samples = estimate._samples(q)
    secs = estimate.E.video_seconds(sp, samples, size.width, size.height, n, queued=False)
    load = max(0.0, sp.setup - sp.warm) if not sp.eevee else 0.0
    text = estimate.E.rough_words(secs, n)
    print(f"{text} (measured in {time.time() - t0:.1f} s)", flush=True)
    progress(5, text)
    return text, load


def _finish_test(scene, job: dict, frame: int, path: str, size) -> None:
    anim = scene.fresing.animations.get(job.get("animation", ""))
    if anim is None or anim.video != "MP4":
        return
    from . import video
    try:
        video.finish_test_frame(scene, anim, frame, path, (size.width, size.height), bool(job.get("watermark")))
    except (RuntimeError, OSError) as exc:          # the picture stays as rendered; the time is what matters
        print(f"Fresing Render: the Time test's picture got no logo or labels: {exc}")


def piece_fits(first, last, frames):
    return 1 <= first <= last <= frames


def job_piece(job: dict, f_end: int) -> tuple[int, int]:
    """Task 0513 (V2): the frames a job renders – its From – to piece, or 1 … the film's last frame."""
    piece = job.get("piece") or []
    if piece and tuple(piece) != (0, 0):
        if len(piece) != 2 or not piece_fits(*piece, f_end):
            raise RuntimeError(f"The queued piece no longer fits this film of {f_end} frames. "
                               "Choose From – to again and add a new job")
        return tuple(piece)
    return 1, f_end


def _duration(seconds: float) -> str:
    if seconds < 90:
        return f"{seconds:.0f} s"
    if seconds < 5400:
        return f"{seconds / 60:.0f} min"
    return f"{seconds / 3600:.1f} h"


def _no_frame_cache(enc) -> None:
    """The encode reads every frame once: keep none of them in the sequencer cache (task 0043). A 4K frame
    cost 33 MB of cache, up to the cache limit, inside the process that also holds the whole project."""
    se = enc.sequence_editor
    if se is None:
        return
    for name in ("use_cache_raw", "use_cache_preprocessed", "use_cache_composite", "use_cache_final"):
        if hasattr(se, name):
            setattr(se, name, False)


BUFFER_MAX = 2000                             # the encoder's largest buffer size in Blender 5.2.3 (its RNA's maximum)


def encode_mp4(frames_dir: str, out_path: str, width: int, height: int, fps: int, white_under: bool = False,
               finishing=None, steps=None, last: int | None = None, first: int = 1) -> str:
    """Put numbered PNG frames into an H.264 MP4 with Blender's own video encoder.

    ``last``: the animation's last frame; only frame_0001 … frame_<last> go in, and all of them must be there (bug
    hunt row 8: frames of an older, longer run stayed in the folder). ``finishing`` (core.brand.Finishing) adds the
    logo, title and end card, captions (from ``steps``) and the watermark (task 0018).

    Task 0849: the video is made in the frames' folder, read back whole (length, number of pictures, sound) and only
    then put in place; an older one stays until then. Returns where it is: one that is open in a player stays, and the
    new one gets the next free name. Raises when it did not come out whole – the frames are still there."""
    files = sorted((f for f in os.listdir(frames_dir) if _frame_number(f) >= first), key=_frame_number)
    if last is not None:                     # ``first`` … ``last``: a piece of the film (task 0513)
        files = [f for f in files if _frame_number(f) <= last]
        missing = sorted(set(range(first, last + 1)) - {_frame_number(f) for f in files})
        if missing:
            raise RuntimeError(f"{len(missing)} of {last - first + 1} frames are missing (first: frame {missing[0]})")
    if not files:
        raise RuntimeError("No frames to put in the video")
    enc = bpy.data.scenes.new("FR encode")
    tmp_dir = os.path.join(frames_dir, "_video")
    try:
        r = enc.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
        r.fps, r.fps_base = fps, 1.0
        enc.frame_start, enc.frame_end = 1, len(files)
        enc.view_settings.view_transform = "Standard"     # frames are finished images: no second tone mapping
        try:
            enc.view_settings.look = "None"
        except TypeError:
            pass
        from . import video
        label_dir = os.path.join(frames_dir, "_labels")
        if finishing is not None and (finishing.label_track or finishing.lift_track):
            finishing.label_dir = label_dir
        plan = video.build_sequence(enc, [os.path.join(frames_dir, f) for f in files], (width, height), fps,
                                    finishing, steps, white_under=white_under)
        _no_frame_cache(enc)
        im = r.image_settings
        try:
            im.media_type = "VIDEO"
        except (AttributeError, TypeError):
            pass
        im.file_format = "FFMPEG"
        ff = r.ffmpeg
        ff.format = "MPEG4"
        ff.codec = "H264"
        ff.constant_rate_factor = "HIGH"
        ff.ffmpeg_preset = "GOOD"
        if finishing is not None and getattr(finishing, "kbps", 0):     # task 0514: the e-mail clip's fixed size
            ff.constant_rate_factor = "NONE"
            ff.video_bitrate = ff.minrate = ff.maxrate = int(finishing.kbps)
            # task 0551a (review 0551, 0514 #4): Blender 5.2.3 takes at most 2,000 here (7,000 was cut to it)
            ff.buffersize = min(BUFFER_MAX, 2 * int(finishing.kbps))
        ff.gopsize = max(1, fps)
        if plan.music is not None:                        # task 0025: music under the video
            ff.audio_codec = "AAC"
            ff.audio_bitrate = 192
            ff.audio_mixrate = 48000
            ff.audio_channels = "STEREO"
        else:
            ff.audio_codec = "NONE"
        os.makedirs(tmp_dir, exist_ok=True)
        for old in os.listdir(tmp_dir):
            os.remove(os.path.join(tmp_dir, old))
        r.filepath = os.path.join(tmp_dir, "video")
        r.use_file_extension = True
        n_pictures = enc.frame_end - enc.frame_start + 1
        bpy.ops.render.render(animation=True, scene=enc.name)
        made = [f for f in os.listdir(tmp_dir) if f.lower().endswith((".mp4", ".mpg", ".mpeg", ".mkv", ".avi"))]
        if not made:
            raise RuntimeError("The video encoder wrote no file")
        video_file.check(os.path.join(tmp_dir, made[0]), n_pictures, fps, (width, height),
                         sound=plan.music is not None)
        wanted, out_path = out_path, picture_file.put(os.path.join(tmp_dir, made[0]), out_path, replace=True, move=True)
        if out_path != wanted:
            NAME_NOTE.append(f"{os.path.basename(wanted)} is open in another program")
            print(f"{NAME_NOTE[-1]}: saved as {os.path.basename(out_path)}", flush=True)
    except Exception as exc:
        full = full_or(exc, tmp_dir)              # (asked before the broken file gives its room back)
        if full is exc:
            raise
        raise full from exc
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        bpy.data.scenes.remove(enc)
        shutil.rmtree(os.path.join(frames_dir, "_labels"), ignore_errors=True)
    return out_path
