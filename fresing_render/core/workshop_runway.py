"""Overhead cranes on a runway in a workshop room (task 0623a, Surroundings W3 P0; designed in prep P0623,
``tasks/0623_prep/DESIGN.md`` §3, §4) – worked out from the workshop's settings. Pure Python, no Blender.

**Saved** (CLAUDE.md 6: choices only): a workshop (``core/workshop.py``) keeps its cranes in ``ws.cranes``, one plain
dict per **runway** –

    {"id": "k1", "room": "r1", "on": "auto", "bay": 0, "rail_z": None,
     "cranes": [{"capacity_t": 10, "girders": 2, "hook_low": 0.8, "control": "PENDANT", ...}, ...]}

The user's choices are the room, what carries the beams (``on``: "auto" = the room's columns when it has them, else
brackets on its walls; "columns"; "walls"), which bay of a grid (``bay``: 0 = by itself), the rail's height (``None``
= as high as fits) and per crane the choices of ``core.workshop_crane.Crane`` that are the user's (``OWN``). The span,
the runway's length, the rail's height, the brackets and where each model stands are worked out here from the room
**as built** (``plan``, from ``core.workshop.room_frames``), so the crane follows a corner moved, an eaves height
changed, columns switched on. Keys this version does not know stay in the dict as they are (a newer app's).

**The rules** (rules of thumb, not a design; the owner's answers to DESIGN §11, 14 Dec 2026):

* the rails run along u (the room's ridge / long side), over the room's two outer column rows – a grid: the bay
  ``bay`` (by itself the first) – or, without columns, along its walls; the bridge's ends keep ``SIDE_GAP`` from the
  columns' inner flanges or the walls' inner faces (Q2);
* the span = the faces' distance − 2 × (the bridge's reach past a rail + ``SIDE_GAP``), the reach from the sizes
  (``core.workshop_crane.envelope``; the two depend on each other: worked out until it settles);
* the runway runs from end wall to end wall, ``END_GAP`` off their inner faces;
* the rail is as high as lets the crane's highest point keep ``TOP_GAP`` under the roof's underside over the whole
  width the bridge sweeps, and – when the room has lamps – ``LAMP_ZONE`` more, so the lamps hang above the crane (Q1;
  ``Placed.lamp_drop`` = the room's lamp drop that does it); or the user's height (Q5; a sentence when the crane then
  reaches the roof);
* a second crane on a runway parks at its far end, its model turned half a turn; each crane's bridge leaves the
  other's parked length free (``Crane.keep_free``, Q3). Two at most;
* **no model** (the entry stays, with a sentence, so Ctrl+Z or a new room brings it back) where a crane cannot stand:
  its room is gone, has no roof (Q8), is not a rectangle where the bridge sweeps or has a room or wall standing in
  that area, is too narrow, too short or too low for the crane, or the entry cannot be read.

``check(ws)`` gives the sentences as ``core.workshop.Problem`` (numbers in the user's units through
``Problem.sentence``); ``core.workshop.check`` ends with them.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import workshop as W
from . import workshop_steel as ST
from . import workshop_crane as C

SIDE_GAP = 0.10        # m: the bridge's end (end carriage, buffers, collector) to a column's or wall's face (Q2)
TOP_GAP = 0.20         # m: the crane's highest point under the roof (Q2)
LAMP_ZONE = 0.35       # m: room for a lamp between the crane's top and the roof (Q1)
LAMP_CLEAR = 0.10      # m: a lamp's lowest point above the crane's highest
END_GAP = 0.05         # m: the runway's end to an end wall's inner face
BRACKET_MIN = 3.0      # m: brackets stand at least this far apart (columns closer than that: fewer brackets)
MOST = 2               # cranes on one runway (Q3)
OWN = ("capacity_t", "girders", "hook_low", "control", "pendant_at", "walkway", "colour", "colour_trolley",
       "colour_hook", "colour_runway", "remote", "name")
ON = ("auto", "columns", "walls")
_NUMBERS = ("capacity_t", "girders", "hook_low", "pendant_at")
_TEXTS = ("control", "walkway", "colour", "colour_trolley", "colour_hook", "colour_runway", "name")
_WORDS = {"capacity_t": "its capacity", "girders": "its girders", "hook_low": "the hook's lowest point",
          "pendant_at": "the pendant's place", "control": "its control", "walkway": "its walkway",
          "colour": "its colour", "colour_trolley": "the trolley's colour", "colour_hook": "the hook block's colour",
          "colour_runway": "the runway's colour", "remote": "its remote", "name": "its name"}


@dataclass
class Placed:
    """One crane as it stands: its id ("k1" for the first on runway k1, "k1.2" the second), its choices (fitted: the
    model is made from these), its model's place (4 x 4, rows; ``[]`` = no model: see ``problems``), and the problems
    (``core.workshop.Problem``; [] = it fits)."""
    id: str
    runway: str
    index: int
    crane: C.Crane
    matrix: list
    problems: list = field(default_factory=list)
    room: str = ""
    rails: tuple = ()                # ((x, y) start, (x, y) end) of each rail, world – for the view and the tests
    area: tuple = ()                 # the four corners (x, y) of the floor area the bridge sweeps
    lamp_drop: float | None = None   # the room's lamp drop that keeps its lamps above the crane (None: no lamps)
    carried: str = ""                # "columns" / "walls": what carries the runway as built
    rail_fit: float | None = None    # the rail's height "as high as fits" (whatever ``rail_z`` the user typed)

    @property
    def made(self) -> bool:
        return bool(self.matrix)


def crane_id(runway: str, index: int) -> str:
    return runway if index == 0 else f"{runway}.{index + 1}"


def _q(text) -> str:
    return W._q(text)


def _room_words(rf) -> str:
    return f"\"{_q(rf.name or rf.id)}\""


def _crane_words(choices: dict, cid: str) -> str:
    name = choices.get("name")
    return f"The crane \"{_q(name if isinstance(name, str) and name else C.Crane.name)}\""


def _rows(vs: list, tol: float = 0.05) -> list:
    out = []
    for v in sorted(vs):
        if out and abs(v - out[-1][-1]) <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return [sum(r) / len(r) for r in out]


def _spread_out(us: list, least: float) -> list:
    """Places along a runway at least ``least`` apart (the first and the last kept)."""
    us = sorted(us)
    out = []
    for u in us:
        if not out or u - out[-1] >= least - 1e-9:
            out.append(u)
    if len(us) > 1 and out[-1] != us[-1]:
        if us[-1] - out[-1] < least and len(out) > 1:
            out[-1] = us[-1]
        else:
            out.append(us[-1])
    return out


# ------------------------------------------------------------------------------------- reading an entry in words

def _own_of(raw: dict, cid: str, out: list) -> dict:
    """The user's choices of one crane, every value of the right kind (a wrong one is left out – the crane takes its
    start value – and said)."""
    own = {}
    for k in OWN:
        if k not in raw:
            continue
        v = raw[k]
        if k in _NUMBERS:
            ok = not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v)
        elif k in _TEXTS:
            ok = isinstance(v, str)
        else:
            ok = isinstance(v, bool)
        if ok:
            own[k] = v
        else:
            out.append(W.Problem("crane_setting", f"{_crane_words(raw, cid)}: {_WORDS[k]} is not "
                                                  f"{'a number' if k in _NUMBERS else 'text' if k in _TEXTS else 'yes or no'}"
                                                  f" – the start value is used.", ("crane", cid), stops=False))
    return own


def _entry_of(e) -> tuple:
    """(id, room, on, bay, rail_z, [raw crane dicts], [problems]) of a runway entry; ``id`` None = it cannot be
    read at all."""
    if not isinstance(e, dict):
        return None, None, None, None, None, [], [W.Problem(
            "crane_broken", "One of this workshop's cranes cannot be read: it is not a crane's settings. It is "
                            "left out.", ("workshop", ""))]
    rid = e.get("id")
    if not isinstance(rid, str) or not rid:
        return None, None, None, None, None, [], [W.Problem(
            "crane_broken", "One of this workshop's cranes has no name of its own (its id): it is left out.",
            ("workshop", ""))]
    probs = []
    room = e.get("room")
    on = e.get("on", "auto")
    if on not in ON:
        probs.append(W.Problem("crane_setting", f"The runway {_q(rid)}: what carries it is \"{_q(on)}\", not one of "
                                                f"{', '.join(ON)} – \"auto\" is used.", ("crane", rid), stops=False))
        on = "auto"
    bay = e.get("bay", 0)
    if isinstance(bay, bool) or not isinstance(bay, (int, float)) or not math.isfinite(bay) or bay < 0:
        probs.append(W.Problem("crane_setting", f"The runway {_q(rid)}: its bay is not a whole number – it picks "
                                                f"one by itself.", ("crane", rid), stops=False))
        bay = 0
    rz = e.get("rail_z")
    if rz is not None and (isinstance(rz, bool) or not isinstance(rz, (int, float)) or not math.isfinite(rz)):
        probs.append(W.Problem("crane_setting", f"The runway {_q(rid)}: its rail height is not a number – it is "
                                                f"as high as fits.", ("crane", rid), stops=False))
        rz = None
    cranes = e.get("cranes", [])
    if not isinstance(cranes, list):
        probs.append(W.Problem("crane_broken", f"The runway {_q(rid)}: its cranes cannot be read.", ("crane", rid)))
        cranes = []
    raws = []
    for i, c in enumerate(cranes):
        if isinstance(c, dict):
            raws.append(c)
        else:
            probs.append(W.Problem("crane_broken", f"The runway {_q(rid)}: its crane {i + 1} cannot be read – it is "
                                                   f"left out.", ("crane", rid)))
    return rid, room, on, int(bay), (None if rz is None else float(rz)), raws, probs


# ------------------------------------------------------------------------------------------- the area it sweeps

def _crosses(a, b, lo_u, hi_u, lo_v, hi_v) -> bool:
    """Does the segment a-b (u, v) come into the open rectangle?"""
    t0, t1 = 0.0, 1.0
    du, dv = b[0] - a[0], b[1] - a[1]
    for p, q in ((-du, a[0] - lo_u), (du, hi_u - a[0]), (-dv, a[1] - lo_v), (dv, hi_v - a[1])):
        if abs(p) < 1e-12:
            if q <= 0.0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 >= t1:
                return False
    return t1 - t0 > 1e-9


def _in_poly(poly_uv, u, v) -> bool:
    inside = False
    n = len(poly_uv)
    for i in range(n):
        (ax, ay), (bx, by) = poly_uv[i], poly_uv[(i + 1) % n]
        if (ay > v) != (by > v) and u < ax + (v - ay) * (bx - ax) / (by - ay):
            inside = not inside
    return inside


def _sweep_problem(rf, ws, lo_u, hi_u, lo_v, hi_v, cid: str, words: str) -> list:
    """Whether the floor area the bridge sweeps (u, v bounds) lies in the room, clear of rooms and walls standing in
    it, and of the workshop's own columns: [] or the problems."""
    tol = 1e-3
    g = rf.wall_gap - tol
    box = (lo_u - g, hi_u + g, lo_v - g, hi_v + g)
    outline = [rf.uv(x, y) for x, y in rf.outline]
    out = []
    corners = ((lo_u, lo_v), (hi_u, lo_v), (hi_u, hi_v), (lo_u, hi_v))
    bad = not all(_in_poly(outline, u, v) for u, v in corners) or any(
        _crosses(outline[i], outline[(i + 1) % len(outline)], *box) for i in range(len(outline)))
    if bad:
        out.append(W.Problem("crane_shape", f"{words} cannot run in {_room_words(rf)}: the room is not a rectangle "
                                            f"where its bridge would sweep. Draw walls that give it a rectangular "
                                            f"room.", ("room", rf.id)))
        return out
    for hole in rf.holes:
        h = [rf.uv(x, y) for x, y in hole]
        if any(_crosses(h[i], h[(i + 1) % len(h)], *box) for i in range(len(h))) or \
                any(_in_poly(h, u, v) for u, v in corners):
            out.append(W.Problem("crane_inside", f"A room stands in {_room_words(rf)} where {words.lower()[0]}"
                                                 f"{words[1:]} would sweep: move it, or take the crane out.",
                                 ("room", rf.id)))
            return out
    for a, b, h in rf.spurs:
        ua, ub = rf.uv(*a), rf.uv(*b)
        if _crosses(ua, ub, lo_u - h, hi_u + h, lo_v - h, hi_v + h):
            out.append(W.Problem("crane_inside", f"A wall stands in {_room_words(rf)} where {words[0].lower()}"
                                                 f"{words[1:]} would sweep: move it, or take the crane out.",
                                 ("room", rf.id)))
            return out
    return out


def _columns_in_the_way(rf, ws, lo_u, hi_u, lo_v, hi_v, cid: str, words: str) -> list:
    """The workshop's own columns (``ws.columns``) standing where the bridge sweeps."""
    out = []
    for c in ws.columns if isinstance(ws.columns, list) else []:
        try:
            x, y = float(c.x), float(c.y)
            sec = W._section(c.section, rf.eaves)
        except (AttributeError, TypeError, ValueError):
            continue
        if not (math.isfinite(x) and math.isfinite(y)):
            continue
        if c.height is not None and isinstance(c.height, (int, float)) and c.height < 1.0:
            continue                                     # (a stub: the bridge passes high over it)
        u, v = rf.uv(x, y)
        r = math.hypot(sec[0], sec[1]) / 2.0
        if lo_u - r < u < hi_u + r and lo_v - r < v < hi_v + r and _in_poly([rf.uv(*p) for p in rf.outline], u, v):
            out.append(W.Problem("crane_column", f"The column {_q(c.id)} stands where {words[0].lower()}{words[1:]} "
                                                 f"sweeps: move it out, or take it away.", ("column", c.id)))
    return out


# ---------------------------------------------------------------------------------------------------- the plan

def plan(ws: W.Workshop, frames: dict | None = None) -> list:
    """Every crane of ``ws`` as it stands (``Placed``), runway by runway. ``frames``: ``core.workshop.room_frames``
    when the caller has them."""
    entries = ws.cranes if isinstance(getattr(ws, "cranes", None), list) else []
    if not entries:
        return []
    frames = W.room_frames(ws) if frames is None else frames
    out = []
    seen = set()
    for e in entries:
        out += _plan_runway(ws, frames, e, seen)
    return out


def _nothing(rid, raws, probs, room="") -> list:
    return [Placed(crane_id(rid, i), rid, i, C.Crane(), [], list(probs), room) for i in range(max(1, len(raws)))]


def _plan_runway(ws, frames, e, seen: set) -> list:
    rid, room, on, bay, want, raws, probs = _entry_of(e)
    if rid is None:
        return [Placed("", "", 0, C.Crane(), [], probs)]
    if rid in seen:
        return [Placed(rid, rid, 0, C.Crane(), [], [W.Problem(
            "crane_broken", f"Two cranes of this workshop have the same id ({_q(rid)}): the second is left out.",
            ("crane", rid))])]
    seen.add(rid)
    if not raws:
        return [Placed(rid, rid, 0, C.Crane(), [], probs or [W.Problem(
            "crane_broken", f"The runway {_q(rid)} has no crane on it: it is left out.", ("crane", rid))])]
    own = [_own_of(r, crane_id(rid, i), probs) for i, r in enumerate(raws)]
    words = _crane_words(raws[0], rid)
    rf = frames.get(room) if isinstance(room, str) else None
    if rf is None:
        return _nothing(rid, raws, probs + [W.Problem(
            "crane_room", f"{words} has no room: its walls were changed. Pick a room and add the crane again.",
            ("crane", rid))], room if isinstance(room, str) else "")
    if rf.roof == "open":
        return _nothing(rid, raws, probs + [W.Problem(
            "crane_roof", f"{_room_words(rf)} has no roof: an overhead crane needs a hall round it (a gantry crane "
                          f"for a yard comes later).", ("room", rf.id))], rf.id)
    if len(raws) > MOST:
        probs.append(W.Problem("crane_many", f"The runway {_q(rid)} has {len(raws)} cranes: two share a runway at "
                                             f"most – the others are left out.", ("crane", rid)))
        own = own[:MOST]
    gap = rf.wall_gap
    cols = rf.columns if on in ("auto", "columns") else []
    if on == "columns" and not cols:
        probs.append(W.Problem("crane_on", f"{_room_words(rf)} has no columns: the runway is on brackets on its "
                                           f"walls.", ("crane", rid), stops=False))
    if on == "walls" and rf.columns:
        probs.append(W.Problem("crane_on", f"The columns of {_room_words(rf)} stand along its walls: the runway is "
                                           f"on the columns.", ("crane", rid), stops=False))
        cols = rf.columns
    if cols:
        rows = _rows([rf.uv(x, y)[1] for x, y, _h in cols])
        if len(rows) < 2:
            cols = []
    if cols:
        k = bay
        if len(rows) > 2:
            if not 0 < k < len(rows):
                if k:
                    probs.append(W.Problem("crane_bay", f"{_room_words(rf)} has {len(rows) - 1} bays, not "
                                                        f"{k}: the crane runs in the first.", ("crane", rid),
                                           stops=False))
                k = 1
            v_lo, v_hi = rows[k - 1], rows[k]
        else:
            v_lo, v_hi = rows[0], rows[-1]
        face = rf.section[0] / 2.0
        face_lo, face_hi = v_lo + face, v_hi - face
        carried = "columns"
        us_b = [rf.uv(x, y)[0] for x, y, _h in cols
                if abs(rf.uv(x, y)[1] - v_lo) < 0.05 or abs(rf.uv(x, y)[1] - v_hi) < 0.05]
    else:
        face_lo, face_hi = rf.vmin + gap, rf.vmax - gap
        carried = "walls"
        us_b = None
    u0, u1 = rf.umin + gap + END_GAP, rf.umax - gap - END_GAP
    length = u1 - u0
    if length > C.LENGTH:                                # (0617 makes runways up to 500 m)
        probs.append(W.Problem("crane_long", f"{_room_words(rf)} is longer than a runway is made ({{most}}): the "
                                             f"runway ends {{left}} before its far end wall.", ("crane", rid),
                               {"most": (C.LENGTH, "distance"), "left": (length - C.LENGTH, "distance")},
                               stops=False))
        u1, length = u0 + C.LENGTH, C.LENGTH
    vm = (face_lo + face_hi) / 2.0
    width = face_hi - face_lo
    # the span follows the faces: the bridge's reach depends on its sizes, and they on the span
    span = max(C.SPAN[0], min(C.SPAN[1], width - 2.0 * (0.3 + SIDE_GAP)))
    reach = top = 0.0
    for _ in range(8):
        envs = [C.envelope(C.Crane(span=span, length=max(length, 1.0), rail_z=6.0, **o)) for o in own]
        reach = max(en.side for en in envs)
        top = max(en.top for en in envs)
        want_span = width - 2.0 * (reach + SIDE_GAP)
        new = max(C.SPAN[0], min(C.SPAN[1], want_span))
        if abs(new - span) < 1e-5:
            span = new
            break
        span = new
    envs = [C.envelope(C.Crane(span=span, length=max(length, 1.0), rail_z=6.0, **o)) for o in own]
    reach, top = max(en.side for en in envs), max(en.top for en in envs)
    if (width - span) / 2.0 - reach < SIDE_GAP - 1e-6 and span > C.SPAN[0] + 1e-6:
        span = max(C.SPAN[0], width - 2.0 * (reach + SIDE_GAP) - 1e-4)
    side_left = (width - span) / 2.0 - reach
    if side_left > SIDE_GAP + 0.05 and span >= C.SPAN[1] - 1e-6:
        probs.append(W.Problem("crane_wide", f"{words} spans {{most}} at most: its rails stand {{gap}} in from the "
                                             f"{carried} of {_room_words(rf)} (on longer brackets).", ("crane", rid),
                               {"most": (C.SPAN[1], "distance"), "gap": ((width - span) / 2.0, "distance")},
                               stops=False))
    fits_across = side_left >= SIDE_GAP - 1e-6
    # the roof's underside over the width the bridge sweeps (its lowest point there), the lamps' room under it
    lo_v, hi_v = vm - span / 2.0 - reach, vm + span / 2.0 + reach
    # task 0624a: the lowest thing over the sweep – roof steel (trusses, rafters, purlins), a saw-tooth's valleys
    ceiling = ST.lowest(ws, rf.id, lo_v, hi_v) if rf.roof != "open" else rf.eaves
    lamps = rf.lamps in ("highbay", "line")
    top_free = ceiling - TOP_GAP - (LAMP_ZONE if lamps else 0.0)
    rz_fit = top_free - top
    rz = rz_fit if want is None else want
    if not fits_across:
        probs.append(W.Problem("crane_fit", f"{words} does not fit between the {carried} of {_room_words(rf)}: they "
                                            f"are {{have}} apart, and a crane needs at least {{need}}.",
                               ("crane", rid), {"have": (width, "distance"),
                                                "need": (C.SPAN[0] + 2.0 * (reach + SIDE_GAP), "distance")}))
    # the crane as it would be made: 0617's ``fitted`` raises a rail too low for it and lengthens a runway too short
    sized = [C.fitted(C.Crane(span=span, length=length, rail_z=rz, **o)) for o in own]
    need_rail = max(c.rail_z for c in sized)
    need_len = max(C.sizes(c).min_length for c in sized)
    if length < need_len - 1e-6:
        probs.append(W.Problem("crane_short", f"{_room_words(rf)} is too short for {words[0].lower()}{words[1:]}: "
                                              f"its runway would be {{have}} long, and it needs at least {{need}}.",
                               ("crane", rid), {"have": (length, "distance"), "need": (need_len, "distance")}))
    low = False
    if need_rail > rz + 1e-6:
        if want is None:
            low = True
            probs.append(W.Problem("crane_low", f"{_room_words(rf)} is too low for {words[0].lower()}{words[1:]}: its "
                                                f"rail must be at least {{need}} high, and then it reaches the roof. "
                                                f"Pick a smaller crane or raise the eaves.",
                                   ("crane", rid), {"need": (need_rail, "distance")}))
        else:
            probs.append(W.Problem("crane_raised", f"{words} needs its rail at least {{need}} high: it is raised "
                                                   f"from the {{was}} you typed.", ("crane", rid),
                                   {"need": (need_rail, "distance"), "was": (want, "distance")}, stops=False))
        rz = need_rail
    if want is not None and rz > rz_fit + 1e-6:
        probs.append(W.Problem("crane_high", f"The rail of {words[0].lower()}{words[1:]} is {{have}} high, but the "
                                             f"crane then reaches the roof{' or the lamps' if lamps else ''}: at most "
                                             f"{{most}}.", ("crane", rid),
                               {"have": (rz, "distance"), "most": (rz_fit, "distance")}))
    for o in own:                                       # 0617's words for a choice it brings in range (R9)
        raw = C.Crane(span=span, length=max(length, need_len), rail_z=max(rz, need_rail), **o)
        said_all = C.problems(raw)
        for said in said_all:
            probs.append(W.Problem("crane_choice", f"{words}: {_q(said[:1].lower() + said[1:])}", ("crane", rid),
                                   stops=False))
        fit = C.fitted(raw)
        for k in ("hook_low",):                         # (pendant_at is a share: fitted only clamps it to ±1)
            if k in o and abs(float(getattr(fit, k)) - float(o[k])) > 1e-6 and not said_all:
                probs.append(W.Problem("crane_choice", f"{words}: {_WORDS[k]} is {{now}}, not the {{was}} you typed "
                                                       f"(as far as this crane can).", ("crane", rid),
                                       {"now": (float(getattr(fit, k)), "distance"), "was": (float(o[k]), "distance")},
                                       stops=False))
    lamp_drop = None
    if lamps:
        lamp_drop = max(0.05, math.floor((rf.eaves - (rz + top + LAMP_CLEAR)) * 100.0 + 1e-6) / 100.0)
        if rf.lamp_drop > lamp_drop + 1e-6:
            probs.append(W.Problem("crane_lamps", f"The lamps of {_room_words(rf)} hang in the crane's way: a lamp "
                                                  f"drop of {{drop}} or less keeps them above it.", ("room", rf.id),
                                   {"drop": (lamp_drop, "size")}, stops=False))
    shape = _sweep_problem(rf, ws, u0, u1, lo_v, hi_v, rid, words) if fits_across else []
    probs += shape
    in_way = _columns_in_the_way(rf, ws, u0, u1, lo_v, hi_v, rid, words)
    probs += in_way
    no_model = bool(shape) or bool(in_way) or not fits_across or length < need_len - 1e-6 or low
    if no_model:                                         # (no lamp drop can help a crane that cannot stand)
        probs[:] = [x for x in probs if x.code != "crane_lamps"]
    # the brackets: where the beams are carried (the columns' places along u, or every bay on the walls)
    if us_b is None:
        bay_len = W.sizes(rf.eaves).bay
        n = max(1, int(round(length / bay_len)))
        us_b = [u0 + length * k / n for k in range(n + 1)]
    us_b = _spread_out([u for u in us_b if u0 - 1e-6 <= u <= u1 + 1e-6], BRACKET_MIN)
    out_reach = width / 2.0 - span / 2.0                    # a rail's centre to its face
    n = len(own)
    free = [2.0 * C.sizes(c).park for c in sized]
    rails = tuple((rf.xy(u0, v), rf.xy(u1, v)) for v in (vm - span / 2.0, vm + span / 2.0))
    area = (rf.xy(u0, lo_v), rf.xy(u1, lo_v), rf.xy(u1, hi_v), rf.xy(u0, hi_v))
    placed = []
    for i, ch in enumerate(own):
        far = i % 2 == 1                                    # the second parks at the far end
        keep = sum(free[j] for j in range(n) if j != i)
        c = C.fitted(C.Crane(span=span, length=length, rail_z=rz, supports="BRACKETS", runway=(i == 0),
                             brackets=tuple(round(u - u0, 4) for u in us_b), bracket_out=round(out_reach, 4),
                             bracket_on=carried, keep_free=round(keep, 4), **ch))
        if far:
            c.brackets = tuple(round(length - b, 4) for b in reversed(c.brackets))
        m = []
        if not no_model:
            ux, uy, vx, vy = rf.ux, rf.uy, rf.vx, rf.vy
            ox, oy = rf.xy(u0, vm)
            if far:
                ox, oy = rf.xy(u1, vm)
                ux, uy, vx, vy = -ux, -uy, -vx, -vy
            m = [[ux, vx, 0.0, ox], [uy, vy, 0.0, oy], [0.0, 0.0, 1.0, rf.level],     # task 0630b
                 [0.0, 0.0, 0.0, 1.0]]
        placed.append(Placed(crane_id(rid, i), rid, i, c, m, list(probs), rf.id, rails, area, lamp_drop, carried,
                             rz_fit))
    return placed


def check(ws: W.Workshop, frames: dict | None = None) -> list:
    """The cranes' problems (``core.workshop.Problem``), each once."""
    out, seen = [], set()
    try:
        placed = plan(ws, frames)
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError, RecursionError):
        return [W.Problem("crane_broken", "This workshop's cranes cannot be worked out: one of their settings holds "
                                          "something that is not a number, a text or a choice.", ("workshop", ""))]
    for p in placed:
        for pr in p.problems:
            key = (pr.code, pr.text, pr.where, tuple(sorted((k, v) for k, v in pr.values.items())))
            if key not in seen:
                seen.add(key)
                out.append(pr)
    return out


def new_entry(ws: W.Workshop, room: str, **choices) -> dict:
    """A runway with one crane in ``room`` (its id the next free "k<n>"); ``choices`` = ``OWN`` keys (others are
    left out)."""
    have = {e.get("id") for e in ws.cranes if isinstance(e, dict)} if isinstance(ws.cranes, list) else set()
    n = 1
    while f"k{n}" in have:
        n += 1
    return {"id": f"k{n}", "room": room, "on": "auto", "bay": 0, "rail_z": None,
            "cranes": [{k: v for k, v in choices.items() if k in OWN}]}
