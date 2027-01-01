"""Gas in bulk (0894e): a round pressure tank for propane with domed ends and a cabinet at its tail – or the double-skinned tank for liquid nitrogen with its frosted pipes. Sizes:
``tasks/0894/REF-special.md``. Places: ``(d, y, z)``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._open import GUARDED
from ._special import SUB
from ._vessel import section, within, zones
from ._works import math, np, rect, rounded

WC = 1.16                                                                                 # half the cabinet's width


def shape(v):
    cold = v.style == "cold"
    g = SimpleNamespace(L=v.length, cold=cold, R=1.10 if cold else 1.0, a=.10)
    g.c = g.L - (.92 if cold else .80)                                                    # the cabinet's front
    g.e = g.c + .16                                                                       # the tank's rear end reaches into it
    g.zm = SUB + .20 + g.R
    g.top = g.zm + g.R
    g.zc = 1.86 if cold else 1.42                                                         # the cabinet's roof
    g.lo = -.16
    g.fill = v.pose == "work"
    g.open = v.doors == "open" or g.fill
    return g


def tank(b, v, g):
    R, h = g.R, g.R * (.42 if g.cold else .50)
    k = b.v.pick(11, 5, 3)
    t = np.linspace(0, math.pi / 2, k)
    # a dished end: a flat middle, a tight knuckle (cold), or half an egg (propane)
    p = 2.6 if g.cold else 2.0
    rr, xx = np.sin(t) ** (2 / p) * R, np.cos(t) ** (2 / p) * h
    prof = [*((r, g.a + h - x) for r, x in zip(rr, xx)), *((r, g.e - h + x) for r, x in zip(rr[::-1], xx[::-1]))]
    b.lathe("TANK", "body", [(float(r), float(x)) for r, x in prof], (0, 0, g.zm), (-1, 0, 0), 72, angle=35)
    seams = [g.a + h, g.e - h, *np.linspace(g.a + h, g.e - h, max(2, round((g.e - g.a - 2 * h) / 1.8)) + 1)[1:-1]]
    if b.near:
        for d in seams:
            b.lathe("TANK SEAM", "body", [(R - .003, -.008), (R + .0035, -.003), (R + .0035, .003), (R - .003, .008)], (float(d), 0, g.zm), "x", 72)
    o = section("round", 2 * R, g.zm - R, 2 * R, b.v.pick(64, 32, 16), 2.0)
    for d in (g.a + h + .22, g.e - h - .25):
        b.saddle(float(d), o, "chassis", .17, .36)
        if b.near:                                                                          # a doubling plate under each saddle, straps over the tank
            b.lathe("SADDLE STRAP", "body", [(R - .001, -.045), (R + .007, -.045), (R + .007, .045), (R - .001, .045)], (float(d), 0, g.zm), "x", 72)
    if g.cold:                                                                              # stiffening rings of the outer skin
        for d in np.linspace(g.a + h + .55, g.e - h - .55, max(2, round((g.e - g.a - 2 * h - 1.1) / .8)) + 1) if b.near else ():
            b.lathe("TANK RING", "body", [(R - .001, -.035), (R + .030, -.026), (R + .030, .026), (R - .001, .035)], (float(d), 0, g.zm), "x", 72, angle=30)
    else:                                                                                    # manhole on the front end, its cover with bolts
        z = g.zm - .05
        b.lathe("MANHOLE", "body", [(.24, -.05), (.24, .06), (.30, .06), (.30, .095), (0, .095)], (g.a + .02, 0, z), (1, 0, 0), 28)
        b.bolts([(g.a - .076, .27 * math.cos(q), z + .27 * math.sin(q)) for q in np.arange(16) * math.pi / 8], "x", .013) if b.close else None


def upstairs(b, v, g):
    """On top: the safety valves with their caps in a low guard; the rail on both sides of the crown."""
    d, z = .5 * (g.a + g.e), g.top
    for q, y in ((-.14, 0), (.14, 0)):
        b.lathe("SAFETY VALVE", "steel", [(0, -.03), (.055, -.03), (.055, .06), (.035, .08), (.035, .15), (0, .15)], (d + q, y, z), "z", 16)
        b.lathe("VALVE CAP", "yellow_hose", [(0, .15), (.05, .15), (.045, .175), (0, .18)], (d + q, y, z), "z", 14)
    if b.near:
        G = [(d - .34, -.17), (d + .34, -.17), (d + .34, .17), (d - .34, .17)]
        b.sheet("VALVE GUARD", "galv", rounded(G, .06, 4), "top", z + .035, z + .115, holes=[rounded([(d - .334, -.164), (d + .334, -.164), (d + .334, .164), (d - .334, .164)], .055, 4)])
        for a in (d - .33, d + .33):
            b.box("GUARD FOOT", "galv", (a - .02, a + .02), (-.17, .17), (z - .02, z + .04), .002)
        for q in (g.a + g.R * .6, g.e - g.R * .6):
            b.sheet("LIFT EYE", "body", rounded([(q - .09, z - .02), (q + .09, z - .02), (q + .04, z + .09), (q - .04, z + .09)], .03, 3), "side", -.012, .012, holes=[[(q + .022 * math.cos(t), z + .045 + .022 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]]])


def signs(b, v, g):
    what = "nitrogen" if g.cold else "propane"
    if v.signs == "none":
        return
    d = .5 * (g.a + g.c)
    for s in (1, -1):
        y = s * 1.205
        look = "y" if s > 0 else "-y"
        b.box("SIGN FRAME", "galv", (d - .62, d + .62), tuple(sorted((s * 1.180, s * 1.190))), (-.02, .36), .004)
        b.number_plate((d + .36, y, .17), look, what)
        b.diamond((d - .34, y, .17), look, "flame", .27) if not g.cold else b.box("SIGN GREEN", "leaf_green", (d - .50, d - .22), tuple(sorted((s * 1.190, s * 1.196))), (.03, .31), .004)
        for q in (-.45, .45):
            b.beam("SIGN ARM", "chassis", (d + q, s * .46, .05), (d + q, s * 1.18, .05), .045, .045, .004)


def cabinet(b, v, g):
    """The works at the tail: a box with a roof and two doors that swing right round; a mudded sill below."""
    c, L, z0, z1 = g.c, g.L - .03, g.lo, g.zc
    mat = "body" if not g.cold else ("alu" if v.finish == "bare" else "body")
    t = .022
    for s in (1, -1):
        b.box("CABINET SIDE", mat, (c, L - .03), tuple(sorted((s * (WC - t), s * WC))), (z0, z1), .008)
    k = b.v.pick(11, 5, 3)
    y = np.linspace(-WC, WC, k)
    G = np.array([[(-d, q, z1 + .10 * (1 - (abs(q) / WC) ** 2.4)) for q in y] for d in (c - .03, L + .012)])
    b.bent_plate("CABINET ROOF", G, .012, mat, away=(-(c + L) / 2, 0, 0), angle=50)
    arch = [(q, z1 + .096 * (1 - (abs(q) / WC) ** 2.4)) for q in y]
    b.sheet("CABINET FRONT", mat, [(-WC, z0), (WC, z0), *arch[::-1]], "front", c, c + .008)
    b.box("CABINET FLOOR", "alu", (c, L - .03), (-WC + t, WC - t), (z0, z0 + .012), 0)
    b.box("FLOOR TUNNEL", "alu", (c, L - .05), (-.56, .56), (z0, .020), .008)                 # over the truck's own frame
    for y in (-.30, .0, .30) if b.close else ():
        b.box("FLOOR RIB", "alu", (c + .05, L - .10), (y - .012, y + .012), (.019, .026), .002)
    for s in (1, -1):
        b.box("CABINET CORNER", mat, (L - .052, L + .002), tuple(sorted((s * (WC - .062), s * (WC + .001)))), (z1 - .062, z1 + .014), .006)
    b.box("CABINET SILL", mat, (L - .05, L + .001), (-WC - .001, WC + .001), (z0 - .02, z0 + .07), .010, 2)
    b.sheet("CABINET HEAD", mat, [(-WC, z1 - .05), (WC, z1 - .05), *arch[::-1]], "front", L - .05, L)
    for s in (1, -1):
        b.box("CABINET POST", mat, (L - .05, L), tuple(sorted((s * (WC - .06), s * WC))), (z0 + .069, z1), .008)
        b.beam("CABINET ARM", "chassis", (c - .3, s * .43, -.07), (L - .06, s * .43, -.07), .08, .11, .005)
        a = 172.0 if g.open else 0.0
        with b.move("works_door" + (".L" if s > 0 else ".R"), (L + .012, s * WC, 0), "z", s * 175.0, s * a):
            y0, y1 = sorted((s * .004, s * (WC - .004)))
            b.sheet("WORKS DOOR", mat, rounded(rect(y0, z0 + .06, y1, z1 - .035, 0), .03, 3), "front", L + .002, L + .024, .003)
            if b.near:
                b.frame_loop("DOOR RIB", mat, [(y0 + .07, z0 + .13), (y1 - .07, z0 + .13), (y1 - .07, z1 - .10), (y0 + .07, z1 - .10)], "front", L + .022, L + .029, .03)
                for z in (z0 + .22, .5 * (z0 + z1), z1 - .18):
                    b.pipe("DOOR HINGE", "steel", [(L + .018, s * (WC + .002), z - .05), (L + .018, s * (WC + .002), z + .05)], .011, 8)
                b.pipe("DOOR ROD", "steel", [(L + .036, s * .07, z0 + .09), (L + .036, s * .07, z1 - .06)], .010, 8) if s > 0 else None
                b.box("DOOR HANDLE", "black", (L + .026, L + .056), tuple(sorted((s * .055, s * .20))), (.5 * (z0 + z1) - .02, .5 * (z0 + z1) + .015), .008) if s > 0 else None
            if not g.open and v.signs != "none":
                if s > 0:
                    b.number_plate((L + .031, .62, z1 - .42), "x", "nitrogen" if g.cold else "propane")
                else:
                    b.diamond((L + .031, -.60, z1 - .42), "x", "gas" if g.cold else "flame", .28)
            b.tape_rear(L + .0265, .10, WC - .08, z0 + .10, .05) if not g.open and s > 0 else None
    b.end_lamps(L + .002, WC - .02, z0 - .10)
    if b.near and (g.open or b.close):
        cold_works(b, v, g, c, L, z0, z1) if g.cold else works(b, v, g, c, L, z0, z1)


def works(b, v, g, c, L, z0, z1):
    """Propane: the reel on the right, meter and counter with its printer, liquid and gas lines from the tank's end, the pump."""
    m = .5 * (c + L)
    at = (m + .06, -.60, z0 + .78)
    b.hose_drum(at, .40, .62, .036, .90, "y", "rubber", "galv", "hose_reel")
    for s in (.42, -.42):
        b.beam("REEL FRAME", "body", (m + .06, at[1] + s, z0 + .02), (m + .06, at[1] + s, at[2]), .06, .06, .005)
    b.pump((m - .02, .24, z0 + .24), (1, 0, 0), .13, "mark_blue")
    b.pipe_run("LIQUID LINE", "yellow_hose", [(c + .01, .24, .56), (m - .04, .24, .56), (m - .04, .24, z0 + .36)], .038, .10, (.9,), 14)
    for y, z, r in ((.24, .56, .038), (.55, .92, .024)):                                        # flanges where the lines come through the wall
        b.lathe("WALL FLANGE", "steel", [(r, 0), (r + .045, 0), (r + .045, .016), (r, .016)], (c + .010, y, z), (-1, 0, 0), 20)
        b.bolts([(c + .026, y + (r + .028) * math.cos(t), z + (r + .028) * math.sin(t)) for t in np.arange(6) * math.pi / 3], "x", .008)
    b.pipe_run("LIQUID LINE", "yellow_hose", [(m - .04, .24, z0 + .10), (m + .05, .42, z0 + .09), (m + .10, .62, z0 + .10), (m + .10, .62, z0 + .52)], .034, .06, (.9,), 14)
    b.meter((m + .10, .62, z0 + .66), (0, 0, 1), .12, "alu")
    b.pipe_run("LIQUID LINE", "yellow_hose", [(m + .10, .62, z0 + .78), (m + .10, .62, z0 + .98), (m + .10, .10, z0 + .98), (m + .10, -.16, z0 + .80)], .030, .07, (.1,), 14)
    b.pipe_run("GAS LINE", "red_hose", [(c - .1, .55, .92), (c + .16, .55, .92), (c + .16, .95, .92), (c + .16, .95, z0 + .30), (L - .10, .95, z0 + .30)], .024, .06, (.95,), 12)
    b.box("COUNTER STAND", "stainless", (m - .06, m + .10), (.30, .94), (z0 + 1.08, z0 + 1.42), .012)
    b.counter((m + .235, .74, z0 + 1.25), "x", .28, .20)
    b.screen((m + .105, .45, z0 + 1.25), "x", .24, .22, "black")
    for y, z in ((.95, z0 + .30),):
        b.camlock((L - .09, y, z), (-1, 0, 0), .034, "brass", "brass")
    for at_, way in((((m - .04, .24, .42), "z"), ((m + .10, .40, z0 + .98), "y"), ((c + .16, .75, .92), "y"))):
        b.valve(at_, way, .034, "brass", "red_hose")
    for k, y in enumerate((.10, .26)):
        b.dial((c + .30, y, z0 + 1.36), (-1, 0, 0), .055, .3 + .4 * k)
    if b.close:
        b.pipe("CABINET LAMP", "lens_white", [(m, -.5, z1 - .07), (m, .5, z1 - .07)], .016, 8)
        b.box("STOP BUTTON", "yellow_hose", (L - .09, L - .052), (WC - .15, WC - .07), (z0 + .74, z0 + .82), .006)
        b.lathe("STOP BUTTON", "red_hose", [(0, 0), (.026, 0), (.030, .012), (.022, .024), (0, .026)], (L - .052, WC - .11, z0 + .78), (-1, 0, 0), 16)
        b.lathe("EARTH REEL", "yellow_hose", [(0, -.05), (.13, -.05), (.13, -.035), (.07, -.03), (.07, .03), (.13, .035), (.13, .05), (0, .05)], (m + .15, .08, z0 + .20), (1, 0, 0), 20)
    if v.pose == "work":                                                                      # the hose is led out over the sill and to the left
        zr = -v.frame_z + .022
        b.pipe("DELIVERY HOSE", "rubber", [(at[0], at[1] + .10, at[2] - .36), (at[0] + .12, at[1] + .12, at[2] - .42), (g.L + .12, -.46, z0 + .12), (g.L + .26, -.42, -.55), (g.L + .55, -.30, zr), (g.L + 1.2, .25, zr), (g.L + 1.7, 1.2, zr), (g.L + 1.8, 2.4, zr), (g.L + 1.5, 3.4, zr)], .020, 10, bend=.30)
        b.gun((g.L + 1.45, 3.55, zr + .02), (.3, 1, 0), "brass") if b.close else None


def cold_works(b, v, g, c, L, z0, z1):
    """Nitrogen: bare steel pipes with long-necked valves, frost where the liquid runs, the pump, a wide couple for the hose."""
    m = .5 * (c + L)
    b.sheet("WORKS WALL", "stainless", rounded(rect(-1.0, z0 + .10, 1.0, z1 - .10, 0), .04, 3), "front", c + .17, c + .174)
    frost = "frost" if g.fill else "stainless"
    runs = [([(c + .1, -.62, 1.30), (m, -.62, 1.30), (m, -.62, .30), (m, .10, .30), (m + .06, .10, z0 + .30)], .040, frost), ([(c + .1, .30, 1.44), (m + .04, .30, 1.44), (m + .04, .80, 1.44), (m + .04, .80, .42), (L - .12, .80, .42)], .034, "stainless"),
            ([(m + .06, .12, z0 + .30), (m + .06, .48, z0 + .30), (m + .06, .48, .62), (L - .10, .48, .62)], .040, frost), ([(c + .1, -.20, 1.05), (m + .02, -.20, 1.05), (m + .02, .56, 1.05), (c + .1, .56, 1.05)], .022, "stainless")]
    for y, z, r in ((-.62, 1.30, .040), (.30, 1.44, .040), (-.20, 1.05, .022), (.56, 1.05, .022)):           # flanges where they come through the wall
        b.lathe("WALL FLANGE", "stainless", [(r, 0), (r + .05, 0), (r + .05, .016), (r, .016)], (c + .174, y, z), (-1, 0, 0), 22)
        b.bolts([(c + .190, y + (r + .032) * math.cos(t), z + (r + .032) * math.sin(t)) for t in np.arange(6) * math.pi / 3], "x", .008)
    for pts, r, mat in runs:
        b.pipe_run("COLD PIPE", mat, pts, r + (.012 if mat == "frost" else 0), .07, (.08, .92), 16)
    for y, z in ((-.62, .92), (.10, .30), (.80, 1.10), (.48, .46), (.24, 1.05)):                 # long necks keep the hand wheel warm
        d = m + .04
        b.pipe("VALVE NECK", "stainless", [(d, y, z), (d + .22, y, z + .05)], .020, 10)
        b.lathe("HAND WHEEL", "red_hose" if y < .5 else "mark_blue", [(.055, -.007), (.066, 0), (.055, .007), (.046, 0)], (d + .225, y, z + .052), (-1, 0, .2), 20)
        b.beam("WHEEL SPOKE", "steel", (d + .225, y - .055, z + .052), (d + .225, y + .055, z + .052), .010, .010, 0) if b.close else None
        b.lathe("VALVE BODY", "brass" if y > .5 else "stainless", [(0, -.06), (.055, -.05), (.062, 0), (.055, .05), (0, .06)], (d, y, z), "z", 14)
    b.pump((m + .04, .10, z0 + .24), (1, 0, 0), .15, frost if g.fill else "stainless")
    b.lathe("PUMP MOTOR", "mark_blue", [(0, 0), (.13, 0), (.13, .30), (.09, .34), (0, .34)], (m - .10, -.10, z0 + .24), (0, -1, 0), 22)
    for k, y in enumerate((-.86, -.64, -.42)):
        b.lathe("GAUGE CASE", "stainless", [(0, 0), (.085, 0), (.085, .05), (0, .05)], (c + .18, y, 1.52), (-1, 0, 0), 22)
        b.dial((c + .235, y, 1.52), (-1, 0, 0), .078, (.35, .6, .2)[k])
    b.screen((c + .30, .74, 1.64), "x", .30, .20, "black")
    for y, z, r in ((.80, .42, .045), (.48, .62, .052)):
        b.camlock((L - .10, y, z), (-1, 0, 0), r, None if g.fill and y < .5 else "brass", "brass", False)
    if g.fill:                                                                               # a braided hose, white with frost near the truck
        zr = -v.frame_z + .05
        P = [(L - .06, .48, .62), (L + .20, .48, .56), (L + .45, .50, -.20), (L + .75, .60, zr), (L + 1.4, .95, zr), (L + 1.9, 1.8, zr), (L + 2.0, 2.9, zr)]
        b.ribbed("COLD HOSE", P[:5], .046, "frost", .05, 12)
        b.ribbed("COLD HOSE", P[4:], .040, "stainless", .05, 12)
    else:
        q = np.linspace(-.6, 2 * math.pi * 2 + .9, 60 if b.close else 24)                       # the braided hose hangs coiled on the right wall, both couplings on
        o = (m, z0 + .62)
        P = [(o[0] + .27 * math.cos(t), -(WC - .075) + .062 * t / (2 * math.pi), o[1] + .27 * math.sin(t)) for t in q]
        b.pipe("COLD HOSE", "stainless", P, .030, 10)
        for e in (P[0], P[-1]):
            b.camlock(e, (0, 1, 0), .034, "brass", "brass", False)
        b.pipe("HOSE HOOK", "steel", [(o[0], -(WC - .02), o[1] + .235), (o[0], -(WC - .24), o[1] + .235), (o[0], -(WC - .25), o[1] + .30)], .014, 8, bend=.03)


def aside(b, v, g):
    """Along the frame: a sill with tape, locker, extinguishers."""
    d0, d1, up = .15, g.c - .05, max(0.0, v.clear_from + .05)                                # (it hangs 5 cm below the frame's edge where the tyres leave room)
    b.beam("SIDE SILL", "body", (d0, 1.16, -.01 + up), (d1, 1.16, -.01 + up), .05, .08, .010, both=True)
    for d in np.linspace(d0 + .3, d1 - .3, 4) if b.near else ():
        b.beam("SILL ARM", "chassis", (d, .46, -.01 + up), (d, 1.14, -.01 + up), .05, .06, .004, both=True)
    b.tape(d0 + .03, d1 - .03, 1.187, -.01 + up, .05)
    b.side_markers(1.19, -.05 + up, .4, d1 - .3)
    if b.near:
        b.extinguisher(.30, .98, .04)


@within
def make(b, v):
    g = shape(v)
    b.keep = ("TANK", "TANK RING", "WORKS DOOR", "CABINET SIDE", "CABINET ROOF", "DELIVERY HOSE", "COLD HOSE") if b.near else ()
    b.subframe(.05, g.c - .02)                                                          # the cabinet has a closed floor of its own over the frame's end
    tank(b, v, g)
    upstairs(b, v, g)
    cabinet(b, v, g)
    signs(b, v, g)
    aside(b, v, g)
    if v.livery != "plain":
        R = g.R + .003
        a, e = g.a + g.R * .52, g.e - g.R * .52
        if v.livery == "band":                                                                # a stripe along both flanks
            for s in (1, -1):
                t = np.linspace(-.17, .17, b.v.pick(9, 4, 2)) + .12
                G = np.array([[(-d, s * R * math.cos(q), g.zm + R * math.sin(q)) for q in t] for d in (a, min(e, g.c - .02))])
                b.bent_plate("SECOND BAND", G, .002, "body", away=(-(a + e) / 2, 0, g.zm), angle=50)
        else:
            b.lathe("SECOND RING", "body", [(R - .002, 0), (R + .001, 0), (R + .001, .62), (R - .002, .62)], (a + .35, 0, g.zm), "x", 72)
    b.beacon(g.c + .3, WC - .35, g.zc + .07, "body_beacon", both=True)
    if v.used != "new":
        road(b, v, g)
    b.boxes = [((g.e - g.a, 1.5 * g.R, 1.9 * g.R), (-(g.a + g.e) / 2, 0, g.zm))]
    b.logo = [(s, -(g.a + g.c) / 2, g.zm + .1, .5 * g.c, .35, g.R + .01) for s in (1, -1)]
    works_ = 5 if v.livery == "tail" else 4
    return zones(b.done(1), [("SECOND", 5), ("CABINET", works_), ("WORKS DOOR", works_), ("DOOR RIB", works_), ("SIDE SILL", 6), ("REEL FRAME", 6), ("", 4)])


def road(b, v, g):
    """The road's film on the lower half of the domes and the sill; the tank itself is washed."""
    much = .22 if v.used == "worked" else .5
    R = g.R + .0012
    h = g.R * .55
    for s in (1, -1):
        t = np.linspace(-.35, -1.15, 9)
        G = np.array([[(-d, s * R * math.cos(q), g.zm + R * math.sin(q)) for d in np.linspace(g.a + h, g.c - .05, 61)] for q in t])
        N = np.array([[(0, s * math.cos(q), math.sin(q))] * 61 for q in t])
        b.crust(G, N, much, .0012, 5 + s, .09, lambda u, w: u, "dried", name="ROAD FILM", run=1.4)


def high(v):
    g = shape(v)
    return g.top + .20


def letters(v):
    return []


def _ready(key, label, cab, tank_, second, works_, livery, style="propane", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": tank_, "vessel": tank_, "second": second, "works": works_, **more}, {"livery": livery, "style": style})


READY = (
    _ready("white", "All white", "RAL 9016", "RAL 9016", "RAL 5010", "RAL 9016", "plain", frame="RAL 7021"),
    _ready("white_blue", "White, blue band and sill", "RAL 9016", "RAL 9016", "RAL 5010", "RAL 5010", "band", frame="RAL 7021"),
    _ready("yellow", "Yellow cab and tail, white tank", "RAL 1021", "RAL 9016", "RAL 1021", "RAL 1021", "tail", frame="RAL 7021"),
    _ready("red_ring", "Red cab, a red ring round the tank", "RAL 3020", "RAL 9010", "RAL 3020", "RAL 3020", "ring", frame="RAL 7016"),
    _ready("cold_white", "Liquid nitrogen: white, green tail", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 6018", "tail", "cold", frame="RAL 7021"),
    _ready("cold_blue", "Liquid nitrogen: blue cab and ring", "RAL 5005", "RAL 9010", "RAL 5005", "RAL 5005", "ring", "cold", frame="RAL 7021"),
)
O = Option
MODULE = Body("tank_gas", "Gas in bulk", make, weight=1, hangs=.92, length=(4.6, 8.4, .05, 5.8), high=high, width=lambda v: 2.5, usual=GUARDED, gives=("closed",), least=lambda v: 4.0, standing=lambda v: v.pose != "road" or v.doors == "open",
              reach=lambda v: 0.0, letters=letters, ready=READY, painted={"vessel": "Tank", "second": "Second colour", "works": "Sills"},
              fields=(Field("style", "Kind", (O("propane", "Propane, a pressure tank", 7), O("cold", "Liquid nitrogen, double skin", 4))),
                      Field("livery", "Paint", (O("plain", "One colour", 5), O("band", "A band along the tank", 4), O("ring", "A ring round the tank", 3), O("tail", "Tail in the second colour", 3))),
                      Field("finish", "Tail of the nitrogen tank", (O("bare", "Bare aluminium", 6), O("paint", "Painted", 4))),
                      Field("pose", "Stands", (O("road", "On the road", 9), O("work", "Delivering, hose out", 0))), Field("doors", "Doors at the tail", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("signs", "Danger signs", (O("yes", "Yes", 9), O("none", "None", 1))),
                      Field("used", "Dirt of the road", (O("worked", "Some", 5), O("new", "None: new", 5), O("dirty", "Much", 1)))),
              mass=lambda v: (1.0 + .52 * v.bed) if v.style == "propane" else 1.6 + .72 * v.bed, asks=("bed", "frame_z", "clear_from"))
