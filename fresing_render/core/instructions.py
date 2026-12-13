"""Assembly instructions (task 0534, Make > Assembly instructions (PDF)…): the steps of an assembly sheet worked out
from an exploded view's Realistic take-apart, in plain Python. No Blender.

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

Each step lists its parts (``Line``: count x name, file) – counted as the parts list counts (task 0568,
``core/parts_list``: the same file + the same name = the same part); a sub-assembly that comes as one piece is one line
("sub-assembly, N parts").

**Not more than** ``MAX_PIECES`` pieces (the owner's pick Q2): a bigger target is refused in plain words (``TooMany``) –
pick a sub-assembly. The steps go to the render queue's job as plain data (``to_data`` / ``from_data``).

**A step's picture** (``blender/instructions.py``): ``state_at`` says per piece placed / new / hidden; a new piece stands
``step_distance`` off along its way; ``frame_distance`` frames the camera on what the picture shows.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

MAX_STEPS = 60           # more steps than this: neighbouring steps of a round are joined
MAX_PIECES = 300         # more pieces than this: refused (pick a sub-assembly; owner's pick Q2)
GAP = 1.3                # a new piece stands its own length along its way x this off its place (at most the plan's)
MARGIN = 0.08            # the picture's margin on each side
AXIS_REACH = 1.5         # a fastener's axis line is followed this many of its own lengths each way
TOUCH = 0.002            # m: boxes this close count as touching


class TooMany(ValueError):
    """More pieces than instructions can show (the words say what to do)."""


def too_many_words(n: int) -> str:
    return (f"Instructions of {n:,} pieces are not readable (at most {MAX_PIECES}): make a Realistic take-apart of a "
            "sub-assembly and pick that")


def check_size(n: int) -> None:
    if n > MAX_PIECES:
        raise TooMany(too_many_words(n))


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


def sub_note(n: int) -> str:
    return f"sub-assembly, {n} parts"


def lines_of(pieces: list) -> list:
    """Count x name lines of ``pieces``: one line per different part, counted as the parts list counts
    (``core.parts_list.rows``: same file + same name); a sub-assembly that comes as one piece is one line of its own."""
    from . import parts_list
    single = [parts_list.Part(p.name, p.file) for p in pieces if not p.parts]
    out = [Line(r.count, r.name, r.file) for r in parts_list.rows(single)]
    subs: dict = {}
    for p in pieces:
        if p.parts:
            k = (p.name.strip(), p.file.strip().casefold(), len(p.parts))
            if k not in subs:
                subs[k] = Line(0, p.name.strip(), p.file, sub_note(len(p.parts)))
            subs[k].count += 1
    return out + sorted(subs.values(), key=lambda ln: ln.name.casefold())


def line_key(ln: Line) -> tuple:
    """What makes two lines one item of the parts list (``core.parts_list.key_of`` + a sub-assembly's note)."""
    return (ln.file.strip().casefold(), ln.name.strip(), ln.note)


def plan(pieces: list, max_steps: int = MAX_STEPS) -> list:
    """The steps (``Step``) to put ``pieces`` together, step 1 = the base."""
    if not pieces:
        return []
    check_size(len(pieces))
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
    for start in sorted(loose, reverse=True):     # after the last step fitted before them (it leaves later)
        fs = loose[start]
        at = len(steps)
        for i in range(1, len(steps)):
            if steps[i].round_start < start - 1e-9:
                at = i
                break
        steps.insert(at, Step(0, "Fasten", [], list(fs), lines_of([by[u] for u in fs]), start))
    for i, st in enumerate(steps):
        st.number = i + 1
    return steps


def bill(steps: list) -> list:
    """The whole parts list with item numbers: [(item, Line, [step numbers])], in the order parts first appear."""
    out: dict = {}
    for s in steps:
        for ln in s.lines:
            k = line_key(ln)
            if k not in out:
                out[k] = [Line(0, ln.name, ln.file, ln.note), []]
            out[k][0].count += ln.count
            if s.number not in out[k][1]:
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


def items_of(bill_rows) -> dict:
    """{line key: item number} of a ``bill``."""
    return {line_key(ln): item for item, ln, _ in bill_rows}


def step_items(step: Step, items: dict, by: dict) -> dict:
    """{piece uid: item number} of the step's new pieces (balloons on its picture). ``by``: uid -> Piece."""
    out = {}
    for u in list(step.uids) + list(step.fasteners):
        p = by.get(u)
        if p is None:
            continue
        ln = lines_of([p])[0]
        if line_key(ln) in items:
            out[u] = items[line_key(ln)]
    return out


def step_distance(length: float, full: float) -> float:
    """How far a step's new piece stands off its place: its own length along its way + 30 %, at most the plan's
    distance ``full`` (the whole take-apart's distance sent the bolts out of the picture)."""
    full = max(0.0, float(full))
    return min(full, GAP * max(0.0, float(length))) if length > 0 else full


def frame_distance(pts, tx: float, ty: float, margin: float = MARGIN) -> tuple:
    """A perspective camera keeps its direction and moves back along it until every point fits with ``margin`` on each
    side. ``pts``: (n, 3) in the camera's frame with the camera at the points' box middle (looking along -z);
    ``tx`` / ``ty``: the half-width / half-height of the picture at distance 1. Returns (shift x, shift y, back) – the
    camera's new place in its own frame."""
    p = np.asarray(pts, float).reshape(-1, 3)
    if not len(p):
        return 0.0, 0.0, 1.0
    cx = (p[:, 0].max() + p[:, 0].min()) / 2.0
    cy = (p[:, 1].max() + p[:, 1].min()) / 2.0
    k = max(1e-6, 1.0 - 2.0 * margin)
    x, y, z = np.abs(p[:, 0] - cx), np.abs(p[:, 1] - cy), p[:, 2]
    back = float(max(np.max(z + x / (tx * k)), np.max(z + y / (ty * k))))
    return float(cx), float(cy), max(back, float(z.max()) + 1e-3)


def ortho_scale(pts, aspect: float, margin: float = MARGIN) -> tuple:
    """An orthographic camera: (shift x, shift y, the camera's ortho_scale = the picture's wider side in m).
    ``aspect`` = width / height."""
    p = np.asarray(pts, float).reshape(-1, 3)
    if not len(p):
        return 0.0, 0.0, 1.0
    cx = (p[:, 0].max() + p[:, 0].min()) / 2.0
    cy = (p[:, 1].max() + p[:, 1].min()) / 2.0
    k = max(1e-6, 1.0 - 2.0 * margin)
    w = float(p[:, 0].max() - p[:, 0].min()) / k
    h = float(p[:, 1].max() - p[:, 1].min()) / k
    return float(cx), float(cy), max(w, h * aspect, 1e-4) if aspect >= 1.0 else max(w / aspect, h, 1e-4)


# ---------------------------------------------------------------------------
# the hand-over to the render queue's job (plain data)
# ---------------------------------------------------------------------------

def to_data(steps: list, pieces: list | None = None) -> dict:
    out = {"steps": [{"number": s.number, "title": s.title, "uids": list(s.uids), "fasteners": list(s.fasteners),
                      "round_start": float(s.round_start),
                      "lines": [[ln.count, ln.name, ln.file, ln.note] for ln in s.lines]} for s in steps]}
    if pieces is not None:
        out["pieces"] = [{"uid": p.uid, "name": p.name, "file": p.file, "fastener": bool(p.fastener),
                          "parts": [list(x) for x in p.parts]} for p in pieces]
    return out


def from_data(data: dict) -> tuple:
    """(steps, {uid: Piece without boxes}) from ``to_data``."""
    steps = [Step(int(d["number"]), str(d["title"]), list(d["uids"]), list(d.get("fasteners", [])),
                  [Line(int(c), str(n), str(f), str(t)) for c, n, f, t in d.get("lines", [])],
                  float(d.get("round_start", 0.0))) for d in data.get("steps", [])]
    by = {d["uid"]: Piece(d["uid"], d["name"], d.get("file", ""), bool(d.get("fastener")),
                          parts=[tuple(x) for x in d.get("parts", [])]) for d in data.get("pieces", [])}
    return steps, by


def summary(steps: list) -> str:
    """"7 steps · 8 pictures"."""
    from .words import plural
    return f"{plural(len(steps), 'step')} · {plural(len(steps) + 1, 'picture')}"
