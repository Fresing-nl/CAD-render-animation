"""A generator under its hood (task 0891g): a sheet-metal house on a tray that catches what leaks, doors on both sides, the panel behind a flap, the diesel with its
alternator inside.

The house reaches from ``rear`` to ``nose``, from ``under`` to ``deck``; the tray's top is ``floor``.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, prism, rbox, solid
from . import power_kit as P
from ._kit import Bench, Body, Drive, Extra, Move, Node, Number, Put, Rig, Shape
from .site_shell import letters, mesh

ASKS = ("rear", "nose", "under", "floor", "deck", "width", "n")
T = .036                                                              # the walls


@dataclass(frozen=True)
class Look:
    round_: float = .075                                              # the roof's long edges
    roof: str = "body"
    stack: bool = False                                               # its exhaust stands on the roof
    slats: tuple = (.16, .84, .10, .46)                               # where a door has louvres, as shares
    lines: tuple = (.62,)


NOW, OLD = Look(), Look(.016, "body", True, (.10, .90, .52, .90), (.12, .30))


def leaves(v) -> list:
    """The doors: (which, side, hinge x, way it reaches from there, length, foot z, height)."""
    n = int(dict(v.n)["doors"])
    a, c = v.rear + dict(v.n)["cabin"], v.nose - .10 - dict(v.n)["blow"]
    gap = .07
    L = (c - a - (n - 1) * gap) / n
    z0, z1 = v.floor + .035, v.deck - .135 * min(1.0, (v.deck - v.under) / 1.5)
    out = []
    for s in BOTH:
        for i in range(n):
            x0 = a + i * (L + gap)
            d = 1 if i == 0 else -1                                   # the rearmost turns to the rear, the others forward
            out.append((i, s, x0 if d > 0 else x0 + L, d, L, z0, z1 - z0))
    return out


def ends(v) -> dict:
    """What is in the rear end: the flap (y half, z from, z to), the row of sockets."""
    w, z0, z1 = v.width / 2, v.floor, v.deck
    h = z1 - z0
    ph = min(.40, .34 * h)
    top = z1 - .115
    s0 = z0 + .10 + max(0.0, .8 * (h - 1.15))                         # a tall one has them at a hand's height, a hatch for thick cables under them
    return {"w": min(.31, w - .115), "z0": top - ph, "z1": top, "sock": (w - .115, s0, min(s0 + .27, top - ph - .07))}


def house(q):
    @drawn
    def make(v):
        b, n = Bench(v), dict(v.n)
        x0, x1, w, zu, zf, z1 = v.rear, v.nose, v.width / 2, v.under, v.floor, v.deck
        k, near = n["kva"], X.near()
        # ---- the tray: a folded sheet with its lashing holes, a drain
        o = [(x0 + .012, zu), (x1 - .012, zu), (x1 - .012, zf), (x0 + .012, zf)]
        b.add(X.slab("TRAY", "blackpaint", rounded(o, .004, 1), SIDE, -w + .010, w - .010, pick(.003, 0, 0), seg=1))
        e = ends(v)
        r = min(q.round_, .3 * w)
        # ---- the house
        if not near:
            b.add(X.slab("CANOPY", "body", rounded([(-w, zf), (w, zf), (w, z1), (-w, z1)], [0, 0, r, r], 1), FRONT, x0, x1, 0))
            b.add(rbox("GRILLE", "dark", (.004, 1.5 * w, .5 * (z1 - zf)), (x1 + .001, 0, (z1 + zf) / 2), 0, 0), rbox("PANEL", "dark", (.004, 2 * e["w"], e["z1"] - e["z0"]), (x0 - .001, 0, (e["z1"] + e["z0"]) / 2), 0, 0))
            b.boxes = [((x1 - x0, 2 * w, z1 - zu), ((x0 + x1) / 2, 0, (z1 + zu) / 2))]
            return b.done()
        pts, rr = [(-w, zf), (w, zf), (w, z1), (-w, z1)], [.004, .004, r, r]
        M = X.cushion(pts, rr, FRONT, x0, x1, .014, pick(9, 4, 1), pick(5, 2, 1))
        c = X.Curve(pts, rr, FRONT, x0, x1, .014)
        M = M - prism(cross(rounded([(-w + T, zf - .1), (w - T, zf - .1), (w - T, z1 - T), (-w + T, z1 - T)], [0, 0, max(r - T, .004), max(r - T, .004)], pick(5, 2, 1))), FRONT, x0 + T, x1 - T)
        for _i, s, xh, d, L, z, H in leaves(v):
            M = M - prism(cross(P.rect(min(xh, xh + d * L), max(xh, xh + d * L), z, z + H, .012, pick(5, 2, 1))), SIDE, *sorted((s * (w - .2), s * (w + .1))))
        gz = (zf + .13, z1 - .17)
        gw = w - .15
        M = M - prism(cross(P.rect(-gw, gw, *gz, .02)), FRONT, x1 - .2, x1 + .1) - prism(cross(P.rect(-e["w"], e["w"], e["z0"], e["z1"], .012)), FRONT, x0 - .1, x0 + .2) - prism(cross(P.rect(-e["sock"][0], e["sock"][0], *e["sock"][1:], .012)), FRONT, x0 - .1, x0 + .2)
        b.add(*mesh(x1, 0, gw, *gz, 1, 0.0, round((gz[1] - gz[0]) / .045)))
        # ---- a well in the roof for the lifting eye, one for the exhaust
        xm = (x0 + x1) / 2 + n["eye"]
        wells = [(xm - .15, xm + .15, .085, .10)]
        xe = x1 - .10 - n["blow"] / 2
        if not q.stack:
            wells.append((xe - .10, xe + .10, .17, .08))
        for a, c_, hw, deep in wells:
            M = M - prism(cross(P.rect(a, c_, -hw, hw, .012)), TOP, z1 - .2, z1 + .1)
            for s in BOTH:
                b.add(P.box("ROOF WELL", "blackpaint", a - .004, c_ + .004, s * hw, s * (hw + .004), z1 - deep, z1 - .006, 0), P.box("ROOF WELL", "blackpaint", (a if s < 0 else c_), (a if s < 0 else c_) + s * .004, -hw, hw, z1 - deep, z1 - .006, 0))
            b.add(P.box("ROOF WELL", "blackpaint", a - .004, c_ + .004, -hw - .004, hw + .004, z1 - deep - .004, z1 - deep, 0))
        b.add(*P.eye(xm, 0, z1 - .004, .070, .020, .026, mat="signal"))
        if q.stack:
            rs = .030 * (k / 60) ** .25
            b.add(tube("EXHAUST", "steel", [(xe, .5 * gw, z1 - .3), (xe, .5 * gw, z1 + .010)], rs, pick(18, 8, 5)), P.drum("EXHAUST FOOT", "blackpaint", rs * 1.7, 0, .012, (xe, .5 * gw, z1 - .001), (0, 0, 1), .002))
        else:
            rs = .034 * (k / 60) ** .25
            b.add(P.spun("EXHAUST", "steel", [(rs - .003, 0), (rs, 0), (rs, .066), (rs - .003, .066)], (xe, .07, z1 - .082), (0, 0, 1), pick(24, 10, 6)), P.drum("EXHAUST FOOT", "castiron", rs * 1.5, 0, .008, (xe, .07, z1 - .081), (0, 0, 1), .002))
            for y in np.linspace(-.15, .15, pick(9, 4, 1)):
                b.add(P.box("ROOF GRILLE", "blackpaint", xe - .10, xe + .10, y - .003, y + .003, z1 - .012, z1 - .004, 0))
        if K.close():                                                 # roof seams, a pressed line above the doors
            for x in (x0 + n["cabin"] - .035, x1 - .10 - n["blow"] + .035):
                M = M - (prism(cross([(x, -w - 1), (x + .004, -w - 1), (x + .004, w + 1), (x, w + 1)]), TOP, zf, z1 + .1) - prism(cross(rounded([(-w + .006, zf - 1), (w - .006, zf - 1), (w - .006, z1 - .006), (-w + .006, z1 - .006)], [0, 0, r, r], 9)), FRONT, x0 - 1, x1 + 1))
        b.add(X.true(solid("CANOPY", "body", M, 32), c))
        # ---- foam under the roof and on the end walls, the sheet wall of the electric cabinet
        lin = lambda xa, xb: b.add(X.slab("HOOD LINING", "seal", rounded([(-w + T + .004, zf + .03), (w - T - .004, zf + .03), (w - T - .004, z1 - T - .004), (-w + T + .004, z1 - T - .004)], [.01, .01, max(r - T, .004), max(r - T, .004)], pick(4, 1, 1)), FRONT, xa, xb, 0))      # noqa: E731
        lin(x0 + .235, x0 + .239)
        for xa, xb in ((x0 + .24, xm - .16), (xm + .16, xe - .11)):
            b.add(P.box("HOOD LINING", "seal", xa, xb, -w + r + .02, w - r - .02, z1 - T - .014, z1 - T - .001, 0))
        b.add(P.box("ELECTRIC CABINET", "greypaint", x0 + .239, x0 + .262, -w + .10, w - .10, zf + .12, z1 - .20, .006), *few(*[P.handle_x(x0 + .262, y_, (zf + z1) / 2) for y_ in (w - .16,)]))
        # ---- the rear end: the panel in its niche, sockets, terminals
        a, d = e["w"], .100
        b.add(P.box("PANEL NICHE", "blackpaint", x0 + d, x0 + d + .005, -a - .02, a + .02, e["z0"] - .02, e["z1"] + .02, 0))
        for s in BOTH:
            b.add(P.box("PANEL NICHE", "blackpaint", x0 + T - .002, x0 + d, s * a, s * (a + .004), e["z0"] - .004, e["z1"] + .004, 0), P.box("PANEL NICHE", "blackpaint", x0 + T - .002, x0 + d, -a, a, (e["z0"] if s < 0 else e["z1"]), (e["z0"] if s < 0 else e["z1"]) + s * .004, 0))
        b.add(*P.panel((x0 + d, 0, (e["z0"] + e["z1"]) / 2), (-1, 0, 0), 2 * a - .02, e["z1"] - e["z0"] - .02, 4))
        sw, s0, s1 = e["sock"]
        d = .078
        b.add(P.box("SOCKET BOX", "blackpaint", x0 + d, x0 + d + .005, -sw - .01, sw + .01, s0 - .01, s1 + .01, 0))
        for s in BOTH:
            b.add(P.box("SOCKET BOX", "blackpaint", x0 + T - .002, x0 + d, s * sw, s * (sw + .004), s0 - .004, s1 + .004, 0), P.box("SOCKET BOX", "blackpaint", x0 + T - .002, x0 + d, -sw, sw, (s0 if s < 0 else s1), (s0 if s < 0 else s1) + s * .004, 0))
        zs = s0 + .42 * (s1 - s0)
        kinds = [(.026, "gasred"), (.026, "gasred"), (.020, "blue"), (.020, "blue")] if k < 40 else [(.038, "gasred"), (.032, "gasred"), (.026, "gasred"), (.020, "blue"), (.020, "blue")]
        free, x = 2 * sw - .10 - sum(2.6 * r_ for r_, _m in kinds), sw - .05
        step = free / (len(kinds) - 1)
        for r_, m in kinds:
            x -= 1.3 * r_
            b.add(*P.socket((x0 + d, x, zs), (-1, 0, 0), r_, {"blue": "container"}.get(m, m)))
            if K.close():                                             # its fuse above it
                b.add(rbox("BREAKER", "greypaint", (.012, .030, .045), (x0 + d - .006, x, s1 - .042), .002, 1), rbox("BREAKER", "ink", (.010, .010, .014), (x0 + d - .016, x, s1 - .038), 0, 0))
            x -= 1.3 * r_ + step
        b.add(*few(P.knob((x0 - .0005, w - .062, e["z0"] + .06), (-1, 0, 0), .8)))
        b.add(*P.sign("warn", .062, (x0 - .0005, -(w - .060), e["z0"] + .07), (-1, 0, 0)))
        if s0 - zf > .38:                                             # the hatch where thick cables come out
            o = P.rect(-sw, sw, zf + .07, s0 - .07, .012, pick(5, 2, 1))
            b.add(X.slab("CABLE HATCH", "body", o, FRONT, x0 - .006, x0 + .004, pick(.003, 0, 0), seg=1))
            b.add(*few(*[X.screw((x0 - .006, y, z), (-1, 0, 0), .009, "zinc") for y in (-sw + .03, 0, sw - .03) for z in (zf + .10, s0 - .10)]))
        for s in BOTH:                                                # posts between the doors: earth, a sticker; a filler for fuel
            y = s * (w + .0005)
            b.add(*P.sign("warn", .07, (x1 - .10 - n["blow"] / 2, y, z1 - .30), (0, s, 0)))
        if K.close():
            xf, zfl = x1 - .10 - n["blow"] / 2, zf + .22
            b.add(P.drum("FUEL CAP", "blackpaint", .042, 0, .022, (xf, w, zfl), (0, 1, 0), .004, 26), P.box("FUEL CAP", "blackpaint", xf - .034, xf + .034, w + .020, w + .032, zfl - .006, zfl + .006, .003), P.drum("FUEL CAP", "zinc", .052, 0, .004, (xf, w, zfl), (0, 1, 0), 0, 28))
            for s in BOTH:
                b.add(*[p for x in (x0 + .12, x1 - .12) for p in (*P.drum_("DRAIN", x, s, w, (zu + zf) / 2),)])
        b.boxes = [((x1 - x0, 2 * w, z1 - zu), ((x0 + x1) / 2, 0, (z1 + zu) / 2))]
        return b.done()
    return make


# --------------------------------------------------------------------------------------------- inside
def stands(v) -> tuple:
    """(its size, cylinders, length, the cooler's rear face, the flywheel's face, its crankshaft's height)."""
    n = dict(v.n)
    s, cyl = n["eng"], int(n["cyl"])
    L = P.engine_long(s, cyl)
    xc = v.nose - .16 - n["blow"]
    return s, cyl, L, xc, xc - .19 * s - .10 - L, v.floor + .10 + .30 * s


def genset(v):
    """What stands round the diesel: the alternator behind it, the cooler before it, all on two rails with rubber under their feet; the filter for its air, the battery."""
    n, zf = dict(v.n), v.floor
    s, _cyl, L, xc, xe, zc = stands(v)
    out = []
    ra, la = .27 * s, n["alt"]
    xa = xe - .09 * s
    prof = [(0, -la), (ra * .62, -la), (ra * .70, -la + .02), (ra * .70, -la * .80), (ra * .93, -la * .77), (ra * .93, -la * .20), (ra, -la * .18), (ra, 0), (0, 0)]
    out.append(P.spun("ALTERNATOR", "alu_paint", prof, (xa, 0, zc), (1, 0, 0), pick(40, 16, 6)))
    if K.close():
        for i in range(22):                                           # its ribs
            a = 2 * math.pi * i / 22
            R = np.array([[1.0, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
            out.append(rbox("ALTERNATOR", "alu_paint", (la * .52, .006, .016), (xa - la * .48, 0, ra * .94), 0, 0).moved(R, (0, 0, zc)))
        for i in range(8):
            a = 2 * math.pi * i / 8
            out += X.screw((xa - la * .185, ra * .965 * math.cos(a), zc + ra * .965 * math.sin(a)), (-1, 0, 0), .010, washer=False)
    out.append(P.box("TERMINAL BOX", "greypaint", xa - la * .74, xa - la * .22, -ra * .62, ra * .62, zc + ra * .80, zc + ra * 1.34, .012))
    out += P.cooler(xc, 0, zf + .05, min(zc + .27 * s + .36 * s + .06, v.deck - .16), min(v.width / 2 - .09, .46 * s + .06), .08)
    # ---- rails, feet
    yr = .26 * s
    x0 = xa - la - .04
    for q in BOTH:
        out += [P.box("ENGINE BED", "blackpaint", x0, xc - .01, q * yr - .03, q * yr + .03, zf - .002, zf + .07, 0)]
        for x in (xa - la * .55, xe + .82 * L):
            z1 = zc - .10 * s if x > xe else zc - ra * .60
            y1 = q * (.13 * s if x > xe else ra * .60)
            out += [P.drum("RUBBER MOUNT", "rubber", .030, .068, .102, (x, q * yr, zf), (0, 0, 1), .004, pick(16, 6, 4)), X.slab("ENGINE FOOT", "blackpaint", [(q * (yr + .035), zf + .100), (q * (yr + .035), zf + .112), (q * (yr - .01), zf + .118), (y1, z1 + .04), (y1, z1 - .02), (q * (yr - .035), zf + .100)], FRONT, x - .035, x + .035, 0)]
            out += few(X.screw((x, q * yr, zf + .112), (0, 0, 1), .014))
    # ---- its air filter over the alternator, the pipe to the turbo; the silencer in front of the wall
    zt = min(zc + .62 * s, v.deck - .15 - .10 * s)
    ft = .10 * s
    out += [P.drum("AIR FILTER", "plastic", ft, 0, .36 * s, (xa - la * .30 - .36 * s, -.20 * s, zt), (1, 0, 0), .012, pick(28, 10, 6))]
    if K.close():
        out += [P.drum("AIR FILTER", "blackpaint", ft + .006, .09 * s, .11 * s, (xa - la * .30 - .36 * s, -.20 * s, zt), (1, 0, 0), .003, 28), tube("AIR PIPE", "hose", K.through([(xa - la * .30 - .01, -.20 * s, zt), (xa + .02, -.19 * s, zt + .005), (xe + .14 * L, -.02, zt), (xe + .26 * L, .13 * s, zc + .47 * s), (xe + .42 * L + .11 * s, .22 * s, zc + .43 * s)], .03), .036 * s, 14)]
    out.append(P.box("FILTER BRACKET", "blackpaint", xa - la * .5 - .02, xa - la * .5 + .02, -.24 * s, -.16 * s, zc + ra * 1.33, zt - ft + .01, 0))
    xh = xe + .42 * L
    out.append(tube("EXHAUST PIPE", "steel", K.through([(xh - .10 * s, .22 * s, zc + .43 * s), (xh - .16 * s, .23 * s, zc + .47 * s), (xh - .10 * s, .24 * s, zt + .06 * s), (xc - .06, .24 * s, zt + .06 * s)], pick(.02, .055, .3)), .028 * s, pick(14, 6, 4)))
    out += P.battery(x0 + .05 - .19, -.02, zf, 1.0) if x0 - .30 > v.rear + .13 else []
    if K.close():
        out += [tube("CABLE", "hose", K.through([(xa - la * .7, y, zc + ra * 1.1), (xa - la - .02, y * 1.1, zc + ra * .8), (v.rear + .13, y * 1.2, zc + ra * .55)], .03), .014, 10) for y in np.linspace(-.12, .12, 4) * s]
    return Model(X.flat(out))


def diesel(v):
    s, cyl, _L, _xc, xe, zc = stands(v)
    return Model(X.flat(P.engine(xe, 0, zc, s, cyl)))


@drawn
def inside(v):
    return diesel(v)


@drawn
def beside(v):
    return genset(v) if X.near() else Model([])


# --------------------------------------------------------------------------------------------- what opens
MOVES = (Move("doors_left", "Doors open, left side", 0.0, 120.0, "°", 5.0), Move("doors_right", "Doors open, right side", 0.0, 120.0, "°", 5.0), Move("flap", "Flap before the panel open", 0.0, 125.0, "°", 5.0))
PLACE = ("Rear", "Middle", "Front")
TURNED = (0.0, 1.0, 0.0, -1.0, 0.0, 0.0, 0.0, 0.0, 1.0)              # a leaf in the rear end: drawn along x looking to -y, it lies along -y and looks to -x


def doors(q):
    def rig(v, base) -> Rig:
        nodes, puts, w, all_ = [], [], v.width / 2, leaves(v)
        n = len(all_) // 2
        for i, s, xh, d, L, z, H in all_:
            t = "left" if s > 0 else "right"
            name = ("Door" if n == 1 else f"{'Rear' if i == 0 else 'Front' if i == n - 1 else 'Middle'} door") + f", {t}"
            nodes.append(Node(f"door_{i + 1}{t[0]}", name, base, (xh, s * w, z), "z", lambda p, at, m="doors_" + t, k=d * s: k * p[m]))
            a, b_ = (q.slats[0], q.slats[1])
            puts.append(Put("power_door", {"long": round(L, 3), "high": round(H, 3), "side": s, "bend": d, "sizes": (a, b_, *q.slats[2:], *q.lines), "count": max(5, round((q.slats[3] - q.slats[2]) * H / .042)), "part": int(dict(v.n)["kva"]) if i == n - 1 else 0}, f"door_{i + 1}{t[0]}", (xh, s * w, z)))
        e = ends(v)
        nodes.append(Node("flap", "Flap before the panel", base, (v.rear, e["w"], e["z0"]), "z", lambda p, at: -p["flap"]))
        puts.append(Put("power_flap", {"long": round(2 * e["w"], 3), "high": round(e["z1"] - e["z0"], 3)}, "flap", (v.rear, e["w"], e["z0"]), rot=TURNED))
        puts.append(Put("genset_rest", {k: getattr(v, k) for k in ASKS}, base, kind="weight"))
        zz, n_ = v.deck, dict(v.n)
        if q.stack:
            puts.append(Put("genset_stack", {"r": round(.030 * (n_["kva"] / 60) ** .25, 4), "high": n_["stack"]}, base, (v.nose - .10 - n_["blow"] / 2, .5 * (w - .15), zz + .008), "thing"))
        edges = [(f"door_{i + 1}{'l' if s > 0 else 'r'}", (xh + d * L, s * w, z)) for i, s, xh, d, L, z, H in all_] + [("flap", (v.rear, -e["w"], e["z0"]))]
        return Rig(MOVES, nodes, puts, marks=edges + ([("body", (v.nose - .10 - n_["blow"] / 2, 0, zz + n_["stack"] + .03))] if q.stack else []))
    return rig


@drawn
def stack(v):
    """The pipe on the old one's roof with its rain flap; on its foot at 0."""
    r, h = v.r, v.high
    if not X.near():
        return Model([P.box("FUNNEL", "steel", -r, r, -r, r, 0, h, 0)])
    return Model(X.flat([P.spun("EXHAUST", "steel", [(r - .002, 0), (r + .0015, 0), (r + .0015, h), (r - .002, h)], (0, 0, 0), (0, 0, 1), pick(20, 8, 5)),
                         X.slab("RAIN FLAP", "steel", K.circle(0, 0, r * 1.15, pick(20, 10, 6)), K.FLAT, 0, .004, 0).moved(np.array([[.82, 0, .57], [0, 1.0, 0], [-.57, 0, .82]]), (-.01, 0, h + .024))]))


@drawn
def door(v):
    """A door from its hinge to ``long`` the way ``bend``, on the side ``side``; ``sizes`` = its louvres and pressed lines, ``part`` = the number painted on it."""
    s, d, L, H = v.side, v.bend, v.long, v.high
    out = P.leaf(None, L, H, pocket=v.sizes[:4], n=int(v.count), s=s, lines=v.sizes[4:])
    if d < 0:
        out = [p.moved(np.diag([-1.0, 1.0, 1.0])) for p in out]
    if v.part:
        hi = min(.115, L * .115)
        low, top = v.sizes[2], v.sizes[3]
        z = H * ((1 + top) / 2 if top < .8 else low / 2)
        out += letters(f"FR {v.part}", hi, (d * L * .5, s * .0008, z + (.02 * H if top < .8 else 0)), (0, s, 0))
    return Model(out)


@drawn
def flap(v):
    """The flap before the panel, a dark pane in it."""
    L, H = v.long, v.high
    out = P.leaf(None, L, H, t=.024, s=-1, latch=False, hinges=(.18, .82))
    if X.near():
        o = P.rect(.07, L - .11, .07, H - .05, .02)
        out = [p for p in out if p.name != "DOOR LINING"]
        for i, p in enumerate(out):
            if p.name == "DOOR":
                M = X.m3.Manifold(X.m3.Mesh64(p.V, p.T.astype(np.uint64)))
                if M.status() == X.m3.Error.NoError:
                    M = M - prism(cross(o), SIDE, -.1, .1)
                    out[i] = solid("DOOR", "body", M, 32)
        out += [X.slab("FLAP GLASS", "smoke", K.grown(o, .010), SIDE, .010, .014, 0), solid("FLAP SEAL", "seal", prism(cross(K.grown(o, .008)) - cross(K.grown(o, -.008)), SIDE, -.004, .003), 40)]
        out += P.handle(L - .052, 0, H / 2, -1, .050, .090)
    return Model(out)


SHAPES = ("long", "high", "side", "bend", "sizes", "count", "part")
MODULES = (
    Body("genset_house", "Hood with doors", house(NOW), weight=4, asks=ASKS), Body("genset_house_old", "Square hood, exhaust on top", house(OLD), weight=1, asks=ASKS),
    Drive("genset", "Diesel", inside, asks=ASKS),
    Extra("genset_doors", "Doors and a flap", None, asks=ASKS, rig=doors(NOW), moves=MOVES), Extra("genset_doors_old", "Doors with louvres above", None, asks=ASKS, rig=doors(OLD), moves=MOVES),
    Shape("genset_rest", "Alternator, cooler, filters", beside, asks=ASKS), Shape("genset_stack", "Exhaust on the roof", stack, asks=("r", "high")), Shape("power_door", "Door", door, asks=SHAPES), Shape("power_flap", "Flap", flap, asks=("long", "high")))

del Number
