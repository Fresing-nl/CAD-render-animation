"""The roof steel of a workshop's rooms (task 0624a; designed in prep P0624, ``tasks/0624_prep/DESIGN.md`` §3–4).

Pure Python, no Blender. A room's ``steel`` setting (``workshop.STEELS``):

* ``"none"`` – as before (a project never changes its look by itself: a missing key is "none");
* ``"rafters"`` – a portal frame's rafter on each frame line, an I section following the roof's underside, and
  purlins along the room between them;
* ``"trusses"`` – a lattice truss on each frame line: the top chord under the roof, a level bottom chord, posts and
  diagonals (Pratt), and the purlins.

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
TRUSS_FROM = 15.0              # a NEW flat-roofed room wider than this starts with trusses (Q2)


def rafter_depth(span: float) -> float:
    """A portal rafter's depth for a span (about span / 45, 0.24 … 0.90 m: IPE 240 … IPE 750)."""
    return min(max(span / 45.0, 0.24), 0.90)


def truss_depth(span: float, roof: str) -> float:
    """How deep a truss is at its ends (under a flat roof: all along) – about span / 12, 0.6 … 3.0 m; under a sloped
    or saw-tooth roof the slope adds to it in the middle."""
    d = span / 12.0 if roof in ("flat", "mono") else span / 24.0
    return min(max(d, 0.6), 3.0)


class _Room:
    """One room's frame lines and depths, worked out once."""

    def __init__(self, T, sh):
        self.sh, self.fr, self.r = sh, sh.frame, sh.r
        fr, r = self.fr, self.r
        gap = W._wall_gap(T, sh)
        self.v0, self.v1 = fr.vmin + gap, fr.vmax - gap
        self.u0, self.u1 = fr.umin + gap, fr.umax - gap
        self.span = max(self.v1 - self.v0, 0.0)
        cols = W._column_points(T, sh)
        us = sorted({round(x * fr.ux + y * fr.uy, 4) for x, y, _z in cols})
        if len(us) < 2:
            bay = r.column_bay or W.sizes(r.eaves).bay
            us = W._spread(self.u0 + 0.2, self.u1 - 0.2, bay, 400)
        self.frames = us
        self.kind = r.steel if r.steel in W.STEELS else "none"
        if self.kind == "rafters":
            self.depth = rafter_depth(self.span)
            self.bottom = None
        elif self.kind == "trusses":
            self.depth = truss_depth(self.span, r.roof)
            low = min(fr.under(v) for v in [self.v0, self.v1] + [b for b in fr.breaks if self.v0 < b < self.v1])
            self.bottom = low - self.depth           # the bottom chord: level
        else:
            self.depth, self.bottom = 0.0, None

    def ceiling(self, v: float) -> float:
        """The lowest steel under the roof at v across the room (the roof's underside when there is none)."""
        top = self.fr.under(v) - (PURLIN[1] if self.kind != "none" else 0.0)
        if self.kind == "rafters":
            return top - self.depth
        if self.kind == "trusses":
            return min(top, self.bottom)
        return top

    def at(self, u: float, v: float, z: float = 0.0) -> tuple:
        fr = self.fr
        return (u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy, z)


def _rooms(T) -> list:
    return [_Room(T, sh) for sh in T.shapes if sh.r.roof != "open" and getattr(sh.r, "steel", "none") in
            ("rafters", "trusses")]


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


def _sheared(part: W.Part, R: _Room, u: float, a: float, b: float, za: float, zb: float, w: float, d: float) -> None:
    """A member on the frame line u from a to b across the room, ``w`` wide and ``d`` deep, its top at za (at a) and
    zb (at b) – a sloped box whose ends are cut upright (its section sheared, not square to the slope), so two members
    meeting at a break share one upright end and no corner pokes up into the roof."""
    k = w / 2
    ring = ((-k, 0.0), (k, 0.0), (k, d), (-k, d))          # across the frame line, down from the top
    A = [R.at(u + s, a, za - t) for s, t in ring]
    B = [R.at(u + s, b, zb - t) for s, t in ring]
    centre = tuple((sum(p[i] for p in A) + sum(p[i] for p in B)) / 8 for i in range(3))
    for i in range(4):                                      # the four long sides
        j = (i + 1) % 4
        part.auto(_outward([A[i], B[i], B[j], A[j]], centre), "steel")
    part.auto(_outward(A, centre), "steel")                 # the two upright ends
    part.auto(_outward(B, centre), "steel")


def _build(T, R: _Room) -> W.Part:
    part = W.Part(f"steel {R.r.id}", "frame")
    fr = R.fr
    up = (0.0, 0.0, 1.0)
    pw, pd = PURLIN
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
    # purlins along the room, under the roof, at most PURLIN_STEP apart up each slope; none over glazing
    vs = _vs(R)
    rise = (fr.tw - fr.gw) if fr.kind == "sawtooth" else None
    for a, b in zip(vs[:-1], vs[1:]):
        if rise is not None:
            _t, s = fr.tooth((a + b) / 2)
            if s > rise:                                 # the glazed face: no purlins
                continue
        L = math.hypot(b - a, under(b) - under(a))
        n = max(1, int(math.ceil(L / PURLIN_STEP)))
        for i in range(n + 1):
            v = a + (b - a) * i / n
            v = min(max(v, a + pw), b - pw)               # off the break: the purlin sits on one slope
            z = min(fr.under(v - pw / 2), fr.under(v + pw / 2)) - pd / 2
            part.beam(R.at(R.u0, v, z), R.at(R.u1, v, z), pw, pd, "steel", up)
    return part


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
    for R in _rooms(T):
        name = f"\"{W._q(R.r.name)}\"" if R.r.name else "A room"
        if R.kind == "trusses" and R.bottom is not None and R.bottom < 2.5:
            out.append(W.Problem("steel_low", f"{name}: its trusses come down to {{low}} – under 2.50 m nobody walks "
                                              f"under them. Make the room higher or take rafters.", ("room", R.r.id),
                                 {"low": (R.bottom, "distance")}))
    return out


def ceiling_at(T, sh, v: float) -> float | None:
    """The lowest steel under the roof at v across room ``sh``, or None when the room has no steel."""
    if sh.r.roof == "open" or getattr(sh.r, "steel", "none") not in ("rafters", "trusses"):
        return None
    return _Room(T, sh).ceiling(v)


def ceiling(ws, rid: str, x: float, y: float) -> float:
    """The lowest thing over (x, y) in room ``rid``: its steel, else its roof's underside (0623's runway, lamps)."""
    T = W._Topo(ws)
    sh = T.shape_of[rid]
    v = x * sh.frame.vx + y * sh.frame.vy
    c = ceiling_at(T, sh, v)
    return sh.frame.under(v) if c is None else c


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
    if getattr(sh.r, "steel", "none") in ("rafters", "trusses"):
        R = _Room(T, sh)
        return min(R.ceiling(v) for v in vs)
    return min(fr.under(v) for v in vs)


def default_steel(ws, rid: str) -> str:
    """The roof steel a NEW room starts with (Q2): rafters under a pitched, mono-pitch or saw-tooth roof, trusses under
    a flat roof wider than 15 m, else none. Never applied to a workshop that exists (its look stays as it is)."""
    room = ws.room(rid)
    if room.roof in ("pitched", "mono", "sawtooth"):
        return "rafters"
    if room.roof == "flat":
        T = W._Topo(ws)
        sh = T.shape_of.get(rid)
        if sh is not None and sh.frame.vmax - sh.frame.vmin > TRUSS_FROM:
            return "trusses"
    return "none"
