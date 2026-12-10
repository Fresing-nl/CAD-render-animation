"""Assembly instructions (task 0534, PROTOTYPE on prep/0534-assembly-instructions – never merged): the steps of an
assembly sheet worked out from an exploded view's take-apart, in plain Python. No Blender.

``blender`` side hands over the view's pieces (``Piece``): uid, name, file, fastener or not, the box at the CAD place
(world m), a fastener's / round part's axis, its window on the slider (Realistic take-apart: its round's) and its
status (base / out / stays) plus the parts inside it (a sub-assembly that leaves as one piece lists its parts).

**The steps** (``plan``) – assembly order is the take-apart backwards:

1. **Step 1 – start with:** the base and every piece that stays (no way out, or kept in place).
2. The other pieces in the reverse of the order they leave in (the later a piece's window starts, the earlier it is
   fitted). Rounds are too coarse to be steps (the Heavy machine: 2,992 pieces in 5 rounds), so **each piece that is
   not a fastener is a step of its own**, ties broken by distance from the base (nearest first), then name.
3. **Fasteners join the step of the piece they hold** (``holds``): the piece fitted last before the fastener whose box
   the fastener's axis line runs into within its length. A fastener that holds nothing found that way goes in a step
   "Fasten" of its round.
4. **The same piece several times in one round** (same name and file, no fasteners of different kinds) is one step:
   "Fit 4 x WHEEL".
5. ``max_steps``: past it, neighbouring steps of the same round are joined (pictures stay readable, the PDF short).

Each step lists its parts (``Line``: count x name, file) – a sub-assembly that comes as one piece is one line
("sub-assembly, N parts").
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

MAX_STEPS = 60           # more steps than this: neighbouring steps of a round are joined
AXIS_REACH = 1.5         # a fastener's axis line is followed this many of its own lengths each way
TOUCH = 0.002            # m: boxes this close count as touching


@dataclass
class Piece:
    uid: str
    name: str
    file: str = ""
    fastener: bool = False
    lo: tuple = (0.0, 0.0, 0.0)
    hi: tuple = (0.0, 0.0, 0.0)
    axis: tuple | None = None                  # (point, unit direction) world m, or None
    window: tuple | None = None                # (start, end) 0 … 1 on the slider; None = the whole slider
    status: str = "out"                        # "base", "out", "stays"
    parts: list = field(default_factory=list)  # [(name, file)] inside it (a sub-assembly); empty = the piece itself


@dataclass
class Line:
    count: int
    name: str
    file: str = ""
    note: str = ""                             # "sub-assembly, 12 parts"


@dataclass
class Step:
    number: int
    title: str
    uids: list
    fasteners: list = field(default_factory=list)   # uids of the fasteners fitted in this step
    lines: list = field(default_factory=list)       # [Line]
    round_start: float = 0.0


def _centre(p: Piece) -> np.ndarray:
    return (np.asarray(p.lo, float) + np.asarray(p.hi, float)) / 2.0


def _size(p: Piece) -> float:
    return float(np.linalg.norm(np.asarray(p.hi, float) - np.asarray(p.lo, float)))


def _ray_box(o, d, lo, hi, t0: float, t1: float) -> bool:
    """Does the segment o + t d, t in [t0, t1], meet the box (lo, hi) grown by TOUCH?"""
    lo = np.asarray(lo, float) - TOUCH
    hi = np.asarray(hi, float) + TOUCH
    for k in range(3):
        if abs(d[k]) < 1e-12:
            if o[k] < lo[k] or o[k] > hi[k]:
                return False
            continue
        a, b = (lo[k] - o[k]) / d[k], (hi[k] - o[k]) / d[k]
        a, b = min(a, b), max(a, b)
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return False
    return True


def holds(f: Piece, p: Piece) -> bool:
    """Does fastener ``f`` hold piece ``p`` – its axis line (or, without an axis, its box) reaches ``p``'s box?"""
    if f.axis is None:
        lo, hi = np.asarray(f.lo) - TOUCH, np.asarray(f.hi) + TOUCH
        return bool(np.all(lo <= np.asarray(p.hi)) and np.all(np.asarray(p.lo) <= hi))
    a, d = np.asarray(f.axis[0], float), np.asarray(f.axis[1], float)
    c = _centre(f)
    o = a + d * float(np.dot(c - a, d))            # the fastener's middle on its axis (the axis point can be anywhere)
    reach = max(_size(f), 1e-3) * AXIS_REACH
    return _ray_box(o, d, p.lo, p.hi, -reach, reach)


def _start(p: Piece) -> float:
    return 0.0 if p.window is None else float(p.window[0])


def _kind_key(p: Piece) -> tuple:
    return (p.name.strip(), p.file.strip().casefold(), tuple(sorted(p.parts)))


def lines_of(pieces: list) -> list:
    """Count x name lines of ``pieces`` (one line per different part; a sub-assembly one line)."""
    by: dict = {}
    for p in pieces:
        note = f"sub-assembly, {len(p.parts)} parts" if p.parts else ""
        k = (p.name.strip(), p.file, note)
        by[k] = by.get(k, 0) + 1
    return [Line(n, name, file, note) for (name, file, note), n in sorted(by.items(), key=lambda kv: kv[0][0].casefold())]


def plan(pieces: list, max_steps: int = MAX_STEPS) -> list:
    """The steps (``Step``) to put ``pieces`` together, step 1 = the base."""
    if not pieces:
        return []
    by = {p.uid: p for p in pieces}
    base = [p for p in pieces if p.status in ("base", "stays")]
    if not base:                                   # no base given: the biggest piece
        base = [max(pieces, key=_size)]
    base_uids = {p.uid for p in base}
    bc = np.mean([_centre(p) for p in base], axis=0)
    movers = [p for p in pieces if p.uid not in base_uids]
    held = [p for p in movers if not p.fastener]
    fast = [p for p in movers if p.fastener]

    # assembly order of the held pieces: the last to leave first, nearest the base first, then by name
    held.sort(key=lambda p: (-_start(p), float(np.linalg.norm(_centre(p) - bc)), p.name.casefold(), p.uid))

    # group identical pieces of one round
    groups: list = []
    for p in held:
        g = groups[-1] if groups else None
        if g and _kind_key(by[g[0]]) == _kind_key(p) and abs(_start(by[g[0]]) - _start(p)) < 1e-9:
            g.append(p.uid)
        else:
            groups.append([p.uid])

    # fasteners: to the group fitted last before them (their window starts earlier = fitted later) that they hold
    order_of = {uid: i for i, g in enumerate(groups) for uid in g}
    to_group: dict = {}
    loose: dict = {}
    for f in sorted(fast, key=lambda p: (-_start(p), p.name.casefold(), p.uid)):
        best = None
        for gi in range(len(groups) - 1, -1, -1):
            if any(_start(by[u]) > _start(f) - 1e-9 and holds(f, by[u]) for u in groups[gi]):
                best = gi
                break
        if best is None and any(holds(f, b) for b in base):
            best = -1                              # holds the base only: fitted with it in step 1
        if best is None:
            loose.setdefault(round(_start(f), 9), []).append(f.uid)
        else:
            to_group.setdefault(best, []).append(f.uid)

    # join neighbouring groups of one round while there are too many steps
    while len(groups) + 1 + len(loose) > max_steps:
        best = None
        for i in range(len(groups) - 1):
            if abs(_start(by[groups[i][0]]) - _start(by[groups[i + 1][0]])) < 1e-9:
                n = len(groups[i]) + len(groups[i + 1])
                if best is None or n < best[0]:
                    best = (n, i)
        if best is None:
            break
        i = best[1]
        groups[i] = groups[i] + groups.pop(i + 1)
        fs = to_group.pop(i + 1, [])
        to_group.setdefault(i, []).extend(fs)
        to_group = {(k - 1 if k > i + 1 else k): v for k, v in to_group.items()}

    base_f = to_group.pop(-1, [])

    steps = [Step(1, "Start with", [p.uid for p in base], list(base_f),
                  lines_of(base + [by[u] for u in base_f]), 1.0)]
    for gi, g in enumerate(groups):
        ps = [by[u] for u in g]
        fs = to_group.get(gi, [])
        title = ("Fit " + (f"{len(ps)} x " if len(ps) > 1 and len({_kind_key(p) for p in ps}) == 1 else "")
                 + (ps[0].name if len({_kind_key(p) for p in ps}) == 1 else f"{len(ps)} pieces"))
        if fs:
            title += " and fasten"
        steps.append(Step(len(steps) + 1, title, g, list(fs), lines_of(ps + [by[u] for u in fs]), _start(ps[0])))
    for start in sorted(loose, reverse=True):
        fs = loose[start]
        steps.append(Step(len(steps) + 1, "Fasten", [], list(fs), lines_of([by[u] for u in fs]), start))
    return steps


def bill(steps: list) -> list:
    """The whole parts list with item numbers: [(item, Line, [step numbers])], in the order parts first appear."""
    out: dict = {}
    for s in steps:
        for ln in s.lines:
            k = (ln.name, ln.file, ln.note)
            if k not in out:
                out[k] = [Line(0, ln.name, ln.file, ln.note), []]
            out[k][0].count += ln.count
            out[k][1].append(s.number)
    return [(i + 1, ln, nums) for i, (ln, nums) in enumerate(out.values())]


def state_at(steps: list, k: int) -> dict:
    """What a picture of step ``k`` (1-based) shows: {uid: "placed" | "new" | "hidden"} – earlier steps' pieces in
    place, this step's pieces arriving (drawn at their exploded place, trail lines to where they go), later ones not
    there yet."""
    out = {}
    for s in steps:
        word = "placed" if s.number < k else ("new" if s.number == k else "hidden")
        for u in list(s.uids) + list(s.fasteners):
            out[u] = word
    if k == 1:                                    # the first step shows the base as placed
        out.update({u: "placed" for u in steps[0].uids})
    return out
