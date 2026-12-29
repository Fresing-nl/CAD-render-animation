"""A folding deck crane (task 0890b; no Blender), for every type of ship: a pedestal with its bolted flange, a turning column with the driver's cab, a box boom raised by two rams, a
jib folded under its end, a winch with its rope over sheaves to the hook block, hoses that hang in loops, a rest that carries the boom at sea. Metres.

``folding(at, h, long, jib, …)`` -> (parts, moves); the boom lies along +x.
"""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from . import fit as F, plain as PL, ship_kit as K
from ..vehicles.kit import part
from .cabin import ccw
from .hull import arrays
from .model import Move

E = np.array
C = "crane"


def _ears(name, x, z, r, y0, y1, t, node, foot):
    """Two plates with an eye that hold a pin at (x, z), standing on the point ``foot`` (x, z)."""
    d = E(foot) - [x, z]
    q = E([-d[1], d[0]]) / max(1e-6, np.hypot(*d)) * r * 1.35
    c = m3.CrossSection.batch_hull([m3.CrossSection.circle(r, 10 if PL.plain() else 24).translate((x, z)), m3.CrossSection([ccw([tuple(E(foot) + q), tuple(E(foot) - q), tuple(E(foot) - q * .6 - d * .3)])])])
    out = []
    for y in (y0, y1 - t):
        V, T = arrays(c.extrude(t).rotate([90, 0, 0]).translate([0, y + t, 0]))
        out.append(part(name, C, V, T, 30, node))
    return out


def _ram(a, b, r, node, share=.56, ends=True):
    """A cylinder with its rod from a to b, its gland, its eyes, two ports."""
    a, b = E(a, float), E(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    L = np.linalg.norm(b - a)
    out = [PL.cyl("CRANE RAM", C, a + d * r * .9, a + d * L * share, r, 18, node), PL.cyl("CRANE ROD", "chrome", a + d * L * (share - .02), b - d * r * .6, .58 * r, 14, node)]
    if not PL.plain() and ends:
        out += [PL.cyl("CRANE GLAND", "gear", a + d * (L * share - .10), a + d * (L * share + .03), r * 1.14, 18, node), PL.cyl("CRANE GLAND", "gear", a + d * r * .8, a + d * (r * .8 + .10), r * 1.10, 18, node)]
        out += [PL.cyl("CRANE EYE", "steel", p + [0, -r * .75, 0], p + [0, r * .75, 0], r * .95, 16, node) for p in (a, b)]
        up = np.cross(d, [0, 1.0, 0])
        up = up if up[2] > 0 else -up
        out += [PL.tube("CRANE PIPE", "steel", [a + d * (r * .8 + .16) + up * r, a + d * (r * .8 + .16) + up * (r + .07), a + d * (L * share - .18) + up * (r + .07), a + d * (L * share - .18) + up * r], .018, 6, node)]
    return out


def _hose(P, n, node, r=.026, gap=.062, way=(0, 1.0, 0)):
    """Hoses side by side along a path of their own, hanging where the path bends."""
    P = E(P, float)
    return [PL.tube("CRANE HOSE", "rubber", P + E(way) * gap * i, r, 7, node, spline=4) for i in range(n)]


def _cab(node):
    """The driver's cab on the column's side: a floor, a dark lower half, panes in thin posts all round and in the floor's front, a seat, two levers, a lamp, a wiper."""
    x0, x1, y0, y1, z0, z1 = -.52, .92, .74, 1.86, .18, 2.12
    out = [PL.slab("CRANE CAB", C, x0, x1 - .12, y0, y1, z0, z0 + .10, .03, node), PL.slab("CRANE CAB ROOF", C, x0 - .06, x1 + .16, y0 - .05, y1 + .06, z1, z1 + .10, .04, node), PL.slab("CRANE CAB", C, x0, x0 + .06, y0, y1, z0, z1, .01, node), PL.slab("CRANE CAB", C, x0, x1 - .16, y0, y0 + .06, z0, z0 + .95, .01, node), PL.slab("CRANE CAB", C, x0, x1 - .30, y1 - .06, y1, z0, z0 + .72, .01, node)]
    front = [(x1 - .30, z0 + .06), (x1, z0 + .62), (x1 + .04, z1)]        # the front leans: he looks down past his feet
    for (xa, za), (xb, zb) in zip(front, front[1:]):
        for y in (y0 + .02, y1 - .02):
            out.append(PL.tube("CRANE CAB POST", C, [(xa, y, za), (xb, y, zb)], .032, 6, node))
        V = E([(xa, y0 + .04, za), (xa, y1 - .04, za), (xb, y1 - .04, zb), (xb, y0 + .04, zb)])
        out.append(part("CRANE CAB GLASS", "clear", V, E([(0, 1, 2), (0, 2, 3)]), 30, node))
        out.append(PL.tube("CRANE CAB POST", C, [(xb, y0, zb), (xb, y1, zb)], .026, 6, node))
    for y in (y0 + .03, y1 - .03):
        V = E([(x0 + .06, y, z0 + (.95 if y < 1 else .74)), (x1 - .02, y, z0 + (.95 if y < 1 else .74)), (x1 + .02, y, z1), (x0 + .06, y, z1)])
        out.append(part("CRANE CAB GLASS", "clear", V, E([(0, 1, 2), (0, 2, 3)]) if y > 1 else E([(0, 2, 1), (0, 3, 2)]), 30, node))
        out.append(PL.tube("CRANE CAB POST", C, [(.18, y, z0 + .7), (.18, y, z1)], .026, 6, node))
    if not PL.plain():
        out += [PL.rbox("CRANE SEAT", "seat", (.46, .46, .12), (-.06, 1.30, z0 + .56), .05, 2, node), PL.rbox("CRANE SEAT", "seat", (.12, .46, .66), (-.32, 1.30, z0 + .92), .05, 2, node), PL.slab("CRANE SEAT", "dark", -.24, .12, 1.16, 1.44, z0 + .1, z0 + .5, .02, node)]
        out += [PL.rbox("CRANE CONSOLE", "dark", (.34, .14, .10), (.06, y, z0 + .78), .03, 1, node) for y in (1.0, 1.60)] + [PL.tube("CRANE LEVER", "black", [(.14, y, z0 + .8), (.18, y, z0 + 1.0)], .016, 5, node) for y in (1.0, 1.60)]
        out += [PL.slab("CRANE SCREEN", "display", .64, .67, 1.62, 1.80, z0 + .84, z0 + 1.10, 0, node), PL.tube("CRANE WIPER", "black", [(x1 + .05, 1.3, z1 - .08), (x1 + .045, 1.52, z1 - .72)], .010, 4, node), PL.cyl("CRANE LAMP", "white", (x1 + .10, 1.0, z1 + .10), (x1 + .24, 1.0, z1 + .04), .085, 14, node), PL.cyl("CRANE LAMP", "white", (x1 + .10, 1.6, z1 + .10), (x1 + .24, 1.6, z1 + .04), .085, 14, node)]
        out += [PL.tube("CRANE CAB HANDLE", "rail", [(x0 + .1, y1 + .05, z0 + .8), (x0 + .1, y1 + .05, z0 + 1.6)], .014, 5, node)]
    out += [PL.slab("CRANE CAB ARM", C, -.42, .36, .52, y0 + .02, z, z + .16, .02, node) for z in (.24, 1.5)]
    return out


def folding(at, h, long, jib=2.6, r=.85, rest=None, names=("crane_slew", "crane_boom", "crane_jib")) -> tuple:
    """A crane at ``at``, its pedestal ``h`` high, its boom ``long`` m, folded down for sea. ``rest`` = the height of the deck its boom's rest stands on; None = no rest."""
    at = E(at, float)
    q1, q2, q3 = names
    Ht = 3.1                                                            # from its ring to the boom's hinge
    pin, base = E([.12, 0, Ht]), at + [0, 0, h + .20]
    d1 = E([math.cos(.02), 0, math.sin(.02)])
    u1 = E([-d1[2], 0, d1[0]])
    tip = pin + d1 * long
    d2 = E([math.sin(.16), 0, -math.cos(.16)])
    end = tip + d2 * jib
    moves = {q1: Move(tuple(base), (0, 0, 1), "turn", -90, 180, title="Crane: slew"), q2: Move(tuple(base + pin), (0, -1, 0), "turn", 0, 70, on=q1, title="Crane: boom"),
             q3: Move(tuple(base + tip), (0, -1, 0), "turn", 0, 85, on=q2, title="Crane: jib")}
    if K.light():                                                       # the same three joints, a box for each (``_box_beam`` draws an upright beam flat)
        got = [PL.slab("CRANE COLUMN", C, -.62, .62, -.55, .55, -.2, Ht + .3, 0, q1), PL.slab("CRANE CAB", C, -.5, .9, .7, 1.8, .2, 2.1, 0, q1), F._box_beam("CRANE BOOM", C, pin, tip, .75, 1.1, .5, .6, q2), PL.slab("CRANE JIB", C, 0, jib, -.2, .2, -.22, .22, 0, q3).moved(np.stack([d2, [0, 1, 0], np.cross(d2, [0, 1, 0])], 1), tip, node=q3)]
        return [PL.cyl("CRANE PEDESTAL", "upper", at, at + [0, 0, h], r, 8), *(p.moved(t=base, node=p.node) for p in got)], moves
    n, fine = 12 if PL.plain() else 32, not PL.plain()
    parts = [PL.cyl("CRANE PEDESTAL", "upper", at, at + [0, 0, h - .12], r, n), PL.cyl("CRANE FLANGE", "upper", at + [0, 0, h - .13], at + [0, 0, h - .02], r + .24, n), PL.cyl("CRANE FLANGE", "upper", at, at + [0, 0, .09], r + .30, n)]
    parts += [PL.cyl("CRANE RING", "gear", at + [0, 0, h - .02], at + [0, 0, h + .20], r + .12, n)]
    if fine:
        parts += [PL.cyl("CRANE BOLT", "steel", at + [(r + .17) * math.cos(a), (r + .17) * math.sin(a), h - .20], at + [(r + .17) * math.cos(a), (r + .17) * math.sin(a), h + .05], .036, 6) for a in np.arange(24) * math.pi / 12]
        for a in np.arange(8) * math.pi / 4 + .2:                       # knees under the flange and at the foot, a hatch, a ladder with its hoop
            c, s = math.cos(a), math.sin(a)
            for z, w in ((h - .13, -1), (.09, 1)):
                V, T = arrays(m3.CrossSection([ccw([(r - .02, z), (r + .22, z), (r - .02, z + w * .42)])]).extrude(.03).rotate([90, 0, 0]).translate([0, .015, 0]))
                parts.append(part("CRANE KNEE", "upper", V, T, 20).moved(E([[c, -s, 0], [s, c, 0], [0, 0, 1]]), at))
        parts += [PL.rbox("CRANE HATCH", "upper", (.06, .62, 1.3), at + [-r - .01, 0, 1.1], .02, 1)]
        parts += F.ladder(at + [0, -r - .22, .2], at + [0, -r - .22, h - .30], .42) + [PL.slab("LADDER BRACKET", "upper", at[0] - .2, at[0] + .2, at[1] - r - .24, at[1] - r + .04, z, z + .05, 0) for z in np.arange(1.0, h - .4, 1.5)]
        parts += [PL.tube("CRANE PIPE", "upper", [at + [(r + .06) * math.cos(a), (r + .06) * math.sin(a), .1], at + [(r + .06) * math.cos(a), (r + .06) * math.sin(a), h - .5]], .035, 6) for a in (2.4, 2.52, 2.64)]
    # turns with the column
    slew = [F._box_beam("CRANE COLUMN", C, (0, 0, .0), (0, 0, Ht - .2), 1.25, 1.55, .98, 1.10, q1), PL.cyl("CRANE FLANGE", C, (0, 0, 0), (0, 0, .12), r + .10, n, q1)]
    slew += _ears("CRANE EAR", pin[0], pin[2], .34, -.52, .52, .07, q1, (0, Ht - .9))
    slew += _cab(q1)
    slew += [PL.slab("CRANE POWER PACK", C, -2.05, -.62, -.70, .62, .26, 1.62, .05, q1), PL.slab("CRANE POWER FOOT", C, -2.05, .2, -.52, .52, .10, .26, .02, q1)]
    if fine:
        slew += [PL.slab("CRANE GRILLE", "dark", -2.06, -2.02, -.52, .42, .62, 1.42, 0, q1)] + [PL.slab("CRANE GRILLE BAR", C, -2.09, -2.03, -.54, .44, z, z + .05, 0, q1) for z in np.arange(.62, 1.45, .13)] + [PL.slab("CRANE LID", C, -1.95, -.75, -.735, -.69, .40, 1.50, .02, q1), PL.cyl("CRANE LATCH", "steel", (-1.35, -.75, 1.0), (-1.35, -.72, 1.0), .05, 10, q1)]
        # a walk round the driver's side with its rail
        slew += [PL.slab("CRANE WALK", "gear", -.62, .72, -1.62, -.62, .10, .15, 0, q1)] + [PL.tube("CRANE RAIL", "rail", [(-.60, -1.58, .15), (-.60, -1.58, z), (.70, -1.58, z), (.70, -1.58, .15)], .020, 6, q1) for z in (.70, 1.22)] + [PL.tube("CRANE RAIL", "rail", [(.70, -1.58, z), (.70, -.72, z)], .020, 6, q1) for z in (.70, 1.22)]
        slew += [PL.cyl("CRANE LAMP", "white", (.55, -.45, Ht - .5), (.74, -.50, Ht - .60), .10, 14, q1)] + [p.moved(node=q1) for p in F.letters("SWL 10 T", .20, lambda s, t: ((-s - 1.3, .626, 1.15 + t), (0, 1, 0)), "black", "CRANE PLATE")]
    # the boom: a box with its seams, a bracket for each ram, the winch on its heel
    on = lambda x, y, z: pin + d1 * x + u1 * z + E([0, y, 0])                                      # noqa: E731
    boom = [F._box_beam("CRANE BOOM", C, pin - d1 * .45, tip, .72, 1.00, .50, .60, q2), PL.cyl("CRANE PIN", "steel", pin + [0, -.60, 0], pin + [0, .60, 0], .13, 16, q2)]
    foot, eye = E([.70, 0, .72]), on(.36 * long, 0, -.60)
    if fine:
        for q in np.linspace(.12, .88, 6):                              # straps round it where its plates meet, their thickness shows
            hw, hh = .36 + (.25 - .36) * q + .012, (1.0 + (.60 - 1.0) * q)
            boom += [PL.slab("CRANE STRAP", C, -.05, .05, s * hw - .012, s * hw + .012, -.20 * hh, .50 * hh, 0, q2).moved(np.stack([d1, [0, 1, 0], u1], 1), pin + d1 * (q * long)) for s in (-1, 1)]
            boom.append(PL.slab("CRANE STRAP", C, -.05, .05, -hw, hw, .50 * hh, .50 * hh + .022, 0, q2).moved(np.stack([d1, [0, 1, 0], u1], 1), pin + d1 * (q * long)))
        boom += [p.moved(node=q2) for p in _hose([on(-.10, .42, .10), on(.35, .46, -.30), on(1.0, .42, .02), on(.45 * long, .37, .06), on(.80 * long, .33, .05), on(.95 * long, .33, .02)], 3, q2, way=(0, .0, .9), gap=.07)]
        boom += [PL.slab("CRANE HOSE CLIP", "steel", -.03, .03, .30, .42, -.08, .28, 0, q2).moved(np.stack([d1, [0, 1, 0], u1], 1), pin + d1 * (q * long)) for q in (.22, .42, .62, .80)]
    slew += _hose([(-.62, .30, 1.45), (-.70, .40, 2.2), (-.42, .50, Ht + .35), (.05, .44, Ht + .12)], 3, q1, way=(0, .055, 0), gap=1.0) if fine else []
    for y in (-.27, .27):
        slew += _ram(foot + [0, y, 0], eye + [0, y, 0], .135, q1)
    slew += _ears("CRANE EAR", foot[0], foot[2], .16, -.46, .46, .05, q1, (.40, foot[2] - .18))
    boom += _ears("CRANE EAR", eye[0], eye[2], .15, -.45, .45, .05, q2, (eye[0], eye[2] + .34))
    w = on(.72, 0, .98)
    boom += [PL.cyl("CRANE WINCH", "steel", w - [0, .30, 0], w + [0, .30, 0], .27, 22, q2)] + [PL.cyl("CRANE WINCH", "gear", w + [0, y, 0], w + [0, y + .05, 0], .40, 24, q2) for y in (-.36, .31)] + [PL.cyl("CRANE WINCH MOTOR", "gear", w + [0, .36, 0], w + [0, .66, 0], .17, 16, q2)]
    boom += [PL.slab("CRANE WINCH FOOT", C, w[0] - .40, w[0] + .40, y - .04, y + .04, w[2] - .56, w[2] + .10, .03, q2) for y in (-.42, .44)]
    # its end with the folded jib
    u2 = E([d2[2], 0, -d2[0]]) * -1
    arm = [F._box_beam("CRANE JIB", C, tip - d2 * .30, end - d2 * .10, .44, .54, .34, .36, q3), PL.cyl("CRANE PIN", "steel", tip + [0, -.40, 0], tip + [0, .40, 0], .10, 14, q3)]
    boom += _ears("CRANE EAR", tip[0], tip[2], .24, -.34, .34, .05, q2, (tip[0] - .62, tip[2] + .02))
    ga, gb = on(.60 * long, 0, .56), tip - d2 * .34 + u2 * .34
    boom += _ears("CRANE EAR", ga[0], ga[2], .13, -.20, .20, .04, q2, (ga[0], ga[2] - .30))
    boom += _ram(ga, gb, .105, q2, .55)
    arm += _ears("CRANE EAR", gb[0], gb[2], .12, -.18, .18, .04, q3, (tip[0] - d2[0] * .26, tip[2] - d2[2] * .26))
    s1, s2 = on(long - .30, 0, .62), end + u2 * .0
    for c, node, ps, big in ((s1, q2, boom, .17), (s2, q3, arm, .25)):
        ps += [PL.cyl("CRANE SHEAVE", "gear", c - [0, .035, 0], c + [0, .035, 0], big, 22, node), PL.cyl("CRANE PIN", "steel", c - [0, .16, 0], c + [0, .16, 0], .045, 10, node)] + [PL.slab("CRANE CHEEK", C, c[0] - .10, c[0] + .10, c[1] + y - .015, c[1] + y + .015, c[2] - big * .9, c[2] + big * .4, .01, node) for y in (-.10, .10)]
    boom.append(PL.tube("CRANE LINE", "steel", [w + [0, 0, .28], s1 + [-.02, 0, .17]], .016, 6, q2))
    arm.append(PL.tube("CRANE LINE", "steel", [s1 + [.17, 0, 0], end + d2 * -.1 + E([.27, 0, .1]), end + [.26, 0, 0]], .016, 6, q3))
    # rope, block and hook: two parts of rope, a block with its cheeks and weights, the hook on its swivel
    drop = 1.15
    for q in (-.25, .25):
        arm.append(PL.tube("CRANE ROPE", "steel", [end + [q, 0, 0], end + [q * .62, 0, -drop]], .016, 6, q3))
    b0 = end - [0, 0, drop + .12]
    arm += [PL.cyl("CRANE BLOCK SHEAVE", "gear", b0 - [0, .04, 0], b0 + [0, .04, 0], .17, 20, q3)] + [PL.cyl("CRANE BLOCK", "yellow", b0 + [0, y - .035, 0], b0 + [0, y + .035, 0], .23, 22, q3) for y in (-.09, .09)] + [PL.slab("CRANE BLOCK", "yellow", b0[0] - .12, b0[0] + .12, b0[1] - .12, b0[1] + .12, b0[2] - .36, b0[2] - .12, .02, q3), PL.cyl("CRANE SWIVEL", "steel", b0 - [0, 0, .36], b0 - [0, 0, .47], .055, 12, q3)]
    k0 = b0 - [0, 0, .66]
    arm += [PL.tube("CRANE HOOK", "steel", [k0 + [0, 0, .20], *[k0 + E([.15 * math.sin(a), 0, -.0 + .15 * math.cos(a)]) for a in np.linspace(.35, 4.3, 12)]], [.045, *np.interp(np.linspace(0, 1, 12), [0, .45, 1], [.045, .062, .018])], 9, q3)]
    if fine:
        arm += [PL.tube("CRANE LATCH", "steel", [k0 + [-.02, 0, .14], k0 + [-.13, 0, .0]], .012, 5, q3)]
    # for sea the boom lies in a rest
    if rest is not None:
        xr = .70 * long
        z = h + .20 + Ht + d1[2] * xr - .36
        p = at + [xr + pin[0], 0, 0]
        parts += [PL.slab("BOOM REST", C, p[0] - .14, p[0] + .14, p[1] - .46, p[1] + .46, z - .16, z, .02), PL.slab("BOOM REST PAD", "rubber", p[0] - .14, p[0] + .14, p[1] - .22, p[1] + .22, z, z + .05, 0)] + [PL.slab("BOOM REST", C, p[0] - .12, p[0] + .12, p[1] + y - .03, p[1] + y + .03, z - .05, z + .46, .01) for y in (-.42, .42)]
        parts += [PL.tube("BOOM REST POST", C, [(p[0], p[1], rest), (p[0], p[1], z - .1)], .11, 14), PL.slab("BOOM REST POST", C, p[0] - .30, p[0] + .30, p[1] - .30, p[1] + .30, rest, rest + .05, .01)] + [PL.tube("BOOM REST STAY", C, [(p[0], p[1] + y * 1.0, z - .12), (p[0], p[1], z - 1.0)], .045, 8) for y in (-.40, .40)]
    parts += [p.moved(t=base, node=p.node) for p in (*slew, *boom, *arm)]
    return parts, moves
