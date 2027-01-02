"""Food truck and market stall (task 0893b): a serving flap held up over a counter, a kitchen or a cooled display behind it, a hood with its chimney, gas bottles.
Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

import math

import numpy as np

from .. import interior_fittings as fittings
from ..truck_frame import Body, Field, Number, Option
from . import _places as S, _rooms as R
from ._closed import FLOOR, SUB, W, Closed, bearing, height
from ._inside import MORE

LAMPS = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
UP = 1.02                                # the counter above the floor


def high(v) -> float:
    return v.height or 2.40


def deep(v) -> float:
    return (v.counter or 35) / 100


def make(v):
    b = Closed(v, high(v))
    s = 1 if v.side == "left" else -1
    things, holes, _ = R.shell(b, v, rear=True, floor="alu")
    serving = [i for i in things.on("left" if s > 0 else "right") if i.sort == "flap" and S.share(v, i) > 0]
    if S.shows(v):
        kitchen(b, v, holes, s) if v.kind == "food" else display(b, v, things, holes, s)
        R.lamps(b, 2, .45)
    for i in serving:                                                        # the counter folds down outside under the open flap
        with b.only(s):
            z = S.BASE + i.up + .0345                                         # it lies on the opening's frame
            y = b.h - .012
            b.box("COUNTER", "stainless", (i.at + .06, i.end - .06), (y - .055, y + deep(v) + .02), (z - .034, z), .006, both=True)
            if b.near:
                for d in np.linspace(i.at + .20, i.end - .20, max(2, round(i.wide / .9))):
                    b.across("COUNTER ARM", "alu", [(d - .012, z - .035), (d + .012, z - .035), (d + .012, z - .24), (d - .012, z - .24)], y + .004, y + .022, both=True)
                    b.rod("COUNTER ARM", "alu", [(d, y + .012, z - .23), (d, y + deep(v) - .04, z - .040)], .009, 8, both=True)
                b.box("MENU BOARD", "black", (i.end + .10, i.end + .62), (y - .004, y + .014), (z + .02, z + .82), .006, both=True) if i.end + .75 < b.L - .1 and not [h for h in holes["left" if s > 0 else "right"] if h[0] < i.end + .7 and h[1] > i.end + .05] else None
                b.box("BULB WIRE", "black", (i.at + .02, i.end - .02), (y - .074, y - .062), (z + i.high - .076, z + i.high - .064), 0, both=True, seg=0)
                for d in (i.at + .02, i.end - .03):
                    b.box("BULB WIRE", "black", (d, d + .010), (y - .072, y - .006), (z + i.high - .078, z + i.high - .058), 0, both=True, seg=0)
                for k, d in enumerate(np.arange(i.at + .15, i.end - .10, .24 if b.v.close else .48)):               # a string of bulbs under the flap's upper edge
                    b.rod("BULB", "white_lamp", [(d, y - .068, z + i.high - .07), (d, y - .068, z + i.high - .135)], (.013, .029), b.v.pick(12, 6, 3), both=True)
                    b.rod("BULB", "white_lamp", [(d, y - .068, z + i.high - .135), (d, y - .068, z + i.high - .158)], (.029, .012), 12, both=True) if b.v.close else None
    hood = cooking(b, v, holes, s)[2] if v.kind == "food" else None
    if hood and b.near and v.chimney == "yes":                               # over the hood
        d, y = (hood[0] + hood[1]) / 2, -s * (b.h - R.IN - .30)
        b.rod("CHIMNEY", "stainless", [(d, y, b.top - .13 if S.shows(v) else b.top - .02), (d, y, b.top + .12)], .11, b.v.pick(24, 14, 6))
        b.box("CHIMNEY FLANGE", "stainless", (d - .16, d + .16), (y - .16, y + .16), (b.top - .004, b.top + .008), .003)
        b.rod("CHIMNEY", "stainless", [(d, y, b.top + .145), (d, y, b.top + .165)], .16, b.v.pick(24, 14, 6))
        for q in range(3):
            w = math.radians(120 * q)
            b.box("CHIMNEY", "stainless", (d + .10 * math.cos(w) - .008, d + .10 * math.cos(w) + .008), (y + .10 * math.sin(w) - .008, y + .10 * math.sin(w) + .008), (b.top + .10, b.top + .150), 0, seg=0)
    if serving and v.landing == "yes":
        with b.only(s):
            landing(b, serving, b.v.frame_z)
    if v.open != "closed":
        R.stairs(b, v, things)
        if v.legs == "yes":
            R.legs(b, (.25, b.L - .35))
    return R.finish(b, v, things)


def landing(b, serving, up):
    """What a customer stands on: a platform with two steps, so that the counter is at his hands; and a shelf at his side of the wall to order and put down at."""
    a, e = min(i.at for i in serving) - .05, max(i.end for i in serving) + .05
    low, y0, y1, h = -up, b.h + .07, b.h + 1.02, .42
    top = low + h
    if not b.near:
        b.box("LANDING", "grey", (a, e), (y0, y1), (top - .04, top), 0, both=True, seg=0)
        return
    b.box("LANDING", "alu", (a, e), (y0, y1), (top - .045, top), .004, both=True)
    b.box("LANDING FLOOR", "dark", (a + .025, e - .025), (y0 + .025, y1 - .025), (top - .001, top + .003), 0, both=True, seg=0)
    b.box("LANDING EDGE", "yellow_hose", (a + .002, e - .002), (y1 - .040, y1 + .002), (top - .004, top + .0045), 0, both=True, seg=0)
    for d in np.linspace(a + .06, e - .06, max(2, round((e - a) / 1.3) + 1)):
        for y in (y0 + .05, y1 - .05):
            b.box("LANDING LEG", "alu", (d - .025, d + .025), (y - .025, y + .025), (low + .012, top - .044), .003, both=True)
            b.box("LANDING LEG", "black", (d - .045, d + .045), (y - .045, y + .045), (low + .001, low + .014), .003, both=True)
    b.box("LANDING STEP", "alu", (a + .10, e - .10), (y1 + .004, y1 + .30), (low + h / 2 - .035, low + h / 2), .004, both=True)
    b.box("LANDING EDGE", "yellow_hose", (a + .102, e - .102), (y1 + .262, y1 + .302), (low + h / 2 - .004, low + h / 2 + .002), 0, both=True, seg=0)
    for d in np.linspace(a + .16, e - .16, max(2, round((e - a) / 1.3) + 1)):
        b.across("LANDING STEP", "alu", [(d - .015, low + .001), (d + .015, low + .001), (d + .015, low + h / 2 - .034), (d - .015, low + h / 2 - .034)], y1 + .02, y1 + .28, both=True)
    for d in (a + .03, e - .03):                                             # a rail at each end
        for y in (y0 + .06, y1 - .06):
            b.rod("LANDING RAIL", "alu", [(d, y, top - .02), (d, y, top + 1.0)], .019, b.v.pick(12, 6, 4), both=True)
        for z in (top + .5, top + 1.0):
            b.rod("LANDING RAIL", "alu", [(d, y0 + .06, z), (d, y1 - .06, z)], .019 if z > top + .6 else .015, b.v.pick(12, 6, 4), both=True)
    for i in serving:                                                        # the shelf to order at: 1.10 m above what he stands on
        z = top + 1.10
        if z > S.BASE + i.up - .30:
            continue
        p, q = i.at + .10, i.end - .10
        b.box("ORDER SHELF", "stainless", (p, q), (b.h - .013, b.h + .25), (z - .030, z), .006, both=True)
        for d in np.linspace(p + .20, q - .20, max(2, round((q - p) / .9))):
            b.across("ORDER SHELF ARM", "stainless", [(d - .015, z - .20), (d + .015, z - .20), (d + .015, z - .029), (d - .015, z - .029)], b.h - .013, b.h - .001, both=True)
            b.rod("ORDER SHELF ARM", "stainless", [(d, b.h - .006, z - .19), (d, b.h + .19, z - .032)], .009, 8, both=True)
        if b.v.close:                                                        # napkins, sauces, a card reader
            b.box("NAPKINS", "black", (p + .30, p + .43), (b.h + .06, b.h + .19), (z - .001, z + .13), .006, both=True)
            b.box("NAPKINS", "plate_white", (p + .315, p + .415), (b.h + .075, b.h + .175), (z + .12, z + .15), 0, both=True, seg=0)
            for k, m in enumerate(("red_hose", "yellow_hose")):
                b.rod("SAUCE BOTTLE", m, [(p + .54 + .09 * k, b.h + .12, z - .001), (p + .54 + .09 * k, b.h + .12, z + .15)], .032, 14, both=True)
                b.rod("SAUCE BOTTLE", m, [(p + .54 + .09 * k, b.h + .12, z + .148), (p + .54 + .09 * k, b.h + .12, z + .21)], (.026, .006), 12, both=True)


def cooking(b, v, holes, s) -> tuple:
    """Along the wall across from the flap: (where the worktop runs, the fridge, the hood) – each a pair of d or None; the gas bottles stand before it."""
    far = holes["left" if s < 0 else "right"]
    a, e = max(S.spans(.10, b.L - .16, far, FLOOR, FLOOR + 1.0), key=lambda q: q[1] - q[0], default=(0, 0))
    a += .74 if v.gas == "yes" else .04
    if e - a < 1.4:
        return None, None, None
    fridge = (e - .66, e) if e - a > 3.1 else None
    e1 = e - .68 if fridge else e
    return (a, e1), fridge, (a + .80, min(e1, a + .80 + 1.65))


def kitchen(b, v, holes, s):
    """Along the wall across from the flap: gas bottles in their bay, basin, cooker, grill, fridge; a hood over them; under the flap a worktop with warm pans."""
    z, y = FLOOR + .90, b.h - R.IN
    run, fridge, hood = cooking(b, v, holes, s)
    with b.only(-s):
        if run:
            a, e = run
            R.counter(b, a, e, FLOOR + .06, z, .66, "stainless", "stainless", sinks=(a + .36,), wide=.75)
            b.box("PLINTH", "dark", (a, e), (y - .56, y), (FLOOR - .001, FLOOR + .061), 0, both=True, seg=0) if b.near else None
        if run and b.near:
            b.box("SPLASH BACK", "stainless", (a, e), (y - .006, y + .002), (z - .002, z + .50), 0, both=True, seg=0)
            q = hood[0]
            for k in range(4):                                               # the cooker: plates, knobs, a pot and a pan on it
                d, w = q + .20 + .34 * (k % 2), y - .20 - .28 * (k // 2)
                b.rod("HOT PLATE", "black", [(d, w, z - .001), (d, w, z + .012)], .115, b.v.pick(24, 12, 5), both=True)
                if b.v.close:
                    b.rod("COOKER KNOB", "black", [(q + .10 + .15 * k, y - .640, z - .075), (q + .10 + .15 * k, y - .665, z - .075)], .018, 12, both=True)
            b.rod("POT", "stainless", [(q + .20, y - .20, z + .011), (q + .20, y - .20, z + .19)], .11, b.v.pick(24, 12, 5), both=True)
            b.rod("POT", "stainless", [(q + .20, y - .20, z + .189), (q + .20, y - .20, z + .200)], (.114, .050), b.v.pick(24, 12, 5), both=True)
            b.rod("PAN", "black", [(q + .54, y - .48, z + .011), (q + .54, y - .48, z + .050)], (.095, .125), b.v.pick(24, 12, 5), both=True)
            b.rod("PAN", "black", [(q + .54, y - .59, z + .040), (q + .54, y - .78, z + .075)], .011, 8, both=True)
            if b.v.close:
                for x in (q+.075, q+.325):
                    b.rod("POT EAR", "black", [(x, y-.24, z+.154),(x,y-.16,z+.154)], .019, 8, both=True)
                b.rod("LID KNOB", "black", [(q+.20,y-.20,z+.197),(q+.20,y-.20,z+.231)], .022, 10, both=True)
            g = q + .80
            if g + .62 < e:
                b.box("GRILL", "castiron", (g, g + .60), (y - .56, y - .06), (z - .001, z + .06), .010, both=True)
                b.box("GRILL", "stainless", (g, g + .60), (y - .06, y - .007), (z - .001, z + .20), .004, both=True)
                for w in np.arange(g + .04, g + .59, .055 if b.v.close else .11):
                    b.box("GRILL BAR", "black", (w - .009, w + .009), (y - .54, y - .08), (z + .058, z + .068), 0, both=True, seg=0)
                if b.v.close:
                    for k in range(5):
                        b.box("GRILLED", ("wood", "red_hose")[k % 2], (g + .06 + .10 * k, g + .13 + .10 * k), (y - .44 + .09 * (k % 3), y - .28 + .09 * (k % 3)), (z + .067, z + .088), .008, both=True)
            t, u = b.top - .12, z + .98                                      # the hood: folded sheet that narrows to its duct; four filters at a slant in it, a gutter under them
            b.run("HOOD", "stainless", [(y, u), (y - .70, u), (y - .70, u + .09), (y - .46, t), (y, t)], hood[0], hood[1], both=True)
            n = 4 if hood[1] - hood[0] > 1.3 else 2
            w = (hood[1] - hood[0] - .08) / n
            for k in range(n):
                p = hood[0] + .04 + w * k
                b.run("HOOD FILTER", "galv", [(y - .64, u - .012), (y - .06, u - .030), (y - .06, u + .002), (y - .64, u + .002)], p + .008, p + w - .008, both=True)
                for r in np.arange(p + .04, p + w - .03, .045) if b.v.close else ():
                    b.run("HOOD FILTER", "dark", [(y - .60, u - .0155), (y - .10, u - .0305), (y - .10, u - .025), (y - .60, u - .010)], r, r + .018, both=True)
            b.box("HOOD EDGE", "stainless", (hood[0] - .012, hood[1] + .012), (y - .712, y - .690), (u - .035, u + .012), .003, both=True)
            b.rod("HOOD LAMP", "white_lamp", [(hood[0] + .25, y - .665, u - .006), (hood[1] - .25, y - .665, u - .006)], .012, 8, both=True)
        if fridge and b.near:
            p, q = fridge
            b.box("FRIDGE", "stainless", (p, q), (y - .64, y - .004), (FLOOR + .08, min(b.top - .20, FLOOR + 1.95)), .006, both=True)
            b.box("FRIDGE", "black", (p + .02, q - .02), (y - .60, y - .02), (FLOOR, FLOOR + .081), 0, both=True, seg=0)
            b.box("FRIDGE DOOR", "stainless", (p + .004, q - .004), (y - .690, y - .641), (FLOOR + .085, min(b.top - .20, FLOOR + 1.95) - .10), .008, both=True)
            b.box("FRIDGE GRIP", "black", (p + .06, p + .085), (y - .730, y - .689), (z + .10, z + .55), .004, both=True)
            b.box("FRIDGE PANEL", "gloss", (p + .22, p + .44), (y - .643, y - .639), (min(b.top - .20, FLOOR + 1.95) - .075, min(b.top - .20, FLOOR + 1.95) - .030), 0, both=True, seg=0)
        if v.gas == "yes" and b.near and (run or not any(h[0] < .86 and h[2] < z for h in holes["left" if s < 0 else "right"])):                                        # two bottles in a bay of their own by the front wall, chained, with regulator and hose
            c = (run[0] - .74 if run else .10) + .02
            b.box("GAS TRAY", "galv", (c, c + .68), (y - .36, y - .002), (FLOOR, FLOOR + .030), .004, both=True)
            for k in range(2):
                d, w = c + .175 + .33 * k, y - .185
                if b.v.close:
                    fittings.cylinder(b, d, w, FLOOR)
                else:
                    b.rod("GAS BOTTLE", "red_hose", [(d, w, FLOOR + .029), (d, w, FLOOR + .52)], .15, b.v.pick(28, 14, 6), both=True)
                    b.rod("GAS BOTTLE", "red_hose", [(d, w, FLOOR + .519), (d, w, FLOOR + .60)], (.15, .05), b.v.pick(28, 14, 6), both=True)
                b.rod("GAS BOTTLE", "brass", [(d, w, FLOOR + .59), (d, w, FLOOR + .67)], .020, 10, both=True)
                b.rod("GAS REGULATOR", "grey", [(d, w - .02, FLOOR + .645), (d, w - .075, FLOOR + .645)], .030, 14, both=True)
                fittings.gas_feed(b, c, d, w, y, k, FLOOR)
            R.strap(b, c + .025, c + .655, FLOOR + .38, .335)
            b.box("GAS SCREEN", "stainless", (c + .688, c + .700), (y - .66, y - .002), (FLOOR, z), 0, both=True, seg=0) if run else None
        R.extinguisher(b, b.L - .34, FLOOR + .60) if not any(h[1] > b.L - .5 for h in holes["left" if s < 0 else "right"]) and not fridge and not (run and run[1] > b.L - .5) else None
    with b.only(s):
        near = holes["left" if s > 0 else "right"]
        t = FLOOR + UP - .052
        for a, e in S.spans(.14, b.L - .16, [h for h in near if h[2] < FLOOR + .4], FLOOR, z):
            if e - a > .8:
                R.counter(b, a, e, FLOOR + .06, t, .50, "stainless", "stainless", wide=.8)
                if b.near and e - a > 1.9:
                    m = (a + e) / 2
                    if e - a > 2.7:
                        pans(b, m - 1.23, t, y - .26)
                    pans(b, m + .03, t, y - .26)
                    b.box("CUTTING BOARD", "plate_white", (a + .06, a + .36), (y - .44, y - .20), (t - .001, t + .018), .003, both=True) if e - a > 3.3 else None


def pans(b, d, z, y):
    """Warm pans, 1.20 x 0.30 m, let into the worktop: four beside each other, filled, one under its lid."""
    b.box("WARM PANS", "stainless", (d, d + 1.20), (y - .16, y + .16), (z - .002, z + .035), .004, both=True)
    for k in range(4 if b.near else 0):
        p = d + .02 + .292 * k
        if k == 2:
            b.box("PAN LID", "stainless", (p, p + .284), (y - .145, y + .145), (z + .034, z + .055), .008, both=True)
            b.box("PAN LID", "black", (p + .10, p + .184), (y - .012, y + .012), (z + .053, z + .078), .006, both=True)
        else:
            b.box("PAN FOOD", ("wood", "yellow_hose", "", "mark_green")[k], (p + .012, p + .272), (y - .133, y + .133), (z + .034, z + .042), .006, both=True, seg=1)
            for q in range(9) if b.v.close else ():
                u, w = p + .05 + .09 * (q % 3) + .008 * (q % 2), y - .09 + .09 * (q // 3)
                b.box("PAN FOOD", ("wood", "yellow_hose", "", "mark_green")[k], (u - .028, u + .028), (w - .026, w + .026), (z + .038, z + .058 + .004 * (q % 3)), .008, both=True, seg=1)


def produce(b, k, d, y, z):
    """What lies in a tray, 0.24 x 0.38 m: round, long, loaves, bunches; every seventh is empty."""
    k = k % 7
    if k == 6:
        return
    mat = ("red_hose", "mark_green", "yellow_hose", "wood", "tape", "mark_green")[k]
    if not b.v.close:
        b.box("PRODUCE", mat, (d + .012, d + .228), (y - .18, y + .18), (z, z + .055), 0, both=True, seg=0)
        return
    if k in (0, 2, 4):                                                       # round ones, a second layer in the hollows
        for q in range(12):
            u, w = d + .045 + .075 * (q % 3), y - .135 + .09 * (q // 3)
            b.rod("PRODUCE", mat, [(u, w, z), (u, w, z + .030), (u, w, z + .060)], (.020, .036, .014), 8, both=True)
        for q in range(4):
            u, w = d + .082 + .075 * (q % 2), y - .045 + .09 * (q // 2)
            b.rod("PRODUCE", mat, [(u, w, z + .048), (u, w, z + .078), (u, w, z + .104)], (.020, .036, .012), 8, both=True)
    elif k == 1:                                                             # long ones
        for q in range(9):
            u, h = d + .030 + .044 * (q % 5) + .022 * (q // 5), z + .020 + .036 * (q // 5)
            b.rod("PRODUCE", mat, [(u, y - .16, h), (u, y - .10, h), (u + .006, y + .10, h), (u + .004, y + .16, h + .004)], (.010, .021, .021, .009), 7, both=True)
    elif k == 3:                                                             # loaves
        for q in range(4):
            b.box("PRODUCE", mat, (d + .015, d + .225), (y - .172 + .088 * q, y - .094 + .088 * q), (z, z + .075), .028, both=True, seg=2)
    else:                                                                    # heads
        for q in range(6):
            u, w = d + .066 + .108 * (q % 2), y - .115 + .115 * (q // 2)
            b.rod("PRODUCE", mat, [(u, w, z), (u, w, z + .040), (u, w, z + .085)], (.025, .055, .024), 9, both=True)


def display(b, v, things, holes, s):
    """A cooled glass counter with goods under the flap, shelves behind the seller."""
    y = b.h - R.IN
    with b.only(s):
        for i in things.on("left" if s > 0 else "right"):
            if i.sort != "flap":
                continue
            a, e, z = i.at + .04, i.end - .04, S.BASE + i.up - .02
            b.box("DISPLAY", "plate_white", (a, e), (y - .90, y - .02), (FLOOR + .06, z - .035), .004, both=True)
            if not b.near:
                continue
            b.across("DISPLAY SIDE", "plate_white", [(a, z), (a + .02, z), (a + .02, z + .30), (a, z + .30)], y - .88, y - .36, both=True)
            b.across("DISPLAY SIDE", "plate_white", [(e - .02, z), (e, z), (e, z + .30), (e - .02, z + .30)], y - .88, y - .36, both=True)
            b.box("DISPLAY FLOOR", "stainless", (a, e), (y - .90, y - .34), (z - .036, z + .006), .002, both=True)
            b.run("DISPLAY GLASS", "clear", [(y - .350, z), (y - .344, z), (y - .394, z + .32), (y - .60, z + .345), (y - .60, z + .338), (y - .399, z + .314)], a, e, both=True)
            for k, d in enumerate(np.arange(a + .10, e - .28, .30)):         # trays with goods
                b.box("TRAY", "plate_white", (d, d + .26), (y - .84, y - .42), (z + .005, z + .012), 0, both=True, seg=0)
                for p, q in ((d, d + .010), (d + .25, d + .26)):
                    b.box("TRAY", "plate_white", (p, q), (y - .84, y - .42), (z + .010, z + .055), 0, both=True, seg=0)
                for p, q in ((y - .84, y - .83), (y - .43, y - .42)):
                    b.box("TRAY", "plate_white", (d + .009, d + .251), (p, q), (z + .010, z + .055), 0, both=True, seg=0)
                produce(b, k, d + .01, y - .63, z + .012)
                b.box("PRICE CARD", "black" if k % 3 else "yellow_hose", (d + .08, d + .18), (y - .417, y - .413), (z + .030, z + .095), 0, both=True, seg=0)
    with b.only(-s):
        far = holes["left" if s < 0 else "right"]
        for z in (FLOOR + .55, FLOOR + 1.00, FLOOR + 1.45) if b.near else ():
            for a, e in S.spans(.20, b.L - .20, far, z, z + .3):
                b.box("SHELF", "wood", (a, e), (y - .34, y + .001), (z, z + .024), .004, both=True)
                for k, d in enumerate(np.arange(a + .06, e - .36, .42)):
                    j = (k * 2 + int(z * 9)) % 5
                    if j == 4:
                        continue
                    if j == 1:                                               # jars
                        for q in range(3 if b.v.close else 1):
                            b.rod("JAR", ("yellow_hose", "red_hose", "mark_green")[(k + q) % 3], [(d + .06 + .11 * q, y - .16, z + .023), (d + .06 + .11 * q, y - .16, z + .16)], .045, b.v.pick(16, 8, 4), both=True)
                            b.rod("JAR", "alu", [(d + .06 + .11 * q, y - .16, z + .159), (d + .06 + .11 * q, y - .16, z + .178)], .040, b.v.pick(16, 8, 4), both=True)
                        continue
                    crate = j in (0, 3)
                    b.box("CRATE" if crate else "CARTONS", ("wood", "", "carton", "case_green")[j], (d, d + .34), (y - .31, y - .04), (z + .023, z + (.13 if crate else .21 + .04 * (k % 2))), .004, both=True)
                    for q in range(6) if crate and b.v.close else ():
                        b.rod("PRODUCE", ("red_hose", "yellow_hose", "mark_green")[k % 3], [(d + .065 + .105 * (q % 3), y - .24 + .13 * (q // 2 % 2), z + .125), (d + .065 + .105 * (q % 3), y - .24 + .13 * (q // 2 % 2), z + .15), (d + .065 + .105 * (q % 3), y - .24 + .13 * (q // 2 % 2), z + .178)], (.050, .046, .016), 8, both=True)


def walls(v, lay):
    return S.walls(v, lay, high(v), W)


def stands(v):
    s, L = v.side, v.bed
    room = SUB + high(v) - .22 - S.BASE
    n = 2 if v.flaps == "two" else 1
    wide = round(min(4.4, (L - 1.0 - .30 * (n - 1)) / n), 2) if v.kind == "market" or n > 1 else round(min(3.0, L - 1.3), 2)
    a = round((L - n * wide - .30 * (n - 1)) / 2, 2)
    out = [["flap", {"wall": s, "at": round(a + k * (wide + .30), 2), "up": UP - .03, "wide": wide, "high": round(min(1.15, room - UP - .02), 2), "hinge": "top"}] for k in range(n)]
    out.append(["door", {"wall": "rear", "at": .84, "wide": .80, "high": round(min(1.95, room), 2)}])
    return out


FIELDS = (Field("kind", "Sells", (Option("food", "Hot food: a kitchen inside", 2), Option("market", "Market goods: a glass counter", 2))), Field("side", "Serving flap", (Option("right", "On the right", 3), Option("left", "On the left", 1))),
          Field("flaps", "Flaps", (Option("one", "One", 3), Option("two", "Two", 1))), Field("open", "Stands", (Option("closed", "Closed", 12), Option("side", "Flap up", 0), Option("all", "Open for customers", 0))),
          height(2.2, 2.8), S.PLACES,
          Number("counter", "Counter outside, depth", 20, 60, 5, "cm", True, MORE), Field("chimney", "Chimney", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE),
          Field("gas", "Gas bottles", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Field("landing", "Platform for the customers", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE), Field("legs", "Legs on the road", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE))
def beside(own):
    """The levelling legs and their hoses hang below the open stall on both sides."""
    if own["open"] == "closed" or own["legs"] != "yes":
        return ()
    return ((.15, .35), (own["length"] - .45, own["length"] - .25))


MODULE = Body("food_truck", "Food truck, market stall", make, version=1, weight=0, fields=FIELDS, length=(3.8, 8.4, .05, 4.8), high=lambda v: SUB + high(v) + max(S.tops(v), .18 if v.kind == "food" and v.chimney == "yes" else 0), width=lambda v: W,
              floor_at=FLOOR, bearing=bearing, beside=beside, gives=("closed",), mass=lambda v: 1.2 + .30 * v.bed, asks=("bed", "frame_z"), usual=LAMPS, standing=lambda v: v.open != "closed", reach=lambda v: .85 if v.open == "all" else 0.0, walls=walls, stands=stands, fitted=True, says=lambda v: {"counter": 35})
