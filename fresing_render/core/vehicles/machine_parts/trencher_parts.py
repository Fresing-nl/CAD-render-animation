"""What makes a ride-on trencher (task 0891g): its body between two tracks with rubber pads, today's and a square one, the plough blade in front that pushes the earth back."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, rbox
from ._kit import Body, Extra, Move, Node, Put, Ram, Rig, Shape
from .dozer_parts import bow
from .loader_bodies import lamp, rail
from .rig_house import Bench, few, flat
from .site_shell import latch, letters, shell, tread
from .site_tracks import PAVER, frames
from .trencher_boom import FOOT

ASKS = ("rear", "nose", "under", "floor", "deck", "seat", "room", "width", "wheelbase", "tyre_r", "tyre_w", "lifts", "arm", "arm_wide", "run")


@dataclass(frozen=True)
class Look:
    fall: float = .16                                                 # how much the hood falls to the front
    round_: float = .16                                               # its front edge
    edge: float = .06
    boxes: str = "body"


NOW, OLD = Look(), Look(.0, .03, .012, "greypaint")


def body(q):
    @drawn
    def make(v):
        b, near = Bench(v), X.near()
        W, xn, zf, zd, h = v.width / 2, v.nose, v.floor, v.deck, v.arm_wide
        x1, x0 = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2
        inner = W - v.tyre_w - .10
        zt = 2 * v.tyre_r + .06                                       # over the tracks
        (px, _y, pz) = v.arm
        if v.run == "paver_tracks":
            b.add(*frames(v, PAVER))
        yt = (v.width - v.tyre_w) / 2
        # ---- the hull between the tracks, its belly bent up in front
        for a, c, w in ((x0 - .02, .38, inner), (.38, xn - .02, h - .02)):
            if c < xn - .1:
                q_ = [(c, v.under), (x0 - .02, v.under), (x0 - .02, zf - .04), (c, zf - .04)]
            else:
                q_ = [(xn - .02, v.under + .24), (xn - .32, v.under), (a - .01, v.under), (a - .01, zf - .04), (xn - .02, zf - .04)]
            b.add(X.slab("HULL", "chassis", rounded(q_, .03, pick(4, 1, 1)), SIDE, -w, w, pick(.006, 0, 0), seg=1))
        for x in (-.50, -v.wheelbase + .62) if v.run == "paver_tracks" else ():
            b.add(rbox("TRACK BEAM", "chassis", (.20, 2 * yt, .14), (x, 0, 1.0 * v.tyre_r), 0, 0))
        # ---- behind: two rails to the shaft the boom hangs on, a cross plate, the eyes of its cylinders
        for e in BOTH:
            o = [(x0, v.under + .08), (px + .30, pz - .16), (px - .02, pz - .13), (px - .13, pz), (px - .02, pz + .13), (px + .25, pz + .10), (x0, zf - .05)]
            b.add(X.slab("BOOM MOUNT", "body", rounded(o, [0, .1, .10, .12, .10, .1, 0], pick(6, 2, 1)), SIDE, *sorted((e * .42, e * .455)), pick(.005, 0, 0), seg=1))
            if near:
                b.add(X.boss("SHAFT BEARING", (px, e * .463, pz), .052, .115, mat="castiron"))
                b.add(*few(X.screw((px + .085 * math.cos(t), e * .515, pz + .085 * math.sin(t)), (0, e, 0), .016, "zinc", washer=False) for t in np.arange(6) * math.pi / 3))
                fx, fz = px + FOOT[0], pz + FOOT[1]
                for d in (.055, -.055):
                    b.add(X.slab("CYLINDER BRACKET", "body", rounded([(x0 + .10, fz - .13), (x0 + .10, fz + .10), (fx - .01, fz + .062), (fx - .062, fz), (fx - .01, fz - .062)], [0, 0, .06, .06, .06], pick(5, 2, 1)), SIDE, *sorted((e * .30 + d - .008, e * .30 + d + .008)), 0))
                b.add(*flat(X.pin("CYLINDER PIN", (fx, e * .30, fz), .070, .026, e, 90, side=(e,))))
        # ---- the motor that turns the chain, on the right end of the shaft
        if near:
            c = [(0, 0), (.105, 0), (.105, .03), (.085, .04), (.085, .17), (.070, .19), (0, .19)]
            b.add(X.turned("CHAIN MOTOR", "blackpaint", [(a, -d) for a, d in c[::-1]], pick(24, 12, 6)).moved(t=(px, -.516, pz)))
            b.add(rbox("MOTOR PORTS", "zinc", (.10, .07, .06), (px, -.60, pz + .10), .006, 1))
            for d in (-.028, .028):
                b.add(tube("HOSE", "hose", [(px + d, -.60, pz + .12), (px + d, -.60, pz + .19), (px + .12 + d, -.58, pz + .25), (px + .45, -.55 + d, pz + .13), (x0 + .02, -.50 + d, pz + .02)], .016, pick(8, 5, 3), spline=4))
        # ---- the hood: the engine in front of the driver
        z0 = zf - .02
        P = [(x1 + .02, z0), (x1 + .02, zd), (xn - .20, zd - q.fall * .6), (xn, zd - q.fall - .10), (xn, z0)] if q.fall else [(x1 + .02, z0), (x1 + .02, zd), (xn, zd), (xn, z0)]
        rr = [q.edge + .005, q.edge + .02, .35, q.round_, q.edge + .005] if q.fall else [.018, .03, q.round_, .018]
        ztop = zd - q.fall
        cover = rounded([(x1 + .16, z0 + .10), (xn - .22, z0 + .10), (xn - .22, ztop - .10), (x1 + .16, ztop - .02)], .05, pick(5, 1, 1))
        b.add(shell("HOOD", "body", P, rr, h, q.edge, gaps=(cover,), pockets=((xn - .72, xn - .30, z0 + .14, ztop - .14, 7),), front=(h * .80, z0 + .06, ztop - .16, 9), top=(x1 + .10,)))
        for e in BOTH if near else ():
            b.add(*latch(x1 + .24, e * h, z0 + .20, e), *latch(xn - .26, e * h, z0 + .20, e))
        # ---- a cast plate before it, for the blade
        b.add(X.slab("NOSE PLATE", "castiron", rounded([(-h, v.under + .16), (h, v.under + .16), (h, zf + .01), (-h, zf + .01)], .04, pick(4, 1, 1)), FRONT, xn - .03, xn + .022, pick(.006, 0, 0), seg=1))
        # ---- tanks over the tracks beside the hood, mudguards behind them
        for e in BOTH:
            ya, yb = h + .02, W - .04
            o = [(x1 - .02, zt), (xn - .66, zt), (xn - .52, zt + .12), (xn - .52, zf + .22), (x1 - .02, zf + .22)]
            b.add(shell("TANK" if e < 0 else "TOOL BOX", q.boxes, o, [.032, .06, .06, .06, .032], (yb - ya) / 2, .025, y=e * (ya + yb) / 2, sides=(e,), gaps=() if e < 0 else (rounded([(x1 + .10, zt + .07), (xn - .74, zt + .07), (xn - .74, zf + .15), (x1 + .10, zf + .15)], .03, 3),)))
            if near:
                b.add(latch((x1 + xn - .74) / 2, e * yb, zf + .12, e) if e > 0 else few(X.turned("TANK CAP", "blackpaint", [(0, 0), (.05, 0), (.05, .026), (.042, .036), (0, .036)], 20).moved(K._turn((0, 0, 1)), (x1 + .45, e * (yb - .16), zf + .22))))
                b.add(letters("FR 7", .17, ((x1 + xn - .74) / 2 - .12, e * (yb + .0008), (zt + zf) / 2 + .10), (0, e, 0)))
            f = 1.0 if v.wheelbase < 2.25 else 0.0                     # bent down behind, where no wheel stands below its end
            b.add(X.slab("MUDGUARD", "body", rounded([(x0 - .16, zt - .12 * f), (x0 - .06, zt), (x1 - .01, zt), (x1 - .01, zt + .03), (x0 - .08, zt + .03), (x0 - .19, zt + .03 - .13 * f)], .02, 1), SIDE, *sorted((e * (inner + .02), e * (W - .03))), 0))
        # ---- the driver's floor, steps up to it left and right
        b.add(rbox("PLATFORM", "chassis", (x1 - x0 + .02, 2 * W - .12, .05), ((x1 + x0) / 2, 0, zf - .046), 0, 0))
        if near:
            for e in BOTH:
                b.add(tread("WALKWAY", "blackpaint", x0 + .03, x1 - .05, *sorted((e * (v.room[1] / 2 + .01), e * (W - .07))), zf - .014))
                b.add(rbox("PLATFORM POST", "chassis", (.05, .05, zf - .06 - zt), (x0 + .06, e * (W - .16), (zf - .06 + zt) / 2), 0, 0), rbox("PLATFORM POST", "chassis", (.05, .05, zf - .06 - zt), (x1 - .10, e * (W - .16), (zf - .06 + zt) / 2), 0, 0))
                b.add(*rail([(x1 + a, e * (W - .11), zf + .21 + c) for a, c in ((.06, 0), (.06, .46), (.34, .46), (.34, 0))], .014, .06, "blackpaint"))
                b.add(rbox("STEP EDGE", "signal", (x1 - x0 - .06, .012, .05), ((x0 + x1) / 2, e * (W - .058), zf - .046), 0, 0))
        # ---- a rail behind the driver, two lamps that look at the ditch
        b.add(*rail([(x0 + .02, .50, zf - .03), (x0 - .10, .50, zf + .10), (x0 - .10, .50, zf + .62), (x0 - .10, -.50, zf + .62), (x0 - .10, -.50, zf + .10), (x0 + .02, -.50, zf - .03)], .018, .07, "signal"))
        if near:
            for e in BOTH:
                b.lamp("REAR LAMP", f"tail.{'L' if e > 0 else 'R'}", "tail", (.012, .07, .07), (x0 - .035, e * (W - .22), zf - .10), (-1, 0, 0), .006, "lens_red")
                b.add(rbox("REAR LAMP CASE", "plastic", (.02, .10, .10), (x0 - .024, e * (W - .22), zf - .10), .004, 1))
                lamp(b, xn - .03 if q.fall else xn + .06, e * h * (.66 if q.fall else .8), ztop - .07 if q.fall else zd + .05, e, .11)
        b.boxes = [((xn - x1, 2 * h, zd - z0), ((x1 + xn) / 2, 0, (z0 + zd) / 2 - .06)), ((xn - x0, 2 * inner, zf - v.under), ((xn + x0) / 2, 0, (zf + v.under) / 2)), *(((xn - .55 - x1, .5, zf + .2 - zt), ((x1 + xn - .55) / 2, e * (h + W) / 2, (zf + .2 + zt) / 2)) for e in BOTH)]
        return b.done()
    return make


# --------------------------------------------------------------------------------------------- the blade in front
PIN, EDGE = .55, (.66, -.49)                                          # its arms' pin above the ground; the blade's edge from there
UP = (Move("blade", "Plough blade up", -.15, .48, "m", .01, .32), Move("angle", "Plough blade turned", -20.0, 20.0, "°", 1.0, 0.0))


def plough(v, base) -> Rig:
    x = v.nose + .075
    W = round(min(1.05, v.width / 2 - .05), 3)
    R, a0 = math.hypot(*EDGE), math.degrees(math.atan2(EDGE[1], EDGE[0]))
    ang = lambda c, at: math.degrees(math.asin(max(-1, min(1, (c["blade"] - PIN) / R)))) - a0                # noqa: E731
    P, Q = (x, 0, PIN), (x + EDGE[0] - .20, 0, PIN - .20)
    nodes = [Node("blade_arms", "Plough blade's arms", base, P, "y", ang), Node("blade", "Plough blade", "blade_arms", Q, "z", lambda c, at: c["angle"])]
    puts = [Put("plough_mount", {"r": .032}, base, P, "arm"), Put("plough_arms", {"long": round(Q[0] - x, 4), "drop": .20}, "blade_arms", P, "arm"), Put("plough_blade", {"wide": W, "high": .56, "sizes": (.20, round(-EDGE[1] - .20, 3))}, "blade", Q, "arm")]
    rams = [Ram("blade", "Blade's cylinder", (base, (x + .015, 0, PIN + .47)), ("blade_arms", (x + .30, 0, PIN + .03)), .034), *(Ram(f"angle_{'l' if e > 0 else 'r'}", f"Blade's turning cylinder, {'left' if e > 0 else 'right'}", ("blade_arms", (x + .10, e * .30, PIN + .10)), ("blade", (Q[0] + .055, e * .26, PIN + .005)), .028) for e in BOTH)]
    return Rig([*UP], nodes, puts, rams, [], None, [("blade", (x + EDGE[0], e * W, PIN + EDGE[1])) for e in BOTH] + [("blade", (x + EDGE[0], e * W, PIN + EDGE[1] + .56)) for e in BOTH])


@drawn
def mount(v):
    """Ears on the nose plate: below the arms' pin, above the cylinder's."""
    out = []
    for y in (-.36, -.24, .24, .36):
        out.append(X.slab("BLADE MOUNT", "castiron", rounded([(-.055, -.12), (.0, -.075), (.055, 0), (.0, .075), (-.055, .12)], [0, .05, .05, .05, 0], pick(5, 2, 1)), SIDE, y - .010, y + .010, 0))
    for y in (-.048, .048):
        out.append(X.slab("BLADE MOUNT", "castiron", rounded([(-.055, .34), (.03, .40), (.065, .46), (.015, .52), (-.055, .54)], [0, .05, .05, .05, 0], pick(5, 2, 1)), SIDE, y - .009, y + .009, 0))
    if X.near():
        out += flat([X.pin("ARM PIN", (0, e * .30, 0), .085, .026, e, 90, side=(e,)) for e in BOTH], X.pin("CYLINDER PIN", (.015, 0, .46), .072, .022, 1, 90))
    return Model(flat(out))


@drawn
def arms(v):
    """The two arms with the plate between them the blade turns on; 0 = their pin."""
    L, d = v.long, v.drop
    out = []
    for e in BOTH:
        o = [(-.055, -.05), (.12, -.10), (L - .10, -d - .055), (L - .06, -d - .055), (L - .06, -d + .055), (L - .10, -d + .055), (.14, .05), (-.055, .05)]
        out.append(X.slab("BLADE ARM", "body", rounded(o, [.05, .1, .1, .02, .02, .1, .1, .05], pick(18, 6, 1)), SIDE, *sorted((e * .262, e * .338)), pick(.005, 0, 0), seg=1))
        if X.near():
            for u in (-.040, .040):
                out.append(X.slab("CYLINDER EAR", "body", rounded([(.03, .0), (.19, -.03), (.135, .115), (.10, .135), (.065, .115)], [0, 0, .03, .03, .03], pick(4, 1, 1)), SIDE, e * .30 + u - .006, e * .30 + u + .006, 0))
            out += flat(X.pin("CYLINDER PIN", (.10, e * .30, .10), .054, .016, 0))
    out.append(rbox("BLADE ARM", "body", (.09, .56, .09), (L - .108, 0, -d), 0, 0))
    out.append(rbox("BLADE ARM", "body", (.07, .54, .06), (.235, 0, -.075), 0, 0))
    for y in (-.045, .045):
        out.append(X.slab("CYLINDER EAR", "body", rounded([(.21, -.06), (.27, -.06), (.335, .02), (.30, .055), (.255, .03)], [0, 0, .03, .03, .02], pick(4, 1, 1)), SIDE, y - .008, y + .008, 0))
    for z in (-.055, .055):
        out.append(X.slab("BLADE PIVOT", "body", rounded([(L - .13, -.11), (L + .05, -.055), (L + .05, .055), (L - .13, .11)], [0, .05, .05, 0], pick(5, 2, 1)), TOP, -d + z - .009, -d + z + .009, 0))
    if X.near():
        out += flat(X.pin("CYLINDER PIN", (.30, 0, .02), .062, .022, 1, 90))
        out.append(tube("PIVOT PIN", "steel", [(L, 0, -d - .075), (L, 0, -d + .075)], .024, pick(14, 7, 4)))
    return Model(flat(out))


@drawn
def blade(v):
    """The blade: a hollow skin, ribs behind, the changeable edge below; 0 = the pin it turns on, ``sizes`` = (from there to its edge, down to it)."""
    W, h, (fwd, down) = v.wide, v.high, v.sizes
    P = bow(h, fwd, pick(16, 7, 3)) - [0, down]
    back = P - [.014, 0]
    out = [X.slab("PLOUGH BLADE", "body", [*P.tolist(), *back[::-1].tolist()], SIDE, -W, W, 0)]
    if X.near():
        out.append(X.slab("CUTTING EDGE", "worn", [(fwd + .012, -down), (fwd + .014, -down + .02), (P[3][0] + .013 if K.close() else P[1][0] + .013, -down + .11), (P[3][0] + .001 if K.close() else P[1][0] + .001, -down + .11), (fwd - .002, -down)], SIDE, -W, W, 0))
        out += few(X.screw((float(np.interp(-down + .06, P[:, 1], P[:, 0])) + .012, y, -down + .06), (1, 0, .35), .020, "steel", washer=False) for y in np.linspace(-W + .10, W - .10, 7))
        for e in BOTH:                                                # end plates and ribs
            for y in (W - .012, .62, .40):
                q = [(p[0] - .004, p[1]) for p in P.tolist()] + [(P[-1][0] - .05, P[-1][1]), (min(P[:, 0]) - .055, h * .55 - down), (min(P[:, 0]) - .050, h * .25 - down), (P[0][0] - .10, P[0][1] + .03)]
                out.append(X.slab("BLADE RIB", "body", q, SIDE, *sorted((e * (y - .006), e * (y + .006))), 0))
        behind = lambda a, c: float(np.interp(np.linspace(a, c, 9), P[:, 1], P[:, 0]).min())       # noqa: E731    (the skin at its hindmost there)
        xm = behind(-.04, .04)
        for z in (-.028, .028):
            out.append(X.slab("BLADE PIVOT", "body", rounded([(xm - .012, -.13), (xm - .012, .13), (-.045, .05), (-.045, -.05)], [0, 0, .045, .045], pick(5, 2, 1)), TOP, z - .010, z + .010, 0))
        for e in BOTH:
            xe = behind(.155, .255)
            for z in (.165, .245):
                out.append(X.slab("CYLINDER EAR", "body", rounded([(xe - .012, e * .19), (xe - .012, e * .33), (.060, e * .295), (.030, e * .26), (.060, e * .225)][::e], [0, 0, .02, .02, .02], pick(3, 1, 1)), TOP, z - .006, z + .006, 0))
            out.append(tube("CYLINDER PIN", "steel", [(.055, e * .26, .150), (.055, e * .26, .260)], .015, pick(10, 5, 4)))
        zt = P[-1][1]
        out.append(tube("BLADE ROLL", "body", [(P[-1][0] - .012, -W, zt), (P[-1][0] - .012, W, zt)], .018, pick(20, 8, 4)))
    return Model(flat(out), boxes=[((.12, 2 * W, h), (fwd - .10, 0, h / 2 - down))])


MODULES = (
    Body("trencher", "Falling hood", body(NOW), weight=4, asks=ASKS), Body("trencher_old", "Square hood", body(OLD), weight=1, asks=ASKS), Extra("plough", "Plough blade in front", None, weight=4, asks=("nose", "width"), rig=plough, moves=UP),
    Shape("plough_mount", "Blade's mount", mount, asks=("r",)), Shape("plough_arms", "Blade's arms", arms, asks=("long", "drop")), Shape("plough_blade", "Plough blade", blade, asks=("wide", "high", "sizes")))
