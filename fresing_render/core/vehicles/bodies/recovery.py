"""Sliding bed recovery (task 0894f; first version 0883i): a bed of aluminium planks or steel that slides back on its tipping frame and comes down to the road, a winch on
rails behind the head frame, levers on both sides, rollers that carry the tail, and a fork for a second car under it. ``shape(v)`` = where everything lies, ``stance(v)`` =
how it stands: the drawing, the poses and a clip read both. The heavy ones: ``recovery_heavy.py``, the small tow truck: ``tow_truck.py``.
"""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ..kit import rbox
from ._booms import SUB, Rig, circle, hull, math, np, onto, rect, rounded, turn
from ._special import floor, rails_strong

Z = SUB + .27                                               # the bed's floor
STANCES = {  # slide, tipped, roller legs, fork down, fork out
    "road": (0, 0, 0, 0, 0),
    "back": (1, 0, 1, 0, 0),
    "down": (1, 1, 1, 0, 0),
    "second": (0, 0, 0, 1, .75),
}


def stance(v):
    k = ("slide", "tip", "legs", "fork", "reach")
    return SimpleNamespace(**dict(zip(k, getattr(v, "stand", None) or STANCES.get(v.pose, STANCES["road"]))))


def shape(v):
    L = v.length
    g = SimpleNamespace(L=L, y=1.235)
    g.hinge = (L - 1.30, SUB + .045)
    g.far = min(3.5, .57 * L)
    g.nose = (L - .02, Z - .20)                                            # the lower edge that comes to lie on the road
    x, z = g.nose[0] + g.far - g.hinge[0], g.nose[1] - g.hinge[1]
    want = -v.frame_z - g.hinge[1] + .006
    a, c = 0.0, 30.0                                                      # how far it tips: until that edge is down
    for _ in range(40):
        t = math.radians((a + c) / 2)
        a, c = ((a + c) / 2, c) if z * math.cos(t) - x * math.sin(t) > want else (a, (a + c) / 2)
    g.tip = (a + c) / 2
    g.head = 1.08
    g.fork = (L - .62, -.57)                                              # the fork's pin under the tail: its bar lies behind the lamps, below the number plate
    return g


# ------------------------------------------------------------------------------------------------ the bed
def planks(b, v, g):
    """The floor: planks laid lengthwise with ribs, three rows of long slots in the wheel lanes; or a steel plate with the same slots and chequer between."""
    L, y = g.L, g.y
    steel = v.style == "steel"
    mat = "body" if steel else "alu"
    d0, d1 = .02, L - .42
    W = y - .055
    lanes = (.62, .86, 1.06)
    holes = []
    if b.close:
        for q in lanes:
            for s in (1, -1):
                for k, d in enumerate(np.arange(d0 + .32, d1 - .12, .25)):
                    c = [(d + sx * .032 + .017 * math.cos(t), s * q + .017 * math.sin(t)) for sx, ts in ((1, (-90, -45, 0, 45, 90)), (-1, (90, 135, 180, 225, 270))) for t in np.radians(ts)]
                    holes.append(c)
    b.sheet("BED FLOOR", mat, [(d0, -W), (d1, -W), (d1, W), (d0, W)], "top", Z - .006, Z, holes=holes)
    if not b.near:
        return
    b.box("BED UNDERSIDE", "black", (d0 + .02, d1 - .02), (-W + .02, W - .02), (Z - .050, Z - .044), 0)
    if steel:
        for a, c in ((-.52, .52),):
            b.chequer((d0 + .05, d1 - .04), (a, c), Z, "body", .060)
    n = 11 if b.close else 5
    for q in np.linspace(-W, W, n + 1)[1:-1]:                              # the joint between two planks: a groove one sees as a dark line, ribs beside it
        if not steel:
            b.box("PLANK JOINT", "dark", (d0, d1), (q - .0025, q + .0025), (Z - .001, Z + .0006), 0)
    for q in np.arange(-W + .03, W - .01, .036) if b.close and not steel else ():
        if min(abs(abs(q) - k) for k in lanes) > .024 and min(abs(q - k) for k in np.linspace(-W, W, n + 1)) > .008:
            b.box("PLANK RIB", mat, (d0, d1), (q - .0025, q + .0025), (Z, Z + .0022), 0)
    # scratches and dirt where wheels and skids are pulled up
    if v.used != "new" and b.close:
        rng = np.random.default_rng(4)
        for _ in range(26 if v.used == "worked" else 60):
            d, q, w = rng.uniform(.8, d1 - .9), rng.choice([-1, 1]) * rng.uniform(.52, 1.0), rng.uniform(.25, 1.1)
            b.box("SCRATCH", "dark" if steel else "steel", (d, min(d1, d + w)), (q - .0012, q + .0012), (Z + .0021, Z + .0028), 0)


def bed(b, v, g, e):
    L, y = g.L, g.y
    steel = v.style == "steel"
    mat = "body" if steel else "alu"
    planks(b, v, g)
    # the edge: a hollow profile with its kerb, a groove for hooks, round holes for stakes
    o = [(y - .13, Z - .115), (y - .005, Z - .115), (y, Z - .110), (y, Z - .070), (y - .028, Z - .064), (y - .028, Z - .034), (y, Z - .028), (y, Z + .062), (y - .006, Z + .070), (y - .038, Z + .070), (y - .044, Z + .064), (y - .055, Z), (y - .13, Z - .002)]
    for s in (1, -1):
        b.sheet("BED EDGE", mat, [(s * a, c) for a, c in (o if s > 0 else o[::-1])], "front", .0, L - .36)
        for d in np.arange(.30, L - .5, .60) if b.near else ():
            b.box("STAKE POCKET", "black", (d - .028, d + .028), tuple(sorted((s * (y - .034), s * (y - .010)))), (Z + .0695, Z + .0712), 0)
        for d in np.arange(.60, L - .6, .60) if b.close else ():           # rope eyes under the edge
            b.pipe("LASHING EYE", "galv", [(d - .030, s * (y - .020), Z - .060), (d - .028, s * (y + .004), Z - .078), (d + .028, s * (y + .004), Z - .078), (d + .030, s * (y - .020), Z - .060)], .0055, 6)
    # what carries it: two long beams that run on the tipping frame, bearers across
    for s in (1, -1):
        b.box("BED BEAM", "galv", (.10, L - .40), tuple(sorted((s * .40, s * .47))), (SUB + .112, SUB + .124), 0)
        b.box("BED BEAM", "galv", (.10, L - .40), (s * .435 - .005, s * .435 + .005), (SUB + .12, Z - .06), 0)
        b.box("BED BEAM", "galv", (.10, L - .40), tuple(sorted((s * .40, s * .47))), (Z - .068, Z - .056), 0)
    for d in np.arange(.22, L - .45, .46) if b.near else ():
        b.sheet("BED BEARER", "galv", [(-y + .13, Z - .055), (y - .13, Z - .055), (y - .13, Z - .10), (.47, Z - .125), (-.47, Z - .125), (-y + .13, Z - .10)], "front", d - .003, d + .003)
        b.box("BED BEARER", "galv", (d - .024, d + .024), (-y + .13, y - .13), (Z - .057, Z - .051), 0)
    # the tail: a wedge of plate down to the edge that lies on the road, with cross bars so that wheels grip, rollers under it
    n0, n1 = (L - .43, Z), g.nose
    b.sheet("BED NOSE", mat, [n0, (L - .02, Z - .172), (L, Z - .190), n1, (L - .30, Z - .20), (L - .43, Z - .10)], "side", -y + .002, y - .002, .004)
    u = np.array([(L - .02) - n0[0], Z - .172 - n0[1]])
    for k in range(8) if b.near else ():
        q = np.array(n0) + u * (.10 + .11 * k)
        for s in (1, -1):
            b.beam("NOSE BAR", mat, (q[0], s * .34, q[1] + .002), (q[0], s * (y - .08), q[1] + .002), .014, .007, 0)
    for s in (1, -1):
        b.stripes("front", (s * .30, s * (y - .04)) if s > 0 else (s * (y - .04), s * .30), (Z - .196, Z - .176), L + .001, step=.10, lean=s, out=1) if v.stripes == "yes" else None
        b.sheet("NOSE SIDE", mat, [(L - .36, Z + .070), (L - .36, Z - .115), (L - .05, Z - .190), (L - .02, Z - .172), (L - .36 + .10, Z + .035)], "side", *sorted((s * (y - .010), s * y)))
        b.lathe("TAIL ROLLER", "steel", [(0, -.09), (.034, -.09), (.038, -.08), (.038, .08), (.034, .09), (0, .09)], (L - .22, s * .72, Z - .205 + .012), "y", 16)
    # side rails that fold up or are taken off
    if v.rails == "up":
        for s in (1, -1):
            for a, c in ((.14, L / 2 - .24), (L / 2 - .20, L - .50)):
                for z, r in ((.20, .017), (.33, .017)):
                    b.pipe("SIDE RAIL", "alu", [(a, s * (y - .024), Z + z), (c, s * (y - .024), Z + z)], r, 8)
                for d in np.linspace(a + .04, c - .04, 3):
                    b.box("RAIL STAKE", "alu", (d - .020, d + .020), tuple(sorted((s * (y - .034), s * (y - .012)))), (Z + .06, Z + .36), .003)
    b.side_markers(y + .001, Z - .008, .5, L - .8)
    b.tape(.18, L - .50, y + .0012, Z + .022, .040)
    for s in (1, -1):
        b.stickers(.42, s * (y + .0005), Z - .092, "y", s, "pl")
    if v.stripes == "yes":
        b.tape_rear(L + .0015, .0, .28, Z - .186, .018)
    head(b, v, g, mat)
    pull(b, v, g, e)
    load(b, v, g)


def head(b, v, g, mat):
    """The head frame: bent tube with posts, a sheet with round holes to look through, the lamps on it; brooms and a wheel dolly hang on its rear."""
    y, H = g.y - .03, g.head
    m = "second"
    d = .055
    b.pipe("HEAD FRAME", m, [(d, -y, Z), (d, -y, Z + H), (d, y, Z + H), (d, y, Z)], .036, 10, bend=.16)
    for q in (-.46, .46):
        b.pipe("HEAD FRAME POST", m, [(d, q, Z), (d, q, Z + H)], .026, 8)
    b.pipe("HEAD FRAME BAR", m, [(d, -y, Z + .44), (d, y, Z + .44)], .026, 8)
    b.sheet("HEAD PLATE", mat, [(-y + .02, Z + .004), (y - .02, Z + .004), (y - .02, Z + .43), (-y + .02, Z + .43)], "front", d - .006, d + .006)
    if b.near:
        for a, c in ((-y + .05, -.49), (-.43, .43), (.49, y - .05)):
            n = max(4, round((c - a) / (.085 if b.close else .17)))
            for q in np.linspace(a, c, n + 1)[1:-1]:
                b.pipe("HEAD GRID", "galv", [(d, q, Z + .46), (d, q, Z + H - .03)], .0045, 5)
            for z in np.linspace(Z + .46, Z + H, 7 if b.close else 4)[1:-1]:
                b.pipe("HEAD GRID", "galv", [(d + .006, a, z), (d + .006, c, z)], .0045, 5)
        for s in (1, -1):
            b.sheet("HEAD GUSSET", m, rounded([(d + .02, Z), (d + .30, Z), (d + .02, Z + .34)], .03, 2), "side", *sorted((s * (y - .004), s * (y + .004))))
        # a broom and a shovel in clips
        for q, z, n in ((.62, .10, "BROOM"), (.82, .10, "SHOVEL")):
            b.pipe(n + " STICK", "wood", [(d + .065, q, Z + z), (d + .065, q, Z + z + 1.02)], .014, 8)
            for c in (.46, .88):
                b.box("TOOL CLIP", "black", (d + .02, d + .085), (q - .022, q + .022), (Z + c - .012, Z + c + .012), .004)
            if n == "BROOM":
                b.box("BROOM HEAD", "wood", (d + .04, d + .09), (q - .16, q + .16), (Z + .080, Z + .115), .008)
                b.box("BROOM BRISTLES", "red_hose", (d + .036, d + .094), (q - .155, q + .155), (Z + .012, Z + .082), .012)
            else:
                b.sheet("SHOVEL BLADE", "steel", rounded([(q - .12, Z + .01), (q + .12, Z + .01), (q + .11, Z + .30), (q - .11, Z + .30)], .035, 3), "front", d + .060, d + .066, 0)
    if v.lights == "yes":
        b.beacon(d, y - .26, Z + H + .036, "body_beacon", both=True)
        b.work_lamp(d + .05, .34, Z + H - .05, "bed_lamp", (1, 0, -.35), both=True, size=.10)


def pull(b, v, g, e):
    """The winch that runs sideways on two rails, its roller fairlead, the rope: along the floor to its hook at the tail, or to what stands on the bed."""
    d, y0 = .46, -.10
    for q in (d - .13, d + .13):
        b.box("WINCH RAIL", "galv", (q - .03, q + .03), (-.70, .70), (Z, Z + .035), .004)
    for s in (1, -1):
        b.box("RAIL FOOT", "galv", (d - .20, d + .20), (s * .70 - .02, s * .70 + .02), (Z, Z + .040), .004)
    b.winch(d, y0, Z + .034, .24, .062, .245, .010, "body", 1, 2)
    if b.near:
        for z in (.055, .115):
            b.pipe("ROPE ROLLER", "steel", [(d + .26, y0 - .15, Z + z), (d + .26, y0 + .15, Z + z)], .016, 12)
        for s in (1, -1):
            b.box("ROLLER CHEEK", "body", (d + .23, d + .29), (y0 + s * .155 - .005, y0 + s * .155 + .005), (Z + .02, Z + .15), .004)
        b.box("ROLLER BASE", "body", (d + .19, d + .29), (y0 - .16, y0 + .16), (Z + .012, Z + .026), .003)
    end = {"car": 1.02, "crate": .98}.get(v.carries, 0)
    if end:
        b.rope([(d + .05, y0, Z + .20), (d + .26, y0, Z + .085), (end, 0, Z + .24)], .006)
        return
    q = g.L - .78
    b.rope([(d + .05, y0, Z + .20), (d + .26, y0, Z + .085), (d + .70, y0 * .7, Z + .012), (q, .0, Z + .010)], .006, bend=.10)
    b.chain([(q, 0, Z + .012), (q + .16, .02, Z + .010)], .007)
    b.pipe("ROPE EYE", "galv", [(q + .17, -.045, Z), (q + .17, -.045, Z + .040), (q + .17, .075, Z + .040), (q + .17, .075, Z)], .009, 8, bend=.02)
    with b.set_at((q + .15, .02, Z + .022), turn("y", 88)):
        b.hook((0, 0, 0), .62)


def load(b, v, g):
    L = g.L
    if v.carries == "car":
        d0 = .84 if L > 5.7 else .74
        got = b.car(v.car, d0, Z + .003, "car_" + v.car_paint)
        wheels(b, d0, got)
    elif v.carries == "crate":
        crate(b, 1.0, 1.0 + min(2.7, L - 2.0))


def wheels(b, d0, got):
    """The strap over each wheel: from slot to slot, a ratchet behind; a wedge before the front wheels."""
    _long, a0, a1, r, w = got
    y = w - .10
    for d in (d0 + a0, d0 + a1) if b.near else ():
        for s in (1, -1):
            t = np.radians(np.linspace(30, 150, 9))
            P = [(d - .50, s * y, Z + .004), *[(d - (r + .008) * math.cos(q), s * y, Z + r + (r + .008) * math.sin(q)) for q in t], (d + .50, s * y, Z + .004)]
            b.strap(P, .048, "webbing")
            b.ratchet((d + .42, s * y, Z + .105), (.55, 0, -.9))
    for s in (1, -1) if b.near else ():
        d = d0 + a0 - r * .80
        b.sheet("WHEEL WEDGE", "yellow_hose", [(d - .20, Z + .003), (d, Z + .003), (d, Z + .12)], "side", *sorted((s * (y - .09), s * (y + .09))))


def car_wheels(b, d0, d1, y, z, w):
    """The wheels under a covered car (the car transporter's)."""
    if not b.near:
        return
    b.box("CAR UNDERSIDE", "black", (d0 + .15, d1 - .15), (y - w / 2 + .30, y + w / 2 - .30), (z + .17, z + .40), .02)
    for u in (.19, .81):
        for s in (1, -1):
            d = d0 + (d1 - d0) * u
            b.lathe("CAR WHEEL", "rubber", [(0, -.10), (.20, -.10), (.30, -.10), (.32, -.08), (.32, .08), (.30, .10), (.20, .10), (0, .10)], (d, y + s * (w / 2 - .15), z + .32), "y", 26)
            b.lathe("CAR RIM", "rim", [(0, -.02), (.10, -.01), (.20, .0), (.21, -.02), (0, -.03)], (d, y + s * (w / 2 - .045), z + .32), "y", 18) if b.near else None


def crate(b, d0, d1):
    """A machine in its wooden crate: runners, boards with gaps, battens, corner irons, two straps with ratchets."""
    w, h, z = 1.9, 1.32, Z
    for q in (-.72, 0, .72):
        b.box("CRATE RUNNER", "wood", (d0, d1), (q - .05, q + .05), (z, z + .10), .004)
    b.box("CRATE", "wood", (d0 + .03, d1 - .03), (-w / 2 + .03, w / 2 - .03), (z + .10, z + h), 0)
    n = 9 if b.close else 3
    for k in range(n) if b.near else ():
        c, e = z + .10 + (h - .10) * k / n, z + .10 + (h - .10) * (k + 1) / n - .010
        for s in (1, -1):
            b.box("CRATE BOARD", "wood", (d0 + .01, d1 - .01), tuple(sorted((s * (w / 2 - .032), s * (w / 2 - .010)))), (c, e), 0)
        for q in ((d0 + .008, d0 + .032), (d1 - .032, d1 - .008)):
            b.box("CRATE BOARD", "wood", q, (-w / 2 + .01, w / 2 - .01), (c, e), 0)
    for d in np.linspace(d0 + .06, d1 - .06, 4):
        for s in (1, -1):
            b.box("CRATE BATTEN", "wood", (d - .05, d + .05), tuple(sorted((s * (w / 2 - .012), s * (w / 2 + .012)))), (z + .10, z + h + .012), .003)
        b.box("CRATE BATTEN", "wood", (d - .05, d + .05), (-w / 2, w / 2), (z + h, z + h + .024), .003)
    y = 1.20
    for d in (d0 + .52, d1 - .52):
        b.strap([(d + .07, -y, z + .068), (d + .07, -w / 2 - .016, z + h + .010), (d + .07, -w / 2 + .02, z + h + .028), (d + .07, w / 2 - .02, z + h + .028), (d + .07, w / 2 + .016, z + h + .010), (d + .07, y, z + .068)], .05)
        b.ratchet((d + .07, w / 2 + .115, z + .55), (0, .20, -1.0))


# ------------------------------------------------------------------------------------------------ under it
def tipper(b, v, g, e):
    """The frame that tips: two box beams on slide pads, the long ram that pushes the bed, the hinge at its rear; and the two rams that tip it."""
    L, (hd, hz) = g.L, g.hinge
    lo, hi = SUB + .012, SUB + .106
    with b.move("tip_frame", (hd, 0, hz), "y", 17.0, -g.tip * e.tip):
        for s in (1, -1):
            b.beam("TIP FRAME", "chassis", (.42, s * .435, (lo + hi) / 2), (L - .92, s * .435, (lo + hi) / 2), .085, hi - lo, .008, wall=.008)
            for d in np.arange(.55, L - .95, .8) if b.near else ():
                b.box("SLIDE PAD", "plate_white", (d - .08, d + .08), tuple(sorted((s * .396, s * .474))), (hi, hi + .006), 0)
                b.box("SLIDE GUIDE", "chassis", (d - .07, d + .07), tuple(sorted((s * .478, s * .492))), (hi - .05, hi + .030), .003)
        for d in (.48, L * .36, L * .62, L - 1.0):
            b.box("TIP FRAME CROSS", "chassis", (d - .045, d + .045), (-.40, .40), (lo + .006, hi - .006), .006)
        x = g.far * e.slide
        b.cylinder((.62, .0, SUB + .060), (min(L - 1.05, .62 + L * .42) + x * .0 + min(x, L - 2.4 - L * .42) * 1.0, 0, SUB + .060), .042, .6, stroke=L * .42, mat="dark")
        with b.move("bed", (0, 0, 0), "slide", (-g.far, 0, 0), e.slide):
            bed(b, v, g, e)
    # the hinge on the truck's frame
    for s in (1, -1):
        b.lugs("TIP HINGE", "chassis", (hd, hz), [(hd - .20, -.16), (hd + .20, -.16)], .058, .10, .014, y=s * .435)
        b.pipe("HINGE PIN", "steel", [(hd, s * .36, hz), (hd, s * .51, hz)], .028, 14)
    if not b.near and not e.tip:
        return
    t = math.radians(g.tip * e.tip)
    x, z = 1.55, .02                                                      # where the rams push the frame, forward of the hinge
    q = (hd - (x * math.cos(t) - z * math.sin(t)), hz + x * math.sin(t) + z * math.cos(t))
    for s in (1, -1):
        b.cylinder((hd - 2.35, s * .30, .035), (q[0], s * .30, q[1] - .0), .040, .6, stroke=.80, mat="dark")


def legs(b, v, g, e):
    """The tail's rollers: two legs that let down until their roller stands on the road, so that the truck does not rise in front."""
    d, zf = g.L - .42, -v.frame_z
    b.box("TAIL BEAM", "works", (d - .07, d + .07), (-1.0, 1.0), (-.16, -.03), .012)
    for s in (1, -1):
        y = s * .93
        b.beam("ROLLER LEG", "works", (d, y, .02), (d, y, -.34), .12, .12, .010, wall=.008)
        rest = .30
        with b.move("roller_leg." + ("L" if s > 0 else "R"), (d, y, 0), "slide", (0, 0, -rest), e.legs):
            z = zf + rest
            b.beam("ROLLER POST", "galv", (d, y, -.10), (d, y, z + .10), .092, .092, .006)
            for q in (1, -1):
                b.sheet("ROLLER FORK", "works", hull([(d, z + .062)], .036, [(d - .05, z + .16), (d + .05, z + .16)]), "side", y + q * .085 - .006, y + q * .085 + .006)
            b.box("ROLLER HEAD", "works", (d - .05, d + .05), (y - .09, y + .09), (z + .145, z + .165), .004)
            b.lathe("ROAD ROLLER", "steel", [(0, -.076), (.056, -.076), (.062, -.068), (.062, .068), (.056, .076), (0, .076)], (d, y, z + .062), "y", 20)


def controls(b, v, g):
    """The levers on both sides under a small roof, their hoses; the panel for the lamps."""
    d = g.L - .80
    for s in (1, -1):
        b.box("CONTROL BRACKET", "chassis", (d - .02, d + .02), tuple(sorted((s * .44, s * 1.02))), (-.18, -.14), .004)
        with b.set_at((d, s * 1.14, -.245), turn("y", 0)):
            b.levers(0, 0, 0, 6, "y" if s > 0 else "-y", .048, .105)
        b.sheet("LEVER ROOF", "black", [(s * .98, .0), (s * 1.205, -.028), (s * 1.205, -.040), (s * .98, -.012)], "front", d - .21, d + .21)
        b.box("LEVER TRAY", "black", (d - .20, d + .20), tuple(sorted((s * 1.00, s * 1.19))), (-.262, -.248), .003)
        for q in (-.195, .195):
            b.box("LEVER SIDE", "black", (d + q - .004, d + q + .004), tuple(sorted((s * .99, s * 1.19))), (-.255, -.02), 0)


def fork(b, v, g, e):
    """The fork for a second car: an arm on a pin under the tail, folded up flat for the road; it slides out, its cross bar swings and carries two wheel frames."""
    d, z = g.fork
    rest = 2.5                                                            # it lies flat under the tail when it is not used, a little raised
    now = rest * (1 - e.fork) - 4.0 * e.fork
    for s in (1, -1):
        b.sheet("FORK CARRIER", "works", hull([(d, z)], .085, [(d - .34, -.05), (d + .10, -.05)]), "side", *sorted((s * .110, s * .128)), .002)
        b.bolts([(d - .28 + .11 * k, s * .130, -.10) for k in range(4)], "y", .012)
    b.pipe("FORK PIN", "steel", [(d, -.16, z), (d, .16, z)], .040, 16)
    b.sheet("FORK CARRIER WEB", "works", [(d - .33, -.06), (d - .30, -.06), (d - .07, z + .06), (d - .10, z + .05)], "side", -.11, .11)
    t = math.radians(now)
    at = lambda x, h: (d + x * math.cos(t) - h * math.sin(t), z + x * math.sin(t) + h * math.cos(t))                          # noqa: E731
    q = at(.16, -.105)
    b.cylinder((d - .42, 0, z - .02), (q[0], 0, q[1]), .042, .6, stroke=.40, mat="works")
    A = .62
    with b.move("fork", (d, 0, z), "y", rest, now):
        b.beam("FORK ARM", "works", (d - .06, 0, z), (d + A, 0, z), .20, .16, .014, wall=.012)
        b.lugs("FORK LUG", "works", (d + .16, z - .105), [(d + .08, z - .078), (d + .26, z - .078)], .040, .09, .012, pin=False)
        if b.near:
            b.collar("works", [(.10, .08), (-.10, .08), (-.10, -.08), (.10, -.08)], d + A, z, wide=.06, thick=.012, way=1, pads=False, name="FORK COLLAR")
        with b.move("fork_inner", (0, 0, 0), "slide", (-1.2, 0, 0), e.reach):
            b.beam("FORK INNER", "galv", (d + .10, 0, z), (d + A + .10, 0, z), .165, .125, .010)
            c = d + A + .16
            b.lathe("FORK SWIVEL", "steel", [(0, -.10), (.062, -.10), (.062, .10), (0, .10)], (c, 0, z), "z", 20)
            with b.move("fork_bar", (c, 0, z), "z", 45.0, 0.0):
                b.beam("FORK BAR", "works", (c, -.96, z), (c, .96, z), .11, .10, .010)
                b.stripes("front", (-.42, .42), (z - .035, z + .035), c + .0555, step=.09, lean=1, out=1) if v.stripes == "yes" else None
                for s in (1, -1):
                    y = s * .78
                    b.box("FRAME SLEEVE", "works", (c - .075, c + .075), (y - .10, y + .10), (z - .066, z + .066), .010)
                    b.pipe("LOCK KNOB", "red_hose", [(c - .075, y, z + .03), (c - .13, y, z + .03)], .014, 10)
                    if e.fork > .5:                                        # the wheel frames: four bars round a tyre
                        lo = z - .035
                        for a in (c + .13, c + .62):
                            b.beam("WHEEL FRAME", "works", (a, y - .19, lo), (a, y + .19, lo), .055, .05, .008)
                        for q in (-.19, .19):
                            b.beam("WHEEL FRAME", "works", (c + .06, y + q, lo), (c + .65, y + q, lo), .05, .05, .008)
                    else:
                        for q, z1 in ((-.27, -.040), (.27, .040)):         # the L arms turned in against the bar, each on its pin
                            b.beam("WHEEL FRAME", "works", (c + .100, y - .30, z + z1), (c + .100, y + .20, z + z1), .052, .045, .008)
                            b.pipe("FRAME PIN", "steel", [(c + .100, y + q * .55, z - .085), (c + .100, y + q * .55, z + .085)], .015, 10)
                        b.ratchet((c + .02, y - s * .20, z + .055), (0, 1.0, 0))


def second_car(b, v, g, e):
    """The car whose front wheels stand in the frames."""
    t = math.radians(-4.0)
    x = .62 + .16 + 1.2 * e.reach + .375
    b.towed(v.car, g.fork[0] + x * math.cos(t), g.fork[1] + x * math.sin(t) - .10 + v.frame_z, -v.frame_z, "car_" + ("white" if v.car_paint != "white" else "blue"))


def make(v):
    b, g, e = Rig(v), shape(v), stance(v)
    b.keep = ("BED FLOOR", "BED EDGE", "BED NOSE", "BED BEAM", "HEAD FRAME", "HEAD PLATE", "HEAD FRAME POST", "HEAD FRAME BAR", "TIP FRAME", "RAM BARREL", "RAM ROD", "ROLLER LEG", "ROLLER POST", "FORK ARM", "FORK INNER", "FORK BAR", "WHEEL FRAME", "WINCH CHEEK", "ROPE",
              "CAR PAINT", "CAR GLASS", "CAR PANEL", "CAR TYRE", "CAR RIM", "STRAP", "CRATE", "PLANK JOINT", "SIDE RAIL", "NOSE SIDE", "ROLLER FORK", "ROAD ROLLER") if v.near else ()
    b.subframe(.0, g.L - .92)
    tipper(b, v, g, e)
    legs(b, v, g, e)
    controls(b, v, g)
    if v.fork == "yes":
        fork(b, v, g, e)
        if e.fork == 1 and v.pose == "second":
            second_car(b, v, g, e)
    if v.level == "light":
        b.out = [p for p in b.out if p.lamp or p.name in ("BED FLOOR", "BED EDGE", "BED NOSE", "HEAD FRAME", "HEAD PLATE", "HEAD FRAME BAR", "CAR", "CRATE", "TIP FRAME", "ROLLER LEG", "ROLLER POST", "FORK ARM", "FORK INNER", "FORK BAR", "WINCH CHEEK", "SIDE RAIL",
                                                              "BED BEAM", "RAM BARREL")]
    if e.slide == 0:
        b.boxes = [((g.L, 2 * g.y, .20), (-g.L / 2, 0, Z - .08)), ((.07, 2.4, g.head), (-.055, 0, Z + g.head / 2))]
        if v.carries == "car":
            b.boxes.append(((4.2, 1.7, 1.15), (-3.1, 0, Z + .75)))
        elif v.carries == "crate":
            w = min(2.7, g.L - 2.0)
            b.boxes.append(((w, 1.9, 1.32), (-1.0 - w / 2, 0, Z + .66)))
    else:                                                                  # slid back, or tipped to the road: the bed turned about its hinge, far away too
        R, c = turn("y", -g.tip * e.tip), np.array([-g.hinge[0], 0, g.hinge[1]])
        for size, at in (((g.L, 2 * g.y, .20), (-g.L / 2, 0, Z - .08)), ((.07, 2.4, g.head), (-.055, 0, Z + g.head / 2))):
            b.far.append(rbox("FAR", "alu", size, (at[0] - g.far * e.slide, *at[1:]), 0, 0).moved(R, c - R @ c))
    m = b.done(1)
    for p in m.parts:
        if p.mat in ("second", "works"):
            p.zone = {"second": 5, "works": 6}[p.mat]
            p.mat = "body"
        elif p.mat == "body":
            p.zone = 4
    return m


def high(v):
    return Z + max(1.08 + (.178 if v.lights == "yes" else .036), {"car": 1.70 if v.car == "suv" else 1.52, "crate": 1.37}.get(v.carries, 0))


def letters(v):
    """On the head frame's plate there is no room; a name stands on the side of what the truck carries underneath, or on the bed's edge when it is steel."""
    return []


def check(v, lay):
    if v.pose == "second" and v.fork == "no":
        return (("The second car needs its fork", ("body_fork", "body_pose")),)
    if v.pose == "down" and v.carries != "none":
        return (("The bed comes down empty: a car is winched up after that", ("body_carries", "body_pose")),)
    return ()


def tools(b, k, d0, d1, z0, z1, y0, y1):
    """What lies in a recovery truck's locker: chains on hooks, shackles, blocks, a light."""
    zs = [z0 + .02] if z1 - z0 < 1.2 else [z0 + .02, z0 + .60, z0 + 1.15]
    for q, z in enumerate(zs):
        if q:
            b.box("SHELF", "galv", (d0, d1), (y0 + .02, y1 - .02), (z - .025, z - .005), 0)
        top = zs[q + 1] - .03 if q + 1 < len(zs) else z1 - .04
        (_small if top - z < .55 else (_chains, _forks, _cones, _slings)[(k + q) % 4])(b, d0 + .06, d1 - .06, z, min(top, z + .82), (y0, y1) if abs(y1) > abs(y0) else (y1, y0))
    b.box("LOCKER LAMP", "white_lamp", (d0 + .05, d1 - .05), (y1 - .06, y1 - .04), (z1 - .03, z1 - .015), 0)


def _row(d0, d1, gap):
    n = max(1, int((d1 - d0) / gap))
    return [d0 + (k + .5) * (d1 - d0) / n for k in range(n)]


def _small(b, d0, d1, z, top, y):
    """A low locker: wooden blocks, a chain in a heap, a case, a rolled strap."""
    back, front = y
    m = back + (front - back) * .55
    for k, d in enumerate(_row(d0, d1, .30), int(z * 5)):
        if k % 4 == 0:
            b.box("BLOCK", "wood", (d - .10, d + .10), (m - .15, m + .15), (z, z + .16), .008)
        elif k % 4 == 1:
            b.lathe("CHAIN", "galv", [(.03, 0), (.10, .01), (.11, .06), (.07, .11), (.03, .08)], (d, m, z), "z", 14)
        elif k % 4 == 2:
            b.box("TOOL CASE", "red_hose", (d - .11, d + .11), (m - .14, m + .14), (z, z + .16), .02)
        else:
            b.lathe("STRAP ROLL", "yellow_hose", [(0, 0), (.09, 0), (.09, .09), (0, .09)], (d, m, z), "z", 14)


def _chains(b, d0, d1, z, top, y):
    """Lashing chains over hooks on the back wall, shackles in a tray below."""
    back, front = y
    s = 1 if front > back else -1
    for d in _row(d0, d1, .46):
        c = back + s * .10
        b.pipe("TOOL HOOK", "steel", [(d, back + s * .01, top - .10), (d, c + s * .04, top - .10), (d, c + s * .06, top - .06)], .010, 7)
        low = max(z + .16, top - .52)
        P = [(d - .05, c, low + .08), (d - .045, c, top - .13), (d, c + s * .015, top - .085), (d + .045, c, top - .13), (d + .05, c, low + .02)]
        if b.close and hasattr(b, "chain"):
            b.chain(P, .019, "worn_steel", "LASHING CHAIN")
        else:
            b.pipe("LASHING CHAIN", "worn_steel", P, .016, 5)
    b.box("SHACKLE TRAY", "galv", (d0, d1), tuple(sorted((back + s * .16, front - s * .10))), (z, z + .060), .004)
    for k, d in enumerate(_row(d0 + .03, d1 - .03, .34)):
        a = np.radians(np.linspace(-30, 210, 8))
        m = (back + s * .16 + front - s * .10) / 2
        b.pipe("TOOL SHACKLE", "galv" if k % 2 else "yellow_hose", [(d + .050 * math.cos(t), m + .055 * math.sin(t), z + .078) for t in a], .015, 5)
        b.pipe("SHACKLE BOLT", "steel", [(d - .075, m - .035, z + .078), (d + .075, m - .035, z + .078)], .012, 7)


def _forks(b, d0, d1, z, top, y):
    """Axle forks of three sizes, each stuck on a pin; a snatch block at the end."""
    back, front = y
    m = back + (front - back) * .55
    for k, d in enumerate(_row(d0, d1, .34)):
        r = (.060, .080, .100)[k % 3]
        b.pipe("FORK PEG", "steel", [(d, m, z), (d, m, z + .10)], .026, 10)
        h = z + .10 + r
        b.beam("SPARE FORK", "worn_steel", (d, m, z + .06), (d, m, h - r * .3), .070, .070, .008)
        a = np.radians(np.linspace(200, 340, 6))
        o = [(d + (r + .030) * math.cos(t), h + r + (r + .030) * math.sin(t)) for t in a] + [(d + r + .030, h + r + .09), (d + r, h + r + .09)]
        o += [(d + r * math.cos(t), h + r + r * math.sin(t)) for t in a[::-1]] + [(d - r, h + r + .09), (d - r - .030, h + r + .09)]
        b.sheet("SPARE FORK CUP", "worn_steel", o, "side", m - .035, m + .035, .003)


def _cones(b, d0, d1, z, top, y):
    """Cones in a stack, wooden blocks in another, a red case."""
    back, front = y
    m = (back + front) / 2
    w = d1 - d0
    b.cone(d0 + .20, m, z, n=2) if top - z > .80 else None
    s = 1 if front > back else -1
    for k in range(min(4, int((top - z) / .09))):
        c = d0 + .44 + .20
        if c + .20 < d1:
            b.box("WOOD BLOCK", "wood", (c - .19 + .012 * (k % 2), c + .19 - .010 * (k % 3)), tuple(sorted((m - s * .18, m + s * .17))), (z + .085 * k, z + .085 * k + .080), .006)
    if w > .95:
        c = d1 - .14
        b.box("TOOL CASE", "red_hose", (c - .13, c + .13), tuple(sorted((m - s * .20, m + s * .16))), (z, z + .30), .025)
        b.pipe("CASE GRIP", "black", [(c - .05, m, z + .30), (c - .05, m, z + .335), (c + .05, m, z + .335), (c + .05, m, z + .30)], .008, 6)


def _slings(b, d0, d1, z, top, y):
    """Round slings hanging in loops, each load its own colour; a coil of rope and two fire extinguishers' worth of room below."""
    back, front = y
    s = 1 if front > back else -1
    for k, d in enumerate(_row(d0, d1, .22)):
        c = back + s * .09
        b.pipe("TOOL HOOK", "steel", [(d, back + s * .01, top - .10), (d, c + s * .05, top - .10), (d, c + s * .07, top - .06)], .010, 7)
        low = max(z + .20, top - .50 - .07 * (k % 2))
        P = [(d, c, top - .078), (d + .040, c, top - .11), (d + .055, c, top - .19), (d + .060, c, low + .07), (d + .040, c, low + .018), (d, c, low), (d - .040, c, low + .018), (d - .060, c, low + .07), (d - .055, c, top - .19), (d - .040, c, top - .11), (d, c, top - .078)]
        b.pipe("ROUND SLING", ("mark_green", "yellow_hose", "red_hose", "lens_amber")[k % 4], P, .021, 5)
    for d in _row(d0, d1, .55):
        m = front - s * .20
        for q in range(2):
            b.lathe("ROPE COIL", "galv", [(.115, 0), (.150, .012), (.150, .030), (.115, .040), (.090, .022)], (d, m, z + .034 * q), "z", 16)


def floors(v):
    return [floor(Z, .80, v.length - .44, 2.30, rails_strong(.80, v.length, 2.5, .42), 2.5)]


FLOORS = {"slide_bed": floors}


def _ready(key, label, cab, bed, second=None, works=None, frame=None, **more):
    p = {"scheme": "cab", "c1": cab, "c2": bed, "vessel": bed, "second": second or bed, "works": works or bed}
    return Ready(key, label, {**p, **({"frame": frame} if frame else {})}, more)


READY = (
    _ready("yellow", "Yellow, black frame", "RAL 1021", "RAL 1021", "RAL 9005", "RAL 9005", "RAL 9005"),
    _ready("white_red", "White, red head frame and fork", "RAL 9016", "RAL 3020", "RAL 3020", "RAL 3020", "RAL 7021"),
    _ready("blue_yellow", "Blue, yellow bed", "RAL 5010", "RAL 1021", "RAL 5010", "RAL 1021", "RAL 7021", style="steel"),
    _ready("red", "All red, steel bed grey", "RAL 3020", "RAL 7042", "RAL 3020", "RAL 3020", "RAL 7021", style="steel"),
    _ready("orange_white", "Orange, white bed", "RAL 2011", "RAL 9016", "RAL 9016", "RAL 2011", "RAL 7043", style="steel"),
    _ready("black", "Black and aluminium", "RAL 9005", "RAL 9005", "RAL 9005", "RAL 9005", "RAL 9005"),
    _ready("green", "Green, grey frame", "RAL 6018", "RAL 7016", "RAL 7016", "RAL 7016", "RAL 7016"),
    _ready("silver", "Silver, dark grey", "RAL 9006", "RAL 7016", "RAL 7016", "RAL 7016", "RAL 7021"),
)

O = Option
MODULE = Body("slide_bed", "Recovery, sliding bed", make, weight=1, version=2, hangs=1.02, length=(5.0, 8.0, .05, 6.2), high=high, width=lambda v: 2.50, usual={"rear": ("lamps",), "left": ("side_locker",), "right": ("side_locker",)}, gives=("closed", "recovery"), least=lambda v: 2.5,
              fields=(Field("carries", "Load", (O("none", "Empty", 5), O("car", "A car", 5), O("crate", "A machine in its crate", 2))),
                      Field("car", "Which car", (O("hatch", "Hatchback", 5), O("small", "Small car", 3), O("saloon", "Saloon", 3), O("estate", "Estate", 3), O("suv", "SUV", 3))),
                      Field("car_paint", "Its colour", (O("red", "Red", 3), O("silver", "Silver", 4), O("white", "White", 4), O("blue", "Blue", 3), O("dark", "Black", 4))),
                      Field("style", "Bed", (O("alu", "Aluminium planks", 6), O("steel", "Steel, painted", 4))),
                      Field("pose", "Bed stands", (O("road", "On the truck", 9), O("back", "Slid back", 0), O("down", "Down to the road", 0), O("second", "With a second car on the fork", 0))),
                      Field("fork", "Fork for a second car", (O("yes", "Yes", 6), O("no", "No", 4))),
                      Field("rails", "Side rails", (O("no", "None", 6), O("up", "Up", 4))),
                      Field("stripes", "Red and white stripes", (O("yes", "Yes", 8), O("no", "No", 2))),
                      Field("lights", "Beacons and work lamps", (O("yes", "Yes", 9), O("no", "No", 1))),
                      Field("used", "Marks of work", (O("worked", "Some", 6), O("new", "None: new", 2), O("dirty", "Much", 2)))),
              check=check, mass=lambda v: 1.1 + .24 * v.bed + (.45 if v.fork == "yes" else 0), asks=("bed", "frame_z"), letters=letters, ready=READY, painted={"vessel": "Bed (steel)", "second": "Head frame", "works": "Fork and legs"})

_USED = (circle, onto, rect)
