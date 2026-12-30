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

**Doors and a second crane (task 0834a):**

* everything of a crane – what stands still (beams, brackets, the columns that carry them) and what moves, over its
  whole travel – is checked against the room every door takes, shut, open and on the way
  (``core.workshop_doors.room_taken``). What meets is said (codes ``DOOR_CODES``) with the free height left; the crane
  is still made. Brackets on a wall step aside for doors and windows by themselves;
* ``"along": "cross"`` in an entry lets the runway run across the hall, its rails on the room's other two walls (no
  key = along it, as ever); ``fit_new`` uses it for the Simple page's new hall;
* two runways in one place (``crane_twice``) and two cranes that leave each other no room on one runway
  (``crane_two_short``) are said; ``place_for`` finds where one more crane in a room goes.

**Jib and gantry cranes (task 0626b):** an entry with a ``"kind"`` has a place of its own – ``core/workshop_stands.py``
(the small ones of task 0831b: ``core/workshop_small.py``) works it out, ``plan`` gives them all.

``check(ws)`` gives the sentences as ``core.workshop.Problem`` (numbers in the user's units through
``Problem.sentence``); ``core.workshop.check`` ends with them.
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field, replace

from . import workshop as W
from . import workshop_doors as D
from . import workshop_stands as STANDS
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
ALONG = ("", "cross")   # task 0834a: the rails along the room (its ridge / long side), or across it
MOVE_LEAST = 0.3       # m: two cranes on one runway keep at least this much travel each
BRACKET_CLEAR = 0.16   # m: half a bracket's end plate and a little: how near to a door or window one may stand
RAISE_STEP, RAISE_MOST = 0.25, 6.0      # m: ``fit_new`` makes a new hall higher in these steps, by this much at most
DOOR_CODES = ("crane_door_column", "crane_door", "crane_door_open", "crane_bracket")
_NUMBERS = ("capacity_t", "girders", "hook_low", "pendant_at", "height", "reach", "slew_from", "slew_to", "cant_low", "cant_high", "span",
            "length", "aside")
_TEXTS = ("travel", "hoist", "supports", "control", "walkway", "colour", "colour_trolley", "colour_hook", "colour_runway", "name")
_WORDS = {"capacity_t": "its capacity", "girders": "its girders", "hook_low": "the hook's lowest point",
          "pendant_at": "the pendant's place", "control": "its control", "walkway": "its walkway",
          "colour": "its colour", "colour_trolley": "the trolley's colour", "colour_hook": "the hook block's colour",
          "colour_runway": "the runway's colour", "remote": "its remote", "name": "its name",
          "height": "its height", "reach": "its arm's reach", "slew_from": "how far it turns", "slew_to": "how far it turns",
          "cant_low": "how far its girder reaches past a rail", "cant_high": "how far its girder reaches past a rail",
          "span": "its span", "length": "its track's length", "aside": "how far it rolls to the side", "hoist": "its hoist",
          "supports": "what carries it", "travel": "what it runs on"}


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
    skip: dict = field(default_factory=dict, repr=False)      # task 0626b: what carries a jib or semi-gantry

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

def _own_of(raw: dict, cid: str, out: list, keys: tuple = OWN, words: str = "") -> dict:
    """The user's choices of one crane, every value of the right kind (a wrong one is left out – the crane takes its
    start value – and said)."""
    own = {}
    for k in keys:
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
            out.append(W.Problem("crane_setting", f"{words or _crane_words(raw, cid)}: {_WORDS[k]} is not "
                                                  f"{'a number' if k in _NUMBERS else 'text' if k in _TEXTS else 'yes or no'}"
                                                  f" – the start value is used.", ("crane", cid), stops=False))
    return own


def _entry_of(e) -> tuple:
    """(id, room, on, bay, rail_z, along, [raw crane dicts], [problems]) of a runway entry; ``id`` None = it cannot be
    read at all."""
    if not isinstance(e, dict):
        return None, None, None, None, None, "", [], [W.Problem(
            "crane_broken", "One of this workshop's cranes cannot be read: it is not a crane's settings. It is "
                            "left out.", ("workshop", ""))]
    rid = e.get("id")
    if not isinstance(rid, str) or not rid:
        return None, None, None, None, None, "", [], [W.Problem(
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
    along = e.get("along", "")
    if along not in ALONG:
        probs.append(W.Problem("crane_setting", f"The runway {_q(rid)}: which way it runs cannot be read – it runs "
                                                f"along the hall.", ("crane", rid), stops=False))
        along = ""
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
    return rid, room, on, int(bay), (None if rz is None else float(rz)), along, raws, probs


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
    doors = _Doors(ws)
    site = None
    for e in entries:
        if STANDS.is_stand(e):                              # task 0626b: a jib or gantry crane, on a place of its own
            site = site or STANDS.Site(ws, frames, doors)
            out += STANDS.plan_one(ws, e, seen, site)
        else:
            out += _plan_runway(ws, frames, e, seen, doors)
    _two_runways([p for p in out if p.crane.kind == "BRIDGE"], frames)
    if site is not None:
        STANDS.each_other(out)
    return out


def _nothing(rid, raws, probs, room="") -> list:
    return [Placed(crane_id(rid, i), rid, i, C.Crane(), [], list(probs), room) for i in range(max(1, len(raws)))]


def _plan_runway(ws, frames, e, seen: set, doors) -> list:
    rid, room, on, bay, want, along, raws, probs = _entry_of(e)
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
            "crane_roof", f"{_room_words(rf)} has no roof: an overhead crane needs a hall round it. In a yard, "
                          f"add a gantry crane.", ("room", rf.id))], rf.id)
    if len(raws) > MOST:
        probs.append(W.Problem("crane_many", f"The runway {_q(rid)} has {len(raws)} cranes: two share a runway at "
                                             f"most – the others are left out.", ("crane", rid)))
        own = own[:MOST]
    gap = rf.wall_gap
    end_in = 0.0                                         # (across: the runway ends before the long walls' columns)
    beside = False
    if along == "cross":
        beside = bool(rf.columns) and ws.room(room).columns != "grid"
        end_in = rf.section[0] if rf.columns else 0.0
        if beside and on == "columns":
            probs.append(W.Problem("crane_on", f"The columns of {_room_words(rf)} stand along its other walls: a "
                                               f"runway across the hall is on brackets on its walls.",
                                   ("crane", rid), stops=False))
        rf = replace(turned(rf), columns=[] if beside else rf.columns)
    cols = rf.columns if on in ("auto", "columns") else []
    if on == "columns" and not cols and not beside:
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
        face = rf.section[1 if along == "cross" else 0] / 2.0
        face_lo, face_hi = v_lo + face, v_hi - face
        carried = "columns"
        carry = [(x, y, h) for x, y, h in cols
                 if abs(rf.uv(x, y)[1] - v_lo) < 0.05 or abs(rf.uv(x, y)[1] - v_hi) < 0.05]
        us_b = [rf.uv(x, y)[0] for x, y, _h in carry]
    else:
        face_lo, face_hi = rf.vmin + gap, rf.vmax - gap
        carried = "walls"
        us_b, carry = None, []
    u0, u1 = rf.umin + gap + END_GAP + end_in, rf.umax - gap - END_GAP - end_in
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
    band = (u0, u1) if along == "cross" else (lo_v, hi_v)       # (across the room's own frame either way)
    ceiling = ST.lowest(ws, rf.id, *band) if rf.roof != "open" else rf.eaves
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
        if doors.any() and not no_model:
            us_b = _aside(us_b, _no_bracket(doors, rf, C.fitted(C.Crane(span=span, length=length, rail_z=rz, **own[0])),
                                            vm, width), u0, u1)
    us_b = _spread_out([u for u in us_b if u0 - 1e-6 <= u <= u1 + 1e-6], BRACKET_MIN)
    out_reach = width / 2.0 - span / 2.0                    # a rail's centre to its face
    n = len(own)
    free = [2.0 * C.sizes(c).park for c in sized]
    if n > 1 and not no_model and length - sum(free) < MOVE_LEAST:
        probs.append(W.Problem("crane_two_short", f"Two cranes do not fit on the runway in {_room_words(rf)}: it is "
                                                  f"{{have}} long, and they need at least {{need}} to stand and move "
                                                  f"clear of each other. Take one out, or make the hall longer.",
                               ("crane", rid), {"have": (length, "distance"),
                                                "need": (sum(free) + MOVE_LEAST, "distance")}, stops=False))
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
        placed.append(Placed(crane_id(rid, i), rid, i, c, m, probs, rf.id, rails, area, lamp_drop, carried,
                             rz_fit))
    if not no_model and doors.any():                     # task 0834a: everything of them against every door
        probs += _door_problems(ws, doors, rf, placed, carry, words, rid, along)
    for p in placed:
        p.problems = list(probs)
    return placed


# ------------------------------------------------------------------------------- task 0834a: doors, a second runway

def turned(rf):
    """The room's frame a quarter turn on: u runs across the room, so a runway laid out in it has its rails along the
    room's other two walls."""
    return replace(rf, ux=rf.vx, uy=rf.vy, vx=-rf.ux, vy=-rf.uy, umin=rf.vmin, umax=rf.vmax, vmin=-rf.umax,
                   vmax=-rf.umin)


class _Doors:
    """What every opening of a workshop takes up (``workshop_doors.taken_in``), worked out when first asked."""

    def __init__(self, ws):
        self.ws, self._got = ws, None

    def any(self) -> bool:
        return bool(self.ws.openings) and bool(self.all())

    def all(self) -> list:
        """[(opening, its spec, [(what, four corners, z0, z1), …]), …]; one that cannot be built is left out (the
        workshop's own check names it)."""
        if self._got is None:
            self._got = []
            T = W._Topo(self.ws)
            for o in self.ws.openings:
                try:
                    spec = W.opening_spec(self.ws, o.id, T)
                    self._got.append((o, spec, D.taken_in(spec, D.door_of(o))))
                except (W.WorkshopError, TypeError, ValueError, KeyError, AttributeError, ArithmeticError):
                    continue
        return self._got


def _apart(a, b, tol: float = 1e-3) -> bool:
    """Whether two four-cornered flat boxes (corners in order) lie apart (within ``tol`` counts as apart)."""
    for p, q in ((a, b), (b, a)):
        for i in (0, 1):
            ex, ey = p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]
            n = math.hypot(ex, ey)
            if n < 1e-9:
                continue
            ex, ey = ex / n, ey / n
            s, t = [x * ex + y * ey for x, y in p], [x * ex + y * ey for x, y in q]
            if max(s) <= min(t) + tol or max(t) <= min(s) + tol:
                return True
    return False


def _meet(a, b, tol: float = 1e-3) -> bool:
    """Two boxes (corners, z0, z1) that go into each other by more than ``tol``."""
    return a[2] > b[1] + tol and b[2] > a[1] + tol and not _apart(a[0], b[0], tol)


def crane_room(c: C.Crane) -> list:
    """**The room a crane takes over its whole travel**, in its own frame: ``[(what, (x0, y0, z0), (x1, y1, z1)), …]``
    with what = "beam" and "bracket" (the runway: they stand still), "stand" (the radio remote's), "bridge" and
    "trolley" (wherever they can go), "hook" (from its highest to its lowest, wherever the trolley takes it) and
    "pendant". From the sizes alone, no shape is made; ``tests/test_crane_doors_0834.py`` holds it to the shapes of
    ``core.workshop_crane.parts``. Keep it in step when a part changes its size."""
    c = C.fitted(c)
    s = C.sizes(c)
    env = C.envelope(c)
    half, L, rz = c.span / 2.0, float(c.length), float(c.rail_z)
    bh, bb, btw, btf = s.beam
    out = []
    if c.runway:
        zb = rz - s.rail[1] - bh
        stop = (s.z_cb + s.z_ct) / 2.0 + 0.75 * s.buffer_d
        for sy in (-1.0, 1.0):
            y = sy * half
            out.append(("beam", (-0.006, y - bb / 2.0 - 0.01, zb), (L + 0.006, y + bb / 2.0 + 0.01, rz)))
            for x0, x1 in ((0.0, s.stop_x), (L - s.stop_x, L)):
                out.append(("beam", (x0, y - bb / 2.0 - 0.01, rz), (x1, y + bb / 2.0 + 0.01, stop)))
            if c.supports == "BRACKETS":
                d = C._clamp(0.5 + 0.35 * bh + 0.0015 * c.capacity_t * c.span, 0.35, 0.9)
                ya, yb = sorted((y - sy * (bb / 2.0 + 0.04), y + sy * max(float(c.bracket_out), bb / 2.0 + 0.05)))
                for x in c.brackets:
                    x = min(max(float(x), 0.16), L - 0.16)
                    out.append(("bracket", (x - 0.14, ya, zb - d - 0.06), (x + 0.14, yb, zb + 0.05)))
    if c.control == "RADIO" and c.remote and c.runway:
        x, y, z = C.remote_place(c)
        out.append(("stand", (x - 0.16, y - 0.13, 0.0), (x + 0.16, y + 0.13, z + 0.35)))
    X, tr = s.park, s.limits["bridge"][1]
    top = rz + env.top
    ends = s.ec_len / 2.0 + 0.02 + 0.7 * s.buffer_d
    gear = s.ec_w / 2.0 + 0.36 * s.wheel_d + 0.11
    reach = s.limits["trolley"][1]
    out.append(("bridge", (X - ends, -half - env.below - 0.01, rz - s.rail[1] - btf - 0.12),
                (X + ends + tr, -half + gear, s.z_ct + 0.12)))
    out.append(("bridge", (X - ends, half - gear, rz - s.rail[1] - btf - 0.12),
                (X + ends + tr, half + env.above + 0.01, s.z_ct + 0.12)))
    bf2, g2 = s.girder_bf / 2.0, s.gauge / 2.0
    left = g2 + bf2 + 0.27
    right = max(g2 + bf2 + 0.01, g2 + s.girder_bl / 2.0 + 0.01)
    if c.girders == 2:
        right = max(right, s.walk_out + 0.02 if s.walkway else g2 + s.girder_b / 2.0 + 0.28)
    full = half - s.ec_w / 2.0 - 0.1                             # (over the end carriages the girders are lower)
    out.append(("bridge", (X - left, -full, s.z_gb - 0.02), (X + right + tr, full, top)))
    if c.girders == 2:                                           # (the cabinet on the outside hangs a little lower)
        out.append(("bridge", (X + g2, -full, s.z_gb - 0.13), (X + right + tr, full, s.z_gt)))
    out.append(("bridge", (X - left, -half - env.below - 0.01, s.z_ct), (X + right + tr, half + env.above + 0.01, top)))
    pen = 0.0
    dwt = s.t_wheel_d
    if c.girders == 1:
        xp, gx = s.girder_bl / 2.0 + 0.026, 0.25 * dwt + 0.04
        pen = max(s.sheave_d / 2.0 + s.drum_d / 2.0 + s.r_flange + 0.04, xp + 0.03 + gx,
                  xp + 0.007 + gx / 2.0 + 1.3 * (0.035 + 0.12 * dwt))
        r_out, z0, z1 = pen, s.z_rope - s.r_flange - 0.18, s.z_gt
    else:
        r_out = g2 + s.t_beam_w / 2.0 + 0.02 + s.gearbox_t + 0.06
        z0, z1 = min(s.z_rope, s.z_gt - 0.33) - 0.05, top
    ty = reach + s.t_len / 2.0 + 0.12
    out.append(("trolley", (X - g2 - bf2 - 0.45, -ty, z0), (X + r_out + tr, ty, z1)))
    r = max(s.block_w / 2.0, s.block_r) + 0.03
    low = s.hook_high - s.limits["hoist"][1] - s.hook_under
    out.append(("hook", (X - r, -reach - r, max(low, 0.0)), (X + r + tr, reach + r, s.z_rope)))
    if c.control == "PENDANT":
        y = c.pendant_at * (half - s.ec_w / 2.0 - 0.8)
        if s.walkway:
            xa, x, z0 = s.walk_out - 0.02, s.walk_out + 0.12, s.walk_z - 0.072
        elif c.girders == 2:
            xa = g2 + bf2 - 0.03
            x, z0 = xa + 0.38, s.z_gb + 0.05
        else:
            xa, x, z0 = bf2 - 0.03, pen + 0.15, s.z_gt
        z1 = min(1.25, s.z_gb - 1.0)
        out.append(("pendant", (X + xa, y - 0.04, z0), (X + x + 0.07 + tr, y + 0.04, z0 + 0.05)))
        out.append(("pendant", (X + x - 0.05, y - 0.04, z1), (X + x + 0.07 + tr, y + 0.04, z0 + 0.05)))
    return out


STILL = ("beam", "bracket", "stand", "column")


def placed_room(p: Placed) -> list:
    """``crane_room`` of a crane as it stands, in the world: ``[(what, ((x, y) four corners), z0, z1), …]``."""
    m = p.matrix
    out = []
    for what, (x0, y0, z0), (x1, y1, z1) in crane_room(p.crane) if m else ():
        pts = tuple((m[0][0] * x + m[0][1] * y + m[0][3], m[1][0] * x + m[1][1] * y + m[1][3])
                    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
        out.append((what, pts, z0 + m[2][3], z1 + m[2][3]))
    return out


def _no_bracket(doors, rf, c: C.Crane, vm: float, width: float) -> list:
    """The stretches (u0, u1) of a runway on the walls where no bracket can hang: a door's room or a window is there,
    on either side (a bracket's place counts for both beams)."""
    c = replace(c, supports="BRACKETS", brackets=(c.length / 2.0,), bracket_out=width / 2.0 - c.span / 2.0)
    z0, z1 = next((lo[2], hi[2]) for what, lo, hi in crane_room(c) if what == "bracket")
    z0, z1 = z0 + rf.level, z1 + rf.level
    deep = width / 2.0 - c.span / 2.0 + C.sizes(c).beam[1] / 2.0 + 0.04      # from the wall's face to the seat's end
    out = []
    for _o, _spec, boxes in doors.all():
        for what, pts, a, b in boxes:
            if b <= z0 + 1e-3 or a >= z1 - 1e-3:
                continue
            uv = [rf.uv(*p) for p in pts]
            us, vs = [u for u, _v in uv], [v for _u, v in uv]
            if any(max(vs) > lo + 1e-3 and min(vs) < hi - 1e-3
                   for lo, hi in ((vm - width / 2.0 - 0.02, vm - width / 2.0 + deep),
                                  (vm + width / 2.0 - deep, vm + width / 2.0 + 0.02))):
                out.append((min(us) - BRACKET_CLEAR, max(us) + BRACKET_CLEAR))
    return out


def _aside(us: list, no: list, u0: float, u1: float) -> list:
    """The brackets' places ``us`` with those in a stretch of ``no`` moved to its nearer free end; one that finds no
    free place stays (``_door_problems`` then says it)."""
    if not no:
        return us
    bad = []
    for a, b in sorted(no):
        if bad and a <= bad[-1][1] + 1e-9:
            bad[-1][1] = max(bad[-1][1], b)
        else:
            bad.append([a, b])
    out = []
    for u in us:
        u = min(max(u, u0 + BRACKET_CLEAR), u1 - BRACKET_CLEAR)  # (where the model puts the first and the last)
        hit = next(((a, b) for a, b in bad if a < u < b), None)
        if hit is not None:
            free = [x for x in hit if u0 + BRACKET_CLEAR - 1e-9 <= x <= u1 - BRACKET_CLEAR + 1e-9]
            if free:
                u = min(free, key=lambda x: abs(x - u))
        if not any(abs(u - x) < 0.3 for x in out):
            out.append(u)
    return sorted(out)


def _door_words(ws, o) -> str:
    try:
        return f"the {W._opening_words(ws, o)} in {W._wall_words(ws, ws.wall(o.wall))}"
    except (W.WorkshopError, KeyError):
        return f"the {W._opening_words(ws, o)} {_q(o.id)}"


_OPEN_WORDS = {"leaf": "its leaf swings", "gate": "the gate slides", "roll": "it rolls up", "track": "it lies under "
                                                                                                 "the roof when open,"}
_HIT_WORDS = (("beam", "the runway is"), ("bracket", "the runway is"), ("bridge", "the bridge runs"),
              ("trolley", "the trolley runs"), ("hook", "the hook comes down"), ("pendant", "the pendant hangs"))


def _door_problems(ws, doors, rf, placed: list, carry: list, words: str, rid: str, along: str) -> list:
    """What of the cranes ``placed`` (one runway) meets a door's room: per door the column that stands in it, the
    runway across it (with the free height), and what meets the door as it opens."""
    room = [b for p in placed for b in placed_room(p)]
    h, b = rf.section[0] / 2.0, rf.section[1] / 2.0
    if along == "cross":
        h, b = b, h
    for x, y, top in carry:
        u, v = rf.uv(x, y)
        for more, z in ((0.0, top), (0.08, 0.025)):               # the column, and its base plate
            hh, bb = h + more, b + more
            room.append(("column", tuple(rf.xy(u + du, v + dv) for du, dv in ((-bb, -hh), (bb, -hh), (bb, hh),
                                                                              (-bb, hh))), rf.level, rf.level + z))
    low = words[0].lower() + words[1:]
    other = "Let it run along the hall" if along == "cross" else "Let it run across the hall"
    out = []
    for o, spec, boxes in doors.all():
        hits: dict = {}
        free = None
        for what, *box in boxes:
            for part, *mine in room:
                if (what == "way" and part not in STILL) or (what == "hole" and part != "bracket"):
                    continue
                if not _meet(box, mine):
                    continue
                if what == "way" and part in ("beam", "bracket"):
                    free = min(mine[1] - box[1], free if free is not None else math.inf)
                hits.setdefault(what, set()).add(part)
        if not hits:
            continue
        door = _door_words(ws, o)
        if "hole" in hits:
            if carried_by_walls(placed):
                out.append(W.Problem("crane_bracket", f"A bracket of the runway of {low} has no wall to hang on: "
                                                      f"{door} is there. Move or narrow it, or give the hall "
                                                      f"columns.", ("opening", o.id), stops=False))
            continue
        if any("column" in got for got in hits.values()):
            out.append(W.Problem("crane_door_column", f"A column that carries {low} stands in the way of {door}: move "
                                                      f"the door between two columns, or change the columns' "
                                                      f"spacing.", ("opening", o.id), stops=False))
        if free is not None:
            if free > 0.0:
                said, vals = (f"The runway of {low} crosses {door}: {{free}} of its {{height}} stays free. ",
                              {"free": (free, "distance"), "height": (D.clear_height(spec), "distance")})
            else:
                said, vals = f"The runway of {low} crosses {door}: no way through is left. ", {}
            out.append(W.Problem("crane_door", said + f"{other}, raise the eaves, or move or lower the door.",
                                 ("opening", o.id), vals, stops=False))
        if any("stand" in got for got in hits.values()):
            out.append(W.Problem("crane_stand", f"The stand with the radio remote of {low} is in the way of {door}: "
                                                f"take the tick Remote off, or move the door.", ("opening", o.id),
                                 stops=False))
        met = {(what, part) for what, got in hits.items() if what != "way" for part in got
               if part not in ("column", "stand")}
        if free is not None:
            met = {m for m in met if m[1] not in ("beam", "bracket")}
        if met:
            what = next(w for w in ("track", "roll", "gate", "leaf") if any(m[0] == w for m in met))
            part = next(say for key, say in _HIT_WORDS if (what, key) in met)
            fix = ("Let it open to the other side, or move it" if what in ("leaf", "gate") else
                   "Make the door lower, raise the eaves, or move the door")
            out.append(W.Problem("crane_door_open", f"{W._cap(door)} and {low} meet when the door opens: "
                                                    f"{_OPEN_WORDS[what]} where {part}. {fix}.", ("opening", o.id),
                                 stops=False))
    return out


def carried_by_walls(placed: list) -> bool:
    return bool(placed) and placed[0].carried == "walls"


def _two_runways(placed: list, frames: dict) -> None:
    """Cranes of different runways that stand or run in the same place: said on the later one."""
    by_room: dict = {}
    for p in placed:
        if p.made:
            by_room.setdefault(p.room, {}).setdefault(p.runway, []).append(p)
    for room, runways in by_room.items():
        if len(runways) < 2:
            continue
        got = []
        for ps in runways.values():
            boxes = [b[1:] for p in ps for b in placed_room(p) if b[0] in ("beam", "bridge", "trolley")]
            first = next((qs for qs, theirs in got if any(_meet(a, b) for a in boxes for b in theirs)), None)
            got.append((ps, boxes))
            if first is None:
                continue
            pr = W.Problem("crane_twice", f"{_crane_words({'name': ps[0].crane.name}, '')} stands in the crane "
                                          f"\"{_q(first[0].crane.name)}\": both runways are in the same place in "
                                          f"{_room_words(frames[room])}. Remove one; Second crane puts two on one "
                                          f"runway.", ("crane", ps[0].runway), stops=False)
            for p in ps:
                p.problems.append(pr)


def _bays(ws, rf) -> int:
    """How many bays a room's columns leave a runway to choose from (1: no grid)."""
    if not rf.columns:
        return 1
    return max(1, len(_rows([rf.uv(x, y)[1] for x, y, _h in rf.columns])) - 1)


def _runways_in(ws, room: str) -> list:
    return [e for e in ws.cranes if isinstance(e, dict) and e.get("room") == room and isinstance(e.get("id"), str)
            and not STANDS.is_stand(e)
            and isinstance(e.get("cranes"), list) and e["cranes"]] if isinstance(ws.cranes, list) else []


def _copy(ws: W.Workshop) -> W.Workshop:
    """A workshop to try things on: nothing of ``ws`` is shared (its crane entries are dicts)."""
    return W.from_data(copy.deepcopy(W.to_data(ws)))


def place_for(ws: W.Workshop, room: str, own: dict) -> tuple:
    """Where one more crane with the choices ``own`` goes in ``room``: ("new", None) = a runway of its own, ("second",
    runway id) = on that runway, apart from the crane there, ("bay", k) = a runway in the free bay k of the room's
    column grid, or ("no", the sentence that says why it does not fit – a ``Problem``). ``ws`` is not changed."""
    there = _runways_in(ws, room)
    if not there:
        return "new", None
    why = None

    def fits(trial, cid):
        nonlocal why
        placed = plan(trial)
        p = next((q for q in placed if q.id == cid), None)
        bad = None if p is None else next((x for x in p.problems if x.code in ("crane_two_short", "crane_twice")
                                           or (not p.made and x.stops)), None)
        why = why or bad
        return p is not None and p.made and bad is None

    for e in there:
        if len(e["cranes"]) < MOST:
            trial = _copy(ws)
            t = next(x for x in trial.cranes if isinstance(x, dict) and x.get("id") == e["id"])
            t["cranes"].append(dict(own))
            if fits(trial, crane_id(e["id"], len(t["cranes"]) - 1)):
                return "second", e["id"]
    rf = W.room_frames(ws).get(room)
    if rf is not None and not any(e.get("along") == "cross" for e in there):
        for k in range(1, _bays(ws, rf) + 1 if _bays(ws, rf) > 1 else 1):
            trial = _copy(ws)
            t = new_entry(trial, room, **own)
            t["bay"] = k
            trial.cranes.append(t)
            if fits(trial, t["id"]):
                return "bay", k
    if why is None or why.code == "crane_twice":
        why = W.Problem("crane_many", f"{_room_words(rf) if rf is not None else 'This room'} has two cranes on its "
                                      f"runway already: no more fit in it.", ("room", room))
    return "no", why


def lamps_clear(ws: W.Workshop, p: Placed) -> bool:
    """The room's lamps raised above the crane ``p`` when they hang in its way; True when that changed the room."""
    if not p.made or p.lamp_drop is None:
        return False
    rm = ws.room(p.room)
    if (rm.lamp_drop if rm.lamp_drop is not None else W.sizes(rm.eaves).lamp_drop) <= p.lamp_drop + 1e-6:
        return False
    rm.lamp_drop = p.lamp_drop
    return True


def door_problems(p: Placed) -> list:
    return [x for x in p.problems if x.code in DOOR_CODES]


def fit_new(ws: W.Workshop, room: str, own, raise_eaves: bool = True) -> tuple:
    """One crane in the room ``room`` of a workshop **just being made**, clear of its doors, in this order (task 0834a):
    the runway along the hall; across it, on the other walls; the hall higher (only with ``raise_eaves``: an eaves
    height the user typed is never changed); the doors in the walls the runway does not hang on. ``own(ws, along)``
    gives the crane's choices. The first way with nothing in a door's way is kept; when none is, the runway runs along
    the hall and the problem says it. ``ws`` is changed (its lamps too). Returns (the ``Placed`` or None, what was
    changed: "" = nothing, "cross", "eaves", "doors")."""
    start = copy.deepcopy(W.to_data(ws))

    def attempt(along: str = "", eaves: float | None = None, doors: bool = False):
        w = W.from_data(copy.deepcopy(start))
        if not isinstance(w.cranes, list):
            w.cranes = []
        if eaves is not None:
            w.room(room).eaves = eaves
        if doors and not _doors_to_ends(w, room):
            return None
        e = new_entry(w, room, **own(w, along))
        if along:
            e["along"] = along
        w.cranes.append(e)
        p = next((q for q in plan(w) if q.runway == e["id"]), None)
        if p is not None and p.made and lamps_clear(w, p):
            p = next(q for q in plan(w) if q.runway == e["id"])
        return w, p

    def keep(got) -> None:
        ws.__dict__.update(got[0].__dict__)

    def good(got) -> bool:
        return got is not None and got[1] is not None and got[1].made and not door_problems(got[1]) and \
            not any(x.stops for x in W.check(got[0]))

    first = attempt()
    if first[1] is None or not first[1].made or not door_problems(first[1]):
        keep(first)
        return first[1], ""
    got = attempt("cross")
    if good(got) and not any(x.code == "crane_wide" for x in got[1].problems):     # (walls it cannot reach)
        keep(got)
        return got[1], "cross"
    if raise_eaves:
        was = ws.room(room).eaves
        for k in range(1, int(RAISE_MOST / RAISE_STEP) + 1):
            now = math.floor(was / RAISE_STEP + 1e-6) * RAISE_STEP + k * RAISE_STEP
            got = attempt(eaves=now)
            if good(got):
                keep(got)
                return got[1], "eaves"
    got = attempt(doors=True)
    if good(got):
        keep(got)
        return got[1], "doors"
    keep(first)
    return first[1], ""


def _doors_to_ends(ws: W.Workshop, room: str) -> bool:
    """Every door of the room's walls along the runway put into its end walls, spread evenly; False when they do not
    fit there."""
    rf = W.room_frames(ws).get(room)
    if rf is None:
        return False
    ends, move = [], []
    for w in ws.walls:
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        if abs((bx - ax) * rf.vx + (by - ay) * rf.vy) > abs((bx - ax) * rf.ux + (by - ay) * rf.uy):
            ends.append(w)
        else:
            move += [o for o in ws.openings if o.wall == w.id and o.kind in D.KINDS]
    if not ends or not move:
        return False
    share = [move[i::len(ends)] for i in range(len(ends))]
    for w, mine in zip(ends, share):
        length = ws.length(w.id)
        room_left = length - sum(o.width for o in mine) - 2.0 * w.thickness
        if room_left < 0.5 * (len(mine) + 1):
            return False
        at = w.thickness
        for o in mine:
            at += room_left / (len(mine) + 1)
            o.wall, o.at = w.id, round(at + o.width / 2.0, 3)
            at += o.width
    return True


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
