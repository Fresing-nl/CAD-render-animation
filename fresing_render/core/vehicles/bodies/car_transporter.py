"""Car transporter: a lower deck with ramps, the upper deck on four posts reaching over the cab, cars in their transport covers (task 0883i)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import SUB, Shop, floor, math, np, rounded
from .recovery import car_wheels

LOW = SUB + .12


def lane(b, name, d0, d1, z, y0=.42, y1=1.12, mat="galv", flat=False):
    """A wheel track on both sides: punched plate in an edge profile, its bearers under it."""
    for s in (1, -1):
        a, e = sorted((s * y0, s * y1))
        if not b.near:
            b.box(name, mat, (d0, d1), (a, e), (z - .05, z), 0)
            continue
        b.box(name, mat, (d0, d1), (a, e), (z - .008, z), 0)
        for q in (a, e - .035):
            b.box(name + " EDGE", mat, (d0, d1), (q, q + .035), (z - (.02 if flat else .06), z + .028), .006)
        for d in np.arange(d0 + .3, d1 - .1, .62) if not flat else ():
            b.box(name + " BEARER", mat, (d - .02, d + .02), (a + .03, e - .03), (z - .055, z - .008), 0)
        if b.close:                                                       # rows of holes: grip, water through, places for the wheel chocks
            for d in np.arange(d0 + .10, d1 - .08, .115):
                for q in np.linspace(a + .10, e - .10, 5):
                    b.box(name + " HOLE", "dark", (d - .028, d + .028), (q - .036, q + .036), (z - .001, z + .0012), 0)


def make(v):
    b, L = Shop(v), v.length
    y = 1.255
    n = 5 if v.close else 2
    zu, over, small = heights(v)
    work = v.pose == "loading"
    b.subframe(.0, L - .5)
    # ---- the lower deck: its frame, two tracks, the kneeling rear
    b.box("LOW BEAM", "body", (.05, L - .25), (y - .09, y), (LOW - .16, LOW + .03), .012, both=True)
    for d in np.linspace(.12, L - .4, max(4, round(L / .9))) if b.near else (.12, L - .4):
        b.box("LOW BEARER", "body", (d - .03, d + .03), (-y + .08, y - .08), (LOW - .12, LOW - .05), .004)
    lane(b, "LOW TRACK", .10, L - .28, LOW + .02)
    b.box("REAR BEAM", "body", (L - .32, L - .20), (-y, y), (LOW - .20, LOW + .02), .015)
    # ---- four posts, each a square tube with its screw inside and a sleeve that carries the upper deck
    ds = (.38, L - 1.10)
    lift = -1.05 if work else 0.0                                          # the rear of the upper deck comes down to be driven on
    for k, d in enumerate(ds):
        for s in (1, -1):
            top = zu + .12
            b.beam("DECK POST", "body", (d, s * (y - .07), LOW - .1), (d, s * (y - .07), top), .13, .13, .014)
            b.box("POST SLOT", "dark", (d + .0645, d + .0665), (s * (y - .07) - .022, s * (y - .07) + .022), (LOW + .25, top - .1), 0)
            zz = zu - .11 + (lift if k else 0)
            b.box("DECK SLEEVE", "body", (d - .085, d + .085), (s * (y - .07) - .085, s * (y - .07) + .085), (zz - .16, zz + .12), .012)
            b.sheet("POST FOOT", "body", rounded([(d - .30, LOW + .0), (d + .30, LOW + .0), (d + .06, LOW + .34), (d - .06, LOW + .34)], .03, 2), "side", s * (y - .07) - .008, s * (y - .07) + .008)
            if b.near:
                b.lathe("POST CAP", "black", [(0, .02), (.05, .02), (.06, 0), (0, 0)], (d, s * (y - .07), top), "z", 10)
        if b.near:
            b.beam("POST BRACE", "body", (d, -y + .10, LOW - .13), (d, y - .10, LOW - .13), .08, .08)
    # ---- the upper deck: hinged at the front posts, its front piece over the cab
    slope = math.degrees(math.atan2(lift, ds[1] - ds[0]))
    with b.move("upper_deck", (ds[0], 0, zu - .1), "y", -14.0, slope):
        e = L - .55
        for s in (1, -1):
            b.box("UPPER BEAM", "body", (-over * .0, e), (s * (y - .20) - .04, s * (y - .20) + .04), (zu - .16, zu - .02), .010)
            b.box("UPPER EDGE", "body", (.0, e), (s * (y - .16) - .012, s * (y - .16) + .012), (zu - .10, zu + .07), .004)
        lane(b, "UPPER TRACK", .06, e, zu, .40, 1.02)
        for d in np.linspace(.25, e - .2, max(4, round(L / 1.0))) if b.near else ():
            b.box("UPPER BEARER", "body", (d - .025, d + .025), (-y + .2, y - .2), (zu - .13, zu - .06), 0)
        b.handrail([(.10, y - .15), (e - .1, y - .15)], zu + .02, .50, "galv", r=.012, mid=False, both=True, posts=1.3)
        if over:
            with b.move("front_deck", (.02, 0, zu - .05), "y", 12.0, 0.0):
                lane(b, "FRONT TRACK", -over, .02, zu, .40, 1.02, flat=True)
                for s in (1, -1):
                    b.box("FRONT BEAM", "body", (-over - .02, .03), (s * (y - .19) - .025, s * (y - .19) + .025), (zu - .02, zu + .13), .010)
                b.box("FRONT BAR", "body", (-over - .08, -over), (-y + .16, y - .16), (zu - .02, zu + .13), .02)
                b.lamp("END MARKER", "outline_box.L", "outline_front", (.03, .10, .05), (over + .085, .92, zu), (1, 0, 0), .008, "lens_white", both=True)
        # ---- the cars up there
        if v.carries != "none":
            a = -over + .12 if over else .15
            cars = [(a, a + 4.25)]
            if e - (a + 4.35) > 3.9:
                cars.append((a + 4.45, min(e - .05, a + 4.45 + 4.25)))
            for k, (p, q) in enumerate(cars):
                b.wrapped("COVERED CAR", "plate_white", p, q, 0, zu, LOWCAR, 1.78)
                car_wheels(b, p, q, 0, zu, 1.78)
    if v.carries == "full" and not work:
        cars = [(1.0, min(L - .45, 5.25))]
        if L > 9.0:
            cars = [(.55, 4.65), (4.75, min(8.95, L - .35))]
        for p, q in cars:
            b.wrapped("COVERED CAR", "plate_white", p, q, 0, LOW + .02, [(a, z * small) for a, z in LOWCAR], 1.78)
            car_wheels(b, p, q, 0, LOW + .02, 1.78)
    # ---- ramps at the rear: slid in under the deck, or out on the road
    for s in (1, -1):
        with b.move("ramp" + (".L" if s > 0 else ".R"), (L - .24, s * .77, LOW - .02), "y", 40.0, 0.0):
            if work:
                R = (v.frame_z + LOW - .02) / math.sin(math.radians(15))
                a, q = (L - .24, LOW - .0), (L - .24 + R * math.cos(math.radians(15)), -v.frame_z + .02)
                for w in (-.33, .33):
                    b.beam("RAMP RAIL", "alu", (a[0], s * .77 + w, a[1] - .03), (q[0], s * .77 + w, q[1]), .04, .10)
                for t in np.linspace(.03, .97, 26 if b.close else 13 if b.near else 5):
                    p = (a[0] + (q[0] - a[0]) * t, a[1] + (q[1] - a[1]) * t)
                    b.beam("RAMP RUNG", "alu", (p[0], s * .77 - .32, p[1] + .005), (p[0], s * .77 + .32, p[1] + .005), .05, .025, 0)
            else:
                b.box("RAMP", "alu", (L - 2.4, L - .02), (s * .77 - .33, s * .77 + .33), (LOW - .135, LOW - .065), .008)
                b.pipe("RAMP GRIP", "black", [(L - .015, s * .77 - .10, LOW - .10), (L + .0, s * .77 - .06, LOW - .10), (L + .0, s * .77 + .06, LOW - .10), (L - .015, s * .77 + .10, LOW - .10)], .009, 6)
    # ---- the hydraulics' box, the ladder up, chocks and straps on their rail
    b.panel(ds[0] + .02, y + .0, LOW + .62, "y", .22, .30)
    b.ladder(ds[0] + .36, y - .03, LOW + .05, zu - .05, .30, face="side", off=-.04)
    for d in np.arange(2.0, L - 1.6, 1.1) if b.near else ():
        b.lathe("STRAP ROLL", "yellow_hose", [(0, -.025), (.065, -.025), (.065, .025), (0, .025)], (d, y + .0 - .03, LOW + .085), "y", 14)
        b.box("STRAP HOOK", "steel", (d + .06, d + .14), (y - .05, y - .03), (LOW + .05, LOW + .08), 0)
    b.side_markers(y + .002, LOW - .06, .5, L - .7)
    b.tape(.3, L - .5, y + .002, LOW - .12, .03)
    b.tape_rear(L - .199, .3, 1.15, LOW - .15)
    if not work:
        b.lamp("END MARKER", "outline_rear.L", "outline_rear", (.03, .05, .10), (-(L - .54), y - .16, zu - .02), (-1, 0, 0), .008, "lens_red", both=True)
    b.beacon(ds[1], y - .07, zu + .145, "body_beacon", both=True)
    b.boxes = [((L, 2.5, .16), (-L / 2, 0, LOW - .06)), ((L - .55 + over, 2.2, .12), (-(L - .55 - over) / 2, 0, zu - .07)), *([((4.3, 1.7, 1.0), (over / 2 - 1.4, 0, zu + .75))] if v.carries != "none" else [])]
    _ = n
    return b.done(1)


LOWCAR = [(0, .60), (.05, .74), (.22, .88), (.38, 1.26), (.62, 1.32), (.80, 1.14), (.96, .98), (1.0, .58)]


def floors(v):
    L = v.length
    return [floor(LOW + .02, .10, L - .28, 2.24, [(d, s * .77, .7) for d in (.25 * L, .75 * L) for s in (1, -1)], 1.0)]


def heights(v):
    """(the upper deck over the frame, how far it reaches over the cab, how low the cars below must be) – 4.00 m over the cars up there decides."""
    road = 2.65                                                           # a car of 1.32 m on it stays under 4.00 m
    over = 1.55 if v.cab_roof < road - .025 else 0.0
    zu = road - v.frame_z
    return zu, over, min(1.0, (zu - .16 - LOW - .05) / 1.32)


def high(v):
    return heights(v)[0] + (.53 if v.carries == "none" else 1.34)


FLOORS = {"car_transporter": floors}
MODULE = Body("car_transporter", "Car transporter", make, weight=0, over_tyres=SUB - .04, length=(6.6, 9.4, .05, 8.4), high=high, width=lambda v: 2.55, usual={"rear": ("lamps",), "left": ("side_locker",)}, gives=("closed", "cars"), least=lambda v: 4.0,
              fields=(Field("carries", "Cars, under covers", (Option("full", "Both decks", 6), Option("upper", "Upper deck only", 2), Option("none", "None", 3))), Field("pose", "Decks", (Option("road", "On the road", 9), Option("loading", "Down, ramps out", 0)))), mass=lambda v: 1.6 + .36 * v.bed, asks=("bed", "cab_roof", "frame_z"))
