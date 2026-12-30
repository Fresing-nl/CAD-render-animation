"""The review folder beside a project (task 0776, review RV0; study 0749 DESIGN section 8, v2 / v3). No Blender.

``<project name>_review/`` next to ``<project name>.blend`` – never inside the ``.blend``::

    project.json            {"review": 1, "project": "<id>", "owner": {"id", "name"}, "made": <time>} – written whole
    w-5b21c0de12ab.frreview one file per writer: JSON lines, only ever appended to, only by that writer
    in/…frnotes             files colleagues sent back (taken in by RV5: written again from checked values)
    pictures/               the notes' small stills (RV4)

* **One writer per file, append only.** Nobody writes another's file; one line = one write of the whole line, so two
  writers on a shared folder never overwrite each other. A writer file counts only when its name is EXACTLY the form
  the app writes (``WRITER_FILE``) – a "conflicted copy", a capital, a look-alike letter is left out and listed – and a
  line counts only when its writer (``w``) is the file's own.
* **Whole lines only.** A half-written last line waits for the next read; a line that is not JSON, of a newer version,
  too long or missing its keys is **left out and counted** ("1 line of a newer version left out") – never the list.
* **The fold:** ``fold(lines)`` orders lines by their counter ``n`` (1 + the highest the writer had seen for that id),
  then time, then writer, then place in its file; ``by_id`` groups them.
* **Lines:** ``{"e": event, "id": <run / record / note id>, "n", "t", "w", "by", "v", …}``; the record of a change
  (DESIGN §3 v3) is built and checked by ``run_body`` / ``record_body`` / ``set_body``: a value that is not plain
  (NaN, infinity, a text where a number belongs) is refused in words and nothing is written.
* **Whose folder it is (task 0835h):** ``project.json`` also keeps the project file's size and time at the moment the
  folder was made for it (``"file"``) – until the project is saved again its own stamp is not in the file yet, and this
  is how it is known again (``same_file``). Save As copies the folder along under a new id (``copy_to``).
* ``project.json`` that cannot be read: the lists still open (``head`` says ``broken``) and NOBODY counts as the
  project's owner until it can.
"""

from __future__ import annotations

import datetime
import json
import math
import os
import re
import shutil
import unicodedata
import uuid

FORMAT = 1
EVENTS = ("run", "record", "record.set", "mark", "note", "links", "answer", "state", "check")
NOTES_ONLY = ("note", "answer")            # what a file sent back by a colleague without the app may hold
SUFFIX = ".frreview"
NOTES_SUFFIX = ".frnotes"
WRITER_RE = re.compile(r"w-[0-9a-f]{8,16}")
WRITER_FILE = re.compile(r"w-[0-9a-f]{8,16}\.frreview")
TAKEN_IN = re.compile(r"x-[0-9a-f]{8,16}")
MAX_TEXT = 2000                            # characters of any one text
MAX_LINE = 262_144                         # bytes of one line (a longer one is left out)
BIG = 2 ** 53                              # the largest whole number a line keeps (a counter, a count)
MAX_FILE = 64_000_000                      # bytes of one file read (a bigger one is left out whole)
OPS = ("set", "make", "remove")
SORTS = ("setting", "pose", "bookkeeping", "derived")
STATES = ("proposed", "applied", "changed", "taken_back", "skipped", "choose", "stands")
UNITS = ("deg", "mm", "m", "s", "%", "")
HELPERS = ("rules", "lesson", "model:", "mcp:", "note:", "app:")      # "app:" = a function of the app (0754)
LEVELS = ("stop_at_doubt", "each_step")
MAX_UIDS = 5


class Refused(ValueError):
    """A value or line that is not written – the message says why, in plain words."""


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def new_project_id() -> str:
    return uuid.uuid4().hex[:16]


def new_writer() -> dict:
    return {"id": new_id("w"), "name": ""}


def _place_new(tmp: str, dst: str) -> None:
    """Put the whole file ``tmp`` at ``dst`` only when nothing is there yet (two writers making the folder at once:
    the first that lands counts, the other keeps it – never a rename over it)."""
    try:
        os.link(tmp, dst)                          # fails when dst exists: never overwrites
        return
    except FileExistsError:
        return
    except (OSError, NotImplementedError, AttributeError):
        pass                                       # a disk without hard links: open "x" (fails when it exists)
    try:
        with open(tmp, "rb") as src, open(dst, "xb") as out:
            out.write(src.read())
    except FileExistsError:
        return


def _ends_half(path: str) -> bool:
    """True when the file's last byte is not a line end (a half line)."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            if fh.tell() == 0:
                return False
            fh.seek(-1, os.SEEK_END)
            return fh.read(1) != b"\n"
    except OSError:
        return False


def folder_of(project_path: str) -> str:
    """``C:/work/crane.blend`` -> ``C:/work/crane_review``."""
    base = os.path.splitext(project_path)[0]
    return base + "_review"


def fingerprint(project_path: str) -> dict | None:
    """The project file as it lies on the disk now: its size and time (None: not there)."""
    try:
        st = os.stat(project_path)
    except OSError:
        return None
    return {"size": st.st_size, "time": round(st.st_mtime, 3)}


def same_file(noted, project_path: str) -> bool:
    """The project file is still the one the folder was made for: same size, same time (2 s: some disks and copies
    round it)."""
    f = fingerprint(project_path)
    if f is None or not isinstance(noted, dict):
        return False
    size, t = noted.get("size"), noted.get("time")
    return size == f["size"] and isinstance(t, (int, float)) and not isinstance(t, bool) and abs(t - f["time"]) <= 2.0


def _is_link(path: str) -> bool:
    return os.path.islink(path) or getattr(os.path, "isjunction", lambda _p: False)(path)


def same_place(a: str, b: str) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _copy_files(src: str, dst: str, skip=()) -> None:
    """Every normal file and folder of ``src`` (links are never followed, half files of a writer never taken)."""
    os.makedirs(dst)
    for name in sorted(os.listdir(src)):
        a, b = os.path.join(src, name), os.path.join(dst, name)
        if name in skip or name.endswith(".part") or _is_link(a):
            continue
        if os.path.isdir(a):
            _copy_files(a, b)
        elif os.path.isfile(a):
            shutil.copyfile(a, b)


def copy_to(src: str, dst: str, who: dict, project: str, file=None, came_from: str = "") -> None:
    """The review folder ``src`` copied whole to ``dst`` as the notes of ANOTHER project (id ``project``, its owner
    ``who``); ``src`` stays as it is. Made beside ``dst`` under a passing name and renamed when it is whole: never half
    a folder. Refused in words when it cannot be made; nothing is written over. ``came_from``: the id the project file
    on the disk still carries (kept as "from" until its next save: ``settled``)."""
    if _is_link(src) or not os.path.isdir(src):
        raise Refused("the review folder is not there or is a link to another place")
    if os.path.lexists(dst):
        try:
            if _is_link(dst):
                raise OSError
            os.rmdir(dst)                            # an empty folder of that name is no obstacle; anything else is
        except OSError:
            raise Refused(f"\"{os.path.basename(dst)}\" is there already") from None
    tmp = f"{dst}.{uuid.uuid4().hex[:8]}.part"
    try:
        _copy_files(src, tmp, skip=("project.json",))
        st = Store(tmp, who)
        with open(st.head_file, "w", encoding="utf-8") as fh:
            json.dump(dict(st._head(project, file), **({"from": came_from} if came_from else {})), fh)
        os.rename(tmp, dst)
    except OSError as exc:
        raise Refused(f"the review folder could not be copied ({exc.strerror or exc})") from exc
    finally:
        if os.path.lexists(tmp):
            shutil.rmtree(tmp, ignore_errors=True)


def find_beside(folder: str, project: str) -> str:
    """The review folder of project ``project`` lying next to ``folder`` under another name ('' = none): the newest."""
    up = os.path.dirname(folder)
    found = []
    try:
        names = os.listdir(up)
    except OSError:
        return ""
    for name in names:
        p = os.path.join(up, name)
        if not name.endswith("_review") or os.path.normcase(p) == os.path.normcase(folder) or _is_link(p):
            continue
        head = os.path.join(p, "project.json")
        try:
            with open(head, encoding="utf-8") as fh:
                d = json.load(fh)
            if isinstance(d, dict) and d.get("project") == project:
                found.append((os.path.getmtime(p), p))
        except (OSError, ValueError, RecursionError):
            continue
    return max(found)[1] if found else ""


def put_aside(folder: str) -> str:
    """The folder renamed out of the way – "crane_review" -> "crane (old)_review", never over another. Returns the new
    path; refused in words (a program holds a file of it open, a read-only place)."""
    base = folder[:-len("_review")] if folder.endswith("_review") else folder
    n = 1
    while True:
        to = f"{base} (old{'' if n == 1 else f' {n}'})_review"
        if not os.path.lexists(to):
            break
        n += 1
    try:
        os.rename(folder, to)
    except OSError as exc:
        raise Refused(f"\"{os.path.basename(folder)}\" could not be renamed ({exc.strerror or exc})") from exc
    return to


def clean(text, limit: int = MAX_TEXT) -> str:
    """One line of plain text: control characters out, spaces folded, cut at ``limit``."""
    s = "".join(ch if ch >= " " and ch != "\x7f" and unicodedata.category(ch) not in ("Cc", "Cf", "Cs") else " "
                for ch in str(text))
    return " ".join(s.split())[:limit]


def is_writer_file(name: str) -> bool:
    """A writer file counts only under EXACTLY the name the app writes (ASCII, lower case, no extra characters): a
    look-alike (a capital, a full-width digit, a space, a "conflicted copy") never counts as anyone's."""
    return bool(WRITER_FILE.fullmatch(name)) and name == unicodedata.normalize("NFC", name).lower()


def is_writer(who) -> bool:
    return isinstance(who, dict) and isinstance(who.get("id"), str) and bool(WRITER_RE.fullmatch(who["id"]))


# ------------------------------------------------------------------------------------------- plain values

def plain(v, what: str = "the value", depth: int = 0):
    """``v`` as plain JSON a line may hold – a finite number, a text, True / False, None, or a short list or dict of
    those. Anything else is refused in words (NaN, infinity, an object, a list nested too deep)."""
    if depth > 4:
        raise Refused(f"{what} is nested too deep to keep")
    if v is None or isinstance(v, bool):
        return v
    if isinstance(v, int):
        if abs(v) > BIG:
            raise Refused(f"{what} is too large a number to keep – nothing was written")
        return v
    if isinstance(v, float):
        if not math.isfinite(v):
            raise Refused(f"{what} is not a number ({v}) – nothing was written")
        return v
    if isinstance(v, str):
        return clean(v)
    if isinstance(v, (list, tuple)):
        if len(v) > 64:
            raise Refused(f"{what} has too many items to keep")
        return [plain(x, what, depth + 1) for x in v]
    if isinstance(v, dict):
        if len(v) > 64:
            raise Refused(f"{what} has too many items to keep")
        out = {}
        for k, x in v.items():
            ck = clean(k, 64)
            if ck in out:
                raise Refused(f"{what} names {ck!r} twice (two keys that differ only by spaces or hidden characters) "
                              "– nothing was written")
            out[ck] = plain(x, what, depth + 1)
        return out
    raise Refused(f"{what} is not a plain value ({type(v).__name__}) – nothing was written")


def _items(v) -> list:
    """A list argument; one text is one item (never its letters)."""
    if v is None:
        return []
    if isinstance(v, str):
        return [v]
    if isinstance(v, (list, tuple)):
        return list(v)
    raise Refused(f"a list was expected, not {type(v).__name__} – nothing was written")


def number(v, what: str = "the value") -> float:
    """A value that must be a number: refused in words when it is a text, True / False, NaN or infinity."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise Refused(f"{what} must be a number, not {v!r} – nothing was written")
    if not math.isfinite(v):
        raise Refused(f"{what} is not a number ({v}) – nothing was written")
    return float(v)


# ------------------------------------------------------------------------------------------- the record (§3 v3)

def run_body(ask: str, helper: str, level: str = "stop_at_doubt") -> dict:
    """A run: one request (the user's words, once) and everything it proposed."""
    if not any(helper == h or (h.endswith(":") and helper.startswith(h)) for h in HELPERS):
        raise Refused(f"no helper {helper!r}")
    if level not in LEVELS:
        raise Refused(f"no level of care {level!r}")
    return {"ask": clean(ask), "helper": clean(helper, 200), "level": level}


def record_body(run: str, step: int, title: str, thing: dict, op: str = "set", field: str = "", *,
                system: str = "", function: str = "", unit: str = "", axis: str = "", sort: str = "setting",
                proposed=None, before=None, why: str = "", parts: dict | None = None, needs=(), checks=(),
                state: str = "proposed", how: dict | None = None, spec: dict | None = None,
                candidates=()) -> dict:
    """The body of a ``record`` line: one value of one thing (``set``), or one thing made / removed. Values are in the
    app's own units; ``proposed`` is never rewritten (a later write is a ``record.set`` line). Refused in words – and
    nothing written – when anything is not plain or not known."""
    from . import review_things as RT
    if op not in OPS:
        raise Refused(f"no kind of change {op!r}")
    if not RT.is_link(thing):
        raise Refused("the thing it changes is not a link the app can read")
    if op == "set" and not field:
        raise Refused("a change of a value names its field")
    if sort not in SORTS:
        raise Refused(f"no sort of value {sort!r}")
    if state not in STATES:
        raise Refused(f"no state {state!r}")
    if unit not in UNITS:
        raise Refused(f"no unit {unit!r}")
    if not isinstance(step, int) or isinstance(step, bool) or step < 0:
        raise Refused("the step is a whole number")
    body = {"run": clean(run, 64), "step": step, "title": clean(title, 300), "system": clean(system, 64),
            "function": clean(function, 128), "op": op, "thing": plain(thing, "the thing"), "field": clean(field, 64),
            "unit": unit, "axis": clean(axis, 200), "sort": sort, "why": clean(why), "state": state,
            "proposed": plain(proposed, "the proposed value"), "before": plain(before, "the value before"),
            "needs": [clean(x, 64) for x in _items(needs)], "checks": plain(_items(checks), "the checks")}
    p = parts or {}
    if not isinstance(p, dict):
        raise Refused("the parts are not plain – nothing was written")
    uids = [clean(u, 512) for u in _items(p.get("uids"))][:MAX_UIDS]
    n = p.get("n", len(uids))
    if isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n) or n < 0 or n != int(n) \
            or n > BIG:
        raise Refused(f"the number of parts must be a whole number, not {n!r} – nothing was written")
    body["parts"] = {"n": int(n), "uids": uids}
    if how:
        body["how"] = plain(how, "how it is made")
    if spec:
        body["spec"] = plain(spec, "its description")
    if candidates:
        body["candidates"] = plain(_items(candidates), "the candidates")
    return body


def set_body(written, written_by: str, state: str, also=(), tried=None) -> dict:
    """The body of a ``record.set`` line: a later write of a record (the value READ BACK from the project)."""
    if state not in STATES:
        raise Refused(f"no state {state!r}")
    body = {"written": plain(written, "the written value"), "written_by": clean(written_by, 200), "state": state}
    if also:
        body["also"] = plain(list(also), "the side changes")
    if tried is not None:
        body["tried"] = plain(tried, "the tried value")
    return body


# ------------------------------------------------------------------------------------------- reading

class Read:
    """What a read gave: the lines that count (folded) and what was left out (file, row, why)."""

    def __init__(self, lines: list, left_out: list):
        self.lines, self.left_out = lines, left_out

    def says(self) -> str:
        """One line for the list ('' = nothing was left out): "2 lines left out (1 of a newer version …)"."""
        if not self.left_out:
            return ""
        whys: dict = {}
        for _f, _r, why in self.left_out:
            whys[why] = whys.get(why, 0) + 1
        n = len(self.left_out)
        head = f"{n} line{'s' if n != 1 else ''} left out"
        return head + " (" + ", ".join(f"{k}: {v}" for k, v in sorted(whys.items())) + ")"


def read_lines(path: str, only=EVENTS, writer: str | None = None, left_out: list | None = None) -> list[dict]:
    """The whole, well-formed lines of one file; a half-written last line waits (not counted), anything else that
    cannot be used is left out and counted in ``left_out``. ``writer``: the file's own writer id – a line naming
    another writer is left out (one writer's file never speaks for another)."""
    out: list = []
    lo = left_out if left_out is not None else []
    name = os.path.basename(path)
    try:
        if os.path.getsize(path) > MAX_FILE:
            lo.append((name, -1, "file too big"))
            return out
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        lo.append((name, -1, "file could not be read"))
        return out
    end = raw.rfind(b"\n")
    for i, row in enumerate(raw[:end + 1].split(b"\n")):
        if not row.strip():
            continue
        if len(row) > MAX_LINE:
            lo.append((name, i, "too long"))
            continue
        try:
            d = json.loads(row.decode("utf-8"), parse_constant=_no_constant)
            if b"\\u" in row:                       # half a character pair (\\ud800): no text a label can show
                json.dumps(d, ensure_ascii=False).encode("utf-8")
        except (ValueError, RecursionError):       # (UnicodeError is a ValueError; a line nested thousands deep)
            lo.append((name, i, "not readable"))
            continue
        if not isinstance(d, dict):
            lo.append((name, i, "not readable"))
            continue
        v = d.get("v", 1)
        if not isinstance(v, int) or isinstance(v, bool) or v > FORMAT:
            lo.append((name, i, "of a newer version"))
            continue
        if (d.get("e") not in only or not isinstance(d.get("id"), str) or not d["id"]
                or not isinstance(d.get("n"), int) or isinstance(d.get("n"), bool) or not 1 <= d["n"] <= BIG
                or not isinstance(d.get("w"), str) or not isinstance(d.get("t", ""), str)):
            lo.append((name, i, "of an unknown kind" if d.get("e") not in only else "missing what it is about"))
            continue
        if writer is not None and d["w"] != writer:
            lo.append((name, i, "written for another writer"))
            continue
        d["_file"], d["_row"] = name, i
        out.append(d)
    return out


def _no_constant(name):
    raise ValueError(f"{name} is not plain JSON")


def fold(lines: list[dict]) -> list[dict]:
    """Every line in the order it counts: by its counter, then time, then writer, then file and row."""
    return sorted(lines, key=lambda d: (d.get("n", 0), str(d.get("t", "")), d.get("w", ""), d.get("_file", ""),
                                        d.get("_row", 0)))


def by_id(lines: list[dict]) -> dict:
    out: dict = {}
    for d in lines:
        out.setdefault(d["id"], []).append(d)
    return out


# ------------------------------------------------------------------------------------------- the folder

class Store:
    """The review folder of one project, as ONE writer (``who`` = {"id": "w-…", "name": "…"}) sees it."""

    def __init__(self, folder: str, who: dict, project_id: str = ""):
        if not is_writer(who):
            raise Refused("a writer's id is 'w-' and 8 to 16 small hexadecimal digits")
        self.folder, self.who = folder, {"id": who["id"], "name": clean(who.get("name", ""), 200)}
        self.project_id = project_id
        self._seen: dict | None = None       # id -> highest counter seen (for the next line's ``n``)

    @property
    def my_file(self) -> str:
        return os.path.join(self.folder, self.who["id"] + SUFFIX)

    @property
    def head_file(self) -> str:
        return os.path.join(self.folder, "project.json")

    def exists(self) -> bool:
        return os.path.isfile(self.head_file)

    def problem(self) -> str:
        """Why nothing may be written here ('' = it may): the folder or a file in it is not a normal one."""
        for p, what in ((self.folder, "the review folder"), (self.my_file, "your review file")):
            if os.path.islink(p):
                return f"Not written: {what} is a link to another place"
        if os.path.exists(self.folder) and not os.path.isdir(self.folder):
            return "Not written: the review folder's name is taken by a file"
        if os.path.exists(self.my_file) and not os.path.isfile(self.my_file):
            return "Not written: your review file is not a normal file"
        return ""

    def make(self, file=None) -> dict:
        """The folder, its sub-folders and ``project.json`` (written whole, then renamed into place – never half a
        file; two writers making it at once: the one that lands counts, both read it back). ``file``: the project
        file's ``fingerprint`` now."""
        why = self.problem()
        if why:
            raise Refused(why)
        p = self.head_file
        for sub, what in ((os.path.join(self.folder, "in"), "\"in\""), (os.path.join(self.folder, "pictures"),
                                                                         "\"pictures\"")):
            if os.path.lexists(sub) and (os.path.islink(sub) or not os.path.isdir(sub)):
                raise Refused(f"Not written: {what} in the review folder is not a normal folder")
        if os.path.lexists(p) and (os.path.islink(p) or not os.path.isfile(p)):
            raise Refused("Not written: the review folder's own file \"project.json\" is not a normal file")
        try:
            os.makedirs(os.path.join(self.folder, "in"), exist_ok=True)
            os.makedirs(os.path.join(self.folder, "pictures"), exist_ok=True)
            if not os.path.isfile(p):
                pid = self.project_id or new_project_id()
                tmp = f"{p}.{self.who['id']}.part"
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(self._head(pid, file), fh)
                try:
                    _place_new(tmp, p)
                finally:
                    if os.path.lexists(tmp):
                        os.remove(tmp)
        except OSError as exc:
            raise Refused(f"Not written: the review folder could not be made ({exc.strerror or exc})") from exc
        return self.head()

    def _head(self, pid: str, file) -> dict:
        d = {"review": FORMAT, "project": pid, "owner": self.who, "made": now()}
        if file:
            d["file"] = file
        return d

    def note_file(self, file) -> None:
        """The user said that this folder is the open project's: its file's fingerprint goes into ``project.json``
        (written whole, renamed over the old one)."""
        h = self.head()
        if not h.get("broken") and file:
            self._write_head(dict(h, file=file))

    def settled(self) -> None:
        """The project file carries its own id now: what stood in for it ("file", "from") goes, so that another
        project's file under this name is never taken for this one."""
        h = self.head()
        if not h.get("broken") and ("file" in h or "from" in h):
            self._write_head({k: v for k, v in h.items() if k not in ("file", "from")})

    def _write_head(self, d: dict) -> None:
        if self.problem():
            return
        tmp = f"{self.head_file}.{self.who['id']}.part"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(d, fh)
            os.replace(tmp, self.head_file)
        except OSError:                              # (read-only: asked again when it is opened unsaved next time)
            if os.path.lexists(tmp):
                os.remove(tmp)

    def has_lines(self) -> bool:
        """Somebody's notes lie in the folder – writers' files, a colleague's – also when its own file is gone."""
        try:
            if any(is_writer_file(n) for n in os.listdir(self.folder)):
                return True
            return any(n.endswith(NOTES_SUFFIX) for n in os.listdir(os.path.join(self.folder, "in")))
        except OSError:
            return False

    def head(self) -> dict:
        """The folder's own file; ``{"broken": True, "says": …}`` when it cannot be read."""
        try:
            with open(self.head_file, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError, RecursionError):
            d = None
        if not isinstance(d, dict) or not isinstance(d.get("project"), str) or not d["project"].isascii():
            return {"broken": True, "says": "The review folder's own file could not be read – nobody counts as the "
                                            "project's owner until it can"}
        self.project_id = d["project"]
        return d

    def owner(self) -> dict:
        h = self.head()
        o = h.get("owner", {})
        return o if isinstance(o, dict) and is_writer(o) and not h.get("broken") else {}

    # -------------------------------------------------------------- writing: my own file, appended
    def append(self, event: str, about: str, body: dict) -> dict:
        """One line about ``about`` (a run / record / note id). Returns the line as written. ``body`` must be plain
        (``plain`` is applied; a refusal writes nothing)."""
        if event not in EVENTS:
            raise Refused(f"no kind of line {event!r}")
        if not isinstance(about, str) or not about or len(about) > 64:
            raise Refused("a line is about one id")
        body = plain(body, "the line")
        if not self.exists():
            self.make()
        why = self.problem()
        if why:
            raise Refused(why)
        if self._seen is None:
            self.read()
        n = self._seen.get(about, 0) + 1
        line = {"e": event, "id": about, "n": n, "t": now(), "w": self.who["id"], "by": self.who["name"], "v": FORMAT}
        for k, v in body.items():
            if k not in line:
                line[k] = v
        data = (json.dumps(line, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
        if len(data) > MAX_LINE:
            raise Refused("the line is too long to keep")
        if _ends_half(self.my_file):               # a line left half (the app stopped while writing it): end it, so
            data = b"\n" + data                    # this line stands whole on its own (the half one stays left out)
        fd = os.open(self.my_file, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o644)
        try:
            done = 0
            while done < len(data):               # one write for the whole line (a second only if the OS cut it)
                done += os.write(fd, data[done:])
        finally:
            os.close(fd)
        self._seen[about] = n
        return line

    # -------------------------------------------------------------- reading: every file, whole lines only
    def files(self) -> tuple[list, list]:
        """([(path, writer id or None, events)], [(name, why)]) – the files that count, and those left out."""
        out, left = [], []
        if not os.path.isdir(self.folder) or os.path.islink(self.folder):
            return out, left
        for name in sorted(os.listdir(self.folder)):
            p = os.path.join(self.folder, name)
            if not name.lower().endswith(SUFFIX):
                continue
            if not is_writer_file(name) or not os.path.isfile(p) or os.path.islink(p):
                left.append((name, "not a writer file of the app"))
                continue
            out.append((p, name[:-len(SUFFIX)], EVENTS))
        ind = os.path.join(self.folder, "in")
        if os.path.isdir(ind) and not os.path.islink(ind):
            for name in sorted(os.listdir(ind)):
                p = os.path.join(ind, name)
                if name.endswith(NOTES_SUFFIX) and os.path.isfile(p) and not os.path.islink(p):
                    out.append((p, None, NOTES_ONLY))
        return out, left

    def read(self) -> Read:
        files, left = self.files()
        lines, lo = [], []
        for path, writer, only in files:
            got = read_lines(path, only, writer, lo)
            if writer is None:                       # taken-in files: only their own "x-" writers
                keep = [d for d in got if TAKEN_IN.fullmatch(d["w"])]
                lo += [(os.path.basename(path), d["_row"], "written for another writer") for d in got if d not in keep]
                got = keep
            lines += got
        seen: dict = {}
        for ln in lines:
            if ln["n"] > seen.get(ln["id"], 0):
                seen[ln["id"]] = ln["n"]
        if self._seen is None:
            self._seen = {}
        for k, v in seen.items():
            if v > self._seen.get(k, 0):
                self._seen[k] = v
        return Read(fold(lines), lo + [(name, -1, why) for name, why in left])

    def lines(self) -> list[dict]:
        return self.read().lines
