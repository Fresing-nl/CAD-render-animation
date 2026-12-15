"""Mezzanines and their stairs (task 0624a; designed in prep P0624, ``tasks/0624_prep/DESIGN.md`` §3–4).

Pure Python, no Blender. A mezzanine is a plain dict in ``Workshop.mezzanines`` (``to_data`` keeps it as it is, with
any key it does not know):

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

**The sizes** follow EN ISO 14122-2 / -3 (Safety of machinery – permanent means of access: working platforms and
walkways; stairs and guard-rails). The standards' text is sold; these numbers were checked on 14 Dec 2026 against free
summaries that quote it – G.T. Engineering's "EN ISO 14122-3: stairs" (gt-engineering.it), Cedanismani's "EN ISO
14122-3 stairs and guard-rails" and item24's guide "Stairways and platforms" – not against the sold text itself:

* a step: 600 mm ≤ going + 2 × riser ≤ 660 mm, going 210 … 310 mm (14122-3); here 2 × riser + going = 630 mm with a
  riser of at most 190 mm (a choice inside the rule: ~37°);
* a stair's clear width at least 800 mm (14122-3:2016; 600 mm in the 2001 edition);
* one flight up to 4 m; above that flights of at most 3 m with a landing between (14122-3); a landing at least as long
  as the stair is wide and at least 800 mm;
* a stair's handrail 900 … 1000 mm over the pitch line (14122-3): 900 mm here;
* a guard-rail on a platform at least 1100 mm high, a knee rail, at most 500 mm clear between the handrail and the knee
  rail and between the knee rail and the toe plate, a toe plate at least 100 mm high (14122-3): 1100 / 550 / 150 mm
  here (clear gaps 490 and 380 mm with the rails' sections); posts at most 1.5 m apart (a maker's catalogue, not the
  standard);
* head room over a platform or walkway at least 2100 mm (14122-2, from a summary); over a stair 2300 mm (14122-3:2001).

The owner's answers (14 Dec 2026): straight stairs with an in-line landing now, a quarter turn later (Q6); the deck and
treads galvanised chequer plate (Q3); handrails safety yellow RAL 1023 (Q7); an office under the mezzanine later (Q4).
"""

from __future__ import annotations

import math

from . import workshop as W

EDGES = ("front", "right", "back", "left")
RUNS = ("out", "left", "right")
RAILS = ("free", "all", "none")
RISE_MAX = 0.19                # a riser at most (a choice inside the step rule: ~37°)
STEP_RULE = 0.63               # 2 x riser + going (EN ISO 14122-3: 0.60 … 0.66)
STEP_RANGE = (0.60, 0.66)
GOING = (0.21, 0.31)           # EN ISO 14122-3
ONE_FLIGHT = 4.0               # one flight up to this rise …
FLIGHT = 3.0                   # … above it flights of at most this much, a landing between
LANDING = 0.8                  # a landing's length: at least the stair's width and at least this
STAIR_WIDTH = (0.8, 3.0)       # a stair's clear width (EN ISO 14122-3:2016: at least 800 mm)
DECK = 0.05                    # deck plate
POST = 0.15                    # SHS columns
COLUMN_MAX = 4.5               # columns at most this far apart along an edge
JOIST_STEP = 1.2
RAIL = (1.1, 0.55, 0.15)       # guard rail height, knee rail height, toe board height (gaps ≤ 0.5 m clear)
RAIL_GAP = 0.5                 # most clear space between two of them
POST_STEP = 1.5                # guard-rail posts at most this far apart
HAND = 0.9                     # stair handrail over the nosings
HEAD = 2.1                     # head room over the deck and under it (EN ISO 14122-2)
STAIR_HEAD = 2.3               # head room over a stair (EN ISO 14122-3:2001)
CRANE_GAP = 0.5                # kept free between a mezzanine's top and a crane's hook at its highest
WALL_NEAR = 0.35               # an edge this close to a wall's face stands against it (no rail)
DECK_RANGE = (1.8, 12.0)
KEYS = ("x", "y", "length", "depth", "turn", "deck", "stairs", "rails", "deck_material", "steel_material")
STAIR_KEYS = ("edge", "at", "width", "run")
SIZE_RANGE = (1.0, 120.0)


def _choice(v, choices) -> bool:
    return isinstance(v, str) and v in choices


_WORDS = {"x": "its place", "y": "its place", "length": "its length", "depth": "its depth", "turn": "its turn",
          "deck": "its deck height", "rails": "its rails", "stairs": "a stair's settings"}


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
            if not lo <= v <= hi:                       # out of range: a safe value is used, and said
                self.bad.append(k)
            return min(max(float(v), lo), hi)
        self.x, self.y = num("x", 0.0), num("y", 0.0)
        self.length, self.depth = num("length", 6.0, *SIZE_RANGE), num("depth", 4.0, *SIZE_RANGE)
        self.turn = num("turn", None, opt=True)
        self.deck = num("deck", 3.0, *DECK_RANGE)
        self.rails = d.get("rails", "free") if _choice(d.get("rails", "free"), RAILS) else "free"
        if self.rails != d.get("rails", "free"):
            self.bad.append("rails")
        self.deck_material = d.get("deck_material", "") if isinstance(d.get("deck_material", ""), str) else ""
        self.steel_material = d.get("steel_material", "") if isinstance(d.get("steel_material", ""), str) else ""
        self.stairs = []
        if not isinstance(d.get("stairs", []), list):
            self.bad.append("stairs")
        for st in d.get("stairs", []) if isinstance(d.get("stairs", []), list) else []:
            if not isinstance(st, dict) or not _choice(st.get("edge"), EDGES):
                self.bad.append("stairs")
                continue
            at, wd, run = st.get("at", 0.0), st.get("width", 1.0), st.get("run", "out")
            ok = W._is_num(at) and W._is_num(wd) and STAIR_WIDTH[0] <= wd <= STAIR_WIDTH[1] and _choice(run, RUNS)
            if not ok and "stairs" not in self.bad:
                self.bad.append("stairs")
            self.stairs.append({"edge": st["edge"], "at": float(at) if W._is_num(at) else 0.0,
                                "width": min(max(float(wd), STAIR_WIDTH[0]), STAIR_WIDTH[1]) if W._is_num(wd)
                                else 1.0, "run": run if _choice(run, RUNS) else "out"})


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


def _down(x: float) -> float:
    """A room that is too small, rounded DOWN to the centimetre (never "2.30 m – 2.30 m is needed")."""
    return max(math.floor(x * 100.0 + 1e-9) / 100.0, 0.0)


def _ceiling_at(T, sh, x: float, y: float) -> float:
    """The lowest thing over (x, y) in the room ``sh``: its roof steel, else its roof's underside."""
    fr = sh.frame
    v = x * fr.vx + y * fr.vy
    c = W._ceiling(T, sh, v)
    return min(fr.under(v), c) if c is not None else fr.under(v)


def _lowest_over(T, sh, pts: list) -> float:
    """The lowest thing over the floor points ``pts`` and everything between them across the room (a saw-tooth's
    valley, a ridge or a truss between two corners)."""
    fr = sh.frame
    vs = [x * fr.vx + y * fr.vy for x, y in pts]
    lo, hi = min(vs), max(vs)
    vs += [b for b in fr.breaks if lo < b < hi]
    out = []
    for v in vs:
        c = W._ceiling(T, sh, v)
        out.append(min(fr.under(v), c) if c is not None else fr.under(v))
    return min(out)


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
    (t0, t1, z) – t metres from the deck's edge along the run; landings (long treads) when the deck is over 4 m up,
    so no flight rises more than 3 m."""
    n = max(2, int(math.ceil(deck / RISE_MAX - 1e-9)))
    h = deck / n
    g = min(max(STEP_RULE - 2 * h, GOING[0]), GOING[1])
    flights = 1 if deck <= ONE_FLIGHT + 1e-9 else max(2, int(math.ceil(deck / FLIGHT - 1e-9)))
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


def _rail_run(part: W.Part, P: _Placed, pts: list, z0: float, m: str = "") -> None:
    """A guard rail along level floor-frame points (a, b) on a deck at z0: posts, top and knee rail, toe plate."""
    hr, kr, toe = RAIL
    for (a0, b0), (a1, b1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(a1 - a0, b1 - b0)
        if L < 0.05:
            continue
        n = max(1, int(math.ceil(L / POST_STEP)))
        for i in range(n + 1):
            k = i / n
            p = P.p(a0 + (a1 - a0) * k, b0 + (b1 - b0) * k, z0)
            part.beam(p, (p[0], p[1], z0 + hr), 0.05, 0.05, "handrail", (1.0, 0.0, 0.0), m)
        for zz, wd, ht in ((z0 + hr - 0.02, 0.045, 0.045), (z0 + kr, 0.035, 0.035)):
            part.beam(P.p(a0, b0, zz), P.p(a1, b1, zz), wd, ht, "handrail", (0.0, 0.0, 1.0), m)
        part.beam(P.p(a0, b0, z0 + toe / 2), P.p(a1, b1, z0 + toe / 2), 0.01, toe, "handrail", (0.0, 0.0, 1.0), m)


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
            gaps[st["edge"]].append((st["at"] - w / 2, st["at"] + w / 2))     # the landing; the deck's rail beside it
            la, lb = land
            pts = [P.p(la + sa * w * k1 + ra * w * k2, lb + sb * w * k1 + rb * w * k2)[:2]
                   for k1, k2 in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
            if W._area(pts) < 0:
                pts = pts[::-1]
            part.prism(pts, top - 0.04, top, "tread", "tread", "tread")
            x, y, _z = P.p(la + ra * w * 0.4, lb + rb * w * 0.4)
            part.box((x, y), P.u, 0.1, 0.1, 0.0, top - 0.04, "steel", sm, bottom=None)
            if full:                                    # its open end and outer side: a guard rail like the deck's
                _rail_run(part, P, [(la + sa * w * k1 + ra * w * k2, lb + sb * w * k1 + rb * w * k2)
                                    for k1, k2 in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5))], top)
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
                _rail_run(part, P, pts, top)
    return part


def new_id(ws) -> str:
    """The next free mezzanine id: "m1", "m2" …"""
    have = {d.get("id") for d in ws.mezzanines if isinstance(d, dict)} if isinstance(ws.mezzanines, list) else set()
    n = 1
    while f"m{n}" in have:
        n += 1
    return f"m{n}"


def entry(ws, mid: str):
    """The stored dict of mezzanine ``mid`` (the same object, so an edit changes ``ws``), or None."""
    for d in ws.mezzanines if isinstance(ws.mezzanines, list) else []:
        if isinstance(d, dict) and d.get("id") == mid:
            return d
    return None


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
    raw = ws.mezzanines if isinstance(ws.mezzanines, list) else []
    if not isinstance(ws.mezzanines, list):
        out.append(W.Problem("number", "The mezzanines cannot be read: they are not a list.", ("mezzanine", "")))
    ids = [d.get("id") for d in raw if isinstance(d, dict) and isinstance(d.get("id"), str)]
    for d in raw:
        if not isinstance(d, dict) or not isinstance(d.get("id"), str):
            out.append(W.Problem("number", "A mezzanine without a name cannot be read – it is left out.",
                                 ("mezzanine", "")))
    for mid in sorted({i for i in ids if ids.count(i) > 1}):
        out.append(W.Problem("mezz_id", f"Two mezzanines are called \"{W._q(mid)}\" – only one of them is drawn. "
                                        f"Remove one or give it another name.", ("mezzanine", mid)))
    for m in _read(ws):
        P = _Placed(T, m)
        where = ("mezzanine", m.id)
        name = f"The mezzanine \"{W._q(m.id)}\""
        for k in dict.fromkeys(m.bad):
            out.append(W.Problem("number", f"{name}: {_WORDS.get(k, 'a setting')} is not what it should be – a safe "
                                           f"value is used.", where))
        if P.sh is None:
            out.append(W.Problem("mezz_room", f"{name} stands outside the rooms. Move it into a room.", where))
            continue
        sh = P.sh
        inner = [(x, y) for x, y in P.corners()]
        n = len(sh.poly)
        for x, y in inner:
            if not W._point_in(sh.poly, x, y) or \
                    min(W._seg_dist(x, y, *sh.poly[i], *sh.poly[(i + 1) % n]) for i in range(n)) < P.gap - 0.01:
                out.append(W.Problem("mezz_wall", f"{name} reaches into a wall of its room. Make it smaller or "
                                                  f"move it.", where))
                break
        low = _lowest_over(T, sh, inner)
        if sh.r.roof != "open" and m.deck + HEAD > low + 1e-6:
            out.append(W.Problem("mezz_head", f"{name}: only {{room}} is left between its deck and the roof – "
                                              f"{{head}} is needed to stand. Make the deck lower or the room higher.",
                                 where, {"room": (_down(low - m.deck), "distance"), "head": (HEAD, "distance")}))
        if m.deck - DECK - beam_depth(m) < HEAD + 0.1:
            out.append(W.Problem("mezz_under", f"{name}: under its beams there is only {{room}} – people walk "
                                               f"under a mezzanine: raise the deck.", where,
                                 {"room": (m.deck - DECK - beam_depth(m), "distance")}))
        for st in m.stairs:
            (a0, b0), (a1, b1), _n = P.edge(st["edge"])
            half = math.hypot(a1 - a0, b1 - b0) / 2
            if abs(st["at"]) + st["width"] / 2 > half + 0.01:
                out.append(W.Problem("stair_edge", f"{name}: its stair at the {st['edge']} edge stands past the end "
                                                   f"of that edge – it reaches no deck. Move it along the edge.",
                                     where))
            pts = stair_outline(P, st)
            high = pts[:2] + pts[4:]                     # the stair's top end and its landing: at the deck's height
            room = _lowest_over(T, sh, high) - m.deck
            if sh.r.roof != "open" and room < STAIR_HEAD - 1e-6:
                out.append(W.Problem("stair_head", f"{name}: over the top of its stair at the {st['edge']} edge there "
                                                   f"is only {{room}} of head room – a stair needs {{head}}. Make the "
                                                   f"deck lower or move the stair.", where,
                                     {"room": (_down(room), "distance"), "head": (STAIR_HEAD, "distance")}))
            if any(not W._point_in(sh.poly, x, y) or
                   min(W._seg_dist(x, y, *sh.poly[i], *sh.poly[(i + 1) % n]) for i in range(n)) < P.gap - 0.01
                   for x, y in pts):
                out.append(W.Problem("stair_wall", f"{name}: its stair at the {st['edge']} edge runs into a wall. "
                                                   f"Turn it or move it along the edge.", where))
        if not m.stairs:
            out.append(W.Problem("no_stair", f"{name} has no stair.", where, stops=False))
    out += _under_cranes(ws)
    return out


def _overlap(a: list, b: list) -> bool:
    """Do two convex outlines (x, y) overlap (more than touch)? Separating axes."""
    for poly in (a, b):
        n = len(poly)
        for i in range(n):
            (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
            nx, ny = y0 - y1, x1 - x0
            pa = [x * nx + y * ny for x, y in a]
            pb = [x * nx + y * ny for x, y in b]
            if max(pa) <= min(pb) + 1e-9 or max(pb) <= min(pa) + 1e-9:
                return False
    return True


def _under_cranes(ws) -> list:
    """``mezz_runway``: a mezzanine under a crane's sweep whose top (its guard rails) reaches the hook block with the
    hook at its highest (0623's cranes; ``CRANE_GAP`` kept free)."""
    mz = _read(ws)
    if not mz or not (isinstance(getattr(ws, "cranes", None), list) and ws.cranes):
        return []
    from . import workshop_crane as C
    from . import workshop_runway as RW                  # lazy: it imports workshop, which imports us
    try:
        placed = [p for p in RW.plan(ws) if p.made]
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError, RecursionError):
        return []                                        # the cranes' own check says what is wrong with them
    if not placed:
        return []
    T = W._Topo(ws)
    out = []
    for m in mz:
        P = _Placed(T, m)
        top = m.deck + (RAIL[0] if m.rails != "none" else 0.0)
        for p in placed:
            s = C.sizes(C.fitted(p.crane))
            low = s.hook_high - s.hook_under             # the hook's lowest point with the hook at its highest
            if _overlap(P.corners(), list(p.area)) and top > low - CRANE_GAP:
                out.append(W.Problem("mezz_runway", f"The mezzanine {m.id} stands under the sweep of the crane "
                                                    f"{p.id}: its top is at {{top}}, and the crane's hook comes down "
                                                    f"to {{low}} even at its highest. Lower the deck, move the "
                                                    f"mezzanine out from under the crane or raise the crane's rail.",
                                     ("mezzanine", m.id), {"top": (top, "distance"), "low": (low, "distance")}))
    return out


def along_wall(ws, rid: str, side: str = "back", depth: float = 5.0, deck: float | None = None, stair: str = "front",
               run: str = "out", mid: str = "m1") -> dict:
    """A mezzanine along 60 % of the room's length, against its back (or front) wall, with one stair at its free edge
    near one end – what "Add mezzanine" puts down before it is dragged (and what tests and the tour use). ``deck``
    None = 3.2 m, lower where the room's roof or steel leaves less head room over the deck and the stair (never below
    what people need under it)."""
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
    d = {"id": mid, "x": x, "y": y, "length": length, "depth": depth, "turn": None, "deck": 3.2 if deck is None
         else deck, "stairs": [{"edge": edge, "at": -length / 2 + 1.5, "width": 1.0, "run": run}], "rails": "free",
         "deck_material": "", "steel_material": ""}
    if deck is None and sh.r.roof != "open":
        P = _Placed(T, Mezz(d))
        pts = P.corners() + [(x, y)] + [q for st in P.m.stairs for q in stair_outline(P, st)]
        low = _lowest_over(T, sh, pts)
        top = math.floor((low - max(HEAD, STAIR_HEAD)) * 20.0 + 1e-9) / 20.0       # in steps of 5 cm
        d["deck"] = max(min(3.2, top), DECK_RANGE[0])
    return d
