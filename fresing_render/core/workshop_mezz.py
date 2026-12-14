"""Mezzanines and their stairs (task 0624, prep P0624 – PROTOTYPE on ``prep/0624-mezzanine-roofs``).

Pure Python, no Blender. A mezzanine is a plain dict in ``Workshop.mezzanines`` (``to_data`` keeps it as it is):

    {"id": "m1", "x": 20.0, "y": 18.0,        its middle on the floor
     "length": 14.0, "depth": 5.0,            along its own u, across it (v)
     "turn": null,                             degrees from +x; null = along the room's long side (its ridge)
     "deck": 3.2,                              the deck's top above the floor
     "stairs": [{"edge": "front", "at": 0.0, "width": 1.0, "run": "out"}],
     "rails": "free",                          "free" = on every edge not against a wall, "all", "none"
     "deck_material": "", "steel_material": ""}

Edges in the mezzanine's own frame: ``front`` (−v), ``back`` (+v), ``left`` (−u), ``right`` (+u). A stair's ``at`` is
its middle along the edge, metres from the edge's middle; ``run``: ``out`` (away from the deck), ``left`` / ``right``
(along the edge, beside the deck – the stair arrives on a landing in front of the edge).

Real sizes (study 0571 §2.5, EN ISO 14122-3 as usually quoted – **check at the source in the build task**): risers
≤ 0.19 m (study: ≤ 0.20), 2 × riser + going ≈ 0.63 m, going ≥ 0.25 m, a flight rises at most 3 m (then a landing),
guard rail 1.1 m with a knee rail and a 0.15 m toe board, stair handrail 0.9 m over the nosings.
"""

from __future__ import annotations

import math

from . import workshop as W

EDGES = ("front", "right", "back", "left")
RUNS = ("out", "left", "right")
RAILS = ("free", "all", "none")
RISE_MAX = 0.19
STEP_RULE = 0.63               # 2 x riser + going
GOING = (0.25, 0.32)
FLIGHT = 3.0                   # a flight rises at most this much
LANDING = 1.0                  # a landing's length (at least the stair's width)
DECK = 0.05                    # deck plate
POST = 0.15                    # SHS columns
COLUMN_MAX = 4.5               # columns at most this far apart along an edge
JOIST_STEP = 1.2
RAIL = (1.1, 0.5, 0.15)        # guard rail height, knee rail height, toe board height
HAND = 0.9                     # stair handrail over the nosings
HEAD = 2.1                     # head room over the deck and under it
WALL_NEAR = 0.35               # an edge this close to a wall's face stands against it (no rail)
DECK_RANGE = (1.8, 12.0)
SIZE_RANGE = (1.0, 120.0)


class Mezz:
    """One mezzanine read from its dict (wrong values become safe ones, ``bad`` names them)."""

    def __init__(self, d: dict):
        self.d, self.bad = d, []
        self.id = d.get("id") if isinstance(d.get("id"), str) else ""

        def num(k, dflt, lo=-W.LIMIT, hi=W.LIMIT, opt=False):
            v = d.get(k, dflt)
            if opt and v is None:
                return None
            if not W._is_num(v):
                self.bad.append(k)
                return dflt
            return min(max(float(v), lo), hi)
        self.x, self.y = num("x", 0.0), num("y", 0.0)
        self.length, self.depth = num("length", 6.0, *SIZE_RANGE), num("depth", 4.0, *SIZE_RANGE)
        self.turn = num("turn", None, opt=True)
        self.deck = num("deck", 3.0, *DECK_RANGE)
        self.rails = d.get("rails", "free") if d.get("rails", "free") in RAILS else "free"
        self.deck_material = d.get("deck_material", "") if isinstance(d.get("deck_material", ""), str) else ""
        self.steel_material = d.get("steel_material", "") if isinstance(d.get("steel_material", ""), str) else ""
        self.stairs = []
        for st in d.get("stairs", []) if isinstance(d.get("stairs", []), list) else []:
            if not isinstance(st, dict) or st.get("edge") not in EDGES:
                self.bad.append("stairs")
                continue
            self.stairs.append({"edge": st["edge"], "at": float(st.get("at", 0.0)) if W._is_num(st.get("at", 0.0))
                                else 0.0, "width": min(max(float(st.get("width", 1.0)), 0.6), 3.0)
                                if W._is_num(st.get("width", 1.0)) else 1.0,
                                "run": st.get("run", "out") if st.get("run", "out") in RUNS else "out"})


class _Placed:
    """A mezzanine in its room: its frame, corners, which edges stand against a wall."""

    def __init__(self, T, m: Mezz):
        self.m = m
        self.sh = _room_of(T, m.x, m.y)
        if m.turn is not None:
            a = math.radians(m.turn)
            ux, uy = math.cos(a), math.sin(a)
        elif self.sh is not None:
            ux, uy = self.sh.frame.ux, self.sh.frame.uy
        else:
            ux, uy = 1.0, 0.0
        self.u, self.v = (ux, uy), (-uy, ux)
        self.hl, self.hd = m.length / 2, m.depth / 2
        self.gap = W._wall_gap(T, self.sh) if self.sh is not None else 0.15
        self.against = {e: self._against(e) for e in EDGES}

    def p(self, a: float, b: float, z: float = 0.0) -> tuple:
        """The point a along u and b along v from the middle (z up)."""
        (ux, uy), (vx, vy) = self.u, self.v
        return (self.m.x + ux * a + vx * b, self.m.y + uy * a + vy * b, z)

    def edge(self, e: str) -> tuple:
        """The edge's two ends (a, b in the frame, counter-clockwise round the deck) and its outward normal."""
        hl, hd = self.hl, self.hd
        return {"front": ((-hl, -hd), (hl, -hd), (0.0, -1.0)), "right": ((hl, -hd), (hl, hd), (1.0, 0.0)),
                "back": ((hl, hd), (-hl, hd), (0.0, 1.0)), "left": ((-hl, hd), (-hl, -hd), (-1.0, 0.0))}[e]

    def corners(self) -> list:
        return [self.p(a, b)[:2] for a, b in ((-self.hl, -self.hd), (self.hl, -self.hd), (self.hl, self.hd),
                                              (-self.hl, self.hd))]

    def _against(self, e: str) -> bool:
        if self.sh is None:
            return False
        (a0, b0), (a1, b1), _n = self.edge(e)
        poly, n = self.sh.poly, len(self.sh.poly)
        for k in (0.1, 0.5, 0.9):
            x, y, _z = self.p(a0 + (a1 - a0) * k, b0 + (b1 - b0) * k)
            if min(W._seg_dist(x, y, *poly[i], *poly[(i + 1) % n]) for i in range(n)) > self.gap + WALL_NEAR:
                return False
        return True


def _room_of(T, x: float, y: float):
    """The innermost room whose floor holds (x, y), or None."""
    hit = [sh for sh in T.shapes if W._point_in(sh.poly, x, y)]
    return min(hit, key=lambda sh: sh.area) if hit else None


def beam_depth(m: Mezz) -> float:
    span = max(min(m.length, COLUMN_MAX), min(m.depth, COLUMN_MAX * 1.5))
    return min(max(span / 16.0, 0.20), 0.45)


def column_points(P: _Placed) -> list:
    """Where the deck's columns stand (a, b in its frame): the corners, every ≤ 4.5 m along front and back, and an
    inner row when the deck is deeper than 6 m."""
    m = P.m
    ins = POST / 2 + 0.05
    nu = max(1, int(math.ceil((m.length - 2 * ins) / COLUMN_MAX)))
    nv = max(1, int(math.ceil((m.depth - 2 * ins) / (COLUMN_MAX * 1.5))))
    out = []
    for i in range(nu + 1):
        a = -P.hl + ins + (m.length - 2 * ins) * i / nu
        for k in range(nv + 1):
            out.append((a, -P.hd + ins + (m.depth - 2 * ins) * k / nv))
    return out


def stair_steps(deck: float, width: float) -> dict:
    """A straight stair from the deck to the floor: risers, riser height, going, and the treads from the top as
    (t0, t1, z) – t metres from the deck's edge along the run; a landing where one flight would rise over 3 m."""
    n = max(2, int(math.ceil(deck / RISE_MAX - 1e-9)))
    h = deck / n
    g = min(max(STEP_RULE - 2 * h, GOING[0]), GOING[1])
    flights = max(1, int(math.ceil(deck / FLIGHT - 1e-9)))
    land_after = {int(round(n * f / flights)) for f in range(1, flights)}     # risers from the top before a landing
    treads, t, z = [], 0.0, deck
    for j in range(1, n):
        z = deck - j * h
        L = max(LANDING, width) if j in land_after else g
        treads.append((t, t + L, z))
        t += L
    return {"risers": n, "rise": h, "going": g, "run": t, "treads": treads, "angle": math.degrees(math.atan2(h, g))}


def _stair_frame(P: _Placed, st: dict) -> tuple:
    """Where a stair starts (its top middle, on the floor plan), the direction it runs down, the direction across it,
    and the landing in front of the edge for a stair along the edge (or None)."""
    (a0, b0), (a1, b1), (na, nb) = P.edge(st["edge"])
    ma, mb = (a0 + a1) / 2, (b0 + b1) / 2
    ea, eb = (a1 - a0), (b1 - b0)
    L = math.hypot(ea, eb)
    ea, eb = ea / L, eb / L
    ca, cb = ma + ea * st["at"], mb + eb * st["at"]
    w = st["width"]
    if st["run"] == "out":
        return (ca, cb), (na, nb), (ea, eb), None
    sgn = 1.0 if st["run"] == "right" else -1.0
    land = (ca + na * w / 2, cb + nb * w / 2)          # the landing's middle, in front of the edge
    top = (land[0] + ea * sgn * w / 2, land[1] + eb * sgn * w / 2)
    return top, (ea * sgn, eb * sgn), (na, nb), land


def stair_outline(P: _Placed, st: dict) -> list:
    """The stair's footprint (and its landing) as floor points – for the checks and the drawing tool."""
    w = st["width"]
    s = stair_steps(P.m.deck, w)
    (ta, tb), (ra, rb), (sa, sb), land = _stair_frame(P, st)
    pts = []
    for t in (0.0, s["run"]):
        for k in (-0.5, 0.5):
            pts.append(P.p(ta + ra * t + sa * w * k, tb + rb * t + sb * w * k)[:2])
    if land is not None:
        for k1 in (-0.5, 0.5):
            for k2 in (-0.5, 0.5):
                pts.append(P.p(land[0] + sa * w * k1 + ra * w * k2, land[1] + sb * w * k1 + rb * w * k2)[:2])
    return pts


def _rail_run(part: W.Part, P: _Placed, pts: list, z0: float, z1: float, m: str = "") -> None:
    """A guard rail along level floor-frame points (a, b) at deck z0 … up to z1: posts, top and knee rail, toe."""
    hr, kr, toe = RAIL
    for (a0, b0), (a1, b1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(a1 - a0, b1 - b0)
        if L < 0.05:
            continue
        n = max(1, int(math.ceil(L / 1.5)))
        for i in range(n + 1):
            k = i / n
            p = P.p(a0 + (a1 - a0) * k, b0 + (b1 - b0) * k, z0)
            part.beam(p, (p[0], p[1], z0 + hr), 0.05, 0.05, "handrail", (1.0, 0.0, 0.0), m)
        for zz, wd, ht in ((z0 + hr - 0.02, 0.045, 0.045), (z0 + kr, 0.035, 0.035)):
            part.beam(P.p(a0, b0, zz), P.p(a1, b1, zz), wd, ht, "handrail", (0.0, 0.0, 1.0), m)
        part.beam(P.p(a0, b0, z0 + toe / 2), P.p(a1, b1, z0 + toe / 2), 0.01, toe, "handrail", (0.0, 0.0, 1.0), m)
    del z1


def _build(T, P: _Placed, full: bool) -> W.Part:
    m = P.m
    part = W.Part(f"mezzanine {m.id}", "frame")
    sm, dm = m.steel_material, m.deck_material
    bd = beam_depth(m)
    top, under = m.deck, m.deck - DECK
    corners = [P.p(a, b)[:2] for a, b in ((-P.hl, -P.hd), (P.hl, -P.hd), (P.hl, P.hd), (-P.hl, P.hd))]
    part.flat(corners, top, "deck", dm, True, corners[0], P.u)
    part.flat(corners, under, "deck_under", dm, False, corners[0], P.u)
    for i in range(4):                                  # the deck's edge plate
        a, b = corners[i], corners[(i + 1) % 4]
        part.wallrect(a, b, under - bd, top, 0.0, math.hypot(b[0] - a[0], b[1] - a[1]), "steel", sm)
    if full:                                            # joists across, between the edge beams
        n = max(1, int(math.ceil(m.length / JOIST_STEP)))
        for i in range(1, n):
            a = -P.hl + m.length * i / n
            part.beam(P.p(a, -P.hd + 0.05, under - bd * 0.35), P.p(a, P.hd - 0.05, under - bd * 0.35), 0.08,
                      bd * 0.7, "steel", (0.0, 0.0, 1.0), sm)
    for a, b in column_points(P):
        x, y, _z = P.p(a, b)
        part.box((x, y), P.u, POST, POST, 0.0, under - bd, "steel", sm, bottom=None)
    # stairs
    gaps = {e: [] for e in EDGES}
    for st in m.stairs:
        w = st["width"]
        s = stair_steps(m.deck, w)
        (ta, tb), (ra, rb), (sa, sb), land = _stair_frame(P, st)
        if land is None:
            gaps[st["edge"]].append((st["at"] - w / 2, st["at"] + w / 2))
        else:
            gaps[st["edge"]].append((st["at"] - w, st["at"] + w))
            la, lb = land
            pts = [P.p(la + sa * w * k1 + ra * w * k2, lb + sb * w * k1 + rb * w * k2)[:2]
                   for k1, k2 in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
            if W._area(pts) < 0:
                pts = pts[::-1]
            part.prism(pts, top - 0.04, top, "tread", "tread", "tread")
            x, y, _z = P.p(la + ra * w * 0.4, lb + rb * w * 0.4)
            part.box((x, y), P.u, 0.1, 0.1, 0.0, top - 0.04, "steel", sm, bottom=None)
        for t0, t1, z in s["treads"]:
            c = P.p(ta + ra * (t0 + t1) / 2, tb + rb * (t0 + t1) / 2)
            d = P.p(ta + ra, tb + rb)
            dx, dy = d[0] - P.p(ta, tb)[0], d[1] - P.p(ta, tb)[1]
            part.box((c[0], c[1]), (dx, dy), t1 - t0, w - 0.02, z - 0.04, z, "tread")
        for k in (-0.5, 0.5):                           # stringers and handrails, a straight line per side
            p0 = P.p(ta + sa * w * k, tb + sb * w * k, top - 0.1)
            p1 = P.p(ta + ra * s["run"] + sa * w * k, tb + rb * s["run"] + sb * w * k, 0.12)
            part.beam(p0, p1, 0.012, 0.22, "steel", (0.0, 0.0, 1.0), sm)
            if full:
                h0 = (p0[0], p0[1], top + HAND)
                h1 = (p1[0], p1[1], s["rise"] + HAND)
                part.beam(h0, h1, 0.045, 0.045, "handrail", (0.0, 0.0, 1.0))
                for q, zq in ((p0, top), (p1, s["rise"])):
                    part.beam((q[0], q[1], zq), (q[0], q[1], zq + HAND), 0.045, 0.045, "handrail", (1.0, 0.0, 0.0))
    if full and m.rails != "none":
        for e in EDGES:
            if m.rails == "free" and P.against[e]:
                continue
            (a0, b0), (a1, b1), _n = P.edge(e)
            L = math.hypot(a1 - a0, b1 - b0)
            spans, s0 = [], 0.0                          # along the edge from its start, less the stairs' gaps
            for g0, g1 in sorted((g0 + L / 2, g1 + L / 2) for g0, g1 in gaps[e]):
                if g0 > s0 + 0.05:
                    spans.append((s0, g0))
                s0 = max(s0, g1)
            if L - s0 > 0.05:
                spans.append((s0, L))
            for c0, c1 in spans:
                pts = [(a0 + (a1 - a0) * c0 / L, b0 + (b1 - b0) * c0 / L), (a0 + (a1 - a0) * c1 / L,
                                                                             b0 + (b1 - b0) * c1 / L)]
                _rail_run(part, P, pts, top, top + RAIL[0])
    return part


def _read(ws) -> list:
    out = []
    for d in ws.mezzanines if isinstance(ws.mezzanines, list) else []:
        if isinstance(d, dict) and isinstance(d.get("id"), str):
            out.append(Mezz(d))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# what workshop.py asks
# ----------------------------------------------------------------------------------------------------------------------

def plan(T, detail: str) -> dict:
    full = detail == "full"
    out = {}
    for m in _read(T.ws):
        P = _Placed(T, m)
        out[f"mezzanine {m.id}"] = lambda P=P: _build(T, P, full)
    return out


def changes(T, rooms: set, mezzanine=None, **_items) -> set:
    out = set()
    for m in _read(T.ws):
        if m.id == mezzanine:
            out.add(f"mezzanine {m.id}")
            continue
        sh = _room_of(T, m.x, m.y)
        if sh is not None and sh.r.id in rooms:
            out.add(f"mezzanine {m.id}")
    return out


def check(ws, T) -> list:
    out = []
    for m in _read(ws):
        P = _Placed(T, m)
        where = ("mezzanine", m.id)
        name = f"The mezzanine {m.id}"
        for k in m.bad:
            out.append(W.Problem("number", f"{name}: {k} is not what it should be – a safe value is used.", where))
        if P.sh is None:
            out.append(W.Problem("mezz_room", f"{name} stands outside the rooms. Move it into a room.", where))
            continue
        sh, fr = P.sh, P.sh.frame
        inner = [(x, y) for x, y in P.corners()]
        n = len(sh.poly)
        for x, y in inner:
            if not W._point_in(sh.poly, x, y) or \
                    min(W._seg_dist(x, y, *sh.poly[i], *sh.poly[(i + 1) % n]) for i in range(n)) < P.gap - 0.01:
                out.append(W.Problem("mezz_wall", f"{name} reaches into a wall of its room. Make it smaller or "
                                                  f"move it.", where))
                break
        lows = []
        for x, y in inner + [(m.x, m.y)]:
            v = x * fr.vx + y * fr.vy
            c = W._ceiling(T, sh, v)
            lows.append(min(fr.under(v), c) if c is not None else fr.under(v))
        low = min(lows)
        if sh.r.roof != "open" and m.deck + HEAD > low + 1e-6:
            out.append(W.Problem("mezz_head", f"{name}: only {{room}} is left between its deck and the roof – "
                                              f"{{head}} is needed to stand. Make the deck lower or the room higher.",
                                 where, {"room": (max(low - m.deck, 0.0), "distance"), "head": (HEAD, "distance")}))
        if m.deck - DECK - beam_depth(m) < HEAD + 0.1:
            out.append(W.Problem("mezz_under", f"{name}: under its beams there is only {{room}} – people walk "
                                               f"under a mezzanine: raise the deck.", where,
                                 {"room": (m.deck - DECK - beam_depth(m), "distance")}))
        for st in m.stairs:
            pts = stair_outline(P, st)
            if any(not W._point_in(sh.poly, x, y) or
                   min(W._seg_dist(x, y, *sh.poly[i], *sh.poly[(i + 1) % n]) for i in range(n)) < P.gap - 0.01
                   for x, y in pts):
                out.append(W.Problem("stair_wall", f"{name}: its stair at the {st['edge']} edge runs into a wall. "
                                                   f"Turn it or move it along the edge.", where))
        if not m.stairs:
            out.append(W.Problem("no_stair", f"{name} has no stair.", where, stops=False))
    return out


def along_wall(ws, rid: str, side: str = "back", depth: float = 5.0, deck: float = 3.2, stair: str = "front",
               run: str = "out", mid: str = "m1") -> dict:
    """A mezzanine as long as the room, against its back (or front) wall, with one stair at its free edge near one
    end – what "Add mezzanine" puts down before it is dragged (and what tests and the tour use)."""
    T = W._Topo(ws)
    sh = T.shape_of[rid]
    fr = sh.frame
    gap = W._wall_gap(T, sh)
    u0, u1 = fr.umin + gap, fr.umax - gap
    v = fr.vmax - gap - depth / 2 if side == "back" else fr.vmin + gap + depth / 2
    um = (u0 + u1) / 2
    length = (u1 - u0) * 0.6
    x, y = um * fr.ux + v * fr.vx, um * fr.uy + v * fr.vy
    edge = stair if side == "back" else ("back" if stair == "front" else stair)
    return {"id": mid, "x": x, "y": y, "length": length, "depth": depth, "turn": None, "deck": deck,
            "stairs": [{"edge": edge, "at": -length / 2 + 1.5, "width": 1.0, "run": run}], "rails": "free",
            "deck_material": "", "steel_material": ""}
