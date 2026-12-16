"""Study 0749 – the review folder (DESIGN.md section 8). No Blender.

``<project>_review/``: ``project.json``, one append-only ``<writer id>.frreview`` per writer (JSON lines), ``in/``
for files colleagues sent back, ``pictures/``. Nobody writes another writer's file. ``Store.lines()`` gives every
whole line of every file; ``fold(lines)`` orders them (the per-thing counter ``n``, then time, then writer).
"""
from __future__ import annotations

import datetime
import json
import os
import uuid

FORMAT = 1
EVENTS = ("run", "record", "record.set", "mark", "note", "links", "answer", "state")
NOTES_ONLY = ("note", "answer")            # what a file sent back by a colleague without the app may hold
MAX_TEXT = 2000                            # characters of any one text
MAX_IN_NOTES = 500                         # notes in one taken-in file
MAX_IN_BYTES = 2_000_000


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def folder_of(project_path: str) -> str:
    base = os.path.splitext(project_path)[0]
    return base + "_review"


def clean(text, limit: int = MAX_TEXT) -> str:
    """One line of plain text: control characters out, cut at ``limit``."""
    s = "".join(ch if ch >= " " and ch != "\x7f" else " " for ch in str(text))
    return " ".join(s.split())[:limit]


class Store:
    def __init__(self, folder: str, who: dict, project_id: str = ""):
        """``who`` = {"id": "w-…", "name": "…"}: the one writer this Store appends as."""
        self.folder, self.who = folder, dict(who)
        self.project_id = project_id
        self._seen = {}                    # thing id -> highest counter seen (for the next line's ``n``)

    # ------------------------------------------------------------------ the folder
    @property
    def my_file(self) -> str:
        return os.path.join(self.folder, f'{self.who["id"]}.frreview')

    def exists(self) -> bool:
        return os.path.isfile(os.path.join(self.folder, "project.json"))

    def make(self) -> dict:
        os.makedirs(os.path.join(self.folder, "in"), exist_ok=True)
        os.makedirs(os.path.join(self.folder, "pictures"), exist_ok=True)
        p = os.path.join(self.folder, "project.json")
        if not os.path.isfile(p):
            self.project_id = self.project_id or uuid.uuid4().hex[:16]
            tmp = p + ".part"            # version 3 (tester A8b): written whole, then renamed – never half a file
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"review": FORMAT, "project": self.project_id, "owner": self.who, "made": now()}, fh)
            if os.path.isfile(p):
                os.remove(tmp)
            else:
                os.replace(tmp, p)
        return self.head()

    def head(self) -> dict:
        """The folder's own file. A file that cannot be read (half written, not JSON, not there) gives
        ``{"broken": True}``: the lists still open, and NOBODY counts as the project's owner until it can be read
        (the safe side: only a note's own writer may then close it)."""
        try:
            with open(os.path.join(self.folder, "project.json"), encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            return {"broken": True, "says": "The review folder's own file could not be read – nobody counts as "
                                            "the project's owner until it can"}
        if not isinstance(d, dict):
            return {"broken": True, "says": "The review folder's own file could not be read – nobody counts as "
                                            "the project's owner until it can"}
        self.project_id = d.get("project", "")
        return d

    def owner(self) -> dict:
        o = self.head().get("owner", {})
        return o if isinstance(o, dict) else {}

    # ------------------------------------------------------------------ writing: my own file, appended
    def append(self, event: str, about: str, body: dict) -> dict:
        """One line about the thing ``about`` (a run / record / note id). Returns the line as written."""
        assert event in EVENTS, event
        if not self.exists():
            self.make()
        n = self._seen.get(about, 0) + 1
        line = {"e": event, "id": about, "n": n, "t": now(), "w": self.who["id"], "by": self.who["name"]}
        line.update(body)
        data = json.dumps(line, ensure_ascii=False, separators=(",", ":"))
        assert "\n" not in data
        with open(self.my_file, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(data + "\n")
        self._seen[about] = n
        return line

    # ------------------------------------------------------------------ reading: every file, whole lines only
    def files(self) -> list[str]:
        out = []
        if not os.path.isdir(self.folder):
            return out
        for name in sorted(os.listdir(self.folder)):
            if name.endswith(".frreview"):
                out.append(os.path.join(self.folder, name))
        ind = os.path.join(self.folder, "in")
        if os.path.isdir(ind):
            out += [os.path.join(ind, n) for n in sorted(os.listdir(ind)) if n.endswith(".frnotes")]
        return out

    def lines(self) -> list[dict]:
        out = []
        for path in self.files():
            only = NOTES_ONLY if path.endswith(".frnotes") else EVENTS
            out += read_lines(path, only)
        for ln in out:
            if ln["n"] > self._seen.get(ln["id"], 0):
                self._seen[ln["id"]] = ln["n"]
        return fold(out)


def read_lines(path: str, only=EVENTS) -> list[dict]:
    """The whole, well-formed lines of one file; a half-written last line and anything unknown is left out."""
    out = []
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        return out
    end = raw.rfind(b"\n")
    for i, row in enumerate(raw[:end + 1].split(b"\n")):
        if not row.strip():
            continue
        try:
            d = json.loads(row.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        if (not isinstance(d, dict) or d.get("e") not in only or not isinstance(d.get("id"), str)
                or not isinstance(d.get("n"), int) or not isinstance(d.get("w"), str)):
            continue
        d["_file"], d["_row"] = os.path.basename(path), i
        out.append(d)
    return out


def fold(lines: list[dict]) -> list[dict]:
    """Every line in the order it counts: per thing by its counter, then time, then writer, then row."""
    return sorted(lines, key=lambda d: (d.get("n", 0), str(d.get("t", "")), d.get("w", ""), d.get("_row", 0)))


def by_id(lines: list[dict]) -> dict:
    out = {}
    for d in lines:
        out.setdefault(d["id"], []).append(d)
    return out
