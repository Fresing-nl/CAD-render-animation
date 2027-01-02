"""Bogies of metro trains and trams (task 0905d2): the metro's is ``gear_coach``'s with a beam for the third rail's shoe; the low ones lie flat between and beside small wheels – a side beam at
the axle's height, rubber springs in a V at every axle box, a magnet brake over each rail, on a tram the motors along the outside. x forward, z from the rail, its middle at x = 0.
Sizes and links: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rbox, revolve, rounded, tube
from ..modular import Fact
from ..train_frame import Field, Gear, Option
from ..trains_plain.gear import ASKS, NARROW, WIDE, YES, moved, two
from . import _gear_pit as pit
from . import gear_parts as G
from ._look import LIMITS, Look, drawn
from .gear_coach import corners, draw, driven
from .gear_loco import spring

B = "bogiegrey"
FACTS = {"city": Fact("wheelset: does it belong to a bogie that draws its own gear case and has its discs on the axle (metro, tram)", lambda lay: bool(lay.gear.full), False)}
FACTS["rubber_run"] = Fact("wheelset: load tyres outside the emergency steel wheels",
                           lambda lay: lay.gear.id == "metro" and lay.sp.get("gear_running") == "rubber", False)
RUNNING = Field("running", "Running wheels", (Option("rail", "Steel on rails"), Option("rubber", "Rubber with guide rollers", 0)))
SHOES = Field("shoes", "Shoes for the third rail", (Option("yes", "Yes"), Option("no", "No, a wire above")))


def shoes(s, v, y, X, r, out=1.42):
    """A beam that insulates, between the axle boxes on each side; on it an arm with the shoe that slides on the third rail, its cable, a fuse box."""
    if getattr(v, "shoes", "no") != "yes" or not v.near:
        return
    n, o = v.pick(3, 1, 0), y + .20
    s.both(M.slab("SHOE BEAM", "castiron", rounded([(-X + .22, .235), (X - .22, .235), (X - .22, .355), (-X + .22, .355)], .02, n), SIDE, o - .035, o + .035, v.pick(.005, 0, 0), seg=1))
    for k in (1, -1):
        x = k * (X - .34)
        s.both(M.slab("SHOE BEAM HOLDER", B, rounded([(x - .05, .25), (x + .05, .25), (x + .05, r + .10), (x - .05, r + .10)], .01, 1), SIDE, y + .06, o - .03, .003, seg=1))
    s.both(M.slab("SHOE HOLDER", "castiron", rounded([(-.13, .215), (.13, .215), (.13, .375), (-.13, .375)], .02, n), SIDE, o + .035, o + .065, v.pick(.004, 0, 0), seg=1),
           M.slab("SHOE ARM", "castiron", rounded([(o + .06, .30), (o + .10, .325), (out - .08, .205), (out - .02, .150), (out - .06, .135), (o + .10, .255), (o + .06, .245)], .02, n), FRONT, -.050, .050, v.pick(.006, 0, 0), seg=1),
           M.slab("SHOE", "worn", rounded([(-.15, .150), (-.11, .118), (.11, .118), (.15, .150), (.15, .165), (-.15, .165)], .01, n), SIDE, out - .10, out + .01, v.pick(.004, 0, 0), seg=1),
           rbox("FUSE BOX", "blackpaint", (.22, .10, .13), (.42, o + .085, .30), .015, v.pick(2, 1, 0)))
    s.both(M.hose([(.05, o + .10, .28), (.14, o + .16, .30), (.24, o + .14, .33), (.32, o + .09, .31)], .013))


def damper(s, x, y, z0, z1, r=.034, both=True):
    """A shock absorber standing upright: its tube, the rod, an eye at each end."""
    m = z0 + (z1 - z0) * .60
    p = [tube("DAMPER", "greypaint", [(x, y, z0), (x, y, m)], r, 16), tube("DAMPER", "greypaint", [(x, y, m - .10), (x, y, m + .10)], r * 1.22, 16), tube("DAMPER ROD", "zinc", [(x, y, m), (x, y, z1)], r * .45, 9),
         *[revolve("DAMPER EYE", "castiron", [(0, -.030), (r * .95, -.030), (r * .95, .030), (0, .030)], 14, "y").moved(t=(x, y, z)) for z in (z0, z1)]]
    (s.both if both else s.put)(*p)


def label(s, x, y, z, wide=.10, tall=.055, mat="plate_white"):
    """A small plate on a side beam, with its lines."""
    s.both(rbox("BOGIE PLATE", mat, (wide, .004, tall), (x, y, z), .001, 0), *[rbox("BOGIE PLATE TEXT", "dark", (wide * w, .002, tall * .10), (x - wide * (.40 - w / 2), y + .0025, z + tall * d), 0, 0) for w, d in ((.7, .24), (.5, .0), (.62, -.24))])


def extras(s, v, y, X, r, top):
    """What a metro's bogie carries besides: a damper by the spring, a box with the sensors' cables, a sand pipe, small plates, a yellow lever that shuts the brake off."""
    if not v.close:
        return
    s.both(rbox("SENSOR BOX", "greypaint", (.24, .09, .17), (-.40, y + .125, r + .20), .012, 2), rbox("SENSOR BOX LID", "greypaint", (.20, .012, .13), (-.40, y + .174, r + .20), .004, 1))
    label(s, -.40, y + .183, r + .20, .09, .05)
    label(s, X - .30, y + .078, r + .07, .11, .05)
    for k in (1, -1):
        s.both(M.hose([(-.40 + k * .06, y + .13, r + .10), (-.40 + k * .16, y + .15, r - .02), *([(.10, y + .165, r + .10), (.285, y + .190, r + .12)] if k > 0 else ()), (k * X * .62 - (.1 if k < 0 else 0), y + .115, r + (.15 if k < 0 else .17)), (k * (X - .06), y + .13, r + .06)], .011))
    s.both(rbox("BRAKE LEVER", "tap_yellow", (.030, .016, .16), (.13, y + .115, r + .02), .006, 1), M.bolt((.13, y + .125, r + .08), (0, 1, 0), .014))
    s.put(*G.four(sand(X, r, (X + .10, y - .09, r + .20), v)))


def reach(X, r, z):
    """How far forward the wheel's flange reaches at the height ``z``, 28 mm and a finger more."""
    return X + math.sqrt((r + .028) ** 2 - (r - z) ** 2)


def sand(X, r, a, v, y=.7475, wide=.86):
    """The front left wheel's pipe: from its holder ``a`` on the frame outside the tyre down to just before where the wheel meets the rail."""
    g = (v.gauge - 1.435) / 2
    P = [a, (max(a[0] + .06, reach(X, r, r) - .02), wide + g, r + .02), (reach(X, r, .17) + .045, wide + g, .17), (reach(X, r, .10) + .042, (wide + y) / 2 + g, .10), (reach(X, r, .06) + .038, y + g, .062)]
    return [tube("SAND PIPE", "rubber", P, .0145, v.pick(8, 5, 3), spline=v.pick(3, 0, 0)), rbox("SAND HOLDER", B, (.05, .06, .05), a, .004, 0)]


def case(x, z, r, x1, z1, r1, n):
    """A gear case seen from the side: the line round the wheel on the axle and the pinion behind it."""
    d, t = math.hypot(x - x1, z - z1), math.degrees(math.atan2(z - z1, x - x1))
    a = 90 + math.degrees(math.asin((r1 - r) / d))
    return np.array([*M.arc(x, z, r, t - a, t + a, n + 3), *M.arc(x1, z1, r1, t + a, t + 360 - a, n)])


def motors(s, v, m, r, X, bx, name="castiron"):
    """Across the bogie, one at each axle, the rear one half a turn round: the motor hung on the cross beam, its coupling, the gear case round the axle. ``m`` = their places (``_gear_pit``)."""
    (mx, mz), (y0, y1) = m["motor"], m["gear"]
    R, L, ym = (.185, .57, -.125) if r > .40 else (.158, .54, -.125) if m["disc"] else (.160, .47, -.110)
    a, b = ym - L / 2, ym + L / 2
    q = [M.turned("MOTOR", "chassis", [(0, a), (R * .88, a), (R, a + .03), (R, b - .03), (R * .88, b), (0, b)], v.pick(26, 12, 6)).moved(t=(mx, 0, mz)), tube("MOTOR SHAFT", "worn", [(mx, b - .01, mz), (mx, y0 + .01, mz)], .030, v.pick(12, 6, 3)),
         tube("COUPLING", "castiron", [(mx, (b + y0) / 2 - .035, mz), (mx, (b + y0) / 2 + .035, mz)], .066, v.pick(18, 8, 4))]
    o = case(X, r, r * .48, mx, mz, R * .62, v.pick(9, 4, 2))
    q.append(M.slab("GEAR CASE", name, o, SIDE, y0, y1, .008 if v.close else 0, seg=1))
    for yy in (ym - L * .30, ym + L * .30):
        q.append(rbox("MOTOR BRACKET", B, (mx - R * .8 - bx, .05, .10), ((mx - R * .8 + bx) / 2, yy, mz), .004, 0))
    if v.close:
        for t in np.linspace(0, 2 * math.pi, 15)[:-1]:
            q.append(rbox("MOTOR RIB", "chassis", (.012, L * .72, .012), (mx + (R + .003) * math.cos(t), ym, mz + (R + .003) * math.sin(t)), 0, 0))
        q += [M.slab("GEAR CASE FLANGE", name, M.grown(o, .014), SIDE, (y0 + y1) / 2 - .010, (y0 + y1) / 2 + .010, 0), rbox("TERMINAL BOX", "blackpaint", (.16, .22, .07), (mx, ym, mz + R + .025), .008, 1), rbox("TORQUE ARM", B, (mx - R * .5 - bx, .04, .05), ((mx - R * .5 + bx) / 2, (y0 + y1) / 2, mz - .04), .004, 0),
              rbox("COUPLING GUARD", "tap_yellow", (.15, y0 - b - .01, .010), (mx, (b + y0) / 2, mz + .078), .002, 0)]
    s.put(G.half_turned(q))


def brakes(s, v, r, X, bx, bz, hang=.10):
    """At each disc on an axle its caliper, on a bracket from the beam behind; at Normal the discs as well."""
    g = (v.gauge - 1.435) / 2
    for y, R, h in pit.disc_places(r, driven(v), g):
        q = [] if v.close else [M._revolved("AXLE DISC", "discrust", [(.07, y - h), (R, y - h), (R, y + h), (.07, y + h)], 14, 34).moved(t=(X, 0, r))]
        x0, x1 = X - R - .085, X - R * .62
        yoke = [(x0, r - .06), (x1, r - .045), (x1, r + .045), (x0, r + .06)]
        for k in (1, -1) if v.close else (1,):
            a, b = sorted((y + k * (h + .022), y + k * (h + .058)))
            q.append(M.slab("BRAKE CALIPER", B, yoke, SIDE, a, b, .004 if v.close else 0, seg=1))
            if v.close:
                a, b = sorted((y + k * (h + .001), y + k * (h + .022)))
                q.append(M.slab("BRAKE PAD", "dark", [(x1 - .055, r - .045), (x1 + .008, r - .038), (x1 + .008, r + .038), (x1 - .055, r + .045)], SIDE, a, b, 0))
        if v.close:
            q += [rbox("BRAKE CALIPER", B, (.075, 2 * h + .10, .11), (x0 + .034, y, r), .006, 1), tube("BRAKE ACTUATOR", "chassis", [(x0 + .036, y + h + .05, r), (x0 + .036, y + h + .088, r)], .044, 18)]
        q.append(M.slab("CALIPER BRACKET", B, [(bx - .01, bz - hang / 2), (x0 + .02, r - .05), (x0 + .02, r + .05), (bx - .01, bz + hang / 2)], SIDE, y - .030, y + .030, 0))
        s.put(G.half_turned(q))


@drawn
def metro(v):
    model = _metro(v)
    if v.running == "rubber" and v.near:
        # The small horizontal wheels press outwards on a guide bar. A fork on
        # the end beam carries each spindle. They steer with the bogie.
        for sign in (-1, 1):
            x = sign * 1.66
            for part in (rbox("GUIDE BEARER", B, (.46, .10, .09), (sign * 1.48, .98, .655), .006, 1),
                         rbox("GUIDE FORK", B, (.15, .55, .065), (x, .945, .615), .008, 1),
                         tube("GUIDE PIN", "worn", [(x, 1.18, .32), (x, 1.18, .65)], .041, 12),
                         revolve("GUIDE ROLLER", "rubber", [(0, .34), (.144, .34), (.16, .36), (.16, .45),
                                                            (.144, .47), (0, .47)], v.pick(32, 14, 8), "z").moved(t=(x, 1.18, 0))):
                model.parts.extend((part, part.mirrored()))
    return model


def _metro(v):
    if v.full:
        return pit.metro(v, v.shoes == "yes")

    def more(s, v, y, X, r, top):
        shoes(s, v, y, X, r)
        extras(s, v, y, X, r, top)

    def own(s, v, X, r):
        if v.near:
            if driven(v):
                motors(s, v, pit.METRO, r, X, .235)
            brakes(s, v, r, X, .235, .42)
            # the bearer under the car's floor that stands on the two springs, a pad on each
            s.put(M.slab("CAR BEARER", "chassis", [(-1.16, v.gear_high + .012), (1.16, v.gear_high + .012), (1.16, .928), (-1.16, .928)], FRONT, -.13, .13, v.pick(.006, 0, 0), seg=1))
            s.both(revolve("SPRING PAD", "chassis", [(0, v.gear_high - .001), (.20, v.gear_high - .001), (.20, v.gear_high + .014), (0, v.gear_high + .014)], v.pick(24, 10, 5), "z").moved(t=(0, 1.0 + (v.gauge - 1.435) / 2, 0)))
    return draw(v, more, own)


def city(s, v, q, y, X, r, top, old):
    """On the low bogies across: a damper, cables to the brakes, small plates; on the old one hubs with six sides and a red mark."""
    x = .345 if not old else -.47
    damper(s, x, y + .10, r - .04, top)
    label(s, X * .52, y + .070, r - .02, .10, .05)
    label(s, -X * .60, y + .070, r - .02, .07, .05, "tap_yellow")
    if not old:
        for k in (1, -1):
            s.both(M.hose([(k * .10, y + .07, r + .05), (k * .22, y + .13, r + .08), (k * .345, y + .158, r + .11), (k * X * .62, y + .10, r + .14), (k * (X - .16), y + .10, r + .10), (k * (X - .06), y + .125, r + .04)], .010))
        o = y + .118                                                                     # the hub: six sides, a red mark
        q.append(M.slab("HUB", "castiron", [(X + .075 * np.cos(t), r + .075 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 7)[:-1]], SIDE, o, o + .045, .006, seg=1))
        q.append(rbox("HUB MARK", "tap_red", (.012, .003, .05), (X, o + .047, r + .045), 0, 0))


def magnet(s, v, m, rail, x, seat, face):
    """The brake over the rail that a magnet pulls down: its body, its shoe, the two springs it hangs from, on arms from the frame's ``face``."""
    s.both(M.slab("MAGNET BRAKE", "blackpaint", rounded([(-m, .105), (m, .105), (m, .150), (m - .05, .186), (-m + .05, .186), (-m, .150)], .012, 2), SIDE, rail - .045, rail + .045, v.pick(.004, 0, 0), seg=1),
           M.slab("MAGNET SHOE", "worn", [(-m + .02, .075), (m - .02, .075), (m, .105), (-m, .105)], SIDE, rail - .032, rail + .032, 0))
    a, b = sorted((face, rail + (.04 if face < rail else -.04)))
    for k in (1, -1):
        s.both(*[p.moved(t=(k * x, rail, 0)) for p in spring("MAGNET SPRING", (0, 0), .028, .006, .186, seat, 4.0)], rbox("MAGNET HANGER", B, (.08, b - a, .016), (k * x, (a + b) / 2, seat + .008), .003, 0))


def layer(s, v, x, y, R, z, top):
    """Rubber and steel in rings under the car, a plate on it, the pad under the car's beam."""
    h, n = top - z, v.pick(8, 0, 0)
    s.both(revolve("LAYER SPRING", "rubber", [(0, z), (R, z), *[(R + (.012 if i % 2 else 0), z + h * (i + .5) / 8) for i in range(n)], (R, top - .012), (0, top - .012)], v.pick(26, 12, 6), "z").moved(t=(x, y, 0)),
           revolve("SPRING PLATE", "chassis", [(0, top - .014), (R + .02, top - .014), (R + .02, top), (0, top)], v.pick(26, 12, 6), "z").moved(t=(x, y, 0)))


def light(s, v, y, X, r, top, half):
    """From further off: the two side beams, one block between them, the springs."""
    s.both(M.slab("BOGIE SIDE", B, np.array(half), SIDE, y - .06, y + .06, 0))
    s.box("BOGIE MIDDLE", "chassis", (-.40, .40), (-y, y), (r - .12, r - .02), 0, 0)
    s.box("BOGIE SPRING", "black", (-.13, .13), (y - .13, y + .10), (r + .05, top), 0, 0, both=True)
    for k in (1, -1):
        s.boxes.append(((2 * (X + .24), .2, r), (0, k * y, .5 * r + .12)))
    return s.ready()


def flat(X, r):
    half = [(X * .55, r - .13), (X - .20, r - .02), (X + .24, r - .02), (X + .24, r + .11), (X - .12, r + .15), (X * .5, r + .06)]
    return [*half, *((-a, b) for a, b in half[::-1])]


def axle_rubbers(v, X, r, y, h, n):
    """The packs of rubber and steel on both sides of an axle box: sheets in turn, leaning to the axle."""
    out = []
    for k in (1, -1):
        for i in range(n):
            d, w = .115 + .104 / n * i, .104 / n - .003
            out.append(M.slab("RUBBER SPRING", ("rubber", "chassis")[i % 2], [(X + k * d, r - .09), (X + k * (d + w), r - .09), (X + k * (d + w - .040), r + .12), (X + k * (d - .040), r + .12)][::k], SIDE, y - h, y + h, 0))
    return out


def low(springs):
    """Small wheels, the axles go across: a frame outside them with rubber at the axles, or – the old tram's – inside them on coils."""
    @drawn
    def make(v):
        inner = springs == "coil"
        if v.full:
            return pit.small(v, inner, getattr(v, "shoes", "no") == "yes")
        s, r, X, top = Look(v, LIMITS["bogie"]), v.wheel_r, v.axles_x[0], v.gear_high
        g = (v.gauge - 1.435) / 2
        y, rail, n, q = (.955 if not inner else .515) + g, .7175 + g, v.pick(4, 2, 1), []
        if not v.near:
            return light(s, v, y, X, r, top, flat(X, r))
        if inner:
            s.boxes += [((2 * (X + .24), .2, r), (0, k * y, .5 * r + .12)) for k in (1, -1)]
        o = rounded(flat(X, r), .06, n)
        s.both(M.slab("BOGIE SIDE", B, o, SIDE, y - .060, y + .060, v.pick(.012, .006, 0)))
        if v.close:
            s.both(M.slab("BOGIE FLANGE", B, M.grown(o, .010), SIDE, y + .046, y + .068, .003, holes=[M.grown(o, -.020)], seg=1))
        # ---- at each axle: the box between two rubber springs in a V, its cover, a stop over it
        a = y + .075
        q.append(M.turned("AXLE COVER", "castiron", [(0, a + .045), (.045, a + .045), (.055, a + .038), (.060, a + .012), (.098, a + .010), (.108, a), (.112, a - .10), (0, a - .10)], v.pick(28, 14, 6)).moved(t=(X, 0, r)))
        if v.close:
            q += [p.moved(t=(X, 0, r)) for p in M.around([p.moved(t=(.078, a + .010, 0)) for p in M.bolt((0, 0, 0), (0, 1, 0), .012, washer=False)], 6)]
        if springs == "rubber":
            q += axle_rubbers(v, X, r, y, .0765, v.pick(4, 2, 1))
        else:
            q += spring("AXLE SPRING", (X, y), .078, .014, r + .115, r + .270, 3.0)
            q.append(revolve("SPRING POT", B, [(0, r + .290), (.060, r + .290), (.090, r + .278), (.094, r + .255), (0, r + .255)], v.pick(24, 12, 6), "z").moved(t=(X, y, 0)))
        q += sand(X, r, (X + .22, y - .075, r + .05) if not inner else (X + .20, y + .08, r + .08), v, wide=.858 if not inner else .640)
        if v.close:
            city(s, v, q, y, X, r, top, inner)
        corners(s, q)
        # ---- two low beams across, over the magnets where they reach the rails; the rod that pulls the car stands on them; the springs under the car
        xb, z0, z1 = .25 if not inner else .20, r - .16, r - .03
        magnet(s, v, X - (reach(X, r, .19) - X) - .035, rail, xb + (.15 if not inner else .10), r - .055, y - .055 if not inner else y + .055)
        for x in (xb, -xb):
            s.put(M.slab("BOGIE MIDDLE", B, rounded(pit.beam_line(y - .05, z0, z1, **({} if inner else dict(rail=(.640 + g, .80 + g), over=.232))), .012, v.pick(2, 1, 1)), FRONT, x - .07, x + .07, v.pick(.005, 0, 0), seg=1))
        s.put(M.slab("PULL ROD", "castiron", rounded([(-xb - .07, -.045), (xb + .07, -.045), (xb + .07, .045), (-xb - .07, .045)], .04, n), TOP, z1 - .002, z1 + .038, v.pick(.005, 0, 0), seg=1),
              revolve("PIVOT", "castiron", [(0, z1 + .02), (.055, z1 + .02), (.055, top), (0, top)], v.pick(20, 10, 5), "z"))
        layer(s, v, 0, y, .20 if not inner else .17, r + .06, top)
        m = pit.SMALL if not inner else pit.OLD
        if driven(v):
            motors(s, v, m, r, X, xb + .07)
        brakes(s, v, r, X, xb + .07, (z0 + z1) / 2)
        if inner and driven(v):                                                          # no discs there: a block on each tread, on the side of the middle, with its cylinder
            t = [math.radians(d) for d in np.linspace(166, 194, v.pick(9, 4, 2))]
            block = [(X + (r + .003) * math.cos(d), r + (r + .003) * math.sin(d)) for d in t] + [(X + (r + .048) * math.cos(d), r + (r + .048) * math.sin(d)) for d in t[::-1]]
            x = X - r - .046
            s.put(G.four([M.slab("BRAKE BLOCK", "castiron", block, SIDE, .7075 + g, .7875 + g, 0), tube("BRAKE CYLINDER", "chassis", [(x - .115, .7475 + g, r), (x, .7475 + g, r)], .045, v.pick(20, 8, 4)), rbox("CYLINDER BRACKET", B, (.014, .7475 + g - y + .01, .10), (x - .108, (.7475 + g + y + .05) / 2 - .005, r + .01), 0, 0)]))
        s.both(tube("BRAKE PIPE", "galv", [(-X * .9, y + .066, r + .10), (-X * .5, y + .066, r + .02), (X * .5, y + .066, r + .02), (X * .9, y + .066, r + .10)], .007, v.pick(8, 5, 3)))
        if not inner:
            shoes(s, v, y - .02, X, r, 1.30)
        return s.ready()
    return make


@drawn
def tram(v):
    """The aisle lies between its wheels: no axle but stubs and a low bridge from side to side; along each side one motor, outside, that drives the wheel before and the wheel behind it."""
    if v.full:
        return pit.tram(v)
    s, r, X, top = Look(v, LIMITS["bogie"]), v.wheel_r, v.axles_x[0], v.gear_high
    g = (v.gauge - 1.435) / 2
    if not v.near:
        return light(s, v, .955 + g, X, r, top, flat(X, r))
    y, h, rail, q, n = .915 + g, .055, .7175 + g, [], v.pick(3, 1, 1)
    o = pit.horn(X, r, ([(.545, .115), (.590, .185)], [(.600, .415), (.560, .215)]), .048, n=n)
    s.both(M.slab("BOGIE SIDE", B, o, SIDE, y - h, y + h, v.pick(.008, 0, 0), seg=1))
    if v.close:
        s.both(M.slab("BOGIE FLANGE", B, M.grown(o, .008), SIDE, y + h - .014, y + h + .004, .002, holes=[M.grown(o, -.014)], seg=1))
    q += axle_rubbers(v, X, r, y, .052, v.pick(4, 2, 1))
    q.append(M.slab("AXLE BOX", "castiron", [(X - .150, r - .085), (X + .150, r - .085), (X + .080, r + .115), (X - .080, r + .115)], SIDE, y - h, y + h + .004, v.pick(.006, 0, 0), seg=1))
    # ---- before the wheel the sand pipe, a guard before and behind it that stays below the seat box; the cross beams over the magnets, the springs on them beside the wheels
    q += sand(X, r, (X + .262, y - .07, r - .02), v, wide=.838)
    for a0, a1 in ((32, 57), (123, 158)):
        w = [*M.arc(X, r, r + .036, a0, a1, v.pick(8, 4, 2)), *M.arc(X, r, r + .046, a1, a0, v.pick(8, 4, 2))]
        q.append(M.slab("WHEEL GUARD", "blackpaint", w, SIDE, rail - .060, rail + .150, 0))
    corners(s, q)
    for x in (.416, -.416):
        s.put(M.slab("BOGIE MIDDLE", B, rounded(pit.beam_line(y - h + .008, .140, .270, rail=(.655 + g, .790 + g), over=.245, dip=(.632, .360), end=(.800 + g, .118)), .012, v.pick(2, 1, 1)), FRONT, x - .07, x + .07, v.pick(.005, 0, 0), seg=1))
    for x in (.40, -.40):
        layer(s, v, x, .775 + g, .092, .360, top)
        s.both(revolve("SPRING PAD", "chassis", [(0, top - .001), (.085, top - .001), (.085, top + .087), (0, top + .087)], v.pick(20, 8, 5), "z").moved(t=(x, .775 + g, 0)))
    for x in (X, -X):
        s.put(M.slab("AXLE BRIDGE", B, [(-.660, .112), (.660, .112), (.660, .200), (.600, .200), (.565, .168), (-.565, .168), (-.600, .200), (-.660, .200)], FRONT, x - .060, x + .060, v.pick(.006, 0, 0), seg=1))
        s.both(M.slab("BRIDGE CHEEK", B, [(x - .060, .196), (x + .060, .196), (x + .085, r), (x + .055, r + .072), (x - .055, r + .072), (x - .085, r)], SIDE, .612 + g, .654 + g, v.pick(.006, 0, 0), seg=1))
    # ---- the rod that pulls the car from the front cross beam, the magnets, a damper
    s.put(tube("PULL ROD", "castiron", [(-.215, 0, .205), (.350, 0, .205)], .024, v.pick(14, 7, 4)), rbox("CAR BRACKET", "chassis", (.09, .10, .125), (-.215, 0, .2435), v.pick(.008, 0, 0), 1))
    magnet(s, v, X - (reach(X, r, .19) - X) - .030, rail, .285, .285, y - h)
    if v.close:
        damper(s, 0, .800 + g, .262, top - .02, .028)
        s.both(rbox("DAMPER LUG", B, (.09, .10, .012), (0, .850 + g, .222), .002, 0), rbox("DAMPER LUG", "chassis", (.09, .06, .012), (0, .800 + g, top + .004), .002, 0))
        label(s, -.10, y + h + .002, .165, .10, .05)
        s.both(M.hose([(.06, rail + .044, .158), (.03, rail + .098, .200), (-.10, y - h - .010, .185), (-.24, y - h - .010, .170)], .010))
    s.put(G.half_turned(along(v, X, r, g, y + h, driven(v))))
    if not driven(v) and not v.close:
        s.both(*[M._revolved("AXLE DISC", "discrust", [(.06, w - k), (R, w - k), (R, w + k), (.06, w + k)], 14, 34).moved(t=(x, 0, r)) for w, R, k in pit.disc_places(r, False, g)[:1] for x in (X, -X)])
    return s.ready()


def along(v, X, r, g, face, driven_):
    """The left side: the motor lengthwise with a shaft and a gear case at both ends – or the calipers of the two discs."""
    my, mz, out = 1.030 + g, .360, []
    if driven_:
        turned = np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])
        out.append(M.turned("MOTOR", "chassis", [(0, -.325), (.108, -.325), (.1225, -.300), (.1225, .300), (.108, .325), (0, .325)], v.pick(26, 12, 6)).moved(turned, (0, my, mz)))
        for d in np.linspace(-.24, .24, v.pick(9, 4, 1)) if v.near else ():
            out.append(tube("MOTOR RIB", "chassis", [(d, my + .124 * math.cos(t), mz + .124 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, v.pick(21, 11, 6))[:-1]], .006, 4, closed=True))
        for x in (.215, -.215):
            out.append(rbox("MOTOR CRADLE", B, (.06, .20, .060), (x, my - .050, .2300), .003, 0))
        for k in (1, -1):
            q = [tube("MOTOR SHAFT", "worn", [(.32, my, mz), (X - .24, my, mz)], .026, v.pick(12, 6, 3)), tube("COUPLING", "castiron", [(.385, my, mz), (.445, my, mz)], .060, v.pick(18, 8, 4)),
                 M.slab("GEAR CASE", "castiron", case(X, r, .172, X - .205, mz - .01, .105, v.pick(9, 4, 2)), SIDE, .992 + g, 1.128 + g, v.pick(.010, 0, 0), seg=1), tube("GEAR NECK", "castiron", [(X - .330, my, mz), (X - .230, my, mz)], .068, v.pick(18, 8, 4))]
            if v.close:
                q += [tube("TORQUE ARM", "zinc", [(X - .297, 1.076 + g, .262), (X - .402, 1.076 + g, .176)], .013, 8), rbox("TORQUE BRACKET", B, (.09, 1.110 + g - face, .055), (X - .405, (face - .01 + 1.105 + g) / 2, .150), .003, 0)]
            out += [p.moved(np.diag([k, 1.0, 1.0])) for p in q]
        if v.close:
            out.append(rbox("TERMINAL BOX", "blackpaint", (.20, .13, .055), (0, my - .01, mz + .145), .006, 1))
        return out
    y, R, h = pit.disc_places(r, False, g)[0]
    for k in (1, -1):
        x0, x1 = X - R - .080, X - R * .60
        q = [M.slab("BRAKE CALIPER", B, [(x0, r - .055), (x1, r - .042), (x1, r + .042), (x0, r + .055)], SIDE, y + h + .020, y + h + .050, v.pick(.004, 0, 0), seg=1), rbox("CALIPER CONSOLE", B, (.13, y + .045 - face, .16), (x0 - .055, (face - .01 + y + .045) / 2, r - .080), v.pick(.004, 0, 0), 0)]
        if v.close:
            q += [M.slab("BRAKE CALIPER", B, [(x0, r - .055), (x0 + .065, r - .050), (x0 + .065, r + .050), (x0, r + .055)], SIDE, y - h - .035, y + h + .021, .004, seg=1), M.slab("BRAKE PAD", "dark", [(x1 - .055, r - .042), (x1, r - .036), (x1, r + .036), (x1 - .055, r + .042)], SIDE, y + h + .001, y + h + .020, 0),
                  tube("BRAKE ACTUATOR", "chassis", [(x0 + .036, y + h + .048, r), (x0 + .036, y + h + .084, r)], .040, 18)]
        out += [p.moved(np.diag([k, 1.0, 1.0])) for p in q]
    return out


def one(id_, label, make, kinds, weight, base, wheel, half, high, load, speed, mass, bend, fields=(YES,), **kw):
    return Gear(id_, label, make, version=3, weight=weight, kinds=kinds, axles=two(base), wheel=lambda v: wheel, half=lambda v: half, high=high, load=load, speed=speed, mass=mass, bend=bend, driven=moved,
                fields=fields, asks=(*ASKS, "gear_half"), full=True, **kw)


TRACKS = dict(gauges=(*NARROW, *WIDE))
MODULES = (one("metro", "Bogie, metro", metro, ("rail_metro",), 5, 2.08, .42, 1.5, .88, 15, 100, 5.4, 60, (YES, SHOES, RUNNING)),
           one("metro_low", "Bogie, metro, small wheels", low("rubber"), ("rail_metro",), 1, 2.05, .37, 1.45, .56, 13, 90, 4.6, 60, (YES, SHOES)),
           one("tram", "Bogie, tram", tram, ("rail_tram",), 5, 1.85, .30, 1.25, .60, 12, 80, 3.6, 18, **TRACKS),
           one("old_tram", "Bogie, old tram", low("coil"), ("rail_tram",), 1, 1.80, .33, 1.30, .66, 9, 70, 3.0, 15, **TRACKS))
