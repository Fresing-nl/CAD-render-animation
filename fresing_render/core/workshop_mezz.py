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

**Task 0820a** adds, each as a key that may be missing (missing = as before):

* a stair's ``kind``: ``"straight"``, ``"quarter"`` (a landing half way, then a quarter turn), ``"spiral"`` (round a
  middle post), ``"ladder"`` (a fixed ladder, with a cage from 3 m up); its ``side``: ``"left"`` / ``"right"`` = which
  way the quarter turn or the spiral goes, seen walking down;
* the mezzanine's ``deck_kind``: ``"plate"``, ``"grating"`` (open bars) or ``"concrete"``; ``rail_kind``: ``"tubes"``,
  ``"glass"`` or ``"mesh"``; ``support``: ``"columns"`` or ``"wall"`` (brackets on the wall behind it, no columns: a
  walkway along a wall, ``walkway`` makes one).

Sizes of these (22 Dec 2026, read as search summaries – the pages themselves were not opened): a spiral stair 1.2 to
2.0 m across as standard with 15 or 16 treads a turn, up to 4 m (Lichtgitter, Meiser); a cage from 3 m of ladder on,
starting 2.2 to 3.0 m up, 650 to 800 mm across, its hoops at most 1.5 m and its uprights at most 300 mm apart, a ladder
at least 400 mm wide (makers' pages on EN ISO 14122-4); bars of a grating 30 x 3 mm, about 34 mm apart (Meiser).
**Not found in a source, so a choice of ours:** the rungs 0.28 m apart, the spiral's post, the concrete deck's 0.16 m,
the mesh of a railing, how deep a walkway on brackets may be (2.5 m).

**Against what else stands there (task 0834e,** ``check``**):** every deck, stair and wall is an upright body with its
heights; what goes through what is said with both names. ``mezz_wall`` / ``stair_wall``: a wall (the room's own, one that
ends in it, or a room standing in it, with its roof); ``mezz_door``: a deck in the room a door takes
(``workshop_doors.taken_in``; a remark); ``mezz_deck`` / ``stair_deck``: another mezzanine's deck, or too little head room
under it.

The owner's answers (14 Dec 2026): straight stairs with an in-line landing now, a quarter turn later (Q6); the deck and
treads galvanised chequer plate (Q3); handrails safety yellow RAL 1023 (Q7); an office under the mezzanine later (Q4).
"""

from __future__ import annotations

import math

from . import workshop as W

EDGES = ("front", "right", "back", "left")
RUNS = ("out", "left", "right")
RAILS = ("free", "all", "none")
STAIR_KINDS = ("straight", "quarter", "spiral", "ladder")             # task 0820a
SIDES = ("left", "right")
DECK_KINDS = ("plate", "grating", "concrete")
RAIL_KINDS = ("tubes", "glass", "mesh")
SUPPORTS = ("columns", "wall")
THICK = {"plate": 0.05, "grating": 0.03, "concrete": 0.16}            # a deck's thickness
BAR_STEP, ROD_STEP, BARS_MOST = 0.0343, 0.10, 600      # a grating's bars and cross rods; wider apart on a huge deck
SPIRAL_POST = 0.07             # its post's radius
SPIRAL_GOING = 0.24            # a spiral tread's going at two thirds of its radius
LADDER = (0.45, 0.28, 0.20)    # a ladder: clear width, rungs apart, its rungs from the deck's edge
CAGE = (3.0, 2.4, 0.70, 0.9)   # a cage from this height of ladder on; it starts this high; its depth; hoops apart
WALKWAY_DEEP = 2.5             # brackets carry a deck at most this deep
STRINGER = 0.20                # how far a stair's strings and landings hang under its treads (task 0834e: the checks)
RISE_MAX = 0.19                # a riser at most (a choice inside the step rule: ~37°)
STEP_RULE = 0.63               # 2 x riser + going (EN ISO 14122-3: 0.60 … 0.66)
STEP_RANGE = (0.60, 0.66)
GOING = (0.21, 0.31)           # EN ISO 14122-3
ONE_FLIGHT = 4.0               # one flight up to this rise …
FLIGHT = 3.0                   # … above it flights of at most this much, a landing between
LANDING = 0.8                  # a landing's length: at least the stair's width and at least this
STAIR_WIDTH = (0.8, 3.0)       # a stair's clear width (EN ISO 14122-3:2016: at least 800 mm)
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
KEYS = ("x", "y", "length", "depth", "turn", "deck", "stairs", "rails", "deck_material", "steel_material",
        "deck_kind", "rail_kind", "support")
STAIR_KEYS = ("edge", "at", "width", "run", "kind", "side")
SIZE_RANGE = (1.0, 120.0)


def _choice(v, choices) -> bool:
    return isinstance(v, str) and v in choices


_WORDS = {"x": "its place", "y": "its place", "length": "its length", "depth": "its depth", "turn": "its turn",
          "deck": "its deck height", "rails": "its rails", "stairs": "a stair's settings",
          "deck_kind": "its kind of deck", "rail_kind": "its kind of railing", "support": "what carries it"}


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
        for key, choices in (("deck_kind", DECK_KINDS), ("rail_kind", RAIL_KINDS), ("support", SUPPORTS)):
            v = d.get(key, choices[0])
            if not _choice(v, choices):
                self.bad.append(key)
            setattr(self, key, v if _choice(v, choices) else choices[0])
        self.thick = THICK[self.deck_kind]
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
            kind, side = st.get("kind", "straight"), st.get("side", "left")
            ok = ok and _choice(kind, STAIR_KINDS) and _choice(side, SIDES)
            if not ok and "stairs" not in self.bad:
                self.bad.append("stairs")
            self.stairs.append({"edge": st["edge"], "at": float(at) if W._is_num(at) else 0.0,
                                "width": min(max(float(wd), STAIR_WIDTH[0]), STAIR_WIDTH[1]) if W._is_num(wd)
                                else 1.0, "run": run if _choice(run, RUNS) else "out",
                                "kind": kind if _choice(kind, STAIR_KINDS) else "straight",
                                "side": side if _choice(side, SIDES) else "left"})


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
        # task 0820a: where a post stands already – only for its own kinds: an older mezzanine keeps its double corner posts
        new = m.deck_kind != "plate" or m.rail_kind != "tubes" or m.support != "columns" or \
            any(st["kind"] != "straight" for st in m.stairs)
        self.posts = [] if new else None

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
    u = x * fr.ux + y * fr.uy
    c = W._ceiling(T, sh, v, u)
    return min(fr.under_uv(u, v), c) if c is not None else fr.under_uv(u, v)


def _lowest_over(T, sh, pts: list) -> float:
    """The lowest thing over the floor points ``pts`` and everything between them across the room (a saw-tooth's
    valley, a ridge or a truss between two corners)."""
    fr = sh.frame
    vs = [x * fr.vx + y * fr.vy for x, y in pts]
    lo, hi = min(vs), max(vs)
    vs += [b for b in fr.breaks if lo < b < hi]
    us = [None]
    if fr.prof is not None and fr.prof.hip:              # task 0820a: a hipped roof falls towards its ends too
        us = [f(x * fr.ux + y * fr.uy for x, y in pts) for f in (min, max)]
    out = []
    for v in vs:
        for u in us:
            c, z = W._ceiling(T, sh, v, u), fr.under(v) if u is None else fr.under_uv(u, v)
            out.append(min(z, c) if c is not None else z)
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
    while True:
        land_after = {int(round(n * f / flights)) for f in range(1, flights)}  # risers from the top before a landing
        cuts = [0] + sorted(land_after) + [n]
        if flights == 1 or max(b - a for a, b in zip(cuts, cuts[1:])) * h <= FLIGHT + 1e-9:
            break
        n += 1                                       # task 0834e: one more, lower riser, so no flight is over 3 m
        h = deck / n
        g = min(max(STEP_RULE - 2 * h, GOING[0]), GOING[1])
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


def spiral(P: _Placed, st: dict) -> dict:
    """A spiral stair's numbers (task 0820a): its radius, the middle post (a, b), the first tread's angle and the turn
    per tread (radians in the mezzanine's frame; the treads go down from ``start`` by ``step`` each), the risers, and
    its landing – a square between the deck's edge and the post, as wide as the stair's radius."""
    R = st["width"] + SPIRAL_POST
    per = min(max(int(round(2 * math.pi * R * 2 / 3 / SPIRAL_GOING)), 12), 30)
    n = max(2, int(math.ceil(P.m.deck / 0.20 - 1e-9)))
    (a0, b0), (a1, b1), (na, nb) = P.edge(st["edge"])
    L = math.hypot(a1 - a0, b1 - b0)
    ea, eb = (a1 - a0) / L, (b1 - b0) / L
    sg = 1.0 if st["side"] == "left" else -1.0             # the landing lies on this side of the post, along the edge
    ma, mb = (a0 + a1) / 2 + ea * st["at"], (b0 + b1) / 2 + eb * st["at"]
    ca, cb = ma + na * R - ea * sg * R / 2, mb + nb * R - eb * sg * R / 2
    land = [(ca, cb), (ca + ea * sg * R, cb + eb * sg * R), (ca + ea * sg * R - na * R, cb + eb * sg * R - nb * R),
            (ca - na * R, cb - nb * R)]
    start = math.atan2(eb * sg, ea * sg)                   # the treads start on the landing's outer side, away from
    turn = 1.0 if ea * sg * nb - eb * sg * na > 0 else -1.0            # … the deck
    return {"radius": R, "post": (ca, cb), "start": start, "step": turn * 2 * math.pi / per, "risers": n,
            "rise": P.m.deck / n, "land": land, "per": per}


def quarter(P: _Placed, st: dict) -> tuple:
    """A stair with a quarter turn (task 0820a): (legs, landing, steps). Each leg = (its top middle, the way down, the
    way across, height at its top, its treads (t0, t1, z), its length, height at its foot); the landing = the four
    corners of the square where it turns."""
    w, deck = st["width"], P.m.deck
    s = stair_steps(deck, w)
    n, h, g = s["risers"], s["rise"], s["going"]
    flights = max(2, int(math.ceil(deck / FLIGHT - 1e-9)))
    lands = sorted({min(max(int(round(n * f / flights)), 1), n - 1) for f in range(1, flights)})
    bend = lands[(len(lands) - 1) // 2]
    (ta, tb), (ra, rb), (sa, sb), _land = _stair_frame(P, st)
    legs, L = [], max(LANDING, w)
    sg = 1.0 if st["side"] == "left" else -1.0
    da, db = -rb * sg, ra * sg                             # down, then to the left (or right)
    t, treads = 0.0, []
    for j in range(1, bend):
        d = L if j in lands else g
        treads.append((t, t + d, deck - j * h))
        t += d
    z = deck - bend * h
    legs.append(((ta, tb), (ra, rb), (sa, sb), deck, treads, t, z))
    ma, mb = ta + ra * (t + L / 2), tb + rb * (t + L / 2)  # the landing's middle
    land = [(ma + ra * L / 2 * i + sa * w / 2 * k, mb + rb * L / 2 * i + sb * w / 2 * k)
            for i, k in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    top = (ma + da * w / 2, mb + db * w / 2)
    t, treads = 0.0, []
    for j in range(bend + 1, n):
        d = L if j in lands else g
        treads.append((t, t + d, deck - j * h))
        t += d
    legs.append((top, (da, db), (ra, rb), z, treads, t, 0.0))
    return legs, land, s


def ladder_outline(P: _Placed, st: dict) -> list:
    """A ladder's footprint: from the deck's edge to the back of its cage (corners in the mezzanine's frame)."""
    (a0, b0), (a1, b1), (na, nb) = P.edge(st["edge"])
    L = math.hypot(a1 - a0, b1 - b0)
    ea, eb = (a1 - a0) / L, (b1 - b0) / L
    ma, mb = (a0 + a1) / 2 + ea * st["at"], (b0 + b1) / 2 + eb * st["at"]
    half = CAGE[2] / 2 + 0.03
    return [(ma + na * t + ea * k, mb + nb * t + eb * k) for t in (0.0, LADDER[2] + CAGE[2] + 0.03)
            for k in (-half, half)]


def stair_wide(st: dict) -> float:
    """How much of the deck's edge a stair takes (the gap in the guard rail)."""
    if st["kind"] == "spiral":
        return st["width"] + SPIRAL_POST
    return LADDER[0] + 0.10 if st["kind"] == "ladder" else st["width"]


def stair_outline(P: _Placed, st: dict) -> list:
    """The stair's footprint (and its landing) as floor points, four per outline – for the checks and the drawing
    tool."""
    w = st["width"]
    if st["kind"] == "ladder":
        return [P.p(a, b)[:2] for a, b in ladder_outline(P, st)]
    if st["kind"] == "spiral":
        q = spiral(P, st)
        (ca, cb), R, ld = q["post"], q["radius"], q["land"]
        return [P.p(ca + R * i, cb + R * k)[:2] for i in (-1, 1) for k in (-1, 1)] + \
            [P.p(*ld[i])[:2] for i in (0, 1, 3, 2)]
    if st["kind"] == "quarter":
        legs, ld, _s = quarter(P, st)
        pts = []
        for (ta, tb), (ra, rb), (sa, sb), _z, _treads, run, _z1 in legs:
            pts += [P.p(ta + ra * t + sa * w * k, tb + rb * t + sb * w * k)[:2] for t in (0.0, run)
                    for k in (-0.5, 0.5)]
        pts += [P.p(*ld[i])[:2] for i in (0, 1, 3, 2)]
        land = _stair_frame(P, st)[3]
        if land is not None:
            (ra, rb), (sa, sb) = legs[0][1], legs[0][2]
            pts += [P.p(land[0] + sa * w * k1 + ra * w * k2, land[1] + sb * w * k1 + rb * w * k2)[:2]
                    for k1 in (-0.5, 0.5) for k2 in (-0.5, 0.5)]
        return pts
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


def stair_high(P: _Placed, st: dict) -> list:
    """The floor points at the top of the stair – where people stand as high as the deck."""
    pts = stair_outline(P, st)
    if st["kind"] == "spiral":
        return pts[4:]
    if st["kind"] == "quarter":
        return pts[:2] + pts[12:]
    return pts if st["kind"] == "ladder" else pts[:2] + pts[4:]


def _rail_run(part: W.Part, P: _Placed, pts: list, z0: float, m: str = "") -> None:
    """A guard rail along level floor-frame points (a, b) on a deck at z0: posts, top and knee rail, toe plate – or
    (task 0820a, the mezzanine's ``rail_kind``) glass panes or wire mesh in the place of the knee rail."""
    kind, posts = P.m.rail_kind, getattr(P, "posts", None)
    hr, kr, toe = RAIL
    for (a0, b0), (a1, b1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(a1 - a0, b1 - b0)
        if L < 0.05:
            continue
        n = max(1, int(math.ceil(L / POST_STEP)))
        for i in range(n + 1):
            k = i / n
            p = P.p(a0 + (a1 - a0) * k, b0 + (b1 - b0) * k, z0)
            if posts is not None:
                _stand(P, p, p[2] + hr, m)
                continue
            part.beam(p, (p[0], p[1], z0 + hr), 0.05, 0.05, "handrail", (1.0, 0.0, 0.0), m)
        if kind != "tubes":
            _infill(part, P, kind, (a0, b0), (a1, b1), n, z0 + toe + 0.05, z0 + hr - 0.08, m)
        for zz, wd, ht in ((z0 + hr - 0.02, 0.045, 0.045), (z0 + kr, 0.035, 0.035))[:2 if kind == "tubes" else 1]:
            part.beam(P.p(a0, b0, zz), P.p(a1, b1, zz), wd, ht, "handrail", (0.0, 0.0, 1.0), m)
        part.beam(P.p(a0, b0, z0 + toe / 2), P.p(a1, b1, z0 + toe / 2), 0.01, toe, "handrail", (0.0, 0.0, 1.0), m)


def _stand(P: _Placed, p, z1: float, m: str = "") -> None:
    """Note a railing's post at the point p (up to z1) – one that stands in the same place already grows instead: two
    posts in one place show black in a picture. ``_put_posts`` draws them."""
    for q in P.posts:
        if math.hypot(q[0] - p[0], q[1] - p[1]) < 0.03 and p[2] < q[3] + 0.05 and z1 > q[2] - 0.05:
            q[2], q[3] = min(q[2], p[2]), max(q[3], z1)
            return
    P.posts.append([p[0], p[1], p[2], z1, m])


def _put_posts(part: W.Part, P: _Placed) -> None:
    for x, y, z0, z1, m in P.posts or ():
        part.beam((x, y, z0), (x, y, z1), 0.05, 0.05, "handrail", (1.0, 0.0, 0.0), m)
    if P.posts:
        P.posts = []


def _infill(part: W.Part, P: _Placed, kind: str, p, q, n: int, z0: float, z1: float, m: str) -> None:
    """Between a guard rail's posts: a pane of glass, or a wire mesh (strips of 4 mm, 50 mm apart, in a frame)."""
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    ea, eb = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    at = lambda d, z: P.p(p[0] + ea * d, p[1] + eb * d, z)                          # noqa: E731
    for i in range(n):
        d0, d1 = L * i / n + 0.05, L * (i + 1) / n - 0.05
        if d1 - d0 < 0.1:
            continue
        if kind == "glass":
            part.auto((at(d0, z0), at(d1, z0), at(d1, z1), at(d0, z1)), "glass")
            continue
        for zz in (z0, z1):
            part.beam(at(d0, zz), at(d1, zz), 0.02, 0.02, "handrail", (0.0, 0.0, 1.0), m, ends=False)
        k = max(1, int(round((d1 - d0) / 0.05)))
        for j in range(k + 1):
            d = d0 + (d1 - d0) * j / k
            part.auto((at(d - 0.002, z0), at(d + 0.002, z0), at(d + 0.002, z1), at(d - 0.002, z1)), "handrail", m)
        k = max(1, int(round((z1 - z0) / 0.05)))
        for j in range(1, k):
            z = z0 + (z1 - z0) * j / k
            part.auto((at(d0, z - 0.002), at(d1, z - 0.002), at(d1, z + 0.002), at(d0, z + 0.002)), "handrail", m)


def _grating(part: W.Part, P: _Placed, z: float, thick: float, dm: str) -> None:
    """A deck of open bars: bearing bars along the deck (an upright strip and its top edge), rods across them."""
    m = P.m
    hl, hd = P.hl - 0.01, P.hd - 0.01
    n = min(max(2, int(round(2 * hd / BAR_STEP))), BARS_MOST)
    for i in range(1, n):
        b = -hd + 2 * hd * i / n
        part.auto((P.p(-hl, b, z - thick), P.p(hl, b, z - thick), P.p(hl, b, z), P.p(-hl, b, z)), "deck", dm)
        part.auto((P.p(-hl, b - 0.002, z), P.p(hl, b - 0.002, z), P.p(hl, b + 0.002, z), P.p(-hl, b + 0.002, z)),
                  "deck", dm)
    n = min(max(2, int(round(m.length / ROD_STEP))), BARS_MOST)
    for i in range(1, n):
        a = -hl + 2 * hl * i / n
        part.auto((P.p(a - 0.003, -hd, z - 0.001), P.p(a + 0.003, -hd, z - 0.001), P.p(a + 0.003, hd, z - 0.001),
                   P.p(a - 0.003, hd, z - 0.001)), "deck", dm)


def _brackets(part: W.Part, P: _Placed, z: float, bd: float, sm: str) -> None:
    """What carries a deck on the wall behind it: every 2 m or so an arm under the deck and a strut back to the wall."""
    e = wall_edge(P)
    (a0, b0), (a1, b1), (na, nb) = P.edge(e)
    L = math.hypot(a1 - a0, b1 - b0)
    ea, eb = (a1 - a0) / L, (b1 - b0) / L
    deep = P.m.depth if e in ("front", "back") else P.m.length
    n = max(1, int(math.ceil((L - 0.3) / 2.0)))
    zt = z - bd - 0.05
    down = min(0.8 * deep, max(zt - 0.3, 0.2))
    for i in range(n + 1):
        d = 0.15 + (L - 0.3) * i / n
        a, b = a0 + ea * d, b0 + eb * d
        wall, tip = (a - na * 0.02, b - nb * 0.02), (a - na * (deep - 0.15), b - nb * (deep - 0.15))
        part.beam(P.p(*wall, zt), P.p(*tip, zt), 0.08, 0.10, "steel", (0.0, 0.0, 1.0), sm)
        part.beam(P.p(*wall, zt - down), P.p(*tip, zt - 0.05), 0.06, 0.06, "steel", (0.0, 0.0, 1.0), sm)
        part.beam(P.p(*wall, zt - down - 0.1), P.p(*wall, zt + 0.05), 0.12, 0.02, "steel", P.v + (0.0,)
                  if e in ("front", "back") else P.u + (0.0,), sm)


def wall_edge(P: _Placed) -> str:
    """The edge a deck on brackets hangs from: the longest one against a wall (else its back edge)."""
    near = [e for e in ("back", "front", "left", "right") if P.against[e]]
    return max(near, key=lambda e: P.hl if e in ("front", "back") else P.hd) if near else "back"


def _leg(part: W.Part, P: _Placed, leg: tuple, w: float, rise: float, full: bool, sm: str) -> None:
    """One flight of a stair that turns: treads, stringers, handrails."""
    (ta, tb), (ra, rb), (sa, sb), top, treads, run, foot = leg
    down = P.p(ta + ra, tb + rb)
    o = P.p(ta, tb)
    d = (down[0] - o[0], down[1] - o[1])
    for t0, t1, z in treads:
        c = P.p(ta + ra * (t0 + t1) / 2, tb + rb * (t0 + t1) / 2)
        part.box((c[0], c[1]), d, t1 - t0, w - 0.02, z - 0.04, z, "tread")
    if run < 0.05:
        return
    low = foot + (0.12 if foot < 0.01 else 0.02)
    for k in (-0.5, 0.5):
        p0 = P.p(ta + sa * w * k, tb + sb * w * k, top - 0.1)
        p1 = P.p(ta + ra * run + sa * w * k, tb + rb * run + sb * w * k, low)
        part.beam(p0, p1, 0.012, 0.22, "steel", (0.0, 0.0, 1.0), sm)
        if full:                                           # a handrail, a knee rail, and posts under them
            z0, z1 = top, foot + rise                      # the line over the nosings
            for up, wd in ((HAND, 0.045), (HAND / 2, 0.035)):
                part.beam((p0[0], p0[1], z0 + up), (p1[0], p1[1], z1 + up), wd, wd, "handrail")
            n = max(1, int(math.ceil(run / POST_STEP)))
            for i in range(1, n):
                x, y, z = (a + (b - a) * i / n for a, b in ((p0[0], p1[0]), (p0[1], p1[1]), (z0, z1)))
                part.beam((x, y, z), (x, y, z + HAND), 0.035, 0.035, "handrail", (1.0, 0.0, 0.0), ends=False)
            _stand(P, (p0[0], p0[1], top), top + HAND)
            _stand(P, (p1[0], p1[1], foot if foot > 0.01 else z1), z1 + HAND)


def _plate(part: W.Part, P: _Placed, pts: list, top: float, frame: str | None = None) -> None:
    """A small landing's plate; ``frame`` (a steel material, "" = the standard) puts a frame of flat steel under it."""
    if frame is not None:
        ca, cb = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        ring = [(a - math.copysign(0.03, a - ca), b - math.copysign(0.03, b - cb)) for a, b in pts]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            part.beam(P.p(*p, top - 0.12), P.p(*q, top - 0.12), 0.05, 0.16, "steel", (0.0, 0.0, 1.0), frame)
    pts = [P.p(a, b)[:2] for a, b in pts]
    part.prism(pts if W._area(pts) > 0 else pts[::-1], top - 0.04, top, "tread", "tread", "tread")


def _quarter(part: W.Part, P: _Placed, st: dict, full: bool, sm: str) -> None:
    legs, land, s = quarter(P, st)
    w = st["width"]
    for leg in legs:
        _leg(part, P, leg, w, s["rise"], full, sm)
    z = legs[1][3]
    _plate(part, P, land, z, sm)
    (ra, rb), (sa, sb), (da, db) = legs[0][1], legs[0][2], legs[1][1]
    ma, mb = sum(p[0] for p in land) / 4, sum(p[1] for p in land) / 4
    for i in (-1, 1):                                      # its posts
        x, y, _z = P.p(ma + ra * (w / 2 - 0.05) * i + da * -(w / 2 - 0.05),
                       mb + rb * (w / 2 - 0.05) * i + db * -(w / 2 - 0.05))
        part.box((x, y), P.u, 0.08, 0.08, 0.0, z - 0.04, "steel", sm, bottom=None)
    x, y, _z = P.p(ma + (ra + da) * (w / 2 - 0.05), mb + (rb + db) * (w / 2 - 0.05))
    part.box((x, y), P.u, 0.08, 0.08, 0.0, z - 0.04, "steel", sm, bottom=None)
    if full:                                               # its two open sides
        h = w / 2
        _rail_run(part, P, [(ma + ra * h * i + da * h * k, mb + rb * h * i + db * h * k)
                            for i, k in ((-1, -1), (1, -1), (1, 1))], z)


def _spiral(part: W.Part, P: _Placed, st: dict, full: bool, sm: str) -> None:
    q = spiral(P, st)
    (ca, cb), R, n, h = q["post"], q["radius"], q["risers"], q["rise"]
    r0 = SPIRAL_POST * 0.8
    deck = P.m.deck
    at = lambda ang, r, z=0.0: P.p(ca + math.cos(ang) * r, cb + math.sin(ang) * r, z)      # noqa: E731
    x, y, _z = P.p(ca, cb)
    part.tube((x, y, 0.0), (x, y, deck + RAIL[0]), SPIRAL_POST, "steel", 10, sm)
    _plate(part, P, q["land"], deck, sm)
    a, b = q["land"][1]                                    # the landing's post at its outer corner
    ia, ib = q["land"][0]
    x, y, _z = P.p(a + (ia - a) * 0.05, b + (ib - b) * 0.05)
    part.box((x, y), P.u, 0.08, 0.08, 0.0, deck - 0.04, "steel", sm, bottom=None)
    if full:
        _rail_run(part, P, [q["land"][1], q["land"][2]], deck)
        (pa, pb), (qa, qb) = q["land"][0], q["land"][3]    # … and from the deck's railing to the middle post
        k = SPIRAL_POST * 0.5 / R
        _rail_run(part, P, [(qa, qb), (pa + (qa - pa) * k, pb + (qb - pb) * k)], deck)
    hand = []
    for j in range(1, n):
        a0, a1 = q["start"] + q["step"] * (j - 1), q["start"] + q["step"] * j
        z = deck - j * h
        pts = [at(a0, r0)[:2], at(a0, R)[:2], at((a0 + a1) / 2, R)[:2], at(a1, R)[:2], at(a1, r0)[:2]]
        part.prism(pts if W._area(pts) > 0 else pts[::-1], z - 0.04, z, "tread", "tread", "tread")
        mid = (a0 + a1) / 2
        if full:
            p = at(mid, R - 0.03, z)
            part.beam(p, (p[0], p[1], z + HAND), 0.025, 0.025, "handrail", (1.0, 0.0, 0.0), ends=False)
        hand.append((mid, z + HAND))
    if full:
        hand = [(q["start"], deck + HAND)] + hand
        for (a0, z0), (a1, z1) in zip(hand[:-1], hand[1:]):
            for dz, wd in ((0.0, 0.045), (HAND / 2, 0.03)):
                part.beam(at(a0, R - 0.03, z0 - dz), at(a1, R - 0.03, z1 - dz), wd, wd, "handrail", ends=False)


def _ladder(part: W.Part, P: _Placed, st: dict, full: bool, sm: str) -> None:
    wide, step, off = LADDER
    (a0, b0), (a1, b1), (na, nb) = P.edge(st["edge"])
    L = math.hypot(a1 - a0, b1 - b0)
    ea, eb = (a1 - a0) / L, (b1 - b0) / L
    ma, mb = (a0 + a1) / 2 + ea * st["at"], (b0 + b1) / 2 + eb * st["at"]
    deck = P.m.deck
    top = deck + RAIL[0]
    at = lambda k, t, z: P.p(ma + ea * k + na * t, mb + eb * k + nb * t, z)         # noqa: E731
    out = (P.p(na, nb)[0] - P.p(0, 0)[0], P.p(na, nb)[1] - P.p(0, 0)[1], 0.0)
    for k in (-1, 1):
        part.beam(at(k * (wide / 2 + 0.02), off, 0.0), at(k * (wide / 2 + 0.02), off, top), 0.03, 0.06, "steel",
                  out, sm)
    n = int(deck / step + 1e-6)
    for i in range(n):                                     # the last rung level with the deck
        z = deck - 0.02 - i * step
        if z > 0.15:
            part.beam(at(-wide / 2, off, z), at(wide / 2, off, z), 0.03, 0.03, "steel", (0.0, 0.0, 1.0), sm, ends=False)
    half = wide / 2 + 0.05                                 # a plate from the deck to the ladder
    _plate(part, P, [(ma + ea * k + na * t, mb + eb * k + nb * t)
                     for k, t in ((-half, 0.0), (half, 0.0), (half, off - 0.03), (-half, off - 0.03))], deck)
    if full:                                               # the deck's railing closes up to the ladder's sides
        for k in (-1, 1):
            for z in (deck + RAIL[0] - 0.02, deck + RAIL[1]):
                part.beam(at(k * half, 0.0, z), at(k * (wide / 2 + 0.02), off, z), 0.035, 0.035, "handrail")
    need, low, deep, apart = CAGE
    if deck < need or not full:
        return
    r = deep / 2
    ring = [(-r * math.cos(math.pi * i / 8), off + deep - r + r * math.sin(math.pi * i / 8)) for i in range(9)]
    ring = [(-wide / 2 - 0.02, off)] + ring + [(wide / 2 + 0.02, off)]
    m = max(1, int(math.ceil((top - low) / apart)))
    for i in range(m + 1):
        z = low + (top - low) * i / m
        for p, q in zip(ring[:-1], ring[1:]):
            part.beam(at(*p, z), at(*q, z), 0.008, 0.05, "handrail", (0.0, 0.0, 1.0), ends=False)
    for i in range(1, 10):
        part.beam(at(*ring[i], low), at(*ring[i], top), 0.03, 0.008, "handrail", out, ends=False)


def _build(T, P: _Placed, full: bool) -> W.Part:
    m = P.m
    part = W.Part(f"mezzanine {m.id}", "frame")
    sm, dm = m.steel_material, m.deck_material
    if P.posts:
        P.posts = []
    bd = beam_depth(m)
    top, under = m.deck, m.deck - m.thick
    corners = [P.p(a, b)[:2] for a, b in ((-P.hl, -P.hd), (P.hl, -P.hd), (P.hl, P.hd), (-P.hl, P.hd))]
    if m.deck_kind == "grating" and full:
        _grating(part, P, top, m.thick, dm)
    else:
        concrete = m.deck_kind == "concrete"
        part.flat(corners, top, "concrete" if concrete else "deck", dm, True, corners[0], P.u)
        part.flat(corners, under, "concrete" if concrete else "deck_under", dm, False, corners[0], P.u)
    for i in range(4):                                  # the deck's edge plate
        a, b = corners[i], corners[(i + 1) % 4]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if m.deck_kind == "concrete":                   # the slab's edge, the beam under it
            part.wallrect(a, b, under, top, 0.0, L, "concrete", dm)
            part.wallrect(a, b, under - bd, under, 0.0, L, "steel", sm)
        else:
            part.wallrect(a, b, under - bd, top, 0.0, L, "steel", sm)
        if P.posts is not None and full:                # its inside, 1 cm further in (task 0624's own shows black there)
            ia, ib = ([P.p(math.copysign(P.hl - 0.01, x), math.copysign(P.hd - 0.01, y))[:2] for x, y in
                       ((-1, -1), (1, -1), (1, 1), (-1, 1))][k] for k in (i, (i + 1) % 4))
            part.wallrect(ib, ia, under - bd, top - 0.001 if m.deck_kind == "grating" else under, 0.0, L - 0.02,
                          "steel", sm)
    if full:                                            # joists across, between the edge beams
        n = max(1, int(math.ceil(m.length / JOIST_STEP)))
        for i in range(1, n):
            a = -P.hl + m.length * i / n
            part.beam(P.p(a, -P.hd + 0.05, under - bd * 0.35), P.p(a, P.hd - 0.05, under - bd * 0.35), 0.08,
                      bd * 0.7, "steel", (0.0, 0.0, 1.0), sm)
    if m.support == "wall":
        _brackets(part, P, under, bd, sm)
    for a, b in column_points(P) if m.support != "wall" else []:
        x, y, _z = P.p(a, b)
        part.box((x, y), P.u, POST, POST, 0.0, under - bd, "steel", sm, bottom=None)
    # stairs
    gaps = {e: [] for e in EDGES}
    for st in m.stairs:
        w = st["width"]
        if st["kind"] in ("spiral", "ladder"):          # task 0820a
            half = stair_wide(st) / 2
            gaps[st["edge"]].append((st["at"] - half, st["at"] + half))
            (_spiral if st["kind"] == "spiral" else _ladder)(part, P, st, full, sm)
            continue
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
        if st["kind"] == "quarter":
            _quarter(part, P, st, full, sm)
            continue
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
    _put_posts(part, P)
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
        if (sh is None and rooms) or (sh is not None and sh.r.id in rooms):      # (none: the room may have left it)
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
        own, others = _walls_in(ws, T, P, [(inner, _below(m), m.deck)])
        if own or any(not W._point_in(sh.poly, x, y) or
                      min(W._seg_dist(x, y, *sh.poly[i], *sh.poly[(i + 1) % n]) for i in range(n)) < P.gap - 0.01
                      for x, y in inner):
            out.append(W.Problem("mezz_wall", f"{name} reaches into {own or 'a wall of its room'}. Make it smaller "
                                              f"or move it.", where))
        for what in others:                              # task 0834e
            out.append(W.Problem("mezz_wall", f"{name} goes through {what}. Move it, or raise its deck over it.",
                                 where))
        low = _lowest_over(T, sh, inner)
        if sh.r.roof != "open" and m.deck + HEAD > low + 1e-6:
            out.append(W.Problem("mezz_head", f"{name}: only {{room}} is left between its deck and the roof – "
                                              f"{{head}} is needed to stand. Make the deck lower or the room higher.",
                                 where, {"room": (_down(low - m.deck), "distance"), "head": (HEAD, "distance")}))
        if m.support == "wall":                          # task 0820a
            e = wall_edge(P)
            deep = m.depth if e in ("front", "back") else m.length
            if not P.against[e] or deep > WALKWAY_DEEP >= min(m.depth, m.length):
                out.append(W.Problem("mezz_support", f"{name} hangs on brackets, but no long edge of it stands against a "
                                                     f"wall. Move it to a wall or let columns carry it.", where))
            elif deep > WALKWAY_DEEP + 1e-6:
                out.append(W.Problem("mezz_support", f"{name} hangs on brackets and is {{deep}} deep – they carry at "
                                                     f"most {{most}}. Make it less deep or let columns carry it.",
                                     where, {"deep": (deep, "distance"), "most": (WALKWAY_DEEP, "distance")}))
        if m.deck - m.thick - beam_depth(m) < HEAD + 0.1:
            out.append(W.Problem("mezz_under", f"{name}: under its beams there is only {{room}} – people walk "
                                               f"under a mezzanine: raise the deck.", where,
                                 {"room": (m.deck - m.thick - beam_depth(m), "distance")}))
        for st in m.stairs:
            (a0, b0), (a1, b1), _n = P.edge(st["edge"])
            half = math.hypot(a1 - a0, b1 - b0) / 2
            if abs(st["at"]) + stair_wide(st) / 2 > half + 0.01:
                out.append(W.Problem("stair_edge", f"{name}: its stair at the {st['edge']} edge stands past the end "
                                                   f"of that edge – it reaches no deck. Move it along the edge.",
                                     where))
            pts = stair_outline(P, st)
            high = stair_high(P, st)                     # the stair's top end and its landing: at the deck's height
            room = _lowest_over(T, sh, high) - m.deck
            if sh.r.roof != "open" and room < STAIR_HEAD - 1e-6:
                out.append(W.Problem("stair_head", f"{name}: over the top of its stair at the {st['edge']} edge there "
                                                   f"is only {{room}} of head room – a stair needs {{head}}. Make the "
                                                   f"deck lower or move the stair.", where,
                                     {"room": (_down(room), "distance"), "head": (STAIR_HEAD, "distance")}))
            own, others = _walls_in(ws, T, P, stair_bodies(P, st))
            if own or any(not W._point_in(sh.poly, x, y) or
                          min(W._seg_dist(x, y, *sh.poly[i], *sh.poly[(i + 1) % n]) for i in range(n)) < P.gap - 0.01
                          for x, y in pts):
                others = [own or "a wall"] + others
            for what in others:
                out.append(W.Problem("stair_wall", f"{name}: its stair at the {st['edge']} edge runs into {what}. "
                                                   f"Turn it or move it along the edge.", where))
            if st["kind"] == "quarter":              # task 0820a: its second flight may turn back under the deck
                leg = quarter(P, st)[0][1]
                (ta, tb), (ra, rb), (sa, sb), z, length = leg[0], leg[1], leg[2], leg[3], leg[5]
                w = st["width"] / 2
                flight = [P.p(ta + ra * t + sa * k, tb + rb * t + sb * k)[:2]
                          for t, k in ((0.0, -w), (length, -w), (length, w), (0.0, w))]
                room = m.deck - m.thick - beam_depth(m) - z
                if room < HEAD and _overlap(P.corners(), flight):
                    out.append(W.Problem("stair_head", f"{name}: the second flight of its stair at the {st['edge']} edge "
                                                       f"goes under the deck with only {{room}} of head room. Let it "
                                                       f"turn the other way.", where,
                                         {"room": (_down(max(room, 0.0)), "distance")}))
        for i, st in enumerate(m.stairs):                # task 0820a (two old straight ones: as before, nothing said)
            for other in m.stairs[:i]:
                if {st["kind"], other["kind"]} != {"straight"} and _on_each_other(P, st, other):
                    out.append(W.Problem("stair_edge", f"{name}: two of its stairs stand in each other. Move one along "
                                                       f"its edge.", where))
        if not m.stairs:
            out.append(W.Problem("no_stair", f"{name} has no stair.", where, stops=False))
    return out + _at_doors(ws, T) + _through_decks(ws, T) + _under_cranes(ws)


# ------------------------------------------------------------------------------------- task 0834e: against each other

def _below(m: Mezz) -> float:
    """The underside of a deck's beams over the floor."""
    return m.deck - m.thick - beam_depth(m)


def _bodies_meet(a: list, b: list) -> bool:
    """Two flat outlines overlap by more than a centimetre both ways (touching side by side is no fault)."""
    def small(q):
        mx, my = sum(x for x, _y in q) / len(q), sum(y for _x, y in q) / len(q)
        far = max(math.hypot(x - mx, y - my) for x, y in q) or 1.0
        k = max(1.0 - 0.01 / far, 0.0)
        return [(mx + (x - mx) * k, my + (y - my) * k) for x, y in q]
    return _overlap(small(a), small(b))


def stair_bodies(P: _Placed, st: dict) -> list:
    """What a stair fills, step by step: [(a flat outline (x, y), its lowest height, the height people walk at)] over the
    floor – treads with ``STRINGER`` under them, its landings, a spiral's treads and a ladder as they stand."""
    out = []

    def add(pts, z, low=None):
        out.append(([P.p(a, b)[:2] for a, b in pts], max(z - STRINGER, 0.0) if low is None else low, z))

    def leg(top, run, across, treads):
        (ta, tb), (ra, rb), (sa, sb), w = top, run, across, st["width"] / 2
        for t0, t1, z in treads:
            add([(ta + ra * t + sa * k, tb + rb * t + sb * k) for t, k in ((t0, -w), (t1, -w), (t1, w), (t0, w))], z)
    if st["kind"] == "ladder":
        ld = ladder_outline(P, st)
        add([ld[i] for i in (0, 1, 3, 2)], P.m.deck, 0.0)
        return out
    if st["kind"] == "spiral":
        q = spiral(P, st)
        (ca, cb), R = q["post"], q["radius"]
        add(q["land"], P.m.deck)
        for i in range(1, q["risers"]):
            a0 = q["start"] + q["step"] * (i - 1)
            add([(ca, cb)] + [(ca + R * math.cos(a), cb + R * math.sin(a)) for a in (a0, a0 + q["step"])],
                P.m.deck - i * q["rise"])
        return out
    top, run, across, land = _stair_frame(P, st)
    w = st["width"] / 2
    if land is not None:
        add([(land[0] + across[0] * w * i + run[0] * w * k, land[1] + across[1] * w * i + run[1] * w * k)
             for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))], P.m.deck)
    if st["kind"] == "quarter":
        legs, turn, s = quarter(P, st)
        for t, r, a, _z, treads, _run, _z1 in legs:
            leg(t, r, a, treads)
        add(turn, legs[1][3])
        return out
    leg(top, run, across, stair_steps(P.m.deck, st["width"])["treads"])
    return out


def _wall_top(T, wid: str, sh) -> float:
    """How high a wall stands over its floor – with the roof of a room it closes, when that room stands in ``sh``."""
    top = T.H[wid]
    for r in T.rooms_at(wid):
        if r is not sh and r.inside is not None and r.r.roof != "open":
            fr = r.frame
            top = max(top, max(fr.under(v) for v in [fr.vmin, fr.vmax] + list(fr.breaks)) + fr.th)
    return top


def _walls_in(ws, T, P: _Placed, bodies: list) -> tuple:
    """(the room's own walls the bodies reach into, in words, "" = none; [each other wall or room they go through, in
    words]) – ``bodies`` = [(outline, lowest, highest)] over the floor of the mezzanine's building."""
    sh = P.sh
    ring = {j for j, _f in sh.hedges}
    xs, ys = [x for q, _a, _b in bodies for x, _y in q], [y for q, _a, _b in bodies for _x, y in q]
    x0, x1, y0, y1 = min(xs) - 1.0, max(xs) + 1.0, min(ys) - 1.0, max(ys) + 1.0
    level = T.room_level.get(sh.r.id, 0.0)
    own, others = [], []
    for s in T.segs:
        if max(s.ax, s.bx) < x0 or min(s.ax, s.bx) > x1 or max(s.ay, s.by) < y0 or min(s.ay, s.by) > y1:
            continue
        nx, ny = -s.dy * s.h, s.dx * s.h
        quad = [(s.ax - nx, s.ay - ny), (s.bx - nx, s.by - ny), (s.bx + nx, s.by + ny), (s.ax + nx, s.ay + ny)]
        wid = s.wall.id
        up = T.wall_level.get(wid, 0.0) - level
        top = up + _wall_top(T, wid, sh)
        if not any((s.j in ring or (lo < top - 0.01 and hi > up)) and _bodies_meet(q, quad) for q, lo, hi in bodies):
            continue
        if s.j in ring:
            words = W._wall_words(ws, s.wall)
            if words not in own:
                own.append(words)
            continue
        room = next((r.r for r in T.rooms_at(wid) if r is not sh and r.inside is sh), None)
        words = f"the room \"{W._q(room.name or room.id)}\" that stands in this one" if room is not None else \
            W._wall_words(ws, s.wall)
        if words not in others:
            others.append(words)
    return " and ".join(own[:2]), others


def _at_doors(ws, T) -> list:
    """``mezz_door``: a deck in the way through a door, or where the door goes as it opens."""
    mz = [P for P in (_Placed(T, m) for m in _read(ws)) if P.sh is not None]
    if not mz:
        return []
    from . import workshop_steel as ST
    from .workshop_doors import clear_height
    out = []
    for o, spec, boxes in ST.doors(T):
        for P in mz:
            m, level = P.m, T.room_level.get(P.sh.r.id, 0.0)
            lo, hi = level + _below(m), level + m.deck
            hit = [(kind, z0) for kind, quad, z0, z1 in boxes
                   if lo < z1 - 0.01 and hi > z0 + 0.02 and _bodies_meet(P.corners(), list(quad))]
            if not hit:
                continue
            door = f"the {W._opening_words(ws, o)} in {W._wall_words(ws, T.walls[o.wall])}"
            where, name = ("mezzanine", m.id), f"The mezzanine \"{W._q(m.id)}\""
            way = next((z0 for kind, z0 in hit if kind == "way"), None)
            if way is not None:
                out.append(W.Problem("mezz_door", f"{name} stands across {door}: {{free}} of its {{height}} stays free "
                                                  f"under it. Move one of them, or make the deck higher or the door "
                                                  f"lower.", where,
                                     {"free": (_down(lo - way), "distance"),
                                      "height": (clear_height(spec), "distance")}, stops=False))
            else:
                out.append(W.Problem("mezz_door", f"{name} and {door} meet when the door opens. Move one of them, or "
                                                  f"make the deck higher or the door lower.", where, stops=False))
    return out


def _through_decks(ws, T) -> list:
    """``mezz_deck``: two decks through each other, or one so low over the other that nobody can stand between them;
    ``stair_deck``: a stair through another mezzanine's deck, or under it without head room."""
    mz, seen = [], set()
    for m in _read(ws):
        P = _Placed(T, m)
        if P.sh is not None and m.id not in seen:        # (two of one name: said already, one is drawn)
            seen.add(m.id)
            mz.append((P, T.room_level.get(P.sh.r.id, 0.0)))
    out = []
    for i, (P, lp) in enumerate(mz):
        for Q, lq in mz[i + 1:]:
            if not _bodies_meet(P.corners(), Q.corners()):
                continue
            (low, zl), (up, zu) = sorted(((P, lp), (Q, lq)), key=lambda k: k[1] + k[0].m.deck)
            room = zu + _below(up.m) - zl - low.m.deck
            a, b = f"\"{W._q(low.m.id)}\"", f"\"{W._q(up.m.id)}\""
            where = ("mezzanine", Q.m.id)
            if room < 0.0:
                out.append(W.Problem("mezz_deck", f"The mezzanines {a} and {b} stand in each other. Move one of them, or "
                                                  f"put one deck well over the other.", where))
            elif room < HEAD - 1e-6:
                out.append(W.Problem("mezz_deck", f"The mezzanine {b} stands over the deck of {a} with only {{room}} "
                                                  f"between them – {{head}} is needed to stand. Move one of them or "
                                                  f"change a deck's height.", where,
                                     {"room": (_down(room), "distance"), "head": (HEAD, "distance")}))
    for P, lp in mz:
        for st in P.m.stairs:
            bodies = None
            for Q, lq in mz:
                if Q is P:
                    continue
                bodies = bodies or stair_bodies(P, st)
                lo, hi, deck = lq + _below(Q.m) - lp, lq + Q.m.deck - lp, Q.corners()
                over = [(z0, z) for q, z0, z in bodies if z0 < hi - 0.01 and z + STAIR_HEAD > lo + 0.01
                        and _bodies_meet(q, deck)]
                if not over:
                    continue
                stair = f"The mezzanine \"{W._q(P.m.id)}\": its stair at the {st['edge']} edge"
                other = f"the deck of the mezzanine \"{W._q(Q.m.id)}\""
                room = lo - max(z for _z0, z in over)
                if room < 0.0:
                    out.append(W.Problem("stair_deck", f"{stair} goes through {other}. Turn it, move it along the edge, "
                                                       f"or move one of the decks.", ("mezzanine", P.m.id)))
                else:
                    out.append(W.Problem("stair_deck", f"{stair} runs under {other} with only {{room}} of head room – a "
                                                       f"stair needs {{head}}. Turn it, move it along the edge, or move "
                                                       f"one of the decks.", ("mezzanine", P.m.id),
                                         {"room": (_down(room), "distance"), "head": (STAIR_HEAD, "distance")}))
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


def _on_each_other(P, a: dict, b: dict) -> bool:
    """Do two stairs' outlines overlap? (every 4 points of an outline = one rectangle)"""
    A, B = ([o[i:i + 4] for i in range(0, len(o), 4)] for o in (stair_outline(P, a), stair_outline(P, b)))
    return any(_overlap(p, q) for p in A for q in B)


def _under_cranes(ws) -> list:
    """``mezz_runway``: a mezzanine under a crane's sweep whose top (its guard rails) reaches the hook block with the
    hook at its highest (0623's cranes; ``CRANE_GAP`` kept free)."""
    mz = _read(ws)
    if not mz or not (isinstance(getattr(ws, "cranes", None), list) and ws.cranes):
        return []
    from . import workshop_crane as C
    from . import workshop_runway as RW                  # lazy: it imports workshop, which imports us
    try:
        placed = [p for p in RW.plan(ws) if p.made and p.crane.kind == "BRIDGE"]     # (0626b: the others say it)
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


def walkway(ws, rid: str, side: str = "back", depth: float = 1.2, deck: float = 3.2, stair: str = "ladder",
            mid: str | None = None) -> dict:
    """A walkway on brackets along the whole back (or front) wall of a room (task 0820a), with a stair of the kind
    ``stair`` at its free edge near one end ("" = none): grating, no columns. What "Add walkway" can put down."""
    T = W._Topo(ws)
    sh = T.shape_of[rid]
    fr = sh.frame
    gap = W._wall_gap(T, sh)
    u0, u1 = fr.umin + gap + 0.05, fr.umax - gap - 0.05
    v = fr.vmax - gap - depth / 2 if side == "back" else fr.vmin + gap + depth / 2
    um, length = (u0 + u1) / 2, u1 - u0
    st = {"edge": "front" if side == "back" else "back", "at": -length / 2 + 1.5, "width": 0.9, "run": "right",
          "kind": stair}
    if stair == "quarter":
        st["side"] = "right"                                  # its second flight goes into the room
    return {"id": mid or new_id(ws), "x": um * fr.ux + v * fr.vx, "y": um * fr.uy + v * fr.vy, "length": length,
            "depth": depth, "turn": None, "deck": deck, "stairs": [st] if stair else [], "rails": "free",
            "deck_material": "", "steel_material": "", "deck_kind": "grating", "support": "wall"}
