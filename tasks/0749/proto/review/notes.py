"""Study 0749 piece C – film notes, without Blender (DESIGN.md sections 7 and 8). Branch only, findings only.

A **note** is plain data (a dict, as DESIGN section 7 writes it). This file holds everything about notes that needs no
scene: where a note stands now (``where``), the answer in two parts and the states (``fold_notes``), who may close,
the index {thing -> open notes}, taking in a ``.frnotes`` file a colleague sent back (``take_in``), the list to copy
or print (``as_text`` / ``as_html``) and "3 notes still open" for Make (``still_open``).

What this file does differently from DESIGN.md version 1 (each is a "v2" point of the report, ``c_notes.md``):

* ``at`` holds **two anchors** (``a`` for the start, ``b`` for the end of a stretch), and an anchor is either *inside a
  step* (the step + how far into it, plus the other steps running at that moment) or *in a pause* (the step before, the
  step after, how far into the pause). Version 1's ``step`` / ``f0`` / ``f1`` could not hold a stretch over two steps,
  and a note in a pause had only its seconds – after the step before it got longer it stood inside that step without
  saying so.
* a note's id carries its writer (``n-<writer>-<random>``): the fold drops a ``note`` line whose id belongs to another
  writer, so nobody can take over a note by writing a line with its id.
* a file taken in is **written again from the checked values** into ``in/`` (never copied byte for byte), its writer
  is stamped ``x-…`` (it can never speak as a writer of the review folder) and its lines can only *suggest* an answer
  on someone else's note.
"""
from __future__ import annotations

import datetime
import hashlib
import html
import json
import math
import os
import re
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from fresing_render.core.words import plural  # noqa: E402

from . import store as S  # noqa: E402
from . import things as T  # noqa: E402

# ------------------------------------------------------------------------------------------------ the note

ORIGINS = ("me", "colleague")              # + "app:<rule id>" and "ai:<model>"
LINK_STATES = ("proposed", "kept", "dropped")


WRITER = re.compile(r"w-[0-9a-f]{1,40}\Z")                 # a writer with the app: the form the app writes, exactly
OUTSIDE = re.compile(r"x-[0-9a-f]{6,40}\Z")               # the writer the intake makes for a file sent back
WRITER_FILE = re.compile(r"w-[0-9a-f]{1,40}\.frreview\Z")


def writer_part(writer_id: str) -> str:
    """The part of a writer id a note id carries: 'w-5b21c0de' -> '5b21c0de', 'x-91aa0f3c11' -> 'x91aa0f3c11'.

    Version 2 (the independent tester, C4): nothing is stripped, folded or cut – an id that is not EXACTLY one of the
    two forms has no part ('' – no note id can carry it), so 'w-5B21C0DE' and 'w-5b21-c0de' are nobody. 'x' is no hex
    digit: an app writer's part can never read as an outside writer's."""
    w = str(writer_id)
    if WRITER.match(w):
        return w[2:]
    if OUTSIDE.match(w):
        return "x" + w[2:]
    return ""


def note_id(who: dict) -> str:
    return f'n-{writer_part(who["id"])}-{uuid.uuid4().hex[:10]}'


def id_writer(nid: str) -> str:
    """The writer part of a note id ('' when it has none: an id of DESIGN version 1)."""
    m = re.match(r"n-(x?[0-9a-f]{1,40})-[0-9a-z]{4,40}\Z", str(nid))
    return m.group(1) if m else ""


def new_note(who: dict, text: str, at: dict | None = None, spot: dict | None = None, links=(), origin: str = "me",
             check: dict | None = None, picture: str = "") -> dict:
    """A note as DESIGN section 7 has it. ``links``: [{"link": Link, "state": "proposed" | "kept" | "dropped"}]."""
    n = {"id": note_id(who), "by": {"id": who["id"], "name": who["name"]}, "when": S.now(), "from": origin,
         "text": S.clean(text)}
    if at:
        n["at"] = at
    if spot:
        n["spot"] = spot
    n["links"] = [dict(x) for x in links]
    if check:
        n["check"] = check
    if picture:
        n["picture"] = picture
    return n


def body_of(note: dict) -> dict:
    """What goes into the note's line of the writer's file (the line's own keys left out)."""
    return {k: v for k, v in note.items() if k not in ("id", "by", "when")} | {"who": note["by"], "when": note["when"]}


def from_line(line: dict) -> dict:
    """The note back from its line."""
    n = {k: v for k, v in line.items() if k not in ("e", "n", "t", "w", "by", "who", "_file", "_row")}
    n["by"] = line.get("who") or {"id": line.get("w", ""), "name": line.get("by", "")}
    n.setdefault("when", line.get("t", ""))
    n.setdefault("links", [])
    return n


# ------------------------------------------------------------------------------------------------ where it stands

def frame_at(seconds: float, fps: float) -> float:
    return 1.0 + max(0.0, float(seconds)) * fps


def seconds_at(frame: float, fps: float) -> float:
    return max(0.0, (float(frame) - 1.0) / fps)


def _share(fr: float, s: dict) -> float:
    span = float(s["f1"]) - float(s["f0"])
    return min(1.0, max(0.0, (fr - float(s["f0"])) / span)) if span > 1e-9 else 0.0


def _anchor(t: float, steps: list, fps: float, end: float, first=()) -> dict:
    fr = frame_at(t, fps)
    run = [s for s in steps if s["f0"] - 1e-6 <= fr <= s["f1"] + 1e-6]
    if run:
        run.sort(key=lambda s: 0 if s["link"].get("id") in first else 1)        # (stable: else the list's order)
        out = {"in": run[0]["link"], "f": round(_share(fr, run[0]), 5),
               "len": round((float(run[0]["f1"]) - float(run[0]["f0"])) / fps, 4)}     # version 2 (tester C9)
        if run[0].get("to"):
            out["to"] = run[0]["to"]
        if len(run) > 1:
            out["also"] = [{"in": s["link"], "f": round(_share(fr, s), 5)} for s in run[1:]]
        return out
    before = [s for s in steps if s["f1"] < fr]
    after = [s for s in steps if s["f0"] > fr]
    prev = max(before, key=lambda s: s["f1"]) if before else None
    nxt = min(after, key=lambda s: s["f0"]) if after else None
    lo = float(prev["f1"]) if prev else 1.0
    hi = float(nxt["f0"]) if nxt else float(end)
    out = {"after": prev["link"] if prev else None, "before": nxt["link"] if nxt else None,
           "g": round((fr - lo) / (hi - lo), 5) if hi - lo > 1e-9 else 0.0}
    if prev:
        out["dt"] = round((fr - lo) / fps, 4)             # seconds after the step before it ends
    if nxt:
        out["db"] = round((hi - fr) / fps, 4)             # seconds before the step after it starts
    else:
        out["de"] = round((float(end) - fr) / fps, 4)     # seconds before the film's end
    return out


def make_at(anim: dict, t0: float, t1: float | None, steps: list, fps: float, end: float, first=(),
            camera: dict | None = None) -> dict:
    """The moment (or stretch) ``t0`` … ``t1`` seconds of a film as a note keeps it.

    ``steps``: [{"link": step Link, "f0": first frame, "f1": last frame}] of the switched-on steps, in the list's
    order; ``end``: the film's last frame; ``first``: step ids the note should hold on to when several steps run at
    that moment (the step that moves the part clicked)."""
    t1 = t0 if t1 is None or t1 < t0 else t1
    at = {"anim": anim, "t0": round(float(t0), 3), "t1": round(float(t1), 3), "a": _anchor(t0, steps, fps, end, first)}
    if t1 > t0 + 1e-9:
        at["b"] = _anchor(t1, steps, fps, end, first)
    a, b = at["a"], at.get("b")
    if "in" in a and (b is None or ("in" in b and b["in"].get("id") == a["in"].get("id"))):
        at["step"], at["f0"], at["f1"] = a["in"], a["f"], (b or a)["f"]         # version 1's fields, when they fit
    if camera:
        at["camera"] = camera
    return at


OK, LOOK, MOVED, LOST, NONE = "ok", "look", "moved", "lost", "none"
_RANK = {OK: 0, LOOK: 1, MOVED: 2, LOST: 3, NONE: 4}
STEP_CHANGE = 0.10                             # a step more than this share longer or shorter: "look"
TOL = 0.5                                      # frames


def _nm(lk, names) -> str:
    if not lk:
        return ""
    return (names or {}).get(lk.get("id")) or lk.get("name") or "a step"


def _covering(win: dict, fr: float, skip=()) -> list:
    return [i for i, (a, b) in win.items() if i not in skip and a + TOL < fr < b - TOL]


def _by_seconds(t: float, fps: float, end, why: str) -> dict:
    fr = frame_at(t, fps)
    says = f"{why}: still at {t:.1f} s"
    if end is not None and fr > end + TOL:
        fr = float(end)
        says += f" – the film now ends at {seconds_at(end, fps):.1f} s"
    return {"frame": fr, "state": LOST, "says": says, "with": []}


def _changed(a: dict, w, fps: float, tos) -> str:
    """What changed about the step itself since the note was written ('' = nothing the note knows of)."""
    said = []
    was = a.get("len")
    if was:
        now = (w[1] - w[0]) / fps
        if abs(now - was) > STEP_CHANGE * was:
            said.append(f"was {was:.1f} s, now {now:.1f} s")
    if a.get("to") and tos is not None and tos.get(a["in"].get("id")) not in (None, a["to"]):
        said.append("it now moves something else or to another value")
    return ", ".join(said)


def _stand(a: dict, t: float, win: dict, fps: float, end, names, tos=None) -> dict:
    """One anchor against the steps' windows now -> {"frame", "state", "says", "with": [step ids it stands in]}."""
    if "in" in a:
        lk = a["in"]
        w = win.get(lk.get("id"))
        if w is None:
            for o in a.get("also", ()):
                w2 = win.get(o["in"].get("id"))
                if w2 is not None:
                    return {"frame": w2[0] + o["f"] * (w2[1] - w2[0]), "state": MOVED, "with": [o["in"]["id"]],
                            "says": f"its step '{_nm(lk, names)}' is gone: now with '{_nm(o['in'], names)}', which ran "
                                    "at the same moment"}
            return _by_seconds(t, fps, end, f"its step '{_nm(lk, names)}' is gone")
        fr = w[0] + a["f"] * (w[1] - w[0])
        state, says, with_ = OK, [], [lk["id"]]
        for o in a.get("also", ()):
            w2 = win.get(o["in"].get("id"))
            if w2 is None:
                state = MOVED
                says.append(f"'{_nm(o['in'], names)}' ran at the same moment and is gone")
            elif not w2[0] - TOL <= fr <= w2[1] + TOL:
                state = MOVED
                says.append(f"'{_nm(o['in'], names)}' no longer runs at this moment")
            else:
                with_.append(o["in"]["id"])
        out = {"frame": fr, "state": state, "with": with_,
               "says": "with its step" if state == OK else f"with its step '{_nm(lk, names)}' – " + "; ".join(says)}
        ch = _changed(a, w, fps, tos)
        if ch:                                              # the same share of a step that is no longer the same step
            out["says"] = (f"moved with its step – the step changed since ({ch})" if state == OK
                           else out["says"] + f"; the step changed since ({ch})")
            out["state"] = LOOK if state == OK else state
        return out
    la, lb = a.get("after"), a.get("before")
    wa = win.get(la.get("id")) if la else None
    wb = win.get(lb.get("id")) if lb else None
    out = None
    if la and lb:
        if wa and wb:
            if wb[0] >= wa[1] - TOL:
                out = {"frame": wa[1] + a.get("g", 0.0) * (wb[0] - wa[1]), "state": OK, "says": "between its steps"}
            else:
                out = {"frame": float(max(wb[0], 1)), "state": MOVED,
                       "says": f"the pause between '{_nm(la, names)}' and '{_nm(lb, names)}' is gone: now where "
                               f"'{_nm(lb, names)}' starts"}
        elif wa:
            out = {"frame": wa[1] + a.get("dt", 0.0) * fps, "state": MOVED,
                   "says": f"'{_nm(lb, names)}' is gone: {a.get('dt', 0.0):.1f} s after '{_nm(la, names)}' ends"}
        elif wb:
            out = {"frame": wb[0] - a.get("db", 0.0) * fps, "state": MOVED,
                   "says": f"'{_nm(la, names)}' is gone: {a.get('db', 0.0):.1f} s before '{_nm(lb, names)}' starts"}
        else:
            return _by_seconds(t, fps, end, "its steps are gone")
    elif lb:                                               # before the first step
        if wb is None:
            return _by_seconds(t, fps, end, f"its step '{_nm(lb, names)}' is gone")
        if wb[0] <= 1 + TOL:
            out = {"frame": 1.0, "state": MOVED,
                   "says": f"the pause before '{_nm(lb, names)}' is gone: now at the start"}
        else:
            out = {"frame": 1.0 + a.get("g", 0.0) * (wb[0] - 1.0), "state": OK, "says": "before the first step"}
    elif la:                                               # after the last step
        if wa is None:
            return _by_seconds(t, fps, end, f"its step '{_nm(la, names)}' is gone")
        fr = wa[1] + a.get("dt", 0.0) * fps
        out = {"frame": fr, "state": OK, "says": "after the last step"}
        if end is not None:
            if a.get("de", 1e9) * fps <= 2.0:              # it stood at the very end: it stays at the very end
                out["frame"] = max(float(end), wa[1])
                out["says"] = "at the end of the film"
            elif fr > end + TOL:
                out = {"frame": float(end), "state": MOVED, "says": "the film now ends sooner: at its end"}
    else:                                                  # a film without steps then
        return {"frame": frame_at(t, fps), "state": OK, "says": f"at {t:.1f} s", "with": []}
    out["with"] = []
    extra = _covering(win, out["frame"])
    if extra:
        out["state"] = MOVED if out["state"] == OK else out["state"]
        out["says"] += " – a step now runs here: " + ", ".join(f"'{(names or {}).get(i, 'a step')}'" for i in extra)
    return out


def film_stamp(steps: list, end: float) -> str:
    """A print of a film ([(step name, first frame, last frame, what it moves and where to)] and its last frame):
    what a page that shows the film carries, so a note written there can say later whether the film is still the one
    it saw. Version 2 (tester C10): the fourth item – a film whose steps point elsewhere is another film."""
    data = json.dumps([[str(x[0]), round(float(x[1]), 2), round(float(x[2]), 2), str(x[3]) if len(x) > 3 else ""]
                       for x in steps] + [round(float(end), 2)])
    return hashlib.sha256(data.encode("utf-8")).hexdigest()[:16]


def where(note: dict, windows_now, fps: float, end: float | None = None, names: dict | None = None,
          stamp_now: str = "", tos: dict | None = None) -> dict:
    """Where a note stands in the film **now**, and an honest state.

    ``windows_now``: {step id: (first frame, last frame)} of the film's switched-on steps with their times now –
    None when the film is gone; ``end``: its last frame now; ``names``: {step id: name} for the words.
    -> {"state": ok | moved | lost | none, "says": the line a person reads, "f0", "f1" (frames), "t0", "t1"
        (seconds), "with": the ids of the steps it stands in}

    ok = it stands where it was written (the same share of the same step, or the same share of the same pause);
    look = it moved with its step, but the step itself changed since (its length by more than 10 %, or what it moves
    – ``tos``: {step id: what it moves and where to, now}), or a page note lies beyond the film's end;
    moved = it still holds on to a step but something round it changed, and ``says`` says what; lost = its step is
    gone, it kept its seconds; none = no animation any more (a note on the model)."""
    at = note.get("at")
    if not at:
        return {"state": NONE, "says": "a note on the model", "f0": None, "f1": None, "t0": None, "t1": None,
                "with": []}
    if windows_now is None:
        return {"state": NONE, "says": "no animation any more", "f0": None, "f1": None, "t0": None, "t1": None,
                "with": []}
    if at.get("sec"):                                      # written outside the app: it knows seconds only
        f0, f1 = (min(frame_at(t, fps), float(end)) if end is not None else frame_at(t, fps)
                  for t in (at["t0"], at["t1"]))
        same = bool(stamp_now) and at.get("stamp") == stamp_now
        state = OK if same else LOST
        says = (f"at {at['t0']:.1f} s of the film as it was sent out" if same else
                ("the film changed since it was sent out" if at.get("stamp") else
                 "written outside the app, which film it saw is not known") + f": still at {at['t0']:.1f} s")
        if end is not None and frame_at(at["t0"], fps) > float(end) + TOL:          # version 2 (tester C11)
            state = LOOK if same else LOST
            says = f"after the film's end ({at['t0']:.1f} s of {seconds_at(end, fps):.1f} s)" + (
                "" if same else " – and " + says.split(":")[0])
        return {"state": state, "f0": f0, "f1": f1, "t0": round(seconds_at(f0, fps), 3),
                "t1": round(seconds_at(f1, fps), 3), "with": [], "says": says}
    a = _stand(at["a"], at["t0"], windows_now, fps, end, names, tos)
    b = _stand(at["b"], at["t1"], windows_now, fps, end, names, tos) if at.get("b") else None
    state, says = a["state"], a["says"]
    f0, f1 = a["frame"], (b or a)["frame"]
    if b is not None:
        if _RANK[b["state"]] > _RANK[state]:
            state = b["state"]
        if b["says"] != a["says"]:
            says = f"{a['says']} … {b['says']}"
        if f1 < f0 - TOL:
            state = MOVED if state == OK else state
            says += " – its start and end changed places: shown at its start"
            f1 = f0
    if end is not None:
        f0, f1 = min(f0, float(end)), min(f1, float(end))
    f0, f1 = max(1.0, f0), max(1.0, f1)
    return {"state": state, "says": says, "f0": f0, "f1": f1, "t0": round(seconds_at(f0, fps), 3),
            "t1": round(seconds_at(f1, fps), 3), "with": a["with"] + [i for i in (b or {}).get("with", [])
                                                                      if i not in a["with"]]}


def step_links(note: dict) -> list:
    """Every step Link a note's anchors hold (so the caller can resolve them: a renamed id, a gone step)."""
    out = []
    at = note.get("at") or {}
    for key in ("a", "b"):
        a = at.get(key) or {}
        for lk in (a.get("in"), a.get("after"), a.get("before"), *[o.get("in") for o in a.get("also", ())]):
            if lk and not any(lk is x for x in out):
                out.append(lk)
    return out


# ------------------------------------------------------------------------------------------------ the answer

WHATS = ("fix", "later", "ignore")
# the owner's six words -> (what, who). who: "" nobody yet · "me" · "colleague" (with a name) · "ai"
SIX = {"ignore": ("ignore", ""), "fix": ("fix", ""), "keep for later": ("later", ""), "fix yourself": ("fix", "me"),
       "colleague fixes": ("fix", "colleague"), "AI fixes": ("fix", "ai")}
# the card's row of buttons: [I fix it] [Fix ▾] [Later] [Ignore]; ▾ opens: a colleague's name … · the AI
CLICKS = {"ignore": (1, "Ignore (a reason may be typed after it; Enter)"), "fix": (1, "Fix"),
          "keep for later": (1, "Later"), "fix yourself": (1, "I fix it"),
          "colleague fixes": (2, "Fix ▾ > the colleague's name"), "AI fixes": (2, "Fix ▾ > The AI")}


def answer(what: str, who="", reason: str = "") -> dict:
    """The checked body of an answer line. ``who``: "" | "me" | "ai" | {"colleague": name}. Only *fix* has a who."""
    if what not in WHATS:
        raise ValueError(f"an answer is fix, later or ignore – not {what!r}")
    if isinstance(who, dict):
        name = S.clean(who.get("colleague", ""), 60)
        who = {"colleague": name} if name else ""
    elif who not in ("", "me", "ai"):
        raise ValueError(f"who fixes is nobody yet, me, a colleague or the AI – not {who!r}")
    if what != "fix":
        who = ""
    out = {"what": what, "who": who}
    if reason:
        out["reason"] = S.clean(reason, 200)
    return out


def from_word(word: str, colleague: str = "") -> dict:
    """One of the owner's six words as an answer."""
    what, who = SIX[word]
    return answer(what, {"colleague": colleague or "a colleague"} if who == "colleague" else who)


def to_word(ans: dict) -> str:
    """The owner's word for an answer (the other way round: proves nothing is left over or said twice)."""
    who = ans.get("who", "")
    key = (ans["what"], "colleague" if isinstance(who, dict) else who)
    hits = [w for w, v in SIX.items() if v == key]
    if len(hits) != 1:
        raise ValueError(f"no single word for {key}")
    return hits[0]


OPEN, TO_FIX, LATER, IGNORED, FIXING, FIXED, CLOSED = ("open", "to fix", "later", "ignored", "being fixed",
                                                       "fixed – look again", "closed")
STATES = (OPEN, TO_FIX, LATER, IGNORED, FIXING, FIXED, CLOSED)
OPEN_STATES = (OPEN, TO_FIX, FIXING, FIXED)     # what "still open" counts; "later" is said beside it
STATE_TO = ("fixing", "fixed", "not_yet", "closed", "open")


ASK_WORDS = {"later": "keep it for later"}


def may_close(writer_id: str, st: dict, owner_id: str) -> bool:
    """Only who wrote the note, or the owner of the project, closes or ignores it (a rule of manners, not a lock)."""
    return bool(writer_id) and writer_id in (st["w"], owner_id)


def _file_ok(line: dict) -> bool:
    """A line counts only from the file its writer may write: ``<writer id>.frreview``, or a taken-in file whose
    lines the intake stamped with an ``x-`` writer."""
    f, w = line.get("_file"), line.get("w", "")
    if f is None:
        return True                                         # (lines handed over without a file: tests)
    if f.endswith(".frreview"):
        return bool(WRITER_FILE.match(f)) and f == w + ".frreview"
    return f.endswith(".frnotes") and bool(OUTSIDE.match(w))


def _file_why(line: dict) -> str:
    f = line.get("_file") or ""
    if f.endswith(".frreview") and not WRITER_FILE.match(f):
        return NOT_A_NAME
    return "written into a file that is not its writer's"


NOT_A_NAME = "its name is not one the app writes"


def left_out_says(skipped: list) -> str:
    """One line for the list's foot: '1 file left out: its name is not one the app writes · 2 lines left out'."""
    files = {x.get("file") for x in skipped if x["why"] == NOT_A_NAME}
    rest = sum(1 for x in skipped if x["why"] != NOT_A_NAME)
    out = []
    if files:
        out.append(f"{plural(len(files), 'file')} left out: {NOT_A_NAME}")
    if rest:
        out.append(f"{plural(rest, 'line')} left out")
    return " · ".join(out)


def fold_notes(lines: list, owner_id: str = "") -> tuple[dict, list]:
    """Every writer's lines -> ({note id: its state}, [lines left out, each with why]).

    A state: {"id", "note", "w" (its writer), "state", "what", "who", "reason", "fixer", "asks": [{"by", "to",
    "reason"}], "words" (the last "not yet"), "history": [(time, by, what happened)]}."""
    lines = S.fold([d for d in lines if d.get("e") in ("note", "links", "answer", "state")])
    out: dict = {}
    skipped: list = []

    def skip(d, why):
        skipped.append({"id": d.get("id"), "e": d.get("e"), "by": d.get("by", ""), "why": why,
                        "file": d.get("_file", "")})

    rest = []
    for d in lines:
        if not _file_ok(d):
            skip(d, _file_why(d))
            continue
        if d["e"] != "note":
            rest.append(d)
            continue
        nid, w = d["id"], d["w"]
        if not writer_part(w) or id_writer(nid) != writer_part(w):
            skip(d, "the note's id belongs to another writer")
            continue
        if nid in out and out[nid]["file"] != d.get("_file"):
            skip(d, "the note was written in another file – words are changed only where they were written")
            continue
        if nid in out:                                      # the writer's own later line: he changed his words
            out[nid]["note"] = from_line(d)
            out[nid]["history"].append((d.get("t", ""), d.get("by", ""), "changed the words"))
            continue
        out[nid] = {"id": nid, "note": from_line(d), "w": w, "state": OPEN, "what": "", "who": "", "reason": "",
                    "fixer": "", "asks": [], "words": "", "file": d.get("_file"),
                    "history": [(d.get("t", ""), d.get("by", ""), "wrote it")]}
    for d in rest:
        st = out.get(d["id"])
        if st is None:
            skip(d, "about a note that is not there")
            continue
        w, by, t = d["w"], d.get("by", ""), d.get("t", "")
        outside = w.startswith("x-") and w != st["w"]       # a file sent back: it may only suggest on others' notes
        if d["e"] == "links":
            if w != st["w"] or not isinstance(d.get("links"), list):   # version 2 (C4): only an ANSWER reaches
                skip(d, "the links of a note are changed by who wrote it")   # another writer's note
                continue
            st["note"]["links"] = d["links"]
            st["history"].append((t, by, "changed the links"))
        elif d["e"] == "answer":
            try:
                a = answer(d.get("what"), d.get("who", ""), d.get("reason", ""))
            except (ValueError, TypeError, AttributeError) as exc:
                skip(d, str(exc))
                continue
            if outside or (a["what"] in ("ignore", "later") and not may_close(w, st, owner_id)):
                # version 2 (tester C8): "later" takes a note off the open count too, so it asks like ignore / close
                st["asks"].append({"by": by, "to": a["what"], "reason": a.get("reason", "")})
                st["history"].append((t, by, f"asks to {ASK_WORDS.get(a['what'], a['what'])}"))
                continue
            was = st["state"]
            st["what"], st["who"], st["reason"] = a["what"], a["who"], a.get("reason", "")
            st["fixer"] = by if a["who"] == "me" else a["who"].get("colleague", "") if isinstance(a["who"], dict) \
                else "the AI" if a["who"] == "ai" else ""
            st["state"] = {"fix": TO_FIX, "later": LATER, "ignore": IGNORED}[a["what"]]
            st["asks"] = [x for x in st["asks"] if x["to"] != a["what"]]
            st["history"].append((t, by, ("opened again: " if was == CLOSED else "") + f"answered: {to_word(a)}"))
        else:
            to = d.get("to")
            if to not in STATE_TO or outside:
                skip(d, "not a step a note can take" if not outside else "a file sent back cannot move a note on")
                continue
            if to == "fixing" and st["state"] in (OPEN, TO_FIX, LATER):
                st["state"], st["fixer"] = FIXING, S.clean(d.get("fixer", "") or by, 60)
                st["what"] = st["what"] or "fix"
            elif to == "fixed" and st["state"] in (OPEN, TO_FIX, FIXING, LATER):
                st["state"], st["fixer"] = FIXED, S.clean(d.get("fixer", "") or st["fixer"] or by, 60)
                st["what"] = st["what"] or "fix"
            elif to == "not_yet" and st["state"] == FIXED:
                st["state"], st["words"] = TO_FIX, S.clean(d.get("words", ""), 200)
            elif to == "closed" and st["state"] != CLOSED:
                if not may_close(w, st, owner_id):
                    st["asks"].append({"by": by, "to": "close", "reason": S.clean(d.get("words", ""), 200)})
                    st["history"].append((t, by, "asks to close"))
                    continue
                st["state"], st["asks"] = CLOSED, []
            elif to == "open" and st["state"] != OPEN:
                st["state"], st["what"], st["who"], st["fixer"] = OPEN, "", "", ""
            else:
                skip(d, f"'{to}' does not follow '{st['state']}'")
                continue
            st["history"].append((t, by, {"fixing": "started the fix", "fixed": "says it is fixed – look again",
                                         "not_yet": "not yet: " + st["words"], "closed": "closed it",
                                         "open": "opened it again"}[to]))
    return out, skipped


def state_words(st: dict) -> str:
    """The state as a person reads it: 'to fix – Jan', 'ignored: customer wants it this way'."""
    s = st["state"]
    if s in (TO_FIX, FIXING, FIXED) and st["fixer"]:
        s += f" – {st['fixer']}"
    if st["state"] == IGNORED and st["reason"]:
        s += f": {st['reason']}"
    if st["state"] == TO_FIX and st["words"]:
        s += f" (not yet: {st['words']})"
    for a in st["asks"]:
        s += f" · {a['by']} asks to {ASK_WORDS.get(a['to'], a['to'])}" + (f": {a['reason']}" if a["reason"] else "")
    return s


def is_open(st: dict) -> bool:
    return st["state"] in OPEN_STATES


def still_open(states: dict) -> dict:
    """For Make, before the film goes out. Open = no answer yet, to fix, being fixed, or fixed and not looked at
    again; a note kept for later or ignored was decided, a closed one is done."""
    n = sum(1 for st in states.values() if is_open(st))
    later = sum(1 for st in states.values() if st["state"] == LATER)
    says = f"{plural(n, 'note')} still open" if n else "No notes open"
    if later:
        says += f" · {later} kept for later"
    return {"open": n, "later": later, "says": says}


# ------------------------------------------------------------------------------------------------ the index

def link_key(lk: dict) -> tuple:
    """What a thing's row looks its notes up by: its lasting id, or its name while it has none."""
    if lk.get("pid"):                                       # a part: its own late id (its CAD path changes with a rename)
        return (lk.get("kind"), "#" + lk["pid"])
    return (lk.get("kind"), lk["id"]) if lk.get("id") else (lk.get("kind"), "=" + lk.get("name", ""))


def note_things(note: dict, proposed: bool = False) -> list:
    """Every Link a note holds on to: its kept links (``proposed``: those too), the part of its spot, its film and
    the steps it stands in."""
    out = [x["link"] for x in note.get("links", ()) if x.get("state") == "kept" or
           (proposed and x.get("state") == "proposed")]
    if note.get("spot", {}).get("part"):
        out.append(note["spot"]["part"])
    at = note.get("at") or {}
    if at.get("anim"):
        out.append(at["anim"])
    for key in ("a", "b"):
        a = at.get(key) or {}
        if a.get("in"):
            out.append(a["in"])
    seen, uniq = set(), []
    for lk in out:
        k = link_key(lk)
        if k not in seen:
            seen.add(k)
            uniq.append(lk)
    return uniq


def index(states: dict) -> dict:
    """{thing key: [ids of its open notes]} – built once when the notes are read, never per redraw."""
    idx: dict = {}
    for nid, st in states.items():
        if not is_open(st):
            continue
        for lk in note_things(st["note"]):
            idx.setdefault(link_key(lk), []).append(nid)
    return idx


def notes_on(idx: dict, lk: dict) -> list:
    return idx.get(link_key(lk), [])


def row_says(idx: dict, lk: dict) -> str:
    """What a joint's (step's, part's …) row shows: '2 notes', or '' for none."""
    n = len(notes_on(idx, lk))
    return plural(n, "note") if n else ""


# ------------------------------------------------------------------------------------------------ taking a file in

_DATA = re.compile(r"[A-Za-z0-9+/=_-]{200,}")             # a long run without a space: picture or other data
_ID = re.compile(r"[\x20-\x7e]{0,200}\Z")
NOTE_KEYS = ("text", "at", "spot", "links")
MAX_LINKS = 20


def _num(v, lo: float, hi: float):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    return min(hi, max(lo, float(v)))


def _text(v, limit: int, notes: list, what: str) -> str:
    if not isinstance(v, str):
        return ""
    if len(v) > 50 * limit:
        v = v[:50 * limit]
    s = v
    if _DATA.search(s):
        s = _DATA.sub("[data left out]", s)
        notes.append(f"{what}: data left out")
    c = S.clean(s, limit)
    if c != " ".join(s.split()):
        notes.append(f"{what}: cut or cleaned")
    return c


def _link_in(v, notes: list, depth: int = 0):
    if not isinstance(v, dict) or v.get("kind") not in T.KINDS:
        return None
    name = _text(v.get("name", ""), 200, notes, "a link's name")
    lid = v.get("id", "")
    lid = lid if isinstance(lid, str) and _ID.match(lid) else ""
    out = {"kind": v["kind"], "id": lid, "name": name}
    if depth == 0 and v["kind"] == "step" and isinstance(v.get("in"), dict):
        inner = _link_in(v["in"], notes, 1)
        if inner and inner["kind"] == "animation":
            out["in"] = inner
    return out if (name or lid) else None


def _at_in(v, notes: list):
    if not isinstance(v, dict):
        return None
    anim = _link_in(v.get("anim"), notes)
    t0 = _num(v.get("t0"), 0.0, 86400.0)
    if anim is None or anim["kind"] != "animation" or t0 is None:
        return None
    t1 = _num(v.get("t1"), 0.0, 86400.0)
    t1 = t0 if t1 is None or t1 < t0 else t1
    at = {"anim": anim, "t0": round(t0, 3), "t1": round(t1, 3)}
    step = _link_in(v.get("step"), notes)
    f0, f1 = _num(v.get("f0"), 0.0, 1.0), _num(v.get("f1"), 0.0, 1.0)
    if step is not None and step["kind"] == "step" and f0 is not None:
        step.setdefault("in", anim)
        at["a"] = {"in": step, "f": f0}
        if t1 > t0:
            at["b"] = {"in": step, "f": f1 if f1 is not None else f0}
        at["step"], at["f0"], at["f1"] = step, f0, f1 if f1 is not None else f0
    else:                                                  # the page knew only the seconds
        at["sec"] = True
        at["a"] = {"after": None, "before": None, "g": 0.0}
        if t1 > t0:
            at["b"] = {"after": None, "before": None, "g": 0.0}
        if isinstance(v.get("stamp"), str) and re.match(r"[0-9a-f]{8,64}\Z", v["stamp"]):
            at["stamp"] = v["stamp"]
    cam = _link_in(v.get("camera"), notes)
    if cam is not None and cam["kind"] == "camera":
        at["camera"] = cam
    return at


def _safe_name(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:30]
    return s or "someone"


def _time(v, now: str) -> str:
    if isinstance(v, str) and re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,6})?Z\Z", v) and v <= now:
        return v
    return now


def take_in(folder: str, path: str, seen: dict | None = None) -> dict:
    """Take a ``.frnotes`` file a colleague sent back into the review folder ``folder``.

    Reads ``path`` and writes at most ONE new file, ``<folder>/in/<name>-<date>-<hash>.frnotes``, made again from the
    checked values (never the file's own bytes). It opens nothing else, follows no path a field names, and has no
    scene: it cannot change the project. ``seen``: {note id: highest counter seen} of the folder (``Store._seen``),
    so an answer in the file counts as given now.
    -> {"ok", "says", "file", "writer": Who, "notes", "answers", "refused": [{"row", "why"}], "cleaned": [...]}"""
    rep = {"ok": False, "says": "", "file": "", "writer": None, "notes": 0, "answers": 0, "refused": [], "cleaned": []}
    try:
        size = os.path.getsize(path)
    except OSError:
        rep["says"] = "The notes file could not be read"
        return rep
    if size > S.MAX_IN_BYTES:
        rep["says"] = (f"Not taken in: the file is {size / 1e6:.1f} MB – a notes file holds words only and is at most "
                       f"{S.MAX_IN_BYTES / 1e6:.0f} MB")
        return rep
    try:
        with open(path, "rb") as fh:
            raw = fh.read(S.MAX_IN_BYTES + 1)
    except OSError:
        rep["says"] = "The notes file could not be read"
        return rep
    # version 2 (tester C6 / C7): the real place of "in" – a link, a file, or a place outside the review folder is
    # refused before anything is written
    ind = os.path.join(folder, "in")
    real, home = os.path.realpath(ind), os.path.realpath(folder)
    if (os.path.islink(ind) or (os.path.lexists(ind) and not os.path.isdir(ind)) or not os.path.isdir(home)
            or os.path.dirname(real) != home):
        rep["says"] = "Could not take in: the folder 'in' is not a normal folder"
        return rep
    now = S.now()
    seen = dict(seen or {})
    writer, own, lines = None, {}, []
    file_stamp = ""                                       # the file's own print: its random stamp, else its bytes
    for i, row in enumerate(raw.split(b"\n")):
        if not row.strip():
            continue

        def refuse(why, i=i):
            if len(rep["refused"]) < 50:
                rep["refused"].append({"row": i + 1, "why": why})
            rep["refused_n"] = rep.get("refused_n", 0) + 1

        try:
            d = json.loads(row.decode("utf-8"))
        except Exception:                                  # broken JSON, broken text, nesting too deep
            refuse("not a readable line")
            continue
        if not isinstance(d, dict):
            refuse("not a readable line")
            continue
        e = d.get("e")
        if e not in S.NOTES_ONLY:
            refuse(f"a notes file holds notes and answers only – not '{S.clean(e, 20)}'")
            continue
        if writer is None:
            by = _text(d.get("by", ""), 60, [], "") or "Someone"
            claimed = d.get("w") if isinstance(d.get("w"), str) and d.get("w") else ""
            # version 2 (tester C1): the writer is the page's token AND the name – two people on one page are two
            token = claimed
            writer = {"id": "x-" + hashlib.sha256((claimed + "\n" + by).encode("utf-8", "replace")).hexdigest()[:10],
                      "name": f"{by} (file)"}
            sv = d.get("sv")
            file_stamp = sv if isinstance(sv, str) and re.match(r"[0-9a-f]{8,64}\Z", sv) else \
                "b" + hashlib.sha256(raw).hexdigest()[:24]
        notes: list = []
        nid = d.get("id")
        if not isinstance(nid, str) or not nid or len(nid) > 200:
            refuse("no id")
            continue
        if e == "note":
            if rep["notes"] >= S.MAX_IN_NOTES:
                refuse(f"more than {S.MAX_IN_NOTES} notes in one file")
                continue
            text = _text(d.get("text", ""), S.MAX_TEXT, notes, "the words")
            if not text:
                refuse("a note without words")
                continue
            # version 2 (tester C1–C3): the id is made of the FILE too – two files never share one, the same file
            # gives the same ids again, and a second note with one id inside a file keeps its own (its row added)
            key = "\n".join((token, file_stamp, nid) + ((str(i),) if nid in own else ()))
            new = f'n-{writer_part(writer["id"])}-{hashlib.sha256(key.encode("utf-8", "replace")).hexdigest()[:12]}'
            body = {"text": text, "from": "colleague", "who": writer, "when": _time(d.get("t"), now), "links": []}
            at = _at_in(d.get("at"), notes)
            if at is not None:
                body["at"] = at
            sp = d.get("spot")
            if isinstance(sp, dict):
                part = _link_in(sp.get("part"), notes)
                loc = sp.get("local")
                loc = [_num(x, -1e4, 1e4) for x in loc] if isinstance(loc, list) and len(loc) == 3 else None
                if part is not None and part["kind"] in ("part", "assembly") and loc and None not in loc:
                    body["spot"] = {"part": part, "local": loc}
            for x in (d.get("links") if isinstance(d.get("links"), list) else [])[:MAX_LINKS]:
                lk = _link_in(x.get("link") if isinstance(x, dict) else None, notes)
                if lk is not None:
                    body["links"].append({"link": lk, "state": x.get("state") if x.get("state") in LINK_STATES
                                          else "kept"})
            left = sorted(k for k in d if k not in NOTE_KEYS + ("e", "id", "n", "t", "w", "by", "sv"))
            if left:
                notes.append("left out: " + ", ".join(S.clean(k, 20) for k in left[:6]))
            own.setdefault(nid, new)                       # (an answer in the file means the first of them)
            n = seen.get(new, 0) + 1
            seen[new] = n
            lines.append({"e": "note", "id": new, "n": n, "t": body["when"], "w": writer["id"],
                          "by": writer["name"], **body})
            rep["notes"] += 1
        else:
            target = own.get(nid, nid)
            if not re.match(r"n-[0-9a-z-]{4,60}\Z", target):
                refuse("an answer to something that is not a note")
                continue
            try:
                a = answer(d.get("what"), d.get("who", ""), _text(d.get("reason", ""), 200, notes, "the reason"))
            except (ValueError, TypeError, AttributeError):
                refuse("not an answer (fix, later or ignore)")
                continue
            n = seen.get(target, 0) + 1
            seen[target] = n
            lines.append({"e": "answer", "id": target, "n": n, "t": _time(d.get("t"), now), "w": writer["id"],
                          "by": writer["name"], **a})
            rep["answers"] += 1
        if notes:
            rep["cleaned"].append({"row": i + 1, "what": "; ".join(dict.fromkeys(notes))})
    rep["writer"] = writer
    left_out = rep.get("refused_n", 0)
    if not lines:
        rep["says"] = "Not taken in: the file holds no notes" + (f" ({plural(left_out, 'line')} left out)"
                                                                 if left_out else "")
        return rep
    data = "".join(json.dumps(ln, ensure_ascii=False, separators=(",", ":")) + "\n" for ln in lines).encode("utf-8")
    # the file's print: what it says, not the counters and the "now" the intake gave it – so the same file sent or
    # dropped in twice is known again
    same = [{k: v for k, v in ln.items() if k != "n" and not (k in ("t", "when") and v == now)} for ln in lines]
    digest = hashlib.sha256(json.dumps(same, sort_keys=True).encode("utf-8")).hexdigest()[:8]
    try:
        os.makedirs(ind, exist_ok=True)
    except OSError:
        rep["says"] = "Could not take in: the folder 'in' is not a normal folder"
        return rep
    name = f'{_safe_name(writer["name"].replace("(file)", ""))}-{now[:10]}-{digest}.frnotes'
    dst = os.path.join(ind, name)
    if os.path.islink(ind) or os.path.dirname(os.path.realpath(dst)) != os.path.join(home, "in"):
        rep["says"] = "Could not take in: the folder 'in' is not a normal folder"
        return rep
    who = writer["name"].replace(" (file)", "")
    if any(n.endswith(f"-{digest}.frnotes") for n in os.listdir(ind)):
        rep.update(ok=True, file=name, says=f"These notes of {who} were taken in before – nothing new")
        return rep
    with open(dst, "xb") as fh:
        fh.write(data)
    rep.update(ok=True, file=name)
    rep["says"] = (f"Taken in from {who}: {plural(rep['notes'], 'note')}"
                   + (f" and {plural(rep['answers'], 'answer')}" if rep["answers"] else "")
                   + (f" · {plural(left_out, 'line')} left out" if left_out else "")
                   + (f" · {plural(len(rep['cleaned']), 'line')} cleaned" if rep["cleaned"] else ""))
    return rep


def page_file(path: str, who_name: str, token: str, notes: list, answers=(), stamp: str = "") -> str:
    """Write a ``.frnotes`` file as the film or 3D page's "Save my notes" would (C4 b): names and seconds only.

    ``notes``: [{"id", "text", "anim" (name), "t0", "t1", "part" (name), "links": [(kind, name)]}]."""
    rows = []
    sv = uuid.uuid4().hex[:16]              # this save's own random stamp (version 2): on every line, so two saves
    for i, n in enumerate(notes):           # from one page – two people, or one person twice – never share an id
        d = {"e": "note", "id": n.get("id", f"p{i + 1}"), "n": 1, "t": S.now(), "w": token, "by": who_name,
             "sv": sv, "text": n["text"]}
        if n.get("anim"):
            d["at"] = {"anim": {"kind": "animation", "id": "", "name": n["anim"]}, "t0": n.get("t0", 0.0),
                       "t1": n.get("t1", n.get("t0", 0.0))}
            if stamp:
                d["at"]["stamp"] = stamp
        if n.get("part"):
            d["spot"] = {"part": {"kind": "part", "id": "", "name": n["part"]}, "local": [0.0, 0.0, 0.0]}
        d["links"] = [{"link": {"kind": k, "id": "", "name": nm}, "state": "kept"} for k, nm in n.get("links", ())]
        rows.append(d)
    for a in answers:
        rows.append({"e": "answer", "id": a["id"], "n": 1, "t": S.now(), "w": token, "by": who_name,
                     "what": a["what"], "who": a.get("who", ""), "reason": a.get("reason", "")})
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for d in rows:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    return path


# ------------------------------------------------------------------------------------------------ the list

def _clock(t) -> str:
    return "" if t is None else f"{int(t // 60)}:{t % 60:04.1f}"


def list_rows(states: dict, where_by: dict | None = None, gone: dict | None = None, only_open: bool = False) -> list:
    """The notes as rows for a meeting: names, never ids. ``where_by``: {note id: ``where``'s answer} (else the
    seconds when written); ``gone``: {note id: [lines about things that are gone]}."""
    rows = []
    for nid, st in states.items():
        if only_open and not is_open(st):
            continue
        n = st["note"]
        at = n.get("at") or {}
        w = (where_by or {}).get(nid)
        t0, t1 = (w["t0"], w["t1"]) if w and w.get("t0") is not None else (at.get("t0"), at.get("t1"))
        when = ""
        if at:
            when = _clock(t0) + (f" – {_clock(t1)}" if t1 is not None and t0 is not None and t1 > t0 + 0.05 else "")
            when += f' in "{at["anim"].get("name", "")}"'
            step = (at.get("a") or {}).get("in")
            if step:
                when += f', during "{step.get("name", "")}"'
            if w and w["state"] != OK:
                when += f" ({w['says']})"
        things = [T.words(lk) for lk in note_things(n) if lk.get("kind") not in ("animation",)
                  and not (lk.get("kind") == "step" and (at.get("a") or {}).get("in") is not None
                           and lk.get("id") == at["a"]["in"].get("id"))]
        rows.append({"open": is_open(st), "t": t0 if t0 is not None else 1e9, "state": state_words(st),
                     "when": when or "on the model", "text": n.get("text", ""),
                     "by": n.get("by", {}).get("name", ""), "date": str(n.get("when", ""))[:10],
                     "from": n.get("from", "me"), "things": things, "gone": (gone or {}).get(nid, [])})
    rows.sort(key=lambda r: (not r["open"], r["t"]))
    for i, r in enumerate(rows):
        r["no"] = i + 1
    return rows


def _from_words(origin: str) -> str:
    if origin.startswith("app:"):
        return "the app's own remark"
    if origin.startswith("ai:"):
        return "a remark by the AI"
    return ""


def as_text(rows: list, title: str, head: str = "") -> str:
    """The list as plain text (to copy into a mail or print)."""
    out = [title, "=" * len(title)]
    if head:
        out.append(head)
    out.append("")
    for r in rows:
        src = _from_words(r["from"])
        out.append(f"{r['no']}. [{r['state']}]  {r['when']}")
        out.append(f"   {r['text']}")
        out.append(f"   – {r['by']}, {r['date']}" + (f" ({src})" if src else ""))
        if r["things"]:
            out.append("   About: " + "; ".join(r["things"]))
        for g in r["gone"]:
            out.append(f"   ! {g}")
        out.append("")
    return "\n".join(out)


def as_html(rows: list, title: str, head: str = "") -> str:
    """The list as one small page without scripts: opens in any browser, prints on paper."""
    e = html.escape
    body = []
    for r in rows:
        src = _from_words(r["from"])
        body.append(
            f'<tr class="{"o" if r["open"] else "d"}"><td>{r["no"]}</td><td>{e(r["state"])}</td><td>{e(r["when"])}'
            f'</td><td><p>{e(r["text"])}</p><p class="s">{e(r["by"])}, {e(r["date"])}'
            + (f" · {e(src)}" if src else "") + "</p>"
            + (f'<p class="s">About: {e("; ".join(r["things"]))}</p>' if r["things"] else "")
            + "".join(f'<p class="g">{e(g)}</p>' for g in r["gone"]) + "</td></tr>")
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{e(title)}</title><style>"
            "body{font:15px/1.45 system-ui,sans-serif;margin:24px;color:#1b1f23}h1{font-size:20px;margin:0 0 4px}"
            "table{border-collapse:collapse;width:100%;margin-top:14px}td,th{border-top:1px solid #c9ced3;padding:7px "
            "8px;vertical-align:top;text-align:left}p{margin:0 0 3px}.s{color:#59636e;font-size:13px}"
            ".g{color:#a4281b;font-size:13px}.d td{color:#59636e}"
            "@media(max-width:600px){td:nth-child(3){display:none}}</style></head><body>"
            f"<h1>{e(title)}</h1><p class=\"s\">{e(head)}</p><table><thead><tr><th>#</th><th>State</th><th>Moment"
            "</th><th>Note</th></tr></thead><tbody>" + "".join(body) + "</tbody></table></body></html>\n")
