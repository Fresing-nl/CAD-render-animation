"""The vacuum and sewer truck (0883i, made again in 0894e): a round tank with a rear door as wide as itself, pumps behind the cab, a boom on the roof that carries the suction
hose, a high-pressure reel that swings out behind; the round tank in sight, or panels to the top. Sizes and links: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._special import BARE, SUB
from ._vessel import area, out_of, section, top_at, two_coloured, wide_at, within, zones
from ._works import math, np, rect, rounded, turn
from ._works import skin as grid_skin

R, Z0, TIP = .96, SUB + .17, 35.0
Y, LOW, MID, TOP = 1.235, .02, .62, 1.93                                          # the sides' face, the lockers' foot and head, the panels' head


def shape(v):
    g = SimpleNamespace(L=v.length, zm=Z0 + R, z1=Z0 + 2 * R, a=1.18, panels=v.sides == "panel", sewer=v.style == "sewer")
    g.c = g.L - (.96 if g.sewer else .62)
    g.o = section("round", 2 * R, Z0, 2 * R, v.pick(96, 44, 18), 2.0)
    n = max(3, round((g.c - g.a) / .78))
    g.hoops = [g.a + .10 + (g.c - g.a - .24) * k / n for k in range(n + 1)]
    g.pivot = (g.c - .28, 0.0, SUB + .08)
    g.post = g.a + .95                                                             # the boom's own post
    g.reach = g.c + .46 - g.post
    g.zb = g.z1 + .27                                                              # the boom's middle
    g.up = v.pose == "work"
    return g


def crate(b, mat, a, e, yi, yo, lo, hi):
    """A plastic crate: a rim, ribs and a grip hole on its face, dark inside, a rag and a pair of gloves on top of what it holds."""
    s = 1 if yo > yi else -1
    b.box("CRATE", mat, (a + .010, e - .010), tuple(sorted((yi, yo - s * .010))), (lo, hi - .02), .008)
    b.frame_loop("CRATE RIM", mat, [(a, yi), (e, yi), (e, yo), (a, yo)], "top", hi - .035, hi, .022)
    b.box("CRATE INSIDE", "dark", (a + .02, e - .02), tuple(sorted((yi + s * .02, yo - s * .02))), (hi - .022, hi - .015), 0)
    for q in np.linspace(a + .05, e - .05, 3) if b.close else ():
        b.box("CRATE RIB", mat, (q - .005, q + .005), tuple(sorted((yo - s * .012, yo - s * .002))), (lo + .01, hi - .035), 0)
    c = (a + e) / 2
    b.box("CRATE GRIP", "dark", (c - .05, c + .05), tuple(sorted((yo - s * .012, yo - s * .0085))), (hi - .085, hi - .055), .010)
    b.box("GLOVES", "wood", (c - .10, c - .01), tuple(sorted((yi + s * .05, yi + s * .17))), (hi - .018, hi + .018), .014)
    b.box("RAG", "grey", (c + .03, c + .13), tuple(sorted((yi + s * .06, yi + s * .16))), (hi - .018, hi + .010), .010)


def gear(b, k, a, e, lo, hi, yi, yo):
    """What lies in the lockers: nozzles on a board, coiled hoses, reducers, a crate."""
    y, c = (yi + yo) / 2, (a + e) / 2
    if k % 3 == 0:
        for q in np.arange(a + .10, e - .06, .17):
            b.lathe("JET NOZZLE", "steel", [(0, 0), (.026, 0), (.036, .03), (.036, .07), (.018, .11), (0, .115)], (q, yi + .06, lo + .30), "z", 7)
        b.box("NOZZLE BOARD", "alu", (a + .03, e - .03), (yi + .02, yi + .11), (lo + .285, lo + .30), 0)
        crate(b, "grey", a + .06, c - .02, yi + .10, yo - .03, lo + .005, lo + .215)
        crate(b, "mark_blue", c + .02, e - .06, yi + .10, yo - .03, lo + .005, lo + .190)
    elif k % 3 == 1:
        r = min(.19, (hi - lo) / 2 - .05)
        s, n = (1 if yo > yi else -1), 3
        for m, x in zip(("rubber", "red_hose") if e - a > 4.4 * r else ("rubber",), ((a + .06 + r, e - .06 - r) if e - a > 4.4 * r else (c,))):      # coils on their hooks, three turns each, tied up
            t = np.linspace(0, 2 * math.pi * n, 12 * n + 1)
            b.pipe("COILED HOSE", m, [(x + (r - .012 * abs(math.sin(q * .37))) * math.cos(q), yi + s * (.05 + .062 * q / (2 * math.pi)), (lo + hi) / 2 - .01 + r * math.sin(q)) for q in t], .029, 7)
            zc = (lo + hi) / 2 - .01 + r
            b.pipe("HOSE HOOK", "galv", [(x, yi, zc - .055), (x, yi + s * .27, zc - .055), (x, yi + s * .28, zc - .01)], .011, 8, bend=.02)
            b.beam("HOSE STRAP", "black", (x - r - .034, yi + s * .035, (lo + hi) / 2), (x - r - .034, yi + s * .25, (lo + hi) / 2), .035, .006, 0)
            b.camlock((x + r, yi + s * .255, (lo + hi) / 2 - .03), (0, 0, -1), .034, "alu", "alu")
    else:
        for q, w in zip(np.arange(a + .16, e - .08, .30), (.075, .060, .050, .075)):
            b.camlock((q, yi + .16, lo + .11), (0, 1, 0), w, "alu", "alu")
            b.box("REDUCER STAND", "alu", (q - .07, q + .07), (yi + .02, yi + .20), (lo + .004, lo + .016), 0)
        b.box("SHELF", "alu", (a + .02, e - .02), (yi + .02, yo - .06), (lo + .27, lo + .28), 0)
        b.cone(c, y, lo + .28, .16, 1)


def sides(b, v, g):
    """The lockers along both flanks; with panels, the wall over them, its edge turned in to the walkway beside the tank."""
    d0, d1, op = g.a - .06, g.c - .10, v.doors == "open"
    n = max(2, round((d1 - d0) / 1.25))
    for s in (1, -1):
        b.lockers("SIDE LOCKER", "body", d0, d1, LOW, MID, Y, .44, n, s, op, "locker", inside=gear)
    for d in np.linspace(d0 + .15, d1 - .15, max(3, n + 1)) if b.near else ():
        b.beam("LOCKER ARM", "chassis", (d, .46, SUB - .05), (d, Y - .30, SUB - .05), .06, .07, .005, both=True)
    b.tape(d0 + .02, d1 - .02, Y + .0015, MID + .018 if not g.panels else MID + .07, .045)
    b.side_markers(Y, LOW + .035, d0 + .30, d1 - .30)
    if not g.panels:
        ys = wide_at(g.o, MID + .02)
        b.gangway((d0, d1), (ys + .03, Y - .02), MID + .035, "alu") if b.near else None
        if b.near:
            b.out += [p.mirrored() for p in b.out if p.name.startswith("GANGWAY")]
        for q, zz in enumerate((MID + .115, MID + .115, MID + .245)):               # loose suction hoses lie on the right-hand lockers
            b.hose_length(d0 + .35, d1 - .30, -(1.02, 1.155, 1.09)[q], zz, .063)
        for d in np.linspace(d0 + .6, d1 - .6, 3) if b.near else ():
            b.pipe("HOSE HOOP", "galv", [(d, -Y + .02, MID + .03), (d, -Y + .015, MID + .24), (d, -1.13, MID + .325), (d, -1.02, MID + .325), (d, -.95, MID + .24)], .010, 6, bend=.05)
        return
    y, r, z0 = Y + .004, .07, MID + .014
    m = max(2, round((d1 - .06) / 1.55))
    step = (d1 - .06) / m
    for s in (1, -1):
        n0, had = len(b.out), dict(b.doors)
        for k in range(m):
            a, e = .06 + k * step + .004, .06 + (k + 1) * step - .004
            lo = LOW if k == 0 and e < d0 + .02 else z0
            line = [(y - .03, lo), (y, lo), (y, TOP - r), *[(y - r + r * math.cos(t), TOP - r + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 6 if b.close else 2)[1:]], (y - .16, TOP)]
            b.bent_plate("SIDE PANEL", np.array([[(-d, yy, zz) for yy, zz in line] for d in (a, e)]), .004, "body", away=(-(a + e) / 2, 0, 1.2), angle=35)
            if v.livery == "band":
                b.box("SIDE PANEL STRIPE", "body", (a + .001, e - .001), (y, y + .0014), (1.02, 1.24), 0)
            for z in (z0 + .055, TOP - .16) if b.near else ():
                for q in (a + .10, e - .10):
                    b.latch(q, y, z)
        b.box("PANEL BACK", "interior", (.07, d1 - .01), (y - .10, y - .09), (z0, TOP - .05), 0)
        b.box("PANEL END", "body", (d1 - .005, d1 + .001), (R + .012, y - .002), (LOW, TOP - .02), 0)
        b.box("PANEL END", "body", (.055, .061), (.55, y - .002), (LOW, TOP - .02), 0)
        b.sheet("PUMP DOOR", "body", rounded(rect(.12, LOW + .03, d0 - .03, MID - .02, 0), .02, 2), "side", y - .030, y - .004)
        b.box("PUMP DOOR FRAME", "body", (.06, d0 - .01), (y - .060, y - .032), (LOW, MID), 0)
        if b.near:
            for z in np.arange(LOW + .12, MID - .10, .045):                        # louvres for the pumps
                b.quad("LOUVRE", "body", [(.22, y + .012, z), (d0 - .14, y + .012, z), (d0 - .14, y - .004, z + .036), (.22, y - .004, z + .036)], .003)
        b.gangway((.10, d1 - .02), (wide_at(g.o, TOP - .02) + .03, y - .17), TOP - .004, "alu")
        if s < 0:
            b.flip(n0, had)


def pumps(b, v, g):
    """Behind the cab: the vacuum pump with its silencer and water trap, the high-pressure pump on the other side."""
    z = SUB
    b.box("PUMP BASE", "chassis", (.10, g.a - .18), (-1.05, 1.05), (z, z + .05), .006)
    if g.panels:
        return
    c = (.56, .72, z + .33)
    b.lathe("VACUUM PUMP", "castiron", [(0, -.30), (.19, -.30), (.215, -.28), *([q for k in range(9) for q in ((.215, -.24 + .056 * k), (.17, -.235 + .056 * k), (.17, -.20 + .056 * k), (.215, -.195 + .056 * k))] if b.close else [(.20, 0)]), (.215, .28), (.19, .30), (0, .30)], c, "x", 20, angle=50)
    b.lathe("PUMP PULLEY", "black", [(0, 0), (.15, 0), (.15, .02), (.135, .03), (.15, .04), (.15, .07), (0, .07)], (c[0] - .31, c[1], c[2]), "x", 18)
    b.box("PUMP FOOT", "castiron", (c[0] - .22, c[0] + .22), (c[1] - .16, c[1] + .16), (z + .05, z + .17), .012)
    b.pipe_run("AIR PIPE", "galv", [(c[0] - .10, c[1], c[2] + .18), (c[0] - .10, c[1], z + 1.10), (c[0] - .10, .30, z + 1.10)], .056, .16, (.3,))
    b.lathe("WATER TRAP", "stainless", [(0, 0), (.06, .02), (.155, .20), (.155, .98), (.12, 1.05), (0, 1.07)], (.46, .22, z + .07), "z", 24)
    b.lathe("TRAP BAND", "steel", [(.150, 0), (.164, 0), (.164, .035), (.150, .035)], (.46, .22, z + .86), "z", 24) if b.near else None
    b.pipe_run("AIR PIPE", "galv", [(.46, .22, z + 1.12), (.46, .22, g.z1 - .12), (.72, .10, g.z1 + .06), (g.a + .30, 0, g.z1 + .10), (g.a + .34, 0, g.z1 - .04)], .060, .20, (.2,))
    b.lathe("SILENCER", "black", [(0, 0), (.10, 0), (.125, .03), (.125, .70), (.10, .74), (.055, .75), (.055, 1.05), (0, 1.05)], (.30, 1.0, z + .60), "z", 20)
    b.pipe_run("AIR PIPE", "galv", [(c[0] + .10, c[1] + .06, c[2] + .18), (c[0] + .10, 1.0, z + .58), (.30, 1.0, z + .58)], .050, .10) if b.near else None
    if g.sewer:
        q = (.52, -.72, z + .30)
        b.box("JET PUMP", "mark_blue", (q[0] - .26, q[0] + .16), (q[1] - .17, q[1] + .17), (z + .05, q[2] + .14), .04, 2)
        b.box("JET PUMP HEAD", "steel", (q[0] + .16, q[0] + .32), (q[1] - .16, q[1] + .16), (q[2] - .13, q[2] + .10), .010)
        b.bolts([(q[0] + .20 + .08 * k, q[1] + .11 * j, q[2] + .10) for k in range(2) for j in (-1, 0, 1)], "z", .020, "brass")
        for k in range(2):
            b.lathe("WATER FILTER", ("mark_blue", "stainless")[k], [(0, 0), (.07, 0), (.085, .03), (.085, .30), (.095, .31), (.095, .36), (.05, .38), (0, .38)], (.28 + .28 * k, -.98, z + .52), "z", 16)
        b.pipe_run("WATER PIPE", "galv", [(.24, -.98, z + .80), (.24, -.62, z + .92), (.80, -.62, z + .92), (.80, -.62, z + .45), (g.a + .05, -.62, z + .45)], .034, .09)
        b.dial((.40, -.88, z + 1.02), (0, -1, 0), .05, .6)
        if b.near:
            b.pipe("GAUGE STEM", "brass", [(.40, -.62, z + .92), (.40, -.88, z + 1.02)], .010, 6)
            b.hose([(q[0] + .32, q[1], q[2]), (q[0] + .50, q[1] + .10, q[2] + .15), (g.a + .10, -.55, SUB + .10), (g.a + .70, -.50, SUB - .06)], .022, "black", 8)
    else:
        b.box("OIL TANK", "body", (.20, .86), (-1.02, -.50), (z + .06, z + .74), .04, 2)
        b.lathe("OIL CAP", "black", [(0, 0), (.05, 0), (.05, .05), (0, .05)], (.40, -.76, z + .74), "z", 14)
        b.dial((.60, -1.03, z + .55), (0, -1, 0), .05, .4)
    for s in (1, -1) if b.near else ():
        b.pipe("PUMP GUARD", "body", [(.12, s * 1.16, z), (.12, s * 1.16, z + .56), (g.a - .20, s * 1.16, z + .56), (g.a - .20, s * 1.16, z)], .020, 8, bend=.08)
        b.beam("GUARD ARM", "chassis", (.40, s * 1.0, z + .02), (.40, s * 1.17, z + .02), .06, .04, .004)


def tank(b, v, g):
    skin = "body"
    bands = [(g.zm - .02, g.zm + .24)] if v.livery == "band" and not g.panels else ()
    b.hull("TANK", skin, g.o, g.a, g.c, 0, front=.17, bands=bands, bead=False)
    for d in g.hoops:
        b.ring("TANK HOOP", skin, float(d), g.o[::2] if b.close else g.o, .040, .065)
    if bands:
        on = lambda x, z: (z > bands[0][0]) & (z < bands[0][1])                                                                      # noqa: E731
        b.out = two_coloured(b.out, "TANK HOOP", on)
    b.box("TANK SOLE", "body", (g.a + .10, g.c - .10), (.37, .49), (SUB + .015, SUB + .12), .008, both=True)
    for d in np.linspace(g.a + .35, g.c - .35, 4 if b.close else 3 if b.near else 2):
        b.saddle(d, g.o, "body", .10, .26)
    # the door: as wide as the tank, a rim against a rim, wedges that a cylinder turns shut
    zh = g.z1 + .075
    b.ring("TANK RIM", "body", g.c - .012, g.o, .055, .030)
    far = 95.0
    with b.move("rear_door", (g.c + .02, 0, zh), "y", far, (62.0 if g.up else 0.0)):
        G, M = b.pressed(g.o, g.c + .045, 1, .20)
        b.add(grid_skin("REAR DOOR", "body", np.concatenate([G, G[:, :1]], 1), np.concatenate([M, M[:, :1]], 1), angle=50))
        b.ring("DOOR RIM", "body", g.c + .030, g.o, .055, .030)
        x = lambda y, z: g.c + .045 + b.depth(g.o, .20) - .20 * min(1, (y * y + (z - g.zm) ** 2) / (R * .9) ** 2) - .01                # noqa: E731
        for y, z in ((.40, g.zm + .30), (.40, g.zm - .12)):
            b.lathe("DOOR GLASS", "glass", [(0, .042), (.080, .042), (.080, .0), (0, .0)], (x(y, z), y, z), (-1, 0, 0), 18)
            b.lathe("GLASS RING", "steel", [(.078, .050), (.125, .050), (.125, -.05), (.078, -.05)], (x(y, z), y, z), (-1, 0, 0), 20)
            b.bolts([(x(y, z) + .050, y + .103 * math.cos(t), z + .103 * math.sin(t)) for t in np.arange(6) * math.pi / 3], "x", .012)
        for y, z, r in ((-.06, Z0 + .20, .080), (-.46, g.zm - .28, .055)):               # the drain with its slide, the sucking coupling
            d = x(y, z)
            b.pipe("DOOR PIPE", "body", [(d - .06, y, z), (d + .06, y, z)], r, 18)
            b.lathe("SLIDE VALVE", "castiron", [(0, .05), (r * 1.7, .05), (r * 1.7, .085), (0, .085)], (d, y, z), (-1, 0, 0), 20)
            b.box("SLIDE BLADE", "stainless", (d + .058, d + .076), (y - r * 1.05, y + r * 1.05), (z + r * .8, z + r * 2.9), .003)
            b.pipe("SLIDE ROD", "steel", [(d + .067, y, z + r * 2.8), (d + .067, y, z + r * 4.3)], .010, 8)
            b.lathe("SLIDE KNOB", "red_hose", [(0, -.015), (.022, -.008), (.022, .010), (0, .018)], (d + .067, y, z + r * 4.4), "z", 10)
            b.camlock((d + .085, y, z), (-1, 0, 0), r * .98, "alu", "alu")
        for s in (1, -1):
            b.sheet("DOOR ARM", "body", [(g.c + .046, g.zm + .30), (g.c + .30, g.zm + .30), (g.c + .285, g.zm + .55), (g.c + .15, g.z1 - .06), (g.c + .09, zh + .05), (g.c - .03, zh + .05), (g.c - .03, zh - .03), (g.c + .05, zh - .06)], "side", s * .30 - .012, s * .30 + .012)
        b.pipe("DOOR SHAFT", "steel", [(g.c + .02, -.44, zh), (g.c + .02, .44, zh)], .026, 12)
    for s in (1, -1):
        b.sheet("DOOR LUG", "body", [(g.c - .16, top_at(g.o, .38) - .02), (g.c + .010, top_at(g.o, .38) - .02), (g.c + .055, zh), (g.c + .02, zh + .045), (g.c - .02, zh + .03)], "side", s * .40 - .010, s * .40 + .010)
        t = 62.0 if g.up else 0.0
        e = turn("y", t) @ np.array([.05, 0, .10])
        b.ram((g.c - 1.02, s * .30, g.z1 + .055), (g.c + .02 - e[0], s * .30, zh + e[2]), .034, .55 if g.up else .30)
        b.box("RAM LUG", "body", (g.c - 1.06, g.c - .98), (s * .30 - .05, s * .30 + .05), (top_at(g.o, .3) - .03, g.z1 + .03), .004)
    for k in range(10) if b.near else ():
        t = math.pi * (.5 + (k + .5) / 5)
        if abs(math.cos(t)) < .38 and math.sin(t) > 0:
            continue
        with b.set_at((g.c + .008, (R + .030) * math.cos(t), g.zm + (R + .030) * math.sin(t)), turn("x", math.degrees(t) - 90)):
            b.box("DOOR WEDGE", "steel", (-.060, .060 if not g.up else -.02), (-.045, .045), (.014, .052), .006)
            b.box("WEDGE GUIDE", "body", (-.075, -.030), (-.062, .062), (-.02, .030), .004)
    # on top: a lid, the float dome, a walkway with its rail
    z = g.z1 - .012
    b.swing_lid(g.a + .42 + .22, 0, z, 1, .27, .10, "body", False, 6)
    if b.near:
        b.lathe("FLOAT DOME", "body", [(0, .24), (.10, .23), (.13, .19), (.13, -.04), (0, -.04)], (g.a + .20, 0, z), "z", 18)
    if not g.panels:
        y0, y1 = .40, .72
        b.gangway((g.a + .10, g.c - .30), (y0, y1), g.z1 - .02, "alu")
        for d in np.arange(g.a + .25, g.c - .35, .8) if b.near else ():
            b.box("GANGWAY FOOT", "body", (d - .025, d + .025), (y1 - .012, y1 - .006), (top_at(g.o, y1) - .02, g.z1 - .04), 0)
        b.folding_rail(g.a + .15, g.c - .35, y1 - .02, g.z1, v.rail == "up", 1.0, "galv", 84.0)


def boom(b, v, g):
    """On its post on the tank: a box beam, a second one that slides out of it, the hose on rollers over both, a head of rollers it turns down over."""
    out, now = 1.1, v.pose == "suck"
    dp, zp, zb, e = g.post, g.z1 - .02, g.zb, g.post + g.reach
    b.lathe("BOOM FOOT", "body", [(0, -.10), (.24, -.10), (.24, .02), (.20, .03), (.20, .06), (0, .06)], (dp, 0, zp), "z", 26)
    b.bolts([(dp + .21 * math.cos(t), .21 * math.sin(t), zp + .02) for t in np.arange(12) * math.pi / 6], "z", .012)
    r = .062
    zh = zb + .075 + r + .012
    with b.move("suction_boom", (dp, 0, zp + .06), "z", -270.0, -38.0 if now else 0.0):
        b.lathe("BOOM POST", "body", [(0, .06), (.15, .06), (.15, .10), (.11, .12), (.11, .20), (0, .20)], (dp, 0, zp), "z", 22)
        b.box("SLEW MOTOR", "black", (dp - .40, dp - .16), (.14, .28), (zp + .05, zp + .19), .02)
        with b.move("boom_lift", (dp - .06, 0, zb - .02), "y", 25.0, 0.0):
            b.sheet("BOOM CHEEK", "body", [(dp - .16, zb - .06), (dp + .24, zb - .10), (dp + .24, zb + .06), (dp - .10, zb + .08)], "side", .075, .087, both=True)
            b.beam("BOOM", "body", (dp - .10, 0, zb), (e - .42, 0, zb), .135, .145, .010, wall=.008)
            b.box("BOOM COLLAR", "body", (e - .50, e - .42), (-.080, .080), (zb - .085, zb + .085), .006)
            for d in np.linspace(dp + .35, e - .60, 3) if b.near else ():
                b.box("ROLLER FOOT", "body", (d - .02, d + .02), (-.10, .10), (zb + .070, zb + .080), .002)
                b.pipe("HOSE ROLLER", "black", [(d, -.085, zb + .085), (d, .085, zb + .085)], .016, 10)
                for s in (1, -1):
                    b.box("ROLLER CHEEK", "body", (d - .02, d + .02), tuple(sorted((s * .088, s * .096))), (zb + .072, zb + .175), .002)
            b.ram((dp + .10, -.13, zb), (dp + 1.25, -.13, zb), .030, .12, "black")
            b.ribbed("SUCTION HOSE", [(dp - .10, .05, zp - .02), (dp - .16, .02, zp + .16), (dp + .02, 0, zh - .01), (dp + .45, 0, zh), (e - 1.2, 0, zh)], r - .004)
            with b.move("boom_out", (e, 0, zb), "slide", (-out, 0, 0), 1.0 if now else 0.0):
                b.beam("BOOM INNER", "galv", (e - .42 - out - .1, 0, zb), (e - .10, 0, zb), .100, .108, .006)
                n = 7 if b.close else 4
                C, q = (e - .10, zh - .26), .26                                     # the head: a quarter turn the hose lies on
                arc = [(C[0] + q * math.sin(t), C[1] + q * math.cos(t)) for t in np.linspace(0, math.pi * .52, n)]
                inn = [(C[0] + (q - .11) * math.sin(t), C[1] + (q - .11) * math.cos(t)) for t in np.linspace(0, math.pi * .52, n)]
                b.sheet("BOOM HEAD", "body", [*arc, *inn[::-1]], "side", .078, .088, both=True)
                for (d, zz) in inn[::2]:
                    b.pipe("HEAD ROLLER", "black", [(d, -.080, zz), (d, .080, zz)], .022, 10)
                drop = -.98 if now else g.zm + .34
                b.ribbed("SUCTION HOSE", [(e - 1.45 - (out if now else 0), 0, zh), (e - .75, 0, zh), *[(C[0] + (q - .02) * math.sin(t), 0, C[1] + (q - .02) * math.cos(t) + .02) for t in np.linspace(0, math.pi / 2, 4)],
                                          (C[0] + q - .015, 0, C[1] - .20), (C[0] + q - .015, 0, max(drop + .30, (C[1] - .2 + drop) / 2)), (C[0] + q - .015, 0, drop + .06)], r)
                b.lathe("HOSE MOUTH", "alu", [(0, .10), (r * 1.02, .10), (r * 1.18, .08), (r * 1.18, .02), (r * .95, 0), (r * .95, -.18), (0, -.18)], (C[0] + q - .015, 0, drop), "z", 18)
                if b.near:
                    b.pipe("HOSE LINE", "black", [(e - .20, -.07, zb - .08), (e + .02, -.10, zb - .25), (C[0] + q - .03, -.09, drop + .25)], .010, 6)
        b.work_lamp(dp + .30, .20, zb - .02, "boom_work", (-1, 0, -.4))


def reel(b, v, g):
    """The high-pressure reel in its frame: on the road square to the truck, at work swung out beside the tail."""
    L = g.L
    x, y, z, Rr = L - .32, .66, .56, .43
    piv = (L - .10, 1.14, z)
    now = {"suck": -100.0, "work": -166.0}.get(v.pose, 0.0)                            # with the door open it stands outside, out of its way
    b.beam("REEL COLUMN", "body", (piv[0], piv[1], -.06), (piv[0], piv[1], 1.02), .09, .09, .008)
    with b.move("reel_frame", piv, "z", -170.0, now):
        for zz in (.10, .98):
            b.lathe("REEL HINGE", "steel", [(0, -.05), (.058, -.05), (.058, .05), (0, .05)], (piv[0], piv[1], zz), "z", 14)
        for q in (x - .24, x + .24):
            b.beam("REEL FRAME", "body", (q, 1.04, .10), (q, .18, .10), .045, .06, .005)
            b.beam("REEL FRAME", "body", (q, y, .12), (q, y, z + .05), .05, .045, .005)
        b.beam("REEL FRAME", "body", (x - .24, 1.045, .10), (piv[0], 1.09, .10), .06, .06, .005)
        b.beam("REEL FRAME", "body", (x + .24, 1.045, .98), (piv[0], 1.09, .98), .05, .05, .005)
        b.beam("REEL FRAME", "body", (x + .24, 1.045, .07), (x + .24, 1.045, 1.0), .05, .05, .005)
        b.hose_drum((x, y, z), Rr, .36, .030, .86, "x", "yellow_hose", "body", "hose_reel", .17)
        b.box("REEL MOTOR", "black", (x - .30, x - .22), (y - .07, y + .07), (z - .07, z + .07), .010) if b.near else None
        for q in (-.035, .035) if b.near else ():                                    # the two rollers that lay the hose turn beside turn
            b.pipe("HOSE GUIDE", "steel", [(x + q, .20, z - .06), (x + q, .20, z + .10)], .014, 8)
        b.pipe("GUIDE SPINDLE", "chrome", [(x - .24, .20, z - .08), (x + .24, .20, z - .08)], .012, 8)
        b.hose([(x, .31, z + .12), (x, .20, z + .02), (x + .02, .10, z - .12), (x + .02, .08, z - .30)], .015, "yellow_hose", 8)
        b.lathe("JET NOZZLE", "steel", [(0, 0), (.022, 0), (.036, .03), (.036, .10), (.016, .13), (0, .13)], (x + .02, .08, z - .42), "z", 12)
        if b.near:
            n0 = len(b.out)
            b.push_buttons(x + .27, 1.045, 1.12, "-x", 3, 2, "panel_grey")
            for p in b.out[n0:]:
                p.node = "body"


def rear(b, v, g):
    """A low platform behind the door with a gutter round it, lamps on arms, boards, a tray for shovels and hooks."""
    L, z, d0 = g.L, .0, g.c + .16
    b.box("REAR PLATFORM", "body", (d0, L - .02), (-1.20, 1.20), (z - .05, z), .005)
    b.chequer((d0 + .02, L - .04), (-1.18, 1.18), z + .0004, "alu", pitch=.075)
    b.beam("PLATFORM BEAM", "chassis", (g.c - .5, .425, z - .09), (L - .04, .425, z - .09), .07, .08, .004, both=True)
    b.box("REAR BEAM", "body", (L - .02, L), (-1.20, 1.20), (z - .13, z + .035), .006)
    for s in (1, -1):
        y0, y1 = sorted((s * .55, s * 1.18))
        b.stripes("front", (y0, y1), (z - .125, z + .03), L, lean=s, out=-1)
    b.end_lamps(L + .002, 1.08, z + .14) if not g.sewer else b.end_lamps(L + .002, 1.16, z + .11)
    # the wall of tools at the right
    y = -1.10
    if b.near:
        b.pipe("REAR RACK", "body", [(L - .10, y, z), (L - .10, y, 1.35), (L - .10, y + .34, 1.35), (L - .10, y + .34, z)], .020, 8, bend=.07)
        b.push_buttons(L - .07, y + .17, 1.12, "-x", 4, 3, "panel_grey")
        b.box("RACK PLATE", "body", (L - .115, L - .105), (y, y + .34), (.62, 1.33), 0)
        b.dial((L - .10, y + .09, .80), (-1, 0, 0), .048, .5)
        b.dial((L - .10, y + .24, .80), (-1, 0, 0), .048, .3)
        for q, m in ((.05, "wood"), (.11, "steel"), (.29, "yellow_hose")):
            b.pipe("LONG TOOL", m, [(L - .06, y + q, z + .02), (L - .06, y + q, 1.50 + q)], .014, 8)
        b.sheet("SHOVEL", "steel", rounded(rect(y - .05, z + .02, y + .15, z + .32, 0), .06, 3), "front", L - .050, L - .046)
        b.cone(L - .30, -.42, z, .50, 3)
    b.beacon(L - .20, 1.14 if not g.sewer else -1.10, 1.42 if g.sewer else 1.30, "rear_beacon") if g.sewer else None
    b.work_lamp(L - .12, -.92, 1.42, "rear_work")


def ladder(b, v, g):
    d = g.a + .50
    if g.panels:
        b.ladder(g.c - .02, 1.10, .02, TOP, .24, "rear", "galv", off=-.02)
        return
    r = R + .09
    t = np.radians([4, 18, 34, 50, 66])                                                # upright beside the belly, then with it
    y = r * math.cos(t[0])
    b.side_ladder(d, [(y + .02, MID + .04), (y, g.zm + r * math.sin(t[0])), *[(r * math.cos(a), g.zm + r * math.sin(a)) for a in t[1:]]], "galv")


@within
def make(b, v):
    g = shape(v)
    b.keep = ("TANK HOOP", "REAR DOOR", "DOOR ARM", "SUCTION HOSE", "BOOM HEAD", "SIDE PANEL", "SIDE LOCKER DOOR", "LID", "LADDER", "REEL FRAME") if b.near else ()
    b.subframe(.05, g.c - .02)
    with b.move("tank", g.pivot, "y", -TIP, -TIP if g.up else 0.0):
        tank(b, v, g)
        ladder(b, v, g) if not g.panels else None
        if v.boom == "yes":
            boom(b, v, g)
        if v.used != "new":
            mud(b, v, g)
    ladder(b, v, g) if g.panels else None
    b.pipe("TIP SHAFT", "steel", [(g.pivot[0], -.60, g.pivot[2]), (g.pivot[0], .60, g.pivot[2])], .035, 14)
    b.sheet("HINGE PLATE", "chassis", [(g.pivot[0] - .20, -.18), (g.pivot[0] + .20, -.18), (g.pivot[0] + .08, g.pivot[2] + .06), (g.pivot[0] - .08, g.pivot[2] + .06)], "side", .53, .55, both=True)
    h = np.array([-(g.a + .55), 0, SUB + .10])
    c = np.array([-g.pivot[0], 0, g.pivot[2]])
    q = turn("y", -TIP if g.up else 0) @ (h - c) + c
    b.ram_stages((g.a + 1.05, 0, -.20), (-q[0], 0, q[2]), g.up, (.090, .072, .056))
    pumps(b, v, g)
    sides(b, v, g)
    if g.sewer:
        reel(b, v, g)
    rear(b, v, g)
    if not g.up:
        b.boxes = [((g.c - g.a, 1.9, 1.9), (-(g.a + g.c) / 2, 0, g.zm)), ((g.a - .2, 2.3, 1.0), (-g.a / 2, 0, SUB + .5))]
    w = Y + .006 if g.panels else R + .002
    b.logo = [(s, -(g.a + g.c) / 2, 1.45 if g.panels else g.zm + .3, .55 * (g.c - g.a), .55, w) for s in (1, -1)]
    low = 5 if v.livery == "low" else 4 if g.panels else 6
    return zones(b.done(1), [("TANK STRIPE", 5), ("TANK HOOP STRIPE", 5), ("SIDE PANEL STRIPE", 5), ("SIDE LOCKER", low), ("PUMP DOOR", low), ("LOUVRE", low), ("SIDE PANEL", 4), ("PANEL END", 4), ("TANK", 4), ("REAR DOOR", 4), ("DOOR RIM", 4),
                             ("FLOAT DOME", 4), ("WEDGE GUIDE", 4), ("DOOR LUG", 4), ("", 6)])


def mud(b, v, g):
    """Grey sludge that ran from the door's rim and dried."""
    much = .16 if v.used == "worked" else .40
    o, N2 = g.o, out_of(g.o)
    m = len(o)
    for s in (1, -1):
        k = [i for i in range(m // 2 + 1) if o[i, 1] < g.zm - .05]
        G = np.array([[(-(g.c - .05 - w), s * o[i, 0], o[i, 1]) for w in np.linspace(0, .42, 11)] for i in k[::-1]])
        N = np.array([[(0, s * N2[i, 0], N2[i, 1])] * 11 for i in k[::-1]])
        b.crust(G, N, much, .003, 9 + s, .06, lambda u, w: (1 - w) ** 1.6, "dried", node="tank", name="DRIED SLUDGE", run=2.5)


def litres(v):
    g = shape(v)
    return round(area(g.o) * (g.c - g.a + .30) * .92 * 1000, -2)


def high(v):
    g = shape(v)
    top = g.zb + .075 + .062 * 2 + .03 if v.boom == "yes" else g.z1 + .20
    return max(top, g.z1 + .16)


def letters(v):
    g = shape(v)
    if g.panels:
        return [["side", -(g.c - .3), -.35, 1.03 if v.livery == "band" else 1.22, 1.23 if v.livery == "band" else 1.62, .003]]
    if g.up:
        return []
    lo, hi = (g.zm - .01, g.zm + .23) if v.livery == "band" else (g.zm - .02, g.zm + .32)
    return [["side", -(g.c - .2), -(g.a + .85), lo, hi, 0.045]]


def check(v, lay):
    if v.pose == "suck" and v.boom != "yes" and v.style != "sewer":
        return (("Without a boom and a high-pressure reel nothing swings out to work", ("body_pose", "body_boom")),)
    if v.sides == "panel" and v.rail == "up":
        return (("Behind panels one walks beside the tank: there is no rail to fold up", ("body_rail", "body_sides")),)
    return ()


def _ready(key, label, cab, tank, second, works, livery, sides, **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": tank, "vessel": tank, "second": second, "works": works, **more}, {"livery": livery, "sides": sides})


READY = (
    _ready("orange", "Orange all over, panelled", "RAL 2009", "RAL 2009", "RAL 9010", "RAL 2009", "plain", "panel", frame="RAL 7021"),
    _ready("blue_white", "White cab, blue tank", "RAL 9016", "RAL 5005", "RAL 9016", "RAL 5005", "plain", "open", frame="RAL 7021"),
    _ready("yellow", "Yellow, grey lockers", "RAL 1023", "RAL 1023", "RAL 7037", "RAL 1023", "low", "open", frame="RAL 7043"),
    _ready("white_green", "White with a green band, panelled", "RAL 9016", "RAL 9016", "RAL 6029", "RAL 6029", "band", "panel", frame="RAL 7021"),
    _ready("grey_red", "Light grey, red boom and band", "RAL 7035", "RAL 7035", "RAL 3020", "RAL 3020", "band", "open", frame="RAL 7016"),
    _ready("white_blue", "White, blue below, panelled", "RAL 5010", "RAL 9016", "RAL 5010", "RAL 5010", "low", "panel", frame="RAL 7021"),
)

O = Option
MODULE = Body("vacuum", "Vacuum and sewer truck", make, weight=1, version=2, length=(5.6, 7.6, .05, 6.4), high=high, width=lambda v: 2.52, usual=BARE, gives=("closed", "tank"), least=lambda v: 5.0,
              standing=lambda v: v.pose != "road", check=check, letters=letters, ready=READY, painted={"vessel": "Tank and panels", "second": "Band or lockers", "works": "Boom and frames"},
              fields=(Field("style", "Made for", (O("sewer", "Sewers, with a high-pressure reel", 6), O("suction", "Suction only", 4))),
                      Field("sides", "Sides", (O("open", "Round tank in sight, lockers below", 6), O("panel", "Panels to the top", 5))),
                      Field("boom", "Suction boom on the roof", (O("yes", "Yes", 8), O("no", "No: loose hoses only", 3))),
                      Field("livery", "Paint", (O("plain", "One colour", 6), O("band", "A band along it", 4), O("low", "Lockers in the second colour", 3))),
                      Field("doors", "Lockers", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("rail", "Rail on top", (O("down", "Folded down", 9), O("up", "Up", 0))),
                      Field("pose", "Tank", (O("road", "Down, on the road", 9), O("work", "Tipped, rear door open", 0), O("suck", "Down, sucking: boom and reel swung out", 0))),
                      Field("used", "Dried sludge", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2)))),
              mass=lambda v: 2.4 + .55 * v.bed, asks=("bed",))
