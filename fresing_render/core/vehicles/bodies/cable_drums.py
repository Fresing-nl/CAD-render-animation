"""Cable-drum truck, made again (task 0894g; the first one: 0883i).

Four ways to hold a drum, each with its own steps:
arms    the truck backs up to the drum, a shaft goes through it, two arms take the shaft by its ends and swing the drum in (``swing(v)`` works out how long
        they must be so the drum clears the ground, the rear beam and the deck); paying out, they hold it free of its rests
rollers the drum stands with its flanges on four rollers, one pair driven
stands  the shaft lies in two A-frames, a motor on one end, a disc brake on the other, so the drum never runs on by itself
chocks  only carried: beams, wedges, chains through the core
"""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Number, Option
from ._service import SUB, WORKS, Yard, own_colour, circle, math, np, rect, rounded, turn
from ._special import BARE, floor

DRUMS = {2.0: (1.00, .85), 2.2: (1.10, .90), 2.4: (1.20, .95), 2.6: (1.40, 1.05), 2.8: (1.60, 1.15)}      # flange: core, winding width (maker's list, rounded)
CABLES = {"thick": .055, "thin": .032, "heavy": .095}
DECK = SUB + .14
Y = 1.25
FRONT = .72                                                                # what the wall, the pump and the shafts take in front


def swing(v, D):
    """The arms: pivot, length, the drum's place on the truck and behind it."""
    dp, zp = v.length - .30, DECK + .42
    zc, low = DECK + .08 + D / 2, -(v.frame_z or .85) + D / 2
    out = v.length + .10 + D / 2 - dp                                        # behind the truck it stands clear of the rear beam
    far = math.hypot(out, low - zp)
    far = max(far, abs(zc - zp) + .02)
    dc = dp - math.sqrt(far * far - (zc - zp) ** 2)
    a0, a1 = math.atan2(zc - zp, dc - dp), math.atan2(low - zp, out)
    return SimpleNamespace(dp=dp, zp=zp, far=far, dc=dc, zc=zc, low=low, dl=dp + out, angle=math.degrees(a0 - a1))


# The crank that swings the arms, seen from an arm's pivot (to the rear, up): a ram on a rocker, the rocker's end joined to the arm by a link, as at a digger's bucket. One ram straight
# on the arm has no lever left when it must swing 130 degrees; this one keeps a fifth of the load's own lever everywhere (searched for over drums of 2.0 - 2.6 m, frames .83 - 1.05 m high).
LUG, BETA, ROCKER_AT, ROCKER, LINK, RAM_AT = .35, -1.6, (-.158, .254), .60, .291, (-2.0, -.177)


def crank(s, now):
    """Where the arm's lug pin and the pin between rocker, link and ram stand with the arms ``now`` degrees round; (d, z) of the body."""
    a = math.atan2(s.zc - s.zp, s.dc - s.dp) + math.radians(now)
    o = np.array([s.dp, s.zp])
    A, Q = o + LUG * np.array([math.cos(a + BETA), math.sin(a + BETA)]), o + ROCKER_AT
    u = A - Q
    n = float(np.hypot(*u))
    p = (n * n + ROCKER ** 2 - LINK ** 2) / (2 * n)
    u /= n
    return A, Q + u * p - np.array([-u[1], u[0]]) * math.sqrt(max(0.0, ROCKER ** 2 - p * p)), Q, o + RAM_AT


def turned(v, s):
    """How far the arms are swung to the rear now, degrees."""
    return {"road": 0.0, "work": -10.0, "lift": -s.angle}[v.pose]


def shape(v):
    D = v.drum or 2.2
    core, wide = DRUMS[min(DRUMS, key=lambda q: abs(q - D))]
    L, zc = v.length, DECK + .08 + D / 2
    s = swing(v, D) if v.holds == "arms" else None
    if s:
        at = [s.dc]
        d = s.dc - D - .14
        while d - D / 2 > FRONT + .02:
            at.append(d)
            d -= D + .14
        at = at[::-1]
    else:
        room = L - FRONT - .42
        n = max(1, int(room / (D + .14)))
        at = [FRONT + room * (k + .5) / n for k in range(n)]
    n = len(at)
    stands = {"one": [at[-1]], "full": at, "empty": []}[v.carries]
    return SimpleNamespace(L=L, D=D, core=core, wide=wide, zc=zc, places=at, at=stands, swing=s, half=wide / 2 + (.07 if v.flange == "wood" else .045), cable=CABLES[v.cable], n=n)


def way(v):
    """A drum turns so that its cable runs off to the rear."""
    return 360.0 if v.off == "bottom" else -360.0


def look(v):
    return {"body": WORKS, "yellow": "yellow_hose", "orange": "orange_plate", "blue": "service_blue", "grey": "machine_grey"}[v.machine]


def make(v):
    b, g, m = Yard(v), shape(v), look(v)
    b.keep = ("DECK", "EDGE BEAM", "DRUM FLANGE", "DRUM CABLE", "DRUM ARM", "STAND", "DRUM BATTEN", "DRUM SPOKE")
    deck(b, v, g)
    front(b, v, g, m)
    {"arms": arms, "rollers": rollers, "stands": stands, "chocks": chocks}[v.holds](b, v, g, m)
    if v.holds in ("rollers", "stands"):
        tail(b, v, g, m)
    b.boxes = [((g.L, 2 * Y, .16), (-g.L / 2, 0, DECK - .07)), *(((g.D * .9, g.wide, g.D * .9), (-d, 0, g.zc)) for d in g.at[:3])]
    return own_colour(b.done(1))


# --------------------------------------------------------------------------------------------- what stands on every one of them
def deck(b, v, g):
    L, y = g.L, Y
    b.subframe()
    b.bearers(.04, L - .06, y - .05, (SUB, DECK - .008), .50)
    b.box("DECK", "deck_alu", (.02, L - .02), (-y + .045, y - .045), (DECK - .008, DECK), 0)
    b.box("EDGE BEAM", "body", (0, L), (y - .050, y), (DECK - .125, DECK + .014), .010, 2, both=True)
    b.box("EDGE BEAM", "body", (0, .05), (-y + .045, y - .045), (DECK - .125, DECK + .014), .010, 2)
    b.box("REAR BEAM", "body", (L - .09, L), (-y + .045, y - .045), (DECK - .185, DECK + .014), .012, 2)
    b.chequer((FRONT, L - .10), (.86, y - .06), DECK, "deck_alu", .090, both=True)
    for d in np.arange(.55, L - .3, 1.0) if b.close else ():
        b.sheet("LASHING BOWL", "dark", rounded(rect(d - .055, DECK - .100, d + .055, DECK - .018, 0), .02, 3), "side", y - .001, y + .0012, both=True)
        b.pipe("LASHING RING", "galv", [(d - .035, y + .002, DECK - .038), (d - .030, y + .010, DECK - .085), (d + .030, y + .010, DECK - .085), (d + .035, y + .002, DECK - .038)], .007, 4, both=True)
    b.side_markers(y + .001, DECK - .058)
    b.tape(.2, L - .2, y + .001, DECK - .104, .025)
    b.tape_rear(L + .001, .56, 1.14, DECK - .040)
    for s in (1, -1):                                                                                # boards that show how wide it is
        b.board(L + .004, s * 1.06, DECK - .13 - .17, .30, .30, lean=-s) if v.holds != "arms" else None
    if v.used != "new" and b.close:
        for s in (1, -1):
            G = np.array([[(-d, s * (y + .0005), z) for z in np.linspace(DECK - .122, DECK + .010, 5)] for d in np.linspace(.02, L - .02, 24)])
            b.crust(G, np.tile([0, s * 1.0, 0], (*G.shape[:2], 1)), .32 if v.used == "worked" else .66, .003, 7, .10, where=lambda u, w: (1 - w) * (.35 + .65 * u), mat="mud", name="DRIED MUD")
        for k, d in enumerate(g.at):                                                                 # earth the flanges brought up
            G = np.array([[(-(d + q), r, DECK + .001) for r in np.linspace(-g.half - .12, g.half + .12, 14)] for q in np.linspace(-.55, .55, 12)])
            b.crust(G, np.tile([0, 0, 1.0], (*G.shape[:2], 1)), .42 if v.used == "worked" else .70, .010, 11 + k, .11, where=lambda u, w: np.exp(-((np.abs(w - .5) - .39) / .10) ** 2) * (1 - np.abs(2 * u - 1) ** 2), mat="mud", name="DRIED MUD")


def front(b, v, g, m):
    """The wall behind the cab with its mesh, the pump set with its valves, spare shafts and collars in brackets, chains on hooks."""
    y, zt = Y, DECK + 1.36
    for q in (-y + .04, -.42, .42, y - .04):
        b.beam("FRONT POST", "body", (.045, q, DECK), (.045, q, zt), .07, .07, .010)
    for z in (DECK + .34, zt - .035):
        b.beam("FRONT BAR", "body", (.045, -y + .01, z), (.045, y - .01, z), .07, .07, .010)
    b.box("FRONT WALL", "body", (.030, .042), (-y + .06, y - .06), (DECK, DECK + .32), 0)
    st = .062 if b.close else .20
    for q in np.arange(-y + .10, y - .08, st) if b.near else ():
        b.pipe("FRONT MESH", "galv", [(.043, q, DECK + .36), (.043, q, zt - .06)], .0035, -2 if b.close else 3)
    for z in np.arange(DECK + .40, zt - .08, st) if b.near else ():
        b.pipe("FRONT MESH", "galv", [(.050, -y + .06, z), (.050, y - .06, z)], .0035, -2 if b.close else 3)
    b.beacon(.045, y - .10, zt - .002, "body_beacon", both=True)
    b.work_lamp(.10, .80, zt - .13, "deck_work", both=True)
    if not b.near:
        return
    # the pump set on the right: tank, motor pump, the block with its levers
    b.box("OIL TANK", m, (.14, .46), (-1.14, -.50), (DECK + .04, DECK + .58), .025, 3)
    b.box("OIL TANK FOOT", "chassis", (.16, .44), (-1.12, -.52), (DECK, DECK + .045), 0)
    b.lathe("TANK CAP", "black", [(0, 0), (.035, 0), (.040, .02), (.040, .05), (0, .055)], (.30, -.66, DECK + .575), "z", 14)
    b.lathe("TANK FILTER", "grey", [(0, 0), (.045, 0), (.045, .04), (.062, .045), (.062, .11), (.05, .125), (0, .125)], (.30, -.92, DECK + .575), "z", 16)
    b.box("VALVE BLOCK", "steel", (.50, .60), (-1.06, -.60), (DECK + .30, DECK + .42), .006)
    b.box("VALVE BRACKET", "chassis", (.46, .60), (-1.08, -.58), (DECK + .285, DECK + .30), 0)
    for k in range(5):
        q = -1.02 + .088 * k
        b.pipe("LEVER", "steel", [(.55, q, DECK + .42), (.55, q, DECK + .50), (.60, q, DECK + .60)], .006, 4)
        b.lathe("LEVER KNOB", "black" if k else "red_hose", [(0, -.016), (.013, -.008), (.013, .008), (0, .016)], (.603, q, DECK + .61), "z", 10)
        b.hose([(.60, q, DECK + .34), (.68, q + .01, DECK + .30), (.66, q + .06, DECK + .10), (.72, -.44 + .03 * k, DECK + .02), (1.1, -.42 + .03 * k, DECK + .015)], .009)
    # two shafts in brackets left, their collars on a peg
    for k in range(2):
        z = DECK + .52 + .20 * k
        b.pipe("SPARE SHAFT", "steel", [(.155, -.36, z), (.155, 1.12, z)], .040, 14)
        for q in (-.20, .92):
            b.sheet("SHAFT BRACKET", "body", [(.08, z - .10), (.10, z - .10), (.215, z - .048), (.215, z + .01), (.200, z + .01), (.200, z - .040), (.08, z - .040)], "side", q - .012, q + .012)
    for k in range(3):
        b.lathe("SHAFT COLLAR", m, [(.046, 0), (.085, 0), (.085, .045), (.046, .045), (.046, 0)], (.10 + .05 * k, .55, DECK + 1.06), "x", 18)
    b.pipe("COLLAR PEG", "steel", [(.05, .55, DECK + 1.020), (.27, .55, DECK + 1.020)], .012, 6)
    for k in range(3 if b.close else 0):
        q = -.10 + .14 * k
        b.pipe("CHAIN HOOK", "steel", [(.08, q, DECK + 1.10), (.13, q, DECK + 1.09), (.14, q, DECK + 1.12)], .008, 4)
        b.chain("CHAIN ON A HOOK", "galv", (.125, q - .02, DECK + 1.09), (.125, q + .02, DECK + 1.09), .075, .007, .55)
    b.box("CHOCK BOX", "body", (.14, .60), (.52, 1.16), (DECK, DECK + .34), .010)
    b.box("CHOCK BOX LID", "body", (.13, .61), (.51, 1.17), (DECK + .34, DECK + .355), .005)
    b.latch(.37, 1.161, DECK + .25)


def one_drum(b, v, g, k, d, z, tilt=None):
    seed = k + 1
    return b.cable_drum(d, 0, z, g.D, g.core, g.wide, g.cable, {"black": "sheath_black", "red": "sheath_red", "orange": "sheath_orange", "grey": "grey"}[v.sheath], v.flange, v.wound, (.84, .60, .74, .5)[k % 4],
                        (17 + 47 * k) if tilt is None else tilt, seed, .8 if v.used == "dirty" else .12 if v.used == "new" else .35)


def wound(g, k, v):
    c = g.core / 2
    return c + (g.D / 2 - .06 - c) * (.84, .60, .74, .5)[k % 4]


def shaft(b, d, z, half, reach, m):
    """The shaft through a drum: its cones that centre it, the collars that hold it, each with its clamping screw."""
    b.pipe("DRUM SHAFT", "steel", [(d, -reach, z), (d, reach, z)], .045, 16)
    b.lathe("SHAFT CONE", m, [(0, 0), (.115, 0), (.115, .012), (.060, .055), (0, .055)], (d, half + .012, z), "y", 20, both=True)
    b.lathe("SHAFT COLLAR", "steel", [(0, .068), (.080, .068), (.080, .110), (0, .110)], (d, half, z), "y", 18, both=True)
    b.pipe("COLLAR SCREW", "steel", [(d, half + .089, z + .07), (d, half + .089, z + .115)], .012, 6, both=True) if b.close else None


def motor(b, d, y, z, m, s=1):
    """A hydraulic motor on the end of a shaft, a driver arm with its pin in the drum's flange."""
    b.lathe("DRUM MOTOR", "black", [(0, 0), (.095, 0), (.095, s * .05), (.070, s * .06), (.070, s * .17), (0, s * .17)], (d, y, z), "y", 20)
    b.box("MOTOR HOSE BLOCK", "steel", (d - .045, d + .045), (min(y + s * .09, y + s * .15), max(y + s * .09, y + s * .15)), (z - .11, z - .065), .004) if b.near else None


# --------------------------------------------------------------------------------------------- held by arms
def arms(b, v, g, m):
    s, D = g.swing, g.D
    y = g.half + .20
    now = turned(v, s)
    held = bool(g.at)
    # ---- the drums in front of it only stand in chocks
    for k, d in enumerate(g.places[:-1]):
        if v.carries == "full":
            block(b, v, g, k, d, m)
    # ---- their frame: inside each arm a bracket for its pivot, outside a beam with the ram's foot in front and a tower for the rocker
    y0, y1, (A, T, Q, foot) = y - .145, y + .245, crank(s, now)
    n = 4 if b.close else 1
    b.sheet("ARM BRACKET", m, rounded([(s.dp - .46, DECK), (s.dp + .24, DECK), (s.dp + .13, s.zp + .08), (s.dp + .02, s.zp + .13), (s.dp - .34, s.zp + .22), (s.dp - .42, s.zp + .10)], .05, n), "side", y0, y0 + .070, .004, both=True)
    o = [(foot[0] - .14, DECK), (s.dp + .22, DECK), (s.dp + .16, DECK + .20), (Q[0] + .10, Q[1] + .05), (Q[0] + .02, Q[1] + .11), (Q[0] - .09, Q[1] + .06), (Q[0] - .30, DECK + .17), (foot[0] + .20, DECK + .15), (foot[0] + .07, foot[1] + .07), (foot[0] - .07, foot[1] + .07)]
    b.box_beam("ARM FRAME", m, rounded(o, .04, n), y1, y1 + .06, both=True)
    if b.near:
        b.box("ARM FRAME CROSS", m, (s.dp - .06, s.dp + .10), (-y0, y0), (DECK, DECK + .08), .008)
        b.box("ARM FRAME FOOT", m, (foot[0] - .16, s.dp + .24), (y1 - .02, y1 + .11), (DECK, DECK + .012), 0, both=True)
        b.bolts([(q, y1 + .088, DECK + .012) for q in np.linspace(foot[0], s.dp + .12, 6)], "z", .014, both=True)
        for q in (foot, Q):
            b.lathe("PIN BOSS", "steel", [(0, 0), (.055, 0), (.055, .018), (.030, .020), (.030, .030), (0, .030)], (q[0], y1 + .058, q[1]), "y", 14, both=True)
    for q in (-1, 1):                                                                                 # the rests
        w = .30 * D * q
        z = s.zc - math.sqrt((D / 2 + .012) ** 2 - w * w)
        b.sheet("DRUM REST", "chassis", [(s.dc + w - q * .10, DECK), (s.dc + w + q * .12, DECK), (s.dc + w + q * .10, z + .052), (s.dc + w - q * .07, z - .045)], "side", g.half - .12, g.half + .04, both=True)
        b.beam("REST RUBBER", "rubber", (s.dc + w - q * .06, g.half - .04, z - .036), (s.dc + w + q * .10, g.half - .04, z + .062), .15, .018, 0, both=True)
    # ---- the arms, drawn on the truck, turned to where they are now
    with b.move("arms_1", (s.dp, 0, s.zp), "y", -s.angle, now):
        u = np.array([s.dc - s.dp, s.zc - s.zp]) / s.far
        n = np.array([-u[1], u[0]]) * (1 if u[0] > 0 else -1)                                          # towards the ground side when it lies forward
        n = n if n[1] < 0 else -n
        at = lambda a, c: tuple(np.array([s.dp, s.zp]) + u * a + n * c)                                # noqa: E731
        F = s.far
        o = [at(-.10, -.09), at(.25, -.13), at(F - .30, -.095), at(F - .06, -.09), at(F - .06, .09), at(F - .28, .105), at(.30, .17), at(-.06, .12)]
        b.box_beam("DRUM ARM", m, rounded(o, .04, 3 if b.close else 1), y - .050, y + .050, .010, .010, both=True)
        # its head: a casting with an open cup; the shaft lies in it when the arms come up under it, the catch goes over
        w = .049
        slot = [at(F + w * math.cos(k), w * math.sin(k)) for k in np.linspace(math.pi, 2 * math.pi, 9 if b.close else 5)]
        head = [at(F + .13, -.055), at(F + .13, .045), at(F + .115, .120), at(F + w, .125), *slot[::-1], at(F - w, .125), at(F - .13, .120), at(F - .20, .085), at(F - .20, -.085), at(F + .05, -.110)]
        b.sheet("SHAFT CUP", "castiron", head, "side", y - .066, y + .066, .004, both=True)
        p, q = at(F - .10, .098), at(F + .10, .098)
        b.beam("SHAFT CATCH", "red_hose", (p[0], y, p[1]), (q[0], y, q[1]), .150, .034, .005, both=True)
        b.pipe("CATCH PIN", "steel", [(p[0], y - .085, p[1]), (p[0], y + .085, p[1])], .011, 8, both=True) if b.near else None
        A0 = crank(s, 0.0)[0]
        o = at(.60, .03)
        k = np.array([A0[0] - s.dp, A0[1] - s.zp]) / LUG
        b.sheet("ARM LUG", m, rounded([at(.02, -.07), tuple(A0 + k * .055 - u * .055), tuple(A0 + k * .055 + u * .055), at(.60, -.02), o, at(-.07, .05)], .035, 3 if b.close else 1), "side", y + .050, y + .072, .002, both=True)
        b.lathe("ARM PIVOT", "steel", [(0, -.165), (.060, -.165), (.060, .074), (0, .074)], (s.dp, y, s.zp), "y", 18, both=True)
        if held:
            with b.move("drum_1", (s.dc, 0, s.zc), "y", way(v), 0.0):
                one_drum(b, v, g, 0, s.dc, s.zc)
                shaft(b, s.dc, s.zc, g.half, y + .10, m)
                b.lathe("BRAKE DISC", "steel", [(0, 0), (.17, 0), (.17, .012), (0, .012)], (s.dc, y + .105, s.zc), "y", 26)
            motor(b, s.dc, -y - .07, s.zc, m, -1)
            b.box("BRAKE CALIPER", "red_hose", (s.dc + .06, s.dc + .16), (y + .070, y + .150), (s.zc + .05, s.zc + .15), .010)
        else:
            b.pipe("DRUM SHAFT", "steel", [(s.dc, -y - .10, s.zc), (s.dc, y + .10, s.zc)], .045, 16)
        if b.close:                                                                                     # the motor's hoses along the arm, in clips
            for w in (-.02, .02):
                b.hose([(s.dc + w, -y - .175, s.zc - .115), (at(F - .26, .03 + w)[0], -y - .090, at(F - .26, .03 + w)[1]), (at(F * .62, .02 + w)[0], -y - .066, at(F * .62, .02 + w)[1]), (at(F * .52, -.05 + w)[0], -y - .060, at(F * .52, -.05 + w)[1]),
                        (at(F * .45, -.135)[0] + w, -y, at(F * .45, -.135)[1]), (at(F * .36, -.04 + w)[0], -y + .066, at(F * .36, -.04 + w)[1]), (at(.42, w)[0], -y + .064, at(.42, w)[1])], .010)
                q = at(.38, w)
                b.lathe("HOSE FITTING", "steel", [(0, 0), (.017, 0), (.017, .03), (0, .03)], (q[0], -y + .050, q[1]), "y", 6)
            for a in (.62, .76):
                p = at(F * a, .02)
                b.box("HOSE CLIP", "galv", (p[0] - .015, p[0] + .015), (-y - .080, -y - .050), (p[1] - .045, p[1] + .045), .002)
    # ---- link, rocker and ram on both sides, as they stand now; the pin that locks the arms on the road
    def strap(name, p, q, c0, c1, w):
        p, q = np.array(p), np.array(q)
        k = (q - p) / np.linalg.norm(q - p)
        t0 = math.atan2(k[1], k[0])
        e = 7 if b.close else 3
        o = [tuple(q + w * np.array([math.cos(t0 + c), math.sin(t0 + c)])) for c in np.linspace(-math.pi / 2, math.pi / 2, e)] + [tuple(p + w * np.array([math.cos(t0 + c), math.sin(t0 + c)])) for c in np.linspace(math.pi / 2, 1.5 * math.pi, e)]
        b.sheet(name, m, o, "side", c0, c1, .003, both=True)
    strap("ARM LINK", A, T, y + .076, y + .100, .052)
    strap("ARM ROCKER", Q, T, y + .214, y + .240, .060)
    long = float(np.hypot(*(T - foot)))
    b.ram((foot[0], y + .157, foot[1]), (T[0], y + .157, T[1]), .055, max(.10, min(.62, (long - 1.05) / long)), "black", both=True)
    for q, a, e in ((A, .046, .104), (T, .072, .246), (Q, .208, .25), (foot, .10, .25)):
        b.pipe("ARM PIN", "steel", [(q[0], y + a, q[1]), (q[0], y + e, q[1])], .026, 10, both=True)
    if now == 0 and b.near:
        q = np.array([s.dp, s.zp]) + np.array([s.dc - s.dp, s.zc - s.zp]) / s.far * .22
        b.pipe("LOCKING PIN", "red_hose", [(q[0], y - .180, q[1]), (q[0], y + .02, q[1])], .016, 8, both=True)
        b.lathe("LOCKING PIN", "red_hose", [(.020, -.005), (.034, -.005), (.034, .005), (.020, .005), (.020, -.005)], (q[0], y - .195, q[1]), "y", 14, both=True)
    if held and v.pose == "work" and v.wound == "cable":
        p = turn("y", now) @ np.array([-(s.dc - s.dp), 0, s.zc - s.zp])
        run_off(b, v, g, s.dp - p[0], s.zp + p[2], 0, None)


def run_off(b, v, g, d, z, k, over):
    """The cable from the drum to the ground behind, off its top or its underside; ``over`` = the roller it passes, (d, z)."""
    r, h = wound(g, k, v) - g.cable * .5, g.cable / 2
    up = v.off == "top"
    look_ = {"black": "sheath_black", "red": "sheath_red", "orange": "sheath_orange", "grey": "grey"}[v.sheath]
    y, ground = -g.wide / 2 + g.wide * .62 - g.cable * .5, -v.frame_z + h + .004
    aim = over or (g.L + 4.2, ground)
    aim = (aim[0], aim[1] + (h if over else 0))
    # where a straight line from ``aim`` touches the wound cable
    dx, dz = aim[0] - d, aim[1] - z
    far = math.hypot(dx, dz)
    a = math.atan2(dz, dx) + (1 if up else -1) * math.acos(min(1, r / far))
    touch = (d + r * math.cos(a), z + r * math.sin(a))
    pts = [(d + r * math.cos(a + q), y, z + r * math.sin(a + q)) for q in ((.5, .25) if up else (-.5, -.25))] + [(touch[0], y, touch[1])]
    # from where it is held on: one easy curve down to the ground, no tighter than such a cable may be bent
    k = max(1.0, g.cable / .055)
    a, e = (np.array([aim[0], y * .5, aim[1]]), np.array([aim[0] + 3.6 * k, 0, ground])) if over else (np.array([(touch[0] * .45 + aim[0] * .55), y * .8, touch[1] * .45 + aim[1] * .55]), np.array([aim[0] + .9 * k, y * .4, ground]))
    u = np.array([aim[0] - touch[0], 0, aim[1] - touch[1]])
    u *= 1.15 * (e[0] - a[0]) / u[0]
    w = np.array([1.25 * (e[0] - a[0]), 0, 0])
    curve = [a * (2 * q ** 3 - 3 * q * q + 1) + u * (q ** 3 - 2 * q * q + q) + e * (3 * q * q - 2 * q ** 3) + w * (q ** 3 - q * q) for q in np.linspace(0, 1, 9)]
    pts += [((touch[0] + a[0]) / 2, (y + a[1]) / 2, (touch[1] + a[2]) / 2), *[(q[0], q[1], max(q[2], ground)) for q in curve], (e[0] + 1.2, e[1], ground)]
    b.pipe("CABLE RUN OFF", look_, pts, h, 12, spline=5 if b.close else 2)
    p, q = np.array(pts[-1]), np.array(pts[-2])
    u = (p - q) / np.linalg.norm(p - q)
    b.lathe("PULLING GRIP", "galv", [(0, -.45), (h * 1.12, -.45), (h * 1.12, .02), (h * .5, .14), (.012, .20), (0, .20)], tuple(p), (-u[0], u[1], u[2]), 14)
    b.pipe("GRIP EYE", "steel", [tuple(p + u * .20 + np.array([.045 * (1 - math.cos(t)), .030 * math.sin(t), 0])) for t in np.linspace(0, 2 * math.pi, 11)], .008, 6)


# --------------------------------------------------------------------------------------------- standing on driven rollers
def rollers(b, v, g, m):
    r, D = .095, g.D
    for k, d in enumerate(g.places):
        w = .29 * D
        z = g.zc - math.sqrt((D / 2 + r) ** 2 - w * w)
        full = d in g.at
        for q in (-1, 1):
            x = d + q * w
            with b.move(f"rollers_{2 * k + (2 if q > 0 else 1)}", (x, 0, z), "y", -way(v), 0.0):
                b.pipe("ROLLER SHAFT", "steel", [(x, -g.half - .20, z), (x, g.half + .20, z)], .030, 12)
                b.lathe("DRUM ROLLER", "rubber", [(0, -.085), (.045, -.085), (.045, -.075), (r * .93, -.075), (r, -.062), (r, .062), (r * .93, .075), (.045, .075), (.045, .085), (0, .085)], (x, g.half - .035, z), "y", 22, both=True)
            for s in (g.half - .16, g.half + .10):
                b.sheet("ROLLER CHEEK", m, rounded([(x - .13, DECK), (x + .13, DECK), (x + .055, z + .065), (x - .055, z + .065)], .03, 4 if b.close else 1), "side", s - .007, s + .007, .002, both=True)
                b.lathe("ROLLER BEARING", "castiron", [(0, -.022), (.052, -.022), (.052, .022), (0, .022)], (x, s, z), "y", 14, both=True) if b.near else None
            for s in (1, -1) if full and b.near else ():                                              # rails beside the flanges, so it cannot wander
                b.lathe("SIDE ROLLER", "steel", [(0, -.05), (.035, -.05), (.035, .05), (0, .05)], (x + q * .16, s * (g.half + .045), z + .12), "z", 12)
                b.beam("SIDE ROLLER POST", m, (x + q * .16, s * (g.half + .045), DECK), (x + q * .16, s * (g.half + .045), z + .07), .05, .05, .004)
        b.box("ROLLER FRAME BEAM", m, (d - w - .20, d + w + .20), (g.half - .17, g.half + .11), (DECK, DECK + .030), .004, both=True)
        x = d + w
        b.lathe("DRIVE MOTOR", "black", [(0, 0), (.080, 0), (.080, .05), (.062, .06), (.062, .20), (0, .20)], (x, g.half + .115, z), "y", 18)
        for c in (-.03, .03):
            b.hose([(x + c, g.half + .30, z - .05), (x + c, g.half + .31, DECK + .05), (x - .2, min(Y - .12, g.half + .40) + c, DECK + .02), (d - g.D * .5, min(Y - .12, g.half + .40) + c, DECK + .015), (.62, 1.02 + c, DECK + .04)], .010)
        b.sheet("BRAKE COVER", "red_hose", circle(x, z, .085, 20 if b.close else 8), "side", -g.half - .24, -g.half - .12, .006)
        if full:
            with b.move(f"drum_{k + 1}", (d, 0, g.zc), "y", way(v), 0.0):
                one_drum(b, v, g, k, d, g.zc)
            if v.pose == "road":
                lash(b, g, d)
    if g.at and v.pose != "road" and v.wound == "cable":
        run_off(b, v, g, g.at[-1], g.zc, len(g.places) - 1, TAIL(g))


def TAIL(g):
    return (g.L - .16, DECK + .50 + .055)


def tail(b, v, g, m):
    """The roller window at the tail: the cable runs over a roller between two upright ones."""
    d, z, y = g.L - .16, DECK + .50, .74
    b.beam("ROLLER POST", m, (d, y, DECK), (d, y, z + .46), .09, .09, .008, both=True)
    b.box("ROLLER POST FOOT", m, (d - .10, d + .10), (y - .10, y + .10), (DECK, DECK + .014), .003, both=True)
    b.beam("ROLLER BAR", m, (d, -y, z + .46), (d, y, z + .46), .07, .07, .008)
    with b.move("tail_roller", (d, 0, z), "y", -360.0, 0.0):
        b.lathe("TAIL ROLLER", "galv", [(0, -.66), (.030, -.66), (.030, -.63), (.055, -.63), (.055, .63), (.030, .63), (.030, .66), (0, .66)], (d, 0, z), "y", 20)
    for s in (1, -1) if b.near else ():
        b.box("ROLLER BEARING", "castiron", (d - .05, d + .05), (s * .70 - .035, s * .70 + .035), (z - .05, z + .05), .008)
        with b.move(f"guide_roller_{1 if s > 0 else 2}", (0, 0, 0), "slide", (0, s * .22, 0), 0.0):
            b.lathe("UPRIGHT ROLLER", "galv", [(0, .075), (.045, .075), (.045, .39), (0, .39)], (d + .085, s * .34, z), "z", 18)
            for q in (.055, .40):
                b.box("ROLLER SLIDE", m, (d + .03, d + .13), (s * .34 - .06, s * .34 + .06), (z + q - .010, z + q + .010), .003)
    b.beam("ROLLER BAR", m, (d + .055, -y, z + .435), (d + .055, y, z + .435), .03, .05, .003) if b.near else None


# --------------------------------------------------------------------------------------------- the shaft in two stands
def stands(b, v, g, m):
    y = g.half + .20
    for k, d in enumerate(g.places):
        zc, full = g.zc + .06, d in g.at
        for s in (1, -1):
            o = rounded([(d - .52, DECK), (d + .52, DECK), (d + .11, zc - .02), (d + .11, zc + .045), (d + .055, zc + .045), (d + .055, zc - .005), (d + .03, zc - .045), (d - .03, zc - .045), (d - .055, zc - .005), (d - .055, zc + .045), (d - .11, zc + .045), (d - .11, zc - .02)], .012, 2 if b.close else 1)
            hole = rounded([(d - .33, DECK + .16), (d + .33, DECK + .16), (d + .095, zc - .30), (d - .095, zc - .30)], .05, 4 if b.close else 1)
            b.sheet("STAND", m, o, "side", s * y - .035, s * y + .035, .004, holes=[hole])
            b.box("STAND FOOT", m, (d - .56, d + .56), (s * y - .09, s * y + .09), (DECK, DECK + .016), .003)
            b.beam("STAND BRACE", m, (d, s * (y + .035), DECK + .75), (d, s * (y + .035) + s * min(.26, Y - .10 - y), DECK + .02), .07, .05, .006)
            b.bolts([(d + p, s * y + q, DECK + .016) for p in (-.5, -.17, .17, .5) for q in (-.065, .065)], "z", .013)
            b.box("SHAFT CATCH", "red_hose", (d - .10, d + .10), (s * y - .030, s * y + .030), (zc + .050, zc + .075), .006) if full else None
        if full:
            with b.move(f"drum_{k + 1}", (d, 0, zc), "y", way(v), 0.0):
                one_drum(b, v, g, k, d, zc)
                shaft(b, d, zc, g.half, y + .13, m)
                b.lathe("BRAKE DISC", "steel", [(0, 0), (.19, 0), (.19, .014), (0, .014)], (d, y + .115, zc), "y", 28)
            motor(b, d, -y - .10, zc, m, -1)
            b.box("BRAKE CALIPER", "red_hose", (d + .10, d + .21), (y + .075, y + .165), (zc - .15, zc - .04), .010)
            b.beam("CALIPER ARM", m, (d + .15, y + .045, zc - .10), (d + .15, y + .10, zc - .10), .05, .05, .004)
            b.hose([(d, -y - .20, zc - .10), (d + .05, -y - .24, zc - .35), (d - .20, -y - .12, DECK + .40), (d - .56, -y - .10, DECK + .04)], .010)
    if g.at and v.pose != "road" and v.wound == "cable":
        run_off(b, v, g, g.at[-1], g.zc + .06, len(g.places) - 1, TAIL(g))


# --------------------------------------------------------------------------------------------- only carried
def chocks(b, v, g, m):
    for k, d in enumerate(g.places):
        if d in g.at:
            block(b, v, g, k, d, m)
        else:
            for s in (1, -1):
                b.box("CHOCK BEAM", "wood", (d - .75, d + .75), (s * (g.half - .035) - .08, s * (g.half - .035) + .08), (DECK, DECK + .08), .006)


def block(b, v, g, k, d, m):
    """A drum on two beams, wedged on both sides, held by chains through its core."""
    one = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    for s in (1, -1):
        b.box("CHOCK BEAM", "wood", (d - .75, d + .75), (s * (g.half - .035) - .08, s * (g.half - .035) + .08), (DECK, DECK + .08), .006)
    for q, s in one:
        x = d + q * .205 * g.D
        h = g.zc - math.sqrt((g.D / 2) ** 2 - (x - d) ** 2) - DECK - .08
        x1 = d + q * (abs(x - d) + .26)
        h1 = g.zc - math.sqrt((g.D / 2) ** 2 - min(abs(x1 - d), g.D * .49) ** 2) - DECK - .08
        b.sheet("WEDGE", m, [(x, DECK + .08), (x1, DECK + .08), (x1, DECK + .08 + min(h1, .26)), (x, DECK + .08 + h)], "side", s * (g.half - .035) - .07, s * (g.half - .035) + .07, .004)
    with b.move(f"drum_{k + 1 if v.holds != 'arms' else k + 2}", (d, 0, g.zc), "y", 360.0, 0.0):
        one_drum(b, v, g, k + (1 if v.holds == "arms" else 0), d, g.zc)
    lash(b, g, d)


def lash(b, g, d):
    """Four chains from a bar through the core down to the deck's edge, a tensioner in each."""
    if not b.near:
        return
    y = g.half + .10
    b.pipe("LASHING BAR", "steel", [(d, -y - .04, g.zc), (d, y + .04, g.zc)], .032, 10)
    for q in (-1, 1):
        for s in (1, -1):
            p, e = np.array([d + q * .02, s * (y - .02), g.zc - .02]), np.array([d + q * min(1.0, g.D * .46), s * (Y - .10), DECK + .02])
            b.chain("LASHING CHAIN", "galv", p, e, .085, .0075)
            c, u = p + (e - p) * .62, (e - p) / np.linalg.norm(e - p)
            b.pipe("CHAIN TENSIONER", "yellow_hose", [c - u * .12, c + u * .12], .020, 8)
            b.beam("TENSIONER LEVER", "yellow_hose", c, c + np.array([0, s * .03, 0]) + np.array([-u[2] * q * q, 0, u[0]]) * .16, .020, .010, .002) if b.close else None


# --------------------------------------------------------------------------------------------- what it says of itself
def check(v, lay):
    """An arm has no roller at its tail; a drum needs the room for itself."""
    if v.holds == "arms" and v.off == "bottom":
        return (("Cable from the drum's underside needs the roller at the tail: take driven rollers or stands", ("body_holds", "body_off")),)
    D, L = v.drum or 2.2, v.length
    need = FRONT + .42 + D - .06 if v.holds in ("rollers", "stands") else D + 1.0
    if L < need:
        return ((f"Drums of {D:.2f} m need a body of {need:.2f} m", ("body_drum", "body_length")),)
    return ()


def floors(v):
    L = v.length
    return [floor(DECK, FRONT, L - .30, 2.36, [(d, s * .43, 6.0) for d in (.30 * L, .75 * L) for s in (1, -1)], 5.0)]


def high(v):
    """As on the road."""
    wall, D = DECK + 1.36 + .15, v.drum or 2.2
    if v.carries == "empty":
        return max(wall, DECK + .08 + D / 2 + .135) if v.holds in ("arms", "stands") else wall
    return max(wall, DECK + .08 + D + (.06 if v.holds == "stands" else 0) + (.03 if v.wound == "closed" else 0))


FLOORS = {"cable_drums": floors}
O = Option
READY = (
    Ready("orange", "Orange, grey arms", {"scheme": "one", "c1": "RAL 2009", "c2": "RAL 9016", "frame": "RAL 7021"}, {"machine": "grey"}),
    Ready("blue_yellow", "Blue, yellow arms", {"scheme": "one", "c1": "RAL 5010", "c2": "RAL 9016", "frame": "RAL 7021"}, {"machine": "yellow"}),
    Ready("white_orange", "White cab, orange machine", {"scheme": "one", "c1": "RAL 9016", "c2": "RAL 2009", "frame": "RAL 9005"}, {"machine": "orange"}),
    Ready("green", "Green and grey", {"scheme": "cab", "c1": "RAL 6005", "c2": "RAL 7035", "frame": "RAL 9005"}, {"machine": "grey"}),
    Ready("red", "Red, black frame", {"scheme": "one", "c1": "RAL 3020", "c2": "RAL 9016", "frame": "RAL 9005"}, {"machine": "grey"}),
)
MODULE = Body("cable_drums", "Cable-drum carrier", make, weight=0, version=2, length=(3.2, 8.0, .05, 6.0), high=high, width=lambda v: 2.50, usual=BARE, gives=("open", "drums"), least=lambda v: 4.0,
              fields=(Number("drum", "Drums, flange", 2.0, 2.8, .2), Field("carries", "Load", (O("full", "As many drums as fit", 6), O("one", "One drum", 3), O("empty", "Empty", 2))),
                      Field("holds", "Drums held by", (O("arms", "Two arms that fetch them", 5), O("rollers", "Driven rollers", 3), O("stands", "Shaft in two stands, with brake", 4), O("chocks", "Wedges and chains, only carried", 3))),
                      Field("flange", "Drums made of", (O("wood", "Wood", 7), O("steel", "Steel", 3))),
                      Field("wound", "Cable on them", (O("cable", "Wound", 8), O("bare", "Bare drums", 1), O("closed", "Wound, boards nailed round", 3))),
                      Field("cable", "Cable", (O("thick", "Power cable, 55 mm", 5), O("thin", "32 mm", 4), O("heavy", "High voltage, 95 mm", 3))),
                      Field("sheath", "Its colour", (O("black", "Black", 7), O("red", "Red", 2), O("orange", "Orange", 2), O("grey", "Grey", 1))),
                      Field("off", "Runs off the drum", (O("top", "Over its top", 6), O("bottom", "From its underside", 3))),
                      Field("machine", "Colour of what holds them", (O("grey", "Light grey", 5), O("body", "As the truck", 4), O("yellow", "Yellow", 3), O("orange", "Orange", 2), O("blue", "Blue", 2))),
                      Field("used", "Mud and weather", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2))),
                      Field("pose", "Now", (O("road", "On the road", 9), O("work", "Paying out", 0), O("lift", "Arms down, taking a drum", 0)))),
              standing=lambda v: v.pose != "road", mass=lambda v: 1.1 + .28 * v.bed, asks=("bed", "frame_z"), check=check, painted={"works": "What holds the drums"}, ready=READY)
