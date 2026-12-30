"""Road marking truck (task 0894f, new): a deck with heated kettles or pressure tanks, a compressor behind the cab, the glass beads, a platform at the rear with a seat for the
man who steers the guns. Things of their own: the marking unit between the axles, left or right, and the sighting arm on the bumper."""
from __future__ import annotations

from ..paint import Ready
from ..truck_frame import Body, Field, Option, Thing
from ._booms import SUB, Rig, math, np, rounded

Y, DECK = 1.22, SUB + .10
ENGINE = .98                                                # the compressor's box behind the cab
PLATFORM = 1.30                                             # the rear man's place


def places(v):
    """Where each vessel stands: [(from, to)] between the compressor and the platform."""
    a, e = ENGINE + .16, v.length - PLATFORM - .10
    n = 2 if v.kind == "kettles" or e - a < 3.0 else 3
    gap = .34
    w = min(1.75 if v.kind == "kettles" else 1.15, (e - a - gap * (n - 1)) / n)
    free = (e - a - n * w) / (n - 1)
    return [(a + k * (w + free), a + k * (w + free) + w) for k in range(n)]


def deck(b, v):
    L = v.length
    b.box("DECK", "alu", (.0, L), (-Y, Y), (SUB + .07, DECK), .006)
    b.chequer((.03, L - .03), (-Y + .03, Y - .03), DECK, pitch=.095)
    for d in np.arange(.3, L - .1, .6) if b.near else ():
        b.box("CROSS BEARER", "chassis", (d - .03, d + .03), (-Y + .04, Y - .04), (SUB, SUB + .07), 0)
    for s in (1, -1):
        b.box("DECK EDGE", "body", (0, L), tuple(sorted((s * (Y - .008), s * (Y + .020)))), (SUB - .03, DECK + .015), .008)
    b.box("DECK EDGE", "body", (L - .008, L + .0), (-Y - .02, Y + .02), (SUB - .03, DECK + .015), .004)


def compressor(b, v):
    """A silenced box with louvred doors, an exhaust and a cooler's grille on top."""
    z0, z1, w = DECK, DECK + 1.42, 1.10
    b.box("ENGINE BOX", "body", (.06, ENGINE), (-w, w), (z0, z1), .045, 3)
    b.box("ENGINE FOOT", "black", (.08, ENGINE - .02), (-w + .02, w - .02), (z0 - .002, z0 + .07), 0)
    for s in (1, -1):
        for a, c in ((.13, .48), (.56, .91)) if b.near else ():
            b.box("ENGINE DOOR", "body", (a - .015, c + .015), tuple(sorted((s * w, s * (w + .012)))), (z0 + .14, z1 - .10), .010)
            for z in np.arange(z0 + .24, z1 - .22, .062) if b.close else (z0 + .5, z0 + .9):
                b.box("LOUVRE", "black", (a + .03, c - .03), tuple(sorted((s * (w + .010), s * (w + .016)))), (z, z + .030), 0)
                if b.close:
                    b.box("LOUVRE LIP", "body", (a + .025, c - .025), tuple(sorted((s * (w + .010), s * (w + .026)))), (z + .026, z + .034), .002)
        b.box("DOOR HANDLE", "black", (.49, .55), tuple(sorted((s * (w + .010), s * (w + .030)))), (z0 + .62, z0 + .76), .006)
    b.box("COOLER GRILLE", "black", (.20, .84), (-.62, .20), (z1 - .002, z1 + .012), .004)
    for y in np.arange(-.58, .18, .055) if b.close else ():
        b.box("GRILLE BAR", "grey", (.21, .83), (y, y + .012), (z1 + .012, z1 + .018), 0)
    b.pipe("EXHAUST", "worn_steel", [(.52, .66, z1 - .02), (.52, .66, z1 + .22), (.60, .66, z1 + .30)], .038, 14, bend=.08)
    return z1


def kettle(b, v, k, d0, d1):
    """A heated kettle: a clad box on a base frame with pockets for a fork lift, a drive box with its chain guard and motor on top, a mouth with a lid, the burner
    with its tall flue, the outlet with its valve. What was filled in ran down the side."""
    z0, z1, w = DECK + .19, DECK + 1.62, 1.02
    m = (d0 + d1) / 2
    paint = "mark_yellow" if v.paint == "yellow" else "mark_white"
    for s in (1, -1):                                                     # the base frame
        b.beam("KETTLE FRAME", "tar_dry", (d0 + .02, s * (w - .06), DECK + .10), (d1 - .02, s * (w - .06), DECK + .10), .09, .18, .006)
        for d in (m - .36, m + .36) if b.near else ():
            b.box("FORK POCKET", "black", (d - .11, d + .11), tuple(sorted((s * (w - .02), s * (w - .010)))), (DECK + .05, DECK + .15), .004)
    for d in (d0 + .06, d1 - .06):
        b.beam("KETTLE FRAME", "tar_dry", (d, -w + .02, DECK + .10), (d, w - .02, DECK + .10), .09, .18, .006)
    b.box("KETTLE", "body", (d0, d1), (-w, w), (z0, z1), .022, 2 if b.close else 1)
    n = max(2, round((d1 - d0) / .55))
    P = np.linspace(d0 + .05, d1 - .05, n + 1)
    for s in (1, -1) if b.near else ():
        for q0, q1 in zip(P, P[1:]):                                      # its skin: sheets with a gap between, screws along their edges
            b.box("SKIN PANEL", "body", (q0 + .004, q1 - .004), tuple(sorted((s * w, s * (w + .007)))), (z0 + .06, z1 - .06), .002)
        b.box("SKIN TRIM", "galv", (d0 + .01, d1 - .01), tuple(sorted((s * (w - .002), s * (w + .013)))), (z0 - .004, z0 + .045), .003)
        b.box("SKIN TRIM", "galv", (d0 + .01, d1 - .01), tuple(sorted((s * (w - .03), s * (w + .013)))), (z1 - .045, z1 + .006), .003)
        for d in (d0, d1):
            i = .035 if d == d0 else -.035
            b.box("SKIN TRIM", "galv", (min(d, d + i) - .004, max(d, d + i) + .004), tuple(sorted((s * (w - .03), s * (w + .012)))), (z0, z1), .003)
        b.dial((d0 + .24, s * (w + .011), z1 - .30), (0, s, 0), .055, .6 + .1 * k)
        b.stickers(d1 - .40, s * (w + .0075), z1 - .24, "y", s, "wpb")
    if b.close:
        for q in P[1:-1]:
            b.bolts([(q + i, w + .007, zz) for i in (-.02, .02) for zz in np.linspace(z0 + .10, z1 - .10, 6)], "y", .006, "steel", both=True)
    # the burner on the right, its flue; the outlet with a big valve on the left
    b.box("BURNER BOX", "grey", (m - .19, m + .19), (-w - .10, -w + .02), (z0 + .06, z0 + .34), .008)
    for z in np.arange(z0 + .11, z0 + .29, .045) if b.close else ():
        b.box("BURNER GRILLE", "black", (m - .15, m + .15), (-w - .102, -w - .098), (z, z + .020), 0)
    b.pipe("OUTLET", "steel", [(m + .20, w - .04, z0 + .16), (m + .20, w + .10, z0 + .16), (m + .20, w + .10, z0 - .02)], .042, 14, bend=.05)
    if b.near:
        b.tap((m + .20, w + .02, z0 + .16), (0, 1, 0), .046, "red_hose")
        b.dirt(paint, (m - .02, m + .42), w + .0075, (z0 + .02, z0 + .40), .78, .07, 3.5, lambda u, q: 1.1 - 2.6 * np.abs(q - .5), .004, 1, 21 + k)
    # on top: the mouth with its lid, the drive box and the motor, the flue
    b.box("KETTLE MOUTH", "stainless", (m - .32, m + .32), (.12, .74), (z1 - .01, z1 + .10), .008)
    with b.move(f"kettle_lid_{k}", (m, .12, z1 + .11), "x", 95.0, 95.0 if v.pose == "open" else 0.0):
        b.box("KETTLE LID", "stainless", (m - .34, m + .34), (.10, .76), (z1 + .10, z1 + .125), .008)
        b.pipe("LID HANDLE", "black", [(m - .10, .70, z1 + .12), (m - .10, .70, z1 + .17), (m + .10, .70, z1 + .17), (m + .10, .70, z1 + .12)], .009, 8, bend=.02)
    b.box("DRIVE BOX", "body", (m - .20, m + .34), (-.44, -.06), (z1 + .02, z1 + .20), .014)
    b.box("DRIVE FOOT", "tar_dry", (m - .24, m + .38), (-.48, -.02), (z1 - .002, z1 + .022), .004)
    b.lathe("STIRRER MOTOR", "black", [(0, 0), (.10, 0), (.10, .04), (.075, .06), (.075, .24), (.06, .27), (0, .27)], (m + .22, -.25, z1 + .195), "z", 24)
    b.lathe("STIRRER BEARING", "castiron", [(0, 0), (.09, 0), (.09, .03), (.05, .05), (.05, .09), (0, .09)], (m - .06, -.25, z1 + .195), "z", 20)
    b.bundle([(m + .30, -.25, z1 + .36), (m + .44, -.30, z1 + .34), (m + .46, -.52, z1 + .06), (m + .46, -w + .10, z1 + .03), (m + .46, -w - .035, z1 - .06), (m + .46, -w - .035, DECK + .06)], 2, .012, ties=3)
    b.pipe("CHIMNEY", "worn_steel", [(d1 - .20, -.78, z1 - .02), (d1 - .20, -.78, z1 + .46)], .062, 16)
    b.lathe("CHIMNEY FOOT", "worn_steel", [(.062, 0), (.12, 0), (.12, .015), (.07, .05), (.062, .05)], (d1 - .20, -.78, z1), "z", 18)
    b.lathe("CHIMNEY CAP", "worn_steel", [(0, 0), (.095, 0), (.10, .01), (0, .07)], (d1 - .20, -.78, z1 + .51), "z", 18)
    for q in (0, 2.1, 4.2) if b.near else ():
        b.pipe("CAP STAY", "worn_steel", [(d1 - .20 + .058 * math.cos(q), -.78 + .058 * math.sin(q), z1 + .43), (d1 - .20 + .080 * math.cos(q), -.78 + .080 * math.sin(q), z1 + .52)], .006, 5)
    b.handrail([(d0 + .06, -w + .05), (d1 - .06, -w + .05)], z1, .36, "second", .014, False, posts=1.0) if b.near else None
    if b.close:                                                           # what ran over: round the mouth, over the edge, down the side
        b.dirt(paint, (m - .46, m + .46), (.08, w), z1 + .0005, .66, .10, 1.0, None, .005, 1, 31 + k)
        b.dirt(paint, (m - .40, m + .42), w + .0145, (z1 - .05, z1), .75, .07, 1.0, None, .004, 1, 41 + k)
        b.dirt(paint, (m - .42, m + .44), w + .0075, (z0 + .30, z1 - .045), .80, .055, 7.0, lambda u, q: (1.10 - 1.0 * u) * (1 - (2 * q - 1) ** 4), .004, 1, 51 + k)
    return z1


def vessel(b, v, k, d0, d1, y, r, high, mat="body"):
    """An upright pressure tank on three legs: dished ends, a clamped lid, a gauge, a safety valve."""
    m, z0 = (d0 + d1) / 2, DECK + .20
    z1 = z0 + high
    n = 40 if b.close else 22 if b.near else 8
    dome = [(r * math.cos(t), .28 * r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 7 if b.near else 3)]
    b.lathe("PRESSURE TANK", mat, [*[(p, z0 - q) for p, q in dome[::-1]], *[(p, z1 + q) for p, q in dome]], (m, y, 0), "z", n)
    for q in (.6, 2.7, 4.8):
        c, s = math.cos(q), math.sin(q)
        b.beam("TANK LEG", "chassis", (m + (r - .03) * c, y + (r - .03) * s, DECK), (m + (r - .03) * c, y + (r - .03) * s, z0 + .16), .06, .06, .004)
    for z in (z0 + .02, z1 - .02) if b.near else ():
        b.lathe("TANK SEAM", mat, [(r - .002, z - .016), (r + .006, z - .012), (r + .006, z + .012), (r - .002, z + .016)], (m, y, 0), "z", n)
    t = z1 + .28 * r
    b.lathe("TANK COVER", "stainless", [(0, 0), (.19, 0), (.19, .045), (.15, .06), (0, .065)], (m, y, t - .03), "z", 26)
    for q in np.linspace(0, 2 * math.pi, 6, endpoint=False) if b.near else ():
        b.lathe("COVER KNOB", "black", [(0, 0), (.020, 0), (.020, .05), (0, .055)], (m + .165 * math.cos(q), y + .165 * math.sin(q), t + .01), "z", 8)
    if b.near:
        b.pipe("TANK PIPE", "stainless", [(m - r * .55, y, z1 + .05), (m - r * .55, y, t + .16), (m - r * .55, y - .16, t + .16)], .014, 8, bend=.03)
        s = 1 if y >= 0 else -1
        b.dial((m, y + s * (r + .02), z1 - .22), (0, s, 0), .05, .5 + .1 * k)
        b.tap((m, y + s * (r + .02), z0 + .10), (0, s, 0), .026, "red_hose")
    return t


def pump(b, v, got):
    """Between the vessels: the paint pump with its motor and filter, the valve block, and the pipes from every vessel to it and on to the units at both sides."""
    out = "stainless"
    if v.kind == "kettles":                                               # heated pipes along the left edge, from each outlet back to the rear
        a = got[0][1] if len(got) > 1 else got[0][1] + .1
        x = a + .17
        run = Y - .055
        for d0, d1 in got:
            m = (d0 + d1) / 2 + .20
            b.lathe("PIPE FLANGE", "steel", [(0, 0), (.075, 0), (.075, .022), (0, .022)], (m, 1.12, DECK + .15), "z", 18)
        b.pipe("PAINT PIPE", out, [(sum(got[0]) / 2 + .20, 1.12, DECK + .15), (sum(got[0]) / 2 + .20, 1.12, DECK + .065), (got[-1][1] + .02, 1.12, DECK + .065)], .034, 12, bend=.05)
        for d in np.arange(got[0][0] + .5, got[-1][1], .55) if b.near else ():
            b.box("PIPE CLIP", "galv", (d - .015, d + .015), (1.075, 1.165), (DECK, DECK + .102), .003)
    else:
        x = (got[0][1] + got[1][0]) / 2
        b.pipe("PAINT PIPE", out, [(got[0][0] + .2, 0, DECK + .07), (got[-1][1] - .1, 0, DECK + .07)], .030, 12)
        for d0, d1 in got:
            m = (d0 + d1) / 2
            for s in (1, -1):                                             # from the outlet under each tank
                b.pipe("PAINT PIPE", out, [(m, s * .60, DECK + .12), (m, s * .60, DECK + .07), (m, 0, DECK + .07)], .026, 10, bend=.04)
                if b.near:
                    b.tap((m, s * .30, DECK + .07), (0, s, 0), .034, "red_hose")
    if v.kind == "tanks":                                                 # a pump on a frame, filter jar, valve block between the first tanks
        b.box("PUMP FRAME", "chassis", (x - .14, x + .14), (-.34, .34), (DECK, DECK + .05), .004)
        b.lathe("PAINT PUMP", "castiron", [(0, 0), (.10, 0), (.12, .02), (.12, .15), (.09, .19), (0, .19)], (x, -.10, DECK + .20), "y", 22)
        b.lathe("PUMP MOTOR", "black", [(0, 0), (.075, 0), (.075, .20), (0, .20)], (x, .09, DECK + .20), "y", 18)
        b.lathe("FILTER", "stainless", [(0, 0), (.055, 0), (.055, .30), (.07, .30), (.07, .34), (0, .36)], (x, -.24, DECK + .05), "z", 18)
        b.box("VALVE BLOCK", "alu", (x - .06, x + .06), (-.40, .40), (DECK + .62, DECK + .72), .006)
        for q in (-.36, .36):
            b.beam("PUMP FRAME", "chassis", (x, q, DECK), (x, q, DECK + .63), .04, .04, .003)
        for k, q in enumerate(np.linspace(-.30, .30, 5)) if b.near else ():
            b.tap((x, q, DECK + .74), (0, 0, 1), .026, ("red_hose", "mark_blue")[k % 2])
            b.hose([(x, q, DECK + .62), (x + .02, q * .9, DECK + .45), (x + .01, q * .6, DECK + .10)], .011)
    else:                                                                 # kettles: the pump under the left edge is heated too, the cans and bags stand between them
        b.box("PAINT PUMP", "castiron", (x - .10, x + .10), (.86, 1.08), (DECK + .02, DECK + .30), .02)
        b.lathe("PUMP MOTOR", "black", [(0, 0), (.075, 0), (.075, .20), (0, .20)], (x, .66, DECK + .18), "y", 18)
        b.pipe("PAINT PIPE", out, [(x, 1.0, DECK + .28), (x, 1.0, DECK + .40), (x, 1.12, DECK + .40), (x, 1.12, DECK + .07)], .028, 10, bend=.05)
        b.ladder(x, .30, DECK, DECK + 1.60, .34, "rear", "alu", 0.0) if got[-1][0] - got[0][1] > .30 and b.near else None
    for s in (1, -1):                                                     # the rear end of the pipes: down through the deck's edge to the unit
        x1 = v.length - PLATFORM - .14
        b.box("OUTLET BLOCK", "alu", (x1 - .10, x1 + .10), tuple(sorted((s * 1.00, s * 1.20))), (DECK, DECK + .11), .006)
        if b.near:
            b.tap((x1 - .05, s * 1.10, DECK + .13), (0, 0, 1), .024, "red_hose")
            b.tap((x1 + .05, s * 1.10, DECK + .13), (0, 0, 1), .024, "mark_blue")


def platform(b, v):
    """The rear man's place: a seat on its post, wheel and panel, rails round it, a roof over it, a step down."""
    L = v.length
    a = L - PLATFORM
    side = 1 if v.seat == "left" else -1
    y, m = side * .72, L - .66
    b.pipe("SEAT POST", "black", [(m, y, DECK), (m, y, DECK + .46)], .045, 14)
    b.box("SEAT", "black", (m - .22, m + .20), (y - .23, y + .23), (DECK + .46, DECK + .55), .04, 3)
    b.sheet("SEAT BACK", "black", rounded([(m + .16, DECK + .56), (m + .23, DECK + .56), (m + .32, DECK + 1.06), (m + .26, DECK + 1.07)], .02, 3), "side", y - .21, y + .21, .015)
    # wheel and panel: he looks forward along the unit
    b.beam("PANEL POST", "black", (m - .62, y, DECK), (m - .55, y, DECK + .74), .07, .09, .006)
    c = np.array([m - .47, y, DECK + .84])
    n = np.array([.42, 0, .90])
    n /= np.linalg.norm(n)
    u, w = np.array([0, 1.0, 0]), np.array([n[2], 0, -n[0]])
    b.pipe("STEERING WHEEL", "black", [tuple(c + .17 * (math.cos(q) * u + math.sin(q) * w)) for q in np.linspace(0, 2 * math.pi, 25 if b.close else 13)], .013, 8)
    for q in (0, 2.1, 4.2):
        b.pipe("WHEEL SPOKE", "black", [tuple(c - .02 * n), tuple(c + .165 * (math.cos(q) * u + math.sin(q) * w))], .008, 6)
    b.pipe("WHEEL SPOKE", "black", [tuple(c), tuple(c - .14 * n)], .020, 8)
    b.box("CONTROL BOX", "dark", (m - .86, m - .66), (y - .30, y + .30), (DECK + .74, DECK + 1.08), .015)
    b.beam("PANEL POST", "black", (m - .76, y - .2, DECK), (m - .76, y - .2, DECK + .76), .05, .05, .004)
    if b.near:
        for k in range(8):
            b.lathe("SWITCH", ("red_hose", "mark_green", "black", "yellow_hose")[k % 4], [(0, 0), (.016, 0), (.016, .014), (0, .016)], (m - .660, y - .22 + .063 * k, DECK + .84), (-1, 0, 0), 10)
        b.box("SCREEN", "lens_glass", (m - .661, m - .656), (y - .16, y + .16), (DECK + .90, DECK + 1.05), .003)
    # rails
    z = DECK
    for s in (1, -1):
        b.handrail([(a + .05, s * (Y - .04)), (L - .04, s * (Y - .04))], z, 1.02, "second", .019, True, posts=1.2)
    b.handrail([(L - .04, -side * (Y - .04)), (L - .04, side * .02)], z, 1.02, "second", .019, True, posts=1.0)
    b.handrail([(L - .04, side * (Y - .04)), (L - .04, side * .52)], z, 1.02, "second", .019, True, posts=1.0)
    q0, q1 = side * .07, side * .47                                       # a ladder where the rail is open: folded up it shuts the gap, down it reaches half a metre above the road
    long = DECK - max(-v.frame_z + .46, -.70)
    h = (L + .115, DECK - .01)
    b.beam("LADDER HINGE", "second", (L, q0, h[1]), (h[0], q0, h[1]), .03, .05, .003)
    b.beam("LADDER HINGE", "second", (L, q1, h[1]), (h[0], q1, h[1]), .03, .05, .003)
    with b.move("rear_ladder", (h[0], 0, h[1]), "y", 176.0, 0.0 if v.pose == "open" else 176.0):
        for q in (q0, q1):
            b.beam("REAR LADDER", "second", (h[0], q, h[1] + .02), (h[0], q, h[1] - long), .028, .050, .005)
        for zz in np.linspace(h[1] - long + .04, h[1] - .20, 3):
            b.box("LADDER STEP", "galv", (h[0] - .06, h[0] + .06), tuple(sorted((q0, q1))), (zz - .014, zz + .014), .004)
            for x in np.arange(h[0] - .05, h[0] + .05, .028) if b.close else ():
                b.box("STEP TEETH", "galv", (x, x + .008), tuple(sorted((q0 + side * .02, q1 - side * .02))), (zz + .014, zz + .021), 0)
    if v.roof == "yes":
        t = DECK + 2.02
        for s in (1, -1):
            for d in (a + .08, L - .06):
                b.pipe("ROOF POST", "second", [(d, s * (Y - .04), DECK), (d, s * (Y - .04), t)], .022, 10)
        b.box("ROOF", "body", (a - .02, L), (-Y, Y), (t, t + .045), .018)
        for d in np.linspace(a + .2, L - .2, 4) if b.near else ():
            b.box("ROOF RIB", "body", (d - .02, d + .02), (-Y + .04, Y - .04), (t - .02, t), 0)
    # an arrow of lamps that sends the traffic past, on the rear rail
    if v.arrow == "yes":
        zz = DECK + (1.62 if v.roof == "yes" else 1.40)
        y0 = -side * .56
        b.box("ARROW BOARD", "black", (L - .035, L - .005), (y0 - .60, y0 + .60), (zz - .23, zz + .23), .010)
        b.box("ARROW EDGE", "yellow_hose", (L - .038, L - .012), (y0 - .625, y0 + .625), (zz - .255, zz + .255), .012)
        for q in (-.45, .45):
            b.beam("ARROW POST", "second", (L - .04, y0 + q, DECK + .9), (L - .04, y0 + q, zz + .1), .035, .035, .003)
        n = 0
        for y, h in [(.46 - .115 * k, 0) for k in range(9)] + [(.345, .10), (.345, -.10), (.23, .18), (.23, -.18)]:
            n += 1
            b.lamp("ARROW LAMP", f"rear_arrow_{n}", "beacon", (.012, .066, .066), (-(L + .001), y0 + y * (1 if v.seat == "left" else 1), zz + h), (-1, 0, 0), .02 if b.close else 0, "lens_amber")
    return DECK + (2.065 if v.roof == "yes" else 1.04)


def make(v):
    b, L = Rig(v), v.length
    b.keep = ("DECK", "DECK EDGE", "ENGINE BOX", "KETTLE", "KETTLE LID", "KETTLE MOUTH", "PRESSURE TANK", "TANK COVER", "SEAT", "SEAT BACK", "CONTROL BOX", "HAND RAIL", "ROOF", "ROOF POST", "CHIMNEY", "STEERING WHEEL", "ENGINE DOOR", "STIRRER MOTOR", "BURNER BOX", "REAR LADDER", "SKIN PANEL", "SKIN TRIM", "KETTLE FRAME", "DRIVE BOX", "PAINT PIPE", "ARROW BOARD") if v.near else ()
    b.subframe()
    deck(b, v)
    top = compressor(b, v)
    got = places(v)
    for k, (d0, d1) in enumerate(got):
        if v.kind == "kettles":
            kettle(b, v, k + 1, d0, d1)
        else:
            r = min(.46, (d1 - d0) / 2 - .03)
            for y in (.60, -.60):
                vessel(b, v, k + 1, d0, d1, y, r if k < len(got) - 1 or y > 0 else r * .72, 1.05 if k < len(got) - 1 or y > 0 else .85)
    platform(b, v)
    pump(b, v, got)
    # glass beads in their tank by the platform, cones on hooks, the hoses in warm jackets along the deck
    x = L - PLATFORM + .16
    b.lathe("BEAD TANK", "grey", [(0, 0), (.05, 0), (.21, .22), (.21, .72), (.12, .80), (0, .81)], (x + .06, 0, DECK + .16), "z", 26)
    for q in (.5, 2.6, 4.7):
        b.pipe("BEAD TANK LEG", "chassis", [(x + .06 + .19 * math.cos(q), .19 * math.sin(q), DECK), (x + .06 + .19 * math.cos(q), .19 * math.sin(q), DECK + .5)], .014, 7)
    x1 = L - PLATFORM - .14
    for s in (1, -1):                                                     # air and washing hoses from the compressor along the right and left edge to the blocks at the rear
        for j, (mat, r) in enumerate((("black", .017), ("red_hose", .012), ("mark_blue", .012))):
            if s > 0 and v.kind == "kettles" and j == 0:
                continue
            y = 1.02 - .04 * j if s < 0 or v.kind == "tanks" else 1.035 - .035 * j
            zz = DECK + .022
            if v.kind == "kettles":                                       # past the kettles outside their frame
                y = 1.19 - .035 * j
            b.pipe("HOSE", mat, [(ENGINE - .02, s * (y - .16), DECK + .30), (ENGINE + .07, s * (y - .16), DECK + .28), (ENGINE + .12, s * y, zz + .02), (ENGINE + .30, s * y, zz), (x1 - .30, s * y, zz), (x1 - .09, s * 1.10, zz + .03)], r, 8, bend=.06)
        if b.near:
            b.box("HOSE OUTLET", "alu", (ENGINE - .01, ENGINE + .012), tuple(sorted((s * .80, s * 1.08))), (DECK + .24, DECK + .36), .004)
        for d in np.arange(ENGINE + .4, x1 - .4, .7) if b.close else ():
            b.box("HOSE CLIP", "galv", (d - .012, d + .012), tuple(sorted((s * (.92 if v.kind == "tanks" else 1.08), s * (1.04 if v.kind == "tanks" else 1.205)))), (DECK, DECK + .045), .003)
        b.hose([(x + .06, s * .10, DECK + .13), (x + .06, s * .40, DECK + .06), (x1 + .04, s * .80, DECK + .05), (x1 + .02, s * 1.0, DECK + .06)], .018, "black")      # beads
    paint = "mark_yellow" if v.paint == "yellow" else "mark_white"
    b.dirt(paint, (got[0][0], L - .05), (-Y + .05, Y - .05), DECK + .0008, .40, .13, 1.0, None, .003, 1, 61)
    b.cone(L - .30, (.30 if v.seat == "right" else -.30), DECK, .50, 4)
    if v.stripes == "yes":
        for s in (1, -1):
            b.board(L - .01, s * .98, DECK + .50, .34, .34, look=-1, lean=s)
    b.side_markers(Y + .021, SUB + .0, .4, L - .3)
    b.tape(.1, L - .1, Y + .0215, DECK - .015, .025)
    b.tape_rear(L + .0005, .70, 1.2, DECK - .035, .04)
    b.beacon(.50, .92, top, "body_beacon", both=True)
    if v.roof == "yes":
        b.beacon(L - .16, .95, DECK + 2.065, "rear_beacon", both=True)
    b.work_lamp(L - .06, .55, DECK + (1.92 if v.roof == "yes" else 1.12), "deck_work", (-1, 0, -.7), both=True)
    b.boxes = [((L, 2 * Y, .12), (-L / 2, 0, DECK - .06)), ((got[0][1], 2.1, 1.5), (-got[0][1] / 2, 0, DECK + .75)), *[((d1 - d0, 2.04, 1.5), (-(d0 + d1) / 2, 0, DECK + .8)) for d0, d1 in ([(got[1][0], got[-1][1])] if len(got) > 1 else [])]]            # three at most: the engine with the first kettle, the others in one
    if v.kind == "kettles":
        d0, d1 = got[0]
        b.logo = [(s, -(d0 + d1) / 2, DECK + .95, .8 * (d1 - d0), .32, 1.028) for s in (1, -1)]
    if v.level == "light":
        names = ("DECK", "DECK EDGE", "ENGINE BOX", "KETTLE", "KETTLE MOUTH", "PRESSURE TANK", "SEAT", "SEAT BACK", "CONTROL BOX", "ROOF", "ROOF POST", "HAND RAIL", "CHIMNEY", "STIRRER MOTOR", "BEAD TANK", "KETTLE LID")
        b.out = [p for p in b.out if p.lamp or p.name in names and (p.name != "HAND RAIL" or v.kind != "tanks")]
    m = b.done(1)
    for p in m.parts:
        if p.mat == "second":
            p.zone, p.mat = 5, "body"
        elif p.mat == "body":
            p.zone = 4
    return m


# ------------------------------------------------------------------------------------------------ the marking unit
def unit(v):
    """The marking unit beside the truck: two arms from the frame, a carriage on two small wheels, the guns for paint and glass beads one behind the other, discs that keep the edge sharp."""
    b = Rig(v)
    now = getattr(v, "stand", None)
    now = (1.0 if v.pose == "down" else 0.0) if now is None else now
    g, lift = -v.frame_z, .20 * (1 - now)
    mat = "mark_yellow" if v.paint == "yellow" else "mark_white"
    z = g + lift
    c, y = .56, .98
    b.box("UNIT RAIL", "chassis", (.10, 1.02), (.44, .50), (-.20, -.08), .006)
    for d in (.22, .90):                                                  # arms that swing, so that the carriage stays level
        b.beam("UNIT ARM", "body", (d, .50, -.14), (d, y - .16, z + .42), .05, .06, .005)
        b.pipe("ARM PIN", "steel", [(d - .06, .50, -.14), (d + .06, .50, -.14)], .018, 10)
    b.cylinder((c, .50, -.10), (c, y - .14, z + .46), .024, .6, stroke=.40, mat="black")
    # the carriage
    b.beam("CARRIAGE", "body", (.12, y - .16, z + .42), (1.00, y - .16, z + .42), .05, .07, .006)
    b.beam("CARRIAGE", "body", (.12, y + .20, z + .42), (1.00, y + .20, z + .42), .05, .07, .006)
    for d in (.14, .98):
        b.beam("CARRIAGE", "body", (d, y - .18, z + .42), (d, y + .22, z + .42), .05, .06, .006)
    for d in (.17, .95):
        b.beam("WHEEL FORK", "body", (d, y + .20, z + .40), (d, y + .20, z + .20), .04, .05, .004)
        b.lathe("UNIT WHEEL", "rubber", [(.05, -.030), (.110, -.030), (.122, -.018), (.122, .018), (.110, .030), (.05, .030)], (d, y + .20, z + .125), "y", 24)
        b.lathe("UNIT WHEEL RIM", "alu", [(0, -.024), (.052, -.024), (.052, .024), (0, .024)], (d, y + .20, z + .125), "y", 14)
    n = 4 if b.near else 2
    for row, (d, m2) in enumerate(((.38, "stainless"), (.68, "alu"))):     # paint guns first, beads behind
        b.beam("GUN BAR", "steel", (d, y - .20, z + .47), (d, y + .22, z + .47), .035, .035, .003)
        for k in range(n):
            q = y - .13 + .28 * k / max(1, n - 1)
            b.beam("GUN", m2, (d, q, z + .24), (d, q, z + .50), .045, .050, .006)
            b.lathe("GUN NOZZLE", mat, [(0, 0), (.010, 0), (.022, .04), (.022, .07), (0, .07)], (d, q, z + .17), "z", 10)
            if b.near:
                b.lathe("GUN HEAD", "red_hose" if row == 0 else "black", [(0, 0), (.020, 0), (.020, .05), (0, .055)], (d, q, z + .50), "z", 10)
                b.hose([(d, q, z + .54), (d + .02, q - .06, z + .62), (d - .04, .66, -.16), (d - .02, .50, -.02)], .009, "red_hose" if row == 0 else "black")
    for s in (-1, 1):                                                     # the discs on both sides of the line
        b.lathe("EDGE DISC", mat, [(0, -.004), (.13, -.004), (.13, .004), (0, .004)], (.38, y + .005 + s * .165, z + .150), "y", 28)
    b.box("SPRAY SHIELD", "rubber", (.28, .30), (y - .16, y + .17), (z + .06, z + .40), 0)
    b.dirt(mat, (.13, .99), y + .2255, (z + .385, z + .455), .62, .08, 1.0, None, .003, 1, 71)
    b.dirt(mat, (.13, .99), (y + .175, y + .225), z + .4555, .55, .08, 1.0, None, .003, 1, 72)
    b.dirt(mat, .3005, (y - .15, y + .16), (z + .08, z + .39), .6, .07, 2.0, None, .004, -1, 73)
    b.bundle([(.80, .52, -.03), (.84, .62, -.22), (.62, .72, z + .72), (.54, y - .10, z + .56), (.53, y, z + .50)], 4, .013, ties=2)       # from the truck's blocks to the guns
    b.box("GUN BLOCK", "alu", (.46, .60), (y - .16, y + .18), (z + .44, z + .50), .006)
    b.lamp("UNIT LAMP", "unit_work", "work", (.05, .08, .06), (-.12, y + .10, z + .52), (-.4, 0, -1), .01 if b.close else 0, "lens_white")
    b.box("UNIT LAMP FOOT", "black", (.09, .13), (y + .07, y + .13), (z + .44, z + .50), .004)
    b.boxes = [((.95, .55, .55), (-.56, .96, z + .32))]
    if v.level == "light":
        b.out = [p for p in b.out if p.lamp or p.name in ("CARRIAGE", "UNIT ARM", "UNIT WHEEL", "GUN", "SPRAY SHIELD")]
    return b.done()


def sight(v):
    """The sighting arm on the front bumper: a bar ahead of the truck with a small wheel that the driver holds on the old line."""
    b = Rig(v)
    up = v.pose == "up"
    g = -.78
    s = 1 if v.side == "left" else -1
    b.box("SIGHT PLATE", "chassis", (-.06, .0), tuple(sorted((s * .55, s * .95))), (-.16, .06), .006)
    with b.move("sight_arm", (-.05, s * .75, -.05), "y", -80.0, -78.0 if up else 0.0):
        b.beam("SIGHT ARM", "body", (-.05, s * .75, -.05), (-1.35, s * .75, -.05), .05, .05, .005)
        b.beam("SIGHT ARM", "body", (-1.33, s * .75, -.05), (-1.33, s * 1.02, -.05), .05, .05, .005)
        b.pipe("SIGHT POST", "stainless", [(-1.33, s * 1.02, .18), (-1.33, s * 1.02, g + .16)], .014, 10)
        b.lathe("SIGHT WHEEL", "rubber", [(.03, -.018), (.075, -.018), (.085, -.010), (.085, .010), (.075, .018), (.03, .018)], (-1.33, s * 1.02, g + .086), "y", 22)
        b.lathe("SIGHT WHEEL RIM", "alu", [(0, -.014), (.032, -.014), (.032, .014), (0, .014)], (-1.33, s * 1.02, g + .086), "y", 12)
        b.box("SIGHT FLAG", "red_hose", (-1.335, -1.325), tuple(sorted((s * 1.02, s * 1.14))), (.10, .18), 0)
    b.boxes = [((1.3, .4, .2), (.7, s * .85, -.1))]
    return b.done()


# ------------------------------------------------------------------------------------------------
def high(v):
    return max(DECK + 2.38 if v.roof == "yes" else 0, DECK + (2.20 if v.kind == "kettles" else 1.9))


def _ready(key, label, cab, body, rails, frame="RAL 7021", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": body, "vessel": body, "second": rails, "frame": frame}, more)


READY = (
    _ready("white", "All white, yellow rails", "RAL 9016", "RAL 9016", "RAL 1003"),
    _ready("white_grey", "White, grey rails", "RAL 9016", "RAL 9016", "RAL 7016"),
    _ready("yellow", "All yellow", "RAL 1003", "RAL 1003", "RAL 7021"),
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 7021"),
    _ready("orange_white", "Orange cab, white kettles", "RAL 2011", "RAL 9016", "RAL 2011"),
    _ready("yellow_grey", "Yellow cab, grey kettles", "RAL 1021", "RAL 7035", "RAL 1021"),
    _ready("black_white", "Black cab, white kettles", "RAL 9005", "RAL 9016", "RAL 9005"),
    _ready("blue_white", "Blue cab, white kettles", "RAL 5017", "RAL 9016", "RAL 5017"),
)
O = Option
MARKS = (("marks", "The marking gear belongs on a road marking truck"),)
MODULES = (
    Body("road_marking", "Road marking", make, weight=1, version=1, hangs=.50, length=(5.6, 8.0, .05, 6.6), high=high, width=lambda v: 2.52, usual={"rear": ("lamps", "underrun"), "left": ("marking_guns",), "right": ("marking_guns",)}, gives=("open", "works", "marks"), least=lambda v: 3.0,
         fields=(Field("pose", "Stands", (O("road", "Shut", 9), O("open", "Kettles open", 0))),
                 Field("kind", "Paint in", (O("kettles", "Two heated kettles", 6), O("tanks", "Upright pressure tanks", 5))),
                 Field("paint", "It marks in", (O("white", "White", 7), O("yellow", "Yellow", 3))),
                 Field("seat", "The second man sits", (O("left", "Left", 5), O("right", "Right", 5))),
                 Field("roof", "Roof over the platform", (O("yes", "Yes", 6), O("no", "No", 4))),
                 Field("arrow", "Arrow of lamps at the rear", (O("yes", "Yes", 6), O("no", "No", 4))),
                 Field("stripes", "Red and white boards", (O("yes", "Yes", 8), O("no", "No", 2)))),
         mass=lambda v: 2.6 + .5 * v.bed, asks=("bed", "frame_z"), ready=READY, painted={"vessel": "Kettles, tanks and boxes", "second": "Rails"}),
    Thing("marking_guns", "Marking unit", unit, weight=0, where="side", asks=("frame_z",), room=lambda v: 1.12, mass=.18, gives=(), needs=MARKS,
          fields=(Field("pose", "Stands", (O("up", "Lifted", 9), O("down", "On the road, marking", 0))), Field("paint", "It marks in", (O("white", "White", 7), O("yellow", "Yellow", 3))))),
    Thing("sight_arm", "Sighting arm", sight, weight=0, where="front", mount="bumper", room=lambda v: .75 if v.pose == "up" else 1.45, area=lambda v: ((.55, .95, -.16, .06),) if v.side == "left" else ((-.95, -.55, -.16, .06),), mass=.03, needs=MARKS,
          fields=(Field("pose", "Stands", (O("up", "Folded up", 9), O("down", "Out, on the line", 0))), Field("side", "Side", (O("left", "Left", 5), O("right", "Right", 5))))),
)
