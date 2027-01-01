"""Headlamps of the large van (task 0903c): halogen, plain LED, LED with a light strip from the grille round the corner. Its own are LED with a line over the lenses."""
from __future__ import annotations

import numpy as np

from ..kit import FRONT, bar, circle, cross, prism, rbox, rect, revolve, rounded, solid
from ..parts import bowl, dress, facing, lamp_over, round_lamp, tagged
from ..slots import Part
from ..van_kit import Cut, cutter, grown, through
from ._large import FITS, LV, front


def shell(d, holes, trim="bezel", inside="bezel"):
    """Cover, bowl and the plate in it; ``holes`` = outlines in the plate one looks through."""
    s = d.s
    c = d.left(s.wrap(LV.LAMP, LV.LAMP_SIDE))
    s.cut("HEAD LAMP COVER", c, "clear", gap=.005, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", c, .135, inside, inside, (-1, -.30, 0), .86, cut=False)
    if d.near:
        room, eyes = s.wrap(grown(LV.LAMP, -.004), grown(LV.LAMP_SIDE, -.004)), None
        for o in holes:
            q = cutter(np.asarray(o, float), FRONT, 0, 1.3)(0)
            eyes = q if eyes is None else eyes + q
        s.inset("HEAD LAMP TRIM", trim, Cut(lambda off=0.0: room.one(off) - eyes), .024, .040)


def spot(d, y, z, back):
    return d.at(y, z)[0] - [back, 0, 0]


def ribbon(d, nm, kind, yz, high, back, mat, fn="", tag="DAY LIGHT", look="front", frame="chrome", role=""):
    """A flat guide of light let into the plate."""
    s = d.s
    P, N = s.line(yz if d.near else yz[::max(1, len(yz) - 1)], look)
    b = high / 2 if d.near else max(high / 2, .010)
    if d.near and frame:
        d.out.append(bar("HEAD LAMP MASK", frame, P - N * back, [(-.010, -b - .003), (.0015, -b - .003), (.0015, b + .003), (-.010, b + .003)], N))
    g = tagged(bar(tag, mat, P - N * back, [(-.006, -b), (.004, -b), (.0055, -.5 * b), (.0055, .5 * b), (.004, b), (-.006, b)], N), nm, role or ("source" if d.near else "face"))
    d.out.append(g), d.lamps.append(lamp_over(nm, kind, [g], function=fn))


def corner(d, z=.985):
    """The amber reflector in the lamp's side."""
    if d.near:
        P, N = d.at(.560, z, "side")
        d.out.append(dress(d.s.S, "HEAD LAMP REFLEX", "reflex_amber", P - N * .016, N, (.075, .034, .008), .004))


def halogen(v):
    d = front(v, "headlamps", pair=True)
    low, high, turn = (.832, .957, .062), (.700, .943, .053), rounded([(.898, .885), (.946, .892), (.946, 1.056), (.898, 1.044)], .012, 3)
    shell(d, [circle(y, z, r + .003, 48 if d.close else 20) for y, z, r in (low, high)] + [turn], "grey", "grey")
    fine = 40 if d.close else 20 if d.near else 8
    for (y, z, r), nm, kind, back in ((low, "dipped.L", "dipped", .088), (high, "main.L", "main", .066)):
        c = spot(d, y, z, back)
        if not d.near:
            d.out += bowl("HEAD LAMP", nm, c, r, .8 * r, 1, True)
        else:                                                                                # a deep mirror, the bulb in it behind a small cap
            t = np.linspace(.12, 1, 14 if d.close else 6)
            d.out.append(tagged(revolve("HEAD LAMP REFLECTOR", "reflector", [(r * q, -.85 * r * (1 - q * q)) for q in t] + [(r + .006, .002)], fine, "x", 60), nm, "reflector").moved(t=c))
            d.out.append(tagged(revolve("HEAD LAMP SOURCE", "white_lamp", [(0, -.022), (.009, -.024), (.010, -.85 * r)], 12, "x", 50), nm, "source").moved(t=c))
            if kind == "dipped":
                d.out.append(revolve("HEAD LAMP MASK", "chrome", [(0, -.008), (.010, -.010), (.015, -.018), (.016, -.034)], 16, "x", 50).moved(t=c))
            d.out.append(revolve("HEAD LAMP MASK", "reflector", [(r + .001, -.010), (r + .003, .004), (r + .008, .005), (r + .010, -.010)], fine, "x", 50).moved(t=c))
        d.lamps.append(round_lamp(nm, kind, c, r))
    ribbon(d, "position.L", "front_position", [(.668, .860), (.700, .861), (.732, .863)], .014, .020, "white_lamp", tag="POSITION LAMP")
    ribbon(d, "turn_front.L", "indicator", [(.927, z) for z in np.linspace(.905, 1.035, 6)], .030, .022, "lens_amber", "left", "INDICATOR", role="face")
    return d.done()


def cubes(d, row, w=.026, h=.024):
    """Small square lenses, each in its own frame. ``row`` = (lamp, kind, y, z)"""
    for nm, kind, y, z in row:
        c = spot(d, y, z, .046)
        if not d.near:
            q = tagged(facing(revolve("HEAD LAMP REFLECTOR", "reflector", [(0, 0), (w, 0)], 4, "x", 60), 1).moved(t=c), nm, "face")
            d.out.append(q)
        else:
            M = cross(rect(y - w - .010, z - h - .010, y + w + .010, z + h + .010, .008, 3)) - cross(rect(y - w, z - h, y + w, z + h, .006, 3))
            d.out.append(solid("HEAD LAMP MASK", "gloss", prism(M, FRONT, c[0] - .030, c[0] + .010), 40))
            M = cross(rect(y - w - .001, z - h - .001, y + w + .001, z + h + .001, .006, 3)) - cross(rect(y - w + .003, z - h + .003, y + w - .003, z + h - .003, .005, 3))
            d.out.append(solid("HEAD LAMP MASK", "chrome", prism(M, FRONT, c[0] - .020, c[0] + .012), 40))
            d.out.append(tagged(rbox("HEAD LAMP LENS", "lens_glass", (.022, 2 * w - .006, 2 * h - .006), (0, 0, 0), .009, 3 if d.close else 1).moved(t=c - [.006, 0, 0]), nm, "lens"))
            d.out.append(tagged(rbox("HEAD LAMP SOURCE", "white_lamp", (.004, 1.5 * w, 1.4 * h), (0, 0, 0), .001, 1).moved(t=c - [.022, 0, 0]), nm, "source"))
        d.lamps.append(round_lamp(nm, kind, c, .9 * w))


def led(v):
    d = front(v, "headlamps", pair=True)
    row = [("dipped.L", "dipped", .855, .962), ("dipped_2.L", "dipped", .775, .955), ("main.L", "main", .695, .948)]
    shell(d, [rounded([(.655, .905), (.895, .918), (.895, 1.008), (.655, .992)], .012, 3)])
    cubes(d, row)
    ribbon(d, "position.L", "front_position", through([(.655, .872), (.76, .879), (.885, .889)], .03), .010, .016, "white_lamp", tag="DAY LIGHT")
    ribbon(d, "turn_front.L", "indicator", through([(.634, .843), (.74, .850), (.84, .858), (.895, .867)], .03), .016, .015, "lens_amber", "left", "INDICATOR", frame="")
    corner(d)
    return d.done()


def strip(v):
    d = front(v, "headlamps", pair=True)
    row = [("dipped.L", "dipped", .845, .985), ("main.L", "main", .765, .978), ("main_2.L", "main", .685, .970)]
    shell(d, [rounded([(.645, .930), (.885, .944), (.885, 1.034), (.645, 1.014)], .012, 3)])
    cubes(d, row)
    # one unbroken guide of light by day: down beside the grille, along the lower edge, round the corner and back along the side
    ribbon(d, "drl.L", "daytime", through([(.628, 1.022), (.622, .960), (.622, .892), (.640, .876), (.70, .877), (.80, .884), (.880, .894)], .02), .012, .010, "white_lamp")
    # beside it the finer line that stays on when the headlamps burn
    ribbon(d, "position_front.L", "front_position", through([(.639, 1.022), (.633, .962), (.633, .904), (.646, .888), (.70, .888), (.80, .895), (.880, .905)], .015), .008, .010, "white_lamp", tag="POSITION LAMP", frame="")
    x0 = float(d.at(.880, .894)[0][0]) - .006                                                # where the front's line ends, the side's goes on
    side = [(x, .8955 + (x0 - x) * .26) for x in np.linspace(x0, .450, 10)]
    ribbon(d, "position.L", "front_position", side, .013, .010, "white_lamp", tag="POSITION LAMP", look="side")
    ribbon(d, "turn_front.L", "indicator", through([(.640, .845), (.74, .852), (.84, .860), (.895, .869)], .03), .012, .012, "lens_amber", "left", "INDICATOR", frame="")
    return d.done()


KIT = dict(slot="headlamps", fits=FITS, forms=("large_van",))
MODULES = (
    Part("lamps_halogen", "Halogen", halogen, **KIT, weight=8),
    Part("lamps_led", "LED, plain", led, **KIT, weight=3),
    Part("lamps_strip", "LED with a light strip", strip, **KIT, weight=3),
)
