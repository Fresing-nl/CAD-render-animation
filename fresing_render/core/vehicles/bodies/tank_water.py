"""The water tanker for sites and roads (0883i, made again in 0894e): a painted tank with steel hoops, pump and couplings on a platform behind it, fan nozzles or a spray bar,
a water gun, suction hoses in racks along the sides. Sizes and links: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)`` as in ``_special``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ._special import loft
from ..truck_frame import Body, Field, Option
from ._special import REAR, SUB, bar
from ._vessel import area, out_of, section, top_at, two_coloured, wide_at, within, zones
from ._works import math, np, rect

SIZES = {"round": (1.96, 1.92, 2.0), "oval": (2.44, 1.55, 2.45)}
Z0, DECK = SUB + .10, .92                                                      # the platform behind the tank


def shape(v):
    W, H, e = SIZES[v.style]
    g = SimpleNamespace(L=v.length, W=W, H=H, z1=Z0 + H, zm=Z0 + H / 2, a=.34, c=v.length - DECK - .20)
    g.o = section("oval", W, Z0, H, v.pick(96, 40, 16), e)
    n = max(2, round((g.c - g.a) / 1.15))
    g.hoops = [g.a + .16 + (g.c - g.a - .32) * k / n for k in range(n + 1)]
    g.lids = [(g.hoops[k] + g.hoops[k + 1]) / 2 for k in ((n // 2,) if g.c - g.a < 4.2 else (0, n - 1))]
    g.half = g.a + .5 * (g.c - g.a)
    g.walk = g.z1 + .075
    g.gun = {"front": (g.a + .30, 0.0, g.z1), "rear": (g.L - .50, .0, SUB + 1.62)}.get(v.gun)
    return g


def vessel(b, v, g):
    band = [(g.zm - .06, g.zm + .20)] if v.livery == "band" else ()
    slash = lambda z: g.half + (g.zm - z) * .5                                         # noqa: E731
    field = [("", lambda z: g.a, slash), (" STRIPE", slash, lambda z: g.c)] if v.livery == "slash" else None
    b.hull("TANK", "body", g.o, g.a, g.c, .17, field=field, bands=band)
    for d in g.hoops:
        if b.near:                                                                # a bent channel welded on its two edges
            P, N = np.column_stack([np.full(len(g.o), -d), g.o]), np.column_stack([np.zeros(len(g.o)), out_of(g.o)])

            b.add(bar("TANK HOOP", "body", P, [(-.004, -.034), (.026, -.026), (.030, -.020), (.030, .020), (.026, .026), (-.004, .034)] if b.close else [(-.004, -.034), (.030, -.024), (.030, .024), (-.004, .034)], N, closed=True, angle=30))
    if b.close:
        for d in np.linspace(g.a, g.c, 4)[1:-1]:
            b.ring("TANK WELD", "body", d + .2, g.o[::2], .003, .014)
        on = (lambda x, z: -x > slash(z)) if field else (lambda x, z: (z > band[0][0]) & (z < band[0][1])) if band else None
        if on:
            b.out = two_coloured(b.out, "TANK WELD", on)
    for d in np.linspace(g.a + .30, g.c - .30, max(3, round((g.c - g.a) / 1.4))):
        b.saddle(d, g.o, "chassis", .16, .40)


def on_top(b, v, g):
    z, up = g.z1 - .012, v.rail == "up"
    for k, d in enumerate(g.lids):
        b.swing_lid(float(d), 0, z, k + 1, .27, .12, "galv", v.lids == "open", 6)
    b.lathe("BREATHER", "galv", [(0, .23), (.06, .22), (.085, .18), (.085, .15), (.035, .14), (.035, -.03), (0, -.03)], (g.lids[-1] + .52, .0, z), "z", 16)
    if b.near:                                                                          # what fills it from a standpipe: up the side, over the edge, into the top
        q = g.hoops[1] + .22
        w = wide_at(g.o, g.zm) + .075
        if w > 1.20:                                                                    # no room beside a broad tank: up between cab and tank
            b.pipe_run("FILL PIPE", "galv", [(.09, .62, SUB + .16), (.09, .62, g.z1 + .02), (g.a + .30, .62, g.z1 + .02), (g.a + .30, .62, g.z1 - .16)], .038, .16, (.10,))
            b.camlock((.09, .62, SUB + .13), (0, 0, -1), .046, "steel", "alu")
        else:
            b.pipe_run("FILL PIPE", "galv", [(q, w, SUB + .20), (q, w, g.zm + .25), (q, .55, g.z1 + .10), (q, .20, g.z1 + .10), (q, .20, g.z1 - .06)], .038, .22, (.10,))
            b.camlock((q, w, SUB + .17), (0, 0, -1), .046, "steel", "alu")
            for zz in (g.zm - .25, g.zm + .16):
                b.box("PIPE CLIP", "galv", (q - .05, q + .05), (wide_at(g.o, zz) - .02, w + .044), (zz - .015, zz + .015), .004)
    y0, y1 = .36, .70
    b.grating((g.a + .10, g.c + .02), (y0, y1), g.walk)
    if b.near:
        for d in np.arange(g.a + .22, g.c, .85):
            for y in (y0 + .02, y1 - .02):
                b.box("WALKWAY FOOT", "galv", (d - .02, d + .02), (y - .004, y + .004), (top_at(g.o, y) - .02, g.walk - .02), 0)
    b.folding_rail(g.a + .20, g.c - .08, y1 - .02, g.walk + .02, up, 1.0, "galv", 84.0)
    if g.gun:
        gun(b, v, g)


def gun(b, v, g):
    d, y, z = g.gun
    if v.gun == "rear":                                                             # on a post over the platform
        b.pipe("GUN POST", "galv", [(d, y, SUB), (d, y, z)], .050, 14)
        b.lathe("GUN FOOT", "galv", [(0, 0), (.12, 0), (.12, .012), (0, .012)], (d, y, SUB), "z", 16)
        for s in (-1, 1) if b.near else ():
            b.beam("GUN STAY", "galv", (d, y + s * .02, z - .35), (g.c + .30, y + s * .30, SUB + .05), .04, .04, .004)
    elif b.near:                                                                    # its water comes along the tank's top from the pump
        q = SUB + .66
        b.pipe_run("GUN FEED", "galv", [(d, y - .02, z + .035), (d, -.37, z + .035), (g.c + .10, -.37, z + .035), (g.c + .20, -.37, z - .06), (g.c + .20, -.32, q + .16), (g.c + .20, -.30, q), (g.c + .56, -.30, q)], .034, .10, (.03, .5))
        for e in np.arange(d + .6, g.c - .1, 1.1):
            b.box("PIPE CLIP", "galv", (e - .02, e + .02), (-.42, -.32), (z - .03, z + .008), .004)
    b.lathe("GUN FLANGE", "galv", [(0, -.02), (.095, -.02), (.095, .022), (.055, .026), (.055, .05), (0, .05)], (d, y, z), "z", 20)
    with b.move("water_gun", (d, y, z + .05), "z", 360.0, 0.0):
        b.lathe("GUN SWIVEL", "red_hose", [(0, .05), (.066, .05), (.066, .12), (.05, .13), (0, .13)], (d, y, z), "z", 18)
        b.pipe("GUN PIPE", "red_hose", [(d, y, z + .12), (d, y, z + .20), (d + .10, y + .10, z + .27), (d + .02, y + .17, z + .32)], .042, 14, bend=.09)
        out = 1 if v.gun == "rear" else -1
        with b.move("water_gun_tilt", (d, y + .17, z + .32), "y", 70.0, 0.0):
            p = lambda t, h=0.0: (d + out * t, y + .17 * (1 - min(max(t, 0) / .16, 1)), z + .32 + .16 * t + h)                             # noqa: E731
            b.lathe("GUN JOINT", "steel", [(0, -.06), (.055, -.06), (.055, .06), (0, .06)], (d, y + .17, z + .32), "y", 16)
            b.pipe("GUN BARREL", "red_hose", [p(0), p(.16), p(.46)], (.044, .044, .038), 14)
            b.pipe("GUN NOZZLE", "black", [p(.44), p(.48), p(.62), p(.66)], (.044, .044, .028, .034), 14)
            if b.near:
                b.pipe("GUN HANDLE", "black", [p(.02, .05), p(-.20, .10), p(-.34, .10)], .011, 8, bend=.06)
                b.dial(p(.10, .075), (0, 0, 1), .028, .6)


# --------------------------------------------------------------------------------------------- behind the tank
def platform(b, v, g):
    d0, d1, z = g.c + .22, g.L - .05, SUB
    b.box("PLATFORM", "body", (d0, d1), (-1.20, 1.20), (z - .055, z), .006)
    b.chequer((d0 + .02, d1 - .02), (-1.18, 1.18), z + .0004, "body", pitch=.052)
    b.beam("PLATFORM BEAM", "chassis", (g.c - .3, .425, SUB - .105), (d1 - .02, .425, SUB - .105), .07, .09, .004, both=True)
    b.box("REAR BEAM", "body", (d1, d1 + .035), (-1.20, 1.20), (z - .13, z + .004), .010, 2)
    b.tape_rear(d1 + .036, .42, 1.17, z - .06, .05)
    b.end_lamps(d1 + .036, 1.12, z + .20)
    for s in (1, -1):
        b.box("LAMP POST", "body", (d1 - .01, d1 + .02), tuple(sorted((s * 1.10, s * 1.14))), (z - .02, z + .24), 0) if b.near else None
    # the pump with its hydraulic motor, the strainer before it, one inlet to each side
    p = (d0 + .36, -.02, z + .30)
    b.pump(p, (0, 1, 0), .17, "body", ports=False)
    b.pipe("PUMP MOTOR", "black", [(p[0], p[1] - .24, p[2]), (p[0], p[1] - .46, p[2])], .070, 16)
    b.lathe("PUMP BELL", "castiron", [(0, .24), (.09, .24), (.13, .30), (.13, .33), (0, .33)], p, (0, -1, 0), 18) if b.near else None
    b.box("PUMP FOOT", "body", (p[0] - .15, p[0] + .15), (p[1] - .22, p[1] + .12), (z, z + .13), .006)
    b.pipe_run("SUCTION PIPE", "galv", [(p[0], p[1] + .14, p[2]), (p[0], .56, p[2]), (p[0], .92, p[2])], .060, .1, (.45, .8))
    b.lathe("STRAINER", "body", [(0, -.18), (.11, -.18), (.125, -.165), (.11, -.15), (.11, .15), (.125, .165), (.11, .19), (0, .19)], (p[0], .52, p[2]), "z", 22)
    b.camlock((p[0], .95, p[2]), (0, 1, 0), .066, "alu", "alu")
    b.pipe_run("TANK PIPE", "galv", [(g.c + .05, .52, z + .52), (p[0] - .02, .52, z + .52), (p[0], .52, z + .45)], .055, .10, (.4,))
    b.pipe_run("PRESSURE PIPE", "galv", [(p[0], p[1], p[2] + .15), (p[0], p[1], z + .66), (p[0], -.62, z + .66), (p[0] + .16, -.62, z + .66), (p[0] + .16, -.62, z - .30)], .046, .12, (.12, .45))
    b.tap((p[0], -.34, z + .66), (0, 1, 0), .044, "red_hose")
    b.tap((p[0] + .16, -.62, z + .40), (0, 0, 1), .044, "red_hose")
    b.dial((p[0] + .02, -.12, z + .77), (-1, 0, .25), .055, .55)
    if b.near:
        b.pipe("GAUGE STEM", "brass", [(p[0], -.12, z + .70), (p[0], -.12, z + .77)], .010, 6)
        for w, m in ((.018, "rubber"), (-.018, "rubber")):
            b.hose([(p[0] + .05, p[1] - .42, p[2] + .05), (p[0] + .12, p[1] - .50 + w, p[2] - .10), (p[0] - .10, -.50 + w, z + .05), (d0 + .02, -.48 + w, z - .02)], .013, m, 6)
    # the water level in a clear tube with a red ball
    y = -.72 if v.style == "oval" else -.55
    x = g.c + .12
    b.pipe("LEVEL TUBE", "clear", [(x + .12, y, Z0 + .22), (x + .12, y, g.z1 - .28)], .018, 10)
    if b.near:
        b.lathe("LEVEL BALL", "red_hose", [(0, -.015), (.010, -.010), (.015, 0), (.010, .010), (0, .015)], (x + .12, y, g.zm + .15), "z", 10)
        for zz in (Z0 + .22, g.z1 - .28):
            b.pipe("LEVEL ELBOW", "brass", [(g.c + .02, y * .9, zz), (x + .12, y, zz)], .014, 8)
            b.lathe("LEVEL NUT", "brass", [(0, -.03), (.026, -.03), (.026, .03), (0, .03)], (x + .12, y, zz), "z", 6)
    # what the water leaves by
    zb = -.36 if v.spray == "fans" else -.30
    if v.spray == "fans":
        b.pipe_run("SPRAY PIPE", "galv", [(p[0] + .16, -.62, zb), (d1 - .12, -.62, zb), (d1 - .12, .62, zb)], .046, .12)
        for s in (1, -1):                                                        # a duck's bill: the pipe pressed flat and turned up at its end
            b.pipe_run("SPRAY PIPE", "galv", [(d1 - .12, s * .37, zb), (d1 - .01, s * .37, zb)], .040, .08)
            c = (d1 + .0, s * .37, zb)
            t = np.linspace(0, 2 * math.pi, 25 if b.close else 13)[:-1]                      # round where the pipe ends, wide and flat where the water leaves
            b.add(loft("FAN NOZZLE", "red_hose", np.array([[(-(c[0] - .03 + .24 * u), c[1] + (.047 + .055 * u) * math.cos(a), zb - .03 * u + (.047 - .036 * u) * math.sin(a)) for a in t] for u in np.linspace(0, 1, 6)]), True, 50))
            b.lathe("FAN FLANGE", "steel", [(0, -.012), (.068, -.012), (.068, .012), (0, .012)], (c[0] - .03, c[1], zb), "x", 18)
    elif v.spray == "bar":
        b.pipe_run("SPRAY PIPE", "galv", [(p[0] + .16, -.62, zb), (d1 - .03, -.62, zb), (d1 - .03, -.10, zb)], .046, .12)
        b.pipe("SPRAY BAR", "galv", [(d1 - .03, -1.20, zb), (d1 - .03, 1.20, zb)], .046, 16)
        for y in np.linspace(-1.14, 1.14, 20 if b.close else 10) if b.near else ():
            b.lathe("SPRAY NOZZLE", "brass", [(0, .075), (.007, .075), (.018, .055), (.018, .03), (.010, .025), (.010, 0), (0, 0)], (d1 - .03, y, zb - .040), (0, 0, -1), 8)
        for y in (1.20, -1.20):
            b.lathe("BAR CAP", "steel", [(0, -.01), (.052, -.01), (.052, .03), (0, .03)], (d1 - .03, y, zb), (0, 1 if y > 0 else -1, 0), 12)
    for y in (.62, -.80) if b.near and v.spray != "none" else ():
        b.beam("SPRAY STAY", "chassis", (d1 - .10, y, z - .05), (d1 - .07, y, zb), .045, .012, 0)
    # the hand hose on its reel, the box with the switches
    if v.reel == "yes":
        c = (p[0] + .04, -.62, z + 1.02)
        b.hose_drum(c, .27, .42, .036, .82, "y", "red_hose", "galv", "hose_reel")
        for s in (1, -1):
            q = c[1] + s * .275
            b.sheet("REEL STAND", "body", [(c[0] - .23, z), (c[0] + .21, z), (c[0] + .045, c[2] + .06), (c[0] - .045, c[2] + .06)], "side", q - .004, q + .004, holes=[[(c[0] - .17, z + .06), (c[0] + .15, z + .06), (c[0] + .05, z + .62), (c[0] - .05, z + .62)]])
        b.hose([(c[0] + .22, -.56, c[2] + .10), (c[0] + .34, -.44, c[2] - .14), (c[0] + .33, -.36, z + .62), (c[0] + .27, -.30, z + .50)], .017, "red_hose", 8)
        b.gun((c[0] + .25, -.29, z + .46), (.3, .0, -1))
    n0 = len(b.out)
    b.push_buttons(d1 - .10, -.98, z + .92, "-x", 3, 2, "panel_grey")
    for p_ in b.out[n0:]:
        p_.node = "body"
    if b.near:
        b.box("PANEL POST", "body", (d1 - .16, d1 - .12), (-1.0, -.96), (z, z + .84), .004)
    b.cone(d1 - .24, 1.0, z, .50, 3)


@within
def make(b, v):
    g = shape(v)
    b.keep = ("TANK HOOP", "SADDLE", "LID", "LID NECK", "SUCTION HOSE", "HOSE TRAY", "PUMP", "GUN BARREL", "GUN PIPE", "GUN NOZZLE", "HAND RAIL", "RAIL POST", "GRATING EDGE", "FAN PLATE") if b.near else ()
    b.subframe(.05, g.c)
    vessel(b, v, g)
    on_top(b, v, g)
    if v.racks == "yes":
        b.hose_rack(g.a + .06, g.c - .04)
    platform(b, v, g)
    y = .53
    b.ladder(g.c + .30, y, SUB, g.walk + .02, .36, "rear", "galv", off=-.02)
    if b.near:
        for q in (y - .18, y + .18):
            b.pipe("LADDER GRIP", "galv", [(g.c + .30, q, g.walk), (g.c + .30, q, g.walk + .16), (g.c + .02, q, g.walk + .16), (g.c + .02, q, g.walk - .03)], .015, 8, bend=.06)
    ys, zs = (1.215, SUB + .02)
    if v.racks != "yes":
        b.box("SIDE RAIL", "chassis", (g.a, g.c), (1.17, 1.21), (zs - .05, zs + .05), .008, both=True)
        for d in np.linspace(g.a + .2, g.c - .2, max(3, round((g.c - g.a) / 1.2))) if b.near else ():
            b.beam("SIDE RAIL STAY", "chassis", (d, .46, zs), (d, 1.175, zs), .05, .040, .004, both=True)
        b.side_markers(1.21, zs, g.a + .35, g.c - .35)
        b.tape(g.a + .05, g.c - .05, 1.2115, zs, .05)
    else:
        b.side_markers(1.2405, SUB + .06, g.a + .40, g.c - .40)
        b.tape(g.a + .05, g.c - .05, 1.2415, SUB + .055, .045)
    if v.used != "new":
        worn(b, v, g)
    b.boxes = [((g.c - g.a, g.W * .94, g.H * .9), (-(g.a + g.c) / 2, 0, g.zm)), ((DECK, 1.9, .75), (-(g.L - DECK / 2), 0, SUB + .40))]            # the tank, and the pump's platform
    b.logo = [(s, -(g.a + g.c) / 2, g.zm + .1, .6 * (g.c - g.a), .32 * g.H, g.W / 2 + .002) for s in (1, -1)]
    return zones(b.done(1), [("TANK STRIPE", 5), ("TANK END STRIPE", 5), ("TANK WELD STRIPE", 5), ("TANK HOOP", 5 if v.hoops == "second" else 4), ("TANK", 4), ("", 6)])


def worn(b, v, g):
    """Rust that runs from the hoops' welds, white lime under the lids' rims."""
    o, N2, m = g.o, out_of(g.o), len(g.o)
    side = [k for k in range(m // 2) if Z0 + .12 < o[k, 1] < g.z1 - .30][::-1]
    much = .10 if v.used == "worked" else .26
    for q, d in enumerate(g.hoops[1::2]):
        for s in (1, -1):
            G = np.array([[(-(d + w), s * o[k, 0], o[k, 1]) for w in np.linspace(.035, .17, 7)] for k in side])
            N = np.array([[(0, s * N2[k, 0], N2[k, 1])] * 7 for k in side])
            b.runs(G, N, min(1.0, much * 3), 5 + q + s, lambda w: (1 - w) ** 1.5, "rust", name="RUST RUN", width=.018)
    top = [k for k in range(m // 4, m // 2 + 1) if o[k, 0] < .9]
    for q, d in enumerate(g.lids):
        G = np.array([[(-(d + w), o[k, 0], o[k, 1]) for w in np.linspace(-.2, .2, 9)] for k in top[::-1]])
        N = np.array([[(0, *N2[k])] * 9 for k in top[::-1]])
        b.runs(G, N, much + .2, 31 + q, lambda w: (1 - abs(2 * w - 1)) ** .5, "lime", name="LIME RUN", width=.02)


def litres(v):
    g = shape(v)
    return round(area(g.o) * (g.c - g.a + .22) * .95 * 1000, -2)


def beside(own):
    """The pump platform's beams and pressure pipe must clear the side boxes and their brackets."""
    return ((own["length"] - DECK - .20 - .30, own["length"]),)


def high(v):
    g = shape(v)
    top = max(g.walk + .17, g.z1 + .20)
    return max(top, g.gun[2] + (.64 if v.gun == "rear" else .47)) if g.gun else top


def letters(v):
    g = shape(v)
    a, c = (g.a + .1, g.half - .1) if v.livery == "slash" else (g.a + .1, g.c - .1)
    lo, hi = (g.zm - .055, g.zm + .195) if v.livery == "band" else (g.zm - .12, g.zm + .28)
    return [["side", -c, -a, lo, hi, 0.0]]


def _ready(key, label, cab, tank, second, works, livery, hoops="tank", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": tank, "vessel": tank, "second": second, "works": works, **more}, {"livery": livery, "hoops": hoops})


READY = (
    _ready("white_blue", "White, blue band", "RAL 9010", "RAL 9010", "RAL 5015", "RAL 5015", "band", frame="RAL 7021"),
    _ready("red", "All red", "RAL 3000", "RAL 3000", "RAL 9010", "RAL 3000", "plain", frame="RAL 7021"),
    _ready("orange_white", "Orange, slanting to white", "RAL 2011", "RAL 2011", "RAL 9010", "RAL 2011", "slash", frame="RAL 7043"),
    _ready("green_light", "Green, light green hoops", "RAL 6018", "RAL 6029", "RAL 6018", "RAL 6029", "plain", "second", frame="RAL 7021"),
    _ready("yellow_black", "Yellow, black hoops", "RAL 1023", "RAL 1023", "RAL 9005", "RAL 9005", "plain", "second", frame="RAL 9005"),
    _ready("blue", "Blue, white band", "RAL 5010", "RAL 5010", "RAL 9010", "RAL 5010", "band", frame="RAL 7021"),
)

O = Option
MODULE = Body("tank_water", "Tank for water", make, weight=1, version=2, hangs=.30, beside=beside, length=(3.8, 7.6, .05, 5.0), high=high, gives=("closed", "tank"), usual=REAR, letters=letters, ready=READY,
              painted={"vessel": "Tank", "second": "Second colour", "works": "Platform and racks"},
              fields=(Field("style", "Shape", (O("round", "Round", 6), O("oval", "Oval", 5))),
                      Field("livery", "Tank's paint", (O("plain", "One colour", 6), O("band", "A band along it", 4), O("slash", "Two colours, slanting", 2))),
                      Field("hoops", "Hoops round it", (O("tank", "The tank's colour", 7), O("second", "The second colour", 3))),
                      Field("gun", "Water gun", (O("front", "On the tank, behind the cab", 5), O("rear", "On a post at the rear", 3), O("none", "None", 4))),
                      Field("spray", "Sprays the road", (O("fans", "With two fan nozzles", 6), O("bar", "With a bar of nozzles", 5), O("none", "Not", 1))),
                      Field("reel", "Hand hose on a reel", (O("yes", "Yes", 6), O("no", "No", 4))),
                      Field("racks", "Suction hoses along the sides", (O("yes", "Yes", 6), O("no", "No", 4))),
                      Field("lids", "Lids", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("rail", "Rail on top", (O("down", "Folded down", 9), O("up", "Up", 0))),
                      Field("used", "Rust and lime", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2)))),
              mass=lambda v: .9 + .30 * v.bed, asks=("bed",), least=lambda v: 5.0)

