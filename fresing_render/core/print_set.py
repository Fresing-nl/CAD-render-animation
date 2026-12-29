"""The folder of a model for 3D printing (task 0935): the last good set of files is there until a new one is whole. No Blender.

Pieces, plates and sheet belong together: a set is made in a folder of its own beside the last one (``fresh``), read back
there, and changes places with it by two renames (``put``). So whenever the work stops – Esc, a full disk, a power cut – the
folder holds the old set or the new one, never some of each.

* ``target`` – which folder a project's set goes to: its own set there is replaced; a folder with another project's model, or
  with files of somebody else, is left alone and the next free "… (2)" is taken.
* ``put`` – a folder that cannot be moved (Windows: a file of it is open in the slicer) stays, and so does the old set beside a
  new one with files that failed their check: the new one gets a folder of its own, and the words say so.
* Only what the app wrote goes (task 0965): a set is ours by ``MARK`` in its list, never by having a list; a file is ours when it
  still is, byte for byte, what the list says (``sums``). Everything else in the folder – the user's slicer project, also one
  saved over a plate of ours – moves over to the new set.
* A set in the making has a journal (``MAKING``: every name before it is written). While it is there the set is not whole, and
  giving the set up takes only the names in it.
* ``mend`` – after a power cut between the two renames, or while the old set was cleared away: before a Make begins.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import re
import shutil
import time
import uuid

from .picture_file import _NO_FLUSH, when_free

LIST = "print.json"
MARK = "Fresing Render: files of a model for 3D printing"        # in the list of every set the app wrote (0965 and newer)
MAKING = "~making.txt"
_NEW = re.compile(r"^~print-[0-9a-f]{8}$")
STALE = 24 * 3600.0                                            # a set in the making this old: its app is long gone


def read(folder: str) -> dict | None:
    """The listing of the app's own set in ``folder``; None = there is none, it is still being written, or the list is
    somebody else's (also a set from before task 0965: it cannot say which files are the app's, so it stays)."""
    try:
        with open(os.path.join(folder, LIST), encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError, RecursionError):
        return None
    if (not isinstance(got, dict) or got.get("mark") != MARK or not isinstance(got.get("files"), list)
            or not isinstance(got.get("sums"), dict) or os.path.lexists(os.path.join(folder, MAKING))):
        return None
    return got if all(isinstance(f, str) and _inside(f) for f in got["files"]) else None


def _inside(rel: str) -> bool:
    """A name in the folder itself or below it, on any system."""
    return bool(rel) and not re.search(r"^[/\\]|:|(^|[/\\])\.\.([/\\]|$)", rel)


def _sum(path: str) -> list:
    """[size, checksum] of a file."""
    with open(path, "rb") as fh:
        return [os.fstat(fh.fileno()).st_size, hashlib.file_digest(fh, "sha256").hexdigest()]


def _whole(folder: str) -> dict | None:
    """The listing, when every file it names is there with its size."""
    got = read(folder)
    if got is None:
        return None
    for f in got["files"]:
        want = got["sums"].get(f)
        if not want or _size(os.path.join(folder, f)) != want[0]:
            return None
    return got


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


def fresh(out: str, mine=()) -> str:
    """An empty folder beside ``out`` for a set in the making. First a stopped change is put right (``mend``), and what a stopped
    app left half done goes (a whole set never)."""
    root = os.path.dirname(os.path.abspath(out))
    os.makedirs(root, exist_ok=True)
    mend(out, mine)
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


def note(folder: str, rel: str) -> None:
    """``rel`` is going to be written by the app into the set in the making."""
    with open(os.path.join(folder, MAKING), "a", encoding="utf-8") as fh:
        fh.write(rel.replace(os.sep, "/") + "\n")


def _gone(fn, path: str) -> None:
    try:
        fn(path)
    except OSError:
        pass


def drop(new: str) -> None:
    """A set in the making is given up: what the app wrote goes, and the folder when nothing else is in it."""
    if not _NEW.match(os.path.basename(new)):
        raise ValueError(f"not a set in the making: {new}")
    making, got = os.path.join(new, MAKING), read(new)         # (a whole set has no journal, but its list)
    try:                                                       # (LIST is in the journal too, once it is begun)
        with open(making, encoding="utf-8", errors="replace") as fh:
            names = [n for n in fh.read().split("\n") if _inside(n)]
    except OSError:
        names = [*got["files"], LIST] if got else []
    ours = [os.path.join(new, n) for f in names for n in (f, f + ".part")]
    for _i in range(10):                                       # (Windows: the stopped program's files, for a moment)
        for p in ours:
            _gone(os.remove, p)
        left = any(map(os.path.lexists, ours))
        if not left:
            _gone(os.remove, making)                           # last: until then it says what is ours
        _gone(os.rmdir, os.path.join(new, "STL"))
        _gone(os.rmdir, new)
        if not left:
            return
        time.sleep(0.1)


def settle(folder: str) -> None:
    """Everything of the set really on the disk before it takes the old one's place. OSError: it is not (a full disk is
    sometimes only said here), so there is no new set."""
    for root, _dirs, names in os.walk(folder):
        for n in names:
            with open(os.path.join(root, n), "rb+") as fh:
                try:
                    os.fsync(fh.fileno())
                except OSError as e:
                    if e.errno not in _NO_FLUSH:               # (a share that knows no flush)
                        raise


def seal(folder: str, listing: dict) -> dict:
    """All files of the set are written: its list with the app's mark and every file's checksum, all of it on the disk. From
    here on the set is whole."""
    listing = {**listing, "mark": MARK, "sums": {f: _sum(os.path.join(folder, f)) for f in listing["files"]}}
    note(folder, LIST)
    with open(os.path.join(folder, LIST), "w", encoding="utf-8") as fh:
        json.dump(listing, fh, indent=1, default=float)
    settle(folder)
    when_free(os.remove, os.path.join(folder, MAKING))
    return listing


def put(new: str, out: str, mine=(), sound: bool = True) -> tuple:
    """The whole set ``new`` goes to its place: (its folder, one line that says which set is where). ``sound``: every file
    passed its check. Raises OSError / ValueError with the old set as it was."""
    got = read(new)
    if got is None:
        raise ValueError("the new set has no list of its files")
    lost = [f for f in got["files"] if not _size(os.path.join(new, f))]
    if lost:
        raise ValueError(f"{lost[0]} is not there")
    mend(out, mine)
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
        last, to = to, _beside(new, out)
        if last == away and to == out:         # held for a moment only: it has the old one's place after all
            clear(away, to)
            return to, f"It is in the folder “{os.path.basename(to)}”, in place of the last one"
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


def _real_dir(path: str) -> bool:
    return os.path.isdir(path) and not os.path.islink(path) and not os.path.isjunction(path)


def clear(away: str, to: str) -> None:
    """The old set goes, file by file and only what the app wrote; the rest is the user's and moves over to the new one."""
    got = read(away)
    if got is None:
        return
    held = {os.path.normcase(os.path.join(away, LIST))}          # the list goes last: until then it says what is ours
    for f in got["files"]:
        full = os.path.normpath(os.path.join(away, f))
        try:
            if os.path.lexists(full) and not os.path.islink(full) and _sum(full) == got["sums"].get(f):
                os.remove(full)
        except OSError:                                        # held (open elsewhere): ours or not, the next Make looks again
            held.add(os.path.normcase(full))
    _carry(away, to, held)
    try:
        if set(os.listdir(away)) <= {LIST}:
            os.remove(os.path.join(away, LIST))
            os.rmdir(away)
    except OSError:
        pass


def _carry(src: str, dst: str, held: set) -> None:
    """The user's ``src`` goes to ``dst``: a folder into the folder of that name, anything else beside what is there."""
    if os.path.normcase(src) in held:
        return
    try:
        if _real_dir(src) and _real_dir(dst):
            for n in sorted(os.listdir(src)):
                _carry(os.path.join(src, n), os.path.join(dst, n), held)
            if not os.listdir(src):
                os.rmdir(src)
            return
        stem, ext = (dst, "") if _real_dir(src) else os.path.splitext(dst)
        k = 1
        while os.path.lexists(dst):
            dst = f"{stem} (yours{'' if k == 1 else f' {k}'}){ext}"
            k += 1
        os.rename(src, dst)
    except OSError:
        pass                                                   # held: the next Make moves it


def _same_project(a: dict, b: dict, mine) -> bool:
    a, b = a.get("project"), b.get("project")
    return not a or not b or a == b or (a in mine and b in mine)


def recover(out: str, mine=()) -> None:
    """What a stop in the middle of ``put`` left: the old set back in its place, or cleared away when the new one is whole."""
    def order(p):                                              # the last whole set first, before the rest of an older one
        try:
            return _whole(p) is None, -os.path.getmtime(os.path.join(p, LIST))
        except OSError:
            return True, 0.0
    for away in sorted(_asides(out), key=order):
        try:
            os.rmdir(away)                                     # cleared but for the folder itself
            continue
        except OSError:
            pass
        old, new = read(away), _whole(out)
        if old and new and _same_project(old, new, mine):
            clear(away, out)
            continue
        try:                                                   # nothing whole took its place: where the user sees it
            when_free(os.rename, away, _free(out))
        except OSError:
            pass


def mend(out: str, mine=()) -> None:
    """``recover`` for ``out`` and its numbered brothers."""
    root = os.path.dirname(os.path.abspath(out))
    try:
        if not any(n.startswith("~old-") for n in os.listdir(root)):
            return
    except OSError:
        return
    for p in itertools.islice(_numbered(out), 99):
        recover(p, mine)


def kept_words(out: str, mine=()) -> str:
    """After a Make that was stopped or failed: where the last set is; "" = there is none."""
    to, last = target(out, mine)
    if last is None:
        return ""
    if os.path.lexists(to):
        return "The last one is as it was"
    at = next(p for p in _asides(to) if read(p) is not None)    # its folder is held: the next Make tries again
    return f"The last one is whole, for now in the folder “{os.path.basename(at)}”: close the programs that use it, then Make again"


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
