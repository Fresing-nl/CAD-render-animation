"""A platform to work on the overhead line (task 0907a): a mast in the middle of a flat deck lifts it straight up, then it swings out to either side.

What moves: ``mast_1`` and ``mast_2`` (the mast's two inner tubes, up) and ``platform`` (turns on the mast's head, carried by ``mast_2``)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import SUB, Shop, math, np, rounded

DECK = SUB + .16                                         # its floor above the frame
STROKE = 1.0                                             # m each of the two tubes comes out
FLOOR = DECK + .98                                       # the platform's floor above the frame, on the road
WIDE = {"narrow": 1.30, "normal": 1.60, "wide": 2.00}    # the platform's width
RAIL = {"yellow": "yellow_hose", "grey": "galv", "vehicle": "body"}      # its railing
MAST = .62                                               # the mast's middle behind the body's front wall
POSES = {"road": (0.0, 0.0), "up": (1.0, 0.0), "side": (1.0, 78.0)}      # how far out, how far round


def reach(length: float) -> tuple:
    """The platform's two ends, metres behind the mast's middle."""
    return -.45, min(length - MAST - .10, 4.4)


def make(v):
    b, L = Shop(v), v.length
    y, n = 1.225, 5 if v.close else 2
    out, turned = POSES[v.pose]
    b.subframe()
    b.box("DECK", "alu", (.0, L - .02), (-y, y), (DECK - .012, DECK), 0)
    b.box("DECK EDGE", "body", (.0, L), (y - .02, y + .010), (DECK - .10, DECK + .004), .006, both=True)
    b.box("DECK EDGE", "body", (L - .03, L), (-y, y), (DECK - .10, DECK + .004), .006)
    for d in np.arange(.06, L - .05, .062) if b.close else ():
        for s in (1, -1):
            b.box("TREAD BAR", "alu", (d - .004, d + .004), (s * .95 - .22, s * .95 + .22), (DECK, DECK + .003), 0)
    # ---- lockers along both sides of the deck, under the platform
    for d0, d1 in ((MAST + .55, MAST + 1.75), (MAST + 1.85, min(L - .75, MAST + 3.05))) if v.under == "lockers" else ():
        if d1 - d0 < .6:
            continue
        b.box("LOCKER", "body", (d0, d1), (y - .46, y - .01), (DECK, DECK + .52), .012, 3, both=True)
        b.box("LOCKER DOOR", "body", (d0 + .03, d1 - .03), (y - .012, y - .002), (DECK + .03, DECK + .49), .006, both=True)
        for d in (d0 + .25, d1 - .25):
            b.box("LOCKER LATCH", "black", (d - .05, d + .05), (y - .004, y + .006), (DECK + .38, DECK + .43), .003, both=True)
    # ---- the mast: three tubes one in the other; it reaches down between the frame's rails
    m0 = -.30
    b.box("MAST FOOT", "chassis", (MAST - .36, MAST + .36), (-.42, .42), (SUB, DECK + .02), .008)
    for s in (1, -1):
        b.sheet("MAST GUSSET", "chassis", rounded([(MAST - .34, DECK), (MAST + .34, DECK), (MAST + .20, DECK + .36), (MAST - .20, DECK + .36)], .03, n), "side", s * .235 - .007, s * .235 + .007)

    def tube_(name, mat, half, z0, z1, r=.02):
        b.box(name, mat, (MAST - half, MAST + half), (-half, half), (z0, z1), r, 2)
    tube_("MAST", "body", .225, m0, FLOOR - .20)
    b.box("MAST COLLAR", "body", (MAST - .245, MAST + .245), (-.245, .245), (FLOOR - .27, FLOOR - .20), .010)
    with b.move("mast_1", (MAST, 0, 0), "slide", (0, 0, STROKE), out):
        tube_("MAST", "plate_white", .185, m0 + .05, FLOOR - .15)
        b.box("MAST COLLAR", "plate_white", (MAST - .205, MAST + .205), (-.205, .205), (FLOOR - .20, FLOOR - .15), .008)
        with b.move("mast_2", (MAST, 0, 0), "slide", (0, 0, STROKE), out):
            tube_("MAST", "plate_white", .145, m0 + .10, FLOOR - .13)
            b.lathe("SLEW RING", "steel", [(0, 0), (.30, 0), (.30, .035), (.26, .04), (.26, .055), (0, .055)], (MAST, 0, FLOOR - .135), "z", 32)
            with b.move("platform", (MAST, 0, FLOOR), "z", 180.0, turned):
                platform(b, L, WIDE[v.wide] / 2, RAIL[v.rail])
    # ---- on the road the platform's far end lies on a rest; a ladder up to the deck; lamps
    e = MAST + reach(L)[1] - .35
    for s in (1, -1):
        b.beam("PLATFORM REST", "body", (e, s * .34, DECK), (e, s * .34, FLOOR - .20), .07, .07)
    b.box("PLATFORM REST", "body", (e - .04, e + .04), (-.42, .42), (FLOOR - .22, FLOOR - .16), .006)
    b.box("REST PAD", "rubber", (e - .05, e + .05), (-.36, .36), (FLOOR - .16, FLOOR - .135), .006)
    for s in (1, -1):
        b.pipe("LADDER SIDE", "galv", [(L + .02, s * .20 - .85, -.35), (L + .02, s * .20 - .85, DECK + .95)], .018, 8)
    for z in np.arange(-.28, DECK, .28):
        b.pipe("LADDER RUNG", "galv", [(L + .02, -1.05, z), (L + .02, -.65, z)], .014, 7)
    b.box("PANEL POST", "body", (.16, .24), (y - .16, y - .08), (DECK, DECK + .46), .008)
    b.panel(.20, y - .02, DECK + .62, "y", .30, .34, "body")
    b.side_markers(y + .012, DECK - .055)
    b.tape(.2, L - .2, y + .012, DECK - .085, .02)
    b.tape_rear(L + .001, .3, 1.15, DECK - .05)
    b.beacon(.10, 1.05, DECK, "body_beacon", both=True)
    b.boxes = [((L, 2.45, .5), (-L / 2, 0, -.12)), ((.45, .45, FLOOR - DECK), (-MAST, 0, (FLOOR + DECK) / 2))]
    b.logo = [(s, -L / 2, -.2, .3 * L, .3, y + .003) for s in (1, -1)]
    return b.done(1)


def platform(b, L, h, rail):
    """The floor of plate on its beams, a rail all round with knee rail and toe boards, its control box. ``h`` = half its width."""
    e0, e1 = reach(L)
    a, e = MAST + e0, MAST + e1
    for s in (1, -1):
        b.beam("PLATFORM BEAM", "body", (a, s * .27, FLOOR - .075), (e, s * .27, FLOOR - .075), .06, .12, .006)
    for d in np.linspace(a + .03, e - .03, 7):
        b.box("PLATFORM CROSS", "body", (d - .025, d + .025), (-h, h), (FLOOR - .075, FLOOR - .015), .004)
    b.box("PLATFORM FLOOR", "alu", (a, e), (-h, h), (FLOOR - .015, FLOOR), 0)
    for d in np.arange(a + .06, e - .03, .062) if b.close else ():
        b.box("TREAD BAR", "alu", (d - .004, d + .004), (-h + .04, h - .04), (FLOOR, FLOOR + .003), 0)
    b.box("TOE BOARD", "alu", (a, e), (h - .012, h), (FLOOR, FLOOR + .15), 0, both=True)
    for d in ((a, a + .012), (e - .012, e)):
        b.box("TOE BOARD", "alu", d, (-h, h), (FLOOR, FLOOR + .15), 0)
    c = [(a + .02, h - .02), (e - .02, h - .02), (e - .02, -h + .02), (a + .02, -h + .02)]
    for z, r in ((1.10, .021), (.62, .016)):
        for p, q in zip(c, c[1:] + c[:1]):
            b.pipe("PLATFORM RAIL", rail, [(*p, FLOOR + z), (*q, FLOOR + z)], r, 8)
    k = max(2, math.ceil((e - a) / 1.1))
    posts = [(d, s * (h - .02)) for d in np.linspace(a + .02, e - .02, k + 1) for s in (1, -1)]
    for p in posts:
        b.pipe("PLATFORM POST", rail, [(*p, FLOOR), (*p, FLOOR + 1.10)], .019, 8)
    b.box("PLATFORM CONTROL", "black", (a + .05, a + .24), (-.26, .26), (FLOOR + .84, FLOOR + 1.06), .02, 1)
    if b.near:
        for q in range(4):
            b.pipe("JOYSTICK", "black", [(a + .14, -.17 + q * .105, FLOOR + 1.06), (a + .14, -.17 + q * .105, FLOOR + 1.13)], .009, 6)
        b.lathe("STOP BUTTON", "red_hose", [(0, .03), (.018, .03), (.018, 0), (0, 0)], (a + .19, .20, FLOOR + 1.06), "z", 12)


GUARDED = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
MODULE = Body("line_platform", "Overhead line platform", make, weight=0, length=(4.6, 6.6, .05, 5.4), high=lambda v: FLOOR + 1.16, width=lambda v: 2.48, usual=GUARDED, gives=("closed", "lifts_people"), least=lambda v: 2.0,
              fields=(Field("pose", "Platform", (Option("road", "Down, on the road", 9), Option("up", "Raised", 0), Option("side", "Raised and swung out", 0))),
                      Field("wide", "Width of the platform", (Option("normal", "1.6 m", 4), Option("narrow", "1.3 m", 1), Option("wide", "2.0 m", 1))),
                      Field("rail", "Railing", (Option("yellow", "Yellow", 6), Option("grey", "Galvanised", 2), Option("vehicle", "As the vehicle", 1))),
                      Field("under", "Under the platform", (Option("lockers", "Lockers", 4), Option("open", "Open floor", 1)))),
              mass=lambda v: 2.4 + .45 * v.bed, asks=("bed", "frame_z"))
