"""Study 0749, part A – the change list without Blender (DESIGN.md section 3). Branch only, findings only.

Plain data in, plain data out: a run, a record, the fold of a record's lines into what it is now, ``whose`` (A2's
table), what a level does with a record (A6), two candidates in one record (A5), and the words a person reads.
``changes_bpy`` does the same on a real project with the app's own functions.
"""
from __future__ import annotations

import importlib.util
import math
import os
import uuid

# ---------------------------------------------------------------------------------------------- words
_WORDS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "fresing_render", "core",
                                      "words.py"))


def _words():
    """``fresing_render.core.words`` loaded by its file: the package itself wants Blender, this file must not."""
    spec = importlib.util.spec_from_file_location("fr0749_words", _WORDS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


try:
    plural = _words().plural
except Exception:  # noqa: BLE001 – the prototype outside the repository: the same rule, short
    def plural(n: int, one: str, many: str | None = None) -> str:
        return f"{n} {one if n == 1 else (many or one + 's')}"

KIND_WORDS = {"part": "part", "assembly": "sub-assembly", "joint": "joint", "cylinder": "cylinder",
              "mechanism": "mechanism", "lead": "lead motion", "animation": "animation", "step": "animation step",
              "camera": "camera", "scene": "saved scene", "pose": "pose", "group": "material group", "label": "label",
              "function": "function", "row": "lead motion row", "note": "note", "build": "built animation",
              "follower": "joint that follows it", "rider": "joint that rides on it"}

# ---------------------------------------------------------------------------------------------- fields
SETTING, POSE = "setting", "pose"
# what a value is: decides the tolerance of "equal" and how it is shown
ANGLE, LENGTH, SECONDS, NUMBER, FLAG, CHOICE, TEXT, LINK, PLACE = ("angle", "length", "seconds", "number", "flag",
                                                                   "choice", "text", "link", "place")
UNITS = {ANGLE: "deg", LENGTH: "mm", SECONDS: "s", NUMBER: "", FLAG: "", CHOICE: "", TEXT: "", LINK: "", PLACE: ""}


def _f(what, sort=SETTING, words="", links=""):
    return {"what": what, "sort": sort, "words": words, "links": links}


# kind -> field (the app's own property name) -> what it is. ``links``: the value NAMES a thing of that kind – the
# record keeps a link, never the bare name (a rename of that thing would read as "the user changed it": finding A2-7)
FIELDS = {
    "joint": {
        "name": _f(TEXT, words="name"),
        "kind": _f(CHOICE, words="type"),
        "use_limits": _f(FLAG, words="limits"),
        "rot_min": _f(ANGLE, words="lowest angle"),
        "rot_max": _f(ANGLE, words="highest angle"),
        "slide_min": _f(LENGTH, words="shortest position"),
        "slide_max": _f(LENGTH, words="furthest position"),
        "follows": _f(LINK, words="follows", links="joint"),
        "couple_ratio": _f(NUMBER, words="ratio"),
        "couple_offset_angle": _f(ANGLE, words="offset"),
        "couple_offset_dist": _f(LENGTH, words="offset"),
        "is_motor": _f(FLAG, words="motor"),
        "role": _f(CHOICE, words="role"),
        "axis": _f(PLACE, words="axis"),                 # [ox, oy, oz, dx, dy, dz] in what the joint sits on
        "value": _f(NUMBER, sort=POSE, words="value now"),
    },
    "cylinder": {
        "name": _f(TEXT, words="name"),
        "mode": _f(CHOICE, words="moves"),
        "closed_length": _f(LENGTH, words="closed length"),
        "full_stroke": _f(LENGTH, words="full stroke"),
        "stroke": _f(LENGTH, sort=POSE, words="stroke now"),
    },
    "step": {
        "name": _f(TEXT, words="label"),
        "enabled": _f(FLAG, words="on"),
        "start_rule": _f(CHOICE, words="starts"),
        "length_rule": _f(CHOICE, words="lasts"),
        "start": _f(SECONDS, words="start"),
        "duration": _f(SECONDS, words="duration"),
        "easing": _f(CHOICE, words="motion"),
        "joint": _f(LINK, words="joint", links="joint"),
        "pose": _f(LINK, words="pose", links="pose"),
        "cylinder": _f(LINK, words="cylinder", links="cylinder"),
        "use_from": _f(FLAG, words="from where it is"),
        "from_angle": _f(ANGLE, words="from"),
        "to_angle": _f(ANGLE, words="to"),
        "from_dist": _f(LENGTH, words="from"),
        "to_dist": _f(LENGTH, words="to"),
    },
    "animation": {
        "name": _f(TEXT, words="name"),
        "fin_captions": _f(FLAG, words="captions"),
        "fps": _f(CHOICE, words="frames per second"),
        "tail": _f(SECONDS, words="hold at the end"),
        "start_shot": _f(LINK, words="starts from", links="scene"),
    },
    "lead": {
        "name": _f(TEXT, words="name"),
        "seconds": _f(SECONDS, words="seconds"),
        "position": _f(NUMBER, sort=POSE, words="slider"),
    },
}


def field(kind: str, name: str) -> dict:
    return FIELDS.get(kind, {}).get(name) or _f(NUMBER)


def is_pose(kind: str, name: str) -> bool:
    return field(kind, name)["sort"] == POSE


# ---------------------------------------------------------------------------------------------- values
REL = 4e-7          # four steps of a 32-bit number, relative: what the app's own storage can differ by
ABS = {ANGLE: 1e-7, LENGTH: 1e-8, SECONDS: 1e-6, NUMBER: 1e-9, PLACE: 2e-6}


def tolerance(what: str, a=0.0, b=0.0) -> float:
    big = max(abs(a), abs(b)) if isinstance(a, (int, float)) and isinstance(b, (int, float)) else 1.0
    return ABS.get(what, 0.0) + REL * big


def equal(a, b, what: str = NUMBER, tol: float | None = None) -> bool:
    """Is it the same value? Numbers within the field's tolerance; a link by the thing's id (its name may have
    changed); lists item by item; everything else exactly."""
    if isinstance(a, dict) and isinstance(b, dict) and ("link" in a or "link" in b):
        la, lb = a.get("link") or {}, b.get("link") or {}
        if la.get("id") and lb.get("id"):
            return la["id"] == lb["id"]
        return la.get("name", "") == lb.get("name", "")
    if isinstance(a, bool) or isinstance(b, bool):
        return bool(a) == bool(b) and isinstance(a, (bool, int)) and isinstance(b, (bool, int))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if math.isnan(a) or math.isnan(b):
            return False
        return abs(a - b) <= (tolerance(what, a, b) if tol is None else tol)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(equal(x, y, what, tol) for x, y in zip(a, b))
    return a == b


def refusal(kind: str, fld: str, value, known: bool = True) -> str:
    """'' when ``value`` is one the field can hold, else why not, in words (repair round A3 / A7: a helper's NaN,
    "abc" for an angle, a field that does not exist – refused when proposed, nothing written anywhere)."""
    if kind in FIELDS and fld not in FIELDS[kind] or not known:
        return f"There is no value '{fld}' on a {KIND_WORDS.get(kind, kind)}"
    what = field(kind, fld)["what"]
    if what in (ANGLE, LENGTH, SECONDS, NUMBER):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return f"'{str(value)[:40]}' is not a number"
        if math.isnan(value) or math.isinf(value):
            return "That is not a number the app can keep (not a number, or without end)"
    elif what == FLAG:
        if not isinstance(value, (bool, int)) or value not in (0, 1, True, False):
            return f"'{str(value)[:40]}' is not on or off"
    elif what in (CHOICE, TEXT):
        if not isinstance(value, str):
            return f"'{str(value)[:40]}' is not a text"
    elif what == LINK:
        if not (isinstance(value, dict) and "link" in value and (value["link"] is None or isinstance(value["link"], dict))):
            return "That does not name a thing of the project"
    elif what == PLACE:
        ok = isinstance(value, (list, tuple)) and len(value) == 6 and all(
            isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in value)
        if not ok:
            return "An axis is a point and a direction: six numbers"
    return ""


STANDS, TAKEN_BACK, YOURS, GONE, WAITING, REPLACED = "stands", "taken_back", "yours", "gone", "waiting", "replaced"
STANDING = ("applied", "changed")          # states in which a record's value is meant to be in the project


def whose(now, before, written, what: str = NUMBER, tol: float | None = None, gone: bool = False,
          was_written: bool = True) -> str:
    """DESIGN A2's table. ``written`` = what the helper (or the review) last wrote, READ BACK from the project.

    stands      the value now is the one written
    taken_back  it is the value from before again, and that is not the written one
    yours       anything else: the user's own value
    gone        the thing is no longer in the project
    waiting     nothing was written yet (a proposal): there is nothing to compare"""
    if gone:
        return GONE
    if not was_written:
        return WAITING
    if equal(now, written, what, tol):
        return STANDS
    if equal(now, before, what, tol):
        return TAKEN_BACK
    return YOURS


def show_pair(a, b, what: str = NUMBER) -> tuple[str, str]:
    """Two values that differ, shown so that they LOOK different (30° and 30.04°, never '30° (… wrote 30°)')."""
    for places in (1, 2, 3, 4, 6, 9):
        sa, sb = show(a, what, places), show(b, what, places)
        if sa != sb:
            break
    return sa, sb


def show(value, what: str = NUMBER, places: int = 1) -> str:
    """A value as a person reads it, with its unit: 1.309 rad -> '75°', 1.75 m -> '1750 mm'."""
    if isinstance(value, dict) and "link" in value:
        lk = value["link"] or {}
        return f'"{lk.get("name", "")}"' if lk.get("name") else "nothing"
    if value is None:
        return "nothing"
    if what == FLAG or isinstance(value, bool):
        return "on" if value else "off"
    if what == ANGLE and isinstance(value, (int, float)):
        return f"{_num(math.degrees(value), places)}°"
    if what == LENGTH and isinstance(value, (int, float)):
        return f"{_num(1000.0 * value, places)} mm"
    if what == SECONDS and isinstance(value, (int, float)):
        return f"{_num(value, max(places, 2))} s"
    if what == PLACE and isinstance(value, (list, tuple)) and len(value) == 6:
        o, d = value[:3], value[3:]
        return (f"through ({', '.join(_num(1000 * x) for x in o)}) mm, pointing "
                f"({', '.join(_num(x, 2) for x in d)})")
    if isinstance(value, float):
        return _num(value, max(places, 4))
    if isinstance(value, str):
        return value.replace("_", " ").capitalize() if value.isupper() else (f'"{value}"' if value else "nothing")
    return str(value)


def _num(x: float, places: int = 1) -> str:
    s = f"{x:.{places}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def says(rec: dict, now, verdict: str) -> str:
    """The line beside a record in the list (A2's 'Shown' column)."""
    what = rec.get("what", NUMBER)
    if verdict == GONE:
        return "no longer in the project"
    if verdict == REPLACED:
        return f"replaced by a later change – now {show(now, what)}"
    if rec.get("op") == "set" and rec.get("state") == "taken_back" and now is None:
        return "taken back with its " + KIND_WORDS.get((rec.get("thing") or {}).get("kind"), "thing")
    if verdict == WAITING:
        if rec.get("state") == "choose":
            return " · ".join(f'{c["label"]} {show(c["value"], what)}' for c in rec.get("candidates", []))
        return f"proposed: {show(rec.get('proposed'), what)} (now {show(now, what)})"
    if rec.get("op") == "make":
        return {STANDS: "made", TAKEN_BACK: "taken back – removed again", YOURS: "made, and you changed it since"}[verdict]
    if rec.get("op") == "remove":
        return {STANDS: "removed", TAKEN_BACK: "taken back – it is there again", YOURS: "there again, made by you"}[verdict]
    if verdict == STANDS:
        return show(now, what)
    if verdict == TAKEN_BACK:
        return f"taken back – {show(now, what)} again"
    mine, his = show_pair(now, rec.get("written"), what)
    return f"yours: {mine} (the helper wrote {his})"


# ---------------------------------------------------------------------------------------------- runs and records
LEVELS = ("stop_at_doubt", "each_step")
STATES = ("proposed", "applied", "changed", "taken_back", "skipped", "choose")
OPS = ("set", "make", "remove")


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def run(ask: str, helper: str = "rules", level: str = "each_step") -> dict:
    assert level in LEVELS, level
    return {"id": new_id("r"), "ask": ask, "helper": helper, "level": level}


def record(run_id: str, step: int, title: str, op: str, thing: dict, fld: str = "", proposed=None, why: str = "",
           system: str = "", function: str = "", needs=(), how: dict | None = None, axis: str = "",
           asks: str = "") -> dict:
    """A proposed record as a tool call hands it over (DESIGN section 9): the app fills ``before``, ``parts``,
    ``checks``, ids. ``how`` (v2, not in DESIGN v1): for a ``make`` that was not applied yet, the call that makes the
    thing – ``spec`` only exists once the thing does. ``asks``: a reason this record always waits for the user."""
    assert op in OPS, op
    kind = thing.get("kind", "")
    what = field(kind, fld)["what"] if fld else ""
    out = {"id": new_id("c"), "run": run_id, "step": step, "title": title, "system": system, "function": function,
           "op": op, "thing": thing, "field": fld, "what": what, "unit": UNITS.get(what, ""), "axis": axis,
           "before": None, "proposed": proposed, "written": None, "wrote": False, "by_who": "",
           "parts": {"n": 0, "uids": []}, "why": why, "checks": [], "needs": list(needs), "state": "proposed"}
    if how is not None:
        out["how"] = how
    if asks:
        out["asks"] = asks
    return out


FORMAT = 1


def readable(ln: dict) -> bool:
    """Is this ``record`` line one this version can read? (repair round A8: a newer format, a bare record)"""
    if ln.get("v", FORMAT) not in (None, FORMAT) and not (isinstance(ln.get("v"), int) and ln["v"] <= FORMAT):
        return False
    t = ln.get("thing")
    return (ln.get("op") in OPS and isinstance(t, dict) and isinstance(t.get("kind"), str)
            and isinstance(ln.get("run"), str) and isinstance(ln.get("title", ""), str)
            and isinstance(ln.get("field", ""), str) and ln.get("state", "proposed") in STATES
            and isinstance(ln.get("step", 0), int) and isinstance(ln.get("needs", []), list)
            and (ln["op"] != "set" or bool(ln.get("field"))))


def fold_all(lines: list[dict]) -> tuple[dict, dict, int]:
    """(runs by id, records by id, lines left out) from the review folder's lines (``store.Store.lines()``).

    A record is its first line (``e: record``) with every later ``record.set`` line laid over it; ``history`` keeps
    what each line changed, so the first proposal and every value ever written stay readable (A4). A ``record`` line
    this version cannot read is left out and counted – never an error (A8)."""
    runs, recs, left = {}, {}, 0
    for ln in lines:
        e = ln.get("e")
        if e == "run":
            runs[ln["id"]] = {k: v for k, v in ln.items() if not k.startswith("_")}
        elif e == "record":
            if not readable(ln):
                left += 1
                continue
            r = {k: v for k, v in ln.items() if not k.startswith("_") and k not in ("e", "n", "t", "w", "by")}
            r.setdefault("title", "")
            r.setdefault("field", "")
            r.setdefault("step", 0)
            r.setdefault("state", "proposed")
            r.setdefault("needs", [])
            r.setdefault("what", field(r["thing"]["kind"], r["field"])["what"] if r["field"] else "")
            r["history"] = [{"n": ln.get("n"), "t": ln.get("t"), "by": ln.get("by", ""), "state": r.get("state"),
                             "proposed": r.get("proposed")}]
            r["made_t"] = ln.get("t")
            recs[ln["id"]] = r
        elif e == "record.set" and ln["id"] in recs:
            r = recs[ln["id"]]
            ch = {k: v for k, v in ln.items() if not k.startswith("_") and k not in ("e", "id", "n", "w")}
            r.update({k: v for k, v in ch.items() if k not in ("t", "by")})
            r["history"].append(ch)
    return runs, recs, left


def fold_records(lines: list[dict]) -> tuple[dict, dict]:
    runs, recs, _left = fold_all(lines)
    return runs, recs


def left_out_words(n: int) -> str:
    return f"{plural(n, 'line')} of a newer version left out" if n else ""


def order(recs: dict) -> list[dict]:
    """Records as the list shows them: by run (time made), then step, then the order they were written in."""
    return sorted(recs.values(), key=lambda r: (str(r.get("made_t", "")), r.get("step", 0), r["history"][0].get("n", 0)))


def last_write(r: dict) -> tuple:
    """When this record last wrote its value: (time of its newest line that wrote, its place in the list)."""
    ts = [str(h.get("t", "")) for h in r.get("history", []) if "written" in h]
    return (ts[-1] if ts else "", str(r.get("made_t", "")), r.get("step", 0))


def latest_for(recs: dict, thing_id: str, fld: str, kind: str = "") -> dict | None:
    """The record that wrote (thing, field) LAST – what a later run asks before it writes the same value. (Repair
    round A5: 'Apply another value' on an older record makes that record the newest again.)"""
    hit = None
    for r in order(recs):
        t = r.get("thing") or {}
        if r.get("op") == "set" and r.get("field") == fld and t.get("id") == thing_id and (not kind or
                                                                                         t.get("kind") == kind):
            if r.get("wrote") and r.get("state") in STANDING and (hit is None or last_write(r) >= last_write(hit)):
                hit = r
    return hit


def latest_map(recs: dict) -> dict:
    """{(kind, thing id, field): id of the standing ``set`` record that wrote it last} – only that one is asked
    "whose value is it?"; another record of the same value was replaced (finding A2-1: without this every older
    record reads "yours" as soon as the helper itself writes the value a second time)."""
    out, when = {}, {}
    for r in order(recs):
        t = r.get("thing") or {}
        if r.get("op") == "set" and r.get("wrote") and r.get("state") in STANDING and t.get("id"):
            key = (t.get("kind"), t["id"], r.get("field"))
            if key not in when or last_write(r) >= when[key]:
                out[key], when[key] = r["id"], last_write(r)
    return out


# ---------------------------------------------------------------------------------------------- A5: two candidates
def candidates(rec: dict, options: list[dict]) -> dict:
    """The record waits in state ``choose`` holding every option ({"label", "value", "checks"[, "whose"]}); the
    project keeps ``before`` until one is chosen. Returns the body of the ``record.set`` line."""
    assert len(options) >= 2
    return {"state": "choose", "candidates": [dict(o) for o in options]}


def chosen(rec: dict, label: str) -> dict:
    """The candidate picked: Apply writes its value; the others stay readable in the record's history."""
    for c in rec.get("candidates", []):
        if c["label"] == label:
            return c
    raise KeyError(label)


# ---------------------------------------------------------------------------------------------- A6: how much to check
def doubt(rec: dict, depends: int = 0) -> str:
    """'' when the level ``stop_at_doubt`` may apply this record by itself, else why it waits (plain words).

    ``depends``: how many things hang on the thing (for make / remove: asked whatever the level)."""
    if rec.get("state") == "choose":
        return "two values to choose from"
    if rec.get("asks"):
        return rec["asks"]
    if rec.get("op") == "remove":
        return "it removes something"
    if rec.get("op") == "make" and depends:
        return f"{plural(depends, 'thing')} hang on it"
    said = [c for c in rec.get("checks", []) if c.get("level") in ("look", "problem")]
    if said:
        return said[0].get("says") or "a check says something"
    return ""


def plan_level(recs: list[dict], level: str) -> dict:
    """What a level does with a run's proposed records, in order: which apply by themselves, where it stops and why,
    and the clicks it costs (one click = one Accept; a stop = one look + one click to go on)."""
    alone, asked, stops = [], [], []
    for r in recs:
        why = doubt(r)
        if level == "each_step":
            asked.append(r["id"])
        elif why:
            asked.append(r["id"])
            stops.append({"record": r["id"], "title": r.get("title", ""), "why": why})
        else:
            alone.append(r["id"])
    return {"level": level, "records": len(recs), "apply_by_themselves": len(alone), "asked": len(asked),
            "stops": stops, "clicks": len(asked), "first_stop": stops[0] if stops else None}


# ---------------------------------------------------------------------------------------------- A3: what hangs on it
def also_goes(hangs: list[dict]) -> str:
    """'also goes: 2 steps, 1 cylinder · stays, but changes: 1 pose' from ``changes_bpy.hangs_on``'s rows."""
    def count(rows):
        n: dict = {}
        for h in rows:
            k = h.get("as") or h["thing"]["kind"]
            n[k] = n.get(k, 0) + 1
        return ", ".join(plural(c, KIND_WORDS.get(k, k)) for k, c in n.items())
    goes = [h for h in hangs if h["does"] == "goes" and h["thing"]["kind"] not in ("note",)
            and not h.get("silent")]
    changes = [h for h in hangs if h["does"] == "changes"]
    loses = [h for h in hangs if h["does"] == "loses_link"]
    stops = [h for h in hangs if h["does"] == "refuses"]
    out = []
    if stops:
        out.append("cannot be taken back: " + "; ".join(h["says"] for h in stops))
    if goes:
        own = sum(1 for h in goes if h.get("yours"))
        out.append("also goes: " + count(goes) + (f" ({own} of them you made yourself)" if own else ""))
    if changes:
        out.append("stays, but changes: " + count(changes))
    if loses:
        out.append(f"{plural(len(loses), 'note')} {'loses its' if len(loses) == 1 else 'lose their'} link")
    return " · ".join(out)
