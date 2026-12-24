"""The lifting gear a truck carries, hung up behind the headboard and laid on the bed (task 0807d, round 3; owner 22 Dec
2026: "stored lifting equipment can look better"): chain slings of round links, round slings, web slings, shackles, a
lifting beam, the radio control.

Everything on the board lies in the y-z plane in front of it and hangs from a peg along x: the peg's upper side is at
(0, 0, 0). Shapes are kept of planes, cylinders and tori that meet in lines and circles: two crossing round bars meet in a
curve that costs 100 KB in the STEP file, a link here 4 KB. mm; invented shapes with everyday sizes (a chain link is
three bars long inside; a round sling's label is blue = polyester, its colour the load: violet 1 t, green 2 t, yellow 3 t,
grey 4 t). Only drawn: no mass counts it.
"""

from __future__ import annotations

import math

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import common as K
from . import details as D

RED = (0.62, 0.03, 0.03)
LABEL = (0.05, 0.16, 0.50)
ZINC = (0.70, 0.71, 0.72)
BLACK = (0.03, 0.03, 0.035)
STEEL_DARK = (0.20, 0.205, 0.21)
SLINGS = ((0.33, 0.14, 0.45), (0.10, 0.40, 0.18), (0.80, 0.62, 0.05), (0.42, 0.43, 0.44))      # 1, 2, 3, 4 t
PEG_R = 8.0


def bar(profile, section):
    """A bar along a closed (y, z) outline; ``section``: its radius, or a closed (across, x) outline round its line. The
    outline starts with a straight."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt
    wire = g._wire2d(profile, lambda u, v: gp_Pnt(0.0, float(u), float(v)))
    p = np.asarray(profile[0], float)
    u = K.unit(np.asarray(profile[1], float) - p)
    n = np.array([-u[1], u[0]])
    if np.isscalar(section):
        ring = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(
            gp_Ax2(gp_Pnt(0.0, *map(float, p)), gp_Dir(0.0, *map(float, u))), float(section))).Edge()).Wire()
    else:
        ring = g._wire2d(section, lambda a, x: gp_Pnt(float(x), *map(float, p + a * n)))
    s = BRepOffsetAPI_MakePipe(wire, BRepBuilderAPI_MakeFace(ring, True).Face()).Shape()
    return s if g.volume(s) > 0 else s.Reversed()


def link(length: float, width: float, d: float):
    """A chain link (outer sizes) in the y-z plane round the origin: two straights, two half rounds."""
    w, h = 0.5 * (width - d), 0.5 * (length - width)
    return bar([(w, -h), (w, h), ("arc", (0.0, h + w), (-w, h)), (-w, -h), ("arc", (0.0, -h - w), (w, -h))], d / 2)


def leg(y0: float, y1: float, top: float, low: float, d: float) -> list:
    """A chain leg hanging in a bight between two points at the same height ``top`` (y, z; the middles of the first and the
    last link's end bars), no lower than ``low``: the places of its links, edge on and flat in turn. A flat link turns about
    the end bars of the two edge-on links it holds. One link shape placed many times: joined into one solid a chain costs
    40 x the bytes."""
    long, short, c = 4.0 * d + 1.6, 2.0 * d + 1.0, math.pi / 4
    n = max(0, int((top - low - long - 3.1 * d) // (long + short)))
    lean = math.asin((y1 - y0 - long - 2 * short * math.sin(c)) / (2 * (long + n * (long + short))))      # the two runs, nearly upright
    q, out = np.array([y0, top]), []
    for i, a in enumerate([lean] * (2 * n + 1) + [c, 2 * c, 3 * c] + [math.pi - lean] * (2 * n + 1)):
        u = np.array([math.sin(a), -math.cos(a)])
        w = long if i % 2 == 0 else short
        M = g.T(0.0, *(q + 0.5 * w * u)) @ g.Rot((1, 0, 0), math.degrees(a))
        q = q + w * u
        out.append(M if i % 2 else M @ g.Rot((0, 0, 1), 90.0))
    return out


def pipe(steps, r: float):
    """A round bar along lines and arcs in the y-z plane: ``steps`` = the start, then points (a straight to it) or pairs
    (a point on the arc, its end). The first step is a straight or an arc that starts along z."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    from OCP.GC import GC_MakeArcOfCircle
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt
    pt = lambda q: gp_Pnt(0.0, float(q[0]), float(q[1]))     # noqa: E731
    wire, at = BRepBuilderAPI_MakeWire(), steps[0]
    for x in steps[1:]:
        if np.ndim(x) == 2:
            wire.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(pt(at), pt(x[0]), pt(x[1])).Value()).Edge())
            at = x[1]
        else:
            wire.Add(BRepBuilderAPI_MakeEdge(pt(at), pt(x)).Edge())
            at = x
    ring = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(pt(steps[0]), gp_Dir(0, 0, 1)), float(r))).Edge()).Wire()
    s = BRepOffsetAPI_MakePipe(wire.Wire(), BRepBuilderAPI_MakeFace(ring, True).Face()).Shape()
    return s if g.volume(s) > 0 else s.Reversed()


def chain_hook(a: float):
    """A sling hook, seat Ø ``a``, seen from the side in the y-z plane: hung by its seat on a peg, its eye below at
    (0, -2.55 a). One solid: a round forged bar, its rounded tip, the latch across the mouth, the eye."""
    r, f = 0.27 * a, 0.5 * a
    R = 0.5 * a + r
    zs = -math.sqrt((R + f) ** 2 - f * f)                    # the shank bends back under the seat's middle
    k = np.array([f, zs]) * R / (R + f)
    m = np.array([f, zs]) + K.unit(K.unit(np.array([-f, -zs])) + np.array([-1.0, 0.0])) * f
    tip = (-R, -0.55 * a)
    body = pipe([tip, (-R, 0.0), ((0.0, R), tuple(k)), (tuple(m), (0.0, zs)), (0.0, -2.2 * a)], r)
    eye = g.xform(g.cut(D.across(D.circle(0.52 * a), -0.12 * a, 0.12 * a), D.across(D.circle(0.27 * a), -a, a)),
                  g.T(0.0, 0.0, -2.55 * a) @ g.Rot((0, 0, 1), 90.0))
    latch = g.box(-0.10 * a, -R, -0.62 * a, 0.20 * a, 1.55 * a, 0.09 * a)
    return K.one(body, g.sphere(r, (0.0, *tip)), latch, eye)


def chain_sling(tr: Asm, M, room: float, d: float = 11.0) -> None:
    """A two-leg chain sling hung up as riggers do: the master link on the middle peg, each hook back on a peg beside it, the
    legs in two bights. Pegs at y = 0 and ±96. ``room`` = from the peg down to the floor."""
    a, t, B, y0, y1 = 34.0, 14.0, 110.0, 21.0, 96.0
    lift = 0.4 - a / 2                                       # the hook's seat over the peg
    pin = lift - 2.82 * a + d / 2 + 1.0                      # the first link lies in the hook's eye …
    L = 2 * t + d / 2 + 1.8 - pin                            # … and the master link is as long as that asks for
    K.put(tr, Part("FORGED TOP LINK", bar(D.round_rect(B - t, L - t, 28.0), t / 2), RED), M @ g.T(0.0, 0.0, t + 0.3 - L / 2))
    one = Part("LIFTING CHAIN LINK", link(5.0 * d + 1.6, 3.5 * d, d), STEEL_DARK)     # (the slack keeps two links apart)
    hook = Part("FORGED LEG END", chain_hook(a), RED)
    places = leg(y0, y1, pin, -room, d)
    for turn in (np.eye(4), g.Rot((0, 0, 1), 180.0)):
        run = Asm("LIFTING CHAIN")
        for m in places:
            K.put(run, one, m)
        K.put(tr, run, M @ turn)
        K.put(tr, hook, M @ turn @ g.T(0.0, y1, lift))
    tag = D.across([(-17.0, 0.0), (-9.0, -15.0), (9.0, -15.0), (17.0, 0.0), (9.0, 15.0), (-9.0, 15.0)], 0.0, 3.0)
    tag = g.xform(g.cut(tag, D.across(D.circle(4.0, (0.0, 9.0)), -1.0, 5.0)), g.Rot((0, 0, 1), 90.0))
    K.put(tr, Part("LIFTING CHAIN TAG", tag, RED), M @ g.T(1.75 * d + 5.0, 0.0, pin - 26.0))


def round_sling(tr: Asm, M, room: float, tonnes: int) -> None:
    """A round sling hung double: two soft strands of a flat round section, the blue label sewn round one."""
    t, w = 11.0 + 1.5 * tonnes, 18.0 + 4.0 * tonnes
    H = room - 30.0
    r1 = 44.0 + 3.0 * tonnes
    sec = [(-t / 2, -w / 2 + t / 2), ("arc", (0.0, -w / 2), (t / 2, -w / 2 + t / 2)), (t / 2, w / 2 - t / 2),
           ("arc", (0.0, w / 2), (-t / 2, w / 2 - t / 2))]
    def strand(h, r):                                        # noqa: E306
        r0 = PEG_R + t / 2 + 0.5
        return bar(D.hull((0.0, -PEG_R), r0, (0.0, -(h - r - t / 2)), r), sec)
    col = SLINGS[tonnes - 1]
    n = f"ROUND SLING {tonnes} T"
    K.put(tr, Part(n, strand(H, r1), col), M @ g.T(-w / 2 - 0.6, 0.0, 0.0))
    K.put(tr, Part(n + " STRAND", strand(0.93 * H, r1 - 7.0), col), M @ g.T(w / 2 + 0.6, 0.0, 0.0) @ g.Rot((1, 0, 0), 2.0))
    # the label: a flat sleeve hanging from the front strand's leg
    lab = Part("SLING LABEL", g.box(-1.0, -17.0, -80.0, 2.0, 34.0, 80.0), LABEL)
    K.put(tr, lab, M @ g.T(w + 3.5, -0.62 * r1, -0.42 * H))


def web_sling(tr: Asm, M, room: float, tonnes: int) -> None:
    """A flat web sling hung by both its eyes: the band folded double, a sewn patch in front, one dark thread line per tonne."""
    b, t = 30.0 * tonnes, 6.0
    H = room - 25.0
    zb = -150.0                                              # where the eye runs into the band
    turn = g.Rot((0, 0, 1), 90.0)
    def layer(x0, low):                                      # noqa: E306
        eye = [(-b / 2, zb), (-0.40 * b, zb + 30.0), (-22.0, -14.0), ("arc", (0.0, 13.0), (22.0, -14.0)), (0.40 * b, zb + 30.0), (b / 2, zb),
               (b / 2, low), (-b / 2, low)]
        hole = [(-10.0, -10.0), ("arc", (0.0, 0.5), (10.0, -10.0)), (0.16 * b, zb + 42.0), ("arc", (0.0, zb + 30.0), (-0.16 * b, zb + 42.0))]
        return g.xform(g.cut(D.across(eye, x0, x0 + t), D.across(hole, x0 - 5.0, x0 + t + 5.0)), turn)
    low, r = -H + 14.0, 12.0
    fold = g.cut(g.cyl(r, b, (0.0, -b / 2, low), (0, 1, 0)), g.cyl(r - t, b + 4.0, (0.0, -b / 2 - 2.0, low), (0, 1, 0)),
                 g.box(-50.0, -b, low, 100.0, 2 * b, 50.0))
    patch = g.box(r - 0.5, -0.43 * b, zb - 92.0, 2.5, 0.86 * b, 88.0)
    body = K.one(layer(-r, low), layer(r - t, low), fold, patch)
    col = SLINGS[tonnes - 1]
    K.put(tr, Part(f"WEB SLING {tonnes} T", body, col), M)
    h = low - zb + 100.0
    line = Part("WEB SLING THREAD", g.box(0.0, -1.6, h, 0.6, 3.2, -h - 4.0), BLACK)
    for k in range(tonnes):
        K.put(tr, line, M @ g.T(r + 0.1, (k - (tonnes - 1) / 2.0) * 0.5 * b / max(1, tonnes - 1), zb - 100.0))
    K.put(tr, Part("SLING LABEL SEWN", g.box(0.0, -0.30 * b, -56.0, 1.0, 0.60 * b, 56.0), LABEL), M @ g.T(r + 2.2, 0.0, zb - 22.0))


def shackle(d: float) -> list:
    """A bow shackle hung by its bow (its inside at the origin), ``d`` = the bar's Ø: [body, pin]."""
    R, f, w = 1.75 * d, 1.1 * d, 1.25 * d                    # the bow's middle line, the bend into the legs, the legs' middle lines
    zc = d / 2 - R
    zs = zc - math.sqrt((R + f) ** 2 - (w + f) ** 2)
    zp, top = zs - 1.7 * d, zs - 0.75 * d
    c = np.array([w + f, zs])
    k = c + K.unit(np.array([0.0, zc]) - c) * f              # where the bend meets the bow
    m = c + K.unit(K.unit(np.array([0.0, zc]) - c) + np.array([-1.0, 0.0])) * f
    foot = top - 0.3 * d
    bow = pipe([(w, foot), (w, zs), (m, k), ((0.0, zc + R), (-k[0], k[1])), ((-m[0], m[1]), (-w, zs)), (-w, foot)], d / 2)
    e = 1.05 * d
    lug = D.across([(e, 0.0), (0.72 * d, top - zp), (-0.72 * d, top - zp), (-e, 0.0), ("arc", (0.0, -e), (e, 0.0))], -0.56 * d, 0.56 * d)
    body = K.one(bow, *[g.xform(lug, g.T(0.0, y * w, zp)) for y in (-1, 1)])
    body = g.cut(body, g.cyl(0.62 * d, 8 * d, (0.0, -4 * d, zp), (0, 1, 0)))
    L = w + 0.56 * d
    pin = K.one(g.cyl(0.60 * d, 2 * L + 0.5 * d + 2.0, (0.0, -L - 0.5 * d, zp), (0, 1, 0)), g.cyl(0.95 * d, 0.35 * d, (0.0, L + 0.3, zp), (0, 1, 0)),
                g.box(-0.16 * d, L + 0.2 * d, zp - 1.0 * d, 0.32 * d, 0.95 * d, 2.0 * d))
    return [Part("SHACKLE", body, ZINC), Part("SHACKLE PIN", pin, RED)]


def peg(out: float):
    """A round peg along +x from (0, 0, 0), its upper side at z = 0, its end turned up and rounded."""
    r, c = PEG_R, 14.0
    return K.one(g.cyl(r, out - c, (0.0, 0.0, -r), (1, 0, 0)), g.torus_piece((out - c, 0.0, c - r), (0, -1, 0), (out - c, 0.0, -r), math.pi / 2, r),
                 g.cyl(r, 14.0, (out, 0.0, c - r)), g.sphere(r, (out, 0.0, c - r + 14.0)))


def lifting_beam(tr: Asm, M, length: float) -> None:
    """A lifting beam: an I-section with stiffeners, an eye above the middle and below both ends with rings welded on, its
    load plate and black-and-yellow ends. Its underside is at z = 0 between the eyes."""
    h, b, t = 180.0, 140.0, 14.0
    s = [g.box(0.0, -b / 2, 0.0, length, b, t), g.box(0.0, -b / 2, h - t, length, b, t), g.box(0.0, -4.5, 2.0, length, 9.0, h - 4.0)]
    ends = (110.0, length - 110.0)
    for x in (*ends, 0.5 * length - 130.0, 0.5 * length + 130.0):
        s.append(g.box(x - 5.0, -b / 2 + 12.0, t - 1.0, 10.0, b - 24.0, h - 2 * t + 2.0))
    holes = []
    for x, z0, z in ((0.5 * length, h - t, h + 62.0), *((x, t, -46.0) for x in ends)):
        s.append(D.across(D.hull((x, z0), 85.0, (x, z), 48.0), -11.0, 11.0))
        s += [g.cyl(40.0, 34.0, (x, -17.0, z), (0, 1, 0))]
        holes.append(g.cyl(24.0, 80.0, (x, -40.0, z), (0, 1, 0)))
    K.put(tr, Part("LOADING BEAM", g.cut(K.one(*s), *holes), K.BOOM_YELLOW), M)
    K.put(tr, Part("LOADING BEAM NAMEPLATE", g.box(0.30 * length, -6.5, 0.32 * h, 0.11 * length, 1.5, 0.42 * h), (0.85, 0.85, 0.86)), M)
    stripe = Part("LOADING BEAM END LABEL", g.polygon_prism([(0.0, 0.0), (34.0, 0.0), (64.0, b - 4.0), (30.0, b - 4.0)], 0.8), BLACK)
    for x in (12.0, 82.0, length - 146.0, length - 76.0):
        K.put(tr, stripe, M @ g.T(x, -b / 2 + 2.0, h + 0.2))


def chest(tr: Asm, M, dep: float, ln: float, h: float) -> None:
    """A tool chest on two feet: a lid with a turned-down edge, two latches and a handle at the front (+x), a ribbed front."""
    zl = 0.74 * h
    body = [g.box(0.0, 0.0, 32.0, dep, ln, zl - 36.0)]
    body += [g.box(30.0, f * ln - 40.0, 0.0, dep - 60.0, 80.0, 40.0) for f in (0.15, 0.85)]
    body += [g.box(dep - 1.0, f * ln - 14.0, 60.0, 7.0, 28.0, zl - 110.0) for f in (0.06, 0.36, 0.64, 0.94)]
    K.put(tr, Part("STORAGE CHEST", K.one(*body), K.CARRIER_GREY), M)
    out = [(-10.0, zl), (dep + 12.0, zl), (dep + 12.0, h - 26.0), (dep - 14.0, h), (12.0, h), (-10.0, h - 22.0)]
    K.put(tr, Part("STORAGE CHEST LID", D.across(out, -8.0, ln + 8.0), K.CARRIER_GREY), M)
    latch = Part("STORAGE CHEST LATCH", K.one(g.box(0.0, -20.0, -58.0, 5.0, 40.0, 62.0), g.box(4.0, -14.0, -50.0, 7.0, 28.0, 34.0),
                                              g.box(0.0, -20.0, 0.0, 17.0, 40.0, 4.0), g.box(13.0, -20.0, 0.0, 4.0, 40.0, 26.0)), ZINC)
    for f in (0.21, 0.79):
        K.put(tr, latch, M @ g.T(dep + 0.3, f * ln, zl - 4.2))
    grip = bar_open([(0.0, -70.0), (34.0, -70.0), (34.0, 70.0), (0.0, 70.0)], 6.0)
    K.put(tr, Part("STORAGE CHEST HANDLE", grip, ZINC), M @ g.T(dep + 0.3, 0.5 * ln, 0.55 * zl))


def bar_open(pts, r: float):
    """A round bar bent to a bow: a "U" in the x-y plane, its two ends square on x = 0."""
    (x0, y0), (x1, _), (_x, y1), _e = pts
    c = 3.0 * r
    tor = lambda y, s: g.torus_piece((x1 - c, y + s * c, 0.0), (0, 0, s), (x1 - c, y, 0.0), math.pi / 2, r)     # noqa: E731
    return K.one(g.cyl(r, x1 - c - x0, (x0, y0, 0.0), (1, 0, 0)), tor(y0, 1.0), g.cyl(r, y1 - y0 - 2 * c, (x1, y0 + c, 0.0), (0, 1, 0)),
                 tor(y1, -1.0), g.cyl(r, x1 - c - x0, (x0, y1, 0.0), (1, 0, 0)))


def radio(tr: Asm, M) -> None:
    """The crane's radio remote control: a yellow box with a black panel, six short sticks between two guard bows, a red stop."""
    out = [(-80.0, 0.0), (70.0, 0.0), (92.0, 24.0), (92.0, 62.0), (-62.0, 92.0), (-92.0, 70.0), (-92.0, 14.0)]
    K.put(tr, Part("RADIO CONTROL BOX", D.across(out, -150.0, 150.0), D.YELLOW), M)
    # the panel lies on the sloping top
    lean = math.degrees(math.atan2(30.0, 154.0))
    P = M @ g.T(15.0, 0.0, 77.2) @ g.Rot((0, 1, 0), lean)
    top = [g.box(-68.0, -133.0, 0.2, 136.0, 266.0, 5.0)]
    for y in (-105.0, -63.0, -21.0, 21.0, 63.0, 105.0):
        top += [g.cone(11.0, 6.0, 12.0, (22.0, y, 5.0)), g.cyl(4.0, 32.0, (22.0, y, 14.0)), g.cyl(7.5, 11.0, (22.0, y, 44.0))]
    top += [g.cyl(5.0, 5.0, (-42.0, y, 5.0)) for y in (-60.0, -20.0, 20.0, 60.0)]
    K.put(tr, Part("RADIO CONTROL BOX PANEL", K.one(*top), BLACK), P)
    K.put(tr, Part("RADIO CONTROL BOX STOP", K.one(g.cyl(8.0, 14.0, (-42.0, 108.0, 5.4)), g.cyl(16.0, 9.0, (-42.0, 108.0, 18.0))), RED), P)
    bow = g.xform(bar_open([(0.0, -62.0), (76.0, -62.0), (76.0, 62.0), (0.0, 62.0)], 7.0), g.Rot((0, 1, 0), -90.0) @ g.Rot((1, 0, 0), 90.0))
    for s in (-1.0, 1.0):
        K.put(tr, Part("RADIO CONTROL BOX HANDLE", bow, BLACK), P @ g.T(0.0, s * 145.0, 0.2))
