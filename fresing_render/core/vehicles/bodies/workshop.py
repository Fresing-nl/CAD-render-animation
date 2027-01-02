"""Workshop and service truck, made again (task 0894g; the first one: 0883i): a steel or aluminium frame whose sides open – a flap above, a step below –, or lockers, or
roller shutters, or a room with a door; inside a bench, machines, barrels with their hose reels, or what tyres are changed with.

Sizes from a maker's sheet (``tasks/0894/REF-special.md``, service body on a 4.50 m wheelbase): 5.70 x 2.45 m outside, 2.20 m high inside, two flaps and two steps a
side, one of each at the rear. ``shape(v)`` = the places everything else is worked out from.
"""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Number, Option
from ._service import SUB, Yard, circle, math, np, rect, rounded, turn, up_lathe, way
from ._special import REAR, floor, rails_strong

FLOOR = SUB + .10
W, POST, Y = 2.45, .10, 1.225


def shape(v):
    L, H = v.length, v.height or 2.15
    n = max(1, round(L / 2.6))
    at = np.linspace(POST / 2, L - POST / 2, n + 1)
    zi = FLOOR + H
    return SimpleNamespace(L=L, H=H, n=n, at=at, bays=[(a + POST / 2, e - POST / 2) for a, e in zip(at, at[1:])], lo=FLOOR + .012, hi=zi - .05, zi=zi, zt=zi + .055, mid=FLOOR + .47 * H)


def opened(v):
    """How far everything stands open, 0 - 1."""
    return 1.0 if v.doors == "open" else 0.0


INSIDE = ("LOCKER POST", "LOCKER SHELF", "SHUTTER GUIDE", "SHUTTER BOX", "SHUTTER BAR", "RACK POST", "RACK SHELF", "AIR BOTTLE", "GAS BOTTLE", "LADDER", "RACK RAIL", "RACK BAR", "RACK FOOT", "AWNING ARM", "AWNING JOINT", "RAIN GUTTER", "SUBFRAME", "MAST REST", "MAST FOOT",
          "AWNING CLOTH INSIDE", "AWNING FRONT RAIL", "PIPE TUBE")


def make(v):
    b, g = Yard(v), shape(v)
    b.keep = ("BODY POST", "ROOF RAIL", "SILL", "SHUTTER") if v.near else ()
    open_ = opened(v)
    frame(b, v, g)
    {"flaps": flaps, "room": room, "lockers": lockers, "shutters": lockers}[v.style](b, v, g, open_)
    roof(b, v, g, open_)
    lamps(b, v, g)
    if v.used != "new" and b.close:
        for k in range(5 if v.used == "worked" else 11):
            b.stain(.5 + (g.L - 1.0) * ((k * .618) % 1), -.9 + 1.8 * ((k * .377 + .2) % 1), FLOOR + .001, .09 + .05 * (k % 3), k + 3)
        for s in (1, -1):
            G = np.array([[(-d, s * (Y + .0005), z) for z in np.linspace(SUB - .035, FLOOR - .005, 5)] for d in np.linspace(.02, g.L - .02, 24)])
            b.crust(G, np.tile([0, s * 1.0, 0], (*G.shape[:2], 1)), .30 if v.used == "worked" else .62, .003, 7, .10, where=lambda u, w: (1 - w) * (.35 + .65 * u), mat="mud", name="DRIED MUD")
    b.boxes = [((g.L, W, g.H), (-g.L / 2, 0, FLOOR + g.H / 2))]
    b.logo = [(s, -g.L / 2, FLOOR + .72 * g.H, .5 * g.L, .4, Y - .003) for s in (1, -1)]
    m = b.done(1)
    if not v.near:                                                                               # from afar: the outside; of the inside only what is large
        m.parts = [p for p in m.parts if not p.name.startswith(INSIDE)]
    return m


# --------------------------------------------------------------------------------------------- what carries it
def frame(b, v, g):
    m, L, y = v.frame, g.L, Y
    b.subframe()
    b.bearers(.05, L - .05, y - .06, (SUB, FLOOR - .006), .48)
    b.box("FLOOR", "floor_grit", (.05, L - .05), (-y + .05, y - .05), (FLOOR - .006, FLOOR), 0)
    # the sill: a channel with its flanges in, seen from the side a flat beam with the drain slots in it
    b.box("SILL", m, (0, L), (y - .055, y), (SUB - .045, FLOOR + .006), .010, 2, both=True)
    for d in (.0, L - .055):
        b.box("SILL", m, (d, d + .055), (-y + .05, y - .05), (SUB - .045, FLOOR + .006), .010, 2)
    for d in np.arange(.55, L - .3, .9) if b.close else ():
        b.sheet("DRAIN SLOT", "dark", rounded([(d - .045, SUB + .040), (d + .045, SUB + .040), (d + .045, SUB + .056), (d - .045, SUB + .056)], .007, 3), "side", y - .001, y + .0006, both=True)
    # posts and roof beams, square tube with round corners; gussets where they meet
    for k, d in enumerate(g.at):
        end = k in (0, g.n)
        if end or v.style in ("flaps",):
            w = POST / 2 if end else .040
            b.box("BODY POST", m, (d - w, d + w), (y - (.10 if end else .07), y), (FLOOR, g.zt - .02), .014, 2, both=True)
        if b.close and end:
            for z in (SUB + .02, g.zi + .005):
                b.bolts([(d + q, y, z) for q in (-.028, .028)], r=.007, both=True)
    b.box("ROOF RAIL", m, (0, L), (y - .10, y), (g.zi - .045, g.zt), .022, 3, both=True)
    b.box("ROOF RAIL", m, (0, .10), (-y + .05, y - .05), (g.zi - .045, g.zt), .022, 3)
    b.box("ROOF RAIL", m, (L - .10, L), (-y + .05, y - .05), (g.zi - .045, g.zt), .022, 3)
    b.sheet("RAIN GUTTER", m, [(y - .002, g.zi - .040), (y + .018, g.zi - .040), (y + .018, g.zi - .022), (y + .015, g.zi - .022), (y + .015, g.zi - .036), (y - .002, g.zi - .036)], "front", .06, L - .06)
    b.sheet("RAIN GUTTER", m, [(-(y - .002), g.zi - .040), (-(y + .018), g.zi - .040), (-(y + .018), g.zi - .022), (-(y + .015), g.zi - .022), (-(y + .015), g.zi - .036), (-(y - .002), g.zi - .036)], "front", .06, L - .06)
    # the roof: a sandwich panel, its skin a little lower than the beams, sealed all round
    b.box("ROOF", "plate_white", (.09, L - .09), (-y + .09, y - .09), (g.zi - .02, g.zt - .010), 0)
    if b.near:
        for s in (1, -1):
            b.box("ROOF SEAL", "grey", (.095, L - .095), (s * (y - .100) - .006, s * (y - .100) + .006), (g.zt - .012, g.zt - .004), 0)
    # the front wall: a panel in the frame, its rivets
    b.box("FRONT WALL", "body", (.012, .045), (-y + .08, y - .08), (FLOOR, g.zi - .03), 0)
    b.box("INNER WALL", "plate_white", (.046, .052), (-y + .08, y - .08), (FLOOR, g.zi - .03), 0)
    for q in np.arange(-y + .20, y - .15, .16) if b.close else ():
        b.bolts([(.012, q, z) for z in (FLOOR + .05, g.zi - .075)], "x", .005, "alu")


def roof(b, v, g, open_):
    L, z, y = g.L, g.zt, Y
    if v.roof == "rack":
        n = max(3, round(L / 1.15)) if b.near else 2
        for d in np.linspace(.35, L - .35, n):
            b.beam("RACK BAR", "alu", (d, -1.06, z + .135), (d, 1.06, z + .135), .045, .030, .004)
            for s in (1, -1):
                b.sheet("RACK FOOT", "alu", [(s * 1.03, z - .004), (s * 1.09, z - .004), (s * 1.075, z + .122), (s * 1.045, z + .122)], "front", d - .022, d + .022)
        for s in (1, -1):
            b.pipe("RACK RAIL", "alu", [(.28, s * 1.075, z + .165), (L - .28, s * 1.075, z + .165)], .017, 10)
        # an extension ladder lying on it, held by two straps
        a, e = .55, min(L - .4, .55 + 4.6)
        for q in (.36, .72):
            b.box("LADDER ON THE ROOF", "alu", (a, e), (q - .013, q + .013), (z + .152, z + .222), .005)
        for q in (.395, .685):
            b.box("LADDER ON THE ROOF", "alu", (a + .12, e - .10), (q - .012, q + .012), (z + .226, z + .290), .005) if b.near else None
        for d in np.arange(a + .14, e - .08, .28) if b.near else ():
            b.pipe("LADDER RUNG", "alu", [(d, .36, z + .187), (d, .72, z + .187)], .013, 8)
            b.pipe("LADDER RUNG", "alu", [(d + .10, .395, z + .258), (d + .10, .685, z + .258)], .013, 8) if d + .10 < e - .1 else None
        for d in (a + .7, e - .7):
            b.strap([(d, .33, z + .15), (d, .335, z + .228), (d, .375, z + .296), (d, .705, z + .296), (d, .745, z + .228), (d, .75, z + .15)])
        # the tube long things travel in, its lid with a latch
        b.pipe("PIPE TUBE", "orange_plate", [(.45, -.60, z + .245), (min(L - .45, 3.9), -.60, z + .245)], .088, 22)
        for d in (.45, min(L - .45, 3.9)):
            b.lathe("TUBE LID", "black", [(0, -.030), (.096, -.030), (.099, -.024), (.099, .024), (.096, .030), (0, .030)], (d, -.60, z + .245), "x", 22)
        for d in (.9, min(L - .9, 3.4)) if b.near else ():
            b.pipe("TUBE CLAMP", "galv", [(d, -.60 + .094 * math.sin(t), z + .245 + .094 * math.cos(t)) for t in np.linspace(-2.2, 2.2, 13)] + [(d, -.52, z + .152)], .006, 6)
    b.lathe("ROOF VENT", "plate_white", [(0, .085), (.12, .080), (.165, .055), (.172, .030), (.172, .022), (.12, .022), (.12, 0), (0, 0)], (.80, -.02, z - .010), "z", 24)
    b.lathe("ROOF VENT", "plate_white", [(0, .085), (.12, .080), (.165, .055), (.172, .030), (.172, .022), (.12, .022), (.12, 0), (0, 0)], (L - .8, -.02, z - .010), "z", 24)
    if v.awning == "yes":
        b.box("AWNING CASE", "alu", (.25, L - .25), (y - .115, y - .005), (z - .006, z + .095), .030, 3)
        if open_:
            out, a, e = 2.2 * open_, .30, L - .30
            G = np.array([[(-(a + (e - a) * u), y - .03 + out * w, z + .045 - .30 * w - .05 * math.sin(math.pi * w)) for u in np.linspace(0, 1, 5)] for w in np.linspace(0, 1, 9)])
            b.bent_plate("AWNING CLOTH", G, .002, "tarp", away=(0, 0, -50))
            b.box("AWNING FRONT RAIL", "alu", (a - .02, e + .02), (y - .05 + out, y - .01 + out), (z - .33, z - .24), .010, 2)
            for s, d in ((1, a + .12), (-1, e - .12)):
                k = d + s * .95
                b.beam("AWNING ARM", "alu", (d, y - .03, z + .02), (k, y + out * .5, z - .13), .045, .030, .006)
                b.beam("AWNING ARM", "alu", (k, y + out * .5, z - .13), (d, y + out - .05, z - .27), .040, .026, .006)
                b.lathe("AWNING JOINT", "black", [(0, -.03), (.034, -.03), (.034, .03), (0, .03)], (k, y + out * .5, z - .13), "z", 14)
    if v.mast == "yes":
        # a telescopic light mast lying along the roof; it stands up at its front end
        d0, q, h = .34, -.93, z + .165
        b.box("MAST FOOT", "black", (d0 - .10, d0 + .10), (q - .10, q + .10), (z - .008, z + .012), .004)
        for s in (1, -1):
            b.sheet("MAST FOOT", "black", rounded([(d0 - .08, z), (d0 + .08, z), (d0 + .05, h + .05), (d0 - .05, h + .05)], .02, 4), "side", q + s * .062 - .005, q + s * .062 + .005)
        long = min(2.2, L - 1.0)
        with b.move("light_mast", (d0, q, h), "y", 90.0, 90.0 * open_):
            for k, r in enumerate((.050, .041, .033) if b.near else (.050,)):
                e = d0 + long + (.62 * long * open_ + .05 * (1 - open_)) * k
                b.pipe("MAST TUBE", "alu", [(d0 if k == 0 else e - long * .9, q, h), (e, q, h)], r, 18)
                b.lathe("MAST COLLAR", "black", [(0, -.03), (r + .010, -.03), (r + .010, .012), (0, .012)], (e, q, h), "x", 18)
            top = d0 + long + 1.24 * long * open_ + .10 * (1 - open_)
            b.box("MAST HEAD", "black", (top, top + .06), (q - .26, q + .26), (h - .02, h + .02), .006)
            for s in (-1, 1):
                b.box("FLOOD LIGHT", "black", (top - .02, top + .10), (q + s * .16 - .10, q + s * .16 + .10), (h + .022, h + .072), .010, 2)
                b.lamp("FLOOD LIGHT", f"mast_{'a' if s < 0 else 'b'}", "work", (.10, .18, .010), (-(top + .04), q + s * .16, h + .076), (0, 0, 1), .003, "lens_white")
        b.box("MAST REST", "black", (d0 + long * .72, d0 + long * .72 + .04), (q - .05, q + .05), (z - .005, h - .050), .004) if b.near else None


def lamps(b, v, g):
    L, y = g.L, Y
    b.side_markers(y + .001, SUB + .012)
    b.tape(.12, L - .12, y + .001, FLOOR - .022, .025)
    b.end_lamps(L + .010, y - .16, g.zt - .028, -.005)
    b.beacon(.22, .60 if v.roof == "rack" else .95, g.zt - .002, "body_beacon")
    b.beacon(L - .22, -.95, g.zt - .002, "body_beacon_rear")
    b.work_lamp(L - .06, .42, g.zt + .105, "rear_work", both=True)
    for d in np.linspace(.8, L - .8, 2 if L < 5 else 3) if b.near else ():
        b.box("ROOM LAMP", "white_lamp", (d - .30, d + .30), (-.055, .055), (g.zi - .045, g.zi - .022), .008)
        b.box("ROOM LAMP", "plate_white", (d - .32, d + .32), (-.065, .065), (g.zi - .032, g.zi - .018), .004)


# --------------------------------------------------------------------------------------------- the ways it opens
def pair_of(b, v, d0, d1, g, k, tail, open_, ladder=False):
    """A flap above and a step below in one opening, on the left: hinges, gas springs, chains, catches."""
    a, e, y, top, low = d0 + .006, d1 - .006, Y - .010, g.hi, g.lo
    plank, m = (.20 if v.panels == "planks" else 0), "body"
    rim = "alu"
    with b.move(f"flap_{k}{tail}", ((a + e) / 2, y + .004, top), "x", 95.0, 87.0 * open_):
        b.planks("FLAP", m, a, e, g.mid + .004, top - .006, y, plank=plank, rim_mat=rim, inside="plate_white")
        for t in (a + .28, e - .28):
            b.latch(t, y + .001, g.mid + .115)
        if b.close:
            b.box("FLAP SEAL", "rubber", (a + .01, e - .01), (y - .040, y - .031), (g.mid + .006, g.mid + .016), 0)
            b.strap([((a + e) / 2, y - .034, g.mid + .05), ((a + e) / 2, y - .034, g.mid + .42)], .03, "black", "PULL STRAP")
    with b.move(f"step_{k}{tail}", ((a + e) / 2, y + .004, low), "x", -95.0, -90.0 * open_):
        b.planks("STEP", m, a, e, low + .006, g.mid - .004, y, plank=plank, rim_mat=rim, inside="alu")
        for t in (a + .28, e - .28):
            b.latch(t, y + .001, g.mid - .115)
        for q in np.arange(low + .12, g.mid - .08, .06) if b.near else ():               # the tread bars inside, where one stands
            b.box("TREAD BAR", "alu", (a + .06, e - .06), (y - .036, y - .031), (q, q + .008), 0)
    for t in np.linspace(a + .16, e - .16, 3):
        b.hinge(t, y + .010, top)
        b.hinge(t, y + .010, low)
    if open_:
        out = g.mid - low
        c87, s87, cs, ss = math.cos(math.radians(87 * open_)), math.sin(math.radians(87 * open_)), math.cos(math.radians(90 * open_)), math.sin(math.radians(90 * open_))
        for t in (a + .035, e - .035):
            b.gas_spring((t, y - .06, top - .52), (t, y + .46 * s87 - .035, top - .46 * c87 - .035 * s87))
            p, q = (t, y - .05, g.mid + .10), (t, y - .040 * cs + (out - .06) * ss, low + .040 * ss + (out - .06) * cs)
            b.chain("STEP CHAIN", "galv", p, q, .084, .0068, .03, math.dist(p, (t, y + out - .06, low + .040)), ((t, y - .052 * cs, low + .052 * ss), (0, -cs, ss)))       # as long as it is when the step is level
        if ladder and open_ == 1:                                                                              # hung over the step's edge
            q, w = min(e - .35, a + .55), .40
            foot = -v.frame_z + .02
            for s in (-w / 2, w / 2):
                b.beam("LADDER", "alu", (q + s, y + out - .01, low + .05), (q + s, y + out + .42, foot), .024, .065, .006)
                b.box("LADDER FOOT", "rubber", (q + s - .018, q + s + .018), (y + out + .38, y + out + .46), (foot - .02, foot + .03), .006)
            for t in np.linspace(.10, .92, 5):
                b.beam("LADDER RUNG", "alu", (q - w / 2, y + out - .01 + .43 * t, low + .05 + (foot - low - .05) * t), (q + w / 2, y + out - .01 + .43 * t, low + .05 + (foot - low - .05) * t), .055, .024, .006)


def flaps(b, v, g, open_):
    L = g.L
    for s, tail in ((1, ".L"), (-1, ".R")):
        with b.other_side(s < 0):
            for k, (a, e) in enumerate(g.bays):
                pair_of(b, v, a, e, g, k + 1, tail, open_, ladder=k == 0)
    # the rear: the same again, across
    q = g.n + 1
    y, top, low = .010, g.hi, g.lo
    w = Y - POST - .006
    for node, z0, z1, piv, far, now in ((f"flap_{q}", g.mid + .004, top - .006, top, 95.0, 87.0), (f"step_{q}", low + .006, g.mid - .004, low, -95.0, -90.0)):
        up = node[0] == "f"
        with b.move(node, (L - y + .004, 0, piv), "y", far, now * open_):
            with b.set_at((L - y, 0, 0), turn("z", 90)):
                b.planks("FLAP" if up else "STEP", "body", -w, w, z0, z1, 0, plank=.20 if v.panels == "planks" else 0, rim_mat="alu", inside="plate_white" if up else "alu")
                for t in (-w + .28, w - .28):
                    b.latch(t, .001, z0 + .111 if up else z1 - .111)
    with b.set_at((L - y, 0, 0), turn("z", 90)):
        for t in (-w + .16, 0, w - .16):
            b.hinge(t, .010, top)
            b.hinge(t, .010, low)
    if open_:
        out = g.mid - low
        for s in (1, -1):
            b.gas_spring((L - .07, s * (w - .03), top - .52), (L - .035 + .435 * math.sin(math.radians(87 * open_)), s * (w - .03), top - .035 * open_ - .52 * math.cos(math.radians(87 * open_))))
            cs, ss = math.cos(math.radians(90 * open_)), math.sin(math.radians(90 * open_))
            p, q = (L - .06, s * (w - .03), g.mid + .10), (L - .05 + (out - .02) * ss, s * (w - .03), low + .040 * open_ + (out - .07) * cs)
            b.chain("STEP CHAIN", "galv", p, q, .084, .0068, .03, math.dist(p, (L - .07 + out, q[1], low + .040)), ((L - .010 - .052 * cs, q[1], low + .052 * ss), (-cs, 0, ss)))
    # what stands inside: along both sides with its back to the middle, and across the rear
    tail = .74
    rear = {"oil": reels, "machines": shelves, "tyres": shelves}[v.fitted]
    if b.near:
        with b.set_at((L - .06, 0, 0), turn("z", 90)):
            rear(b, v, -.98, .98 if v.hoist == "no" else .62, -tail + .02, -.06, FLOOR, g.zi)
    left, right = {"machines": ((bench, compressor), (generator, bottles, shelves)), "oil": ((bench, barrels), (tank, generator, shelves)), "tyres": ((press, bench), (tyres, compressor, generator))}[v.fitted]
    for s, row in ((1, left), (-1, right)):
        with b.other_side(s < 0):
            stand(b, v, row, .12, L - tail - .14, .10, Y - .16, g)
    hoist(b, v, g, open_)


WIDE = {}                                                                 # what stands in it -> (least width, may be made wider)


def stand(b, v, row, d0, d1, yb, yf, g):
    """As many of a row as there is room for, those that can be wider take what is left."""
    got, free_ = [], d1 - d0
    for f in row:
        if free_ >= WIDE[f][0]:
            got.append(f)
            free_ -= WIDE[f][0] + .06
    grow = [f for f in got if WIDE[f][1]]
    d = d0
    for f in got:
        w = WIDE[f][0] + (free_ / len(grow) if f in grow else 0)
        f(b, v, d, d + w, yb, yf, FLOOR, g.zi)
        d += w + .06
        if not grow:
            d += free_ / max(1, len(got) - 1)


def panel_door(b, d0, d1, z0, z1, y, look="body"):
    """A locker's door: a folded pan with a raised field, its rubber, on the left."""
    r = .012
    b.sheet("LOCKER DOOR", look, rounded(rect(d0, z0, d1, z1, 0), r, 3) if b.near else rect(d0, z0, d1, z1, 0), "side", y - .024, y, .003 if b.near else 0)
    if b.near:
        m = .055
        b.sheet("DOOR FIELD", look, rounded(rect(d0 + m, z0 + m + .06, d1 - m, z1 - m, 0), .03, 4), "side", y - .001, y + .005, .004)
        b.latch((d0 + d1) / 2, y, z0 + .058)


def lockers(b, v, g, open_):
    """Lockers over the whole of both sides – two rows of doors, or one of roller shutters – with an alley between them behind the rear doors."""
    L, y, m = g.L, Y - .006, v.frame
    a, e, deep = POST, L - POST, .56
    roll = v.style == "shutters"
    n = max(2, round((e - a) / (1.18 if roll else .94)))
    w, rows = (e - a) / n, ((g.lo, g.hi),) if roll else ((g.lo, g.mid), (g.mid, g.hi))
    for s, tail in ((1, ".L"), (-1, ".R")):
        with b.other_side(s < 0):
            b.box("LOCKER BACK", "plate_white", (a, e), (y - deep, y - deep + .010), (g.lo, g.hi), 0)
            for k in range(n + 1):
                c = min(max(a + k * w, a + .012), e - .012)
                b.box("LOCKER POST", m, (c - .026, c + .026), (y - .050, y), (g.lo, g.hi), .006)
                b.box("LOCKER WALL", "plate_white", (c - .006, c + .006), (y - deep, y - .045), (g.lo, g.hi), 0) if b.near else None
            for j, (lo, hi) in enumerate(rows):
                if j:
                    b.box("LOCKER SHELF", m, (a, e), (y - .050, y), (lo - .020, lo + .020), .006)
                    b.box("LOCKER SHELF", "alu", (a, e), (y - deep, y - .045), (lo - .012, lo), 0)
                for k in range(n):
                    p, q = a + k * w + (.026 if k else .038) + .004, a + (k + 1) * w - (.026 if k < n - 1 else .038) - .004
                    z0, z1 = lo + (.020 if j else 0) + .005, hi - (0 if j or roll else .020) - .005
                    kind = CELLS[(k + 2 * j + (0 if s > 0 else 3)) % len(CELLS)]
                    if b.close or open_ and b.near:
                        if roll:
                            z = z0 + .48 * (z1 - z0)
                            b.box("LOCKER SHELF", "alu", (p, q), (y - deep, y - .075), (z - .012, z), .003)
                            kind(b, v, p + .012, q - .012, y - deep + .015, y - .085, z0, z - .02)
                            CELLS[(k + 2) % len(CELLS)](b, v, p + .012, q - .012, y - deep + .015, y - .085, z, z1 - .14)
                        else:
                            kind(b, v, p + .012, q - .012, y - deep + .015, y - .070, z0, z1)
                    if roll:
                        shutter(b, p, q, z0, z1, y, open_, f"shutter_{k + 1}{tail}")
                        continue
                    num = k + 1 + j * n
                    with b.move(f"locker_{num}{tail}", ((p + q) / 2, y + .004, z1), "x", 100.0, 92.0 * open_):
                        panel_door(b, p, q, z0, z1, y)
                    b.pipe("DOOR HINGE", "steel", [(p + .02, y + .003, z1 + .002), (q - .02, y + .003, z1 + .002)], .006, 2 if b.close else 5) if b.near else None
                    if open_:
                        for t in (p + .02, q - .02):
                            b.gas_spring((t, y - .06, z1 - .30), (t, y - .03 + .27 * math.sin(math.radians(92 * open_)), z1 - .032 - .24 * math.cos(math.radians(92 * open_))), .009)
    ends(b, v, g, open_, 100.0)
    if b.near:
        b.box("ALLEY FLOOR", "alu", (.06, L - .06), (-.62, .62), (FLOOR, FLOOR + .003), 0)
    hoist(b, v, g, open_, .55, -.50)


def shutter(b, d0, d1, z0, z1, y, open_, node):
    """A roller shutter: arched slats in their guides with a brush, the bar one lifts it by, the box it winds into."""
    top, mat = z1 - .125, "alu"
    b.box("SHUTTER BOX", mat, (d0, d1), (y - .15, y - .004), (top, z1), .014, 2)
    for a in ((d0, d0 + .024), (d1 - .024, d1)):
        b.box("SHUTTER GUIDE", mat, a, (y - .040, y - .002), (z0, top), .003)
        b.box("GUIDE BRUSH", "black", (a[0] + .004, a[1] - .004), (y - .030, y - .012), (z0, top), 0) if b.close else None
    lo = z0 + (top - .11 - z0) * open_
    y1, step = y - .012, .042 if b.close else .085
    zs = np.linspace(lo + .055, top, max(2, round((top - lo - .055) / step)) + 1)
    o = []
    for p, q in zip(zs, zs[1:]):
        o += [(y1 - .006, p + .001), (y1 - .001, p + (q - p) * .25), (y1, p + (q - p) * .5), (y1 - .001, p + (q - p) * .75), (y1 - .006, q - .001)] if b.close else [(y1 - .006, p), (y1, p + (q - p) * .5)]
    with b.move(node, (0, 0, 0), "slide", (0, 0, top - .11 - z0), 0.0):
        b.sheet("SHUTTER", mat, [*(o if b.near else (o[0], o[-1])), (y1 - .013, top), (y1 - .013, lo + .055)], "front", d0 + .018, d1 - .018)
        b.box("SHUTTER BAR", mat, (d0 + .018, d1 - .018), (y1 - .016, y1 + .006), (lo, lo + .056), .006)
        if b.near:
            b.pipe("SHUTTER HANDLE", "black", [(d0 + .10, y1 + .004, lo + .030), (d0 + .10, y1 + .030, lo + .030), (d1 - .10, y1 + .030, lo + .030), (d1 - .10, y1 + .004, lo + .030)], .008, 0, bend=.02)


def ends(b, v, g, open_, far=165.0):
    """Two rear doors: panels in their own frame, rubber between them, lock bars with cams, hinges; what holds them open."""
    L, z0, z1, w = g.L, g.lo + .004, g.hi - .004, Y - POST - .004
    for s, tail in ((1, ".L"), (-1, ".R")):
        with b.move("rear_door" + tail, (L - .004, s * (w + .004), 1.2), "z", -s * 250.0, -s * far * open_):
            y0, y1 = sorted((s * .006, s * w))
            b.sheet("REAR DOOR", "body", rounded(rect(y0, z0, y1, z1, 0), .014, 3), "front", L - .046, L - .010, .003)
            if b.near:
                b.sheet("DOOR FRAME", "alu", rounded(rect(y0, z0, y1, z1, 0), .014, 3), "front", L - .011, L - .006, holes=[rounded(rect(y0 + .035, z0 + .035, y1 - .035, z1 - .035, 0), .012, 3)])
                c = s * .15
                b.pipe("LOCK BAR", "steel", [(L + .010, c, z0 - .045), (L + .010, c, z1 + .015)], .0135, 12)
                for z in (z0 + .05, z0 + .62, z1 - .55, z1 - .05):
                    b.box("BAR GUIDE", "steel", (L - .010, L + .010), (c - .036, c + .036), (z - .022, z + .022), .004)
                    b.pipe("BAR GUIDE", "steel", [(L + .010, c, z - .020), (L + .010, c, z + .020)], .019, 12)
                for z in (z0 - .030, z1 + .004):
                    b.box("LOCK CAM", "steel", (L - .004, L + .026), (c - .030, c + .030), (z - .010, z + .010), .004)
                b.beam("BAR LEVER", "steel", (L + .024, c, z0 + .86), (L + .024, c + s * .30, z0 + .86), .010, .030, .004)
                b.box("LEVER HOLDER", "steel", (L - .008, L + .030), (min(c + s * .24, c + s * .29), max(c + s * .24, c + s * .29)), (z0 + .835, z0 + .885), .004)
                for z in np.linspace(z0 + .20, z1 - .20, 4):
                    b.sheet("DOOR HINGE", "steel", rounded(rect(min(s * (w - .13), s * (w + .055)), z - .024, max(s * (w - .13), s * (w + .055)), z + .024, 0), .008, 3), "front", L - .007, L - .001)
                    b.pipe("HINGE PIN", "steel", [(L + .003, s * (w + .004), z - .036), (L + .003, s * (w + .004), z + .036)], .010, 10)
                    b.bolts([(L - .001, s * (w - q), z) for q in (.05, .10)], "x", .007)
    if not open_:
        b.box("DOOR SEAL", "rubber", (L - .044, L - .008), (-.007, .007), (z0, z1), 0)


def room(b, v, g, open_):
    """A room to work in: on the left a wall with a window and a door with steps, on the right the side lifts as a roof; doors at the rear."""
    L, y, m = g.L, Y - .012, v.frame
    a, e = POST, L - POST
    dw = min(.86, .30 * L)
    s0 = e - dw - .22
    n = 5 if b.close else 2
    w0, w1 = a + .32, min(s0 - .30, a + .32 + 1.7)
    wz = (FLOOR + 1.06, FLOOR + 1.66)
    win, hole = rounded(rect(w0, wz[0], w1, wz[1], 0), .07, n), rounded(rect(w0 - .02, wz[0] - .02, w1 + .02, wz[1] + .02, 0), .085, n)
    b.sheet("BODY WALL", "body", rect(a, g.lo, s0, g.hi, 0), "side", y - .040, y, holes=[win])
    b.box("BODY WALL", "body", (s0 + dw + .09, e), (y - .040, y), (g.lo, g.hi), 0)
    b.box("BODY WALL", "body", (s0 - .001, s0 + dw + .091), (y - .040, y), (FLOOR + 1.96, g.hi), 0)
    if b.near:
        b.sheet("WINDOW FRAME", "black", rounded(rect(w0 - .045, wz[0] - .045, w1 + .045, wz[1] + .045, 0), .11, n), "side", y - .002, y + .008, .004, holes=[win])
        b.sheet("WINDOW RUBBER", "rubber", hole, "side", y - .012, y + .003, holes=[rounded(rect(w0 + .012, wz[0] + .012, w1 - .012, wz[1] - .012, 0), .06, n)])
        c = (w0 + w1) / 2
        b.box("WINDOW BAR", "black", (c - .012, c + .012), (y - .020, y - .002), wz, 0)
        for d in np.arange(a + .02, s0, .115) if b.close else ():
            b.bolts([(d, y, z) for z in (g.lo + .028, g.hi - .028)], r=.0045, mat="alu")
        for d in (s0 - .11,):
            b.box("WALL JOINT", "alu", (d - .022, d + .022), (y - .001, y + .003), (g.lo, g.hi), 0)
    b.sheet("WINDOW", "smoke", win, "side", y - .022, y - .016)
    # the door: a frame, the leaf with its own window, a handle one presses, hinges, steps that swing out
    f0, f1, zt = s0 + .045, s0 + dw + .045, FLOOR + 1.96
    b.sheet("DOOR FRAME", "alu", rect(s0, g.lo, s0 + dw + .09, zt + .02, 0), "side", y - .045, y + .006, holes=[rounded(rect(f0, g.lo + .025, f1, zt - .022, 0), .04, n)])
    with b.move("side_door", (f0 + .004, y + .006, 1.2), "z", -170.0, -98.0 * open_):
        lz = (FLOOR + 1.12, FLOOR + 1.72)
        light = rounded(rect(f0 + .16, lz[0], f1 - .16, lz[1], 0), .06, n)
        b.sheet("SIDE DOOR", "body", rounded(rect(f0 + .006, g.lo + .031, f1 - .006, zt - .028, 0), .036, n), "side", y - .036, y + .002, .004, holes=[light])
        b.sheet("DOOR WINDOW", "smoke", light, "side", y - .018, y - .012)
        if b.near:
            b.sheet("WINDOW FRAME", "black", rounded(rect(f0 + .125, lz[0] - .035, f1 - .125, lz[1] + .035, 0), .09, n), "side", y, y + .008, .003, holes=[light])
            b.sheet("DOOR FIELD", "body", rounded(rect(f0 + .11, FLOOR + .16, f1 - .11, FLOOR + .86, 0), .04, 4), "side", y + .001, y + .007, .004)
            b.latch(f1 - .075, y + .002, FLOOR + .98, True)
    if b.near:
        for z in (FLOOR + .25, FLOOR + 1.0, FLOOR + 1.75):
            b.hinge(f0 + .004, y + .012, z, False)
        b.pipe("GRAB RAIL", "alu", [(f1 + .10, y - .002, FLOOR + .55), (f1 + .10, y + .012 + .0, FLOOR + .57), (f1 + .10, y + .012, FLOOR + 1.53), (f1 + .10, y - .002, FLOOR + 1.55)], .010, 8, bend=.02)
    if open_ == 1:                                                                               # as many treads as it needs to the ground, the last no more than 25 cm above it
        n = math.ceil((SUB - .17 + v.frame_z - .25) / .245) + 1
        down = .245 * (n - 1) + .33
        for s in (f0 + .03, f1 - .03):
            b.beam("STEP SIDE", "galv", (s, y - .05, SUB - .04), (s, y - .05 + .39 * down / .82, SUB - .04 - down), .008, .10, 0)
        for k in range(n):
            q, z = y - .02 + .115 * k, SUB - .17 - .245 * k
            b.grating((f0 + .035, f1 - .035), (q - .04, q + .17), z, .032)
    # the right side: a flap over a step, one or two of each
    with b.other_side():
        for k, (p, q) in enumerate(g.bays):
            pair_of(b, v, p, q, g, k + 1, ".R", open_)
        for d in g.at[1:-1]:
            b.box("BODY POST", m, (d - .05, d + .05), (Y - .07, Y), (FLOOR, g.zt - .02), .012, 2)
    ends(b, v, g, open_)
    row = {"machines": (bench, compressor), "oil": (tank, bench, barrels), "tyres": (press, bench)}[v.fitted]
    if b.near:
        with b.other_side():
            stand(b, v, row, .10, s0 - .06, -(Y - .07), -.42, g)
    b.box("INNER WALL", "plate_white", (a, s0 - .01), (y - .046, y - .041), (g.lo, wz[0] - .06), 0)
    hoist(b, v, g, open_)


def hoist(b, v, g, open_, reach=.80, y=-(Y - .24)):
    """A small swinging crane at the rear, right: 500 kg on an electric winch."""
    if v.hoist == "no" or not b.near:
        return
    d, z1 = g.L - .20, g.zi - .13
    drop = .14 + .38 * open_                                                                    # on the road the hook is wound up under the arm
    b.box("HOIST FOOT", "yellow_hose", (d - .11, d + .11), (y - .11, y + .11), (FLOOR, FLOOR + .014), .003)
    b.bolts([(d + p, y + q, FLOOR + .014) for p in (-.08, .08) for q in (-.08, .08)], "z", .012)
    b.pipe("HOIST COLUMN", "yellow_hose", [(d, y, FLOOR), (d, y, z1 - .14)], .045, 18)
    with b.move("hoist", (d, y, z1), "z", 190.0, 160.0 * open_):
        b.pipe("HOIST HEAD", "yellow_hose", [(d, y, z1 - .15), (d, y, z1 + .03)], .054, 18)
        b.beam("HOIST ARM", "yellow_hose", (d, y, z1 - .01), (d - reach, y, z1 - .01), .06, .08, .006)
        b.beam("HOIST BRACE", "yellow_hose", (d - .03, y, z1 - .13), (d - .34, y, z1 - .04), .03, .03, .004)
        b.box("HOIST WINCH", "box_red", (d - .62, d - .38), (y - .075, y + .075), (z1 - .19, z1 - .052), .02, 2)
        b.lathe("HOIST WHEEL", "steel", [(0, -.012), (.045, -.012), (.036, 0), (.045, .012), (0, .012)], (d - reach + .03, y, z1 - .055), "y", 16)
        b.pipe("HOIST ROPE", "wire_rope", [(d - reach - .012, y, z1 - .055), (d - reach - .012, y, z1 - drop)], .004, 6)
        b.lathe("HOOK BLOCK", "yellow_hose", [(0, .05), (.022, .04), (.026, -.04), (0, -.05)], (d - reach - .012, y, z1 - drop - .02), "z", 14)
        b.pipe("HOOK", "steel", [(d - reach - .012 + .032 * math.sin(t), y, z1 - drop - .115 - .032 * math.cos(t)) for t in np.linspace(-math.pi, 1.7, 14)], .0085, 8)


# --------------------------------------------------------------------------------------------- what stands in it: all look to +y, from d0 to d1, back at yb, front at yf
def bench(b, v, d0, d1, yb, yf, z0, z1):
    top, y0 = z0 + .90, max(yb, yf - .70)
    b.box("BENCH TOP", "wood", (d0, d1), (y0, yf), (top - .042, top), .006, 2)
    b.box("BENCH EDGE", "alu", (d0, d1), (yf - .003, yf + .004), (top - .044, top + .002), .002)
    w = min(.62, (d1 - d0) * .40)
    for k, a in enumerate((d0 + .01, d1 - .01 - w)):
        b.drawers(a, a + w, y0 + .02, yf - .03, z0, top - .045, (1, 1, 1.4, 1.4, 1.8) if k == 0 else (1, 1.5, 3.0), node="drawer" if k == 0 else "", now=.55 if v.doors == "open" else 0.0)
    if not b.near:
        return
    b.box("BENCH SHELF", "grey", (d0 + w + .01, d1 - w - .01), (y0 + .03, yf - .10), (z0 + .28, z0 + .30), 0)
    m = d0 + w + .03
    if d1 - w - .03 - m > .3:
        b.box("TOOL BOX", "box_red", (m, min(m + .50, d1 - w - .03)), (yf - .36, yf - .12), (z0 + .30, z0 + .50), .012)
        b.pipe("TOOL BOX GRIP", "black", [(m + .10, yf - .24, z0 + .50), (m + .10, yf - .24, z0 + .56), (m + .32, yf - .24, z0 + .56), (m + .32, yf - .24, z0 + .50)], .010, 6, bend=.02)
    vice(b, d0 + .30, yf - .10, top)
    # the wall behind it: a perforated board, spanners by size, hammer, pliers, a grinder on its hook
    t0, t1, zb = d0 + .02, d1 - .02, min(z1 - .30, top + .95)
    b.box("TOOL BOARD", "grey", (t0, t1), (y0, y0 + .012), (top + .10, zb), .003)
    for d in (t0 + .10, t1 - .13):
        b.box("BOARD POST", "galv", (d, d + .035), (y0 - .035, y0 - .001), (z0, zb), 0)
    for k in range(int((t1 - t0 - .2) / .058)):
        d = t0 + .10 + .058 * k
        if k < 11:
            h = .13 + .014 * k
            b.beam("SPANNER", "chrome", (d, y0 + .022, zb - .10), (d, y0 + .022, zb - .10 - h), .007, .014, 0)
            if b.close:
                for q in (0, h):
                    b.lathe("SPANNER", "chrome", [(.006, -.004), (.014, -.004), (.014, .004), (.006, .004), (.006, -.004)], (d, y0 + .022, zb - .10 - q), "y", 6)
        elif k % 2:
            b.pipe("SCREWDRIVER", ("box_red", "service_blue", "yellow_hose")[k % 3], [(d, y0 + .03, zb - .10), (d, y0 + .03, zb - .19)], .013, 8)
            b.pipe("SCREWDRIVER BLADE", "chrome", [(d, y0 + .03, zb - .19), (d, y0 + .03, zb - .33)], .0045, 6)
    if t1 - t0 > 1.15:
        q = t1 - .28
        b.pipe("GRINDER", "mark_green", [(q, y0 + .06, top + .20), (q, y0 + .06, top + .45)], .032, 12)
        b.lathe("GRINDER HEAD", "castiron", [(0, 0), (.036, 0), (.036, .07), (0, .07)], (q, y0 + .055, top + .485), "y", 14)
        b.lathe("GRINDING DISC", "black", [(0, 0), (.0625, 0), (.0625, .004), (0, .004)], (q, y0 + .128, top + .485), "y", 22)
    b.lathe("OIL CAN", "alu", [(0, 0), (.05, 0), (.05, .10), (.02, .14), (.006, .30), (0, .30)], (d1 - .22, yf - .35, top), "z", 14)
    for k in range(3):
        b.lathe("SPRAY CAN", ("service_blue", "yellow_hose", "plate_white")[k], [(0, 0), (.032, 0), (.032, .17), (.024, .185), (.018, .19), (.018, .21), (0, .21)], (d1 - .48 - .075 * k, y0 + .10, top), "z", 8)


def vice(b, d, y, z):
    b.box("VICE", "mark_blue", (d - .055, d + .055), (y - .17, y - .03), (z, z + .035), .010, 2)
    b.lathe("VICE", "mark_blue", [(0, 0), (.055, 0), (.050, .05), (0, .05)], (d, y - .10, z + .03), "z", 16)
    b.box("VICE", "mark_blue", (d - .042, d + .042), (y - .20, y - .06), (z + .07, z + .155), .014, 2)
    b.box("VICE JAW", "steel", (d - .052, d + .052), (y - .068, y - .056), (z + .115, z + .160), .003)
    b.box("VICE JAW", "steel", (d - .052, d + .052), (y - .022, y - .010), (z + .115, z + .160), .003)
    b.box("VICE", "mark_blue", (d - .045, d + .045), (y - .012, y + .045), (z + .07, z + .155), .014, 2)
    b.box("VICE SLIDE", "steel", (d - .026, d + .026), (y - .24, y + .02), (z + .080, z + .108), .003)
    b.pipe("VICE SCREW", "steel", [(d, y + .04, z + .092), (d, y + .115, z + .092)], .012, 10)
    b.pipe("VICE LEVER", "steel", [(d - .07, y + .10, z + .092), (d + .07, y + .10, z + .092)], .0055, 8)


def compressor(b, v, d0, d1, yb, yf, z0, z1):
    """A piston compressor on its bottle: cylinders with fins, the belt behind its guard, motor, gauges, reel of air hose over it."""
    y, z, r = yf - .30, z0 + .36, .215
    a, e = d0 + .06, d1 - .06
    b.lathe("AIR BOTTLE", "service_blue", [(0, a - .0), (r * .55, a + .012), (r * .86, a + .05), (r, a + .12), (r, e - .12), (r * .86, e - .05), (r * .55, e - .012), (0, e)], (0, y, z), (-1, 0, 0), 28, angle=50)
    if not b.near:
        return
    for d in (a + .17, e - .17):
        for s in (1, -1):
            b.beam("BOTTLE FOOT", "service_blue", (d, y + s * .10, z - .17), (d, y + s * .17, z0 + .02), .05, .008, 0)
            b.box("RUBBER FOOT", "rubber", (d - .035, d + .035), (y + s * .17 - .03, y + s * .17 + .03), (z0, z0 + .025), .005)
    zp = z + r + .02
    b.box("PUMP PLATE", "service_blue", (a + .18, e - .14), (y - .15, y + .15), (zp - .035, zp), .004)
    c = a + .38
    b.box("PUMP CASE", "castiron", (c - .10, c + .10), (y - .09, y + .09), (zp, zp + .16), .03, 2)
    for s in (-1, 1):
        R = turn("y", s * 24)
        n0 = len(b.out)
        b.lathe("CYLINDER", "alu", [(0, .0)] + [q for k in range(7 if b.close else 0) for q in ((.043, .02 + .018 * k), (.060, .022 + .018 * k), (.060, .027 + .018 * k), (.043, .029 + .018 * k))] + [(.052, .15), (.062, .155), (.062, .21), (0, .21)], (0, 0, 0), "z", 16)
        b.out[n0:] = [p.moved(R, (-c, y, zp + .12)) for p in b.out[n0:]]
    # the belt lies behind a guard of wire
    b.lathe("BELT WHEEL", "castiron", [(.10, .0), (.125, .0), (.125, .03), (.10, .03), (.10, .0)], (c, y + .115, zp + .10), "y", 28)
    b.box("BELT WHEEL", "castiron", (c - .11, c + .11), (y + .120, y + .138), (zp + .085, zp + .115), .004)
    m = e - .28
    b.pipe("MOTOR", "grey", [(m, y - .14, zp + .10), (m, y + .10, zp + .10)], .082, 20)
    for k in range(9 if b.close else 0):
        t = 2 * math.pi * k / 9
        b.box("MOTOR RIB", "grey", (m + .086 * math.cos(t) - .004, m + .086 * math.cos(t) + .004), (y - .12, y + .08), (zp + .10 + .086 * math.sin(t) - .004, zp + .10 + .086 * math.sin(t) + .004), 0)
    guard = [(c + .165 * math.cos(t), y + .155, zp + .10 + .155 * math.sin(t)) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, 9)] + [(m + .11 * math.cos(t), y + .155, zp + .10 + .10 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 9)]
    b.pipe("BELT GUARD", "black", [*guard, guard[0]], .007, 6)
    b.sheet("BELT GUARD", "black", [(p[0], p[2]) for p in guard], "side", y + .150, y + .154, holes=[circle(d, h, .009, 6) for d in np.arange(c - .12, m + .08, .030) for h in np.arange(zp + .03, zp + .20, .030)] if b.close else ())
    b.pipe("PRESSURE PIPE", "chrome", [(c + .08, y - .04, zp + .30), (c + .16, y - .06, zp + .26), (c + .20, y - .12, zp + .06), (c + .20, y - .12, zp - .03)], .009, 8, bend=.04)
    b.box("PRESSURE SWITCH", "black", (e - .16, e - .07), (y + .02, y + .10), (zp + .02, zp + .13), .010)
    b.dial((e - .115, y + .12, zp + .17), (0, 1, 0), .028, .6)
    b.tap((e + .01, y + .06, zp + .0), (0, 1, 0), .014, "box_red")
    if z1 - zp > .85:
        b.beam("REEL BRACKET", "alu", (d0 + .02, y - .10, zp + .70), (d1 - .02, y - .10, zp + .70), .05, .05, .004)
        for s in (d0 + .02, d1 - .02):
            b.beam("REEL BRACKET", "alu", (s, y - .10, z0), (s, y - .10, zp + .72), .045, .045, .004)
        for k, (hose, d) in enumerate((("service_blue", d0 + .32), ("yellow_hose", d0 + .62), ("rubber", d0 + .92))):
            if d + .1 < d1:
                b.hose_reel(d, y + .06, zp + .55 + .16, .19, hose=hose, out=.42)


def generator(b, v, d0, d1, yb, yf, z0, z1):
    """A generator set in its quiet hood: doors, louvres, the panel with its sockets behind a sunk frame, exhaust."""
    y0, zt = max(yb, yf - .66), z0 + .90
    a, e = d0 + .02, d1 - .02
    b.box("GENERATOR BASE", "black", (a, e), (y0, yf - .01), (z0, z0 + .09), .008)
    pan = rect(a + .06, z0 + .40, a + .46, z0 + .80, 0)
    b.sheet("GENERATOR HOOD", "plate_white", rounded(rect(a, z0 + .09, e, zt, 0), .02, 3), "side", y0, yf - .012, .008)
    if not b.near:
        return
    b.box("GENERATOR ROOF", "plate_white", (a - .008, e + .008), (y0 - .008, yf - .004), (zt - .012, zt + .018), .010, 2)
    f = yf - .012
    b.sheet("PANEL FRAME", "black", rounded(pan, .02, 3), "side", f - .001, f + .010, .003, holes=[rounded(rect(a + .075, z0 + .415, a + .445, z0 + .785, 0), .012, 3)])
    b.sheet("PANEL", "grey", rect(a + .07, z0 + .41, a + .45, z0 + .79, 0), "side", f - .001, f + .003)
    b.box("PANEL SCREEN", "gloss", (a + .10, a + .24), (f, f + .008), (z0 + .66, z0 + .75), .003)
    for k in range(4):
        b.box("FUSE", ("black", "black", "box_red", "yellow_hose")[k], (a + .28 + .036 * k, a + .306 + .036 * k), (f, f + .016), (z0 + .67, z0 + .74), .003)
    for k, (m, r) in enumerate((("box_red", .040), ("mark_blue", .032), ("mark_blue", .032))):
        b.lathe("SOCKET", m, [(0, .0), (r * 1.15, .0), (r * 1.15, .010), (r, .016), (r, .042), (r * .85, .046), (0, .046)], (a + .13 + .105 * k, f, z0 + .53), "y", 18)
    for p, q in ((a + .52, (a + e + .52) / 2 - .008), ((a + e + .52) / 2 + .008, e - .05)):
        if q - p > .15:
            b.sheet("GENERATOR DOOR", "plate_white", rounded(rect(p, z0 + .13, q, zt - .06, 0), .015, 3), "side", f - .001, f + .006, .003)
            b.latch(q - .07, f + .006, z0 + .55, True)
            for z in np.arange(z0 + .19, z0 + .42, .030 if b.close else .06):
                b.sheet("LOUVRE", "dark", [(p + .05, z), (q - .05, z), (q - .05, z + .012), (p + .05, z + .012)], "side", f + .005, f + .0068)
                b.sheet("LOUVRE LIP", "plate_white", [(f + .006, z + .010), (f + .017, z + .004), (f + .017, z + .007), (f + .006, z + .015)], "front", p + .048, q - .048) if b.close else None
    for z in np.arange(z0 + .15, z0 + .34, .030 if b.close else .06):
        b.sheet("LOUVRE", "dark", [(a + .08, z), (a + .44, z), (a + .44, z + .012), (a + .08, z + .012)], "side", f - .001, f + .001)
    b.warning(e - .10, f + .0062, zt - .14, size=.035)
    b.pipe("EXHAUST", "steel", [(e - .15, y0 + .15, zt), (e - .15, y0 + .15, zt + .20), (e - .15, y0 + .02, zt + .32)], .025, 12, bend=.08)
    # on it: cable reel and jerry cans
    b.lathe("CABLE REEL", "orange_plate", [(0, 0), (.13, 0), (.13, .012), (.07, .016), (.07, .10), (.13, .104), (.13, .116), (0, .116)], (a + .22, yf - .22, zt + .155), "y", 24)
    b.lathe("CABLE REEL CABLE", "sheath_orange", [(.06, .016), (.118, .016), (.118, .10), (.06, .10)], (a + .22, yf - .22, zt + .155), "y", 24)
    for k in range(2):
        jerry(b, a + .47 + .19 * k, yf - .28, zt + .018, "box_red" if k else "mark_green")


def jerry(b, d, y, z, mat="mark_green"):
    b.sheet("JERRY CAN", mat, rounded([(y - .17, z), (y + .17, z), (y + .17, z + .36), (y + .08, z + .44), (y - .17, z + .44)], .03, 2), "front", d - .075, d + .075, .015)
    for q in (-.045, 0, .045):
        b.pipe("JERRY CAN GRIP", mat, [(d + q, y - .12, z + .435), (d + q, y - .10, z + .47), (d + q, y + .02, z + .47), (d + q, y + .04, z + .435)], .008, -2 if b.close else 3)
    b.lathe("JERRY CAN CAP", "black", [(0, 0), (.028, 0), (.028, .03), (0, .03)], (d, y + .125, z + .40), (0, .7, .7), 7)


def bottles(b, v, d0, d1, yb, yf, z0, z1):
    """Oxygen and acetylene chained in a rack, a welding set beside them with its cables rolled up."""
    y = yf - .17
    b.box("BOTTLE RACK", "black", (d0, d0 + .56), (y - .15, y + .15), (z0, z0 + .03), .004)
    b.box("BOTTLE RACK", "black", (d0, d0 + .56), (y - .155, y - .145), (z0, z0 + 1.20), 0)
    for d in (d0, d0 + .545):
        b.box("BOTTLE RACK", "black", (d, d + .015), (y - .15, y + .02), (z0, z0 + 1.20), 0)
    for k, (m, cap, h) in enumerate((("grey", "plate_white", 1.42), ("grey", "box_red", 1.22))):
        b.bottle(d0 + .15 + .26 * k, y, z0 + .03, h, .112, m, cap)
    for z in (z0 + .42, z0 + .98):
        b.chain("BOTTLE CHAIN", "galv", (d0 + .01, y + .13, z), (d0 + .55, y + .13, z), .032, .004, .02)
    c = d0 + .80
    if c + .20 <= d1:
        b.box("WELDING SET", "box_red", (c - .15, c + .15), (y - .28, y + .12), (z0 + .30, z0 + .72), .018, 2)
        b.box("WELDING SET", "black", (c - .13, c + .13), (y + .115, y + .126), (z0 + .32, z0 + .70), .006)
        for q in (-.07, .07):
            b.lathe("WELDING SOCKET", "steel", [(0, 0), (.020, 0), (.020, .025), (.010, .025), (.010, .008), (0, .008)], (c + q, y + .126, z0 + .39), "y", 14)
        b.lathe("KNOB", "grey", [(0, 0), (.024, 0), (.020, .022), (0, .022)], (c, y + .126, z0 + .58), "y", 16)
        b.box("WELDING SHELF", "black", (c - .19, d1), (yb if y - yb < .5 else y - .40, y + .14), (z0 + .27, z0 + .295), .003)
        b.box("WELDING SHELF", "black", (c - .19, c - .16), (y - .30, y + .14), (z0, z0 + .27), .003)
        for k in range(5 if b.close else 1):
            b.pipe("WELDING CABLE", "rubber", [(c + (.15 + .006 * k) * math.cos(t), y + .06 + .012 * k, z0 + 1.03 + (.17 + .006 * k) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 22)], .008, 6)
        b.pipe("CABLE HOOK", "steel", [(c, y - .14, z0 + 1.20), (c, y + .14, z0 + 1.20), (c, y + .15, z0 + 1.24)], .010, 8)


def barrels(b, v, d0, d1, yb, yf, z0, z1):
    """Oil in 200 litre barrels, a pump on each, held in a rail with a strap, their reels on a bar over them."""
    n = max(1, int((d1 - d0) / .64))
    y, col = yf - .34, ("service_blue", "box_red", "yellow_hose", "grey")
    b.box("DRIP TRAY", "galv", (d0, d0 + .64 * n), (y - .33, y + .33), (z0, z0 + .012), 0)
    for a, e in (((d0, d0 + .64 * n), (y + .322, y + .330)), ((d0, d0 + .64 * n), (y - .330, y - .322)), ((d0, d0 + .008), (y - .33, y + .33)), ((d0 + .64 * n - .008, d0 + .64 * n), (y - .33, y + .33))):
        b.box("DRIP TRAY", "galv", a, e, (z0, z0 + .10), 0)
    for k in range(n):
        d = d0 + .32 + .64 * k
        b.barrel(d, y, z0 + .012, col[k % 4])
        if b.near:
            b.pipe("OIL PIPE", "steel", [(d, y + .07, z0 + 1.10), (d, y + .07, z0 + 1.32), (d, y - .22, z0 + 1.34)], .008, 6, bend=.05)
            b.hose_reel(d, y - .12, z0 + 1.62, .20, out=.50)
            b.gun(d + .17, y + .19, z0 + 1.16)
    if b.near:
        w = .64 * n
        b.pipe("BARREL RAIL", "galv", [(d0 + .01, y - .31, z0 + .66), (d0 + .01, y + .325, z0 + .66), (d0 + w - .01, y + .325, z0 + .66), (d0 + w - .01, y - .31, z0 + .66)], .016, 10, bend=.06)
        for d in (d0 + .02, d0 + w - .02):
            b.beam("REEL POST", "galv", (d, y - .30, z0), (d, y - .30, min(z1 - .06, z0 + 1.95)), .05, .05, .004)
        b.beam("REEL BAR", "galv", (d0 + .02, y - .30, z0 + 1.37), (d0 + w - .02, y - .30, z0 + 1.37), .05, .05, .004)
        b.beam("REEL BAR", "galv", (d0 + .02, y - .30, z0 + 1.90), (d0 + w - .02, y - .30, z0 + 1.90), .05, .05, .004) if z1 - z0 > 2.0 else None


def tank(b, v, d0, d1, yb, yf, z0, z1):
    """A tank of folded steel with rounded corners on its skids; on its front the pump, meter and gun, the hose in a coil."""
    y0, zt = max(yb, yf - .74), z0 + 1.32
    o = rounded(rect(d0 + .02, y0, d1 - .02, yf - .10, 0), .10, 6 if b.close else 2)
    b.sheet("OIL TANK", "grey", o, "top", z0 + .08, zt, .012)
    if not b.near:
        return
    f = yf - .10
    for z in (z0 + .36, z0 + .72, z0 + 1.08):
        b.pipe("TANK BEAD", "grey", [(d, y, z) for d, y in [*o, o[0]]], .009, 6)
    for d in (d0 + .14, d1 - .14):
        b.box("TANK SKID", "black", (d - .05, d + .05), (y0, f), (z0, z0 + .085), .004)
    for k in range(4):
        b.lathe("TANK CAP", "black" if k != 2 else "box_red", [(0, 0), (.045, 0), (.045, .025), (.038, .035), (0, .035)], (d0 + .14 + .15 * k, f - .18, zt), "z", 18)
    c = (d0 + d1) / 2
    b.sheet("PUMP PLATE", "black", rounded(rect(c - .20, zt - .52, c + .20, zt - .14, 0), .02, 3), "side", f - .002, f + .006, .002)
    b.box("FUEL METER", "box_red", (c - .16, c + .01), (f + .006, f + .10), (zt - .36, zt - .20), .012, 2)
    b.box("METER FACE", "black", (c - .145, c - .005), (f + .10, f + .104), (zt - .325, zt - .235), .003)
    for k in range(3 if b.close else 0):
        b.box("METER FACE", "plate_white", (c - .125 + .036 * k, c - .097 + .036 * k), (f + .104, f + .1055), (zt - .30, zt - .26), 0)
    b.pipe("FUEL PUMP", "castiron", [(c + .10, f + .05, zt - .42), (c + .10, f + .05, zt - .24)], .045, 16)
    b.pipe("FUEL PIPE", "steel", [(c + .10, f + .05, zt - .24), (c + .10, f + .05, zt + .07), (c + .10, f - .12, zt + .07), (c + .10, f - .12, zt)], .014, 10, bend=.05)
    b.pipe("FUEL GUN", "alu", [(d1 - .13, f + .06, zt - .42), (d1 - .13, f + .06, zt - .24), (d1 - .13, f + .10, zt - .17)], .019, 10, bend=.03)
    b.pipe("FUEL GUN SPOUT", "chrome", [(d1 - .13, f + .06, zt - .42), (d1 - .13, f + .03, zt - .56)], .011, 8)
    b.hose([(c - .16, f + .055, zt - .30), (c - .24, f + .08, zt - .50), (c - .19, f + .07, zt - .90), (c + .06, f + .07, zt - 1.08), (c + .22, f + .08, zt - .86), (c + .08, f + .09, zt - .66), (c - .13, f + .09, zt - .80), (c - .02, f + .10, zt - 1.02),
            (d1 - .16, f + .10, zt - .90), (d1 - .06, f + .10, zt - .50), (d1 - .11, f + .10, zt - .20)], .015, "rubber", 8, k=5)
    b.warning(d0 + .12, f + .001, zt - .80, size=.05)


def reels(b, v, d0, d1, yb, yf, z0, z1):
    """The oil bar: big reels over small ones, a gun with its meter under each, the drip tray with its row of names."""
    y0, top = yb, min(z1 - .28, z0 + 1.62)
    n = max(3, int((d1 - d0) / .27))
    w = (d1 - d0) / n
    for d in (d0 + .02, d1 - .02):
        b.beam("REEL FRAME", "black", (d, yf - .30, z0), (d, yf - .30, top + .22), .05, .05, .004)
    for z in (top - .245, z0 + .72):
        b.beam("REEL FRAME", "black", (d0, yf - .30, z), (d1, yf - .30, z), .05, .05, .004)
    for k in range(n):
        d = d0 + (k + .5) * w
        b.hose_reel(d, yf - .33, top, .205, hose=("yellow_hose" if k == 0 else "rubber"), out=top - z0 - .60)
        if k:
            b.hose_reel(d - w / 2, yf - .33, z0 + .93, .165, hose="mark_green" if k == n - 1 else "rubber", out=.28)
            b.gun(d - w / 2 - .01, yf - .33 + .165 * .98 + .08, z0 + .55)
        b.gun(d - .01, yf - .33 + .205 * .98 + .08, z0 + .50)                                     # on the end of its hose
        b.box("NAME PLATE", "plate_white", (d - .055, d + .055), (yf - .001, yf + .002), (z0 + .075, z0 + .105), 0)
    b.sheet("REEL TRAY", "black", [(yf - .32, z0 + .06), (yf, z0 + .04), (yf, z0 + .15), (yf - .012, z0 + .15), (yf - .03, z0 + .07), (yf - .30, z0 + .09), (yf - .32, z0 + .34)], "front", d0, d1)
    b.box("PUMP CASE", "grey", (d0 + .03, d1 - .03), (y0, yf - .34), (z0, z0 + .68), .010)


def shelves(b, v, d0, d1, yb, yf, z0, z1):
    """A rack of folded steel with four shelves of open bins, cans on the lowest."""
    y0, top = max(yb, yf - .48), min(z1 - .12, z0 + 1.80)
    for d in (d0 + .015, (d0 + d1) / 2, d1 - .015) if d1 - d0 > 1.6 else (d0 + .015, d1 - .015):
        for y in (y0 + .015, yf - .015):
            b.box("RACK POST", "galv", (d - .015, d + .015), (y - .015, y + .015), (z0, top), 0)
    hs = np.linspace(z0 + .10, top - .34, 4)
    for k, z in enumerate(hs):
        b.box("RACK SHELF", "galv", (d0, d1), (y0, yf), (z - .028, z), .003)
        if k == 0:
            for q in np.arange(d0 + .13, d1 - .12, .235) if b.near else ():
                b.lathe("OIL BUCKET", ("plate_white", "service_blue", "grey")[int(q * 7) % 3], [(0, 0), (.095, 0), (.110, .28), (.118, .285), (.118, .31), (0, .31)], (q, yf - .16, z), "z", 18)
        else:
            b.crates(d0 + .035, d1 - .035, y0 + .03, yf - .01, z, .19 if k < 3 else .23, k + 1, (("box_red", "box_red", "grey"), ("service_blue", "service_blue", "grey"))[k % 2])


def tyres(b, v, d0, d1, yb, yf, z0, z1):
    """New tyres standing in a rack, two rows where there is height, a bar in front of them."""
    R, wide = .49, .31
    y = yf - R - .02
    n = max(1, int((d1 - d0 - .06) / (wide + .015)))
    for row in range(2 if z1 - z0 > 4 * R + .16 else 1):
        z = z0 + .05 + row * (2 * R + .07)
        for k in range(n):
            b.tyre(d0 + .03 + (k + .5) * (d1 - d0 - .06) / n, y, z + R, R, wide, "x")
        for q in (y - .27, y + .27):
            b.pipe("TYRE RAIL", "galv", [(d0, q, z + R - math.sqrt(R * R - .27 ** 2) - .022), (d1, q, z + R - math.sqrt(R * R - .27 ** 2) - .022)], .022, 10)
        b.pipe("TYRE BAR", "galv", [(d0, yf, z + R), (d1, yf, z + R)], .016, 10)
        for d in (d0, d1):
            b.pipe("TYRE BAR", "galv", [(d, y - R, z + R), (d, yf, z + R)], .016, 8)
    for d in (d0, d1):
        for q in (y - .27, y + .27):
            b.beam("TYRE POST", "galv", (d, q, z0), (d, q, z0 + (4 * R + .20 if z1 - z0 > 4 * R + .16 else R + .06)), .05, .05, .004)


def press(b, v, d0, d1, yb, yf, z0, z1):
    """A tyre changer for lorries: the arm that grips the rim on its carriage, the tool arm, the pump; a jack and the impact wrench on its balancer."""
    y, a = yf - .42, d0 + .05
    red = "box_red"
    b.box("PRESS BASE", red, (a, d1 - .05), (y - .30, y + .10), (z0, z0 + .10), .010)
    for q in (-.20, 0.0) if b.near else ():
        b.pipe("PRESS RAIL", "chrome", [(a + .05, y + q, z0 + .16), (d1 - .10, y + q, z0 + .16)], .024, 12)
    b.box("PRESS COLUMN", red, (a + .05, a + .38), (y - .28, y + .02), (z0 + .10, z0 + .72), .02, 2)
    if not b.near:
        return
    with b.move("rim_clamp", (a + .22, y - .13, z0 + .60), "y", 360.0, 0.0):
        b.lathe("CLAMP HEAD", "castiron", [(0, 0), (.13, 0), (.13, .05), (.07, .07), (.07, .13), (0, .13)], (a + .38, y - .13, z0 + .60), (-1, 0, 0), 24)
        for k in range(4):
            t = math.pi / 4 + k * math.pi / 2
            p = lambda r, o=0.0: (a + .50 + o, y - .13 + r * math.cos(t), z0 + .60 + r * math.sin(t))                      # noqa: E731, B023
            b.beam("CLAMP JAW", "steel", p(.03), p(.20), .05, .035, .004)
            b.beam("CLAMP JAW", "steel", p(.19), p(.19, .10), .04, .03, .004)
    c = min(d1 - .22, a + .86)
    b.box("TOOL CARRIAGE", red, (c - .12, c + .12), (y - .26, y + .05), (z0 + .12, z0 + .28), .012, 2)
    b.beam("TOOL ARM", red, (c, y - .08, z0 + .26), (c, y - .08, z0 + 1.12), .09, .09, .010)
    b.beam("TOOL ARM", red, (c + .02, y - .08, z0 + 1.08), (c - .20, y - .08, z0 + 1.08), .07, .07, .010)
    b.lathe("PRESS DISC", "steel", [(0, 0), (.085, .0), (.105, .02), (.085, .035), (0, .035)], (c - .22, y - .08, z0 + 1.00), "z", 20)
    b.ram((c + .02, y + .06, z0 + .24), (c + .02, y + .02, z0 + .80), .026, .45, red)
    b.hose([(a + .30, y + .03, z0 + .30), (a + .45, y + .10, z0 + .14), (c - .15, y + .10, z0 + .14), (c - .02, y + .09, z0 + .26)], .010)
    b.push_buttons(a + .10, y + .035, z0 + .58, rows=2, box="black")
    # over it: the wrench on its balancer, a rail
    if z1 - z0 > 1.9:
        zr = z1 - .10
        b.beam("BALANCER RAIL", "yellow_hose", (d0, yf - .16, zr), (d1, yf - .16, zr), .05, .06, .004)
        q = d0 + .32
        b.lathe("BALANCER", "service_blue", [(0, 0), (.07, 0), (.075, .02), (.07, .05), (0, .05)], (q, yf - .185, zr - .13), "y", 22)
        b.pipe("BALANCER ROPE", "wire_rope", [(q, yf - .16, zr - .20), (q, yf - .16, zr - .52)], .003, 5)
        b.pipe("IMPACT WRENCH", "yellow_hose", [(q - .13, yf - .16, zr - .60), (q + .09, yf - .16, zr - .60)], .052, 16)
        b.pipe("WRENCH SOCKET", "steel", [(q + .09, yf - .16, zr - .60), (q + .20, yf - .16, zr - .60)], .024, 12)
        b.pipe("WRENCH GRIP", "black", [(q - .06, yf - .16, zr - .63), (q - .09, yf - .16, zr - .78)], .020, 10)
        b.hose([(q - .09, yf - .16, zr - .78), (q - .13, yf - .15, zr - .92), (q - .22, yf - .22, zr - .70), (q - .24, yf - .26, zr - .05)], .009, "service_blue")
    # a trolley jack before it
    j = (d0 + d1) / 2
    b.box("TROLLEY JACK", "service_blue", (j - .26, j + .26), (yf - .22, yf - .04), (z0 + .05, z0 + .14), .02, 2)
    b.lathe("JACK PLATE", "steel", [(0, 0), (.05, 0), (.06, .02), (0, .02)], (j - .18, yf - .13, z0 + .14), "z", 18)
    for d in (j - .20, j + .20):
        b.pipe("JACK WHEEL", "steel", [(d, yf - .24, z0 + .045), (d, yf - .02, z0 + .045)], .042, 14)
    b.pipe("JACK HANDLE", "steel", [(j + .24, yf - .13, z0 + .12), (j + .40, yf - .13, z0 + .72)], .014, 8)


WIDE.update({bench: (1.35, True), compressor: (1.15, False), generator: (1.15, False), bottles: (1.02, False), barrels: (1.30, False), tank: (.78, False), shelves: (.70, True), tyres: (.72, True), press: (1.25, False)})


# --------------------------------------------------------------------------------------------- what lies in a locker
def cell_drawers(b, v, d0, d1, yb, yf, z0, z1):
    b.drawers(d0, d1, yb, yf, z0, z0 + min(.62, (z1 - z0) * .66), (1, 1, 1.4, 1.8))
    b.crates(d0 + .01, d1 - .01, yb + .08, yf - .02, z0 + min(.62, (z1 - z0) * .66), .18, 2)


def cell_bins(b, v, d0, d1, yb, yf, z0, z1):
    n = max(2, round((z1 - z0) / .30))
    for k in range(n):
        z = z0 + (z1 - z0) * k / n
        b.box("LOCKER SHELF", "alu", (d0 - .01, d1 + .01), (yb, yf), (z - .003, z), 0) if k else None
        b.crates(d0, d1, yb + .04, yf - .02, z, min(.20, (z1 - z0) / n - .06), k + 1)


def cell_reels(b, v, d0, d1, yb, yf, z0, z1):
    R = min(.17, (z1 - z0) * .24)
    n = min(3, max(1, int((d1 - d0) / .22)))
    b.beam("REEL BAR", "galv", (d0 - .01, yf - .285, z1 - 2 * R - .19), (d1 + .01, yf - .285, z1 - 2 * R - .19), .04, .04, .003)
    for k in range(n):
        d = d0 + (d1 - d0) * (k + .5) / n
        z = z1 - R - .115
        out = z - z0 - .38
        b.hose_reel(d, yf - .285, z, R, .075, hose=("rubber", "service_blue", "yellow_hose")[k % 3], out=max(.11, out))
        if out > .11:
            b.gun(d - .01, yf - .285 + R * .98 + .08, z0 + .28)
    b.box("DRIP TRAY", "galv", (d0, d1), (yb + .05, yf - .01), (z0, z0 + .05), .004)


def cell_tools(b, v, d0, d1, yb, yf, z0, z1):
    b.box("TOOL BOARD", "grey", (d0, d1), (yb, yb + .012), (z0 + .25, z1 - .02), 0)
    for k in range(int((d1 - d0 - .10) / .065)):
        d, h = d0 + .07 + .065 * k, .14 + .016 * k
        b.beam("SPANNER", "chrome", (d, yb + .024, z1 - .09), (d, yb + .024, z1 - .09 - h), .008, .016, 0)
    for k in range(int((d1 - d0) / .30)):
        q = d0 + .15 + .30 * k
        if k % 2:
            b.box("CHAIN HOIST", "yellow_hose", (q - .08, q + .08), (yf - .30, yf - .12), (z0, z0 + .18), .03, 2)
        else:
            b.box("TOOL CASE", ("box_red", "service_blue")[k % 4 // 2], (q - .13, q + .13), (yb + .06, yf - .04), (z0, z0 + .13), .010, 1)
            b.box("TOOL CASE", "black", (q - .13, q + .13), (yb + .06, yf - .04), (z0 + .135, z0 + .24), .010, 1)


def cell_cans(b, v, d0, d1, yb, yf, z0, z1):
    n = max(1, int((d1 - d0) / .20))
    for k in range(n):
        jerry(b, d0 + (d1 - d0) * (k + .5) / n, (yb + yf) / 2, z0, ("mark_green", "box_red", "service_blue", "grey")[k % 4])
    z = z0 + .58
    if z1 - z > .25:
        b.box("LOCKER SHELF", "alu", (d0 - .01, d1 + .01), (yb, yf), (z - .003, z), 0)
        for k in range(int((d1 - d0) / .11)):
            b.lathe("SPRAY CAN", ("service_blue", "yellow_hose", "plate_white", "box_red")[k % 4], [(0, 0), (.036, 0), (.036, .19), (.024, .21), (.018, .215), (.018, .235), (0, .235)], (d0 + .06 + .11 * k, yf - .08 - .06 * (k % 2), z), "z", 6)


CELLS = (cell_drawers, cell_reels, cell_bins, cell_tools, cell_cans)


# --------------------------------------------------------------------------------------------- what it says of itself
def floors(v):
    return [floor(FLOOR, .10, v.length - .10, 1.24 if v.style in ("lockers", "shutters") else 1.60, rails_strong(.1, v.length, 1.5), 1.0)]


def high(v):
    zt = FLOOR + (v.height or 2.15) + .055
    return zt + max(.36 if v.roof == "rack" else .18, .245 if v.mast == "yes" else 0)


FLOORS = {"workshop": floors}
O = Option
READY = (
    Ready("white_orange", "White with orange edges", {"scheme": "line", "c1": "RAL 9016", "c2": "RAL 2009", "frame": "RAL 7021"}),
    Ready("yellow_grey", "Yellow, grey frame", {"scheme": "one", "c1": "RAL 1003", "c2": "RAL 7016", "frame": "RAL 7016"}, {"frame": "chassis"}),
    Ready("blue_white", "Blue cab, white body", {"scheme": "cab", "c1": "RAL 5005", "c2": "RAL 9010", "frame": "RAL 7021"}),
    Ready("red_white", "Red and white", {"scheme": "cab", "c1": "RAL 3020", "c2": "RAL 9016", "frame": "RAL 9005"}, {"panels": "smooth"}),
    Ready("green", "Green, works department", {"scheme": "line", "c1": "RAL 6018", "c2": "RAL 9016", "frame": "RAL 7021"}),
    Ready("dark", "Dark grey", {"scheme": "one", "c1": "RAL 7016", "c2": "RAL 9006", "frame": "RAL 9005"}, {"panels": "smooth"}),
)
MODULE = Body("workshop", "Workshop and service", make, weight=0, version=2, length=(3.4, 7.0, .05, 4.8), high=high, width=lambda v: 2.50, usual=REAR, gives=("closed", "service"), least=lambda v: 2.0,
              fields=(Field("style", "Made as", (O("lockers", "Lockers on both sides", 6), O("room", "Workshop to stand in", 4), O("shutters", "Lockers with shutters", 3), O("flaps", "Sides that open, flap and step", 6))),
                      Field("fitted", "Fitted out for", (O("machines", "Repairs: bench, compressor, generator", 6), O("oil", "Oil and grease: barrels, reels, tank", 4), O("tyres", "Tyres: changer, rack, jack", 3))),
                      Number("height", "Height inside", 1.9, 2.4, .05),
                      Field("frame", "Its frame", (O("alu", "Aluminium", 6), O("body", "The body's colour", 3), O("chassis", "The truck frame's colour", 2))),
                      Field("panels", "Flaps made of", (O("planks", "Planks", 5), O("smooth", "Smooth panels", 4))),
                      Field("roof", "On the roof", (O("rack", "Rack with a ladder", 6), O("bare", "Nothing", 4))),
                      Field("mast", "Light mast", (O("no", "None", 6), O("yes", "Yes, up at work", 2))),
                      Field("awning", "Awning", (O("no", "None", 6), O("yes", "On the left", 2))),
                      Field("hoist", "Swinging hoist", (O("no", "None", 5), O("yes", "At the rear, 500 kg", 3))),
                      Field("used", "Oil and mud", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2))),
                      Field("doors", "Doors", (O("shut", "Shut", 9), O("open", "Open", 0)))),
              standing=lambda v: v.doors == "open", mass=lambda v: 1.0 + .45 * v.bed + {"machines": .0, "oil": .5, "tyres": .3}[v.fitted], asks=("bed", "frame_z"), ready=READY)
