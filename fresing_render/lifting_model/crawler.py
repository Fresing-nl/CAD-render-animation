"""Crawler lattice-boom crane CC-100 … CC-1600 (task 0191; drawn in detail in task 0807c): the STEP assembly of a class.

Tree (sub-assembly names = what the rig's joints move; ``classes.crawler_layout`` has every point)::

    CC-300
      CRANE.ASM                 (Travel) everything that drives along
        LOWER WORKS.ASM         carbody, track frames, rollers, sprockets, idlers, TRACK LINK L/R, TRACK SHOE L/R (the
                                app's tracks run them on Travel)
        UPPER WORKS.ASM         (Slew) turntable, frame, cab, machinery house, winches, gantry, COUNTERWEIGHT.ASM
          LATTICE BOOM.ASM      (Luff) base section, inserts, head section, head with its sheaves [, jib strut]
            [LUFFING JIB.ASM]   (Jib) on the boom head: built like the boom
              HOOK SWING.ASM > [HOOK SWING 2.ASM >] hoist rope, its fixed end + HOOK BLOCK.ASM
      BOOM PENDANT BAR/ROD L/R, [JIB PENDANT BAR/ROD L/R]   (top level: the app's cylinders keep them on their pins)

The pendants stand for the boom's luffing gear: "BAR" = the ropes from the gantry to their spreader, "ROD" = the string of
pendant bars from there to the boom's tip, which slides between the ropes as the boom luffs.

The hoist drum is not in the model: the app draws it with its rope (``equipment.reeving``); the winch frame stands
round its place. ``light=True``: the same outside sizes with few triangles (far away, the 3D page).
"""

from __future__ import annotations

import math

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import classes as C
from . import common as K
from . import details as D
from . import extras as EX
from . import hooks as H
from . import lattice as X

Y = np.array([0.0, 1.0, 0.0])
YELLOW, GREY, WHITE, STEEL = K.BOOM_YELLOW, K.CARRIER_GREY, K.CAB_WHITE, K.STEEL
DECK_GREY = (0.24, 0.25, 0.26)


# ---------------------------------------------------------------------------------------------------------------------
# tracks

def _link_shapes(pp: float, hh: float, s: float, sw: float):
    """Inner and outer chain link (local: origin between its two pins, x along pin -> pin, y across, z outward)."""
    pr = 0.16 * pp                                       # pin radius
    t = 0.06 * sw                                        # plate thickness

    def plates(y0, y1, holes):
        # straight plates (round ends cost ~half the track's triangles); the hinges stay round
        L = 1.25 * pp if holes else pp + 1.6 * pr
        sh = g.box(-L / 2, y0, -hh, L, y1 - y0, 2 * hh)
        if holes:
            sh = g.cut(sh, g.cyl(pr + 1, 4 * s, (-pp / 2, -2 * s, 0), (0, 1, 0)),
                       g.cyl(pr + 1, 4 * s, (pp / 2, -2 * s, 0), (0, 1, 0)))
        return sh
    bush = [g.cut(g.cyl(pr + 0.45 * pr, 2 * (s - t), (x, -(s - t), 0), (0, 1, 0)),
                  g.cyl(pr + 1, 2 * s, (x, -s, 0), (0, 1, 0))) for x in (-pp / 2, pp / 2)]
    inner = g.fuse(plates(-s, -(s - t), True), plates(s - t, s, True), *bush)
    outer = g.fuse(plates(-(s + 1.1 * t), -(s + 0.1 * t), False), plates(s + 0.1 * t, s + 1.1 * t, False),
                   g.cyl(pr, 2 * (s + 1.1 * t), (-pp / 2, -(s + 1.1 * t), 0), (0, 1, 0)),
                   g.cyl(pr, 2 * (s + 1.1 * t), (pp / 2, -(s + 1.1 * t), 0), (0, 1, 0)))
    return inner, outer, pr


def _shoe_shape(pp: float, hh: float, sw: float, st: float, light: bool = False):
    """A track shoe: a plate with sloped edges and two grousers, its corners cut."""
    e, t = pp / 2 - 6.0, 0.6 * st
    w = 0.10 * pp
    prof = [(-e, hh), (e, hh), (e, hh + 0.55 * t), (e - 0.05 * pp, hh + t), (0.27 * pp + w, hh + t), (0.27 * pp, hh + st),
            (0.27 * pp - w, hh + st), (0.27 * pp - 1.6 * w, hh + t), (-0.27 * pp + 1.6 * w, hh + t), (-0.27 * pp + w, hh + st),
            (-0.27 * pp, hh + st), (-0.27 * pp - w, hh + t), (-e + 0.05 * pp, hh + t), (-e, hh + 0.55 * t)]
    s = D.across(prof, -sw / 2, sw / 2)
    if light:
        return s
    c = min(0.05 * sw, 0.35 * e)
    outline = [(-e, -sw / 2 + c), (-e + c, -sw / 2), (e - c, -sw / 2), (e, -sw / 2 + c), (e, sw / 2 - c), (e - c, sw / 2),
               (-e + c, sw / 2), (-e, sw / 2 - c)]
    return g.common(s, g.polygon_prism(outline, st + 2.0, g.T(0, 0, hh - 1.0)))


def _wheel(R: float, nt: int, pr: float, sw: float, bore: float, teeth: bool, light: bool):
    """The drive sprocket (its teeth between the chain's bushes) or the idler (a smooth rim under them), about y."""
    half = 0.15 * sw
    rim = R - 1.45 * pr - 10.0
    hub = 0.32 * R
    if light:
        s = g.fuse(g.cyl(rim, 2 * half, (0, -half, 0), (0, 1, 0)), g.cyl(hub, 0.76 * sw, (0, -0.38 * sw, 0), (0, 1, 0)))
        return g.cut(s, g.cyl(bore, sw, (0, -sw / 2, 0), (0, 1, 0)))
    lip = 0.17 * R
    prof = [(0, -0.38 * sw), (hub, -0.38 * sw), (hub, -0.45 * half), (rim - lip, -0.45 * half), (rim - lip, -half), (rim, -half),
            (rim, half), (rim - lip, half), (rim - lip, 0.45 * half), (hub, 0.45 * half), (hub, 0.38 * sw), (0, 0.38 * sw)]
    s = g.revolve(prof, (0, 0, 0), (0, 1, 0))
    if teeth:
        ring = g.cyl(R + 0.25 * pr, 1.3 * half, (0, -0.65 * half, 0), (0, 1, 0))
        rp = 1.45 * pr + 7.0
        pockets = [g.cyl(rp, 2 * half, (R * math.cos(a), -half, R * math.sin(a)), (0, 1, 0))
                   for a in (math.pi / 2 + 2 * math.pi * k / nt for k in range(nt))]
        s = g.fuse(s, g.cut(ring, *pockets))
    rc = 0.5 * (hub + rim - lip)
    rh = 0.30 * (rim - lip - hub)
    holes = [g.cyl(rh, sw, (rc * math.cos(a), -sw / 2, rc * math.sin(a)), (0, 1, 0)) for a in (math.pi / 3 * k for k in range(6))]
    return g.cut(s, g.cyl(bore, sw, (0, -sw / 2, 0), (0, 1, 0)), *(holes if rh > 12.0 else []))


def _track_frame(sw: float, R: float, a: float, free: float, shaft_r: float, re: float, z0: float, z1: float, light: bool) -> Part:
    """A track's frame (the same one left and right; the shafts' height is z = 0): two side plates with the shafts in
    them, a box between them over the rollers (z0 .. z1, from -free to free)."""
    yi, yo, t = 0.41 * sw, 0.47 * sw, 0.018 * sw
    plate = D.hull((-a, 0), re, (a, 0), re)
    shapes = [g.box(-free, -yi - 5.0, z0, 2 * free, 2 * yi + 10.0, z1 - z0)]
    shapes += [D.across(plate, min(q * yi, q * yo), max(q * yi, q * yo)) for q in (-1, 1)]
    if not light:
        for q in (-1, 1):                                # a boss round each shaft, rails and ribs on each plate
            y0 = q * yo - (5.0 if q > 0 else t)
            shapes += [g.cyl(0.30 * R, t + 5.0, (x, q * (yo - 5.0), 0), (0, q, 0)) for x in (-a, a)]
            shapes += [g.box(-a + 0.45 * R, y0, z - 0.05 * R, 2 * a - 0.9 * R, t + 5.0, 0.10 * R) for z in (-0.72 * re, 0.72 * re)]
            n = max(2, min(6, int(2 * a / (2.2 * R))))
            shapes += [g.box(-a + 0.6 * R + (2 * a - 1.2 * R) * k / n - 0.03 * R, y0, -0.72 * re, 0.06 * R, t + 5.0, 1.44 * re)
                       for k in range(n + 1)]
    bores = [g.cyl(shaft_r + 1.0, 1.2 * sw, (x, -0.6 * sw, 0), (0, 1, 0)) for x in (-a, a)]
    return Part("TRACK FRAME", g.cut(K.one(*shapes), *bores), GREY)


def _track(lower: Asm, kit: K.Kit, c: C.Crawler, tr: dict, side: str, yc: float, light: bool) -> None:
    pp, hh, R, a, zs = c.pitch, tr["hh"], tr["R"], tr["a"], tr["zs"]
    sw = c.shoe_w
    s = 0.32 * sw
    # each side its own shapes: the STEP writer gives one shape one name (the left links would be called "R")
    inner, outer, pr = _link_shapes(pp, hh, s, sw)
    li = Part(f"TRACK LINK {side}", inner, K.TRACK_DARK)
    lo = Part(f"TRACK LINK {side}", outer, K.TRACK_DARK)
    shoe = Part(f"TRACK SHOE {side}", _shoe_shape(pp, hh, sw, tr["shoe_t"], light), K.TRACK_DARK)
    pins = tr["pins"]
    n = len(pins)
    for k in range(n):
        p0, p1 = np.array(pins[k]), np.array(pins[(k + 1) % n])
        mid = (p0 + p1) / 2
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
        o = np.array([-d[1], d[0]])
        ref = np.array([max(-a, min(a, mid[0])), zs])
        if (mid - ref) @ o < 0:
            o = -o
        M = g.Frame((mid[0], yc, mid[1]), (d[0], 0.0, d[1]), (o[0], 0.0, o[1]))
        K.put(lower, li if k % 2 == 0 else lo, M)
        K.put(lower, shoe, M)
    shaft_r = 0.12 * R
    for name, x, teeth in (("DRIVE SPROCKET", -a, True), ("IDLER", a, False)):
        w = _wheel(R, c.teeth, pr, sw, shaft_r + 2.0, teeth, light)
        K.put(lower, Part(f"{name} {side}", g.xform(w, g.T(x, yc, zs)), STEEL))
    # rollers: the frame stands on the chain's bottom run and carries its top run
    r_b, r_t = 0.26 * R, 0.20 * R
    z_b, z_t = zs - R + hh + 3.0 + r_b, zs + R - hh - 3.0 - r_t

    def roller(r):
        w, v = 0.395 * sw, 0.225 * sw
        if light:
            return g.cyl(r, 2 * w, (0, -w, 0), (0, 1, 0))
        return g.revolve([(0, -w), (r, -w), (r, -v), (0.72 * r, -v), (0.72 * r, v), (r, v), (r, w), (0, w)], (0, 0, 0), (0, 1, 0))
    slot = R + 0.35 * hh + 40.0                          # room round a wheel
    free = a - slot                                      # the frame's middle, between the wheels
    near = math.sqrt(max(0.0, (R + 0.25 * pr + r_b + 10.0) ** 2 - (R - hh - 3.0 - r_b) ** 2))     # clear of the sprocket's teeth
    x_b = max(a - max(0.75 * R + r_b, near), 1.1 * r_b)
    n_b = max(2, int((2 * x_b + 2 * r_b) // (2.35 * r_b)))
    xs = np.linspace(-x_b, x_b, max(2, min(n_b, 12)))
    rp = kit.get("roller", lambda: Part("TRACK ROLLER", roller(r_b), K.TRACK_DARK))
    for x in xs:
        K.put(lower, rp, g.T(float(x), yc, z_b))
    tp = kit.get("top roller", lambda: Part("TOP ROLLER", roller(r_t), K.TRACK_DARK))
    for x in (-0.42 * free, 0.42 * free) if free > 2.6 * r_t else (0.0,):
        K.put(lower, tp, g.T(x, yc, z_t))
    frame = kit.get("frame", lambda: _track_frame(sw, R, a, free, shaft_r, R - hh - 3.0 - 0.9 * r_b, z_b + r_b + 10.0 - zs,
                                                  z_t - r_t - 10.0 - zs, light))
    K.put(lower, frame, g.T(0, yc, zs))
    shaft = kit.get("shaft", lambda: Part("SPROCKET SHAFT", g.cyl(shaft_r, 0.98 * sw, (0, -0.49 * sw, 0), (0, 1, 0)), STEEL))
    for x in (-a, a):
        K.put(lower, shaft, g.T(x, yc, zs))
    # the travel drive on the inner side, at the sprocket
    q = -1.0 if yc > 0 else 1.0
    y0, Ld = yc + q * 0.495 * sw, 0.34 * sw
    rd = 0.42 * R
    if light:
        drive = g.cyl(rd, Ld, (-a, y0, zs), (0, q, 0))
    else:
        M = g.Frame((-a, y0, zs), (1, 0, 0), (0, q, 0))
        drive = g.xform(g.revolve([(0, 0), (rd, 0), (rd, 0.12 * Ld), (0.86 * rd, 0.16 * Ld), (0.86 * rd, 0.42 * Ld), (0.62 * rd, 0.50 * Ld),
                                   (0.62 * rd, 0.62 * Ld), (0.46 * rd, 0.64 * Ld), (0.46 * rd, 0.94 * Ld), (0.40 * rd, Ld), (0, Ld)],
                                  (0, 0, 0), (0, 0, 1)), M)
        bolts = [g.prism(D.hex_profile(0.11 * rd), 0.08 * rd, M @ g.T(0.925 * rd * math.cos(t), 0.925 * rd * math.sin(t), 0.12 * Ld - 0.5))
                 for t in (math.pi / 6 * k for k in range(12))]
        drive = g.fuse(drive, *bolts)
    K.put(lower, Part("TRAVEL DRIVE", drive, K.COUNTERWEIGHT))


def _ring(r: float, z: float, h: float, light: bool):
    """The slewing ring: an outer ring with its circle of bolts, a step, the inner ring over it."""
    if light:
        return g.cyl(r, h, (0, 0, z))
    s = g.revolve([(0, z), (r, z), (r, z + 0.55 * h), (0.93 * r, z + 0.60 * h), (0.93 * r, z + h), (0, z + h)])
    n = 36
    rb = 0.965 * r
    d = min(0.60 * h, 0.05 * r)
    return g.fuse(s, *[g.prism(D.hex_profile(d), 0.6 * d, g.T(rb * math.cos(t), rb * math.sin(t), z + 0.55 * h - 0.5))
                       for t in (2 * math.pi * (k + 0.5) / n for k in range(n))])


def _lower(low: Asm, c: C.Crawler, tr: dict, top: float, light: bool) -> None:
    kit = K.Kit()
    for side, yc in (("L", c.gauge / 2), ("R", -c.gauge / 2)):
        _track(low, kit, c, tr, side, yc, light)
    sw, zs, R, hh, contact = c.shoe_w, tr["zs"], tr["R"], tr["hh"], tr["contact"]
    fz = R - hh - 0.25 * c.pitch
    inner_y = c.gauge / 2 - sw / 2 - 40.0
    x0, z0 = 0.30 * contact, zs - fz + 1.0
    # the middle box, its corners cut, over two cross beams that get lower towards the track frames
    cut = min(0.35 * inner_y, 0.35 * x0)
    out = [(-x0 + cut, -inner_y), (x0 - cut, -inner_y), (x0, -inner_y + cut), (x0, inner_y - cut), (x0 - cut, inner_y),
           (-x0 + cut, inner_y), (-x0, inner_y - cut), (-x0, -inner_y + cut)]
    if light:
        out = [(-x0, -inner_y), (x0, -inner_y), (x0, inner_y), (-x0, inner_y)]
    body = g.polygon_prism(out, top - z0, g.T(0, 0, z0))
    ye = c.gauge / 2 - 0.49 * sw                          # the frames' inner plates
    hz = 0.52 * (R - hh)
    beams = []
    for x in (-0.20 * contact, 0.20 * contact):
        beams.append(g.box(x - 0.075 * contact, -ye, zs - hz, 0.15 * contact, 2 * ye, 2 * hz))
        if not light:                                    # a lip where the beam is bolted to the frame
            beams += [g.box(x - 0.085 * contact, min(q * ye, q * (ye - 30.0)), zs - 1.08 * hz, 0.17 * contact, 30.0, 2.16 * hz) for q in (-1, 1)]
    K.put(low, Part("CARBODY", K.one(body, *beams), GREY))
    EX.on_carbody(low, c, x0, inner_y - cut if not light else inner_y, z0, top, light)
    n = max(2, min(6, int(2 * tr["a"] / (2.2 * R))))       # a step on the frames' ribs next to the ends (``_track_frame``)
    EX.on_tracks(low, c, c.gauge / 2 + 0.488 * sw, zs, tr["a"] - 0.6 * R - (2 * tr["a"] - 1.2 * R) / n, light)
    K.put(low, Part("SLEWING RING", _ring(min(0.26 * c.gauge, inner_y - 10.0), top, 60.0, light), STEEL))


# ---------------------------------------------------------------------------------------------------------------------
# upper works

def _reach(pivot, barrel_pin, rod_pin, rng, down) -> float:
    """The smallest angle (deg) between a pendant and the direction ``down`` its fork stands in, over a joint's range."""
    pv, b, r = (np.asarray(v, float) for v in (pivot, barrel_pin, rod_pin))
    down = K.unit(down)
    best = 180.0
    for a in np.linspace(rng[0], rng[1], 25):
        d = K.unit((C.about(pv, C.LUFF_AXIS, a) @ np.r_[r, 1.0])[:3] - b)
        best = min(best, math.degrees(math.acos(max(-1.0, min(1.0, float(d @ down))))))
    return best


def _fork_depth(angle: float, half: float, r: float) -> float:
    """How far under a pin the post's top must stay so that a bar (radius r) at ``angle`` from the post never touches it
    (``half`` = half the post's depth)."""
    a = math.radians(max(8.0, min(172.0, angle)))
    return max(r + 15.0, (half * math.cos(a) + r) / math.sin(a) + 15.0)


def pendant_parts(names, b, r, fit: dict, light: bool = False) -> tuple:
    """A pendant between its pins (axes along y): the luffing ropes from the pin ``b`` to a spreader, and the string of
    flat pendant bars that slides between them, on the pin ``r``. Two Parts, one solid each."""
    b, r = np.asarray(b, float), np.asarray(r, float)
    d = K.unit(r - b)
    q = fit["rod_r"]
    M = g.Frame(b, d, np.cross(d, Y))                       # local x along the pendant, y across
    ew = 1.6 * q
    gap = 3.4 * q + 60.0                                    # the bars' end stays this far from the ropes' pin
    Lb = gap + fit["stroke"] + 5.0 * q + 60.0               # the ropes: as long as the bars slide, and a little
    Lr = fit["cad"] - gap - (fit["cad"] - fit["dmin"])      # the bars: their end at ``gap`` when the pendant is shortest
    bore = 0.45 * q
    hy, hz = 0.35 * q, 0.75 * q                             # half a bar's thickness and height
    # ropes: an eye, a yoke, four ropes, the spreader the bars run through
    eye = D.across(X.eye(0, 0, 1.3 * q, 2.0 * q), -ew / 2, ew / 2)
    yoke = g.box(1.6 * q, -1.45 * q, -0.95 * q, 1.2 * q, 2.9 * q, 1.9 * q)
    end = g.cut(g.box(Lb - 1.4 * q, -1.5 * q, -1.5 * q, 1.4 * q, 3.0 * q, 3.0 * q), g.box(Lb - 3 * q, -0.80 * q, -1.22 * q, 6 * q, 1.6 * q, 2.44 * q))
    ropes = [X.bar((2.4 * q, sy * 1.17 * q, sz * 0.5 * q), (Lb - 1.0 * q, sy * 1.17 * q, sz * 0.5 * q), 0.19 * q, light)
             for sy in (-1, 1) for sz in (-1, 1)]
    bar = g.cut(K.one(yoke, eye, *ropes, end), g.cyl(bore, 4 * q, (0, -2 * q, 0), (0, 1, 0)))
    # bars: measured back from their pin
    D0 = fit["cad"]
    shapes = [D.across(X.eye(D0, 0, 1.25 * q, -2.6 * q), -ew / 2, ew / 2),
              g.box(D0 - Lr, -hy, -hz, Lr - 1.5 * q, 2 * hy, 2 * hz)]
    if not light:
        inside = fit["stroke"] + 8.0 * q                    # no joint where the bars run through the spreader
        free = Lr - inside - 6.0 * q
        n = max(0, int(free // 9000.0))
        for k in range(1, n + 1):
            x = D0 - 6.0 * q - free * k / (n + 1)
            shapes += [D.across(D.hull((x - 1.1 * q, 0), 1.05 * q, (x + 1.1 * q, 0), 1.05 * q), -0.55 * q, 0.55 * q)]
            shapes += [g.cyl(0.42 * q, 1.5 * q, (x + sx * 1.1 * q, -0.75 * q, 0), (0, 1, 0)) for sx in (-1, 1)]
    rod = g.cut(K.one(shapes[1], shapes[0], *shapes[2:]), g.cyl(bore, 4 * q, (D0, -2 * q, 0), (0, 1, 0)))
    return Part(names[0], g.xform(bar, M), K.ROPE), Part(names[1], g.xform(rod, M), YELLOW)


def drum_size(c: C.Crawler, L) -> tuple:
    """The hoist drum as the app draws it (``blender/lifting_rope._drum``), full of rope: (x, z of its axle, the flanges'
    radius, half its width with the spokes), mm."""
    x, z, _r = L.pts["winch"]
    return x, z, L.pts["winch_full"], L.pts["winch_side"] + 0.5 * L.pts["winch_w"] + 55.0


def _rail(points, light: bool) -> Part:
    """The kit's handrail along ``points``. Its many round joints now and then come out with a fault that depends on the
    direction only (rounding): then it is made turned a quarter and turned back."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    first = None
    for turn in (0.0, 90.0, 180.0, 270.0):
        M = g.Rot((0, 0, 1), turn)
        part, = D.handrail([tuple((M @ np.r_[np.asarray(q, float), 1.0])[:3]) for q in points], every=2200.0, light=light)
        shape = part.shape if light else X.slim(part.shape)
        shape = g.xform(shape, np.linalg.inv(M)) if turn else shape
        first = first or Part(part.name, shape, part.color)
        if light or BRepCheck_Analyzer(shape).IsValid():
            return Part(part.name, shape, part.color)
    return first


def _house(up: Asm, x0: float, x1: float, hy: float, z0: float, h: float, light: bool, dy: float = 0.0,
           size: int = 1) -> None:
    """The machinery house: a chamfered body under a roof with an overhang, doors, louvres, exhaust; ``dy``: its middle,
    ``size``: the crane's size class (``extras.tier``)."""
    c = 0.05 * h
    M0 = g.T(0, dy, 0)
    body = g.polygon_prism([(-hy, 0), (hy, 0), (hy, h - c), (hy - c, h), (-hy + c, h), (-hy, h - c)], x1 - x0,
                           g.Frame((x0, 0, z0), (0, 1, 0), (1, 0, 0)))
    if light:
        K.put(up, Part("MACHINERY HOUSE", body, WHITE), M0)
        return
    L = x1 - x0
    n = max(1, int(round(L / 1100.0)))
    w = L / n
    grooves = []
    m = min(70.0, 0.08 * w)
    for sg in (-1, 1):
        for k in range(n):                               # a door per bay: a groove round it, slats in every other one
            a0, b0 = x0 + k * w + m, x0 + (k + 1) * w - m
            y0 = sg * hy
            zd0, zd1 = z0 + 0.06 * h, z0 + 0.90 * h
            ring = g.cut(g.box(a0, y0 - 8.0, zd0, b0 - a0, 16.0, zd1 - zd0), g.box(a0 + 12, y0 - 9.0, zd0 + 12, b0 - a0 - 24, 18.0, zd1 - zd0 - 24))
            grooves.append(ring)
    K.put(up, Part("MACHINERY HOUSE", g.cut(body, *grooves), WHITE), M0)
    # one slatted panel and one handle, drawn on the +y side and turned round for the other
    lw, lh, ns = b0 - a0 - 120.0, 0.38 * h, 8
    pitch = lh / ns
    panel = g.fuse(g.box(-lw / 2, 0.0, 0.0, lw, 6.0, lh),
                   *[g.box(-lw / 2 + 20, 5.0, (k + 0.2) * pitch, lw - 40, 17.0, 0.6 * pitch) for k in range(ns)])
    handle = g.fuse(g.box(-27.0, 0.0, 0.0, 54.0, 6.0, 0.12 * h), g.box(-17.0, 0.0, 0.01 * h, 34.0, 30.0, 0.10 * h))
    kinds = [(Part("HOUSE LOUVRE", panel, K.COUNTERWEIGHT), 0.0, 0.44 * h), (Part("HOUSE HANDLE", handle, K.COUNTERWEIGHT), 0.5 * lw - 40.0, 0.45 * h)]
    rows = []
    for sg in (-1, 1):
        for k in range(n):
            part, dx, z = kinds[(k + (sg > 0)) % 2]
            M = g.T(x0 + (k + 0.5) * w + dx, sg * hy, z0 + z)
            rows.append((part, M if sg > 0 else M @ H.TURN))
    for part, M in D.upright(rows):
        K.put(up, part, M0 @ M)
    K.put(up, Part("HOUSE ROOF", K.one(g.box(x0 - 30, -hy + c + 5, z0 + h, L + 60, 2 * (hy - c) - 10, 25.0),
                                       g.box(x0 + 0.15 * L, -0.45 * hy, z0 + h, 0.40 * L, 0.9 * hy, 110.0)), WHITE), M0)
    r = min(90.0, 0.05 * h)
    xe, ye = x0 + 0.80 * L, -0.6 * hy
    if xe - 2 * r > x0 + 0.56 * L:
        pipe = g.fuse(g.cyl(1.7 * r, 0.24 * h, (xe, ye, z0 + h + 25.0)), g.cyl(r, 0.42 * h, (xe, ye, z0 + h + 25.0)),
                      g.xform(g.cyl(1.15 * r, 0.09 * h, (0, 0, 0)), g.T(xe, ye, z0 + h + 25.0 + 0.40 * h) @ g.Rot((0, 1, 0), -25.0)))
        K.put(up, Part("EXHAUST PIPE", pipe, K.COUNTERWEIGHT), M0)
        if size >= 4:                                     # two engines
            K.put(up, Part("EXHAUST PIPE", pipe, K.COUNTERWEIGHT), M0 @ g.T(0, -2 * ye, 0))
    if size >= 3 and 0.4 * hy - c - 45.0 > 1.7 * r + 60.0:       # rails round the roof, open where the ladder comes up
        e, yl = 45.0, -0.5 * hy
        y1, xa, xb = hy - c - e, x0 - 30 + e, x1 + 30 - e
        K.put(up, _rail([(xb, yl + 330.0, z0 + h + 25.5), (xb, y1, z0 + h + 25.5), (xa, y1, z0 + h + 25.5), (xa, -y1, z0 + h + 25.5),
                         (xb, -y1, z0 + h + 25.5), (xb, yl - 330.0, z0 + h + 25.5)], light), M0)


def _counterweight(cwa: Asm, x: float, l: float, w: float, h: float, z0: float, light: bool) -> None:
    """Two stacks of cast slabs on a base plate, inside the box l x w x h on ``z0``."""
    if light:
        K.put(cwa, Part("COUNTERWEIGHT", g.box(x - l / 2, -w / 2, z0, l, w, h), K.COUNTERWEIGHT))
        return
    tb = min(0.22 * h, 300.0)
    c = min(0.06 * l, 0.04 * w, 180.0)
    out = [(-l / 2 + c, -w / 2), (l / 2 - c, -w / 2), (l / 2, -w / 2 + c), (l / 2, w / 2 - c), (l / 2 - c, w / 2),
           (-l / 2 + c, w / 2), (-l / 2, w / 2 - c), (-l / 2, -w / 2 + c)]
    K.put(cwa, Part("COUNTERWEIGHT BASE", g.polygon_prism(out, tb, g.T(x, 0, z0)), YELLOW))
    EX.stripes_on_tail(cwa, x - l / 2, w, z0, tb)
    n = max(1, min(8, int(round((h - tb) / 380.0))))
    t = (h - tb) / n
    ws = w / 2 - 25.0                                     # a slab's width: 50 mm between the stacks
    e = min(0.10 * t, 25.0)
    cs = min(c, 0.2 * ws)
    outer = [(-l / 2 + 10, 0), (l / 2 - 10, 0), (l / 2 - 10, ws - cs - 10), (l / 2 - 10 - cs, ws - 10), (-l / 2 + 10 + cs, ws - 10),
             (-l / 2 + 10, ws - cs - 10)]
    slab = g.polygon_prism(outer, t - 2 * e, g.T(0, 0, e))
    small = g.polygon_prism(D.inset(outer, e), t - 3.0, g.T(0, 0, 0.0))
    ph = 0.42 * t
    pockets = [g.box(q * 0.30 * l - 0.055 * l, ws - 10 - 70.0, 0.5 * t - ph / 2, 0.11 * l, 120.0, ph) for q in (-1, 1)]
    bars = [g.cyl(min(0.06 * t, 22.0), 0.13 * l, (q * 0.30 * l - 0.065 * l, ws - 45.0, 0.62 * t), (1, 0, 0)) for q in (-1, 1)]
    s = K.one(g.cut(g.fuse(slab, small), *pockets), *bars)
    left = Part("COUNTERWEIGHT SLAB", s, K.COUNTERWEIGHT)
    right = Part("COUNTERWEIGHT SLAB", g.xform(s, H.TURN), K.COUNTERWEIGHT)
    for k in range(n):
        K.put(cwa, left, g.T(x, 25.0, z0 + tb + k * t))
        K.put(cwa, right, g.T(x, -25.0, z0 + tb + k * t))


def _upper(up: Asm, c: C.Crawler, L, light: bool) -> None:
    p, W = L.pts, c.boom_w
    xp, zp, top, tt = p["xp"], p["zp"], p["top"], p["turn_top"]
    ft = tt + 300.0                                       # the frame's top: the deck
    drum_x, drum_z, flange, drum_y = drum_size(c, L)
    drum_r = 0.22 * W
    flange += 40.0                                        # room round the full drum
    under = max(0.0, flange ** 2 - (drum_z - tt) ** 2) ** 0.5     # half its length at the turntable's top, if it reaches there
    r0, z0 = min(0.25 * c.gauge, max(0.12 * c.gauge, -drum_x - under)) if under else 0.25 * c.gauge, top + 60.0
    if light:
        K.put(up, Part("TURNTABLE", g.cyl(r0, tt - z0, (0, 0, z0)), GREY))
    else:
        h = tt - z0
        K.put(up, Part("TURNTABLE", g.revolve([(0, z0), (r0, z0), (r0, z0 + 0.18 * h), (0.90 * r0, z0 + 0.26 * h), (0.90 * r0, z0 + 0.74 * h),
                                               (0.98 * r0, tt), (0, tt)]), GREY))
    cy = next(k for k in L.cylinders if k["name"] == "Boom pendant L")
    q = cy["fit"]["rod_r"]
    gpt, pend_y = np.array(p["gantry"]), cy["barrel_pin"]["point"][1]
    lug_y, pin_r = W / 2 + 60.0, 0.07 * W
    lw, ld = 2.0 * q + 30.0, 2.4 * q + 20.0               # the gantry's legs: across, along
    fy = max(lug_y + 200.0, pend_y + lw / 2 + 60.0)       # half the deck
    cw_l = min(0.5 * c.cw_x, 0.35 * c.cw_x + 900.0)
    cw_w = min(0.85 * c.gauge, c.gauge - 400.0)
    cw_h = max(c.counterweights) / 7.85e-9 / (cw_w * cw_l)
    fx0, fx1 = -c.cw_x + 0.3 * cw_l, xp + 0.3 * W
    # ---- the frame ---------------------------------------------------------------------------------------------
    nose = min(0.5 * (fy - lug_y - 100.0), 0.25 * W)
    out = [(fx0, -fy), (fx1 - nose, -fy), (fx1, -fy + nose), (fx1, fy - nose), (fx1 - nose, fy), (fx0, fy)]
    frame = g.polygon_prism(out, 300.0, g.T(0, 0, tt))
    if not light:                                         # both sides open between the top and bottom plates, with ribs
        run0, run1 = fx0 + 60.0, fx1 - nose - 60.0
        n = max(2, int((run1 - run0) / 1500.0))
        w = (run1 - run0) / n
        frame = g.cut(frame, *[g.box(run0 + k * w + 10.0, sg * fy - 90.0, tt + 30.0, w - 20.0, 180.0, 235.0) for k in range(n) for sg in (-1, 1)])
    deep = max(0.0, flange ** 2 - (drum_z - ft) ** 2) ** 0.5
    if deep:                                              # a well for the full drum
        frame = g.cut(frame, g.box(drum_x - deep - 5.0, -drum_y - 10.0, tt - 1.0, 2 * deep + 10.0, 2 * drum_y + 20.0, 302.0))
    K.put(up, Part("UPPER FRAME", frame, YELLOW))
    for sy in (-1, 1):
        y0 = lug_y if sy > 0 else -lug_y - 100.0
        hw = 2.2 * pin_r
        prof = [(xp - 1.9 * hw, ft), (xp + 1.5 * hw, ft), (xp + hw, zp), ("arc", (xp, zp + hw), (xp - hw, zp))]
        lug = D.across(prof, y0, y0 + 100.0)
        K.put(up, Part("BOOM FOOT LUG", g.cut(lug, g.cyl(pin_r + 1, 102.0, (xp, y0 - 1, zp), (0, 1, 0))), YELLOW))
    K.put(up, Part("BOOM FOOT PIN", K.pin_across((xp, 0, zp), pin_r, lug_y + 140.0), STEEL))
    # ---- gantry: a mast from beside the boom's foot, back stays to the deck's rear, a fork for each pendant ---------
    x_rear = max(-c.cw_x + cw_l / 2 + 0.9 * ld + 30.0, gpt[0] - 0.42 * (gpt[2] - ft))
    x_mast = xp - 0.35 * W - 300.0
    low = _reach((xp, 0, zp), cy["barrel_pin"]["point"], cy["rod_pin"]["point"], cy["fit_range"] if "fit_range" in cy else
                 (c.luff_min - c.luff_cad, c.luff_max - c.luff_cad), (0, 0, -1))
    tp = max(60.0, 0.75 * q)
    gap = 2.0 * cy["fit"]["barrel_r"] + 20.0
    half = 1.6 * q
    dep = min(_fork_depth(low, half, 1.6 * q), 0.4 * (gpt[2] - ft))
    zb = gpt[2] - dep                                     # the legs' head block hangs under this
    hb = 3.0 * q
    shapes = []
    # the hoist rope climbs through the mast between its legs: no cross tie lower than where it can pass
    f0 = (x_mast - (drum_x - drum_r)) / max(1.0, x_mast - gpt[0]) + 0.10
    for sy in (-1, 1):
        py = sy * pend_y
        shapes += K.lug_pair((gpt[0], py, gpt[2]), (0, 0, -1), gap, tp, half, dep + 0.5 * hb, 0.45 * q + 1.0)
        shapes.append(g.box(gpt[0] - half, py - gap / 2 - tp, zb - hb, 2 * half, gap + 2 * tp, hb))
        for xf in (x_mast, x_rear):
            sx = 0.35 * half * (1 if xf > gpt[0] else -1)
            shapes.append(g.beam((gpt[0] + sx, py, zb - 0.4 * hb), (xf, py, ft - (0.0 if light else 0.0)), lw, ld if xf > gpt[0] else 0.75 * ld,
                                 up=(1.0, 0.0, 0.0)))
    shapes.append(g.box(gpt[0] - 0.7 * half, -pend_y, zb - 0.85 * hb, 1.4 * half, 2 * pend_y, 0.7 * hb))
    hh = zb - 0.4 * hb - ft
    house_h = 0.5 * W + 1400.0
    over = (1.55 * house_h + ld) / hh                     # no tie where the exhaust pipe on the house's roof stands
    ties = [f for f in (max(0.55, f0, over),) if f < 0.86]
    for f in ties:                                        # a tie between the mast's legs
        shapes.append(g.box(x_mast + (gpt[0] - x_mast) * f - 0.35 * ld, -pend_y, ft + hh * f - 0.35 * ld, 0.7 * ld, 2 * pend_y, 0.7 * ld))
    fr = max(0.62, over)
    if fr < 0.86:                                         # … and one between the back stays, over the house
        shapes.append(g.box(x_rear + (gpt[0] - x_rear) * fr - 0.3 * ld, -pend_y, ft + hh * fr - 0.3 * ld, 0.6 * ld, 2 * pend_y, 0.6 * ld))
    under = g.box(gpt[0] - 40 * W, -20 * W, ft - 5000.0, 80 * W, 40 * W, 5000.0)      # the legs' feet cut level with the deck
    gantry = g.cut(K.one(shapes[-1], *shapes[:-1]), under)
    K.put(up, Part("GANTRY", gantry, YELLOW))
    if not light:
        foot = Part("GANTRY FOOT", g.box(-0.9 * ld, 0, 0, 1.8 * ld, 30.0, 1.1 * ld), YELLOW)
        for xf in (x_mast, x_rear):
            for sy in (-1, 1):
                for so in (-1, 1):                        # a plate each side of every leg
                    K.put(up, foot, g.T(xf, sy * pend_y + (so * (lw / 2 + 0.5) - (30.0 if so < 0 else 0.0)), ft))
        pn = Part("GANTRY PIN", K.pin_across((0, 0, 0), 0.45 * q - 1.0, gap / 2 + tp + 12.0), STEEL)
        for sy in (-1, 1):
            K.put(up, pn, g.T(gpt[0], sy * pend_y, gpt[2]))
    # ---- house, winches ----------------------------------------------------------------------------------------
    hy = pend_y - lw / 2 - (65.0 if light else 95.0)
    house_x0 = -c.cw_x + cw_l / 2 + 100.0
    house_x1 = drum_x - flange - 250.0                    # the ladder stands between them
    open_deck = house_x1 - house_x0 >= 1200.0
    hw, house_y = hy, 0.0
    if not open_deck:                                     # a short tail: a narrow house beside the deck, across from the cab
        hw = 650.0
        house_x1, house_y = min(house_x0 + 3600.0, fx1 - nose - 60.0), -(fy + 80.0 + hw)
    _house(up, house_x0, house_x1, hw, ft, house_h, light, house_y, EX.tier(c.rated) if open_deck else 1)
    ys = 0.45 * W + 85.0
    st = max(40.0, 0.018 * W)
    cz = drum_z
    tail = -c.cw_x + cw_l / 2 + 30.0                      # the counterweight's front: with a very short tail nothing fits there
    for sy in (-1, 1) if drum_x - 1.1 * drum_r > tail else ():
        y0 = sy * ys if sy > 0 else -ys - st
        prof = [(drum_x - 1.1 * drum_r, ft), (drum_x + 1.1 * drum_r, ft), (drum_x + 0.35 * drum_r, cz + 0.30 * drum_r),
                (drum_x - 0.35 * drum_r, cz + 0.30 * drum_r)]
        K.put(up, Part("WINCH STAND", D.across(D.rounded(prof, 0.12 * drum_r) if not light else prof, y0, y0 + st), YELLOW))
    room = hy + 60.0 - ys - st
    gl = min(0.9 * drum_r, room + 0.4 * W)
    if drum_x - drum_r > tail and gl > 80.0 and ys + st + gl < pend_y - lw / 2 - 20.0:
        gr = 0.52 * drum_r
        prof = [(0, 0), (gr, 0), (gr, 0.35 * gl), (0.72 * gr, 0.42 * gl), (0.72 * gr, 0.66 * gl), (0.42 * gr, 0.70 * gl), (0.42 * gr, gl), (0, gl)]
        K.put(up, Part("WINCH GEARBOX", g.revolve(prof if not light else [(0, 0), (gr, 0), (gr, gl), (0, gl)], (drum_x, ys + st, cz), (0, 1, 0)),
                       K.COUNTERWEIGHT))
    # the second winch, between the drum and the boom's foot
    r2 = 0.105 * W
    d2 = max(24.0, 0.80 * W / 20.0)
    x2 = 0.5 * ((drum_x + flange) + (xp - 1.9 * 2.2 * pin_r))
    fz = D.winch_foot(r2, d2)
    if (xp - 1.9 * 2.2 * pin_r) - (drum_x + flange) > 2.2 * fz and x2 - 1.1 * fz > tail:
        ww = min(0.80 * W, 2 * (pend_y - lw / 2 - 2.2 * fz))
        parts = D.winch(r2, ww, d2, light=light, name="AUXILIARY WINCH")
        if not light:                                     # its drive half hidden behind the mast: the plain one
            off = 0.5 * max(0.10 * (r2 + 2.6 * d2), 12.0) + 1.0      # clear of the near stand's hub
            parts = parts[:3] + [Part(q_.name, g.xform(q_.shape, g.T(0, off, 0)), q_.color)
                                 for q_ in D.winch(r2, ww, d2, light=True, name="AUXILIARY WINCH")[3:]]
        D.add(up, parts, g.T(x2, 0, ft + fz))
    # ---- cab, walkways -------------------------------------------------------------------------------------------
    cx0, cl, cwd, ch = xp - 0.6 * W - 600.0, 2100.0, 1250.0, 2000.0
    cab_y = fy + 60.0
    way = 620.0                                           # a walkway outside the cab and along the house
    cab_end = cab_y + cwd + way
    t = 90.0
    dx0 = max(cx0 - 700.0, house_x0)                      # the platform reaches behind the cab: the way round it
    deck = g.box(dx0, fy + 1.0, ft - t, cx0 + cl + 150.0 - dx0, cab_end - fy - 1.0, t)
    side_l = g.box(house_x0, fy + 1.0, ft - t, dx0 - house_x0 - 1.0, way, t) if dx0 - house_x0 > 800.0 else None
    way_r = way if open_deck else 2 * hw + 160.0          # … the narrow house stands on the right one
    side_r = g.box(house_x0 - (0.0 if open_deck else 60.0), -fy - 1.0 - way_r, ft - t, fx1 - nose - house_x0, way_r, t)
    K.put(up, Part("CAB PLATFORM", deck, DECK_GREY))
    # the bigger ones carry their lifting gear along: a platform outside the right walkway
    size, store = EX.tier(c.rated), None
    if size >= 2 and open_deck:
        long = min((0.0, 0.0, 1900.0, 3400.0, 5200.0)[size], fx1 - nose - house_x0 - 200.0)
        if long > 1500.0:
            store = (fx1 - nose - long, fx1 - nose, -fy - 1.0 - way_r - 900.0)
            side_r = g.fuse(side_r, g.box(store[0], store[2], ft - t, long, 901.0, t))
    if side_l is not None:
        K.put(up, Part("WALKWAY", side_l, DECK_GREY))
    K.put(up, Part("WALKWAY", side_r, DECK_GREY))
    D.add(up, D.cab(cl, cwd, ch, door=1.0, light=light), g.T(cx0, cab_y + cwd / 2, ft + 1.0))
    e = 35.0
    rails = [[(cx0 + cl + 110.0, cab_y + cwd + 40.0, ft), (cx0 + cl + 110.0, cab_end - e, ft), (dx0 + e, cab_end - e, ft)]]
    if side_l is not None:
        ye = fy + 1.0 + way - e
        rails[0] += [(dx0 + e, ye, ft), (house_x0 + e, ye, ft), (house_x0 + e, fy + 80.0, ft)]
    else:
        rails[0] += [(dx0 + e, fy + 80.0, ft)]
    if open_deck:
        out_y = -fy - 1.0 - way + e
        row = [(house_x0 + e, -fy - 80.0, ft), (house_x0 + e, out_y, ft)]
        if store:                                         # … round the storage platform
            row += [(store[0] + e, out_y, ft), (store[0] + e, store[2] + e, ft), (fx1 - nose - e, store[2] + e, ft)]
        else:
            row += [(fx1 - nose - e, out_y, ft)]
        rails.append(row + [(fx1 - nose - e, -fy - 80.0, ft)])
    for pts in rails:
        K.put(up, _rail(pts, light))
    lamp = D.work_lamp(150.0, light)
    for y in (0.18, 0.82):
        D.add(up, lamp, g.T(cx0 + 0.72 * cl, cab_y + y * cwd, ft + 1.0 + ch + (12.0 if light else 0.5)))
    D.add(up, D.beacon(150.0, light=True), g.T(house_x0 + 0.65 * (house_x1 - house_x0), house_y + 0.55 * hw, ft + house_h + (0.0 if light else 25.5)))
    if not light:
        rise = [(p_, M) for p_, M in ((q_, g.T(house_x1 + 151.0, -0.5 * hy, ft)) for q_ in D.ladder(house_h - 40.0))]
        if open_deck:
            for q_, M in rise:
                K.put(up, q_, M)
        words = D.load_plate(H.load_words(c.rated), min(900.0, 0.6 * hw), min(300.0, 0.2 * hw), 3.0, name="CRANE LOAD")
        D.add(up, words, g.Frame((house_x0 - 0.5, house_y, ft + 0.72 * house_h), (0, -1, 0), (-1, 0, 0)))
    EX.on_upper(up, c, {"ft": ft, "fy": fy, "way": way, "track_top": 2.0 * p["track"]["zs"], "ring_top": top + 60.0, "turn_r": r0,
                        "house_x0": house_x0, "house_x1": house_x1, "hw": hw, "house_h": house_h, "house_y": house_y, "fx1": fx1 - nose,
                        "cx0": cx0, "cl": cl, "cab_y": cab_y, "cwd": cwd, "ch": ch, "dx0": dx0, "cab_end": cab_end, "side_l": side_l is not None,
                        "store": (store[0], store[1], store[2] + 110.0) if store else None}, light)
    cwa = Asm("COUNTERWEIGHT.ASM")
    K.put(up, cwa)
    _counterweight(cwa, -c.cw_x, cw_l, cw_w, cw_h, ft, light)


# ---------------------------------------------------------------------------------------------------------------------
# boom and jib

def _foot(W: float, pin_r: float, outer: float, rc: float) -> dict:
    """A boom's foot: two eyes on the pin at x = 0, their outer faces at ± ``outer``. The section's start values."""
    te = 2.1 * rc
    ye = outer - te / 2
    re = 2.0 * pin_r
    x0 = 2.4 * pin_r
    neck = x0 + 2.2 * rc
    prof = X.eye(0.0, 0.0, re, neck)
    extra = [D.across(prof, sg * ye - te / 2, sg * ye + te / 2) for sg in (-1, 1)]
    extra.append(g.cyl(0.9 * rc, 2 * ye, (neck - 1.2 * rc, -ye, 0), (0, 1, 0)))
    return {"e0": (ye, re - 1.05 * rc, re - 1.05 * rc), "x0": x0, "extra": extra,
            "holes": [g.cyl(pin_r + 1.0, 3 * W, (0, -1.5 * W, 0), (0, 1, 0))]}


def _boom(asm: Asm, prefix: str, pv, u, n, W: float, length: float, pin_r: float, outer: float, e_head, light: bool,
          walk: bool = False, keep=(), off: float = 0.0) -> None:
    """Base section, inserts and head section between the foot pin and the head piece, pinned at the four chords. ``walk``:
    a walkway on the inserts' upper side (not where something in ``keep`` = (from, to) along the boom stands)."""
    rc, rl = 0.045 * W, 0.020 * W
    full = (W / 2, W / 2 + off, W / 2 - off)              # (``off``: a jib beside its foot pin)
    base, ins, count, head = X.split(length, W)
    foot = _foot(W, pin_r, outer, rc)
    pv = np.asarray(pv, float)
    at = lambda x: g.T(*(pv + x * u))                                                                 # noqa: E731
    s = X.section(base, foot["e0"], full, rc, rl, light, foot["extra"], foot["holes"], x0=foot["x0"])
    K.put(asm, Part(f"{prefix} BASE SECTION", X.turned(s, u, n), YELLOW), at(0.0))
    mid = Part(f"{prefix} SECTION", X.turned(X.section(ins, full, full, rc, rl, light), u, n), YELLOW)
    for k in range(count):
        K.put(asm, mid, at(base + k * ins))
    wide = min(480.0, 0.25 * W)
    if walk and wide > 330.0:                             # on the lacing, inside the left chord
        x0, y0, z0 = 2.8 * rc, W / 2 - 1.05 * rc - wide - 5.0, W / 2 + rl + 0.5
        kit = [Part(q_.name, X.turned(g.xform(q_.shape, g.T(x0, y0, z0)), u, n), q_.color) for q_ in EX.catwalk(ins - 2 * x0, wide, light)]
        for k in range(count):
            if not any(a < base + (k + 1) * ins and b > base + k * ins for a, b in keep):
                D.add(asm, kit, at(base + k * ins))
    s = X.section(head, full, e_head, rc, rl, light)
    K.put(asm, Part(f"{prefix} HEAD SECTION", X.turned(s, u, n), YELLOW), at(length - head))
    lug = Part(f"{prefix} SECTION LUG", X.turned(X.coupling(rc, light), u, n), YELLOW)
    for x, e in [(base + k * ins, full) for k in range(count + 1)] + [(length, e_head)]:
        for k in range(4):
            y, z = X.corner(e, k)
            K.put(asm, lug, g.T(*(pv + x * u + z * n)) @ g.T(0, float(y), 0))


def _head(W: float, L: float, e, rc: float, yg: float, tp: float, rs: float, r_ax: float, lug, lug_gap: float, lug_t: float,
          lug_r: float, bore: float, pend_y: float, light: bool, more=(), holes=(), drop: float = 0.0):
    """The head piece on the boom's end (local frame: x along the boom from its foot pin): a portal the chords are
    pinned to, two cheek plates out to the sheaves' axle at x = L, ``drop`` under the boom's own line, the pendants' lugs on
    top."""
    a0, a1 = L - 0.83 * W, L - 0.67 * W
    top = lug[1] - 1.7 * lug_r / 1.5
    y_top = pend_y + lug_gap / 2 + lug_t
    yp = yg + tp + 10.0                                     # the beams carry the cheeks, however many sheaves
    y_top = max(y_top, yp)
    zt, zb = e[1], -e[2]
    yb = max(e[0] + rc, yp)
    s = [g.box(a0, -y_top, zt - rc, a1 - a0, 2 * y_top, max(2.0 * rc, top - (zt - rc))),
         g.box(a0, -yb, zb - rc, a1 - a0, 2 * yb, 2.2 * rc)]
    for k in range(4):
        y, z = X.corner(e, k)
        s.append(X.bar((L - 0.95 * W + X.END * rc, y, z), (a0 + 20.0, y, z), rc, light))
    s += [g.box(a0, sg * e[0] - rc, zb, a1 - a0, 2 * rc, zt - zb) for sg in (-1, 1)]
    rch = max(0.5 * rs, 1.7 * r_ax)
    if drop:
        side = D.convex([(L - 0.80 * W, zb), (L - 0.67 * W, zb), (L - 0.58 * W, zt), (L - 0.80 * W, zt)] + D.ring(rch, (L, -drop)))
    else:
        side = [(L - 0.80 * W, zb), (L - 0.58 * W, zb), (L, -rch), ("arc", (L + rch, 0.0), (L, rch)), (L - 0.58 * W, zt), (L - 0.80 * W, zt)]
    for sg in (-1, 1):
        c = D.across(side, min(sg * yg, sg * (yg + tp)), max(sg * yg, sg * (yg + tp)))
        if not light:                                     # an eye in the plate, a ring round the axle
            hole = (L - 0.45 * W, 0.5 * (zt + zb)) if not drop else (L - 0.52 * W, 0.5 * (zt + zb) - 0.22 * (drop + 0.5 * (zt + zb)))
            c = g.cut(c, g.cyl(0.11 * W, 4 * tp, (hole[0], sg * yg - 2 * tp, hole[1]), (0, 1, 0)))
            c = g.fuse(c, g.cyl(1.55 * r_ax, 1.4 * tp, (L, sg * yg if sg > 0 else -yg - 1.4 * tp, -drop), (0, 1, 0)))
        s.append(c)
    for sg in (-1, 1):
        s += K.lug_pair((lug[0], sg * pend_y, lug[1]), (0, 0, -1), lug_gap, lug_t, lug_r, lug[1] - top + 5.0, bore)
    s += list(more)
    return g.cut(K.one(*s), g.cyl(r_ax + 0.5, 8 * W, (L, -4 * W, -drop), (0, 1, 0)), *holes)


def _sheaves(asm: Asm, name: str, axle, r: dict, n: int, yg: float, tp: float, r_ax: float, light: bool) -> None:
    """The head's sheaves on their pin, where the app's rope runs (``equipment.reeving``)."""
    d, pitch = r["rope_d"], r["head_pitch"]
    sh = Part(name, g.xform(H.sheave_shape(r["head_r"], d, 0.90 * pitch, r_ax + 0.4, 0, light, True), H.ABOUT_Y), STEEL)
    for k in range(n):
        K.put(asm, sh, g.T(axle[0], (k - (n - 1) / 2) * pitch, axle[2]))
    h = yg + 1.4 * tp + 30.0
    pin = g.cyl(r_ax, 2 * h, (0, -h, 0), (0, 1, 0))
    if not light:
        pin = g.fuse(pin, *[g.cyl(1.25 * r_ax, 20.0, (0, y, 0), (0, 1, 0)) for y in (-h, h - 20.0)])
    K.put(asm, Part(f"{name} PIN", pin, STEEL), g.T(*axle))


def _head_gap(spec, pitch: float, d: float) -> float:
    """Half the room between a head's cheek plates: the sheaves, and the rope's fixed end beside them."""
    return (spec.heads - 1) / 2 * pitch + spec.dead + 3.2 * d if spec.heads else 0.0


def _guide_beam(x: float, W: float, off: float):
    """The beam across a lattice boom's rear chords that a rope's guide roller stands on (``x`` along the boom)."""
    rc = 0.045 * W
    y = W / 2 - 1.1 * rc                               # from chord to chord, a hair clear of the tubes (cut round them it was no
    return g.box(x - 0.05 * W, -y, off + W / 2 - 0.5 * rc, 0.10 * W, 2 * y, 0.8 * rc)                # sound solid)


def weight(name: str) -> float:
    """How much of a part's volume counts when a made crane's centres of gravity are worked out (``common.group_cogs``):
    the machinery house is mostly air, a boom's head is a welded box, a sheave has a thin web – all drawn solid. With
    these shares the four classes come within 0.2 m (upper works) and 2 % of the boom's length of their fixed numbers."""
    if name in EX.NAMES:                                  # lockers, slings, lamps …: in the crane's own masses already
        return 0.0
    if "HOUSE" in name.split():
        return 0.22
    if name in ("BOOM HEAD", "JIB HEAD"):
        return 0.3
    if name in ("HEAD SHEAVE", "JIB HEAD SHEAVE"):
        return 0.5
    return K._weight(name)


def build(c: C.Crawler, light: bool = False):
    from . import equipment as E
    L = C.layout(c)
    p = L.pts
    root = Asm(c.name)
    crane = Asm("CRANE.ASM")
    K.put(root, crane)
    W = c.boom_w
    low = Asm("LOWER WORKS.ASM")
    K.put(crane, low)
    _lower(low, c, p["track"], p["top"], light)
    up = Asm("UPPER WORKS.ASM")
    K.put(crane, up)
    _upper(up, c, L, light)
    boom = Asm("LATTICE BOOM.ASM")
    K.put(up, boom)
    # ---- the boom ----------------------------------------------------------------------------------------------------
    spec, rv = H.spec_of(c), E.reeving(c)
    d, pitch = rv["rope_d"], rv["head_pitch"]
    cyls = {cy["name"]: cy for cy in L.cylinders}
    jib = c.jib_cad > 0
    th = c.luff_cad + math.degrees(p["boom_lean"])        # (it leans behind the line to its sheaves, for the falls)
    u, n = C.boom_dir(th), C.boom_up(th)
    pv = np.array([p["xp"], 0.0, p["zp"]])
    F = g.Frame(pv, u, n)
    Lb, rs, rc = c.boom_cad * math.cos(p["boom_lean"]), p["sheave_r"] if jib else p["head_sheave_r"], 0.045 * W
    drop = c.boom_cad * math.sin(p["boom_lean"])
    bp = cyls["Boom pendant L"]
    q, pend_y = bp["fit"]["rod_r"], bp["barrel_pin"]["point"][1]
    lug = np.array(p["tip_lug"]) - pv
    lug = (float(lug @ u), float(lug @ n))
    e = (0.46 * W, 0.46 * W, (0.36 if jib else 0.28) * W)
    keep = []
    if jib:                                               # the beam of the jib's back stays stands on the boom (``_jib``)
        Fi = np.linalg.inv(F)
        rise = (Fi @ np.r_[np.asarray(p["strut"], float), 1.0])[2] - (0.505 * W + 1.3 * cyls["Jib pendant L"]["fit"]["rod_r"])
        xb = max(0.35 * Lb, Lb - 0.60 * W - 1.05 * rise)
        keep = [(xb - 300.0, xb + 1500.0)]
    _boom(boom, "BOOM", pv, u, n, W, Lb - 0.95 * W, 0.07 * W, W / 2 + 55.0, e, light, EX.tier(c.rated) >= 2, keep)
    r_ax = max(1.4 * d, 0.16 * rv["head_r"]) if not jib else 0.16 * rs
    tp = 40.0
    yg = 0.15 * W if jib else max(0.15 * W, _head_gap(spec, pitch, d))
    more, holes = [], []
    rj = 0.8 * q
    if jib:
        Wj = p["jib_w"]
        jr = 0.07 * Wj
        jy = cyls["Jib pendant L"]["barrel_pin"]["point"][1]
        zj = -0.42 * W                                    # the jib's foot pin under the head
        y0 = Wj / 2 + 30.0
        side = [(Lb - 0.80 * W, -e[2]), (Lb - 1.0 * jr, zj - 2.2 * jr), ("arc", (Lb + 2.2 * jr, zj), (Lb - 1.0 * jr, zj + 2.2 * jr)),
                (Lb - 0.40 * W, e[1]), (Lb - 0.80 * W, e[1])]
        more += [D.across(side, min(sg * y0, sg * (y0 + 80.0)), max(sg * y0, sg * (y0 + 80.0))) for sg in (-1, 1)]
        more += [g.box(Lb - 0.83 * W, -(y0 + 80.0), z - rc, 0.16 * W, 2 * (y0 + 80.0), 2 * rc) for z in (e[1], -e[2])]
        holes.append(g.cyl(jr + 1.0, 4 * W, (Lb, -2 * W, zj), (0, 1, 0)))
        # the strut's seat: a bracket each side in front of the top beam
        zs = 0.46 * W + rc
        holes.append(g.cyl(1.3 * rj + 1.0, 4 * W, (Lb - 0.60 * W, -2 * W, zs + 1.3 * rj), (0, 1, 0)))
    else:
        fixed_ok = True
    if jib:                                               # the seat of the rope's roller, in front of the strut's foot
        more.append(g.box(Lb - 0.47 * W, -(yg + tp), 0.26 * W, 0.10 * W, 2 * (yg + tp), 0.07 * W))
    head = _head(W, Lb, e, rc, yg, tp, rs, r_ax, lug, max(1.6 * q + 20.0, 2.0 * q + 30.0), 60.0, 1.5 * q, 0.45 * q + 1.0, pend_y,
                 light, more, holes, drop)
    K.put(boom, Part("BOOM HEAD", head, YELLOW), F)            # (placed, not moved: 120 m up its own numbers round)
    if not jib:
        ys_ = max(e[0] + rc, yg + tp + 10.0)
        EX.on_head(boom, F, Lb - 0.75 * W, max(pend_y + max(1.6 * q + 20.0, 2.0 * q + 30.0) / 2 + 60.0, yg + tp + 10.0), e[1], ys_, -e[2], light)
    axle = np.array(p["boom_head"])
    world = lambda x, z: tuple((F @ np.array([x, 0.0, z, 1.0]))[[0, 2]])                                # noqa: E731

    def stands(q_):
        """Where a roller's stand is welded on, in the boom's own frame."""
        if q_["name"] == "boom foot":                     # on the first insert's upper side: a beam across the chords
            x = X.split(Lb - 0.95 * W, W)[0] + 0.12 * W
            return [world(x - 0.06 * W, W / 2 + 0.1 * rc), world(x + 0.06 * W, W / 2 + 0.1 * rc)]
        if q_["name"] == "boom head":
            return [world(Lb - 0.46 * W, 0.30 * W), world(Lb - 0.38 * W, 0.30 * W)]
        return [world(Lb - 0.80 * W, e[1]), world(Lb - 0.70 * W, e[1])]
    x = X.split(Lb - 0.95 * W, W)[0] + 0.12 * W
    K.put(boom, Part("ROPE GUIDE BEAM", _guide_beam(x, W, 0.0), YELLOW), F)
    K.guide_rollers(boom, p, "Luff", d, stands, spec.ropes, light)
    if jib:
        g_d = 0.06 * rs
        guide = {"rope_d": g_d, "head_r": rs - 1.25 * g_d, "head_pitch": 3.0 * g_d}
        _sheaves(boom, "HEAD SHEAVE", axle, guide, max(1, min(3, int(2 * (yg - 10.0) // (3.0 * g_d)))), yg, tp, r_ax, light)
    else:
        _sheaves(boom, "HEAD SHEAVE", axle, rv, spec.heads, yg, tp, r_ax, light)
    tip, swings = boom, 1
    if jib:
        tip, swings = _jib(boom, c, L, F, spec, rv, light), 2
    if not light:
        pn = Part("BOOM PENDANT PIN", K.pin_across((0, 0, 0), 0.45 * q - 1.0, q + 95.0), STEEL)
        for sy in (-1, 1):
            K.put(boom, pn, g.T(*(np.array(p["tip_lug"]) + sy * pend_y * Y)))
    # ---- hook, pendants --------------------------------------------------------------------------------------------
    hs = p["head_sheave_r"]
    K.hook_tree(tip, p["sheave"], hs, p["d0"], c.block_h, max(10.0, 0.03 * hs), spec, swings=swings, light=light, fixed_end=True)
    for cy in L.cylinders:
        for part in pendant_parts((cy["barrel"][0], cy["rod"][0]), cy["barrel_pin"]["point"], cy["rod_pin"]["point"], cy["fit"], light):
            K.put(root, part)
    if not light:
        done = set()
        for node, *_ in g.walk(root):
            if isinstance(node, Part) and id(node) not in done:
                done.add(id(node))
                node.shape = X.sound(node.shape)
    K.seat(root)
    return root, L


def _jib(boom: Asm, c: C.Crawler, L, F, spec, rv, light: bool) -> Asm:
    """The luffing jib on the boom's head: its strut, its back stays, the jib itself. Returns the jib's assembly."""
    p, W = L.pts, c.boom_w
    cy = next(k for k in L.cylinders if k["name"] == "Jib pendant L")
    q, jy = cy["fit"]["rod_r"], cy["barrel_pin"]["point"][1]
    Wj, jp = p["jib_w"], np.array(p["jib_pin"])
    jr = 0.07 * Wj
    Fi = np.linalg.inv(F)
    loc = lambda v: (Fi @ np.r_[np.asarray(v, float), 1.0])[:3]                                         # noqa: E731
    st, foot = loc(p["strut"]), np.array([c.boom_cad - 0.60 * W, 0.0, 0.46 * W + 0.045 * W + 1.3 * q])
    # ---- strut (in the boom's frame it stands straight up)
    ang = _reach(jp, cy["barrel_pin"]["point"], cy["rod_pin"]["point"], L.joint("Jib")["limits"], -F[:3, 2])
    tp, gap = max(45.0, 0.6 * q), 2.0 * cy["fit"]["barrel_r"] + 20.0
    half = 1.5 * q
    dep = min(_fork_depth(ang, half, 1.6 * q), 0.45 * (st[2] - foot[2]))
    zb, hb = st[2] - dep, 2.4 * q
    r = 1.1 * q
    s = [X.bar((foot[0], -(jy + 1.6 * r), foot[2]), (foot[0], jy + 1.6 * r, foot[2]), 1.3 * q, light)]
    for sy in (-1, 1):
        s += K.lug_pair((st[0], sy * jy, st[2]), (0, 0, -1), gap, tp, half, dep + 0.5 * hb, 0.45 * q + 1.0)
        s.append(g.box(st[0] - half, sy * jy - gap / 2 - tp, zb - hb, 2 * half, gap + 2 * tp, hb))
        s.append(X.bar((foot[0], sy * jy, foot[2]), (st[0], sy * jy, zb - 0.4 * hb), r, light))
    s.append(X.bar((st[0], -jy, zb - 0.5 * hb), (st[0], jy, zb - 0.5 * hb), 0.8 * r, light))
    # the rope passes between the masts, close over the strut's foot: beside the middle the lowest tie starts above it
    lead = next((g_ for g_ in p.get("rollers") or [] if g_["name"] == "boom head"), None)
    low = foot[2]
    if lead is not None and abs(lead["y"]) > 0.2 * jy:
        low = max(low, min(float(loc((lead["at"][0], 0.0, lead["at"][1]))[2]) + lead["r"] + rv["rope_d"] + r + 60.0, zb - hb - 1.2 * jy))
    run = zb - hb - low
    k_n = max(1, int(run // (2.4 * jy)))
    for k in range(k_n):                                  # cross ties and a zigzag between the two masts
        z0, z1 = low + run * (k + 0.06) / k_n, low + run * (k + 0.94) / k_n
        a, b = (jy, -jy) if k % 2 else (-jy, jy)
        s.append(X.bar((foot[0], a, z0), (foot[0], b, z1), 0.5 * r, light))
    strut = K.one(*s)
    K.put(boom, Part("JIB STRUT", strut if light else X.slim(strut), YELLOW), F)
    # ---- back stays: from the strut's head down to a beam on the boom's top chords
    xb = max(0.35 * c.boom_cad, foot[0] - 1.05 * (st[2] - foot[2]))
    zc = W / 2 + 0.045 * W + 1.0
    if xb < c.boom_cad - 0.95 * W - 0.6 * W:
        lz = 3.0 * q
        beam = [g.box(xb - 1.6 * q, -(W / 2 + 0.05 * W), zc, 3.2 * q, 1.1 * W, 1.8 * q)]
        for sy in (-1, 1):
            beam += K.lug_pair((xb, sy * jy, zc + lz), (0, 0, -1), 1.2 * q + 6.0, 0.4 * q, 1.1 * q, lz - 1.0 * q, 0.42 * q + 1.0)
        K.put(boom, Part("BACK STAY BEAM", K.one(*beam), YELLOW), F)
        a = np.array([xb, 0.0, zc + lz])
        b = np.array([st[0] - half - 1.6 * q, 0.0, zb - 0.5 * hb])
        dirv = K.unit(b - a)
        ln = float(np.linalg.norm(b - a))
        G = g.Frame(a, dirv, np.cross(dirv, Y))
        stay = g.cut(K.one(D.across(X.eye(0, 0, 1.1 * q, 2.4 * q), -0.6 * q, 0.6 * q), X.bar((2.0 * q, 0, 0), (ln - 0.4 * q, 0, 0), 0.45 * q, light),
                           g.box(ln - 0.5 * q, -0.8 * q, -0.8 * q, 0.5 * q, 1.6 * q, 1.6 * q)), g.cyl(0.42 * q, 4 * q, (0, -2 * q, 0), (0, 1, 0)))
        part = Part("JIB BACK STAY", g.xform(stay, _turn(F) @ G), STEEL)
        o = F[:3, 3]
        for sy in (-1, 1):
            K.put(boom, part, g.T(o[0], o[1] + sy * jy, o[2]))
    K.put(boom, Part("JIB FOOT PIN", K.pin_across(jp, jr, Wj / 2 + 150.0), STEEL))
    # ---- the jib
    jib = Asm("LUFFING JIB.ASM")
    K.put(boom, jib)
    ja = c.luff_cad + c.jib_angle + math.degrees(p["jib_lean"])
    off = p["jib_offset"]
    ju, jn = C.boom_dir(ja), C.boom_up(ja)
    Fj = g.Frame(jp, ju, jn)
    Lj, rcj, rsj = c.jib_cad * math.cos(p["jib_lean"]), 0.045 * Wj, p["head_sheave_r"]
    drop = c.jib_cad * math.sin(p["jib_lean"])
    d, pitch = rv["rope_d"], rv["head_pitch"]
    e = (0.46 * Wj, 0.46 * Wj + off, 0.28 * Wj - off)
    _boom(jib, "JIB", jp, ju, jn, Wj, Lj - 0.95 * Wj, jr, Wj / 2 + 20.0, e, light, off=off)
    r_ax = max(1.4 * d, 0.16 * rv["head_r"])
    tpj = 30.0
    yg = max(0.15 * Wj, _head_gap(spec, pitch, d))
    lug = np.array(p["jib_lug"]) - jp
    lug = (float(lug @ ju), float(lug @ jn))
    head = _head(Wj, Lj, e, rcj, yg, tpj, rsj, r_ax, lug, 1.6 * q + 20.0, 40.0, 1.5 * q, 0.45 * q + 1.0, jy, light, drop=drop)
    top = lambda x: tuple((Fj @ np.array([x, 0.0, e[1], 1.0]))[[0, 2]])                                 # noqa: E731
    x = X.split(Lj - 0.95 * Wj, Wj)[0] + 0.12 * Wj
    K.put(jib, Part("ROPE GUIDE BEAM", _guide_beam(x, Wj, off), YELLOW), Fj)
    seat = [tuple((Fj @ np.array([v, 0.0, off + Wj / 2 + 0.1 * rcj, 1.0]))[[0, 2]]) for v in (x - 0.06 * Wj, x + 0.06 * Wj)]
    K.guide_rollers(jib, p, "Jib", d, lambda q_: seat if q_["name"] == "jib foot" else [top(Lj - 0.80 * Wj), top(Lj - 0.70 * Wj)],
                    spec.ropes, light)
    K.put(jib, Part("JIB HEAD", head, YELLOW), Fj)
    EX.on_head(jib, Fj, Lj - 0.75 * Wj, max(jy + (1.6 * q + 20.0) / 2 + 40.0, yg + tpj + 10.0), e[1], max(e[0] + rcj, yg + tpj + 10.0), -e[2], light)
    _sheaves(jib, "JIB HEAD SHEAVE", np.array(p["jib_tip"]), rv, spec.heads, yg, tpj, r_ax, light)
    if not light:
        pn = Part("JIB PENDANT PIN", K.pin_across((0, 0, 0), 0.45 * q - 1.0, 0.8 * q + 62.0), STEEL)
        for sy in (-1, 1):
            K.put(jib, pn, g.T(*(np.array(p["jib_lug"]) + sy * jy * Y)))
            K.put(boom, Part("STRUT PIN", K.pin_across(np.array(p["strut"]) + sy * jy * Y, 0.45 * q - 1.0, gap / 2 + tp + 10.0), STEEL))
    return jib


def _turn(M) -> np.ndarray:
    """A frame's turn only."""
    r = np.eye(4)
    r[:3, :3] = np.asarray(M)[:3, :3]
    return r
