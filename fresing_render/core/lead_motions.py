"""Lead motions (task 0309): one slider per machine function, no Blender.

A **lead motion** ("Boom up", "Outriggers", "Table X travel") moves several joints from one slider, 0 … 100 %. Each of
its **rows** names a joint and says

* its value at 0 % and at 100 % (the joint's own units inside the app: radians for a rotate joint, metres for a slide),
* the **window** of the slider in which it moves (starts at %, ends at %): outside the window it stands at its start or
  end value, so one slider can do things in order (outriggers out over 0–40 %, then the boom up over 30–100 %),
* its **easing** inside that window (smooth, constant speed, slow start, slow stop – the same four as an animation step).

Everything here is plain numbers so the web page (task 0310) can play the same thing: ``to_data`` gives per lead motion
per joint the values at the slider positions, nothing that needs Blender to work out.

Rules (written down in the guide's "Lead motions"):

* **Two lead motions on one joint:** a joint may sit in several lead motions. The last one moved wins: moving a slider
  sets its joints, the other lead motion's slider stays where it was and the menu says "moved by …" next to it
  (``moved_by``).
* **Stages** ("Order the joints"): rows get a stage number 1, 2, 3 …; ``stage_windows`` gives stage k of n the window
  (k−1)/n … k/n of the slider, widened by an overlap so the stages flow into each other.

**Lead motions made of lead motions** (task 0572a, study 0572, the owner's picks 7 Dec 2026). A row may run another
lead motion instead of one joint – a **child row** (``ChildRow``): which lead motion (``child``, by name), which part of
its own range (``child_from`` → ``child_to`` %: 0 → 100 the whole way, 0 → 60 part of it, 100 → 0 backwards), its
window on the parent's slider (``start`` … ``end``) and its easing (LINEAR for a new one, so the child moves as its own
slider moves it). The functions that work a composite out take ``lib``: a dict {name: lead motion}, a list of lead
motions or a function name → lead motion (None when there is none); without ``lib`` – or with no child rows – every
function gives today's answer. The rules, the same in the app, in an animation step and on the 3D page:

1. **Where a child stands.** Before its window a child stands at its "from", after it at its "to"; inside it at
   from + (to − from) × the window's share (eased) – exactly as a joint row holds its start and end value.
2. **Two rows on one joint – the bar that started last has it.** Per joint, the rows are taken in the order their
   windows start (then in row order); the row whose window started last at or before the slider sets the joint; before
   any of them has started, the first one does. A child row counts with the PARENT row's window start, and gives one
   value per joint: its own answer by these same rules. So a joint holds the end value of the last row that moved it
   until the next row's window starts; if that row does not start where the joint stands, the joint jumps there.
   ``overlaps`` and ``jumps`` say so in words, ``put_after`` gives the windows for "Put it after".
3. **Inside each other: at most ``MAX_DEPTH`` (4) lead motions, the top one counted.** A lead motion that would end up
   running itself is refused with words (``can_hold``). When playing, a missing child, a loop or a 5th level is skipped –
   never an error, never a hang (a file may hold a loop anyway).
4. Within a child its own rows keep these rules.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import real_speed

EASINGS = ("SMOOTH", "LINEAR", "EASE_IN", "EASE_OUT", "MACHINE")
SAME = 1e-6                   # rad or m: a joint "did not move" (a pose or a recording that differs by less)
SECONDS = 4.0                 # a play-through, when the lead motion names none


def ease(kind: str, p: float) -> float:
    """The share 0 … 1 of a move at progress p (0 … 1), as animation steps ease (``animation.ease``)."""
    p = min(max(p, 0.0), 1.0)
    if kind == "LINEAR":
        return p
    if kind == "EASE_IN":
        return 1.0 - math.cos(p * math.pi / 2)
    if kind == "EASE_OUT":
        return math.sin(p * math.pi / 2)
    if kind == "MACHINE":
        return real_speed.machine(p)
    return 0.5 - 0.5 * math.cos(math.pi * p)


@dataclass
class Row:
    joint: str
    v0: float                 # the joint's value at the window's start (rad / m)
    v1: float                 # … at its end
    start: float = 0.0        # the slider position (%) where this joint starts to move
    end: float = 100.0        # … where it has arrived
    easing: str = "SMOOTH"
    stage: int = 1


@dataclass
class LeadMotion:
    name: str
    rows: list = field(default_factory=list)
    seconds: float = SECONDS
    description: str = ""
    stops: list = field(default_factory=list)     # named stops (``Stop``), task 0572a: the user's marks
    in_menu: bool = True                          # shown in the top bar's drop-down (task 0572a, pick 9)


def window(row: Row) -> tuple[float, float]:
    """The row's window in %, in order and inside 0 … 100."""
    a = min(max(float(row.start), 0.0), 100.0)
    b = min(max(float(row.end), 0.0), 100.0)
    return (a, b) if a <= b else (b, a)


def share(row: Row, pct: float) -> float:
    """How far the row's joint is between its 0 % and 100 % values (0 … 1) when the slider stands at ``pct``."""
    a, b = window(row)
    pct = min(max(float(pct), 0.0), 100.0)
    if b - a < 1e-9:                                   # a window of no width: a jump at that point
        return 1.0 if pct >= b else 0.0
    return ease(row.easing, (pct - a) / (b - a))


def value(row: Row, pct: float) -> float:
    """The joint's value (rad / m) at slider position ``pct`` (%)."""
    s = share(row, pct)
    return row.v0 + (row.v1 - row.v0) * s


def values(lm, pct: float, lib=None) -> dict:
    """{joint: value} at slider position ``pct``. A joint named on two rows (two windows of one lead motion, e.g. out
    and back again) takes the row whose window started last before ``pct`` – the row further along wins. Child rows
    (task 0572a) are worked out through ``lib`` (rules 1–4 at the top); without ``lib`` they are left out."""
    return _values(lm, pct, _lookup(lib), (_name(lm),))


def _values(lm, pct, look, path) -> dict:
    out: dict = {}
    for a, _i, j, v in sorted(_contributions(lm, pct, look, path), key=lambda c: (c[0], c[1])):
        if j in out and a > pct + 1e-9:
            continue                                   # a later window that has not started: the earlier row holds
        out[j] = v
    return out


def _contributions(lm, pct, look, path) -> list:
    """[(window start, row index, joint, value)] of every row at ``pct``; a child row gives one entry per joint its
    child sets (its own answer), all with the parent row's window start (rule 2)."""
    out = []
    for i, r in enumerate(_rows(lm)):
        a = window(r)[0]
        if not is_child(r):
            out.append((a, i, r.joint, value(r, pct)))
            continue
        c = _child(r, look, path)
        if c is None:
            continue                                   # missing, a loop or too deep: skipped (refused when edited)
        for j, v in _values(c, child_position(r, pct), look, path + (r.child,)).items():
            out.append((a, i, j, v))
    return out


def _rows(lm):
    return lm.rows if hasattr(lm, "rows") else lm


def joints_of(lm, lib=None) -> list:
    """The joint names a lead motion moves, in row order, each once (a child row's: its child's, through ``lib``)."""
    return _joints_of(lm, _lookup(lib), (_name(lm),))


def joint_owners(lm, lib=None) -> dict:
    """{joint name: the lead motion whose own row names it} over what ``lm`` plays – the first met in row order (task
    0695: a Build's "left out" line names the lead motion the row is in)."""
    out: dict = {}
    look = _lookup(lib)

    def walk(m, path):
        for r in _rows(m):
            if not is_child(r):
                out.setdefault(r.joint, path[-1])
            else:
                c = _child(r, look, path)
                if c is not None:
                    walk(c, path + (r.child,))
    walk(lm, (_name(lm),))
    return out


def _joints_of(lm, look, path) -> list:
    seen: list = []
    for r in _rows(lm):
        if not is_child(r):
            names = [r.joint]
        else:
            c = _child(r, look, path)
            names = _joints_of(c, look, path + (r.child,)) if c is not None else []
        for n in names:
            if n not in seen:
                seen.append(n)
    return seen


def position_of(lm, current: dict, tol: float = 1e-5, lib=None) -> float | None:
    """The slider position at which every joint of ``lm`` has the value in ``current`` ({joint: value}), or None when
    no position fits (another lead motion or a hand moved one of them since). Tried at 0.1 % steps, then refined."""
    names = [n for n in joints_of(lm, lib) if n in current]
    if not names:
        return None

    def err(p):
        v = values(lm, p, lib)
        return max(abs(v[n] - current[n]) for n in names)

    best = min((i / 10.0 for i in range(1001)), key=err)
    lo, hi = max(0.0, best - 0.1), min(100.0, best + 0.1)
    for _ in range(40):                                # golden-free refinement: a few bisections of the error
        m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if err(m1) <= err(m2):
            hi = m2
        else:
            lo = m1
    p = (lo + hi) / 2
    scale = max([1.0] + [abs(r.v1 - r.v0) for r in _rows(lm) if not is_child(r)]
                + (list(_spans(lm, lib).values()) if _has_children(lm) else []))
    return p if err(p) <= tol * scale else None


def moved_by(lm_name: str, joint_names, last_moved: list) -> str:
    """The lead motion that moved one of these joints after ``lm_name`` (the newest first in ``last_moved``, a list of
    (lead motion name, its joints)), or ''."""
    mine = set(joint_names)
    for name, js in last_moved:
        if name == lm_name:
            return ""
        if mine & set(js):
            return name
    return ""


# ---------------------------------------------------------------------------
# making rows
# ---------------------------------------------------------------------------

def rows_between(start: dict, end: dict, order=None, tol: float = SAME) -> list:
    """Rows for every joint whose value differs between two states ({joint: value}): from two poses, or from a
    recording (Set start … Set end). ``order``: joint names in the order the rows should come (the joint list)."""
    names = [n for n in (order or sorted(set(start) | set(end))) if n in start or n in end]
    rows = []
    for n in names:
        a, b = float(start.get(n, 0.0)), float(end.get(n, 0.0))
        if abs(a - b) > tol:
            rows.append(Row(n, a, b))
    return rows


def stage_windows(stages, overlap: float = 10.0) -> list:
    """The windows (start %, end %) for rows in these stages (1, 2, 3 …; the numbers need not follow each other): the
    stages share the slider in order, each one ``overlap`` % into its neighbours so the motion flows on."""
    order = sorted(set(int(s) for s in stages))
    n = len(order)
    if n == 0:
        return []
    width = 100.0 / n
    out = []
    for s in stages:
        k = order.index(int(s))
        a = max(0.0, k * width - (overlap / 2 if k > 0 else 0.0))
        b = min(100.0, (k + 1) * width + (overlap / 2 if k < n - 1 else 0.0))
        out.append((round(a, 3), round(b, 3)))
    return out


# ---------------------------------------------------------------------------
# playing and animating
# ---------------------------------------------------------------------------

def play_target(position: float) -> float:
    """▶ plays to 100 %; at (or near) 100 % it plays back to 0 %."""
    return 0.0 if position >= 99.95 else 100.0


def play_position(p_from: float, p_to: float, seconds: float, t: float, easing: str = "LINEAR") -> float:
    """The slider position ``t`` seconds into a play-through from ``p_from`` to ``p_to`` over ``seconds`` (the full
    0 → 100 % takes ``seconds``; a shorter way less)."""
    span = abs(p_to - p_from) / 100.0 * max(1e-6, seconds)
    if span <= 1e-9:
        return p_to
    return p_from + (p_to - p_from) * ease(easing, t / span)


def step_position(p_from: float, p_to: float, easing: str, progress: float) -> float:
    """The slider position of a Lead motion step at progress 0 … 1 of its time."""
    return p_from + (p_to - p_from) * ease(easing, progress)


def step_values(lm, p_from: float, p_to: float, easing: str, progress: float, lib=None) -> dict:
    """{joint: value} of a Lead motion step at progress 0 … 1: the same values the slider gives at that position."""
    return values(lm, step_position(p_from, p_to, easing, progress), lib)


def _spans(lm, lib=None) -> dict:
    """{joint: how far its rows move it} (at least 1e-6): a joint's distance off the lead motion counted in its own
    travel, so a slide in metres and a turn in radians weigh the same. A child row: how far it moves each of its
    joints over the part of the child's range it runs."""
    out: dict = {}
    look = _lookup(lib)
    for r in _rows(lm):
        if not is_child(r):
            out[r.joint] = max(out.get(r.joint, 0.0), abs(r.v1 - r.v0))
            continue
        for j, (lo, hi) in _moves(r, look, (_name(lm),), keep_still=True).items():
            out[j] = max(out.get(j, 0.0), hi - lo)
    return {n: max(v, 1e-6) for n, v in out.items()}


def start_from(lm, current: dict, near: float = 0.0, tol: float = SAME, lib=None) -> tuple[float, dict]:
    """Task 0460 (B4 row 3): a Lead motion step "From where it is" starts where the joints ARE ({joint: value}, as
    the steps before it left them), not where the slider was. Returns (slider %, {joint: offset}): the slider
    position whose values fit the joints best (the largest distance counted in each joint's own travel; of equal
    fits the one nearest ``near``) and, for every joint that still stands off the lead motion there by more than
    ``tol``, how far (current − lead motion's value). The step eases those offsets away over its time
    (``step_values_from``): no joint jumps when the step starts."""
    names = [n for n in joints_of(lm, lib) if n in current]
    if not names:
        return float(near), {}
    span = _spans(lm, lib)

    def err(p):
        v = values(lm, p, lib)
        return max(abs(v[n] - current[n]) / span[n] for n in names)

    def key(p):
        return (round(err(p), 9), abs(p - near))

    best = min([i / 10.0 for i in range(1001)] + [min(max(float(near), 0.0), 100.0)], key=key)
    lo, hi = max(0.0, best - 0.1), min(100.0, best + 0.1)
    for _ in range(40):
        m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if err(m1) <= err(m2):
            hi = m2
        else:
            lo = m1
    p = (lo + hi) / 2 if err((lo + hi) / 2) < err(best) - 1e-12 else best
    v = values(lm, p, lib)
    off = {n: current[n] - v[n] for n in names if abs(current[n] - v[n]) > tol}
    return p, off


def step_values_from(lm, p_from: float, p_to: float, easing: str, progress: float, offsets: dict,
                     lib=None) -> dict:
    """``step_values`` plus the start's offsets (``start_from``), eased away with the step: at progress 0 every joint
    stands where it was, at 1 exactly where the slider puts it."""
    out = step_values(lm, p_from, p_to, easing, progress, lib)
    if offsets:
        rest = 1.0 - ease(easing, progress)
        for n, d in offsets.items():
            if n in out:
                out[n] += d * rest
    return out


def show_every_function(names_and_seconds, start: float = 0.0, gap: float = 0.5, leave_out=()) -> list:
    """The steps of "Show every function": each lead motion out (0 → 100 %) and back (100 → 0 %), one after another.
    Returns (name, from %, to %, start s, seconds). ``leave_out``: names not played (task 0572a: lead motions whose
    "Show in the menu" is off – ``not_in_menu``)."""
    t = float(start)
    out = []
    skip = set(leave_out or ())
    for name, seconds in names_and_seconds:
        if name in skip:
            continue
        sec = max(0.1, float(seconds) or SECONDS)
        out.append((name, 0.0, 100.0, round(t, 3), sec))
        t += sec
        out.append((name, 100.0, 0.0, round(t, 3), sec))
        t += sec + gap
    return out


def there_and_back(steps, busy=(), at_rest: float = 0.5) -> list:
    """"And back again" (task 0852e): the steps that take every lead motion back to where the film found it.

    ``steps``: the film's Lead motion steps in time order, (name, from %, to %, start s, seconds, easing). ``busy``:
    (start, end) of everything else that moves the machine. Returns (name, to %, start s, seconds, easing), each going
    on from where its lead motion is: the same steps mirrored in time (the last one out is the first one back, two that
    ran together run together), starting where the last movement ends. A lead motion that is back already is left out,
    and a pause of the way out in which something else moved is not waited for again."""
    out: list = []                                       # [name, from, to, start, end, easing] not gone back yet
    for name, a, b, start, seconds, easing in steps:
        end = start + seconds
        for k in range(len(out) - 1, -1, -1):
            n, p0, p1, t0, t1, _e = out[k]
            if n != name or abs(p1 - a) > at_rest or (b - a) * (p1 - p0) >= 0.0:
                continue                                 # (only a step the other way from there undoes it)
            if abs(b - p0) <= at_rest or (b - p0) * (p1 - p0) < 0.0:
                del out[k]                               # all of it undone, maybe an earlier one too
                a = p0
                if abs(b - p0) <= at_rest:
                    break
                continue
            share = (b - p0) / (p1 - p0)                 # back part of the way: only the rest is left to undo
            out[k][2], out[k][3] = b, t1 - (t1 - t0) * share
            a = b
            break
        if abs(b - a) > at_rest:
            out.append([name, a, b, start, end, easing])
    if not out:
        return []
    out.sort(key=lambda x: x[3])
    last = max(x[4] for x in out)
    spans: list = []                                     # when the steps to undo ran, joined
    for _n, _a, _b, t0, t1, _e in out:
        if spans and t0 <= spans[-1][1] + 1e-6:
            spans[-1][1] = max(spans[-1][1], t1)
        else:
            spans.append([t0, t1])
    gaps = [(g0, g1) for (_x, g0), (g1, _y) in zip(spans, spans[1:]) if any(b0 < g1 and b1 > g0 for b0, b1 in busy)]
    begin = max([last] + [b1 for _b0, b1 in busy])
    plan = []
    for name, a, _b, t0, t1, easing in out:
        wait = last - t1 - sum(g1 - g0 for g0, g1 in gaps if g0 >= t1 - 1e-6)
        plan.append((name, a, round(begin + wait, 3), t1 - t0, _MIRROR.get(easing, easing)))
    plan.sort(key=lambda x: x[2])
    return plan


def samples(lm, n: int = 21, lib=None) -> dict:
    """{joint: [value at 0 %, …, at 100 %]} at n even positions (the web page's clip, task 0310)."""
    n = max(2, int(n))
    out: dict = {j: [] for j in joints_of(lm, lib)}
    for i in range(n):
        v = values(lm, 100.0 * i / (n - 1), lib)
        for j in out:
            out[j].append(v[j])
    return out


def _key_data(k):
    return list(k) if isinstance(k, tuple) else k


def _key_read(k):
    return tuple(k) if isinstance(k, list) else str(k)


def to_data(lm) -> dict:
    """A lead motion as plain data (saved next to a web export, task 0310). Task 0572a: a child row as {"kind": "LEAD",
    "child", "from", "to", "start", "end", "easing", "stage"}; "stops" and "in_menu" only when they say something (a
    lead motion of joint rows without them gives exactly today's data). Task 0609: a ``Sequence``'s **events** as
    "events": [{"at", "name", "data"}] ("data" only when it holds something) – written only when there are any, so
    data without events is exactly what it was."""
    rows = []
    for r in _rows(lm):
        if is_child(r):
            rows.append({"kind": "LEAD", "child": _key_data(r.child), "from": float(r.child_from),
                         "to": float(r.child_to), "start": r.start, "end": r.end, "easing": r.easing,
                         "stage": int(r.stage)})
        else:
            rows.append({"joint": _key_data(r.joint), "v0": r.v0, "v1": r.v1, "start": r.start, "end": r.end,
                         "easing": r.easing, "stage": int(r.stage)})
    d = {"name": _key_data(lm.name), "seconds": float(lm.seconds), "description": getattr(lm, "description", ""),
         "rows": rows}
    stops = getattr(lm, "stops", None) or []
    if stops:
        d["stops"] = [{"name": st.name, "at": float(st.at)} for st in stops]
    if not getattr(lm, "in_menu", True):
        d["in_menu"] = False
    events = getattr(lm, "events", None) or []
    if events:
        d["events"] = [dict({"at": float(e.at), "name": str(e.name)}, **({"data": dict(e.data)} if e.data else {}))
                       for e in events]
    return d


def from_data(d: dict):
    """The lead motion ``to_data`` wrote. Data that holds "events" (task 0609) reads back as a ``Sequence`` with them;
    data without reads as before, a ``LeadMotion``."""
    rows = []
    for r in d.get("rows", ()):
        if r.get("kind") == "LEAD":
            rows.append(ChildRow(_key_read(r["child"]), float(r.get("start", 0.0)), float(r.get("end", 100.0)),
                                 float(r.get("from", 0.0)), float(r.get("to", 100.0)), str(r.get("easing", "LINEAR")),
                                 int(r.get("stage", 1))))
        else:
            rows.append(Row(_key_read(r["joint"]), float(r["v0"]), float(r["v1"]), float(r.get("start", 0.0)),
                            float(r.get("end", 100.0)), str(r.get("easing", "SMOOTH")), int(r.get("stage", 1))))
    stops = [Stop(str(x.get("name", "")), float(x.get("at", 0.0))) for x in d.get("stops", ())]
    if d.get("events"):
        events = [Event(float(e.get("at", 0.0)), str(e.get("name", "")), dict(e.get("data") or {}))
                  for e in d["events"]]
        return Sequence(_key_read(d.get("name", "")), rows, events, float(d.get("seconds", 10.0)),
                        str(d.get("description", "")), stops, bool(d.get("in_menu", True)))
    return LeadMotion(_key_read(d.get("name", "")), rows, float(d.get("seconds", SECONDS)),
                      str(d.get("description", "")), stops, bool(d.get("in_menu", True)))


def end_labels(rows, unit_of) -> tuple[str, str]:
    """The slider's two end labels: the joint's own values when the lead motion moves one joint ("0°" … "35°"),
    else "0 %" / "100 %". ``unit_of(joint, value)`` writes a value in the joint's unit."""
    if _has_children(rows):
        return "0 %", "100 %"                          # a composite (task 0572a): its own slider's %
    js = joints_of(rows)
    if len(js) == 1:
        r = [x for x in _rows(rows) if x.joint == js[0]]
        return unit_of(js[0], r[0].v0), unit_of(js[0], r[-1].v1)
    return "0 %", "100 %"


# ---------------------------------------------------------------------------
# task 0572a: lead motions made of lead motions (study 0572, the owner's picks 7 Dec 2026)
# ---------------------------------------------------------------------------

MAX_DEPTH = 4                 # lead motions inside each other at most, the top one counted (pick 5)
_EPS = 1e-9


@dataclass
class ChildRow:
    """A row that runs another lead motion (in the app: ``FRLeadRow`` with kind LEAD, task 0572b). ``child`` is the
    child's name – or any key the caller's ``lib`` understands, e.g. (machine, name) in a ``Sequence``."""
    child: object
    start: float = 0.0        # its window on the parent's slider (%)
    end: float = 100.0
    child_from: float = 0.0   # the part of the child's own range it runs (%): 0 → 100, 0 → 60, 100 → 0 …
    child_to: float = 100.0
    easing: str = "LINEAR"    # LINEAR: the child moves as its own slider moves it
    stage: int = 1
    kind: str = "LEAD"


@dataclass
class Stop:
    """A named place on a lead motion's slider ("Stowed" 0 %, "Transport" 40 %, "Working" 100 %) – the user's mark:
    it stays where it is when bars move."""
    name: str
    at: float


def is_child(row) -> bool:
    """True for a row that runs another lead motion (``kind`` LEAD); a joint row has no kind or JOINT."""
    return getattr(row, "kind", "JOINT") == "LEAD"


def _has_children(lm) -> bool:
    return any(is_child(r) for r in _rows(lm))


def _name(lm):
    return getattr(lm, "name", "")


def _lookup(lib):
    """``lib`` → a function name → lead motion or None: a dict, a list of lead motions, a function (the app's
    ``scene.fresing.lead_motions.get`` through ``to_core``), or None (no lead motion can be looked up)."""
    if lib is None:
        return _nothing
    if callable(lib) and not isinstance(lib, dict):
        return lib
    d = lib if isinstance(lib, dict) else {_name(m): m for m in lib}
    return d.get


def _nothing(_key):
    return None


def _as_dict(lib) -> dict | None:
    if isinstance(lib, dict):
        return lib
    if lib is None or callable(lib):
        return None
    return {_name(m): m for m in lib}


def _child(row, look, path):
    """The lead motion a child row runs, or None when it is missing, would loop or would sit too deep (rule 3).

    A loop (task 0695, 0667 lead 3): the row is left out when its lead motion is on the way already, AND when that one
    runs – at any depth – a lead motion on the way. So in A › B › A both rows are left out, whichever is played (before,
    B played A's own rows and was cut only at the second visit, while its row said "left out"); a lead motion that
    runs B plays B as B plays alone."""
    if row.child in path or len(path) >= MAX_DEPTH:
        return None
    try:
        c = look(row.child)
    except Exception:                                  # a lookup that fails: skipped, as a missing child
        return None
    if c is not None and set(_children(c, look, (), 4 * MAX_DEPTH)) & set(path):
        return None
    return c


def _say(key) -> str:
    """A name in a sentence: (machine, name) keys as "Crane 2 › Boom up"."""
    return " › ".join(str(k) for k in key) if isinstance(key, tuple) else str(key)


def _row_name(r):
    return r.child if is_child(r) else r.joint


def child_position(row, pct: float) -> float:
    """The child's own slider position (%) when the parent stands at ``pct`` (rule 1)."""
    s = share(row, pct)                                # window + easing exactly as a joint row (0 … 1)
    return float(row.child_from) + (float(row.child_to) - float(row.child_from)) * s


def child_positions(lm, pct: float, lib=None) -> dict:
    """{child name: its own slider %} when the parent stands at ``pct`` – children of children too (pick 8: the
    children's sliders follow, so their ▶ starts where they really are). A child on two rows: the same rule as a joint
    (the row whose window started last at or before ``pct``)."""
    return _positions(lm, float(pct), _lookup(lib), (_name(lm),))


def _positions(lm, pct, look, path) -> dict:
    entries = []
    for i, r in enumerate(_rows(lm)):
        if not is_child(r):
            continue
        c = _child(r, look, path)
        if c is None:
            continue                                   # missing, a loop or too deep: not played, no slider to follow
        a = window(r)[0]
        cp = child_position(r, pct)
        entries.append((a, i, r.child, cp))
        for k, v in _positions(c, cp, look, path + (r.child,)).items():
            entries.append((a, i, k, v))
    out: dict = {}
    for a, _i, k, v in sorted(entries, key=lambda e: (e[0], e[1])):
        if k in out and a > pct + _EPS:
            continue
        out[k] = v
    return out


def children_of(lm, lib=None) -> list:
    """Every lead motion a composite runs, at any depth (as played: loops and a 5th level left out), each once in the
    order met – for the drop-down's mark and the Delete question."""
    return _children(lm, _lookup(lib), (_name(lm),), MAX_DEPTH)


def _children(lm, look, path, limit) -> list:
    out: list = []

    def walk(m, path):
        for r in _rows(m):
            if is_child(r) and r.child not in path and len(path) < limit:
                if r.child not in out:
                    out.append(r.child)
                try:
                    c = look(r.child)
                except Exception:
                    c = None
                if c is not None:
                    walk(c, path + (r.child,))
    walk(lm, path)
    return out


def used_in(name, all_lms) -> list:
    """The lead motions that run ``name`` (directly or deeper) – 0572b's Delete question names them. ``all_lms``: a
    dict {name: lead motion} or a list of lead motions."""
    lib = _as_dict(all_lms) or {}
    return [n for n, m in lib.items() if n != name and name in children_of(m, lib)]


def _depth(lm, look, path=()) -> int:
    """How many levels of children sit below ``lm`` (0: none)."""
    d = 0
    for r in _rows(lm):
        if is_child(r) and r.child not in path and len(path) <= MAX_DEPTH + 1:
            try:
                c = look(r.child)
            except Exception:
                c = None
            if c is not None:
                d = max(d, 1 + _depth(c, look, path + (r.child,)))
    return d


def _levels_above(name, lib: dict, path=()) -> int:
    """How many lead motions sit above ``name`` at most (0: none runs it)."""
    if len(path) > MAX_DEPTH + 1:
        return len(path)
    up = [n for n, m in lib.items() if n not in path and n != name
          and any(is_child(r) and r.child == name for r in _rows(m))]
    return 0 if not up else 1 + max(_levels_above(u, lib, path + (name,)) for u in up)


def _way(m, target, look, path):
    for r in _rows(m):
        if is_child(r) and r.child not in path:
            if r.child == target:
                return list(path) + [target]
            try:
                c = look(r.child)
            except Exception:
                c = None
            if c is not None and len(path) < 4 * MAX_DEPTH:
                w = _way(c, target, look, path + (r.child,))
                if w:
                    return w
    return None


def can_hold(parent_name, child_name, lib) -> tuple[bool, str]:
    """(True, '') when the lead motion ``parent_name`` may run ``child_name``, else (False, why) – in words for the add
    list (pick 5): itself, a missing one, a loop (the chain named), more than ``MAX_DEPTH`` inside each other."""
    look = _lookup(lib)
    p, c_ = _say(parent_name), _say(child_name)
    if child_name == parent_name:
        return False, f"“{p}” cannot run itself."
    try:
        c = look(child_name)
    except Exception:
        c = None
    if c is None:
        return False, f"There is no lead motion “{c_}”."
    if parent_name in _children(c, look, (child_name,), 4 * MAX_DEPTH):
        way = _way(c, parent_name, look, (child_name,)) or [child_name, parent_name]
        return False, (f"“{c_}” already runs “{p}” ({' › '.join(_say(w) for w in way)}): "
                       f"a lead motion cannot end up running itself.")
    d = _as_dict(lib)
    above = _levels_above(parent_name, d) if d is not None else 0
    deep = above + 2 + _depth(c, look, (child_name,))
    if deep > MAX_DEPTH:
        return False, (f"Too deep: “{c_}” would make {deep} lead motions inside each other – "
                       f"at most {MAX_DEPTH}.")
    return True, ""


def _moves(row, look, path, n: int = 41, keep_still: bool = False) -> dict:
    """{joint: (lowest, highest)} the joints ``row`` moves inside its window – a child's joint that stands still over the
    part of the child's range it runs does not count (unless ``keep_still``)."""
    if not is_child(row):
        lo, hi = sorted((row.v0, row.v1))
        return {row.joint: (lo, hi)} if keep_still or hi - lo > SAME else {}
    c = _child(row, look, path)
    if c is None:
        return {}
    seen: dict = {}
    for k in range(n):
        cp = row.child_from + (row.child_to - row.child_from) * k / (n - 1)
        for j, v in _values(c, cp, look, path + (row.child,)).items():
            lo, hi = seen.get(j, (v, v))
            seen[j] = (min(lo, v), max(hi, v))
    return {j: lh for j, lh in seen.items() if keep_still or lh[1] - lh[0] > SAME}


def _sets(row, look, path) -> list:
    """The joints a row sets (a joint row its joint, a child row every joint of its child)."""
    if not is_child(row):
        return [row.joint]
    c = _child(row, look, path)
    return _joints_of(c, look, path + (row.child,)) if c is not None else []


class Overlap(tuple):
    """Two rows that move one joint at the same time: (joint, first, later, from %, to %, row a, row b, text) – ``later``
    the bar whose window starts later (of equal starts the lower row), which has the joint from ``from %`` on."""
    __slots__ = ()
    joint = property(lambda s: s[0])
    first = property(lambda s: s[1])
    later = property(lambda s: s[2])
    start = property(lambda s: s[3])
    end = property(lambda s: s[4])
    a = property(lambda s: s[5])
    b = property(lambda s: s[6])
    text = property(lambda s: s[7])


class Jump(tuple):
    """A joint that jumps because the next row does not start where it stands: (joint, at %, by (joint units), the row
    that takes over, its index, text)."""
    __slots__ = ()
    joint = property(lambda s: s[0])
    at = property(lambda s: s[1])
    by = property(lambda s: s[2])
    row = property(lambda s: s[3])
    index = property(lambda s: s[4])
    text = property(lambda s: s[5])


def _pct(x: float) -> str:
    return f"{round(float(x), 3):g} %"


def _by(joint, d: float, unit_of) -> str:
    """A jump's size in the joint's own units (``unit_of(joint, value)``, as ``end_labels``), signed, with a real minus."""
    t = str(unit_of(joint, d)) if unit_of is not None else f"{d:.4g}"
    if t.startswith("-"):
        t = "−" + t[1:]
    elif d > 0 and not t.startswith("+"):
        t = "+" + t
    return t


def overlaps(lm, lib=None) -> list:
    """Every pair of rows that move one joint at the same time, as ``Overlap`` s with the warning line's sentence
    (``.text``): "“Boom up” and “Boom part” both move Boom luff between 40 % and 60 %: from 40 % the later bar (“Boom
    part”) has it." (rule 2)."""
    look = _lookup(lib)
    path = (_name(lm),)
    rows = list(_rows(lm))
    mv = [_moves(r, look, path) for r in rows]
    out = []
    for i in range(len(rows)):
        for k in range(i + 1, len(rows)):
            a0, a1 = window(rows[i])
            b0, b1 = window(rows[k])
            lo, hi = max(a0, b0), min(a1, b1)
            if hi - lo <= 1e-6:
                continue
            fi, li = (k, i) if a0 > b0 else (i, k)
            first, later = _row_name(rows[fi]), _row_name(rows[li])
            for j in mv[i]:
                if j in mv[k]:
                    who = f"Two “{_say(first)}” bars" if first == later else f"“{_say(first)}” and “{_say(later)}”"
                    text = (f"{who} both move {_say(j)} between {_pct(lo)} and {_pct(hi)}: from {_pct(lo)} the later "
                            f"bar (“{_say(later)}”) has it.")
                    out.append(Overlap((j, first, later, round(lo, 3), round(hi, 3), fi, li, text)))
    return out


def jumps(lm, lib=None, unit_of=None, tol: float = 1e-4) -> list:
    """Every place where a joint jumps because the row that takes it over does not start where it stands, as ``Jump`` s
    with the warning line's sentence: "Boom luff jumps at 40 % (by −0.6): “Boom part” starts it from another place."
    ``unit_of(joint, value)`` writes the size in the joint's unit (else a plain number); ``tol`` in joint units."""
    look = _lookup(lib)
    path = (_name(lm),)
    rows = list(_rows(lm))
    sets = [_sets(r, look, path) for r in rows]
    out = []
    for s in sorted({window(r)[0] for r in rows}):
        if s <= 0.0:
            continue
        before = values(lm, s - 1e-7, lib)
        after = values(lm, s, lib)
        for j, v in after.items():
            if j in before and abs(v - before[j]) > tol:
                who = [i for i, r in enumerate(rows) if abs(window(r)[0] - s) < _EPS and j in sets[i]]
                i = who[-1] if who else -1
                name = _row_name(rows[i]) if who else ""
                d = v - before[j]
                text = (f"{_say(j)} jumps at {_pct(s)} (by {_by(j, d, unit_of)})"
                        + (f": “{_say(name)}” starts it from another place." if who else "."))
                out.append(Jump((j, round(s, 3), d, name, i, text)))
    return out


def problems(lm, lib=None) -> list:
    """One line per bad row of a composite (empty = fine): a child that is no longer there, one that would run its
    parent (a loop) or sit too deep. Played, such a row is skipped."""
    look = _lookup(lib)
    d = dict(_as_dict(lib) or {})
    d[_name(lm)] = lm
    out = []
    for r in _rows(lm):
        if not is_child(r):
            continue
        try:
            c = look(r.child)
        except Exception:
            c = None
        if c is None:
            out.append(f"“{_say(r.child)}” is no longer there – pick another lead motion or remove the bar.")
            continue
        ok, why = can_hold(_name(lm), r.child, d if _as_dict(lib) is not None else look)
        if not ok and why not in out:
            out.append(why)
    return out


def warnings(lm, lib=None, unit_of=None) -> list:
    """The edit window's warning line, all of it: ``problems``, then every overlap and every jump in words."""
    return problems(lm, lib) + [o.text for o in overlaps(lm, lib)] + [j.text for j in jumps(lm, lib, unit_of)]


# ---------------------------------------------------------------------------
# the edit window's buttons (they give windows; ``set_windows`` puts them on the rows)
# ---------------------------------------------------------------------------

def set_windows(lm, windows) -> None:
    """Put [(start %, end %)] on the rows in order (stops stay where they are: they are the user's marks)."""
    for r, (a, b) in zip(_rows(lm), windows):
        r.start, r.end = float(a), float(b)


def all_at_once(lm) -> list:
    """All at once: every bar 0 → 100 % (each child's own range kept)."""
    return [(0.0, 100.0) for _ in _rows(lm)]


def _own_seconds(r, look, path) -> float:
    """How long a bar takes at its own pace: a child's seconds × the share of its range it runs; a joint row the
    default play-through (``SECONDS``)."""
    if not is_child(r):
        return SECONDS
    c = _child(r, look, path)
    secs = float(getattr(c, "seconds", SECONDS) or SECONDS) if c is not None else SECONDS
    return secs * abs(float(r.child_to) - float(r.child_from)) / 100.0


def one_after_another(lm, lib=None, by_time: bool = True, overlap: float = 0.0, pauses=0.0) -> list:
    """One after another: the bars end to end in their order. ``by_time`` (pick 3): each bar as long as its child takes
    at its own pace (6 / 5 / 4 s → 40 / 33.3 / 26.7 %), else equal bars. ``overlap`` % into the next bar (as
    ``stage_windows``); ``pauses`` % of nothing moving after each bar – one number for every gap or {row index: %}."""
    rows = list(_rows(lm))
    n = len(rows)
    if n == 0:
        return []
    look = _lookup(lib)
    path = (_name(lm),)
    w = [max(1e-3, _own_seconds(r, look, path)) if by_time else 1.0 for r in rows]
    if isinstance(pauses, dict):
        gap = [max(0.0, float(pauses.get(k, 0.0))) for k in range(n - 1)]
    else:
        gap = [max(0.0, float(pauses or 0.0))] * (n - 1)
    room = max(100.0 - sum(gap) + overlap * (n - 1), 1e-3)
    total = sum(w)
    out, t = [], 0.0
    for k in range(n):
        width = room * w[k] / total
        out.append((round(max(0.0, t), 3), round(min(100.0, t + width), 3)))
        t += width + (gap[k] if k < n - 1 else 0.0) - overlap
    out[-1] = (out[-1][0], 100.0)
    return out


def add_pause(lm, after: int, size: float = 10.0) -> list:
    """The windows with a pause of ``size`` % after row ``after`` (a gap where nothing moves): everything is squeezed
    into the rest of the slider, and the bars that start at or after that row's end move on by the pause."""
    rows = list(_rows(lm))
    if not rows or not 0 <= after < len(rows):
        return [window(r) for r in rows]
    size = min(max(float(size), 0.0), 99.0)
    e = window(rows[after])[1]
    k = (100.0 - size) / 100.0

    def f(x, shifted):
        return round(e * k + size + (x - e) * k if shifted else x * k, 3)

    out = []
    for r in rows:
        a, b = window(r)
        out.append((f(a, a >= e - 1e-9), f(b, b > e + 1e-9 or (a >= e - 1e-9 and b >= e - 1e-9))))
    return out


def put_after(lm, i: int, j: int) -> list:
    """The windows for "Put it after": row ``j`` starts where row ``i`` ends, as wide as it was (shorter when it would
    run past 100 %); the other rows stay."""
    rows = list(_rows(lm))
    out = [window(r) for r in rows]
    a = out[i][1]
    width = out[j][1] - out[j][0]
    out[j] = (round(a, 3), round(min(100.0, a + width), 3))
    return out


def natural_seconds(lm, lib=None) -> float:
    """The composite's play-through time at which no child moves faster than its own slider plays it: for each child
    bar its own seconds × (share of its range) ÷ (share of the parent's slider), the largest; the lead motion's own
    seconds when it has no child bar."""
    look = _lookup(lib)
    path = (_name(lm),)
    best = 0.0
    for r in _rows(lm):
        if not is_child(r):
            continue
        a, b = window(r)
        if _child(r, look, path) is None or b - a < 1e-6:
            continue
        best = max(best, _own_seconds(r, look, path) * 100.0 / (b - a))
    return round(best, 3) if best > 0 else float(getattr(lm, "seconds", SECONDS))


def pauses(lm) -> list:
    """[(from %, to %)] where no bar runs – shown as "Pause" in the edit window (nothing is saved for it)."""
    wins = sorted(window(r) for r in _rows(lm))
    out, t = [], 0.0
    for a, b in wins:
        if a > t + 1e-6:
            out.append((round(t, 3), round(a, 3)))
        t = max(t, b)
    if wins and t < 100.0 - 1e-6:
        out.append((round(t, 3), 100.0))
    return out


# ---------------------------------------------------------------------------
# stops, the way back, the menu, a composite from a recording
# ---------------------------------------------------------------------------

def stops_at_bar_ends(lm) -> list:
    """Suggested stops (pick 6): "Start" 0 %, "After <bar>" where a bar ends, "End" 100 % – the user renames them."""
    out = [Stop("Start", 0.0)]
    names: dict = {}
    for r in sorted(_rows(lm), key=lambda r: window(r)[1]):
        b = window(r)[1]
        if 0.0 < b < 100.0 and all(abs(s.at - b) > 0.5 for s in out):
            n = f"After {_say(_row_name(r))}"
            names[n] = names.get(n, 0) + 1
            out.append(Stop(n if names[n] == 1 else f"{n} ({names[n]})", round(b, 3)))
    out.append(Stop("End", 100.0))
    return out


def stops_at_events(seq, ends: bool = True) -> list:
    """A lift's stops (task 0609, study 0573 pick 6): one ``Stop`` per event of a ``Sequence``, in slider order, under
    the event's own name ("Off the saddles", "Handed over to Crane 1") – not "After Crane 1 › Lift off" as
    ``stops_at_bar_ends`` would name them. ``ends``: also "Start" at 0 % and "End" at 100 % where no event sits (within
    0.5 %). Two events of one name: the second is "… (2)". A lead motion without events gives only the ends."""
    events = sorted(getattr(seq, "events", None) or (), key=lambda e: float(e.at))
    out, names = [], {}
    if ends and not any(abs(float(e.at)) <= 0.5 for e in events):
        out.append(Stop("Start", 0.0))
        names["Start"] = 1
    for e in events:
        n = str(e.name)
        names[n] = names.get(n, 0) + 1
        out.append(Stop(n if names[n] == 1 else f"{n} ({names[n]})", round(min(max(float(e.at), 0.0), 100.0), 3)))
    if ends and not any(abs(float(e.at) - 100.0) <= 0.5 for e in events):
        n = "End"
        names[n] = names.get(n, 0) + 1
        out.append(Stop(n if names[n] == 1 else f"{n} ({names[n]})", 100.0))
    return out


def stop_named(lm, name: str):
    """The lead motion's ``Stop`` of that name, or None."""
    for s in getattr(lm, "stops", None) or ():
        if s.name == name:
            return s
    return None


def seconds_to(lm, p_from: float, p_to: float) -> float:
    """The time to play from one place to another at the lead motion's own pace (a click on a stop; ▶ over part of
    the way)."""
    return abs(float(p_to) - float(p_from)) / 100.0 * float(getattr(lm, "seconds", SECONDS) or SECONDS)


_MIRROR = {"EASE_IN": "EASE_OUT", "EASE_OUT": "EASE_IN"}


def way_back(lm, name: str = "") -> LeadMotion:
    """"Make the way back" (pick 7): a lead motion of its own whose 0 % is ``lm`` at 100 % and whose 100 % is ``lm`` at
    0 %; at first it goes exactly the same way reversed (windows mirrored 100 − …, from / to swapped, EASE_IN ↔
    EASE_OUT), so the user can then reorder its bars. The original's slider going down still runs its own way back."""
    rows = []
    for r in _rows(lm):
        a, b = window(r)
        e = _MIRROR.get(r.easing, r.easing)
        if is_child(r):
            rows.append(ChildRow(r.child, 100.0 - b, 100.0 - a, float(r.child_to), float(r.child_from), e, r.stage))
        else:
            rows.append(Row(r.joint, r.v1, r.v0, 100.0 - b, 100.0 - a, e, r.stage))
    stops = sorted((Stop(s.name, 100.0 - float(s.at)) for s in getattr(lm, "stops", None) or ()), key=lambda s: s.at)
    return LeadMotion(name or f"{_say(_name(lm))} – back", rows, float(getattr(lm, "seconds", SECONDS)), "", stops,
                      bool(getattr(lm, "in_menu", True)))


def not_in_menu(lms) -> list:
    """The names of the lead motions whose "Show in the menu" is off (pick 9) – for ``show_every_function(leave_out=)``
    and the drop-down."""
    return [_name(m) for m in lms if not getattr(m, "in_menu", True)]


def from_recording(events, seconds: float | None = None, gap: float = 0.25, min_width: float = 1.0) -> list:
    """Record (pick 10): a composite's bars from the order the user dragged the children's sliders. ``events`` = [(s,
    child name, its %)], as the edit window notes them while Record runs; ``seconds`` = how long Record ran (the events'
    times count from its start), else the first to the last event. Each stroke of a slider (until it turns round)
    becomes one bar, its own range from its first to its last %, in the order and at the times they were dragged; time
    where nothing moved becomes a pause, unless shorter than ``gap`` seconds (then the next bar starts at once). A stroke
    that took no time (a click on a slider: it jumps) still gets a bar ``min_width`` % wide (task 0572c)."""
    if not events:
        return []
    ev = sorted(events, key=lambda e: e[0])
    strokes: list = []           # [child, t first, p first, t last, p last, direction, last time seen at p last]
    open_: dict = {}
    for t, name, p in ev:
        t, p = float(t), float(p)
        s = open_.get(name)
        if s is None:
            s = [name, t, p, t, p, 0, t]
            open_[name] = s
            strokes.append(s)
            continue
        d = p - s[4]
        if abs(d) < 1e-9:                    # touched, not moved: a bar starts when the slider really moves
            s[6] = t
            if s[5] == 0:
                s[1] = s[3] = t
            continue
        sign = 1 if d > 0 else -1
        if s[5] and sign != s[5]:            # the slider turned round: a new bar from where and when it turned
            s = [name, s[6], s[4], t, p, sign, t]
            open_[name] = s
            strokes.append(s)
            continue
        s[3], s[4], s[5], s[6] = t, p, sign, t
    strokes = [s for s in strokes if abs(s[4] - s[2]) > 1e-6]
    if not strokes:
        return []
    t0 = 0.0 if seconds is not None else ev[0][0]
    t1 = float(seconds) if seconds is not None else ev[-1][0]
    span = max(t1 - t0, 1e-6)
    strokes.sort(key=lambda s: s[1])
    ends = 0.0 if seconds is not None else None
    rows = []
    for name, ta, pa, tb, pb, _d, _rest in strokes:
        if ends is not None and ta > ends and ta - ends < gap:
            ta = ends                         # a short wait is no pause
        ends = tb if ends is None else max(ends, tb)
        a, b = round(100.0 * (ta - t0) / span, 3), round(100.0 * (tb - t0) / span, 3)
        if b - a < min_width:                 # a jump: a bar of its own, at least min_width wide (task 0572c)
            b = min(100.0, a + min_width)
            a = max(0.0, min(a, b - min_width))
        rows.append(ChildRow(name, a, b, pa, pb))
    return rows


# ---------------------------------------------------------------------------
# for task 0573: a sequence that is not tied to one machine, and events
# ---------------------------------------------------------------------------

@dataclass
class Event:
    """Something that happens at a slider position, not a joint value: "the load hands over to crane 2" at 62 %."""
    at: float
    name: str
    data: dict = field(default_factory=dict)


@dataclass
class Sequence:
    """One master slider over several machines' lead motions. Its rows are ``ChildRow`` s (or ``Row`` s) whose keys the
    caller's ``lib`` understands – e.g. ("Crane 1", "Boom up") with ``machines_lib`` – and the joints come back as
    (machine, joint), so two cranes with a joint of the same name never meet. The rules are a composite's (it is one)."""
    name: str
    rows: list = field(default_factory=list)
    events: list = field(default_factory=list)
    seconds: float = 10.0
    description: str = ""
    stops: list = field(default_factory=list)
    in_menu: bool = True


def machines_lib(machines: dict):
    """``lib`` for a ``Sequence``: ``machines`` = {machine: {lead motion name: lead motion}} – a child key (machine,
    name) gives that lead motion with its joints as (machine, joint) and its own children as (machine, child)."""
    cache: dict = {}

    def look(key):
        if not isinstance(key, tuple) or len(key) != 2:
            return None
        if key in cache:
            return cache[key]
        mach, name = key
        lm = (machines.get(mach) or {}).get(name)
        if lm is None:
            return None
        rows = []
        for r in _rows(lm):
            if is_child(r):
                rows.append(ChildRow((mach, r.child), r.start, r.end, r.child_from, r.child_to, r.easing, r.stage))
            else:
                rows.append(Row((mach, r.joint), r.v0, r.v1, r.start, r.end, r.easing, r.stage))
        cache[key] = LeadMotion(key, rows, float(getattr(lm, "seconds", SECONDS)), getattr(lm, "description", ""),
                                [Stop(s.name, s.at) for s in getattr(lm, "stops", None) or ()],
                                bool(getattr(lm, "in_menu", True)))
        return cache[key]
    return look


def state_at(events, pct: float) -> dict:
    """{event name: True} for every event at or before ``pct`` – what holds at that position ("crane 2 carries")."""
    return {e.name: True for e in sorted(events, key=lambda e: e.at) if e.at <= pct + _EPS}


def crossed(events, p_from: float, p_to: float) -> list:
    """The events a drag or a play from ``p_from`` to ``p_to`` passes, in the order it passes them (backwards too)."""
    lo, hi = sorted((p_from, p_to))
    hit = [e for e in events if lo < e.at <= hi] if p_to >= p_from else [e for e in events if lo <= e.at < hi]
    return sorted(hit, key=lambda e: e.at, reverse=p_to < p_from)
