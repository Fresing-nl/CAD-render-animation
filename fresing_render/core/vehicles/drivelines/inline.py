"""Engines with their cylinders in line (task 0896a): 5 l with four, 9, 11, 13 and 16 l with six, one that burns gas, one of the older kind.

One way to draw them, one row of numbers each (``KINDS``): nothing is a stretched mesh. x = 0 the rear face of the flywheel's housing (the gearbox
is bolted there), x forward, y left, z = 0 the crankshaft. Air comes in on the left, exhaust leaves on the right. Sizes and where they were read:
``tasks/0896/REF-engines.md``. What turns: ``fan``, ``crank``, ``pulley_1`` … (``_draw.pulley``).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .. import kit
from ..chassis import _steel as S
from ..chassis._steel import rbox
from ..kit import SIDE, plate, rounded, tube
from . import _draw as D


@dataclass(frozen=True)
class Kind:
    """Metres. ``L`` = from the housing's rear face to the block's front; ``pan`` = the oil pan's depth below the crankshaft."""
    label: str
    n: int
    bore: float
    L: float
    deck: float                         # the block's upper face above the crankshaft
    head: float                         # the head's height
    top: float                          # the cover's upper edge
    wide: float                         # half the crankcase's width at its foot
    pan: float
    fan: float                          # the fan's radius
    mass: float
    cover: str = "low"                  # low (black, flat) · tall (aluminium, with ribs) · single (one a cylinder, older)
    turbo: float = 1.0
    fuel: str = "rail"                  # rail · gas · pump (older: an injection pump and six pipes)
    sump: str = "front"                 # front (deep before the axle, shallow and narrow over it) · flat
    ring: bool = False                  # a ring round the fan's tips
    axle: float = .62                   # how far before the housing the front axle's beam passes below


KINDS = {
    "four_5": Kind("In-line four, 5 l", 4, .110, .83, .335, .115, .560, .185, .245, .29, .564, "low", 1.0, sump="flat"),
    "six_9": Kind("In-line six, 9 l", 6, .114, 1.07, .365, .125, .610, .200, .355, .33, .86, "low", 1.15),
    "six_11": Kind("In-line six, 11 l", 6, .123, 1.13, .385, .135, .655, .210, .375, .34, .97, "tall", 1.25),
    "six_13": Kind("In-line six, 13 l", 6, .131, 1.21, .410, .145, .700, .222, .400, .36, 1.12, "tall", 1.35),
    "six_16": Kind("In-line six, 16 l", 6, .144, 1.31, .440, .155, .755, .235, .420, .345, 1.47, "tall", 1.45, ring=True),
    "gas_13": Kind("In-line six on gas, 13 l", 6, .130, 1.21, .410, .145, .665, .222, .400, .36, 1.10, "low", 1.2, "gas"),
    "old_12": Kind("Older in-line six, 12 l", 6, .130, 1.23, .395, .120, .590, .215, .350, .33, 1.18, "single", 1.2, "pump", "flat"),
}


UP = .045                                                             # the alternator stands clear of the front foot


def wall(k, z):
    """Half the block's width at a height."""
    return float(np.interp(z, (-k.wide * 1.0, -.10, -.02, .10, k.deck * .62, k.deck), (k.wide, k.wide, k.wide * .97, k.wide * .74, k.wide * .70, k.wide * .80)))


def cylinders(k):
    """x of the cylinders' middles, from the front."""
    a, e = k.L - .105, .175
    p = (a - e) / k.n
    return [a - p * (q + .5) for q in range(k.n)], p


# --------------------------------------------------------------------------------------------- block, pan, head, cover
def pan(b, k):
    c, P, x0, x1 = b.c, b.paint, .150, k.L
    rail = -k.wide * .92
    dy = k.wide + .004
    if b.near:
        b.add(rbox("PAN RAIL", P if k.sump == "flat" else "castiron", (x1 - x0 + .02, 2 * dy + .024, .016), ((x0 + x1) / 2, 0, rail - .006), .004, 1))
    n = 28 if c else 12
    R = lambda hy, top, low, p_=5.0 if k.sump == "flat" else 9.0: S.ring(hy, (top - low) / 2, p_, n, 0, (top + low) / 2)            # noqa: E731
    t, low, sh = rail - .008, -k.pan, rail - (.030 if b.v._got.get("transfer") else .085)          # (as flat as it gets over a driven front axle)
    y1 = dy - .010
    if k.sump == "flat" and not b.v._got.get("transfer"):
        X = [(x0 + .02, R(y1 - .03, t, low + .05)), (x0 + .035, R(y1 - .012, t, low + .012)), (x0 + .07, R(y1 - .012, t, low)), (x1 - .07, R(y1 - .012, t, low)), (x1 - .035, R(y1 - .012, t, low + .012)), (x1 - .02, R(y1 - .03, t, low + .05))]
    else:
        n1, n2 = k.wide * .64, y1 - .020                              # over the axle the pan is narrow too: a shaft to a driven front axle passes beside it
        a = min(k.axle + .12, x1 - .36)
        X = [(x0 + .01, R(n1 - .02, t, sh + .03)), (x0 + .03, R(n1, t, sh)), (a - .02, R(n1, t, sh)), (a + .02, R(n1 + .02, t, sh - .02)), (a + .055, R(n2, t, low + .035)), (a + .085, R(n2, t, low)), (x1 - .075, R(n2, t, low)), (x1 - .035, R(y1 - .016, t, low + .025)), (x1 - .015, R(y1 - .03, t, low + .07))]
    b.add(S.loft("OIL PAN", P if k.sump == "flat" else "castiron" if k.cover == "single" else P, X, "x", 38))
    if c:
        L0, a = (X[-3][0], X[-4][0] if k.sump == "front" else X[2][0])
        for s in (1, -1):
            b.add(*[rbox("PAN RIB", P, (.011, .012, (t - low) * .72), (x, s * (y1 - (.018 if k.sump == "flat" else .024)), (t + low) / 2 + .012), .004, 1) for x in np.linspace(a + .05, L0 - .01, 5 if k.sump != "flat" else 10)])
            b.add(S.bolts("PAN BOLT", "steel", [(x, s * (dy + .008), rail - .013) for x in np.linspace(x0 + .02, x1 - .02, 11 if k.n == 6 else 8)], (0, 0, -1), .013, .012))
        b.add(S.turned("DRAIN PLUG", "zinc", [(0, 0), (.021, 0), (.021, .006), (.014, .007), (.014, .016), (0, .016)], (a + .10, .05, low + .001), (a + .10, .05, -9), 12),
              S.turned("OIL LEVEL SENDER", "black", [(0, 0), (.018, 0), (.018, .024), (.011, .026), (.011, .046), (0, .046)], (L0 - .06, y1 - .024, low + .075), (L0 - .06, 9, low + .075), 14))

def block(b, k):
    c, P = b.c, b.paint
    rail = -k.wide * .92                                              # where the oil pan begins
    cyl, p = cylinders(k)
    zs = [rail, rail + .012, -.07, .015, .10, k.deck * .55, k.deck * .80, k.deck - .016, k.deck] if c else [rail, -.03, .10, k.deck]

    def section(bulge):
        half = [(wall(k, z) + (bulge * .013 * math.exp(-((z - k.deck * .62) / .10) ** 2) if .05 < z < k.deck - .02 else 0) + (.010 if c and (z < rail + .013 or z > k.deck - .017) else 0), z) for z in zs]
        return np.array(half + [(-y, z) for y, z in half[::-1]])
    x0, x1 = .150, k.L
    if c:                                                             # the water jacket shows every cylinder as a swelling
        xs = [(x0, 0), (x0 + .02, 0)]
        for x in cyl[::-1]:
            xs += [(x - p * .44, 0), (x - p * .28, .75), (x, 1), (x + p * .28, .75)]
        xs += [(cyl[0] + p * .44, 0), (x1, 0)]
    else:
        xs = [(x0, 0), (x1, 0)]
    b.add(S.loft("ENGINE BLOCK", P, [(x, section(u)) for x, u in xs], "x", 34))
    if c:
        for s in (1, -1):
            for q in range(k.n + 1):                                  # webs down the crankcase to its main bearings, each with its bolts' bosses
                x = cyl[0] + p * (.5 - q)
                o = [(s * (k.wide + .001), rail + .012), (s * (k.wide + .014), rail + .02), (s * (k.wide + .012), -.05), (s * (wall(k, .05) + .012), .05), (s * (wall(k, .14) + .006), .14), (s * wall(k, .14) - s * .01, .14), (s * (k.wide - .03), .0), (s * (k.wide - .02), rail + .012)]
                b.add(plate("BLOCK WEB", P, o, D.ACROSS, x - .005, x + .005, .0015))
                if q < k.n:
                    b.add(S.turned("CORE PLUG", "zinc", [(0, .002), (.017, .002), (.020, .006), (.022, .006), (.022, 0), (0, 0)][::-1], (cyl[q], s * (wall(k, .06) + .004), .06), (cyl[q], s * 9, .06 + .0), 14))
                    b.add(S.turned("BLOCK BOSS", P, [(.013, 0), (.012, .016), (.004, .017), (0, .017)], (x - p * .5, s * (k.wide - .006), -.10), (x - p * .5, s * 9, -.10), 10))
            b.add(rbox("BLOCK RIB", P, (x1 - x0 - .06, .020, .010), ((x0 + x1) / 2, s * (k.wide + .002), -.045), .004, 1), rbox("BLOCK RIB", P, (x1 - x0 - .10, .014, .009), ((x0 + x1) / 2, s * (wall(k, .155) + .006), .155), .004, 1))
    pan(b, k)
    # ---- the head and what lies on it
    hx = (x0 + .015, x1 - .012)
    hw = wall(k, k.deck) + .006
    z1 = k.deck + k.head
    if b.near:
        b.add(rbox("HEAD GASKET", "steel", (hx[1] - hx[0] + .006, 2 * hw + .006, .005), (sum(hx) / 2, 0, k.deck + .001), 0, 0))
    b.add(rbox("CYLINDER HEAD", P if k.cover != "tall" else "castiron", (hx[1] - hx[0], 2 * hw, k.head - .004), (sum(hx) / 2, 0, k.deck + k.head / 2 + .002), .010, 2 if c else 0))
    if c:
        for s in (1, -1):
            b.add(*[rbox("HEAD RIB", P if k.cover != "tall" else "castiron", (.010, .014, k.head * .80), (x + p * .5, s * hw, k.deck + k.head / 2), .004, 1) for x in cyl])
        for sx in (hx[0], hx[1]):
            d = 1 if sx > .5 else -1
            b.add(*[S.turned("CORE PLUG", "zinc", [(.026, 0), (.026, .004), (.020, .004), (.018, .001), (0, .001)], (sx, y, k.deck + k.head * .55), (sx + d, y, k.deck + k.head * .55), 16) for y in (-.09, .0, .09)])
    if not b.v._got.get("under", False):
        lid(b, k, hx, hw, z1, cyl, p)
    D.lifting_eye(b, x1 - .05, -hw + .012, z1 - .02)
    D.lifting_eye(b, x0 + .10, hw - .012, z1 - .02)


def lid(b, k, hx, hw, z1, cyl, p):
    """The cover over the valves."""
    c, x0, x1 = b.c, *hx
    n = 32 if c else 12
    if k.cover == "single":                                           # older: one lid of pressed sheet for each two cylinders, on a gasket
        for q in range(0, k.n, 2):
            a, e = cyl[q] + p * .46, cyl[min(q + 1, k.n - 1)] - p * .46
            m, L = (a + e) / 2, a - e
            r = lambda k_, z: (z, S.ring(L / 2 - k_, hw - .034 - k_, 6.0, n, m, 0))                    # noqa: E731
            b.add(S.loft("VALVE COVER", b.paint if b.paint != "cast_alu" else "cast_grey", [r(-.008, z1), r(-.008, z1 + .008), r(.0, z1 + .010), r(.002, k.top - .022), r(.010, k.top - .006), r(.026, k.top)], "z", 36))
            if c:
                b.add(rbox("VALVE COVER GASKET", "rubber", (L + .012, 2 * hw - .056, .004), (m, 0, z1 + .001), .002, 1),
                      *[S.turned("VALVE COVER NUT", "zinc", [(.013, 0), (.013, .004), (.007, .005), (.007, .012), (0, .012)], (m + s * L * .28, 0, k.top - .002), (m + s * L * .28, 0, 9), 10) for s in (1, -1)],
                      rbox("VALVE COVER PRESSING", b.paint if b.paint != "cast_alu" else "cast_grey", (L * .62, .060, .007), (m, 0, k.top + .001), .003, 1))
        return
    m, L = (x0 + x1) / 2, x1 - x0
    r = lambda ky, z, kx=None: (z, S.ring(L / 2 - (ky if kx is None else kx), hw - ky, 9.0, n, m, 0))  # noqa: E731
    if k.cover == "tall":                                             # a lower case with upright ribs, a cap with seven broad bands over it
        zc = z1 + (k.top - z1) * .42
        b.add(S.loft("VALVE COVER", "cast_alu", [r(-.002, z1 + .002), r(-.002, z1 + .012), r(.006, z1 + .014), r(.006, zc - .010), r(-.004, zc - .008), r(-.004, zc)], "z", 30),
              S.loft("VALVE COVER", "cast_alu", [r(-.004, zc + .003), r(-.004, zc + .011), r(.006, zc + .015), r(.018, k.top - .030, .016), r(.036, k.top - .010, .030), r(.062, k.top, .050)], "z", 30))
        if not c:
            return
        h = zc - z1 - .026
        xs = np.arange(x0 + .035, x1 - .02, .021)
        for s in (1, -1):
            b.add(kit.join([rbox("VALVE COVER RIB", "cast_alu", (.0065, .012, h), (x, s * (hw - .006), z1 + .016 + h / 2), 0, 0) for x in xs]),
                  S.bolts("VALVE COVER BOLT", "zinc", [(x, s * (hw + .000), zc + .011) for x in np.linspace(x0 + .05, x1 - .05, 8)], (0, 0, 1), .012, .010),
                  *[rbox("VALVE COVER BAND", "cast_alu", (.020, .010, k.top - zc - .038), (x, s * (hw - .012), (k.top + zc) / 2 - .004), .003, 1).moved(np.array([[1, 0, 0], [0, 1, s * .16], [0, -s * .16, 1.]]) @ np.eye(3), (0, -s * .16 * ((k.top + zc) / 2 - .004), s * .16 * s * (hw - .012))) for x in np.linspace(x0 + .10, x1 - .10, k.n)])
        b.add(*[rbox("VALVE COVER BAND", "cast_alu", (.020, 2 * (hw - .066), .007), (x, 0, k.top + .001), .003, 1) for x in np.linspace(x0 + .10, x1 - .10, k.n)])
    else:                                                             # low and black: it damps the noise
        mat = "black" if k.fuel != "gas" else "cast_alu"
        b.add(S.loft("VALVE COVER", mat, [r(-.004, z1 + .002), r(-.004, z1 + .014), r(.004, z1 + .018), r(.010, k.top - .024), r(.026, k.top - .006, .022), r(.050, k.top, .040)], "z", 34))
        if not c:
            return
        for s in (1, -1):
            b.add(S.bolts("VALVE COVER BOLT", "zinc", [(x, s * (hw - .002), z1 + .014) for x in np.linspace(x0 + .04, x1 - .04, 9 if k.n == 6 else 7)], (0, 0, 1), .012, .012))
        b.add(*[rbox("VALVE COVER RIB", mat, (.014, 2 * hw - .11, .008), (x, 0, k.top + .001), .003, 1) for x in np.linspace(x0 + .12, x1 - .12, k.n + 1)], rbox("VALVE COVER RIB", mat, (L * .72, .012, .008), (m, -hw + .085, k.top + .001), .003, 1))
        if k.fuel == "gas":                                           # an ignition coil on each cylinder, their leads in a channel
            b.add(*[S.turned("IGNITION COIL", "black", [(0, 0), (.026, 0), (.026, .008), (.020, .010), (.020, .036), (.014, .040), (0, .040)], (x, .02, k.top), (x, .02, 9), 16) for x in cyl], rbox("COIL LEAD CHANNEL", "black", (L * .84, .024, .020), (m, .085, k.top + .010), .005, 1),
                  *[tube("COIL LEAD", "orange_plate", [(x, .034, k.top + .030), (x, .060, k.top + .040), (x, .080, k.top + .020)], .004, 6, spline=3) for x in cyl])
    b.add(S.turned("OIL CAP", "black" if k.cover != "tall" else "dark", [(.034, 0), (.036, .004), (.036, .022), (.028, .028), (0, .028)], (x1 - .12, .06, k.top - .004), (x1 - .12, .06, 9), 16), rbox("OIL CAP GRIP", "black", (.052, .010, .010), (x1 - .12, .06, k.top + .028), .003, 1))
    D.badge(b, m, k.top - (.05 if k.cover == "tall" else .034), hw - (.028 if k.cover == "tall" else .012), 1, .20, .034, "dark")


def housing(b, k):
    """The flywheel's housing with the timing case above it: the widest casting, at the rear."""
    c = b.c
    R = .272 if k.n == 6 else .232
    n = 48 if c else 14
    top = k.deck + k.head * .55
    def ring(g, up):
        """Round below and up to its shoulders, then narrower and upright to the head."""
        r, w = R + g, wall(k, k.deck) + .012 + g
        t = math.atan2(math.sqrt(max(0.0, r * r - w * w * .92)), w * .96)       # where the round meets the upright part
        m = n // 2
        q = np.linspace(-math.pi / 2, t, m - 3)
        side = [(r * math.cos(a), r * math.sin(a)) for a in q] + [(w, r * math.sin(t) + .045), (w, up + g - .03), (w - .03, up + g)]
        return np.array(side + [(-y, z) for y, z in side[::-1]])
    seen = b.v._got.get("open", True) and c                           # nothing bolted to it: one looks in at the flywheel
    rf = R - .050

    def hole(q):
        a = np.linspace(-math.pi / 2, math.pi / 2, len(ring(0, top)) // 2)
        side = [(q * math.cos(t), q * math.sin(t)) for t in a]
        return np.array(side + [(-y, z) for y, z in side[::-1]])
    b.add(S.loft("FLYWHEEL HOUSING", "cast_alu", [*([(.078, hole(.06)), (.074, hole(rf + .008)), (.010, hole(rf + .014)), (0, hole(rf + .018))] if seen else []), (0, ring(0, top)), (.018, ring(0, top)), (.022, ring(-.016, top - .006)), (.10, ring(-.022, top - .008)), (.130, ring(-.012, top)), (.150, ring(-.010, top))], "x", 36))
    if c:
        D.flange_bolts(b, "HOUSING BOLT", .018, 0, 0, R - .010, 16, 1, -160, -20)
        for t in np.radians((200, 222, 244, 270, 296, 318, 340)):
            b.add(rbox("HOUSING RIB", "cast_alu", (.075, .008, .030), (.060, 0, -R + .022), .003, 1).moved(np.array([[1., 0, 0], [0, math.cos(t + math.pi / 2), -math.sin(t + math.pi / 2)], [0, math.sin(t + math.pi / 2), math.cos(t + math.pi / 2)]])))
        for s in (1, -1):                                             # the bosses the rear mounts sit on
            b.add(S.bolts("HOUSING BOLT", "steel", [(.022, s * y, z) for y, z in ((wall(k, k.deck) + .002, k.deck - .02), (wall(k, k.deck) + .012, k.deck * .55), (R * .88, .10))], (1, 0, 0), .016, .010))
        b.add(S.turned("TIMING PLUG", "black", [(0, 0), (.026, 0), (.026, .008), (0, .010)], (.075, R * .62, R * .62), (.075, 9, 9), 14), rbox("TIMING COVER", "cast_alu", (.012, 2 * wall(k, k.deck) - .04, k.head), (.004, 0, k.deck + k.head * .05), .004, 1))
    if seen:
        b.spin("crank", (0, 0, 0))
        teeth = np.arange(110) * 2 * math.pi / 110
        ring_ = np.array([[(rf - .004 + h) * math.cos(t + d), (rf - .004 + h) * math.sin(t + d)] for t in teeth for d, h in ((-.017, 0), (-.009, .009), (.009, .009), (.017, 0))])
        b.add(S.turned("FLYWHEEL", "steel", [(.050, 0), (rf - .040, 0), (rf - .034, -.012), (rf - .010, -.012), (rf - .004, -.006), (rf - .004, .036), (.050, .036)], (.030, 0, 0), (1, 0, 0), 56, node="crank"), S.loft("FLYWHEEL TEETH", "castiron", [(.040, ring_), (.054, ring_)], "x", 25, "crank"),
              S.bolts("FLYWHEEL BOLT", "steel", [(.018, (rf - .021) * math.cos(t), (rf - .021) * math.sin(t)) for t in np.radians(np.arange(12) * 30 + 10)], (-1, 0, 0), .015, .010, "crank"),
              S.turned("FLYWHEEL HUB", "castiron", [(0, .004), (.050, .004), (.058, 0), (.058, -.006), (0, -.006)], (.030, 0, 0), (1, 0, 0), 24, node="crank"),
              S.bolts("FLYWHEEL BOLT", "steel", [(.026, .042 * math.cos(t), .042 * math.sin(t)) for t in np.radians(np.arange(10) * 36)], (-1, 0, 0), .014, .010, "crank"),
              *[S.turned("FLYWHEEL HOLE", "dark", [(0, 0), (.010, 0), (.010, .0008), (0, .0008)], (.0305, .140 * math.cos(t), .140 * math.sin(t)), (-1, .140 * math.cos(t), .140 * math.sin(t)), 10, node="crank") for t in np.radians(np.arange(8) * 45)])


# --------------------------------------------------------------------------------------------- the left side: air, fuel, brains
def left(b, k):
    c = b.c
    cyl, p = cylinders(k)
    hw = wall(k, k.deck) + .006
    x0, x1 = cyl[-1] - p * .30, cyl[0] + p * .42
    zm, ym = k.deck + k.head * .42, hw + .075
    n = 18 if c else 8
    r = lambda g: S.ring(.044 - g, .056 - g, 3.0, n, ym, zm)                                           # noqa: E731
    b.add(S.loft("INTAKE MANIFOLD", "cast_alu", [(x0, r(.020)), (x0 + .008, r(.004)), (x0 + .02, r(0)), (x1 - .02, r(0)), (x1 - .008, r(.004)), (x1, r(.020))], "x", 40))
    runners = [rbox("INTAKE RUNNER", "cast_alu", (p * .46, .075, .058), (x, hw + .026, zm - .004), .010, 1) for x in cyl]
    if b.near:
        b.add(*runners)
    if c:
        b.add(*[rbox("INTAKE FLANGE", "cast_alu", (p * .80, .012, .092), (x, hw + .006, zm - .002), .005, 1) for x in cyl], S.bolts("INTAKE BOLT", "steel", [(x + s * p * .33, hw + .012, zm + q) for x in cyl for s in (1, -1) for q in (-.036, .036)], (0, 1, 0), .013, .010),
              *[rbox("INTAKE RIB", "cast_alu", (.008, .092, .118), (x + p / 2, ym, zm), .010, 1) for x in cyl[1:]])
        D.badge(b, (x0 + x1) / 2 - p * .1, zm, ym + .042, 1, .17, .036, "cast_alu")
    # the elbow that brings the cooled air, and its valve: it bends forward over the belts
    xe = x1 - .02
    if b.v._got.get("under", False):
        return left_low(b, k, cyl, p)
    # The low floor uses a shorter elbow. The cooler picks up this same
    # port, including the tilt of the mounted engine.
    rise = .11 if b.v._got.get("low_elbow") else .18
    pts = [(xe, ym, zm), (xe + .050, ym + .002, zm + .012), (xe + .085, ym + .006, zm + .055), (xe + .090, ym + .010, zm + min(.120, rise-.03)), (xe + .115, ym + .012, zm + rise-.015), (xe + .165, ym + .012, zm + rise)]
    b.ports["charge_in"] = pts[-1]
    if k.cover != "single":
        D.pipe(b, "CHARGE AIR PIPE", "cast_alu", pts, .047, 18, 6)
        if c:
            b.add(S.turned("CHARGE AIR PIPE", "cast_alu", [(.047, 0), (.054, 0), (.054, .012), (.047, .014)], pts[-1], np.array(pts[-1]) * 2 - np.array(pts[-2]), 18), rbox("THROTTLE", "black", (.075, .060, .075), (xe + .080, ym + .052, zm + .060), .010, 1))
            D.plug(b, (xe + .080, ym + .080, zm + .060), (0, 1, 0))
            d = np.array(pts[1]) - np.array(pts[0])
            D.clamp(b, np.array(pts[0]) + d * .55, d, .0475)
    else:
        D.pipe(b, "CHARGE AIR PIPE", "cast_alu", [*pts[:3], pts[-1]], .046, 16, 5)
    fuel(b, k, cyl, p, hw, zm, ym)
    left_low(b, k, cyl, p)


def fuel(b, k, cyl, p, hw, zm, ym):
    """Common rail with a pipe to each cylinder; gas: a wide rail with valves; older: the pump low at the side with six pipes."""
    c = b.c
    zr = k.deck + k.head - .008
    x0, x1 = cyl[-1] - p * .25, cyl[0] + p * .25
    if k.fuel == "rail":
        b.add(tube("FUEL RAIL", "steel", [(x0, hw + .040, zr + .010), (x1, hw + .040, zr + .010)], .0165, 12 if c else 5))
        if not c:
            return
        for x in cyl:
            b.add(tube("FUEL PIPE", "steel", [(x + p * .18, hw + .040, zr + .022), (x + p * .18, hw + .040, zr + .050), (x + p * .10, hw + .020, zr + .062), (x, hw + .014, zr + .040), (x, hw - .006, zr + .006)], .0042, 6, spline=4),
                  *[S.turned("PIPE NUT", "zinc", [(0, 0), (.0085, 0), (.0085, .015), (0, .015)], (x + p * .18, hw + .040, zr + .024), (x + p * .18, hw + .040, 9), 6)], rbox("RAIL CLAMP", "black", (.018, .042, .044), (x - p * .32, hw + .034, zr + .008), .004, 1))
        b.add(S.turned("RAIL SENSOR", "zinc", [(0, 0), (.013, 0), (.013, .02), (.009, .022), (.009, .05), (0, .05)], (x0, hw + .040, zr + .010), (x0 - 1, hw + .040, zr + .010), 10))
        D.loom(b, [(x1 + .02, hw + .006, zr + .075), (x1 - p, hw + .002, zr + .080), ((x0 + x1) / 2, hw + .002, zr + .080), (x0 + p * .5, hw + .002, zr + .080), (x0 - .01, hw + .03, zr + .03), (x0 - .005, hw + .075, zm - .10)], .011)
        for x in cyl:                                                 # each injector's plug
            D.plug(b, (x + p * .06, hw - .012, zr + .040), (0, .55, .84), (.022, .030, .016))
    elif k.fuel == "gas":
        b.add(tube("GAS RAIL", "stainless", [(x0, hw + .038, zr + .016), (x1, hw + .038, zr + .016)], .024, 14 if c else 5))
        if c:
            b.add(*[S.turned("GAS VALVE", "zinc", [(0, 0), (.016, 0), (.016, .03), (.021, .032), (.021, .066), (0, .066)], (x, hw + .036, zr - .014), (x, hw + .080, zr - .062), 12) for x in cyl], rbox("GAS REGULATOR", "cast_alu", (.12, .080, .12), (x0 - .06, hw + .070, zr - .005), .016, 2),
                  tube("GAS PIPE", "stainless", [(x0 - .06, hw + .07, zr - .06), (x0 - .06, hw + .10, zr - .16), (x0 - .075, hw + .10, .06)], .013, 9, spline=4))
            for x in cyl:
                D.plug(b, (x, hw + .082, zr - .064), (0, .7, -.7), (.018, .024, .016))
            D.loom(b, [(x1, hw + .100, zr - .02), ((x0 + x1) / 2, hw + .104, zr - .02), (x0, hw + .104, zr - .02), (x0 - .02, hw + .10, zr - .12)], .010)
    else:
        zp, yp, L = .150, hw + .085, .46
        xp = cyl[1] + p * .2
        b.add(rbox("INJECTION PUMP", "cast_alu", (L, .105, .120), (xp - L / 2, yp, zp), .012, 2 if c else 0), rbox("INJECTION PUMP", "castiron", (L - .06, .070, .060), (xp - L / 2, yp - .008, zp + .085), .008, 1))
        if c:
            b.add(S.turned("PUMP GOVERNOR", "cast_alu", [(0, 0), (.066, 0), (.070, .01), (.070, .11), (.050, .13), (0, .13)], (xp - L, yp, zp + .012), (xp - L - 1, yp, zp + .012), 22), S.turned("PUMP DRIVE", "castiron", [(0, 0), (.050, 0), (.050, .05), (.030, .052), (.030, .13), (0, .13)], (xp, yp, zp + .005), (xp + 1, yp, zp + .005), 18))
            for q, x in enumerate(cyl):
                a = xp - .055 - q * .064
                b.add(S.turned("PUMP OUTLET", "zinc", [(0, 0), (.011, 0), (.011, .022), (0, .022)], (a, yp - .008, zp + .113), (a, yp - .008, 9), 6),
                      tube("FUEL PIPE", "steel", [(a, yp - .008, zp + .13), (a, yp - .004, zp + .19), (a + (x - a) * .25, yp + .024 + .004 * q, zp + .235 + .006 * q), (a + (x - a) * .8, yp + .024 + .004 * q, zr - .055 + .006 * q), (x, yp - .03, zr - .01), (x, hw - .004, zr + .004)], .0042, 6, spline=5))


def compressor_and_pumps(b, k):
    """On the timing case at the left: the air compressor, the steering pump before it."""
    c, w = b.c, lambda z: wall(k, z)
    if k.n == 8:                                                      # below the bank there is room for a small one only
        q = D.Drive(b.v)
        D.compressor(q, 0, 0, 0, 1)
        for p in q.out:
            p.V = p.V * .66 + [.152, .272, -.014]                     # (a smaller one of the same build)
        b.add(*q.out)
        if c:
            b.add(S.turned("STEERING PUMP", "cast_alu", [(0, 0), (.036, 0), (.040, .008), (.040, .060), (.030, .072), (0, .072)], (.288, .268, -.018), (9, .268, -.018), 16))
            D.pipe(b, "COMPRESSOR PIPE", "stainless", [(.170, .285, .103), (.135, .290, .105), (.095, .296, .088), (.070, .298, .050), (.030, .296, .010)], .009, 9, 4)
            b.add(rbox("PIPE BRACKET", "zinc", (.020, .070, .008), (.045, .272, .000), .002, 1), S.turned("PIPE NUT", "zinc", [(0, 0), (.015, 0), (.015, .022), (0, .022)], (.036, .296, .011), (-9, .296, .008), 6))
        return
    D.compressor(b, .152, min(w(.10) + .088, .248), k.deck * .36, 1)
    if c:
        D.pipe(b, "COMPRESSOR PIPE", "stainless", [(.30, w(.1) + .10, k.deck * .36 + .235), (.31, w(.1) + .10, k.deck * .36 + .285), (.24, w(.1) + .125, k.deck * .36 + .30), (.12, w(.1) + .135, k.deck * .36 + .26), (.04, w(.1) + .135, .12)], .011, 9, 5)
        b.add(S.turned("PIPE NUT", "zinc", [(0, 0), (.018, 0), (.018, .026), (0, .026)], (.047, w(.1) + .135, .138), (.035, w(.1) + .135, -.03), 6), rbox("PIPE BRACKET", "zinc", (.022, .075, .010), (.055, w(.1) + .102, .150), .002, 1))
        b.add(S.turned("STEERING PUMP", "cast_alu", [(0, 0), (.052, 0), (.056, .010), (.056, .080), (.040, .096), (0, .096)], (.352, w(.10) + .110, k.deck * .36 - .02), (9, w(.10) + .110, k.deck * .36 - .02), 18))
        D.pipe(b, "STEERING PIPE", "rubber", [(.40, w(.10) + .110, k.deck * .36 - .02), (.41, w(.10) + .120, k.deck * .36 - .05), (.38, w(.10) + .080, -.04), (.30, w(.10) + .060, -.13)], .012, 8, 4)


def left_low(b, k, cyl, p):
    """What hangs on the block's left side: control unit, compressor at the timing case, fuel filters, oil filter housing, pumps."""
    c, w = b.c, lambda z: wall(k, z)
    if b.near:                                                        # the water gallery cast on the block, its covers
        b.add(rbox("WATER GALLERY", b.paint, (k.L - .24, .050, .075), (k.L / 2 + .06, w(.27) + .012, k.deck - .085), .018, 2 if c else 0))
    if c:
        b.add(*[rbox("SIDE COVER", b.paint, (p * .82, .014, .105), (x, w(.10) + .016, .115), .012, 1) for x in cyl[::2]], S.bolts("SIDE COVER BOLT", "steel", [(x + s * p * .34, w(.10) + .023, .115 + q) for x in cyl[::2] for s in (1, -1) for q in (-.040, .040)], (0, 1, 0), .013, .009))
        D.pipe(b, "FUEL PIPE", "steel", [(.36, w(.2) + .05, .22), (.46, w(.2) + .045, .245), (k.L - .30, w(.2) + .045, .245), (k.L - .20, w(.2) + .05, .20), (k.L - .19, w(.2) + .05, .10)], .006, 7, 4)
        D.pipe(b, "WATER PIPE", "steel", [(.36, k.wide + .018, -.015), (.44, k.wide + .020, -.020), (k.L - .20, k.wide + .020, -.020), (k.L - .09, k.wide + .018, .02), (k.L - .05, k.wide * .8, .09)], .013, 9, 4)
    compressor_and_pumps(b, k)
    if k.cover == "single":                                           # an older one has no control unit
        xs = (.56,) if k.n == 4 else (.50, .62)
        for x in xs:
            D.filters(b, "FUEL FILTER", (x, w(.10) + .095, .13), .18, .046, "mark_blue", "castiron")
        b.add(rbox("FILTER HEAD", "castiron", (.24 if len(xs) > 1 else .12, .090, .035), (np.mean(xs), w(.1) + .080, .146), .008, 1))
        return
    two = k.L > 1.15                                                  # room for both fuel filters between the steering pump and the control unit
    xe = (.775 if two else .665) if k.n == 6 else cyl[len(cyl) // 2] - .06
    E = (.215, .036, .200)
    ye, ze = w(.07) + .034, .068
    b.add(rbox("CONTROL UNIT", "black", E, (xe, ye + .018, ze), .008, 1))
    if c:
        b.add(*[rbox("CONTROL UNIT RIB", "black", (.0045, .010, E[2] - .05), (xe + q, ye + .038, ze), 0, 0) for q in np.linspace(-.09, .02, 10)],
              *[S.turned("CONTROL UNIT FOOT", "rubber", [(0, 0), (.013, 0), (.013, .016), (0, .016)], (xe + sx * .095, ye, ze + sz * .088), (xe + sx * .095, -9, ze + sz * .088), 10) for sx in (1, -1) for sz in (1, -1)])
        for q in (-.052, 0, .052):
            b.add(rbox("PLUG", "black", (.052, .052, .036), (xe + .066, ye + .055, ze + q), .006, 1), rbox("PLUG LOCK", "yellow_hose", (.008, .056, .040), (xe + .046, ye + .056, ze + q), .002, 1))
            D.loom(b, [(xe + .092, ye + .060, ze + q), (xe + .125, ye + .058, ze + q + .01), (xe + .148, ye + .040, ze + .10), (xe + .150, ye + .022, .19 + q * .2), (xe + .152, ye + .008, k.deck - .02)], .010, clip=False)
        D.loom(b, [(xe + .150, ye + .010, k.deck - .03), (xe + .02, ye + .012, k.deck - .045), (.52, ye + .010, k.deck - .045), (.40, ye + .06, k.deck + .05)], .013)
        D.loom(b, [(xe + .12, w(.3) + .050, k.deck - .055), (xe + .10, w(.3) + .062, k.deck - .125), (xe - .02, w(.3) + .062, k.deck - .128), (.55, w(.3) + .060, k.deck - .130), (.44, w(.3) + .055, k.deck - .125)], .014, every=.12)
        b.add(*[rbox("BRACKET", "zinc", (.030, .050, .004), (x, w(.3) + .035, k.deck - .145), .001, 1) for x in (.60, xe + .06)])
        D.loom(b, [(xe + .15, ye + .012, .10), (xe + .19, ye - .006, -.02), (xe + .19, ye - .002, -.075), (cyl[0] + p * .2, ye, -.078), (k.L - .02, ye - .02, -.05)], .010)
    # the oil filter stands in its housing with a black screwed cup; the fuel filters hang
    xo = cyl[0] - .042 if k.n == 6 else cyl[0] - .02
    yo = w(.20) + .080
    b.add(S.turned("OIL FILTER HOUSING", "cast_alu", [(0, 0), (.040, 0), (.056, .018), (.058, .10), (.062, .104), (.062, .122), (0, .122)], (xo, yo, .085), (xo, yo, 9), 24 if c else 8),
          S.turned("OIL FILTER CUP", "black", [(.058, 0), (.060, .004), (.060, .024), (.052, .030), (.050, .085), (.040, .100), (.020, .104), (.018, .122), (0, .122)], (xo, yo, .207), (xo, yo, 9), 24 if c else 8))
    if c:
        b.add(*[rbox("OIL FILTER RIB", "black", (.005, .008, .055), (xo + .053 * math.cos(t), yo + .053 * math.sin(t), .248), 0, 0) for t in np.arange(12) * math.pi / 6],
              rbox("OIL COOLER", "cast_alu", (.24, .050, .15), (xo + .008, w(.18) + .022, .175), .012, 2), S.bolts("OIL COOLER BOLT", "steel", [(xo + .008 + sx, w(.18) + .047, .175 + sz) for sx in (-.105, 0, .105) for sz in (-.063, .063)], (0, 1, 0), .013, .009),
              *D.ribs_x("OIL COOLER RIB", "cast_alu", np.linspace(xo - .085, xo + .10, 7), w(.18) + .046, 1, .12, .23, .008))
    xf = .525 if k.n == 6 else xe - .16
    for q in (0, 1) if k.n == 6 and two else (0,):
        D.filters(b, "FUEL FILTER", (xf + .115 * q - .03, w(.10) + .098, .150), .185 - .03 * q, .046, "plate_white" if q == 0 else "clear_cup")
    b.add(rbox("FILTER HEAD", "cast_alu", (.24 if two else .12, .110, .036), (xf + (.028 if two else -.03), w(.17) + .068, .172), .010, 1))
    if c:
        under = b.v._got.get("under", False)
        feed = (xf - .08, w(.17) + .07, k.deck - .045 if under else k.deck + .01)
        D.pipe(b, "FUEL HOSE", "black", [(xf + .02, w(.17) + .10, .19), (xf + .02, w(.17) + .11, .235), (xf - .06, w(.17) + .09, k.deck - .08), feed], .008, 7, 4)
        y, z = w(.2) + .055, k.deck + k.head * .10
        b.add(S.turned("FUEL PUMP", "cast_alu", [(0, 0), (.055, 0), (.058, .008), (.058, .075), (.048, .085), (.030, .088), (.030, .12), (0, .12)], (.150, y, z), (9, y, z), 18))
        if under:
            # The closed cab has only the lower engine. Connect the filter
            # hose to the pump below the manifold, clear of the solid floor.
            if k.n == 4:  # The shorter block has its filter behind the pump.
                path = [feed, (.10, y, z), (.15, y, z)]
            else:
                # Pass inside the intake rib and over the compressor head.
                h = max(k.deck - .003, k.deck * .36 + .232 + .005)
                path = [feed, (.393, y - .010, h), (.306, y - .010, h), (.284, y, h), (.27, y, z)]
        else:
            path = [(.24, w(.2) + .09, k.deck + k.head * .30), (.25, w(.2) + .10, k.deck + k.head * .8), (cyl[-1] - p * .1, wall(k, k.deck) + .046, k.deck + k.head + .03)]
        b.add(tube("FUEL PIPE", "steel", path, .0042 if under else .0055, 7, spline=4))


# --------------------------------------------------------------------------------------------- the right side: exhaust
def right(b, k):
    c = b.c
    cyl, p = cylinders(k)
    hw = wall(k, k.deck) + .006
    zm, ym = k.deck + k.head * .30, -(hw + .066)
    xt = cyl[k.n // 2] + (p * .55 if k.n == 6 else p * .4)              # over the middle
    zt, yt = max(k.deck * .82, .24 + .075 * k.turbo), -(k.wide + .125 * k.turbo)
    # the manifold: a pipe along, swelling between its sliding joints, a branch to each cylinder
    x0, x1 = cyl[-1] - p * .15, cyl[0] + p * .15
    b.add(tube("EXHAUST MANIFOLD", "hot", [(x0, ym, zm), (x0 + .01, ym, zm), (x1 - .01, ym, zm), (x1, ym, zm)], [.018, .036, .036, .018], 16 if c else 7))
    if b.near:
        b.add(*[tube("EXHAUST BRANCH", "hot", [(x, -hw + .004, zm + .010), (x, -hw - .030, zm + .010), (x + (.02 if x < xt else -.02), ym, zm)], [.030, .029, .031], 12 if c else 5) for x in cyl])
    if c:
        b.add(*[plate("EXHAUST FLANGE", "hot", rounded([(x - p * .30, zm - .036), (x + p * .30, zm - .036), (x + p * .30, zm + .056), (x - p * .30, zm + .056)], .016, 3), SIDE, -hw - .014, -hw, .002) for x in cyl],
              S.bolts("EXHAUST NUT", "zinc", [(x + s * p * .235, -hw - .014, zm + .010 - s * .032) for x in cyl for s in (1, -1)], (0, -1, 0), .017, .014))
        for q in range(1, k.n, 2):                                    # the joints that slide when it gets hot
            x = cyl[q] - p * .5
            if x > x0 + .05:
                b.add(S.turned("EXHAUST JOINT", "hot", [(.036, 0), (.043, .004), (.043, .012), (.039, .016), (.043, .020), (.043, .028), (.036, .032)], (x - .016, ym, zm), (9, ym, zm), 16))
    t = D.turbo(b, xt, yt, zt, k.turbo)
    g = t["gas_in"]
    D.pipe(b, "EXHAUST MANIFOLD", "hot", [(xt - .02, ym, zm), (xt - .05, ym - .006, zm - .035), (g[0], (g[1] + ym) / 2, (g[2] + zm) / 2), tuple(g)], .036, 14, 4)
    # exhaust out: a bend down behind the turbine, its bellows; the rest belongs to the truck
    o = t["gas_out"]
    y, z = min(o[1], -.560), o[2]                                     # over the frame's rail, then down outside it
    out = [tuple(o + [.01, 0, 0]), tuple(o + [-.06, 0, -.002]), (max(o[0] - .20, .22), y, z - .01), (.160, y, z - .02), (.103, y, z - .07), (.090, y, .10)]
    b.ports["exhaust"] = (.090, y, .0)
    D.pipe(b, "EXHAUST PIPE", "hot", out, .056 * k.turbo ** .5, 18, 6)
    if c:
        b.add(S.turned("EXHAUST BELLOWS", "stainless", [(.052 * k.turbo ** .5 + (.010 if q % 2 else 0), q * .010) for q in range(10)], out[-1], (out[-1][0], out[-1][1], -9), 20))
        b.add(plate("HEAT SHIELD", "stainless", rounded([(xt - .19, zt - .01), (xt - .02, zt - .01), (xt - .02, zt + .115), (xt - .19, zt + .115)], .03, 4), SIDE, yt - .102 * k.turbo, yt - .100 * k.turbo, 0), S.bolts("HEAT SHIELD BOLT", "zinc", [(xt - q, yt - .102 * k.turbo, zt + w) for q in (.17, .04) for w in (.010, .095)], (0, -1, 0), .012, .007))
    # air: in from the front of the turbo, out of it forward to the charge-air cooler
    if not b.v._got.get("under", False):
        a, e = t["air_in"], t["air_out"]
        xf = k.L + .03
        b.ports["charge_out"], b.ports["air"] = (xf, e[1] - .002, e[2] + .085), a + [.10, .02, .25]
        D.pipe(b, "AIR INTAKE PIPE", "cast_alu" if k.cover == "single" else "black", [tuple(a), tuple(a + [.05, 0, .004]), tuple(a + [.12, -.012, .05]), tuple(a + [.14, -.012, .14]), tuple(a + [.10, .02, .25])], .053 * k.turbo, 18, 6, True)
        D.pipe(b, "CHARGE AIR PIPE", "cast_alu", [tuple(e), tuple(e + [.01, -.004, .05]), tuple(e + [.07, -.004, .092]), (min(e[0] + .20, xf - .10), e[1] - .004, e[2] + .095), (xf, e[1] - .002, e[2] + .085)], .040 * k.turbo, 16, 5, True)
    if b.near:                                                        # the oil cooler under its long cover, the water pipe along the block
        b.add(rbox("OIL COOLER", "cast_alu", (k.L * .46, .060, .150), (k.L * .60, -(wall(k, .12) + .018), .135), .016, 2 if c else 0))
        b.add(tube("WATER PIPE", "cast_alu", [(.30, -(wall(k, .27) + .034), k.deck - .10), (k.L - .30, -(wall(k, .27) + .034), k.deck - .10), (k.L - .12, -(wall(k, .27) + .040), k.deck - .13), (k.L + .0, -(wall(k, .27) + .030), k.deck - .15)], .026, 14 if c else 6, spline=4 if c else 0))
    if c:
        xs = np.linspace(k.L * .60 - k.L * .21, k.L * .60 + k.L * .21, 7)
        b.add(S.bolts("OIL COOLER BOLT", "steel", [(x, -(wall(k, .12) + .048), .135 + q) for x in xs for q in (-.062, .062)], (0, -1, 0), .013, .009), *D.ribs_x("OIL COOLER RIB", "cast_alu", (xs[1:] + xs[:-1]) / 2, wall(k, .12) + .048, -1, .085, .185, .007),
              *[rbox("PIPE CLAMP", "steel", (.018, .060, .060), (x, -(wall(k, .27) + .034), k.deck - .10), .010, 1) for x in (.42, k.L - .36)])
        D.loom(b, [(.24, -(k.wide + .03), .06), (.34, -(wall(k, .1) + .058), .085), (.44, -(wall(k, .1) + .060), .045), (k.L * .6, -(wall(k, .1) + .062), .040), (k.L - .20, -(wall(k, .1) + .060), .050), (k.L - .10, -(wall(k, .1) + .02), .12)], .012)
        b.add(tube("STARTER CABLE", "red_hose", [(.34, -(k.wide + .075), .095), (.42, -(k.wide + .070), .080), (.52, -(k.wide + .040), .034), (k.L * .6, -(k.wide + .036), .036), (k.L - .24, -(k.wide + .030), .040), (k.L - .16, -(k.wide + .01), .09)], .009, 7, spline=4))
        # wires in two heavier runs along the block, the cooled exhaust's pipe to the front, what holds them
        zl, yl = k.deck - .165, wall(k, .25) + .040
        D.loom(b, [(.24, -yl, zl + .03), (.32, -(yl + .010), zl), (k.L * .5, -(yl + .012), zl - .004), (k.L - .30, -(yl + .010), zl), (k.L - .20, -(yl - .004), zl + .03)], .013, every=.12)
        D.pipe(b, "EXHAUST GAS PIPE", "stainless", [(.19, -(k.wide + .046), zl - .070), (.25, -(k.wide + .040), zl - .055), (.40, -(wall(k, .2) + .076), zl - .050), (k.L - .52, -(wall(k, .2) + .078), zl - .050), (k.L - .44, -(wall(k, .2) + .070), zl - .055), (k.L - .38, -(wall(k, .2) + .040), zl - .055)], .021, 14, 5, True)
        b.add(*[rbox("BRACKET", "zinc", (.026, .075, .005), (x, -(wall(k, .2) + .040), zl - .076), .001, 1) for x in (.36, k.L * .5)], *[S.turned("PIPE CLAMP", "zinc", [(.021, 0), (.024, 0), (.024, .016), (.021, .016)], (x, -(wall(k, .2) + .077), zl - .050), (9, -(wall(k, .2) + .077), zl - .050), 14) for x in (.42, k.L * .5)])
    # low: starter, oil filters, the pipe to the pan
    D.starter(b, .150, -(k.wide + .046), .045)
    if k.cover == "tall" or k.cover == "single":
        xs = k.L - np.array([.40, .29, .18] if k.cover == "tall" else [.40, .27])         # before the axle's air spring
        for x in xs:
            D.filters(b, "OIL FILTER", (x, -min(k.wide + .075, .288), -.040), .215, .054, "plate_white" if k.cover == "tall" else "mark_blue", "castiron")
        b.add(rbox("FILTER HEAD", "cast_alu", (.34 if k.cover == "tall" else .26, .130, .050), (float(np.mean(xs)), -(k.wide + .055), -.012), .012, 2 if c else 0))
    if c:
        b.add(tube("OIL DIPSTICK", "steel", [(k.L - .54, -(k.wide + .01), -k.wide * .9), (k.L - .53, -(k.wide + .04), -.02), (k.L - .53, -(wall(k, .12) + .062), .12), (k.L - .53, -(wall(k, .27) + .072), k.deck - .12)], .0055, 7, spline=4),
              rbox("OIL DIPSTICK GRIP", "yellow_hose", (.012, .012, .050), (k.L - .53, -(wall(k, .27) + .072), k.deck - .095), .004, 1))
        b.add(tube("STARTER CABLE", "red_hose", [(.34, -(k.wide + .046), .14), (.38, -(k.wide + .060), .13), (.42, -(k.wide + .03), .03), (.40, -(k.wide + .02), -.06)], .008, 7, spline=4))
        # the crankcase's breather
        b.add(S.turned("OIL SEPARATOR", "black", [(0, 0), (.05, 0), (.054, .008), (.054, .10), (.044, .115), (0, .118)], (k.L - .12, -(wall(k, .2) + .066), .137), (k.L - .12, -(wall(k, .2) + .066), 9), 20),
              tube("BREATHER HOSE", "rubber", [(k.L - .12, -(wall(k, .2) + .066), .252), (k.L - .12, -(wall(k, .2) + .070), .30), (k.L - .14, -(hw + .02), k.deck + .06), (k.L - .16, -(hw - .02), k.deck + k.head + .02)], .015, 10, spline=5))


# --------------------------------------------------------------------------------------------- the front: belts and fan
def front(b, k):
    c, L = b.c, k.L
    P = b.paint
    # the front cover and the water pump's housing
    b.add(plate("FRONT COVER", "cast_alu", rounded([(-k.wide * .95, -k.wide * .88), (k.wide * .95, -k.wide * .88), (k.wide * .80, .06), (k.wide * .74, k.deck - .02), (-k.wide * .74, k.deck - .02), (-k.wide * .80, .06)], .03, 4 if c else 1), D.ACROSS, L, L + .020, .004 if c else 0))
    xb = L + .058                                                     # the belts run here
    rc = .128 if k.n == 6 else .108
    s = k.deck / .41
    # The back idler has a slotted foot. Scaling it further out on the
    # tall six wraps the belt right round it and across its incoming run.
    idler = min(s, 1.) if c else s
    wheels = [("crank", 0.0, 0.0, rc, 1), ("pulley_1", .205 * s, .135 * s + UP, .036, 1), ("pulley_2", .165 * s, .305 * s, .034, 1), ("pulley_3", .040 * s, .215 * s, .038, -1), ("pulley_4", -.115 * s, .235 * s, .082 * s, 1), ("pulley_5", -.192 * idler, .070 * idler, .034, -1)]
    zf = .365 * k.deck / .41 if k.n < 8 else .30                                               # the fan sits on a bearing of its own above the crankshaft
    if c:
        D.flange_bolts(b, "FRONT COVER BOLT", L + .020, 0, 0, k.wide * .80, 10, 1, -170, -10, .013)
    for name, y, z, r, way in wheels:
        q = name == "crank"
        D.pulley(b, name, xb, y, z, r, .030, 0 if not q else 6, ratio=(1 if way > 0 else -1) * rc / r, damper=q)
        if not q:
            b.add(S.turned("PULLEY BEARING", P if r > .05 else "cast_alu", [(0, 0), (min(r * .9, .045), 0), (.024, .038 - .0), (0, .038)], (L + .018, y, z), (9, y, z), 14 if c else 6))
    # Leave 0.5 mm clear of the lips at each side of the 22 mm land.
    width = .021 if c else .026
    D.belt(b, xb + (.030-width)/2, width, [(y, z, r, way) for _n, y, z, r, way in wheels])
    yt, zt = .040 * s, .215 * s                                       # the tensioner's arm with its spring in a drum
    if c:
        b.add(plate("BELT TENSIONER", "cast_alu", np.r_[kit.circle(yt, zt, .026, 12, 0, 180), kit.circle(yt + .015, zt - .105, .036, 12, 180, 360)], D.ACROSS, L + .022, L + .046, .004), S.turned("BELT TENSIONER", "cast_alu", [(0, 0), (.040, 0), (.040, .022), (.012, .026), (0, .026)], (L + .020, yt + .015, zt - .105), (9, yt + .015, zt - .105), 20))
    # alternator above on the left, cooling compressor below it, water pump on the right
    D.alternator(b, L + .030, .205 * s, .135 * s + UP, 1, .96)
    b.add(rbox("BRACKET", P, (.10, .10, .16), (L - .06, .150 * s, .22 * s), .012, 1 if c else 0))
    b.add(S.turned("COOLING COMPRESSOR", "cast_alu", [(0, 0), (.056, 0), (.060, .008), (.060, .16), (.050, .172), (0, .172)], (L + .030, .165 * s, .305 * s), (-9, .165 * s, .305 * s), 20 if c else 8))
    n = 26 if c else 8
    yw, zw = -.115 * s, .235 * s
    b.add(S.turned("WATER PUMP", "cast_alu", [(0, 0), (.088, 0), (.094, .010), (.088, .040), (.050, .046), (0, .046)], (L + .008, yw, zw), (9, yw, zw), n))
    # End the shorter return elbow behind the fan. The hose starts at this port.
    inlet = (L + .066, yw - .19, zw - .06) if b.v._got.get("low_elbow") else (L + .080, yw - .17, zw - .06)
    b.ports["water_in"], b.ports["water_out"] = inlet, (L + .055, yw - .042, k.deck + .162)
    D.pipe(b, "WATER PIPE", "cast_alu", [(L + .020, yw - .05, zw + .05), (L + .024, yw - .10, zw + .05), (L + .06, yw - .15, zw + .01), inlet], .030, 14, 5)
    if c:
        b.add(S.turned("THERMOSTAT", "cast_alu", [(0, 0), (.050, 0), (.054, .008), (.048, .05), (.036, .062), (.036, .11), (.040, .112), (.040, .12), (0, .12)], (L - .035, yw - .02, k.deck + .055), (L + .055, yw - .042, k.deck + .162), 20),
              S.bolts("WATER PUMP BOLT", "steel", [(L + .018, yw + .082 * math.cos(t), zw + .082 * math.sin(t)) for t in np.radians((20, 65, 110, 155, 200, 250, 300))], (1, 0, 0), .013, .010))
    xf = xb + .075
    b.add(S.turned("FAN BEARING", P, [(.060, 0), (.040, .02), (.036, xf - L - .035), (0, xf - L - .035)], (L + .018, 0, zf), (9, 0, zf), n))
    b.ports["fan"] = (xf + .02, 0, zf)
    if b.v._got.get("fan", True):
        D.fan(b, "fan", xf + .055, 0, zf, k.fan, 9, k.ring, rc / .10, hub=.36 * k.fan)


def mounts(b, k):
    """Four feet: cast arms to rubber blocks that stand on the rails' lower flange."""
    for x in (k.L - .075, .085):
        for s in (1, -1):
            D.foot(b, "ENGINE", x, s, *((k.wide - .02, .016, .054) if x > .3 else (.234 if k.n == 6 else .194,)))


def below(b, k):
    """Normal, under a closed cab: what one sees of an engine from the road and through the wheel arch, and no more."""
    P, w, z = b.paint, k.wide, k.deck + (.0 if k.n == 8 else k.head)
    sec = [(w, -w * .92), (w * 1.04, .05), (w * .8, z * .9), (-w * .8, z * .9), (-w * 1.04, .05), (-w, -w * .92)]
    pan(b, k)
    b.add(S.loft("ENGINE BLOCK", P, [(.0, np.array(sec)), (k.L, np.array(sec))], "x", 30))
    b.add(rbox("STARTER", "castiron", (.26, .10, .11), (.27, -(w + .05), .0), 0, 0), rbox("COMPRESSOR", "cast_alu", (.16, .13, .26), (.23, w + .05, .12), 0, 0), rbox("CONTROL UNIT", "black", (.24, .05, .14), (.56, w + .03, .04), 0, 0))
    for x in (k.L - .40, k.L - .28):
        b.add(S.turned("OIL FILTER", "plate_white" if k.cover == "tall" else "mark_blue", [(0, 0), (.054, 0), (.054, .20), (0, .20)], (x, -(w + .05), -.05), (x, -(w + .05), -9), 6))
    y = -.560
    b.add(tube("EXHAUST PIPE", "hot", [(.40, y, .30), (.16, y, .30), (.09, y, .20), (.09, y, .0)], .056, 6))
    b.boxes.append(((k.L, 2 * w, z + k.pan), (k.L / 2, 0, (z - k.pan) / 2)))


def engine(kind):
    k = KINDS[kind]

    def make(v):
        b = D.Drive(v)
        if not v.near:
            b.add(rbox("ENGINE", b.paint, (k.L, 2 * k.wide, k.deck + k.pan * .7), (k.L / 2, 0, (k.deck - k.pan * .7) / 2), 0, 0))
            if not v._got.get("under", False):
                b.add(rbox("ENGINE", "black" if k.cover == "low" else "cast_alu" if k.cover == "tall" else b.paint, (k.L - .18, 2 * k.wide * .8, k.top - k.deck), (k.L / 2 + .07, 0, (k.top + k.deck) / 2), 0, 0),
                      S.turned("ENGINE", "fan", [(0, 0), (k.fan, 0), (k.fan, .06), (0, .06)], (k.L + .12, 0, .365 * k.deck / .41), (9, 0, .365 * k.deck / .41), 8), rbox("ENGINE", "hot", (.36, .16, .16), (k.L * .5, -(k.wide + .10), k.deck * .85), 0, 0))
            b.boxes.append(((k.L, 2 * k.wide, k.top + k.pan), (k.L / 2, 0, (k.top - k.pan) / 2)))
            return b.done()
        if v._got.get("under", False) and not b.c:
            below(b, k)
            return b.done()
        block(b, k)
        housing(b, k)
        left(b, k)
        right(b, k)
        front(b, k)
        mounts(b, k)
        make.ports = b.ports                                       # (read by truck_drive.ports right after it made one)
        b.boxes.append(((k.L, 2 * k.wide, k.top + k.pan), (k.L / 2, 0, (k.top - k.pan) / 2)))
        return b.done()
    return make
