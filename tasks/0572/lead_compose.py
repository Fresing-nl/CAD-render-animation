"""Task 0572 (study prototype, not app code): lead motions made of lead motions, no Blender.

Beside a copy of today's ``core/lead_motions.py`` (``lead_motions.py`` in this folder, copied at 227ab68, unchanged).
The build task moves this into ``core/lead_motions.py`` (or a ``core/lead_compose.py`` next to it).

A **composite** ("Set up for work") is a lead motion whose rows may be **other lead motions** ("Outriggers", "Boom
up", "Slew to work"). Such a **child row** says

* which lead motion it runs (``child``, by name – a rename renames it, as Lead motion steps do today),
* which part of the child's own range it runs: ``child_from`` → ``child_to`` (%, 0 → 100 the whole way, 0 → 60 part
  of it, 100 → 0 backwards),
* its **window** on the parent's slider (``start`` … ``end`` %, as a joint row's) and its **easing** – LINEAR by
  default, so the child moves as its own slider moves it (its own rows keep their own easing).

The rules (the same in the app, in an animation step and on the 3D page – ``page_joint_values`` below is the page's
code in Python):

1. **Child position:** at parent position p the child stands at
   ``child_from + (child_to - child_from) * ease(row.easing, (p - start) / (end - start))``, clamped to the window:
   before its window a child stands at ``child_from``, after it at ``child_to`` – exactly as a joint row holds its
   start and end value today.
2. **Two rows on one joint** (two children that both move "Boom luff", or a child and a joint row): today's rule of
   one lead motion, lifted one level – of the rows that set the joint, **the row whose window started last at or
   before p wins**; before any of them has started, the row whose window starts first. So a joint
   *holds the end value of the last row that moved it* until the next row's window starts, and then takes that row's
   value – if the next row does not start where the joint was, it **jumps** there. ``jumps`` finds every such jump,
   ``overlaps`` every pair of rows that move one joint at the same time; the edit window warns with both.
3. **Nesting:** a child may itself be a composite, up to ``MAX_DEPTH`` levels; a lead motion that would end up
   running itself (A in B in A) is refused with words (``can_hold``). At play time a loop or a missing child is
   skipped, never an error.
4. Within a child its own rows keep today's rule; a child contributes one value per joint (its own answer).

Also here (the study's suggestions): ``all_at_once`` / ``one_after_another`` (the two buttons, pauses), named
``Stop`` s, ``way_back`` (the way back as its own lead motion), ``from_recording`` (a composite from the order you
dragged the sliders in), ``natural_seconds``, and for task 0573 the machine-free ``Sequence`` with ``Event`` s.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import lead_motions as lm_core
from lead_motions import EASINGS, SAME, LeadMotion, Row, ease

MAX_DEPTH = 4                 # lead motions inside each other at most, the top one counted (the example needs 2)
EPS = 1e-9


@dataclass
class ChildRow:
    """A row that runs another lead motion (saved as FRLeadRow with kind LEAD = 1, see the report)."""
    child: str
    start: float = 0.0        # its window on the parent's slider (%)
    end: float = 100.0
    child_from: float = 0.0   # the part of the child's own range it runs (%): 0 → 100, 0 → 60, 100 → 0 …
    child_to: float = 100.0
    easing: str = "LINEAR"
    stage: int = 1
    kind: str = "LEAD"


@dataclass
class Stop:
    """A named place on a lead motion's slider ("Stowed" 0 %, "Transport" 40 %, "Working" 100 %)."""
    name: str
    at: float


def is_child(row) -> bool:
    return getattr(row, "kind", "JOINT") == "LEAD"


def _rows(lm):
    return lm.rows if hasattr(lm, "rows") else lm


def _lookup(lib):
    """``lib``: {name: LeadMotion} or a function name -> LeadMotion / None (the app: scene.fresing.lead_motions)."""
    if callable(lib):
        return lib
    return lambda name: lib.get(name) if lib is not None else None


def child_position(row: ChildRow, pct: float) -> float:
    """The child's own slider position (%) when the parent stands at ``pct`` (rule 1)."""
    s = lm_core.share(row, pct)                       # window + easing exactly as a joint row (0 … 1)
    return float(row.child_from) + (float(row.child_to) - float(row.child_from)) * s


def _contributions(lm, pct, look, path):
    """[(window start, row index, joint, value)] of every row of ``lm`` at ``pct`` – a child row gives one entry per
    joint its child sets (rule 4)."""
    out = []
    for i, r in enumerate(_rows(lm)):
        a = lm_core.window(r)[0]
        if not is_child(r):
            out.append((a, i, r.joint, lm_core.value(r, pct)))
            continue
        c = look(r.child)
        if c is None or r.child in path or len(path) >= MAX_DEPTH:
            continue                                   # missing, a loop or too deep: skipped (refused when edited)
        for j, v in values(c, child_position(r, pct), look, path + (r.child,)).items():
            out.append((a, i, j, v))
    return out


def _resolve(contribs, pct) -> dict:
    """Rule 2 over the contributions: sorted by window start (and row order), a later row takes a joint once its
    window has started; the first row of a joint always sets it. Identical to ``lead_motions.values`` for joint rows."""
    out: dict = {}
    for a, _i, j, v in sorted(contribs, key=lambda c: (c[0], c[1])):
        if j in out and a > pct + EPS:
            continue
        out[j] = v
    return out


def values(lm, pct: float, lib=None, _path=None) -> dict:
    """{joint: value} at the slider position ``pct`` of a lead motion whose rows may be joints or other lead motions.
    For a lead motion of joint rows only this is ``lead_motions.values`` (tested)."""
    look = _lookup(lib)
    name = getattr(lm, "name", "")
    path = _path if _path is not None else ((name,) if name else ())
    return _resolve(_contributions(lm, float(pct), look, path), float(pct))


def joints_of(lm, lib=None, _path=None) -> list:
    """The joints a lead motion moves, children's included, each once, in row order."""
    look = _lookup(lib)
    path = _path if _path is not None else (getattr(lm, "name", ""),)
    seen: list = []
    for r in _rows(lm):
        if not is_child(r):
            names = [r.joint]
        else:
            c = look(r.child)
            if c is None or r.child in path or len(path) >= MAX_DEPTH:
                continue
            names = joints_of(c, look, path + (r.child,))
        for n in names:
            if n not in seen:
                seen.append(n)
    return seen


def children_of(lm, lib=None) -> list:
    """Every lead motion a composite runs, at any depth (for the drop-down's mark and the Delete question)."""
    look = _lookup(lib)
    out: list = []

    def walk(m, path):
        for r in _rows(m):
            if is_child(r) and r.child not in path and len(path) < MAX_DEPTH:
                if r.child not in out:
                    out.append(r.child)
                c = look(r.child)
                if c is not None:
                    walk(c, path + (r.child,))
    walk(lm, (getattr(lm, "name", ""),))
    return out


def used_in(name: str, lib: dict) -> list:
    """The composites that run ``name`` (directly or deeper): the Delete question names them."""
    return [n for n, m in lib.items() if n != name and name in children_of(m, lib)]


# ---------------------------------------------------------------------------
# checks in words (the edit window)
# ---------------------------------------------------------------------------

def _depth(lm, look, path=()):
    d = 0
    for r in _rows(lm):
        if is_child(r):
            c = look(r.child)
            if c is not None and r.child not in path and len(path) < MAX_DEPTH + 2:
                d = max(d, 1 + _depth(c, look, path + (r.child,)))
    return d


def can_hold(parent_name: str, child_name: str, lib) -> str:
    """'' when the lead motion ``parent_name`` may run ``child_name``, else why not – in words for the add list."""
    look = _lookup(lib)
    if child_name == parent_name:
        return f"“{parent_name}” cannot run itself."
    c = look(child_name)
    if c is None:
        return f"There is no lead motion “{child_name}”."
    if parent_name in children_of(c, look):
        way = _way(c, parent_name, look, (child_name,)) or [child_name, parent_name]
        return (f"“{child_name}” already runs “{parent_name}” ({' › '.join(way)}): "
                f"a lead motion cannot end up running itself.")
    above = _levels_above(parent_name, lib) if isinstance(lib, dict) else 0
    if above + 2 + _depth(c, look) > MAX_DEPTH:
        return (f"Too deep: “{child_name}” would sit {above + 2 + _depth(c, look)} lead motions down – "
                f"at most {MAX_DEPTH} inside each other.")
    return ""


def _levels_above(name, lib, path=()) -> int:
    """How many composites sit above ``name`` at most (0: none runs it)."""
    up = [n for n, m in lib.items() if n not in path and n != name
          and any(is_child(r) and r.child == name for r in _rows(m))]
    return 0 if not up else 1 + max(_levels_above(u, lib, path + (name,)) for u in up)


def _way(m, target, look, path):
    for r in _rows(m):
        if is_child(r) and r.child not in path:
            if r.child == target:
                return list(path) + [target]
            c = look(r.child)
            if c is not None and len(path) < MAX_DEPTH + 2:
                w = _way(c, target, look, path + (r.child,))
                if w:
                    return w
    return None


def _row_name(r) -> str:
    return r.child if is_child(r) else r.joint


def _moves(lm, look, row, n: int = 41) -> dict:
    """{joint: (lo, hi)} the joints ``row`` really moves inside its window (a child's joint that stands still over the
    part of the child's range it runs does not count)."""
    if not is_child(row):
        return {row.joint: tuple(sorted((row.v0, row.v1)))} if abs(row.v1 - row.v0) > SAME else {}
    c = look(row.child)
    if c is None:
        return {}
    seen: dict = {}
    for k in range(n):
        cp = row.child_from + (row.child_to - row.child_from) * k / (n - 1)
        for j, v in values(c, cp, look).items():
            lo, hi = seen.get(j, (v, v))
            seen[j] = (min(lo, v), max(hi, v))
    return {j: lh for j, lh in seen.items() if lh[1] - lh[0] > SAME}


def overlaps(lm, lib) -> list:
    """[(joint, row a, row b, from %, to %)] – two rows that move one joint at the same time, b the one whose window starts
    later (of equal starts the lower row). Rule 2 lets b
    take the joint at its window's start: the earlier one's motion of that joint is not seen from there on."""
    look = _lookup(lib)
    rows = _rows(lm)
    mv = [_moves(lm, look, r) for r in rows]
    out = []
    for i in range(len(rows)):
        for k in range(i + 1, len(rows)):
            a0, a1 = lm_core.window(rows[i])
            b0, b1 = lm_core.window(rows[k])
            lo, hi = max(a0, b0), min(a1, b1)
            if hi - lo <= 1e-6:
                continue
            for j in mv[i]:
                if j in mv[k]:
                    first, later = (rows[k], rows[i]) if a0 > b0 else (rows[i], rows[k])
                    out.append((j, _row_name(first), _row_name(later), round(lo, 3), round(hi, 3)))
    return out


def jumps(lm, lib, tol: float = 1e-4) -> list:
    """[(joint, at %, jump, row that takes over)] – where a joint jumps because the next row does not start where the
    joint stands (rule 2). ``tol`` in the joint's units."""
    look = _lookup(lib)
    rows = _rows(lm)
    starts = sorted({lm_core.window(r)[0] for r in rows})
    out = []
    for s in starts:
        if s <= 0.0:
            continue
        before = values(lm, s - 1e-7, look)
        after = values(lm, s, look)
        for j, v in after.items():
            if j in before and abs(v - before[j]) > tol:
                who = [_row_name(r) for r in rows if abs(lm_core.window(r)[0] - s) < 1e-9 and j in _moves(lm, look, r)]
                out.append((j, round(s, 3), v - before[j], who[0] if who else ""))
    return out


def problems(lm, lib) -> list:
    """The edit window's warnings, in words (empty = fine)."""
    look = _lookup(lib)
    out = []
    for r in _rows(lm):
        if is_child(r):
            if look(r.child) is None:
                out.append(f"“{r.child}” is no longer there – pick another lead motion or remove the bar.")
            else:
                why = can_hold(getattr(lm, "name", ""), r.child, {**(lib if isinstance(lib, dict) else {}),
                                                                   getattr(lm, "name", ""): lm})
                if why:
                    out.append(why)
    for j, a, b, lo, hi in overlaps(lm, look):
        who = f"Two “{a}” bars" if a == b else f"“{a}” and “{b}”"
        out.append(f"{who} both move {j} between {lo:g} % and {hi:g} %: from {lo:g} % the later bar (“{b}”) has it.")
    for j, at, d, who in jumps(lm, look):
        out.append(f"{j} jumps at {at:g} % (by {d:+.4g}): “{who}” starts it from another place.")
    return out


# ---------------------------------------------------------------------------
# the edit window's two buttons, pauses and seconds
# ---------------------------------------------------------------------------

def all_at_once(rows) -> list:
    """Every bar 0 → 100 % (the child's own range kept)."""
    for r in rows:
        r.start, r.end = 0.0, 100.0
    return rows


def one_after_another(rows, lib=None, overlap: float = 0.0, pause: float = 0.0, by_time: bool = True) -> list:
    """The bars end to end in their order. ``by_time``: each bar as long as the child takes at its own pace (its
    seconds × the share of its range it runs), so every child moves as fast as its own slider plays it; else equal
    bars. ``overlap`` % into the next bar (as ``stage_windows``), ``pause`` % of nothing moving between bars."""
    look = _lookup(lib)
    n = len(rows)
    if n == 0:
        return rows
    if by_time and look is not None:
        w = []
        for r in rows:
            c = look(r.child) if is_child(r) else None
            secs = float(getattr(c, "seconds", lm_core.SECONDS)) if c is not None else lm_core.SECONDS
            part = abs(r.child_to - r.child_from) / 100.0 if is_child(r) else 1.0
            w.append(max(1e-3, secs * part))
    else:
        w = [1.0] * n
    room = 100.0 - pause * (n - 1) + overlap * (n - 1)
    room = max(room, 1e-3)
    total = sum(w)
    t = 0.0
    for k, r in enumerate(rows):
        width = room * w[k] / total
        r.start = round(max(0.0, t), 3)
        r.end = round(min(100.0, t + width), 3)
        t += width + pause - overlap
    rows[-1].end = 100.0
    return rows


def natural_seconds(lm, lib) -> float:
    """The composite's play-through time at which no child moves faster than its own slider plays it: for each child
    bar its own seconds × (share of its range) ÷ (share of the parent's slider), the largest."""
    look = _lookup(lib)
    best = 0.0
    for r in _rows(lm):
        if not is_child(r):
            continue
        c = look(r.child)
        a, b = lm_core.window(r)
        if c is None or b - a < 1e-6:
            continue
        best = max(best, float(c.seconds) * abs(r.child_to - r.child_from) / (b - a))
    return round(best, 3) if best > 0 else float(getattr(lm, "seconds", lm_core.SECONDS))


def pauses(lm) -> list:
    """[(from %, to %)] where no bar runs: shown hatched as "Pause" in the edit window (nothing is saved for it)."""
    wins = sorted(lm_core.window(r) for r in _rows(lm))
    out, t = [], 0.0
    for a, b in wins:
        if a > t + 1e-6:
            out.append((round(t, 3), round(a, 3)))
        t = max(t, b)
    if t < 100.0 - 1e-6:
        out.append((round(t, 3), 100.0))
    return out


# ---------------------------------------------------------------------------
# stops, the way back, a composite from a recording
# ---------------------------------------------------------------------------

def stop_at(stops, name: str) -> float | None:
    for s in stops:
        if s.name == name:
            return float(s.at)
    return None


def stops_at_bar_ends(lm, lib=None) -> list:
    """Suggested stops where a bar ends ("Outriggers done 40 %") and at 0 / 100 %."""
    out = [Stop("Start", 0.0)]
    for r in _rows(lm):
        b = lm_core.window(r)[1]
        if 0.0 < b < 100.0 and all(abs(s.at - b) > 0.5 for s in out):
            out.append(Stop(f"{_row_name(r)} done", round(b, 3)))
    out.append(Stop("End", 100.0))
    return sorted(out, key=lambda s: s.at)


def seconds_to(lm, p_from: float, p_to: float) -> float:
    """A click on a stop plays there at the lead motion's own pace (as ▶ does over part of the way)."""
    return abs(p_to - p_from) / 100.0 * float(getattr(lm, "seconds", lm_core.SECONDS))


_MIRROR = {"EASE_IN": "EASE_OUT", "EASE_OUT": "EASE_IN"}


def way_back(lm, name: str = "") -> LeadMotion:
    """The way back as a lead motion of its own: its 0 % is ``lm`` at 100 %, its 100 % is ``lm`` at 0 %, and at first
    it goes exactly the same way reversed (every bar mirrored). Then the user reorders its bars (outriggers in last)."""
    rows = []
    for r in _rows(lm):
        a, b = lm_core.window(r)
        e = _MIRROR.get(r.easing, r.easing)
        if is_child(r):
            rows.append(ChildRow(r.child, 100.0 - b, 100.0 - a, r.child_to, r.child_from, e, r.stage))
        else:
            rows.append(Row(r.joint, r.v1, r.v0, 100.0 - b, 100.0 - a, e, r.stage))
    return LeadMotion(name or f"{lm.name} – back", rows, float(lm.seconds), "")


def from_recording(events, gap: float = 0.25) -> list:
    """A composite's bars from the order the user dragged the children's sliders: ``events`` = [(seconds, child name,
    its %)], as the drop-down notes them while "Record" runs. Each child gets one bar from its first to its last
    move, its own range from its first to its last %; time where no slider moved for more than ``gap`` s becomes a
    pause. Times are put on the 0 … 100 % slider in proportion."""
    if not events:
        return []
    ev = sorted(events, key=lambda e: e[0])
    first: dict = {}
    last: dict = {}
    for t, name, p in ev:
        if name not in first:
            first[name] = (t, p)
        last[name] = (t, p)
    t0, t1 = ev[0][0], ev[-1][0]
    span = max(t1 - t0, 1e-6)
    rows = []
    for name in first:                                 # in the order they were first moved
        (ta, pa), (tb, pb) = first[name], last[name]
        if abs(pb - pa) < 1e-6:
            continue
        rows.append(ChildRow(name, round(100.0 * (ta - t0) / span, 3), round(100.0 * (tb - t0) / span, 3),
                             float(pa), float(pb)))
    return rows


# ---------------------------------------------------------------------------
# the 3D page (task 0310's data + child rows): the page's code in Python
# ---------------------------------------------------------------------------

def page_motion(lm, joint_ids: dict, index_of: dict) -> dict:
    """A lead motion in the page's ``ST.lead.motions``: joint rows as 0310 writes them (``j``), child rows as
    ``{"m": index of the child in the same list, from, to, start, end, easing}`` – no new clip kind."""
    rows = []
    for r in _rows(lm):
        if is_child(r):
            if r.child in index_of:
                rows.append({"m": int(index_of[r.child]), "from": float(r.child_from), "to": float(r.child_to),
                             "start": float(r.start), "end": float(r.end), "easing": r.easing})
        elif r.joint in joint_ids:
            rows.append({"j": int(joint_ids[r.joint]), "v0": float(r.v0), "v1": float(r.v1), "start": float(r.start),
                         "end": float(r.end), "easing": r.easing if r.easing in EASINGS else "SMOOTH"})
    return {"name": lm.name, "seconds": float(lm.seconds), "rows": rows}


def _page_win(r):
    a = min(max(r["start"], 0.0), 100.0)
    b = min(max(r["end"], 0.0), 100.0)
    return (a, b) if a <= b else (b, a)


def _page_share(r, pct):
    a, b = _page_win(r)
    pct = min(max(pct, 0.0), 100.0)
    if b - a < 1e-9:
        return 1.0 if pct >= b else 0.0
    return ease(r["easing"], (pct - a) / (b - a))


def page_motion_values(motions, k: int, pct: float, depth: int = 0, path=()) -> dict:
    """fr_page.js ``motionValues`` with child rows (a recursion of ~15 lines of JavaScript): the same rule 1 and 2."""
    contribs = []
    for i, r in enumerate(motions[k]["rows"]):
        a = _page_win(r)[0]
        if "j" in r:
            contribs.append((a, i, r["j"], r["v0"] + (r["v1"] - r["v0"]) * _page_share(r, pct)))
        elif r["m"] not in path and depth + 1 < MAX_DEPTH and r["m"] != k:
            cp = r["from"] + (r["to"] - r["from"]) * _page_share(r, pct)
            for j, v in page_motion_values(motions, r["m"], cp, depth + 1, path + (k,)).items():
                contribs.append((a, i, j, v))
    out: dict = {}
    for a, _i, j, v in sorted(contribs, key=lambda c: (c[0], c[1])):
        if j in out and a > pct + EPS:
            continue
        out[j] = v
    return out


def page_joint_values(motions, positions, used) -> dict:
    """fr_page.js ``jointValues`` (0310's: the slider moved last wins a joint), over composites too."""
    out: dict = {}
    for k in sorted((k for k in range(len(motions)) if used[k]), key=lambda k: used[k]):
        out.update(page_motion_values(motions, k, positions[k]))
    return out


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
    """One master slider over several machines' lead motions. Its rows are ``ChildRow`` s whose ``child`` is a key the
    caller's ``lib`` understands – e.g. ("Crane 1", "Boom up") – and the joints come back as (machine, joint) keys, so
    two cranes with a joint of the same name never meet. The rules are the same as a composite's (it IS one)."""
    name: str
    rows: list = field(default_factory=list)
    events: list = field(default_factory=list)
    seconds: float = 10.0


def machines_lib(machines: dict):
    """``lib`` for a Sequence: ``machines`` = {machine: {lead motion name: LeadMotion}}; a child key (machine, name)
    gives that lead motion with its joints renamed (machine, joint)."""
    cache: dict = {}

    def look(key):
        if not isinstance(key, tuple) or len(key) != 2:
            return None
        if key in cache:
            return cache[key]
        mach, name = key
        lm = machines.get(mach, {}).get(name)
        if lm is None:
            return None
        rows = []
        for r in _rows(lm):
            if is_child(r):
                rows.append(ChildRow((mach, r.child), r.start, r.end, r.child_from, r.child_to, r.easing, r.stage))
            else:
                rows.append(Row((mach, r.joint), r.v0, r.v1, r.start, r.end, r.easing, r.stage))
        cache[key] = LeadMotion(key, rows, lm.seconds, lm.description)
        return cache[key]
    return look


def state_at(events, pct: float) -> dict:
    """{event name: True} for every event at or before ``pct`` – what holds at that position ("crane 2 carries")."""
    return {e.name: True for e in sorted(events, key=lambda e: e.at) if e.at <= pct + EPS}


def crossed(events, p_from: float, p_to: float) -> list:
    """The events a drag or a play from ``p_from`` to ``p_to`` passes, in the order it passes them (backwards too)."""
    lo, hi = sorted((p_from, p_to))
    hit = [e for e in events if lo < e.at <= hi] if p_to >= p_from else [e for e in events if lo <= e.at < hi]
    return sorted(hit, key=lambda e: e.at, reverse=p_to < p_from)
