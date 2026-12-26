"""The clipboard file of Copy / Paste across projects (task 0524), no Blender.

Copy writes what it copied to a small project file in a folder every app on this PC shares
(``<temp>/fresing_clipboard``) and a note beside it (``clipboard.json``) that names that file, the scene, the copied
objects' part IDs and the project they came from. Task 0708: a note ``"pending": true`` names a file not written yet –
the app that copied writes it when another project is opened there, or when another app asks (``<file>.want``). Paste in another project (or in another app window) reads the note
and brings the objects from that file with task 0523's core. The note always names the newest Copy on the PC: it
lasts until the next Copy, or until the app that wrote it closes (that app takes it away).
"""

from __future__ import annotations

import json
import os
import tempfile
import time

VERSION = 1
NOTE = "clipboard.json"
PREFIX = "clip-"


def folder() -> str:
    """The shared clipboard folder (``FRESING_CLIPBOARD_DIR`` for tests)."""
    return os.environ.get("FRESING_CLIPBOARD_DIR") or os.path.join(tempfile.gettempdir(), "fresing_clipboard")


def blend_name(pid: int, n: int) -> str:
    return f"{PREFIX}{int(pid)}-{int(n)}.blend"


def make_note(blend: str, scene: str, uids, names, project: str, source: str, what: str, pid: int | None = None,
              made: float | None = None) -> dict:
    return {"version": VERSION, "blend": os.path.basename(blend), "scene": str(scene), "uids": [str(u) for u in uids],
            "names": [str(n) for n in names], "project": str(project), "source": str(source), "what": str(what),
            "pid": int(os.getpid() if pid is None else pid), "made": float(time.time() if made is None else made)}


def write_note(note: dict, where: str | None = None) -> str:
    """Write the note atomically (a reader never sees half of it)."""
    where = where or folder()
    os.makedirs(where, exist_ok=True)
    path = os.path.join(where, NOTE)
    tmp = path + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(note, f)
    for k in range(5):                         # Windows refuses to replace a file another app reads this moment
        try:
            os.replace(tmp, path)
            return path
        except PermissionError:
            if k == 4:
                raise
            time.sleep(0.05)
    return path


_CACHE: dict = {}


def read_note(where: str | None = None) -> dict | None:
    """The newest Copy's note, or None (no note, a broken one, or its file is gone). Cheap: read again only when the
    note changed (``os.stat``), so it may be asked at every redraw."""
    where = where or folder()
    path = os.path.join(where, NOTE)
    try:
        st = os.stat(path)
    except OSError:
        return None
    key = (path, st.st_mtime_ns, st.st_size)
    if _CACHE.get("key") == key:
        note = _CACHE.get("note")
    else:
        try:
            with open(path, encoding="utf-8") as f:
                note = json.load(f)
        except (OSError, ValueError):
            note = None
        if not _valid(note):
            note = None
        _CACHE["key"], _CACHE["note"] = key, note
    if note is None or not (note.get("pending") is True or os.path.isfile(os.path.join(where, note["blend"]))):
        return None                            # (task 0708: a "pending" Copy's file is written when it is asked for)
    return note


def _valid(note) -> bool:
    if not isinstance(note, dict) or note.get("version") != VERSION:
        return False
    blend = note.get("blend")
    if not isinstance(blend, str) or os.path.basename(blend) != blend or not blend.startswith(PREFIX) \
            or not blend.endswith(".blend"):
        return False
    return (isinstance(note.get("uids"), list) and bool(note["uids"]) and all(isinstance(u, str) and u
                                                                               for u in note["uids"])
            and isinstance(note.get("scene"), str) and isinstance(note.get("pid"), int)
            and isinstance(note.get("made"), (int, float)))


def blend_path(note: dict, where: str | None = None) -> str:
    return os.path.join(where or folder(), note["blend"])


def use_file(note: dict | None, in_memory: bool, own_copy_made: float, pid: int | None = None) -> bool:
    """Paste from the file (``True``) or from this project's own copy (``in_memory``: what Copy remembered is still in
    the open project)? The newest Copy on the PC wins: the note, unless this app's own Copy is at least as new."""
    if note is None:
        return False
    if not in_memory:
        return True
    pid = os.getpid() if pid is None else pid
    if note.get("pid") == pid:
        return False                           # this app's own Copy: in this project it pastes as before
    return float(note.get("made", 0)) > float(own_copy_made)


def stale_files(where: str | None, keep: str) -> list:
    """The clip files that are no longer named by the note (``keep``): earlier Copies, also of other apps."""
    where = where or folder()
    try:
        names = os.listdir(where)
    except OSError:
        return []
    return [os.path.join(where, n) for n in names
            if n.startswith(PREFIX) and n.endswith((".blend", ".blend1", ".blend@")) and n != keep]


def remove_own(where: str | None = None, pid: int | None = None) -> bool:
    """At quit: take the note and its file away when this app wrote them (another app's Copy stays)."""
    where = where or folder()
    pid = os.getpid() if pid is None else pid
    path = os.path.join(where, NOTE)
    try:
        with open(path, encoding="utf-8") as f:
            note = json.load(f)
    except (OSError, ValueError):
        note = None
    gone = False
    if isinstance(note, dict) and note.get("pid") == pid:
        for p in (path, os.path.join(where, os.path.basename(str(note.get("blend") or "x")))):
            try:
                os.remove(p)
                gone = True
            except OSError:
                pass
    prefix = f"{PREFIX}{pid}-"
    for p in stale_files(where, ""):
        if os.path.basename(p).startswith(prefix):
            try:
                os.remove(p)
            except OSError:
                pass
    _CACHE.clear()
    return gone
