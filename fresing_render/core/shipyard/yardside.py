"""On the quay (task 0900a): the yard crane with a spreader, the forklift for boats with its rack, blocks and stands. Sizes: ``tasks/0900/REF-yard.md`` part 1."""
from __future__ import annotations

import math

import numpy as np

from . import carry as C
from . import detail as D
from . import kit as S
from .spec import Field, Kind, Rest, rotation

AIR = 1.0


def quay_along(b, y, x0, x1, back, water, mat="concrete"):
    """A quay whose edge runs along x at ``y``, its land towards −y."""
    if not b.ground:
        return
    b.add(S.land([(x0, y - back), (x1, y - back), (x1, y - .05), (x0, y - .05)], bottom=water - 3.6, mat=mat), node="ground")
    F = np.eye(4)
    F[:3, :3] = rotation((0, 0, 1), -90)                                           # its face looks to +y
    F[:3, 3] = (0, y, 0)
    with b.tilted(F):
        S.quay_wall(b, 0, -x1, -x0, water)


def yard_crane(b, boat, s):
    wet = b.water
    w = boat.weight
    half = boat.wide / 2
    above = max(1.3, .18 * boat.length)                                            # the spreader over her deck: room for a wheelhouse
    at = np.array([-float(boat.cx), 0.0, wet + AIR - boat.bottom])
    zs = at[2] + boat.top + above
    y0 = -half - 1.1                                                               # the quay's edge
    k = min(1.0, .55 + w / 40)
    yp = y0 - 1.0 - .5 * k
    zl = zs + .30 + max(.9, .16 * boat.length)                                     # the master link: high enough for pendants that do not lie flat
    zb = zl + .52                                                                  # the hook block
    high = zb + 1.85 + .4 * k
    r = .30 + .30 * k
    reach = -yp
    mat = s["colour"]
    b.lanes.append((-boat.x1 - at[0] - .2, -boat.x0 - at[0] + .2))                  # she comes in over the edge here
    quay_along(b, y0, -boat.length * .5 - 12, boat.length * .5 + 12, 2 * reach + boat.wide + 16, wet, "concrete")
    b.add(S.flange_plate("COLUMN FOOT", mat, (0, yp, 0), r * 3.4, r * 3.4, .05, r=.03), S.revolve("COLUMN", mat, [(0, .05), (r * 1.15, .05), (r, high * .55), (r * .82, high - .5), (0, high - .5)], 36, "z").moved(t=(0, yp, 0)),
          [S.plate("COLUMN RIB", mat, [(r * .9, .05), (r * 1.62, .05), (r * 1.62, .12), (r * .95, .95)], S.SIDE, -.012, .012).moved(rotation((0, 0, 1), a), (0, yp, 0)) for a in range(0, 360, 45)],
          S.ladder((r + .28, yp, .3), (r * .85 + .28, yp, high - 1.55), .4, "galvanised", (-1, 0)), S.revolve("SLEW RING", "steel", [(0, high - .5), (r * 1.1, high - .5), (r * 1.1, high - .36), (0, high - .36)], 36, "z").moved(t=(0, yp, 0)))
    xt = r * .85 + .28                                                             # a landing under the slew ring, beside the ladder
    b.add(S.on("LANDING", "galvanised", xt - .45, xt + .55, yp - 1.05, yp - .26, high - 1.62, high - 1.58), S.on("LANDING", "galvanised", xt - .02, xt + .55, yp - .30, yp + .45, high - 1.62, high - 1.58),
          [S.bar("LANDING BRACKET", mat, (0, yp - .3 + d, high - 2.3), (xt + .5, yp - .3 + d, high - 1.64), .07, .09) for d in (0, .5)], S.handrail([(xt - .42, yp - 1.02, high - 1.58), (xt + .52, yp - 1.02, high - 1.58), (xt + .52, yp + .42, high - 1.58)], 1.0))
    end = 1.1
    back = -1.6 - k
    h = .40 + .30 * k
    A = [S.revolve("SLEW HEAD", mat, [(0, high - .36), (r * 1.1, high - .36), (r * .9, high + h + .1), (r * .5, high + h + 1.2 * k + .5), (0, high + h + 1.2 * k + .5)], 32, "z").moved(t=(0, yp, 0)),
         S.beam("JIB", mat, (0, yp, high + h / 2), (0, end, high + h / 2), h, .20 + .10 * k, ribs=1.2), S.beam("JIB TAIL", mat, (0, yp, high + h / 2), (0, yp + back, high + h / 2), h * .8, .2),
         S.box("COUNTER WEIGHT", "grey", (.9 * k + .3, .5, .7 * k + .3), (0, yp + back, high + h / 2 - .1), .03), S.box("END STOP", "red", (.30, .05, h * .8), (0, end - .03, high + h * .55)),
         *(S.rod("TIE BAR", mat, (q * .05, yp, high + h + 1.2 * k + .42), (q * .05, yp + (end - yp) * .72, high + h), .025, 8) for q in (1, -1)), S.rbox("CONTROL CASE", "grey", (.30, .50, .62), (0, yp + back * .55, high + h * .9 + .31), .015, 1)]
    b.add(A, node="arm")
    T = [S.box("TROLLEY PLATE", "yellow", (.02, .7, .36), (q * (.17 + .05 * k), 0, high - .02), .02) for q in (1, -1)]
    T += [S.disc("TROLLEY WHEEL", "steel", (q * .11, v, high + max(.010, h * .055) + .092), .09, .05, "x", 20) for q in (1, -1) for v in (-.22, .22)]
    T += [S.rbox("HOIST", "yellow", (.42, .9, .42), (0, .02, high - .42), .06, 2), S.revolve("HOIST MOTOR", "grey", [(0, 0), (.16, 0), (.16, .42), (0, .46)], 24).moved(t=(0, .46, high - .42))]
    b.add(T, node="trolley")
    b.add([q.moved(rotation((0, 0, 1), 90), (0, 0, zb + .12)) for q in S.tackle(.15 + .06 * k, 2)], S.tube("HOOK", "yellow", [(0, 0, zb - .12), (0, 0, zb - .26), (.10, 0, zb - .36), (0, 0, zb - .47), (-.10, 0, zb - .38)], .032, 10, spline=4), node="hook")
    for q in (-.10, -.04, .04, .10):
        b.rope("hoist rope", (q, .0, high - .6), (q, .0, zb + .2), "trolley", "hook", .007)
    xs_ = [-.26 * boat.length, .24 * boat.length]
    if boat.fin:
        kx = [boat.keel[0].x0 + at[0], boat.keel[0].x1 + at[0]]
        xs_ = [min(xs_[0], kx[0] - .5), max(xs_[1], kx[1] + .5)]
    Lb, sp = max(abs(q) for q in xs_), half + .18
    B = [S.bar("SPREADER BEAM", "yellow", (-Lb - .2, 0, zs), (Lb + .2, 0, zs), .16, .22), *(S.bar("SPREADER ARM", "yellow", (x, -sp, zs), (x, sp, zs), .14, .18) for x in xs_)]
    B += [S.box("SPREADER EYE", "yellow", (.16, .04, .24), (q * Lb * .55, 0, zs + .17), .01) for q in (1, -1)]
    B += [S.rod("EYE PIN", "steel", (q * Lb * .55, -.05, zs + .22), (q * Lb * .55, .05, zs + .22), .022, 10) for q in (1, -1)]
    B += [S.tube("MASTER LINK", "steel", [(0, .10 * math.cos(a), zl + .03 + .15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)[:-1]], .020, 8, closed=True)]
    B += [S.rod("SHACKLE", "galvanised", (x, q * (sp - .06), zs - .09), (x, q * (sp - .06), zs - .26), .025, 8) for x in xs_ for q in (1, -1)]
    b.add(B, node="hook")
    for q in (1, -1):
        b.rope("spreader sling", (q * .02, 0, zl - .11), (q * Lb * .55, 0, zs + .22), "hook", "hook", .012)
    C.slings(b, boat, at, xs_, zs - .24, sp - .06, "hook", .15 if w < 10 else .22)
    b.control("hook", "Hook", -(boat.draught + AIR + .5), .6, 0.0, "m", .1)
    b.control("swing", "Swing", -180, 180, 0.0, "°", 4)
    b.control("trolley", "Trolley", -max(.5, reach - r * 1.62 - half - .5), .3, 0.0, "m", .15)
    b.move("arm", "swing", "turn", (0, 0, 1), (0, yp, 0))
    b.move("trolley", "trolley", "slide", (0, 1, 0), on="arm")
    b.move("hook", "hook", on="trolley")
    b.rest = Rest(tuple(at), 0.0, "hook")
    b.put(b.piece("cabinet", lambda: S.cabinet(.7, .4, 1.4)), (-1.9, yp, 0), 90, "ground")
    if not S.light():
        cap = math.ceil(w * 1.15)
        for q in (1, -1):
            b.small("jib text", lambda: D.text(f"SWL {cap} t", h * .42, (0, 0, 0)), (q * (.11 + .05 * k), (yp + end) / 2 + .3, high + h * .52), 180 if q > 0 else 0, "arm")
        b.small("festoon", lambda: [S.tube("FESTOON", "black", [(0, i * (reach * .55) / 7 + (reach * .55) / 7 * f, -.30 * 4 * f * (1 - f)) for i in range(7) for f in np.linspace(0, 1, 7)[:6]], .013, 6)] + [S.box("CABLE TROLLEY", "galvanised", (.05, .06, .07), (0, i * (reach * .55) / 7, .02)) for i in range(8)], (.24 + .06 * k, yp + reach * .30, high - .02), 0, "arm")
        b.small("column bolts", lambda: [S.join(S.hexes("ANCHOR BOLT", [(r * 1.42 * math.cos(a), r * 1.42 * math.sin(a), .05) for a in np.arange(12) * math.pi / 6 + .13], r=.026, h=.035, mat="galvanised"), "ANCHOR BOLTS")], (0, yp, 0))
        b.small("crane sign", lambda: D.sign([f"MAX {cap} t", "NO ENTRY", "UNDER LOAD"], .8, .6), (-r * 1.1 - .03, yp, 1.75))
        for x in (Lb * .5, -Lb * .5):
            b.add([S.box("HAZARD BAND", "black", (.07, .228, .166), (x + d, 0, zs)) for d in np.arange(-.5, .51, .2)], node="hook")
        b.add(D.text(f"{cap} t", .13, (0, -.112, zs), (0, -1, 0), mat="black"), node="hook")
        for x in xs_:                                                                # lines with which two hands steer her
            a, e = (x, -sp, zs - .1), (x * 1.1 + .12, y0 - .62, 1.12)
            b.rope("tag line", a, e, "hook", "", .009, "rope_soft", long=math.dist(a, e) + .30)
        b.person("OPERATOR", (-2.6, yp + .75, 0), 60, look=1)
        b.person("POINTING", (xs_[1] * 1.1, y0 - .95, 0), 90, look=2)
        b.person("STANDING", (xs_[0] * 1.1, y0 - .95, 0), 90, look=0)
        D.clutter(b, [("fire", r * 1.62 + .7, yp - .3, -90), ("wire", 5.4, yp + .3, 15), ("timber", 7.2, yp, 4), ("weeds", 2.0, yp - 1.6, 20), ("puddle", -4.5, yp + .2, 10), ("oil", .9, yp + .9, 0), ("hose", -5.6, yp - .8, 0)])
        for i in range(4):
            b.small("spare sling", lambda: [S.K.bar("SPARE SLING", ("yellow", "blue")[i % 2], [(0, .14 * math.cos(a), .45 * math.sin(a)) for a in np.linspace(0, 6.2, 18)], [(-.004, -.05), (.004, -.05), (.004, .05), (-.004, .05)], up=np.array([(0, math.cos(a), math.sin(a)) for a in np.linspace(0, 6.2, 18)]), angle=40)], (-r - .28 - .10 * i, yp - .15, 1.4))
        b.small("sling hook", lambda: [S.rod("SLING RAIL", "galvanised", (-.02, 0, 1.84), (-.95, 0, 1.84), .022, 8)], (-r * 1.05, yp - .15, 0))
    b.notes.append("Lift her over the quay before you swing her in.")
    if boat.fin:
        b.notes.append("A yacht's mast must be down, or stand beside the jib.")
    b.facts.update(capacity=math.ceil(w * 1.15), reach=round(reach, 1), slings=len(xs_), depth=boat.draught + .4)


# ------------------------------------------------------------------------------------------------ the forklift and its rack
def truck(b, w, forks, top, node):
    """The truck, its mast at x = 0, forks to −x. ``top`` = how high the forks go."""
    k = min(1.0, max(0.0, (w - 2) / 12))
    wd, lg = 2.5 + .6 * k, 4.4 + 1.6 * k
    R, r2 = .62 + .16 * k, .52 + .12 * k
    hm = top * .5 + 1.5                                                            # the mast's outer part; the inner one doubles it
    F, my, ax = [], .62 + .1 * k, .62 + .30 * k                                     # the mast rails; the front axle
    for q in (1, -1):
        F += [S.beam("MAST", "dark", (.0, q * my, .25), (.0, q * my, hm), .24, .14, up=(1, 0, 0)), S.disc("TILT PIN", "steel", (.98, q * my, 1.10), .05, .16)]
        F += [S.rod("TILT CYLINDER", "yellow", (.14, q * my, 1.7), (.98, q * my, 1.10), .06, 12)]
    F += [S.bar("MAST TIE", "dark", (.17, -my, z), (.17, my, z), .10, .16) for z in (.5, hm * .55, hm - .15)]
    F += [S.rbox("FRAME", "yellow", (lg - .6, 2 * (my + .03), .62), (lg / 2 + .2, 0, .82), .08, 2), S.rbox("ENGINE HOOD", "yellow", (lg - .1 - 2.58, wd * .62, .85), ((lg + 2.48) / 2, 0, 1.52), .16, 3),
          S.rbox("COUNTERWEIGHT", "grey", (.90 + .3 * k, wd * .92, 1.42), (lg + .60 + .15 * k, 0, 1.22), .24, 4), S.rbox("WEIGHT NECK", "grey", (.8, wd * .46, .9), (lg - .1, 0, 1.0), .05, 1), *(S.rbox("FENDER", "yellow", (R * 2.2, wd * .19, .08), (ax, q * (wd * .5 - .22 - .06 * k), 2 * R + .16), .04, 2) for q in (1, -1))]
    F += [S.box("GRILLE", "black", (.02, wd * .5, .5), (lg + 1.05 + .30 * k, 0, 1.35)), *(S.box("REAR LAMP", "red", (.03, .16, .10), (lg + 1.05 + .30 * k, q * wd * .36, 1.75), .01) for q in (1, -1))]
    cx, ch, cz = 1.75, 1.62, 1.55
    F += [S.rbox("CAB FLOOR", "dark", (1.5, 1.25, .12), (cx, 0, cz - .06), .03, 1), S.rbox("CAB ROOF", "yellow", (1.62, 1.36, .10), (cx, 0, cz + ch), .04, 2), S.rbox("SEAT", "black", (.5, .5, .5), (cx + .3, 0, cz + .3), .08, 2),
          S.rbox("SEAT BACK", "black", (.14, .5, .6), (cx + .55, 0, cz + .75), .06, 2), S.rod("STEERING COLUMN", "black", (cx - .5, 0, cz), (cx - .28, 0, cz + .62), .04, 8), S.disc("STEERING WHEEL", "black", (cx - .27, 0, cz + .65), .19, .03, "x", 24)]
    for x in (-.72, .72):
        F += [S.bar("CAB POST", "yellow", (cx + x, q * .60, cz), (cx + x * .9, q * .58, cz + ch), .08, .07) for q in (1, -1)]
    F += [S.box("CAB GLASS", "glass", (1.36, .012, ch - .2), (cx, q * .60, cz + ch / 2)) for q in (1, -1)] + [S.box("CAB GLASS", "glass", (.012, 1.12, ch - .2), (cx + x, 0, cz + ch / 2)) for x in (-.70, .70)]
    F += [S.disc("BEACON", "amber", (cx, .4, cz + ch + .12), .07, .14, "z", 16), S.ladder((cx, -.93, .35), (cx, -.66, cz), .45, "dark", (0, 1)), S.rod("EXHAUST", "chrome", (lg * .72, wd * .24, 1.9), (lg * .72, wd * .24, 2.75), .055, 12)]
    F += [S.disc("AXLE", "dark", (ax, 0, R), .16, wd * .8, "y", 20), S.disc("REAR AXLE", "dark", (lg - .55, 0, r2), .13, wd * .7, "y", 20)]
    if not S.light():
        for q in (1, -1):
            F += [S.box("HEAD LAMP", "white", (.07, .17, .13), (-.20, q * my, hm * .55 + .3), .015), S.box("LAMP GLASS", "lamp", (.01, .14, .10), (-.24, q * my, hm * .55 + .3), .01), S.box("MIRROR ARM", "black", (.03, .35, .03), (cx - .72, q * .80, cz + ch - .25)), S.rbox("MIRROR", "black", (.03, .17, .30), (cx - .72, q * .99, cz + ch - .35), .012, 1),
                  S.K.plate("TILT EAR", "dark", [(.05, 1.58), (.24, 1.64), (.24, 1.76), (.05, 1.82)], S.SIDE, q * my - .09, q * my - .07), S.tube("MAST HOSE", "black", [(.13, q * (my - .10), .7), (.16, q * (my - .10), hm * .5), (.13, q * (my - .10), hm - .2)], .018, 8, spline=3), S.tube("MAST HOSE", "black", [(.13, q * (my - .15), .7), (.17, q * (my - .15), hm * .5), (.13, q * (my - .15), hm - .2)], .014, 8, spline=3),
                  S.box("SIDE STEP", "dark", (.55, .22, .04), (ax + R + .40, q * wd * .40, .55)), S.bar("STEP ARM", "dark", (ax + R + .40, q * wd * .40, .53), (ax + R + .40, q * my, .60), .05, .05), *D.text(f"{max(3, math.ceil(w)):g} t", .26, (lg * .72, q * (wd * .31 + .004), 1.55), (0, q, 0), mat="black"), S.box("AIR FILTER", "black", (.32, .22, .30), (lg * .5 + .95, q * wd * .20, 2.0), .06)]
            F += [S.join([S.rod("MAST CHAIN", "steel", (.112, q * (my - .28) + d, .5), (.112, q * (my - .28) + d, hm - .15), .009, 6) for d in (-.02, .02)], "MAST CHAIN")]
        for i in range(5):
            F.append(S.box("HAZARD STRIPE", "black", (.012, .16, .30), (lg + 1.05 + .30 * k + .004, (i - 2) * wd * .19, .82)).moved())
        F += [S.box("NUMBER", "white", (.006, .52, .12), (lg + 1.06 + .30 * k, 0, 1.80)), S.tube("WIPER", "black", [(cx - .71, .1, cz + .3), (cx - .72, -.25, cz + .85)], .008, 5), S.box("DASH", "black", (.22, 1.0, .20), (cx - .55, 0, cz + .55), .03)]
        F += [S.rod("CAB GRIP", "black", (cx - .62, -.66, cz + .3), (cx - .62, -.66, cz + 1.1), .016, 8)]
    F += [S.bar("FENDER ARM", "dark", (ax + R * .95, q * (wd * .5 - .22 - .06 * k), 2 * R + .14), (ax + R * .95 + .12, q * my, 1.08), .07, .05) for q in (1, -1)]
    b.add(F, node=node)

    def wheel(q, w_):
        c = [(q * .55, -w_ * .42), (q * .62, -w_ * .5), (q * .93, -w_ * .46), (q, -w_ * .30), (q, w_ * .30), (q * .93, w_ * .46), (q * .62, w_ * .5), (q * .55, w_ * .42)]
        lug = S.box("TREAD", "rubber", (.05, w_ * .5, .035))
        out = [S.revolve("TYRE", "rubber", c, 40, closed=True), S.revolve("RIM", "white", [(0, w_ * .20), (q * .22, w_ * .24), (q * .5, w_ * .10), (q * .57, w_ * .42), (q * .57, -w_ * .42), (q * .5, -w_ * .1), (0, -w_ * .1)], 32)]
        if not S.light():
            out.append(S.join([lug.moved(rotation((0, 1, 0), a) @ rotation((0, 0, 1), g * 28), rotation((0, 1, 0), a) @ np.array([0, g * w_ * .24, q])) for i, a in enumerate(np.arange(0, 360, 12)) for g in ((1, -1)[i % 2],)], "TREAD"))
            out.append(S.join(S.hexes("NUTS", [(q * .3 * math.cos(a), w_ * .20, q * .3 * math.sin(a)) for a in np.arange(8) * math.pi / 4], (0, 1, 0), .022, .03) or [lug], "NUTS"))
        return out
    f, a = b.piece("front wheel", lambda: wheel(R, .42 + .12 * k)), b.piece("rear wheel", lambda: wheel(r2, .36))
    for q in (1, -1):
        b.put(f, (ax, q * (wd * .5 - .22 - .06 * k), R), 0, node + " front wheels", flip=q < 0)
        b.put(a, (lg - .55, q * (wd * .5 - .28), r2), 0, node + " rear wheels", flip=q < 0)
    for name, x, q in ((" front wheels", ax, R), (" rear wheels", lg - .55, r2)):
        b.move(node + name, "drive", "turn", (0, 1, 0), tuple(b.at((x, 0, q))), math.degrees(1 / q), node)
        b.move(node + name, "ahead", "turn", (0, 1, 0), tuple(b.at((x, 0, q))), -math.degrees(1 / q))
    return my, hm, lg, wd, ax


def rack(b, x0, y1, bays, levels, wide, step, deep, first, node="body"):
    """A steel rack along x from ``x0``, its open side at ``y1`` looking to +y. -> [(x, y, z)] of the runners' tops, middle of each berth."""
    H = first + step * (levels - 1) + step * .55
    ys = (y1 - .15, y1 - deep * .5, y1 - deep + .15)
    post = b.piece("rack post", lambda: [S.beam("RACK POST", "blue", (0, 0, 0), (0, 0, H), .20, .16, up=(1, 0, 0)), *S.flange_plate("POST FOOT", "blue", (0, 0, 0), .36, .32, .02)])
    out = []
    for i in range(bays + 1):
        x = x0 + i * wide
        for y in ys:
            b.put(post, (x, y, 0), 0, node)
        for n in range(levels):
            z = first + n * step - .30
            b.add(S.bar("RACK SIDE", "blue", (x, ys[0], z), (x, ys[2], z), .08, .14), node=node)
        if not S.light():
            b.add([S.bar("RACK BRACE", "galvanised", (x, ys[j], first + n * step - .3), (x, ys[j + 1], first + (n + 1) * step - .3), .05, .05) for n in range(levels - 1) for j in (0, 1)], node=node)
    beam = b.piece("rack beam", lambda: S.bar("RACK BEAM", "amber", (.05, 0, 0), (wide - .05, 0, 0), .07, .16))
    for i in range(bays):
        for n in range(levels):
            z = first + n * step
            if n or first > .5:
                for y in (ys[0] - .25, ys[1], ys[2] + .25):
                    b.put(beam, (x0 + i * wide, y, z - .20), 0, node)
            out.append((x0 + (i + .5) * wide, (ys[0] + ys[2]) / 2, z))
    b.add([S.bar("RACK TIE", "blue", (x0, y, H - .06), (x0 + bays * wide, y, H - .06), .08, .10) for y in ys], [S.bar("BACK BRACE", "galvanised", (x0 + i * wide, ys[2], .2), (x0 + (i + 1) * wide, ys[2], H - .2), .06, .06) for i in range(0, bays, 2)], node=node)
    return out


def boat_forklift(b, boat, s):
    wet, L = b.water, boat.length
    levels, bays = int(s["levels"]), int(s["bays"] or 4)
    fl = max(2.4, .60 * L)
    gap = min(.52 * boat.beam / 2, 1.0)                                            # the forks' middle lines left and right of her keel
    tall = max(boat.top - boat.bottom, .1) + max(1.0, .16 * L) + .55               # one level, with her windscreen
    step = round(tall, 1)
    first = .75
    top = first + (levels - 1) * step + .5
    back = float(boat.x1) + .35                                                    # the mast stands this far behind her middle
    xq = 0.0                                                                       # the quay's edge: she hangs before it
    at = np.array([xq - .62 - float(boat.x1), 0.0, 0.0])
    zf = .80                                                                       # the forks as drawn: just over the ground
    low = boat.low(float(boat.cx), gap)
    at[2] = zf + .06 - (low[0] if low else boat.bottom)
    if at[2] + boat.bottom < .12:
        zf += .12 - (at[2] + boat.bottom)
        at[2] = .12 - boat.bottom
    xm = at[0] + back                                                              # the mast
    F = np.eye(4)
    F[0, 3] = xm
    down = at[2] + boat.z - wet + .35                                              # she floats, and the forks 35 cm under her
    drop = max(.5, down - .9)                                                      # the inner stage goes below the quay with the forks
    with b.tilted(F):
        my, hm, lg, wd, ax = truck(b, boat.weight, fl, top + 2 * max(0.0, 2 * drop - 1.3), "truck")
        for q in (1, -1):
            b.add(S.beam("INNER MAST", "steel", (-.02, q * (my - .15), .2), (-.02, q * (my - .15), hm + .06), .18, .10, up=(1, 0, 0)), node="mast")
        b.add(S.bar("INNER TIE", "dark", (.03, -my + .12, hm), (.03, my - .12, hm), .08, .14), S.rod("LIFT ROD", "chrome", (.03, 0, .36 + drop), (.03, 0, hm - .06), .038, 14), node="mast")
        b.add(S.rod("LIFT BARREL", "dark", (.03, 0, .32), (.03, 0, hm - .14 - drop), .058, 16), S.bar("BARREL FOOT", "dark", (.03, 0, .36), (.22, 0, .50), .10, .10), node="truck")
        G = [S.bar("CARRIAGE", "dark", (-.18, -wd * .42, z), (-.18, wd * .42, z), .10, .16) for z in (zf + .02, zf + .75)]
        G += [S.bar("CARRIAGE POST", "dark", (-.18, q * (my - .15), zf - .1), (-.18, q * (my - .15), zf + 1.2), .12, .10, up=(1, 0, 0)) for q in (1, -1)]
        for q in (1, -1):
            o = [(-.24, zf - .16), (-.24, zf + .85), (-.32, zf + .85), (-.34, zf + .02), (-fl - .3, zf - .02), (-fl - .3, zf - .055), (-fl * .5, zf - .13), (-.34, zf - .16)]
            G += [S.plate("FORK", "steel", o, S.SIDE, q * gap - .09, q * gap + .09, .004), S.rbox("FORK PAD", "carpet", (fl - .25, .24, .05), (-fl / 2 - .32, q * gap, zf + .025), .02, 2)]
        b.add(G, node="forks")
        b.lanes.append((-wd / 2 - .35, wd / 2 + .35))
    far = 2.0 + L * .55 + lg                                                         # how far it drives back before it turns
    b.control("forks", "Forks", -down, top - zf, 0.0, "m", .4)
    b.control("drive", "Back from the quay", 0, far, 0.0, "m", 1.5)
    b.control("turn", "Turned to the rack", 0, 90, 0.0, "°", 12)
    b.control("ahead", "Ahead into the rack", 0, L + 3.0, 0.0, "m", .6)
    axle = (xm + ax, 0, 0)
    own, b.motions = b.motions, []
    b.move("truck", "drive", axis=(1, 0, 0))
    b.move("truck", "turn", "turn", (0, 0, 1), axle)
    b.move("truck", "ahead", axis=(-1, 0, 0))
    lo, hi = b.controls["forks"].lo, b.controls["forks"].hi
    b.move("mast", "forks", on="truck", table=[(lo, -drop), (0, 0), (hi, hi * .5)])                       # the inner stage goes below the quay with the forks
    b.move("forks", "forks", on="truck")
    b.motions += own
    b.rest = Rest(tuple(at), 0.0, "forks")
    # the rack: the truck turned stands with its middle line at x = the axle's place after driving back
    line = axle[0] + far
    wide = round(boat.wide + .75, 1)
    deep = min(L * .72, L - .6)
    dist = 0.0 - (axle[0] - (at[0] + float(boat.cx)))                              # her middle before the axle, along the forks (negative x)
    yr = -abs(dist) - (L + 3.0)                                                    # … and ahead by L + 3: her middle in the rack
    slot = bays // 2
    berths = rack(b, line - (slot + .5) * wide, yr + deep / 2, bays, levels, wide, step, deep, first)
    for x, y, z in berths:
        for q in (1, -1):
            yy = min(gap + .42, .42 * boat.beam)
            key = b.piece("rack bunk", lambda: S.rbox("RACK BUNK", "carpet", (.20, deep - .5, .09), (0, 0, -.075), .03, 2))
            b.put(key, (x + q * yy, y, z))
            low2 = boat.low(float(boat.cx), yy)
        M = np.eye(4)
        M[:3, :3] = rotation((0, 0, 1), 90)
        M[:3, 3] = (x, y - float(boat.cx), z - .03 - (low2[0] if low2 else boat.bottom))
        b.berths.append(M)
    if not S.light():
        x9, y9, H = line - (slot + .5) * wide, yr + deep / 2, first + step * (levels - .45)
        for i in range(bays):
            for n in range(levels):
                nr = f"{'ABCDEFGHIJKL'[i]}{n + 1}"
                b.add(S.box("BERTH NUMBER", "white", (.44, .012, .26), (x9 + (i + .5) * wide, y9 - .32, first + n * step - .22), .01) if n else [], D.text(nr, .19, (x9 + (i + .5) * wide, y9 - .312, first + n * step - .22), (0, 1, 0), mat="black") if n else D.text(nr, .9, (x9 + (i + .5) * wide, y9 + 1.4, .004), (0, 0, 1), (0, -1, 0)))
        for i in range(bays + 1):
            b.small("post guard", lambda: [S.K.plate("POST GUARD", "yellow", [(-.22, 0), (.22, 0), (.22, .22), (.17, .22), (.17, .05), (-.17, .05), (-.17, .22), (-.22, .22)], S.TOP, 0, .55, .01), *(S.box("GUARD STRIPE", "black", (.10, .006, .55), (x, -.003, .275)) for x in (-.13, .09))], (x9 + i * wide, y9 - .03, 0), 180)
            for n in range(1, levels):
                b.small("rack bolts", lambda: S.join(S.hexes("RACK BOLT", [(x, .11, z) for x in (-.04, .04) for z in (-.32, -.22, -.12)], (0, 1, 0), .014, .014, "galvanised"), "RACK BOLTS"), (x9 + i * wide, y9 - .15, first + n * step), 0, "body")
        b.small("rack sign", lambda: D.sign([f"MAX {math.ceil(boat.weight * 1.25)} t", "PER BERTH"], 1.2, .55), (x9 + bays * wide + .13, y9 - .15, 1.9), 90)
        b.person("POINTING", (xm - 2.0, 3.6, 0), -100, look=1)
        b.person("STANDING", (x9 + bays * wide + 1.6, y9 + 1.0, 0), 160, outfit="OFFICE", look=2)
        b.person("KNEELING", (x9 + bays * wide * .5 + .5, y9 + .4, 0), -90, look=3) if bays > 3 else None
        D.clutter(b, [("power", x9 + bays * wide + 1.4, y9 - 2.2, 0), ("fire", x9 + bays * wide + 1.2, y9 - 3.8, 180), ("hose", x9 + bays * wide + 2.8, y9 - 1.0, 0), ("timber", x9 + bays * wide + 3.8, y9 - 3.6, 85), ("puddle", 4.5, 4.5, 30), ("oil", xm + 3, -.4, 0), ("weeds", 7, 9, 0), ("puddle2", line, y9 + 4.4, 15), ("barrier", 1.0, 6.4, 90), ("barrier", 1.0, 9.0, 90)])
        for i in range(-1, bays + 1):
            b.add(S.on("LANE LINE", "white", x9 + i * wide - .06, x9 + i * wide + .06, y9 + .3, y9 + 3.2, .001, .004), node="ground") if i >= 0 else None
    if b.ground:
        x1, y0 = line + (bays - slot) * wide + 14, yr - deep / 2 - 8
        b.add(S.land([(.05, y0), (x1, y0), (x1, 16), (.05, 16)], bottom=wet - 3.6, mat="asphalt"), node="ground")
        S.quay_wall(b, 0, y0, 16, wet)
    b.notes.append("The forks go below the quay's edge into the water: she floats off them.")
    b.facts.update(capacity=math.ceil(boat.weight * 1.25), berths=len(berths), levels=levels, level_height=step, rack_height=round(first + step * (levels - .45), 1), forks=round(fl, 1))


def stands(b, boat, s):
    b.wet = False
    b.water = -50.0
    heavy = boat.weight > 60
    z = s["high"] or (round(min(1.6, max(.45, .35 + boat.length * .012)), 2) if not boat.fin else .42)
    at = np.array([-boat.mid, 0.0, z - boat.bottom])
    lx, ly = (.30, .34) if boat.weight < 12 else (.45, .60) if not heavy else (.9, 1.2)
    n = C.keel_blocks(b, boat, at, 0.0, 1.3 if not heavy else 1.8, lx, ly, mats=("old_timber", "softwood") if not heavy else ("precast", "old_timber"))
    how, m = s["sides"], 0
    if how == "cradle" and not heavy:
        half = boat.beam / 2 + .1
        xs_ = C.spread(boat.x0 + .2 * boat.length + at[0], boat.x1 - .28 * boat.length + at[0], 3.2)
        b.add([S.beam("CRADLE CROSS", "blue", (x, -half, .11), (x, half, .11), .18, .14) for x in xs_], [S.bar("CRADLE RAIL", "blue", (xs_[0] - .2, y, .11), (xs_[-1] + .2, y, .11), .10, .16) for y in (-half * .55, half * .55)])
        m = C.cradle_posts(b, boat, at, xs_, .20, half, mat="blue", pad=.30, r=.045)
    elif heavy:
        m = C.bilge_blocks(b, boat, at, 0.0, 3.6, .9, 1.0)
    else:
        m = C.stands(b, boat, at, 0.0, 1.9 if boat.weight < 12 else 2.2, mat={"cradle": "blue"}.get(how, how))
    b.rest = Rest(tuple(at), 0.0, "")
    if b.ground:
        S.paved(b, -boat.length * .5 - 25, boat.length * .5 + 25, -boat.wide * .5 - 25, boat.wide * .5 + 25, "concrete")
    if not S.light():
        hw = boat.wide / 2
        L = boat.length
        if heavy:
            D.workplace(b, -L * .42, L * .42, -hw - 1.6, 1, high=min(8.0, max(2.0, z + (boat.top - boat.bottom) * .55)), every=12)
            D.workplace(b, -L * .36, L * .40, hw + 2.0, -1, high=2.0, every=17, seed=2)
        else:                                                                        # someone at her bottom, a boat ladder, a plank on trestles, tools
            up = max(1.4, z + (boat.top - boat.bottom) * .86)
            b.small(f"boat ladder {up:.1f}", lambda: S.ladder((0, 0, 0), (0, .22 * up, up), .42, "alu", (0, 1), cage=False), (-L * .30, -hw - .16 * up - .1, 0))
            b.person("KNEELING", (L * .06, -hw - .35, 0), 90, look=1)
            b.person("OPERATOR", (L * .27, hw + .45, 0), -90, look=2)
            D.clutter(b, [("trestle", L * .16, -hw - 1.5, 90), ("power", -L * .48, -hw - 1.6, 180), ("hose", -.1 * L, -hw - 1.7, 0), ("timber", L * .5 + 1.4, -hw - .2, 80), ("puddle", 0, -hw * .5, 0), ("puddle", L * .3, hw * .6, 40), ("weeds", L * .5 + 2, hw + .6, 0), ("weeds2", -L * .5 - 1.4, .4, 50)])
            b.small("paint gear", lambda: [S.revolve("PAINT TIN", "white", [(0, 0), (.10, 0), (.10, .22), (.105, .225), (.09, .225), (.09, .18), (0, .18)], 20, "z"), S.disc("PAINT", "red", (0, 0, .185), .09, .01, "z", 20), S.revolve("BUCKET", "black", [(0, 0), (.10, 0), (.14, .26), (.13, .26), (.09, .01), (0, .01)], 20, "z").moved(t=(.34, .10, 0)), S.box("ROLLER TRAY", "black", (.30, .40, .05), (.0, .42, .025), .01), S.rod("ROLLER", "carpet", (-.1, .36, .08), (.1, .36, .08), .03, 12), S.rod("ROLLER ROD", "galvanised", (0, .36, .08), (.2, .9, .03), .008, 6), S.box("DROP CLOTH", "carpet", (1.5, 1.2, .004), (.1, .2, .003))], (L * .06 + .75, -hw - .55, 0))
    b.facts.update(keel_blocks=n, supports=m, keel_height=z)


COLOUR = (("yellow", "Yellow"), ("blue", "Blue"), ("white", "White"), ("grey", "Grey"))
KINDS = (
    Kind("yard_crane", "Yard crane", "small", yard_crane, (Field("colour", "Colour", COLOUR),), 40, 22, "A crane on the quay's edge; its spreader keeps the slings off her sides."),
    Kind("boat_forklift", "Forklift for boats and its rack", "small", boat_forklift,
         (Field("levels", "Levels", (("4", "4"), ("3", "3"), ("5", "5"))), Field("bays", "Boats side by side", lo=2, hi=12, step=1, start=4)), 16, 13, "Its forks reach below the quay; it puts her on any level of the rack.", fin=False),
    Kind("stands", "Blocks and stands", "small", stands,
         (Field("sides", "Sides held by", (("blue", "Stands, blue"), ("yellow", "Stands, yellow"), ("galvanised", "Stands, galvanised"), ("cradle", "A cradle"))), Field("high", "Her keel above the ground", lo=.25, hi=3, step=.05, unit="m")),
         5000, 130, "Keel blocks carry her, stands or bilge blocks keep her upright.", 1.0),
)
