"""The folder of a model for 3D printing (task 0935): the last good set of files is there until a new one is whole. No Blender.

Pieces, plates and sheet belong together: a set is made in a folder of its own beside the last one (``fresh``), read back
there, and changes places with it by two renames (``put``). So whenever the work stops – Esc, a full disk, a power cut – the
folder holds the old set or the new one, never some of each.

* ``target`` – which folder a project's set goes to: its own set there is replaced; a folder with another project's model, or
  with files of somebody else, is left alone and the next free "… (2)" is taken.
* ``put`` – a folder that cannot be moved (Windows: a file of it is open in the slicer) stays, and so does the old set beside a
  new one with files that failed their check: the new one gets a folder of its own, and the words say so.
* What the user put into the folder himself (his slicer's projects) moves over to the new set.
* ``recover`` – after a power cut between the two renames, or while the old set was cleared away.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
import uuid

from .picture_file import when_free

LIST = "print.json"
_NEW = re.compile(r"^~print-[0-9a-f]{8}$")
STALE = 24 * 3600.0                                            # a set in the making this old: its app is long gone


def read(folder: str) -> dict | None:
    """The listing of the set in ``folder``; None = there is none (it is written last: with it the set is whole)."""
    try:
        with open(os.path.join(folder, LIST), encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return None
    return got if isinstance(got, dict) and isinstance(got.get("files"), list) else None


def _empty(folder: str) -> bool:
    try:
        return not os.listdir(folder)
    except OSError:
        return False


def _numbered(out: str):
    yield out
    n = 2
    while True:
        yield f"{out} ({n})"
        n += 1


def _free(out: str) -> str:
    return next(p for p in _numbered(out) if not os.path.lexists(p))


def _aside(out: str) -> str:
    """The old set's name for the moment of the change: found again from the folder's own, and no longer than it."""
    root, name = os.path.split(os.path.abspath(out))
    return os.path.join(root, "~old-" + hashlib.sha1(name.lower().encode("utf-8", "replace")).hexdigest()[:8])


def _asides(out: str) -> list:
    root, name = os.path.split(_aside(out))
    try:
        return [os.path.join(root, n) for n in sorted(os.listdir(root)) if re.fullmatch(re.escape(name) + r"( \(\d+\))?", n)]
    except OSError:
        return []


def target(out: str, mine=()) -> tuple:
    """(the folder the set goes to, the listing of the set it replaces or None). ``mine`` = this project's marks; a set
    without one (made before 0935, or by a project never saved) counts as this project's."""
    for p in _numbered(out):
        if not os.path.lexists(p):
            got = next((g for g in map(read, _asides(p)) if g is not None), None)    # a power cut: ``recover`` brings it back
            if got is None:
                return p, None
        elif _empty(p):
            return p, None
        else:
            got = read(p)
        if got is not None and (not got.get("project") or not mine or got["project"] in mine):
            return p, got


def fresh(out: str) -> str:
    """An empty folder beside ``out`` for a set in the making; what a stopped app left half done goes (a whole set never)."""
    root = os.path.dirname(os.path.abspath(out))
    os.makedirs(root, exist_ok=True)
    for n in os.listdir(root):
        p = os.path.join(root, n)
        try:
            if _NEW.match(n) and read(p) is None and time.time() - max(os.path.getmtime(p), os.path.getmtime(os.path.join(p, "STL"))) > STALE:
                drop(p)
        except OSError:
            pass
    new = os.path.join(root, f"~print-{uuid.uuid4().hex[:8]}")  # (shorter than the set's own name: no path gets too long here)
    os.makedirs(os.path.join(new, "STL"))
    return new


def drop(new: str) -> None:
    """A set in the making is given up."""
    if not _NEW.match(os.path.basename(new)):
        raise ValueError(f"not a set in the making: {new}")
    for _i in range(10):                                       # (Windows: the stopped program's files, for a moment)
        shutil.rmtree(new, ignore_errors=True)
        if not os.path.exists(new):
            return
        time.sleep(0.1)


def settle(folder: str) -> None:
    """Everything of the set really on the disk before it takes the old one's place."""
    for root, _dirs, names in os.walk(folder):
        for n in names:
            with open(os.path.join(root, n), "rb+") as fh:
                try:
                    os.fsync(fh.fileno())
                except OSError:                                # a share that knows no flush
                    pass


def put(new: str, out: str, mine=(), sound: bool = True) -> tuple:
    """The whole set ``new`` goes to its place: (its folder, one line that says which set is where). ``sound``: every file
    passed its check. Raises OSError / ValueError with the old set as it was."""
    got = read(new)
    if got is None:
        raise ValueError("the new set has no list of its files")
    lost = [f for f in got["files"] if not _size(os.path.join(new, f))]
    if lost:
        raise ValueError(f"{lost[0]} is not there")
    for p in _numbered(out):
        recover(p)
        if not os.path.lexists(p):
            break
    to, last = target(out, mine)
    if last is None:
        try:
            if os.path.isdir(to):
                os.rmdir(to)
            when_free(os.rename, new, to)
            return to, f"It is in the folder “{os.path.basename(to)}”"
        except OSError:
            return _beside(new, out), "It is in a folder of its own"
    if not sound:
        to = _beside(new, out)
        return to, f"The last one stays as it was, because files of the new one did not pass the check. The new one is in “{os.path.basename(to)}”"
    away = _free(_aside(to))
    try:
        when_free(os.rename, to, away)
    except OSError:
        to = _beside(new, out)
        return to, ("The last one stays as it was: its folder or a file in it is open in another program. The new one is in "
                    f"“{os.path.basename(to)}”")
    try:
        when_free(os.rename, new, to)
    except OSError:
        try:
            when_free(os.rename, away, to)
        except OSError:
            to = away
        name = os.path.basename(to)
        to = _beside(new, out)
        return to, f"The last one stays as it was in “{name}”. The new one is in “{os.path.basename(to)}”"
    clear(away, to)
    return to, f"It is in the folder “{os.path.basename(to)}”, in place of the last one"


def _size(path: str) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def _beside(new: str, out: str) -> str:
    """The new set gets the next free name; where even that is refused it stays where it was made, whole."""
    to = _free(out)
    try:
        when_free(os.rename, new, to)
        return to
    except OSError:
        return new


def _key(rel: str) -> str:
    return os.path.normpath(rel.replace("\\", "/")).replace("\\", "/").lower()      # (Windows: other capitals, the same file)


def clear(away: str, to: str) -> None:
    """The old set goes; a file that is not of it is the user's and moves over to the new one."""
    got = read(away)
    if got is None:
        return
    ours = {_key(str(f)) for f in got["files"]}
    for root, _dirs, names in os.walk(away, topdown=False):
        for n in names:
            full = os.path.join(root, n)
            rel = os.path.relpath(full, away)
            if _key(rel) == LIST:
                continue                                       # last: until then it says what is ours
            try:
                if _key(rel) in ours or n.lower().endswith(".3mf.part"):
                    os.remove(full)
                    continue
                dst = os.path.join(to, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                stem, ext = os.path.splitext(dst)
                k = 1
                while os.path.lexists(dst):
                    dst = f"{stem} (yours{'' if k == 1 else f' {k}'}){ext}"
                    k += 1
                os.rename(full, dst)
            except OSError:
                pass                                           # held: the next Make clears it
        if root != away:
            try:
                os.rmdir(root)
            except OSError:
                pass
    try:
        if set(os.listdir(away)) <= {LIST}:
            os.remove(os.path.join(away, LIST))
            os.rmdir(away)
    except OSError:
        pass


def recover(out: str) -> None:
    """What a stop in the middle of ``put`` left: the old set back in its place, or cleared away."""
    for away in _asides(out):
        if read(away) is None:                                 # cleared but for the folder itself, or not one of ours
            try:
                os.rmdir(away)
            except OSError:
                pass
            continue
        if os.path.lexists(out):
            if read(out) is not None:
                clear(away, out)
            continue
        try:
            when_free(os.rename, away, out)
        except OSError:
            pass


def plan_words(out: str, ratio: float, mine=()) -> tuple:
    """Before anything is made: (the folder's name, what happens to what is there)."""
    to, last = target(out, mine)
    name = os.path.basename(to)
    if last is None:
        if to == out:
            return name, "A new folder: nothing is replaced"
        return name, f"“{os.path.basename(out)}” holds something else and stays"
    try:
        there = os.path.getmtime(os.path.join(to, LIST))
        when = " of " + time.strftime("%d-%m-%Y %H:%M", time.localtime(there))
    except OSError:
        when = ""
    try:
        was = float(last.get("ratio"))
    except (TypeError, ValueError):
        was = ratio
    if abs(was - ratio) > 0.005 * ratio:
        return name, f"Another scale: replaces the 1 : {was:.4g}{when}. Another Name keeps both"
    return name, f"Replaces the one{when}, once the new one is whole"
