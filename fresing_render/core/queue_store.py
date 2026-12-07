"""One render queue for the whole PC (task 0515, user tests V9) – no Blender.

The queue's jobs live in ONE file in the app's settings folder, not in a project::

    <config>/fresing_queue/queue.json
        {"format": 1,
         "jobs": [job, ...],              # in the order the queue renders them
         "moved": [job id, ...],          # ids of older projects' own queues already moved in (never twice)
         "run": {"dir", "pid", "host", "started"} | null}   # the renderer started last (any project)

A job is a plain dict: ``id``, ``project`` (the project's file, or ``<unsaved …>``), ``name`` (the project's name
for the list), ``session``, ``blend`` (the copy made when the job was added, '' = render the project's saved file),
``kind``, ``shot``, ``animation``, ``camera``, ``quality``, ``watermark``, ``scheme``, ``piece``, ``label``,
``size`` ([w, h] or None), ``out_dir``, ``finished_dir`` (task 0516), ``also_dir``, ``status``, ``progress``,
``message``, ``output``, ``added``.

Several programs write it: the app (add, remove, move, start), a second app window, and the background renderer (a
job's end). Every change is read – change – write under a lock file, and the file is replaced in one step (a reader
never sees half a file). Windows refuses a replace while another program reads the file: tried again for a while.
"""

from __future__ import annotations

import json
import os
import time

FORMAT = 1
PENDING = ("WAITING", "STOPPED", "FAILED")          # what Start queue renders
STALE_LOCK = 15.0                                   # a lock file older than this was left by a program that died
SPEC_KEYS = ("kind", "shot", "animation", "camera", "quality", "watermark", "scheme", "piece", "label")
UNSAVED = "<unsaved "                               # project key of a project that has no file yet


def empty() -> dict:
    return {"format": FORMAT, "jobs": [], "moved": [], "run": None}


def _clean(data) -> dict:
    """A store as read: anything that is not one becomes an empty one (a broken file never stops the app)."""
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        return empty()
    data.setdefault("format", FORMAT)
    data["jobs"] = [j for j in data["jobs"] if isinstance(j, dict) and j.get("id")]
    if not isinstance(data.get("moved"), list):
        data["moved"] = []
    if not isinstance(data.get("run"), dict):
        data["run"] = None
    return data


_CACHE: dict[str, tuple] = {}                       # path -> (mtime_ns, size, data): the panel reads it often


def read(path: str) -> dict:
    """The store as it is now (a copy the caller may change). A missing or broken file is an empty store."""
    try:
        st = os.stat(path)
    except OSError:
        return empty()
    hit = _CACHE.get(path)
    if hit is not None and hit[0] == st.st_mtime_ns and hit[1] == st.st_size:
        return json.loads(json.dumps(hit[2]))
    data = None
    for _ in range(20):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            break
        except ValueError:
            data = None
            break
        except OSError:                             # Windows: being replaced right now
            time.sleep(0.05)
    data = _clean(data)
    _CACHE[path] = (st.st_mtime_ns, st.st_size, data)
    return json.loads(json.dumps(data))


def stamp(path: str) -> tuple:
    """Changes whenever the file changes (to know when the list must be read again)."""
    try:
        st = os.stat(path)
        return st.st_mtime_ns, st.st_size
    except OSError:
        return 0, 0


def _lock(path: str, wait: float = 5.0) -> str:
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
            return ""                               # never stop the app for it: write without the lock
        time.sleep(0.02)


def _write(path: str, data: dict) -> None:
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    for n in range(100):
        try:
            os.replace(tmp, path)
            break
        except PermissionError:                     # Windows: another program reads it right now
            if n == 99:
                raise
            time.sleep(0.05)
    _CACHE.pop(path, None)


def edit(path: str, change):
    """Read the store, ``change(data)`` it, write it back – under the lock. Returns what ``change`` returned."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    lock = _lock(path)
    try:
        _CACHE.pop(path, None)
        data = read(path)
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


def update(data: dict, job_id: str, **fields) -> bool:
    j = find(data, job_id)
    if j is None:
        return False
    j.update(fields)
    return True


def pending(data: dict, only=None) -> list[dict]:
    """The jobs Start queue renders, in their order (``only``: these ids)."""
    return [j for j in data["jobs"] if j.get("status") in PENDING and (only is None or j["id"] in only)]


def same_project(a: str, b: str) -> bool:
    if not a or not b:
        return a == b
    if a.startswith(UNSAVED) or b.startswith(UNSAVED):
        return a == b
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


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
            job.update(status="STOPPED", message="Stopped (start the queue again to continue)")
        add(data, job)
        data["moved"].append(jid)
        n += 1
    return n


def rekey(data: dict, old: str, new: str, name: str) -> int:
    """A project saved under a file name for the first time: its jobs follow it."""
    n = 0
    for j in data["jobs"]:
        if j.get("project") == old:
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


def moved_in_words(n: int) -> str:
    jobs = "1 render job" if n == 1 else f"{n} render jobs"
    return f"{jobs} of this project moved into the PC's one render queue (7 Render queue)"
