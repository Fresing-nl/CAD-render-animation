"""Tow truck with wheel lift (task 0894f): low lockers over the wheels, a light bridge, a boom with two ropes, and the wheel lift at the rear – an arm that folds up for the
road and lies down flat behind, slides out, and takes a car by its front wheels. ``shape`` = where everything lies, ``stance`` = how it stands.
"""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._booms import SUB, Rig, box_line, hull, math, np, rounded, turn
from .recovery import tools

Y = 1.215
OVER = .42                                                  # what reaches behind the truck's frame: the lift stands there
STANCES = {  # boom up, boom out, rope, lift folded (90 = upright), lift out, arms round the wheels
    "road": (0, 0, .10, 90, 0, 0),
    "lift": (0, 0, .10, -3, .55, 1),
    "tow": (0, 0, .10, 0, .50, 1),
    "work": (17, 1.0, 1.7, 90, 0, 0),
}


def stance(v):
    k = ("lift", "out", "rope", "fold", "reach", "arms")
    return SimpleNamespace(**dict(zip(k, getattr(v, "stand", None) or STANCES.get(v.pose, STANCES["road"]))))


def shape(v):
    L = v.length
    g = SimpleNamespace(L=L, front=.62, box=.74)
    g.pin = (1.02, .62)                                                   # the boom's hinge
    g.rest = 13.0                                                         # it lies a little up to the rear
    g.boom = L - .34 - g.pin[0]                                           # hinge to head
    g.foot = (L - .12, -v.frame_z + .55)                                  # the lift's pin
    g.stroke = min(1.3, g.boom - .9)
    return g


def body(b, v, g):
    """Lockers over the wheels with a slanting rear, round edges and a deck of chequer plate; the light bridge in front."""
    L, y, top = g.L, Y, g.box
    open_ = v.doors == "open"
    shut = "roller" if v.shutters == "roller" else "flap"
    c = L - .92
    n = max(1, round(c / 1.2))
    for s in (1, -1):
        b.lockers("LOCKER", "body", .02, c, SUB, top, y, .50, n, s, open_, "locker", inside=tools, shut=shut)
        o = rounded([(c + .01, SUB), (L - .24, SUB), (L - .24, .36), (L - .42, .58), (c + .01, top + .002)], .03, 3)
        b.sheet("REAR CORNER", "body", o, "side", *sorted((s * (y - .50), s * y)), .012 if b.near else 0)
        b.sheet("LOCKER ROOF", "alu", [(.0, y - .515), (c + .02, y - .515), (c + .02, y + .010), (.0, y + .010)] if s > 0 else [(.0, -y - .010), (c + .02, -y - .010), (c + .02, -y + .515), (.0, -y + .515)], "top", top, top + .012)
        b.chequer((.10, c - .02), tuple(sorted((s * (y - .48), s * (y - .03)))), top + .012, pitch=.065)
        for z, d in ((.22, L - .235),) if b.near else ():
            b.box("STEP TREAD", "alu", (d - .02, d + .13), tuple(sorted((s * (y - .46), s * (y - .06)))), (z - .02, z), .004)
        with b.set_at((c + .27, s * (y + .0), .28), None):                 # levers in the corner behind a frame
            if b.near:
                b.box("LEVER FRAME", "black", (-.19, .19), (-.004, .004), (-.10, .16), .012)
                for k in range(5):
                    b.pipe("LEVER", "steel", [(-.13 + .065 * k, 0, -.02), (-.13 + .065 * k, s * .028, .10)], .006, 8)
                    b.lathe("LEVER KNOB", "red_hose" if k == 0 else "black", [(0, .02), (.011, .016), (.013, .004), (.008, -.012), (0, -.012)], (-.13 + .065 * k, s * .028, .105), "z", 12)
        if not open_ and shut == "flap":
            b.stickers(.16, s * (y + .0095), SUB + .12, "y", s, "wbp")
            for q in (range(6) if b.close else ()):
                b.box("LOCKER VENT", "black", (c - .40, c - .16), tuple(sorted((s * (y + .004), s * (y + .0105)))), (SUB + .09 + .026 * q, SUB + .10 + .026 * q), 0)
        b.box("LOCKER SILL", "stainless", (.02, c), tuple(sorted((s * (y - .02), s * (y + .012)))), (SUB - .012, SUB + .022), .003)
        b.pipe("GRAB HANDLE", "stainless", [(c - .06, s * (y - .06), top + .012), (c - .06, s * (y - .06), top + .30), (c - .34, s * (y - .06), top + .30), (c - .34, s * (y - .06), top + .012)], .014, 9, bend=.05)
    b.sheet("DECK", "alu", [(.0, -.72), (L - .30, -.72), (L - .30, .72), (.0, .72)], "top", SUB + .02, SUB + .028)
    b.chequer((.04, L - .33), (-.69, .69), SUB + .028, pitch=.075)
    b.side_markers(y + .011, SUB - .012, .35, L - .5)
    b.tape(.05, c, y + .0095, top - .030, .022)
    # the bridge: two posts, a frame with a grid, lamps on it
    H = 1.62
    d = .10
    for s in (1, -1):
        b.pipe("BRIDGE", "second", [(d, s * (y - .10), top), (d, s * (y - .10), H - .12), (d, s * (y - .30), H)], .034, 10, bend=.10)
        b.sheet("BRIDGE FOOT", "second", rounded([(d - .06, top + .012), (d + .30, top + .012), (d + .02, top + .42), (d - .03, top + .42)], .02, 2), "side", *sorted((s * (y - .106), s * (y - .094))))
    b.beam("BRIDGE BAR", "second", (d, -y + .30, H), (d, y - .30, H), .07, .07, .012)
    b.pipe("BRIDGE BAR", "second", [(d, -y + .10, top + .30), (d, y - .10, top + .30)], .024, 8)
    if b.near:
        for q in np.linspace(-y + .16, y - .16, 21 if b.close else 9):
            b.pipe("BRIDGE GRID", "galv", [(d, q, top + .31), (d, q, H - .02 if abs(q) < y - .30 else H - .14)], .0045, 5)
        for z in np.linspace(top + .30, H, 6)[1:-1] if b.close else ():
            b.pipe("BRIDGE GRID", "galv", [(d + .006, -y + .12, z), (d + .006, y - .12, z)], .0045, 5)
    if v.lights == "yes":
        b.box("LIGHT BAR", "black", (d - .06, d + .06), (-.62, .62), (H + .036, H + .056), .008)
        b.beacon(d, .48, H + .056, "body_beacon", both=True)
        b.work_lamp(d + .05, .22, H + .10, "deck_work", (1, 0, -.35), both=True, size=.09)


def dollies(b, v, g):
    """Two small trailers of four bars and four wheels, for a car whose other wheels do not turn: one on each side on the lockers."""
    if v.dollies != "yes":
        return
    top = g.box + .012
    d0 = .42
    for s in (1, -1):
        y = s * (Y - .24)
        for q in (-.11, .11):
            b.beam("DOLLY FRAME", "yellow_hose", (d0 + .02, y + q, top + .13), (d0 + .98, y + q, top + .13), .045, .045, .006)
        for d in (d0 + .16, d0 + .84):
            b.pipe("DOLLY AXLE", "steel", [(d, y - .16, top + .13), (d, y + .16, top + .13)], .016, 10)
            for q in (-.165, .165):
                b.lathe("DOLLY WHEEL", "rubber", [(.055, -.040), (.105, -.040), (.125, -.026), (.125, .026), (.105, .040), (.055, .040)], (d, y + q, top + .13), "y", 24)
                b.lathe("DOLLY RIM", "galv", [(0, -.03), (.055, -.03), (.058, 0), (.055, .03), (0, .03)], (d, y + q, top + .13), "y", 16)
        for d in (d0 + .16, d0 + .84):                                    # cradles its wheels stand in, a pin that keeps it there
            for q in (-.165, .165):
                b.sheet("DOLLY CRADLE", "galv", [(d - .115, top), (d + .115, top), (d + .115, top + .075), (d + .095, top + .075), (d + .060, top + .012), (d - .060, top + .012), (d - .095, top + .075), (d - .115, top + .075)], "side", y + q - .05, y + q + .05)
        for d in (d0 + .34, d0 + .66) if b.near else ():
            b.beam("DOLLY BRACKET", "black", (d, y, top), (d, y, top + .105), .05, .10, .004)
        b.ratchet((d0 + .50, y - .13 * s, top + .165)) if b.close else None
        b.strap([(d0 + .50, y - s * .20, top), (d0 + .50, y - .13 * s, top + .155), (d0 + .50, y + .13 * s, top + .155), (d0 + .50, y + s * .20, top)], .035, "webbing")


def boom(b, v, g, e):
    """The boom: a box between two cheeks on the deck, one section sliding out of it, two sheaves, a winch for each under it."""
    pd, pz = g.pin
    dk = SUB + .028
    w = .17
    for s in (1, -1):
        b.box_beam("BOOM STAND", "second", [(pd - .34, dk), (pd + .44, dk), (pd + .20, pz - .10), *[(pd + .115 * math.cos(t), pz + .115 * math.sin(t)) for t in np.radians(np.linspace(-10, 190, 9))], (pd - .20, pz - .14)], *sorted((s * (w + .012), s * (w + .062))), web=.008, flange=.010)
        b.lathe("BOOM PIN", "steel", [(0, 0), (.050, 0), (.050, .030), (.04, .036), (0, .036)], (pd, s * (w + .062), pz), (0, s, 0), 18)
        b.winch(pd + .98, s * .215, dk, .20, .060, .27, .010, "second", s, 2)
    b.box("STAND PLATE", "second", (pd - .40, pd + .52), (-.36, .36), (dk, dk + .014), .004)
    a = math.radians(g.rest + e.lift)
    at = lambda x, z: (pd + x * math.cos(a) - z * math.sin(a), pz + x * math.sin(a) + z * math.cos(a))                    # noqa: E731
    r = math.radians(g.rest)
    f = (pd + .42, dk + .085)
    q0 = (pd + .98 * math.cos(r) + .12 * math.sin(r), pz + .98 * math.sin(r) - .12 * math.cos(r))
    q = at(.98, -.12)
    b.cylinder((f[0], 0, f[1]), (q[0], 0, q[1]), .050, .62, stroke=math.hypot(q0[0] - f[0], q0[1] - f[1]), stages=2 if e.lift else 1, mat="second")
    b.lugs("RAM FOOT", "second", f, [(f[0] - .10, dk + .012), (f[0] + .10, dk + .012)], .052, .11, .014)
    for s in (1, -1):                                                     # the ropes: from the drums up over a roller at the boom's side, inside it to the head
        k = at(1.55, -.045)
        b.rope([(pd + .98 + .03, s * .215, dk + .21), (k[0] - .030, s * .215, k[1] - .030)], .006)
        b.hose([(pd + .98 + .22, s * (.215 + .10), dk + .02), (pd + .70, s * .33, dk + .025), (pd + .30, s * .30, dk + .03), (pd - .45, s * .10, dk + .03)], .011) if b.near else None
    b.box("BOOM VALVE", "alu", (pd - .60, pd - .46), (-.20, .20), (dk, dk + .13), .006)
    if b.close:
        b.bundle([(pd - .47, 0, dk + .06), (pd - .30, 0, dk + .05), (pd + .10, 0, dk + .05), (f[0] - .06, 0, f[1] + .10)], 3, .010)
    with b.move("boom", (pd, 0, pz), "y", 45.0, e.lift):
        with b.set_at((pd, 0, pz), turn("y", g.rest)):
            B = g.boom
            h = .115
            for s in (1, -1):
                b.sheet("BOOM DOUBLER", "second", hull([(0, 0)], .085, [(.60, h), (.60, -h)]), "side", *sorted((s * (w - .001), s * (w + .010))), .002)
            for s in (1, -1):
                b.sheave((1.55, s * .215, -.045), .055, .030)
                b.box("ROPE GUIDE", "second", (1.47, 1.63), tuple(sorted((s * w, s * .195))), (-.11, .02), .004)
                b.pipe("GUIDE PIN", "steel", [(1.55, s * .19, -.045), (1.55, s * .245, -.045)], .016, 10)
                b.stickers(.80, s * (w + .001), .05, "y", s, "wpl")
            b.lugs("RAM LUG", "second", (.98, -.12), [(.80, -h + .004), (1.16, -h + .004)], .046, .11, .012)
            o = [(box_line(2 * w, 2 * h, .018), -.06, B - .10), (box_line(2 * w - .05, 2 * h - .05, .012), .30, B)]
            b.telescope("boom", o, 0.0, 0.0, g.stroke, e.out, 1, ("second", "inner"), "BOOM", tip=lambda: sheaves(b, g, e, B, w - .025))


def sheaves(b, g, e, d, w):
    r = .105
    c = (d + .10, .035)
    for y in (-w - .006, -.006, w - .006):
        b.sheet("SHEAVE PLATE", "second", hull([c], r + .022, [(d - .16, .09), (d - .16, -.09)]), "side", y, y + .012, .002)
    b.pipe("SHEAVE PIN", "steel", [(c[0], -w - .03, c[1]), (c[0], w + .03, c[1])], .024, 14)
    for s, name in ((1, "hook_line"), (-1, "hook_line_2")):
        y = s * w / 2
        b.sheave((c[0], y, c[1]), r, .05)
        q = c[0] + r - .010
        n = e.rope + (.28 if s < 0 and e.rope > .5 else 0)
        with b.move(name, (q, y, c[1]), "y", 60.0, 0.0):
            with b.set_at((q, y, c[1]), turn("y", -(g.rest + e.lift))):
                b.rope([(0, 0, .01), (0, 0, -n)], .007)
                b.lathe("ROPE SOCKET", "steel", [(0, 0), (.013, 0), (.022, -.05), (.022, -.07), (0, -.07)], (0, 0, -n + .01), "z", 12)
                b.hook((0, 0, -n - .05), .62)


def wheel_lift(b, v, g, e):
    """The arm on its pin behind the truck: carrier, arm with its slide, the cross bar, the L-arms that close round the tyres."""
    d, z = g.foot
    w = .115
    for s in (1, -1):
        b.sheet("LIFT CARRIER", "works", hull([(d, z)], .080, [(d - .52, -.02), (d - .52, -.22), (d - .22, .26), (d - .06, .26)]), "side", *sorted((s * (w + .012), s * (w + .032))), .003)
    b.box("CARRIER WEB", "works", (d - .54, d - .525), (-.44, .44), (-.24, SUB), .004)
    b.beam("CARRIER WEB", "works", (d - .16, 0, .25), (d - .16, 0, z + .16), 2 * w + .03, .02, 0)
    b.pipe("LIFT PIN", "steel", [(d, -w - .06, z), (d, w + .06, z)], .036, 16)
    t = math.radians(e.fold)
    at = lambda x, h: (d + x * math.cos(t) - h * math.sin(t), z + x * math.sin(t) + h * math.cos(t))                      # noqa: E731
    q = at(.30, .105)
    f = (d - .30, .20)
    b.cylinder((f[0], 0, f[1]), (q[0], 0, q[1]), .040, .60, stroke=.44, stages=2 if e.fold < 45 else 1, mat="works", ports=False)
    b.pipe("RAM PIN", "steel", [(f[0], -w - .055, f[1]), (f[0], w + .055, f[1])], .024, 14)       # through both plates of the carrier
    for s in (1, -1) if b.near else ():
        b.lathe("PIN COLLAR", "works", [(.024, 0), (.050, 0), (.050, .016), (.024, .016)], (f[0], s * (w + .032), f[1]), (0, s, 0), 18)
        b.lathe("PIN SPACER", "steel", [(.026, 0), (.036, 0), (.036, w - .045), (.026, w - .045)], (f[0], s * .045, f[1]), (0, s, 0), 14)
    if b.close:                                                           # its hoses come out of the truck between the plates
        u = np.array([q[0] - f[0], q[1] - f[1]]) / math.hypot(q[0] - f[0], q[1] - f[1])
        for k in (-1, 1):
            c = (f[0] + u[0] * (.13 if k < 0 else .30), f[1] + u[1] * (.13 if k < 0 else .30))
            b.hose([(c[0], k * .015, c[1]), (c[0] - .03, k * .060, c[1] - .02), (f[0] - .06, k * .085, f[1] - .02), (f[0] - .20, k * .085, .0), (f[0] - .30, k * .085, -.05)], .010)
    A = .78
    with b.move("wheel_lift", (d, 0, z), "y", 90.0, e.fold):
        for s in (1, -1):
            b.lathe("LIFT EYE", "works", [(.036, 0), (.075, 0), (.075, .030), (.036, .030)], (d, s * w, z), (0, -s, 0), 18)
        b.beam("LIFT ARM", "works", (d - .02, 0, z), (d + A, 0, z), 2 * w, .15, .010, wall=.012)
        b.lugs("LIFT LUG", "works", (d + .30, z + .105), [(d + .20, z + .070), (d + .42, z + .070)], .038, .085, .012)
        b.collar("works", [(w, .075), (-w, .075), (-w, -.075), (w, -.075)], d + A, z, wide=.06, thick=.012, pads=False, name="LIFT COLLAR") if b.near else None
        with b.move("lift_inner", (0, 0, 0), "slide", (-1.1, 0, 0), e.reach):
            b.beam("LIFT INNER", "steel_grey", (d + .06, 0, z), (d + A + .14, 0, z), 2 * w - .035, .115, .008)
            c = d + A + .20
            b.lathe("LIFT SWIVEL", "steel", [(0, -.090), (.060, -.090), (.060, .090), (0, .090)], (c, 0, z), "z", 20)
            with b.move("lift_bar", (c, 0, z), "z", 60.0, 0.0):
                b.beam("LIFT BAR", "works", (c, -.88, z), (c, .88, z), .105, .095, .010)
                b.box("BAR WEAR PLATE", "worn_steel", (c - .040, c + .040), (-.58, .58), (z + .047, z + .051), .002)
                b.box("BAR WEAR PLATE", "worn_steel", (c - .045, c + .045), (-.60, .60), (z - .052, z - .047), .002)
                for s in (1, -1) if b.near else ():
                    b.box("BAR SLEEVE", "works", (c - .064, c + .064), tuple(sorted((s * .16, s * .30))), (z - .058, z + .058), .006)
                    b.box("BAR SLEEVE", "works", (c - .062, c + .062), tuple(sorted((s * .53, s * .60))), (z - .056, z + .056), .006)
                    for q in np.arange(.34, .52, .055) if b.close else ():
                        for f1 in (-.0535, .0535):
                            b.lathe("BAR HOLE", "black", [(0, 0), (.014, 0), (.014, .0015), (0, .0015)], (c + f1, s * float(q), z), (-1 if f1 > 0 else 1, 0, 0), 12)
                    b.pipe("LOCK PIN", "steel", [(c - .10, s * .23, z), (c + .085, s * .23, z)], .012, 10)
                    b.pipe("PIN RING", "steel", [(c - .10, s * .23, z), (c - .13, s * .21, z - .02), (c - .13, s * .25, z - .05), (c - .10, s * .23, z)], .004, 6)
                    b.ratchet((c - .075, s * .66, z + .02), (0, 1.0, 0)) if b.close else None
                    b.pipe("CHAIN SLOT", "works", [(c - .06, s * .42, z - .02), (c - .12, s * .42, z - .02), (c - .12, s * .42, z + .06)], .012, 8)
                for s in (1, -1):
                    y = s * .74
                    b.box("ARM HOLDER", "works", (c - .070, c + .070), (y - .13, y + .13), (z - .062, z + .062), .010)
                    b.pipe("LOCK KNOB", "red_hose", [(c, y, z + .06), (c, y, z + .11)], .014, 10)
                    # the fixed bar before the tyre, the L that swings in behind it
                    for q0 in (-.17, .17):
                        b.pipe("TYRE BAR", "works", [(c + .06, y + q0, z - .01), (c + .13, y + q0, z - .01)], .020, 8)
                    b.beam("TYRE BAR", "works", (c + .13, y - .22, z - .01), (c + .13, y + .22, z - .01), .05, .075, .008)
                    k = s * (.88 + .12)
                    with b.move("claw." + ("L" if s > 0 else "R"), (c, s * .88, z), "z", s * 88.0, s * 88.0 * (1 - e.arms)):
                        b.pipe("CLAW", "works", [(c, s * .86, z - .01), (c, k, z - .01), (c + .72, k, z - .01), (c + .72, s * .60, z - .01)], .030, 12, bend=.06)
                        b.lathe("CLAW HINGE", "steel", [(0, -.055), (.040, -.055), (.040, .055), (0, .055)], (c, s * .88, z), "z", 16)


def make(v):
    b, g, e = Rig(v), shape(v), stance(v)
    b.keep = ("BOOM", "BOOM INNER", "BOOM STAND", "LIFT ARM", "LIFT INNER", "LIFT BAR", "LIFT CARRIER", "CLAW", "TYRE BAR", "BRIDGE", "BRIDGE BAR", "LOCKER DOOR", "LOCKER ROOF", "REAR CORNER", "DECK", "SHEAVE", "SHEAVE PLATE", "HOOK", "ROPE", "WINCH CHEEK", "RAM BARREL", "RAM ROD", "DOLLY FRAME",
              "DOLLY WHEEL", "CAR PAINT", "CAR GLASS", "CAR PANEL", "CAR TYRE", "CAR RIM", "GRAB HANDLE") if v.near else ()
    b.subframe(0, g.L - .56)
    body(b, v, g)
    dollies(b, v, g)
    boom(b, v, g, e)
    wheel_lift(b, v, g, e)
    d = g.L - .30
    b.box("REAR BEAM", "works", (d - .06, d + .06), (-1.05, 1.05), (-.09, .06), .008)
    if v.stripes == "yes":
        for s in (1, -1):
            b.stripes("front", tuple(sorted((s * .34, s * 1.03))), (-.075, .045), d + .061, step=.10, lean=s, out=1)
    b.road_lamps(d + .075, -.19, .86, -.42, -.21, d + .055)
    b.box("LAMP BRACKET", "black", (d - .02, d + .015), (.72, 1.0), (-.20, -.08), .004, both=True)
    b.tape_rear(L_(g) + .001, .76, 1.18, .30)
    if v.pose == "tow":
        x = g.foot[0] + .78 + .20 + 1.1 * e.reach + .425
        r, _w = b.towed(v.car, x, g.foot[1] - .13 + v.frame_z, -v.frame_z, "car_" + v.car_paint)
    if v.level == "light":
        names = ("BOOM", "BOOM INNER", "BOOM STAND", "LIFT ARM", "LIFT INNER", "LIFT BAR", "CLAW", "BRIDGE", "BRIDGE BAR", "LOCKER ROOF", "REAR CORNER", "DECK", "SHEAVE PLATE", "WINCH CHEEK", "DOLLY FRAME", "CAR", "ROPE", "RAM BARREL")
        b.out = [p for p in b.out if p.lamp or p.name in names or p.name.startswith("LOCKER")]
    b.boxes = [((g.L - .92, 2 * Y, g.box - SUB), (-(g.L - .92) / 2, 0, (g.box + SUB) / 2)), ((.10, 2.1, .85), (-.10, 0, 1.18)), ((g.boom, .34, .3), (-(g.pin[0] + g.boom / 2), 0, .95)), ((.25, 1.76, 1.1), (-(g.L - .05), 0, .1))]
    b.logo = [(s, -(g.L - .92) / 2, (SUB + g.box) / 2, .6 * (g.L - 1), .3, Y - .002) for s in (1, -1)]
    m = b.done(1)
    zone = {"second": 5, "inner": 5, "works": 6}
    for p in m.parts:
        if p.mat in zone:
            p.zone = zone[p.mat]
            p.mat = "body"
        elif p.mat == "steel_grey":
            p.mat = "panel_grey"
        elif p.mat == "body":
            p.zone = 4
    return m


def L_(g):
    return g.L - .24


def high(v):
    return 1.62 + (.225 if v.lights == "yes" else .095)


def check(v, lay):
    if lay is not None and lay.over < OVER - .02:
        return ((f"A tow truck's body of {v.length:.2f} m does not reach past this truck's frame, where its lift stands", ("body_length", "axles", "wheelbase", "overhang")),)
    return ()


def _ready(key, label, cab, body, boom, lift="RAL 9005", frame="RAL 7021", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": body, "vessel": body, "second": boom, "works": lift, "frame": frame}, more)


READY = (
    _ready("yellow", "Yellow, black boom", "RAL 1021", "RAL 1021", "RAL 9005"),
    _ready("white_blue", "White, blue boom", "RAL 9016", "RAL 9016", "RAL 5002"),
    _ready("red_white", "Red, white boom", "RAL 3020", "RAL 3020", "RAL 9016"),
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 2011", "RAL 2011"),
    _ready("blue_yellow", "Blue, yellow boom and lift", "RAL 5010", "RAL 5010", "RAL 1021", "RAL 1021"),
    _ready("black_red", "Black, red boom", "RAL 9005", "RAL 9005", "RAL 3020"),
    _ready("green", "Green, white boom", "RAL 6018", "RAL 6018", "RAL 9016"),
    _ready("silver", "Silver, grey boom", "RAL 9006", "RAL 9006", "RAL 7016"),
)

O = Option
MODULE = Body("tow_truck", "Tow truck, wheel lift", make, weight=0, version=1, over=OVER, hangs=.06, length=(4.0, 5.4, .05, 4.4), high=high, width=lambda v: 2.46, usual={}, gives=("closed", "recovery", "low_tail"), least=lambda v: 1.5,
              fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("lift", "Wheel lift down", 0), O("tow", "With a car on the lift", 0), O("work", "Boom up", 0))),
                      Field("car", "Which car", (O("hatch", "Hatchback", 5), O("small", "Small car", 3), O("saloon", "Saloon", 3), O("estate", "Estate", 3), O("suv", "SUV", 3))),
                      Field("car_paint", "Its colour", (O("silver", "Silver", 4), O("red", "Red", 3), O("white", "White", 4), O("blue", "Blue", 3), O("dark", "Black", 4))),
                      Field("shutters", "Lockers with", (O("flap", "Doors", 6), O("roller", "Roller shutters", 4))),
                      Field("doors", "Lockers", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("dollies", "Dollies on the lockers", (O("yes", "Yes", 6), O("no", "No", 4))),
                      Field("stripes", "Red and white stripes", (O("yes", "Yes", 8), O("no", "No", 2))),
                      Field("lights", "Light bar", (O("yes", "Yes", 9), O("no", "No", 1)))),
              check=check, mass=lambda v: 1.6 + .25 * v.bed, asks=("bed", "frame_z"), ready=READY, painted={"vessel": "Lockers", "second": "Boom and bridge", "works": "Wheel lift"})
