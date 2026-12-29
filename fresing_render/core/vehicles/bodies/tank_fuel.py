"""The fuel tanker (0883i, made again in 0894e): a rolled tank with pressed ends and welded rooms, the pan round its lids, a panel along its foot, the cabinet with
the reels, pump and meter at the rear or the couplings at the side. Sizes and links: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)`` as in ``_special``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._special import REAR, SUB
from ._vessel import Vessel, area, out_of, section, top_at, two_coloured, wide_at, zones
from ._works import math, np, rect, rounded

SIZES = {"flat": ("case", 2.50, 1.46, 2.0), "oval": ("oval", 2.46, 1.66, 2.35)}
Z0, PAN, APRON = SUB + .08, .20, 1.245
WORKS = .96                                                                 # how deep the cabinet at the rear is
REEL = .29


def rooms(v):
    return int(v.rooms) if v.rooms != "auto" else max(2, min(5, round(v.length / 1.55)))


def shape(v):
    form, W, H, e = SIZES[v.style]
    L, rear = v.length, v.works == "rear"
    g = SimpleNamespace(L=L, W=W, H=H, e=e, form=form, rear=rear, z1=Z0 + H, zm=Z0 + H / 2)
    g.a, g.c = .42, (L - WORKS) if rear else L - .42                       # the straight part of the tank
    g.top = g.z1 + PAN
    g.p0, g.p1 = g.a - .02, (g.c if rear else g.c - .05)                      # the pan
    n = rooms(v)
    g.walls = [g.a + (g.c - g.a) * k / n for k in range(n + 1)]
    g.lids = [(p + q) / 2 for p, q in zip(g.walls, g.walls[1:])]
    k = g.a + .60 * (g.c - g.a)
    g.slash = lambda z: k + (g.zm - z) * .55                                                    # where the second colour starts, seen from the side
    g.s0, g.s1 = .30, (L - WORKS + .02) if rear else L - .30                       # the panel along the foot
    g.o = section(form, W, Z0, H, v.pick(112, 48, 20), e)
    g.edge = Z0 + .27                                                       # the panel's upper edge
    return g


def two_tone(v, g):
    """The colours of the skin: [(tail of the name, from, to)] along the truck, as functions of the height."""
    if v.livery != "slash":
        return [("", lambda z: g.a, lambda z: g.c)]
    return [("", lambda z: g.a, g.slash), (" STRIPE", g.slash, lambda z: g.c)]


def cut(p0, p1, v, g):
    """A stretch along the truck cut where the slanting colour starts."""
    if v.livery != "slash" or not p0 + .1 < g.slash(g.zm) < p1:
        return [("", lambda z: p0, lambda z: p1)]
    return [("", lambda z: p0, g.slash), (" STRIPE", g.slash, lambda z: p1)]


# --------------------------------------------------------------------------------------------- the tank
def vessel(b, v, g):
    skin = "alu" if v.finish == "bright" else "body"
    bands = BANDS(g) if v.livery == "band" and skin == "body" else ()
    b.hull("TANK", skin, g.o, g.a, g.c, .15, field=two_tone(v, g), bands=bands, rings=g.walls[1:-1])
    if b.close:                                                                          # the long weld low on the side, the plates' own seams between the walls
        for d in g.lids:
            b.ring("TANK WELD", skin, d, g.o[::2], .0015, .010)
    welds_painted(b, v, g)
    for d in np.linspace(g.a + .25, g.c - .25, max(3, round((g.c - g.a) / 1.5))):
        b.saddle(d, g.o)
    # the pan: its walls in the colours of the tank below them
    y, low, top = .54, top_at(g.o, .54) - .02, g.top
    for tail, f0, f1 in cut(g.p0, g.p1, v, g):
        lean0, lean1 = (.26 if not tail else 0), (0 if tail or v.livery == "slash" and len(cut(g.p0, g.p1, v, g)) > 1 else 0)
        for s in (1, -1):
            p = [(f0(low), s * y, low), (f0(top) + lean0, s * (y - .035), top), (f1(top) - lean1, s * (y - .035), top), (f1(low), s * y, low)]
            b.quad("PAN WALL" + tail, skin, p if s < 0 else p[::-1], .005)
            if b.near:
                b.beam("PAN EDGE" + tail, skin, (f0(top) + lean0, s * (y - .022), top), (f1(top) - lean1, s * (y - .022), top), .040, .010, .002)
    p = [(g.p0, -y, low), (g.p0, y, low), (g.p0 + .26, y - .035, top), (g.p0 + .26, -y + .035, top)]
    b.quad("PAN END", skin, p, .005)
    q = " STRIPE" if v.livery == "slash" else ""
    b.quad("PAN END" + q, skin, [(g.p1, y, low - .02), (g.p1, -y, low - .02), (g.p1, -y + .035, top), (g.p1, y - .035, top)], .005)
    if b.near:
        b.beam("PAN EDGE", skin, (g.p0 + .26, -y + .02, top), (g.p0 + .26, y - .02, top), .040, .010, .002)
        b.beam("PAN EDGE" + q, skin, (g.p1, -y + .02, top), (g.p1, y - .02, top), .040, .010, .002)
        for d in g.walls[1:-1]:                                                 # the walls between the rooms reach up into the pan as plates
            b.sheet("PAN CROSS PLATE", "alu", [(-y + .05, top_at(g.o, y - .05) - .02), (y - .05, top_at(g.o, y - .05) - .02), (y - .05, top - .06), (-y + .05, top - .06)], "front", d - .003, d + .003)


def welds_painted(b, v, g):
    """A weld has the colour of the skin it lies on."""
    on = (lambda x, z: -x > g.slash(z)) if v.livery == "slash" else (lambda x, z: np.logical_or.reduce([(z > lo) & (z < hi) for lo, hi in BANDS(g)])) if v.livery == "band" else None
    if on and b.close and v.finish != "bright":
        b.out = two_coloured(b.out, "TANK WELD", on)


BANDS = lambda g: [(g.zm - .10, g.zm + .06), (g.zm + .10, g.zm + .125)]                                 # noqa: E731


def on_top(b, v, g):
    up, z = v.rail == "up", top_at(g.o, .17) + .002
    for k, d in enumerate(g.lids):
        b.fill_lid(float(d), -.17, z, k + 1, v.lids == "open")
    if b.near:
        # the pipe that leads the vapours down, a branch to every lid; the air line of the bottom valves beside it
        a, c, y = g.lids[0] + .1, g.lids[-1] + .25, .20
        b.pipe_run("VAPOUR PIPE", "alu", [(a, y, z + .055), (c, y, z + .055)], .030)
        for d in g.lids:
            b.pipe("VAPOUR BRANCH", "alu", [(d + .135, -.075, z + .09), (d + .135, .02, z + .09), (d + .135, y, z + .06)], .020, 8, bend=.04)
        b.hose([(a, y + .05, z + .02), (c, y + .05, z + .02)], .006)
    zg = g.top - .035
    b.gangway((g.p0 + .30, g.p1 - .06), (.24, .485), zg, "alu")
    if b.near:
        for d in np.arange(g.p0 + .5, g.p1 - .1, .8):
            b.box("GANGWAY FOOT", "alu", (d - .02, d + .02), (.25, .255), (top_at(g.o, .25) - .01, zg - .02), 0)
            b.box("GANGWAY FOOT", "alu", (d - .02, d + .02), (.25, .48), (zg - .036, zg - .030), 0)
    b.folding_rail(g.p0 + .34, g.p1 - .12, .505, g.top + .012, up, .95)


# --------------------------------------------------------------------------------------------- along the foot
def along(b, v, g):
    z0, z1 = .0, g.edge
    if v.apron == "panel":
        for tail, f0, f1 in cut(g.s0, g.s1, v, g):
            panel(b, g, f0, f1, z0, z1, tail)
        for d in np.linspace(g.s0 + .15, g.s1 - .15, max(3, round((g.s1 - g.s0) / .9))) if b.near else ():
            b.beam("APRON ARM", "chassis", (d, .46, SUB - .05), (d, APRON - .012, SUB - .02), .045, .055, .004, both=True)
            b.beam("APRON POST", "chassis", (d, APRON - .022, z0 + .03), (d, APRON - .022, z1 - .03), .036, .028, .003, both=True)
            b.bolts([(d, APRON, z) for z in (z0 + .055, z1 - .055)], "y", .008, both=True)
        b.tape(g.s0 + .03, g.s1 - .03, APRON + .0015, z0 + .045, .05)
        b.side_markers(APRON, z0 + .10, g.s0 + .25, g.s1 - .25)
    else:
        z = SUB + .05
        b.box("SIDE RAIL", "alu", (g.s0, g.s1), (1.200, 1.238), (z - .05, z + .05), .012, 2, both=True)
        for d in np.linspace(g.s0 + .1, g.s1 - .1, max(3, round((g.s1 - g.s0) / 1.1))) if b.near else ():
            b.beam("SIDE RAIL STAY", "chassis", (d, .46, SUB - .05), (d, 1.205, z), .05, .040, .004, both=True)
            b.bolts([(d, 1.238, z)], "y", .009, both=True)
        b.tape(g.s0 + .06, g.s1 - .06, 1.2395, z, .05)
        b.side_markers(1.238, z, g.s0 + .3, g.s1 - .3)
    if v.tubes == "yes":
        for s in (1, -1):
            b.hose_tube(g.s0 + .10, g.s1 - .12, s * 1.095, .095, .078)
        for d in np.linspace(g.s0 + .5, g.s1 - .5, 4) if b.near else ():
            b.beam("TUBE ARM", "chassis", (d, .46, .045), (d, 1.16, .008), .04, .012, 0, both=True)
    if v.boxes == "yes":
        for s in (1, -1):
            case(b, .16, s * 1.03, .52)


def panel(b, g, f0, f1, z0, z1, tail):
    r, y = .022, APRON
    a = np.linspace(0, math.pi / 2, 4 if b.close else 2)
    line = np.array([(y - .050, z0), *[(y - r + r * math.sin(t), z0 + r - r * math.cos(t)) for t in a], *[(y - r + r * math.cos(t), z1 - r + r * math.sin(t)) for t in a], (wide_at(g.o, z1 + .01) - .010, z1 + .010)])
    if b.close:
        line = np.insert(line, 1 + len(a), [(y, z) for z in (z0 + .13, z1 - .10)], 0)
    G = np.array([[(-f(z), y_, z) for y_, z in line] for f in (f0, f1)])
    n0 = len(b.out)
    b.bent_plate("APRON" + tail, G, .003, "body", away=(-(f0(z0) + f1(z0)) / 2, 0, z0 - .3), angle=35)
    b.out += [p.mirrored() for p in b.out[n0:]]


def case(b, d, y, z):
    """The red plastic case of an extinguisher: a tub and its lid with two catches, a band round it."""
    s = 1 if y > 0 else -1
    b.box("EXTINGUISHER CASE", "red_hose", (d - .11, d + .11), (y - .10, y + .03), (z, z + .62), .035, 2)
    b.box("EXTINGUISHER CASE", "red_hose", (d - .115, d + .115), tuple(sorted((y + s * .025, y + s * .115))), (z - .005, z + .625), .040, 2)
    if b.near:
        for q in (z + .16, z + .46):
            b.box("CASE BAND", "black", (d - .119, d + .119), (y - .104, y + .118) if s > 0 else (y - .118, y + .104), (q - .012, q + .012), .006)
        b.sheet("CASE LABEL", "plate_white", rounded(rect(d - .05, z + .24, d + .05, z + .38, 0), .008, 2), "side", *sorted((y + s * .114, y + s * .1165)))
        b.lathe("CASE LABEL", "red_hose", [(0, 0), (.016, 0), (.016, .05), (.006, .06), (0, .06)], (d, y + s * .1165, z + .27), "z", 8)
        b.beam("CASE ARM", "chassis", (d + .02, s * .50, SUB + .03), (d + .02, y - s * .05, SUB + .03), .05, .05, .004)
        b.beam("CASE POST", "chassis", (d + .02, y - s * .06, SUB + .01), (d + .02, y - s * .06, z + .30), .05, .04, .004)


# --------------------------------------------------------------------------------------------- the cabinet at the rear
def cabinet(b, v, g):
    low, d1 = -.13, g.L - .035
    face, high_at = b.rear_box("CABINET", "body", g.o, g.c - .02, d1, low)
    y1, z0, z1 = 1.03, low + .17, min(high_at(1.02) - .12, 1.46)
    hole = rounded(rect(-y1, z0, y1, z1, 0), .07, 5 if b.close else 2)
    up = v.lids != "shut"
    shown = b.close or b.near and up
    b.sheet("CABINET FACE", "body", face, "front", d1 - .004, d1, holes=[hole] if shown else ())
    if shown:
        b.door_rim("CABINET RIM", "body", hole, d1)
        inside(b, v, g, d1, y1, z0, z1)
    if b.near:
        b.box("CABINET FLOOR", "chassis", (g.c + .05, d1 - .03), (-1.17, 1.17), (low + .012, low + .030), 0)
        b.box("CABINET FRAME", "chassis", (g.c - .10, d1 - .05), (.385, .455), (-.06, -.004), 0, both=True)
    with b.rear_flap("CABINET FLAP", "body", d1, y1, z0, z1, up) as out:
        signs(b, v, g, out, z0, z1)
        b.tape_rear(out + .001, .30, y1 - .02, z0 + .02, .05)
    b.end_lamps(d1 + .004, 1.135, .30)


def signs(b, v, g, out, z0, z1):
    if v.goods == "none":
        return
    b.number_plate((out, -.72, z0 + .32), "x", v.goods)
    b.diamond((out, .66, z0 + .33), "x", "flame", .28)
    b.diamond((out, .33, z0 + .33), "x", "fish", .28)


def inside(b, v, g, d1, y1, z0, z1):
    """What one sees with the flap up, from left to right as one stands behind it: the crate and the cone, two reels; below: pump, valves, couplings, meter, computer."""
    deep, zs = g.c + .20, z0 + .72                                        # the shelf
    back = d1 - .60
    wall = "panel_grey"
    for s in (1, -1):
        b.box("CABINET WALL", wall, (deep, d1 - .05), tuple(sorted((s * (y1 + .020), s * (y1 + .024)))), (z0 - .03, z1 + .03), 0)
    b.box("CABINET TRAY", "alu", (g.c + .10, d1 - .05), (-y1 - .02, y1 + .02), (z0 - .035, z0 - .030), 0)
    b.box("CABINET TRAY", "alu", (d1 - .055, d1 - .050), (-y1 - .02, y1 + .02), (z0 - .035, z0 + .004), 0)
    b.box("CABINET ROOF", wall, (deep, d1 - .05), (-y1 - .02, y1 + .02), (z1 + .030, z1 + .034), 0)
    b.box("SHELF", "alu", (back, d1 - .08), (-y1 - .018, y1 + .018), (zs - .005, zs), 0)
    b.box("SHELF EDGE", "alu", (d1 - .085, d1 - .080), (-y1 - .018, y1 + .018), (zs - .055, zs + .030), 0)
    for y in (y1 - .03, .56, -y1 + .03):
        b.box("SHELF POST", "alu", (back, back + .04), (y - .02, y + .02), (z0 - .03, z1), 0)
    # ---- on the shelf
    two = v.reels == "two"
    room = z1 - zs - .02
    R = min(REEL, room / 2 - .01)
    ys = (.13, -.55) if two else (-.40,)
    for k, y in enumerate(ys):
        at = (d1 - .10 - R, y, zs + R + .035)
        b.hose_drum(at, R, .44, .042, (.95, .80)[k], node=f"hose_reel_{k + 1}", rim="galv")
        for s in (1, -1):
            q = y + s * .285
            b.sheet("REEL STAND", "alu", [(at[0] - .10, zs), (at[0] + .10, zs), (at[0] + .035, at[2] + .05), (at[0] - .035, at[2] + .05)], "side", q - .003, q + .003)
        b.box("REEL MOTOR", "black", (at[0] - .05, at[0] + .05), (y - .355, y - .29), (at[2] - .05, at[2] + .05), .012, 2)
        e, side = d1 - .066, y + (.10 if k == 0 else .06)                                          # the hose's end comes down to its nozzle in the rest
        b.hose([(at[0] + R * .80, side, at[2] + .10), (e - .005, side + .03, at[2] - .02), (e + .004, side + .05, zs + .20), (e + .004, side + .05, zs + .15)], .019, "rubber", 8)
        b.gun((e + .004, side + .05, zs + .055), (0, .10, -1))
        b.box("GUN REST", "alu", (e - .012, e + .045), (side - .06, side + .17), (zs - .012, zs - .006), .002)
        b.lines((d1 - .080, y, zs - .012), "x", .20, (.9,), .016)
    b.block("CRATE", "panel_grey", (.32, .36, .25), (-(d1 - .27), .74, zs + .13), .012, 1)
    if b.close:
        for z in (.05, .13, .21, .255):
            b.block("CRATE RIB", "panel_grey", (.335, .375, .008), (-(d1 - .27), .74, zs + z), .003, 1)
    b.lathe("CONE", "orange_plate", [(.02, -.34), (.028, -.34), (.095, -.02), (.15, -.02), (.15, 0), (.085, 0), (.018, -.32)], (d1 - .11, .74, zs + .40), "x", 18)
    b.lathe("CONE BAND", "plate_white", [(.052, -.23), (.077, -.12), (.079, -.12), (.054, -.23)], (d1 - .11, .74, zs + .40), "x", 18)
    # ---- under it: from the tank's bottom valves over the pump and the meter to the reels
    e = d1 - .34
    b.pump((e, .17, z0 + .20), (-1, 0, 0), .115)
    b.box("PUMP FOOT", "alu", (e - .10, e + .10), (.09, .25), (z0 - .03, z0 + .10), .004)
    b.pipe_run("SUCTION PIPE", "alu", [(back - .15, .62, z0 + .20), (e, .62, z0 + .20), (e, .28, z0 + .20)], .046, .10, (.62,))
    b.camlock((e + .05, .72, z0 + .20), (0, 1, 0), .048)
    b.pipe_run("FILTER PIPE", "alu", [(e, .62, z0 + .20), (e, .74, z0 + .20)], .046)
    b.pipe_run("PRESSURE PIPE", "alu", [(e, .03, z0 + .20), (e, -.10, z0 + .20), (e, -.10, z0 + .42), (e - .02, .10, z0 + .56)], .040, .09, (.45,))
    b.pipe_run("METER PIPE", "alu", [(e + .05, .05, z0 + .50), (e + .05, -.72, z0 + .24)], .046, 0, (.12, .52, .90))
    b.pipe("METER BODY", "steel", [(e + .05, -.26, z0 + .395), (e + .05, -.48, z0 + .321)], .078, 20)
    b.lathe("AIR SEPARATOR", "stainless", [(0, 0), (.075, .01), (.085, .04), (.085, .34), (.05, .39), (0, .395)], (e - .02, .16, z0 + .31), "z", 18)
    b.pipe_run("OUTLET", "alu", [(e + .05, -.72, z0 + .24), (e + .16, -.80, z0 + .20)], .046)
    b.camlock((e + .19, -.80, z0 + .20), (-1, -.15, -.1), .052)
    b.pipe_run("OUTLET", "alu", [(e - .10, -.35, z0 + .02), (e + .10, -.35, z0 + .02), (e + .10, -.35, z0 + .13), (e + .18, -.35, z0 + .16)], .036, .07)
    b.camlock((e + .20, -.35, z0 + .17), (-1, 0, .15), .040)
    b.camlock((e + .19, -.02, z0 + .30), (-1, 0, 0), .058, cap="black")
    b.pipe_run("OUTLET", "alu", [(e - .02, -.02, z0 + .30), (e + .15, -.02, z0 + .30)], .050, 0, (.6,))
    b.camlock((e + .19, .12, z0 + .50), (-1, .05, .1), .055, cap="black")
    b.pipe_run("OUTLET", "alu", [(e, .12, z0 + .49), (e + .15, .12, z0 + .50)], .048, 0, (.6,))
    b.pipe_run("RETURN PIPE", "alu", [(back - .1, -.92, z0 + .52), (d1 - .30, -.92, z0 + .52), (d1 - .30, -.92, z0 + .30), (d1 - .22, -.92, z0 + .26)], .062, .14, (.35,))
    b.camlock((d1 - .20, -.92, z0 + .25), (-1, 0, -.5), .060)
    for y, z in ((.40, .27), (-.60, .33)):
        b.tap((e + .02, y, z0 + z), (0, 1, 0), .034, "red_hose")
    # the driver's own things: the control box, the computer, the red push buttons, the gauges
    f = d1 - .13
    b.box("CONTROL PLATE", "alu", (f - .09, f - .086), (-.92, .66), (zs - .30, zs - .005), 0)
    b.box("CONTROL BOX", "panel_grey", (f - .086, f), (-.42, -.08), (z0 + .43, z0 + .66), .012, 2)
    b.lathe("FAN GRILLE", "black", [(0, 0), (.060, 0), (.060, .006), (.05, .008), (0, .008)], (f, -.17, z0 + .52), (-1, 0, 0), 20)
    b.dial((f, -.17, z0 + .615), (-1, 0, 0), .024, .4)
    b.dial((f, -.24, z0 + .615), (-1, 0, 0), .024, .6)
    b.lines((f, -.345, z0 + .61), "x", .11, (1, .8), .012)
    b.lines((f, -.32, z0 + .52), "x", .15, (1, .7, .9, .5), .011)
    b.screen((f + .02, -.68, z0 + .54), "x", .34, .25)
    for y, n in ((.24, 7), (-.25, 5)):
        z = z0 + (.665 if n == 7 else .405)
        b.box("VALVE KEYS", "red_hose", (f - .03, f - .004), (y - n * .025, y + n * .025), (z - .020, z + .020), .005)
        for k in range(n):
            b.lathe("VALVE KEY", "yellow_hose" if k % 3 == 0 else "black", [(0, .014), (.010, .013), (.012, 0), (0, 0)], (f - .004, y + (k - (n - 1) / 2) * .046, z), (-1, 0, 0), 8)
    b.box("VALVE BOX", "alu", (f - .086, f - .02), (.50, .72), (z0 + .40, z0 + .60), .008, 1)
    b.lathe("VALVE BOX KNOB", "black", [(0, .03), (.022, .028), (.024, 0), (0, 0)], (f - .02, .56, z0 + .50), (-1, 0, 0), 12)
    b.dial((f - .02, .64, z0 + .53), (-1, 0, 0), .026, .3)
    b.dial((e + .10, .16, z0 + .72 - .10), (-1, 0, 0), .030, .5)
    for y, z, w in ((.60, .40, .10), (.45, .40, -.06), (-.20, .43, .10), (-.36, .43, -.05), (-.60, .41, .05), (-.76, .41, -.06)):
        b.hose([(f - .05, y, z0 + z), (f - .08, y + w * .3, z0 + z - .12), (f - .18, y + w, z0 + z - .22), (f - .30, y + 1.6 * w, z0 + z - .26)], .0085, "rubber", 5)
    b.hose([(f - .05, .60, z0 + .42), (f - .03, .55, z0 + .28), (f - .06, .46, z0 + .30), (f - .10, .40, z0 + .40)], .011, "yellow_hose", 6)
    # on the tray: the buckets, loose couplings, a drip tray
    b.lathe("BUCKET", "black", [(0, .01), (.115, .01), (.140, .20), (.146, .20), (.120, 0), (0, 0)], (d1 - .30, .62, z0 - .03), "z", 20)
    b.box("DRIP TRAY", "steel", (d1 - .20, d1 - .07), (.48, .86), (z0 - .028, z0 + .022), .004)
    for y in (-.10, -.18, .02):
        b.lathe("SPARE COUPLING", "steel", [(.030, 0), (.042, 0), (.042, .018), (.036, .022), (.036, .05), (.030, .05)], (d1 - .11, y, z0 - .028), "z", 14)


# --------------------------------------------------------------------------------------------- without it: the tank's own end
def rear_end(b, v, g):
    L, zb = g.L, .03
    b.box("REAR BEAM", "chassis", (L - .13, L - .05), (-1.20, 1.20), (zb - .055, zb + .055), .012, 2)
    b.beam("REAR BEAM ARM", "chassis", (g.c - .5, .425, .05), (L - .12, .425, .05), .07, .10, .004, both=True)
    b.tape_rear(L - .049, .40, 1.17, zb, .05)
    b.end_lamps(L - .055, 1.14, .14)
    if b.near:
        b.box("LAMP POST", "chassis", (L - .085, L - .065), (1.12, 1.16), (zb, .20), 0, both=True)
    if v.goods != "none":
        for s, what in ((1, "flame"), (-1, "plate")):
            y = s * .80
            b.box("SIGN POST", "alu", (L - .115, L - .095), (y - .02, y + .02), (zb, .62), 0)
            b.box("SIGN PLATE", "alu", (L - .095, L - .090), (y - .21, y + .21), (.25, .66), .002)
            if what == "plate":
                b.number_plate((L - .090, y, .46), "x", v.goods)
            else:
                b.diamond((L - .090, y, .455), "x", "flame", .28)
    # the vapour hose's connection at the driver's height
    b.pipe_run("VAPOUR DOWN PIPE", "alu", [(g.c - .02, -.42, g.z1 + .05), (L - .12, -.42, g.z1 - .05), (L - .12, -.42, .34)], .036, .16, (.8,))
    b.camlock((L - .12, -.42, .32), (0, 0, -1), .045)
    if b.near:
        b.box("PIPE STAY", "chassis", (L - .15, L - .11), (-.44, -.40), (zb, .36), 0)


def make(v):
    b, g = Vessel(v), shape(v)
    b.keep = ("PAN WALL", "PAN END", "APRON", "SADDLE", "FILL LID", "LID NECK", "HAND RAIL", "RAIL POST", "DANGER PLATE", "DANGER NUMBER") if b.near else ()
    b.subframe(.05, g.c + .05 if g.rear else g.L - .15)
    vessel(b, v, g)
    on_top(b, v, g)
    along(b, v, g)
    if g.rear:
        cabinet(b, v, g)
    else:
        rear_end(b, v, g)
    rear = v.ladder == "rear" and not g.rear
    d, y = (g.L - .055, .30) if rear else (.075, .58)
    zt = g.top + .02
    if rear:
        b.ladder(d, y, -.02, zt, .38, "rear", "alu", off=.06)
    else:
        n0 = len(b.out)
        b.ladder(d, y, .05, zt, .38, "rear", "alu")
        b.out = b.out[:n0] + [p for p in b.out[n0:] if p.name != "LADDER STAY"]                  # its stays go to the tank, behind it
        if b.near:
            for q in (y - .19, y + .19):
                for z in (.42, g.z1 - .10):
                    b.pipe("LADDER STAY", "alu", [(d, q, z), (g.a - .02 if z > 1 else g.a - .06, q, z)], .010, 6)
                b.box("LADDER FOOT", "alu", (d - .02, d + .20), (q - .02, q + .02), (.045, .060), 0)
            b.pipe("LADDER GRIP", "alu", [(d, y - .19, zt - .02), (d, y - .19, zt + .06), (g.a + .10, y - .19, zt + .04), (g.a + .10, y - .19, g.top - .01)], .015, 8, bend=.05)
    if v.goods != "none" and v.apron == "panel":
        zc = (g.edge) / 2 + .03
        for s, k in ((1, "y"), (-1, "-y")):
            b.diamond((g.s1 - .30, s * (APRON + .0005), zc), k, "flame", .27)
            b.diamond((g.s1 - .62, s * (APRON + .0005), zc), k, "fish", .27)
    if v.used != "new" and b.near:
        streaks(b, v, g)
    b.boxes = [((g.c - g.a, g.W * .94, g.H * .9), (-(g.a + g.c) / 2, 0, g.zm))]
    b.logo = [(s, -(g.a + g.c) / 2, g.zm + .12, .6 * (g.c - g.a), .32 * g.H, g.W / 2 + .002) for s in (1, -1)]
    m = zones(b.done(1), [("CABINET", 5 if v.livery == "slash" else 6), ("APRON STRIPE", 5), ("PAN WALL STRIPE", 5), ("PAN END STRIPE", 5), ("PAN EDGE STRIPE", 5), ("TANK STRIPE", 5), ("TANK END STRIPE", 5), ("TANK WELD STRIPE", 5), ("APRON", 6), ("", 4)])
    return m


def streaks(b, v, g):
    """Diesel that ran over the pan's edge below a lid, thin and dark."""
    if not b.close:
        return
    o = g.o
    k = [i for i in range(len(o) // 4, len(o) // 2 + 1) if .56 < o[i, 0]]
    N2 = out_of(o)
    much = .16 if v.used == "worked" else .30
    for q, d in enumerate(g.lids[:3]):
        G = np.array([[(-(d + w), *o[i]) for w in np.linspace(-.16, .16, 9)] for i in k[::-1]])
        N = np.array([[(0, *N2[i])] * 9 for i in k[::-1]])
        b.crust(G, N, much, .0012, 11 + q, .05, lambda u, w: (1 - u) ** .7 * (1 - abs(2 * w - 1)), "stain_dark", name="OIL STREAK", run=5.0)


def litres(v):
    """About what it holds: 95 % of its outline times its length."""
    g = shape(v)
    return round(area(g.o) * (g.c - g.a + .20) * .95 * 1000, -2)


def high(v):
    g = shape(v)
    return g.top + .07


def letters(v):
    """The name goes on the tank's side, clear of the band and of the slanting colour."""
    g = shape(v)
    a, c = (g.a + .12, g.slash(g.zm + .30) - .12) if v.livery == "slash" else (g.a + .15, g.c - .15)
    lo, hi = (g.zm + .15, g.zm + .47) if v.livery == "band" else (g.zm - .20, g.zm + .42)
    return [["side", -c, -a, lo, hi, 0.0]] if v.style == "flat" else [["side", -c, -a, g.zm - .12, g.zm + .28, 0.0]]


def usual(own):
    return {**REAR, "left": ("fuel_cabinet",)} if own.get("works", "rear") == "side" else dict(REAR)


def _ready(key, label, cab, tank, second, works, livery, finish="paint", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": tank, "vessel": tank, "second": second, "works": works, **more}, {"livery": livery, "finish": finish})


READY = (
    _ready("red_white", "Red, slanting to white at the rear", "RAL 3020", "RAL 3020", "RAL 9010", "RAL 3020", "slash", frame="RAL 7016"),
    _ready("white_band", "White with an orange band", "RAL 9016", "RAL 9016", "RAL 2004", "RAL 9016", "band", frame="RAL 7016"),
    _ready("blue", "All blue", "RAL 5010", "RAL 5010", "RAL 9010", "RAL 5010", "plain", frame="RAL 7021"),
    _ready("green_yellow", "Green, slanting to yellow", "RAL 6029", "RAL 6029", "RAL 1018", "RAL 6029", "slash", frame="RAL 7021"),
    _ready("yellow_red", "Yellow with a red band", "RAL 1023", "RAL 1023", "RAL 3020", "RAL 1023", "band", frame="RAL 7043"),
    _ready("alu_blue", "Bare aluminium, blue panel and cab", "RAL 5002", "RAL 9010", "RAL 9010", "RAL 5002", "plain", "bright", frame="RAL 7021"),
    _ready("grey", "Dark grey, silver at the rear", "RAL 7016", "RAL 7016", "RAL 9006", "RAL 7016", "slash", frame="RAL 7021"),
)

O = Option
MODULE = Body("tank_fuel", "Tank for fuel", make, weight=0, version=2, hangs=WORKS, length=(4.6, 8.8, .05, 6.6), high=high, gives=("closed", "tank", "fuel"), usual=usual, letters=letters, ready=READY,
              painted={"vessel": "Tank", "second": "Second colour", "works": "Panel and cabinet"},
              fields=(Field("style", "Shape", (O("flat", "Low and wide", 6), O("oval", "Oval", 4))),
                      Field("finish", "Outside", (O("paint", "Painted", 7), O("bright", "Bare aluminium", 3))),
                      Field("livery", "Tank's paint", (O("slash", "Two colours, slanting", 5), O("plain", "One colour", 5), O("band", "A band along it", 4))),
                      Field("works", "Pump and hoses", (O("rear", "In a cabinet at the rear", 7), O("side", "At the side, for filling stations", 4))),
                      Field("reels", "Hose reels", (O("two", "Two", 6), O("one", "One", 4))),
                      Field("rooms", "Compartments", (O("auto", "As its length asks", 9), O("1", "1", 0), O("2", "2", 0), O("3", "3", 0), O("4", "4", 0), O("5", "5", 0))),
                      Field("goods", "Danger signs", (O("diesel", "Diesel, heating oil (30 / 1202)", 7), O("petrol", "Petrol (33 / 1203)", 3), O("none", "None", 1))),
                      Field("apron", "Along its foot", (O("panel", "A painted panel", 7), O("rail", "A rail", 3))),
                      Field("tubes", "Tubes for hoses", (O("yes", "Both sides", 5), O("no", "None", 4))),
                      Field("boxes", "Extinguishers behind the cab", (O("yes", "Yes", 7), O("no", "No", 3))),
                      Field("ladder", "Ladder", (O("front", "Behind the cab", 6), O("rear", "At the rear, without a cabinet there", 4))),
                      Field("lids", "Lids and doors", (O("shut", "Shut", 9), O("work", "Cabinet open", 0), O("open", "Lids and cabinet open", 0))),
                      Field("rail", "Rail on top", (O("down", "Folded down", 9), O("up", "Up", 0))),
                      Field("used", "Streaks below the lids", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 1)))),
              mass=lambda v: .75 + .27 * v.bed, asks=("bed",), least=lambda v: 6.0)
