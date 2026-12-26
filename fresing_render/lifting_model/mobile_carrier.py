"""The mobile crane's carrier and outriggers in detail (task 0807b): chassis, deck, steered axles, wheels, mudguards, the
driver's cab, the engine's bonnet, boxes and steps along the side, bumper, lamps, outriggers with their jacks.

Everything follows the crane's own numbers (``classes.mobile_layout``) and stays right for every crane "Make a crane"
allows. ``Look`` says what a crane of its size has. Shapes are drawn in the model's coordinates (mm, CAD pose: ground
z = 0, slew axis = z, the front towards +x)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import classes as C
from . import common as K
from . import details as D
from . import stowed as S

PLATE = 60.0                                   # the deck's plates
LAMP_RED = (0.65, 0.03, 0.03)


@dataclass(frozen=True)
class Look:
    """What a crane of its size has: 0 up to 70 t, 1 up to 170 t, 2 up to 350 t, 3 above."""
    size: int
    wide_cab: bool          # the driver's cab over the whole width (else half, the bonnet beside it)
    crew_cab: bool          # a second row of seats
    jib: bool               # a folding jib carried along the boom
    guy: bool               # two guy masts folded on the boom
    slabs: int              # counterweight plates, at most
    split: bool             # the upper plates in two stacks
    round_boom: float       # the boom's lower corners, share of its width


def look(c) -> Look:
    k = 0 if c.rated <= 70 else 1 if c.rated <= 170 else 2 if c.rated <= 350 else 3
    return Look(k, k > 0, k > 1, k in (1, 2), k == 3, (2, 3, 5, 8)[k], k > 1, (0.28, 0.36, 0.42, 0.46)[k])


# ---------------------------------------------------------------------------------------------------------------------
# small shapes

def rbox(x0, x1, y0, y1, z0, z1, r: float, along: str = "z"):
    """A box with the four edges along one axis rounded."""
    a, b, c = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    if along == "z":
        return g.prism(D.round_rect(dx, dy, r, (a, b)), dz, g.T(0, 0, z0))
    if along == "y":
        return D.across(D.round_rect(dx, dz, r, (a, c)), y0, y1)
    return g.prism(D.round_rect(dy, dz, r, (b, c)), dx, D._face((x0, 0, 0)))


def trim(shape, tool):
    """``shape`` cut to a rounded outline a hair wider than it (``around``). OpenCascade gives nothing at all, without an
    error, when the two share a face: then the shape stays as it was, square corners instead of no part."""
    s = g.common(shape, tool)
    return s if g.solids(s) == 1 and g.volume(s) > 0.6 * g.volume(shape) else shape


def around(x0, x1, y0, y1, z0, z1, r: float, along: str = "z"):
    """The rounded outline to ``trim`` a shape of this size with: 0.5 mm wider than it, longer along its axis."""
    e = 0.5
    return rbox(x0 - e, x1 + e, y0 - e, y1 + e, z0 - e, z1 + e, r + e, along)


HALF_TURN = g.Rot((0, 0, 1), 180.0)


def both_sides(car: Asm, part: Part, x: float, side: float, y: float = 0.0, z: float = 0.0) -> None:
    """A part drawn for the left side (+y) round x = 0: put at ``x``, for the right side turned half round (one shape in
    the file for both)."""
    m = g.T(x, side * y, z)
    K.put(car, part, m if side > 0 else m @ HALF_TURN)


def soft_box(x0, x1, y0, y1, z0, z1, r: float, light: bool = False):
    """A cover: a box with its upright edges and its upper edges along y rounded."""
    if light:
        return g.box(x0, y0, z0, x1 - x0, y1 - y0, z1 - z0)
    top = D.across(D.rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], (0.0, 0.0, r, r)), y0, y1)
    return trim(top, around(x0, x1, y0, y1, z0, z1, r))


def beacon(d: float) -> list:
    """An amber beacon standing on z = 0, 1.1 x d high: a dome with a flat top (the kit's round one has 4,600 triangles)."""
    r = d / 2
    return [Part("BEACON BASE", g.cyl(r, 0.28 * d), D.BLACK),
            Part("BEACON", g.revolve([(0, 0.28 * d), (0.86 * r, 0.28 * d), (0.80 * r, 0.90 * d), (0.55 * r, 1.10 * d), (0, 1.10 * d)]), D.AMBER)]


def outside(x0, z0, y, side: float) -> np.ndarray:
    """A frame on a wall square to y, read from outside: its z points outwards (``side`` +1: +y), its y up."""
    return g.Frame((x0, y, z0), (-side, 0, 0), (0, side, 0))


def grille(w: float, h: float, t: float, slats: int, light: bool = False):
    """A louvre centred on the origin in the x-y plane, z 0 .. t: a frame, a back and slats across."""
    if light:
        return g.box(-w / 2, -h / 2, 0, w, h, t)
    e = 0.06 * min(w, h) + 4.0
    s = g.box(-w / 2, -h / 2, 0, w, h, t)
    step = (h - 2 * e) / slats
    return g.cut(s, *[g.box(-w / 2 + e, -h / 2 + e + (k + 0.2) * step, 0.35 * t, w - 2 * e, 0.6 * step, t) for k in range(slats)])


def steps_in(x0, x1, y_out, side, z0, z1, depth=230.0, treads=3):
    """A ladder of flat treads between two side plates, hanging under the deck at the side: one solid."""
    a, b = sorted((y_out, y_out - side * depth))
    out = [g.box(x0, a, z0, 14.0, b - a, z1 - z0), g.box(x1 - 14.0, a, z0, 14.0, b - a, z1 - z0)]
    for k in range(treads):
        z = z0 + (z1 - z0) * k / treads
        out.append(g.box(x0 + 5, a, z, x1 - x0 - 10, b - a, 28.0))
    return g.fuse(*out)


# ---------------------------------------------------------------------------------------------------------------------
# wheels and axles

def tyre(r: float, w: float, ri: float, light: bool = False):
    """A heavy tyre about y: straight flanks at the tread's edge, two grooves round it and open grooves across its
    shoulders."""
    if light:
        return D.tyre(r, w, ri, True)[0].shape
    b, h = w / 2, r - ri
    dp = 0.034 * r
    gw = 0.03 * w
    f = 0.95 * b

    def flank(s):
        return [(ri, s * 0.80 * b), ("arc", (ri + 0.40 * h, s * b), (r - 2.6 * dp, s * f)), (r, s * f)]
    lo, up = flank(-1.0), flank(1.0)
    prof = list(lo)
    for c in (-0.30 * b, 0.30 * b):
        prof += [(r, c - gw), (r - dp, c - 0.7 * gw), (r - dp, c + 0.7 * gw), (r, c + gw)]
    prof += [up[2], up[1][2], ("arc", up[1][1], up[0])]
    s = g.revolve(prof, (0, 0, 0), (0, 1, 0))
    n = 18
    tools = []
    for sg in (-1.0, 1.0):
        y0, y1 = sorted((sg * 0.30 * b, sg * 1.1 * b))
        for k in range(n):
            a = 360.0 / n * (k + (0.5 if sg > 0 else 0.0))
            tools.append(g.xform(g.box(-0.030 * r, y0, r - 0.9 * dp, 0.060 * r, y1 - y0, 2 * dp), g.Rot((0, 1, 0), a)))
    return K.largest(g.cut(s, *tools))


def rim(r: float, w: float, light: bool = False):
    """A disc wheel's rim about y, its outside towards +y: a deep dish, hand holes in its flat web, hub and nuts."""
    if light:
        return D.wheel_rim(r, w, light=True)[0].shape
    b = 0.40 * w
    q = r - 0.5
    web, back = 0.30 * b, 0.05 * b
    s = g.revolve([(q, -b), (q, b), (0.92 * r, b), (0.89 * r, web + 0.12 * b), (0.84 * r, web), (0.34 * r, web), (0.34 * r, 0.72 * b),
                   (0.30 * r, 0.80 * b), (0, 0.80 * b), (0, back), (0.90 * r, back), (0.90 * r, -b)], (0, 0, 0), (0, 1, 0))
    holes = [g.xform(g.cyl(0.075 * r, 2 * b, (0.71 * r, -b, 0), (0, 1, 0)), g.Rot((0, 1, 0), 36.0 * k)) for k in range(10)]
    s = g.cut(s, *holes)
    m = 0.05 * r
    nuts = [g.xform(g.fuse(g.prism(D.hex_profile(1.6 * m), 0.9 * m), g.cyl(0.5 * m, 1.6 * m)),
                    g.Rot((0, 1, 0), 36.0 * (k + 0.5)) @ g.Frame((0.47 * r, web - 0.5, 0), (1, 0, 0), (0, 1, 0))) for k in range(10)]
    return g.fuse(s, *nuts)


# task 0847f: room for the wheels to steer. A tyre turned as far as it goes (``classes.STEER_MOST``) is wider and longer than one that
# stands straight; the frame, the mudguards and the axle keep out of its way.
LOCK = math.radians(C.STEER_MOST + 0.5)
TREAD = 0.95                                   # the tread's share of the tyre's width (``tyre``)


def swept(r: float, tw: float, z: float) -> float:
    """How far inwards from its middle a tyre reaches at height ``z`` (from its hub), however it is steered."""
    return math.sqrt(max(r * r - z * z, 0.0)) * math.sin(LOCK) + 0.5 * tw * math.cos(LOCK)


def turned_r(r: float, tw: float) -> float:
    """The largest radius round its axle line that a steered tyre's tread reaches."""
    y = 0.5 * TREAD * tw
    return max(math.hypot(r * math.sin(t) * math.cos(d) + y * math.sin(d), r * math.cos(t))
               for t in np.linspace(0.0, 0.5 * math.pi, 91).tolist() for d in np.linspace(0.0, LOCK, 40).tolist())


def frame_in(c, p) -> float:
    """Half the frame's width beside the wheels."""
    tw = 0.72 * c.wheel_r
    return min(frame_half(c), c.width / 2 - tw / 2 - swept(c.wheel_r, tw, max(p["deck"] - 520.0 - c.wheel_r, 0.0)) - 20.0)


def wheel_wells(c, p, x0: float, x1: float, z0: float) -> list:
    """What is cut from the frame's sides for the wheels: up to just over the tyres, wheels close together in one."""
    r, half, deep = c.wheel_r, 1.03 * turned_r(c.wheel_r, 0.72 * c.wheel_r), frame_in(c, p)
    if frame_half(c) - deep < 5.0:
        return []
    runs = []
    for x in sorted(p["axles"]):
        a, b = max(x - half, x0 - 1.0), min(x + half, x1 + 1.0)
        if runs and a - runs[-1][1] < 260.0:
            runs[-1][1] = b
        else:
            runs.append([a, b])
    keep = [(x - K.box_half(p["beam_w"]) - 30.0, x + K.box_half(p["beam_w"]) + 30.0) for x in p["out_x"]]      # (not through an outrigger box)
    out = []
    for a, b in runs:
        for k0, k1 in keep:
            if a < k1 and b > k0:
                a, b = (k1, b) if 0.5 * (a + b) > 0.5 * (k0 + k1) else (a, k0)
        if b - a > 50.0:
            out += [g.box(a, y, z0 - 1.0, b - a, W, 2 * r + 22.0 - z0) for y, W in ((deep, frame_half(c)), (-deep - frame_half(c), frame_half(c)))]
    return out


def struts(c, p, light: bool) -> tuple:
    """(radius, how far from the middle) of an axle's two suspension struts, (0, 0) = none."""
    r = c.wheel_r
    if light or p["deck"] - 520.0 - r <= 60.0:
        return 0.0, 0.0
    rs = min(0.11 * r, 0.3 * frame_half(c))
    return rs, min(0.62 * frame_half(c), c.width / 2 - 0.36 * r - swept(r, 0.72 * r, 0.0) - rs - 15.0)


STRUT_IN, POCKET = 40.0, 150.0                  # mm a strut's top stands in the frame, and how deep its pocket there is: the axle moves


def hub(r: float, ri: float, tw: float, back: float):
    """The end of an axle in its wheel, about y, the wheel's middle at the origin and the carrier towards -y: it widens as the
    dished rim lets it when it turns, to a brake housing behind the rim's edge."""
    most, wide = math.tan(LOCK), 0.62 * ri
    s0 = 0.36 * r                                                   # where the housing ends
    wide = min(wide, (0.88 * ri - 6.0 - s0 * math.sin(LOCK)) / math.cos(LOCK))
    tip = max(0.5 * back / math.sin(LOCK), 4.0)
    s1 = most * (wide - tip)
    return g.revolve([(0.0, 0.0), (tip, 0.0), (wide, -s1), (wide, -s0), (0.0, -s0)], (0, 0, 0), (0, 1, 0))


def axles(car: Asm, c, p, light: bool) -> None:
    r, W = c.wheel_r, c.width
    tw = 0.72 * r
    ri = 0.60 * r
    ty = Part("TYRE", tyre(r, tw, ri, light), K.RUBBER)
    rm = rim(ri, tw, light)
    wheel = Part("WHEEL RIM", rm, K.STEEL)
    yc = W / 2 - tw / 2
    # the axle: a beam with its gear housing, brake housings reaching into the rims, the steering's track rod
    ye = yc - 0.30 * r
    room = r - 395.0                                                # up to the chassis frame's underside
    ra = min(0.13 * r, room)
    rg = min(0.30 * r, room)
    beam = [g.cyl(ra, 2 * ye, (0, -ye, r), (0, 1, 0)), g.cyl(rg, 0.62 * r, (0, -0.31 * r, r), (0, 1, 0))]
    if not light:
        beam.append(g.cyl(0.8 * rg, 0.42 * r, (0, 0, r), (-1, 0, 0)))
    end = hub(r, ri, tw, 0.40 * tw * 0.05)
    beam += [g.xform(end, g.T(0, yc, r)), g.xform(end, g.T(0, -yc, r) @ HALF_TURN)]
    xr, zr = 0.40 * r, r - min(0.10 * r, 60.0)
    ya = yc - (0.5 * tw + (xr + 0.06 * r) * math.sin(LOCK)) / math.cos(LOCK) - 15.0      # beside the tyre as it is steered
    if ya > 0.4 * r and not light:
        beam.append(g.cyl(0.030 * r, 2 * ya, (xr, -ya, zr), (0, 1, 0)))
        for sy in (-1, 1):
            beam.append(g.beam((0, sy * (ya - 15), r), (xr + 0.03 * r, sy * (ya - 15), zr), 30.0, 0.09 * r))
    rs, ys = struts(c, p, light)                                    # two suspension struts up into the frame
    if rs:
        beam += [g.cyl(rs, p["deck"] - 520.0 + STRUT_IN - r, (0, sy * ys, r)) for sy in (-1, 1)]
    ax = Part("STEERED AXLE", K.one(*beam), K.CARRIER_GREY)
    for x in p["axles"]:
        for sy in (1, -1):
            K.put(car, ty, g.T(x, sy * yc, r))
            both_sides(car, wheel, x, sy, yc, r)
        K.put(car, ax, g.T(x, 0, 0))
    mudguards(car, c, p, light)


def mudguards(car: Asm, c, p, light: bool) -> None:
    """An arched sheet over every tyre, no wider than the room to the next wheel and the outrigger boxes."""
    r, W = c.wheel_r, c.width
    tw = 0.72 * r
    xs = sorted(p["axles"])
    half = K.box_half(p["beam_w"])
    room = [0.5 * (b - a) - 8.0 for a, b in zip(xs, xs[1:])] + [abs(x - k) - half - 12.0 for x in xs for k in p["out_x"]]
    lift = 8.0                                                     # its flanged edge
    ri = min(turned_r(r, tw) + 4.0 + lift, r + 66.0)
    ro = ri + 8.0
    e = min(0.94 * ro, *room)
    a = math.asin(max(0.3, min(0.94, e / ro)))
    P = lambda q, t: (q * math.sin(t), q * math.cos(t))              # noqa: E731
    prof = [P(ri, -a), ("arc", P(ri, 0.0), P(ri, a)), P(ro, a), ("arc", P(ro, 0.0), P(ro, -a))]
    if light:
        n = 6
        prof = [P(ri, -a + 2 * a * k / n) for k in range(n + 1)] + [P(ro + 4, a - 2 * a * k / n) for k in range(n + 1)]
    shape = D.across(prof, W / 2 - tw - 25.0, W / 2)
    if not light:                                                  # a flanged outer edge
        lip = [P(ri - lift, -a), ("arc", P(ri - lift, 0.0), P(ri - lift, a)), P(ri + 4, a), ("arc", P(ri + 4, 0.0), P(ri + 4, -a))]
        shape = g.fuse(shape, D.across(lip, W / 2 - 8.0, W / 2))
        y0, z1 = frame_half(c), p["deck"] - PLATE - 6.0 - r          # its stay on the frame's side
        if z1 > ro + 10.0:
            shape = g.fuse(shape, g.box(-32.0, y0, ro - 6.0, 64.0, W / 2 - tw + 10.0 - y0, z1 - ro + 6.0))
    part = Part("MUDGUARD", shape, D.BLACK)
    for x in xs:
        for sy in (1, -1):
            both_sides(car, part, x, sy, 0.0, r)


# ---------------------------------------------------------------------------------------------------------------------
# chassis, deck, the boxes along the side

def frame_half(c) -> float:
    return c.width / 2 - 0.72 * c.wheel_r - 70.0


def beam_h(c, p) -> float:
    """The outrigger beams' height: 1.25 x their width, but their boxes and collars stay above the pads as they are
    carried."""
    bw = p["beam_w"]
    return min(1.25 * bw, 2.0 * (p["beam_z"] - p["pad_z0"] - 0.12 * C.mobile_pad_r(c) - 22.0 - max(0.08 * bw, 22.0)))


def chassis(car: Asm, c, p, light: bool) -> None:
    W, deck, front, rear = c.width, p["deck"], p["front"], p["rear"]
    fh = frame_half(c)
    bw, bh = p["beam_w"], beam_h(c, p)
    x0, x1 = rear + 150.0, front - 750.0
    z0, z1 = deck - 520.0, deck - PLATE
    body = g.box(x0, -fh, z0, x1 - x0, 2 * fh, z1 - z0)
    if not light:                                                  # two deep beams: a recess along both sides
        d = min(60.0, 0.12 * fh)
        body = g.cut(body, *[g.box(x0 + 200, y, z0 + 45, x1 - x0 - 400, d + 1, z1 - z0 - 90) for y in (-fh - 1, fh - d)])
    wells = wheel_wells(c, p, x0, x1, z0)
    rs, ys = struts(c, p, light)
    if rs:                                                         # a pocket over each strut
        wells += [g.cyl(rs + 12.0, POCKET + 1.0, (x, sy * ys, z0 - 1.0)) for x in p["axles"] for sy in (-1, 1)]
    if wells:
        body = g.cut(body, *wells)
    shape = K.frame_with_boxes(body, p["out_x"], bw, bh, p["beam_z"], W)
    if p["beam_z"] + (bh + 2 * K.BOX_GAP + 0.16 * bw) / 2 > deck - 1.0:   # deep beams under the slewing ring: room for it
        shape = K.largest(g.cut(shape, g.cyl(0.33 * W + 6.0, 500.0, (0, 0, deck - 0.5))))
    K.put(car, Part("CHASSIS FRAME", shape, K.CARRIER_GREY))
    # the deck: plates between the outrigger boxes, a cover on each box where it stays under the deck's top
    half = K.box_half(bw)
    top = p["beam_z"] + (bh + 2 * K.BOX_GAP + 0.16 * bw) / 2
    end = p["cab_x0"] - 15.0
    cuts = sorted((x - half - 2.0, x + half + 2.0) for x in p["out_x"])
    at = rear
    spans = []
    for a, b in cuts:
        if a - at > 60.0:
            spans.append((at, min(a, end)))
        at = max(at, b)
    if end - at > 60.0:
        spans.append((at, end))
    p["deck_spans"] = spans
    for a, b in spans:
        s = rbox(a, b, -W / 2, W / 2, deck - PLATE, deck, 40.0) if not light else g.box(a, -W / 2, deck - PLATE, b - a, W, PLATE)
        K.put(car, Part("CARRIER DECK", s, K.CARRIER_GREY))
    under = max(top, z1)
    if deck - under > 12.0:
        for a, b in cuts:
            if b < end:
                K.put(car, Part("OUTRIGGER BOX COVER", g.box(a + 2, -W / 2, under, b - a - 4, W, deck - under), K.CARRIER_GREY))
    ring_r = 0.33 * W
    zr = deck
    ring = [g.revolve([(0.70 * ring_r, 0), (ring_r, 0), (ring_r, 34), (0.93 * ring_r, 34), (0.93 * ring_r, 80), (0.70 * ring_r, 80)],
                      (0, 0, zr))]
    if not light:
        n = 24
        ring += [g.cyl(13.0, 18.0, (0.965 * ring_r * math.cos(2 * math.pi * k / n), 0.965 * ring_r * math.sin(2 * math.pi * k / n), zr + 33))
                 for k in range(n)]
    K.put(car, Part("SLEWING RING", g.fuse(*ring), K.STEEL))
    # the rear end: a cross beam with stripes, tail lamps, the towing pin
    zb0, zb1 = deck - 420.0, deck - PLATE - 5.0
    xe = min(rear + 145.0, min(p["out_x"]) - half - 5.0)            # in front of it the rear outriggers' box
    rear = min(rear, xe - 90.0)
    beam = rbox(rear, xe, -W / 2, W / 2, zb0, zb1, 40.0, "y")
    if not light:
        jaw = g.fuse(g.box(rear - 90, -90, zb0 + 60, 120, 180, 40), g.box(rear - 90, -90, zb0 + 170, 120, 180, 40),
                     g.cyl(26.0, 260.0, (rear - 45, 0, zb0 + 20)))
        beam = g.fuse(beam, jaw)
    K.put(car, Part("REAR CROSS BEAM", beam, K.CARRIER_GREY))
    ws, hs = 0.28 * W, zb1 - zb0 - 130.0
    if hs > 60:
        for sy in (-1, 1):
            m = g.Frame((rear, sy * (W / 2 - 60.0 - ws / 2), zb0 + 45.0 + 0.0), (0, -1, 0), (-1, 0, 0)) @ g.T(-ws / 2, 0, 0)
            yel = g.box(0, 0, 0, ws, hs, 3.0)
            K.put(car, Part("REAR WARNING PLATE", g.xform(yel, m), D.YELLOW))
            if not light:
                K.put(car, Part("WARNING LABEL", g.xform(D.stripe_box(ws, hs, 2.0, 0.9 * hs, lean=sy), m @ g.T(0, 0, 3.0)), D.BLACK))
    for sy in (-1, 1):
        y = sy * (W / 2 - 180.0)
        lamp = rbox(rear - 34, rear, y - 120, y + 120, zb1 - 72, zb1 - 8, 14.0, "x")
        K.put(car, Part("TAIL LAMP", lamp, LAMP_RED))


def _free(c, p) -> list:
    """The free stretches along the carrier's side (x), between wheels, outrigger boxes, jacks and the cab."""
    r = c.wheel_r
    taken = [(x - r - 62.0, x + r + 62.0) for x in p["axles"]]
    reach = max(K.box_half(p["beam_w"]), 0.5 * p["beam_w"] + C.mobile_pad_r(c)) + 25.0
    taken += [(x - reach, x + reach) for x in p["out_x"]]
    out, at = [], p["rear"] + 190.0
    for a, b in sorted(taken):
        if a - at > 260.0:
            out.append((at, a))
        at = max(at, b)
    end = min(p["cab_x0"] - 20.0, p["front"] - 760.0)
    if end - at > 260.0:
        out.append((at, end))
    return out


def side_boxes(car: Asm, c, p, light: bool) -> None:
    """Steps, tool boxes, the fuel tank, air tanks, batteries and wheel chocks along both sides, under the deck."""
    W, r, deck = c.width, c.wheel_r, p["deck"]
    z1 = deck - PLATE - 4.0
    z0 = max(0.62 * r, z1 - 760.0)
    fh = frame_half(c)
    y_in, y_out = fh + 12.0, W / 2 - 12.0
    if y_out - y_in < 120.0 or z1 - z0 < 200.0:
        return
    made: dict = {}
    for sy in (-1, 1):
        spans = _free(c, p)
        big = max(spans, key=lambda s: s[1] - s[0], default=None)
        for a, b in spans:
            jobs = []
            n = b - a
            if n > 900.0:
                jobs.append(("steps", 460.0))
                n -= 520.0
            if (a, b) == big and sy > 0 and n > 1300.0:
                w = min(1500.0, 0.55 * n)
                jobs.append(("tank", w))
                n -= w + 60.0
            if (a, b) == big:                                      # what a carrier needs, as long as a box still fits
                for kind, w in ((("additive", 420.0), ("chocks", 420.0)) if sy > 0 else (("air", 800.0), ("batteries", 560.0), ("chocks", 420.0))):
                    if n - w - 60.0 > 560.0:
                        jobs.append((kind, w))
                        n -= w + 60.0
            m = max(1, int(round(n / 1050.0)))
            if n > 260.0:                                          # widths in steps of 50 mm: equal boxes share a shape
                jobs += [("box", 50.0 * int((n / m - 60.0) / 50.0))] * m
            if sy < 0:
                jobs.reverse()
            x = a + 0.5 * (b - a - sum(w + 60.0 for _k, w in jobs) + 60.0)
            for kind, w in jobs:
                key = (kind, round(w, 3))
                if key not in made:
                    made[key] = _side_item(kind, -w / 2, w / 2, y_in, y_out, z0, z1, light)
                for part, at in made[key]:
                    both_sides(car, part, x + w / 2 + at, sy)
                x += w + 60.0


STOWED = {"air": S.air_tanks, "batteries": S.batteries, "additive": S.additive_tank, "chocks": lambda _l, *a: S.chocks(*a)}


def _side_item(kind, x0, x1, ya, yb, z0, z1, light) -> list:
    """One thing under the deck on the left side, round x = 0: rows (Part, offset along x)."""
    if kind == "steps":
        return [(Part("LADDER STEPS", steps_in(x0, x1, yb, 1.0, max(420.0, z0 - 60.0), z1), K.STEEL), 0.0)]
    if kind in STOWED:
        return [(Part(q.name, g.xform(q.shape, m), q.color), 0.0) if not np.allclose(m[:3, :3], np.eye(3)) or abs(m[1, 3]) + abs(m[2, 3]) > 1e-9
                else (q, float(m[0, 3])) for q, m in STOWED[kind](x1 - x0, ya, yb, z0, z1, light)]
    if kind == "tank":
        wd = yb - ya
        q = 0.5 * min(wd, z1 - z0 - 40.0) - 2.0
        mid = (0.5 * (ya + yb), 0.5 * (z0 + z1))
        prof = D.round_rect(wd, z1 - z0 - 40.0, 0.9 * q, mid)
        s = g.prism(prof, x1 - x0, D._face((x0, 0, 0)))
        s = g.cut(s, g.box(x0 + 12, ya - 50, z0 + 60, x1 - x0 - 24, 50 + 0.5 * wd, z1 - z0 - 120))
        out = [(Part("FUEL TANK", K.largest(s), K.STEEL), 0.0)]
        if not light:
            band = g.cut(g.prism(D.round_rect(wd + 8, z1 - z0 - 32.0, 0.9 * q + 4, mid), 45.0, D._face((-22.5, 0, 0))),
                         # (1.5 mm of air: meshed, a strap right on the round corners cuts into them)
                         g.prism(D.round_rect(wd + 3, z1 - z0 - 37.0, 0.9 * q + 1.5, mid), 60.0, D._face((-30, 0, 0))))
            strap = Part("TANK STRAP", band, D.BLACK)
            out += [(strap, u * (x1 - x0)) for u in (-0.3, 0.3)]
        return out
    s = rbox(x0, x1, ya, yb, z0, z1, 28.0, "y") if not light else g.box(x0, ya, z0, x1 - x0, yb - ya, z1 - z0)
    t = 14.0
    s = g.cut(s, g.box(x0 + t, ya - 1, z0 + t, x1 - x0 - 2 * t, yb - t - ya + 1, z1 - z0 - 2 * t))
    if not light:                                                  # the door's seam and its two grips
        d0, d1 = yb - 5.0, yb + 2.0
        o = D.round_rect(x1 - x0 - 90, z1 - z0 - 90, 18.0, (0.5 * (x0 + x1), 0.5 * (z0 + z1)))
        i = D.round_rect(x1 - x0 - 102, z1 - z0 - 102, 14.0, (0.5 * (x0 + x1), 0.5 * (z0 + z1)))
        seam = g.cut(D.across(o, d0, d1), D.across(i, d0 - 1, d1 + 1))
        s = g.cut(s, seam)
        grips = [g.box(x0 + u * (x1 - x0) - 45, yb - 1.0, z1 - 150.0, 90.0, 11.0, 34.0) for u in (0.25, 0.75)]
        s = g.fuse(s, *grips)
    return [(Part("SIDE STORAGE BOX", s, K.CARRIER_GREY), 0.0)]


# ---------------------------------------------------------------------------------------------------------------------
# the driver's cab, bonnet, bumper

def cab_place(c, p, lk: Look) -> dict:
    """Where the driver's cab stands: x0 .. x1, y0 .. y1, its lower front, floor and roof."""
    W, front, r = c.width, p["front"], c.wheel_r
    length = (1700.0, 1800.0, 2150.0, 2170.0)[lk.size]
    x1 = front - 110.0
    y0 = -W / 2 if lk.wide_cab else W / 2 - min(1350.0, W - 950.0)
    return {"x0": x1 - length, "x1": x1, "y0": y0, "y1": W / 2, "low": 1.30 * r + 14.0, "floor": p["deck"] - 45.0,
            "roof": p["cab_top"], "nose": front - 735.0}


def _pane(points, d, light):
    return D.rounded(points, d)


def driver_cab(car: Asm, c, p, lk: Look, light: bool) -> None:
    q = cab_place(c, p, lk)
    x0, x1, y0, y1, low, fl, roof, nose = (q[k] for k in ("x0", "x1", "y0", "y1", "low", "floor", "roof", "nose"))
    H = roof - fl
    belt = fl + 0.40 * H
    rake = 0.17 * H
    t = 34.0
    soft = 70.0
    # the side view: over the front wheel the floor lies high, before it the nose goes down to the bumper
    side = [(x0, fl), (nose, fl), (nose, low), (x1 - 25.0, low), (x1, low + 120.0), (x1 - 6.0, belt), (x1 - rake, roof), (x0 + 40.0, roof),
            (x0, roof - 90.0)]
    rr = [20.0, 0.0, 25.0, 25.0, 60.0, 60.0, soft, soft, soft]
    body = D.across(D.rounded(side, rr) if not light else side, y0, y1)
    if not light:
        body = trim(body, around(x0, x1, y0, y1, low, roof, 130.0))
    # panes: the doors' windows, a second row's, the windscreen, the rear window
    up = roof - 0.10 * H
    fx = lambda z: x1 - 6.0 - (rake - 6.0) * (z - belt) / (roof - belt)      # noqa: E731
    door0 = x1 - rake - 0.62 * min(H, 1500.0) - 120.0                          # the pillar behind the door
    panes = [[(door0 + 60.0, belt + 30.0), (fx(belt + 30) - 130.0, belt + 30.0), (fx(up) - 130.0, up), (door0 + 60.0, up)]]
    if door0 - x0 > 750.0:
        panes.append([(x0 + 130.0, belt + 60.0), (door0 - 70.0, belt + 60.0), (door0 - 70.0, up), (x0 + 130.0, up)])
    gt = 6.0
    cuts, glass = [], []
    for pts in panes:
        for sg, yw in ((1.0, y1), (-1.0, y0)):
            o = pts if light else D.rounded(pts, 45.0)
            a, b = sorted((yw + sg * 2.0, yw - sg * (t + 6.0)))
            cuts.append(D.across(o, a, b))
            i = D.inset(pts, 0.8)
            a, b = sorted((yw - sg * 12.0, yw - sg * (12.0 + gt)))
            glass.append(D.across(i if light else D.rounded(i, 45.0), a, b))
    u = K.unit((x1 - rake - (x1 - 6.0), roof - belt))
    F = np.eye(4)                                                    # x up the windscreen, y across, z outwards
    F[:3, 0], F[:3, 1], F[:3, 2] = (u[0], 0, u[1]), (0, -1, 0), (u[1], 0, -u[0])
    F[:3, 3] = (x1 - 6.0, 0.5 * (y0 + y1), belt)
    sl = math.hypot(rake - 6.0, roof - belt)
    hw = 0.5 * (y1 - y0) - 95.0
    screen = [(20.0, -hw), (sl - 0.115 * sl - 20.0, -hw), (sl - 0.115 * sl - 20.0, hw), (20.0, hw)]
    cuts.append(g.prism(screen if light else D.rounded(screen, 60.0), 90.0, F @ g.T(0, 0, -70.0)))
    i = D.inset(screen, 0.8)
    glass.append(g.prism(i if light else D.rounded(i, 60.0), gt, F @ g.T(0, 0, -20.0)))
    rear = D.round_rect(0.55 * (y1 - y0), 0.28 * H, 40.0, (0.5 * (y0 + y1), roof - 0.30 * H))
    cuts.append(g.prism(rear, t + 20.0, D._face((x0 - 5.0, 0, 0))))
    glass.append(g.prism(D.round_rect(0.55 * (y1 - y0) - 1.6, 0.28 * H - 1.6, 40.0, (0.5 * (y0 + y1), roof - 0.30 * H)), gt, D._face((x0 + 12.0, 0, 0))))
    inner = [(x0 + t, fl + t), (x1 - t - 40.0, fl + t), (x1 - t - 8.0, belt - 20.0), (x1 - rake - t, roof - t), (x0 + t + 30.0, roof - t),
             (x0 + t, roof - 90.0 - t)]
    hollow = D.across(inner if light else D.rounded(inner, 35.0), y0 + t, y1 - t)
    # under the floor: the nose is a shell too, open below
    under = g.box(nose + t, y0 + t, low - 2.0, x1 - 60.0 - nose - 2 * t, y1 - y0 - 2 * t, fl - low - 25.0)
    tools = [hollow, under, *cuts]
    if not light:
        dp = [(door0, fl + 60.0), (nose + 25.0, fl + 60.0), (nose + 25.0, low + 330.0), (x1 - 330.0, low + 330.0), (x1 - 150.0, belt - 60.0),
              (fx(up + 45) - 70.0, up + 45.0), (door0, up + 45.0)]
        if low + 330.0 > fl + 20.0:
            dp = [(door0, fl + 60.0), (x1 - 330.0, fl + 60.0), *dp[4:]]
        for sg, yw in ((1.0, y1), (-1.0, y0)):
            a, b = sorted((yw + sg * 2.0, yw - sg * 7.0))
            tools.append(g.cut(D.across(D.rounded(dp, 40.0), a, b), D.across(D.rounded(D.inset(dp, 9.0), 36.0), a - 1, b + 1)))
            # the step in the nose under the door
            a, b = sorted((yw + sg * 2.0, yw - sg * 150.0))
            tools.append(g.box(nose + 90.0, a, low + 60.0, x1 - 260.0 - nose - 90.0, b - a, min(190.0, fl - low - 140.0)))
    shell = K.largest(g.cut(body, *tools))
    K.put(car, Part("CARRIER CAB", shell, K.CAB_WHITE))
    for s in glass:
        K.put(car, Part("CARRIER CAB WINDOW", s, K.GLASS))
    # the front: a grille between the lamps
    gw, gh = 0.62 * (y1 - y0), min(0.55 * (belt - low - 120.0), 420.0)
    zc = low + 0.40 * (belt - low) + 40.0
    m = g.Frame((x1 - 1.0, 0.5 * (y0 + y1), zc), (0, 1, 0), (1, 0, 0))
    # it stands on the nose's flat front: the wall leans a few mm back towards the belt, the grille reaches into it
    pocket = g.xform(g.box(-gw / 2, -gh / 2, -30.0, gw, gh, 60.0), m)
    gr = g.cut(g.xform(g.fuse(grille(gw, gh, 24.0, 6, light), g.box(-gw / 2, -gh / 2, -8.0, gw, gh, 9.0)), m), g.common(body, pocket))
    K.put(car, Part("RADIATOR GRILLE", K.largest(gr), D.BLACK))
    if light:
        return
    _cab_inside(car, q, belt, door0, lk, t)
    # wipers on the screen, a mirror each side, the handles
    for sg in (-1, 1):
        blade = g.fuse(g.cyl(14.0, 16.0, (40.0, sg * 0.42 * hw, 1.0)),
                       g.xform(g.box(0, -5, 8, 0.52 * sl, 10, 7), g.T(40.0, sg * 0.42 * hw, 0) @ g.Rot((0, 0, 1), 18.0)),
                       g.xform(g.box(0.16 * sl, -4, 3, 0.52 * sl, 8, 8), g.T(40.0, sg * 0.42 * hw, 0) @ g.Rot((0, 0, 1), 18.0)))
        blade = g.cut(g.xform(blade, F @ g.T(0, 0, -21.0 + 7.5)), shell)
        K.put(car, Part("WINDSCREEN WIPER", K.largest(blade), D.BLACK))
    for sg, yw in ((1.0, y1), (-1.0, y0)):
        _mirror(car, fx(up) - 60.0, yw, sg, belt + 0.22 * H, 0.30 * H)
        y = yw
        h = g.fuse(g.box(door0 + 45.0, min(y, y + sg * 27.0), belt - 95.0, 26.0, 27.0, 24.0),
                   g.box(door0 + 205.0, min(y, y + sg * 27.0), belt - 95.0, 26.0, 27.0, 24.0),
                   g.box(door0 + 45.0, min(y + sg * 16.0, y + sg * 28.0), belt - 95.0, 186.0, 12.0, 24.0))
        K.put(car, Part("CAB DOOR HANDLE", h, D.BLACK))
    # beacons at the roof's rear corners, lower than the boom above it
    for part in beacon(80.0):
        for y in (y0 + 150.0, y1 - 150.0):
            K.put(car, part, g.T(x0 + 190.0, y, roof))


def _cab_inside(car, q, belt, door0, lk, t) -> None:
    x0, x1, y0, y1, fl = q["x0"], q["x1"], q["y0"], q["y1"], q["floor"] + t
    wide = y1 - y0
    # the dashboard with the wheel on its column
    xd = x1 - 330.0
    yd = y1 - 0.27 * wide if lk.wide_cab else 0.5 * (y0 + y1)
    dash = D.across(D.rounded([(xd, belt - 260.0), (x1 - 110.0, belt - 260.0), (x1 - 110.0, belt - 40.0), (xd + 60.0, belt - 30.0), (xd, belt - 90.0)], 25.0),
                    y0 + t, y1 - t)
    ax = K.unit((-0.62, 0, 0.78))
    c = np.array([xd - 110.0, yd, belt + 25.0])
    ring = g.xform(g.fuse(g.tube(235.0, 210.0, 22.0), g.box(-215, -18, 4, 430, 36, 12), g.box(-18, -215, 4, 36, 430, 12), g.cyl(45.0, 30.0, (0, 0, -8))),
                   g.on_axis(c, ax))
    col = g.rod(tuple(c), tuple(c - 330.0 * ax), 22.0)
    K.put(car, Part("DASHBOARD", K.one(dash, col, ring), D.BLACK))
    seat = g.fuse(g.box(-230, -200, 0, 430, 400, 250), D.across(D.round_rect(520, 130, 50.0, (0, 310)), -250, 250),
                  D.across(D.rounded([(-260, 300), (-150, 300), (-290, 960), (-380, 960)], 45.0), -240, 240),
                  D.across(D.rounded([(-292, 930), (-376, 930), (-405, 1130), (-325, 1130)][::-1], 30.0), -130, 130))
    s = Part("CAB SEAT", seat, D.SEAT)
    rows = [door0 + 420.0] + ([x0 + 480.0] if lk.crew_cab else [])
    ys = (y0 + 0.25 * wide, y1 - 0.25 * wide) if lk.wide_cab else (0.5 * (y0 + y1),)
    for x in rows:
        for y in ys:
            K.put(car, s, g.T(x, y, fl))


def _mirror(car, x, yw, sg, z, h) -> None:
    """A long mirror on two arms, the glass looking backwards; inside the outriggers' own width."""
    w = 190.0
    y = yw + sg * (70.0 + w / 2)
    a, b = sorted((yw, y))
    head = rbox(x - 10, x + 70, y - w / 2, y + w / 2, z - h / 2, z + h / 2, 32.0, "x")
    arms = [g.cyl(11.0, b - a, (x + 35.0, a, z + k * 0.38 * h), (0, 1, 0)) for k in (-1, 1)]
    K.put(car, Part("MIRROR", g.fuse(head, *arms), D.BLACK))
    K.put(car, Part("MIRROR FACE", rbox(x - 14, x - 10, y - w / 2 + 12, y + w / 2 - 12, z - h / 2 + 12, z + h / 2 - 12, 24.0, "x"), (0.75, 0.80, 0.85)))


def bonnet(car: Asm, c, p, lk: Look, light: bool) -> None:
    """The engine's bonnet: beside a half cab, else behind the cab where nothing of the upper works comes round."""
    W, deck = c.width, p["deck"]
    q = cab_place(c, p, lk)
    if not lk.wide_cab:
        x0, x1, y0, y1 = q["x0"] + 20.0, p["front"] - 160.0, -W / 2, q["y0"] - 25.0
        z0, z1 = q["floor"], deck + 0.30 * (p["cab_top"] - deck)
        nose = [(x0, z0), (q["nose"], z0), (q["nose"], q["low"]), (x1, q["low"]), (x1, z1 - 170.0), (x1 - 260.0, z1), (x0, z1)]
        s = D.across(nose if light else D.rounded(nose, [0, 0, 20, 25, 60, 90, 60]), y0, y1)
        if not light:
            s = trim(s, around(x0, x1, y0, y1, q["low"], z1, 90.0))
        _louvred(car, s, x0, q["nose"], y0, y1, z0, z1, light, sides=(-1.0,))
        gw, gh = 0.72 * (y1 - y0), 0.45 * (z1 - 170.0 - q["low"])
        m = g.Frame((x1 - 0.5, 0.5 * (y0 + y1), 0.5 * (q["low"] + z1 - 170.0)), (0, 1, 0), (1, 0, 0))
        K.put(car, Part("RADIATOR GRILLE", g.cut(g.xform(grille(gw, gh, 22.0, 5, light), m), s), D.BLACK))
        return
    x0, x1 = p["hood"]
    if x1 - x0 < 450.0:
        return
    z0, z1 = deck + 0.5, deck + min(0.52 * (p["cab_top"] - deck), 950.0)
    y0, y1 = -W / 2 + 70.0, W / 2 - 70.0
    s = soft_box(x0, x1, y0, y1, z0, z1, 85.0, light)
    _louvred(car, s, x0, x1, y0, y1, z0, z1, light)
    if light:
        return
    # the exhaust: an upright silencer with its bent tail pipe, lower than the boom
    xe, ye = x0 + 190.0, -W / 2 + 330.0
    top = min(p["cab_top"] - 120.0, z1 + 560.0)
    if top - z1 > 250.0:
        pipe = g.fuse(g.cyl(95.0, top - z1 - 160.0, (xe, ye, z1 + 0.5)), g.cyl(48.0, top - z1 - 60.0, (xe, ye, z1 + 0.5)),
                      g.sphere(50.0, (xe, ye, top - 60.0)), g.cyl(48.0, 150.0, (xe, ye, top - 60.0), (-1, 0, 0)))
        K.put(car, Part("EXHAUST PIPE", pipe, K.STEEL))


def _louvred(car, s, x0, x1, y0, y1, z0, z1, light, sides=(-1.0, 1.0), name="ENGINE BONNET", color=K.CARRIER_GREY) -> None:
    """A bonnet with louvres on its sides and a seam between its doors."""
    w = min(0.42 * (x1 - x0), 900.0)
    h = 0.50 * (z1 - z0)
    if not light:
        cuts = []
        for sg in sides:
            y = y1 if sg > 0 else y0
            a, b = sorted((y + sg * 2.0, y - sg * 6.0))
            cuts.append(g.box(0.5 * (x0 + x1) - 4.0, a, z0 + 60.0, 8.0, b - a, z1 - z0 - 160.0))
        s = g.cut(s, *cuts)
    K.put(car, Part(name, s, color))
    if w < 150.0 or h < 100.0:
        return
    gr = Part("VENT GRILLE", g.xform(grille(w, h, 16.0, 7, light), outside(0, 0, 0, 1.0)), D.BLACK)
    for sg in sides:
        for k in (0.26, 0.74):
            both_sides(car, gr, x0 + k * (x1 - x0), sg, y1 if sg > 0 else -y0, z0 + 0.47 * (z1 - z0))


def bumper(car: Asm, c, p, lk: Look, light: bool) -> None:
    W, front, r = c.width, p["front"], c.wheel_r
    z0, z1 = 0.62 * r, 1.30 * r
    x0 = front - 330.0
    if light:
        K.put(car, Part("FRONT BUMPER", g.box(front - 150.0, -W / 2, z0, 150.0, W, z1 - z0), K.CARRIER_GREY))
        return
    s = D.across(D.rounded([(x0, z0 + 90.0), (front - 60.0, z0), (front, z0 + 60.0), (front, z1 - 40.0), (front - 30.0, z1), (x0, z1)], [5, 40, 40, 20, 20, 5]),
                 -W / 2, W / 2)
    s = trim(s, around(x0 - 400.0, front, -W / 2, W / 2, z0, z1, 170.0))
    # its two arms, back under the cab to the chassis frame (its front end 750 mm back, 520 mm deep)
    xf, zf, fh = front - 750.0, p["deck"] - 520.0, frame_half(c)
    ya, zl = max(60.0, fh - 90.0), max(z1 - 170.0, z0 + 95.0)
    if zf >= z1 - 6.0:                                              # up to its underside
        arm = [(x0 + 20.0, zl), (x0 + 20.0, z1 - 6.0), (xf - 10.0, z1 - 6.0), (xf - 10.0, zf), (xf - 150.0, zf), (xf - 150.0, zl + 60.0), (xf - 90.0, zl)]
    else:                                                           # against its front
        arm = [(x0 + 20.0, zl), (x0 + 20.0, z1 - 6.0), (xf, z1 - 6.0), (xf, zl)]
    s = g.fuse(s, *[D.across(arm, y, y + 30.0) for y in (ya, -ya - 30.0)])
    zc = 0.5 * (z0 + z1) + 20.0
    h = min(0.42 * (z1 - z0), 170.0)
    lamps, cuts = [], []
    for sy in (-1, 1):
        for y, w in ((W / 2 - 330.0, 230.0), (W / 2 - 560.0, 150.0)):
            cuts.append(rbox(front - 70.0, front + 5.0, sy * y - w / 2, sy * y + w / 2, zc - h / 2, zc + h / 2, 24.0, "x"))
            lamps.append((rbox(front - 70.0, front - 40.0, sy * y - w / 2 + 1, sy * y + w / 2 - 1, zc - h / 2 + 1, zc + h / 2 - 1, 23.0, "x"),
                          rbox(front - 40.0, front - 6.0, sy * y - w / 2 + 5, sy * y + w / 2 - 5, zc - h / 2 + 5, zc + h / 2 - 5, 20.0, "x")))
    jaw = [g.box(front - 40.0, y, z0 + 90.0, 100.0, 24.0, 90.0) for y in (-62.0, 38.0)]
    K.put(car, Part("FRONT BUMPER", g.fuse(g.cut(s, *cuts), *jaw, g.cyl(20.0, 124.0, (front + 25.0, -62.0, z0 + 135.0), (0, 1, 0))), K.CARRIER_GREY))
    for back, lens in lamps:
        K.put(car, Part("HEADLAMP", back, D.BLACK))
        K.put(car, Part("HEADLAMP LENS", lens, D.LENS))


def boom_rest(car: Asm, c, p, light: bool) -> None:
    """The stand the boom lies on when the crane travels: between the bonnet and the cab, a rubber pad 8 mm under the
    boom, no lips (the boom slews over it)."""
    x0, x1 = p["hood"]
    zb = p["zp"] - 8.0
    # right behind the bonnet (without one: the cab), else as far back as the deck between the outrigger boxes and the
    # upper works' swing leave room
    x = (x0 if x1 - x0 >= 450.0 else x1) - 150.0
    while not any(a < x - 90 and x + 90 < b for a, b in p["deck_spans"]):
        x -= 25.0
        if x - 100.0 < p["swing"]:
            return
    if x - 100.0 < p["swing"]:
        return
    deck = p["deck"]
    hw = min(0.36 * c.boom_w, 330.0)
    foot = min(0.40 * c.width, hw + 330.0)
    bar = 90.0
    legs = [g.beam((x, sy * foot, deck + 10.0), (x, sy * hw * 0.8, zb - 120.0), bar, bar) for sy in (-1, 1)]
    s = K.one(g.box(x - 60, -hw, zb - 150.0, 120, 2 * hw, 110.0), *legs, *[g.box(x - 85, sy * foot - 85, deck, 170, 170, 20.0) for sy in (-1, 1)],
              g.box(x - 30, -0.8 * foot, deck + 0.40 * (zb - deck), 60, 1.6 * foot, 70.0))
    s = g.cut(s, g.box(x - 500, -2000, deck - 500.0, 1000, 4000, 500.0))
    p["rest_x"] = x
    K.put(car, Part("BOOM REST", s, K.CARRIER_GREY))
    K.put(car, Part("BOOM REST PAD", g.box(x - 55, -hw + 10, zb - 40.0, 110, 2 * hw - 20, 40.0), D.BLACK))


def deck_gear(car: Asm, c, p, lk: Look, light: bool) -> None:
    """What the crane carries along on its deck, between the upper works' swing and the boom's rest (task 0807b): in blocks
    along both sides, as many as fit, a way to walk between them; all of it lower than the boom."""
    a = p["swing"] + 40.0
    b = min(p.get("rest_x", p["hood"][0]) - 130.0, p["cab_x0"] - 60.0)
    if "rest_x" not in p:
        b = min(b, p["hood"][0] - 60.0)
    deck, gap = p["deck"] + 0.5, 90.0
    high = min(920.0, p["zp"] - c.boom_h / 2 - deck - 300.0)
    y0, y1 = 170.0, c.width / 2 - 45.0
    deep = y1 - y0
    if high < 420.0 or deep < 620.0:
        return
    gear = S.duty(c.rated)                                          # bigger crane: thicker slings, shackles and mats, fewer of them
    f = min(1.0, max(0.0, math.log(max(c.rated, 1.0) / 40.0) / math.log(500.0 / 40.0)))      # 0 at 40 t … 1 at 500 t
    size = min(520.0 + 340.0 * f, high - 60.0)                      # an outrigger mat
    mt, plank = 50.0 + 50.0 * f, 80.0 + 80.0 * f
    rack = max(440.0, 2 * (25.0 + 70.0 + max(q.width for q in gear.slings) + 10.0))       # the sling frame's depth
    chest_d, tall = 480.0 + 160.0 * f, min(460.0 + 260.0 * f, high)

    def beside(x, d, side):
        """Outrigger mats behind a rack of this depth, as many as fit."""
        n = min(4, int((deep - d - 60.0 - 38.0) // (mt + 14.0)))
        if n >= 1:
            S.put(car, S.outrigger_mats(size, n, light, mt), x, y1 - d - 60.0 - (n * (mt + 14.0) + 38.0) / 2, deck, side)

    def slings(x, l, side):
        S.put(car, S.sling_frame(l, rack, high, light, gear), x, y1 - rack / 2, deck, side)
        beside(x, rack, side)

    def shackles(x, l, side):
        d = max(400.0, 2 * (2.95 * gear.shackles[0] + 20.0))
        S.put(car, S.shackle_rack(l, d, high, light, gear), x, y1 - d / 2, deck, side)
        beside(x, d, side)

    def wood(x, l, side):
        d = min(deep, 1000.0 + 200.0 * f)
        S.put(car, S.wooden_mats(l, d, max(1, min(4, int((high - 60.0) // (plank + 45.0)))), light, plank), x, y1 - d / 2, deck, side)

    def box(x, l, side):
        S.put(car, S.chest(l - 30.0, chest_d, tall, light), x, y1 - chest_d / 2 - 2.0, deck, side)
        if deep - chest_d - 20.0 > 400.0:                          # behind it: cones and jerrycans
            S.put(car, S.cones(4, min(520.0, high - 130.0), light), x - l / 2 + 210.0, y1 - chest_d - 220.0, deck, side)
            if l > 850.0:
                S.put(car, S.jerrycans(2, light), x + l / 2 - 225.0, y1 - chest_d - 220.0, deck, side)

    second = shackles if gear.heavy else slings
    for side, plan in ((-1.0, ((slings, 1180.0), (second, 1180.0), (box, 950.0))), (1.0, ((wood, 1000.0), (box, 950.0), (wood, 1000.0)))):
        x, free = b, b - a
        for make, l in plan:                                       # from the rest back towards the upper works
            l = min(l, free)
            if l < 0.72 * (1180.0 if make in (slings, shackles) else 950.0):
                break
            make(x - l / 2, l, side)
            x -= l + gap
            free -= l + gap


def cab_gear(car: Asm, c, p, lk: Look, light: bool) -> None:
    """Two air horns on the driver's cab, low enough for the boom to pass."""
    q = cab_place(c, p, lk)
    if light:
        return
    S.put(car, S.horns(), q["x0"] + 0.42 * (q["x1"] - q["x0"]), 0.5 * (q["y0"] + q["y1"]) + 0.32 * (q["y1"] - q["y0"]), q["roof"] + 0.3)


# ---------------------------------------------------------------------------------------------------------------------
# outriggers

def outriggers(root: Asm, c, p, light: bool) -> None:
    """Four beams of two stages with their jacks; sub-assemblies and places as the joints of ``classes`` want them."""
    W = c.width
    bw, bh = p["beam_w"], beam_h(c, p)
    zc, pad_in, z_pad, pr = p["beam_z"], p["pad_in"], p["pad_z0"], C.mobile_pad_r(c)
    gap, wall = K.BOX_GAP, 0.08 * bw
    half = W / 2
    s1 = W - 160.0
    w2, h2 = bw - 2 * wall - 2 * gap, bh - 2 * wall - 2 * gap
    jr = min(0.45 * pr, pad_in - (half + 30.0) - 20.0)
    th = 0.12 * pr
    bottom = max(zc - bh / 2 - 150.0, z_pad + th + 45.0)            # the jack housing's lower end
    top = zc + bh / 2 + 200.0
    ri = 0.80 * jr
    rod_r = ri - 4.0
    # stripes on the housing's outer face: drawn once for the left side
    hs = min(0.52 * (top - bottom), 460.0)
    ws = 1.25 * jr
    m = outside(0.0, bottom + 0.30 * (top - bottom), pad_in + jr, 1.0) @ g.T(-ws / 2, 0, 0)
    marks = [] if light else [Part("OUTRIGGER WARNING PLATE", g.xform(g.box(0, 0, 0, ws, hs, 2.5), m), D.YELLOW),
                              Part("WARNING LABEL", g.xform(D.stripe_box(ws, hs, 1.5, 0.75 * ws), m @ g.T(0, 0, 2.5)), D.BLACK)]
    for fr, xb in zip("FR", p["out_x"]):
        for side in "LR":
            sy = 1.0 if side == "L" else -1.0
            x = xb + (0.5 if side == "L" else -0.5) * bw
            a1 = Asm(f"OUTRIGGER BEAM {fr}{side}.ASM")
            K.put(root, a1)
            yo = sy * (half + 30.0)
            y0, y1 = sorted((yo - sy * s1, yo))
            s = g.box(x - bw / 2, y0, zc - bh / 2, bw, y1 - y0, bh)
            if not light:                                          # a collar round its mouth, outside the box
                e = 22.0
                ya, yb = sorted((sy * (half + 3.0), yo))
                s = g.fuse(s, g.box(x - bw / 2 - e, ya, zc - bh / 2 - e, bw + 2 * e, yb - ya, bh + 2 * e))
            s = g.cut(s, g.box(x - bw / 2 + wall, y0 - 10, zc - bh / 2 + wall, bw - 2 * wall, y1 - y0 + 20, bh - 2 * wall))
            K.put(a1, Part(f"OUTRIGGER BEAM {fr}{side}", s, K.CARRIER_GREY))
            a2 = Asm(f"OUTRIGGER BEAM {fr}{side} 2.ASM")
            K.put(a1, a2)
            yi = yo - sy * (s1 - 2 * wall - 60.0)
            ya, yb = sorted((yi, sy * pad_in))
            arm = g.box(x - w2 / 2, ya, zc - h2 / 2, w2, yb - ya, h2)
            ax = (x, sy * pad_in)
            if light:
                hous = g.cyl(jr, top - bottom, (*ax, bottom))
            else:
                # a square housing with round corners, a ring at its foot, a cap with the hose's port on top
                hous = g.fuse(g.prism(D.round_rect(2 * jr, 2 * jr, 0.45 * jr, ax), top - bottom - 30.0, g.T(0, 0, bottom + 15.0)),
                              g.cyl(jr, 40.0, (*ax, bottom)), g.cyl(0.86 * jr, 22.0, (*ax, top - 22.0)),
                              g.cyl(0.18 * jr, 45.0, (ax[0] + 0.4 * jr, ax[1], top - 10.0)))
            zb = min(bottom, zc - h2 / 2) - 1.0
            bore = g.cyl(ri, top - 40.0 - zb, (*ax, zb))
            K.put(a2, Part(f"OUTRIGGER BEAM {fr}{side} STAGE 2", g.cut(g.fuse(arm, hous), bore), K.CARRIER_GREY))
            for part in marks:
                both_sides(a2, part, x, sy)
            leg = Asm(f"JACK {fr}{side}.ASM")
            K.put(a2, leg)
            z_rod = z_pad + th
            rod_top = max(bottom + 0.8 * bh, bottom + z_pad + 100.0)
            rod_top = min(rod_top, top - 45.0)
            K.put(leg, Part(f"JACK {fr}{side}", g.cyl(rod_r, rod_top - z_rod, (*ax, z_rod)), K.CHROME))
            if light:
                pad = g.cyl(pr, th, (*ax, z_pad))
            else:                                                  # a dished foot with ribs and a socket round the rod
                hub = min(rod_r + 0.13 * pr, 0.7 * pr)
                h = max(8.0, min(0.16 * pr, bottom - z_rod - 12.0))
                pad = [g.revolve([(0, 0), (pr - 6, 0), (pr, 6), (pr, 0.45 * th), (pr - 5, 0.55 * th), (hub + 0.1 * pr, th), (0, th)], (*ax, z_pad)),
                       g.tube(hub, rod_r + 0.6, h + 1.0, (*ax, z_rod - 1.0))]
                pad = K.one(*pad)
            K.put(leg, Part(f"JACK PAD {fr}{side}", pad, K.PAD_ORANGE))


def build(root: Asm, c, p, lk: Look, light: bool = False) -> Asm:
    """CARRIER.ASM and the four outriggers, added to ``root``."""
    car = Asm("CARRIER.ASM")
    K.put(root, car)
    q = cab_place(c, p, lk)
    p["cab_x0"] = q["x0"]
    # what the upper works sweep: nothing on the carrier stands higher than the deck inside it
    l_cw = 0.45 * c.cw_x + 600.0
    p["swing"] = max(math.hypot(c.cw_x + l_cw / 2, c.width / 2 - 150.0), p["xp"] + 0.40 * c.L0 + 400.0) + 60.0
    x1 = q["x0"] - 40.0
    p["hood"] = (max(p["swing"] + 250.0, x1 - (1500.0 if lk.size < 3 else 2100.0)), x1)
    chassis(car, c, p, light)
    axles(car, c, p, light)
    side_boxes(car, c, p, light)
    driver_cab(car, c, p, lk, light)
    bonnet(car, c, p, lk, light)
    bumper(car, c, p, lk, light)
    boom_rest(car, c, p, light)
    deck_gear(car, c, p, lk, light)
    cab_gear(car, c, p, lk, light)
    outriggers(root, c, p, light)
    return car
