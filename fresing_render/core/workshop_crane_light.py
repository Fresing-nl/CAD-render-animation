"""Small workshop cranes (task 0831a) – shapes and rig from a few choices, plain Python + NumPy, no Blender. The overhead
crane's module (``core/workshop_crane.py``) asks this one for the kinds in ``KINDS``: callers use ``workshop_crane`` for
every kind. Also here: the **chain hoist** (electric or by hand) these cranes have, which the jibs up to 1 t can have too
(``core/workshop_crane_kinds.py``). Hand-over note: ``tasks/0831/LIGHT-API.md``.

**The kinds and their frames** (metres; the origin on the floor, z up; every joint at 0 = parked)

* ``"LIGHT"`` – a light crane: two closed C-shaped tracks at y = ±span / 2 along x, under them a bridge of the same kind of
  track (one or two girders), pushed by hand. Hung from the ceiling on short rods (``supports`` "HALL"; ``hang`` = the
  rods' length) or on its own frame of posts and cross beams ("COLUMNS"). The bridge is parked at the start of the
  tracks, the trolley's 0 is y = 0.
* ``"MONORAIL"`` – one such track along x at y = 0 with a trolley; the same two supports. It has no bridge joint: the
  trolley travels along x and is parked at the start of the track.
* ``"GANTRY_CASTORS"`` – two A-frames at y = ±span / 2 on four castors, a beam between them set higher or lower on pins,
  a trolley on its bottom flange. It rolls along x inside ``length`` ("bridge") and ``aside`` metres either way across
  ("side", a joint of its own under the bridge's).

``height`` is the underside of the track or beam the trolley runs on, above the floor.

**Sizes are rules of thumb for pictures and motion, not a design** – never a statement that a crane is safe or that a
ceiling can carry it. The shapes are invented. Where the numbers come from (read 26 Dec 2026; the makers are named here as
sources only):

* which track for which load and length: the girder tables of Konecranes' workstation cranes (konecranes.com, XK aluminium
  and steel page, one and two girders; steel profiles) – ``_ONE`` and ``_TWO``. A track is supported about every 0.53 x that
  length: the support distances in the lead's extract of a Demag brochure (``tasks/0831/SMALL-CRANES.md``) against the table.
  Longer or heavier than the table: the biggest track with a rib on top, a rule of this module, no maker's;
* the height a chain hoist takes from what it hangs on down to its hook (``_HEADROOM``): electric – STAHL ST (agcranes.com's
  chart: 250 kg 367, 500 kg 372 or 428, 1,000 kg 428 mm) and Kito ER2 (kito.co.jp: 125 kg 350, 0.5 t 370, 1 t 430, 2 t 590,
  3 t 785 mm); by hand – Hilifting VD (0.5 t 277, 1 t 303, 2 t 379 mm), Zhezhong ZSZ-D (345, 376, 470 mm) and Global
  Industrial (1 t 300, 2 t 380 mm). Read from the search engine's extracts of those pages, not from the sheets themselves;
* the load chain: 5 mm for 0.5 t, 6.3 for 1 t, 8 for 2 t on one fall (the same hand hoists), so its thickness goes with the
  square root of the pull; two falls over 1 t;
* the gantry on castors: 2.0 m wide, 1.86 – 2.46 m high, side frames 1.1 m deep for 2 t (the small one in
  ``SMALL-CRANES.md``); its beam from the European I-sections as the jibs' arms.

**What moves without a joint of its own**: a ``Piece`` may have ``chain`` (straight falls of a chain: the Blender side draws
the links near the camera), ``moves`` (its lower ends go down with the hook, as the rope's) and ``feed`` (a ``Feed``: the
trailing cable, which hangs in loops between a fixed end and the trolley or the bridge; ``feed_points`` gives its line at any
place of the joint) or ``carry`` (the cable's carriers: how much of the joint's way each point goes).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import workshop_crane as C
from . import workshop_crane_kinds as K
from .workshop_crane import (ALONG_X, ALONG_Y, Crane, Mesh, Piece, R, T, TOUCH, _ccw, _clamp, _num, arc, bolt, box, copies,
                             cyl, ext_x, ext_y, join, lathe, ngon, plate_uv, rounded, tube)

KINDS = ("LIGHT", "MONORAIL", "GANTRY_CASTORS")
NAMES = {"LIGHT": "Light crane", "MONORAIL": "Single track", "GANTRY_CASTORS": "Gantry on castors"}
GROUP_NAMES = {"LIGHT": {"runway": "Tracks", "bridge": "Bridge"}, "MONORAIL": {"runway": "Supports", "bridge": "Track"},
               "GANTRY_CASTORS": {"runway": "Sideways", "bridge": "Gantry"}}
FIRST = {"LIGHT": "bridge", "MONORAIL": "", "GANTRY_CASTORS": "travel"}
START = {"LIGHT": dict(capacity_t=0.5, span=4.0, length=6.0, height=2.6, girders=1, hook_low=0.4, bay=2.0, hoist="CHAIN"),
         "MONORAIL": dict(capacity_t=0.5, length=6.0, height=2.6, girders=1, hook_low=0.4, bay=2.0, hoist="CHAIN"),
         "GANTRY_CASTORS": dict(capacity_t=1.0, span=3.0, length=5.0, height=2.6, girders=1, hook_low=0.4, hoist="HAND")}

HOISTS = ("ROPE", "CHAIN", "HAND")      # ROPE: 0617's wire rope hoist (the bigger cranes; none of these kinds)
#: what the kinds are made for: load (t), span, length and height (m)
RANGES = {"LIGHT": {"capacity_t": (0.08, 3.2), "span": (1.2, 10.0), "height": (1.75, 8.0)},
          "MONORAIL": {"capacity_t": (0.08, 3.2), "height": (1.75, 8.0)},
          "GANTRY_CASTORS": {"capacity_t": (0.25, 2.0), "span": (2.0, 8.0), "height": (1.75, 5.0)}}
LENGTH = 30.0                           # m, the longest track
HANG = (0.05, 2.0)                      # m, the rods of a hung track
BAY = (1.0, 6.0)                        # m from support to support
BAY_FRAME = 1.5                         # m, the closest two posts of a frame stand
ASIDE = (0.1, 10.0)                     # m a gantry on castors rolls to either side
JIB_CHAIN = 1.0                         # t, the biggest chain hoist on a jib
JIB_ROPE = 0.25                         # t, the smallest rope hoist on a jib

_LOADS = (0.08, 0.125, 0.25, 0.5, 1.0, 1.6, 2.0, 2.5, 3.2)
#: the longest girder (m) by load, for the six tracks from small to big; None = not made (one girder / two girders)
_ONE = ((3, 3, None, None, None, None, None, None, None), (6, 5, 3, 2, None, None, None, None, None),
        (8, 8, 7, 4, 2, None, None, None, None), (8, 8, 8, 7, 4, None, None, None, None),
        (14, 14, 13, 11, 7, 6, 5, None, None), (None,) * 9)
_TWO = ((5, None, None, None, None, None, None, None, None), (9, 8, 6, 4, None, None, None, None, None),
        (10, 10, 10, 7, 5, None, None, None, None), (12, 12, 12, 11, 7, 5, 4, None, None),
        (14, 14, 14, 14, 12, 9, 7, None, None), (14, 14, 14, 14, 14, 10, 8, 7, 6))
#: the invented tracks: height, width, height of the hollow the wheels run in, slot, wall, width of the head
_TRACKS = ((0.10, 0.075, 0.070, 0.020, 0.0040, 0.055), (0.15, 0.095, 0.082, 0.022, 0.0045, 0.070),
           (0.18, 0.120, 0.098, 0.026, 0.0050, 0.085), (0.21, 0.140, 0.110, 0.030, 0.0055, 0.100),
           (0.27, 0.155, 0.122, 0.034, 0.0065, 0.115), (0.33, 0.180, 0.138, 0.040, 0.0080, 0.135))
_HEADROOM = {"CHAIN": ((0.08, 0.34), (0.125, 0.35), (0.25, 0.367), (0.5, 0.371), (1.0, 0.43), (2.0, 0.59), (3.2, 0.80)),
             "HAND": ((0.08, 0.26), (0.5, 0.30), (1.0, 0.326), (2.0, 0.41), (3.2, 0.50))}
_WIRES = (4.0, 5.0, 6.3, 7.1, 8.0, 9.0, 10.0, 11.2)              # mm, the load chain
#: the smaller I-sections the light arms and beams have besides ``workshop_crane_kinds._IPE``
_SMALL = ((20.0, 0.08, 0.046, 0.0038, 0.0052), (34.2, 0.10, 0.055, 0.0041, 0.0057), (53.0, 0.12, 0.064, 0.0044, 0.0063),
          (77.3, 0.14, 0.073, 0.0047, 0.0069))
PITCH = 3.0                             # a chain's pitch, and its links' width, in wire diameters
WIDE = 3.35
_BUNCH = 0.036                          # m a loop of the trailing cable takes when it is pushed together
_CABLE = 0.0045                         # its radius
SAG = 0.46                             # how deep a loop hangs, of the way its two halves could reach


def start(kind: str, **choices) -> Crane:
    """A crane of this kind with the choices it starts with, and these on top."""
    return C.fitted(Crane(**{"kind": kind, "name": NAMES[kind], **START[kind], **choices}))


def _between(table, q: float) -> float:
    """The value of a (load, value) table at ``q``, straight between its rows."""
    return float(np.interp(q, [a for a, _b in table], [b for _a, b in table]))


# ----------------------------------------------------------------------------------------------------------------------
# the tracks: which one for which load and length
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Track:
    """One track's section; z from its underside."""
    size: int
    h: float
    w: float
    hollow: float
    slot: float
    wall: float
    head: float
    rib: float = 0.0

    @property
    def wheel(self) -> float:
        return self.hollow - 2.0 * self.wall - 0.014

    @property
    def tread(self) -> float:
        """The width of a wheel on one of the two lips."""
        return self.w / 2.0 - self.wall - self.slot / 2.0 - 0.005


def reach(size: int, q: float, girders: int = 1) -> float:
    """The longest girder (m) of a track size for the load ``q`` (t); 0 = not for this load."""
    row = (_ONE if girders == 1 else _TWO)[size]
    rows = [(a, b) for a, b in zip(_LOADS, row) if b is not None]
    if not rows or q > rows[-1][0] + 1e-9:
        return 0.0
    return _between(rows, max(q, rows[0][0]))


def _single(size: int, q: float) -> float:
    """The longest single track for ``q``: the one-girder table, for the biggest track half of two girders."""
    return max(reach(size, q, 1), reach(size, 2.0 * q, 2) if size == 5 or q <= 1.6 else 0.0)


def track(need: float, q: float, girders: int = 1, single: bool = False) -> Track:
    """The track for a girder of ``need`` metres (``single``: for a track that carries the load by itself). Past the
    table the biggest one gets a rib on top."""
    def far(i):
        return _single(i, q) if single else reach(i, q, girders)
    for i in range(6):
        if far(i) >= need - 1e-9:
            return Track(i, *_TRACKS[i])
    h, *rest = _TRACKS[5]
    most = max(max(far(i) for i in range(6)), 0.6 if q <= 3.2 else 0.4)
    rib = round(_clamp(0.16 * (need / most - 1.0), 0.02, 0.36), 3)
    return Track(5, h + rib, *rest, rib)


def bay_most(q: float, supports: str) -> float:
    """The furthest two supports of a track may be apart (m): a rule of thumb with the rib's help on a frame."""
    far = 0.53 * max(_single(i, q) for i in range(6))
    if supports == "COLUMNS":
        return round(_clamp(2.2 * far, 3.0, BAY[1]), 1)
    return round(_clamp(far, 1.2, BAY[1]), 1)


def bay_least(supports: str) -> float:
    return BAY_FRAME if supports == "COLUMNS" else BAY[0]


def one_girder(q: float, span: float) -> bool:
    """Whether one girder is enough for this load and span (else the crane has two)."""
    return max(reach(i, q, 1) for i in range(6)) >= span - 1e-9


# ----------------------------------------------------------------------------------------------------------------------
# the chain hoist
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Hoist:
    """The chain hoist's sizes. Its own frame: **u** along what it runs on, v across, z from the point it hangs on, the
    hook's line through u = v = 0. The motor (or the trailing cable) is on the −u side, chain bag and pendant at +u."""
    kind: str = "CHAIN"
    q: float = 0.5
    head: float = 0.37                  # what it hangs on -> the hook's seat, the hook at its highest
    d: float = 0.005                    # the chain's wire
    falls: int = 1
    p: float = 0.0                      # two falls: at u = ±p
    a1: float = 0.028                   # the hook's seat diameter
    eye: float = 0.05                   # down to its body
    body: float = 0.2                   # the body's height
    gap: float = 0.03                   # the chain that is out with the hook at its highest
    buf: float = 0.02                   # the hook head: buffer, housing, and down to the hook's shank
    house: float = 0.05
    hu: float = 0.03                    # the head's half sizes
    hv: float = 0.03
    gu: float = 0.1                     # the gear case's half length, half width
    gv: float = 0.11
    motor: float = 0.17                 # the motor's length and radius
    rm: float = 0.07
    end: float = 0.3                    # the control box's end (+u)
    bag: tuple = (0.1, 0.22, 0.07, 0.15)   # the chain bag: u0, u1, half width, depth
    rw: float = 0.05                    # by hand: the hand chain's wheel, where its chain hangs (v)
    vh: float = 0.07
    u0: float = 0.27                    # how far it reaches to −u, to +u and to a side
    u1: float = 0.37
    v: float = 0.12

    @property
    def drop(self) -> float:
        """The chain's lower end -> the hook's seat."""
        return self.buf + self.house + 1.8 * self.a1

    @property
    def half(self) -> float:
        """The hook head's and the hook's reach round the plumb line."""
        return max(self.hu, self.hv, 1.5 * self.a1) + 0.01


def hoist(q: float, kind: str, lift: float = 3.0) -> Hoist:
    """The chain hoist for ``q`` tonnes; ``lift``: the way of its hook (its chain bag grows with it)."""
    r = math.sqrt(q)
    h = Hoist(kind=kind, q=q)
    h.falls = 1 if q <= 1.0 + 1e-9 else 2
    want = 5.0 * math.sqrt(q / h.falls / 0.5)
    h.d = next((w for w in _WIRES if w >= want - 0.25), _WIRES[-1]) / 1000.0
    h.a1 = round(max(0.018, 0.036 * q ** 0.33), 4)
    h.head = _between(_HEADROOM[kind], q)
    h.eye = round(0.038 + 0.013 * r, 4)
    h.buf = 0.0 if kind == "HAND" else round(0.014 + 0.006 * r, 4)
    if h.falls == 1:
        h.house = round(0.022 + 0.5 * h.a1, 4)
        h.hu = h.hv = round(0.85 * h.a1 + 0.004, 4)
    else:
        h.p = round(4.8 * h.d, 4)
        h.house = round(2.0 * h.p + 2.0 * h.d, 4)
        h.hu, h.hv = round(h.p + 2.6 * h.d, 4), round(2.5 * h.d + 0.012, 4)
    left = h.head - h.eye - h.drop                               # for the body and the chain that stays out
    h.body = round(min(left - (0.02 if kind == "CHAIN" else 0.012), 0.20 + 0.10 * r), 4)
    h.gap = round(left - h.body, 4)
    bw, b0 = round(0.10 + 0.035 * r, 3), round(h.half + 0.022, 3)
    deep = round(_clamp(0.09 + 0.022 * h.falls * lift * (h.d / 0.005), 0.11, 0.34), 3)
    if kind == "CHAIN":
        h.gu, h.gv = round(0.085 + 0.025 * r, 3), round(0.085 + 0.03 * r, 3)
        h.rm = round(min(0.42 * h.body, 0.77 * h.gv), 4)   # (its terminal box: 1.3 rm)
        h.motor = round(0.14 + 0.05 * r, 3)
        h.bag = (b0, round(b0 + bw, 3), round(0.055 + 0.02 * r, 3), deep)
        h.end = round(max(h.gu + 0.1 + 0.02 * r, h.bag[1] + 0.005), 3)
        h.u0, h.u1 = h.gu + h.motor + 0.005, h.end + 0.075
        h.v = max(h.gv + 0.012, h.half, h.bag[2]) + 0.004
    else:
        h.gu = round(0.5 * h.body, 4)                            # a round case; its shaft across what it runs on
        h.gv = round(0.035 + 0.02 * r, 4)
        h.rw = round(max(0.35 * h.body, 0.035), 4)
        h.vh = round(h.gv + 0.026, 4)
        h.bag = (b0, round(b0 + 0.8 * bw, 3), round(0.045 + 0.015 * r, 3), round(0.8 * deep, 3))
        h.end = h.bag[1]
        h.u0, h.u1 = max(h.gu, h.half) + 0.004, h.end + 0.012
        h.v = max(h.vh + 0.03, h.half, h.bag[2]) + 0.002
    return h


def on(s, h: Hoist, z: float) -> None:
    """The levels of a crane whose chain hoist hangs at ``z``, in the names every crane has (``workshop_crane.Sizes``): the
    chain takes the rope's place."""
    s.z_frame = z
    s.z_rope = z - h.eye - h.body                                # where the chain comes out of the hoist
    s.block_gap, s.block_drop = h.gap, h.drop
    s.hook_high = s.z_rope - h.gap - h.drop
    s.hook_a = h.a1
    s.hook_under = math.ceil(0.9 * h.a1 * 100.0 - 1e-9) / 100.0
    s.falls, s.rope_d = h.falls, h.d
    s.block_w, s.block_r = 2.0 * h.hv, h.hu
    s.seat_drop = h.drop - h.a1 / 2.0
    s.hoist = h


# ----------------------------------------------------------------------------------------------------------------------
# the trailing cable
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Feed:
    """The supply cable that hangs in ``n`` loops from carriers between the fixed point ``a`` and the point ``b`` that goes
    along ``way`` with the joint ``key`` ("trolley" or "bridge"); ``cable``: the cable's length in one loop."""
    key: str
    a: tuple
    b: tuple                            # at the joint's 0
    way: tuple
    n: int
    cable: float
    r: float = _CABLE

    @property
    def deep(self) -> float:
        """How far the loops hang down at most."""
        return SAG * self.cable + 0.01


PER = 10                                # pieces of the line in one loop
SIDES = 8


def feed_points(f: Feed, value: float = 0.0) -> np.ndarray:
    """The cable's line with the joint at ``value``: n · PER + 1 points. The Blender side's nodes draw the same."""
    a = np.asarray(f.a, dtype=float)
    d = np.asarray(f.b, dtype=float) + np.asarray(f.way, dtype=float) * value - a
    t = np.arange(f.n * PER + 1) / (f.n * PER)
    u = np.arange(f.n * PER + 1) % PER / PER
    w = float(np.linalg.norm(d)) / f.n
    sag = SAG * math.sqrt(max(f.cable ** 2 - w ** 2, 0.0)) + 0.01
    p = a + d * t[:, None]
    p[:, 2] -= sag * 4.0 * u * (1.0 - u)
    return p


def _loops(way: float) -> int:
    """How many loops for a way of so many metres."""
    return max(2, math.ceil(way / _clamp(0.42 + 0.07 * way, 0.45, 1.1) - 1e-9))


# ----------------------------------------------------------------------------------------------------------------------
# sizes
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class LightSizes(K.KindSizes):
    """The overhead crane's names (levels, hook, limits, parking) and what these kinds add. Lengths from the crane's
    origin; ``u``: along what the trolley runs on."""
    hoist: Hoist | None = None
    main: Track | None = None           # the track the trolley runs in
    rail_t: Track | None = None         # LIGHT: the tracks the bridge hangs from
    bar: float = 0.05                   # how far the hoist hangs under the track
    over: float = 0.15                  # LIGHT: how far the bridge goes past its tracks
    truck: float = 0.1                  # half a trolley's length in the track
    bridge_half: float = 0.12           # half the bridge's size along the tracks
    z_rb: float = 2.8                   # LIGHT: the hanging tracks' underside and top
    z_rt: float = 3.0
    z_top: float = 3.2                  # the highest point: the ceiling it hangs from, the frame's top
    beam_h: float = 0.12                # the frame's cross beams
    post: float = 0.1                   # its posts, half their base plates, y of a post's middle
    foot: float = 0.15
    y_post: float = 2.3
    stands: tuple = ()                  # x of the supports
    pendant_z: float = 1.05             # the pendant's lower end
    feeds: tuple = ()
    # gantry on castors
    castor: float = 0.125               # the wheel; the castors' height; the foot beam's section and half length
    z_foot: float = 0.17
    sill: float = 0.07
    deep: float = 0.55
    mast: float = 0.08                  # the outer tube of the mast, its top
    z_mast: float = 1.5


def sizes(c: Crane) -> LightSizes:
    """Every size of a crane of these kinds."""
    return {"LIGHT": _light_sizes, "MONORAIL": _monorail_sizes, "GANTRY_CASTORS": _castor_sizes}[c.kind](c)


def _base(c: Crane, z: float) -> tuple:
    """What all three begin with: (sizes, the hoist hanging about at ``z``)."""
    q = float(c.capacity_t)
    kind = c.hoist if c.hoist in ("CHAIN", "HAND") else "CHAIN"
    h = hoist(q, kind, max(0.3, z - _between(_HEADROOM[kind], q) - float(c.hook_low)))
    s = LightSizes()
    s.k, s.gauge, s.stop_x = 1.0, 0.0, 0.0
    return s, h


def _pendant_z(h0: float) -> float:
    return round(max(0.55, min(1.05, h0 - 1.0)), 3)


def _stands(length: float, bay: float, edge: float) -> tuple:
    return tuple(round(float(x), 4) for x in C._spaced(edge, max(length - edge, edge + 0.01), bay))


def _supports(c: Crane, s: LightSizes, z: float, top: Track) -> None:
    """Rods or a frame over a track whose top is at ``z``."""
    q, L = float(c.capacity_t), float(c.length)
    if c.supports == "COLUMNS":
        s.post = round(_clamp(0.06 + 0.02 * math.sqrt(q) + 0.012 * z, 0.08, 0.22), 2)
        s.foot = round(s.post / 2.0 + 0.055 + 0.02 * math.sqrt(q), 3)
        wide = 2.0 * s.y_post if c.kind == "LIGHT" else 1.6
        s.beam_h = round(_clamp((0.045 + 0.018 * math.sqrt(q)) * wide ** 0.75, 0.08, 0.34), 2)
        s.z_top = z + 0.03 + s.beam_h
        s.stands = _stands(L, float(c.bay), s.foot)
    else:
        s.z_top = z + 0.03 + float(c.hang)
        s.stands = _stands(L, float(c.bay), min(0.2, 0.2 * L))
    s.base = s.foot


def _light_sizes(c: Crane) -> LightSizes:
    q, span, h0, L = float(c.capacity_t), float(c.span), float(c.height), float(c.length)
    s, h = _base(c, h0 - 0.05)
    two = c.girders == 2
    m = s.main = track(span, q, 2 if two else 1)
    s.rail_t = track(float(c.bay) / 0.53, q, single=True)
    r = math.sqrt(q)
    s.gauge = round(max(0.3 + 0.12 * r, m.w + 0.16), 3) if two else 0.0
    s.bar = round((0.03 + 0.045 + 0.02 * r) if two else 0.032 + 0.008 * r, 4)       # two girders: a bar between them
    s.truck = round(_half(q, m), 3)
    s.z_gb, s.z_gt = h0, h0 + m.h
    s.girder_h, s.girder_bf, s.girder_bl, s.end_h = m.h, m.w, m.w, m.h
    on(s, h, h0 - s.bar)
    # ---- across: the trolley's way on the bridge, and how long the bridge is
    fed = h.kind == "CHAIN"
    tow = h.u0 + 0.05
    s.over = 0.14
    for _ in range(3):
        b = span / 2.0 + s.over
        n = _loops(2.0 * b) if fed else 0
        lo = -b + (0.05 + n * _BUNCH + tow if fed else 0.045 + max(s.truck, h.u0))
        hi = b - max(0.045 + s.truck, h.u1)
        short = max(lo + 0.16, 0.16 - hi, 0.0)
        if short <= 1e-9:
            break
        s.over = round(s.over + short + 0.002, 3)
    b = span / 2.0 + s.over
    s.girder_len = 2.0 * b
    # ---- along: the bridge on its tracks
    rt = s.rail_t
    wb = _half(q, rt)
    s.bridge_half = round(s.gauge / 2.0 + max(wb, m.w / 2.0 + 0.02), 3)
    wide = max(s.bridge_half, h.v)
    s.z_rb = s.z_gt + 0.06 + 0.006 * rt.size
    s.z_rt = s.z_rb + rt.h
    btow = wide + 0.05
    nb = _loops(L) if fed else 0
    s.park = round(0.05 + nb * _BUNCH + btow if fed else 0.05 + wide, 3)
    end = L - 0.05 - wide
    s.min_length = round(s.park + 0.05 + wide + 0.5, 2)
    s.y_post = round(b + 0.06 + 0.11, 3)
    _supports(c, s, s.z_rt, rt)
    s.y_post = round(b + 0.06 + s.post / 2.0, 3)
    s.pendant_z = _pendant_z(h0)
    s.limits = {"bridge": (0.0, max(0.0, end - s.park)), "trolley": (lo, hi),
                "hoist": (0.0, max(0.3, s.hook_high - float(c.hook_low)))}
    if fed:
        z = s.z_gb - 0.035
        x = s.park - (s.gauge / 2.0 if two else 0.0)
        s.feeds = (_feed("trolley", (x, -b + 0.05, z), (x, -tow, z), (0.0, 1.0, 0.0), n, hi - tow + b - 0.05),
                   _feed("bridge", (0.05, -span / 2.0, s.z_rb - 0.035), (s.park - btow, -span / 2.0, s.z_rb - 0.035),
                         (1.0, 0.0, 0.0), nb, max(end, s.park) - btow - 0.05))
    return s


def _half(q: float, t: Track) -> float:
    """Half the length of a trolley for ``q`` tonnes in the track ``t``: with room for its two wheels behind each other (a
    small load on a long bridge has the big track's wheels)."""
    return max(0.055 + 0.02 * math.sqrt(q) + 0.3 * t.wheel, t.wheel + 0.007)


def _feed(key, a, b, way, n, longest) -> Feed:
    return Feed(key, tuple(map(float, a)), tuple(map(float, b)), way, n, round(1.1 * max(longest, 0.2) / n, 4))


def _monorail_sizes(c: Crane) -> LightSizes:
    q, h0, L = float(c.capacity_t), float(c.height), float(c.length)
    s, h = _base(c, h0 - 0.05)
    m = s.main = s.rail_t = track(float(c.bay) / 0.53, q, single=True)
    r = math.sqrt(q)
    s.bar = round(0.032 + 0.008 * r, 4)
    s.truck = round(_half(q, m), 3)
    s.z_gb, s.z_gt = h0, h0 + m.h
    s.girder_h, s.girder_bf, s.girder_bl, s.end_h, s.girder_len = m.h, m.w, m.w, m.h, L
    s.z_rb, s.z_rt = s.z_gb, s.z_gt
    on(s, h, h0 - s.bar)
    fed = h.kind == "CHAIN"
    n, tow = (_loops(L), h.u0 + 0.05) if fed else (0, 0.0)
    s.park = round(0.05 + n * _BUNCH + tow if fed else 0.045 + max(s.truck, h.u0), 3)
    end = L - max(0.045 + s.truck, h.u1)
    s.min_length = round(s.park + L - end + 0.5, 2)
    s.y_post = 0.0
    _supports(c, s, s.z_gt, m)
    s.y_post = round(max(0.6, h.v + 0.35) + s.post / 2.0, 3)      # one row of posts, this far to the −y side
    s.pendant_z = _pendant_z(h0)
    s.limits = {"bridge": (0.0, 0.0), "trolley": (0.0, max(0.1, end - s.park)),
                "hoist": (0.0, max(0.3, s.hook_high - float(c.hook_low)))}
    if fed:
        z = s.z_gb - 0.035
        s.feeds = (_feed("trolley", (0.05, 0.0, z), (s.park - tow, 0.0, z), (1.0, 0.0, 0.0), n,
                         max(end, s.park + 0.1) - tow - 0.05),)
    return s


def _castor_sizes(c: Crane) -> LightSizes:
    q, span, h0, L = float(c.capacity_t), float(c.span), float(c.height), float(c.length)
    s, h = _base(c, h0 - 0.06)
    r = math.sqrt(q)
    need = (1.25 * q + 0.06) * 9.81 * span / 4.0 / 140.0 * 1000.0                          # cm³, the load at mid span
    _w, bh, bf, tw, tf = next((x for x in _SMALL + K._IPE if x[0] >= need and x[1] >= max(0.1, span / 34.0)), K._IPE[-1])
    s.girder, s.girder_h, s.girder_tw, s.girder_tf, s.end_h = "ROLLED", bh, tw, tf, bh
    s.girder_b = s.girder_bf = s.girder_bl = bf
    s.z_gb, s.z_gt, s.z_trail = h0, h0 + bh, h0 + tf
    flange_trolley(s, h, q)
    # ---- the side frames
    s.castor = 0.125 if q <= 0.5 else 0.16 if q <= 1.0 else 0.2
    s.z_foot = round(1.32 * s.castor + 0.008, 3)
    s.sill = round(0.055 + 0.02 * r, 3)
    s.deep = round(_clamp(0.3 * h0 - 0.05, 0.45, 1.3), 2)        # (1.1 m deep at 2 m high: the small one of the sheet)
    s.mast = round(0.065 + 0.022 * r + 0.004 * h0, 3)
    zs = s.z_foot + s.sill
    s.z_mast = round(zs + 0.62 * (h0 - 0.012 - zs), 3)
    s.over = round(max(0.12, 0.05 * span), 3)
    s.girder_len = span + 2.0 * (s.mast / 2.0 + s.over)
    s.bridge_half = round(s.deep + 0.62 * s.castor + 0.02, 3)
    wide = max(s.bridge_half, h.v)
    s.park = round(wide + 0.05, 3)
    s.min_length = round(2.0 * s.park + 0.5, 2)
    s.z_top = s.z_gt + 0.012
    s.z_rb = s.z_rt = s.z_gt
    s.foot = s.base = s.deep
    s.pendant_z = _pendant_z(h0)
    # ---- the trolley's way between the frames
    inner = span / 2.0 - max(s.mast / 2.0 + 0.02, s.sill / 2.0 + 0.05, 0.6 * s.castor)
    fed = h.kind == "CHAIN"
    n, tow = (_loops(span), h.u0 + 0.05) if fed else (0, 0.0)
    lo = -inner + (0.03 + n * _BUNCH + tow if fed else max(s.t_len / 2.0, h.u0) + 0.03)
    hi = inner - max(s.t_len / 2.0, h.u1) - 0.03
    s.limits = {"side": (-float(c.aside), float(c.aside)), "bridge": (0.0, max(0.0, L - 2.0 * s.park)), "trolley": (lo, hi),
                "hoist": (0.0, max(0.3, s.hook_high - float(c.hook_low)))}
    if fed:                                                      # the cable's own thin rail beside the beam
        x, z = s.park + bf / 2.0 + 0.05, s.z_gb - 0.02
        s.feeds = (_feed("trolley", (x, -inner + 0.03, z), (x, -tow, z), (0.0, 1.0, 0.0), n, hi - tow + inner - 0.03),)
    return s


def flange_trolley(s, h: Hoist, q: float) -> None:
    """A small push trolley on a beam's bottom flange with the hoist ``h`` under it: the names a rope hoist's trolley has."""
    r = math.sqrt(q)
    s.t_wheel_d = round(0.045 + 0.02 * r, 3)
    s.t_wheelbase = round(s.t_wheel_d + 0.035, 3)
    s.t_len = round(s.t_wheelbase + s.t_wheel_d + 0.03, 3)
    s.bar = round(0.03 + 0.008 * r, 4)
    on(s, h, s.z_gb - s.bar)


# ----------------------------------------------------------------------------------------------------------------------
# the choices
# ----------------------------------------------------------------------------------------------------------------------

_OWN = {"LIGHT": ("height", "hoist", "hang"), "MONORAIL": ("height", "hoist", "hang"),
        "GANTRY_CASTORS": ("height", "hoist", "aside")}
_SAID = {**K._SAID, "height": ("The track's height is", "m")}


def fitted(c: Crane) -> Crane:
    """The crane with every choice inside what is made (``workshop_crane.fitted`` for these kinds)."""
    z = Crane()
    o = C._cleaned(c)
    o.kind = c.kind
    first = START[c.kind]
    for k in ("capacity_t", "span", "height"):
        rng = RANGES[c.kind].get(k)
        if rng is None:                                          # (a single track has no span)
            setattr(o, k, getattr(z, k))
            continue
        v = _num(getattr(c, k), None)
        setattr(o, k, _clamp(first[k] if v is None else v, *rng))
    for k in C.KIND_FIELDS + C.LIGHT_FIELDS:
        if k not in _OWN[c.kind]:
            setattr(o, k, getattr(z, k))
    o.hoist = c.hoist if c.hoist in ("CHAIN", "HAND") else "CHAIN"
    if "hang" in _OWN[c.kind]:
        o.hang = _clamp(_num(c.hang, z.hang), *HANG)
    if "aside" in _OWN[c.kind]:
        o.aside = _clamp(_num(c.aside, z.aside), *ASIDE)
    if o.name == z.name:
        o.name = NAMES[c.kind]
    o.runway, o.walkway, o.control, o.remote = True, "AUTO", "PENDANT", True
    o.keep_free, o.brackets, o.bracket_out, o.pendant_at, o.rail_z = 0.0, (), 0.0, z.pendant_at, z.rail_z
    if c.kind != "LIGHT":
        o.girders = 1
    elif o.girders == 1 and not one_girder(o.capacity_t, o.span):
        o.girders = 2
    if c.kind == "GANTRY_CASTORS":
        o.supports, o.bay = "HALL", z.bay
    else:
        o.supports = "COLUMNS" if c.supports == "COLUMNS" else "HALL"
        o.bay = _clamp(_num(c.bay, first["bay"]), bay_least(o.supports), bay_most(o.capacity_t, o.supports))
    o.length = min(o.length, LENGTH)                             # (first: every support is counted in ``sizes``)
    for _ in range(3):                                           # (the trailing cable grows with the length)
        s = sizes(o)
        o.length = _clamp(o.length, s.min_length, LENGTH)
    s = sizes(o)
    short = s.hook_under + 0.3 - s.hook_high
    if short > 1e-9:
        o.height = K._up(o.height + short)
        s = sizes(o)
    o.hook_low = _clamp(o.hook_low, s.hook_under, s.hook_high - 0.3)
    return o


def problems(c: Crane) -> list[str]:
    """Plain sentences for choices outside what is made; [] = fine."""
    out = []
    for k, (a, b) in RANGES[c.kind].items():
        v = getattr(c, k)
        if not a - C.SAME <= v <= b + C.SAME:
            words, unit = _SAID[k]
            out.append(f"{words} {a:g} to {b:g} {unit} (not {v:g} {unit}).")
    if c.hoist not in ("CHAIN", "HAND"):
        out.append("This crane has a chain hoist, electric or by hand.")
    if c.kind == "LIGHT" and c.girders not in (1, 2):
        out.append("A crane has one or two girders.")
    if out:
        return out
    if c.kind == "LIGHT" and c.girders == 1 and not one_girder(c.capacity_t, c.span):
        far = max(reach(i, c.capacity_t, 1) for i in range(6))
        out.append(f"One girder is made to {far:.1f} m for {C.capacity_text(c.capacity_t)} (not {c.span:g} m): this crane "
                   "gets two." if far > 0.0 else f"One girder is not made for {C.capacity_text(c.capacity_t)}: this crane gets "
                   "two.")
    if c.kind != "GANTRY_CASTORS":
        most = bay_most(c.capacity_t, c.supports)
        least = bay_least(c.supports)
        if not least <= c.bay <= most + 1e-9:
            out.append(f"The supports stand {least:g} to {most:g} m apart for {C.capacity_text(c.capacity_t)} (not "
                       f"{c.bay:g} m).")
        if c.supports not in ("HALL", "COLUMNS"):
            out.append("The tracks hang from the ceiling or stand on their own frame.")
        if not HANG[0] <= c.hang <= HANG[1]:
            out.append(f"The rods are {HANG[0]:g} to {HANG[1]:g} m long (not {c.hang:g} m).")
    elif not ASIDE[0] <= c.aside <= ASIDE[1]:
        out.append(f"The gantry rolls {ASIDE[0]:g} to {ASIDE[1]:g} m to either side (not {c.aside:g} m).")
    if out:
        return out
    s = sizes(c)
    what = "way it rolls" if c.kind == "GANTRY_CASTORS" else "track"
    if c.length < s.min_length - 1e-9:
        out.append(f"The {what} is too short for this crane: at least {s.min_length:.2f} m (not {c.length:g} m).")
    elif c.length > LENGTH:
        out.append(f"The {what} is too long: at most {LENGTH:g} m (not {c.length:g} m).")
    short = s.hook_under + 0.3 - s.hook_high
    if short > 1e-9:
        out.append(f"The track's height is too small for this crane: at least {K._up(c.height + short):.2f} m (not "
                   f"{c.height:g} m).")
    elif c.hook_low > s.hook_high - 0.3 + 1e-9:
        out.append(f"The hook cannot stop that high: its highest point is {s.hook_high:.2f} m above the floor.")
    elif c.hook_low < s.hook_under - 1e-9:
        out.append(f"The hook cannot go that low: its seat stays {s.hook_under:.2f} m above the floor (the hook's own "
                   "body is under it).")
    return out


def height_under(c: Crane, ceiling: float) -> float:
    """The ``height`` that brings the crane's highest point just under a ceiling (or, hung, its rods up to it); may lie
    outside of what is made (``fitted`` says what is)."""
    c = C.fitted(c)
    return math.floor((c.height + float(ceiling) - sizes(c).z_top) * 1000.0 + 1e-6) / 1000.0


# ----------------------------------------------------------------------------------------------------------------------
# the rig
# ----------------------------------------------------------------------------------------------------------------------

def rig(c: Crane) -> list[dict]:
    """The joints (``workshop_crane.rig``): LIGHT bridge – trolley – hoist, MONORAIL trolley – hoist, GANTRY_CASTORS
    side – bridge – trolley – hoist."""
    s = sizes(c)
    x, z = s.park, s.z_gb
    along, across = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    out = []
    if c.kind == "GANTRY_CASTORS":
        out.append({"key": "side", "name": f"{c.name} sideways", "kind": "SLIDE", "moves": "runway", "on": "",
                    "origin": (x, 0.0, s.z_foot), "direction": across, "limits": s.limits["side"], "start": 0.0})
    if c.kind != "MONORAIL":
        out.append({"key": "bridge", "name": f"{c.name} {FIRST[c.kind]}", "kind": "SLIDE", "moves": "bridge", "on": "runway",
                    "origin": (x, 0.0, z), "direction": along, "limits": s.limits["bridge"], "start": 0.0})
    out += [{"key": "trolley", "name": f"{c.name} trolley", "kind": "SLIDE", "moves": "trolley", "on": "bridge",
             "origin": (x, 0.0, s.z_frame), "direction": along if c.kind == "MONORAIL" else across,
             "limits": s.limits["trolley"], "start": 0.0},
            {"key": "hoist", "name": f"{c.name} hoist", "kind": "SLIDE", "moves": "hook", "on": "trolley",
             "origin": (x, 0.0, s.z_rope - s.block_gap), "direction": (0.0, 0.0, -1.0), "limits": s.limits["hoist"],
             "start": 0.0}]
    return out


def hook_point(c: Crane, bridge: float = 0.0, trolley: float = 0.0, hoist: float = 0.0, side: float = 0.0) -> tuple:
    """The hook's seat in the crane's frame. A single track has no bridge (that value counts for nothing)."""
    s = sizes(c)
    if c.kind == "MONORAIL":
        return (s.park + trolley, 0.0, s.hook_high - hoist)
    return (s.park + bridge, trolley + (side if c.kind == "GANTRY_CASTORS" else 0.0), s.hook_high - hoist)


def joint_values(c: Crane, point, side: float = 0.0) -> tuple:
    """The values (bridge, trolley, hoist) that bring the hook's seat to ``point``, or as near as they get inside their
    limits; a gantry on castors stays where it was rolled to the side (``side``)."""
    s = sizes(c)
    x, y, z = (float(v) for v in point)
    lim = s.limits
    down = _clamp(s.hook_high - z, *lim["hoist"])
    if c.kind == "MONORAIL":
        return 0.0, _clamp(x - s.park, *lim["trolley"]), down
    y -= side if c.kind == "GANTRY_CASTORS" else 0.0
    return _clamp(x - s.park, *lim["bridge"]), _clamp(y, *lim["trolley"]), down


# ----------------------------------------------------------------------------------------------------------------------
# the room it needs
# ----------------------------------------------------------------------------------------------------------------------

def _low(s: LightSizes) -> float:
    """The lowest point of what the trolley takes along, but the hook: the pendant, or the hand chain and the bag."""
    h = s.hoist
    body = s.z_rope - 0.02 - h.bag[3]
    return min(body, s.pendant_z if h.kind == "CHAIN" else _hand_low(s))


def _hand_low(s: LightSizes) -> float:
    """The hand chain's lowest point: 0.6 m above the floor, higher in a very low room."""
    return round(min(0.6, 0.45 * s.z_rope), 3)


def envelope(c: Crane) -> K.KindEnvelope:
    """How far the crane reaches over its whole travel, from the sizes alone (``below`` / ``above``: past y = ∓span / 2; a
    single track's: past y = 0). A gantry on castors: with its way to either side."""
    c = C.fitted(c)
    s = sizes(c)
    L = float(c.length)
    frame = c.supports == "COLUMNS"
    if c.kind == "GANTRY_CASTORS":
        out = max(s.mast / 2.0 + s.over + 0.012, 0.62 * s.castor) + float(c.aside)
        x0 = s.park - max(s.bridge_half, s.hoist.v)
        return K.KindEnvelope(out, out, s.z_top, s.z_top, s.z_gb, x0, 2.0 * s.park - x0 + s.limits["bridge"][1])
    if c.kind == "LIGHT":
        side = s.over + 0.012
        if frame:
            side = max(side, s.y_post - c.span / 2.0 + s.foot)
        else:
            side = max(side, 0.075)
        low = up = side
    else:
        low = max(s.y_post + s.foot if frame else 0.0, s.hoist.v, 0.075)
        up = max(s.hoist.v, s.main.w / 2.0 + 0.012, 0.13 if frame else 0.075)
    x0 = -0.012 if not frame else min(-0.012, s.stands[0] - s.foot)
    return K.KindEnvelope(low, up, s.z_top, s.z_top, s.z_gb, x0, L - x0)


def zones(c: Crane) -> list:
    """The spaces the crane needs (``workshop_crane_kinds.zones``): every part, at every joint value, is inside one of
    them. Still: "tracks" (with rods or beams), "posts −y" / "posts +y" (a frame's; a single track's only −y). Moving:
    "girders" (bridge and trailing cable; a gantry on castors: "frame −y", "frame +y", "beam"), "trolley" (hoist, chain bag,
    pendant), "hoist" (the hook down to its lowest)."""
    c = C.fitted(c)
    s = sizes(c)
    e, h = envelope(c), s.hoist
    zone = K.Zone

    def rect(x0, x1, y0, y1):                                    # (a hair more: what ends right at the edge is inside)
        return K._rect(x0 - 0.002, x1 + 0.002, y0 - 0.002, y1 + 0.002)

    L, half = float(c.length), float(c.span) / 2.0
    frame = c.supports == "COLUMNS"
    (b0, b1), (t0, t1) = s.limits["bridge"], s.limits["trolley"]
    sag = max((f.a[2] - f.deep - f.r for f in s.feeds), default=s.z_gb)
    low_feed = min((f.a[2] - f.deep - f.r for f in s.feeds), default=s.z_gb)
    z_hook = float(c.hook_low) - s.hook_under - 0.002
    r = h.half + 0.01
    back = max(h.u0 + 0.06, s.truck + 0.005)                     # (behind the hook: the hoist with its bar, or the trolley)
    out = []
    if c.kind == "MONORAIL":
        out.append(zone("tracks", rect(e.x0, e.x1, -0.13 if not frame else -s.y_post, max(e.above, 0.13)),
                        min(s.z_gb - 0.022, low_feed - 0.005), s.z_top, False))
        if frame:
            out.append(zone("posts −y", rect(e.x0, e.x1, -s.y_post - s.foot, -s.y_post + s.foot), 0.0, s.z_top, False))
        out.append(zone("trolley", rect(s.park - back, s.park + t1 + max(h.u1, s.truck) + 0.005, -h.v, h.v),
                        _low(s) - 0.005, s.z_gt))
        out.append(zone("hoist", rect(s.park - r, s.park + t1 + r, -r, r), z_hook, s.z_gb))
        return out
    if c.kind == "LIGHT":
        out.append(zone("tracks", rect(e.x0, e.x1, -half - e.below, half + e.above), s.z_rb - 0.03, s.z_top, False))
        if frame:
            for name, a, b in (("posts −y", -s.y_post - s.foot, -s.y_post + s.foot),
                               ("posts +y", s.y_post - s.foot, s.y_post + s.foot)):
                out.append(zone(name, rect(e.x0, e.x1, a, b), 0.0, s.z_top, False))
        y = half + s.over + 0.013
        w = max(s.bridge_half, h.v) + 0.06
        out.append(zone("girders", rect(min(0.0, s.park - w), s.park + b1 + w, -y, y), min(s.z_gb, sag, low_feed) - 0.01,
                        s.z_rt))
        shift = 0.0
    else:
        shift = float(c.aside)
        w = s.bridge_half
        for name, sy in (("frame −y", -1.0), ("frame +y", 1.0)):
            near, far = half - max(s.mast / 2.0 + 0.02, s.sill / 2.0 + 0.05, 0.62 * s.castor) - 0.005 - shift, half + e.above
            a, b = sorted((sy * near, sy * far))
            out.append(zone(name, rect(s.park - w, s.park + b1 + w, a, b), 0.0, s.z_top))
        out.append(zone("beam", rect(s.park - 0.2, s.park + b1 + 0.2, -half - e.below, half + e.above),
                        min(s.z_gb, low_feed) - 0.01, s.z_top))
    v = max(h.v, s.gauge / 2.0 + s.main.w / 2.0 if s.main is not None else 0.0) + 0.005
    out.append(zone("trolley", rect(s.park - v, s.park + b1 + v, t0 - back - shift, t1 + max(h.u1, s.truck) + shift + 0.005),
                    _low(s) - 0.005, s.z_gt))
    out.append(zone("hoist", rect(s.park - r, s.park + b1 + r, t0 - r - shift, t1 + r + shift), z_hook, s.z_gb))
    return out


def remote_place(c: Crane) -> tuple:
    """These cranes have a pendant, no radio remote: a place on the floor beside the start of the track."""
    return 0.45, -(max(float(c.span) / 2.0, 0.8) + 0.4), 1.0


# ----------------------------------------------------------------------------------------------------------------------
# shapes: chain, tracks, trolleys
# ----------------------------------------------------------------------------------------------------------------------

def link(d: float, n: int = 12, m: int = 6) -> Mesh:
    """One link of a chain of wire ``d``: inside 3 d long and 1.35 d wide, its middle at the origin, long in z."""
    a = np.arange(n) * 2.0 * math.pi / n
    mid = np.stack((1.175 * d * np.cos(a), np.zeros(n), 1.175 * d * np.sin(a) + 0.825 * d * np.sign(np.round(np.sin(a), 9))),
                   axis=1)
    out_ = np.stack((np.cos(a), np.zeros(n), np.sin(a)), axis=1)
    b = np.arange(m) * 2.0 * math.pi / m
    v = (mid[:, None, :] + d / 2.0 * (np.cos(b)[None, :, None] * out_[:, None, :]
                                      + np.sin(b)[None, :, None] * np.array((0.0, 1.0, 0.0)))).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
    p, q = (i * m + j).ravel(), (i * m + (j + 1) % m).ravel()
    pn, qn = (((i + 1) % n) * m + j).ravel(), (((i + 1) % n) * m + (j + 1) % m).ravel()
    t = np.concatenate((np.stack((p, q, qn), axis=1), np.stack((p, qn, pn), axis=1)))
    return Mesh(v, t, True)


def _falls(piece: Piece, lines, d: float) -> Piece:
    """Straight falls of a chain as thin tubes, ``lines`` = [(top, low end), …]; ``piece.chain`` lets the Blender side draw
    links of the wire ``d`` instead. Each fall is 2 x 8 points: the upper ring, then the lower one."""
    n, r = 8, 1.1 * d
    th = np.arange(n) * 2.0 * math.pi / n
    o = np.stack((r * np.cos(th), r * np.sin(th), np.zeros(n)), axis=1)
    j, j1 = np.arange(n), (np.arange(n) + 1) % n
    k = np.arange(1, n - 1)
    tri = np.concatenate((np.stack((j, n + j, n + j1), axis=1), np.stack((j, n + j1, j1), axis=1),
                          np.stack((k * 0, k, k + 1), axis=1), n + np.stack((k * 0, k + 1, k), axis=1)))
    for top, low in lines:
        piece.add(Mesh(np.concatenate((o + top, o + low)), tri, True))
    piece.chain = {"d": d, "falls": len(lines)}
    return piece


def load_chain(h: Hoist, M) -> Piece:
    """The falls between the hoist and the hook at the rig's zero; ``moves``: the lower ends, which go down with the hook.
    (The piece is called as the rope's: what looks for a crane's rope finds it; ``title`` is what the user reads.)"""
    zt = -h.eye - h.body
    us = (0.0,) if h.falls == 1 else (-h.p, h.p)
    at = [(M @ (u, 0.0, zt, 1.0))[:3] for u in us]
    p = _falls(Piece("Hoist rope", "rope"), [(a, a - (0.0, 0.0, h.gap)) for a in at], h.d)
    p.title = "Load chain"
    p.moves = np.tile(np.arange(16) >= 8, len(at))
    return p


def section(t: Track) -> np.ndarray:
    """A track's outline (across, up from its underside), counter-clockwise: a hollow with a slot below the wheels run in, a
    waist and a head the clamps hold."""
    w, hc, g, a, hd = t.w / 2.0, t.hollow, t.slot / 2.0, t.wall, t.head / 2.0
    k, tf, e = 0.45 * a, 1.6 * a, 1.2 * a                         # half the waist's web, the head's flange, a bevel
    right = [(g, 0.0), (w - e, 0.0), (w, e), (w, hc - 2.0 * e), (w - 2.0 * e, hc), (k * 2.0, hc), (k * 2.0, t.h - tf),
             (hd, t.h - tf), (hd, t.h)]
    if t.rib:                                                    # the rib: a flat welded on at two thirds of the web
        z = hc + 0.55 * (t.h - tf - hc)
        right[6:6] = [(k * 2.0, z), (0.7 * hd, z), (0.7 * hd, z + tf), (k * 2.0, z + tf)]
    hollow = [(-g, a), (-w + a, a), (-w + a, hc - a - e), (-w + a + e, hc - a), (w - a - e, hc - a), (w - a, hc - a - e),
              (w - a, a), (g, a)]
    return np.array(right + [(-y, z) for y, z in right[::-1]] + hollow)


def _bar(t: Track, L: float) -> Mesh:
    """A track of the length ``L`` along +x from 0, its underside at z = 0."""
    return ext_x(section(t), 0.0, L, smooth_deg=20.0)


def _caps(t: Track, L: float) -> Mesh:
    """The covers on a track's two ends."""
    w = max(t.w, t.head) / 2.0 + 0.003
    o = _ccw(((-w, -0.003), (w, -0.003), (w, t.hollow), (t.head / 2.0 + 0.003, t.h + 0.003),
              (-t.head / 2.0 - 0.003, t.h + 0.003), (-w, t.hollow)))
    return join(ext_x(o, -0.012, 0.0), ext_x(o, L, L + 0.012))


def _truck(t: Track, half: float, drop: float) -> list:
    """A trolley in a track along x, its middle at x = 0, z from the track's underside: [(mesh, look)] – four wheels on the
    two lips and the plate that comes down through the slot to −``drop``."""
    d, tr = t.wheel, t.tread
    z = t.wall + d / 2.0 + TOUCH
    b = half - d / 2.0 - 0.004
    pl = t.slot / 2.0 - 0.004
    y = t.slot / 2.0 + tr / 2.0 + 0.0015
    out = [(box(-half, half, -pl, pl, -drop, t.wall + 0.72 * d, chamfer=0.002), "steel")]
    wheel = lathe(((0.0, -tr / 2.0), (d / 2.0 - 0.002, -tr / 2.0), (d / 2.0, -tr / 2.0 + 0.002), (d / 2.0, tr / 2.0 - 0.002),
                   (d / 2.0 - 0.002, tr / 2.0), (0.0, tr / 2.0)), 18)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            out.append((wheel.at(T(sx * b, sy * y, z) @ ALONG_Y), "rubber"))
        out.append((cyl(0.14 * d, -y - tr / 2.0 - 0.001, y + tr / 2.0 + 0.001, 10).at(T(sx * b, 0.0, z) @ ALONG_Y), "steel"))
    return out


def _clamp_on(t: Track, x: float, z: float, wide: float = 0.06, few: bool = False) -> Mesh:
    """The clamp round a track's head (along x; the track's top at ``z``): a plate over it and two claws under its edges."""
    hd, tf = t.head / 2.0, 1.6 * t.wall
    lo, hi = x - wide / 2.0, x + wide / 2.0
    m = [box(lo, hi, -hd - 0.016, hd + 0.016, z + 0.0003, z + 0.012, chamfer=0.0 if few else 0.002)]
    for sy in (-1.0, 1.0):
        a, b = sorted((sy * (hd + 0.001), sy * (hd + 0.016)))
        m.append(box(lo, hi, a, b, z - tf - 0.012, z + 0.001))
        a, b = sorted((sy * (hd - 0.014), sy * (hd + 0.002)))
        m.append(box(lo, hi, a, b, z - tf - 0.012, z - tf - 0.0005))
        if not few:
            m.append(ngon(0.0085, 6, z + 0.012, z + 0.02).to(x, sy * (hd + 0.004), 0.0))
    return join(*m)


def _put(piece: Piece, meshes, m) -> None:
    for mesh, look in meshes:
        piece.add(mesh.at(m), look)


# ----------------------------------------------------------------------------------------------------------------------
# shapes: the chain hoist
# ----------------------------------------------------------------------------------------------------------------------

def hoist_parts(h: Hoist, M, z_floor: float, pendant_z: float, hand_low: float) -> dict:
    """The hoist hanging on the point the matrix ``M`` puts at the origin (its u along M's x): {"trolley": [Piece …], "hook":
    …, "rope": …}. ``z_floor``: that point's height above the floor."""
    made = _electric(h, z_floor, pendant_z) if h.kind == "CHAIN" else _by_hand(h, z_floor, hand_low)
    head = _hook_head(h)
    chain = load_chain(h, M)
    for p in made + [head]:
        p._m = [m.at(M) for m in p._m]
    return {"trolley": made, "hook": [head], "rope": [chain]}


def _shackle(h: Hoist) -> Mesh:
    """The eye the hoist hangs with: a ring plate up to the pin at z = 0."""
    r = 0.012 + 0.006 * math.sqrt(h.q)
    t = 0.005 + 0.002 * math.sqrt(h.q)
    o = np.concatenate((((-1.5 * r, -h.eye - 0.004), (1.5 * r, -h.eye - 0.004)), arc(0.0, -r, r, 0.0, 180.0, 12)))
    return ext_y(_ccw(o), -t, t, smooth_deg=25.0)


def _bag(h: Hoist) -> Mesh:
    """The bag the slack chain lies in, with its rim."""
    u0, u1, w, deep = h.bag
    top = -h.eye - h.body - 0.014
    body = box(u0 + 0.004, u1 - 0.004, -w + 0.004, w - 0.004, top - deep, top, chamfer=0.018)
    return join(body, box(u0, u1, -w, w, top - 0.016, top - 0.002, chamfer=0.003))


def _bag_hangers(h: Hoist, look_z: float) -> Mesh:
    u0, u1, w, _deep = h.bag
    top = -h.eye - h.body - 0.014
    m = [box(u - 0.004, u + 0.004, sy * 0.5 * w - 0.008, sy * 0.5 * w + 0.008, top - 0.004, look_z)
         for u in (u0 + 0.014, u1 - 0.014) for sy in (-1.0, 1.0)]
    # the slack end of the chain, on its way into the bag
    m.append(cyl(1.1 * h.d, top - 0.003, look_z, 8).to((u0 + u1) / 2.0, 0.0, 0.0))
    return join(*m)


def _electric(h: Hoist, zf: float, pendant_z: float) -> list:
    """The electric chain hoist: gear case, finned motor, control box, chain bag, pendant."""
    zt, zb = -h.eye, -h.eye - h.body
    zm = (zt + zb) / 2.0
    case, drive, elec = Piece("Chain hoist", "trolley"), Piece("Hoist motor", "drive"), Piece("Hoist control", "cabinet")
    pen, bag = Piece("Pendant", "rubber"), Piece("Chain bag", "rubber")
    rc = min(0.32 * h.body, 0.055)
    case.add(ext_x(rounded(2.0 * h.gv, h.body, rc, 5) + (0.0, zm), -h.gu, h.gu, smooth_deg=30.0))
    lip = rounded(2.0 * h.gv + 0.012, h.body + 0.006, rc, 5) + (0.0, zm)
    for u in (-0.55 * h.gu, 0.55 * h.gu):                        # the case's two flanges
        case.add(ext_x(lip, u - 0.005, u + 0.005, smooth_deg=30.0))
    nut = ngon(0.006, 6, -0.005, 0.001)                          # four bolts in the end's corners, round the motor
    for y in (-1.0, 1.0):
        for z in (-1.0, 1.0):
            case.add(nut.at(T(-h.gu, y * (h.gv - 0.3 * rc - 0.012), zm + z * (h.body / 2.0 - 0.3 * rc - 0.012)) @ ALONG_X), "steel")
    case.add(_shackle(h), "steel")
    gu = (h.p if h.falls == 2 else 0.0) + 2.6 * h.d + 0.006      # the chain guide under the case
    case.add(box(-gu, gu, -2.6 * h.d - 0.006, 2.6 * h.d + 0.006, zb - 0.007, zb + 0.004, chamfer=0.003), "steel")
    pw = min(1.5 * h.gu, 2.0 * h.body)                           # the capacity plates
    ph = pw / 2.6
    for sy in (-1.0, 1.0):
        y = sy * (h.gv + 0.0005)
        a, b = sorted((y - sy * 0.003, y + sy * 0.0075))
        case.add(box(-pw / 2.0 - 0.004, pw / 2.0 + 0.004, a, b, zm - ph / 2.0 - 0.004, zm + ph / 2.0 + 0.004), "cabinet")
        case.add(plate_uv(-pw / 2.0, pw / 2.0, zm - ph / 2.0, zm + ph / 2.0, y + sy * 0.0082, sy), "plate")
    drive.add(C._motor(h.rm, h.motor, fins=16, n=18).at(T(-h.gu, 0.0, zm) @ R("y", -90.0)))
    u0, z0 = h.gu, zb + 0.12 * h.body
    elec.add(ext_x(rounded(1.84 * h.gv, 0.8 * h.body, 0.7 * rc, 4) + (0.0, zm), u0, u0 + 0.045 if h.end > u0 + 0.05 else h.end,
                   smooth_deg=30.0))
    elec.add(box(u0 + 0.004, h.end, -0.8 * h.gv, 0.8 * h.gv, z0, zt - 0.1 * h.body, chamfer=0.012))
    for i in range(4):                                           # its cooling ribs
        z = zm + (i - 1.5) * 0.12 * h.body
        elec.add(box(h.end - 0.002, h.end + 0.004, -0.55 * h.gv, 0.55 * h.gv, z - 0.003, z + 0.003), "drive")
    bag.add(_bag(h))
    bag.add(_bag_hangers(h, z0 + 0.004), "steel")
    # the pendant on its cable at the control box's end
    u, z1 = h.end + 0.034, pendant_z - zf
    pen.add(cyl(0.012, 0.0, 0.014, 12).at(T(h.end - 0.001, 0.0, z0 + 0.03) @ ALONG_X), "steel")
    down = arc(h.end + 0.012, z0 + 0.008, 0.022, 90.0, 0.0, 6)
    pen.add(tube([(h.end + 0.004, 0.0, z0 + 0.03)] + [(a, 0.0, b) for a, b in down] + [(u, 0.0, z1 + 0.29)], 0.0065, 8))
    pen.add(lathe(((0.0, z1 + 0.225), (0.022, z1 + 0.225), (0.0095, z1 + 0.29), (0.0, z1 + 0.29)), 12).to(u, 0.0, 0.0))
    pen.add(box(u - 0.03, u + 0.03, -0.028, 0.028, z1, z1 + 0.23, chamfer=0.008), "pendant")
    face = T(u + 0.03, 0.0, 0.0) @ ALONG_X
    for i in range(4):
        pen.add(cyl(0.01, 0.0, 0.006, 12).at(T(0.0, 0.0, z1 + 0.035 + 0.036 * i) @ face), "rubber")
    pen.add(cyl(0.013, 0.0, 0.011, 14, chamfer=0.003).at(T(0.0, 0.0, z1 + 0.195) @ face), "red")
    return [case, drive, elec, bag, pen]


def _by_hand(h: Hoist, zf: float, low: float) -> list:
    """The hand chain hoist: a round case with its covers, the hand chain's wheel in its cover, the hand chain, a small bag."""
    zb = -h.eye - h.body
    r = h.body / 2.0
    zc = zb + r
    case, bag, chain = Piece("Chain hoist", "trolley"), Piece("Chain bag", "rubber"), Piece("Hand chain", "steel")
    M = T(0.0, 0.0, zc) @ ALONG_Y                                # its shaft: across what it runs on
    case.add(lathe(((0.0, -h.gv), (0.62 * r, -h.gv), (0.9 * r, -0.62 * h.gv), (0.9 * r, -0.36 * h.gv), (r, -0.36 * h.gv),
                    (r, 0.36 * h.gv), (0.9 * r, 0.36 * h.gv), (0.9 * r, h.gv), (0.0, h.gv)), 32, smooth_deg=30.0).at(M))
    nut = ngon(0.0055, 6, 0.36 * h.gv - 0.001, 0.36 * h.gv + 0.005)
    case.add(copies(nut, [M @ R("z", 60.0 * i + 30.0) @ T(0.945 * r, 0.0, 0.0) for i in range(6)]), "steel")
    case.add(lathe(((0.0, -h.gv - 0.004), (0.3 * r, -h.gv - 0.004), (0.36 * r, -h.gv + 0.001), (0.0, -h.gv + 0.001)), 20)
             .at(M), "cabinet")
    rw = h.rw + 0.015                                            # the wheel's cover, open below
    v0, v1 = h.gv - 0.001, h.vh + 0.026
    case.add(lathe(((0.0, v0), (rw, v0), (rw, v1 - 0.006), (rw - 0.006, v1), (0.0, v1)), 28, smooth_deg=30.0).at(M))
    case.add(cyl(0.3 * rw, v1 - 0.001, v1 + 0.004, 16, chamfer=0.002).at(M), "steel")
    case.add(_shackle(h), "steel")
    gu = (h.p if h.falls == 2 else 0.0) + 2.4 * h.d + 0.004
    gv = min(2.4 * h.d + 0.004, 0.36 * h.gv + 0.01)
    case.add(box(-gu, gu, -gv, gv, zb - 0.005, zb + 0.35 * r, chamfer=0.003), "steel")
    pw = 0.9 * r                                                 # the capacity plate on the side without the wheel
    yp = -h.gv - 0.0045
    case.add(plate_uv(-pw / 2.0, pw / 2.0, zc - pw / 5.2, zc + pw / 5.2, yp, -1.0), "plate")
    bag.add(_bag(h))
    top = zb + 0.3 * r
    bag.add(_bag_hangers(h, top), "steel")
    bag.add(box(0.5 * r, h.bag[1] - 0.006, -0.012, 0.012, top - 0.004, top + 0.004), "steel")       # the arm it hangs on
    # the hand chain: two falls from the wheel, joined below by a round of links
    d = 0.0045
    z0 = low - zf + h.rw + 2.0 * d
    ztop = zc - math.sqrt(max(rw * rw - h.rw * h.rw, 1e-6)) - 0.001
    _falls(chain, [(np.array((sg * h.rw, h.vh, ztop)), np.array((sg * h.rw, h.vh, z0))) for sg in (-1.0, 1.0)], d)
    n = max(4, round(math.pi * h.rw / (PITCH * d)))
    one = link(d, 10, 5)
    turn = Piece("Hand chain's end", "steel")
    for i in range(n):
        a = 180.0 + 180.0 * (i + 0.5) / n
        x, z = h.rw * math.cos(math.radians(a)), z0 + h.rw * math.sin(math.radians(a))
        turn.add(one.at(T(x, h.vh, z) @ R("y", -a) @ R("z", 90.0 * (i % 2))))
    return [case, bag, chain, turn]


def _hook_head(h: Hoist) -> Piece:
    """The hook with what the chain ends in: a buffer and a swivel head, or a small block with the chain's wheel."""
    zt = -h.eye - h.body - h.gap                                 # the chain's lower end
    p = Piece("Hook block", "block")
    z1, z0 = zt - h.buf, zt - h.buf - h.house
    r = h.hu
    if h.falls == 1:
        if h.buf:
            p.add(lathe(((1.3 * h.d, z1 - 0.001), (0.8 * r, z1 - 0.001), (0.92 * r, z1 + 0.45 * h.buf), (0.8 * r, zt),
                         (1.3 * h.d, zt), (1.3 * h.d, z1 - 0.001)), 20, smooth_deg=50.0), "rubber")
        p.add(lathe(((0.0, z0), (0.62 * r, z0), (0.8 * r, z0 + 0.18 * h.house), (r, z0 + 0.4 * h.house),
                     (r, z1 - 0.12 * h.house), (0.88 * r, z1), (0.0, z1)), 24, smooth_deg=25.0))
        for sg in (-1.0, 1.0):                                   # the screws that hold its two halves
            m = T(0.0, 0.0, z0 + 0.62 * h.house) @ (ALONG_X if sg > 0 else R("y", -90.0))
            p.add(ngon(0.14 * r + 0.002, 6, 0.985 * r, r + 0.003).at(m), "steel")
    else:
        if h.buf:
            for sg in (-1.0, 1.0):
                p.add(lathe(((1.3 * h.d, z1 - 0.001), (2.3 * h.d, z1 - 0.001), (2.3 * h.d, zt), (1.3 * h.d, zt),
                             (1.3 * h.d, z1 - 0.001)), 16).to(sg * h.p, 0.0, 0.0), "rubber")
        zm = (z0 + z1) / 2.0
        p.add(ext_y(rounded(2.0 * h.hu, h.house, 0.42 * h.house, 7) + (0.0, zm), -h.hv, h.hv, smooth_deg=30.0))
        for sg in (-1.0, 1.0):
            m = T(0.0, sg * h.hv, zm) @ (ALONG_Y if sg > 0 else R("x", 90.0))
            p.add(C._cover(0.55 * h.p, 0.005, bolts=4).at(m), "steel")
            for u in (-0.72 * h.hu, 0.72 * h.hu):
                p.add(ngon(0.006, 6, 0.0, 0.005).at(T(u, 0.0, 0.0) @ m), "steel")
    hook, latch = C._hook(h.a1, 16)
    p.add(hook.to(0.0, 0.0, z0), "hook")
    p.add(latch.to(0.0, 0.0, z0), "steel")
    return p


# ----------------------------------------------------------------------------------------------------------------------
# shapes: the trailing cable
# ----------------------------------------------------------------------------------------------------------------------

def cable(f: Feed, name: str, carrier: Mesh, clip: Mesh) -> list:
    """The cable's two pieces: the loops, and what they hang from (``carrier`` / ``clip``: one of them with the cable's
    point at the origin; the first is fixed)."""
    line = Piece(name, "rubber")
    line.add(tube(feed_points(f), f.r, SIDES))
    line.feed = f
    hold = Piece(f"{name} carriers", "drive")
    a, b = np.asarray(f.a, dtype=float), np.asarray(f.b, dtype=float)
    share = []
    for i in range(f.n + 1):
        m = clip if i == 0 else carrier
        hold.add(m.to(*(a + (b - a) * i / f.n)))
        share.append(np.full(len(m.v), i / f.n))
    hold.carry = {"key": f.key, "share": np.concatenate(share)}
    return [line, hold]


def _carrier(t: Track, turn: float, few: bool = False) -> tuple:
    """(a carrier that runs in the track, the fixed clip at the track's end) – the cable lies 35 mm under the track."""
    z = 0.035
    w = t.w / 2.0 - t.wall - 0.004
    g = t.slot / 2.0 - 0.005
    sad = ext_y(_ccw(np.concatenate((arc(0.0, 0.0, 0.013, 0.0, 180.0, 4 if few else 8),
                                     arc(0.0, 0.0, 0.0048, 180.0, 0.0, 4 if few else 6)))), -0.009, 0.009,
                smooth_deg=40.0)
    stem = box(-0.006, 0.006, -g, g, 0.0115, z + t.wall + 0.012)
    top = z + t.wall + 0.0006
    run = join(box(-0.013, 0.013, -w, w, top + 0.002, top + 0.016, chamfer=0.0 if few else 0.002),
               *[cyl(0.0085, -0.006, 0.006, 8 if few else 12).at(T(0.0, sy * (w - 0.008), top + 0.0085) @ ALONG_Y) for sy in (-1.0, 1.0)])
    m = R("z", turn)
    return join(sad, stem, run).at(m), join(sad, stem, box(-0.013, 0.013, -t.slot / 2.0 - 0.008, t.slot / 2.0 + 0.008, z - 0.006, z - 0.0003)
                                            ).at(m)


# ----------------------------------------------------------------------------------------------------------------------
# shapes: what carries the tracks
# ----------------------------------------------------------------------------------------------------------------------

def _rods(s: LightSizes, t: Track, z: float, ys, piece: Piece) -> None:
    """Clamps, rods and ceiling plates over the tracks at ``ys`` whose top is at ``z``."""
    top, few = s.z_top, _few(s)
    for x in s.stands:
        for y in ys:
            Y = T(0.0, y, 0.0)
            piece.add(_clamp_on(t, x, z, few=few).at(Y), "steel")
            piece.add(cyl(0.006, z + 0.012, top - 0.008, 6 if few else 10).to(x, y, 0.0), "steel")
            piece.add(ngon(0.0105, 6, z + 0.012, z + 0.022).to(x, y, 0.0), "steel")
            zn = min(top - 0.03, z + 0.05 + 0.4 * (top - z))     # the nut that sets the height
            if zn > z + 0.045:
                piece.add(ngon(0.0105, 6, zn - 0.02, zn).to(x, y, 0.0), "steel")
            piece.add(box(x - 0.06, x + 0.06, y - 0.06, y + 0.06, top - 0.01, top, chamfer=0.0 if few else 0.002))
            for sx in (-1.0, 1.0):
                piece.add(ngon(0.009, 6, top - 0.018, top - 0.01).to(x + sx * 0.04, y, 0.0), "steel")


def _few(s: LightSizes) -> bool:
    """A long row of supports is drawn with fewer edges (the ``BUDGET``)."""
    return len(s.stands) > 8


def _post(x: float, y: float, w: float, foot: float, z1: float, out: Piece, few: bool = False) -> None:
    """A square post on its base plate with four anchors and gussets."""
    out.add(box(x - foot, x + foot, y - foot, y + foot, 0.0, 0.014, chamfer=0.0 if few else 0.003))
    out.add(prism_z(rounded(w, w, 0.12 * w, 1 if few else 3), 0.013, z1).to(x, y, 0.0))
    g = foot - w / 2.0 - 0.012
    tri = _ccw(((w / 2.0 - 0.003, 0.013), (w / 2.0 + g, 0.013), (w / 2.0 + g, 0.024), (w / 2.0 + 0.012, 0.013 + 1.7 * g),
                (w / 2.0 - 0.003, 0.013 + 1.7 * g)))
    for a in range(0, 360, 90):
        out.add(ext_y(tri, -0.004, 0.004).at(T(x, y, 0.0) @ R("z", a)))
    e = foot - 0.03
    out.add(copies(ngon(0.0115, 6, 0.014, 0.026) if few else K.join_anchor(0.012, 0.014), [T(x + sx * e, y + sy * e, 0.0) for sx in (-1, 1) for sy in (-1, 1)]), "steel")


def prism_z(outline, z0: float, z1: float) -> Mesh:
    return C.prism(outline, z0, z1, smooth_deg=30.0)


def _light_frame(c: Crane, s: LightSizes) -> Piece:
    """The frame of a light crane: posts with cross beams from side to side, a tube along the posts' tops with braces, the
    tracks clamped under the cross beams."""
    p, few = Piece("Frame", "structure"), _few(s)
    z0, z1, w = s.z_rt + 0.03, s.z_top, s.post
    y = s.y_post
    bw = round(min(w, 0.55 * s.beam_h + 0.03), 3)
    for x in s.stands:
        for sy in (-1.0, 1.0):
            _post(x, sy * y, w, s.foot, z1 - 0.006, p, few)
            p.add(box(x - w / 2.0 - 0.002, x + w / 2.0 + 0.002, sy * y - w / 2.0 - 0.002, sy * y + w / 2.0 + 0.002, z1 - 0.006, z1))
        inner = y - w / 2.0
        p.add(ext_y(C.i_outline(s.beam_h, bw, 0.006, 0.009) + (x, z0), -inner + 0.009, inner - 0.009))
        for sy in (-1.0, 1.0):                                   # its end plates, bolted to the posts
            a, b = sorted((sy * (inner - 0.01), sy * (inner + 0.001)))
            p.add(box(x - bw / 2.0 - 0.006, x + bw / 2.0 + 0.006, a, b, z0 - 0.006, z1 - 0.007))
            for zz in (z0 + 0.25 * s.beam_h, z0 + 0.75 * s.beam_h) if not few else ():
                for sx in (-1.0, 1.0):
                    m = T(x + sx * bw * 0.3, sy * (inner - 0.01), zz) @ (ALONG_Y if sy < 0 else R("x", 90.0))
                    p.add(ngon(0.009, 6, 0.0, 0.007).at(m), "steel")
            m = T(0.0, sy * c.span / 2.0, 0.0)
            p.add(_clamp_on(s.rail_t, x, s.z_rt, few=few).at(m), "steel")
            p.add(box(x - 0.03, x + 0.03, -0.035, 0.035, s.z_rt + 0.012, z0 + 0.0005).at(m), "steel")
    t = round(0.7 * w, 3)
    zt = z1 - 0.012 - t / 2.0
    for xa, xb in zip(s.stands, s.stands[1:]):
        for sy in (-1.0, 1.0):
            a, b = xa + w / 2.0, xb - w / 2.0
            if b - a < 0.2:
                continue
            p.add(box(a - 0.001, b + 0.001, sy * y - t / 2.0, sy * y + t / 2.0, zt - t / 2.0, zt + t / 2.0, chamfer=0.0 if few else 0.006))
            k = min(0.45, 0.35 * (b - a))
            for x0, sg in ((a, 1.0), (b, -1.0)):                 # the braces
                p.add(tube(((x0 - sg * 0.004, sy * y, zt - t / 2.0 - k), (x0 + sg * k, sy * y, zt - t / 2.0 + 0.004)), 0.32 * t, 6 if few else 12))
    return p


def _single_posts(c: Crane, s: LightSizes) -> Piece:
    """A single track's posts: a row on the −y side, an arm from each over the track, braced."""
    p, few = Piece("Posts", "structure"), _few(s)
    z0, z1, w = s.z_rt + 0.03, s.z_top, s.post
    y = -s.y_post
    bw = round(min(w, 0.55 * s.beam_h + 0.03), 3)
    for x in s.stands:
        _post(x, y, w, s.foot, z1 - 0.006, p, few)
        p.add(box(x - w / 2.0 - 0.002, x + w / 2.0 + 0.002, y - w / 2.0 - 0.002, y + w / 2.0 + 0.002, z1 - 0.006, z1))
        p.add(box(x - bw / 2.0, x + bw / 2.0, y + w / 2.0 - 0.001, 0.1, z0, z1 - 0.007, chamfer=0.004))
        k = min(0.22, 0.5 * (s.y_post - w / 2.0) - s.main.w / 4.0)
        p.add(tube(((x, y + w / 2.0 - 0.004, z0 - k), (x, y + w / 2.0 + k, z0 + 0.004)), 0.3 * bw, 12))
        p.add(_clamp_on(s.main, x, s.z_rt, few=few), "steel")
        p.add(box(x - 0.03, x + 0.03, -0.035, 0.035, s.z_rt + 0.012, z0 + 0.0005), "steel")
    return p


# ----------------------------------------------------------------------------------------------------------------------
# the kinds
# ----------------------------------------------------------------------------------------------------------------------

def _stop(t: Track) -> Mesh:
    """A rubber stop in a track's slot, its middle at x = 0."""
    g = t.slot / 2.0 - 0.003
    return join(box(-0.012, 0.012, -g, g, -0.02, t.wall + 0.5 * t.wheel), box(-0.012, 0.012, -t.slot / 2.0 - 0.008,
                                                                              t.slot / 2.0 + 0.008, -0.0205, -0.0005))


def _tow(c: Crane, s: LightSizes) -> Mesh:
    """The bar that takes the trailing cable along: from the trolley's plate to the last carrier, close under the track."""
    return box(-s.hoist.u0 - 0.0435, -s.truck + 0.004, -0.004, 0.004, -0.016, -0.006)


def _light_parts(c: Crane, s: LightSizes) -> dict:
    h, m, rt = s.hoist, s.main, s.rail_t
    span, L, b = float(c.span), float(c.length), s.girder_len / 2.0
    tracks, ends = Piece("Tracks", "structure"), Piece("Track ends", "rubber")
    for sy in (-1.0, 1.0):
        at = T(0.0, sy * span / 2.0, s.z_rb)
        tracks.add(_bar(rt, L).at(at))
        ends.add(_caps(rt, L).at(at))
        ends.add(_stop(rt).at(at @ T(L - 0.03, 0.0, 0.0)), "red")
        if sy > 0 or not s.feeds:
            ends.add(_stop(rt).at(at @ T(0.03, 0.0, 0.0)), "red")
    runway = [tracks, ends]
    if c.supports == "COLUMNS":
        runway.append(_light_frame(c, s))
    else:
        hang = Piece("Suspension", "structure")
        _rods(s, rt, s.z_rt, (-span / 2.0, span / 2.0), hang)
        runway.append(hang)
    # ---- the bridge
    girder, trucks = Piece("Girders", "paint"), Piece("Bridge trolleys", "steel")
    xs = (-s.gauge / 2.0, s.gauge / 2.0) if c.girders == 2 else (0.0,)
    half = _half(c.capacity_t, rt)
    if c.girders == 2:
        half = min(half, s.gauge / 2.0 - 0.01)
    for x in xs:
        G = T(s.park + x, 0.0, s.z_gb) @ R("z", 90.0)
        girder.add(_bar(m, 2.0 * b).at(G @ T(-b, 0.0, 0.0)))
        girder.add(_caps(m, 2.0 * b).at(G @ T(-b, 0.0, 0.0)), "rubber")
        for sy in (-1.0, 1.0):
            if sy > 0 or not s.feeds:
                girder.add(_stop(m).at(G @ T(sy * (b - 0.03), 0.0, 0.0)), "red")
            Y = T(s.park + x, sy * span / 2.0, s.z_rb)
            _put(trucks, _truck(rt, half, 0.022), Y)
            trucks.add(cyl(0.009, s.z_gt + 0.012 - s.z_rb, -0.02, 12).at(Y), "steel")
            trucks.add(ngon(0.015, 6, s.z_gt + 0.012 - s.z_rb, s.z_gt + 0.024 - s.z_rb).at(Y), "steel")
            trucks.add(_clamp_on(m, sy * span / 2.0, m.h).at(G), "steel")
    if c.girders == 2:                                           # the spacers at the bridge's ends, over its girders
        for sy in (-1.0, 1.0):
            y = sy * (b - 0.05)
            girder.add(box(s.park - s.gauge / 2.0 - m.head / 2.0, s.park + s.gauge / 2.0 + m.head / 2.0, y - 0.025, y + 0.025,
                           s.z_gt, s.z_gt + 0.02, chamfer=0.003))
    pw = _clamp(1.6 * m.h, 0.12, 0.42)                           # the capacity plates on the outer girders' sides
    ph = pw / 2.6
    zp = s.z_gb + 0.5 * m.hollow
    ph = min(ph, 0.72 * m.hollow)
    pw = 2.6 * ph
    for sx in (-1.0, 1.0):
        x = s.park + sx * (s.gauge / 2.0 + m.w / 2.0)
        P = T(x, 0.0, 0.0) @ R("z", 90.0 * sx)                   # (its face, local −y, looks away from the crane's middle)
        girder.add(box(-pw / 2.0 - 0.005, pw / 2.0 + 0.005, -0.0025, 0.0005, zp - ph / 2.0 - 0.005, zp + ph / 2.0 + 0.005).at(P),
                   "cabinet")
        girder.add(plate_uv(-pw / 2.0, pw / 2.0, zp - ph / 2.0, zp + ph / 2.0, -0.003, -1.0).at(P), "plate")
    bridge = [girder, trucks]
    # ---- the trolley and the hoist under it
    car = Piece("Trolley frame", "trolley")
    G = T(s.park, 0.0, s.z_gb) @ R("z", 90.0)
    if c.girders == 2:
        z1 = -0.028
        bar = s.bar - 0.03 - 0.008                               # the bar between the two trolleys, over the eye
        for x in xs:
            _put(car, _truck(m, s.truck, 0.03), G @ T(0.0, -x, 0.0))
        e = s.gauge / 2.0 + 0.03
        car.add(box(-0.03, 0.03, -e, e, z1 - bar, z1, chamfer=0.004).at(G))
        car.add(_eye_plate(h).at(G @ T(0.0, 0.0, -s.bar)), "steel")
        tow_y = s.gauge / 2.0
    else:
        _put(car, _truck(m, s.truck, s.bar - 0.012), G)
        car.add(_eye_plate(h).at(G @ T(0.0, 0.0, -s.bar)), "steel")
        tow_y = 0.0
    made = hoist_parts(h, G @ T(0.0, 0.0, -s.bar), s.z_frame, s.pendant_z, _hand_low(s))
    out = {"runway": runway, "bridge": bridge, "trolley": [car] + made["trolley"], "hook": made["hook"], "rope": made["rope"]}
    if s.feeds:
        car.add(_tow(c, s).at(G @ T(0.0, tow_y, 0.0)), "steel")
        out["bridge"] = bridge + cable(s.feeds[0], "Bridge cable", *_carrier(m, 90.0))
        w = max(s.bridge_half, h.v) + 0.05
        trucks.add(box(s.park - w + 0.0065, s.park + xs[0] - half + 0.004, -span / 2.0 - 0.004, -span / 2.0 + 0.004, s.z_rb - 0.016,
                       s.z_rb - 0.006), "steel")
        out["runway"] = runway + cable(s.feeds[1], "Track cable", *_carrier(rt, 0.0, s.feeds[1].n > 16))
    return out


def _eye_plate(h: Hoist) -> Mesh:
    """The two cheeks and the pin the hoist's eye hangs on (z = 0: where the hoist hangs)."""
    r = 0.012 + 0.006 * math.sqrt(h.q)
    t = 0.005 + 0.002 * math.sqrt(h.q)
    o = _ccw(np.concatenate((((1.4 * r, 0.014), (-1.4 * r, 0.014)), arc(0.0, -r, 1.4 * r, 180.0, 360.0, 10))))
    m = []
    for sy in (-1.0, 1.0):
        a, b = sorted((sy * (t + 0.001), sy * (t + 0.006)))
        m.append(ext_y(o, a, b, smooth_deg=25.0))
    m.append(box(-1.4 * r, 1.4 * r, -t - 0.006, t + 0.006, 0.006, 0.014))
    m.append(cyl(0.45 * r, -t - 0.012, t + 0.012, 12).at(T(0.0, 0.0, -r) @ ALONG_Y))
    return join(*m)


def _monorail_parts(c: Crane, s: LightSizes) -> dict:
    h, m, L = s.hoist, s.main, float(c.length)
    at = T(0.0, 0.0, s.z_gb)
    bar, ends = Piece("Track", "paint"), Piece("Track ends", "rubber")
    bar.add(_bar(m, L).at(at))
    ph = 0.72 * m.hollow
    pw, zp, xp = 2.6 * ph, s.z_gb + 0.5 * m.hollow, L / 2.0
    for sy in (-1.0, 1.0):
        y = sy * m.w / 2.0
        a, b = sorted((y - sy * 0.0005, y + sy * 0.0025))
        bar.add(box(xp - pw / 2.0 - 0.005, xp + pw / 2.0 + 0.005, a, b, zp - ph / 2.0 - 0.005, zp + ph / 2.0 + 0.005), "cabinet")
        bar.add(plate_uv(xp - pw / 2.0, xp + pw / 2.0, zp - ph / 2.0, zp + ph / 2.0, y + sy * 0.003, sy), "plate")
    ends.add(_caps(m, L).at(at))
    for x in (0.03, L - 0.03) if not s.feeds else (L - 0.03,):
        ends.add(_stop(m).at(at @ T(x, 0.0, 0.0)), "red")
    if c.supports == "COLUMNS":
        still = [_single_posts(c, s)]
    else:
        hang = Piece("Suspension", "structure")
        _rods(s, m, s.z_rt, (0.0,), hang)
        still = [hang]
    car = Piece("Trolley frame", "trolley")
    G = T(s.park, 0.0, s.z_gb)
    _put(car, _truck(m, s.truck, s.bar - 0.012), G)
    car.add(_eye_plate(h).at(G @ T(0.0, 0.0, -s.bar)), "steel")
    made = hoist_parts(h, G @ T(0.0, 0.0, -s.bar), s.z_frame, s.pendant_z, _hand_low(s))
    lines = [bar, ends]
    if s.feeds:
        car.add(_tow(c, s).at(G), "steel")
        lines += cable(s.feeds[0], "Track cable", *_carrier(m, 0.0, s.feeds[0].n > 16))
    return {"runway": still, "bridge": lines, "trolley": [car] + made["trolley"], "hook": made["hook"], "rope": made["rope"]}


def flange_trolley_parts(s, h: Hoist, M, pendant_z: float, hand_low: float) -> dict:
    """The push trolley on a beam's bottom flange and the hoist under it: M puts the beam's underside over the hook's line
    at the origin, x along the beam."""
    car = Piece("Trolley frame", "trolley")
    d, wb = s.t_wheel_d, s.t_wheelbase
    bl, tf = s.girder_bl / 2.0, s.girder_tf
    tread = min(0.03, 0.55 * (bl - s.girder_tw / 2.0))
    zw = tf + d / 2.0 + TOUCH
    xp = bl + 0.012                                              # the side plates run past the flange's edges
    top, low = tf + d + 0.012, -s.bar + 0.012
    side = rounded(s.t_len, top - low, 0.02, 3) + (0.0, (top + low) / 2.0)
    wheel = lathe(((0.0, -tread / 2.0), (d / 2.0 - 0.003, -tread / 2.0), (d / 2.0, -tread / 2.0 + 0.003), (d / 2.0, tread / 2.0),
                   (0.0, tread / 2.0)), 20, smooth_deg=25.0)
    for sy in (-1.0, 1.0):
        a, b = sorted((sy * xp, sy * (xp + 0.006)))
        car.add(ext_y(side, a, b, smooth_deg=30.0))
        for sx in (-1.0, 1.0):
            m = T(sx * wb / 2.0, sy * (bl - tread / 2.0), zw) @ (ALONG_Y if sy > 0 else R("x", 90.0))
            car.add(wheel.at(m), "steel")
            car.add(cyl(0.2 * d, tread / 2.0 - 0.001, tread / 2.0 + 0.0125, 12).at(m), "steel")
            car.add(ngon(0.24 * d, 6, tread / 2.0 + 0.0175, tread / 2.0 + 0.025).at(m), "steel")
    for x in (-0.3 * s.t_len, 0.3 * s.t_len):                    # the spacer bars under the flange
        car.add(cyl(0.007, -xp - 0.012, xp + 0.012, 12).at(T(x, 0.0, -0.5 * s.bar) @ ALONG_Y), "steel")
    car.add(box(-0.3 * s.t_len, 0.3 * s.t_len, -xp - 0.001, xp + 0.001, -s.bar + 0.012, -s.bar + 0.02), "steel")
    car.add(_eye_plate(h).at(T(0.0, 0.0, -s.bar)), "steel")
    car._m = [m.at(M) for m in car._m]
    made = hoist_parts(h, M @ T(0.0, 0.0, -s.bar), s.z_frame, pendant_z, hand_low)
    made["trolley"].insert(0, car)
    return made


def side_cable(s, f: Feed, name: str, turn: float, off: float, L0: float, L1: float, M) -> list:
    """A trailing cable beside a beam: the thin rail it runs on (along x from ``L0`` to ``L1``, ``off`` beside the beam's
    middle, the matrix ``M`` as for ``flange_trolley_parts``) on its brackets, and the cable's pieces."""
    rail = Piece(f"{name} rail", "deck")
    g = s.girder_bl / 2.0
    sg = 1.0 if off > 0 else -1.0
    rail.add(box(L0, L1, off - 0.004, off + 0.004, 0.012, 0.034).at(M))
    for x in C._spaced(L0 + 0.04, L1 - 0.04, 1.2):
        a, b = sorted((sg * (g - 0.012), off + sg * 0.004))
        rail.add(box(x - 0.012, x + 0.012, a, b, s.girder_h, s.girder_h + 0.004).at(M))
        a, b = sorted((off + sg * 0.004, off + sg * 0.008))
        rail.add(box(x - 0.012, x + 0.012, a, b, 0.014, s.girder_h + 0.004).at(M))
    sad = ext_y(_ccw(np.concatenate((arc(0.0, 0.0, 0.013, 0.0, 180.0, 8), arc(0.0, 0.0, 0.0048, 180.0, 0.0, 6)))), -0.009, 0.009,
                smooth_deg=40.0)
    # one ear beside the rail, on the side the brackets are not, and a roller on the rail's top
    ear, roll = sorted((-sg * 0.009, -sg * 0.006)), sorted((-sg * 0.0065, sg * 0.003))
    run = join(sad, box(-0.011, 0.011, *ear, 0.011, 0.068),
               cyl(0.0095, *roll, 12).at(T(0.0, 0.0, 0.0545 + 0.0095) @ ALONG_Y))
    clip = join(sad, box(-0.011, 0.011, -0.009, 0.009, 0.011, 0.0317))
    m = R("z", turn)
    return [rail] + cable(f, name, run.at(m), clip.at(m))


def _castor(d: float, z1: float) -> list:
    """A swivel castor with its brake: the wheel on the floor, its plate's top at ``z1``: [(mesh, look)]; it trails to −x."""
    r, w = d / 2.0, 0.26 * d
    x = -0.18 * d
    zw = r
    out = [(lathe(((0.0, -w / 2.0), (0.7 * r, -w / 2.0), (0.7 * r, -0.4 * w), (0.96 * r, -w / 2.0), (r, -0.3 * w), (r, 0.3 * w),
                   (0.96 * r, w / 2.0), (0.7 * r, 0.4 * w), (0.7 * r, w / 2.0), (0.0, w / 2.0)), 28, smooth_deg=30.0)
            .at(T(x, 0.0, zw) @ ALONG_Y), "rubber")]
    ft = 0.004
    zf = d + 0.012
    cheek = _ccw(((x - 0.2 * d, zw - 0.12 * d), (x + 0.2 * d, zw - 0.12 * d), (0.3 * d, zf), (-0.42 * d, zf)))
    for sy in (-1.0, 1.0):
        a, b = sorted((sy * (w / 2.0 + 0.004), sy * (w / 2.0 + 0.004 + ft)))
        out.append((ext_y(cheek, a, b), "deck"))
        m = T(x, sy * (w / 2.0 + 0.004 + ft), zw) @ (ALONG_Y if sy > 0 else R("x", 90.0))
        out.append((ngon(0.075 * d, 6, 0.0, 0.006).at(m), "steel"))
    out += [(cyl(0.09 * r, -w / 2.0 - 0.004, w / 2.0 + 0.004, 10).at(T(x, 0.0, zw) @ ALONG_Y), "steel"),
            (box(-0.42 * d, 0.3 * d, -w / 2.0 - 0.004 - ft, w / 2.0 + 0.004 + ft, zf - 0.001, zf + 0.005), "deck"),
            (cyl(0.24 * d, zf + 0.005, z1 - 0.007, 20, chamfer=0.003), "steel"),
            (box(-0.42 * d, 0.42 * d, -0.36 * d, 0.36 * d, z1 - 0.007, z1, chamfer=0.001), "deck")]
    px = x - 0.2 * d                                             # the brake's pedal behind the wheel
    out.append((K._flat((px + 0.1 * d, zf - 0.02), (px - 0.42 * d + 0.02, zf - 0.02 - 0.12 * d), -0.2 * d, 0.2 * d, 0.012), "red"))
    return out


def _castor_parts(c: Crane, s: LightSizes) -> dict:
    h, half = s.hoist, float(c.span) / 2.0
    frames, wheels, masts = Piece("Side frames", "paint"), Piece("Castors", "deck"), Piece("Masts", "structure")
    zs, zt = s.z_foot, s.z_foot + s.sill
    X = T(s.park, 0.0, 0.0)
    inn = round(s.mast - 0.018, 4)                               # the inner tube
    zb = s.z_gb - 0.012
    for sy in (-1.0, 1.0):
        Y = X @ T(0.0, sy * half, 0.0)
        frames.add(box(-s.deep, s.deep, -s.sill / 2.0, s.sill / 2.0, zs, zt, chamfer=0.006).at(Y))
        for sx in (-1.0, 1.0):
            for mesh, look in _castor(s.castor, zs):
                wheels.add(mesh.at(Y @ T(sx * (s.deep - 0.4 * s.castor), 0.0, 0.0) @ R("z", 0.0 if sx > 0 else 180.0)), look)
            zl = zt + 0.8 * (s.z_mast - zt)                      # the slanted legs of the A
            a = (sx * (s.deep - 0.1 - 0.3 * s.castor), 0.0, zt - 0.006)
            b = (sx * (s.mast / 2.0 - 0.006), 0.0, zl)
            frames.add(tube((a, b), 0.38 * s.sill, 14).at(Y))
        frames.add(prism_z(rounded(s.mast, s.mast, 0.1 * s.mast, 3), zt - 0.004, s.z_mast).at(Y))
        frames.add(box(-s.mast / 2.0 - 0.006, s.mast / 2.0 + 0.006, -s.mast / 2.0 - 0.006, s.mast / 2.0 + 0.006, s.z_mast - 0.035,
                       s.z_mast - 0.001, chamfer=0.003).at(Y))
        # the inner tube with its row of holes, held by a pin through the outer one's head
        masts.add(prism_z(rounded(inn, inn, 0.1 * inn, 3), s.z_mast - 0.0005, zb).at(Y))
        z = s.z_mast + 0.06
        hole = cyl(0.008, 0.0, 0.0012, 12)
        while z < zb - 0.03:
            for e in (-1.0, 1.0):
                masts.add(hole.at(Y @ T(e * inn / 2.0, 0.0, z) @ (ALONG_X if e > 0 else R("y", -90.0))), "rubber")
            z += 0.1
        zp = s.z_mast - 0.018
        xo = s.mast / 2.0 + 0.006
        frames.add(cyl(0.0075, -xo - 0.02, xo + 0.02, 12).at(Y @ T(0.0, 0.0, zp) @ ALONG_X), "steel")
        ring_ = [(xo + 0.016, 0.018 * math.cos(a), zp - 0.018 + 0.018 * math.sin(a)) for a in np.radians(np.arange(90, 451, 30))]
        frames.add(tube(ring_, 0.002, 6).at(Y), "red")
        # the head: a plate under the beam, clamped to its flange
        w = max(s.girder_bl, inn) / 2.0 + 0.03
        masts.add(box(-w, w, -inn / 2.0 - 0.02, inn / 2.0 + 0.02, zb - 0.0005, s.z_gb - 0.0002, chamfer=0.002).at(Y))
        for e in (-1.0, 1.0):
            x0, x1 = sorted((e * (s.girder_bl / 2.0 - 0.012), e * (w - 0.004)))
            z0 = s.z_gb + s.girder_tf
            masts.add(box(x0, x1, -0.02, 0.02, z0 + 0.0002, z0 + 0.009).at(Y), "steel")
            x2, x3 = sorted((e * (s.girder_bl / 2.0 + 0.001), e * (w - 0.004)))
            masts.add(box(x2, x3, -0.02, 0.02, s.z_gb - 0.0005, z0 + 0.0005).at(Y), "steel")
            masts.add(ngon(0.009, 6, z0 + 0.009, z0 + 0.017).at(Y @ T(e * (s.girder_bl / 2.0 + 0.012), 0.0, 0.0)), "steel")
    b = s.girder_len / 2.0
    G = X @ T(0.0, 0.0, s.z_gb) @ R("z", 90.0)
    beam = Piece("Girders", "paint")
    beam.add(ext_x(C.i_outline(s.girder_h, s.girder_bf, s.girder_tw, s.girder_tf), -b, b).at(G))
    beam.add(join(*[box(x - 0.006 if x < 0 else x, x if x < 0 else x + 0.006, -s.girder_bf / 2.0 - 0.002, s.girder_bf / 2.0 + 0.002,
                        -0.002, s.girder_h + 0.002) for x in (-b, b)]).at(G))
    web = s.girder_h - 2.0 * s.girder_tf
    ph = _clamp(0.62 * web, 0.045, 0.2)
    pw = 2.6 * ph
    zp = s.girder_h / 2.0
    for sy in (-1.0, 1.0):
        y = sy * s.girder_tw / 2.0
        a, e = sorted((y + sy * 0.0003, y + sy * 0.0033))        # (clear of the web: faces in one plane upset the clash check)
        beam.add(box(-pw / 2.0 - 0.005, pw / 2.0 + 0.005, a, e, zp - ph / 2.0 - 0.005, zp + ph / 2.0 + 0.005).at(G), "cabinet")
        beam.add(plate_uv(-pw / 2.0, pw / 2.0, zp - ph / 2.0, zp + ph / 2.0, y + sy * 0.0038, sy).at(G), "plate")
    made = flange_trolley_parts(s, h, G, s.pendant_z, _hand_low(s))
    bridge = [beam, frames, masts, wheels]
    if s.feeds:
        f = s.feeds[0]
        off = -(f.a[0] - s.park)                                 # (the beam's own frame has −x of the crane at +y)
        lo, hi = s.limits["trolley"]
        bridge += side_cable(s, f, "Bridge cable", 90.0, off, f.a[1] - 0.02, hi - h.u0 - 0.03, G)
        made["trolley"][0].add(_side_tow(s, h, off).at(G), "steel")
    return {"bridge": bridge, "trolley": made["trolley"], "hook": made["hook"], "rope": made["rope"]}


def _side_tow(s, h: Hoist, off: float) -> Mesh:
    """The arm of a push trolley that takes the cable beside the beam along."""
    y0 = s.girder_bl / 2.0 + 0.013
    a, b = sorted((math.copysign(y0, off), off - math.copysign(0.0105, off)))
    u = -h.u0 - 0.05
    z = -0.008
    return join(box(u - 0.005, -s.t_len / 2.0 + 0.012, a, min(b, a + 0.006) if off > 0 else a + 0.006, z, z + 0.012)
                if off > 0 else box(u - 0.005, -s.t_len / 2.0 + 0.012, b - 0.006, b, z, z + 0.012),
                box(u - 0.005, u + 0.005, a, b, z, z + 0.012))


def parts(c: Crane) -> dict:
    """The shapes at the rig's zero (``workshop_crane.parts`` for these kinds; ``c`` is fitted)."""
    s = sizes(c)
    got = {"LIGHT": _light_parts, "MONORAIL": _monorail_parts, "GANTRY_CASTORS": _castor_parts}[c.kind](c, s)
    return {g: got[g] for g in C.GROUPS if g in got}
