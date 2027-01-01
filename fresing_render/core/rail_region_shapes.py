"""The parts of turnouts as each part of the world has them (task 0904h): the shapes for the words of ``rail_regions.REGIONS``. No Blender.

``thing`` / ``seat`` / ``beam`` = ``rail_points_shapes``' with a region; ``hand(rail, region, level)`` = what somebody pulls: its moving part, where
it turns and how far; ``sign(region, level)`` = what shows how the blades lie. Frame and places are that module's: x along the track, y to
the left from the track's middle, z up from the rails' tops. No maker's shape is copied: each is the kind as one sees it from the path
beside the track; its main sizes: ``tasks/0904/REF-track.md`` part 8, the rest is an estimate.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from . import rail_points_shapes as X
from . import rail_regions as RG
from . import rail_shapes as S
from . import rail_types as RT
from .rail_shapes import Shape, _box, _hex, _turned, _wire

VERSION = 1
STAND_AT = 2.05                                   # m from the middle to a switch stand's post: its target is as high as a wagon's floor
STAND_TOP = 1.62                                  # m above the sleepers to the target's middle


def _loft(rings):
    """``rail_shapes._loft`` with its faces looking outwards, whichever way round the rings were written."""
    V, F = S._loft(rings)
    c = V - V.mean(0)
    vol = sum(float(c[f[0]] @ np.cross(c[f[i]], c[f[i + 1]])) for f in F for i in range(1, len(f) - 1))
    return V, F if vol > 0 else [f[::-1] for f in F]


def _prism(points, x0, x1):
    return _loft([[(x, y, z) for y, z in points] for x in (x0, x1)])


def far(r: RG.Region, drive: str) -> float:
    """m from the middle the sleepers under a machine or a lever reach."""
    if drive == "machine":
        return {"casting": 3.12, "hollow": 0.0, "round": 2.25, "case": 2.30}.get(r.machine, 2.42)
    return 2.62


def bar_to(r: RG.Region, drive: str) -> float:
    """m from the middle the rod from the blades goes."""
    return 1.36 if drive != "hand" else (STAND_AT if r.lever == "stand" else X.LEVER_AT) - 0.10


# --------------------------------------------------------------------------------------------------------------------
# on the sleepers
# --------------------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=256)
def beam(r: RG.Region, type_id: str, variant: int, level: str = "close", age: str = "SLIGHT") -> Shape:
    """A turnout's long sleeper in a track of this kind; ``variant`` ``rail_points_shapes.BEAMS`` = the concrete one."""
    t = RT.TYPES[type_id]
    if r.id == "NL":
        return X.beam(t.rail, "timber" if variant < X.BEAMS else "concrete", variant, level, age)
    q = RT.TrackType("_beam", "", t.rail, "timber", 0.6, "plate")
    if variant >= X.BEAMS:
        w, h = r.cast
        return S._concrete(RT.Sleeper("plain", "", S.BEARER, w, h), q, level, S.BEARER, 0.0, [])
    w, h, what = RG.wood(r, t)
    if what == "synthetic":                                # cast to size: straight, its edges broken, no cracks
        z = X.top(t.rail)
        return Shape().add(*_box(-0.5 * w, 0.5 * w, -0.5 * S.BEARER, 0.5 * S.BEARER, z - h, z, 0.006 if level != "mid" else 0.0), "synthetic")
    return S._timber(RT.Sleeper({"oak": "timber"}.get(what, what), "", S.BEARER, w, h), q, "near" if level == "near" else level, variant, age)


@lru_cache(maxsize=256)
def seat(r: RG.Region, type_id: str, variant: int, level: str = "close") -> Shape:
    """``rail_points_shapes.seat`` with the rail held as there: a plate on the sleeper, on it what the plain track beside has too."""
    t = RT.TYPES[type_id]
    how = RG.hold(r, t)
    if variant != 0 or how == "clamp":
        return X.seat(t.rail, variant, level)
    rail = RT.RAILS[t.rail]
    lv = "mid" if level in ("mid", "far") else level
    if how == "spike":
        return S._spike_side(rail, lv)
    out, low = Shape(), X.top(t.rail)
    z = -rail.height - S.PAD                               # where the clip expects the sleeper: here a plate, screwed down
    end = 0.5 * rail.foot + 0.135
    out.add(*_box(-0.085, 0.085, 0.0, end, low, z + 0.001, 0.003 if lv != "mid" else 0.0), "steel")
    out.join(S.FASTENINGS["e_clip" if how == "clip" else "blade_clip"](rail, lv))
    if lv != "mid":
        out.add(*_box(-0.082, 0.082, 0.0, 0.5 * rail.foot - 0.002, z, -rail.height + 0.0005), "pad")
        for x in (-0.052, 0.052):
            _hex(out, (x, end - 0.028, z + 0.001), 0.034, 0.024, washer=0.046, phase=0.2 + 9.0 * x)
    return out


# --------------------------------------------------------------------------------------------------------------------
# machines
# --------------------------------------------------------------------------------------------------------------------

def _cable(out, y, z):
    out.add(*_wire([(-0.12, y - 0.02, z), (-0.12, y + 0.10, z + 0.01), (-0.12, y + 0.20, z - 0.12), (-0.12, y + 0.24, z - 0.37)], 0.021, 8, 2), "pad", True)


def _slim(r: RT.Rail, level: str) -> Shape:
    """Longer than wide, a flat lid in two parts screwed down, standing on two angles: 1.03 x 0.42 x 0.29 m."""
    out, low = Shape(), X.top(r.id)
    y0, y1, w, b = 1.24, 2.27, 0.21, low + 0.02
    X._feet(out, (-0.27, 0.27), y0 - 0.10, y1 + 0.02, low, b)
    if level == "mid":
        return out.add(*_box(-w, w, y0, y1, b, b + 0.29, 0.02), "box")
    out.add(*_box(-w + 0.015, w - 0.015, y0, y1, b, b + 0.235, 0.012), "box")
    c = y0 + 0.40
    for a, e in ((y0 - 0.008, c - 0.003), (c + 0.003, y1 + 0.008)):                   # the lids lap over
        out.add(*_box(-w, w, a, e, b + 0.215, b + 0.29, 0.016), "box")
        for x in (-w + 0.045, w - 0.045):
            for y in (a + 0.05, e - 0.05):
                _hex(out, (x, y, b + 0.289), 0.026, 0.013, washer=0.034, phase=0.3)
    for sg in (1, -1):                                     # its flanges on the angles
        for y in (y0 + 0.16, y1 - 0.16):
            out.add(*_box(*sorted((sg * (w - 0.02), sg * 0.30)), y - 0.045, y + 0.045, b, b + 0.020, 0.003), "box")
            _hex(out, (sg * 0.262, y, b + 0.020), 0.036, 0.024, phase=0.2)
    out.add(*_turned([(0.032, 0.0), (0.032, 0.012), (0.0, 0.014)], 14, (0.0, y1 - 0.18, b + 0.289)), "black", True)        # the crank's hole, closed
    out.add(*_box(-0.13, 0.13, y0 - 0.045, y0 + 0.01, b + 0.02, b + 0.14, 0.010), "steel")
    _cable(out, y1, b + 0.09)
    return out


def _round(r: RT.Rail, level: str) -> Shape:
    """Shorter and wider, its cover one rounded hood with a handle at each end."""
    out, low = Shape(), X.top(r.id)
    y0, y1, w, b, h = 1.26, 2.06, 0.29, low + 0.03, 0.30
    X._feet(out, (-0.30, 0.30), y0 - 0.12, y1 + 0.08, low, b)
    n = 4 if level == "mid" else 9
    prof = [(-w, 0.10), *[(-w * math.cos(a) * (0.82 + 0.18 * abs(math.cos(a))), 0.10 + (h - 0.10) * math.sin(a) ** 0.62) for a in np.linspace(0.12, math.pi - 0.12, n)], (w, 0.10)]
    out.add(*_box(-w - 0.012, w + 0.012, y0 - 0.012, y1 + 0.012, b, b + 0.10, 0.006 if level != "mid" else 0.0), "box")
    rings = [[(-x * k, y, b + 0.10 + (z - 0.10) * q) for x, z in prof] for y, k, q in
             ((y0, 0.90, 0.72), (y0 + 0.035, 0.98, 0.95), (y0 + 0.09, 1.0, 1.0), (y1 - 0.09, 1.0, 1.0), (y1 - 0.035, 0.98, 0.95), (y1, 0.90, 0.72))]
    out.add(*_loft(rings), "box", level != "mid")
    if level == "mid":
        return out
    for y, sg in ((y0, -1), (y1, 1)):
        out.add(*_wire([(-0.09, y, b + 0.17), (-0.09, y + sg * 0.045, b + 0.18), (0.09, y + sg * 0.045, b + 0.18), (0.09, y, b + 0.17)], 0.008, 6, 1), "steel", True)
    for x in (-w - 0.030, w + 0.004):                      # clasps
        out.add(*_box(x, x + 0.026, 0.5 * (y0 + y1) - 0.03, 0.5 * (y0 + y1) + 0.03, b + 0.05, b + 0.15, 0.004), "steel")
    out.add(*_box(-0.12, 0.12, y0 - 0.055, y0, b + 0.01, b + 0.085, 0.008), "steel")
    _cable(out, y1, b + 0.05)
    return out


HOLLOW = 0.125                                            # m half its width: it lies between two sleepers


def _hollow(r: RT.Rail, level: str) -> Shape:
    """The machine lies in a hollow steel sleeper: a trough under both rails with screwed covers, the rods inside. Only a flat box stands out at
    its end, where the hoses or cables go in."""
    out, w = Shape(), HOLLOW
    z = -(r.height + 0.009)                                # its covers close over the rods
    y0, y1 = -1.30, 1.50
    out.add(*_box(-w, w, y0, y1, z - 0.27, z - 0.008, 0.006 if level != "mid" else 0.0), "steel")
    edge = 0.5 * (1.435 + r.head)
    runs = ((y0 + 0.01, -edge - 0.13), (-edge + 0.24, edge - 0.24), (edge + 0.13, y1 - 0.01))
    for a, b in runs:
        out.add(*_box(-w - 0.004, w + 0.004, a, b, z - 0.010, z, 0.002 if level != "mid" else 0.0), "box")
    x0, h = y1 - 0.02, 0.17
    out.add(*_box(-0.15, 0.15, x0, x0 + 0.36, z - 0.10, z + h, 0.016 if level != "mid" else 0.0), "box")
    if level == "mid":
        return out
    for a, b in runs:
        n = max(2, int((b - a) / 0.24) + 1)
        for y in np.linspace(a + 0.05, b - 0.05, n):
            for x in (-w + 0.022, w - 0.022):
                _hex(out, (x, float(y), z), 0.019, 0.010, washer=0.024, phase=0.4)
    out.add(*_box(-0.156, 0.156, x0 - 0.006, x0 + 0.366, z + h - 0.035, z + h + 0.004, 0.010), "box")
    out.add(*_box(-0.012, 0.012, x0 + 0.362, x0 + 0.376, z + 0.06, z + 0.13, 0.003), "steel")
    for x in (-0.05, 0.0, 0.05):
        out.add(*_wire([(x, x0 + 0.34, z - 0.03), (x, x0 + 0.45, z - 0.03), (x * 1.3, x0 + 0.56, z - 0.12), (x * 1.5, x0 + 0.62, z - 0.40)], 0.014, 7, 2), "pad", True)
    return out


def _casting(r: RT.Rail, level: str) -> Shape:
    """Low and long, of cast iron, on the two longest sleepers of the turnout: the box with its contacts, the gear case 0.26 m high, the
    motor on its end, and two levers lying on top to throw it by hand."""
    out, low = Shape(), X.top(r.id)
    b = low + 0.016
    fine = level != "mid"
    out.add(*_box(-0.34, 0.34, 1.30, 3.02, low, b, 0.003 if fine else 0.0), "steel")
    # contacts: a square box with a flat lid; gear case: wide, its corners round; motor: a drum
    out.add(*_box(-0.21, 0.21, 1.36, 1.72, b, b + 0.20, 0.015 if fine else 0.0), "box")
    out.add(*_box(-0.225, 0.225, 1.345, 1.735, b + 0.18, b + 0.215, 0.010 if fine else 0.0), "box")
    pr = [(-0.29, 0.0), (0.29, 0.0), (0.29, 0.13), (0.25, 0.215), (0.17, 0.262), (-0.17, 0.262), (-0.25, 0.215), (-0.29, 0.13)]
    out.add(*_loft([[(-x * k, y, b + z * q) for x, z in pr] for y, k, q in ((1.76, 0.92, 0.92), (1.80, 1.0, 1.0), (2.34, 1.0, 1.0), (2.38, 0.92, 0.92))]), "box")
    d = Shape().add(*_turned([(0.128, 0.0), (0.142, 0.02), (0.142, 0.08), (0.128, 0.10), (0.128, 0.36), (0.142, 0.38), (0.142, 0.43), (0.10, 0.455), (0.0, 0.46)],
                             10 if not fine else 26), "box", fine)
    out.join(d, np.array([[0, -1.0, 0, -0.06], [0, 0, 1.0, 2.38], [-1.0, 0, 0, b + 0.165], [0, 0, 0, 1.0]]))
    out.add(*_box(-0.17, 0.05, 2.50, 2.74, b, b + 0.05), "box")
    if not fine:
        return out
    for x in (-0.31, 0.31):
        for y in (1.40, 1.92, 2.22, 2.92):
            _hex(out, (x, y, b), 0.040, 0.028, phase=0.3)
    for x, y in ((-0.12, 1.88), (0.12, 1.88), (-0.12, 2.28), (0.12, 2.28)):
        _hex(out, (x, y, b + 0.260), 0.026, 0.014, phase=0.1)
    # the two hand levers: on hubs at the case's side, folded down along it, each with a bent grip
    for k, (y, long) in enumerate(((1.90, 0.62), (2.24, 0.46))):
        x = 0.30
        hub = Shape().add(*_turned([(0.050, 0.0), (0.050, 0.055), (0.036, 0.062)], 16), "steel", True)
        out.join(hub, np.array([[0, 0, 1.0, x - 0.02], [1.0, 0, 0, y], [0, 1.0, 0, b + 0.16], [0, 0, 0, 1.0]]))
        out.add(*_wire([(x + 0.03, y, b + 0.16), (x + 0.04, y + 0.55 * long, b + 0.175), (x + 0.04, y + long, b + 0.185)], 0.0145, 10), "yellow" if k == 0 else "steel", True)
    out.add(*_wire([(-0.18, 2.70, b + 0.12), (-0.24, 2.86, b + 0.10), (-0.24, 3.02, b - 0.02), (-0.24, 3.10, b - 0.34)], 0.022, 8, 2), "pad", True)
    return out


def _case(r: RT.Rail, level: str) -> Shape:
    """A cast case, narrow and rather high, its lid with ribs, ears with bolts at its foot, a small round hatch for the crank."""
    out, low = Shape(), X.top(r.id)
    y0, y1, w, b = 1.24, 2.10, 0.185, low + 0.022
    fine = level != "mid"
    X._feet(out, (-0.24, 0.24), y0 - 0.12, y1 + 0.10, low, b)
    if not fine:
        return out.add(*_box(-w, w, y0, y1, b, b + 0.33, 0.02), "box")
    pr = [(-w - 0.02, 0.0), (w + 0.02, 0.0), (w + 0.02, 0.045), (w, 0.06), (w - 0.012, 0.255), (-w + 0.012, 0.255), (-w, 0.06), (-w - 0.02, 0.045)]
    out.add(*_loft([[(-x, y, b + z) for x, z in pr] for y in (y0, y1)]), "box")
    out.add(*_box(-w - 0.010, w + 0.010, y0 - 0.012, y1 + 0.012, b + 0.250, b + 0.325, 0.022), "box")
    for y in np.linspace(y0 + 0.13, y1 - 0.13, 4):
        out.add(*_box(-w + 0.03, w - 0.03, float(y) - 0.010, float(y) + 0.010, b + 0.32, b + 0.334, 0.003), "box")
    for sg in (1, -1):
        for y in (y0 + 0.12, y1 - 0.12):
            out.add(*_box(*sorted((sg * w, sg * 0.275)), y - 0.05, y + 0.05, b, b + 0.028, 0.004), "box")
            _hex(out, (sg * 0.240, y, b + 0.028), 0.036, 0.026, phase=0.2)
    hatch = Shape().add(*_turned([(0.055, 0.0), (0.055, 0.016), (0.040, 0.022), (0.0, 0.024)], 18), "steel", True)
    out.join(hatch, np.array([[1.0, 0, 0, 0.0], [0, 0, 1.0, y1], [0, -1.0, 0, b + 0.16], [0, 0, 0, 1.0]]))
    out.add(*_box(-0.11, 0.11, y0 - 0.06, y0 + 0.01, b + 0.01, b + 0.11, 0.008), "steel")
    _cable(out, y1, b + 0.07)
    return out


# --------------------------------------------------------------------------------------------------------------------
# levers: where they turn, and what turns
# --------------------------------------------------------------------------------------------------------------------

def _foot_sprung(r: RT.Rail, level: str) -> Shape:
    """A flat steel box with a sloping lid; the springs that hold the blades are inside, the lever comes out of a slot."""
    out, low, y = Shape(), X.top(r.id), X.LEVER_AT
    b = low + 0.012
    out.add(*_box(-0.32, 0.32, y - 0.24, y + 0.30, low, b), "steel")
    out.add(*_prism([(y - 0.20, b), (y + 0.26, b), (y + 0.26, b + 0.09), (y + 0.10, b + 0.185), (y - 0.10, b + 0.185), (y - 0.20, b + 0.09)], -0.15, 0.15), "black")
    if level == "mid":
        return out
    for x in (-0.27, 0.27):
        for q in (-0.18, 0.24):
            _hex(out, (x, y + q, b), 0.036, 0.024, phase=0.3)
    out.add(*_prism([(y - 0.13, b + 0.183), (y + 0.13, b + 0.183), (y + 0.10, b + 0.200), (y - 0.10, b + 0.200)], 0.030, 0.050), "steel")
    out.add(*_prism([(y - 0.13, b + 0.183), (y + 0.13, b + 0.183), (y + 0.10, b + 0.200), (y - 0.10, b + 0.200)], -0.050, -0.030), "steel")
    return out


def _stand(r: RT.Rail, level: str) -> Shape:
    """A switch stand: a cast foot on the two long sleepers, a tapering post; its spindle, the target and the lever turn (``hand``)."""
    out, low, y = Shape(), X.top(r.id), STAND_AT
    n = 8 if level == "mid" else 20
    out.add(*_box(-0.34, 0.34, y - 0.16, y + 0.16, low, low + 0.022, 0.004 if level != "mid" else 0.0), "black")
    out.add(*_turned([(0.150, 0.0), (0.150, 0.05), (0.105, 0.09), (0.080, 0.16), (0.070, 0.44), (0.085, 0.46), (0.085, 0.50), (0.0, 0.505)], n, (0, y, low + 0.022)), "black", True)
    if level == "mid":
        return out
    for x in (-0.28, 0.28):
        for q in (-0.10, 0.10):
            _hex(out, (x, y + q, low + 0.022), 0.042, 0.030, phase=0.3)
    for k in range(4):                                     # ribs
        a = 0.25 * math.pi + 0.5 * math.pi * k
        d, s = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]) * 0.008
        q = [(0.06, 0.03), (0.17, 0.03), (0.17, 0.05), (0.07, 0.30)]
        out.add(*_loft([[(*(d * u + s * e + (0, y)), low + 0.022 + z) for u, z in q] for e in (1, -1)]), "black")
    return out


def _arm_ball(level: str) -> Shape:
    """A lever with a round weight, thick in the middle, white."""
    out, n = Shape(), 10 if level == "mid" else 24
    out.add(*_wire([(0, 0, -0.04), (0, 0, 0.55), (0, 0.02, 0.84)], 0.017, 6 if level == "mid" else 10), "steel", True)
    b = Shape().add(*_turned([(0.0, -0.080), (0.055, -0.076), (0.110, -0.050), (0.135, -0.014), (0.135, 0.014), (0.110, 0.050), (0.055, 0.076), (0.0, 0.080)], n), "white", True)
    out.join(b, np.array([[0, 0, 1.0, 0.0], [1.0, 0, 0, -0.02], [0, 1.0, 0, 0.36], [0, 0, 0, 1.0]]))
    return out.add(*_wire([(0, 0.018, 0.80), (0, 0.022, 0.94)], 0.020, 8), "black", True)


def _arm_sprung(level: str) -> Shape:
    """A bare lever with a white grip: no weight."""
    n = 6 if level == "mid" else 12
    out = Shape().add(*_wire([(0, 0, -0.03), (0, 0, 0.56)], 0.0185, n), "steel", True)
    return out.add(*_wire([(0, 0, 0.54), (0, 0, 0.78)], 0.0220, n), "white", True)


def _arm_block(level: str) -> Shape:
    """A lever with a square block for a weight on an arm of its own."""
    b = 0.0 if level == "mid" else 0.012
    out = Shape().add(*_wire([(0, 0, -0.04), (0, 0, 0.88)], 0.017, 6 if level == "mid" else 10), "steel", True)
    out.add(*_box(-0.012, 0.012, -0.030, 0.030, -0.04, 0.46, 0.0), "steel")
    out.add(*_box(-0.075, 0.075, -0.115, 0.115, 0.26, 0.44, b), "black")
    out.add(*_box(-0.0765, 0.0765, -0.1165, 0.1165, 0.325, 0.375, 0.0), "yellow")
    return out.add(*_wire([(0, 0, 0.80), (0, 0, 0.94)], 0.020, 8), "black", True)


def _target(level: str, lamp: bool) -> Shape:
    """A stand's spindle with its lever (low, along the track) and the target: a green round plate one way, a long red one with pointed ends the
    other. The origin: on the sleepers."""
    out, n, z = Shape(), 12 if level == "mid" else 32, STAND_TOP
    out.add(*_wire([(0, 0, 0.50), (0, 0, z + 0.20)], 0.017, 6 if level == "mid" else 12), "black", True)
    out.add(*_wire([(0, 0, 0.555), (-0.10, 0, 0.575), (-0.62, 0, 0.545), (-0.78, 0, 0.500)], 0.0165, 6 if level == "mid" else 10, 1), "steel", True)
    out.add(*_box(-0.05, 0.05, -0.05, 0.05, 0.525, 0.585, 0.0 if level == "mid" else 0.008), "black")
    a = 2 * math.pi * np.arange(n) / n
    ring = [(0.165 * math.cos(q), z + 0.165 * math.sin(q)) for q in a]
    out.add(*_loft([[(x, y, q) for y, q in ring] for x in (-0.004, 0.004)]), "green")
    q = [(-0.30, 0.0), (-0.21, -0.09), (0.21, -0.09), (0.30, 0.0), (0.21, 0.09), (-0.21, 0.09)]
    out.add(*_loft([[(x, y, z - 0.31 + e) for x, e in q] for y in (0.004, -0.004)]), "red")
    if lamp:
        out.join(sign_shape("lenses", level), np.array([[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, z + 0.34], [0, 0, 0, 1.0]]))
    return out


@lru_cache(maxsize=64)
def _hand(rail_id: str, lever: str, level: str, lamp: bool) -> tuple:
    if lever == "stand":
        return _target(level, lamp).arrays(), np.array([0.0, STAND_AT, X.top(rail_id)]), 2, 0.0, 0.5 * math.pi
    a = {"plate": X.arm, "ball": _arm_ball, "sprung": _arm_sprung, "block": _arm_block}[lever](level)
    reach = math.radians(96) if lever == "sprung" else X.REACH_LEVER
    return a.arrays(), X.lever_pin(rail_id), 0, -0.5 * reach, reach


def hand(rail_id: str, r: RG.Region, level: str = "close", lamp: bool = False) -> tuple:
    """What moves when somebody throws the turnout: (its shape's arrays, its pin at the origin; where that is; the axis it turns about: 0 = along
    the track, 2 = up; its angle at 0; how far it turns). ``lamp``: a stand carries the lamp itself."""
    return _hand(rail_id, r.lever, level, lamp and r.lever == "stand")


# --------------------------------------------------------------------------------------------------------------------
# signs: each turns a quarter with the blades; along x what is seen when they lie straight
# --------------------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=16)
def sign_shape(kind: str, level: str = "close") -> Shape:
    if kind == "lantern":
        return X.lantern_head(level)
    out, n = Shape(), 10 if level == "mid" else 26

    def plate(points, axis, off, mat, thick=0.003):
        """A flat plate that looks along ``axis`` (0: x, 1: y), ``off`` out from the middle."""
        a, b = sorted((off - thick, off + thick))
        if axis == 0:
            out.add(*_loft([[(x, y, z) for y, z in points] for x in (a, b)]), mat)
        else:
            out.add(*_loft([[(x, y, z) for x, z in points] for y in (b, a)]), mat)

    def disc(rad, a0=0.0, a1=2 * math.pi):
        k = max(3, int(round(n * (a1 - a0) / (2 * math.pi))))
        end = 0 if a1 - a0 > 6.2 else 1
        return [(rad * math.cos(a0 + (a1 - a0) * i / k), rad * math.sin(a0 + (a1 - a0) * i / k)) for i in range(k + end)]
    if kind == "lenses":                                   # a round iron lamp with four glasses
        out.add(*_turned([(0.0, -0.13), (0.085, -0.13), (0.085, -0.115), (0.105, -0.11), (0.105, 0.10), (0.075, 0.125), (0.075, 0.15), (0.045, 0.175), (0.0, 0.18)], n),
                "black", True)
        for k in range(4):
            a = 0.5 * math.pi * k
            g = Shape().add(*_turned([(0.068, 0.0), (0.068, 0.030), (0.058, 0.034)], n), "black", True)
            g.add(*_turned([(0.056, 0.030), (0.040, 0.046), (0.0, 0.052)], n), "green" if k % 2 == 0 else "red", True)
            c, s = math.cos(a), math.sin(a)
            out.join(g, np.array([[0, -s, c, 0.093 * c], [0, c, s, 0.093 * s], [-1.0, 0, 0, -0.005], [0, 0, 0, 1.0]]))
        return out
    out.add(*_wire([(0, 0, -0.30), (0, 0, 0.12)], 0.012, 6 if level == "mid" else 10), "black", True)
    if kind == "arrow":                                    # a blue disc with a white bar; the other way a yellow arrow's feather
        plate(disc(0.150), 0, 0.0, "blue", 0.004)
        for sg in (1, -1):
            plate([(-0.022, -0.110), (0.022, -0.110), (0.022, 0.110), (-0.022, 0.110)], 0, sg * 0.0055, "white", 0.0012)
        plate([(-0.200, -0.085), (0.120, -0.085), (0.200, 0.0), (0.120, 0.085), (-0.200, 0.085), (-0.120, 0.0)], 1, 0.0, "yellow", 0.004)
        return out
    # "disc": white with a red bar, black behind; the other way only its edge and a small white bar
    plate(disc(0.160), 0, 0.0, "black", 0.004)
    plate(disc(0.148), 0, 0.0055, "white", 0.0012)
    plate([(-0.146, -0.028), (0.146, -0.028), (0.146, 0.028), (-0.146, 0.028)], 0, 0.0080, "red", 0.0010)
    plate([(-0.03, -0.12), (0.03, -0.12), (0.03, 0.12), (-0.03, 0.12)], 1, 0.0, "white", 0.004)
    return out


def sign(r: RG.Region, level: str = "close") -> dict:
    return sign_shape(r.sign, level).arrays()


# --------------------------------------------------------------------------------------------------------------------
# heating
# --------------------------------------------------------------------------------------------------------------------

def _blower(r: RT.Rail, level: str) -> Shape:
    """Hot air: a case with the burner and the fan on a concrete plate, its chimney, a duct towards the track, and behind it a white tank of
    gas on two feet."""
    out, low = Shape(), X.top(r.id) - 0.30
    fine = level != "mid"
    out.add(*_box(-0.62, 0.62, -0.42, 1.42, low - 0.25, low + 0.06, 0.012 if fine else 0.0), "concrete")
    z = low + 0.06
    out.add(*_box(-0.50, 0.50, -0.30, 0.30, z + 0.06, z + 0.92, 0.012 if fine else 0.0), "box")
    out.add(*_box(-0.53, 0.53, -0.33, 0.33, z + 0.90, z + 0.935, 0.004 if fine else 0.0), "box")
    out.add(*_wire([(0.0, -0.28, z + 0.28), (0.0, -0.62, z + 0.24), (0.0, -0.95, z + 0.09)], 0.105, 10 if not fine else 20, 2), "steel", fine)       # the duct
    out.add(*_turned([(0.055, 0.0), (0.055, 0.22), (0.105, 0.225), (0.0, 0.29)], 10 if not fine else 18, (0.32, 0.14, z + 0.93)), "steel", fine)
    # the tank lies along the track
    y, rad, h = 0.98, 0.30, z + 0.50
    prof = [(0.0, -0.78), (0.14, -0.765), (0.235, -0.71), (0.285, -0.62), (rad, -0.52), (rad, 0.52), (0.285, 0.62), (0.235, 0.71), (0.14, 0.765), (0.0, 0.78)]
    t = Shape().add(*_turned(prof, 12 if not fine else 32), "white", True)
    out.join(t, np.array([[0, 0, 1.0, 0], [1.0, 0, 0, y], [0, 1.0, 0, h], [0, 0, 0, 1.0]]))
    for x in (-0.42, 0.42):
        out.add(*_prism([(y - 0.24, z), (y + 0.24, z), (y + 0.20, h - 0.12), (y - 0.20, h - 0.12)], x - 0.03, x + 0.03), "steel")
    if not fine:
        return out
    out.add(*_turned([(0.10, 0.0), (0.10, 0.10), (0.085, 0.13), (0.0, 0.14)], 20, (0.0, y, h + rad - 0.02)), "white", True)
    out.add(*_wire([(0.0, y - 0.08, h + rad + 0.04), (0.0, 0.62, h + rad - 0.02), (0.0, 0.52, z + 0.55), (0.0, 0.28, z + 0.50)], 0.011, 8, 2), "steel", True)
    for k in range(7):                                     # slots where the air goes in
        q = z + 0.55 + 0.034 * k
        for sg in (1, -1):
            out.add(*_box(*sorted((sg * 0.498, sg * 0.508)), -0.20, 0.20, q, q + 0.014), "steel")
    out.add(*_box(-0.46, -0.02, -0.311, -0.295, z + 0.12, z + 0.86, 0.003), "box")
    out.add(*_box(-0.075, -0.045, -0.335, -0.305, z + 0.46, z + 0.58, 0.004), "steel")
    return out


# --------------------------------------------------------------------------------------------------------------------

_MACHINES = {"slim": _slim, "round": _round, "hollow": _hollow, "casting": _casting, "case": _case}
_FEET = {"sprung": _foot_sprung, "stand": _stand}


@lru_cache(maxsize=256)
def thing(which: str, rail_id: str, level: str = "close", region: str = "NL") -> Shape:
    """``rail_points_shapes.thing`` as it looks in a region."""
    r, make = RG.REGIONS[region], None
    if which == "machine":
        make = _MACHINES.get(r.machine)
    elif which == "lever":
        make = _FEET.get(r.lever)
    elif which == "cabinet" and r.heater == "blower":
        make = _blower
    return make(RT.RAILS[rail_id], "mid" if level in ("mid", "far") else level) if make else X.thing(which, rail_id, level)
