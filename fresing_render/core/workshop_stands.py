"""Jib and gantry cranes in a workshop (task 0626b): cranes with a **place of their own** – worked out from the
workshop's settings, pure Python. The overhead crane, whose place follows from its room, is ``core/workshop_runway.py``
(**R**); ``R.plan`` asks this module for every entry of ``ws.cranes`` that has a ``"kind"``. The shapes, sizes and spaces
are ``core/workshop_crane_kinds.py``'s (task 0626a).

**Saved** (choices only), one dict per crane, its own choices in ``"cranes": [{…}]`` as a runway's –

* ``{"id", "kind": "JIB_PILLAR", "x", "y", "turn"}`` – the pillar's middle, and which way the arm rests (degrees);
* ``{"id", "kind": "JIB_WALL", "room", "wall", "at"}`` – on that wall, ``at`` metres from its corner a, on the side of
  ``room`` ("" = the side with no room), as an opening; or ``{…, "wall": "", "x", "y", "turn"}`` – on the column at (x, y):
  the nearest one within ``COLUMN_REACH`` is taken, so it stays on it when the columns are spaced anew;
  A wall by itself, with no room on either side, keeps ``"flip": True`` for its right side;
* ``{"id", "kind": "GANTRY", "x", "y", "turn"}`` – the start of its track, halfway between the rails; ``span`` and
  ``length`` are its own choices; in a room, in a yard or on open ground;
* ``{"id", "kind": "SEMI_GANTRY", "room", "wall", "rail_z"}`` – one rail on that wall (or on the columns along it), the
  other on the floor ``span`` further in; it runs from end to end of the wall.

* the small cranes (task 0831b: light crane, single track, gantry on castors) – ``core/workshop_small.py`` (**SM**) says
  what they save and works out where they stand.

A height is over the floor the crane stands on: its room's, its yard's, else 0.

**What is said** (rules of thumb for a picture, never a statement that a crane is safe): each space the crane needs over
its whole travel (``K.zones`` without the hoist's, which goes down to the floor on purpose) against the walls, the roof or
what hangs under it, columns, mezzanines with their stairs, what every door takes up (``R._Doors``) and the other cranes.
These are remarks: a crane that stands in a wall is still made, as the user put it there. It is **not made** (the entry
stays) when what carries it is gone or it does not fit at all.

``fit`` changes a crane just put down so that it stands clear, when it can: lower, a shorter arm, less of a turn.
"""

from __future__ import annotations

import math
from dataclasses import replace

from . import workshop as W
from . import workshop_crane as C
from . import workshop_crane_kinds as K
from . import workshop_small as SMALL

JIBS_AND_GANTRIES = ("JIB_PILLAR", "JIB_WALL", "GANTRY", "SEMI_GANTRY")
KINDS = JIBS_AND_GANTRIES + SMALL.KINDS
NAMES = {**{k: K.NAMES[k] for k in JIBS_AND_GANTRIES}, **SMALL.L.NAMES}
START = {**{k: K.START[k] for k in JIBS_AND_GANTRIES}, **SMALL.L.START}
COLUMN_REACH = 1.5     # m: a jib on a column stays with the nearest column this far from where it was put
COLUMN_NEAR = 1.3      # m: columns this close to a wall carry a semi-gantry's beam in its place
FIRST_REACHES = (4.0, 3.0, 2.0)        # m: the arms ``fit`` tries
ROOF_GAP = 0.1         # m: less than this between a crane's top and what hangs lowest over it is said
AREAS = ("arm", "girders", "beam", "tracks", "tracks −y")      # the space that is a crane's floor area, first found
_NEEDS = {"JIB_PILLAR": ("x", "y"), "GANTRY": ("x", "y"), "JIB_WALL": (), "SEMI_GANTRY": ()}


def is_stand(e) -> bool:
    """Whether an entry of ``ws.cranes`` is a crane with a place of its own."""
    return isinstance(e, dict) and e.get("kind") in KINDS


def own_keys(kind: str) -> tuple:
    """The choices of a crane of ``kind`` a workshop keeps."""
    from . import workshop_runway as R
    if kind not in KINDS:
        return R.OWN
    if kind in SMALL.KINDS:
        return SMALL.own_keys(kind)
    out = R.OWN + K._OWN[kind]
    return out + {"GANTRY": ("span", "length"), "SEMI_GANTRY": ("span",)}.get(kind, ())


def words(kind: str, raw: dict) -> str:
    """The crane in a sentence: 'The pillar jib crane "Jib 2"'."""
    name = raw.get("name") if isinstance(raw, dict) else None
    what = NAMES[kind].lower()
    return f"The {what} \"{W._q(name)}\"" if isinstance(name, str) and name and name != NAMES[kind] else f"The {what}"


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and abs(v) <= W.LIMIT


def _rect(x, y, ux, uy, a: float, b: float) -> list:
    """A rectangle round (x, y): ``a`` either way along (ux, uy), ``b`` across."""
    vx, vy = -uy, ux
    return [(x + ux * i * a + vx * k * b, y + uy * i * a + vy * k * b) for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


# --------------------------------------------------------------------------------------------- what stands around

class Site:
    """Everything of a workshop a crane with its own place can run into; made once per ``plan``, each part worked out
    when first asked. Heights are the world's."""

    def __init__(self, ws, frames=None, doors=None):
        self.ws = ws
        self.T = W._Topo(ws)
        self.frames = W._room_frames(self.T) if frames is None else frames
        self._doors, self._decks, self._yards, self._lamps = doors, None, None, {}

    def room_at(self, x: float, y: float) -> str:
        """The room the floor point lies in (a room standing in another: that one), "" outside."""
        for rid, sh in self.T.shape_of.items():
            if W._point_in(sh.poly, x, y) and not any(W._point_in(h, x, y) for h in sh.holes):
                return rid
        return ""

    def level(self, x: float, y: float, room: str | None = None) -> float:
        """The height of the floor there: the room's, a yard's, else 0."""
        rid = self.room_at(x, y) if room is None else room
        if rid:
            return self.T.room_level.get(rid, 0.0)
        if self._yards is None:
            from . import workshop_site as S
            self._yards = [([tuple(p) for p in y_["points"]], y_["plane"]) for y_ in S.yards(self.ws)]
        for poly, (c, gx, gy) in self._yards:
            if W._point_in(poly, x, y):
                return c + gx * x + gy * y
        return 0.0

    def walls(self) -> list:
        """[(wall id, outline, z0, z1)] of every wall's pieces."""
        out = []
        for s in self.T.segs:
            z = self.T.wall_level.get(s.wall.id, 0.0)
            out.append((s.wall.id, _rect((s.ax + s.bx) / 2, (s.ay + s.by) / 2, s.dx, s.dy, s.L / 2, s.h), z,
                        z + self.T.H[s.wall.id]))
        return out

    def columns(self) -> list:
        """[(id or "", x, y, (ux, uy) along its flanges, half along, half across, z0, z1)] of every column."""
        out = []
        for rf in self.frames.values():
            for x, y, top in rf.columns:
                out.append(("", x, y, (rf.ux, rf.uy), rf.section[1] / 2, rf.section[0] / 2, rf.level, rf.level + top))
        for c in self.T.columns:
            rid = self.room_at(c.x, c.y)
            rf = self.frames.get(rid)
            eaves = rf.eaves if rf is not None else 6.0
            sec = W._section(c.section, eaves)
            z = rf.level if rf is not None else 0.0
            top = c.height if c.height is not None else \
                (self.T.shape_of[rid].frame.under_at(c.x, c.y) if rf is not None and rf.roof != "open" else eaves)
            a = math.radians(c.turn or 0.0)
            out.append((c.id, c.x, c.y, (math.cos(a), math.sin(a)), sec[1] / 2, sec[0] / 2, z, z + top))
        return out

    def decks(self) -> list:
        """[(mezzanine id, outline, z0, z1)]: each deck with its rail, its posts and its stairs."""
        if self._decks is None:
            from . import workshop_mezz as MZ
            self._decks = []
            for m in MZ._read(self.ws):
                try:
                    P = MZ._Placed(self.T, m)
                    lv = self.T.room_level.get(P.sh.r.id, 0.0) if P.sh is not None else 0.0
                    low = MZ._below(m)
                    self._decks.append((m.id, P.corners(), lv + low,
                                        lv + m.deck + (MZ.RAIL[0] if m.rails != "none" else 0.0)))
                    if m.support == "columns":
                        self._decks += [(m.id, _rect(*P.p(a, b)[:2], *P.u, MZ.POST / 2, MZ.POST / 2), lv, lv + low)
                                        for a, b in MZ.column_points(P)]
                    for st in m.stairs:
                        self._decks += [(m.id, list(o), lv + a, lv + z) for o, a, z in MZ.stair_bodies(P, st)]
                except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError):
                    continue                                     # (the mezzanines' own check names it)
        return self._decks

    def doors(self) -> list:
        if self._doors is None:
            from . import workshop_runway as R
            self._doors = R._Doors(self.ws)
        return self._doors.all() if self._doors.any() else []

    def ceiling(self, room: str, outline) -> float:
        """The lowest thing under the room's roof over an outline (over the room's own floor); inf for a yard."""
        from . import workshop_steel as ST
        rf = self.frames.get(room)
        if rf is None or rf.roof == "open":
            return math.inf
        g = rf.wall_gap
        vs = [min(max(rf.uv(x, y)[1], rf.vmin + g), rf.vmax - g) for x, y in outline]
        return ST.lowest(self.ws, room, min(vs), max(vs))

    def lamps(self, room: str) -> list:
        """The room's lamps (x, y)."""
        if room not in self._lamps:
            sh = self.T.shape_of.get(room)
            self._lamps[room] = [(x, y) for x, y, *_z in W._lamp_points(self.T, sh)] if sh is not None else []
        return self._lamps[room]


# ------------------------------------------------------------------------------------------------ where one stands

def _spaces(c: C.Crane) -> list:
    """The spaces a crane needs while it runs (``K.zones`` without the hoist's), the pendant of a gantry and a wall
    jib's brackets no bigger than they are."""
    if c.kind in SMALL.KINDS:
        return SMALL.spaces(c)
    c = C.fitted(c)
    out = [z for z in K.zones(c) if z.name != "hoist"]
    s = C.sizes(c)
    if c.kind == "JIB_WALL":                              # its brackets start under the arm's lower bearing
        out = [replace(z, z0=s.z_low - 0.7) if z.name == "foot" else z for z in out]
    elif c.kind in K.GANTRIES and c.control == "PENDANT":
        g = next(z for z in out if z.name == "girders")
        bare = next(z for z in K.zones(replace(c, control="RADIO", remote=False)) if z.name == "girders")
        xs = [x for x, _y in g.outline]
        y = float(c.pendant_at) * (c.span / 2.0 - s.ec_w / 2.0 - 0.8)
        out = [replace(z, z0=bare.z0) if z is g else z for z in out]
        out.append(K.Zone("pendant", K._rect(min(xs), max(xs), y - 0.25, y + 0.25), g.z0, bare.z0))
    return out


def _world(matrix, outline) -> list:
    m = matrix
    return [(m[0][0] * x + m[0][1] * y + m[0][3], m[1][0] * x + m[1][1] * y + m[1][3]) for x, y in outline]


def spaces_of(p) -> list:
    """The spaces of a crane as it stands (``R.Placed``), in the world: [(name, outline, z0, z1, moving)]."""
    if not p.matrix or p.crane.kind not in KINDS:
        return []
    lv = p.matrix[2][3]
    return [(z.name, _world(p.matrix, z.outline), z.z0 + lv, z.z1 + lv, z.moving) for z in _spaces(p.crane)]


def _matrix(x, y, ux, uy, z) -> list:
    return [[ux, -uy, 0.0, x], [uy, ux, 0.0, y], [0.0, 0.0, 1.0, z], [0.0, 0.0, 0.0, 1.0]]


def _side(site: Site, wall: str, room: str, flip: bool = False):
    """(the wall's piece, the unit normal into ``room`` – "" = to the side without a room) or None."""
    mine = site.T.of_wall.get(wall, ())
    if len(mine) != 1:                                   # gone, or a curved wall
        return None
    s = site.T.segs[mine[0]]
    if not room and flip and not any(site.T.side.get((s.j, fwd)) for fwd in (True, False)):
        return s, (s.dy, -s.dx)                          # a wall by itself: its other side
    for fwd in (True, False):
        sh = site.T.side.get((s.j, fwd))
        if (sh.r.id if sh is not None else "") == room:
            return s, ((-s.dy, s.dx) if fwd else (s.dy, -s.dx))
    return None


def _run(site: Site, s, room: str) -> tuple:
    """(start, end) in metres along the wall piece ``s`` (from its corner a) of the straight side of ``room`` it is part
    of: a wall drawn in several pieces carries one beam. And the ids of those walls, and the thickest half of them."""
    lo, hi, ids, h = 0.0, s.L, {s.wall.id}, s.h
    sh = site.T.shape_of.get(room)
    pieces = [site.T.segs[j] for j, _f in sh.hedges] if sh is not None else []
    grew = True
    while grew:
        grew = False
        for q in pieces:
            if q.wall.id in ids or abs(q.dx * s.dy - q.dy * s.dx) > 1e-3:
                continue
            ts = [(x - s.ax) * s.dx + (y - s.ay) * s.dy for x, y in ((q.ax, q.ay), (q.bx, q.by))]
            off = abs((q.ax - s.ax) * -s.dy + (q.ay - s.ay) * s.dx)
            if off < 1e-3 and (abs(min(ts) - hi) < 1e-3 or abs(max(ts) - lo) < 1e-3):
                lo, hi, h = min(lo, *ts), max(hi, *ts), max(h, q.h)
                ids.add(q.wall.id)
                grew = True
    return lo, hi, ids, h


def _nearest_column(site: Site, x: float, y: float):
    best = min(site.columns(), key=lambda c: math.hypot(c[1] - x, c[2] - y), default=None)
    return best if best is not None and math.hypot(best[1] - x, best[2] - y) <= COLUMN_REACH else None


def _to_column(col, turn: float) -> tuple:
    """(x, y, ux, uy): the place on a column's face and the way out of it, of its four faces the one nearest ``turn``."""
    _id, x, y, (ux, uy), a, b, _z0, _z1 = col
    t = math.radians(turn)
    want = (math.cos(t), math.sin(t))
    dx, dy, half = max(((ux, uy, a), (-ux, -uy, a), (-uy, ux, b), (uy, -ux, b)),
                       key=lambda d: d[0] * want[0] + d[1] * want[1])
    return x + dx * half, y + dy * half, dx, dy


# ----------------------------------------------------------------------------------------------------- the plan

def plan_one(ws, e: dict, seen: set, site: Site) -> list:
    """[``R.Placed``] of one entry with a ``kind``."""
    from . import workshop_runway as R
    kind, cid = e["kind"], e.get("id")
    if not isinstance(cid, str) or not cid:
        return [R.Placed("", "", 0, C.Crane(), [], [W.Problem(
            "crane_broken", "One of this workshop's cranes has no name of its own (its id): it is left out.",
            ("workshop", ""))])]
    if cid in seen:
        return [R.Placed(cid, cid, 0, C.Crane(), [], [W.Problem(
            "crane_broken", f"Two cranes of this workshop have the same id ({W._q(cid)}): the second is left out.",
            ("crane", cid))])]
    seen.add(cid)
    raws = e.get("cranes")
    raw = raws[0] if isinstance(raws, list) and raws and isinstance(raws[0], dict) else None
    if raw is None:
        return [R.Placed(cid, cid, 0, C.Crane(), [], [W.Problem(
            "crane_broken", f"The settings of the crane {W._q(cid)} cannot be read: it is left out.", ("crane", cid))])]
    probs: list = []
    own = R._own_of(raw, cid, probs, own_keys(kind), words(kind, raw))
    said = words(kind, raw)
    c = C.Crane(**{"kind": kind, "name": NAMES[kind], **START[kind], **own})      # (as chosen: not brought in range yet)
    if kind in K.JIBS and "hoist" not in own and _num(c.capacity_t) and c.capacity_t > K._light().JIB_CHAIN:
        c = replace(c, hoist="ROPE")                     # (0831a's chain hoist lifts up to 1 t: above it a wire rope hoist)
    small = kind in SMALL.KINDS
    where = SMALL.where(site, e, c, own, said, cid, probs) if small else _where(site, e, kind, c, said, cid, probs)
    if where is None:
        return [R.Placed(cid, cid, 0, C.fitted(c), [], probs, e.get("room") or "")]
    c, matrix, room, more = where
    said_all = C.problems(c)
    c = C.fitted(c)
    for text in said_all:
        probs.append(W.Problem("crane_choice", f"{said}: {W._q(text[:1].lower() + text[1:])}", ("crane", cid),
                               stops=False))
    p = R.Placed(cid, cid, 0, c, matrix, probs, room, more.get("rails", ()), (), None, more.get("carried", "floor"),
                 more.get("rail_fit"))
    p.skip = more.get("skip", {})
    space = spaces_of(p)
    p.area = tuple(next(o for a in AREAS for n, o, *_ in space if n == a))
    lamp = _against(site, p, space, said, cid)
    p.lamp_drop = lamp
    if small:
        SMALL.hook_remark(site, p, said, cid)
    return [p]


def _where(site: Site, e: dict, kind: str, c: C.Crane, said: str, cid: str, probs: list):
    """(the crane, its matrix, its room, {"rails", "carried", "rail_fit", "skip"}) or None with a problem said."""
    def no(code, text, **values):
        probs.append(W.Problem(code, text, ("crane", cid), values))

    if any(not _num(e.get(k)) for k in _NEEDS[kind]) or not _num(e.get("turn", 0.0)):
        return no("crane_broken", f"{said} has no place that can be read: it is left out.")
    turn = float(e.get("turn", 0.0))
    if kind in ("JIB_PILLAR", "GANTRY"):
        x, y = float(e["x"]), float(e["y"])
        t = math.radians(turn)
        ux, uy = math.cos(t), math.sin(t)
        if kind == "JIB_PILLAR":
            room = site.room_at(x, y)
            return c, _matrix(x, y, ux, uy, site.level(x, y, room)), room, {}
        f = C.fitted(c)
        mid = (x + ux * f.length / 2, y + uy * f.length / 2)
        room = site.room_at(*mid)
        m = _matrix(x, y, ux, uy, site.level(*mid, room))
        return c, m, room, {"rails": _rails(m, f)}
    room, wall = e.get("room", ""), e.get("wall", "")
    room = room if isinstance(room, str) else ""
    if kind == "JIB_WALL" and not wall:
        if not (_num(e.get("x")) and _num(e.get("y"))):
            return no("crane_broken", f"{said} has no place that can be read: it is left out.")
        col = _nearest_column(site, float(e["x"]), float(e["y"]))
        if col is None:
            return no("crane_column_gone", f"{said} has no column any more: put it on another column or on a wall, or "
                                           f"remove it.")
        x, y, ux, uy = _to_column(col, turn)
        rid = site.room_at(x + ux * 0.05, y + uy * 0.05)
        if col[7] - col[6] < C.envelope(c).z_top:
            probs.append(W.Problem("crane_stand_low", f"{said} is higher than its column ({{have}}): its top bracket has "
                                                      f"nothing to hang on. Make it lower.", ("crane", cid),
                                   {"have": (col[7] - col[6], "distance")}, stops=False))
        return replace(c, bracket_on="columns"), _matrix(x, y, ux, uy, col[6]), rid, \
            {"carried": "columns", "skip": {"column": (col[1], col[2])}}
    got = _side(site, wall, room, bool(e.get("flip"))) if isinstance(wall, str) else None
    if got is None:
        return no("crane_wall_gone", f"{said} has no wall any more: put it on another wall, or remove it." if
                  not site.T.of_wall.get(wall) else f"{said} cannot hang there: its wall is curved now, or its room was "
                  "changed. Put it on another wall, or remove it.")
    s, n = got
    if kind == "JIB_WALL":
        at = e.get("at")
        if not _num(at):
            return no("crane_broken", f"{said} has no place that can be read: it is left out.")
        half = C.sizes(C.fitted(c)).base + 0.02
        at = min(max(float(at), min(half, s.L / 2)), max(s.L - half, s.L / 2))
        lv = site.T.room_level.get(room, site.T.wall_level.get(wall, 0.0)) if room else \
            site.level(s.ax + s.dx * at + n[0], s.ay + s.dy * at + n[1], "")
        m = _matrix(s.ax + s.dx * at + n[0] * s.h, s.ay + s.dy * at + n[1] * s.h, n[0], n[1], lv)
        top = site.T.wall_level.get(wall, 0.0) + site.T.H[wall] - lv
        if top < C.envelope(c).z_top:
            probs.append(W.Problem("crane_stand_low", f"{said} is higher than its wall ({{have}}): its top bracket has "
                                                      f"nothing to hang on. Make it lower.", ("crane", cid),
                                   {"have": (top, "distance")}, stops=False))
        return replace(c, bracket_on="walls"), m, room, {"carried": "walls", "skip": {"walls": {wall}}}
    return _semi(site, e, c, s, n, room, said, cid, probs, no)


def _rails(m, c: C.Crane) -> tuple:
    h = c.span / 2.0
    return tuple(tuple(_world(m, ((0.0, y), (c.length, y)))) for y in (-h, h))


def _semi(site: Site, e, c, s, n, room, said, cid, probs, no):
    """A semi-gantry: its beam along the wall piece ``s`` whose normal into the room is ``n``."""
    from . import workshop_runway as R
    rf = site.frames.get(room)
    if rf is None or rf.roof == "open":
        return no("crane_roof", f"{said} needs a hall: one of its rails is on the hall's wall. In a yard a gantry crane "
                                f"stands on two rails of its own.")
    want = e.get("rail_z")
    want = float(want) if _num(want) else None
    lo, hi, ids, h = _run(site, s, room)
    x_ = (-n[1], n[0])                                   # along the track, so that +y points to the wall (y = -n)
    flip = x_[0] * s.dx + x_[1] * s.dy < 0.0
    gap = rf.wall_gap + R.END_GAP
    lo, hi = lo + gap, hi - gap
    length = hi - lo
    face = h                                             # from the wall's middle to what the beam hangs on
    carry = []
    for _id, x, y, (ux, uy), a, b, _z0, _z1 in site.columns():
        if _id:
            continue                                     # (the user's own columns carry nothing: they are in the way)
        t, d = (x - s.ax) * s.dx + (y - s.ay) * s.dy, (x - s.ax) * n[0] + (y - s.ay) * n[1]
        if 0.0 < d < h + COLUMN_NEAR and lo - 0.6 < t < hi + 0.6:
            carry.append((t, d + abs(ux * n[0] + uy * n[1]) * a + abs(-uy * n[0] + ux * n[1]) * b, (x, y)))
    carried = "columns" if len(carry) >= 2 else "walls"
    if carried == "columns":
        face = max(f for _t, f, _p in carry)
    probe = C.fitted(replace(c, length=max(length, 1.0), rail_z=6.0 if want is None else want))
    if length < C.sizes(probe).min_length - 1e-6:
        return no("crane_short", f"{said} needs a longer wall: there is room for {{have}} of track, and it needs at least "
                                 f"{{need}}.", have=(length, "distance"), need=(C.sizes(probe).min_length, "distance"))
    env = C.envelope(probe)
    reach = env.above + R.SIDE_GAP                       # from the rail's middle to that face
    span = probe.span
    vs = [face + reach + span + env.below, face]
    pts = [(s.ax + s.dx * t + n[0] * d, s.ay + s.dy * t + n[1] * d) for t in (lo, hi) for d in vs]
    lamps = rf.lamps in ("highbay", "line")
    fit = site.ceiling(room, pts) - R.TOP_GAP - (R.LAMP_ZONE if lamps else 0.0) - env.top
    if carried == "walls":
        fit = min(fit, site.T.H[s.wall.id] - 0.1)
    rz = fit if want is None else want
    made = C.fitted(replace(probe, rail_z=rz, length=length))
    if made.rail_z > rz + 1e-6:
        if want is None:
            return no("crane_low", f"{R._room_words(rf)} is too low for {said[0].lower()}{said[1:]}: its rail must be at "
                                   f"least {{need}} high, and then it reaches the roof. Pick a smaller crane or raise the "
                                   f"eaves.", need=(made.rail_z, "distance"))
        probs.append(W.Problem("crane_raised", f"{said} needs its rail at least {{need}} high: it is raised from the "
                                               f"{{was}} you typed.", ("crane", cid),
                               {"need": (made.rail_z, "distance"), "was": (want, "distance")}, stops=False))
        rz = made.rail_z
    d = face + reach + span / 2.0                        # the track's middle line, from the wall's middle
    t0 = hi if flip else lo
    m = _matrix(s.ax + s.dx * t0 + n[0] * d, s.ay + s.dy * t0 + n[1] * d, x_[0], x_[1], rf.level)
    if carried == "columns":
        us = [t for t, _f, _p in carry]
    else:
        k = max(1, int(round(length / W.sizes(rf.eaves).bay)))
        us = [lo + length * i / k for i in range(k + 1)]
        us = R._aside(us, _no_bracket(site, made, s, n, face, reach, rf.level), lo, hi)
    us = R._spread_out([u for u in us if lo - 1e-6 <= u <= hi + 1e-6] or [lo, hi], R.BRACKET_MIN)
    br = sorted(round((hi - u) if flip else (u - lo), 4) for u in us)
    c = replace(c, rail_z=rz, length=length, supports="BRACKETS", brackets=tuple(br), bracket_out=round(reach, 4),
                bracket_on=carried)
    return c, m, room, {"rails": _rails(m, C.fitted(c)), "carried": carried, "rail_fit": fit,
                        "skip": {"walls": ids, "carry": [p for _t, _f, p in carry]}}


def _no_bracket(site: Site, c: C.Crane, s, n, face: float, reach: float, level: float) -> list:
    """The stretches along a wall where no bracket of a semi-gantry's beam can hang (doors, windows)."""
    from . import workshop_runway as R
    top = c.rail_z + level
    low = top - C.sizes(c).rail[1] - C.sizes(c).beam[0] - 1.0
    out = []
    for _o, _spec, boxes in site.doors():
        for _what, pts, a, b in boxes:
            ds = [(x - s.ax) * n[0] + (y - s.ay) * n[1] for x, y in pts]
            if b <= low or a >= top or max(ds) < face - 0.02 or min(ds) > face + reach + 0.2:
                continue
            ts = [(x - s.ax) * s.dx + (y - s.ay) * s.dy for x, y in pts]
            out.append((min(ts) - R.BRACKET_CLEAR, max(ts) + R.BRACKET_CLEAR))
    return out


# --------------------------------------------------------------------------------- what the spaces run into

def _meets(a, b) -> bool:
    """Two (outline, z0, z1) that go into each other."""
    from . import site_move as SM
    return a[2] > b[1] + 1e-3 and b[2] > a[1] + 1e-3 and SM.meet(list(a[0]), list(b[0]))


def _part_words(kind: str, name: str) -> str:
    if kind in SMALL.KINDS:
        return SMALL.part_words(name)
    if name == "foot":
        return "pillar" if kind == "JIB_PILLAR" else "bracket"
    return {"arm": "arm", "pendant": "pendant", "trolley": "hoist", "runway": "beam", "girders": "girder", "remote": "remote's stand"}.get(
        name, "track")


_FIX = {"JIB_PILLAR": "Move it, or give it a shorter arm or less of a turn",
        "JIB_WALL": "Move it along the wall, or give it a shorter arm or less of a turn",
        "GANTRY": "Move it, or change its span or the length of its track", "SEMI_GANTRY": "Change its span", **SMALL.FIX}


def hits(site: Site, p, space=None) -> list:
    """What the spaces of a crane as it stands run into: [(what, its id, the space's name)] with what = "wall",
    "column", "deck", "roof", "lamp" or "door <what>"; each thing once."""
    space = spaces_of(p) if space is None else space
    skip = getattr(p, "skip", {}) or {}
    out, lv = [], p.matrix[2][3]

    def first(what, ident, boxes, but=()):
        for name, outline, z0, z1, moving in space:
            if name not in but and any(_meets((outline, z0, z1), b) for b in boxes):
                out.append((what, ident, name))
                return

    walls: dict = {}
    for wid, outline, z0, z1 in site.walls():
        if wid not in skip.get("walls", ()):
            walls.setdefault(wid, []).append((outline, z0, z1))
    for wid, boxes in walls.items():
        first("wall", wid, boxes)
    for ident, x, y, (ux, uy), a, b, z0, z1 in site.columns():
        if skip.get("column") == (x, y):
            continue
        carries = (x, y) in skip.get("carry", ())
        first("column", ident, [(_rect(x, y, ux, uy, a, b), z0, z1)], ("runway",) if carries else ())
    decks: dict = {}
    for ident, outline, z0, z1 in site.decks():
        decks.setdefault(ident, []).append((outline, z0, z1))
    for ident, boxes in decks.items():
        first("deck", ident, boxes)
    for o, _spec, boxes in site.doors():
        for what, pts, z0, z1 in boxes:
            for name, outline, a, b, moving in space:
                foot = name in ("foot", "remote", "runway") or name.startswith(("track ", "posts", "frame"))
                if (what == "way" and not foot) or (what == "hole" and name != "foot"):
                    continue
                if _meets((outline, a, b), (pts, z0, z1)):
                    out.append((f"door {what}", o.id, name))
                    break
            else:
                continue
            break
    if p.room and p.carried == "roof":                   # (it hangs as high as fits; its lamps: under the bridge)
        if SMALL.lamps_in(site, p):
            out.append(("lamp", p.room, ""))
    elif p.room:
        from . import workshop_runway as R
        top = max(z1 for _n, _o, _z0, z1, _m in space) - lv
        if top > site.ceiling(p.room, [q for _n, o, *_ in space for q in o]) - ROOF_GAP:
            out.append(("roof", p.room, ""))
        rf = site.frames[p.room]
        if top + lv > rf.level + rf.eaves - rf.lamp_drop - 1e-6 and any(
                W._point_in(o, x, y) for x, y in site.lamps(p.room) for _n, o, _z0, z1, _m in space
                if z1 - lv > rf.eaves - rf.lamp_drop):
            out.append(("lamp", p.room, ""))
    return out


def _against(site: Site, p, space, said: str, cid: str):
    """The remarks of a crane as it stands, put on ``p.problems``; returns the lamp drop that keeps the lamps clear."""
    from . import workshop_runway as R
    kind, ws = p.crane.kind, site.ws
    drop = None
    if p.room:
        rf = site.frames[p.room]
        if rf.lamps in ("highbay", "line"):
            top = max(z1 for _n, _o, _z0, z1, _m in space) - p.matrix[2][3]
            if p.carried == "roof":
                top = SMALL.lamps_over(p)
            drop = max(0.05, math.floor((rf.eaves - top - R.LAMP_CLEAR) * 100.0 + 1e-6) / 100.0)
    lamp = None
    for what, ident, name in hits(site, p, space):
        part = _part_words(kind, name)
        values: dict = {}
        if what == "wall":
            text = f"{said} goes into {W._wall_words(ws, ws.wall(ident))} with its {part}. {_FIX[kind]}."
        elif what == "column":
            text = f"A column is in the way of the {part} of {said[0].lower()}{said[1:]}. {_FIX[kind]}."
        elif what == "deck":
            text = f"{said} meets the mezzanine {W._q(ident)} with its {part}. {_FIX[kind]}, or its height."
        elif what == "roof":
            most = site.ceiling(p.room, [q for _n, o, *_ in space for q in o])
            values = {"most": (most, "distance"),
                      "have": (max(z1 for _n, _o, _z0, z1, _m in space) - p.matrix[2][3], "distance")}
            text = f"{said} is too high for its hall: its top is at {{have}}, and what hangs lowest there is at " \
                   f"{{most}}. Make it lower."
        elif what == "lamp" and p.carried == "roof" and not SMALL.lamps_help(site, p, drop):
            text = f"A lamp of {R._room_words(site.frames[p.room])} hangs where {said[0].lower()}{said[1:]} runs: drag the " \
                   f"crane beside it, or space the lamps differently."
            p.problems.append(W.Problem("crane_stand_lamp", text, ("crane", cid), {}, stops=False))
            continue
        elif what == "lamp":
            lamp = drop
            values = {"drop": (drop, "size")}
            text = f"The lamps of {R._room_words(site.frames[p.room])} hang in the way of {said[0].lower()}{said[1:]}: a " \
                   f"lamp drop of {{drop}} or less keeps them above it."
        else:
            o = ws.opening(ident)
            door = R._door_words(ws, o)
            if what == "door way":
                text = f"{said} stands in the way of {door} with its {part}. {_FIX[kind]}."
            elif what == "door hole":
                text = f"{said} has no wall to hang on: {door} is there. Move it along the wall."
            else:
                text = f"{W._cap(door)} and {said[0].lower()}{said[1:]} meet when the door opens. {_FIX[kind]}, or let " \
                       f"the door open to the other side."
        p.problems.append(W.Problem({"wall": "crane_stand_wall", "column": "crane_stand_column", "deck":
                                     "crane_stand_deck", "roof": "crane_stand_high", "lamp": "crane_lamps"}.get(
            what, "crane_stand_door"), text, ("room", p.room) if what == "lamp" else ("crane", cid), values, stops=False))
    if p.carried == "roof":                              # (it keeps under the lamps by itself wherever it can)
        return lamp
    return lamp if lamp is not None else drop


def _bodies(p) -> list:
    """The spaces of any crane against another crane: a stand's as they are; an overhead crane's beams, bridge, trolley
    and pendant, and its hook block at its highest (where it waits while the other works)."""
    from . import workshop_runway as R
    if p.crane.kind in KINDS:
        return [(o, z0, z1) for _n, o, z0, z1, _m in spaces_of(p)]
    out = []
    c = C.fitted(p.crane)
    s = C.sizes(c)
    for what, pts, z0, z1 in R.placed_room(p):
        if what == "hook":
            z0 = max(z0, s.hook_high - s.hook_under + p.matrix[2][3])
        out.append((list(pts), z0, z1))
    return out


def each_other(placed: list) -> None:
    """Cranes whose ways cross, of which at least one has a place of its own: said once, on that one."""
    made = [(p, _bodies(p)) for p in placed if p.made] if any(p.made and p.crane.kind in KINDS for p in placed) else []
    for i, (p, a) in enumerate(made):
        for q, b in made[:i]:
            if p.crane.kind not in KINDS and q.crane.kind not in KINDS:
                continue
            if not any(_meets(x, y) for x in a for y in b):
                continue
            one, two = (p, q) if p.crane.kind in KINDS else (q, p)
            other = words(two.crane.kind, {"name": two.crane.name}) if two.crane.kind in KINDS else \
                f"The crane \"{W._q(two.crane.name)}\""
            name = words(one.crane.kind, {"name": one.crane.name})
            one.problems.append(W.Problem(
                "crane_cross", f"{name} and {other[0].lower()}{other[1:]} can run into each other: they reach the same "
                               f"place at the same height. Move one, or make the one below lower.",
                ("crane", one.id), stops=False))


# ----------------------------------------------------------------------------------------------- putting one down

def new_id(ws) -> str:
    have = {e.get("id") for e in ws.cranes if isinstance(e, dict)} if isinstance(ws.cranes, list) else set()
    n = 1
    while f"k{n}" in have:
        n += 1
    return f"k{n}"


def new_name(ws, kind: str) -> str:
    """"Pillar jib crane", the next one "Pillar jib crane 2"."""
    have = {c.get("name") for e in ws.cranes if isinstance(e, dict) and isinstance(e.get("cranes"), list)
            for c in e["cranes"] if isinstance(c, dict)} if isinstance(ws.cranes, list) else set()
    base, n = NAMES[kind], 2
    if base not in have:
        return base
    while f"{base} {n}" in have:
        n += 1
    return f"{base} {n}"


def new_entry(ws, kind: str, place: dict, **own) -> dict:
    """An entry of ``kind`` at ``place`` (the keys of the module's docstring), its choices ``START``'s and ``own``."""
    keys = own_keys(kind)
    start = {k: v for k, v in START[kind].items() if k in keys}
    if kind in ("LIGHT", "MONORAIL"):
        start.pop("girders", None)                       # (one or two: by its load and span until chosen)
        if own.get("supports") != "COLUMNS":             # (hung: its sizes are the room's until typed)
            start = {k: v for k, v in start.items() if k not in SMALL.ROOM_SIZES}
    start["name"] = new_name(ws, kind)
    return {"id": new_id(ws), "kind": kind, **place, "cranes": [{**start, **{k: v for k, v in own.items() if k in keys}}]}


def on_wall(ws, x: float, y: float, radius: float, columns: bool = True, site: Site | None = None):
    """What a crane's bracket or beam can hang on at a floor point: the place keys of a wall jib there – a column within
    ``radius`` of its face first, else the nearest straight wall's face, on the side of the point – or None."""
    site = site or Site(ws)
    if columns:
        best = None
        for c in site.columns():
            _id, cx, cy, (ux, uy), a, b, _z0, _z1 = c
            dx, dy = x - cx, y - cy
            along, across = dx * ux + dy * uy, -dx * uy + dy * ux
            d = math.hypot(max(abs(along) - a, 0.0), max(abs(across) - b, 0.0))
            if d <= min(radius, 0.8) and (best is None or d < best[0]):
                best = (d, c, along / a, across / b)
        if best is not None:
            _d, (_id, cx, cy, (ux, uy), _a, _b, _z0, _z1), i, k = best
            way = (ux * i, uy * i) if abs(i) >= abs(k) else (-uy * k, ux * k)
            if math.hypot(*way) < 1e-9:
                way = (ux, uy)
            return {"wall": "", "x": cx, "y": cy, "turn": round(math.degrees(math.atan2(way[1], way[0])), 4)}
    best = None
    for s in site.T.segs:
        if len(site.T.of_wall.get(s.wall.id, ())) != 1:
            continue
        t = min(max((x - s.ax) * s.dx + (y - s.ay) * s.dy, 0.0), s.L)
        d = max(math.hypot(x - s.ax - s.dx * t, y - s.ay - s.dy * t) - s.h, 0.0)
        if d <= radius and (best is None or d < best[0] - 1e-9):
            best = (d, s, t)
    if best is None:
        return None
    _d, s, t = best
    left = (x - s.ax) * -s.dy + (y - s.ay) * s.dx >= 0.0
    sh = site.T.side.get((s.j, left))
    out = {"room": sh.r.id if sh is not None else "", "wall": s.wall.id, "at": round(t, 4)}
    if not left and not any(site.T.side.get((s.j, fwd)) for fwd in (True, False)):
        out["flip"] = True                               # (a wall by itself: neither side is a room)
    return out


def gantry_place(a, b, c) -> tuple:
    """(place, {"span", "length"}) of a gantry from its first rail's ends ``a``, ``b`` and a point ``c`` on the other
    rail's line (floor points); its spans and lengths within what is made."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = (dx / L, dy / L) if L > 1e-6 else (1.0, 0.0)
    off = (c[0] - a[0]) * -uy + (c[1] - a[1]) * ux
    span = min(max(abs(off), C.SPAN[0]), C.SPAN[1])
    s = 1.0 if off >= 0.0 else -1.0
    return ({"x": round(a[0] - uy * s * span / 2, 4), "y": round(a[1] + ux * s * span / 2, 4),
             "turn": round(math.degrees(math.atan2(uy, ux)), 4)},
            {"span": round(span, 3), "length": round(min(max(L, 1.0), C.LENGTH), 3)})


def semi_span(ws, wall: str, room: str, c, site: Site | None = None) -> float | None:
    """The span that brings a semi-gantry's floor rail under the point ``c``: from its beam's rail as built with the
    start's choices (None: there is no such wall)."""
    from . import workshop_runway as R
    trial = _with(ws, {"id": "k0", "kind": "SEMI_GANTRY", "room": room, "wall": wall, "cranes": [dict(span=C.SPAN[0])]})
    p = next(iter(R.plan(trial)), None)
    if p is None or len(p.rails) != 2:
        return None
    (x0, y0), (x1, y1) = p.rails[1]
    L = math.hypot(x1 - x0, y1 - y0)
    d = abs((c[0] - x0) * -(y1 - y0) + (c[1] - y0) * (x1 - x0)) / L
    return round(min(max(d, C.SPAN[0]), C.SPAN[1]), 3)


def _with(ws, e: dict):
    """The workshop with only the crane ``e`` in it (nothing of ``ws`` is changed)."""
    import copy
    t = copy.copy(ws)
    t.cranes = [e]
    return t


def fit(ws, e: dict, typed=(), site: Site | None = None) -> dict:
    """The entry ``e`` with its height, arm, turn, span and track changed where that makes it stand clear – nothing in
    ``typed`` (choices the user gave) is touched. The first way with nothing in the way is taken, else the one with the
    fewest."""
    kind = e["kind"]
    if SMALL.hung(e):                                    # (fits itself in its room, whatever changes)
        return e
    site = site or Site(ws)
    own = e["cranes"][0]

    def trial(own_, place=None):
        t = {**e, **(place or {}), "cranes": [own_]}
        p = plan_one(ws, t, set(), site)[0]
        return t, (hits(site, p) if p.made else [("none", "", "")] * 99), p

    got = trial(own)
    if not got[1] and got[2].made:
        return got[0]
    low_as = None
    # lower first: under the roof, the lamps and (on a wall or column) what carries it
    if "height" in own_keys(kind) and "height" not in typed and got[2].made:
        p = got[2]
        env = C.envelope(p.crane)
        room_ = math.inf
        if p.room:
            rf = site.frames[p.room]
            room_ = site.ceiling(p.room, [q for _n, o, *_ in spaces_of(p) for q in o]) - 0.21
            if site.lamps(p.room):
                room_ = min(room_, rf.eaves - rf.lamp_drop - 0.1)
        if kind == "JIB_WALL":
            top = next((x.values["have"][0] for x in p.problems if x.code == "crane_stand_low"), math.inf)
            room_ = min(room_, top - 0.02)
        step = 20
        if kind in SMALL.KINDS:                          # (every centimetre of hook counts in a low room)
            room_, step = room_ + 0.1, 100
        if env.z_top > room_:
            low = (SMALL.L.RANGES[kind] if kind in SMALL.KINDS else K._ranges(kind))["height"][0]
            h = float(p.crane.height)
            for _ in range(6):
                h = max(low, math.floor((h - (C.envelope(C.fitted(replace(p.crane, height=h))).z_top - room_)) * step + 1e-6) / step)
                if C.envelope(C.fitted(replace(p.crane, height=h))).z_top <= room_ or h <= low:
                    break
            own = {**own, "height": round(h, 2)}
            got, low_as = trial(own), room_
            if not got[1]:
                return got[0]
    best = got
    for choices, place in _ways(ws, kind, e, own, typed, got[2], site):
        t = trial({**own, **choices}, place)
        if not t[1]:
            best = t
            break
        if len(t[1]) < len(best[1]):
            best = t
    up = SMALL.raised(best[0], best[2], low_as) if kind in SMALL.KINDS and low_as and best[2].made else None
    if up is not None:
        t = trial(up, {k: v for k, v in best[0].items() if k in ("x", "y", "turn")})
        if len(t[1]) <= len(best[1]):
            best = t
    return best[0]


def _ways(ws, kind: str, e: dict, own: dict, typed, p, site: Site):
    """The other shapes ``fit`` tries, the nicest first: (choices, place)."""
    if kind in SMALL.KINDS:
        yield from SMALL.ways(ws, e, own, typed, p, site)
        return
    if kind in K.JIBS:
        r0 = float(own.get("reach", 4.0))
        reaches = [r0] if "reach" in typed else [r for r in FIRST_REACHES if r <= r0 + 1e-9] or [r0]
        free = "slew_from" not in typed and "slew_to" not in typed
        if kind == "JIB_WALL":
            turns = [(-a, b) for a, b in ((90, 90), (45, 90), (90, 45), (20, 90), (90, 20), (0, 90), (90, 0), (45, 45),
                                          (20, 20))] if free else [None]
            place = None
            for r in reaches:
                for t in turns:
                    yield {"reach": r, **({"slew_from": float(t[0]), "slew_to": float(t[1])} if t else {})}, place
            return
        away = _open_side(site, float(e["x"]), float(e["y"]))
        for r in reaches:
            yield {"reach": r}, None
            if free:
                for half in (135.0, 90.0, 60.0):
                    yield {"reach": r, "slew_from": -half, "slew_to": half}, {"turn": round(away, 2)}
        return
    if kind == "SEMI_GANTRY" and "span" not in typed:
        s = float(own.get("span", 10.0))
        while s - 0.5 >= C.SPAN[0]:
            s -= 0.5
            yield {"span": s}, None


def _open_side(site: Site, x: float, y: float) -> float:
    """The direction (degrees) away from the nearest wall – in a corner, away from both of its walls."""
    near = []
    for s in site.T.segs:
        t = min(max((x - s.ax) * s.dx + (y - s.ay) * s.dy, 0.0), s.L)
        qx, qy = s.ax + s.dx * t, s.ay + s.dy * t
        d = math.hypot(x - qx, y - qy)
        if d > 1e-6:
            near.append((d, (x - qx) / d, (y - qy) / d))
    if not near:
        return 0.0
    first = min(near)[0]
    ways = {(round(u, 3), round(v, 3)) for d, u, v in near if d <= first * 1.5 + 0.2}
    u, v = sum(w[0] for w in ways), sum(w[1] for w in ways)
    if math.hypot(u, v) < 0.1:                                   # (between two walls that face each other)
        _d, u, v = min(near)
    return math.degrees(math.atan2(v, u))


# ------------------------------------------------------------------------------ when the workshop itself changes

def has_place(e) -> bool:
    """Whether an entry keeps a place (x, y) in the world of its own (one on a wall goes with the wall)."""
    return is_stand(e) and _num(e.get("x")) and _num(e.get("y")) and not e.get("wall")


def move(e, f, turn: float = 0.0) -> None:
    """The place of an entry moved by ``f(x, y) -> (x, y)`` and turned (degrees), as a building or a whole workshop is."""
    if has_place(e):
        e["x"], e["y"] = (float(v) for v in f(float(e["x"]), float(e["y"])))
        if _num(e.get("turn", 0.0)) and not SMALL.hung(e):       # (a hung one's way is its room's)
            e["turn"] = (float(e.get("turn", 0.0)) + float(turn)) % 360.0


def middle(e) -> tuple:
    """The floor point that says which building an entry with a place belongs to: a gantry's is its track's middle."""
    x, y = float(e["x"]), float(e["y"])
    if e.get("kind") == "GANTRY":
        raws = e.get("cranes")
        own = raws[0] if isinstance(raws, list) and raws and isinstance(raws[0], dict) else {}
        half = (float(own["length"]) if _num(own.get("length")) else K.START["GANTRY"]["length"]) / 2.0
        t = math.radians(float(e.get("turn", 0.0)) if _num(e.get("turn", 0.0)) else 0.0)
        return x + math.cos(t) * half, y + math.sin(t) * half
    return x, y


def wall_split(ws, wid: str, new: str, at: float) -> None:
    """A wall got a corner at ``at``: what hangs beyond it hangs on the new wall now."""
    for e in ws.cranes if isinstance(getattr(ws, "cranes", None), list) else []:
        if is_stand(e) and e.get("wall") == wid and _num(e.get("at")) and e["at"] > at:
            e["wall"], e["at"] = new, e["at"] - at
