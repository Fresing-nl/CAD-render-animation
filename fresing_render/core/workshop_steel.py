"""The roof steel of a workshop's rooms (task 0624a; designed in prep P0624, ``tasks/0624_prep/DESIGN.md`` §3–4).

Pure Python, no Blender. A room's ``steel`` setting (``workshop.STEELS``):

* ``"none"`` – as before (a project never changes its look by itself: a missing key is "none");
* ``"rafters"`` – a portal frame's rafter on each frame line, an I section following the roof's underside, and
  purlins along the room between them;
* ``"trusses"`` – a lattice truss on each frame line: the top chord under the roof, a level bottom chord, posts and
  diagonals (Pratt), and the purlins;
* task 0820a: ``"truss_n"`` – as the lattice truss, its diagonals all leaning one way (an N girder); ``"truss_w"`` –
  diagonals only, up and down (Warren); ``"truss_curved"`` – a bottom chord that rises in a curve; ``"cellular"`` –
  beams with a row of round holes in the web (holes 0.7 of the depth, 1.5 diameters apart); ``"timber"`` – glued
  laminated timber, the underside an arch; ``"concrete"`` – precast beams, their underside level where the roof rises
  little, else along the roof. Depths: trusses span / 12, cellular beams span / 33 (deeper than a plain rafter's
  span / 45), timber span / 26 in the middle, concrete span / 16. Sources (read as search summaries on 22 Dec 2026, the
  pages themselves were not opened): trusses span / 10 … 15, Pratt and Warren (steelconstruction.info/Trusses); cellular
  openings 0.6 … 0.8 of the depth, 1.5 diameters apart (newsteelconstruction.com "An introduction to cellular beams");
  glulam (Swedish Wood, Glulam Handbook 1); concrete span / 16 (Carnegie Mellon, structural sizing guide).

**The room's outline (task 0834e).** In a room that is no rectangle along its own directions (an L, a T, a U, a cut
corner, a ridge set in degrees) every member and purlin stops at the walls (``fits_box`` says which rooms are built
the plain way). A room's **inner corners** (``_Room.corners``) are carried: a roof member runs right beside each of them,
across the whole room there – it takes the place of a frame line nearer than ``BESIDE`` – and, where the room has
columns, a column stands under it at the corner (``corner_columns``); without columns the member carries it alone.

**Doors (task 0834e).** ``check`` holds the members, purlins and hip beams (``_solids``) against the room every door takes,
shut, open and on the way (``workshop_doors.taken_in``, as 0834a's cranes): codes ``DOOR_CODES``, remarks – the steel is
built all the same.

In a roof of several spans (``Room.spans``) each span has a member of its own. Under the new roofs, and for the new
members under any roof, the steel stops at the room's walls where the room is not a rectangle, and a hipped roof gets a
beam under each hip.

Frame lines stand where the room's columns stand along its ridge (``u``); a room without columns gets them every
``column_bay`` (or the size table's bay). The steel sits **under** the roof's underside (``_Frame.under``) – so it
follows flat, pitched, mono and saw-tooth roofs alike – and between the room's walls. No purlins under a saw-tooth's
glazing (the daylight comes in there).

``ceiling(ws, rid, x, y)`` = the lowest steel (or the roof) over a point; ``lowest(ws, rid, v0, v1)`` = the lowest over
a band across the room – what 0623's crane runway (``workshop_runway``) and the room's lamps hang under, and what a
mezzanine needs head room to. ``default_steel(ws, rid)`` = what a NEW workshop's room starts with (the owner's answer
Q2, 14 Dec 2026: rafters under sloped roofs, trusses under flat roofs wider than 15 m – workshops made before keep
"none"). Only full detail draws steel (Q8: the Shell view shows none).
"""

from __future__ import annotations

import math

from . import workshop as W

PURLIN = (0.07, 0.20)          # a purlin's width and depth (a Z 200 drawn as a box)
PURLIN_STEP = 1.8              # purlins at most this far apart up the slope
CHORD = (0.16, 0.16)           # a truss chord's width and depth (two angles back to back, drawn as a box)
WEB = (0.09, 0.09)             # a truss post or diagonal
PANEL = 2.5                    # a truss's panels about this wide
TRUSSES = ("trusses", "truss_n", "truss_w", "truss_curved")        # task 0820a
OLD = ("rafters", "trusses")   # … the kinds of task 0624: under its roofs they are built exactly as they were
KIND_OF = {"timber": "timber", "concrete": "concrete"}                # what a member is made of (else "steel")
WIDTH = {"rafters": 0.18, "cellular": 0.20, "timber": 0.20, "concrete": 0.35}
FLANGE = 0.02                  # a cellular beam's flanges
CELL = (0.70, 1.5)             # its holes: this share of its depth, this many diameters apart
ARC_PIECES = 12                # a curved underside is drawn in this many pieces per span
HIP_WIDE = 0.16                # a hip beam's width
LOW = 2.5                      # steel lower than this is said: nobody walks under it
BESIDE = 0.6                   # a frame line nearer than this to an inner corner's gives way to it (task 0834e)
CORNER = 20.0                  # degrees: an outline turning in by less is a curved wall's, no inner corner
DOOR_CODES = ("steel_door", "steel_door_open")
TRUSS_FROM = 15.0              # a NEW flat-roofed room wider than this starts with trusses (Q2)


def rafter_depth(span: float) -> float:
    """A portal rafter's depth for a span (about span / 45, 0.24 … 0.90 m: IPE 240 … IPE 750)."""
    return min(max(span / 45.0, 0.24), 0.90)


def truss_depth(span: float, roof: str) -> float:
    """How deep a truss is at its ends (under a flat roof: all along) – about span / 12, 0.6 … 3.0 m; under a sloped
    or saw-tooth roof the slope adds to it in the middle."""
    d = span / 12.0 if roof in ("flat", "mono", "butterfly") else span / 24.0
    return min(max(d, 0.6), 3.0)


def member_depth(kind: str, span: float, roof: str) -> float:
    """How deep a roof member of ``kind`` is for a span (task 0820a): a truss at its ends, a timber arch in its
    middle, a concrete beam at its deepest."""
    if kind == "rafters":
        return rafter_depth(span)
    if kind == "trusses":
        return truss_depth(span, roof)
    if kind in ("truss_n", "truss_w", "truss_curved"):
        return truss_depth(span, roof)
    if kind == "cellular":
        return min(max(span / 33.0, 0.32), 1.30)
    if kind == "timber":
        return min(max(span / 26.0, 0.24), 1.80)
    if kind == "concrete":
        return min(max(span / 16.0, 0.30), 2.00)
    return 0.0


def fits_box(sh) -> bool:
    """Is the room a rectangle along its own directions (to 2 cm)? Then no line across or along it leaves it."""
    fr = sh.frame
    q = [(x * fr.ux + y * fr.uy, x * fr.vx + y * fr.vy) for x, y in sh.poly]
    tol = 0.02
    if any(min(u - fr.umin, fr.umax - u, v - fr.vmin, fr.vmax - v) > tol for u, v in q):
        return False
    return all(any(abs(u - a) <= tol and abs(v - b) <= tol for u, v in q)
               for a in (fr.umin, fr.umax) for b in (fr.vmin, fr.vmax))


def _inset(T, sh) -> list:
    """The outline a member may not leave – 2 cm inside the walls' faces – in the room's own (u, v)."""
    fr = sh.frame
    Q, _s = W._offset(sh.poly, [-(W._wall_gap(T, sh) + 0.02)] * len(sh.poly))
    return [(x * fr.ux + y * fr.uy, x * fr.vx + y * fr.vy) for x, y in Q]


def _within(Q: list, p: tuple, q: tuple, w: float = 0.0) -> list:
    """The pieces of the line p -> q inside the outline Q ((u, v) points): [((u, v), (u, v))] – where a member ``w``
    wide fits, both its sides."""
    from . import workshop_roofs as RF
    du, dv = q[0] - p[0], q[1] - p[1]
    L = math.hypot(du, dv)
    if L < W.EPS:
        return []
    spans = RF._along(Q, p, q)
    for side in ((w / 2, -w / 2) if w else ()):
        su, sv = -dv / L * side, du / L * side
        other = RF._along(Q, (p[0] + su, p[1] + sv), (q[0] + su, q[1] + sv))
        spans = [(max(a, c), min(b, d)) for a, b in spans for c, d in other if min(b, d) > max(a, c)]
    return [((p[0] + du * a, p[1] + dv * a), (p[0] + du * b, p[1] + dv * b)) for a, b in spans]


def _inner_corners(T, sh) -> list:
    """The room's inner corners: [(u, v, through)] – u = where the roof member that carries it lies, beside the corner,
    v = the corner's place across the room; ``through``: the member goes on past the corner (else it ends there)."""
    if fits_box(sh):
        return []
    Q, fr = _inset(T, sh), sh.frame
    r, n = sh.r, len(Q)
    half = max(WIDTH.get(r.steel, CHORD[0]), W._section(r.column_section, r.eaves)[1]) / 2 + 0.01
    out = []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = Q[i - 1], Q[i], Q[(i + 1) % n]
        d0, d1 = (bx - ax, by - ay), (cx - bx, cy - by)
        turn = math.degrees(math.atan2(d0[0] * d1[1] - d0[1] * d1[0], d0[0] * d1[0] + d0[1] * d1[1]))
        if turn > -CORNER:
            continue
        got = (bx, by, False)
        for s in (-1.0, 1.0):
            u = bx + s * half
            if any(p[1] < by - 0.05 and q[1] > by + 0.05
                   for p, q in _within(Q, (u, fr.vmin), (u, fr.vmax), 2 * half - 0.02)):
                got = (u, by, True)
                break
        near = next((o for o in out if abs(o[0] - got[0]) < BESIDE / 2 and o[2] == got[2]), None)
        out.append((near[0], by, got[2]) if near else got)               # two corners on one line: one member
    return out


def with_corners(T, sh, us: list) -> list:
    """The frame lines ``us`` with the inner corners' own among them."""
    mine = sorted({c[0] for c in _inner_corners(T, sh)})
    if not mine:
        return us
    return sorted([u for u in us if all(abs(u - c) >= BESIDE for c in mine)] + mine)


class _Room:
    """One room's frame lines and depths, worked out once."""

    def __init__(self, T, sh):
        self.sh, self.fr, self.r = sh, sh.frame, sh.r
        fr, r = self.fr, self.r
        gap = self.gap = W._wall_gap(T, sh)
        self.v0, self.v1 = fr.vmin + gap, fr.vmax - gap
        self.u0, self.u1 = fr.umin + gap, fr.umax - gap
        self.span = max(self.v1 - self.v0, 0.0)
        self.box, self.T = fits_box(sh), T
        bay = r.column_bay or W.sizes(r.eaves).bay
        if self.box:
            cols = W._column_points(T, sh)
            us = sorted({round(x * fr.ux + y * fr.uy, 4) for x, y, _z in cols})
            if len(us) < 2:
                us = W._spread(self.u0 + 0.2, self.u1 - 0.2, bay, 400)
        else:                                            # task 0834e: also where no column of a row fits, and at the corners
            us = with_corners(T, sh, W._column_lines(T, sh) or W._spread(self.u0 + 0.2, self.u1 - 0.2, bay, 400))
        self.frames = us
        self.kind = r.steel if r.steel in W.STEELS else "none"
        P = fr.prof
        self.new = P is not None or self.kind not in OLD + ("none",) or not self.box     # it stops at the walls
        self.made = KIND_OF.get(self.kind, "steel")
        self.bays = [(self.v0, self.v1)]
        if P is not None and len(P.bays) > 1:
            self.bays = [(max(a, self.v0), min(b, self.v1)) for a, b in P.bays
                         if min(b, self.v1) - max(a, self.v0) > 0.1] or self.bays
            self.span = max(b - a for a, b in self.bays)
        self.depth, self.bottom, self._curves, self._inner = 0.0, None, {}, None
        if self.kind == "none":
            return
        self.depth = member_depth(self.kind, self.span, r.roof)
        if self.kind in ("trusses", "truss_n", "truss_w"):
            low = min(fr.under(v) for v in [self.v0, self.v1] + [b for b in fr.breaks if self.v0 < b < self.v1])
            self.bottom = low - self.depth           # the bottom chord: level
        elif self.kind == "concrete":
            tops = [fr.under(v) - PURLIN[1] for v in [self.v0, self.v1]
                    + [b for b in fr.breaks if self.v0 < b < self.v1]]
            rise = max(tops) - min(tops)
            if rise <= 1.2 * self.depth:             # a level underside, less deep at the eaves
                self.bottom = min(tops) - self.depth * (0.65 if rise > 0.35 * self.depth else 1.0)

    def top(self, u: float, v: float) -> float:
        """The top of the members at (u, v): under the purlins."""
        return self.fr.under_uv(u, v) - PURLIN[1]

    def bends(self, u: float, a: float, b: float) -> list:
        """The points across the room from a to b where the roof over the frame line u bends, a and b included."""
        P = self.fr.prof
        ks = self.fr.breaks if P is None or not P.hip else P.knots(u, 0.0, 0.0, 1.0)
        out = [a]
        for k in sorted(ks):
            if out[-1] + 0.005 < k < b - 0.005:         # (a raised strip's window may be 4 cm across)
                out.append(k)
        return out + [b]

    def curve(self, u: float, bay: tuple) -> list:
        """A curved underside over one span on the frame line u: [(v, z)]. An arc between its two ends that keeps at
        least the member's depth under the roof everywhere (and a timber beam no deeper than three times that)."""
        P = self.fr.prof
        key = (u if P is not None and P.hip else None, bay)
        if key not in self._curves:
            a, b = bay
            d0, d1 = (1.6, 0.8) if self.kind == "timber" else (1.5, 0.75)       # at the ends, at the thinnest
            za, zb = self.top(u, a) - d0 * self.depth, self.top(u, b) - d0 * self.depth
            vs = self.bends(u, a, b)
            vs = sorted(set(vs) | {a + (b - a) * i / ARC_PIECES for i in range(ARC_PIECES + 1)
                                   if all(abs(a + (b - a) * i / ARC_PIECES - v) > 0.05 for v in vs)})
            rows = []
            for v in vs[1:-1]:
                x = (v - a) / (b - a)
                rows.append((v, za + (zb - za) * x, 4.0 * x * (1.0 - x), self.top(u, v)))
            up = min(((top - d1 * self.depth - base) / arc for _v, base, arc, top in rows), default=0.0)
            low = [(a, za)] + [(v, base + up * arc) for v, base, arc, _t in rows] + [(b, zb)]
            if self.kind == "timber":
                low = [(v, max(z, self.top(u, v) - 3.0 * self.depth)) for v, z in low]
            self._curves[key] = low
        return self._curves[key]

    def low(self, u: float, v: float) -> float:
        """The underside of the member on the frame line u at v across the room."""
        if self.kind in ("truss_curved", "timber"):
            bay = min(self.bays, key=lambda b: max(b[0] - v, v - b[1], 0.0))
            pts = self.curve(u, bay)
            v = min(max(v, bay[0]), bay[1])
            for (a, za), (b, zb) in zip(pts[:-1], pts[1:]):
                if v <= b:
                    return za + (zb - za) * (v - a) / (b - a)
            return pts[-1][1]
        if self.bottom is not None:
            return min(self.top(u, v), self.bottom)
        return self.top(u, v) - self.depth

    def ceiling(self, v: float, u: float | None = None) -> float:
        """The lowest steel under the roof at v across the room (the roof's underside when there is none); under a
        hipped roof at u along it – without u: at the room's ends, where it is lowest."""
        P = self.fr.prof
        if u is None or P is None or not P.hip:
            u = self.u0
        if self.kind == "none":
            return self.fr.under_uv(u, v)
        low = self.low(u, v)
        if P is None or not P.hip:
            return low
        side = WIDTH.get(self.kind, CHORD[0]) / 2 * self.fr.tp      # under an end slope a member hangs level across it
        return min(low - side, self.fr.under_uv(u, v) - self.hip_beam()[2])

    def sags(self, lo: float, hi: float) -> list:
        """The points between lo and hi where a curved underside may be lowest."""
        if self.kind not in ("truss_curved", "timber"):
            return []
        return [v for bay in self.bays for v, _z in self.curve(self.u0, bay) if lo < v < hi]

    def inside(self, p: tuple, q: tuple, w: float = 0.0) -> list:
        """The pieces of the line p -> q ((u, v) points) between the room's walls: [((u, v), (u, v))] – where a member
        ``w`` wide fits, both its sides."""
        if self._inner is None:
            self._inner = _inset(self.T, self.sh)
        return _within(self._inner, p, q, w)

    def hip_beam(self) -> tuple:
        """The beam under a hip: (its depth, how far its middle lies under the hip, how far its underside does)."""
        tp = self.fr.tp
        slant = math.hypot(1.0, tp / math.sqrt(2.0))
        d = 0.24 if self.kind in TRUSSES else min(0.75 * self.depth, 0.45)
        sink = PURLIN[1] + HIP_WIDE / 2 * math.sqrt(0.5) * tp + d / 2 * slant + 0.01     # its top corners clear the roof
        return d, sink, sink + d / 2 * slant

    def at(self, u: float, v: float, z: float = 0.0) -> tuple:
        fr = self.fr
        return (u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy, z)


def _room(T, sh) -> _Room:
    """The room's roof as this module sees it, worked out once per ``_Topo`` (task 0820c: every lamp of a room asked for
    one of its own – two thirds of the time a site of 200 halls took to say which parts it has)."""
    kept = T.__dict__.setdefault("_steel_rooms", {})
    if id(sh) not in kept:
        kept[id(sh)] = _Room(T, sh)
    return kept[id(sh)]


def _rooms(T) -> list:
    return [_room(T, sh) for sh in T.shapes if sh.r.roof != "open" and getattr(sh.r, "steel", "none") in
            W.STEELS[1:]]


def _vs(R: _Room) -> list:
    """The points across the room where the top chord / rafter bends: its ends and the roof's breaks."""
    return sorted({R.v0, R.v1} | {b for b in R.fr.breaks if R.v0 + 0.05 < b < R.v1 - 0.05})


def _outward(face: list, centre: tuple) -> list:
    """The face's corners turned so its normal points away from ``centre`` (the member's middle)."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = face[0], face[1], face[2]
    ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    mx, my, mz = (sum(p[i] for p in face) / len(face) for i in range(3))
    out = n[0] * (mx - centre[0]) + n[1] * (my - centre[1]) + n[2] * (mz - centre[2])
    return face if out >= 0 else face[::-1]


def _sheared(part: W.Part, R: _Room, u: float, a: float, b: float, za: float, zb: float, w: float, d: float,
             kind: str = "steel", d1: float | None = None, ends: bool = True) -> None:
    """A member on the frame line u from a to b across the room, ``w`` wide and ``d`` deep, its top at za (at a) and
    zb (at b) – a sloped box whose ends are cut upright (its section sheared, not square to the slope), so two members
    meeting at a break share one upright end and no corner pokes up into the roof. ``d1`` = its depth at b when it is
    another (task 0820a); ``ends`` False: without its two end faces."""
    k = w / 2
    e = d if d1 is None else d1
    A = [R.at(u + s, a, za - t) for s, t in ((-k, 0.0), (k, 0.0), (k, d), (-k, d))]       # across, down from the top
    B = [R.at(u + s, b, zb - t) for s, t in ((-k, 0.0), (k, 0.0), (k, e), (-k, e))]
    centre = tuple((sum(p[i] for p in A) + sum(p[i] for p in B)) / 8 for i in range(3))
    for i in range(4):                                      # the four long sides
        j = (i + 1) % 4
        part.auto(_outward([A[i], B[i], B[j], A[j]], centre), kind)
    if ends:
        part.auto(_outward(A, centre), kind)                # the two upright ends
        part.auto(_outward(B, centre), kind)


def _cells(part: W.Part, R: _Room, u: float, a: float, b: float) -> None:
    """One straight piece of a beam with holes: two flanges and a web with a row of eight-sided holes (the web one
    sheet, 6 triangles per hole)."""
    d, tf = R.depth, FLANGE
    za, zb = R.top(u, a), R.top(u, b)
    z = lambda v, t: za + (zb - za) * (v - a) / (b - a) - t                         # noqa: E731
    w = WIDTH["cellular"]
    _sheared(part, R, u, a, b, za, zb, w, tf)
    _sheared(part, R, u, a, b, za - d + tf, zb - d + tf, w, tf)
    r = CELL[0] * d / 2
    k, c = r * math.tan(math.radians(22.5)), d / 2
    step = 2 * r * CELL[1]
    n = int((b - a - 0.15) / step)

    def web(v0, v1, v2, v3, t0, t1):                       # v0 … v1 at depth t0, v3 … v2 at depth t1
        part.auto([R.at(u, v0, z(v0, t0)), R.at(u, v3, z(v3, t1)), R.at(u, v2, z(v2, t1)), R.at(u, v1, z(v1, t0))],
                  "steel")
    if n < 1:
        web(a, b, b, a, tf, d - tf)
        return
    web(a, b, b, a, tf, c - r)
    web(a, b, b, a, c + r, d - tf)
    first = (a + b) / 2 - step * (n - 1) / 2
    holes = [first + step * i for i in range(n)]
    rows = ((c - r, k, c - k, r), (c - k, r, c + k, r), (c + k, r, c + r, k))
    for i in range(n + 1):
        for t0, h0, t1, h1 in rows:
            lo0 = a if i == 0 else holes[i - 1] + h0
            lo1 = a if i == 0 else holes[i - 1] + h1
            hi0 = b if i == n else holes[i] - h0
            hi1 = b if i == n else holes[i] - h1
            web(lo0, hi0, hi1, lo1, t0, t1)


def _lattice(part: W.Part, R: _Room, u: float, a: float, b: float, bay: tuple) -> None:
    """A truss from a to b on the frame line u (task 0820a's kinds, and the older one under a new roof): its panel
    points are the span's, so a truss cut short by a wall has the same ones."""
    cw, ch = CHORD
    ww, wd = WEB
    side = (1.0, 0.0, 0.0)
    top = lambda v: R.top(u, v) - ch                                                # noqa: E731
    vs = R.bends(u, a, b)
    for p, q in zip(vs[:-1], vs[1:]):
        _sheared(part, R, u, p, q, R.top(u, p), R.top(u, q), cw, ch, ends=False)
    if R.kind == "truss_curved":
        low = lambda v: R.low(u, v) + ch                                            # noqa: E731
        cs = [a] + [v for v, _z in R.curve(u, bay) if a + 0.05 < v < b - 0.05] + [b]
        for p, q in zip(cs[:-1], cs[1:]):
            _sheared(part, R, u, p, q, low(p), low(q), cw, ch, ends=p == a or q == b)
    else:
        low = lambda v: R.bottom + ch                                               # noqa: E731
        _sheared(part, R, u, a, b, R.bottom + ch, R.bottom + ch, cw, ch)
    n = max(2, int(round((bay[1] - bay[0]) / PANEL)))
    pts = {bay[0] + (bay[1] - bay[0]) * i / n for i in range(n + 1)}
    pts = [v for v in pts if a + 0.3 < v < b - 0.3 and all(abs(v - k) > 0.3 for k in vs)]
    pts = sorted(set(pts) | set(vs))
    mid = (bay[0] + bay[1]) / 2

    P = R.fr.prof
    lids = {} if P is None else {round(g, 6): (0.06 if g == e[1] else -0.06) for e in P.glazed
                                 for g in [max(e, key=P.height)]}

    def bar(v0, z0, v1, z1):                               # at a window's upper edge: 6 cm in, not through the glass
        v0 += lids.get(round(v0, 6), 0.0)
        v1 += lids.get(round(v1, 6), 0.0)
        up = ch / 2 if z1 > z0 else -ch / 2               # its open ends lie inside the chords, seen by nobody
        w = ww if v0 == v1 else 0.85 * ww                  # a diagonal thinner than a post: no two faces in one place
        part.beam(R.at(u, v0, z0 - up), R.at(u, v1, z1 + up), w, wd, R.made, side, ends=False)
    for i, v in enumerate(pts):
        post = R.kind != "truss_w" or i in (0, len(pts) - 1)
        if post and top(v) - low(v) > 0.05:
            bar(v, low(v), v, top(v))
        if not i:
            continue
        p = pts[i - 1]
        if R.kind == "truss_w":                            # up and down: the lower chord's points between the upper's
            m = (p + v) / 2
            bar(p, top(p), m, low(m))
            bar(m, low(m), v, top(v))
        elif R.kind == "truss_curved":                     # up the arch, so none hangs under its lower chord
            def dip(z0, z1, p=p, v=v):                     # how far that bar would hang under the arch
                ks = (0.1, 0.25, 0.5, 0.75, 0.9)
                return max(low(p + (v - p) * k) - (z0 + (z1 - z0) * k) for k in ks)
            two = sorted(((dip(low(p), top(v)), low(p), top(v)), (dip(top(p), low(v)), top(p), low(v))))
            if two[0][0] < 0.02:                           # (a very steep, short arch: no bar in that panel)
                bar(p, two[0][1], v, two[0][2])
        elif R.kind == "truss_n" or v <= mid + 1e-9:       # an N girder: every diagonal the same way
            bar(p, top(p), v, low(v))
        else:
            bar(p, low(p), v, top(v))


def _member(part: W.Part, R: _Room, u: float, a: float, b: float, bay: tuple) -> None:
    """The roof member on the frame line u from a to b (a piece of the span ``bay``)."""
    if R.kind in TRUSSES:
        _lattice(part, R, u, a, b, bay)
        return
    vs = R.bends(u, a, b)
    if R.kind == "cellular":
        for p, q in zip(vs[:-1], vs[1:]):
            _cells(part, R, u, p, q)
        return
    if R.kind == "timber":
        vs = sorted(set(vs) | {v for v, _z in R.curve(u, bay) if a + 0.05 < v < b - 0.05
                               and all(abs(v - k) > 0.02 for k in vs)})
    for p, q in zip(vs[:-1], vs[1:]):
        zp, zq = R.top(u, p), R.top(u, q)
        _sheared(part, R, u, p, q, zp, zq, WIDTH[R.kind], zp - R.low(u, p), R.made, zq - R.low(u, q),
                 ends=p == a or q == b)


def _members(R: _Room) -> list:
    """The roof members: [(u, from v, to v, the span it is a piece of)]."""
    if not R.new:
        return [(u, R.v0, R.v1, (R.v0, R.v1)) for u in R.frames]
    out = []
    for u in R.frames:
        for (_u, a), (_u2, b) in R.inside((u, R.v0), (u, R.v1), WIDTH.get(R.kind, CHORD[0])):
            for bay in R.bays:
                lo, hi = max(a, bay[0]), min(b, bay[1])
                if hi - lo > 0.6:
                    out.append((u, lo, hi, bay))
    return out


def _purlins(R: _Room) -> list:
    """The purlins under the roof: [((u, v), (u, v), their middle's height)] – at most ``PURLIN_STEP`` apart up each
    slope, none over glazing."""
    fr, P = R.fr, R.fr.prof
    pw, pd = PURLIN
    out = []

    def purlin(p, q, z):
        for a, b in R.inside(p, q, pw) if R.new else [(p, q)]:
            if not R.new or math.hypot(b[0] - a[0], b[1] - a[1]) > 0.3:
                out.append((a, b, z))
    if not R.new:
        vs = _vs(R)
    elif P is None or not P.hip:
        vs = R.bends(R.u0, R.v0, R.v1)
    else:
        vs = [R.v0] + [k for k in fr.breaks if R.v0 + 0.05 < k < R.v1 - 0.05] + [R.v1]
    rise = (fr.tw - fr.gw) if fr.kind == "sawtooth" else None
    arc = P is not None and P.kind == "barrel"
    for a, b in zip(vs[:-1], vs[1:]):
        mid = (a + b) / 2
        if rise is not None and fr.tooth(mid)[1] > rise or P is not None and P.is_glass(mid):
            continue                                       # none over a window
        n = max(1, int(math.ceil(math.hypot(b - a, fr.under(b) - fr.under(a)) / PURLIN_STEP)))
        for i in range(n + (1 if not arc or b == vs[-1] else 0)):     # a round roof: one at each bend
            v = min(max(a + (b - a) * i / n, a + pw), b - pw)          # off the break: the purlin sits on one slope
            z = min(fr.under(v - pw / 2), fr.under(v + pw / 2)) - pd / 2
            if P is None or not P.hip:
                purlin((R.u0, v), (R.u1, v), z)
                continue
            back = P.height(v) / fr.tp                     # a hipped roof: as far as its end slopes
            u0, u1 = max(R.u0, fr.umin + back), min(R.u1, fr.umax - back)
            if u1 > u0:
                purlin((u0, v), (u1, v), z)
    return out


def _put_purlins(part: W.Part, R: _Room, rows: list) -> None:
    pw, pd = PURLIN
    for a, b, z in rows:
        part.beam(R.at(*a, z), R.at(*b, z), pw, pd, R.made, (0.0, 0.0, 1.0))


def _build_new(T, R: _Room) -> W.Part:
    """Task 0820a: the members and purlins under a new roof, or of a new kind – each stops at the room's walls."""
    part = W.Part(f"steel {R.r.id}", "frame")
    for m in _members(R):
        _member(part, R, *m)
    _put_purlins(part, R, _purlins(R))
    if R.fr.prof is not None and R.fr.prof.hip:
        beams, rows = _hips(R)
        k = 0
        for p, q, before in beams:                         # (in the order they always had)
            _put_purlins(part, R, rows[k:before])
            k = before
            part.beam(p, q, HIP_WIDE, R.hip_beam()[0], R.made)
        _put_purlins(part, R, rows[k:])
    return part


def _hips(R: _Room) -> tuple:
    """The ends of a hipped roof: a beam under each hip – [(from, to, how many purlins come before it)] – and purlins
    across the end slopes, as ``_purlins`` gives them."""
    fr, P = R.fr, R.fr.prof
    pw, pd = PURLIN
    um = (fr.umin + fr.umax) / 2
    _d, sink, _under = R.hip_beam()
    beams, rows = [], []
    for a, b in P.bays:
        run = min((b - a) / 2, um - fr.umin)
        n = max(1, int(math.ceil(run * math.hypot(1.0, fr.tp) / PURLIN_STEP)))
        for edge, sg in ((fr.umin, 1.0), (fr.umax, -1.0)):
            for v, sv in ((a, 1.0), (b, -1.0)):
                for p, q in R.inside((edge, v), (edge + sg * run, v + sv * run), HIP_WIDE):
                    if math.hypot(q[0] - p[0], q[1] - p[1]) > 0.3:
                        beams.append((R.at(*p, fr.under_uv(*p) - sink), R.at(*q, fr.under_uv(*q) - sink), len(rows)))
            for i in range(1, n):
                back = run * i / n
                if b - a - 2 * back > 0.3:
                    z = fr.base + fr.tp * (back - pw / 2) - pd / 2
                    for p, q in R.inside((edge + sg * back, a + back), (edge + sg * back, b - back), pw):
                        if math.hypot(q[0] - p[0], q[1] - p[1]) > 0.3:
                            rows.append((p, q, z))
    return beams, rows


def _build(T, R: _Room) -> W.Part:
    if R.new:
        return _build_new(T, R)
    part = W.Part(f"steel {R.r.id}", "frame")
    fr = R.fr
    up = (0.0, 0.0, 1.0)
    pd = PURLIN[1]
    under = lambda v: fr.under(v) - pd                 # noqa: E731 – the purlins' underside: the frames' top
    for u in R.frames:
        vs = _vs(R)
        if R.kind == "rafters":
            d = R.depth
            for a, b in zip(vs[:-1], vs[1:]):
                _sheared(part, R, u, a, b, under(a), under(b), 0.18, d)
            continue
        cw, ch = CHORD
        zb = R.bottom
        for a, b in zip(vs[:-1], vs[1:]):               # top chord under the roof
            _sheared(part, R, u, a, b, under(a), under(b), cw, ch)
        part.beam(R.at(u, R.v0, zb + ch / 2), R.at(u, R.v1, zb + ch / 2), cw, ch, "steel", up)    # bottom chord
        # panel points: every ~PANEL, and at every break (a post under each peak)
        n = max(2, int(round(R.span / PANEL)))
        pts = sorted({R.v0 + R.span * i / n for i in range(n + 1)} | set(vs))
        ww, wd = WEB
        for i, v in enumerate(pts):
            ztop = under(v) - ch
            if ztop - (zb + ch) > 0.05:
                part.beam(R.at(u, v, zb + ch), R.at(u, v, ztop), ww, wd, "steel", (1.0, 0.0, 0.0), ends=False)
            if i:                                        # Pratt: diagonals fall towards the middle
                a, b = pts[i - 1], v
                mid = (R.v0 + R.v1) / 2
                if b <= mid:
                    p, q = R.at(u, a, under(a) - ch), R.at(u, b, zb + ch)
                else:
                    p, q = R.at(u, a, zb + ch), R.at(u, b, under(b) - ch)
                part.beam(p, q, ww, wd, "steel", (1.0, 0.0, 0.0), ends=False)
    _put_purlins(part, R, _purlins(R))
    return part


# ----------------------------------------------------------------------------------------------------------------------
# inner corners' columns, and the steel against the doors (task 0834e)
# ----------------------------------------------------------------------------------------------------------------------

def doors(T) -> list:
    """[(opening, its spec, [(what, four corners, z0, z1), …])]: the room every door takes – here and for the
    mezzanines (``workshop_mezz``)."""
    from . import workshop_doors as D
    out = []
    for o in T.openings:
        if o.kind not in D.KINDS:
            continue
        try:
            spec = W.opening_spec(T.ws, o.id, T)
            out.append((o, spec, D.taken_in(spec, D.door_of(o))))
        except (W.WorkshopError, TypeError, ValueError, KeyError, AttributeError, ArithmeticError):
            continue                                     # the workshop's own check names it
    return out


def _meets(quad: list, box: list) -> bool:
    """Do two convex flat outlines go into each other by more than a millimetre?"""
    for poly in (quad, box):
        for (x0, y0), (x1, y1) in zip(poly, list(poly[1:]) + [poly[0]]):
            n = math.hypot(x1 - x0, y1 - y0)
            if n < 1e-9:
                continue
            nx, ny = (y0 - y1) / n, (x1 - x0) / n
            a, b = [x * nx + y * ny for x, y in quad], [x * nx + y * ny for x, y in box]
            if max(a) <= min(b) + 1e-3 or max(b) <= min(a) + 1e-3:
                return False
    return True


def corner_columns(T, sh) -> list:
    """[(x, y, its top)]: a column under the roof member at each inner corner of a room with columns. None where one
    stands already."""
    if not W._column_lines(T, sh):
        return []
    at = _inner_corners(T, sh)
    if not at:
        return []
    R, fr = _room(T, sh), sh.frame
    h, b, _tw, _tf = W._section(sh.r.column_section, sh.r.eaves)
    there = [(x, y) for x, y, _z in W._column_points(T, sh)] + [(c.x, c.y) for c in T.columns]
    out = []
    for u, v, through in at:
        if not through:                                  # the member ends at the corner: the column under its end
            ends = [e for p, q in R.inside((u, R.v0), (u, R.v1), b) for e in ((p[1], 1.0), (q[1], -1.0))]
            if not ends:
                continue
            e, way = min(ends, key=lambda k: abs(k[0] - v))
            v = e + way * h / 2
        x, y, _z = R.at(u, v)
        if not W._point_in(sh.poly, x, y) or any(W._point_in(hole, x, y) for hole in sh.holes) or \
                any(math.hypot(x - p[0], y - p[1]) < BESIDE for p in there):
            continue
        top = min(R.low(u, v + k * h / 2) for k in (-1.0, 0.0, 1.0))
        if top > 0.5:
            there.append((x, y))
            out.append((x, y, top))
    return out


def _lowest_in(R: _Room, quad: list, z0: float, z1: float) -> dict:
    """What of the room's steel goes into an upright box (its four corners (u, v), heights over the room's floor):
    {"member" | "purlin": the lowest height it comes down to there}."""
    out: dict = {}
    if z1 < min(R.ceiling(v) for v in [R.v0, R.v1] + R.fr.breaks + R.sags(R.v0, R.v1) if R.v0 <= v <= R.v1):
        return out                                       # all of the steel lies over it

    def said(what, low, top):
        if low < z1 - 0.01 and top > z0 + 0.01:            # a centimetre is nothing to say
            out[what] = min(low, out.get(what, math.inf))
    du, dv = [u for u, _v in quad], [v for _u, v in quad]
    wide = WIDTH.get(R.kind, CHORD[0])
    for u, a, b, bay in _members(R):
        if u + wide / 2 <= min(du) or u - wide / 2 >= max(du) or b <= min(dv) or a >= max(dv):
            continue
        cut = W._clip(W._clip(quad, 1.0, 0.0, u - wide / 2, u + wide / 2), 0.0, 1.0, a, b)
        if len(cut) < 3 or W._area(cut) < 1e-5:
            continue
        lo, hi = min(p[1] for p in cut), max(p[1] for p in cut)
        at = R.bends(u, lo, hi) + ([v for v, _z in R.curve(u, bay) if lo < v < hi]
                                   if R.kind in ("truss_curved", "timber") else [])
        said("member", min(R.low(u, v) for v in at), max(R.top(u, v) for v in at))
    pw, pd = PURLIN
    hip = R.fr.prof is not None and R.fr.prof.hip
    beams, rows = _hips(R) if hip else ([], [])
    for p, q, z in _purlins(R) + rows:
        if min(p[0], q[0]) - pw >= max(du) or max(p[0], q[0]) + pw <= min(du) or min(p[1], q[1]) - pw >= max(dv) \
                or max(p[1], q[1]) + pw <= min(dv):
            continue
        if _meets(_strip(p, q, pw), quad):
            said("purlin", z - pd / 2, z + pd / 2)
    if hip:
        fr, (d, _sink, _under) = R.fr, R.hip_beam()
        for p, q, _k in beams:
            a, b = ((x * fr.ux + y * fr.uy, x * fr.vx + y * fr.vy) for x, y, _z in (p, q))
            n = math.hypot(b[0] - a[0], b[1] - a[1])
            cut = W._clip(_strip(a, b, HIP_WIDE), 1.0, 0.0, min(du), max(du))
            cut = W._clip(cut, 0.0, 1.0, min(dv), max(dv)) if len(cut) > 2 else cut
            if len(cut) < 3 or not _meets(_strip(a, b, HIP_WIDE), quad):
                continue
            zs = [p[2] + (q[2] - p[2]) * ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / n / n
                  for x, y in cut]
            said("member", min(zs) - d / 2, max(zs) + d / 2)
    return out


def _strip(p: tuple, q: tuple, w: float) -> list:
    n = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    s, t = -(q[1] - p[1]) / n * w / 2, (q[0] - p[0]) / n * w / 2
    return [(p[0] + s, p[1] + t), (p[0] - s, p[1] - t), (q[0] - s, q[1] - t), (q[0] + s, q[1] + t)]


def _words(R: _Room) -> str:
    return "trusses" if R.kind in TRUSSES else "rafters" if R.kind == "rafters" else "roof beams"


def _door_problems(ws, T, rooms: list) -> list:
    """Per door and room: the steel hanging in the way through (with the free height left), else what it meets when it
    opens."""
    out = []
    by = {R.r.id: R for R in rooms}
    for o, spec, boxes in doors(T) if by else ():
        for sh in T.rooms_at(o.wall):
            R = by.get(sh.r.id)
            if R is None:
                continue
            fr, level = R.fr, T.room_level.get(sh.r.id, 0.0)
            free, opens, what = None, None, set()
            for kind, quad, z0, z1 in boxes:
                uv = [(x * fr.ux + y * fr.uy, x * fr.vx + y * fr.vy) for x, y in quad]
                uv = uv if W._area(uv) > 0 else uv[::-1]
                got = _lowest_in(R, uv, z0 - level, z1 - level)
                if not got:
                    continue
                if kind == "way":
                    low = min(got.values())
                    if free is None or low - (z0 - level) < free:
                        free = max(low - (z0 - level), 0.0)
                    what = set(got)
                elif opens is None:
                    opens = kind
                    what = what or set(got)
            if free is None and opens is None:
                continue
            steel = _words(R) if "member" in what else "purlins"
            of = f"\"{W._q(R.r.name)}\"" if R.r.name else "its room"
            door = f"the {W._opening_words(ws, o)} in {W._wall_words(ws, T.walls[o.wall])}"
            fix = "Make the door lower or the room higher, or move the door"
            fix += ", or take rafters." if R.kind in TRUSSES and steel != "purlins" else "."
            if free is not None:
                high = max(z1 - z0 for kind, _q, z0, z1 in boxes if kind == "way")
                out.append(W.Problem("steel_door", f"The {steel} of {of} hang in front of {door}: {{free}} of its "
                                                   f"{{height}} stays free. {fix}", ("opening", o.id),
                                     {"free": (_down(free), "distance"), "height": (high, "distance")}, stops=False))
            else:
                how = {"roll": "it rolls up", "track": "it lies under the roof when open,", "leaf": "its leaf swings",
                       "gate": "the gate slides"}[opens]
                out.append(W.Problem("steel_door_open", f"{W._cap(door)} and the {steel} of {of} meet when the door "
                                                        f"opens: {how} where they are. {fix}", ("opening", o.id),
                                     stops=False))
    return out


def _down(x: float) -> float:
    return math.floor(x * 100.0 + 1e-6) / 100.0


# ----------------------------------------------------------------------------------------------------------------------
# what workshop.py asks (the hook: plan, changes, check, ceiling)
# ----------------------------------------------------------------------------------------------------------------------

def plan(T, detail: str) -> dict:
    if detail != "full":
        return {}
    return {f"steel {R.r.id}": (lambda R=R: _build(T, R)) for R in _rooms(T)}


def changes(T, rooms: set, **_items) -> set:
    return {f"steel {rid}" for rid in rooms}


def check(ws, T) -> list:
    out = []
    rooms = _rooms(T)
    for R in rooms:
        name = f"\"{W._q(R.r.name)}\"" if R.r.name else "A room"
        if R.kind in TRUSSES or R.kind in ("cellular", "timber", "concrete"):
            low = min(R.ceiling(v) for v in [R.v0, R.v1] + R.fr.breaks + R.sags(R.v0, R.v1) if R.v0 <= v <= R.v1)
            what, other = ("trusses", "rafters") if R.kind in TRUSSES else ("roof beams", "less deep ones")
            if low < LOW:
                out.append(W.Problem("steel_low", f"{name}: its {what} come down to {{low}} – under 2.50 m nobody "
                                                  f"walks under them. Make the room higher or take {other}.",
                                     ("room", R.r.id), {"low": (low, "distance")}))
    return out + _door_problems(ws, T, rooms)


def seat(T, sh, wide: float):
    """(x, y) -> the height a column ``wide`` across the room reaches under the room's roof beams (task 0820a)."""
    R = _room(T, sh)
    fr = sh.frame

    def low(x, y):
        u, v = x * fr.ux + y * fr.uy, x * fr.vx + y * fr.vy
        return max(R.low(u, min(max(v + k * wide / 2, R.v0), R.v1)) for k in (-1.0, 0.0, 1.0))
    return low


def ceiling_at(T, sh, v: float, u: float | None = None) -> float | None:
    """The lowest steel under the roof at v across room ``sh``, or None when the room has no steel."""
    if sh.r.roof == "open" or getattr(sh.r, "steel", "none") not in W.STEELS[1:]:
        return None
    return _room(T, sh).ceiling(v, u)


def ceiling(ws, rid: str, x: float, y: float) -> float:
    """The lowest thing over (x, y) in room ``rid``: its steel, else its roof's underside (0623's runway, lamps)."""
    T = W._Topo(ws)
    sh = T.shape_of[rid]
    v, u = x * sh.frame.vx + y * sh.frame.vy, x * sh.frame.ux + y * sh.frame.uy
    c = ceiling_at(T, sh, v, u)
    return sh.frame.under_uv(u, v) if c is None else c


def lowest(ws, rid: str, v0: float, v1: float) -> float:
    """The lowest thing under room ``rid``'s roof over the band v0 … v1 across it (v as ``RoomFrame`` / the room's
    frame give it): its steel, else the roof's underside – at both ends and at every break of the roof between them
    (a ridge, a saw-tooth's valley). An open room (a yard): its eaves."""
    T = W._Topo(ws)
    sh = T.shape_of[rid]
    fr = sh.frame
    lo, hi = min(v0, v1), max(v0, v1)
    vs = [lo, hi] + [b for b in fr.breaks if lo < b < hi]
    if sh.r.roof == "open":
        return sh.r.eaves
    if getattr(sh.r, "steel", "none") in W.STEELS[1:]:
        R = _room(T, sh)
        return min(R.ceiling(v) for v in vs + R.sags(lo, hi))
    u = min(fr.umin + W._wall_gap(T, sh), (fr.umin + fr.umax) / 2)            # a hipped roof: at the room's ends
    return min(fr.under_uv(u, v) for v in vs)


def default_steel(ws, rid: str) -> str:
    """The roof steel a NEW room starts with (Q2): rafters under every sloped roof, trusses under
    a flat roof wider than 15 m, else none. Never applied to a workshop that exists (its look stays as it is)."""
    room = ws.room(rid)
    if room.roof in W.PITCH_RANGE:
        return "rafters"
    if room.roof == "flat":
        T = W._Topo(ws)
        sh = T.shape_of.get(rid)
        if sh is not None and sh.frame.vmax - sh.frame.vmin > TRUSS_FROM:
            return "trusses"
    return "none"
