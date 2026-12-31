"""The parts of turnouts, crossings and track ends as shapes (task 0904d; note ``tasks/0904/POINTS-API.md``). No Blender.

``seat(rail, variant, level)`` what holds a rail on a turnout's long sleeper · ``beam(...)`` the long sleeper · ``thing(id, rail, level)`` what
stands beside the track or at its end: the machine under its cover, the hand lever's box, the lantern's post, a heater's cabinet,
buffer stops, a derailer's bed · ``arm(...)``, ``lantern_head(...)``, ``shoe(...)`` the pieces of them that move · ``bridge(...)`` a turntable's or
traverser's bridge, ``pit(...)`` the hole it lies in.

The frame is the one of ``rail_shapes``: x along the track, y to the left, z up from the rails' tops, in metres. A thing for the
right-hand side is turned half round. Sizes: ``tasks/0904/REF-track.md`` 2.4 – 2.8; what is not there is an estimate.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from . import rail_bed as RB
from . import rail_shapes as S
from . import rail_types as RT
from .rail_shapes import Shape, _box, _hex, _loft, _prism, _turned, _wire

VERSION = 2
SEATS = ("clamp", "plate", "chair")               # variants of ``seat``
PLATE_LONG = 1.0                                  # m a "plate" is made long (across the track): stretched to what it carries
BEAMS = 4                                         # timber variants
THINGS = ("machine", "lever", "post", "cabinet", "lid", "derailer", "stop_rails", "stop_frame", "stop_block", "stop_sand", "stop_shoes",
          "stop_timber")
RIM = RB.Table.RIM
STOPS = ("rails", "timber", "frame", "block", "sand", "shoes")
REACH_LEVER = math.radians(150)                   # how far a hand lever swings: it lies low on either side, under what a wagon needs (task 0904h)
HIGH_LAMP = 0.62                                  # m a lantern's middle stands above the rails' tops


def top(rail_id: str) -> float:
    """z of a long sleeper's top."""
    return -(RT.RAILS[rail_id].height + S.PLATE + 0.004)


# --------------------------------------------------------------------------------------------------------------------
# on the sleepers
# --------------------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=64)
def seat(rail_id: str, variant: int, level: str = "close") -> Shape:
    """0 "clamp": one side of a rail at y = 0, held towards + y · 1 "plate": bare steel under several rails, ``PLATE_LONG`` across ·
    2 "chair": the block that holds a check rail, whose running side is at y = 0 (the block stands towards - y … behind it)."""
    r = RT.RAILS[rail_id]
    out = Shape()
    low, z = top(rail_id), top(rail_id) + S.PLATE
    if variant == 0:
        return out.join(S._plate_side(r, "mid" if level in ("mid", "far") else level))
    if variant == 1:
        b = 0.003 if level != "mid" else 0.0
        out.add(*_box(-0.080, 0.080, -0.5 * PLATE_LONG, 0.5 * PLATE_LONG, low, z, b), "steel")
        return out
    h = r.height
    if level == "mid":
        return out.add(*_box(-0.05, 0.05, 0.075, 0.19, low, -0.35 * h), "steel")
    out.add(*_prism([(0.075, z), (0.215, z), (0.215, z + 0.012), (0.150, -0.62 * h), (0.105, -0.22 * h), (0.045, -0.22 * h), (0.050, -0.40 * h),
                     (0.075, -0.70 * h)], -0.055, 0.055), "steel")
    for x in (-0.028, 0.028):
        _hex(out, (x, 0.185, z + 0.012), 0.032, 0.022, phase=0.4)
    b = Shape()                                            # the bolt through check rail and block
    b.add(*_turned([(0.011, 0.0), (0.011, 0.050), (0.009, 0.054)], 10), "steel", True)
    _hex(b, (0, 0, 0), 0.036, 0.024, washer=0.05, phase=0.2)
    out.join(b, np.array([[1, 0, 0, 0], [0, 0, 1, 0.118], [0, -1, 0, -0.42 * h], [0, 0, 0, 1.0]]))
    return out


@lru_cache(maxsize=64)
def beam(rail_id: str, lie: str, variant: int, level: str = "close", age: str = "SLIGHT") -> Shape:
    """A turnout's long sleeper, ``rail_shapes.BEARER`` m across, its top under the plates. ``lie`` "timber" | "concrete"."""
    t = RT.TrackType("_beam", "", rail_id, "timber", 0.6, "plate")
    if lie == "timber":
        return S._timber(RT.Sleeper("timber", "", S.BEARER, 0.26, 0.16), t, "near" if level == "near" else level, variant, age)
    return S._concrete(RT.Sleeper("plain", "", S.BEARER, 0.30, 0.22), t, level, S.BEARER, 0.0, [])


# --------------------------------------------------------------------------------------------------------------------
# beside the track. The thing stands to the left; y = 0 is the track's middle line
# --------------------------------------------------------------------------------------------------------------------

def _feet(out: Shape, xs, y0, y1, low, up):
    for x in xs:
        out.add(*_box(x - 0.035, x + 0.035, y0, y1, low, up, 0.004), "steel")


def _machine(r: RT.Rail, level: str) -> Shape:
    """A point machine: a long flat steel box across the track, its lid with a rounded edge and two locks, on two irons."""
    out, low = Shape(), top(r.id)
    y0, y1, w = 1.22, 2.30, 0.27
    b = low + 0.045
    _feet(out, (-0.30, 0.30), y0 - 0.12, y1 + 0.02, low, b)
    if level == "mid":
        return out.add(*_box(-w, w, y0, y1, b, b + 0.29, 0.03), "box")
    out.add(*_box(-w + 0.012, w - 0.012, y0 + 0.012, y1 - 0.012, b, b + 0.175), "box")
    # the lid: laps over the body, its long edges round, a little higher in the middle
    z = b + 0.165
    rings = []
    for y, d in ((y0, 0.012), (y0 + 0.012, 0.0), (y1 - 0.012, 0.0), (y1, 0.012)):
        q = [(-w, 0.0), (w, 0.0), (w, 0.060), (w - 0.010, 0.085), (w - 0.035, 0.103), (w - 0.075, 0.112), (0.0, 0.120), (-w + 0.075, 0.112),
             (-w + 0.035, 0.103), (-w + 0.010, 0.085), (-w, 0.060)]
        rings.append([(-x * (1 - d / w), y, z + max(q_ - d, 0.0)) for x, q_ in q])
    out.add(*_loft(rings), "box")
    for y in (y0 + 0.24, y1 - 0.24):                       # hinges on one side, locks on the other
        out.add(*_box(-w - 0.016, -w + 0.01, y - 0.045, y + 0.045, z - 0.055, z + 0.035, 0.004), "steel")
        out.add(*_box(w - 0.01, w + 0.014, y - 0.022, y + 0.022, z - 0.045, z + 0.030, 0.004), "steel")
    out.add(*_wire([(-0.09, y1 - 0.10, z + 0.105), (-0.09, y1 - 0.10, z + 0.150), (0.09, y1 - 0.10, z + 0.150), (0.09, y1 - 0.10, z + 0.105)], 0.008, 6, 1),
            "steel", True)
    out.add(*_box(-0.10, 0.10, y0 - 0.055, y0 + 0.02, b + 0.02, b + 0.13, 0.008), "steel")        # where the rods go in
    out.add(*_box(w - 0.006, w + 0.003, 0.5 * (y0 + y1) - 0.09, 0.5 * (y0 + y1) + 0.09, b + 0.05, b + 0.12), "white")     # its number plate
    out.add(*_wire([(-0.12, y1 - 0.02, b + 0.07), (-0.12, y1 + 0.10, b + 0.08), (-0.12, y1 + 0.20, b - 0.05), (-0.12, y1 + 0.24, b - 0.30)], 0.021, 8, 2),
            "pad", True)                                   # its cable goes into the ground
    return out


LEVER_AT = 2.20                                            # m from the middle to a lever's pin: lying towards the track its grip stays 1.27 m from it


def _lever(r: RT.Rail, level: str) -> Shape:
    """The box a hand lever turns in."""
    out, low = Shape(), top(r.id)
    b = low + 0.03
    y = LEVER_AT
    _feet(out, (-0.30, 0.30), y - 0.36, y + 0.26, low, b)
    out.add(*_box(-0.36, 0.36, y - 0.13, y + 0.13, b, b + 0.02), "steel")
    if level == "mid":
        return out.add(*_box(-0.12, 0.12, y - 0.13, y + 0.13, b, b + 0.17), "steel")
    for sg in (1, -1):                                     # two cheeks with the pin's bosses
        out.add(*_loft([[(x, y + q, z) for q, z in ((-0.13, b + 0.02), (0.13, b + 0.02), (0.075, b + 0.175), (-0.075, b + 0.175))]
                        for x in sorted((sg * 0.085, sg * 0.110))]), "steel")
        c = Shape().add(*_turned([(0.042, 0.0), (0.042, 0.022), (0.030, 0.030)], 14), "steel", True)
        out.join(c, np.array([[0, 0, sg, sg * 0.108], [sg, 0, 0, y], [0, 1, 0, b + 0.125], [0, 0, 0, 1.0]]))
        for q in (-0.10, 0.10):
            _hex(out, (sg * 0.25, y + q, b + 0.02), 0.036, 0.024, phase=0.2)
    return out


def lever_pin(rail_id: str) -> np.ndarray:
    """Where a hand lever turns, about the axis along the track."""
    return np.array([0.0, LEVER_AT, top(rail_id) + 0.155])


def arm(level: str = "close") -> Shape:
    """A hand lever upright, its pin at the origin: a flat bar with a grip, and the weight on an arm of its own that falls to the
    side the lever lies on; the weight half white, half black."""
    out = Shape()
    w = 0.018
    out.add(*_loft([[(x, y, z) for x, y in ((-0.008, -k), (0.008, -k), (0.008, k), (-0.008, k))]
                    for z, k in ((-0.05, w * 1.5), (0.0, w * 1.9), (0.09, w * 1.3), (0.72, w * 0.8))]), "steel")
    out.add(*_wire([(0, 0, 0.71), (0, 0, 0.95)], 0.0165, 6 if level == "mid" else 10), "black", True)
    n = 10 if level == "mid" else 26
    # the weight: a thick round plate on the lever's own side, half white half black
    for half, mat in ((0, "white"), (1, "black")):
        a = math.pi * (np.arange(n // 2 + 1) / (n // 2) + half)
        ring = [(0.145 * math.cos(q), 0.30 + 0.145 * math.sin(q)) for q in a]
        V, F = _loft([[(x, y * k, 0.30 + (z - 0.30) * k) for y, z in ring] for x, k in
                      ((-0.055, 0.88), (-0.042, 1.0), (0.042, 1.0), (0.055, 0.88))])
        out.add(V, F, mat, False)
    return out


def _post(r: RT.Rail, level: str) -> Shape:
    """A lantern's stand: a foot on the sleeper and a short tube."""
    out, low = Shape(), top(r.id)
    y = POST_AT
    n = 8 if level == "mid" else 16
    out.add(*_box(-0.13, 0.13, y - 0.13, y + 0.13, low, low + 0.018, 0.003), "steel")
    out.add(*_turned([(0.070, 0.0), (0.045, 0.05), (0.036, 0.10), (0.036, HIGH_LAMP - 0.24 - low), (0.046, HIGH_LAMP - 0.23 - low),
                      (0.046, HIGH_LAMP - 0.19 - low)], n, (0, y, low + 0.018)), "steel", True)
    if level != "mid":
        for x in (-0.10, 0.10):
            for q in (-0.10, 0.10):
                _hex(out, (x, y + q, low + 0.018), 0.030, 0.020, phase=0.5)
    return out


POST_AT = 2.02


def lantern_head(level: str = "close") -> Shape:
    """A turnout lantern, its middle at the origin: a black box with a little roof. Towards x (what a driver sees when the blades lie
    straight) a white upright bar, towards y an arrow's bent bar: it turns a quarter with the blades."""
    out = Shape()
    a, h = 0.150, 0.155
    out.add(*_box(-a, a, -a, a, -h, h, 0.006), "black")
    out.add(*_loft([[(x * k, y * k, z) for x, y in ((-a, -a), (a, -a), (a, a), (-a, a))] for z, k in ((h, 1.08), (h + 0.012, 1.08), (h + 0.075, 0.30))]),
            "black")
    if level != "mid":
        out.add(*_turned([(0.045, h + 0.07), (0.045, h + 0.115), (0.060, h + 0.120), (0.052, h + 0.140), (0.0, h + 0.150)], 14), "black", True)
    e = a + 0.003
    for sg in (1, -1):
        # straight on: an upright white bar
        q = [(-0.045, -0.115), (0.045, -0.115), (0.045, 0.115), (-0.045, 0.115)]
        out.add([(sg * e, sg * y, z) for y, z in q], [[0, 1, 2, 3]], "lamp")
        # to the side: a bar that leans over like an arrow's shaft with its head
        k = [(-0.095, -0.105), (-0.025, -0.105), (0.040, 0.010), (0.075, -0.012), (0.095, 0.105), (-0.020, 0.062), (0.012, 0.040)]
        out.add([(-sg * y, sg * e, z) for y, z in k], [[0, 1, 2, 6], [2, 3, 4], [6, 2, 4], [5, 6, 4]], "lamp")
    return out


def _cabinet(r: RT.Rail, level: str) -> Shape:
    """A heater's or a machine's cabinet on a concrete foot: two doors, a roof that sheds water, slots to let air in. Its doors look
    to the track (to - y)."""
    out, low = Shape(), top(r.id) - 0.30
    out.add(*_box(-0.48, 0.48, -0.24, 0.24, low - 0.25, low + 0.10, 0.012), "concrete")
    z0, z1 = low + 0.10, low + 1.30
    out.add(*_box(-0.45, 0.45, -0.21, 0.21, z0, z1), "box")
    out.add(*_prism([(-0.25, z1), (0.25, z1), (0.25, z1 + 0.035), (0.0, z1 + 0.065), (-0.25, z1 + 0.035)], -0.49, 0.49), "box")
    if level == "mid":
        return out
    for sg in (1, -1):
        x0, x1 = sorted((sg * 0.012, sg * 0.425))
        out.add(*_box(x0, x1, -0.222, -0.20, z0 + 0.03, z1 - 0.03, 0.003), "box")
        for k in range(5):
            z = z0 + 0.12 + 0.028 * k
            out.add(*_box(x0 + 0.08, x1 - 0.08, -0.229, -0.221, z, z + 0.012), "steel")
    out.add(*_box(0.025, 0.055, -0.250, -0.220, 0.5 * (z0 + z1) - 0.07, 0.5 * (z0 + z1) + 0.05, 0.004), "steel")
    out.add([(-0.27, -0.2235, z1 - 0.32), (-0.17, -0.2235, z1 - 0.32), (-0.22, -0.2235, z1 - 0.235)], [[0, 1, 2]], "yellow")     # mind the current
    return out


def _lid(r: RT.Rail, level: str) -> Shape:
    """A tram turnout's machine is under the street: an iron lid beside the rails, level with the paving."""
    out = Shape()
    z = -0.0035
    out.add(*_box(-0.46, 0.46, -0.31, 0.31, z - 0.08, z + 0.0005), "black")
    if level == "mid":
        return out
    for i in range(-7, 8):                                 # ribs, so nobody slips
        for j in range(-4, 5):
            if (i + j) % 2 == 0:
                out.add(*_box(0.058 * i - 0.022, 0.058 * i + 0.022, 0.064 * j - 0.008, 0.064 * j + 0.008, z, z + 0.004), "black")
    return out


def _derailer(r: RT.Rail, level: str) -> Shape:
    """The bed a derailer's shoe turns on, inside the left rail."""
    out, low = Shape(), top(r.id)
    a = 0.5 * (1.435 + r.head)
    y0 = a - 0.5 * r.foot
    out.add(*_box(-0.30, 0.30, y0 - 0.30, y0 - 0.005, low, low + 0.022, 0.003), "steel")
    for x in (-0.20, 0.20):
        out.add(*_box(x - 0.025, x + 0.025, y0 - 0.155, y0 - 0.085, low + 0.02, -0.018, 0.004), "steel")
        if level != "mid":
            _hex(out, (x * 1.32, y0 - 0.25, low + 0.022), 0.036, 0.024, phase=0.3)
    return out


def shoe_pin(rail_id: str, gauge: float = 1.435) -> np.ndarray:
    """Where a derailer's shoe turns, about the axis along the track (on the left rail)."""
    r = RT.RAILS[rail_id]
    return np.array([0.0, 0.5 * (gauge + r.head) - 0.5 * r.foot - 0.12, -0.030])


def shoe(rail_id: str, gauge: float = 1.435) -> Shape:
    """A derailer's shoe lying on the rail, its pin at the origin: a ramp that lifts the flange and a rib that leads it outwards."""
    r = RT.RAILS[rail_id]
    out = Shape()
    in_ = 0.5 * gauge - shoe_pin(rail_id, gauge)[1]                 # the running edge, from the pin
    z = 0.030
    e = in_ + r.head + 0.030
    # the wedge: thin at its beginning, 60 mm high at the end
    out.add(*_loft([[(x, y, q) for y, q in ((in_ - 0.045, z), (e, z), (e, z + h), (in_ - 0.045, z + h))] for x, h in ((-0.27, 0.006), (-0.10, 0.045), (0.24, 0.055))]),
            "yellow")
    # the rib runs from inside over to the outside
    out.add(*_loft([[(x, y + d, q) for d, q in ((-0.013, z + 0.01), (0.013, z + 0.01), (0.013, z + h), (-0.013, z + h))]
                    for x, y, h in ((-0.20, in_ - 0.030, 0.03), (-0.05, in_ - 0.002, 0.10), (0.24, e - 0.02, 0.11))]), "yellow")
    for x in (-0.20, 0.20):                                # two arms to the pin
        out.add(*_prism([(-0.030, -0.016), (0.030, -0.022), (in_ - 0.03, z), (in_ - 0.03, z + 0.022), (0.0, 0.030), (-0.030, 0.016)], x - 0.018, x + 0.018), "yellow")
    out.add(*_wire([(-0.26, 0, 0), (0.26, 0, 0)], 0.016, 12), "steel", True)
    return out


# --------------------------------------------------------------------------------------------------------------------
# a track's end. The train comes from - x; the thing begins at x = 0 and stands behind it
# --------------------------------------------------------------------------------------------------------------------

BUFFER_HIGH, BUFFER_APART = 1.05, 1.75


def _bar(out: Shape, a, b, w, h, mat, up=(0, 0, 1.0)):
    """A bar of ``w`` x ``h`` from ``a`` to ``b``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(up, d)
    s /= np.linalg.norm(s)
    u = np.cross(d, s)
    V, F = _loft([[c + s * i * 0.5 * w + u * j * 0.5 * h for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c in (a, b)])
    return out.add(V, F, mat)


def _rail_bar(out: Shape, rail_id: str, a, b, level: str, mat="steel"):
    """An old rail from ``a`` to ``b`` (its running surface's middle), its head up or outwards."""
    from . import rail_profiles as P
    o = P.outline(rail_id if RT.RAILS[rail_id].groove <= 0 else "49E1", "far" if level != "close" else "near").p
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross((0, 0, 1.0), d) if abs(d[2]) < 0.95 else np.array([0, 1.0, 0])
    s /= np.linalg.norm(s)
    u = np.cross(d, s)
    out.add(*_loft([[c + s * x + u * z for x, z in o] for c in (a, b)]), mat)


def _buffers(out: Shape, x, level: str):
    for sg in (1, -1):
        b = Shape()
        b.add(*_turned([(0.095, 0.0), (0.095, 0.03), (0.070, 0.035), (0.070, 0.20), (0.045, 0.20), (0.045, 0.33), (0.17, 0.335), (0.225, 0.345),
                        (0.225, 0.360), (0.15, 0.372), (0.0, 0.378)], 12 if level == "mid" else 28), "black", True)
        out.join(b, np.array([[0, 0, -1, x], [0, 1, 0, sg * 0.5 * BUFFER_APART], [1, 0, 0, BUFFER_HIGH], [0, 0, 0, 1.0]]))


def _beam_across(out: Shape, x, level: str, wide=0.26, high=0.30, mats=("red", "white")):
    """The beam at buffer height, painted in blocks."""
    n = 7 if len(mats) > 1 else 1
    e = 1.24
    ys = np.linspace(-e, e, n + 1)
    for i in range(n):
        out.add(*_box(x, x + wide, ys[i], ys[i + 1], BUFFER_HIGH - 0.5 * high, BUFFER_HIGH + 0.5 * high), mats[i % len(mats)])


def _stop_rails(r: RT.Rail, level: str) -> Shape:
    """Bent from old rails: two uprights, two that lean against them from behind, a painted timber beam across, two buffers."""
    out = Shape()
    a = 0.5 * (1.435 + r.head)
    for sg in (1, -1):
        y = sg * (a - 0.085)
        _rail_bar(out, r.id, (0.62, y, -r.height - 0.35), (0.62, y, 1.34), level)
        _rail_bar(out, r.id, (0.76, y, 1.22), (2.75, y, -r.height - 0.25), level)
        _bar(out, (0.60, y - sg * 0.0, 0.10), (2.30, y, 0.10), 0.02, 0.11, "steel")
        for z in (0.10, 1.12):
            if level != "mid":
                b = Shape()
                _hex(b, (0, 0, 0), 0.041, 0.026, washer=0.06, phase=0.3)
                out.join(b, np.array([[1, 0, 0, 0.68], [0, 0, sg, y + sg * 0.05], [0, 1, 0, z], [0, 0, 0, 1.0]]))
    _beam_across(out, 0.30, level)
    _buffers(out, 0.30, level)
    return out


def _stop_timber(r: RT.Rail, level: str) -> Shape:
    """Old yards: sleepers stood up in the ground, a heavy timber across, no buffers."""
    out = Shape()
    for sg in (1, -1):
        out.add(*_box(0.36, 0.62, sg * 0.75 - 0.13, sg * 0.75 + 0.13, -1.0, 1.36, 0.012), "timber")
        _bar(out, (0.66, sg * 0.75, 1.05), (2.2, sg * 0.75, -0.45), 0.24, 0.15, "timber")
    out.add(*_box(0.18, 0.36, -1.30, 1.30, BUFFER_HIGH - 0.15, BUFFER_HIGH + 0.15, 0.012), "timber")
    out.add(*_box(0.18, 0.36, -1.30, 1.30, 0.42, 0.68, 0.012), "timber")
    if level != "mid":
        for sg in (1, -1):
            for z in (BUFFER_HIGH, 0.55):
                b = Shape()
                _hex(b, (0, 0, 0), 0.046, 0.028, washer=0.09, phase=0.3)
                out.join(b, np.array([[0, 0, -1, 0.18], [0, 1, 0, sg * 0.75], [1, 0, 0, z], [0, 0, 0, 1.0]]))
    return out


def _stop_frame(r: RT.Rail, level: str) -> Shape:
    """A sliding stop: a welded steel frame clamped on the rails, pushed along by the train and braked by its clamps."""
    out = Shape()
    a = 0.5 * (1.435 + r.head)
    for sg in (1, -1):
        y = sg * a
        out.add(*_box(0.35, 3.55, y - 0.055, y + 0.055, 0.004, 0.115, 0.004), "yellow")
        _bar(out, (0.55, y, 0.10), (0.55, y, 1.24), 0.11, 0.16, "yellow", up=(1.0, 0, 0))
        _bar(out, (0.62, y, 1.14), (3.20, y, 0.12), 0.10, 0.12, "yellow")
        _bar(out, (1.75, y, 0.10), (1.75, y, 0.68), 0.08, 0.08, "yellow", up=(1.0, 0, 0))
        for x in (0.75, 1.35, 2.15, 2.75, 3.30):          # the clamps that brake
            if level == "mid":
                break
            for k in (1, -1):
                out.add(*_box(x - 0.09, x + 0.09, *sorted((y + k * 0.045, y + k * 0.085)), -0.062, 0.030, 0.004), "steel")
                b = Shape()
                _hex(b, (0, 0, 0), 0.036, 0.024, phase=0.2)
                out.join(b, np.array([[1, 0, 0, x], [0, 0, k, y + k * 0.085], [0, 1, 0, 0.008], [0, 0, 0, 1.0]]))
    for x in (1.75, 3.40):
        out.add(*_box(x - 0.05, x + 0.05, -a, a, 0.02, 0.11), "yellow")
    _bar(out, (1.75, a - 0.02, 0.60), (0.62, -a + 0.02, 0.60), 0.05, 0.05, "yellow")
    _beam_across(out, 0.22, level, 0.20, 0.30)
    _buffers(out, 0.22, level)
    return out


def _stop_block(r: RT.Rail, level: str) -> Shape:
    """A block of concrete with two rubber heads and a red and white board."""
    out = Shape()
    out.add(*_loft([[(x, y, z) for x, y in ((0.30 + d, -1.25 + d), (1.35 - d, -1.25 + d), (1.35 - d, 1.25 - d), (0.30 + d, 1.25 - d))]
                    for z, d in ((-0.55, 0.0), (1.27, 0.0), (1.30, 0.03))]), "concrete")
    for sg in (1, -1):
        y = sg * 0.5 * BUFFER_APART
        out.add(*_box(0.16, 0.302, y - 0.19, y + 0.19, BUFFER_HIGH - 0.19, BUFFER_HIGH + 0.19, 0.0), "pad")
    for i in range(6):
        y = -0.60 + 0.20 * i
        out.add(*_box(0.285, 0.302, y, y + 0.20, BUFFER_HIGH - 0.44, BUFFER_HIGH - 0.24), ("red", "white")[i % 2])
    return out


def _stop_sand(r: RT.Rail, level: str) -> Shape:
    """A heap of sand held by sleepers on end: old sidings and quays."""
    out = Shape()
    round_, up = (16, 5) if level == "mid" else (64, 20)
    rng = np.random.default_rng(47)
    q = np.linspace(0.0, 2.0 * math.pi, round_, endpoint=False)
    foot = 1.0 + sum(0.035 / k * np.sin(k * q + 6 * rng.random()) for k in (2, 3, 5, 8, 11))       # no two heaps, no circle
    u = np.linspace(0.0, 1.0, up + 1)[1:, None]            # from the top to the foot, which goes into the stones
    cx, cy = np.cos(q), np.sin(q)
    X = 1.85 + u * foot * np.sign(cx) * np.abs(cx) ** 0.85 * np.where(cx < 0, 1.62, 1.95)
    Y = u * foot * np.sign(cy) * np.abs(cy) ** 0.85 * 1.75
    X = np.maximum(X, 0.30)                                # the sleepers hold it in front
    Z = 1.16 * (1.0 - (u ** 1.6 + 0.02) ** 0.72) + 0.03 * u * (1 - u) * 4 * sum(np.sin(k * q + 6 * rng.random() + 3 * u) for k in (3, 7, 12))
    Z = np.where(u > 0.999, -0.42, Z) - r.height - 0.05
    V = np.concatenate([[[1.85, 0.0, 1.13 - r.height - 0.05]], np.stack([X, Y, Z], -1).reshape(-1, 3)])
    k = np.arange(round_)
    n = (k + 1) % round_
    ring = (np.arange(up - 1)[:, None] * round_ + 1)
    out.add(V, [[0, 1 + a, 1 + b] for a, b in zip(k.tolist(), n.tolist())] +
            np.stack([ring + k, ring + round_ + k, ring + round_ + n, ring + n], -1).reshape(-1, 4).tolist(), "sand", True)
    for k in range(3):                                     # sleepers lie in front of it
        out.add(*_box(0.10, 0.34, -1.30, 1.30, -r.height + 0.155 * k - 0.05, -r.height + 0.155 * k + 0.10, 0.01), "timber")
    for sg in (1, -1):
        out.add(*_box(-0.02, 0.10, sg * 1.05 - 0.07, sg * 1.05 + 0.07, -0.9, 0.42, 0.01), "timber")
    return out


def _stop_shoes(r: RT.Rail, level: str) -> Shape:
    """Two steel wheel stops clamped on the rails: sheds and washing places."""
    out = Shape()
    a = 0.5 * (1.435 + r.head)
    for sg in (1, -1):
        y = sg * a
        side = [(0.60, 0.003), (0.60, 0.06), (0.24, 0.45), (0.03, 0.45), (0.045, 0.30), (0.09, 0.17), (0.17, 0.07), (0.26, 0.003)]
        V, F = _loft([[(x, y + d, z) for x, z in side[::-1]] for d in (-0.045, 0.045)])
        out.add(V, F, "yellow")
        for k in (1, -1):
            out.add(*_box(0.30, 0.58, *sorted((y + k * 0.040, y + k * 0.075)), -0.065, 0.045, 0.004), "steel")
            if level != "mid":
                for x in (0.36, 0.52):
                    b = Shape()
                    _hex(b, (0, 0, 0), 0.036, 0.024, phase=0.2)
                    out.join(b, np.array([[1, 0, 0, x], [0, 0, k, y + k * 0.075], [0, 1, 0, -0.01], [0, 0, 0, 1.0]]))
    return out


_THINGS = {"machine": _machine, "lever": _lever, "post": _post, "cabinet": _cabinet, "lid": _lid, "derailer": _derailer,
           **{f"stop_{k}": globals()[f"_stop_{k}"] for k in STOPS}}


@lru_cache(maxsize=256)
def thing(which: str, rail_id: str, level: str = "close") -> Shape:
    return _THINGS[which](RT.need(RT.RAILS, rail_id, "rail"), "mid" if level in ("mid", "far") else "close")


# --------------------------------------------------------------------------------------------------------------------
# turntable and traverser. The frame's origin is the bridge's middle, x along its track
# --------------------------------------------------------------------------------------------------------------------

def _railing(out: Shape, x0, x1, y, z, level: str):
    n = max(2, int(round((x1 - x0) / 1.6)) + 1)
    sides = 5 if level == "mid" else 10
    for x in np.linspace(x0, x1, n):
        out.add(*_wire([(x, y, z), (x, y, z + 1.05)], 0.021, sides), "yellow", True)
    for h in (0.55, 1.05):
        out.add(*_wire([(x0, y, z + h), (x1, y, z + h)], 0.021, sides), "yellow", True)


def _planks(out: Shape, x0, x1, y0, y1, z, level: str, seed=3):
    """Boards across, each a little higher or lower than the next."""
    n = 1 if level == "mid" else max(1, int(round((x1 - x0) / 0.20)))
    xs = np.linspace(x0, x1, n + 1)
    rng = np.random.default_rng(seed)
    for a, b in zip(xs, xs[1:]):
        d = 0.003 * rng.random()
        out.add(*_box(a + 0.004, b - 0.004, y0, y1, z - 0.05, z - d, 0.004), "timber")


def bridge(kind: str, rail_id: str, long: float, gauge: float = 1.435, level: str = "close") -> Shape:
    """What carries the train, without its rails. ``kind`` "table" (two deep girders, a cabin, end rollers on the ring rail) or
    "traverser" (a low platform on wheels across its own rails)."""
    r = RT.RAILS[rail_id]
    out = Shape()
    a = 0.5 * (gauge + r.head)
    e = 0.5 * long
    z = -r.height - 0.02
    fine = level != "mid"
    for x in np.arange(-e + 0.35, e - 0.1, 0.65):          # timbers under the rails
        out.add(*_box(x - 0.12, x + 0.12, -1.25, 1.25, z - 0.20, z, 0.008), "timber")
    if fine:
        for x in np.arange(-e + 0.35, e - 0.1, 0.65):
            for y in (a, -a):
                out.add(*_box(x - 0.075, x + 0.075, y - 0.17, y + 0.17, z, z + 0.018, 0.003), "steel")
                for k in (1, -1):
                    out.add(*_box(x - 0.03, x + 0.03, *sorted((y + k * (0.5 * r.foot - 0.015), y + k * (0.5 * r.foot + 0.045))), z + 0.018, z + 0.065, 0.004),
                            "steel")
    w = 2.05 if kind == "table" else 2.35
    for sg in (1, -1):                                     # boards to walk on, and a railing
        _planks(out, -e + 0.05, e - 0.05, *sorted((sg * (a + 0.16), sg * w)), -0.015, level, 5 + sg)
        if kind == "table":
            _railing(out, -e + 0.12, e - 0.12, sg * (w - 0.05), -0.015, level)
    _planks(out, -e + 0.05, e - 0.05, -a + 0.16, a - 0.16, -0.015, level, 9)
    if kind == "table":
        deep = 0.85
        for sg in (1, -1):                                 # the girders: deepest in the middle
            y = sg * 0.80
            q = [(-e, z - 0.20), (e, z - 0.20), (e, z - 0.20 - 0.35), (0.35 * long, z - 0.20 - deep), (-0.35 * long, z - 0.20 - deep), (-e, z - 0.20 - 0.35)]
            V, F = _loft([[(x, y + d, h) for x, h in q] for d in (-0.008, 0.008)])
            out.add(V, F, "box")
            for (x0, h0), (x1, h1) in zip(q, q[1:] + q[:1]):
                if abs(x1 - x0) > 0.1:
                    _bar(out, (x0, y, h0), (x1, y, h1), 0.26, 0.022, "box")
            for x in np.linspace(-e + 0.4, e - 0.4, max(3, int(long / 1.4))):
                h = np.interp(abs(x), [0.35 * long, e], [z - 0.20 - deep, z - 0.55])
                out.add(*_box(x - 0.006, x + 0.006, *sorted((y - 0.12, y + 0.12)), h + 0.01, z - 0.21), "box")
        for x in np.linspace(-0.4 * long, 0.4 * long, 7):
            _bar(out, (x, -0.8, z - 0.30), (x, 0.8, z - 0.30), 0.10, 0.16, "box")
        out.add(*_turned([(0.75, 0.0), (0.75, 0.10), (0.42, 0.14), (0.42, 0.50)], 14 if not fine else 40, (0, 0, z - 0.2 - deep - 0.30)), "box", True)
        for sx in (1, -1):                                 # the end rollers
            for sg in (1, -1):
                b = Shape().add(*_turned([(0.0, 0.0), (0.22, 0.0), (0.25, 0.012), (0.25, 0.09), (0.0, 0.09)], 12 if not fine else 32), "steel", True)
                out.join(b, np.array([[0, 0, 1, sx * (e - 0.45) - 0.045], [1, 0, 0, sg * 0.80], [0, 1, 0, z - 0.55 - 0.18], [0, 0, 0, 1.0]]))
                _bar(out, (sx * (e - 0.45), sg * 0.80 - 0.18, z - 0.62), (sx * (e - 0.45), sg * 0.80 + 0.18, z - 0.62), 0.26, 0.20, "box")
        _cabin(out, (0.38 * long, w + 0.62), level)
    else:
        for y in (-1.55, 1.55, 0.0):
            _bar(out, (-e, y, z - 0.33), (e, y, z - 0.33), 0.16, 0.24, "box")
        for x in np.linspace(-e, e, 5):
            _bar(out, (x, -w, z - 0.33), (x, w, z - 0.33), 0.12, 0.20, "box")
        for sg in (1, -1):
            _railing(out, -e + 0.12, e - 0.12, sg * (w - 0.05), -0.015, level) if sg > 0 else None
            n = max(2, int(round(long / 6.0)) + 1)
            for x in np.linspace(-e + 1.0, e - 1.0, n):
                b = Shape().add(*_turned([(0.0, 0.0), (0.18, 0.0), (0.20, 0.01), (0.20, 0.10), (0.0, 0.10)], 12 if not fine else 28), "steel", True)
                out.join(b, np.array([[0, 0, 1, x - 0.05], [1, 0, 0, sg * 1.9], [0, 1, 0, z - 0.45], [0, 0, 0, 1.0]]))
        _cabin(out, (0.38 * long, w + 0.55), level)
    return out


def _cabin(out: Shape, at, level: str):
    """The driver's cabin on a little floor beside the bridge, windows all round."""
    x, y = at
    a, b = 0.85, 0.60
    out.add(*_box(x - a, x + a, y - b - 0.05, y + b, -0.14, -0.02), "box")
    out.add(*_box(x - a, x + a, y - b, y + b, -0.02, 0.95), "box")
    out.add(*_box(x - a + 0.02, x + a - 0.02, y - b + 0.02, y + b - 0.02, 0.95, 1.95), "glass")
    for sx in (1, -1):
        for sy in (1, -1):
            out.add(*_box(*sorted((x + sx * a, x + sx * (a - 0.06))), *sorted((y + sy * b, y + sy * (b - 0.06))), 0.95, 1.95), "box")
    out.add(*_box(x - a - 0.08, x + a + 0.08, y - b - 0.08, y + b + 0.08, 1.95, 2.05, 0.02), "box")


def pit(kind: str, long: float, travel: float = 0.0, level: str = "close") -> Shape:
    """The hole a bridge lies in: a round one with its wall, floor and ring rail; a traverser's is a shallow trough ``travel`` m
    wide (y from 0 to ``travel``) with the rails it runs on. z = 0: the rails' tops."""
    out = Shape()
    if kind == "table":
        n = 32 if level == "mid" else 96
        r0, deep = 0.5 * long + RB.Table.WALL, -RB.Table.DEEP[kind]
        ring = 0.5 * long - 0.45
        rail = [(ring + 0.036, -0.99), (ring + 0.036, -0.955), (ring - 0.036, -0.955), (ring - 0.036, -0.99)]
        a = 2 * math.pi * np.arange(n) / n

        def band(profile, mat, smooth=True):
            R = np.array([[(p * math.cos(t), p * math.sin(t), z) for p, z in profile] for t in a])
            k = len(profile)
            i, j = np.meshgrid(np.arange(n), np.arange(k - 1), indexing="ij")
            q = ((i * k + j).ravel(), (((i + 1) % n) * k + j).ravel(), (((i + 1) % n) * k + j + 1).ravel(), (i * k + j + 1).ravel())
            out.add(R.reshape(-1, 3), np.stack(q, 1), mat, smooth)
        band([(r0 + RIM, deep), (r0 + RIM, -0.045)], "concrete")                              # the coping round it
        band([(r0 + RIM, -0.045), (r0, -0.045)], "concrete")
        band([(r0, -0.045), (r0, -1.05)], "concrete")
        band([(r0, -1.05), (ring - 0.35, -1.05)], "concrete")
        band([(ring - 0.35, -1.05), (ring - 0.35, deep + 0.14)], "concrete")
        band([(ring - 0.35, deep + 0.14), (1.4, deep), (1.4, deep + 0.10), (0.0, deep + 0.10)], "concrete", False)
        band([(ring + 0.07, -1.05), (ring + 0.07, -1.035), (ring + 0.012, -1.02), (ring + 0.012, -0.99), rail[0], rail[1]], "steel")
        band([rail[1], rail[2]], "steel")
        band([rail[2], rail[3], (ring - 0.012, -0.99), (ring - 0.012, -1.02), (ring - 0.07, -1.035), (ring - 0.07, -1.05)], "steel")
        return out
    e, w0, w1 = 0.5 * long + RB.Table.WALL, -RB.Table.BESIDE, travel + RB.Table.BESIDE
    deep = -RB.Table.DEEP[kind]
    out.add([(-e, w0, deep), (e, w0, deep), (e, w1, deep), (-e, w1, deep)], [[0, 1, 2, 3]], "concrete")
    for (x0, y0), (x1, y1) in (((-e, w0), (-e, w1)), ((e, w1), (e, w0)), ((-e, w1), (e, w1)), ((e, w0), (-e, w0))):
        d = np.array([y1 - y0, -(x1 - x0)]) / math.hypot(x1 - x0, y1 - y0) * -RIM
        out.add([(x0, y0, deep), (x1, y1, deep), (x1, y1, -0.045), (x0, y0, -0.045)], [[0, 1, 2, 3]], "concrete")
        s_ = np.array([x1 - x0, y1 - y0]) / math.hypot(x1 - x0, y1 - y0) * RIM           # round the corners too
        a0, a1 = np.array([x0, y0]) + d - s_, np.array([x1, y1]) + d + s_
        out.add([(x0, y0, -0.045), (x1, y1, -0.045), (*a1, -0.045), (*a0, -0.045)], [[0, 1, 2, 3]], "concrete")
        out.add([(*a0, -0.045), (*a1, -0.045), (*a1, deep), (*a0, deep)], [[0, 1, 2, 3]], "concrete")
    n = max(2, int(round(long / 6.0)) + 1)
    for x in np.linspace(-0.5 * long + 1.0, 0.5 * long - 1.0, n):
        out.add(*_box(x - 0.036, x + 0.036, w0 + 0.05, w1 - 0.05, deep, deep + 0.035, 0.004), "steel")
        out.add(*_box(x - 0.09, x + 0.09, w0 + 0.05, w1 - 0.05, deep, deep + 0.006), "steel")
    return out
