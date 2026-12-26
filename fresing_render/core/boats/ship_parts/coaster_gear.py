"""What stands on a coaster (task 0892e): the ribbed coaming round her hold, pontoon hatch covers, the gantry that lifts and carries them, what lies in the hold, breakwater, masts that lie down, a
free-fall lifeboat, anchors in their pockets. Metres; used by ``coasters.py``."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G, hull as H
from ..boat_kit import box, by, cyl, light
from ..hull import arrays
from ..model import Model, Move
from ...vehicles import kit
from ...vehicles.kit import part, revolve, tube

E = np.array
GREY, LID = "louvre", "crate"


# --------------------------------------------------------------------------------------------- hold
def coaming(x0, x1, hw, z0, z1, most, step=1.72, room=None):
    """The wall round the hold: plate, a wide flange with its rail on top, a stringer, ribs outside it. ``most`` = how far the ribs reach out on deck, ``room`` = f(x): how much deck there is."""
    h, out = z1 - z0, []
    L, m = x1 - x0, (x0 + x1) / 2
    for s in (1, -1):
        out += [box("COAMING", GREY, (L + .2, .05, h), (m, s * (hw + .025), z0 + h / 2), 0, seg=0), box("COAMING FLANGE", GREY, (L + .3, .54, .05), (m, s * (hw + .27), z1 - .025), .008), box("COAMING RAIL", "steel", (L + .2, .07, .06), (m, s * (hw + .44), z1 + .03), .008)]
        if light():
            continue
        out += [box("COAMING STRINGER", GREY, (L + .1, .16, .025), (m, s * (hw + .12), z0 + h * .52), 0, seg=0)]
        n = max(4, int(round(L / step)))
        for k in range(n + 1):
            x = x0 + L * k / n
            rib = max(.27, min(most, room(x) - .12)) if room else most
            S = [(0, 0), (rib, 0), (rib, .10), (.26, h * .62), (.26, h - .05), (0, h - .05)]
            V, T = arrays(H.prism([(s * a, b) for a, b in S], -.012, .012).rotate([90, 0, 90]).translate([x, s * (hw + .045), z0]))
            out.append(part("COAMING RIB", GREY, V, T, 25))
            if K.close():
                out.append(box("COAMING RIB", GREY, (.11, .025, h * .60), (x, s * (hw + .045 + .26 + (rib - .26) * .5), z0 + h * .34), 0, seg=0).moved(E([[1, 0, 0], [0, math.cos(a := s * math.atan2(rib - .26, h * .62 - .10)), -math.sin(a)], [0, math.sin(a), math.cos(a)]]), E([0, 0, 0]) + _about(a, s * (hw + .045 + .26 + (rib - .26) * .5), z0 + h * .34)))
    for x, d in ((x0, -1), (x1, 1)):
        out += [box("COAMING", GREY, (.05, 2 * hw + .1, h), (x + d * .025, 0, z0 + h / 2), 0, seg=0), box("COAMING FLANGE", GREY, (.30, 2 * hw + 1.06, .05), (x + d * .15, 0, z1 - .025), .008)]
        if not light():
            for y in np.arange(-hw + 1.0, hw - .5, 1.9):
                out.append(part("COAMING RIB", GREY, *arrays(H.side_prism([(x, z0), (x + d * .55, z0), (x + d * .16, z0 + h * .7), (x + d * .16, z1 - .05), (x, z1 - .05)], y - .012, y + .012)), 25))
    return K.boxed(out)


def _about(a, y, z):
    """The shift that keeps (y, z) in its place when it is turned by ``a`` about the ship's length."""
    return E([0, y - (math.cos(a) * y - math.sin(a) * z), z - (math.sin(a) * y + math.cos(a) * z)])


def cover(l, w, t, lid=False, node="body"):
    """One pontoon cover, its underside at z = 0: plate, skirt, a lip over the joint, sockets for containers, lifting lugs."""
    if light():
        return [box("HATCH", LID, (l, 2 * w, t), (0, 0, t / 2), 0, node, seg=0)]
    q = l / 2 - .03
    out = [box("HATCH", LID, (2 * q, 2 * w, t - .10), (0, 0, (t - .10) / 2 + .02), .015, node), box("HATCH TOP", LID, (2 * q - .02, 2 * w + .06, .08), (0, 0, t - .05), .012, node), box("HATCH JOINT", "gear", (.07, 2 * w - .1, .03), (l / 2, 0, t - .045), 0, node, seg=0)]
    for s in (1, -1):
        out += [box("HATCH SKIRT", LID, (.06, .03, t - .14), (x, s * (w + .012), t / 2 - .02), 0, node, seg=0) for x in np.linspace(-q + .25, q - .25, by(7, 4, 2))]
        out += [box("HATCH LUG", "gear", (.22, .10, .10), (x, s * (w + .02), t * .45), .015, node, seg=0) for x in (-q * .62, q * .62)]
        for y in (w * .22, w * .74):
            out += [box("HATCH SOCKET", "gear", (.30, .22, .035), (x, s * y, t - .002), .006, node, seg=None if K.close() else 0) for x in (-q + .28, q - .28)]
    if lid:
        out += [p.moved(node=node) for p in K.manhole((.15 * l, .52 * w, t - .01), .34, LID)]
    return K.boxed(out)


def gantry(w, z0, h, l=2.6, lift=0.0, mat="gear", node="gantry", tall=True):
    """The crane that rides over the covers on the coaming's rails, drawn about its own middle: ``w`` = half its gauge, ``z0`` = the rail's top. Its four arms hang by ``lift`` over the cover's lugs."""
    P = []
    b = lambda n, s, c, r=.02, m=mat: P.append(box(n, m, s, c, r, node))                                    # noqa: E731
    for s in (1, -1):
        b("GANTRY SILL", (l, .22, .24), (0, s * w, z0 + .30))
        for d in (1, -1):
            x = d * (l / 2 - .22)
            P.append(cyl("GANTRY WHEEL", "steel", (x, s * w - .06, z0 + .165), (x, s * w + .06, z0 + .165), .13, by(22, 12, 6), node))
            b("GANTRY TRUCK", (.40, .26, .20), (x, s * w, z0 + .24))
            b("GANTRY LEG", (.20, .22, h - .5), (x * .96, s * w, z0 + .4 + (h - .5) / 2))
        b("GANTRY SILL", (l * .96, .20, .18), (0, s * w, z0 + h - .18))
        if light():
            continue
        if tall:
            n = 2
            for k in range(n):
                a, c = z0 + .42 + (h - .7) * k / n, z0 + .42 + (h - .7) * (k + 1) / n
                e = (l / 2 - .28) * (1 if k % 2 else -1)
                P.append(tube("GANTRY BRACE", mat, [(e, s * w, a), (-e, s * w, c)], .035, by(8, 5, 3), node))
                b("GANTRY BRACE", (l * .84, .08, .08), (0, s * w, c), .008)
        b("GANTRY MOTOR", (.34, .20, .20), (-l * .18, s * (w + .20), z0 + .32), .03, "crate_blue")
    for d in (1, -1):
        b("GANTRY BEAM", (.24, 2 * w + .2, .42), (d * (l / 2 - .22), 0, z0 + h - .20))
        if not light():
            P += [box("GANTRY WEB", mat, (.03, .05, .36), (d * (l / 2 - .22) + e * .13, y, z0 + h - .20), 0, node, seg=0) for y in np.linspace(-w + .5, w - .5, by(9, 6, 2)) for e in (1, -1)]
    if not light():
        b("GANTRY WALK", (l - .7, 2 * w - .4, .03), (0, 0, z0 + h - .05), .006, "steel")
        top = [(d * (l / 2 - .14), y, z0 + h + .01) for d, y in ((1, -w), (1, w), (-1, w), (-1, -w), (1, -w))]
        P += [p.moved(node=node) for p in K.rail(top, 1.0, (.5,), 1.6, .020, mat=mat, low=False, feet=False)]
        b("GANTRY HOIST", (.8, .9, .5), (0, -w * .45, z0 + h + .25), .05, "crate_blue")
        b("GANTRY CABINET", (.35, .8, .95), (-.2, w * .55, z0 + h + .48), .02, "house")
        P += [p.moved(node=node) for p in F.ladder((-l / 2 + .02, w + .16, z0 + .5), (-l / 2 + .02, w + .16, z0 + h + .9), .40, mat=mat)]
        P += [box("LADDER ARM", mat, (.24, .05, .05), (-l / 2 + .10, w + e, z0 + q), .005, node) for e in (-.02, .10) for q in (.9, h - .3)]
        for d in (1, -1):
            P += [tube("GANTRY WIRE", "steel", [(d * l * .30, s * (w - .16), z0 + h - .25), (d * l * .30, s * (w - .16), z0 + lift + .62)], .014, 4, node) for s in (1, -1)]
            P += [box("GANTRY HOOK", "signal", (.16, .08, .50), (d * l * .30, s * (w - .16), z0 + lift + .42), .015, node) for s in (1, -1)]
    return K.boxed(P)


# --------------------------------------------------------------------------------------------- what lies in the hold
def in_hold(kind, x0, x1, hw, z, top, seed=5):
    """Cargo between x0 and x1 on the floor at ``z`` as high as ``top``: ``coils``, ``bags``, ``grain`` or ``timber``."""
    rnd = np.random.default_rng(seed)
    L, out = x1 - x0, []
    if light():
        m = {"coils": "gear", "bags": "white", "grain": "crate_tan", "timber": "timber"}[kind]
        return [box("CARGO", m, (L - .1, 2 * hw - .3, top - z - .3), ((x0 + x1) / 2, 0, (top + z - .3) / 2), 0, seg=0)]
    if kind == "grain":
        n, m = by(30, 16, 6), by(26, 14, 6)
        u, w = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing="ij")
        q = top - .9 + .55 * np.exp(-((u - .5) * 2.6) ** 2 - (w * 1.5) ** 2) + .10 * np.sin(5 * u + 3 * w) + rnd.uniform(-.015, .015, u.shape)
        V = np.stack([x0 - .38 + u * (L + .76), w * (hw + .38), q], -1).reshape(-1, 3)
        i = np.arange(n * m).reshape(n, m)
        a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
        return [part("GRAIN", "crate_tan", V, np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]), 60)]
    if kind == "coils":                                                                              # on their sides in cradles of timber, a second row in the valleys
        r, w = .72, 1.35
        nx, ny = int((L - .2) / (2 * r + .06)), int((2 * hw - .3) / (w + .16))
        low, z = z, top - 2.9
        out.append(box("HOLD FLOOR", "timber", (L, 2 * hw - .1, z - low), ((x0 + x1) / 2, 0, (z + low) / 2), 0, seg=0))
        S = [(.27, -w / 2), (r - .03, -w / 2), (r, -w / 2 + .03), (r, w / 2 - .03), (r - .03, w / 2), (.27, w / 2)]
        for row in range(2):
            for i in range(nx - row):
                for j in range(ny):
                    c = (x0 + L / 2 + (i - (nx - row - 1) / 2) * (2 * r + .06), (j - (ny - 1) / 2) * (w + .16) + rnd.uniform(-.03, .03), z + r + row * 1.27)
                    out.append(F.outward(revolve("COIL", ("steel", "crate", "steel", "louvre")[int(rnd.integers(4))], S, by(24, 12, 7), "y", 32, closed=True)).moved(t=c))
                    if K.close():
                        out += [tube("COIL STRAP", "gear", [(c[0] + (r + .004) * math.cos(t), c[1] + e, c[2] + (r + .004) * math.sin(t)) for t in np.linspace(0, 6.283, 18, endpoint=False)], .010, 4, closed=True) for e in (-.3, .3)]
        return K.boxed(out)
    if kind == "bags":
        s = 1.0
        nx, ny = int((L - .1) / (s + .05)), int((2 * hw - .1) / (s + .05))
        out.append(box("CARGO", "lining", (L - .2, 2 * hw - .3, top - 2.10 - z), ((x0 + x1) / 2, 0, (top - 2.10 + z) / 2), 0, seg=0))
        for i in range(nx):
            for j in range(ny):
                c = (x0 + L / 2 + (i - (nx - 1) / 2) * L / nx, (j - (ny - 1) / 2) * 2 * (hw - .05) / ny)
                h = 1.05 + rnd.uniform(-.08, .08)
                out += F.turned([box("BIG BAG", "white", (s, s, h), (0, 0, h / 2), by(.16, .12, 0), seg=by(2, 1, 0)), box("BIG BAG MOUTH", "white", (.30, .30, .12), (0, 0, h + .04), .05)] + [tube("BIG BAG LOOP", "crate_blue", F._soft([(a * .42, b * .42, h - .06), (a * .34, b * .34, h + .20), (a * .20, b * .42, h - .04)], .08), .018, 4) for a in (1, -1) for b in (1, -1) if K.close()], z=rnd.uniform(-4, 4), t=(*c, top - 2.15))
        return K.boxed(out)
    wy, wz, n = 1.15, 1.05, int((2 * hw - .1) / 1.2)                                                 # packs of sawn wood in their foil and straps
    for row in range(2):
        for j in range(n):
            y, zz = (j - (n - 1) / 2) * 2 * (hw - .05) / n, top - 2.45 + row * (wz + .07)
            for k in range(max(1, round(L / 5.6))):
                l = L / max(1, round(L / 5.6)) - .12
                x = x0 + (k + .5) * (l + .12) + rnd.uniform(-.04, .04)
                foil = rnd.random() < .45
                if foil:
                    out.append(box("WOOD PACK", ("white", "crate_blue")[int(rnd.integers(2))], (l * .97, wy, wz), (x, y, zz + wz / 2), .03))
                else:
                    m = by(6, 4, 2)
                    out += [box("WOOD PACK", ("crate_tan", "ochre")[(i + j) % 2], (l - .05 * ((i * 7) % 3), wy, wz / m - .012), (x, y, zz + wz * (i + .5) / m), 0, seg=0) for i in range(m)]
                out += [box("WOOD STRAP", "gear", (.03, wy + .012, wz + .012), (x + q * l, y, zz + wz / 2), 0, seg=0) for q in (-.3, .3)] + [box("BEARER", "timber", (.10, wy, .07), (x + q * l, y, zz - .035), 0, seg=0) for q in (-.35, .35)]
    out.append(box("CARGO", "timber", (L - .2, 2 * hw - .3, top - 2.52 - z), ((x0 + x1) / 2, 0, (top - 2.52 + z) / 2), 0, seg=0))
    return K.boxed(out)


# --------------------------------------------------------------------------------------------- forward
def breakwater(x, z, w, h=1.25, ears=2.6, mat="house"):
    """The white plate across the forecastle that throws the sea aside, over it two tall ears with dark tops that catch the spray, one each side of the mast."""
    out = []
    S = [(x + 1.0, 0), (x + .75, w * .35), (x, w * .92)]
    P = E([(a, b, z) for a, b in S], float)
    N = G.outward(P)
    out += [K.sheet("BREAKWATER", mat, P, P + N * .22 + [0, 0, h], .012, -N), tube("BREAKWATER EDGE", mat, P + N * .22 + [0, 0, h], .035, by(9, 6, 4))]
    if not light():
        for a, b in S[:2]:
            out.append(part("BREAKWATER STAY", mat, *arrays(H.side_prism([(a - .65, z), (a - .02, z), (a + .15, z + h - .06)], b + .02, b + .045)), 25))
    a, b0, b1 = x - .10, w * .40, w * .72
    e = [part("BREAKWATER EAR", mat, *arrays(H.side_prism([(a, z), (a + .34, z), (a + .30, z + ears), (a - .10, z + ears + .15)], b0, b1)), 25), part("BREAKWATER EAR", "black", *arrays(H.side_prism([(a - .12, z + ears * .72), (a + .36, z + ears * .72), (a + .60, z + ears + .22), (a - .14, z + ears + .35)], b0 - .03, b1 + .03)), 25)]
    return G.both(K.boxed(out + e))


def mast_down(node, at, h, mat="house", rake=0.0, yards=(.55, .78), foot=.9, title="Mast", angle=0.0, down=90.0, r=.11, ladder=True):
    """A mast on its hinge: ``angle`` degrees laid down about the line across her at ``at`` (+ forward, − aft). -> parts, moves, f(share of its height) -> the point now"""
    x, y, z = at
    P = [tube("MAST", mat, [(0, 0, 0), (0, 0, h * .78), (0, 0, h * .80), (0, 0, h)], [r, r * .8, r * .4, r * .3], by(20, 11, 6), node), box("MAST HINGE", "gear", (.30, .34, .16), (0, 0, .02), .02, node)]
    for q in yards:
        P.append(tube("MAST YARD", mat, [(0, -.75, h * q), (0, .75, h * q)], .026, by(8, 5, 4), node))
        if not light():
            P += [p.moved(node=node) for p in K.mushroom((0, .62, h * q)) + K.whip((0, -.62, h * q), .9, (0, 0), .008)] + [box("LAMP SHELF", mat, (.34, .16, .02), (.14, 0, h * q - .22), .004, node)]
    if not light() and ladder:
        P += [p.moved(node=node) for p in F.ladder((-.42, 0, .5), (-.42, 0, h * .82), .38, mat=mat)] + [box("LADDER ARM", mat, (.42, .05, .04), (-.21, 0, q), 0, node, seg=0) for q in np.arange(.8, h * .8, 1.6)]
        if h > 5:                                                                                    # hoops round the ladder
            P += [tube("LADDER HOOP", mat, [(-.42 + .02, s * .19, q) for s in (1,)] + [(-.42 - .34 * math.sin(t), .32 * math.cos(t), q) for t in np.linspace(.25, 2.9, by(9, 6, 4))] + [(-.40, -.19, q)], .014, 4, node) for q in np.arange(2.4, h * .82, 1.0)]
            P += [tube("LADDER HOOP", mat, [(-.42 - .34 * math.sin(t), .32 * math.cos(t), q) for q in (2.4, 2.4 + math.floor((h * .82 - 2.4) - .001))], .012, 4, node) for t in (.9, math.pi / 2, 2.24)]
            P += [box("MAST PLATFORM", mat, (.9, 1.1, .03), (.25, 0, h * .66), .006, node)]
    a = math.radians(angle)
    R = E([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    parts = [p.moved(R, (x, y, z + foot), node=node) for p in P]
    parts += [box("MAST POST", mat, (.10, .10, foot + .12), (x - .02, y + s * .24, z + (foot + .12) / 2), .012) for s in (1, -1)] + [cyl("MAST PIN", "steel", (x, y - .33, z + foot), (x, y + .33, z + foot), .035), box("MAST FOOT", mat, (.7, .8, .04), (x, y, z + .02), .01)]
    if not light():
        parts += [tube("MAST STRUT", mat, [(x - .06, y + s * .24, z + foot - .1), (x - .55 * (1 if angle >= 0 and down > 0 else -1), y + s * .30, z + .03)], .035, 6) for s in (1, -1)]
    lo, hi = sorted((-angle, down - angle))
    return K.boxed(parts), {node: Move((x, y, z + foot), (0, 1, 0), "turn", lo, hi, title=title)}, lambda q, d=0.0: tuple(E([x, y, z + foot]) + R @ E([d, 0, h * q]))


def anchor_in(f, x, z, k=1.0, deep=.16):
    """An anchor hove up in its pocket, both sides: shank in the pipe, crown and flukes against the plate."""
    from ._offshore import on_side
    out = []
    for s in (1, -1):
        q = on_side(f, x, z, s, 1.0, 1.0)
        c = q.o + (q.u + q.v) * .5 - q.n * deep
        R = np.stack([q.u, q.v, q.n], 1)
        P = [box("ANCHOR", "gear", (.16 * k, .95 * k, .14 * k), (0, .18 * k, 0), .03), box("ANCHOR", "gear", (.95 * k, .24 * k, .26 * k), (0, -.34 * k, .03), .06)]
        P += [part("ANCHOR", "gear", *arrays(H.prism([(e * .22 * k, -.42 * k), (e * .50 * k, -.42 * k), (e * .40 * k, .34 * k)], -.05 * k, .07 * k)), 25) for e in (1, -1)]
        out += [p.moved(R, c) for p in P]
    return K.boxed(out)


# --------------------------------------------------------------------------------------------- the screw
def _blade(v):
    """The rudder: x of its stock, its length, its top and foot. It hangs from the hull right behind the screw."""
    x, _y, z, r, top = v.spots[0]
    c = 1.42 * r
    return x - .42 * r - .30 * c, c, top - .10, -v.draught + .16


def screw(v):
    """One screw in the middle, free or in a ring, behind it a rudder with an end plate that hangs from the hull."""
    x, y, z, r, top = v.spots[0]
    with kit.at_level("close" if K.close() else "near" if not light() else "light"):
        parts, moves = F.propeller((x, y, z), r * .985, 4, "prop_m")
    parts += [cyl("STERN TUBE", "hull", (x + .22 * r, y, z), (x + 2.2 * r, y, z), .17 * r, by(24, 14, 7), r2=.24 * r)]
    if v.ring == "ring":
        t = np.linspace(-.5, .5, by(9, 6, 3))
        S = [*((1.08 * r + .13 * r * max(0, 1 - (2 * q) ** 2) ** .5, q * r) for q in t), *((1.03 * r + .03 * r * abs(2 * q) ** 2, q * r) for q in t[::-1])]
        parts.append(F.outward(revolve("NOZZLE", "hull", S, by(56, 30, 12), "x", 35, closed=True)).moved(t=(x, y, z)))
        parts.append(box("NOZZLE HEAD", "hull", (.9 * r, .5 * r, max(.05, top - z - 1.10 * r) + .5), (x + .1 * r, y, z + 1.10 * r + (max(.05, top - z - 1.10 * r) + .5) / 2), .03 * r))
    s, c, hi, lo = _blade(v)
    got, mv = F.rudder((s, y, hi), hi - lo, c, .17 * r, "rudder_m")
    parts += [p for p in got if p.name != "RUDDER STOCK"] + [cyl("RUDDER STOCK", "steel", (s, y, hi - .05), (s, y, top + .35), .13 * r, by(20, 12, 7), "rudder_m")]
    parts += [box("RUDDER PLATE", "hull", (c * 1.04, .34 * r, .04), (s - .22 * c, y, lo), .012, "rudder_m"), cyl("RUDDER TRUNK", "hull", (s, y, hi + .03), (s, y, top + .30), .24 * r, by(24, 14, 7))]
    return Model(K.dressed(K.seen(parts)), moves={**moves, **mv})


def screw_rooms(v):
    x, y, z, r, top = v.spots[0]
    s, c, hi, lo = _blade(v)
    R = 1.24 * r
    return (x - .6 * r, x + .6 * r, y - R, y + R, z - R, z + R), (s - .8 * c, x + 2.3 * r, y - .3 * r, y + .3 * r, lo - .05, max(top + .5, z + 1.1 * r + .5))


# --------------------------------------------------------------------------------------------- aft
def free_fall(at, slope=32.0, l=5.6, mat="orange"):
    """A closed lifeboat on its slide over the stern, bow aft and down. ``at`` = the foot of the slide's fore end."""
    P = []
    n = by(12, 7, 4)
    u = np.linspace(0, 1, n + 1)
    b = 1.05 * (1 - np.abs(2 * u - 1) ** 3.2 * .94)
    x = l * (.5 - u)
    A = [[(x[i], b[i] * math.cos(t), (.95 if math.sin(t) > 0 else .80) * math.sin(t) * (.35 + .65 * b[i] / 1.05)) for i in range(n + 1)] for t in np.linspace(-math.pi / 2, math.pi / 2, by(11, 7, 4) + 1)]
    A = E(A)[:, ::-1]
    A[0, :, 1] = A[-1, :, 1] = 0
    P.append(part("LIFEBOAT", mat, *arrays(G.closed(A)), 40))
    P += [box("LIFEBOAT TOWER", mat, (.95, .85, .62), (l * .30, 0, .98), .10)]
    if not light():
        P += [box("LIFEBOAT WINDOW", "glass", (.02, .60, .26), (l * .30 + s * .478, 0, 1.10), .004) for s in (1, -1)] + [box("LIFEBOAT WINDOW", "glass", (.55, .02, .24), (l * .30, s * .428, 1.10), .004) for s in (1, -1)]
        P += [tube("LIFEBOAT RUBBING STRIP", "white", [(p[0], s * (abs(p[1]) + .012), p[2]) for p in A[len(A) // 2]], .035, by(8, 5, 4)) for s in (1, -1)]
        P += [box("LIFEBOAT DOOR", "white", (.04, .62, .85), (l * .47, 0, .20), .02)]
    a = math.radians(slope)
    R = E([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])                   # aft end lower
    h = 1.15 + l * .5 * math.sin(a)
    c = E(at, float) + E([-l * .5 * math.cos(a), 0, h + .95])
    out = [p.moved(R, c) for p in P]
    g = lambda q, w: tuple(c + R @ E([q, w, -.72]))                                                       # noqa: E731
    out += [tube("LIFEBOAT SLIDE", "house", [g(l * .55, s * .55), g(-l * .62, s * .55)], .09, by(10, 7, 4)) for s in (1, -1)]
    for q in (l * .5, -l * .18):
        t = [g(q, s * .55) for s in (1, -1)]
        out += [tube("LIFEBOAT POST", "house", [(p[0], at[1] + (p[1] - at[1]) * 1.25, at[2]), p], .075, by(10, 7, 4)) for p in t] + [tube("LIFEBOAT POST", "house", [t[0], t[1]], .05, by(8, 6, 4))]
        if not light():
            out.append(tube("LIFEBOAT POST", "house", [(t[0][0], at[1] + (t[0][1] - at[1]) * 1.25, at[2] + .1), t[1]], .035, 6))
    return K.boxed(out)


def flag(x, z):
    """A bare flagstaff over the stern, in its socket on the bulwark's edge at height ``z``."""
    return [cyl("FLAG SOCKET", "gear", (x, 0, z - .02), (x - .07, 0, z + .30), .055, by(12, 7, 4)), tube("FLAG STAFF", "house", [(x - .01, 0, z + .04), (x - .45, 0, z + 1.9)], .026, by(8, 5, 4))] + ([] if light() else [cyl("FLAG KNOB", "house", (x - .455, 0, z + 1.88), (x - .47, 0, z + 1.97), .045, 8)])


def windlass(at, k=1.0, mat="gear"):
    """The anchor winch across the forecastle: two chain wheels with their brakes, a rope drum and a warping end each side, gear and motor in the middle."""
    b = lambda n, m, s, c, r=.012: box(n, m, s, c, r)                                                      # noqa: E731
    P = [b("WINDLASS BED", mat, (1.3, 4.2, .10), (0, 0, .05)), cyl("WINDLASS SHAFT", "steel", (0, -2.35, .78), (0, 2.35, .78), .07, by(16, 9, 5)), b("WINDLASS GEAR", mat, (.85, .42, 1.05), (-.05, 0, .60), .05)]
    if not light():
        P += [cyl("WINDLASS MOTOR", "crate_blue", (-.45, .1, .55), (-1.0, .1, .55), .20, by(24, 14, 6)), b("WINDLASS MOTOR", mat, (.6, .3, .34), (-.72, .1, .22))]
    for s in (1, -1):
        P += [b("WINDLASS STAND", mat, (.62, .07, .95), (0, s * y, .52)) for y in (.62, 1.98)]
        P += [cyl("WINDLASS WHEEL", "steel", (0, s * .72, .78), (0, s * .92, .78), .30, by(28, 16, 7)), cyl("WINDLASS WHEEL", mat, (0, s * .68, .78), (0, s * .73, .78), .42, by(32, 18, 8)), cyl("WINDLASS WHEEL", mat, (0, s * .91, .78), (0, s * .96, .78), .42, by(32, 18, 8)),
              cyl("WINDLASS BRAKE", "steel", (0, s * .96, .78), (0, s * 1.08, .78), .46, by(36, 20, 8)), cyl("WINCH FLANGE", mat, (0, s * 1.16, .78), (0, s * 1.20, .78), .48, by(36, 20, 8)), cyl("WINCH FLANGE", mat, (0, s * 1.84, .78), (0, s * 1.88, .78), .48, by(36, 20, 8)),
              cyl("WINCH ROPE", "rope_new", (0, s * 1.19, .78), (0, s * 1.85, .78), .36, by(36, 20, 8)), cyl("WARPING END", mat, (0, s * 2.02, .78), (0, s * 2.34, .78), .17, by(24, 14, 6), r2=.21)]
        if not light():
            P += [tube("WINDLASS LEVER", "signal", [(.36, s * 1.02, .54), (.62, s * 1.02, .62), (.62, s * 1.02, 1.12)], .02, 6)]
    return F.turned([p.moved(np.eye(3) * k) for p in K.boxed(P)], t=at)
