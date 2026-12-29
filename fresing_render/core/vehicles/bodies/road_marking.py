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
    """A heated kettle: a big insulated box with round edges on feet, a lid in a hopper's mouth, the stirrer's motor, the burner and its chimney."""
    z0, z1, w = DECK + .10, DECK + 1.62, 1.02
    m = (d0 + d1) / 2
    for d in (d0 + .15, d1 - .15):
        b.box("KETTLE FOOT", "chassis", (d - .04, d + .04), (-w + .05, w - .05), (DECK, z0 + .01), .004)
    b.box("KETTLE", "body", (d0, d1), (-w, w), (z0, z1), .085, 4 if b.close else 2)
    for s in (1, -1):
        if b.near:
            b.box("KETTLE PLATE", "body", (d0 + .10, d1 - .10), tuple(sorted((s * w, s * (w + .008)))), (z0 + .12, z1 - .12), .006)
            b.dial((d0 + .24, s * (w + .012), z1 - .30), (0, s, 0), .055, .6 + .1 * k)
            b.warning(d1 - .24, s * (w + .009), z1 - .30, "side", out=s)
        b.box("BURNER BOX", "grey", (m - .17, m + .17), tuple(sorted((s * (w - .02), s * (w + .10)))), (z0 + .05, z0 + .30), .015)
    b.box("KETTLE MOUTH", "stainless", (m - .32, m + .32), (.12, .74), (z1 - .01, z1 + .10), .012)
    with b.move(f"kettle_lid_{k}", (m, .12, z1 + .11), "x", 95.0, 95.0 if v.pose == "open" else 0.0):
        b.box("KETTLE LID", "stainless", (m - .34, m + .34), (.10, .76), (z1 + .10, z1 + .125), .008)
        b.pipe("LID HANDLE", "black", [(m - .10, .70, z1 + .12), (m - .10, .70, z1 + .17), (m + .10, .70, z1 + .17), (m + .10, .70, z1 + .12)], .009, 8, bend=.02)
    b.lathe("STIRRER MOTOR", "black", [(0, 0), (.13, 0), (.13, .06), (.085, .08), (.085, .30), (.07, .32), (0, .32)], (m, -.30, z1 - .005), "z", 24)
    b.pipe("CHIMNEY", "worn_steel", [(d1 - .20, -.78, z1 - .02), (d1 - .20, -.78, z1 + .24)], .062, 16)
    b.lathe("CHIMNEY CAP", "worn_steel", [(.095, 0), (.10, .01), (0, .07)], (d1 - .20, -.78, z1 + .27), "z", 18)
    if b.close:                                                           # what ran over: splashes round the mouth and down the side
        for q, (y, z, h) in enumerate(((.30, z1 - .46, .30), (.46, z1 - .30, .16), (.62, z1 - .60, .42))):
            x = m - .32 + y * .8
            b.sheet("SPLASH", "mark_yellow" if v.paint == "yellow" else "mark_white", rounded([(x - .012 - .004 * q, z), (x + .014, z), (x + .022, z1 - .13), (x - .024, z1 - .13)], .01, 3), "side", w + .0085, w + .011)
    return z1


def vessel(b, v, k, d0, d1, y, r, high, mat="body"):
    """An upright pressure tank on three legs: dished ends, a clamped lid, a gauge, a safety valve."""
    m, z0 = (d0 + d1) / 2, DECK + .20
    z1 = z0 + high
    n = 40 if b.close else 22 if b.near else 10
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
    for q in (.10, .46):                                                  # a ladder down at the rear where the rail is open
        b.pipe("REAR LADDER", "second", [(L - .02, side * q, DECK + 1.0), (L + .0, side * q, DECK), (L - .02, side * q, -.40)], .017, 8)
    for k in range(2):
        b.box("LADDER STEP", "alu", (L - .12, L - .0), tuple(sorted((side * .10, side * .46))), (-.12 - .25 * k, -.09 - .25 * k), .004)
    if v.roof == "yes":
        t = DECK + 2.02
        for s in (1, -1):
            for d in (a + .08, L - .06):
                b.pipe("ROOF POST", "second", [(d, s * (Y - .04), DECK), (d, s * (Y - .04), t)], .022, 10)
        b.box("ROOF", "body", (a - .02, L), (-Y, Y), (t, t + .045), .018)
        for d in np.linspace(a + .2, L - .2, 4) if b.near else ():
            b.box("ROOF RIB", "body", (d - .02, d + .02), (-Y + .04, Y - .04), (t - .02, t), 0)
    return DECK + (2.065 if v.roof == "yes" else 1.04)


def make(v):
    b, L = Rig(v), v.length
    b.keep = ("DECK", "DECK EDGE", "ENGINE BOX", "KETTLE", "KETTLE LID", "KETTLE MOUTH", "PRESSURE TANK", "TANK COVER", "SEAT", "SEAT BACK", "CONTROL BOX", "HAND RAIL", "ROOF", "ROOF POST", "CHIMNEY", "STEERING WHEEL", "ENGINE DOOR", "STIRRER MOTOR", "BURNER BOX", "REAR LADDER") if v.near else ()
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
    # glass beads in their tank by the platform, cones on hooks, the hoses in warm jackets along the deck
    x = L - PLATFORM + .16
    b.lathe("BEAD TANK", "grey", [(0, 0), (.05, 0), (.21, .22), (.21, .72), (.12, .80), (0, .81)], (x + .06, 0, DECK + .16), "z", 26)
    for q in (.5, 2.6, 4.7):
        b.pipe("BEAD TANK LEG", "chassis", [(x + .06 + .19 * math.cos(q), .19 * math.sin(q), DECK), (x + .06 + .19 * math.cos(q), .19 * math.sin(q), DECK + .5)], .014, 7)
    for s in (1, -1):
        for j, mat in enumerate(("black", "red_hose", "mark_blue")):
            zz = DECK + .035 + .05 * j
            b.pipe("HOSE", mat, [(ENGINE + .02, s * (Y - .10), zz), (L - PLATFORM - .3, s * (Y - .10), zz), (L - PLATFORM - .1, s * (Y - .16 - .03 * j), zz), (x, s * .3, DECK + .10 + .05 * j)], .020 if j else .030, 8, bend=.08)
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
    b.boxes = [((L, 2 * Y, .12), (-L / 2, 0, DECK - .06)), ((ENGINE, 2.2, 1.42), (-ENGINE / 2, 0, DECK + .71)), *[((d1 - d0, 2.04, 1.5), (-(d0 + d1) / 2, 0, DECK + .8)) for d0, d1 in got], ((.7, .6, 1.0), (-(L - .7), .7 if v.seat == "left" else -.7, DECK + .5))]
    if v.kind == "kettles":
        d0, d1 = got[0]
        b.logo = [(s, -(d0 + d1) / 2, DECK + .95, .8 * (d1 - d0), .32, 1.031) for s in (1, -1)]
    if v.level == "light":
        names = ("DECK", "DECK EDGE", "ENGINE BOX", "KETTLE", "KETTLE MOUTH", "PRESSURE TANK", "SEAT", "SEAT BACK", "CONTROL BOX", "ROOF", "ROOF POST", "HAND RAIL", "CHIMNEY", "STIRRER MOTOR", "BEAD TANK", "KETTLE LID")
        b.out = [p for p in b.out if p.lamp or p.name in names]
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
    if b.close:
        b.box("SPLASH", mat, (.31, .46), (y + .222, y + .2265), (z + .40, z + .445), .004)
        b.box("SPLASH", mat, (.60, .74), (y + .222, y + .2265), (z + .395, z + .43), .004)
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
    return max(DECK + 2.30 if v.roof == "yes" else 0, DECK + 2.02)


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
    Body("road_marking", "Road marking", make, weight=0, version=1, hangs=.50, length=(5.6, 8.0, .05, 6.6), high=high, width=lambda v: 2.52, usual={"rear": ("lamps", "underrun"), "left": ("marking_guns",), "right": ("marking_guns",)}, gives=("open", "works", "marks"), least=lambda v: 3.0,
         fields=(Field("pose", "Stands", (O("road", "Shut", 9), O("open", "Kettles open", 0))),
                 Field("kind", "Paint in", (O("kettles", "Two heated kettles", 6), O("tanks", "Upright pressure tanks", 5))),
                 Field("paint", "It marks in", (O("white", "White", 7), O("yellow", "Yellow", 3))),
                 Field("seat", "The second man sits", (O("left", "Left", 5), O("right", "Right", 5))),
                 Field("roof", "Roof over the platform", (O("yes", "Yes", 6), O("no", "No", 4))),
                 Field("stripes", "Red and white boards", (O("yes", "Yes", 8), O("no", "No", 2)))),
         mass=lambda v: 2.6 + .5 * v.bed, asks=("bed",), ready=READY, painted={"vessel": "Kettles, tanks and boxes", "second": "Rails"}),
    Thing("marking_guns", "Marking unit", unit, weight=0, where="side", asks=("frame_z",), room=lambda v: 1.12, mass=.18, gives=(), needs=MARKS,
          fields=(Field("pose", "Stands", (O("up", "Lifted", 9), O("down", "On the road, marking", 0))), Field("paint", "It marks in", (O("white", "White", 7), O("yellow", "Yellow", 3))))),
    Thing("sight_arm", "Sighting arm", sight, weight=0, where="front", mount="bumper", room=lambda v: .75 if v.pose == "up" else 1.45, area=lambda v: ((.55, .95, -.16, .06),) if v.side == "left" else ((-.95, -.55, -.16, .06),), mass=.03, needs=MARKS,
          fields=(Field("pose", "Stands", (O("up", "Folded up", 9), O("down", "Out, on the line", 0))), Field("side", "Side", (O("left", "Left", 5), O("right", "Right", 5))))),
)
