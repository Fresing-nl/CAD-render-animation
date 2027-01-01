"""Type 6: old, with a bonnet (task 0883d). A narrow cab with flat panes behind a long bonnet, two round wings that stand out beside it, a steel channel for a bumper. Its sizes
were worked out from photographs of two real ones (tasks/0883/REF-cabs.md); its face – one arched grille with a middle band, round lamps in chrome rings – is ours. x forward from
the front axle, z up from the road, metres.

Four skins: the cab, the bonnet, the wings (one skin over both, open in the middle) and the scuttle that is part of the cab. The cab does not tilt: the bonnet's lid opens."""
from __future__ import annotations

import functools
import numpy as np

from .. import cab_kit
from ..cab_kit import Body, Cab, CabSize, CabType, Link, Tapered, arc, cross, curve, doorway, less, pressing, sheet, soft_box, sym
from ..kit import FRONT, SIDE, TOP, Door, bar, both, circle, cutter, plate, rbox, rect, revolve, rounded, tube
from ..parts import dress, facing, number_plate, on_line, round_lamp, side_line, tagged
from ..slots import Slot, about, corners
from ..truck_frame import Cab as Module, Mount, Seam
from ..wheels import fender_liner

AZ, UNDER, ARCH = .505, 1.080, .655
REAR = {"day": -1.77, "sleeper": -2.32}                                             # the back wall at the bottom
NOSE = {"long": 0.0, "short": -.26}                                                 # the bonnet's front and the bumper; the wings stay where the wheel is


@functools.lru_cache(8)                                          # (asked for at every layout of a truck)
def body(size) -> Body:
    r = REAR[size]
    return Body(
        front=[(.9, -.395), (1.5, -.385), (1.66, -.330), (1.76, -.318), (1.86, -.345), (1.925, -.392), (1.955, -.412), (1.985, -.424), (2.36, -.602), (2.44, -.65), (2.56, -.74), (2.7, -.88)],
        roof=[(r - .1, 2.50), (r + .22, 2.575), (-1.25, 2.605), (-1.0, 2.600), (-.80, 2.572), (-.66, 2.525), (-.50, 2.44), (-.2, 2.30)],
        half=[(r - .1, 1.030), (r + .25, 1.065), (-1.1, 1.070), (-.80, 1.050), (-.55, 1.005), (-.42, .965), (-.2, .90)],
        tuck=[(.9, .965), (1.12, .985), (1.45, 1.0), (1.75, .996), (1.98, .972), (2.36, .912), (2.6, .87)],
        bow=[(.9, .10), (1.9, .10), (2.0, .055), (2.6, .070)],
        corner=[(.9, .12), (1.8, .12), (1.96, .10), (2.4, .10), (2.6, .12)],
        back=[(1.08, r), (1.7, r + .03), (2.36, r + .17), (2.6, r + .25)], low=UNDER, rt=.135, rb=.110, rl=.045, crown=.075,
        rows=(1.90, 1.955, 1.985))


def bonnet(size) -> Tapered:
    d = NOSE[size]
    k = (1.245 + d + .40) / (1.245 + .40)                                             # the same lines on a shorter length
    x = lambda q: round(-.40 + (q + .40) * k, 4)                                        # noqa: E731
    return Tapered(
        front=[(.86, 1.232 + d), (1.2, 1.245 + d), (1.60, 1.236 + d), (1.72, 1.215 + d), (1.84, 1.170 + d)],
        roof=[(x(-.60), 1.838), (x(-.40), 1.828), (0, 1.812), (x(.5), 1.790), (x(.9), 1.765), (x(1.1), 1.745), (x(1.4), 1.70)],
        half=[(x(-0.6), 0.8005), (x(-0.4), 0.7942), (x(-0.2), 0.771), (x(0.0), 0.7343), (x(0.2), 0.6871), (x(0.4), 0.6328), (x(0.6), 0.5745), (x(0.8), 0.5154), (x(1.0), 0.4588), (x(1.2), 0.4078), (x(1.4), 0.3657)],                             # one even bend
        tuck=[(.86, .985), (1.2, 1.0), (1.62, 1.0), (1.75, .985), (1.85, .97)], bow=[(.86, .16), (1.9, .20)], corner=[(.86, .060), (1.9, .060)],
        back=[(.86, -.40), (1.9, -.40)], low=.86, rt=.105, rb=.02, rl=.012, crown=.100, core=.25, block=True, inset=.11)


def wings() -> Tapered:
    return Tapered(
        front=[(.60, .800), (.80, .862), (1.0, .892), (1.15, .890), (1.30, .845), (1.42, .74), (1.50, .60)],
        roof=[(-.84, .52), (-.74, .72), (-.66, .90), (-.55, 1.075), (-.40, 1.245), (-.20, 1.393), (.0, 1.470), (.18, 1.492), (.38, 1.480), (.58, 1.440), (.75, 1.375), (.90, 1.27)],
        half=[(-.85, 1.150), (-.60, 1.200), (-.2, 1.245), (.3, 1.250), (.6, 1.238), (.8, 1.205), (.95, 1.17)],
        tuck=[(.5, 1.0), (1.0, 1.0), (1.5, 1.0)], bow=[(.6, .045), (1.4, .045)], corner=[(.6, .20), (1.4, .20)],
        back=[(.5, -.80), (1.5, -.80)], low=.56, rt=.165, rb=.02, rl=.012, crown=.045, inset=.14, step=.065)


GRILLE = sym(rounded([(0, .930), (.352, .930), (.366, 1.400), (.300, 1.590), (.150, 1.642), (0, 1.650)], [0, .035, .16, .14, .3, 0], 8))
BAND = (1.395, 1.440)
LAMP = (.950, 1.052, .108)                                                            # y, z, radius (the real one 1.110: from before a dipped lamp ended 1.20 m high, UN R48)


def make(size="day", level="close", split=False, open_doors=(), length="long", mirrors="tubes"):
    c, B = Cab(level), body(size)
    c.pivot = (-.35, 0.0, 1.03)
    c.swing = bool(split or open_doors)
    long, rear = size == "sleeper", B.rear
    height, scores = pressing(lines=[([(rear + .02, 1.300), (-.30, 1.300)], .010, .022, .20)])
    s = c.shell(B, height=height, scores=scores, keep=.66, tol=.0009)
    s.under = UNDER
    # ---- two flat panes with a bar between them, small windows with round corners, a vent window in the door, one more behind it
    for k in (1, -1):
        o = rounded([(.022, 1.972), (.800, 1.968), (.742, 2.352), (.022, 2.372)], [.022, .045, .060, .022], 6)
        s.pane("WINDSCREEN", [(k * y, z) for y, z in o][::k], "front", .024, lift=-.012, rubber=.010)
    glass = rounded([(-1.195, 1.985), (-.735, 1.985), (-.735, 2.345), (-1.195, 2.352)], [.055, .02, .02, .07], 6)
    s.pane("DOOR GLASS", glass, "side", .018, lift=-.016, rubber=.010)
    s.pane("DOOR GLASS VENT", rounded([(-.705, 1.985), (-.560, 1.985), (-.625, 2.230), (-.705, 2.342)], [.02, .035, .05, .03], 5), "side", .014, lift=-.014, rubber=.010)
    s.pane("QUARTER WINDOW", rounded([(rear + .30, 1.985), (rear + .52, 1.985), (rear + .52, 2.335), (rear + .355, 2.325)], [.04, .05, .06, .07], 6), "side", .018, lift=-.012, rubber=.010)
    s.pane("QUARTER WINDOW REAR", rounded(rect(-.48, 1.99, .48, 2.31, 0), .07, 6), "back", .018, lift=-.012, rubber=.010)
    s.handle(-1.170, 1.800, w=.20, h=.090, mat="chrome", rise=0)
    door = rounded([(-1.290, 1.125), (-.505, 1.125), (-.505, 1.86), (-.530, 2.02), (-.632, 2.31), (-.72, 2.395), (-1.200, 2.410), (-1.290, 2.33)], [.05, .05, .3, .3, .16, .10, .09, .2], 7)
    c.door(s, door, (-.515, 1.015), degrees=70)
    if long:                                                                         # a locker under the bunk
        s.panel("LOCKER FLAP", rounded(rect(rear + .16, 1.15, rear + .74, 1.60, 0), .035), "side", gap=.007, r=.005, depth=.026, lift=.002)
    c.back_fields(s, UNDER + .16, 1.88, half=.94, n=3)
    s.panel("COWL", sym(rounded([(0, 1.846), (.70, 1.846), (.70, 1.918), (0, 1.918)], [0, .02, .02, 0], 4)), mat="body", deep=.10, gap=.004, r=.003)
    s.rest()
    if c.near:                                                                        # air for the cab, in the scuttle under the screen
        for y in np.linspace(-.60, .60, 21):
            if abs(y) > .10:
                P, N = s.on_front([(y, 1.885)])
                c.out.append(dress(s.S, "COWL SLOT", "black", P[0] + N[0] * .0015, N[0], (.034, .008, .006), .003))
    s.strip("SCREEN BAR", "body", [(0, z) for z in np.linspace(1.945, 2.40, 7)], [(-.022, -.020), (.004, -.020), (.010, -.010), (.010, .010), (.004, .020), (-.022, .020)])
    s.wipers(1.972, (.52, -.16), .46, .050, foot=-.030)
    # ---- on the cab: the rain gutter all round, a moulding under the windows
    line = [(max(rear + .22, -2.2), 2.408), (-1.6, 2.440), (-1.2, 2.446), (-.86, 2.436), (-.70, 2.395), (-.600, 2.300), (-.548, 2.16)] if not long else [(rear + .24, 2.415), (-1.9, 2.440), (-1.2, 2.446), (-.86, 2.436), (-.70, 2.395), (-.600, 2.300), (-.548, 2.16)]
    s.strip("ROOF GUTTER", "body", line, [(-.004, -.012), (.020, -.010), (.030, .006), (.024, .010), (.014, -.001), (-.004, .003)], "side")
    for a, b, n in ((rear + .16, -1.313, 9), (-1.282, -.520, 15)):                       # one on the body, one on the door
        s.strip("BELT STRIP", "chrome", [(x, 1.912) for x in np.linspace(a, b, n)], [(-.004, -.012), (.007, -.010), (.011, 0), (.007, .010), (-.004, .012)], "side")
    c.visor(s, 2.415, .780, reach=.200, drop=.045, sag=.020, off=.012, up=.012, feet=(.30, .70), mat="body")
    for p in c.out:                                                                   # its feet go with it when it is changed for another
        if p.name == "VISOR FOOT":
            p.name = "SUN VISOR FOOT"
    if mirrors == "tubes":                                                            # a tall glass on a bow of tube from the door's hinges
        bow = [(-.545, 1.005, 2.300), (-.500, 1.180, 2.330), (-.470, 1.315, 2.300), (-.465, 1.330, 2.10), (-.470, 1.315, 1.865), (-.500, 1.180, 1.795), (-.530, 1.030, 1.800)]
        c.mirrors([((-.450, 1.300, 2.090), .34, .185, .060, 10, "chrome", ((-.47, .47),))], [(bow, .0095)], [((.05, .035, .06), (-.550, .985, 2.300)), ((.05, .035, .06), (-.530, 1.015, 1.800))], mat="chrome")
    s.marker(rear + .20, 1.215)
    c.hatch(s, -1.12, size=(.50, .56))
    for p in c.out:                                                                   # a steel lid in the roof, bright wiper arms
        p.mat = "body" if p.name.startswith("ROOF HATCH") else "steel" if p.name in ("WIPER", "WIPER FOOT") else p.mat
    c.antenna(s, -.80, .78, .5)
    c.inside(s, 1.170, 1.800, -.660, seats=(rear + (.92 if long else .48), .46), wheel=-.860, bunk=long, curtain=False, low=1.80, split_z=1.93, seat_z=1.310, up=.04)
    doorway(c, s, -.90, 1.70, 1.34)
    c.out[:] = [p for p in c.out if p.name != "SEAT"] + seats(c, rear + (.86 if long else .20))
    # ---- its four rubber blocks on the frame
    for x, name in ((-.62, "CAB FRONT MOUNT"), (rear + .16, "CAB REAR MOUNT")):
        for k in (1, -1):
            c.fixed.append(rbox("CAB MOUNT BRACKET", "chassis", (.16, .15, .016), (x, k * .485, .985), .004, 0))
            c.fixed.append(cab_kit.prismed("CAB MOUNT BRACKET", "castiron", [(.434, .978), (.555, .978), (.434, .84)], x - .008, x + .008, k))
            c.out.append(rbox("CAB SILL", "chassis", (.20, .16, .035), (x, k * .485, UNDER + .004), .006, 1))
            c.links.append(Link(name, "bellows", (x, k * .485, .990), (x, k * .485, UNDER - .010), .044))
    for k in (1, -1):                                                                 # the cab's own bearers, from front to back
        c.out.append(rbox("CAB SILL", "chassis", (-.52 - rear - .10, .05, .06), ((-.52 + rear + .10) / 2, k * .485, UNDER + .045), .008, 1))
    c.fixed.append(rbox("SCUTTLE WALL", "dark", (.012, 1.06, .42), (-.47, 0, .845), .003, 0))
    hood(c, length), fenders(c, length), bumper(c, length), steps(c, rear)
    # ---- what other parts are put on
    P, N = on_line(s.S, [(-.86, 0, 9), (rear + .42, 0, 9)], (0, 0, -1), 0)
    c.mount("roof_front", P[0], N[0]), c.mount("roof_rear", P[1], N[1])
    P, N = s.on_front([(0.10, 2.440)])
    c.mount("over_screen", P[0] * [1, 0, 1], N[0])
    c.mount("bumper", (1.360 + NOSE[length], 0, .79), (1, 0, 0))
    P, N = c.shells[1].on_front([(0, 1.25)])
    c.mount("grille", P[0], N[0])
    P, N = side_line(s.S, [(-.90, 1.52)])
    c.mount("door_left", P[0], N[0]), c.mount("door_right", P[0] * [1, -1, 1], N[0] * [1, -1, 1])
    c.mount("back_wall", (B.back_at(1.5), 0, 1.5), (-1, 0, 0))
    return c.done(s, UNDER, open_doors, logo=[(k, -.90, 1.52, .50, .20, None) for k in (1, -1)], pivot=c.pivot, tilt=0.0, hatch=((-.375, 0.0, 1.80), 52.0, ("BONNET LID", "BONNET LINE", "BADGE")),
                  travel={"up": (-.008, .012), "nod": .25, "lean": .30})


def seats(c, x):
    """A seat for the driver and a bench for two beside it, low in the back as they were: cushions on a plinth. ``x`` = the back's rear side."""
    L = []
    for y, w in ((.46 * c.hand, .50), (-.30 * c.hand, .96)):
        L += [rbox("SEAT", "seat", (.50, w, .15), (x + .36, y, 1.560), .05, 2), rbox("SEAT", "seat", (.13, w, .56), (0, 0, 0), .055, 2).moved([[.978, 0, -.208], [0, 1, 0], [.208, 0, .978]], (x + .115, y, 1.86)),
              rbox("SEAT", "dark", (.40, w - .06, .30), (x + .34, y, 1.345), .02, 1)]
    return L


def hood(c, length):
    """The bonnet: a lid that opens on two sides that stay, the arched grille with its bars and its band, a chrome line over the top, louvres in the sides."""
    B, d = bonnet(length), NOSE[length]
    h = c.shell(B, keep=.60, tol=.0008)
    a = np.radians(np.linspace(-20, 200, 40))
    h.room("WHEEL ROOM", both(np.stack([(ARCH + .048) * np.cos(a), AZ + (ARCH + .048) * np.sin(a)], 1), SIDE, .452, 1.2))
    compact = c.full and length == "short"
    h.sunk("GRILLE", GRILLE, "front", .006 if compact else .070, "body", "dark", deep=.30, hole=True, r=.006, gap=.002)
    front = B.nose - .085
    lid = [(-1.5, 1.668), (front - .40, 1.650), (front - .02, 1.640), (front + .015, 1.672), (front + .015, 2.4), (-1.5, 2.4)]
    h.cut("BONNET LID", cutter(rounded(lid, [0, .8, .02, .02, 0, 0], 5), SIDE, -1.2, 1.2), "body", gap=.006, r=.005, depth=.022)
    h.rest("BONNET SIDE")
    ys = np.linspace(-.341, .341, 15)
    if compact:
        # A shallow, proud grille on the short nose. The deep channel bars
        # of the long one would pass through the removable stone screen.
        h.upright("GRILLE BAR", "chrome", GRILLE, ys, [(-.013, -.0085), (-.005, -.010), (0., -.006),
                  (0., .006), (-.005, .010), (-.013, .0085)], -.032, n=7)
        h.frame("GRILLE FRAME", "chrome", GRILLE, [(-.005, -.004), (.028, -.006), (.036, .002),
                (.034, .014), (.004, .020), (-.005, .012)])
        h.across("GRILLE BAND", "body", GRILLE, (sum(BAND) / 2,), [(-.011, -.024), (.004, -.024),
                 (.012, -.012), (.012, .012), (.004, .024), (-.011, .024)], -.031)
    else:
        h.upright("GRILLE BAR", "chrome", GRILLE, ys, [(-.042, -.0085), (-.010, -.0100), (.000, -.0060), (.000, .0060), (-.010, .0100), (-.042, .0085)], .012, n=7)
        h.frame("GRILLE FRAME", "chrome", GRILLE, [(-.040, -.004), (.006, -.006), (.016, .002), (.014, .014), (.004, .020), (-.040, .012)])
        h.across("GRILLE BAND", "body", GRILLE, (sum(BAND) / 2,), [(-.030, -.024), (.004, -.024), (.012, -.012), (.012, .012), (.004, .024), (-.030, .024)], .004)
    if not c.full:
        h.radiator(GRILLE, .115, 1.60)
    h.badge(1.700, .085)
    # a chrome line over the lid, a handle at each side, the moulding along the sides
    if c.close:                                                                       # ribs under the lid
        for x in np.linspace(-.28, front - .20, 4):
            Q, _m = on_line(h.S, [(x, y, 4) for y in np.linspace(-.92, .92, 13) * float(np.interp(x, *zip(*B.half)))], (0, 0, -1), 0)
            k = Q[:, 2] > 1.700
            if k.sum() > 3:
                c.out.append(tube("BONNET LID RIB", "body", Q[k] - [0, 0, .034], .012, 6))
    P, N = on_line(h.S, [(x, 0, 4) for x in np.linspace(-.36, front - .02, 15)], (0, 0, -1), 0)
    c.out.append(bar("BONNET LINE", "chrome", P, [(-.004, -.010), (.007, -.008), (.010, 0), (.007, .008), (-.004, .010)], N))
    h.strip("BONNET STRIP", "chrome", [(x, 1.585) for x in np.linspace(-.375, front - .03, 19)], [(-.004, -.010), (.006, -.008), (.009, 0), (.006, .008), (-.004, .010)], "side")
    side = []
    for x in (-.20, front - .16):
        Q, M = side_line(h.S, [(x, 1.632)])
        side += [dress(h.S, "BONNET CATCH", "chrome", Q[0] + M[0] * .008, M[0], (.034, .060, .016), .005)]
    if c.near:                                                                        # louvres: pressed outwards, open to the rear
        for x in np.arange(-.300, -.060, .046):
            Q, M = side_line(h.S, [(x, 1.480)])
            side += [dress(h.S, "BONNET LOUVRE", "black", Q[0] + M[0] * .001, M[0], (.018, .120, .006), .003), dress(h.S, "BONNET LOUVRE", "body", Q[0] + M[0] * .005 + [.017, 0, 0], M[0], (.020, .130, .016), .007)]
    c.pair(side)
    # ---- under the lid: the engine, its air filter, the cooler's frame and fan
    if c.near and not c.full:
        c.out += engine(c, -.30, B.nose - .34) + [rbox("COOLER FRAME", "black", (.06, .66, .74), (B.nose - .20, 0, 1.24), .015, 1),
                  revolve("COOLER FAN", "dark", [(.27, .05), (.31, .05), (.31, -.05), (.27, -.05)], 28, "x", closed=True).moved(t=(B.nose - .27, 0, 1.28))]
    if c.near:
        c.pair([rbox("INNER WING", "dark", (.90, .012, .22), (.02, .585, 1.23), .003, 0)])


def engine(c, x0, x1):
    """A tall straight engine between ``x0`` and ``x1``: block, a head and a cover to each pair of cylinders, pump and pipes on one side, the exhaust on the other,
    the air filter, the cooler's tank and its hose. Of all that the truck seen from further off has only the big pieces."""
    m, n = (x0 + x1) / 2, 6 if x1 - x0 > 1 else 4
    w = (x1 - x0 - .06) / n
    L = [rbox("ENGINE BLOCK", "castiron", (x1 - x0, .40, .52), (m, 0, 1.12), .03, 1)]
    if not c.close:
        return L + [rbox("ENGINE HEAD", "castiron", (x1 - x0 - .06, .24, .14), (m, 0, 1.44), .03, 1), rbox("ENGINE COVER", "alu", (x1 - x0 - .12, .20, .07), (m, 0, 1.54), .025, 1),
                    rbox("ENGINE FILTER", "black", (.34, .22, .22), (m - .10, -.31, 1.50), .06, 1)]
    xs = [x0 + .03 + w * (i + .5) for i in range(n)]
    L += [rbox("ENGINE HEAD", "castiron", (w - .012, .28, .13), (x, 0, 1.440), .014, 1) for x in xs]
    for a, b in zip(xs[::2], xs[1::2]):
        L += [rbox("ENGINE COVER", "alu", (2 * w - .020, .210, .085), ((a + b) / 2, .010, 1.545), .028, 2)] + [revolve("ENGINE NUT", "steel", [(0, .020), (.014, .018), (.017, 0)], 10, "z").moved(t=(x, .010, 1.586)) for x in (a, b)]
    # the pump, a pipe from it to every cylinder
    L += [rbox("ENGINE PUMP", "alu", (.09 * n - .06, .105, .150), (m + .06, -.265, 1.180), .016, 1), rbox("ENGINE PUMP", "steel", (.10, .085, .10), (m + .06 - .045 * n - .02, -.265, 1.165), .02, 1)]
    for i, x in enumerate(xs):
        q = m + .06 + (i - (n - 1) / 2) * .075
        L.append(tube("ENGINE PIPE", "steel", [(q, -.265, 1.250), (q, -.270, 1.330), ((q + x) / 2, -.235, 1.400), (x, -.190, 1.440), (x, -.125, 1.470)], .0055, 6, spline=3))
    # the exhaust: a short bend from every cylinder into one pipe that goes down at the back
    L += [tube("ENGINE EXHAUST", "castiron", [(x, .120, 1.435), (x, .185, 1.430), (x - .02, .222, 1.400)], .026, 8, spline=3) for x in xs]
    L.append(tube("ENGINE EXHAUST", "castiron", [(xs[-1] + .03, .226, 1.395), (m, .226, 1.390), (x0 + .16, .226, 1.375), (x0 + .08, .235, 1.300), (x0 + .06, .240, 1.150), (x0 + .06, .240, .960)], .036, 12, spline=4))
    # the filter lies on a bracket of the heads, its pipe goes into them
    f = m - .06
    L += [revolve("ENGINE FILTER", "black", [(0, .19), (.100, .19), (.112, .175), (.112, .02), (.116, .015), (.116, -.015), (.112, -.02), (.112, -.175), (.100, -.19), (0, -.19)], 32, "x").moved(t=(f, -.330, 1.545)),
          rbox("ENGINE FILTER FOOT", "chassis", (.05, .200, .016), (f - .10, -.215, 1.432), .003, 0), rbox("ENGINE FILTER FOOT", "chassis", (.05, .200, .016), (f + .10, -.215, 1.432), .003, 0),
          tube("ENGINE PIPE", "black", [(f + .18, -.330, 1.545), (f + .26, -.320, 1.545), (f + .31, -.250, 1.520), (f + .31, -.120, 1.470)], .042, 12, spline=4)]
    # the cooler's tank with its cap, the hose back to the engine
    t = x1 + .14
    L += [rbox("COOLER TANK", "black", (.085, .60, .085), (t, 0, 1.640), .030, 2), revolve("COOLER CAP", "chrome", [(0, .032), (.022, .030), (.030, .018), (.030, 0)], 18, "z").moved(t=(t, .16, 1.680)),
          tube("COOLER HOSE", "rubber", [(t - .02, -.14, 1.635), (t - .10, -.14, 1.635), (x1 + .02, -.10, 1.560), (x1 - .04, -.06, 1.470)], .028, 10, spline=4)]
    return L


def fenders(c, length):
    """The wings: one skin over both wheels, cut away where the bonnet stands; in each a round lamp in a chrome ring, an amber lamp beside it, a small one on top."""
    B, H = wings(), bonnet(length)
    w = c.shell(B, keep=.62, tol=.0009)
    x = np.linspace(-.80, 1.3, 30)
    y = np.maximum(H._h(x) - .012, .42)
    mid = np.concatenate([np.stack([x, y], 1), np.stack([x[::-1], -y[::-1]], 1)])
    w.room("BONNET ROOM", cutter(mid, TOP, .1, 2.0))
    a = np.radians(np.linspace(0, 180, 44))
    wheel = np.concatenate([[(ARCH, .0)], np.stack([ARCH * np.cos(a), AZ + ARCH * np.sin(a)], 1), [(-ARCH, .0)]])
    w.room("ARCH", cutter(wheel, SIDE, -1.7, 1.7))
    w.room("UNDER THE WING", cutter(rect(.30, .1, 1.4, .700, 0), SIDE, -1.7, 1.7))
    w.room("BEHIND THE WING", cutter(rect(-1.4, .1, -.30, .630, 0), SIDE, -1.7, 1.7))
    ly, lz, r = LAMP
    hole = circle(ly, lz, r + .004, 40)
    w.sunk("HEAD LAMP POCKET", hole, "pair", .100, "black", "black", deep=.30, hole=False, gap=0, r=.004)
    w.rest("WING")
    w.strip("WING EDGE", "body", [(q[0], q[1]) for q in wheel[1:-1][::1 if c.close else 2] if q[1] > .64], [(-.030, -.006), (.004, -.006), (.010, 0), (.004, .010), (-.030, .010)], "side")
    P, _n = w.on_front([(ly, lz), (ly, lz + r)])
    at = np.array([max(P[0][0], P[1][0]) - .004, ly, lz])
    L, lamps = round_head(c, at, r, "dipped.L", "main.L", "position.L")
    # the indicator: a lens of its own on the wing's corner, seen from ahead and from the side, in a chrome edge
    Q, M = w.on_front([(1.148, 1.047)])
    n = M[0]
    L += [dress(w.S, "INDICATOR RIM", "chrome", Q[0] + n * .004, n, (.066, .130, .018), .014), tagged(dress(w.S, "INDICATOR", "lens_amber", Q[0] + n * .016, n, (.048, .110, .026), .014), "turn_front.L", "face")]
    lamps.append(round_lamp("turn_front.L", "indicator", Q[0] + n * .026, .035, function="left"))
    # a marker on top that shows the driver where the wing ends
    P, N = on_line(w.S, [(.62, 1.10, 9)], (0, 0, -1), 0)
    L += [revolve("WING LAMP", "chrome", [(0, .075), (.012, .073), (.022, .055), (.024, .030), (.016, .012), (.018, 0)], 18, "z").moved(t=P[0] - [0, 0, .003]), tagged(revolve("WING LAMP", "lens_white", [(0, .012), (.012, .010), (.018, .0), (.018, -.012)], 16, "x").moved(t=P[0] + [.020, 0, .045]), "outline_front_wing.L", "face")]
    lamps.append(round_lamp("outline_front_wing.L", "outline_front", P[0] + [.035, 0, .045], .012))
    c.pair(L, lamps)
    for k in (1, -1):
        f = fender_liner(0, AZ, ARCH + .014, .46, 1.180, 17, 168, 34 if c.near else 10)
        c.fixed.append(f if k > 0 else f.mirrored())
        c.fixed.append(rbox("MUD FLAP", "black", (.012, .40, .36), (-ARCH - .035, k * 1.0, .46), .004, 1))


def round_head(c, at, r, dipped, main, small, name="HEAD LAMP"):
    """A round lamp with its middle at ``at``, looking ahead: chrome ring, bowl, the cap before its bulb, a ribbed glass dome -> (parts, lamps)."""
    n = 40 if c.close else 24
    seen = lambda p: facing(p, 1).moved(t=at)                                            # noqa: E731
    L = [revolve(name + " RING", "chrome", [(r - .012, .006), (r - .004, .016), (r + .008, .018), (r + .018, .008), (r + .020, -.010), (r + .010, -.040), (r - .012, -.040)], n, "x", 50, closed=True).moved(t=at)]
    q = np.linspace(0, 1, 8)
    L.append(tagged(seen(revolve(name + " BOWL", "reflector", [((r - .010) * s, -.082 * (1 - s * s)) for s in q], n, "x", 60)), dipped, "reflector"))
    L.append(tagged(seen(revolve(name + " SOURCE", "white_lamp", [(.031, -.046), (.038, -.050), (.038, -.075)], 18, "x", 50)), dipped, "source"))      # the light round the cap
    L.append(tagged(seen(revolve(name + " LENS", "lens_glass", [(.030 * np.sin(a), -.052 + .022 * np.cos(a)) for a in np.linspace(0, np.pi / 2, 6)] + [(.030, -.075)], 18, "x", 50)), main, "face"))
    L.append(tagged(seen(revolve(name + " LINE", "lens_white", [(0, .012), (.007, .009), (.012, 0), (.012, -.030)], 12, "x", 50)).moved(t=(-.034, 0, -.066)), small, "face"))      # the small lamp in the foot of its bowl
    R = r - .010
    dome = [(R * s, .006 + .026 * (1 - s * s)) for s in np.linspace(0, 1, 9)]
    L.append(seen(revolve(name + " COVER", "clear", dome + [(R, -.004)], n, "x", 60)))
    if c.near:                                                                        # the ribs pressed into the glass
        for y in np.linspace(-.72, .72, 9) * R:
            h = float(np.sqrt(R * R - y * y)) * .93
            z = np.linspace(-h, h, 7)
            x = .003 + .026 * (1 - (y * y + z * z) / R ** 2)
            L.append(tube(name + " FIN", "clear", (np.stack([x, 0 * z + y, z], 1) + at).tolist(), .0022, 5))
    return L, [round_lamp(dipped, "dipped", at, r - .01), round_lamp(main, "main", at + np.array([-.02, 0, 0]), .034), round_lamp(small, "front_position", at + np.array([-.022, 0, -.066]), .012)]


def bumper(c, length):
    """A deep steel channel that runs back to the wings, on two irons from the frame's ends; the plate under it, a tow hook at each iron."""
    d = NOSE[length]
    run = curve([(0, 1.360), (.40, 1.352), (.70, 1.300), (.92, 1.190), (1.08, 1.045), (1.19, .905), (1.235, .830)])
    back = lambda y: run(np.abs(y)) + d * np.clip(1.6 - np.abs(y) / .77, 0, 1)            # noqa: E731
    back = curve([(q, float(run(np.array([q]))[0]) + d * (1 - min(1, (q / 1.235) ** 2.2))) for q in np.linspace(0, 1.235, 9)]) if d else run
    y = 1.235 * np.sin(np.linspace(-np.pi / 2, np.pi / 2, 61 if c.close else 31)) if c.near else np.linspace(-1.235, 1.235, 13)
    P = np.stack([back(np.abs(y)), y, np.full(len(y), .795)], 1)
    sec = [(-.105, -.085), (-.018, -.085), (-.004, -.078), (0, -.064), (0, -.040), (-.010, -.030), (-.010, .030), (0, .040), (0, .064), (-.004, .078), (-.018, .085), (-.105, .085), (-.105, .077), (-.020, .076), (-.020, -.076), (-.105, -.077)]
    c.fixed.append(bar("BUMPER", "body", P, sec, [1.0, 0, 0], angle=30))
    # rubber studs and the bolts that hold it
    L = [prism_iron(k_, d) for k_ in (1,)]
    if c.near:
        for q in (.425, .335):
            for z in (.770, .820):
                L.append(revolve("BUMPER BOLT", "steel", [(0, .010), (.009, .010), (.013, .004), (.013, -.004)], 12, "x").moved(t=(float(back(np.array([q]))[0]) - .010, q, z)))
    x = float(back(np.array([.38]))[0])
    L += [tube("TOW HOOK", "steel", [(x - .10, .38, .655), (x + .005, .38, .655), (x + .045, .38, .672), (x + .045, .38, .700), (x + .015, .38, .706)], .013, 8, spline=4), rbox("TOW HOOK FOOT", "castiron", (.12, .05, .045), (x - .11, .38, .668), .006, 1)]
    c.pair(L, (), True)
    c.fixed += number_plate(np.array([1.360 + d + .006, 0, .795]), np.array([1.0, 0, 0]))
    if c.near:                                                                        # its ends are closed, and a panel lies between it, the nose and the wings
        (a, b), h = back(np.array([1.200, 1.235])), 1.228
        t = np.array([b - a, .035]) / np.hypot(b - a, .035)
        c.pair([rbox("BUMPER END", "body", (.105, .050, .170), (-.0525, .010, 0), .016, 2).moved([[-t[1] * -1, t[0], 0], [-t[0], t[1], 0], [0, 0, 1]], (b, h, .795))], (), True)

        def low(u, v):
            q = (2 * u - 1) * 1.10
            x1 = back(np.abs(q).ravel()).reshape(q.shape) - .100
            return np.stack([.800 + (x1 - .800) * v, q, .850 - .045 * v ** 2], 0)
        c.fixed.append(sheet("VALANCE", "body", lambda u, v: low(1 - u, v), 25, 6, .010, c.near))


def prism_iron(_k, d):
    return rbox("BUMPER IRON", "chassis", (.62 + d, .012, .09), (1.360 + d - .025 - (.62 + d) / 2, .425, .800), .003, 0)


def steps(c, rear):
    """The way in: under the door a deep board with a bright tread, one more below it on two irons, a painted apron up to the cab, and on to the wing's rear foot."""
    x0, x1 = -1.300, -.690
    at = lambda z: np.interp(z, (.52, .72, .90, 1.075), (-.84, -.74, -.66, -.55)) + .015     # the wing's rear foot                                    # noqa: E731

    def pressed(u, v):
        z = .650 + (UNDER - .030 - .650) * v
        return np.stack([x0 + (at(z) - x0) * u, .850 + .120 * np.clip((v - .30) / .70, 0, 1) ** 2, z], 0)
    panel = sheet("STEP APRON", "body", lambda u, v: pressed(1 - u, v), 9, 12, .012, c.near)
    L = [plate("STEP", "alu", rect(x0, .845, x1, 1.150, .02, 3), TOP, .662, .690, .004 if c.near else 0, holes=[rect(q - .020, w - .007, q + .020, w + .007, 0) for q in np.arange(x0 + .07, x1 - .04, .075) for w in (.94, .99, 1.04, 1.09)] if c.close else ()),
 panel,
         plate("STEP", "alu", rect(x0 + .06, .900, x1 - .02, 1.150, .02, 3), TOP, .382, .406, .004 if c.near else 0, holes=[rect(q - .020, w - .007, q + .020, w + .007, 0) for q in np.arange(x0 + .13, x1 - .06, .075) for w in (.96, 1.01, 1.06, 1.11)] if c.close else ())]
    for x in (x0 + .10, x1 - .06):
        L.append(tube("STEP IRON", "chassis", [(x, 1.09, .675), (x, 1.10, .50), (x, 1.10, .400)], .013, 7 if c.near else 4))
        L.append(rbox("STEP IRON", "chassis", (.05, .42, .028), (x, .66, .648), .005, 0))
    c.pair(L, (), True)


CAB = CabType("old_bonnet", "Old, with a bonnet", (CabSize("day", "Day cab"), CabSize("sleeper", "Sleeper")), make, "RAL 5024", .985, AZ, .538)


# --------------------------------------------------------------------------------------------- in the frame of a truck (tasks/0883/TRUCK-API.md)
FORE, LEFT = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)


def seam(v):
    r, d = REAR[v.cab_size], NOSE[v.bonnet or "long"]
    mounts = {"roof_front": Mount((-.86, 0.0, 2.585), half=.80, deep=.10), "roof_rear": Mount((r + .42, 0.0, 2.555), half=.90, deep=.16), "screen": Mount((-.66, 0.0, 2.44), FORE, .78, .06),
              "bumper": Mount((1.360 + d, 0.0, .795), FORE, .75, .08), "grille": Mount((1.250 + d, 0.0, 1.27), FORE, .36, .33), "back": Mount((r + .02, 0.0, 1.5), (-1.0, 0.0, 0.0), .9, .4)}
    if v.cab_size == "sleeper":
        mounts["door"] = Mount((-1.62, 1.07, 1.60), LEFT, .18, .30)
    return Seam(back=r, roof=2.66, front=1.40 + d, width=2.51, frame=.985, side=min(-1.36, -1.36), behind=.03, mounts=mounts)


# ---- what can be changed for another part (tasks/0903/PARTS-API.md): measured from the pieces above
_T = ("truck", "old", "bonnet")
_IRON = ((0, 0), (.2, -.002), (.4, -.008), (.55, -.026), (.70, -.060), (.82, -.110), (.92, -.170), (1.0, -.236), (1.08, -.315), (1.14, -.387), (1.19, -.455), (1.235, -.530))
_FACE = ((0, 0), (.12, -.003), (.24, -.010), (.30, -.016), (.366, -.026))
_PEAK = ((0, 0), (.25, -.005), (.50, -.019), (.65, -.033), (.78, -.048))
_two = lambda line: tuple((-y, d) for y, d in line[:0:-1]) + line                         # noqa: E731


def _short(i, at):
    """With the short bonnet its nose and the bumper's middle stand further back; the wings do not."""
    def sized(v):
        d = NOSE[v.bonnet or "long"]
        if i == "markers":
            return {"at": (round(REAR[v.cab_size] + .20, 3), *at[1:])}
        if not d:
            return {}
        out = {"at": (round(at[0] + d, 3), *at[1:])}
        if i == "bumper":                                                                   # its ends stay at the wings
            out["bow"] = _two(tuple((y, round(q - d * min(1, (y / 1.235) ** 2.2), 3)) for y, q in _IRON))
        return out
    return sized


SLOTS = (
    Slot("bumper", (1.360, 0, .795), corners(-1.235, -.085, 1.235, .085), drawn=("BUMPER", "NUMBER PLATE", "TOW HOOK"), on="frame", room=(.17, .12), tags=_T, bow=_two(_IRON), sized=_short("bumper", (1.360, 0, .795))),
    Slot("headlamps", (.866, 1.010, 1.052), rounded(rect(-.182, -.118, .182, .118, 0), .035, 4).round(4).tolist(), drawn=("HEAD LAMP", "INDICATOR"), pair=True, room=(.14, .10), form="wing", tags=_T,
         bow=((-.19, .010), (-.13, .005), (-.07, 0), (-.01, -.007), (.04, -.019), (.09, -.040), (.13, -.067), (.17, -.107), (.19, -.136)), lean=((-.13, .001), (-.07, .003), (0, 0), (.06, -.015), (.13, -.054))),
    Slot("grille", (1.244, 0, 1.290), about((0, 0, 1.290), GRILLE), drawn=("GRILLE",), room=(.10, .05), tags=_T, bow=_two(_FACE), lean=((-.36, -.009), (-.19, -.002), (0, 0), (.16, -.003), (.36, -.021)), sized=_short("grille", (1.244, 0, 1.290))),
    Slot("visor", (-.641, 0, 2.415), corners(-.780, -.110, .780, .030), drawn=("SUN VISOR",), open=False, room=(.10, .30), bare=True, tags=_T, bow=_two(_PEAK), lean=((-.110, .065), (-.055, .039), (-.025, .019), (0, 0), (.030, -.026))),
    Slot("mirrors", (-.550, 1.005, 2.050), corners(-.10, -.36, .26, .41), look="side", drawn=("MIRROR",), pair=True, on="door_fl", open=False, room=(.05, .52), tags=_T, lean=((-.32, -.010), (-.10, -.035), (0, -.075), (.30, -.140))),
    Slot("steps", (-.995, 1.150, .725), ((-.305, -.343), (.305, -.343), (.305, .02), (.330, .175), (.460, .367), (-.305, .367)), look="side", drawn=("STEP",), pair=True, on="frame", room=(.35, .05), tags=_T),
    Slot("markers", (-1.570, 1.046, 1.215), corners(-.068, -.022, .068, .022), look="side", drawn=("SIDE MARKER",), pair=True, open=False, room=(.03, .05), tags=_T, sized=_short("markers", (-1.570, 1.046, 1.215))),
)
MODULE = Module("old_bonnet", "Old, with a bonnet", lambda v: cab_kit.as_module("old_bonnet", v, length=v.bonnet or "long"), version=2, moves=("BONNET LID", "BONNET LINE", "BADGE"), asks=("doors", "bonnet"), seam=seam, engine_room=0.95, sizes=("day", "sleeper"),
                bonnets=("long", "short"), tyre=(.50, .555), tonnes=-.20, colour="RAL 5024", often=.4, waist=lambda v: 1.30, about="A truck of the sixties and seventies: bonnet, round wings, a narrow cab", offered=True,
                usual={"motor": "old_12", "axles": "4x2", "body": "tractor", "tyre": "295/80R22.5", "rim": "old", "springs": "steel", "left": (["tank", {"style": "drum"}],), "right": ("battery",), "rear": ("lamps_round",), "roof": ("horns",)}, slots=SLOTS, hinges={"door_fl": Door((-.515, 1.015, 0), "z", -70)})
