"""Jib cranes and gantry cranes (task 0626a, Surroundings W6) – shapes and rig from a few choices, plain Python + NumPy,
no Blender. The overhead crane's module (``core/workshop_crane.py``) asks this one for every ``Crane.kind`` but "BRIDGE":
callers use ``workshop_crane`` for all kinds. The hoist, the trolley, the hook block, the rope, the end carriages, the
rails and the girders are that module's – here are the pillar, the arm, the brackets, the legs, the sills, the tyres, the
cable reel and where everything goes. Hand-over note: ``tasks/0626/KINDS-API.md``.

**The kinds and their frames** (metres; the origin on the floor, z up; every joint at 0 = parked)

* ``"JIB_PILLAR"`` – a pillar on a bolted base plate; a slewing head over its top carries the arm, held by a tie. The
  origin is the pillar's middle, the parked arm points along +x.
* ``"JIB_WALL"`` – the same arm on a mast between two brackets. The wall's (or column's) face is the plane x = 0, the
  origin lies on the floor under the brackets, the arm points along +x, out of the wall.
* ``"GANTRY"`` – girders on two legs a side, on floor rails or on rubber tyres. As the overhead crane: x along the travel,
  the rails (or wheels) at y = ±span / 2, the origin halfway between them at the start of the track.
* ``"SEMI_GANTRY"`` – the −y side on legs and a floor rail, the +y side on a runway beam of the hall whose rail is at
  ``rail_z``.

**The joints**: "bridge" = a jib's slew ("ROTATE", radians) or a gantry's travel, "trolley", "hoist" – the keys and the
moving groups are the overhead crane's. A jib's trolley is at 0 at its innermost place, a gantry's under y = 0.

**Sizes are rules of thumb for pictures and motion, not a design** – and never a statement that a crane is safe:

* the arm: the European I-sections IPE 160 … 600 (EN 10365, before it Euronorm 19-57: the depths, widths and section
  moduli of ``_IPE``), picked for the hoist's load at the arm's end past the tie at 140 N/mm² and no shallower than
  reach / 32 – a deflection of about 1/250 … 1/300, the usual limit for jib arms;
* the pillar and the mast: the round tubes of EN 10210-2 (``_TUBES``), section modulus about 0.8 D² t with t = D / 35, for
  the load at full reach at 130 N/mm², thicker when tall;
* load x 1.25 + the hoist: the usual dynamic allowance for workshop hoists (the FEM 1.001 / EN 13001-2 order of size);
* a gantry's wheelbase about span / 6 and 0.4 x its height, so it looks as steady as real ones do; its girders, wheels and
  rails as the overhead crane's (``workshop_crane.sizes``);
* tyres: common industrial sizes 5.00-8 … 18.00-25 with their outside diameter, width and about the load one takes at
  walking pace (tyre makers' tables, ETRTO sizes, rounded); two in line at a corner from 9 t a corner.

The shapes stay inside the overhead crane's ``BUDGET`` (40,000 triangles without the track).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import workshop_crane as C
from .workshop_crane import (ALONG_X, ALONG_Y, Crane, Mesh, Piece, R, Sizes, T, TOUCH, _ccw, _clamp, _num, _pick, arc,
                             bolt, box, copies, cyl, ext_x, ext_y, lathe, ngon, plate_uv, ring, tube)

JIBS = ("JIB_PILLAR", "JIB_WALL")
GANTRIES = ("GANTRY", "SEMI_GANTRY")
#: what a crane of the kind is called (its start name)
NAMES = {"BRIDGE": "Overhead crane", "JIB_PILLAR": "Pillar jib crane", "JIB_WALL": "Wall jib crane",
         "GANTRY": "Gantry crane", "SEMI_GANTRY": "Semi-gantry crane"}
#: the sub-assemblies' names (the groups are the overhead crane's)
GROUP_NAMES = {"JIB_PILLAR": {"runway": "Pillar", "bridge": "Arm"}, "JIB_WALL": {"runway": "Brackets", "bridge": "Arm"},
               "GANTRY": {"runway": "Track", "bridge": "Gantry"}, "SEMI_GANTRY": {"runway": "Track", "bridge": "Gantry"}}
#: the word for the first joint
FIRST = {"BRIDGE": "bridge", "JIB_PILLAR": "slew", "JIB_WALL": "slew", "GANTRY": "travel", "SEMI_GANTRY": "travel"}
#: what the starting crane of a kind is
START = {"JIB_PILLAR": dict(capacity_t=1.0, reach=4.0, height=3.2, girders=1, hook_low=0.5, hoist="CHAIN"),
         "JIB_WALL": dict(capacity_t=0.5, reach=4.0, height=3.2, girders=1, hook_low=0.5, slew_from=-90.0, slew_to=90.0,
                          hoist="CHAIN"),
         "GANTRY": dict(capacity_t=10.0, span=12.0, height=6.0, length=24.0, girders=2),
         "SEMI_GANTRY": dict(capacity_t=5.0, span=10.0, rail_z=5.5, length=24.0, girders=1)}

JIB_CAPACITY = (0.08, 5.0)              # t (under 0.25 t only with a chain hoist, over 1 t only with a wire rope hoist)
JIB_REACH = (2.0, 10.0)                 # m, the hook at its furthest from the slewing axis
JIB_HEIGHT = (2.0, 12.0)                # m, the arm's underside
SPAN = (4.0, 35.0)                      # m, a gantry's rail to rail
HEIGHT = (2.5, 20.0)                    # m, a gantry's girder underside
CANT = 0.35                             # a cantilever at most this share of the span …
CANT_MOST = 10.0                        # … and this many metres
TRAVELS = ("RAILS", "TYRES")

#: IPE sections: (section modulus cm³, depth, flange width, web, flange – m)
_IPE = ((109, 0.16, 0.082, 0.005, 0.0074), (146, 0.18, 0.091, 0.0053, 0.008), (194, 0.2, 0.1, 0.0056, 0.0085),
        (252, 0.22, 0.11, 0.0059, 0.0092), (324, 0.24, 0.12, 0.0062, 0.0098), (429, 0.27, 0.135, 0.0066, 0.0102),
        (557, 0.3, 0.15, 0.0071, 0.0107), (713, 0.33, 0.16, 0.0075, 0.0115), (904, 0.36, 0.17, 0.008, 0.0127),
        (1156, 0.4, 0.18, 0.0086, 0.0135), (1500, 0.45, 0.19, 0.0094, 0.0146), (1928, 0.5, 0.2, 0.0102, 0.016),
        (2441, 0.55, 0.21, 0.0111, 0.0172), (3069, 0.6, 0.22, 0.012, 0.019))
#: round tubes, outside diameter in m
_TUBES = (0.1143, 0.1397, 0.1683, 0.1937, 0.2191, 0.2445, 0.273, 0.3239, 0.3556, 0.4064, 0.457, 0.508, 0.61, 0.711,
          0.762, 0.813)
#: tyres: (load up to, t; (outside diameter, width) in m) – 5.00-8, 6.00-9, 7.00-12, 8.25-15, 12.00-20, 18.00-25
_TYRES = ((1.3, (0.466, 0.13)), (2.0, (0.54, 0.16)), (3.0, (0.67, 0.18)), (5.0, (0.83, 0.21)), (9.0, (1.12, 0.31)),
          (1e9, (1.62, 0.5)))
_N = 32                                 # sides of the pillar, the slewing head and the mast


def is_jib(c: Crane) -> bool:
    return c.kind in JIBS


def start(kind: str, **choices) -> Crane:
    """A crane of this kind with the choices it starts with, and these on top."""
    return C.fitted(Crane(**{"kind": kind, "name": NAMES[kind], **START.get(kind, {}), **choices}))


# ----------------------------------------------------------------------------------------------------------------------
# sizes
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class KindSizes(Sizes):
    """The overhead crane's ``Sizes`` (hoist, trolley, girder, limits) and what these kinds add."""
    # jibs: radii from the slewing axis, heights above the floor
    k: float = 1.0                      # the hoist and its trolley are drawn this much smaller (jibs under 1 t)
    axis: float = 0.0                   # x of the axis the arm turns about
    post_r: float = 0.1                 # the pillar's radius / the mast's
    head_in: float = 0.12               # the slewing head's inside and outside radius (pillar jib)
    head_out: float = 0.14
    r_min: float = 1.0                  # the hook's innermost and outermost place
    r_max: float = 4.0
    arm_end: float = 5.0                # the arm's end
    tie_r: float = 2.5                  # the tie's lower pin along the arm
    z_low: float = 3.0                  # the underside of the slewing head / of the mast
    z_head: float = 4.0                 # its top
    base: float = 0.3                   # half the base plate / half the brackets' width
    side: float = 0.5                   # how far the hoist and its conductor line reach to a side of the arm
    # gantries
    low: Sizes | None = None            # the carriage on the floor (its wheels, rail, sill); z from the floor
    z_floor_rail: float = 0.0           # the floor rail's top
    tyres: int = 0                      # tyres at a corner (0: rails)
    tyre_w: float = 0.0
    leg_x: float = 0.2                  # a leg's section along the travel, and across it at its foot and its top
    leg_y0: float = 0.2
    leg_y1: float = 0.3
    leg_top: float = 0.7                # x of the legs' middle at the top, from the gantry's middle
    z_leg: float = 5.0                  # the legs' top
    legs: str = "TWO"                   # "TWO" (one under each girder), "HEAD" (both under the one girder's end) or
    saddle: float = 0.0                 # "PORTAL" (they pass the girder and carry it from a beam over it, this high)
    inner: float = 0.4                  # how far a side's legs, sill and drive reach inwards from the rail
    mid: float = 0.0                    # y of the girders' middle
    run: float = 5.0                    # half the length the trolley's rails have
    cant_min: float = 1.0               # the shortest cantilever that makes sense
    reel_r: float = 0.4                 # the cable reel's radius
    reel_side: float = -1.0             # the side it (or the power pack on tyres) is on
    # a jib with a chain hoist (task 0831a: ``workshop_crane_light``)
    hoist: object = None                # its ``Hoist``, else None
    bar: float = 0.05                   # how far it hangs under the arm
    pendant_z: float = 1.05             # its pendant's lower end
    feeds: tuple = ()                   # the trailing cable (``Feed``)


def _hoist_t(q: float) -> float:
    """The trolley and hoist, about, in t."""
    return 0.09 * q ** 0.9 + 0.1


def _side_reach(s: Sizes) -> tuple:
    """How far a single girder's trolley reaches beside the girder's middle: (on the drum's and drive's side, on the
    cabinet's and collector's side)."""
    dwt, xp = s.t_wheel_d, s.girder_bl / 2.0 + 0.026
    gx, rt = 0.25 * dwt + 0.04, 0.035 + 0.12 * dwt
    v = s.sheave_d / 2.0 + s.drum_d / 2.0
    drum = max(v + s.r_flange + 0.03, v + 1.3 * s.motor_r, xp + 0.007 + gx, xp + 0.007 + gx / 2.0 + 1.3 * rt)
    cab = max(s.sheave_d / 2.0 + 0.31, s.girder_bf / 2.0 + 0.22 + 0.13 + 0.014)
    return drum, cab


#: the hoist's and its trolley's own lengths – what a jib under 1 t has smaller
_HOIST = ("rope_d", "sheave_d", "sheave_w", "drum_d", "drum_len", "r_flange", "gear_top", "u_in", "u_out", "u_mid", "up_d",
          "drum_up", "eq_up", "motor_r", "motor_l", "gearbox_t", "hook_a", "cheek_t", "block_w", "block_r", "cross_r",
          "cross_drop", "seat_drop", "block_drop", "hook_under", "block_gap", "t_wheel_d", "t_len", "t_wheelbase")
#: the lengths of the arm and the levels the hoist's shapes ask for besides
_AROUND = ("girder_h", "girder_b", "girder_bf", "girder_bl", "girder_tw", "girder_tf", "z_gb", "z_gt", "z_trail", "z_frame",
           "z_rope", "hook_high")


def _view(s: KindSizes) -> KindSizes:
    """The sizes in the drawing's own scale: a jib's hoist is drawn at full size round an arm 1 / k as large, then
    brought down by k."""
    if s.k == 1.0:
        return s
    out = KindSizes(**vars(s))
    for name in _HOIST + _AROUND:
        setattr(out, name, getattr(s, name) / s.k)
    return out


def _block_half(s: Sizes) -> float:
    """The hook block's and the hook's reach round the plumb line."""
    if getattr(s, "hoist", None) is not None:
        return s.hoist.half
    return max(s.block_w / 2.0 + 0.03, s.block_r, 1.5 * s.hook_a)


def _light():
    """The module with the chain hoist (it imports this one: asked for when it is needed)."""
    from . import workshop_crane_light
    return workshop_crane_light


def _plates(s: Sizes) -> float:
    """Half the length of a single girder's trolley at its wheels (``workshop_crane._monorail``'s side plates)."""
    if getattr(s, "hoist", None) is not None:
        return s.t_len / 2.0
    return s.t_wheelbase / 2.0 + s.t_wheel_d / 2.0 + 0.05


def sizes(c: Crane) -> KindSizes:
    """Every size of a jib or gantry crane."""
    return _jib_sizes(c) if c.kind in JIBS else _gantry_sizes(c)


def _jib_sizes(c: Crane) -> KindSizes:
    q, reach, h0 = float(c.capacity_t), float(c.reach), float(c.height)
    chain = c.hoist != "ROPE"
    s = KindSizes(**vars(C.sizes(replace(c, kind="BRIDGE", girders=1, span=10.0, rail_z=h0))))
    s.park = s.gauge = s.stop_x = 0.0
    s.k = k = _clamp(round(q ** 0.37, 3), 0.6, 1.0)              # a workshop's 0.25 t hoist is about 0.45 m long
    for name in _HOIST:
        setattr(s, name, getattr(s, name) * k)
    # ---- the arm
    load = (1.25 * q + (0.03 + 0.05 * q if chain else _hoist_t(q))) * 9.81                # kN at the hook
    s.tie_r = 0.62 * reach
    need = load * (reach - s.tie_r) / 140.0 * 1000.0             # cm³
    rows = _light()._SMALL + _IPE if chain else _IPE
    _w, h, b, tw, tf = next((x for x in rows if x[0] >= need and x[1] >= reach / 32.0), _IPE[-1])
    s.girder, s.girder_h, s.girder_tw, s.girder_tf = "ROLLED", h, tw, tf
    s.girder_b = s.girder_bf = s.girder_bl = b
    s.end_h, s.taper = h, 0.0
    s.z_gb, s.z_gt = h0, h0 + h
    s.z_trail = s.z_gb + tf
    if chain:
        s.k = k = 1.0
        L = _light()
        L.flange_trolley(s, L.hoist(q, c.hoist, max(0.3, h0 - 0.45 - float(c.hook_low))), q)
        s.pendant_z = L._pendant_z(h0)
    else:
        s.z_frame = s.z_gb - 0.07 * k
        s.z_rope = s.z_frame - 0.12 * k - s.gear_top
        s.hook_high = s.z_rope - s.block_gap - s.block_drop
    # ---- the pillar or the mast
    moment = load * reach + 0.45 * (h / 0.5) ** 1.3 * reach ** 2                          # kNm, with the arm itself
    d = (moment * 1000.0 / (130e6 * 0.0229)) ** (1.0 / 3.0) * (1.0 + 0.02 * max(0.0, h0 - 3.0))
    up = _clamp(0.24 * reach, 0.5, 1.9)                          # the tie's rise over the arm
    pillar = c.kind == "JIB_PILLAR"
    d = next((x for x in _TUBES if x >= (max(d, 0.1143 if chain else 0.1683) if pillar else 0.55 * d)), _TUBES[-1])
    s.post_r = d / 2.0
    if chain:                                                    # (the trailing cable's rail is beside the arm)
        s.side = max(s.hoist.v, b / 2.0 + 0.085)
        half = max(s.t_len / 2.0 + 0.06, s.hoist.u0)             # towards the axis
    else:
        s.side = max(max(_side_reach(_view(s))) * k, s.girder_bf / 2.0 + 0.22 * k + 0.035)
        half = max(s.t_len / 2.0, _plates(_view(s)) * k + 0.05)             # half the trolley along the arm
    hook = _block_half(s)
    fed = c.hoist == "CHAIN"
    n = _light()._loops(reach) if fed else 0                     # the trailing cable's loops, pushed together there
    if fed:
        half += 0.06 + n * _light()._BUNCH
    if pillar:
        s.axis = 0.0
        s.head_in = s.post_r / math.cos(math.pi / _N) + 0.018
        s.head_out = s.head_in + max(0.012, 0.03 * d)
        s.z_low, s.z_head = s.z_gb - 0.14, s.z_gt + up + 0.14
        s.base = round(s.post_r + 0.1 + 0.25 * d, 3)
        near = s.head_out + 0.05
        # the hook hangs clear of the base plate's corners, the switch box and the remote's shelf on the pillar
        out = max(math.hypot(s.base, s.base) if c.hook_low < 0.6 else 0.0, s.post_r + 0.36)
        s.r_min = max(near + 0.05 + half, out + hook + 0.08)
        if chain:                                                # the hoist over the switch box, the hand chain
            s.r_min = max(s.r_min, s.post_r + 0.4 + s.hoist.u0, s.post_r + 0.45 + s.hoist.v)
    else:
        s.axis = round(max(s.side + 0.06, s.post_r + 0.2), 3)
        s.head_in = s.head_out = s.post_r
        s.z_low, s.z_head = s.z_gb - 0.08, s.z_gt + up + 0.1
        s.base = 0.2 if c.bracket_on == "walls" else 0.15
        near = max(s.post_r, s.base) + 0.04
        s.r_min = max(near + 0.05 + half, 0.34 + hook)
        if chain:
            s.r_min = max(s.r_min, 0.34 + s.hoist.v)
    s.r_min = round(s.r_min, 3)
    s.r_max = reach
    s.arm_end = reach + half + 0.2
    if chain:
        s.arm_end = round(reach + max(s.t_len / 2.0 + 0.12, s.hoist.u1 + 0.03), 3)
    if fed:
        L, tow = _light(), s.hoist.u0 + 0.05
        x0, y, z = s.axis + near + 0.06, b / 2.0 + 0.05, h0 - 0.02
        s.feeds = (L._feed("trolley", (x0, y, z), (s.axis + s.r_min - tow, y, z), (1.0, 0.0, 0.0), n,
                           s.axis + max(reach, s.r_min + 0.1) - tow - x0),)
    s.limits = {"bridge": (math.radians(float(c.slew_from)), math.radians(float(c.slew_to))),
                "trolley": (0.0, max(0.1, s.r_max - s.r_min)), "hoist": (0.0, max(0.3, s.hook_high - float(c.hook_low)))}
    return s


def _gantry_sizes(c: Crane) -> KindSizes:
    q, span, single = float(c.capacity_t), float(c.span), c.girders == 1
    half = span / 2.0
    semi = c.kind == "SEMI_GANTRY"
    plain = replace(c, kind="BRIDGE", walkway=c.walkway)
    if semi:
        s = KindSizes(**vars(C.sizes(plain)))
    else:                                                        # an overhead crane whose girders come out this high
        at = C.sizes(replace(plain, rail_z=10.0))
        s = KindSizes(**vars(C.sizes(replace(plain, rail_z=10.0 + float(c.height) - at.z_gb))))
        s.end_h, s.taper = s.girder_h, 0.0
    if not single:
        s.wound = 12 if s.z_gt < 10.0 else 10                    # (the ``BUDGET`` also carries legs, tyres and a ladder)
    under = s.z_gt - s.end_h                                     # the girder's underside over the legs
    cant = max(float(c.cant_low), float(c.cant_high)) if not semi else 0.0
    # ---- the legs
    s.leg_x = round(_clamp(0.1 + 0.04 * math.sqrt(q) + 0.008 * under, 0.14, 0.6), 3)
    s.legs = "TWO" if not single else "PORTAL" if cant > 0.0 else "HEAD"
    if s.legs == "TWO":
        s.leg_x = round(min(s.leg_x, s.girder_bf), 3)            # (the hook block passes between them)
        s.leg_top, s.z_leg = s.gauge / 2.0, under - 0.02
    elif s.legs == "HEAD":
        s.leg_top, s.z_leg = s.leg_x / 2.0 + 0.02, under - 0.02 - 0.8 * s.leg_x
    else:
        s.saddle = round(max(0.2, 0.35 * s.girder_h, 0.9 * s.leg_x), 3)
        s.leg_top, s.z_leg = max(_side_reach(s)) + 0.08 + s.leg_x / 2.0, s.z_gt + 0.02 + s.saddle
    s.leg_y0 = s.leg_x
    s.leg_y1 = round(min(1.6 * s.leg_x, 0.9), 3)
    # ---- the carriage on the floor
    load = s.wheel_load_t + (0.05 + 0.012 * math.sqrt(q)) * under                         # with the legs, a corner
    low = Sizes(**{k: getattr(s, k) for k in Sizes.__dataclass_fields__})
    foot = max(span / 6.0, 0.4 * under, 1.6, 2.0 * s.leg_top + 0.4 if s.legs != "HEAD" else 0.0)
    if c.travel == "TYRES" and not semi:
        s.tyres = 1 if load <= 9.0 else 2
        dw, s.tyre_w = _pick(_TYRES, load / s.tyres)
        corner = dw / 2.0 if s.tyres == 1 else dw + 0.04         # from a corner's middle to its tyres' ends
        low.wheel_d, low.wheelbase = dw, round(max(foot, 2.0 * corner + 0.9), 1)
        low.ec_h = round(max(0.2, 1.1 * s.leg_x), 3)
        low.ec_w = round(max(s.tyre_w + 0.16, s.leg_y0 + 0.02), 3)
        low.ec_len = round(low.wheelbase + 2.0 * corner + 0.1, 3)
        low.buffer_d = _clamp(0.16 * dw, 0.08, 0.2)
        low.z_wheel = dw / 2.0
        low.z_cb = dw + 0.07
        s.inner = max(s.leg_y1 / 2.0, low.ec_w / 2.0 + 0.14) + 0.08
        low.stop_x = 0.3
    else:
        dw = low.wheel_d = _pick(C._WHEELS, load)
        low.rail = _pick(C._RAILS, dw)
        s.z_floor_rail = low.rail[1]
        low.wheelbase = round(foot, 1)
        low.ec_h = round(1.2 * dw + 0.06, 3)
        low.ec_w = round(max(0.16, 0.55 * dw + 0.08, s.leg_y0 + 0.02), 3)
        low.ec_len = round(low.wheelbase + dw + 0.24, 3)
        low.buffer_d = _clamp(0.45 * dw, 0.08, 0.25)
        low.z_wheel = s.z_floor_rail + dw / 2.0
        low.z_cb = s.z_floor_rail + max(0.04, 0.2 * dw)
        gy, rm = 0.36 * dw + 0.05, 0.045 + 0.1 * dw              # (``workshop_crane._carriage``'s drive)
        s.inner = max(s.leg_y1 / 2.0, low.ec_w / 2.0 + max(gy, gy / 2.0 + 1.3 * rm)) + 0.08
    low.z_ct = low.z_cb + low.ec_h
    if semi:                                                     # both ends of the bridge are equally long
        long = max(s.ec_len, low.ec_len)
        for x in (s, low):
            x.wheelbase += long - x.ec_len
            x.ec_len = long
    tip = max(low.buffer_d, s.buffer_d if semi else 0.0)
    s.park = low.park = low.stop_x + 0.05 + 0.6 * tip + 0.03 + low.ec_len / 2.0
    s.min_length = low.min_length = round(2.0 * s.park + 0.5, 2)
    s.low = low
    # ---- how far the trolley goes, and the girders
    hook = _block_half(s)
    lo, hi = s.limits["trolley"]
    if semi:                                                     # the overhead crane's; the hoist stays off the legs
        off = s.leg_y1 / 2.0 + 0.08 + s.t_len / 2.0 if single else 0.0
        lo = max(lo, -(half - max(off, s.inner + hook)))
        s.mid, s.run = 0.0, half - s.ec_w / 2.0 - 0.14
    else:
        ends, hooks = [], []
        for k in (float(c.cant_low), float(c.cant_high)):
            if k > 0.0:
                far = half + k
                end = far + s.t_len / 2.0 + (0.25 if single else 0.51)
            else:
                end = half + s.leg_y1 / 2.0 + 0.15
                far = half - s.leg_y1 / 2.0 - 0.08 - s.t_len / 2.0 if single else end - 0.51 - s.t_len / 2.0
                far = min(far, half - s.inner - hook)
            ends.append(end)
            hooks.append(far)
        lo, hi = -hooks[0], hooks[1]
        s.mid = (ends[1] - ends[0]) / 2.0
        s.girder_len = ends[0] + ends[1]
        s.y_seat = s.girder_len / 2.0
        s.run = s.girder_len / 2.0 - (0.15 if single else 0.35)
    s.cant_min = math.ceil((s.inner + hook + 0.1) * 10.0 - 1e-9) / 10.0
    # ---- the cable reel on the side whose legs the hook does not pass (or the −y side)
    s.reel_side = 1.0 if c.cant_low > 0.0 >= c.cant_high else -1.0
    s.reel_r = round(_clamp(0.32 + 0.004 * float(c.length), 0.35, 0.8), 3)
    travel = max(0.0, float(c.length) - 2.0 * s.park - float(c.keep_free))
    s.limits = {"bridge": (0.0, travel), "trolley": (lo, hi), "hoist": (0.0, max(0.3, s.hook_high - float(c.hook_low)))}
    for name in ("limits", "min_length"):
        setattr(low, name, getattr(s, name))
    return s


# ----------------------------------------------------------------------------------------------------------------------
# the choices
# ----------------------------------------------------------------------------------------------------------------------

def _ranges(kind: str) -> dict:
    if kind in JIBS:
        return {"capacity_t": JIB_CAPACITY, "reach": JIB_REACH, "height": JIB_HEIGHT}
    return {"capacity_t": C.CAPACITY, "span": SPAN, **({"height": HEIGHT} if kind == "GANTRY" else {"rail_z": C.RAIL_Z})}


def _up(v: float) -> float:
    """Up to the next whole centimetre."""
    return math.ceil(v * 100.0 - 1e-6) / 100.0


def _room(c: Crane, s: KindSizes) -> dict:
    """What the crane's own sizes ask for: {choice: the least it can be}, for those that are too small."""
    out = {}
    z = {"SEMI_GANTRY": "rail_z"}.get(c.kind, "height")
    short = s.hook_under + 0.3 - s.hook_high                     # the hook needs room under the hoist
    if c.kind in JIBS:
        if s.r_max - s.r_min < 0.5 - 1e-9:
            out["reach"] = _up(s.r_min + 0.5)
        if c.kind == "JIB_PILLAR":
            short = max(short, 1.75 - s.z_low)                   # the switch box and the shelf under the slewing head
    else:                                                        # (with cantilevers it must also get over the sill)
        short = max(short, s.low.z_ct + 0.8 - s.z_leg, s.low.z_ct + 0.8 - (s.z_gt - s.end_h),
                    hook_clear(c, s) + 0.1 - s.hook_high)
        lo, hi = s.limits["trolley"]
        tight = max(0.3 + lo, 0.3 - hi if not c.cant_high > 0.0 else 0.0) if not c.cant_low > 0.0 else 0.3 - hi
        if tight > 1e-9:
            out["span"] = _up(float(c.span) + 2.0 * tight)
    if short > 1e-9:
        out[z] = _up(getattr(c, z) + short)
    return out


def fitted(c: Crane) -> Crane:
    """The crane with every choice inside what is made (``workshop_crane.fitted`` for these kinds)."""
    z = Crane()
    o = C._cleaned(c)                                            # (kind, control, colours, name, supports …)
    o.kind = c.kind
    jib = c.kind in JIBS
    start_ = {**{k: getattr(z, k) for k in C.KIND_FIELDS}, "span": z.span, "rail_z": z.rail_z, **START[c.kind]}
    for k, (a, b) in _ranges(c.kind).items():
        v = _num(getattr(c, k), None)
        setattr(o, k, _clamp(start_[k] if v is None else v, a, b))
    if o.name == z.name:
        o.name = NAMES[c.kind]
    for k in C.KIND_FIELDS:                                      # the choices the kind does not have: at their start
        if k not in _OWN[c.kind]:
            setattr(o, k, getattr(z, k))
    o.hoist, o.hang, o.aside = z.hoist, z.hang, z.aside
    if jib:
        L = _light()                                             # (a chain hoist up to 1 t; the smallest only with one)
        o.hoist = c.hoist if c.hoist in L.HOISTS and o.capacity_t <= L.JIB_CHAIN else "ROPE"
        if o.hoist == "ROPE" and o.capacity_t < L.JIB_ROPE:
            o.hoist = "CHAIN"
        if o.hoist != "ROPE":
            o.control, o.remote = "PENDANT", True
        o.girders, o.runway, o.walkway = 1, True, "AUTO"
        most = 90.0 if c.kind == "JIB_WALL" else 360.0
        a = _clamp(_num(c.slew_from, start_["slew_from"]), -most, 0.0)
        b = _clamp(_num(c.slew_to, start_["slew_to"]), 0.0, most)
        if b - a > 360.0:
            b = 360.0 + a
        if b - a < 5.0:                                          # (an arm that cannot turn is no jib)
            b = a + 5.0 if a + 5.0 > 0.0 else 0.0
            a = min(a, b - 5.0)
        o.slew_from, o.slew_to = a, b
    if c.kind == "GANTRY":
        o.travel = c.travel if c.travel in TRAVELS else "RAILS"
        for k in ("cant_low", "cant_high"):
            setattr(o, k, max(0.0, _num(getattr(c, k), 0.0)))
    for _ in range(40):                                          # each may ask for a little more of another
        if c.kind == "GANTRY":
            most, least = min(CANT * o.span, CANT_MOST), sizes(o).cant_min
            for k in ("cant_low", "cant_high"):
                v = getattr(o, k)
                if v > 0.0:
                    setattr(o, k, 0.0 if (v < 0.5 * least or least > most) else _clamp(v, least, most))
        s = sizes(o)
        if not jib:
            o.length = _clamp(o.length, s.min_length, C.LENGTH)
            s = sizes(o)
        want = _room(o, s)
        if not want:
            break
        for k, v in want.items():
            setattr(o, k, v)
    s = sizes(o)
    if not jib:
        o.length = _clamp(o.length, s.min_length, C.LENGTH)
    o.hook_low = _clamp(o.hook_low, s.hook_under, s.hook_high - 0.3)
    return o


_OWN = {"JIB_PILLAR": ("height", "reach", "slew_from", "slew_to"), "JIB_WALL": ("height", "reach", "slew_from", "slew_to"),
        "GANTRY": ("height", "cant_low", "cant_high", "travel"), "SEMI_GANTRY": ()}

_SAID = {"capacity_t": ("The capacity is", "t"), "reach": ("The reach is", "m"), "span": ("The span is", "m"),
         "height": ("The height is", "m"), "rail_z": ("The rail's height is", "m")}


def problems(c: Crane) -> list[str]:
    """Plain sentences for choices outside what is made; [] = fine."""
    out = []
    jib = c.kind in JIBS
    for k, (a, b) in _ranges(c.kind).items():
        v = getattr(c, k)
        if not a - C.SAME <= v <= b + C.SAME:
            words, unit = _SAID[k]
            out.append(f"{words} {a:g} to {b:g} {unit} (not {v:g} {unit}).")
    if not jib and c.girders not in (1, 2):
        out.append("A crane has one or two girders.")
    if jib:
        most = 90.0 if c.kind == "JIB_WALL" else 360.0
        if not (-most <= c.slew_from <= 0.0 <= c.slew_to <= most):
            out.append(f"The arm turns from {-most:g}° … 0° to 0° … {most:g}° (not from {c.slew_from:g}° to "
                       f"{c.slew_to:g}°).")
        elif c.slew_to - c.slew_from > 360.0:
            out.append("The arm turns at most once round (360°).")
        elif c.slew_to - c.slew_from < 5.0:
            out.append("The arm turns at least 5°.")
        L = _light()
        if c.hoist not in L.HOISTS:
            out.append("A jib has a wire rope hoist or a chain hoist, electric or by hand.")
        elif c.hoist != "ROPE" and c.capacity_t > L.JIB_CHAIN:
            out.append(f"A jib's chain hoist lifts at most {L.JIB_CHAIN:g} t (not {C.capacity_text(c.capacity_t)}).")
        elif c.hoist == "ROPE" and c.capacity_t < L.JIB_ROPE:
            out.append(f"A jib's wire rope hoist starts at {L.JIB_ROPE:g} t: under that it has a chain hoist.")
    if out:
        return out
    if c.kind == "GANTRY":
        if c.travel not in TRAVELS:
            return [f"A gantry runs on rails or on tyres (not '{c.travel}')."]
        most, least = min(CANT * c.span, CANT_MOST), sizes(c).cant_min
        for k in ("cant_low", "cant_high"):
            v = getattr(c, k)
            if v < 0.0 or v > most + 1e-9 or 0.0 < v < least - 1e-9:
                out.append(f"The hook goes {least:g} to {most:.1f} m past the legs, or not at all (not {v:g} m)."
                           if least <= most else "The span is too short for this crane to reach past its legs.")
        if out:
            return out
    s = sizes(c)
    for k, v in _room(c, s).items():
        words, unit = _SAID[k]
        out.append(f"{words} too small for this crane: at least {v:.2f} {unit} (not {getattr(c, k):g} {unit}).")
    if out:
        return out
    if not jib:
        if c.length < s.min_length:
            out.append(f"The track is too short for this crane: at least {s.min_length:.1f} m (not {c.length:g} m).")
        elif c.length > C.LENGTH:
            out.append(f"The track is too long: at most {C.LENGTH:g} m (not {c.length:g} m).")
    if c.hook_low > s.hook_high - 0.3 + 1e-9:
        out.append(f"The hook cannot stop that high: its highest point is {s.hook_high:.2f} m above the floor.")
    elif c.hook_low < s.hook_under - 1e-9:
        out.append(f"The hook cannot go that low: its seat stays {s.hook_under:.2f} m above the floor (the hook's own "
                   "body is under it).")
    return out


# ----------------------------------------------------------------------------------------------------------------------
# the rig
# ----------------------------------------------------------------------------------------------------------------------

def rig(c: Crane) -> list[dict]:
    """The three joints (``workshop_crane.rig``)."""
    s = sizes(c)
    if c.kind in JIBS:
        first = {"kind": "ROTATE", "origin": (s.axis, 0.0, s.z_gb), "direction": (0.0, 0.0, 1.0)}
        x, across = s.axis + s.r_min, (1.0, 0.0, 0.0)
    else:
        first = {"kind": "SLIDE", "origin": (s.park, 0.0, s.z_gb), "direction": (1.0, 0.0, 0.0)}
        x, across = s.park, (0.0, 1.0, 0.0)
    return [
        {"key": "bridge", "name": f"{c.name} {FIRST[c.kind]}", "moves": "bridge", "on": "runway",
         "limits": s.limits["bridge"], "start": 0.0, **first},
        {"key": "trolley", "name": f"{c.name} trolley", "kind": "SLIDE", "moves": "trolley", "on": "bridge",
         "origin": (x, 0.0, s.z_frame), "direction": across, "limits": s.limits["trolley"], "start": 0.0},
        {"key": "hoist", "name": f"{c.name} hoist", "kind": "SLIDE", "moves": "hook", "on": "trolley",
         "origin": (x, 0.0, s.z_rope - s.block_gap), "direction": (0.0, 0.0, -1.0), "limits": s.limits["hoist"],
         "start": 0.0},
    ]


def hook_point(c: Crane, bridge: float = 0.0, trolley: float = 0.0, hoist: float = 0.0) -> tuple:
    """The hook's seat in the crane's frame; ``bridge``: a jib's slew in radians, a gantry's travel in m."""
    s = sizes(c)
    if c.kind in JIBS:
        r = s.r_min + trolley
        return (s.axis + r * math.cos(bridge), r * math.sin(bridge), s.hook_high - hoist)
    return (s.park + bridge, trolley, s.hook_high - hoist)


def joint_values(c: Crane, point) -> tuple:
    """The joints' values that bring the hook's seat to ``point``, or as near as they get inside their limits."""
    s = sizes(c)
    x, y, z = (float(v) for v in point)
    (b0, b1), (t0, t1), (h0, h1) = (s.limits[k] for k in ("bridge", "trolley", "hoist"))
    down = _clamp(s.hook_high - z, h0, h1)
    if c.kind in JIBS:
        a = math.atan2(y, x - s.axis)
        # the same direction a turn further on, when that is where the limits are; else the nearer end
        turns = [a + k * 2.0 * math.pi for k in (0, -1, 1)]
        a = _clamp(min(turns, key=lambda v: (round(max(b0 - v, v - b1, 0.0), 9), abs(v))), b0, b1)
        # how far out along the arm the point lies (all of its distance, unless the arm stops short of it)
        return a, _clamp((x - s.axis) * math.cos(a) + y * math.sin(a) - s.r_min, t0, t1), down
    return _clamp(x - s.park, b0, b1), _clamp(y, t0, t1), down


def hook_clear(c: Crane, s: KindSizes | None = None) -> float:
    """How high the hook's seat must be to pass between the legs of a gantry with a cantilever (over its sill, and
    the reel or power pack where that is on the way); 0 for a crane whose hook never goes there."""
    if c.kind != "GANTRY" or not max(c.cant_low, c.cant_high) > 0.0:
        return 0.0
    s = s or sizes(c)
    top = s.low.z_ct + 0.02
    if c.cant_low > 0.0 < c.cant_high:                           # the reel's (the pack's) side is passed too
        top = max(top, _pack(s)[5] if s.tyres else _reel_z(s) + s.reel_r + 0.02)
    return _up(top + s.hook_under + 0.1)


@dataclass
class KindEnvelope(C.Envelope):
    """``Envelope`` for a jib or gantry crane, and what its shape needs besides. ``top`` is measured as the overhead
    crane's for a semi-gantry (above the hall's rail), above the floor for the others; ``z_top`` always above the floor.
    ``below`` / ``above``: past the −y / +y rail's centre – a jib's: past its slewing axis, whatever way it turns."""
    z_top: float = 0.0                  # the highest point above the floor
    z_under: float = 0.0                # the arm's or girder's underside above the floor
    x0: float = 0.0                     # the least and the greatest x anything reaches over the whole travel
    x1: float = 0.0
    radius: float = 0.0                 # jibs: the arm's end sweeps this circle round (``axis``, 0)
    tail: float = 0.0                   # … and this is how far anything reaches behind the axis
    axis: float = 0.0


def envelope(c: Crane) -> KindEnvelope:
    """How far the crane reaches over its whole travel, from the sizes alone."""
    c = C.fitted(c)
    s = sizes(c)
    if c.kind in JIBS:
        radius = math.hypot(s.arm_end + 0.012, s.side)
        tail = _tail(c, s)
        z = s.z_head + (0.1 if c.kind == "JIB_PILLAR" else 0.16)
        a, b = float(c.slew_from), float(c.slew_to)
        back = 180.0 <= b or a <= -180.0
        far = max(-math.cos(math.radians(max(-a, b))), 0.0)      # how far round the back the arm comes
        x0 = -radius if back else -max(tail, radius * far + s.side)
        x0 = s.axis + x0 if c.kind == "JIB_PILLAR" else 0.0
        if s.hoist is not None and c.kind == "JIB_PILLAR":       # (its slim head: the foot and the switch box reach further)
            x0 = min(x0, -s.base, -s.post_r - 0.23)
        return KindEnvelope(radius, radius, z, z, s.z_gb, x0, s.axis + radius, radius, tail, s.axis)
    low = s.low
    top = max(C._top(c, s), s.z_leg + 0.012 if s.legs == "PORTAL" else 0.0)
    side = []
    half = c.span / 2.0
    for sy in (-1.0, 1.0):
        if c.kind == "SEMI_GANTRY":
            out = max(low.ec_w / 2.0 + 0.062, s.leg_y1 / 2.0 + 0.03, s.girder_len / 2.0 - half + 0.012) if sy < 0 else \
                max(s.ec_w / 2.0 + 0.062, s.ec_w / 2.0 + 1.6 * max(0.014, 0.06 * s.wheel_d), s.beam[1] / 2.0 + 0.09)
        else:
            out = max(low.ec_w / 2.0 + 0.062, low.ec_w / 2.0 + 1.6 * max(0.014, 0.06 * low.wheel_d),
                      s.leg_y1 / 2.0 + 0.03, s.girder_len / 2.0 + sy * s.mid - half + 0.012)
            if not s.tyres and sy == s.reel_side:
                out = max(out, _reel_y(s) + 0.13)
            if sy == _ladder_side(c, s):
                out = max(out, s.leg_y1 / 2.0 + 0.16 + 0.75)
        if c.kind == "SEMI_GANTRY" and sy == _ladder_side(c, s):
            out = max(out, s.leg_y1 / 2.0 + 0.16 + 0.75)
        side.append(out)
    x = max(low.ec_len / 2.0 + 0.014 + 0.6 * low.buffer_d, s.ec_len / 2.0 + 0.014 + 0.6 * s.buffer_d
            if c.kind == "SEMI_GANTRY" else 0.0, _width(c, s))
    return KindEnvelope(side[0], side[1], top - (c.rail_z if c.kind == "SEMI_GANTRY" else 0.0), top, s.z_gb,
                        s.park - x, s.park + s.limits["bridge"][1] + x)


def _width(c: Crane, s: KindSizes) -> float:
    """How far the girders, the trolley and what hangs on them reach from the gantry's middle along the travel."""
    if c.girders == 1:
        out = max(_side_reach(s)) + 0.02
        return out + 0.17 if c.control == "PENDANT" else out
    out = s.gauge / 2.0 + max(s.girder_bf / 2.0 + 0.37, s.t_beam_w / 2.0 + 0.02 + s.gearbox_t + 0.05)
    if s.walkway:
        out = max(out, s.walk_out + 0.03, _ladder_x(s)[2] + 0.385 if _ladder_side(c, s) else 0.0)
    return max(out, (s.walk_out + 0.18 if s.walkway else s.gauge / 2.0 + s.girder_bf / 2.0 + 0.41)
               if c.control == "PENDANT" else 0.0)


def _tail(c: Crane, s: KindSizes) -> float:
    """How far a jib's turning parts reach round the axis behind the arm."""
    if c.kind == "JIB_WALL":
        return s.post_r + 0.03
    return s.head_out + (0.3 if _slew_drive(c) else 0.07)


@dataclass
class Zone:
    """A space the crane needs: ``name``, its floor ``outline`` [(x, y), …] in the crane's frame (counter-clockwise),
    from ``z0`` to ``z1`` above the floor, and whether something moves through it."""
    name: str
    outline: list
    z0: float
    z1: float
    moving: bool = True


def _sector(cx: float, r: float, near: float, a: float, b: float) -> list:
    """What an arm of the length ``r``, ``near`` to either side, sweeps from the angle a to b (degrees) round (cx, 0)."""
    extra = math.degrees(math.asin(min(1.0, near / r)))
    if b - a + 2.0 * extra >= 359.0:
        return [tuple(p) for p in (arc(cx, 0.0, r / math.cos(math.pi / 48), 0.0, 360.0, 48)[:-1]).tolist()]
    n = max(4, int((b - a) / 7.5) + 2)
    k = 1.0 / math.cos(math.radians((b - a + 2.0 * extra) / n / 2.0))                     # (outside the true arc)
    pts = arc(cx, 0.0, r * k, a - extra, b + extra, n).tolist()
    if b - a < 180.0:                                            # round the back of the axis
        m = 8
        k = 1.0 / math.cos(math.radians((180.0 - (b - a)) / m / 2.0)) if b - a > 0.0 else 1.0 / math.cos(math.pi / 16)
        pts += arc(cx, 0.0, near * k, b + 90.0, a + 270.0, m).tolist()
    else:                                                        # the gap between the two ends of the turn
        g = math.radians((a + b) / 2.0 + 180.0)
        w = math.radians(360.0 - (b - a)) / 2.0
        d = near / max(math.sin(w), 1e-6)
        if d < r:
            pts.append([cx + d * math.cos(g), d * math.sin(g)])
        else:                                                    # the gap is too narrow to be of use
            return _sector(cx, r, near, -180.0, 180.0)
    return [tuple(p) for p in pts]


def zones(c: Crane) -> list:
    """The spaces the crane needs, for a room's fit and its warnings: every part, at every joint value, is inside one of
    them. Jib: "foot" (pillar or brackets, still), "arm", "hoist" (the hook's circle down to its lowest). Gantry:
    "track −y" / "track +y" (a rail with its legs and sill), "girders" (with the trolley and the pendant), "hoist",
    "remote" (the radio remote's stand)."""
    if c.kind in _light().KINDS:                                 # (the small cranes of 0831a have their own)
        return _light().zones(c)
    c = C.fitted(c)
    s = sizes(c)
    e = envelope(c)
    hook = _block_half(s) + 0.02
    z_hook = float(c.hook_low) - s.hook_under - 0.002
    z_gear = s.z_rope - s.gear_top - s.r_flange - 0.4            # the hoist's own underside, roughly
    if c.kind in JIBS:
        near = max(s.side, e.tail)
        a, b = float(c.slew_from), float(c.slew_to)
        out = []
        if c.kind == "JIB_PILLAR":
            w = max(s.base, s.post_r + 0.36) + 0.02
            out.append(Zone("foot", _rect(-w, w, -w, w), 0.0, s.z_head, False))
        else:
            out.append(Zone("foot", _rect(0.0, s.axis + s.post_r + 0.08, -s.base - 0.1, s.base + 0.1), 0.0, e.z_top,
                            False))
        out.append(Zone("arm", _sector(s.axis, e.radius, near, a, b), min(z_gear, s.z_low - 0.01), e.z_top))
        if s.hoist is not None:                                  # the chain hoist, its bag, pendant or hand chain
            out[-1].z0 = min([s.z_low - 0.01, s.z_gb - 0.05] + [f.a[2] - f.deep - 0.01 for f in s.feeds])
            out.append(Zone("trolley", _sector(s.axis, s.r_max + s.hoist.u1 + 0.02, s.hoist.v + 0.005, a, b),
                            _light()._low(s) - 0.005, s.z_gt))
        elif c.control == "PENDANT":
            out.append(Zone("pendant", _sector(s.axis, s.arm_end + 0.05, 0.08, a, b), 1.0, s.z_gb))
        r = s.r_max + hook
        out.append(Zone("hoist", _sector(s.axis, r, max(hook, 0.05), a, b), z_hook, s.z_gb))
        return out
    x0, x1, half = e.x0, e.x1, c.span / 2.0
    out = []
    track0, track1 = min(0.0, x0), max(float(c.length), x1)
    for name, sy, over in (("track −y", -1.0, e.below), ("track +y", 1.0, e.above)):
        if c.kind == "SEMI_GANTRY" and sy > 0:
            out.append(Zone("runway", _rect(track0 - 0.01, track1 + 0.01, half - s.ec_w / 2.0 - 0.7,
                                            half + max(over, s.beam[1] / 2.0 + 0.02, float(c.bracket_out)
                                                       if c.supports == "BRACKETS" else 0.0,
                                                       0.35 if c.supports == "COLUMNS" else 0.0) + 0.02),
                            0.0 if c.supports == "COLUMNS" else c.rail_z - s.rail[1] - s.beam[0] - 1.0, e.z_top))
            continue
        inn, wide = half - s.inner - 0.02, half + over + 0.02
        out.append(Zone(name, _rect(track0 - 0.01, track1 + 0.01, *((-wide, -inn) if sy < 0 else (inn, wide))), 0.0,
                        e.z_top))
    lo, hi = s.limits["trolley"]
    out.append(Zone("girders", _rect(x0, x1, -half - e.below - 0.01, half + e.above + 0.01),
                    min(z_gear, s.z_gb - 0.35, *((min(1.25, s.z_gb - 1.0) - 0.01,) if c.control == "PENDANT" else ())),
                    e.z_top))
    if c.control != "PENDANT" and c.remote:                      # the radio remote on its stand
        x, y, z = remote_place(c)
        out.append(Zone("remote", _rect(x - 0.17, x + 0.17, y - 0.14, y + 0.14), 0.0, z + 0.4, False))
    out.append(Zone("hoist", _rect(s.park - hook, s.park + s.limits["bridge"][1] + hook, lo - hook, hi + hook), z_hook,
                    s.z_gt))
    return out


def _rect(x0, x1, y0, y1) -> list:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ----------------------------------------------------------------------------------------------------------------------
# shapes: the jibs
# ----------------------------------------------------------------------------------------------------------------------

def _moved(pieces, m) -> list:
    """The pieces with their meshes moved by the matrix ``m``."""
    for p in pieces:
        p._m = [x.at(m) for x in p._m]
    return pieces


def _slew_drive(c: Crane) -> bool:
    """The arm of the bigger pillar jibs is turned by a motor; the others are pushed round by hand."""
    return c.kind == "JIB_PILLAR" and c.capacity_t * c.reach >= 8.0 and c.hoist != "HAND"


def _flat(p, q, y0: float, y1: float, height: float) -> Mesh:
    """A flat bar from p to q (points (x, z)), ``y0`` … ``y1`` across, its ends round the two points."""
    p, q = np.asarray(p, dtype=float), np.asarray(q, dtype=float)
    ln = float(np.hypot(*(q - p)))
    r = height / 2.0
    o = np.concatenate((arc(ln, 0.0, r, -90.0, 90.0, 8), arc(0.0, 0.0, r, 90.0, 270.0, 8)))
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    return ext_y(o, y0, y1, smooth_deg=30.0).at(T(p[0], 0.0, p[1]) @ R("y", -ang))


def _lug(x: float, z: float, base0: float, base1: float, z0: float, r: float, t: float) -> Mesh:
    """An upright lug plate with a round head at (x, z) on a foot from ``base0`` to ``base1`` at z0, ``t`` thick."""
    return ext_y(_ccw(np.concatenate((((base0, z0), (base1, z0)), arc(x, z, r, 0.0, 180.0, 10)))), -t / 2.0, t / 2.0,
                 smooth_deg=30.0)


def _arm(c: Crane, s: KindSizes) -> list:
    """What turns: the slewing head round the pillar (or the mast between the brackets), the arm with its tie, stops and
    capacity plates, the conductor line – and the pendant's own piece is ``_jib_pendant``. Made with the axis at x = 0."""
    h, b, tf = s.girder_h, s.girder_b, s.girder_tf
    zt, zb = s.z_gt, s.z_gb
    head = Piece("Slewing head" if c.kind == "JIB_PILLAR" else "Mast", "paint")
    arm = Piece("Arm", "paint")
    tie, elec = Piece("Tie", "paint"), Piece("Arm electrics", "cabinet")
    out = [head, arm, tie, elec]
    ro = s.head_out
    if c.kind == "JIB_PILLAR":
        ri = s.head_in
        wall = lathe(((ri, s.z_low), (ro, s.z_low), (ro, s.z_head - 0.02), (ri, s.z_head - 0.02), (ri, s.z_low)), _N)
        head.add(wall)
        lift = 0.1                                               # the roller ring at its foot, the lid on its top
        head.add(ring(ro + 0.045, ro - 0.002, s.z_low, s.z_low + 0.016, _N))
        head.add(ring(ro + 0.045, ro - 0.002, s.z_low + lift, s.z_low + lift + 0.016, _N))
        for a in (45.0, 135.0, 225.0, 315.0):                    # four guide rollers' housings
            head.add(box(ro - 0.004, ro + 0.05, -0.05, 0.05, s.z_low + 0.014, s.z_low + lift + 0.002, chamfer=0.004)
                     .at(R("z", a)))
            head.add(cyl(0.016, s.z_low + lift + 0.016, s.z_low + lift + 0.03, 12).to(ro + 0.022, 0.0, 0.0)
                     .at(R("z", a)), "steel")
        head.add(cyl(ro + 0.02, s.z_head - 0.02, s.z_head, _N, chamfer=0.004))
        head.add(C._cover(0.55 * ro, 0.04, bolts=8).to(0.0, 0.0, s.z_head), "steel")
        n = 12
        head.add(copies(ngon(0.011, 6, s.z_head, s.z_head + 0.01),
                        [R("z", 360.0 * i / n) @ T(0.88 * ro, 0.0, 0.0) for i in range(n)]), "steel")
        if _slew_drive(c):                                       # the slewing drive behind the head
            drv = Piece("Slewing drive", "drive")
            z0 = s.z_low + lift + 0.04
            drv.add(box(-ro - 0.2, -ro + 0.01, -0.09, 0.09, z0, z0 + 0.15, chamfer=0.012))
            drv.add(C._motor(0.075, 0.24, fins=14, n=16).at(T(-ro - 0.11, 0.0, z0 + 0.15) @ R("z", 90.0)))
            out.append(drv)
    else:
        rp = _pin(s)
        head.add(cyl(ro, s.z_low, s.z_head, _N, chamfer=0.006))
        for z0, z1, zz in ((s.z_head, s.z_head + 0.1, s.z_head + 0.004), (s.z_low - 0.1, s.z_low, s.z_low - 0.004)):
            head.add(cyl(rp, z0, z1, 24), "steel")               # the pins in the brackets, with a shoulder ring
            head.add(cyl(rp + 0.012, min(zz, z0 if z0 > s.z_low else z1), max(zz, z0 if z0 > s.z_low else z1), 24), "steel")
    # the arm: a rolled I-beam, welded to the head, with a gusset over and an end plate
    x0 = math.sqrt(max(ro * ro - b * b / 4.0, 0.25 * ro * ro)) * math.cos(math.pi / _N) - 0.003
    x1 = s.arm_end
    arm.add(ext_x(C.i_outline(h, b, s.girder_tw, tf) + (0.0, zb), x0, x1))
    arm.add(box(x1, x1 + 0.012, -b / 2.0 - 0.004, b / 2.0 + 0.004, zb - 0.004, zt + 0.004))
    g = _clamp(0.9 * h, 0.16, 0.45)
    arm.add(ext_y(_ccw(((ro - 0.006, zt - 0.001), (ro + g, zt - 0.001), (ro + g, zt + 0.02), (ro - 0.006, zt + g))), -0.006,
                  0.006))
    # the stops of the trolley at either end of its way
    k = s.k
    dwt, pl, xp = s.t_wheel_d, _plates(_view(s)) * k, s.girder_bl / 2.0 + 0.026 * k
    for x, sg in ((s.r_min - pl - 0.045, -1.0), (s.r_max + pl + 0.045, 1.0)):
        for sy in (-1.0, 1.0):
            ya, yb = sorted((sy * (s.girder_tw / 2.0 - 0.001), sy * (xp + (0.035 * k if s.hoist is None else 0.004))))
            arm.add(box(x, x + sg * 0.014, ya, yb, s.z_trail + 0.001, s.z_trail + 0.5 * dwt + 0.035 * k), "red")
    # the capacity plates on the web
    web = h - 2.0 * tf
    ph = _clamp(0.6 * web, 0.08 if s.hoist is None else 0.03, 0.3)
    pw = 2.6 * ph
    zp, xm = (zt + zb) / 2.0, (s.r_min + s.r_max) / 2.0
    for sy in (-1.0, 1.0):
        yw = sy * s.girder_tw / 2.0
        arm.add(box(xm - pw / 2 - 0.006, xm + pw / 2 + 0.006, yw, yw + sy * 0.003, zp - ph / 2 - 0.006, zp + ph / 2 + 0.006),
                "cabinet")
        arm.add(plate_uv(xm - pw / 2, xm + pw / 2, zp - ph / 2, zp + ph / 2, yw + sy * 0.0036, sy), "plate")
    # the tie: two flats from a lug on the head down to a lug on the arm
    hb = _clamp(0.03 + 0.012 * math.sqrt(c.capacity_t * c.reach), 0.04, 0.12)
    tl = 0.02
    up, lo = (ro + 0.09, s.z_head - 0.1), (s.tie_r, zt + 0.09)
    tie.add(_lug(lo[0], lo[1], lo[0] - 0.12, lo[0] + 0.1, zt - 0.001, 0.055, tl))
    tie.add(ext_y(_ccw(np.concatenate((((ro - 0.006, up[1] - 0.13), ), arc(up[0], up[1], 0.055, -70.0, 90.0, 8),
                                       ((ro - 0.006, up[1] + 0.055), )))), -tl / 2.0, tl / 2.0, smooth_deg=30.0))
    for sy in (-1.0, 1.0):
        ya, yb = sorted((sy * (tl / 2.0 + 0.001), sy * (tl / 2.0 + 0.011)))
        tie.add(_flat(up, lo, ya, yb, hb))
    for x, z in (up, lo):
        tie.add(cyl(0.016, -0.036, 0.036, 14).at(T(x, 0.0, z) @ ALONG_Y), "steel")
        for sy in (-1.0, 1.0):
            tie.add(ngon(0.026, 6, 0.0, 0.012).at(T(x, sy * 0.022, z) @ (ALONG_Y if sy > 0 else R("x", 90.0))), "steel")
    if s.hoist is not None:                                      # a chain hoist: the trailing cable beside the arm
        if not s.feeds:
            return [p for p in out if p is not elec]
        x, y, z = (float(v) for v in s.feeds[0].a)
        x -= s.axis
        elec.add(box(x - 0.05, x - 0.02, y - 0.03, y + 0.03, z + 0.005, z + 0.065, chamfer=0.004))
        elec.add(box(x - 0.045, x - 0.025, b / 2.0 - 0.012, y - 0.029, zb + tf, zb + tf + 0.005), "steel")
        elec.add(tube(((ro - 0.004, 0.3 * ro, zb + 0.5 * h), (ro + 0.02, 0.3 * ro, zb + 0.5 * h), (x - 0.06, y, z + 0.035),
                       (x - 0.045, y, z + 0.035)), 0.0055, 8), "rubber")
        return out
    # the conductor line beside the arm (the trolley's collector runs under it: ``workshop_crane._monorail``)
    yc = b / 2.0 + 0.22 * k
    r0, r1 = s.r_min - pl - 0.04, s.arm_end - 0.08
    elec.add(box(r0, r1, yc - 0.028, yc + 0.028, zt - 0.16 * k, zt - 0.07 * k, chamfer=0.006), "pendant")
    skip = (s.tie_r - 0.16, s.tie_r + 0.14)
    for x in C._spaced(r0 + 0.12, r1 - 0.1, 1.6):
        if skip[0] < x < skip[1]:                                # (clear of the tie's lug)
            x = skip[1] + 0.02
        elec.add(box(x - 0.02, x + 0.02, b / 2.0 - 0.02, yc + 0.034, zt, zt + 0.008), "steel")
        elec.add(box(x - 0.025, x + 0.025, yc - 0.034, yc + 0.034, zt - 0.1 * k, zt + 0.0075), "steel")
    feed = [(ro - 0.004, 0.4 * ro, zt + 0.3 * h + 0.06), (ro + 0.08, 0.4 * ro, zt + 0.3 * h + 0.06), (r0 - 0.06, yc, zt + 0.03),
            (r0 - 0.06, yc, zt - 0.115 * k), (r0 + 0.01, yc, zt - 0.115 * k)]
    elec.add(tube(feed, 0.009, 8), "rubber")
    return out


def _pin(s: KindSizes) -> float:
    """The radius of the pins a wall jib's mast turns on."""
    return round(_clamp(0.55 * s.post_r, 0.03, 0.09), 3)


def _pillar(c: Crane, s: KindSizes) -> list:
    """The pillar on its base plate with gussets and anchors, its switch box and the cable up to the arm."""
    r, w = s.post_r, s.base
    tp = round(_clamp(0.02 + 0.03 * r, 0.02, 0.04), 3)
    top = s.z_head - 0.024
    post, elec = Piece("Pillar", "structure"), Piece("Pillar electrics", "cabinet")
    post.add(box(-w, w, -w, w, 0.0, tp, chamfer=0.004))
    post.add(cyl(r, tp - 0.001, top, _N))
    gh, gl = _clamp(1.1 * r, 0.12, 0.35), w - 0.03
    tri = _ccw(((r - 0.01, tp - 0.001), (gl, tp - 0.001), (gl, tp + 0.03), (r + 0.02, tp + gh), (r - 0.01, tp + gh)))
    gus = ext_y(tri, -0.006, 0.006)
    for a in range(0, 360, 90):
        post.add(gus.at(R("z", a)))
    dia = _clamp(0.09 * r + 0.008, 0.016, 0.036)
    e = w - max(0.05, 1.8 * dia)
    spots = [(sx * e, sy * e) for sx in (-1, 1) for sy in (-1, 1)]
    if r > 0.15:                                                 # eight anchors under the bigger ones
        spots += [(sx * e, sy * 0.45 * e) for sx in (-1, 1) for sy in (-1, 1)]
    post.add(copies(join_anchor(dia, tp), [T(x, y, 0.0) for x, y in spots]), "steel")
    if c.hoist == "HAND":                                        # nothing electric on it
        return [post]
    z0 = 1.15
    if s.feeds:                                                  # (a low arm's trailing cable goes over the box and its conduit)
        z0 = min(z0, round(min(f.a[2] - f.deep - f.r for f in s.feeds) - 0.03 - 0.475, 3))
    xb = -r * math.cos(math.pi / _N)
    elec.add(box(xb - 0.02, xb + 0.01, -0.06, 0.06, z0 + 0.04, z0 + 0.36), "steel")
    elec.add(box(xb - 0.19, xb - 0.02, -0.13, 0.13, z0, z0 + 0.4, chamfer=0.01))
    elec.add(box(xb - 0.194, xb - 0.19, -0.11, 0.11, z0 + 0.02, z0 + 0.38))
    elec.add(box(xb - 0.197, xb - 0.194, -0.045, 0.045, z0 + 0.22, z0 + 0.31), "pendant")   # the main switch
    elec.add(cyl(0.024, 0.0, 0.012, 16).at(T(xb - 0.197, 0.0, z0 + 0.265) @ R("y", -90.0)), "red")
    elec.add(box(xb - 0.222, xb - 0.209, -0.007, 0.007, z0 + 0.243, z0 + 0.287), "red")
    zc = s.z_low - 0.05
    elec.add(tube(((xb - 0.05, 0.09, z0 + 0.4), (xb - 0.05, 0.09, z0 + 0.46), (xb - 0.014, 0.05, z0 + 0.54),
                   (xb - 0.014, 0.05, zc)), 0.011, 8), "rubber")
    for z in C._spaced(z0 + 0.6, max(z0 + 0.61, zc - 0.06), 0.7):
        if z < zc - 0.03:
            elec.add(box(xb - 0.027, xb + 0.005, 0.03, 0.07, z - 0.008, z + 0.008), "steel")
    return [post, elec]


def join_anchor(d: float, z: float) -> Mesh:
    """An anchor bolt's nut with its washer and the stud standing out of it."""
    return C.join(bolt(d, z), cyl(0.5 * d, z + 0.8 * d, z + 1.5 * d, 10))


def _brackets(c: Crane, s: KindSizes) -> list:
    """A wall jib's two brackets: a plate on the wall or column, two cheeks out to a bearing round the mast's pin, a lid
    over it."""
    brk = Piece("Brackets", "structure")
    walls = c.bracket_on == "walls"
    tp = 0.02
    rp = _pin(s)
    ri, ro = rp / math.cos(math.pi / 24) + 0.0015, rp + 0.045
    ax, w = s.axis, s.base
    hh = 0.1
    deep = _clamp(0.24 + 0.035 * c.capacity_t * c.reach ** 0.5, 0.26, 0.6)
    dia = 0.02 if c.capacity_t * c.reach < 10.0 else 0.024
    out = [brk]
    for up in (True, False):
        if up:                                                   # the bearing over the mast, the plate reaching down
            z0, z1 = s.z_head + 0.006, s.z_head + 0.006 + hh
            lid = (z1 - 0.001, z1 + 0.012)
        else:
            z0, z1 = s.z_low - 0.006 - hh, s.z_low - 0.006
            lid = (z0 - 0.012, z0 + 0.001)
        brk.add(ring(ro, ri, z0, z1, 24).to(ax, 0.0, 0.0))
        brk.add(cyl(ro - 0.004, lid[0], lid[1], 24, chamfer=0.003).to(ax, 0.0, 0.0))
        free = ax - s.post_r - 0.05                              # the cheeks stay flat over the mast
        cheek = _ccw(((tp - 0.001, z1 - 0.004), (ax, z1 - 0.004), (ax, z0 + 0.004), (free, z0 + 0.004),
                      (tp - 0.001, z1 - deep)))
        for sy in (-1.0, 1.0):
            ya, yb = sorted((sy * (ro - 0.016), sy * (ro - 0.004)))
            brk.add(ext_y(cheek, ya, yb))
        xs = tp + 0.45 * (free - tp)                             # a stiffener between the cheeks
        zs = z1 - deep + (deep - hh) * (xs - tp) / max(free - tp, 1e-6)
        brk.add(box(xs - 0.005, xs + 0.005, -ro + 0.01, ro - 0.01, zs + 0.02, z1 - 0.004))
        za, zb = z1 - deep - 0.07, z1 + 0.05
        brk.add(box(0.0, tp, -w, w, za, zb, chamfer=0.003))
        rows = (za + 0.045, zb - 0.045) + (((za + zb) / 2.0,) if walls else ())
        nut = join_anchor(dia, 0.0)
        brk.add(copies(nut, [T(tp, sy * (w - 0.045), z) @ ALONG_X for sy in (-1.0, 1.0) for z in rows]), "steel")
    return out


def _jib_pendant(c: Crane, s: KindSizes) -> list:
    """The pendant at the arm's end, past everything the trolley takes along."""
    pen = Piece("Pendant", "rubber")
    x, zb = s.arm_end - 0.09, s.z_gb
    z1 = min(1.2, zb - 1.0)
    pen.add(box(x - 0.03, x + 0.03, -0.03, 0.03, zb - 0.012, zb), "steel")
    pen.add(tube(((x, 0.0, zb - 0.01), (x, 0.0, z1 + 0.34)), 0.011, 8))
    pen.add(tube(((x, 0.018, zb - 0.01), (x, 0.018, z1 + 0.34)), 0.003, 5), "steel")
    pen.add(lathe(((0.0, z1 + 0.3), (0.03, z1 + 0.3), (0.012, z1 + 0.36), (0.0, z1 + 0.36)), 10).to(x, 0.0, 0.0))
    pen.add(box(x - 0.035, x + 0.035, -0.04, 0.04, z1, z1 + 0.3, chamfer=0.008), "pendant")
    face = T(x + 0.035, 0.0, 0.0) @ ALONG_X
    for i in range(6):
        pen.add(cyl(0.011, 0.0, 0.008, 10).at(T(0.0, 0.0, z1 + 0.04 + 0.036 * i) @ face), "rubber")
    pen.add(cyl(0.016, 0.0, 0.016, 12).at(T(0.0, 0.0, z1 + 0.265) @ face), "red")
    return [pen]


def remote_place(c: Crane) -> tuple:
    """Where the radio remote's shelf is: (x, y, its height) – a jib's on the pillar or the wall, a gantry's on a stand
    beside the start of its track."""
    s = sizes(c)
    if c.kind == "JIB_PILLAR":
        return 0.0, s.post_r + 0.15, 1.0
    if c.kind == "JIB_WALL":
        return 0.16, 0.0, 1.0
    return 0.45 - (0.0 if not s.tyres else 0.3), -(c.span / 2.0 - max(0.6, s.inner + 0.2)), 1.0


def _jib_remote(c: Crane, s: KindSizes) -> list:
    """The radio remote on a shelf fixed to the pillar, or to the wall under the lower bracket."""
    x, y, zs = remote_place(c)
    stand = Piece("Remote stand", "cabinet")
    shelf = Piece("_", "cabinet")                                # made pointing along +x from its fixing, then turned
    shelf.add(box(-0.13, 0.13, -0.11, 0.11, zs - 0.012, zs, chamfer=0.003))
    for sy in (-1.0, 1.0):
        shelf.add(box(-0.13, 0.13, sy * 0.11 - 0.004, sy * 0.11 + 0.004, zs - 0.002, zs + 0.02))
    shelf.add(box(0.122, 0.13, -0.11, 0.11, zs - 0.002, zs + 0.02))
    tri = _ccw(((-0.14, zs - 0.01), (0.09, zs - 0.01), (-0.14, zs - 0.16)))
    for sy in (-1.0, 1.0):
        shelf.add(ext_y(tri, sy * 0.05 - 0.003, sy * 0.05 + 0.003), "steel")
    shelf.add(box(-0.16, -0.135, -0.07, 0.07, zs - 0.17, zs + 0.01), "steel")
    turn = 90.0 if c.kind == "JIB_PILLAR" else 0.0
    m = T(x, y, 0.0) @ R("z", turn)
    for mesh, slot in zip(shelf._m, shelf._k):
        stand.add(mesh.at(m), shelf.looks[slot[0]])
    rem = C._hand_remote(x, y, zs)
    if turn:
        rem.at = rem.at @ R("z", turn)
    return [stand, rem]


def _jib_parts(c: Crane, s: KindSizes) -> dict:
    at = T(s.axis, 0.0, 0.0)
    if s.hoist is not None:
        L = _light()
        made = L.flange_trolley_parts(s, s.hoist, at @ T(s.r_min, 0.0, s.z_gb), s.pendant_z, L._hand_low(s))
        arm = _moved(_arm(c, s), at)
        if s.feeds:
            f, y = s.feeds[0], s.feeds[0].a[1]
            arm += L.side_cable(s, f, "Arm cable", 0.0, y, f.a[0] - 0.02, s.axis + s.r_max - s.hoist.u0 - 0.03,
                                T(0.0, 0.0, s.z_gb))
            made["trolley"][0].add(L._side_tow(s, s.hoist, y).at(at @ T(s.r_min, 0.0, s.z_gb)), "steel")
        return {"runway": _pillar(c, s) if c.kind == "JIB_PILLAR" else _brackets(c, s), "bridge": arm, **made}
    # the hoist hangs under a girder along y: turned to x, and brought down to its size
    gear = at @ T(s.r_min, 0.0, 0.0) @ R("z", -90.0) @ C.SC(s.k, s.k, s.k)
    cv, v = (c, s) if s.k == 1.0 else (replace(c, hook_low=c.hook_low / s.k), _view(s))
    out = {"runway": _pillar(c, s) if c.kind == "JIB_PILLAR" else _brackets(c, s),
           "bridge": _moved(_arm(c, s), at), "trolley": _moved(C._monorail(cv, v), gear),
           "hook": _moved(C._block(cv, v), gear), "rope": _moved(C._rope(cv, v), gear)}
    if c.control == "PENDANT":
        out["pendant"] = _moved(_jib_pendant(c, s), at)
    elif c.remote:
        out["remote"] = _jib_remote(c, s)
    return out


# ----------------------------------------------------------------------------------------------------------------------
# shapes: the gantries
# ----------------------------------------------------------------------------------------------------------------------

def _between(lo, hi) -> Mesh:
    """A closed post between two level rectangles (x0, x1, y0, y1, z): a leg's box section, drawn in towards its foot."""
    v = [(x, y, r[4]) for r in (lo, hi) for x, y in ((r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3]))]
    q = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    return Mesh(v, [t for a, b, cc, d in q for t in ((a, b, cc), (a, cc, d))])


def _legs(c: Crane, s: KindSizes, sides) -> Piece:
    """The two legs of each side in ``sides`` from its sill up to the girders, with their foot plates and what joins
    them at the top."""
    legs = Piece("Legs", "paint")
    X, low = s.park, s.low
    wx, w0, w1 = s.leg_x / 2.0, s.leg_y0 / 2.0, s.leg_y1 / 2.0
    zf, zt = low.z_ct, s.z_leg
    foot = low.wheelbase / 2.0
    under = s.z_gt - s.end_h
    zl = zf + 0.02

    def at(z):                                                   # a leg's middle at a height
        return foot + (s.leg_top - foot) * (z - zl) / (zt - zl)

    for sy in sides:
        y = sy * c.span / 2.0
        for sx in (-1.0, 1.0):
            xa, xb = X + sx * foot, X + sx * s.leg_top
            legs.add(_between((xa - wx, xa + wx, y - w0, y + w0, zl), (xb - wx, xb + wx, y - w1, y + w1, zt)))
            legs.add(box(xa - wx - 0.05, xa + wx + 0.05, y - w0 - 0.01, y + w0 + 0.01, zf, zl))
            legs.add(copies(bolt(0.02, zl), [T(xa + ax * (wx + 0.028), y + ay * (w0 - 0.03), 0.0)
                                            for ax in (-1, 1) for ay in (-1, 1)]), "steel")
            if s.legs == "TWO":                                  # bolted under its girder
                hw = max(wx, s.girder_bl / 2.0) + 0.02
                legs.add(box(xb - hw, xb + hw, y - w1 - 0.03, y + w1 + 0.03, zt, zt + 0.02))
        if s.legs == "HEAD":                                     # both legs into one head under the girder's end
            hw = 2.0 * wx + 0.05
            legs.add(box(X - hw, X + hw, y - w1 - 0.004, y + w1 + 0.004, zt - 0.03, under - 0.02, chamfer=0.006))
            hp = max(hw, s.girder_bl / 2.0 + 0.05)
            legs.add(box(X - hp, X + hp, y - w1 - 0.03, y + w1 + 0.03, under - 0.02, under))
        elif s.legs == "PORTAL":                                 # past the girder, a beam over it carries it
            za = s.z_gt + 0.02
            legs.add(box(X - s.leg_top + 0.01, X + s.leg_top - 0.01, y - 0.8 * w1, y + 0.8 * w1, za, zt - 0.006))
            legs.add(box(X - s.girder_bf / 2.0 + 0.03, X + s.girder_bf / 2.0 - 0.03, y - 0.7 * w1, y + 0.7 * w1,
                         s.z_gt, za))
            for sx in (-1.0, 1.0):
                legs.add(box(X + sx * s.leg_top - wx - 0.012, X + sx * s.leg_top + wx + 0.012, y - w1 - 0.012,
                             y + w1 + 0.012, zt - 0.002, zt + 0.012))
        k = c.cant_low if sy < 0 else c.cant_high                # a brace between the legs of the tall ones, where the
        if zt - zl > 3.5 and not k > 0.0:                        # hook does not pass
            z = zl + 0.42 * (zt - zl)
            hb = 0.5 * s.leg_x
            x = at(z) - wx * 0.5
            legs.add(box(X - x, X + x, y - 0.7 * w0, y + 0.7 * w0, z - hb / 2.0, z + hb / 2.0))
    if s.legs == "TWO" and c.kind == "GANTRY":                   # the girders' ends tied to each other
        hb = 0.7 * s.girder_h
        for sg in (-1.0, 1.0):
            y = s.mid + sg * (s.girder_len / 2.0 - 0.13)
            zc = (s.z_gt + s.z_gb) / 2.0
            legs.add(box(X - s.gauge / 2.0, X + s.gauge / 2.0, y - 0.08, y + 0.08, zc - hb / 2.0, zc + hb / 2.0))
    return legs


def _tyre(d: float, w: float, few: bool) -> tuple:
    """A tyre about z, centred on z = 0, and its rim: (rubber, painted rim with its nuts)."""
    r, h = d / 2.0, w / 2.0
    rr = 0.56 * r
    g = 0.05 * w
    half = [(rr, -0.72 * h), (0.8 * r, -h), (0.93 * r, -0.96 * h), (r, -0.76 * h)]
    if not few:                                                  # the tread's two grooves
        half += [(r, -0.34 * h), (0.955 * r, -0.34 * h + g), (0.955 * r, -0.2 * h), (r, -0.2 * h + g)]
    prof = half + [(x, -z) for x, z in reversed(half)] + [(rr, -0.72 * h)]
    tyre = lathe(prof, 26 if few else 36, smooth_deg=35.0)
    disc = [(0.0, -0.2 * h), (0.34 * r, -0.2 * h), (0.36 * r, -0.3 * h)] if not few else [(0.0, -0.3 * h)]
    disc += [(0.5 * r, -0.3 * h), (0.5 * r, -0.76 * h), (rr + 0.004, -0.76 * h)]
    rim = lathe(disc + [(x, -z) for x, z in reversed(disc)], 18 if few else 24, smooth_deg=35.0)
    return tyre, rim


def _tyre_side(c: Crane, s: KindSizes, y: float, sy: float, carr: Piece, drives: Piece, wheels: Piece) -> None:
    """One side of a gantry on tyres: the sill, a fork with one tyre (or two in line) at each end, a wheel drive."""
    low, X = s.low, s.park
    dw, w = low.wheel_d, s.tyre_w
    w2, l2 = low.ec_w / 2.0, low.ec_len / 2.0
    carr.add(box(X - l2, X + l2, y - w2, y + w2, low.z_cb, low.z_ct, chamfer=0.014))
    foot, rub = C._buffer(low.buffer_d)
    tyre, rim = _tyre(dw, w, s.tyres > 1)
    za, zm = low.z_wheel, (low.z_cb + low.z_ct) / 2.0
    ra = 0.11 * dw
    for sx in (-1.0, 1.0):
        m = T(X + sx * l2, y, zm) @ (ALONG_X if sx > 0 else R("y", -90.0))
        carr.add(foot.at(m), "steel")
        carr.add(rub.at(m), "rubber")
        for off in ((0.0,) if s.tyres == 1 else (-dw / 2.0 - 0.02, dw / 2.0 + 0.02)):
            x = X + sx * low.wheelbase / 2.0 + off
            wheels.add(tyre.at(T(x, y, za + TOUCH) @ ALONG_Y))
            wheels.add(rim.at(T(x, y, za + TOUCH) @ ALONG_Y), "cabinet")
            half = 0.24 * dw
            cheek = _ccw(np.concatenate((((x - half, low.z_cb + 0.004), ), arc(x, za, ra, 180.0, 360.0, 10),
                                         ((x + half, low.z_cb + 0.004), ))))
            for sd in (-1.0, 1.0):
                ya, yb = sorted((y + sd * (w2 - 0.03), y + sd * (w2 - 0.01)))
                carr.add(ext_y(cheek, ya, yb, smooth_deg=30.0))
                m = T(x, y + sd * (w2 - 0.01), za) @ (ALONG_Y if sd > 0 else R("x", 90.0))
                carr.add((C._cover(0.75 * ra, 0.012, bolts=5) if s.tyres == 1 else
                          cyl(0.75 * ra, 0.0, 0.03, 12)).at(m), "steel")
            carr.add(cyl(0.35 * ra, -w2 + 0.012, w2 - 0.012, 12).at(T(x, y, za) @ ALONG_Y), "steel")
    rm = _clamp(0.045 + 0.04 * dw, 0.05, 0.1)                    # the drive on one corner's inner cheek
    x = X - low.wheelbase / 2.0 + (0.0 if s.tyres == 1 else dw / 2.0 + 0.02)
    yi = y - sy * w2
    drives.add(box(x - 0.8 * ra, x + 0.8 * ra, yi, yi - sy * 0.13, za - 0.8 * ra, za + 0.24 * dw, chamfer=0.01))
    drives.add(C._motor(rm, 2.6 * rm, fins=12, n=14)
               .at(T(x + 0.8 * ra, yi - sy * 0.065, za + 0.24 * dw - 0.7 * rm) @ ALONG_X @ R("z", 90.0))
               if rm < 0.06 else box(x - 0.6 * ra, x + 0.6 * ra, yi, yi - sy * 0.12, za + 0.24 * dw, za + 0.38 * dw,
                                     chamfer=0.01))


def _reel_z(s: KindSizes) -> float:
    """The height of the cable reel's shaft."""
    return s.low.z_ct + s.reel_r + 0.06


def _reel_y(s: KindSizes) -> float:
    """How far outside the rail's centre the cable runs."""
    return max(s.low.ec_w / 2.0 + 0.05, s.leg_y1 / 2.0) + 0.14


def _reel(c: Crane, s: KindSizes) -> list:
    """A gantry on rails: the reel on the sill that pays its supply cable out into the channel along the track."""
    sy, X, r = s.reel_side, s.park, s.reel_r
    y0 = sy * c.span / 2.0
    yc = y0 + sy * _reel_y(s)
    zc = _reel_z(s)
    p = Piece("Cable reel", "cabinet")
    out = ALONG_Y if sy > 0 else R("x", 90.0)                    # its shaft, looking outwards
    M = T(X, yc, zc) @ out
    rc = 0.78 * r                                                # the cable wound on it so far
    disc = lathe(((0.0, -0.045), (r - 0.01, -0.045), (r, -0.04), (r, -0.036), (0.3 * r, -0.03), (0.3 * r, 0.03),
                  (r, 0.036), (r, 0.04), (r - 0.01, 0.045), (0.0, 0.045)), 30, smooth_deg=50.0)
    p.add(disc.at(M))
    p.add(lathe(((0.28 * r, -0.026), (rc, -0.026), (rc + 0.008, 0.0), (rc, 0.026), (0.28 * r, 0.026), (0.28 * r, -0.026)), 24,
                smooth_deg=60.0).at(M), "rubber")
    p.add(cyl(0.2 * r, 0.045, 0.075, 18, chamfer=0.006).at(M), "steel")
    back = _reel_y(s) - s.low.ec_w / 2.0                         # its gear and the post it stands on
    p.add(cyl(0.12, -0.045 - 0.06, -0.045, 20, chamfer=0.008).at(M), "drive")
    ya, yb = sorted((yc - sy * 0.09, yc - sy * (back + 0.06)))
    p.add(box(X - 0.06, X + 0.06, ya, yb, s.low.z_ct - 0.001, zc + 0.05, chamfer=0.006), "paint")
    x = X + rc                                                   # the cable down to its guide over the channel
    p.add(tube(((x, yc, zc), (x, yc, 0.05)), 0.014, 8), "rubber")
    p.add(box(x - 0.05, x + 0.05, yc - 0.035, yc + 0.035, 0.045, 0.12, chamfer=0.008), "steel")
    ya, yb = sorted((yc - sy * 0.03, yc - sy * (back + 0.01)))
    p.add(box(x - 0.02, x + 0.02, ya, yb, 0.075, 0.1), "steel")
    zs = s.low.z_cb
    yp = yc - sy * back
    a, b = sorted((yp - sy * 0.02, yp + sy * 0.012))
    p.add(box(x - 0.02, x + 0.02, a, b, 0.075, zs + 0.06), "steel")
    return [p]


def _pack(s: KindSizes) -> tuple:
    """The power pack on a tyre gantry's sill: its box (x0, x1, y0, y1, z0, z1) with y from the wheels' line."""
    room = s.low.wheelbase / 2.0 - s.leg_x - 0.1
    l2 = _clamp(room, 0.25, 0.6)
    w2 = min(s.low.ec_w / 2.0 - 0.01, 0.4)
    return (s.park - l2, s.park + l2, -w2, w2, s.low.z_ct, s.low.z_ct + _clamp(0.9 * l2, 0.35, 0.6))


def _power(c: Crane, s: KindSizes) -> list:
    """A gantry on tyres brings its own power: a pack on the sill between the legs."""
    y = s.reel_side * c.span / 2.0
    x0, x1, y0, y1, z0, z1 = _pack(s)
    p = Piece("Power pack", "cabinet")
    p.add(box(x0, x1, y + y0, y + y1, z0, z1, chamfer=0.015))
    sy = s.reel_side
    yf = y + sy * (y1 if sy > 0 else -y0)
    for i in range(7):                                           # louvres on its outer face, a handle
        z = z0 + (z1 - z0) * (0.2 + 0.09 * i)
        p.add(box(x0 + 0.05, x0 + 0.45 * (x1 - x0), yf, yf + sy * 0.008, z, z + 0.012), "rubber")
    p.add(box(x0 + 0.62 * (x1 - x0), x0 + 0.65 * (x1 - x0), yf, yf + sy * 0.02, z0 + 0.4 * (z1 - z0), z0 + 0.65 * (z1 - z0)),
          "steel")
    return [p]


def _ladder_side(c: Crane, s: KindSizes) -> float:
    """The side with a ladder up to the walkway (0 = none): where the girders end over the legs, away from the reel."""
    if not s.walkway:
        return 0.0
    if c.kind == "SEMI_GANTRY":
        return -1.0
    if not c.cant_high > 0.0 and s.reel_side < 0:
        return 1.0
    return -1.0 if not c.cant_low > 0.0 else 0.0


def _ladder_x(s: KindSizes) -> tuple:
    """x from the gantry's middle of the landing's two edges and of the ladder's middle."""
    x0 = s.gauge / 2.0 + s.girder_bf / 2.0 + 0.015
    return x0, s.walk_out, _clamp((x0 + s.walk_out) / 2.0, s.crab_out + 0.3, s.walk_out - 0.26)


def _ladder(c: Crane, s: KindSizes, sy: float) -> list:
    """The ladder outside the legs of the side ``sy``, its safety cage, and the landing between it and the walkway."""
    X, half = s.park, c.span / 2.0
    lad, deck = Piece("Ladder", "paint"), Piece("Landing", "deck")
    x0, x1, xl = (X + v for v in _ladder_x(s))
    y = sy * (half + s.leg_y1 / 2.0 + 0.16)
    zd = s.walk_z
    z0 = 0.35
    for sx in (-1.0, 1.0):
        lad.add(box(xl + sx * 0.21 - 0.006, xl + sx * 0.21 + 0.006, y - 0.03, y + 0.03, z0, zd + 1.1))
    lad.add(copies(tube(((-0.205, 0.0, 0.0), (0.205, 0.0, 0.0)), 0.012, 5 if zd < 8.0 else 4), [T(xl, y, z) for z in C._spaced(z0 + 0.15, zd - 0.02, 0.3)]))
    top = zd + 1.1
    if zd > 3.2:                                                 # the cage from 2.4 m up
        hoops = C._spaced(2.4, top - 0.03, 1.5 if zd < 8.0 else 2.0)
        a = np.radians(np.linspace(0.0, 180.0, 7))
        pts = [(xl + 0.36 * math.cos(t), y + sy * (0.1 + 0.6 * math.sin(t))) for t in a]
        path = [(xl + 0.21, y)] + pts + [(xl - 0.21, y)]
        for z in hoops:
            lad.add(tube([(p[0], p[1], z) for p in path], 0.004, 4, side=(0.0, 0.0, 1.0), rb=0.025))
        for i in (0, 2, 4, 6):
            px, py = pts[i]
            lad.add(box(px - 0.006, px + 0.006, py - 0.006, py + 0.006, 2.4, top - 0.03))
    ye = s.mid + sy * (s.run - 0.25)                             # the walkway's end
    ya, yb = sorted((ye - sy * 0.002, y - sy * 0.04))
    if yb - ya > 0.02:
        deck.add(box(x0, x1, ya, yb, zd - 0.03, zd))
        r = 0.0212
        xe = max(x0 + 0.05, X + s.crab_out + 0.04)
        for z in (zd + 1.1, zd + 0.55):
            lad.add(tube(((x1 - 0.03, ye - sy * 0.06, z), (x1 - 0.03, y - sy * 0.06, z), (xl + 0.24, y - sy * 0.06, z)), r, 8))
            lad.add(tube(((xe, ye - sy * 0.03, z), (xe, y - sy * 0.06, z), (min(xe + 0.02, xl - 0.24), y - sy * 0.06, z)), r, 8))
        for x in (x1 - 0.03, xe):
            lad.add(tube(((x, y - sy * 0.06, zd - 0.01), (x, y - sy * 0.06, zd + 1.1)), r, 8))
        lad.add(tube(((xe, ye - sy * 0.03, zd - 0.01), (xe, ye - sy * 0.03, zd + 1.1)), r, 8))
    for z in C._spaced(z0 + 0.6, zd - 0.5, 2.2):                 # fixed to the leg behind it
        f = (z - s.low.z_ct) / max(s.z_leg - s.low.z_ct, 1e-6)
        xg = X + s.low.wheelbase / 2.0 + (s.leg_top - s.low.wheelbase / 2.0) * f
        if f <= 0.02 or f > 0.98:
            continue
        wy = s.leg_y0 + (s.leg_y1 - s.leg_y0) * f
        yl = sy * (half + wy / 2.0 - 0.01)
        a, b = sorted((yl, y))
        lad.add(box(xg - 0.012, xg + 0.012, a, b, z - 0.02, z + 0.02))
        xa, xb = sorted((xg, xl + (0.21 if xg > xl else -0.21)))
        lad.add(box(xa, xb, y - 0.012, y + 0.012, z - 0.02, z + 0.02))
    return [lad, deck]


def _gantry_parts(c: Crane, s: KindSizes) -> dict:
    semi = c.kind == "SEMI_GANTRY"
    half, low, L = c.span / 2.0, s.low, float(c.length)
    out = {}
    if c.runway:
        track = C._runway(c, s, sides=(1.0,)) if semi else []
        if not s.tyres:
            rails, stops = Piece("Floor rails", "rail"), Piece("Floor rail stops", "structure")
            for sy in ((-1.0,) if semi else (-1.0, 1.0)):
                C._rail_run(low, sy * half, s.z_floor_rail, 0.0, L, rails, stops)
            track += [rails, stops]
            if not semi:                                         # the channel the supply cable lies in
                y = s.reel_side * (half + _reel_y(s))
                ch = Piece("Cable channel", "deck")
                for sd in (-1.0, 1.0):
                    a, b = sorted((y + sd * 0.02, y + sd * 0.075))
                    ch.add(ext_x(_ccw(((a, 0.0), (b, 0.0), (b, 0.03 if sd < 0 else 0.004), (a, 0.03 if sd > 0 else 0.004))), 0.1,
                                 L - 0.1))
                ch.add(tube(((0.12, y, 0.016), (L - 0.12, y, 0.016)), 0.013, 8), "rubber")
                track.append(ch)
        if track:
            out["runway"] = track
    lines = C.girder_lines(c, s)
    carr = Piece("End carriages" if semi else "Sills", "paint")
    drives = Piece("Travel drives", "drive")
    bridge = []
    if s.tyres:
        wheels = Piece("Tyres", "rubber")
        for sy in (-1.0, 1.0):
            _tyre_side(c, s, sy * half, sy, carr, drives, wheels)
        bridge.append(wheels)
    else:
        for sy in ((-1.0,) if semi else (-1.0, 1.0)):
            C._carriage(low, sy * half, sy, s.z_floor_rail, (), carr, drives)
        if semi:
            C._carriage(s, half, 1.0, c.rail_z, lines, carr, drives)
    lad = _ladder_side(c, s)
    beside = c.girders == 2 and not s.walkway and c.pendant_at < 0.0                      # the pendant hangs there
    cab = None if semi else (0.5 if beside else -0.5) * half - s.mid                       # (in the girders' own frame)
    on = _moved(C._girder_set(c, s, s.run, collector=semi, cab_y=cab, open_end=lad), T(0.0, s.mid, 0.0))
    bridge = on[:1] + [_legs(c, s, (-1.0,) if semi else (-1.0, 1.0)), carr, drives] + bridge + on[1:]
    if not semi:
        bridge += _power(c, s) if s.tyres else _reel(c, s)
    if lad:
        bridge += _ladder(c, s, lad)
    out["bridge"] = bridge
    out["trolley"] = C._monorail(c, s) if c.girders == 1 else C._crab(c, s)
    out["hook"] = C._block(c, s)
    out["rope"] = C._rope(c, s)
    if c.control == "PENDANT":
        ec = s.ec_w if semi else low.ec_w                        # (the pendant's way is worked out from the carriage's)
        out["pendant"] = C._pendant(c, replace(s, ec_w=max(ec, 2.0 * s.inner - 1.0)))
    elif c.remote:
        out["remote"] = C._remote(c, s)
    return out


def parts(c: Crane) -> dict:
    """The shapes at the rig's zero (``workshop_crane.parts`` for these kinds; ``c`` is fitted)."""
    s = sizes(c)
    got = _jib_parts(c, s) if c.kind in JIBS else _gantry_parts(c, s)
    return {g: got[g] for g in C.GROUPS if g in got}
