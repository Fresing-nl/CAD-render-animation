"""Study 0743 – prototype of a project log (hours and notes per project). Plain Python, no Blender. NOT app code.

What it tries out (played time everywhere: every function takes ``now`` as epoch seconds):

* **Recorder** – one per app window. The user's own input (a mark, as 0181's ``presence``) extends an *edit span* of the
  open project; a gap over ``IDLE`` (2 min) or another project closes it. The time between two marks goes to the stage
  of the last used function, as 0181's ``Clock`` does. Every ``CHECKPOINT`` s the open span is written to
  ``open-<window>.json`` (replaced in one step), so a crash loses at most that much.
* **The store** – a folder in the app's settings folder (never beside a project): ``projects.json`` (the user's
  projects: key, name, the files known for it), one ``YYYY-MM.jsonl`` per month (closed spans, machine spans, typed
  hours, corrections, notes – append only, under a lock file), ``open-<window>.json`` per running window.
* **Project recognition** – a random key; the app would keep it in the project file (scene property, nothing else) and
  the log keeps the file's paths for it. Save as keeps the key (a version of the same job); a file with no key is
  matched by its path, then its name ("Pump skid v3 final" -> "pump skid"), and only then made a new project.
* **Reading** – spans of several windows that overlap in time are counted once: the span that started later wins
  while it lasts (the user moved to that window). Pieces are split at local midnight (``zoneinfo``).
* **Reports** – hours per project, kind, day and week; the owner's hours and the PC's hours per finished second of
  video, per still, per 3D page; "Copy for AI" (markdown) and CSV.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import secrets
import time
from collections import defaultdict
from zoneinfo import ZoneInfo

IDLE = 120.0                 # s without input: the user was away (as core/usage.py)
CHECKPOINT = 60.0            # s between writes of the open span
LOCK_STALE = 30.0            # a lock file older than this was left by a program that died
TZ = ZoneInfo("Europe/Amsterdam")
FORMAT = 1

STAGES = {                   # the app's six stages (core/usage.STAGES) ...
    "import": "Import & structure", "looks": "Looks", "rigging": "Motion & rigging",
    "scene": "Scene & surroundings", "animation": "Animation", "render": "Render & export",
}
KINDS = dict(STAGES, **{     # ... + the kinds only typed in (or told by the user)
    "cad": "CAD preparation", "meeting": "Meetings & calls", "waiting": "Waiting for a render",
    "changes": "Changes after feedback", "appfix": "Fixing the app", "other": "Other",
})
PC_WHAT = {"video": "Video", "still": "Still", "page": "3D page", "bake": "Bake", "clash": "Clash check",
           "test": "Time test"}


# ---------------------------------------------------------------------------------------------------------------------
# the store
# ---------------------------------------------------------------------------------------------------------------------

def month_of(t: float) -> str:
    return dt.datetime.fromtimestamp(t, TZ).strftime("%Y-%m")


def day_of(t: float) -> str:
    return dt.datetime.fromtimestamp(t, TZ).strftime("%Y-%m-%d")


def at(day: str, hh: int = 0, mm: int = 0, ss: int = 0) -> float:
    """Epoch seconds of a local time (played time in the cases)."""
    y, m, d = (int(x) for x in day.split("-"))
    return dt.datetime(y, m, d, hh, mm, ss, tzinfo=TZ).timestamp()


class Busy(RuntimeError):
    pass


class Store:
    """The log folder. ``writes`` / ``lock_waits`` count what the cost section reads."""

    def __init__(self, folder: str):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        self.writes = 0
        self.lock_waits = 0

    # --- the lock (one writer at a time: two app windows and the background renderer) ---
    def _lock(self, now: float, tries: int = 20):
        path = os.path.join(self.folder, ".lock")
        for _ in range(tries):
            try:
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(now).encode())
                os.close(fd)
                return path
            except FileExistsError:
                self.lock_waits += 1
                try:
                    if time.time() - os.path.getmtime(path) > LOCK_STALE:
                        os.remove(path)
                        continue
                except OSError:
                    pass
                time.sleep(0.005)
        raise Busy("the log is busy")

    def append(self, rows: list, now: float) -> None:
        """Append lines to their month files under the lock. The caller keeps rows it could not write (Busy) and tries
        again at its next checkpoint – nothing is lost while the app runs."""
        if not rows:
            return
        lock = self._lock(now)
        try:
            by_month = defaultdict(list)
            for r in rows:
                by_month[month_of(r.get("s", r.get("at", now)))].append(r)
            for month, rs in by_month.items():
                with open(os.path.join(self.folder, f"{month}.jsonl"), "a", encoding="utf-8") as fh:
                    for r in rs:
                        fh.write(json.dumps(r, separators=(",", ":"), ensure_ascii=False) + "\n")
                self.writes += 1
        finally:
            os.remove(lock)

    def put_open(self, window: str, span: dict | None) -> None:
        path = os.path.join(self.folder, f"open-{window}.json")
        if span is None:
            if os.path.exists(path):
                os.remove(path)
            return
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(span, fh)
        os.replace(tmp, path)
        self.writes += 1

    def recover(self, alive: set, now: float) -> list:
        """At an app start: the open span of a window that is gone (a crash, the PC switched off) goes into the month
        file. Returns what was recovered."""
        got = []
        for name in sorted(os.listdir(self.folder)):
            m = re.fullmatch(r"open-(.+)\.json", name)
            if not m or m.group(1) in alive:
                continue
            with open(os.path.join(self.folder, name), encoding="utf-8") as fh:
                span = json.load(fh)
            span["recovered"] = True
            got.append(span)
            os.remove(os.path.join(self.folder, name))
        self.append(got, now)
        return got

    def rows(self, include_open: bool = True) -> list:
        out = []
        for name in sorted(os.listdir(self.folder)):
            path = os.path.join(self.folder, name)
            if re.fullmatch(r"\d{4}-\d{2}\.jsonl", name):
                with open(path, encoding="utf-8") as fh:
                    for line in fh:
                        line = line.strip()
                        if line:
                            try:
                                out.append(json.loads(line))
                            except ValueError:          # a line cut by a crash: skipped, the rest is read
                                pass
            elif include_open and re.fullmatch(r"open-.+\.json", name):
                with open(path, encoding="utf-8") as fh:
                    out.append(json.load(fh))
        return out

    def size(self) -> int:
        return sum(os.path.getsize(os.path.join(self.folder, n)) for n in os.listdir(self.folder))

    # --- projects ---
    def projects(self) -> dict:
        path = os.path.join(self.folder, "projects.json")
        if not os.path.exists(path):
            return {"format": FORMAT, "projects": {}}
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)

    def save_projects(self, data: dict) -> None:
        path = os.path.join(self.folder, "projects.json")
        with open(path + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1, ensure_ascii=False)
        os.replace(path + ".tmp", path)


# ---------------------------------------------------------------------------------------------------------------------
# projects: a key the user's name hangs on; a file finds it again
# ---------------------------------------------------------------------------------------------------------------------

_NOISE = re.compile(r"(\s*[\(\[]?\b(v|rev|versie|version)\s*\d+[\)\]]?|\s*\(\d+\)|[\s_-]+(final|definitief|copy|kopie|"
                    r"old|oud|new|nieuw|backup|\d{6,8})\b)+", re.I)


def base_name(path: str) -> str:
    """'C:/Jobs/Pump_skid_v3 final (2).blend' -> 'pump skid'."""
    stem = os.path.splitext(os.path.basename(path))[0]
    stem = stem.replace("_", " ").replace("-", " ")
    prev = None
    while prev != stem:
        prev, stem = stem, _NOISE.sub("", stem).strip()
    return re.sub(r"\s+", " ", stem).lower()


def suggest_name(path: str) -> str:
    b = base_name(path)
    return b[:1].upper() + b[1:] if b else "New project"


def new_key() -> str:
    return "p" + secrets.token_hex(5)


def find_project(store: Store, path: str, key: str = "", now: float = 0.0) -> tuple:
    """(key, how, question): which project a file belongs to.

    1. the key the file carries (the app keeps it in the file; it is random and says nothing about hours) – a Save as
       / copy keeps it; when the same key now sits in a second file whose first file still exists, the app asks once
       ("same project or a new one?") and counts to the same project until answered;
    2. a file with no key (older project, one from a colleague): its path, then its base name;
    3. else a new project named from the file; unsaved work gets a key at once and keeps it when saved."""
    data = store.projects()
    projects = data["projects"]
    path_n = os.path.normcase(os.path.abspath(path)) if path else ""
    question = ""
    if key and key in projects:
        p = projects[key]
        if path_n and path_n not in p["paths"]:
            others = [q for q in p["paths"] if q != path_n and os.path.exists(q)]
            # a new version of the same file ("Pump skid v3" from "v2") asks nothing; another name does
            if others and not p.get("many_files") and all(base_name(q) != base_name(path_n) for q in others):
                question = (f"'{os.path.basename(path)}' looks like a copy of '{os.path.basename(others[0])}'. Is it "
                            f"still '{p['name']}', or a new project? (Counted to '{p['name']}' until you say.)")
            p["paths"].append(path_n)
            store.save_projects(data)
        return key, "key in the file", question
    for k, p in projects.items():
        if path_n and path_n in p["paths"]:
            return k, "path known", ""
    if path_n:
        b = base_name(path_n)
        for k, p in projects.items():
            if b and (b == base_name(p["name"]) or any(b == base_name(q) for q in p["paths"])):
                p["paths"].append(path_n)
                store.save_projects(data)
                return k, f"name '{b}'", ""
    k = key or new_key()
    projects[k] = {"name": suggest_name(path) if path else "Not saved yet", "paths": [path_n] if path_n else [],
                   "created": now, "kinds": []}
    store.save_projects(data)
    return k, "new", ""


def split_off(store: Store, rows: list, key: str, path: str, since: float, now: float, name: str = "") -> str:
    """The answer "a new project" to the copy question: a new key for that file (the app writes it into the file),
    and the edit spans of that file's windows since ``since`` move along. Returns the new key."""
    data = store.projects()
    path_n = os.path.normcase(os.path.abspath(path))
    data["projects"][key]["paths"].remove(path_n)
    k = new_key()
    data["projects"][k] = {"name": name or suggest_name(path), "paths": [path_n], "created": now, "kinds": []}
    store.save_projects(data)
    for r in rows:
        if r["t"] == "edit" and r["p"] == key and r["s"] >= since and r.get("file") == path_n:
            move_span(store, now, r["id"], k)
    return k


def name_project(store: Store, key: str, name: str) -> None:
    data = store.projects()
    data["projects"][key]["name"] = name
    store.save_projects(data)


def saved_as(store: Store, key: str, path: str) -> None:
    """Unsaved work saved for the first time: the key it already had gets the file (its hours stay)."""
    data = store.projects()
    p = data["projects"][key]
    p["paths"].append(os.path.normcase(os.path.abspath(path)))
    if p["name"] == "Not saved yet":
        p["name"] = suggest_name(path)
    store.save_projects(data)


# ---------------------------------------------------------------------------------------------------------------------
# the recorder (one per app window)
# ---------------------------------------------------------------------------------------------------------------------

class Recorder:
    def __init__(self, store: Store, window: str):
        self.store = store
        self.window = window
        self.span = None            # the open edit span
        self.last = None            # time of the last mark
        self.stage = ""
        self.pending: list = []     # closed rows not written yet (the log was busy)
        self.last_write = None

    def _close(self):
        if self.span and self.span["e"] > self.span["s"]:
            self.pending.append(self.span)
        self.span = None

    def mark(self, now: float, project: str, stage: str = "", file: str = "") -> None:
        """A sign of the user (mouse move, click, wheel, a key) in this window."""
        if now < (self.last or now):          # the PC's clock went back (time sync): start afresh
            self._close()
            self.last = None
        file = os.path.normcase(os.path.abspath(file)) if file else ""
        if self.span and (project != self.span["p"] or file != self.span["file"] or now - self.last > IDLE):
            self._close()
        if self.span is None:
            self.span = {"t": "edit", "w": self.window, "p": project, "s": now, "e": now, "st": {},
                         "file": file, "id": f"{self.window}-{int(now)}"}
        else:
            gap = now - self.last
            st = self.stage or "other"
            self.span["st"][st] = round(self.span["st"].get(st, 0.0) + gap, 1)
            self.span["e"] = now
        self.last = now
        if stage:
            self.stage = stage
        self.tick(now)

    def tick(self, now: float) -> None:
        """The app's timer (every few seconds) and every mark: close an idle span, write what is due."""
        if self.span and now - self.last > IDLE:
            self._close()
        if self.last_write is not None and now - self.last_write < CHECKPOINT and not self.pending:
            return
        try:
            self.store.append(self.pending, now)
            self.pending = []
        except Busy:
            pass
        self.store.put_open(self.window, self.span)
        self.last_write = now

    def close(self, now: float) -> None:
        """The app closes (or the project is closed)."""
        self._close()
        self.store.append(self.pending, now)
        self.pending = []
        self.store.put_open(self.window, None)


def machine(store: Store, now: float, project: str, what: str, s: float, e: float, busy: float = None,
            video_s: float = 0.0, final: bool = True, label: str = "") -> None:
    """A render / bake / export / check written by whoever ran it (the background renderer for queue jobs). ``busy``
    = the seconds the PC really worked (the frames' own times), which leaves out a PC that slept meanwhile."""
    store.append([{"t": "pc", "p": project, "what": what, "s": s, "e": e, "busy": e - s if busy is None else busy,
                   "video_s": video_s, "final": final, "label": label}], now)


def typed(store: Store, now: float, project: str, day: str, kind: str, minutes: float, text: str = "",
          s: float | None = None, e: float | None = None) -> None:
    """Hours the user types in (or a start / stop timer's result: s and e)."""
    store.append([{"t": "typed", "p": project, "day": day, "kind": kind, "sec": minutes * 60, "text": text,
                   "s": s if s is not None else at(day, 12), "e": e, "at": now}], now)


def correct(store: Store, now: float, project: str, day: str, kind: str, minutes: float, why: str = "") -> None:
    """A measured total changed by the user: both numbers are kept (the overview shows his, 'measured …' beside it)."""
    store.append([{"t": "set", "p": project, "day": day, "kind": kind, "sec": minutes * 60, "why": why,
                   "s": at(day, 12), "at": now}], now)


def move_span(store: Store, now: float, span_id: str, to: str) -> None:
    store.append([{"t": "move", "id": span_id, "to": to, "s": now, "at": now}], now)


def note(store: Store, now: float, project: str, text: str, wish: bool = False, app: str = "", stage: str = "") -> None:
    store.append([{"t": "note", "p": project, "at": now, "s": now, "text": text, "wish": wish, "app": app,
                   "stage": STAGES.get(stage, stage)}], now)


# ---------------------------------------------------------------------------------------------------------------------
# reading
# ---------------------------------------------------------------------------------------------------------------------

def _pieces(spans: list) -> list:
    """[(start, end, span)] – overlapping spans of different windows counted once: the span that started later wins
    while it lasts (the user's input went to that window)."""
    spans = [sp for sp in spans if sp["e"] > sp["s"]]
    events = sorted([(sp["s"], 1, i) for i, sp in enumerate(spans)] + [(sp["e"], 0, i) for i, sp in enumerate(spans)])
    active: set = set()
    out = []
    for n, (x, kind, i) in enumerate(events):        # a sweep: at most a few windows are ever open at once
        (active.add if kind else active.discard)(i)
        if n + 1 == len(events):
            break
        a, b = x, events[n + 1][0]
        if b <= a:
            continue
        live = [spans[j] for j in active]
        if live:
            win = max(live, key=lambda sp: (sp["s"], sp["w"]))
            if out and out[-1][2] is win and out[-1][1] == a:
                out[-1] = (out[-1][0], b, win)
            else:
                out.append((a, b, win))
    return out


def _split_days(a: float, b: float):
    while a < b:
        d = dt.datetime.fromtimestamp(a, TZ)
        nxt = dt.datetime(d.year, d.month, d.day, tzinfo=TZ) + dt.timedelta(days=1)
        end = min(b, nxt.timestamp())
        yield day_of(a), end - a
        a = end


def table(rows: list, first: str = "", last: str = "") -> dict:
    """{"own": {(project, day, kind): sec}, "measured": same before corrections, "pc": {(project, day, what): {...}},
    "notes": [...]} for days first..last (inclusive, 'YYYY-MM-DD'; empty = all)."""
    inside = lambda day: (not first or day >= first) and (not last or day <= last)      # noqa: E731
    moves = {r["id"]: r["to"] for r in rows if r["t"] == "move"}
    edits = [dict(r, p=moves.get(r.get("id"), r["p"])) for r in rows if r["t"] == "edit"]
    own = defaultdict(float)
    for a, b, sp in _pieces(edits):
        total = sum(sp["st"].values()) or 1.0
        length = sp["e"] - sp["s"] or 1.0
        for day, sec in _split_days(a, b):
            if not inside(day):
                continue
            for st, s in sp["st"].items():           # this piece's share of each stage of its span
                own[(sp["p"], day, st)] += sec * (s / total) * (total / length)
    for r in rows:
        if r["t"] == "typed" and inside(r["day"]):
            own[(r["p"], r["day"], r["kind"])] += r["sec"]
    measured = dict(own)
    for r in rows:
        if r["t"] == "set" and inside(r["day"]):
            own[(r["p"], r["day"], r["kind"])] = r["sec"]
    pc = defaultdict(lambda: {"busy": 0.0, "wall": 0.0, "video_s": 0.0, "count": 0})
    for r in rows:
        if r["t"] == "pc" and inside(day_of(r["s"])):
            c = pc[(r["p"], day_of(r["s"]), r["what"])]
            c["busy"] += r["busy"]
            c["wall"] += r["e"] - r["s"]
            if r.get("final"):
                c["video_s"] += r.get("video_s", 0.0)
                c["count"] += 1
    notes = sorted((r for r in rows if r["t"] == "note" and inside(day_of(r["at"]))), key=lambda r: r["at"])
    return {"own": dict(own), "measured": measured, "pc": dict(pc), "notes": notes}


def week_of(day: str) -> str:
    y, w, _ = dt.date.fromisoformat(day).isocalendar()
    return f"{y}-W{w:02d}"


def h(sec: float) -> str:
    """'2 h 05' / '0 h 40'."""
    m = int(round(sec / 60))
    return f"{m // 60} h {m % 60:02d}"


def summary(tab: dict, projects: dict) -> dict:
    """Per project: own hours per kind, total, PC hours per what, outputs, the ratios."""
    out = {}
    for (p, day, kind), sec in tab["own"].items():
        e = out.setdefault(p, {"kinds": defaultdict(float), "own": 0.0, "pc": defaultdict(float), "out": {},
                               "days": set()})
        e["kinds"][kind] += sec
        e["own"] += sec
        e["days"].add(day)
    for (p, day, what), c in tab["pc"].items():
        e = out.setdefault(p, {"kinds": defaultdict(float), "own": 0.0, "pc": defaultdict(float), "out": {},
                               "days": set()})
        e["pc"][what] += c["busy"]
        o = e["out"].setdefault(what, {"count": 0, "video_s": 0.0})
        o["count"] += c["count"]
        o["video_s"] += c["video_s"]
    for p, e in out.items():
        e["name"] = projects.get(p, {}).get("name", p)
        v = e["out"].get("video", {}).get("video_s", 0.0)
        e["own_per_video_s"] = e["own"] / v if v else None
        e["pc_per_video_s"] = e["pc"].get("video", 0.0) / v if v else None
    return out


# ---------------------------------------------------------------------------------------------------------------------
# out: Copy for AI, CSV
# ---------------------------------------------------------------------------------------------------------------------

def copy_for_ai(rows: list, projects: dict, first: str, last: str, only: list | None = None, hide_names=False,
                app_version: str = "", wishes_only: bool = False) -> str:
    tab = table(rows, first, last)
    summ = summary(tab, projects)
    keys = [k for k in summ if (only is None or k in only)]
    keys.sort(key=lambda k: -summ[k]["own"])
    alias = {k: (f"Project {i}" if hide_names else summ[k]["name"]) for i, k in enumerate(keys, 1)}
    notes = [n for n in tab["notes"] if (only is None or n["p"] in only)]
    if hide_names:                                   # a project's name typed into a note goes too
        for n in notes:
            for k in keys:
                n["text"] = n["text"].replace(summ[k]["name"], alias[k])
    wishes = [n for n in notes if n["wish"]]
    if wishes_only:
        lines = [f"# Wishes for Fresing Render – {first} to {last}", "",
                 f"{len(wishes)} wishes noted while working (app version and stage at the moment of the note).", ""]
        for n in wishes:
            lines.append(f"- {day_of(n['at'])} · {n['app'] or 'version ?'} · {n['stage'] or '–'} · "
                         f"{alias.get(n['p'], 'Project')}: {n['text']}")
        return "\n".join(lines) + "\n"
    lines = [f"# Project log – {first} to {last}", "",
             "My own hours (measured in the app where it says so, else typed) and the PC's render hours, per project "
             "and kind of task. Hours as h:mm.", ""]
    total = sum(summ[k]["own"] for k in keys)
    lines += [f"**{len(keys)} projects · {h(total)} own time**", ""]
    for k in keys:
        e = summ[k]
        lines += [f"## {alias[k]}", "", f"Own time {h(e['own'])} over {len(e['days'])} days.", "",
                  "| Kind of task | Hours | Measured? |", "| --- | --- | --- |"]
        for kind, sec in sorted(e["kinds"].items(), key=lambda kv: -kv[1]):
            meas = "measured" if kind in STAGES else "typed"
            lines.append(f"| {KINDS.get(kind, kind)} | {h(sec)} | {meas} |")
        if e["pc"]:
            lines += ["", "| PC work | PC hours | Finished |", "| --- | --- | --- |"]
            for what, sec in e["pc"].items():
                o = e["out"].get(what, {})
                fin = (f"{o.get('video_s', 0):.0f} s of video" if what == "video"
                       else f"{o.get('count', 0)}" if what in ("still", "page") else "–")
                lines.append(f"| {PC_WHAT.get(what, what)} | {h(sec)} | {fin} |")
        if e["own_per_video_s"]:
            lines += ["", f"Per finished second of video: own {e['own_per_video_s'] / 60:.1f} min, "
                          f"PC {e['pc_per_video_s'] / 60:.1f} min."]
        lines.append("")
    if notes:
        lines += ["## Notes", ""]
        for n in notes:
            tag = " **(wish for the app)**" if n["wish"] else ""
            lines.append(f"- {day_of(n['at'])} · {alias.get(n['p'], 'Project')}{tag}: {n['text']}")
        lines.append("")
    return "\n".join(lines)


def csv_rows(rows: list, projects: dict, first: str, last: str, decimal: str = ",", sep: str = ";") -> str:
    """One row per day · project · kind: date (ISO, as the app writes dates), project, kind, hours (decimal), measured
    hours (before a correction), source. The separator and decimal sign come from core/csv_out.py in the app."""
    tab = table(rows, first, last)
    num = lambda x: f"{x / 3600:.2f}".replace(".", decimal)                             # noqa: E731
    out = [sep.join(["Date", "Project", "Kind of task", "Hours", "Measured hours", "Source"])]
    for (p, day, kind), sec in sorted(tab["own"].items(), key=lambda kv: (kv[0][1], kv[0][0], kv[0][2])):
        name = projects.get(p, {}).get("name", p)
        meas = tab["measured"].get((p, day, kind), 0.0)
        src = "measured" if kind in STAGES else "typed"
        if abs(meas - sec) > 1:
            src = "changed by me"
        out.append(sep.join([day, name, KINDS.get(kind, kind), num(sec), num(meas), src]))
    for (p, day, what), c in sorted(tab["pc"].items(), key=lambda kv: (kv[0][1], kv[0][0])):
        name = projects.get(p, {}).get("name", p)
        out.append(sep.join([day, name, "PC: " + PC_WHAT.get(what, what), num(c["busy"]), num(c["busy"]), "PC"]))
    return "\r\n".join(out) + "\r\n"
