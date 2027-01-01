"""Command vehicle (task 0894d): a closed body with a room to lead from – desks with screens behind the windows, a door with steps on the right, an awning, a mast and a
dish on the roof, lockers below.

Sizes, photographs and rules: ``tasks/0894/REF-special.md``; how it is drawn: ``_fire.py``. 7 to 9 m long, 2.5 m wide, 3.3 m high, six to eight seats."""
from __future__ import annotations

from ..parts import tagged
from ..spec import Field, Number, Option
from ..truck_frame import Body
from ._fire_fittings import rod
from ._fire import ASKS, SIGNS, W, YES, Fire, _edge, math, np, plan, ready, rect, rounded, skin
from ...lamps import Lamp

O = Option
FLOOR = .30
SILL, HEAD = 1.02, 1.72                                            # the windows' lower and upper edge
DOOR = (.55, 1.42)


def shape(v):
    g = plan(v, 0.0, front=.02, wide=1.5)
    g.wall = max(.12, g.sill - .060)                               # the walls' lower edge
    return g


def windows(g):
    """The windows' places along one side: (from, to) metres behind the front."""
    a, e = .50, g.L - .85
    n = max(2, round((e - a) / 1.45))
    w = (e - a) / n
    return [(a + w * k + .12, a + w * (k + 1) - .12) for k in range(n)]


def make(v):
    b, g = Fire(v), shape(v)
    b.keep = ("WALL", "WINDOW", "FLAP", "WHEEL ARCH", "CORNER POST", "ROOF EDGE", "REAR PANEL", "LADDER", "LADDER RUNG", "HATCHED REAR", "ROOM DOOR", "AWNING CASE", "SHUTTER") if v.near else ()
    b.open = v.door == "open" or bool(v.awning)
    if b.close:
        b.subframe(.06, g.L - .20, mat="chassis")
    walls(b, v, g)
    room(b, v, g)
    b.rear(g, v.back == "open", v.hatch, v.climb == "yes", False, v.blue == "yes", v.bar == "yes")
    b.fixed_markers(g)
    on_roof(b, v, g)
    return b.finish(g)


def walls(b, v, g):
    T, w, z0 = g.T, W, g.wall
    n = 4 if b.close else 1
    for s in (1, -1):
        n0, h0 = len(b.out), dict(b.doors)
        ws = [q for q in windows(g) if s > 0 or q[0] > DOOR[1] + .05 or not b.near]
        holes = [rounded(rect(a, SILL, e, HEAD, 0), .07, n) for a, e in ws] if b.near else []
        if s < 0:
            holes.append(rounded(rect(DOOR[0], z0 + .02, DOOR[1], T - .20, 0), .06, n))
        b.sheet("WALL", "body", rect(.02, z0, g.end, T - .035, 0), "side", w - .045, w - .002, holes=holes)
        b.sheet("ROOF EDGE", "body", _edge(w + .004, T, 5 if b.close else 2 if b.near else 0), "front", .02, g.end)
        if b.near:
            b.on("GUTTER", "alu", (.05, g.end - .02), (-.01, .012), (T - .072, T - .052), w, r=.003)
            b.on("RUB RAIL", "alu", (.02, g.end), (-.01, .012), (z0 - .004, z0 + .030), w, r=.004)
        if b.near:                                                  # what one sees of the wall from inside
            b.sheet("ROOM LINING", "light_grey", rect(.05, FLOOR, g.L - .95, T - .10, 0), "side", w - .062, w - .050, holes=holes)
        for a, e in ws:
            if b.near:
                b.sheet("WINDOW FRAME", "frit", rounded(rect(a - .035, SILL - .035, e + .035, HEAD + .035, 0), .09, n), "side", w - .003, w + .004, holes=[rounded(rect(a + .012, SILL + .012, e - .012, HEAD - .012, 0), .06, n)])
                b.sheet("WINDOW", "glass", rounded(rect(a, SILL, e, HEAD, 0), .07, n), "side", w - .012, w - .006)
                b.on("WINDOW BAR", "frit", (a + .01, e - .01), (-.004, .004), (HEAD - .24, HEAD - .222), w, r=0)
                if b.close:
                    b.on("BLIND", "light_grey", (a - .02, e + .02), (-.075, -.055), (HEAD - .05, HEAD + .05), w, r=.01)
            else:
                b.on("WINDOW", "frit", (a, e), (-.001, .003), (SILL, HEAD), w, r=0)
        if b.near:                                                  # the generator breathes here; the socket for power from outside; joints between the plates
            b.on("LOUVRE FRAME", "alu", (.09, .43), (-.004, .006), (z0 + .16, z0 + .50), w, r=.003)
            for k in range(8 if b.close else 4):
                p = .30 / (8 if b.close else 4)
                b.on("LOUVRE", "black", (.115, .405), (.004, .009), (z0 + .185 + p * k, z0 + .185 + p * (k + .55)), w, r=0)
            if s > 0:
                b.on("POWER SOCKET", "mark_blue", (.20, .32), (-.004, .030), (z0 + .585, z0 + .70), w, r=.010, seg=2)
            for d in (.465, g.end - .20):
                b.on("PANEL JOINT", "black", (d, d + .004), (-.004, .0005), (z0 + .03, T - .08), w, r=0)
        if s < 0:
            door(b, v, g, z0, T, n)
        b.arch(g)
        steps = (DOOR[0] - .10, DOOR[1] + .10)
        lows = []
        for q in (q for q in g.bays if q.d[1] <= g.wheel[0] + 1e-6 or q.d[0] >= g.wheel[1] - 1e-6):
            d0, d1 = q.d
            if s < 0 and d0 < steps[1] and d1 > steps[0]:
                for x0, x1 in ((d0, steps[0]), (steps[1], d1)):
                    if x1 - x0 > .30:
                        lows.append((x0, x1))
                    elif x1 - x0 > .02:
                        b.on("SIDE PANEL", "body", (x0, x1), (-.03, -.002), (g.low, z0), w, r=.004)
            else:
                lows.append((d0, d1))
        for k, (d0, d1) in enumerate(lows):
            last = d1 > g.wheel[1] + .3 and k == len(lows) - 1
            b.flap(f"flap_{k + 1}.{'L' if s > 0 else 'R'}", d0, d1, g.low, z0 - .008, w, .20 if last else 0.0, v.flaps == "down" and s > 0, False, w - .60)
        if s < 0:
            entry(b, v, g, steps, z0)
            b.flip(n0, h0)
    b.sheet("WALL", "body", rounded(rect(-w + .004, z0, w - .004, T - .004, 0), .05, n), "front", .0, .03)
    b.box("ROOF DECK", "light_grey", (.02, g.L - .03), (-w + .05, w - .05), (T - .03, T + .006), 0)
    b.box("ROOF INSIDE", "light_grey", (.04, g.L - .95), (-w + .05, w - .05), (T - .10, T - .09), 0)


def door(b, v, g, z0, T, n):
    """The door on the right (drawn on the left, turned over with its side): hinged in front, a window, a grip."""
    a, e = DOOR
    w, z1 = W, T - .20
    on = v.door == "open"
    if b.near:
        b.sheet("DOOR FRAME", "alu", rounded(rect(a - .02, z0, e + .02, z1 + .02, 0), .07, n), "side", w - .05, w + .002, holes=[rounded(rect(a + .012, z0 + .03, e - .012, z1 - .012, 0), .05, n)])
    if b.close:
        b.sheet("DOOR SEAL", "rubber", rounded(rect(a + .010, z0 + .026, e - .010, z1 - .010, 0), .052, n),
                "side", w - .046, w + .002, holes=[rounded(rect(a + .025, z0 + .042, e - .025, z1 - .024, 0), .042, n)])
        for h in (z0 + .21, z1 - .20):
            b.box("HINGE LEAF", "steel", (a - .045, a + .02), (w, w + .012), (h - .06, h + .06), .003)
            rod(b, "DOOR PIN", "stainless", [(a + .02, w + .014, h - .079), (a + .02, w + .014, h + .079)], .012)
        for h in (.38, 1.33):
            b.box("RAIL FOOT", "black", (e + .018, e + .082), (w - .01, w + .007), (h - .052, h + .052), .008)
            b.bolts([(e + .05, w + .007, h + t) for t in (-.034, .034)], r=.007)
    with b.move("room_door.R", (a + .02, w + .014, 1.0), "z", -105.0, -105.0 if on else 0.0):
        if b.close:
            for h in (z0 + .21, z1 - .20):
                b.box("HINGE LEAF", "steel", (a + .02, a + .112), (w + .003, w + .013), (h - .036, h + .036), .004)
                rod(b, "DOOR KNUCKLE", "alu", [(a + .02, w + .014, h - .04), (a + .02, w + .014, h + .04)], .017)
                b.bolts([(a + .086, w + .013, h + t) for t in (-.017, .017)], r=.007)
            b.pipe("DOOR PULL", "black", [(e - .10, w - .04, .75), (e - .10, w - .114, .75),
                                         (e - .10, w - .114, .99), (e - .10, w - .04, .99)], .016, 7, bend=.035)
        win = rounded(rect(a + .14, SILL, e - .14, HEAD, 0), .06, n)
        b.sheet("ROOM DOOR", "body", rounded(rect(a + .016, z0 + .034, e - .016, z1 - .016, 0), .05, n), "side", w - .042, w + .004, .003, holes=[win] if b.near else [])
        if b.near:
            b.sheet("WINDOW FRAME", "frit", rounded(rect(a + .11, SILL - .03, e - .11, HEAD + .03, 0), .08, n), "side", w + .003, w + .008, holes=[rounded(rect(a + .152, SILL + .012, e - .152, HEAD - .012, 0), .05, n)])
            b.sheet("WINDOW", "glass", win, "side", w - .010, w - .004)
            b.box("DOOR HANDLE", "black", (e - .12, e - .06), (w + .004, w + .034), (.80, .96), .012, 2)
            b.box("DOOR LINING", "interior", (a + .06, e - .06), (w - .06, w - .042), (z0 + .10, SILL - .08), .01)
        else:
            b.on("WINDOW", "frit", (a + .14, e - .14), (.003, .006), (SILL, HEAD), w, r=0)
    if b.near:
        b.pipe("GRAB RAIL", "yellow_hose", [(e + .05, w - .01, .38), (e + .05, w + .05, .41), (e + .05, w + .05, 1.30), (e + .05, w - .01, 1.33)], .015, 8, bend=.03)


def entry(b, v, g, steps, z0):
    """The steps to the door: in a drawer below it, drawn out when it stands open."""
    a, e = steps
    w, on = W, v.door == "open"
    b.box("LOCKER WALL", "alu", (a, a + .012), (w - .78, w - .03), (g.low, z0), 0), b.box("LOCKER WALL", "alu", (e - .012, e), (w - .78, w - .03), (g.low, z0), 0)
    ground = -(v.frame_z or .95)
    z = min(z0 - .03, FLOOR - .26)                                  # the first step: a stair's height below the room's floor
    n = 4
    with b.move("entry_steps.R", ((a + e) / 2, w - .02, z - .06), "slide", (0.0, .78, 0.0), 1.0 if on else 0.0):
        for k in range(n):                                          # the treads lie in the drawer; let down they hang one below the other
            y0 = w - .76 + .175 * k
            drop = (z - ground - .20) * k / (n - 1)
            with b.move(f"tread_{k + 1}.R", ((a + e) / 2, y0, z), "slide", (0.0, 0.0, -max(.05, drop)), 1.0 if on else 0.0):
                if k == n - 1:
                    b.box("STEP DRAWER", "body", (a + .006, e - .006), (w - .03, w - .003), (z - .16, z + .01), .006)
                b.box("STEP", "alu", (a + .05, e - .05), (y0, y0 + .205), (z - .020, z), .004)
                if b.near:
                    b.chequer((a + .07, e - .07), (y0 + .01, y0 + .195), z, pitch=.055)
                    b.box("STEP EDGE", "yellow_hose", (a + .05, e - .05), (y0 + .197, y0 + .209), (z - .022, z + .002), .003)
                if b.near and on:
                    for d in (a + .055, e - .055):
                        if k:
                            previous = max(.05, (z - ground - .20) * (k - 1) / (n - 1))
                            b.beam("STEP CHEEK", "alu", (d, y0 + .10, z - .012), (d, y0 - .075, z + drop - previous - .012), .018, .059, .003)
                        if b.close:
                            rod(b, "TREAD PIN", "steel", [(d - .025, y0 + .10, z - .012), (d + .025, y0 + .10, z - .012)], .013, 8)
                            if not k:
                                b.beam("STEP SLIDE", "steel", (d, w - .87, z + .04), (d, y0 + .10, z - .01), .036, .045, .003)
    if z0 - z > .03:
        b.on("SIDE PANEL", "body", (a + .006, e - .006), (-.028, -.004), (z + .018, z0 - .008), w, r=.004)
    b.on("SIDE PANEL", "body", (a + .006, e - .006), (-.028, -.004), (g.low, z - .168), w, r=.004)


def room(b, v, g):
    """The room behind the windows: floor, desks with screens on the left, chairs, a table with benches at the front, a wall of screens at the rear."""
    if not b.near:
        return
    w, z, T = W - .05, FLOOR, g.T - .10
    back = g.L - .95
    b.box("ROOM FLOOR", "light_grey", (.04, back), (-w, w), (z - .03, z), 0)
    b.box("ROOM WALL", "light_grey", (back, back + .03), (-w, w), (z, T), 0)
    b.box("ROOM WALL", "light_grey", (.034, .046), (-w, w), (z, T), 0)
    b.box("ROOM LAMP", "white_lamp", (.4, back - .3), (-.06, .06), (T - .012, T), .003)
    b.box("SCREEN", "black", (back - .05, back - .002), (-.62, .62), (z + .85, z + 1.55), .012)
    b.box("SCREEN FACE", "glass", (back - .053, back - .050), (-.60, .60), (z + .87, z + 1.53), 0)
    if v.desk == "desks":
        d0 = .35
        b.box("DESK", "plywood", (d0, back - .55), (w - .62, w - .01), (z + .70, z + .735), .008, 1)
        b.box("DESK BACK", "light_grey", (d0, back - .55), (w - .03, w - .01), (z, z + .70), 0)
        n = max(2, round((back - .55 - d0) / 1.05))
        for k in range(n):
            c = d0 + (back - .55 - d0) * (k + .5) / n
            for q in (-.17, .17):
                b.box("SCREEN", "black", (c + q - .155, c + q + .155), (w - .22, w - .195), (z + .84, z + 1.04), .006)
                b.box("SCREEN FACE", "mark_blue", (c + q - .147, c + q + .147), (w - .2215, w - .2195), (z + .848, z + 1.032), 0)
                b.box("SCREEN FOOT", "black", (c + q - .06, c + q + .06), (w - .24, w - .14), (z + .735, z + .85), .004)
            b.box("KEYBOARD", "black", (c - .20, c + .20), (w - .50, w - .36), (z + .735, z + .755), .004)
            b.box("TELEPHONE", "red_hose" if k == 0 else "black", (c + .30, c + .42), (w - .42, w - .24), (z + .735, z + .78), .01)
            _chair(b, c, w - .92, z)
    else:
        for d in (.62, back - 1.0):
            b.box("TABLE", "plywood", (d + .25, d + .85), (w - 1.15, w - .02), (z + .70, z + .735), .01)
            b.pipe("TABLE FOOT", "steel", [(d + .55, w - .8, z), (d + .55, w - .8, z + .70)], .035, 8)
            for s, x in ((1, d), (-1, d + 1.10)):
                b.box("BENCH", "seat", tuple(sorted((x, x + .42 * s if s > 0 else x + .42 * s))), (w - 1.10, w - .04), (z + .30, z + .46), .04, 2)
                b.box("BENCH BACK", "seat", tuple(sorted((x - .02 * s, x - .12 * s))), (w - 1.10, w - .04), (z + .40, z + 1.0), .04, 2)
    # the other side: cupboards behind the door, a board to write on
    if back - 2.0 > .5:
        b.box("CUPBOARD", "plywood", (1.62, back - .06), (-w + .01, -w + .42), (z, z + .70), .008)
        n = max(2, round((back - 1.7) / .55))
        for k in range(n + 1):
            x = 1.63 + (back - 1.71) * k / n
            b.box("CUPBOARD GAP", "black", (x - .003, x + .003), (-w + .42, -w + .4225), (z + .04, z + .68), 0)


def _chair(b, d, y, z):
    b.box("CHAIR", "seat", (d - .23, d + .23), (y - .22, y + .22), (z + .42, z + .50), .04, 2)
    b.box("CHAIR BACK", "seat", (d - .21, d + .21), (y - .27, y - .20), (z + .55, z + 1.10), .03, 2)
    b.pipe("CHAIR POST", "black", [(d, y, z + .06), (d, y, z + .43)], .028, 8)
    for a in range(5) if b.close else ():
        t = a * 2 * math.pi / 5
        b.pipe("CHAIR FOOT", "black", [(d, y, z + .09), (d + .25 * math.cos(t), y + .25 * math.sin(t), z + .035)], .016, 6)


def on_roof(b, v, g):
    z = g.T + .006
    if v.cooler == "yes":
        c = 1.05
        o = rounded([(c - .52, z), (c + .52, z), (c + .47, z + .20), (c - .38, z + .20)], .03, 3 if b.close else 1)
        b.sheet("COOLING UNIT", "plate_white", o, "side", -.45, .45, .02 if b.close else .01)
        for k in range(7 if b.close else 0):
            b.box("LOUVRE", "black", (c - .30 + .09 * k, c - .26 + .09 * k), (-.451, .451), (z + .05, z + .15), 0)
    if v.dish == "yes":
        d = g.L * .52
        b.lathe("DISH FOOT", "light_grey", [(0, 0), (.26, 0), (.24, .05), (.10, .08), (0, .08)], (d, -.42, z), "z", 20)
        with b.move("dish_turn", (d, -.42, z), "z", 360.0, 0.0):
            with b.move("dish_raise", (d, -.42, z + .11), "y", -80.0, -55.0 if v.mast == "up" else 0.0):
                b.lathe("DISH", "plate_white", [(0, .010), (.20, .025), (.36, .070), (.42, .105), (.42, .095), (.36, .058), (.20, .013), (0, 0)], (d - .06, -.42, z + .10), "z", 30)
                b.pipe("DISH ARM", "light_grey", [(d + .34, -.42, z + .17), (d + .16, -.42, z + .30), (d - .04, -.42, z + .315)], .018, 8, bend=.05)
                b.box("DISH HEAD", "light_grey", (d - .10, d - .01), (-.47, -.37), (z + .255, z + .335), .01)
    if v.aerials == "yes":
        for k, (d, y) in enumerate(((.30, .80), (.30, -.80), (g.L * .70, .80), (g.L * .70, -.85))):
            b.lathe("AERIAL FOOT", "black", [(0, 0), (.035, 0), (.028, .04), (0, .05)], (d, y, z), "z", 10)
            b.pipe("AERIAL", "black", [(d, y, z + .03), (d, y, z + .24 + .02 * (k % 2))], .0055, 5)
    if v.mast != "none":
        b.mast(g.L - .42, .18, g, 1.0 if v.mast == "up" else 0.0, high=5.2, heads=4)
    if v.dome == "yes":                                             # the officer in charge is here (United Kingdom): red and white squares
        d, y, n = .62, .55, 8 if b.near else 4
        r, h = .085, .20
        b.lathe("COMMAND DOME", "black", [(0, 0), (r + .012, 0), (r + .012, .022), (0, .022)], (d, y, z), "z", 20 if b.close else 8)
        for k in range(n):
            for row in range(2 if b.near else 1):
                a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                m = 3 if b.close else 2
                q0, q1 = z + .022 + h * row / (2 if b.near else 1) * .85, z + .022 + h * (row + 1) / (2 if b.near else 1) * .85
                G = np.array([[(-(d + r * math.cos(t)), y + r * math.sin(t), q) for t in np.linspace(a0, a1, m)] for q in (q0, q1)])
                N = np.array([[(-math.cos(t), math.sin(t), 0.0) for t in np.linspace(a0, a1, m)]] * 2)
                p = skin("COMMAND DOME", "lens_red" if (k + row) % 2 else "lens_white", G, N)
                b.add(tagged(p, "command_dome", "face"))
        b.lathe("COMMAND DOME", "black", [(0, .012), (r * .7, .010), (r, 0), (0, 0)], (d, y, z + .022 + h * .85), "z", 16 if b.close else 8)
        b.lamps.append(Lamp("command_dome", "beacon", (-d, y, z + .11), (1.0, 0.0, 0.0), 2 * r, h * .85))
    if v.awning_fit == "yes":
        b.awning(.30, g.end - .55, -(W + .022), g.T - .065, float(v.awning or 0.0))


def high(v):
    return 2.106 + max(.03, .20 if v.cooler == "yes" else 0, .29 if v.climb == "yes" else 0, .35 if v.dish == "yes" else 0, .26 if v.aerials == "yes" else 0, .19 if v.mast == "low" else 0, .21 if v.dome == "yes" else 0)


def letters(v):
    g = shape(v)
    return [["side", -(g.L - .30), -(DOOR[1] + .15), g.waist + .30 if g.waist + .30 > g.wall + .08 else g.wall + .08, SILL - .07, W - .002]]


def check(v, lay):
    if v.awning and v.awning_fit == "no":
        return (("There is no awning to draw out", ("body_awning", "body_awning_fit")),)
    if lay is not None and v.wheels:
        g = shape(v)
        if g.wheel[0] < DOOR[1] + .12:
            return (("The rear wheels stand where the door's steps are", ("body_length", "wheelbase", "overhang", "axles")),)
        if g.end - g.wheel[1] < .30:
            return ((f"Behind the rear wheels {max(0, g.end - g.wheel[1]):.2f} m are left: no room for the rear locker", ("body_length", "wheelbase", "overhang", "axles")),)
    return ()


READY = (
    ready("german", "German: red, a white line", "fire_line", "RAL 3000", "RAL 9010", works="RAL 3000", low="", name="FEUERWEHR", hatch="yellow"),
    ready("german_white", "German: white, a day-glow red line", "fire_line", "RAL 9010", "RAL 3024", works="RAL 3024", low="", name="FEUERWEHR", hatch="yellow"),
    ready("dutch", "Dutch: red with blue and white stripes", "fire_slant", "RAL 3000", "RAL 9010", works="RAL 3000", low="", name="BRANDWEER", hatch="blue"),
    ready("british", "British: red with yellow squares", "rescue", "RAL 3020", "RAL 1026", works="RAL 3020", low="", name="FIRE", hatch="yellow", dome="yes"),
    ready("white_blue", "White and blue: disaster relief", "rescue", "RAL 9010", "RAL 5002", works="RAL 9010", low="", name="RESCUE", hatch="white"),
    ready("plain", "All red, no marks", "one", "RAL 3000", works="RAL 3000", low="", hatch="none"),
)
MODULE = Body("fire_command", "Command vehicle", make, weight=0, version=2, length=(4.4, 7.4, .05, 5.9), high=high, needs=(("-4_axles", "A truck of the fire service stands on two or three axles"),), gives=("closed", "low_tail", "emergency"), least=lambda v: 1.5,
              fields=(Field("desk", "The room", (O("desks", "Desks with screens", 6), O("table", "Two tables with benches", 4))),
                      Field("door", "Door and steps", (O("shut", "Shut", 9), O("open", "Open, steps let down", 0))),
                      Field("awning_fit", "Awning on the right", YES), Number("awning", "It is drawn out", 0, 2.6, .1, "m", True),
                      Field("mast", "Mast at the rear", (O("low", "Folded down", 7), O("up", "Up", 0), O("none", "None", 2))),
                      Field("dish", "Dish on the roof", YES), Field("cooler", "Cooling unit on the roof", YES), Field("aerials", "Aerials", YES),
                      Field("dome", "Red and white dome: the officer in charge is here", (O("no", "No", 7), O("yes", "Yes", 1))),
                      Field("back", "Rear shutter", (O("shut", "Shut", 9), O("open", "Open", 0))), Field("flaps", "Lockers below on the left", (O("up", "Shut", 9), O("down", "Folded down", 0))),
                      Field("climb", "Ladder at the rear", YES), *(f for f in SIGNS if f.id not in ("marks", "scene"))),
              usual={"left": (), "right": (), "roof": ("blue_bar",), "front": ("blue_grille",)}, check=check, mass=lambda v: 2.6 + .35 * v.bed, asks=(*ASKS, "bed"), letters=letters, ready=READY,
              beside=lambda v: ((0.0, 99.0),), standing=lambda v: v.mast == "up" or bool(v.awning) or v.door == "open", painted={"works": "Frames and wheel arches"})
