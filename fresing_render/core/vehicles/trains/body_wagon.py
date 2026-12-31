"""The frame of a container wagon (task 0905b): two welded beams that are deeper between the bogies, cross beams, pins that fold up under a container's corners, the brake's
tanks, valve and rods, steps and handles, its lettering. x = 0 the middle, z = 0 the rail. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import itertools

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..train_frame import Bay, Body
from ..trains_plain.wagons import ASKS, OVER, W
from ._kit import sized
from ._look import LIMITS, Look, drawn
from .gear_goods import along

C = "body"


@drawn
def containers(v):
    s = Look(v, LIMITS["body"], 0, drop=("BOLT",))
    L, z, w = v.length / 2, v.floor, v.wide / 2
    Y, mid = w - .235, (v.front_x + v.rear_x) / 2                 # the beams stand in from the edge, the pins' brackets reach out to it
    a, b = v.low / 2 + .10, max(0.0, v.low / 2 - 1.65)
    deep = .74 if b > .3 else .27
    low = [(-L, z - .27), (L, z - .27)]                            # the lower edge: down in one long bend behind each bogie
    if b > .3:
        n = v.pick(12, 5, 2)
        bend = [(b + (a - b) * t, z - .27 - (deep - .27) * (1 + np.cos(np.pi * t)) / 2) for t in np.linspace(0, 1, n)]
        low[1:1] = [(mid - x, h) for x, h in bend[::-1]] + [(mid + x, h) for x, h in bend]
    s.boxes.append(((2 * L, 2 * w - .2, .3), (0, 0, z - .15)))
    if not v.near:
        s.both(M.slab("LONG BEAM", C, [*low, (L, z), (-L, z)], SIDE, Y - .06, Y + .06, 0))
        n = max(2, round(2 * L / 6))
        for x in np.linspace(-L + .06, L - .06, n + 1):
            s.box("CROSS BEAM", C, (x - .05, x + .05), (-Y, Y), (z - .2, z - .03), 0, 0)
        for px, k in ((v.front_x, 1), (v.rear_x, -1)):
            if k * px <= L - .5:
                s.box("CORNER POLE", "tap_yellow", tuple(sorted((k * (L - .035), k * (L - .005)))), tuple(sorted((-k * (w - .045), -k * (w - .015)))), (.50, z + .88), 0, 0)
        return s.ready()
    r = v.pick(.003, 0, 0)
    s.both(M.slab("LONG BEAM", C, [*low, (L, z), (-L, z)], SIDE, Y - .006, Y + .006, 0), along(low, Y, .16, .016, "BEAM FLANGE", C), along([(-L, z - .008), (L, z - .008)], Y, .16, .016, "BEAM FLANGE", C))
    under = lambda x: float(np.interp(x, *np.array(low).T))                                                          # noqa: E731
    ribs = np.linspace(-L + .55, L - .55, max(3, round(2 * L / 1.45)))
    for x in ribs:                                                 # stiffeners on the web
        s.both(M.slab("BEAM RIB", C, rect(x - .005, under(x) + .008, x + .005, z - .016, 0), SIDE, Y + .006, Y + .074, 0))
    # ---- cross beams, a long one in the middle of the ends, diagonals over the bogies
    for x in np.linspace(-L + 1.2, L - 1.2, max(3, round(2 * L / 1.9))):
        s.put(M.slab("CROSS BEAM", C, rect(x - .005, z - .25, x + .005, z - .06, 0), SIDE, -Y, Y, 0), *[M.slab("CROSS BEAM", C, rect(x - .05, h - .005, x + .05, h + .005, 0), SIDE, -Y, Y, 0) for h in (z - .25, z - .06)])
    for px, k in ((v.front_x, 1), (v.rear_x, -1)):
        e = k * L
        s.put(M.slab("END BEAM", C, rect(-w + .03, z - .33, w - .03, z - .002, .012, 2), FRONT, min(e, e - k * .014), max(e, e - k * .014), r, seg=1), M.slab("END BEAM", C, rect(min(e, e - k * .13), -w + .03, max(e, e - k * .13), w - .03, 0), TOP, z - .018, z - .002, r, seg=1),
              M.slab("END BEAM", C, rect(min(e, e - k * .13), -w + .03, max(e, e - k * .13), w - .03, 0), TOP, z - .33, z - .316, r, seg=1))
        if k * px > L - .5:                                        # (half a wagon: here it rests on the bogie it shares)
            continue
        s.put(M.slab("BOLSTER", C, [(-Y, z - .26), (Y, z - .26), (Y, z - .03), (-Y, z - .03)], FRONT, px - .20, px + .20, r, seg=1), revolve("CENTRE PLATE", "greased", [(0, .905), (.18, .905), (.19, z - .24), (0, z - .24)], v.pick(28, 14, 6), "z").moved(t=(px, 0, 0)))
        s.both(*[tube("FRAME DIAGONAL", C, [(px + k * .20, .18, z - .14), (e - k * .10, Y * .80, z - .14)], .045, v.pick(10, 6, 4))])
        # a step and two handles at the corner a shunter gets on at, on the left as one leaves the wagon; a lamp's bracket at the other corner
        y = -k * (w - .13)
        s.put(*steps(v, e - k * .42, y, z, C))
        s.put(tube("CORNER POLE", "tap_yellow", [(e - k * .02, -k * (w - .03), .50), (e - k * .02, -k * (w - .03), z + .78), (e - k * .02, -k * (w - .055), z + .86), (e - k * .02, -k * (w - .16), z + .88)], .014, v.pick(9, 5, 4), spline=2))
        for sgn in (1, -1):                                         # the bar a shunter holds under the buffer
            s.put(tube("BUFFER BAR", "black", [(e - k * .03, sgn * .66, z - .31), (e + k * .10, sgn * .66, z - .43), (e + k * .10, sgn * 1.12, z - .43), (e - k * .03, sgn * 1.12, z - .31)], .014, v.pick(9, 5, 4)))
            s.put(M.slab("LAMP BRACKET", C, rect(sgn * 1.17 - .035, z - .20, sgn * 1.17 + .035, z + .06, .006, 1), FRONT, min(e, e + k * .008), max(e, e + k * .008), 0))
    pins(s, v, L, w, Y, z, r)
    brake(s, v, L, w, Y, z, mid, b, under)
    lettering(s, v, L, w, Y, z, mid, b, under, ribs)
    return s.ready()


def steps(v, x, y, z, mat):
    """Two treads of open grating in a bent flat bar, a handle above them."""
    o = y / abs(y)
    out = []
    for h in (.42, .74):
        out += [M.slab("STEP", mat, rect(x - .19, h - .035, x + .19, h, 0), SIDE, y + e - .005, y + e + .005, 0) for e in (-.13, .13)] + [M.slab("STEP", mat, rect(x - .19, y - .125, x + .19, y + .125, .008, 1), TOP, h - .016, h - .006, 0)]
        if v.close:
            out += [M.slab("STEP BAR", "galv", rect(x + q - .004, y - .12, x + q + .004, y + .12, 0), TOP, h - .006, h + .003, 0) for q in np.linspace(-.165, .165, 10)]
    out += [M.slab("STEP SIDE", mat, rect(x + e - .008, .385, x + e + .008, z - .25, 0), SIDE, y - .035, y + .035, 0) for e in (-.19, .19)]
    return out + [tube("STEP HANDLE", "tap_yellow", [(x - .19, y + o * .02, z - .22), (x - .19, y + o * .075, z - .20), (x - .19, y + o * .075, z - .02), (x - .19, y - o * .01, z)], .012, v.pick(9, 5, 4))]


UNITS = ((6.058, .1025), (9.125, .102), (12.192, .1035), (13.716, .8655))          # a container's length, and from its end to the middle of the holes in its feet


def corners(room: float) -> list:
    """Where along a deck of this length (0 = its middle) containers can have their feet: every row of them that fits, together in the middle as ``train_space`` stands them."""
    got = set()
    for n in range(1, int(room / UNITS[0][0]) + 1):
        for row in itertools.product(UNITS, repeat=n):
            x = (sum(q[0] for q in row) + .076 * (n - 1)) / 2
            if 2 * x <= room + 1e-6:
                for long, hole in row:
                    got |= {x - hole, x - long + hole}
                    x -= long + .076
    out = []
    for x in sorted(got):
        if not out or x - out[-1] > .02:
            out.append(x)
    return out


def brackets(L) -> list:
    """[(from, to, the pins on it)] along the beams; two pins close together share a bracket."""
    rows = []
    for x in corners(2 * L + .15):
        if rows and x - rows[-1][-1] < .33:
            rows[-1].append(x)
        else:
            rows.append([x])
    return [(max(row[0] - .15, -L + .01), min(row[-1] + .15, L - .01), row) for row in rows]


def pins(s, v, L, w, Y, z, r):
    """Brackets on the beams with a plate and a pin that folds away, wherever a container's feet may stand."""
    for a, b, row in brackets(L):
        s.both(M.slab("PIN BRACKET", C, rect(a, Y + .06, b, w - .01, .012, 1), TOP, z - .016, z, r, seg=1),
               *[M.slab("PIN BRACKET", C, [(Y + .07, z - .19), (Y + .10, z - .19), (w - .02, z - .05), (w - .02, z - .016), (Y + .07, z - .016)], FRONT, x - .006, x + .006, 0) for x in (a + .025, b - .025)],
               tube("PIN HINGE", "castiron", [(a + .01, w - .040, z - .050), (b - .01, w - .040, z - .050)], .013, v.pick(9, 5, 4)))
        for x in row:
            s.both(M.slab("CONTAINER PIN", "castiron", rounded([(x - .085, z - .112), (x + .085, z - .112), (x + .085, z - .052), (x - .085, z - .052)], .012, 2), SIDE, w - .075, w - .010, r, seg=1))


def brake(s, v, L, w, Y, z, mid, b, under):
    """What hangs between the beams: the main pipe from end to end, two tanks, the valve, the cylinder and its rods, the levers and the handwheel at the side."""
    n = v.pick(10, 6, 4)
    s.put(tube("MAIN PIPE", C, [(-L + .02, .30, z - .30), (-L + .5, .42, z - .22), (mid, .42, z - .22), (L - .5, .42, z - .22), (L - .02, .30, z - .30)], .020, n))
    if b < 1.2:
        return
    x = mid + b * .30
    for x0, long, y, rr in ((x, 1.15, -.42, .165), (x - 1.65, .78, -.40, .13)):
        s.put(revolve("AIR TANK", "chassis", [(0, 0), (rr * .6, .012), (rr * .93, .05), (rr, .10), (rr, long - .10), (rr * .93, long - .05), (rr * .6, long - .012), (0, long)], v.pick(26, 14, 6), "x").moved(t=(x0, y, z - .30)))
        for e in (.22, .78):
            s.put(tube("TANK STRAP", C, [(x0 + long * e, y - rr - .004, z - .08), (x0 + long * e, y - rr - .004, z - .30), (x0 + long * e, y - .75 * rr, z - .30 - .72 * rr), (x0 + long * e, y, z - .304 - rr), (x0 + long * e, y + .75 * rr, z - .30 - .72 * rr), (x0 + long * e, y + rr + .004, z - .30),
                                             (x0 + long * e, y + rr + .004, z - .08)], .011, v.pick(6, 4, 3)))
    # the valve block with its pipes, the brake cylinder with the long rods to both bogies
    s.put(M.slab("BRAKE VALVE", "castiron", rounded([(x - 2.35, z - .46), (x - 2.02, z - .46), (x - 2.02, z - .16), (x - 2.35, z - .16)], .03, 3), SIDE, .30, .56, v.pick(.012, 0, 0)), revolve("BRAKE VALVE", "castiron", [(0, 0), (.09, 0), (.10, .02), (.10, .10), (.07, .13), (0, .13)], v.pick(20, 10, 6), "y").moved(t=(x - 2.18, .56, z - .30)),
          tube("VALVE PIPE", C, [(x - 2.18, .42, z - .22), (x - 2.18, .20, z - .30), (x - 1.9, -.30, z - .30), (x - 1.6, -.40, z - .30)], .012, n), tube("VALVE PIPE", C, [(x - 2.1, .30, z - .40), (x - .4, .10, z - .42), (x + .1, -.30, z - .36)], .012, n))
    c = mid - b * .35
    s.put(M.turned("BRAKE CYLINDER", "chassis", [(0, -.32), (.15, -.32), (.175, -.29), (.175, .24), (.195, .24), (.195, .27), (.12, .30), (.05, .34), (0, .34)], 26).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), (c, .10, z - .30)))
    for k, px in ((1, v.front_x), (-1, v.rear_x)):
        s.put(tube("BRAKE ROD", C, [(c + k * .40, -.06, z - .40), (px - k * 1.30, -.06, z - .46), (px - k * .305, 0, .70)], .016, v.pick(8, 5, 4)))
        s.put(M.slab("BRAKE LEVER", C, rounded([(c + k * .37, z - .50), (c + k * .45, z - .50), (c + k * .45, z - .12), (c + k * .37, z - .12)], .015, 2), SIDE, -.10, -.075, 0))
    # at both sides: the two change-over levers on their plate, the valve's pull wire, a handwheel
    for sgn in (1, -1):
        o = sgn * (Y + .080)
        h = z - .25
        q = mid + sgn * .9
        s.put(M.slab("LEVER PLATE", "black", rect(q - .16, h - .10, q + .16, h + .10, .008, 1), SIDE, min(o, o + sgn * .004), max(o, o + sgn * .004), 0), M.slab("LEVER PLATE", "black", rect(q + .24, h - .10, q + .50, h + .10, .008, 1), SIDE, min(o, o + sgn * .004), max(o, o + sgn * .004), 0))
        for u, mat, tilt in ((q, "tap_yellow", .10), (q + .37, "tap_red", -.07)):
            s.put(tube("BRAKE HANDLE", mat, [(u, o, h - .05), (u, o + sgn * .05, h - .05), (u + tilt * .3, o + sgn * .055, h - .02), (u + tilt, o + sgn * .055, h + .075)], .010, n), revolve("BRAKE HANDLE", mat, [(0, -.018), (.016, -.012), (.018, 0), (.016, .012), (0, .018)], v.pick(12, 7, 4), "y").moved(t=(u + tilt, o + sgn * .055, h + .078)))
        s.put(tube("PULL WIRE", "galv", [(q - .72, o - sgn * .1, z - .30), (q - .72, o + sgn * .012, z - .33), (q - .72, o + sgn * .012, under(q) - .02), (q - .68, o + sgn * .012, under(q) - .055), (q - .76, o + sgn * .012, under(q) - .055), (q - .72, o + sgn * .012, under(q) - .02)], .005, v.pick(6, 4, 3)))
        p = mid + sgn * (b - .35)
        wheel = [tube("HANDWHEEL", "tap_red", [(p + .20 * np.cos(t), o + sgn * .10, z - .27 + .20 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, v.pick(33, 17, 9))], .013, v.pick(8, 5, 4))]
        wheel += [tube("HANDWHEEL", "tap_red", [(p, o + sgn * .085, z - .27), (p + .195 * np.cos(t), o + sgn * .10, z - .27 + .195 * np.sin(t))], .009, v.pick(6, 4, 3)) for t in np.radians((90, 210, 330))]
        s.put(wheel, tube("HANDWHEEL SHAFT", "castiron", [(p, o - sgn * .08, z - .27), (p, o + sgn * .11, z - .27)], .020, n))


def free_place(want, long, band, taken, under, L):
    """The middle of a free stretch ``long`` on the beam nearest to ``want``, or None: ``taken`` = [(from, to)], ``band`` = its lower edge must lie on the web."""
    for d in np.arange(0, 2 * L, .05):
        for x in (want - d, want + d):
            if abs(x) + long / 2 < L - .15 and max(under(x - long / 2), under(x), under(x + long / 2)) <= band - .02 and all(x + long / 2 < a or x - long / 2 > b for a, b in taken):
                return float(x)
    return None


def lettering(s, v, L, w, Y, z, mid, b, under, ribs):
    """On the beams: the number, the owner's mark, what it may carry. Each where the web is deep enough and nothing stands before it."""
    pinned = [(p - .02, q + .02) for p, q, _row in brackets(L)]
    for sgn in (1, -1):
        way = -sgn                                                  # to the right as one looks at this side
        levers = [(mid + sgn * .9 - .20, mid + sgn * .9 + .54), (mid + sgn * (b - .35) - .24, mid + sgn * (b - .35) + .24)] if b > .3 else []

        def plate(name, want, tries):
            for long, high, top, clear in tries:                    # below the brackets, else between them and smaller
                x = free_place(mid + way * want, long, z - top - high, levers + (pinned if clear else []), under, L)
                if x is not None:
                    o = sorted((sgn * (Y + .074), sgn * (Y + .080)))
                    s.put(M.slab(name, C, rect(x - long / 2, z - top - high, x + long / 2, z - top, .008, 1), SIDE, *o, 0))
                    # Stand the plate off the web, clear of the lower flange.
                    for dx in (-long * .32, long * .32):
                        s.box("PLATE BRACKET", C, (x + dx - .018, x + dx + .018), (sgn * Y, sgn * (Y + .077)),
                              (z - top - .06, z - top - .025), 0, 0)
                    levers.append((x - long / 2 - .05, x + long / 2 + .05))
                    return x, z - top - high / 2, long, high
            return None
        got = plate("NUMBER PLATE", 3.47, ((1.70, .285, .20, False), (1.70, .17, .055, True), (1.25, .17, .055, True), (.90, .15, .055, True)))
        if got:
            x, h, long, high = got
            small = high < .2
            s.put(words.strip("number", .105 if not small else .085, long - .08, (x, sgn * (Y + .080), h + (0 if small else .045)), (0, sgn, 0), "auto", name="WAGON NUMBER", lift=.002))
        at = plate("MARK PLATE", .77, ((.56, .30, .20, False), (.40, .19, .045, True)))
        if at:
            s.logo.append((sgn, at[0], at[1], at[2] - .06, at[3] - .04, Y + .082))
        if not v.close:
            continue
        R = np.stack([np.array([-sgn, 0, 0.]), np.array([0, 0, 1.]), np.array([0, sgn, 0.])], 1)
        lines = []
        if got and got[3] > .2:
            lines += [(got[0] - way * .80, got[1] - .10, "SGNSS 60 FT" if 19 < 2 * L + 1.24 < 21 else "CONTAINERS", .045, Y + .0805), (got[0] + way * .08, got[1] - .10, f"{2 * L + 1.24:.2f} M  20.0 T", .036, Y + .0805)]
        x = free_place(mid - way * 2.0, .50, z - .42, levers + [(q - .02, q + .02) for q in ribs], under, L)
        if x is not None:
            lines += [(x - way * .22, z - .23 - .06 * k, t, .034, Y + .0065) for k, t in enumerate(("A  B  C  D", "44 52 60 70 T", "S 120 KM/H"))]
        for x, h, text, high, y in lines:
            for p in M.letters(text, high, "white", weight=.15):
                s.put(_ink(p).moved(R, (x, sgn * y, h)))


def _ink(p):
    p.mat = "marking"
    return p


MODULES = (
    Body("containers", "Container frame", containers, version=3, says=("number", "mark"), zone=0, weight=8, length=(6.0, 28.0, .01, 19.74), over=2.77, belly=lambda v: v.bed - .8,
         bays=lambda v: (Bay(v.length / 2 + .075, -v.length / 2 - .075, v.bed, 2.5, ("container",)),), gives=("bays",), mass=lambda v: .55 * v.length,
         usual={**W, "body_across": 2.6, "body_bed": 1.155, "body_top": 1.155}, **OVER, **{**sized(ASKS, top=(.5, 1.6), bed=(.7, 1.6)), "close": True}),
)
