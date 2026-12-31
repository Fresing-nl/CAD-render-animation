"""One render queue for the whole PC (task 0515, user tests V9) – no Blender.

The queue's jobs live in ONE file in the app's settings folder, not in a project::

    <config>/fresing_queue/queue.json
        {"format": 1,
         "jobs": [job, ...],              # in the order the queue renders them
         "moved": [job id, ...],          # ids of older projects' own queues already moved in (never twice)
         "run": {"dir", "pid", "host", "started"} | null,   # the renderer started last (any project)
         "starting": {"pid", "host", "time"} | absent}     # task 0551a: an app is starting a renderer right now
    <config>/fresing_queue/queue.json.bak    the same, written after it: read when the file is damaged or missing

A job is a plain dict: ``id``, ``project`` (the project's file, or ``<unsaved …>``), ``name`` (the project's name
for the list), ``session``, ``blend`` (the copy made when the job was added, '' = render the project's saved file),
``kind``, ``shot``, ``animation``, ``camera``, ``quality``, ``watermark``, ``scheme``, ``piece``, ``label``,
``size`` ([w, h] or None), ``out_dir``, ``finished_dir`` (task 0516), ``also_dir``, ``status``, ``progress``,
``message``, ``output``, ``added``, ``dirs`` (task 0952: every folder it was started into – its pictures lie in one of them).

Several programs write it: the app (add, remove, move, start), a second app window, and the background renderer (a
job's end). Every change is read – change – write under a lock file, and the file is replaced in one step (a reader
never sees half a file). Windows refuses a replace while another program reads the file: tried again for a while.

Task 0551a (review 0551): a file that cannot be read is an error (``Busy``), never an empty queue – an edit then writes
nothing; every write is on disk (fsync) before it replaces the old file, and its ``.bak`` copy follows; a damaged file
gives the copy. The panel reads a frozen view without copying it (``view`` / ``lookup``). Older files read as before:
fields are only added.
"""

from __future__ import annotations

import functools
import json
import os
import re
import shutil
import time
from types import MappingProxyType

from .queue_words import stopped_words

FORMAT = 1
PENDING = ("WAITING", "STOPPED", "FAILED")          # not rendered yet: may still render (its copy is kept for it)
LEFT_OUT = ("STOPPED", "FAILED")                    # task 0852g: Start queue leaves these out until "Render again"
STALE_LOCK = 60.0                                   # a lock file older than this was left by a program that died
#                                                     (task 0551a: an edit may hold it ~13 s while a scan holds files)
LOCK_WAIT = 20.0                                    # s an edit waits for the lock, then Busy (never writes without it)
SPEC_KEYS = ("kind", "shot", "animation", "camera", "quality", "watermark", "scheme", "piece", "label")
UNSAVED = "<unsaved "                               # project key of a project that has no file yet


def empty() -> dict:
    return {"format": FORMAT, "jobs": [], "moved": [], "run": None}


def _clean(data) -> dict:
    """A store as read: jobs without an id and parts of the wrong kind are left out."""
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        return empty()
    data.setdefault("format", FORMAT)
    data["jobs"] = [j for j in data["jobs"] if isinstance(j, dict) and j.get("id")]
    if not isinstance(data.get("moved"), list):
        data["moved"] = []
    if not isinstance(data.get("run"), dict):
        data["run"] = None
    return data


class Busy(RuntimeError):
    """The queue's file is there but could not be read (another program holds it for long, or it is damaged and no
    good copy is left): never taken for an empty queue, never written over (task 0551a)."""


BUSY_WORDS = "The render queue is busy – try again in a moment"
READ_WAIT = 3.0                                     # s an edit tries to read a file another program holds
_BACKOFF = (0.02, 0.05, 0.1, 0.2, 0.4)              # then 0.4 s steps until the wait is used up

_CACHE: dict[str, tuple] = {}                       # path -> (mtime_ns, size, text, frozen view, {id: job})
_LOOKED: dict[str, float] = {}                      # path -> monotonic time of the last stat (view())
_NOTES: dict[str, str] = {}                         # path -> a line to say once (the backup was read …)
VIEW_STAT = 0.25                                    # s: view() looks at the file at most this often


def backup_path(path: str) -> str:
    return path + ".bak"


def _parse(text: str):
    """The store in ``text``, or None when it is not one (broken, cut off, another kind of file)."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        return None
    return _clean(data)


def _read_text(path: str, wait: float) -> str:
    """The file's text. Missing: FileNotFoundError. Held by another program for longer than ``wait``: Busy."""
    end = time.monotonic() + max(0.0, wait)
    n = 0
    while True:
        try:
            with open(path, "rb") as fh:
                return fh.read().decode("utf-8", "replace")
        except FileNotFoundError:
            raise
        except OSError as exc:                      # Windows: being replaced, or a scan / sync holds it
            left = end - time.monotonic()
            if left <= 0:
                raise Busy(BUSY_WORDS) from exc
            time.sleep(min(left, _BACKOFF[min(n, len(_BACKOFF) - 1)]))
            n += 1


def _freeze(data: dict):
    """A read-only view of a store: the panel reads it often and must not pay for a copy each time."""
    jobs = tuple(MappingProxyType({k: (tuple(v) if isinstance(v, list) else v) for k, v in j.items()})
                 for j in data["jobs"])
    run = MappingProxyType(dict(data["run"])) if isinstance(data.get("run"), dict) else None
    view = MappingProxyType(dict(data, jobs=jobs, moved=tuple(data.get("moved", ())), run=run))
    return view, {j["id"]: j for j in jobs}


DAMAGED_WORDS = ("The render queue's file was damaged and no good copy of it was left: it is kept as "
                 "queue.json.damaged and the queue starts again empty")


def _load(path: str, wait: float, repair: bool = False):
    """(text, store) as the file holds it now; its last good copy when the file is damaged (text None then). A missing
    file (and no copy) is a new, empty queue. Busy when it cannot be read – or, unless ``repair`` (an edit), when it
    is damaged and no good copy is left; ``repair`` keeps such a file aside and starts empty."""
    try:
        text = _read_text(path, wait)
    except FileNotFoundError:
        text = None
    if text is not None:
        data = _parse(text)
        if data is not None:
            return text, data
    try:                                            # damaged, cut off or gone: the copy kept at the last write
        bak = _read_text(backup_path(path), wait)
    except FileNotFoundError:
        bak = None
    data = _parse(bak) if bak is not None else None
    if data is not None:
        _NOTES[path] = (f"The render queue's file was {'damaged' if text is not None else 'missing'}: its last good "
                        f"copy was read ({len(data['jobs'])} jobs)")
        return None, data
    if text is None or (not text.strip() and bak is None):
        return None, empty()                        # a new queue (or an empty file and nothing ever before it)
    if not repair:
        raise Busy("The render queue's file is damaged – the next change to the queue keeps it aside")
    try:
        shutil.copyfile(path, path + ".damaged")
    except OSError:
        raise Busy(BUSY_WORDS) from None            # never over a file that could not even be kept
    _NOTES[path] = DAMAGED_WORDS
    return None, empty()


def _stat(path: str):
    try:
        st = os.stat(path)
        return st.st_mtime_ns, st.st_size
    except OSError:
        return None


def _cached(path: str, wait: float):
    st = _stat(path)
    hit = _CACHE.get(path)
    if st is not None and hit is not None and hit[:2] == st:
        return hit
    text, data = _load(path, wait)
    view, index = _freeze(data)
    hit = ((st or (0, 0)) + (text, view, index))
    if text is not None and st is not None:         # only a good read of the file itself is kept
        _CACHE[path] = hit
    else:
        _CACHE.pop(path, None)
    return hit


def read(path: str, wait: float = READ_WAIT) -> dict:
    """The store as it is now – a copy the caller may change. A missing file is an empty store; a damaged file gives
    its last good copy; a file that cannot be read raises Busy (never an empty store)."""
    hit = _cached(path, wait)
    if hit[2] is not None:
        return _clean(json.loads(hit[2]))
    return json.loads(json.dumps(_thaw(hit[3])))


def _thaw(view) -> dict:
    return {"format": view.get("format", FORMAT), "jobs": [dict(j, **{k: list(v) for k, v in j.items()
                                                                      if isinstance(v, tuple)}) for j in view["jobs"]],
            "moved": list(view["moved"]), "run": dict(view["run"]) if view["run"] else None}


def view(path: str, wait: float = 0.3):
    """The store, read-only and without a copy (the panel: every row asks it). Looks at the file at most every
    VIEW_STAT s; this program's own edits show at once. Raises Busy like read()."""
    now = time.monotonic()
    hit = _CACHE.get(path)
    if hit is not None and now - _LOOKED.get(path, 0.0) < VIEW_STAT:
        return hit[3]
    _LOOKED[path] = now
    return _cached(path, wait)[3]


def lookup(path: str, job_id: str, wait: float = 0.3):
    """One job of the store, read-only (None when it is not there)."""
    view(path, wait)
    hit = _CACHE.get(path)
    if hit is not None:
        return hit[4].get(job_id)
    return find(view(path, wait), job_id)


def take_note(path: str) -> str:
    """A line to say once: the last good copy was read instead of a damaged file ('' when none)."""
    return _NOTES.pop(path, "")


def stamp(path: str) -> tuple:
    """Changes whenever the file changes (to know when the list must be read again)."""
    return _stat(path) or (0, 0)


def _lock(path: str, wait: float = LOCK_WAIT) -> str:
    lock = path + ".lock"
    end = time.time() + wait
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return lock
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(lock) > STALE_LOCK:
                    os.remove(lock)                 # left by a program that died while it held it
                    continue
            except OSError:
                pass
        except PermissionError:                     # Windows: the lock is being deleted right now
            pass
        if time.time() > end:
            return ""                               # task 0551a: Busy – never a write without the lock
        time.sleep(0.02)


def _sync_folder(folder: str) -> None:
    """The rename itself on disk (Linux, macOS; Windows has no handle for a folder and keeps it by itself)."""
    if os.name == "nt":
        return
    try:
        fd = os.open(folder or ".", os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _put(path: str, text: str) -> None:
    """``text`` into ``path`` in one step: a temporary file, on disk (fsync) before it replaces the old one, and the
    folder after – a power cut leaves the old file or the new one, never a cut-off one."""
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
    except OSError as exc:                          # a full disk, a folder that refuses: the old file stays
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise Busy(f"The render queue's file could not be written ({exc.strerror or exc}) – it is kept as it "
                   "was") from None
    for n in range(100):
        try:
            os.replace(tmp, path)
            break
        except PermissionError:                     # Windows: another program reads it right now
            if n == 99:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                raise Busy(BUSY_WORDS) from None
            time.sleep(0.05)
    _sync_folder(os.path.dirname(path))


def _write(path: str, data: dict) -> None:
    """The new store, then the same as its good copy (``.bak``): each on disk before the next step, so a power cut or
    a damaged file always leaves one good, newest copy."""
    text = json.dumps(data, indent=1)
    _put(path, text)
    try:
        _put(backup_path(path), text)
    except (OSError, Busy):                         # the copy is a spare: the store itself is written
        pass
    _CACHE.pop(path, None)
    _LOOKED.pop(path, None)


def edit(path: str, change, wait: float = READ_WAIT):
    """Read the store, ``change(data)`` it, write it back – under the lock. Returns what ``change`` returned.
    Raises Busy (and writes nothing) when the file cannot be read: a busy file is never taken for an empty queue."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    lock = _lock(path)
    if not lock:
        raise Busy(BUSY_WORDS)
    try:
        _CACHE.pop(path, None)
        _text, data = _load(path, wait, repair=True)
        out = change(data)
        _write(path, data)
        return out
    finally:
        if lock:
            try:
                os.remove(lock)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# what the app does with it (each changes ``data`` in place)
# ---------------------------------------------------------------------------


def find(data: dict, job_id: str) -> dict | None:
    for j in data["jobs"]:
        if j["id"] == job_id:
            return j
    return None


def add(data: dict, job: dict) -> None:
    """A new job at the end (a job already there keeps its place and is updated)."""
    old = find(data, job["id"])
    if old is not None:
        old.update(job)
        return
    job = dict(job)
    job.setdefault("status", "WAITING")
    job.setdefault("progress", 0.0)
    job.setdefault("message", "Waiting")
    job.setdefault("output", "")
    job.setdefault("added", time.time())
    data["jobs"].append(job)


def remove(data: dict, ids) -> list[dict]:
    """Take jobs out. Returns the jobs taken out."""
    ids = set(ids)
    gone = [j for j in data["jobs"] if j["id"] in ids]
    data["jobs"] = [j for j in data["jobs"] if j["id"] not in ids]
    return gone


def move(data: dict, job_id: str, step: int) -> bool:
    """Move a job ``step`` places up (-1) or down (+1) the list. False when it cannot move that way."""
    jobs = data["jobs"]
    for i, j in enumerate(jobs):
        if j["id"] == job_id:
            k = i + step
            if not 0 <= k < len(jobs):
                return False
            jobs.insert(k, jobs.pop(i))
            return True
    return False


def move_among(data: dict, job_id: str, step: int, ids) -> bool:
    """Move a job one place up or down among the jobs ``ids`` (the Client view: its own project's); every other job
    keeps its place. False when it cannot move that way."""
    jobs = data["jobs"]
    places = [i for i, j in enumerate(jobs) if j["id"] in ids]
    for n, i in enumerate(places):
        if jobs[i]["id"] == job_id:
            k = n + step
            if not 0 <= k < len(places):
                return False
            other = places[k]
            jobs[i], jobs[other] = jobs[other], jobs[i]
            return True
    return False


STARTING_FOR = 120.0                                # s an app's "I am starting the renderer" holds at most


def claim_start(data: dict, pid: int, host: str, now: float, alive, after_run: bool = False) -> str:
    """Task 0551a (two app windows, one clock): only one app starts a renderer. Under the store's lock: '' = this
    app may start it (its stamp is written into ``data``); else why not. ``alive(pid, dir)`` asks whether a renderer
    or another app still lives. ``after_run``: the new renderer waits for the running one (the app closes)."""
    run = data.get("run") or {}
    if not after_run and run.get("pid") and alive(int(run["pid"]), run.get("dir", "")):
        return "The queue is already running"
    st = data.get("starting") or {}
    if (st and int(st.get("pid", 0) or 0) != pid and abs(now - float(st.get("time", 0) or 0)) < STARTING_FOR
            and (st.get("host") != host or alive(int(st.get("pid", 0) or 0), ""))):
        return "Another app window is starting the render queue right now"
    data["starting"] = {"pid": pid, "host": host, "time": now}
    return ""


def end_start(data: dict, pid: int) -> None:
    """This app's start is over (launched or failed): its stamp goes."""
    if (data.get("starting") or {}).get("pid") == pid:
        data.pop("starting", None)


def update(data: dict, job_id: str, **fields) -> bool:
    j = find(data, job_id)
    if j is None:
        return False
    j.update(fields)
    return True


def pending(data: dict, only=None) -> list[dict]:
    """The jobs Start queue renders, in their order (``only``: these ids). Task 0852g: only the waiting ones – a stopped
    or failed job renders again when the user says so (``again``)."""
    return [j for j in data["jobs"] if j.get("status") == "WAITING" and (only is None or j["id"] in only)]


def again(data: dict, job_id: str) -> bool:
    """Render again (task 0852g): a stopped or failed job waits once more. False when it is not one."""
    j = find(data, job_id)
    if j is None or j.get("status") not in LEFT_OUT:
        return False
    j.update(status="WAITING", progress=0.0, message="Waiting", output="")
    return True


def stop_one(data: dict, job_id: str) -> None:
    """Stop now (task 0852g): only the job that renders (``job_id``, '' = none) is stopped, the others wait."""
    for j in data["jobs"]:
        if j.get("status") == "RUNNING" or (j["id"] == job_id and j.get("status") == "WAITING"):
            j.update(status="STOPPED", message=stopped_words(j.get("kind", "")))
        elif j.get("status") == "WAITING":
            j.update(progress=0.0, message="Waiting")


@functools.lru_cache(maxsize=4096)
def project_key(project: str) -> str:
    """A project's key as compared: its file, absolute and in the case Windows compares (worked out once per text)."""
    if not project or project.startswith(UNSAVED):
        return project or ""
    return os.path.normcase(os.path.abspath(project))


def same_project(a: str, b: str) -> bool:
    if not a or not b:
        return a == b
    return project_key(a) == project_key(b)


def of_project(data: dict, project: str) -> list[dict]:
    return [j for j in data["jobs"] if same_project(j.get("project", ""), project)]


def projects(data: dict) -> list[str]:
    """The projects that have jobs in the queue, in the order they first appear."""
    out: list[str] = []
    for j in data["jobs"]:
        p = j.get("project", "")
        if not any(same_project(p, q) for q in out):
            out.append(p)
    return out


def move_in(data: dict, rows: list[dict], project: str, name: str) -> int:
    """An older project's own queue moves into the PC's queue, once (task 0515 point 4). ``rows`` are its jobs as
    plain dicts. Returns how many came in (jobs already moved before, or already there, are left out)."""
    n = 0
    for row in rows:
        jid = row.get("id")
        if not jid or jid in data["moved"] or find(data, jid) is not None:
            continue
        job = dict(row, project=project, name=name, blend=row.get("blend", ""))
        if job.get("status") == "RUNNING":          # the renderer of that older app is gone
            job.update(status="STOPPED", message=stopped_words(job.get("kind", "")))
        add(data, job)
        data["moved"].append(jid)
        n += 1
    return n


def _demo_project(project: str) -> str:
    """Compare successive builds as the original <kit>/<version>/<file> project."""
    version_dir, filename = os.path.split(project)
    build, version = os.path.split(version_dir)
    root, name = os.path.split(build)
    if re.fullmatch(r"Build-[0-9]+-.+", name):
        project = os.path.join(root, version, filename)
    return project_key(project)


def hand_in(data: dict, rows: list[dict]) -> int:
    """A demo kit's films into the PC's queue (task 0769): each job once – a job id handed in before is never added again
    (opening the project twice adds nothing), and a kit's films of the same project still waiting from an earlier make
    give way to the new ones (the project was made again). ``rows`` carry ``handed`` (the kit) and ``project``.
    Returns how many came in."""
    ids = {r.get("id") for r in rows}
    # Opening an older copy must never displace a newer film.
    made = {(r.get("handed", ""), _demo_project(r.get("project", ""))) for r in rows
            if r.get("id") and r["id"] not in data["moved"] and find(data, r["id"]) is None}
    data["jobs"] = [j for j in data["jobs"]
                    if not (j.get("handed") and j.get("status") == "WAITING" and j["id"] not in ids
                            and not j.get("dirs") and not j.get("progress")
                            and (j.get("handed"), _demo_project(j.get("project", ""))) in made)]
    n = 0
    for row in rows:
        jid = row.get("id")
        if not jid or jid in data["moved"] or find(data, jid) is not None:
            continue
        add(data, dict(row))
        data["moved"].append(jid)
        n += 1
    return n


def rekey(data: dict, old: str, new: str, name: str) -> int:
    """A project saved under a file name for the first time, or under another one (Save As): its jobs follow it."""
    n = 0
    for j in data["jobs"]:
        if same_project(j.get("project", ""), old):
            j["project"], j["name"] = new, name
            n += 1
    return n


def point_at(data: dict, project: str, blend: str, ids=None) -> set[str]:
    """The project's jobs that have not rendered yet render from ``blend`` (its newest copy). Returns the copies no
    job of the store uses any more (they may go once no renderer reads them)."""
    before = {j.get("blend", "") for j in data["jobs"]}
    for j in of_project(data, project):
        if j.get("status") in PENDING and (ids is None or j["id"] in ids):
            j["blend"] = blend
    after = {j.get("blend", "") for j in data["jobs"]}
    return {b for b in before - after if b}


def unused_copies(data: dict, copies) -> set[str]:
    """Of ``copies``, those no job that still has to render uses."""
    used = {j.get("blend", "") for j in data["jobs"] if j.get("status") in PENDING + ("RUNNING",)}
    return {c for c in copies if c and c not in used}


# ---------------------------------------------------------------------------------------------------------------------
# task 0952: where a film's pictures are. Their folder is named after the project and lies beside it, so the first Save or a
# Save As gave the job another one and every picture was made again. The job's own number at its end finds it: only this
# job has that number, so another project's pictures are never taken for its own.
# ---------------------------------------------------------------------------------------------------------------------

FINGERPRINT = "fingerprint.txt"                     # beside the pictures: what they depend on (blender/film_stamp.py)
FRAME = re.compile(r"frame_(\d{4,9})\.png")


def started_into(job: dict, out_dir: str) -> list[str]:
    """``dirs`` of a job that starts into ``out_dir`` now (a job of an older app: the folder it was added with)."""
    return list(dict.fromkeys(d for d in (*(job.get("dirs") or ()), job.get("out_dir", ""), out_dir) if d))


def film_folders(job: dict) -> list[tuple[str, list[str]]]:
    """[(folder, its pictures' names)] of a film job in all the folders it was started into, the one it renders into now
    first. A folder without its text (``FINGERPRINT``) is left out: nobody knows what its pictures show."""
    out, seen = [], set()
    for d in dict.fromkeys([job.get("out_dir", ""), *(job.get("dirs") or ())]):
        try:
            names = sorted(n for n in os.listdir(d) if n.endswith("_" + job["id"])) if d else []
        except OSError:                             # a drive that is not there
            continue
        for n in names:
            path = os.path.join(d, n)
            key = os.path.normcase(os.path.realpath(path))
            if key in seen or not os.path.isfile(os.path.join(path, FINGERPRINT)):
                continue
            seen.add(key)
            try:
                out.append((path, sorted(f for f in os.listdir(path) if FRAME.fullmatch(f))))
            except OSError:
                pass
    return out


def project_name(project: str, fallback: str = "") -> str:
    """What the list calls a project: its file name without .blend."""
    if not project or project.startswith(UNSAVED):
        return fallback or "unsaved project"
    return os.path.splitext(os.path.basename(project))[0] or fallback or "project"


def missing_project_words(name: str, path: str) -> str:
    """The one line of a job whose project was moved or deleted before its turn (task 0515 point 3)."""
    return (f"The project '{name}' was moved or deleted before its turn ({path}): open it from its new place and "
            "add the job again")


def keep_start_words(n: int, clock: str) -> str:
    """The question when the app closes while a later start waits (task 0515 point 2)."""
    jobs = f"{n} job waits" if n == 1 else f"{n} jobs wait"
    return f"{jobs} for {clock} – keep the start?"


def memory_words(need_mb: float, free_mb: float | None) -> str:
    """Before a renderer starts (task 0551a, 0552 F7): '' when its project fits in the free memory (or nothing is
    known), else in words how much is missing."""
    if not need_mb or free_mb is None or need_mb <= free_mb:
        return ""
    more = (need_mb - free_mb) / 1024
    amount = f"about {more:.0f} GB" if more >= 1.5 else f"about {more:.1f} GB" if more >= 0.1 else "a little"
    return (f"This project needs {amount} more memory than the PC has free – close other programs, or render "
            "tonight with the app closed (Start later, then close the app)")


def moved_in_words(n: int) -> str:
    jobs = "1 render job" if n == 1 else f"{n} render jobs"
    return f"{jobs} of this project moved into the PC's one render queue (7 Render queue)"


def films_in_words(n: int) -> str:
    """Task 0769: what a demo kit's films handed to the PC's queue say."""
    from .words import plural
    return (f"{plural(n, 'film')} of the demo {'is' if n == 1 else 'are'} waiting in the render queue: "
            "7 Render queue > Start queue renders "
            f"{'it' if n == 1 else 'them'}, as any job")

