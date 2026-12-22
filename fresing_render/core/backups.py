"""Automatic project backups (task 0246) – the rules, no Blender.

A backup is a copy of the open project saved every few minutes while something changed. It lies in a folder
``Backups`` next to the project file; a project that was never saved gets its backups in one app folder
(``Documents\\Fresing Render\\Backups\\Unsaved projects``). File names::

    <project name> backup YYYY-MM-DD HH-MM.blend          (seconds added when that minute's name is taken)
    <project name> backup YYYY-MM-DD HH-MM [label].blend  (task 0525: why this backup was made, ``LABELS``)

The cleaning deletes only files of exactly that pattern for that project in that folder: never anything else, never
the project itself. What is kept: the newest ``keep_last`` backups, plus the newest backup of each of the last
``days`` calendar days (today counts as one of them).

A backup keeps the project's relative paths as they are in the project (saved without remapping): it stands in for
the project file at the project's own place. Restore copies it there; opening it from the Backups folder by hand
may miss pictures or cache files that the project names relative to its own folder.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

FOLDER = "Backups"                       # next to the project
UNSAVED = "Unsaved projects"             # under <Documents>/Fresing Render/Backups
UNSAVED_NAME = "Unsaved project"         # the "project name" of a project never saved
RECOVERED = "Recovered projects"         # where an unsaved project's backup opens as a new file
APP_PARTS = ("Fresing Render", "Backups")
WORD = " backup "
EXT = ".blend"
STATE_FILE = "fresing_backups.json"      # in Blender's config folder: unsaved backups already opened / turned down

DEFAULT_MINUTES = 5
DEFAULT_KEEP = 5
DEFAULT_DAYS = 7
RANGE_MINUTES = (1, 30)             # task 0525: 1-30 minutes
RANGE_KEEP = (1, 50)
RANGE_DAYS = (0, 60)
RETRY_SECONDS = 30                       # a backup that had to wait (a long job, a render …) is tried again then
FREE_FACTOR = 2.0                        # free space needed: twice the project's size
NEWER_MARGIN = 2.0                       # seconds: a backup counts as newer than the saved project only beyond this
UNSAVED_HOURS = 24                       # an unsaved project's backup is offered at the start for this long

# Task 0525: a label says why a backup was made. No label in the name = made by the timer ("automatic").
SAVED = "saved"                          # made on request (Back up now)
BEFORE_RESTORE = "before Restore"
BEFORE_MODEL_UPDATE = "before model update"
BEFORE_LOOKS = "before new looks"
BEFORE_APP_UPDATE = "before app update"
AUTOMATIC = "automatic"
LABELS = (SAVED, BEFORE_RESTORE, BEFORE_MODEL_UPDATE, BEFORE_LOOKS, BEFORE_APP_UPDATE)

_STAMP = re.compile(r"(\d{4})-(\d{2})-(\d{2}) (\d{2})-(\d{2})(?:-(\d{2}))?(?: \[([^\]\\/]{1,40})\])?")


@dataclass(frozen=True)
class Backup:
    path: str
    when: datetime                       # from the name (local time)
    size: int                            # bytes
    mtime: float                         # the file's own time (seconds since the epoch)
    label: str = ""                      # task 0525: why it was made ("" = the timer, shown as "automatic")

    @property
    def name(self) -> str:
        return os.path.basename(self.path)


# ---------------------------------------------------------------------------
# names
# ---------------------------------------------------------------------------

def project_name(project_path: str) -> str:
    """The name backups of this project carry: the project file's name without ``.blend``."""
    if not project_path:
        return UNSAVED_NAME
    base = os.path.basename(project_path)
    return base[:-len(EXT)] if base.lower().endswith(EXT) else base


def label_text(label: str) -> str:
    """The word the lists show: "automatic" for a backup without a label."""
    return label or AUTOMATIC


def backup_name(name: str, when: datetime, seconds: bool = False, label: str = "") -> str:
    stamp = when.strftime("%Y-%m-%d %H-%M-%S" if seconds else "%Y-%m-%d %H-%M")
    tag = f" [{label}]" if label in LABELS else ""
    return f"{name}{WORD}{stamp}{tag}{EXT}"


def free_name(folder: str, name: str, when: datetime, label: str = "") -> str:
    """A file name in ``folder`` that is not taken yet: the minute, else the second, else the second and a count."""
    path = os.path.join(folder, backup_name(name, when, label=label))
    if not os.path.exists(path):
        return path
    path = os.path.join(folder, backup_name(name, when, seconds=True, label=label))
    n = 2
    while os.path.exists(path):          # (the count is not part of the pattern: only a burst within a second)
        when = when + timedelta(seconds=1)
        path = os.path.join(folder, backup_name(name, when, seconds=True, label=label))
        n += 1
        if n > 120:
            break
    return path


def unsaved_name(model_name: str) -> str:
    """Task 0291: the name a never-saved project's backups carry – the name its first save would propose (the first
    model's), else "Unsaved project"."""
    return (model_name or "").strip() or UNSAVED_NAME


def parse_any(file_name: str):
    """(project name, time) of any backup's file name, or None (task 0291: the unsaved folder holds backups of
    projects named after their first model)."""
    if not file_name.endswith(EXT):
        return None
    i = file_name.rfind(WORD)
    if i <= 0:
        return None
    name = file_name[:i]
    when = parse(file_name, name)
    return (name, when) if when is not None else None


def parse(file_name: str, name: str) -> datetime | None:
    """The time in a backup's file name, or None when the file is not a backup of the project ``name``."""
    got = parse_full(file_name, name)
    return got[0] if got else None


def parse_full(file_name: str, name: str):
    """(time, label) of a backup's file name ("" = no label), or None when it is not a backup of ``name``."""
    prefix = f"{name}{WORD}"
    if not (file_name.startswith(prefix) and file_name.endswith(EXT)):
        return None
    m = _STAMP.fullmatch(file_name[len(prefix):-len(EXT)])
    if m is None:
        return None
    y, mo, d, h, mi, s = (int(g) if g is not None else 0 for g in m.groups()[:6])
    label = m.group(7) or ""
    try:
        return datetime(y, mo, d, h, mi, s), (label if label in LABELS else "")
    except ValueError:
        return None


def label_of(file_name: str) -> str:
    """The label in any backup's file name ("" = automatic, or not a backup)."""
    i = file_name.rfind(WORD)
    if i <= 0:
        return ""
    got = parse_full(file_name, file_name[:i])
    return got[1] if got else ""


# ---------------------------------------------------------------------------
# folders
# ---------------------------------------------------------------------------

def folder_next_to(project_path: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(project_path)), FOLDER)


def app_folder(documents: str) -> str:
    return os.path.join(documents, *APP_PARTS)


def unsaved_folder(documents: str) -> str:
    return os.path.join(app_folder(documents), UNSAVED)


MAX_PATH = 259                           # Windows' usual limit for a path (without the long-path switch)


def place_key(project_path: str) -> str:
    """8 hex digits of the project's place (case ignored on Windows): two projects of the same name in different
    folders never share a fallback folder."""
    import hashlib
    where = os.path.normcase(os.path.abspath(project_path))
    return hashlib.sha1(where.encode("utf-8", "surrogatepass")).hexdigest()[:8]


def fallback_folder(documents: str, project_path: str) -> str:
    """Where a project's backups go when the folder next to it cannot be written (a read-only share, a path too
    long, a colleague has the project open): one folder per project PLACE, not per name."""
    return os.path.join(app_folder(documents), "Projects", f"{project_name(project_path)} {place_key(project_path)}")


def recovered_folder(documents: str) -> str:
    return os.path.join(documents, "Fresing Render", RECOVERED)


def custom_folder(base: str, project_path: str) -> str:
    """Task 0525: where this project's backups go inside the folder the user picked (a share): one folder per project
    PLACE (like the fallback's), so a team's projects of the same name never mix. Task 0706 (owner's pick 0668
    choice 2): a project never saved has none there – its backups stay on this PC (Documents), so a colleague never
    sees them, nor cleans them."""
    if not base or not project_path:
        return ""
    return os.path.join(base, f"{project_name(project_path)} {place_key(project_path)}")


def folders(project_path: str, documents: str, custom: str = "") -> list[str]:
    """Every folder that may hold this project's backups, the usual one first (the picked folder's, when set, before
    them)."""
    own = [custom_folder(custom, project_path)] if custom and project_path else []
    if not project_path:
        return own + [unsaved_folder(documents)]
    return own + [folder_next_to(project_path), fallback_folder(documents, project_path)]


def listing(folder: str, name: str | None) -> list[Backup]:
    """The backups of the project ``name`` in ``folder``, newest first. Other files are not looked at. ``name`` None:
    the backups of every project there (the unsaved folder, task 0291)."""
    out = []
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return out
    for e in entries:
        if name is None:
            got = parse_any(e.name)
            when = got[1] if got else None
        else:
            when = parse(e.name, name)
        if when is None:
            continue
        label = label_of(e.name)
        try:
            if not e.is_file():
                continue
            st = e.stat()
        except OSError:
            continue
        out.append(Backup(e.path, when, st.st_size, st.st_mtime, label))
    out.sort(key=lambda b: (b.when, b.mtime), reverse=True)
    return out


def all_backups(project_path: str, documents: str, custom: str = "") -> list[Backup]:
    out = []
    name = project_name(project_path) if project_path else None      # unsaved: whatever name they carry
    for f in folders(project_path, documents, custom):
        out += listing(f, name)
    out.sort(key=lambda b: (b.when, b.mtime), reverse=True)
    return out


def total_size(backups) -> int:
    return sum(b.size for b in backups)


def size_text(n: int) -> str:
    if n >= 1024 ** 3:
        return f"{n / 1024 ** 3:.1f} GB"
    if n >= 1024 ** 2:
        return f"{n / 1024 ** 2:.0f} MB"
    if n >= 1024:
        return f"{n / 1024:.0f} kB"
    return f"{n} bytes"


# ---------------------------------------------------------------------------
# task 0706: Blender's own copies (autosave, quit.blend) and projects that stand in for a never-saved one
# ---------------------------------------------------------------------------

QUIT = "quit.blend"                      # Blender's copy of the last session, written at a clean quit
_AUTOSAVE = re.compile(r"(?:(.*)_)?(\d+)_autosave\.blend", re.IGNORECASE)
CRASH_EXT = ".crash.txt"                 # Blender's crash file in its temp folder (``blender.crash.txt``)


def autosave_pid(file_name: str) -> int | None:
    """The process number in a Blender autosave's name (``509_autosave.blend``, ``Crane_509_autosave.blend``)."""
    m = _AUTOSAVE.fullmatch(file_name or "")
    return int(m.group(2)) if m else None


def autosaves(tempdir: str, pid: int | None = None) -> list:
    """Blender's autosave files in its temp folder, newest first: [(path, mtime)]; ``pid``: only that app's."""
    out = []
    try:
        entries = list(os.scandir(tempdir))
    except OSError:
        return out
    for e in entries:
        got = autosave_pid(e.name)
        if got is None or (pid is not None and got != pid):
            continue
        try:
            if e.is_file():
                out.append((e.path, e.stat().st_mtime))
        except OSError:
            continue
    out.sort(key=lambda x: x[1], reverse=True)
    return out


def crash_time(tempdir: str, after: float, within: float = 3600.0) -> float | None:
    """When Blender wrote a crash file in its temp folder, from ``after`` on (within the hour), else None."""
    best = None
    try:
        entries = list(os.scandir(tempdir))
    except OSError:
        return None
    for e in entries:
        if not e.name.lower().endswith(CRASH_EXT):
            continue
        try:
            t = e.stat().st_mtime
        except OSError:
            continue
        if after - NEWER_MARGIN <= t <= after + within and (best is None or t > best):
            best = t
    return best


def latest_crash(tempdir: str, now: float, within: float) -> tuple | None:
    """Task 0821: Blender's newest crash file of the last ``within`` seconds: (its key – name and time –, its time),
    else None."""
    best = None
    try:
        entries = list(os.scandir(tempdir))
    except OSError:
        return None
    for e in entries:
        if not e.name.lower().endswith(CRASH_EXT):
            continue
        try:
            t = e.stat().st_mtime
        except OSError:
            continue
        if now - within <= t <= now + NEWER_MARGIN and (best is None or t > best[1]):
            best = f"{e.name}|{int(t * 1000)}", t
    return best


def is_stand_in(project_path: str, documents: str, tempdir: str) -> bool:
    """Is this open file only a stand-in for work never saved – a backup opened in ``Recovered projects``, a Blender
    autosave or quit.blend? Its first Save asks where, its outputs and backups go as for a project never saved."""
    if not project_path:
        return False
    name = os.path.basename(project_path)
    here = os.path.normcase(os.path.dirname(os.path.abspath(project_path)))
    if documents and here == os.path.normcase(os.path.abspath(recovered_folder(documents))):
        return True
    if autosave_pid(name) is not None:
        return True
    return name.lower() == QUIT and bool(tempdir) and here == os.path.normcase(os.path.abspath(tempdir))


def hm(t: float) -> str:
    at = datetime.fromtimestamp(t)
    return at.strftime("%H:%M") if at.date() == date.today() else at.strftime("%d %b %H:%M")


def closed_text(closed_at: float, work_at: float) -> str:
    """The start's line when Blender's own autosave is newer than the app's backup (0663: "… at 08:08 – your work
    from 08:08 is here")."""
    return f"Fresing Render closed by itself at {hm(closed_at)} – your work from {hm(work_at)} is here."


def autosave_newer(autosave_mtime: float, newest_backup: float | None, saved: float | None) -> bool:
    """Is Blender's autosave newer than both the app's newest backup and the saved project (beyond the margin)?"""
    return all(autosave_mtime > t + NEWER_MARGIN for t in (newest_backup, saved) if t is not None)


def autosave_key(path: str, mtime: float) -> str:
    """How an autosave is noted as dealt with: name and time (a process number comes back after a restart)."""
    return f"{os.path.basename(path)}@{int(mtime)}"


# ---------------------------------------------------------------------------
# the keep rule
# ---------------------------------------------------------------------------

def keep(backups, keep_last: int, days: int, today: date) -> set:
    """Paths kept: the newest ``keep_last`` backups, plus the newest backup of each of the ``days`` calendar days
    up to ``today`` (``days`` = 0: none for the days). Backups dated after ``today`` (a clock put back) are kept."""
    items = sorted(backups, key=lambda b: (b.when, b.mtime), reverse=True)
    kept = {b.path for b in items[:max(0, keep_last)]}
    first_day = today - timedelta(days=max(0, days) - 1)
    seen_days = set()
    for b in items:
        d = b.when.date()
        if d > today:
            kept.add(b.path)
            continue
        if days > 0 and first_day <= d <= today and d not in seen_days:
            seen_days.add(d)
            kept.add(b.path)
    return kept


def to_delete(backups, keep_last: int, days: int, today: date) -> list:
    kept = keep(backups, keep_last, days, today)
    return [b for b in backups if b.path not in kept]


def clean(folder: str, name: str, keep_last: int, days: int, today: date, remove=os.remove) -> list[str]:
    """Delete the backups of ``name`` in ``folder`` the keep rule lets go. Returns the deleted paths. Only files whose
    name is a backup of this project are ever deleted (``listing``)."""
    gone = []
    for b in to_delete(listing(folder, name), keep_last, days, today):
        if parse(os.path.basename(b.path), name) is None or os.path.dirname(b.path) != folder:
            continue                                   # (never: listing gives only these)
        try:
            remove(b.path)
            gone.append(b.path)
        except OSError:
            pass
    return gone


# ---------------------------------------------------------------------------
# decisions
# ---------------------------------------------------------------------------

def due(now: float, since: float, minutes: float) -> bool:
    """Has ``minutes`` gone by since the last backup, save or open (all in seconds since the epoch)?"""
    return now - since >= minutes * 60.0


def enough_space(free: int, project_size: int) -> bool:
    """Is there room for a backup: at least twice the project's size free?"""
    return free >= FREE_FACTOR * max(0, project_size)


def newer_than_saved(backup: Backup | None, saved_mtime: float) -> bool:
    """Is this backup newer than the saved project file (Blender or the PC stopped before a save)?"""
    return backup is not None and backup.mtime > saved_mtime + NEWER_MARGIN


def newest_newer(backups, saved_mtime: float, handled=()) -> Backup | None:
    """The newest backup newer than the saved project that was not dealt with (``handled``: file names – task 0316:
    the copy kept by "Update without saving", whose changes the user chose not to keep)."""
    handled = set(handled or ())
    for b in backups:                                  # newest first
        if newer_than_saved(b, saved_mtime) and b.name not in handled:
            return b
    return None


def unsaved_offer(backups, now: float, handled) -> Backup | None:
    """At the start: the newest backup of an unsaved project from the last ``UNSAVED_HOURS`` that was never opened,
    turned down or saved as a project (``handled``: file names)."""
    handled = set(handled or ())
    for b in backups:
        if now - b.mtime > UNSAVED_HOURS * 3600:
            return None
        if b.name not in handled:
            return b
    return None


def clamp(value: int, rng: tuple) -> int:
    return max(rng[0], min(rng[1], int(value)))


# ---------------------------------------------------------------------------
# the small state file (unsaved backups already dealt with)
# ---------------------------------------------------------------------------

def load_state(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    handled = data.get("handled")
    data["handled"] = [str(x) for x in handled] if isinstance(handled, list) else []
    return data


def save_state(path: str, data: dict) -> None:
    data = dict(data)
    data["handled"] = list(dict.fromkeys(data.get("handled", [])))[-500:]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


def mark_handled(path: str, names) -> None:
    data = load_state(path)
    data["handled"] = data["handled"] + [os.path.basename(n) for n in names]
    save_state(path, data)


def note_session(path: str, project: str | None = None, ended: bool | None = None) -> dict:
    """Task 0448 (0455 row 2): the state file remembers the session – the project open last (``project``: its path,
    '' = none) and whether the app ended cleanly (``ended``). Returns the session as it was BEFORE this call."""
    data = load_state(path)
    before = last_session_of(data)
    now = dict(before, pid=os.getpid())
    if project is not None:
        now["project"] = str(project)
    if ended is not None:
        now["ended"] = bool(ended)
    data["session"] = now
    save_state(path, data)
    return before


def put_session(path: str, session: dict) -> None:
    """Task 0821: the session as it was, word for word (a start that only passes on to the next one)."""
    data = load_state(path)
    data["session"] = {k: session[k] for k in ("project", "ended", "pid") if k in session}
    save_state(path, data)


def last_session_of(data: dict) -> dict:
    """{"project": str, "ended": bool} from the state (a file without one: ended, no project)."""
    s = data.get("session") if isinstance(data, dict) else None
    if not isinstance(s, dict):
        return {"project": "", "ended": True, "pid": 0}
    project = s.get("project")
    pid = s.get("pid")
    return {"project": project if isinstance(project, str) else "", "ended": s.get("ended") is not False,
            "pid": pid if isinstance(pid, int) and not isinstance(pid, bool) else 0}


def crash_offer(session: dict, backups, saved_mtime: float | None, handled=()) -> Backup | None:
    """After a session that did not end cleanly (the app killed, the PC stopped): the newest backup of the project
    that was open, when it is newer than the saved file and not dealt with. None otherwise."""
    if not session or session.get("ended", True) or not session.get("project") or saved_mtime is None:
        return None
    return newest_newer(backups, saved_mtime, handled)


def age_text(seconds: float) -> str:
    """Task 0525: how old a backup is, in plain words ("2 min", "3 h 10 min", "2 days")."""
    m = max(0, int(seconds / 60.0 + 0.5))
    if m < 1:
        return "less than a minute"
    if m < 60:
        return f"{m} min"
    if m < 24 * 60:
        h, r = divmod(m, 60)
        return f"{h} h {r} min" if r else f"{h} h"
    d = m // (24 * 60)
    return f"{d} day" if d == 1 else f"{d} days"


def offer_text(backup: Backup, saved_mtime: float | None, now: float | None = None) -> str:
    """The start question's first line – with how old the backup is (task 0525)."""
    import time
    at = datetime.fromtimestamp(backup.mtime)
    t = at.strftime("%H:%M") if at.date() == date.today() else at.strftime("%d %b %H:%M")
    old = age_text((time.time() if now is None else now) - backup.mtime)
    if saved_mtime is None:
        return f"Work that was never saved, from {t} ({old} old)."
    s = datetime.fromtimestamp(saved_mtime)
    st = s.strftime("%H:%M") if s.date() == at.date() else s.strftime("%d %b %H:%M")
    return f"A backup from {t} ({old} old) is newer than your saved project ({st})."
