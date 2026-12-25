"""Lights on a truck (task 0883f; no Blender): on the roof, in the visor's line, before the grille, along the cab and the frame, at the steps, in
the wheel arches, at the back. Every lamp shines (``core/lamps.py``); what UN Regulation 48 does not have for the road says so in ``Thing.show``.

The paragraphs meant below: 5.9.1 what may flash, 5.10.2 no white light seen from behind, 5.15 the colours, 6.1.2 main beams, 6.4 reversing,
6.13 end-outline markers, 6.18 side markers, 6.24 courtesy lamps (``core.lamps.R48`` is the text).
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import FRONT, plate, rbox, rounded, tube
from ..truck_frame import Field, Number, Option, Thing
from . import _kit as K
from ._kit import BUILD, DUTY, FINISH, LONG, OLD, SHAPE, SLOW, STEEL, TOWN, WORK, Bench, S, back, clamp, lamp, marker, pipe

MAIN = "More than two extra main beams: a truck may have two on the road (R48 6.1.2), the others are for the yard and the show"
AMBER = "Amber lamps to the front: on the road the marker lamps at the front are white (R48 5.15)"
MANY = "More than four marker lamps at the top of the front: on the road there are two, and two more at most (R48 6.13.2)"
BLUE = "Blue flashing lamps are for the police, the fire brigade and ambulances only"
FLASH = "Flashing lamps in the grille: on the road only what R48 5.9.1 names may flash; at work a truck with a permit has them"
STANDING = "Light under and beside the truck is for standing still: courtesy lamps go out before it drives (R48 6.24.9.1)"
BEHIND = "White work lamps seen from behind are for work only: on the road they stay off (R48 5.10.2)"
BOARD = "R48 has no lit name board: it is for shows, and for countries whose own rules allow it"
COLOUR = Field("colour", "Colour", (Option("white", "White", 6), Option("amber", "Amber", 3)))


# --------------------------------------------------------------------------------------------- the roof
def light_bar(v):
    """A bent tube over the roof's front edge, low, middle or high, its feet on rubber, the lamps standing on it."""
    b, m, r = Bench(v), STEEL[v.finish], .027
    n = int(v.lamps or 4)
    rise = {"low": .10, "middle": .24, "high": .42}[v.rise]
    w = min(v.half * .92, .95)
    zf = back(v.bend, w * .86) - .02
    pipe(b, "LIGHT BAR", m, [(-.10, -w * .90, zf), (0, -w, rise * .5 + zf * .4), (.01, -w * .94, rise), (.01, 0, rise + .012), (.01, w * .94, rise), (0, w, rise * .5 + zf * .4), (-.10, w * .90, zf)], r, .08, ends=False)
    if v.near:
        for y in (-.36 * w, .36 * w):                                  # the inner feet
            z0 = back(v.bend, abs(y)) - .015
            b.add(tube("LIGHT BAR FOOT", m, [(-.02, y, z0), (.01, y, rise)], r * .72, v.pick(12, 5, 3)))
            clamp(b, (.01, y, rise + .008), (0, 1, 0), r, m)
        for y, z0, x in ((-w * .90, zf, -.10), (w * .90, zf, -.10), (-.36 * w, back(v.bend, .36 * w) - .015, -.02), (.36 * w, back(v.bend, .36 * w) - .015, -.02)):
            b.add(S.turned("LIGHT BAR PAD", "rubber", [(0, -.015), (.052, -.015), (.052, .004), (0, .006)], (x, y, z0), (x, y, z0 + 1), v.pick(18, 6, 5)), S.turned("LIGHT BAR FOOT", m, [(0, .003), (.044, .004), (.044, .012), (.030, .018), (0, .018)], (x, y, z0), (x, y, z0 + 1), v.pick(18, 6, 5)))
            if v.close:
                b.add(S.bolts("LIGHT BAR BOLT", "steel", [(x + a, y + c, z0 + .012) for a, c in ((-.031, 0), (.031, 0))], (0, 0, 1), .013, .007))
    size = .098
    gap = min((2 * w * .92 - .24) / max(1, n - 1), .36)
    for k in range(n):
        y = (k - (n - 1) / 2) * gap
        lamp(b, f"bar_{k + 1}", (.03, float(y), rise + r + .115), v.shape, "main" if n <= 2 or abs(y) > gap * (n / 2 - .6) else "work", size, 3.0, 0, "black" if v.finish != "polished" or v.shape == "led" else "stainless", .118, foot_mat="black" if m == "black" else "stainless")
    if v.close:                                                        # the wire along the bar and into the roof
        b.add(S.hose("LIGHT BAR WIRE", "rubber", [(-.018, -w * .5, rise - .012), (-.022, 0, rise - .008), (-.022, .34 * w, rise - .012), (-.030, .36 * w, rise * .5), (-.045, .36 * w, back(v.bend, .36 * w))], .005, 6, 4))
    return b.done()


def led_bar(v):
    """One long flat LED bar low over the screen."""
    b = Bench(v)
    w = {"short": .55, "middle": 1.05, "wide": 1.50}[v.width]
    lamp(b, "led_bar", (.04, 0, .075), "slab", "main", .05, 3.0, 0, "black", .095, wide=w, high=.080)
    if v.near:
        for y in (-w * .36, w * .36):
            b.add(rbox("LED BAR FOOT", "black", (.10, .07, .014), (.0, y, -.005 + back(v.bend, abs(y)) * .5), .004, v.pick(2, 0, 0)))
    return b.done()


def roof_markers(v):
    """A row of small lamps along the roof's front edge, the middle ones closer together."""
    b, n = Bench(v), int(v.lamps or 5)
    w = min(v.half * .90, .90)
    ys = np.linspace(-w, w, n) if n != 5 else (-w, -.17, 0, .17, w)
    for k, y in enumerate(sorted(ys, key=lambda y: (abs(y), y))):
        z, x = back(v.bend, abs(float(y))) - .006, .09
        shape = {"low": (.105, .030), "bullet": (.075, .040)}[v.shape]
        name = f"roof_row_{k + 1}"
        if v.shape == "bullet" and v.near:                             # a chrome torpedo with its lens in front
            g = b
            g.add(K.spin("BULLET LAMP", "chrome", [(0, -.105), (.012, -.095), (.024, -.060), (.030, -.015), (.030, .018), (0, .018)], v.pick(18, 8, 6)).moved(t=(x, y, z + .038)),
                  rbox("BULLET LAMP FOOT", "chrome", (.070, .030, .020), (x - .020, y, z + .006), .006, v.pick(2, 0, 0)))
            from ..parts import tagged
            mat = {"white": "lens_white", "amber": "lens_amber"}[v.colour]
            g.add(tagged(K.spin("BULLET LAMP LENS", mat, [(.0275, .017), (.024, .030), (.013, .039), (0, .042)], v.pick(18, 8, 6), angle=60, open_to=(1.0, 0, 0)).moved(t=(x, y, z + .038)), name, "lens"))
            if v.close:
                g.add(tagged(K.spin("BULLET LAMP SOURCE", "white_lamp", [(0, .026), (.012, .022), (.012, .018)], 10, open_to=(1.0, 0, 0)).moved(t=(x, y, z + .038)), name, "source"))
            g.lamps.append(K.Lamp(name, "outline_front" if v.colour == "white" else "side_marker", (x + .042, float(y), float(z + .038)), (1.0, 0, 0), .055, .055))
        else:
            marker(b, name, (x, float(y), float(z + .012)), (1.0, 0, .35), v.colour, shape)
    return b.done()


def beacon(v):
    """A beacon on each side, or one: a low LED one, the tall turning one, or on a stem that folds down."""
    b = Bench(v)
    n, y = v.pick(26, 12, 6), min(.84, v.half - .10)
    z0 = back(v.bend, y)
    base = {"low": .0, "tall": .0, "stem": .20}[v.shape]
    R, h = {"low": (.070, .062), "tall": (.074, .135), "stem": (.062, .110)}[v.shape]
    P = []
    if v.near:
        P.append(S.turned("BEACON FOOT", "black", [(0, -.03), (R + .012, -.03), (R + .012, .006), (R + .004, .018), (0, .018)] if base == 0 else [(0, -.03), (.036, -.03), (.036, .010), (.018, .022), (0, .022)], (0, 0, z0), (0, 0, z0 + 1), n))
        if base:
            P += [tube("BEACON STEM", "black", [(0, 0, z0), (0, 0, z0 + base)], .013, v.pick(12, 5, 4)), rbox("BEACON HINGE", "black", (.034, .030, .034), (0, 0, z0 + .045), .006, v.pick(2, 0, 0))]
            P.append(S.turned("BEACON FOOT", "black", [(0, 0), (.024, 0), (R + .002, .016), (R + .002, .030), (0, .030)], (0, 0, z0 + base - .012), (0, 0, z0 + 9), n))
        if v.close and base == 0:
            P.append(S.bolts("BEACON BOLT", "steel", [((R + .004) * math.cos(a), (R + .004) * math.sin(a), z0 + .004) for a in np.radians((30, 150, 270))], (0, 0, 1), .009, .004))
    z = z0 + base + .016
    dome = [(R, 0), (R, h * .60), (R * .93, h * .82), (R * .70, h * .95), (0, h)]
    if v.shape == "low":
        dome = [(R, 0), (R * .99, h * .55), (R * .86, h * .86), (R * .5, h * .97), (0, h)]
    P.append(K.tagged(K.spin("BEACON", "lens_amber", dome, n, "z", 45, open_to=(0, 0, 1.0)).moved(t=(0, 0, z)), "beacon.L", "lens" if v.near else "face"))
    if v.near:
        P.append(K.tagged(K.spin("BEACON SOURCE", "white_lamp", [(R * .42, .004), (R * .42, h * .55), (0, h * .62)], v.pick(12, 6, 5), "z", 45, open_to=(0, 0, 1.0)).moved(t=(0, 0, z)), "beacon.L", "source"))
        if v.close and v.shape == "tall":                              # the ribs of its dome, the ring that holds it
            P.append(S.turned("BEACON RING", "black", [(R, .0), (R + .005, .0), (R + .005, .012), (R, .014)], (0, 0, z), (0, 0, z + 1), n))
    L = [K.Lamp("beacon.L", "beacon", (0.0, y, float(z + h * .45)), (1.0, 0.0, 0.0), 2 * R, h)]
    P = [p.moved(t=(0, y, 0)) for p in P]
    if v.number == "one":
        b.add(*P)
        b.lamps += [K.replace(L[0], name="beacon")]
        for p in b.out:
            p.lamp = p.lamp.replace("beacon.L:", "beacon:")
    else:
        b.pair(P, L)
    return b.done()


def amber_bar(v):
    """A long flat bar with amber lenses, its middle a lit sign, on two feet with a clamp each."""
    b = Bench(v)
    w = {"middle": 1.20, "wide": 1.80}[v.width]
    w = min(w, 2 * v.half - .10)
    z0 = .075
    if not v.near:
        for s, n in ((1, "L"), (-1, "R")):
            b.add(K.tagged(rbox("AMBER BAR", "lens_amber", (.26, w * .36, .085), (0, s * w * .32, z0 + .06), 0, 0), f"amber_bar.{n}", "face"))
            b.lamps.append(K.Lamp(f"amber_bar.{n}", "beacon", (0, s * w * .32, z0 + .06), (1.0, 0, 0), .30, .08, round=False))
        b.add(rbox("AMBER BAR", "black", (.27, w * .28, .09), (0, 0, z0 + .06), 0, 0))
        return b.done()
    c = v.close
    shape = rounded([(-.145, 0), (.145, 0), (.145, .028), (.115, .085), (-.115, .085), (-.145, .028)], .018, v.pick(4, 1, 1))
    base = rounded([(-.150, -.022), (.150, -.022), (.150, .006), (-.150, .006)], .008, v.pick(3, 1, 1))
    b.add(plate("AMBER BAR BASE", "black", base, K.SIDE, -w / 2, w / 2, .004 if c else 0).moved(t=(0, 0, z0)))
    for s, n in ((1, "L"), (-1, "R")):                                 # two lenses a side, a dark joint between them
        for a, e in ((.145, .30), (.312, .492)):
            b.add(K.tagged(plate("AMBER BAR LENS", "lens_amber", shape, K.SIDE, *sorted((s * a * w, s * e * w)), .010 if c else 0).moved(t=(0, 0, z0 + .004)), f"amber_bar.{n}", "lens"))
            if c:                                                      # rows of LEDs behind it
                for q in np.linspace(a * w + .05, e * w - .05, 4):
                    for x in (-.095, .095):
                        b.add(K.tagged(rbox("AMBER BAR LED", "white_lamp", (.018, .050, .026), (x, s * q, z0 + .036), .003, 1), f"amber_bar.{n}", "source"))
            else:
                b.add(K.tagged(rbox("AMBER BAR LED", "white_lamp", (.17, (e - a) * w * .7, .02), (0, s * (a + e) / 2 * w, z0 + .036), 0, 0), f"amber_bar.{n}", "source"))
        b.add(plate("AMBER BAR JOINT", "black", shape * .97, K.SIDE, *sorted((s * .300 * w, s * .312 * w))).moved(t=(0, 0, z0 + .004)))
        b.lamps.append(K.Lamp(f"amber_bar.{n}", "beacon", (0.0, s * w * .32, z0 + .05), (1.0, 0, 0), .30, .08, round=False))
    mid = plate("AMBER BAR SIGN", "dark", shape * [1.0, 1.02], K.SIDE, -.142 * w, .142 * w, .006 if c else 0).moved(t=(0, 0, z0 + .004))
    b.add(mid)
    for y in (-w * .33, w * .33):                                      # its feet
        z = back(v.bend, abs(y)) - .02
        b.add(rbox("AMBER BAR FOOT", "black", (.14, .06, z0 - .018 - z), (0, y, (z0 - .018 + z) / 2), .010, v.pick(2, 0, 0)))
        if c:
            b.add(S.bolts("AMBER BAR BOLT", "steel", [(x, y + .024, z + .035) for x in (-.05, .05)], (0, 1, 0), .012, .007))
    return b.done()


def roof_work(v):
    """Work lamps on the roof's rear edge that light the bed, the crane or the coupling behind."""
    b, n = Bench(v), int(v.lamps or 2)
    x, w = -v.deep + .05, min(.82, v.half * .8)
    for k, y in enumerate(np.linspace(-w, w, n) if n > 1 else (0.0,)):
        z = back(v.bend, abs(float(y)))
        lamp(b, f"roof_back_{k + 1}", (x, float(y), z + .115), v.shape, "work", .085, 14.0, 180.0, "black", .115, foot_mat="black")
        if v.near:
            b.add(rbox("WORK LAMP PAD", "rubber", (.07, .11, .020), (x + .04, float(y), z - .004), .006, v.pick(2, 0, 0)))
    return b.done()


# --------------------------------------------------------------------------------------------- the front
def visor_row(v):
    """A row of small round lamps along the lower edge of the visor, or a flat LED line."""
    b, n = Bench(v), int(v.lamps or 5)
    w = v.half * .78
    if v.shape == "line":
        P = [(back(v.bend, abs(y)) + .012, float(y), -v.deep * .82) for y in np.linspace(-w, w, v.pick(15, 9, 5))]
        if v.near:
            b.add(tube("VISOR LINE HOUSING", "black", [(x - .004, y, z + .002) for x, y, z in P], .014, v.pick(8, 5, 3)))
        b.add(K.tagged(tube("VISOR LINE", "white_lamp" if v.colour == "white" else "lens_amber", [(x + .008, y, z) for x, y, z in P], .009, v.pick(8, 5, 3)), "visor_line", "face"))
        b.lamps.append(K.Lamp("visor_line", "front_position" if v.colour == "white" else "side_marker", (float(max(p[0] for p in P) + .017), 0.0, -v.deep * .82), (1.0, 0, 0), 2 * w, .018, round=False))
        return b.done()
    for k, y in enumerate(sorted(np.linspace(-w, w, n), key=lambda y: (abs(y), y))):
        x = back(v.bend, abs(float(y)))
        e = (back(v.bend, abs(y) + .05) - back(v.bend, abs(y) - .05)) / .10
        look = np.array([1.0, -e * np.sign(y), -.10])
        if v.shape == "round":
            R = K.rz(math.degrees(math.atan2(look[1], 1.0))) @ K.ry(6)
            name, mat = f"visor_{k + 1}", {"white": "lens_white", "amber": "lens_amber"}[v.colour]
            at = (x, float(y), -v.deep * .72)
            N = v.pick(22, 10, 6)
            parts = [K.tagged(K.spin("VISOR LAMP LENS", mat, [(.036, .012), (.032, .024), (.018, .032), (0, .034)], N, angle=60, open_to=(1.0, 0, 0)), name, "lens" if v.near else "face")]
            if v.near:
                parts += [K.spin("VISOR LAMP RING", "chrome", [(.035, -.02), (.049, -.02), (.047, .008), (.041, .016), (.035, .012)], N, angle=50, open_to=(1.0, 0, 0)), K.tagged(K.spin("VISOR LAMP SOURCE", "white_lamp", [(0, .016), (.014, .012), (.016, .004)], v.pick(12, 6, 5), open_to=(1.0, 0, 0)), name, "source")]
            b.add(*(p.moved(R, at) for p in parts))
            b.lamps.append(K.Lamp(name, "front_position" if v.colour == "white" else "side_marker", (float(x + .03), float(y), at[2]), tuple((R @ [1.0, 0, 0]).tolist()), .072, .072))
        else:
            marker(b, f"visor_{k + 1}", (x, float(y), -v.deep * .72), look, v.colour, (.090, .028))
    return b.done()


def grille_lamps(v):
    """Two or four lamps close before the grille, on a flat bar behind it."""
    b, n = Bench(v), int(v.lamps or 2)
    w = v.half * .46
    z = v.deep * .45
    x = .115
    if v.near:
        b.add(rbox("LAMP CARRIER", "black", (.006, 2 * w + .16, .036), (.020, 0, z - .125), .001, v.pick(1, 0, 0)))
        b.pair([rbox("LAMP CARRIER FOOT", "black", (.10, .036, .006), (-.028, w * .75, z - .140), .001, v.pick(1, 0, 0))] + ([S.bolts("LAMP CARRIER BOLT", "steel", [(.024, w * .75, z - .125)], (1, 0, 0), .015, .008)] if v.close else []))
        b.add(rbox("LAMP CARRIER", "black", (.105, 2 * w + .12, .006), (.070, 0, z - .143), .001, v.pick(1, 0, 0)))
    for k in range(n):
        y = (k - (n - 1) / 2) * (2 * w / max(1, n - 1))
        lamp(b, f"grille_{k + 1}", (x, float(y), z), v.shape, "main" if n <= 2 or k in (0, n - 1) else "work", .090, 1.0, 0, "black", .138, foot_mat="black")
    return b.done()


def bumper_lamps(v):
    """Lamps standing low before the bumper's corners on a bracket each: fog lamps or far-reaching ones."""
    b, n = Bench(v), int(v.lamps or 2)
    kind = {"fog": "front_fog", "far": "main"}[v.use]
    ys = [v.half * .60, v.half * .60 - .20][:max(1, n // 2)]
    for k, y in enumerate(ys):
        x = .115 + back(v.bend, y)
        z = -.215
        for s, side in ((1, "L"), (-1, "R")):
            lamp(b, f"bumper_{k + 1}.{side}", (x, s * y, z), v.shape, kind, .075, 1.5, 0, "black", .105, foot_mat="black")
            if v.near:
                b.add(rbox("LAMP BRACKET", "black", (.16, .060, .006), (x - .070, s * y, z - .108), .001, v.pick(1, 0, 0)), rbox("LAMP BRACKET", "black", (.006, .060, .070), (x - .148, s * y, z - .080), .001, v.pick(1, 0, 0)))
                if v.close:
                    b.add(S.bolts("LAMP BRACKET BOLT", "steel", [(x - .145, s * y + q, z - .075) for q in (-.018, .018)], (1, 0, 0), .013, .007))
    return b.done()


def grille_flash(v):
    """Two or four flat flashing lamps on the grille's slats."""
    b, n = Bench(v), int(v.lamps or 2)
    w = v.half * .40
    blue = v.colour == "blue"
    for k in range(n):
        q = k // 2
        s = 1 if k % 2 == 0 else -1
        y, z = s * (w - .0 * q), .02 - .13 * q
        x = back(v.bend, y) + .012
        name = f"flash_{q + 1}.{'L' if s > 0 else 'R'}"
        mat = "mark_blue" if blue else "lens_amber"
        if v.near:
            b.add(rbox("FLASH LAMP HOUSING", "black", (.026, .150, .052), (x, y, z), .008, v.pick(3, 1, 0)))
            for i in range(6 if v.close else 3):
                m = 6 if v.close else 3
                b.add(K.tagged(rbox("FLASH LAMP LED", mat, (.010, .120 / m * .82, .030), (x + .010, y + ((i + .5) / m - .5) * .124, z), .003, v.pick(2, 0, 0)), name, "face"))
            if v.close:
                b.add(S.bolts("FLASH LAMP SCREW", "steel", [(x + .012, y + e, z + .020) for e in (-.069, .069)], (1, 0, 0), .006, .002))
        else:
            b.add(K.tagged(rbox("FLASH LAMP", mat, (.03, .15, .05), (x, y, z), 0, 0), name, "face"))
        b.lamps.append(K.Lamp(name, "beacon", (float(x + .018), float(y), float(z)), (1.0, 0, 0), .13, .035, colour=(.02, .10, 1.0) if blue else None, round=False))
    return b.done()


# --------------------------------------------------------------------------------------------- the cab's sides
def cab_row(v):
    """Marker lamps above each other on the cab's rear corner."""
    b, n = Bench(v), int(v.lamps or 4)
    lo, hi = -v.deep * .82, v.deep * .72
    for k, z in enumerate(np.linspace(lo, hi, n)):
        marker(b, f"cab_row_{k + 1}.L", (.0, .0, float(z)), (0, 1.0, 0), "amber", (.034, .085))
    return b.done()


def step_lamps(v):
    """A small lamp under the door that lights the steps, and one that lights the ground before them."""
    b = Bench(v)
    for k, x in enumerate((-.13, .13)):
        name = f"step_{k + 1}.L"
        if v.near:
            b.add(rbox("STEP LAMP HOUSING", "black", (.120, .030, .024), (x, .010, 0), .008, v.pick(3, 1, 0)))
        b.add(K.tagged(rbox("STEP LAMP", "white_lamp", (.100, .016, .006), (x, .012, -.013), .002, v.pick(1, 0, 0)), name, "face"))
        b.lamps.append(K.Lamp(name, "cab", (x, .012, -.018), (.0, -.18, -1.0), .10, .02, round=False, power=4.0))
    return b.done()


# --------------------------------------------------------------------------------------------- along the truck
def _down(k, s, out=.25):
    """The way a lamp under the truck shines: down, a little out, each its own share fore or aft. Lamps that look the same way become ONE real light in
    their middle (``lamps.real_lights``): right for two headlamps, wrong for a row along the truck."""
    a = np.array([(-.24, 0, .24, -.12, .12)[k % 5], out * s + .12 * s * (k // 5), -1.0])
    return tuple((a / np.linalg.norm(a)).tolist())


def _clear(v, x, more=.12):
    return all(abs(x - a) > v.tyre_r + more for a in v.axles_x)


def frame_row(v):
    """Marker lamps at the truck's outer edge from the cab to the end, each on a steel arm from the frame, or on the skirts."""
    b = Bench(v)
    x0, x1 = v.cab_back - .15, v.end + .12
    n = max(2, round((x0 - x1) / {"few": 1.5, "many": .75}[v.density]) + 1)
    n = min(n, 9)
    y, z = (1.215, -.075) if v.skirt else (1.195, .012)
    k = 0
    for x in np.linspace(x0, x1, n):
        x = float(x)
        if v.skirt and not _clear(v, x):
            continue
        k += 1
        marker(b, f"frame_row_{k}.L", (x, y, z), (0, 1.0, 0), "amber", (.085, .026))
        if not v.skirt and v.near:                                     # a flat arm on the frame's top, bent down at its end to carry the lamp
            b.add(rbox("MARKER ARM", "chassis", (.034, y - .39, .005), (x, (y + .39) / 2, z + .012), .001, v.pick(1, 0, 0)), rbox("MARKER ARM", "chassis", (.034, .005, .034), (x, y - .002, z - .003), .001, v.pick(1, 0, 0)))
            if v.close:
                b.add(S.bolts("MARKER BOLT", "steel", [(x, .41, z + .015)], (0, 0, 1), .014, .008))
    left = list(b.out)
    b.out += [p.mirrored() for p in left]
    b.lamps += [K.replace(q, name=q.name.replace(".L", ".R"), at=(q.at[0], -q.at[1], q.at[2]), aim=(q.aim[0], -q.aim[1], q.aim[2])) for q in list(b.lamps)]
    return b.done()


def arch_lamps(v):
    """A lamp in every wheel arch, before the tyre under the mudguard: it shines down along the tread, on the rim's edge and the road."""
    b = Bench(v)
    dz, r = v.axle_z - v.frame_z, v.tyre_r + .115
    tint = None if v.colour == "white" else (1.0, .33, .02)
    for k, x in enumerate(v.axles_x):
        turn = 48.0 if k else 180.0 - 42.0                             # the steered wheel turns: its lamp sits behind it, clear of the cab
        c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for s, side in ((1, "L"), (-1, "R")):
            name, at = f"arch_{k + 1}.{side}", np.array([x + r * c, s * 1.19, dz + r * q])
            R = K.ry(90.0 - turn)
            b.add(K.tagged(rbox("ARCH LAMP", "white_lamp" if v.colour == "white" else "lens_amber", (.20, .024, .010), (0, 0, -.004), .003, v.pick(1, 0, 0)), name, "face").moved(R, at))
            if v.near:
                b.add(rbox("ARCH LAMP HOUSING", "black", (.23, .040, .020), (0, 0, .010), .006, v.pick(2, 0, 0)).moved(R, at))
            d = np.array([(.50, .34, .18)[k % 3] * np.sign(c), (.55 if k < 3 else .30) * s, -1.0])        # each its own way: see _down
            b.lamps.append(K.Lamp(name, "cab", tuple((at + R @ [0, 0, -.014]).tolist()), tuple((d / np.linalg.norm(d)).tolist()), .20, .024, round=False, colour=tint, power=8.0))
    return b.done()


def under_glow(v):
    """A line of light under the truck's side from behind the cab to the end: it lights the road beside it."""
    b = Bench(v)
    x0, x1, z = v.cab_back - .10, v.end + .10, .40 - v.frame_z
    tint = {"white": None, "amber": (1.0, .33, .02), "blue": (.03, .16, 1.0), "green": (.02, 1.0, .18)}[v.colour]
    mat = {"white": "white_lamp", "amber": "lens_amber", "blue": "mark_blue", "green": "mark_green"}[v.colour]
    spans, a = [], x0
    for ax in sorted(v.axles_x[1:], reverse=True):
        spans.append((a, ax + v.tyre_r + .14))
        a = ax - v.tyre_r - .14
    spans.append((a, x1))
    k = 0
    for a, e in spans:
        if a - e < .35:
            continue
        n = max(1, round((a - e) / .8))
        for i in range(n):
            p, q = a + (e - a) * i / n - .02, a + (e - a) * (i + 1) / n + .02
            k += 1
            for s, side in ((1, "L"), (-1, "R")):
                name, y = f"under_{k}.{side}", s * 1.13
                if v.near:
                    b.add(rbox("UNDER LIGHT PROFILE", "alu", (p - q, .026, .016), ((p + q) / 2, y, z + .012), .003, v.pick(1, 0, 0)))
                    b.add(*[rbox("UNDER LIGHT ARM", "chassis", (.030, .70, .005), (x, s * .79, z + .022), 0, 0) for x in (p - .12, q + .12)], *[rbox("UNDER LIGHT ARM", "chassis", (.030, .005, -.10 - z), (x, s * .44, (z - .10) / 2 + .01), 0, 0) for x in (p - .12, q + .12)])
                b.add(K.tagged(rbox("UNDER LIGHT", mat, (p - q - .01, .016, .008), ((p + q) / 2, y, z), .002, 0), name, "face"))
                b.lamps.append(K.Lamp(name, "cab", (float((p + q) / 2), y, float(z - .006)), _down(k, s), float(p - q), .016, round=False, colour=tint, power=9.0))
    return b.done()


def side_work(v):
    """Work lamps on the frame beside the bed: one a side, or two."""
    b = Bench(v)
    xs = [v.cab_back - .30, v.end + .45][:1 if v.number == "one" else 2]
    for k, x in enumerate(xs):
        for s, side in ((1, "L"), (-1, "R")):
            y, z = 1.10, .095
            lamp(b, f"side_work_{k + 1}.{side}", (x, s * y, z), v.shape, "work", .070, 16.0, 90.0 * s, "black", .090, foot_mat="black")
            if v.near:
                b.add(rbox("WORK LAMP ARM", "chassis", (.050, .74, .006), (x, s * .76, z - .094), .001, v.pick(1, 0, 0)))
    return b.done()


def back_work(v):
    """Lamps high on the cab's back wall that light what stands behind it."""
    b, n = Bench(v), int(v.lamps or 2)
    w = .62
    for k, y in enumerate((-w, w) if n == 2 else (-w, -w * .45, w * .45, w)):
        lamp(b, f"back_{k + 1}", (.085, float(y), 0), v.shape, "work", .078, 22.0, 0.0, "black", .098, foot_mat="black")
        if v.near:
            b.add(rbox("WORK LAMP BRACKET", "black", (.100, .060, .006), (.045, float(y), -.101), .001, v.pick(1, 0, 0)), rbox("WORK LAMP BRACKET", "black", (.006, .060, .080), (.000, float(y), -.070), .001, v.pick(1, 0, 0)))
    b.out = [p.moved(np.diag([-1.0, -1.0, 1.0])) for p in b.out]        # the back wall looks back
    b.lamps = [K.replace(q, at=(-q.at[0], -q.at[1], q.at[2]), aim=(-q.aim[0], -q.aim[1], q.aim[2])) for q in b.lamps]
    return b.done()


# --------------------------------------------------------------------------------------------- at the rear
def rear_work(v):
    """Two work lamps at the frame's end, looking back and down."""
    b = Bench(v)
    for s, side in ((1, "L"), (-1, "R")):
        lamp(b, f"rear_work.{side}", (.02, s * .30, -.085), v.shape, "work", .068, 18.0, 180.0, "black", .0)
        if v.near:
            b.add(rbox("WORK LAMP BRACKET", "chassis", (.10, .050, .006), (.055, s * .30, -.020), .001, v.pick(1, 0, 0)), rbox("WORK LAMP BRACKET", "chassis", (.006, .050, .070), (.055, s * .30, -.052), .001, v.pick(1, 0, 0)))
    return b.done()


def rear_reverse(v):
    """Two more reversing lamps under the frame's end."""
    b = Bench(v)
    z = min(-.18, .95 - v.frame_z)
    for s, side in ((1, "L"), (-1, "R")):
        lamp(b, f"reverse_more.{side}", (.01, s * .56, z), v.shape, "reversing", .055, 4.0, 180.0, "black", .0)
        if v.near:
            b.add(rbox("REVERSING LAMP BRACKET", "chassis", (.006, .10, .12), (.075, s * .56, z + .04), .002, v.pick(1, 0, 0)), rbox("REVERSING LAMP BRACKET", "chassis", (.05, .12, .006), (.055, s * .52, z + .095), .001, v.pick(1, 0, 0)))
    return b.done()


BAR = (Number("lamps", "Lamps", 2, 6, 1, ""), Field("rise", "Height", (Option("low", "Low", 5), Option("middle", "Middle", 3), Option("high", "High", 1))), SHAPE, FINISH)
RISE = {"low": .10, "middle": .24, "high": .42}
FLAT = Field("shape", "Lamps' shape", (Option("led", "LED, flat", 5), Option("square", "Square", 3), Option("round", "Round", 2)))
HALF = lambda v: ((-min(v.half * .94, .97), min(v.half * .94, .97), -.10, .06),)                    # noqa: E731
MODULES = (
    Thing("light_bar", "Light bar", light_bar, version=2, weight=2, where="roof", mount="roof_front", asks=("half", "bend"), fields=BAR, high=lambda v: RISE[v.rise] + .25, area=HALF, mass=.015,
          show=lambda v: MAIN if (v.lamps or 4) > 2 else "", types=(*LONG, *OLD, *WORK), uses=("curtain", "cold", "container", "animals", "steel", "timber")),
    Thing("led_bar", "LED bar over the screen", led_bar, weight=2, where="roof", mount="roof_front", asks=("half", "bend"), fields=(Field("width", "Width", (Option("middle", "Middle", 4), Option("short", "Short", 2), Option("wide", "Wide", 2))),), high=lambda v: .13,
          area=lambda v: ((-.80, .80, -.09, .11),), types=(*LONG, "electric", "site"), uses=("curtain", "cold", "steel", "sand")),
    Thing("roof_markers", "Marker lamps along the roof", roof_markers, weight=2, where="roof", mount="roof_front", asks=("half", "bend"), fields=(Number("lamps", "Lamps", 2, 9, 1, ""), COLOUR, Field("shape", "Lamps' shape", (Option("low", "Flat", 3), Option("bullet", "Chrome torpedo", 1)))),
          high=lambda v: .08, area=lambda v: ((-v.half * .96, v.half * .96, .05, .12),), show=lambda v: AMBER if v.colour == "amber" else MANY if (v.lamps or 5) > 4 else "", types=(*LONG, *OLD), uses=("curtain", "cold", "animals", "heavy")),
    Thing("beacons", "Beacons", beacon, version=2, weight=2, where="roof", mount="roof_rear", asks=("half", "bend"), fields=(Field("shape", "Shape", (Option("low", "LED, low", 5), Option("tall", "Turning, tall", 4), Option("stem", "On a stem", 1))), Field("number", "How many", (Option("two", "Two", 5), Option("one", "One, on the left", 1)))),
          gives=("beacon",), high=lambda v: .33 if v.shape == "stem" else .17, area=lambda v: ((-min(.94, v.half), -min(.74, v.half - .2), -.10, .10), (min(.74, v.half - .2), min(.94, v.half), -.10, .10)), types=(*WORK, *TOWN, "long_square"), uses=(*BUILD, *DUTY, *SLOW)),
    Thing("amber_bar", "Long amber bar", amber_bar, weight=1, where="roof", mount="roof_rear", asks=("half", "bend"), fields=(Field("width", "Width", (Option("middle", "1.20 m", 3), Option("wide", "1.80 m", 2))),), gives=("beacon",), high=lambda v: .17,
          area=lambda v: ((-min(v.half, .92 if v.width == "wide" else .62), min(v.half, .92 if v.width == "wide" else .62), -.16, .16),), types=(*WORK, *TOWN, *LONG), uses=(*DUTY, *SLOW)),
    Thing("roof_work", "Work lamps on the roof, to the rear", roof_work, weight=1, where="roof", mount="roof_rear", asks=("half", "deep", "bend"), fields=(Number("lamps", "Lamps", 1, 4, 1, ""), FLAT), show=BEHIND, high=lambda v: .21,
          area=lambda v: ((-v.half * .92, v.half * .92, -v.deep, -v.deep + .10),), types=(*WORK, "town", "long_square"), uses=(*BUILD, *DUTY)),
    Thing("visor_lamps", "Lamps in the visor", visor_row, weight=1.5, where="front", mount="screen", asks=("half", "deep", "bend"), fields=(Number("lamps", "Lamps", 2, 7, 1, ""), Field("shape", "Lamps' shape", (Option("round", "Round", 4), Option("flat", "Flat", 2), Option("line", "One line", 2))), COLOUR),
          area=lambda v: ((-v.half * .84, v.half * .84, -v.deep, 0),), show=lambda v: AMBER if v.colour == "amber" else "", types=(*LONG, *OLD), uses=("curtain", "cold", "animals", "container")),
    Thing("grille_lamps", "Lamps before the grille", grille_lamps, weight=1.5, where="front", mount="grille", asks=("half", "deep", "bend"), fields=(K.how_many(2, 4), SHAPE), room=lambda v: .14, area=lambda v: ((-v.half * .62, v.half * .62, -.04, v.deep),),
          show=lambda v: MAIN if (v.lamps or 2) > 2 else "", types=(*LONG, *OLD, *WORK), uses=("curtain", "cold", "animals", "steel")),
    Thing("bumper_lamps", "Lamps before the bumper", bumper_lamps, weight=1.5, where="front", mount="bumper", asks=("half", "bend"), fields=(K.how_many(2, 4), SHAPE, Field("use", "Lamps", (Option("fog", "Fog lamps", 3), Option("far", "Far-reaching lamps", 2)))), room=lambda v: .13,
          area=lambda v: ((-.75, -.33, -.32, -.10), (.33, .75, -.32, -.10)), show=lambda v: MAIN if (v.lamps or 2) > 2 and v.use == "far" else "", types=(*LONG, *OLD, *WORK), uses=("curtain", "animals", "sand", "steel")),
    Thing("grille_flash", "Flashing lamps in the grille", grille_flash, weight=.8, where="front", mount="grille", asks=("half", "bend"), fields=(K.how_many(2, 4), Field("colour", "Colour", (Option("amber", "Amber", 9), Option("blue", "Blue", 0)))), room=lambda v: .02,
          area=lambda v: ((-v.half * .50, v.half * .50, -.16, .06),), show=lambda v: BLUE if v.colour == "blue" else FLASH, types=(*WORK, *TOWN, *LONG), uses=(*DUTY, *SLOW)),
    Thing("cab_row", "Marker lamps on the cab's corner", cab_row, weight=1, where="door", mount="door", asks=("deep",), fields=(Number("lamps", "Lamps", 2, 6, 1, ""),), area=lambda v: ((-.03, .03, -v.deep, v.deep),), types=LONG, uses=("curtain", "cold", "animals")),
    Thing("step_lamps", "Lamps at the steps", step_lamps, weight=2, where="door", mount="step", area=lambda v: ((-.20, .20, -.02, .02),), show="", types=(*LONG, "electric", "town"), uses=()),
    Thing("frame_row", "Marker lamps along the frame", frame_row, weight=2, where="along", asks=("axles_x", "tyre_r", "cab_back", "end", "skirt"), fields=(Field("density", "How many", (Option("few", "One every 1.5 m", 5), Option("many", "One every 0.75 m", 2))),), slots=("edge",), types=(*LONG, *OLD, *WORK), uses=("curtain", "cold", "container", "steel", "heavy")),
    Thing("arch_lamps", "Lights in the wheel arches", arch_lamps, weight=.5, where="along", asks=("axles_x", "tyre_r", "axle_z", "frame_z"), fields=(COLOUR,), slots=("arches",), show=STANDING, types=(*LONG, *OLD), uses=("cold", "curtain")),
    Thing("under_glow", "Light under the skirts", under_glow, weight=.5, where="along", asks=("axles_x", "tyre_r", "cab_back", "end", "frame_z"), fields=(Field("colour", "Colour", (Option("white", "White", 4), Option("amber", "Amber", 2), Option("blue", "Blue", 1), Option("green", "Green", 1))),), slots=("under",), show=STANDING, types=LONG, uses=("cold", "curtain")),
    Thing("side_work", "Work lamps on the sides", side_work, weight=1, where="along", asks=("cab_back", "end"), fields=(Field("number", "On each side", (Option("one", "One", 3), Option("two", "Two", 2))), FLAT), slots=("work",), types=(*WORK, "town", "long_square"), uses=(*BUILD, *DUTY, *SLOW)),
    Thing("back_work", "Work lamps behind the cab", back_work, weight=2, where="along", mount="back", fields=(K.how_many(2, 4), FLAT), area=lambda v: ((-.75, .75, -.12, .12),), show=BEHIND, types=(*LONG, *WORK, "town"), uses=(*BUILD, *DUTY, *SLOW, "container")),
    Thing("rear_work", "Work lamps at the rear", rear_work, weight=1.5, where="rear", fields=(FLAT,), slots=("work",), room=lambda v: .03, show=BEHIND, types=(*WORK, "town", "long_square"), uses=(*BUILD, *DUTY, *SLOW)),
    Thing("rear_reverse", "Two more reversing lamps", rear_reverse, weight=1.5, where="rear", asks=("frame_z",), fields=(FLAT,), slots=("reverse",), room=lambda v: .03, types=(), uses=()),
)
