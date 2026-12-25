"""Workshop and service truck: a closed body with lockers outside or a room to work in, awning, compressor, bench, roof rack (task 0883i)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Number, Option
from ._special import REAR, SUB, Shop, floor, np, rails_strong, rounded
from .recovery import tools

FLOOR = SUB + .10


def make(v):
    b, L, H = Shop(v), v.length, v.height or 2.15
    W, y = 2.50, 1.25
    zt = FLOOR + H
    room = v.style == "room"
    open_ = v.doors == "open"
    n = 5 if b.close else 2
    b.subframe()
    b.box("FLOOR", "plywood", (.04, L - .05), (-y + .04, y - .04), (FLOOR - .03, FLOOR), 0)
    for d in np.arange(.3, L - .1, .6) if b.near else ():
        b.box("CROSS BEARER", "chassis", (d - .025, d + .025), (-y + .04, y - .04), (SUB, FLOOR - .03), 0)
    b.box("SILL", "alu", (.0, L), (y - .06, y), (SUB - .04, FLOOR + .06), .010, both=True)
    b.box("ROOF", "body", (.03, L - .03), (-y + .05, y - .05), (zt - .05, zt - .008), 0)
    # the edge profiles: rounded corners all round, standing proud of the walls
    for z in ((zt - .10, zt),):
        b.box("ROOF RAIL", "alu", (.0, L), (y - .10, y), z, .035, 2, both=True)
        b.box("ROOF RAIL", "alu", (.0, .10), (-y + .03, y - .03), z, .035, 2)
        b.box("ROOF RAIL", "alu", (L - .08, L), (-y + .03, y - .03), z, .03, 2)
    for d in ((.0, .10), (L - .10, L)):
        b.box("CORNER POST", "alu", d, (y - .10, y), (SUB, zt - .04), .035, 2, both=True)
    b.box("FRONT WALL", "body", (.012, .045), (-y + .08, y - .08), (FLOOR, zt - .08), 0)
    b.box("INNER WALL", "plate_white", (.05, .06), (-y + .08, y - .08), (FLOOR, zt - .08), 0)
    a, e = .11, L - .11
    if room:
        # ---- the left side: wall, window, a door with steps; the right side lifts as an awning
        dw = min(.95, .3 * L)                                              # the door's width
        s0 = e - dw - .20
        win = rounded([(a + .55, FLOOR + 1.02), (s0 - .45, FLOOR + 1.02), (s0 - .45, FLOOR + 1.62), (a + .55, FLOOR + 1.62)], .06, n)
        o = [(a, FLOOR + .04), (s0, FLOOR + .04), (s0, zt - .09), (a, zt - .09)]
        b.sheet("BODY WALL", "body", o, "side", y - .045, y - .014, holes=[win])
        b.sheet("WINDOW FRAME", "black", rounded([(a + .52, FLOOR + .99), (s0 - .42, FLOOR + .99), (s0 - .42, FLOOR + 1.65), (a + .52, FLOOR + 1.65)], .08, n), "side", y - .018, y - .006, .003, holes=[win])
        b.sheet("WINDOW", "glass", win, "side", y - .036, y - .030)
        if b.near:
            for d in np.linspace(a + .02, s0, max(3, round(L / 1.1))):
                b.box("WALL JOINT", "alu", (d - .018, d + .018), (y - .016, y - .004), (FLOOR + .05, zt - .10), 0) if not a + .5 < d < s0 - .4 else None
        b.box("DOOR FRAME", "alu", (s0, s0 + .05), (y - .06, y - .004), (FLOOR, zt - .09), .008)
        b.box("DOOR FRAME", "alu", (s0 + dw + .06, s0 + dw + .11), (y - .06, y - .004), (FLOOR, zt - .09), .008)
        b.box("BODY WALL", "body", (s0 + dw + .10, e), (y - .045, y - .014), (FLOOR + .04, zt - .09), 0)
        with b.move("side_door", (s0 + .058, y - .012, 1.2), "z", -160.0, -150.0 if open_ else 0.0):
            b.leaf("SIDE DOOR", "body", s0 + .056, s0 + dw + .054, FLOOR + .02, zt - .12, y - .006, .035, "mid", .07, .03)
        for k, zz in enumerate((-.62, -.32)) if v.doors != "x" else ():
            b.grating((s0 + .10, s0 + dw), (y - .34 + .0 * k, y - .06), zz, mat="galv") if open_ else None
        for q in (s0 + .10, s0 + dw - .02) if open_ else ():
            b.beam("STEP SIDE", "galv", (q, y - .10, SUB - .02), (q, y - .10, -.66), .012, .20, 0)
        # the big flap
        hinge = (0.5 * (a + e), -(y - .012), zt - .12)
        with b.move("side_flap", hinge, "x", -95.0, -88.0 if open_ else 0.0):
            b.box("SIDE FLAP", "body", (a + .008, e - .008), (-(y - .006), -(y - .044)), (FLOOR + .95, zt - .125), .010)
            b.box("FLAP FIELD", "alu", (a + .06, e - .06), (-(y - .002), -(y - .010)), (FLOOR + 1.0, FLOOR + 1.04), .003)
            for d in (a + .35, e - .35):
                b.box("FLAP CATCH", "steel", (d - .05, d + .05), (-(y + .006), -(y - .008)), (FLOOR + .98, FLOOR + 1.06), .005)
        with b.move("low_flap", (hinge[0], -(y - .012), FLOOR + .05), "x", 95.0, 90.0 if open_ else 0.0):
            b.box("LOW FLAP", "body", (a + .008, e - .008), (-(y - .006), -(y - .044)), (FLOOR + .06, FLOOR + .942), .010)
        if open_ and b.near:
            for d in (a + .10, e - .10):
                b.pipe("GAS SPRING", "steel", [(d, -(y - .06), zt - .62), (d, -(y + .55), zt - .13)], .012, 8)
                b.pipe("FLAP CHAIN", "galv", [(d, -(y - .06), FLOOR + .75), (d, -(y + .82), FLOOR + .05)], .006, 5)
        # ---- inside: a bench along the left wall, drawers, vice, pillar drill, board with tools, lamps
        if b.near:
            bz = FLOOR + .90
            b.box("BENCH TOP", "wood", (a + .10, s0 - .12), (y - .72, y - .08), (bz - .05, bz), .008)
            m = max(2, round((s0 - a) / .75))
            w = (s0 - a - .30) / m
            for k in range(m):
                d0 = a + .14 + k * w
                b.box("CABINET", "grey", (d0, d0 + w - .03), (y - .68, y - .10), (FLOOR, bz - .06), 0)
                for q in range(4):
                    z = FLOOR + .06 + q * .19
                    b.box("DRAWER", "red_hose", (d0 + .02, d0 + w - .05), (y - .70, y - .68), (z, z + .175), .006)
                    b.box("DRAWER GRIP", "alu", (d0 + .08, d0 + w - .11), (y - .712, y - .70), (z + .135, z + .150), 0)
            b.box("VICE", "castiron", (a + .35, a + .53), (y - .74, y - .46), (bz, bz + .13), .02)
            b.box("VICE JAW", "steel", (a + .35, a + .53), (y - .80, y - .75), (bz + .04, bz + .15), .008)
            b.box("DRILL FOOT", "castiron", (s0 - .60, s0 - .32), (y - .56, y - .22), (bz, bz + .05), .012)
            b.pipe("DRILL COLUMN", "steel", [(s0 - .46, y - .26, bz), (s0 - .46, y - .26, bz + .80)], .035, 12)
            b.box("DRILL HEAD", "mark_green", (s0 - .56, s0 - .36), (y - .62, y - .18), (bz + .56, bz + .80), .04, 2)
            b.box("TOOL BOARD", "grey", (s0 - .40, s0 - .10), (y - .06, y - .05), (bz + .15, bz + .75), 0)
            for k in range(6):
                b.box("SPANNER", "steel", (s0 - .38 + k * .045, s0 - .36 + k * .045), (y - .07, y - .06), (bz + .30, bz + .52 + .02 * k), 0)
            b.box("SHELF FRAME", "galv", (.07, .45), (-y + .40, y - .85), (FLOOR + 1.25, FLOOR + 1.28), 0)
            b.lathe("COMPRESSOR TANK", "body", [(0, -.42), (.12, -.40), (.18, -.34), (.18, .34), (.12, .40), (0, .42)], (.34, -.20, FLOOR + .28), "y", 22)
            b.box("COMPRESSOR", "castiron", (.24, .46), (-.42, -.10), (FLOOR + .46, FLOOR + .74), .03, 2)
            b.lathe("BELT GUARD", "black", [(0, 0), (.17, 0), (.17, .06), (0, .06)], (.35, .02, FLOOR + .62), "y", 20)
            for d in np.linspace(.7, L - .7, 2 if L < 5 else 3):
                b.box("ROOM LAMP", "white_lamp", (d - .30, d + .30), (-.06, .06), (zt - .075, zt - .055), 0)
        # rear: two doors
        rear_doors(b, L, y, FLOOR + .02, zt - .10, open_)
    else:
        # ---- lockers from floor to roof on both sides, an alley between them behind the rear doors
        zl = FLOOR + 1.02
        for s in (1, -1):
            b.lockers("LOCKER", "body", a - .02, e + .02, FLOOR + .06, zl, y - .006, .52, None, s, open_, "low_locker", inside=tools)
            b.lockers("LOCKER", "body", a - .02, e + .02, zl + .01, zt - .095, y - .006, .46, None, s, open_, "top_locker", inside=tools, shut="flap" if v.style == "lockers" else "roller")
        rear_doors(b, L, y, FLOOR + .02, zt - .10, open_)
        if b.near:
            for d in np.linspace(.7, L - .7, 2):
                b.box("ROOM LAMP", "white_lamp", (d - .30, d + .30), (-.06, .06), (zt - .075, zt - .055), 0)
    # ---- the roof: rack with a ladder and pipes, a hatch, the awning's roll at the right
    if v.roof == "rack":
        z = zt
        for d in np.linspace(.45, L - .45, max(3, round(L / 1.1))):
            b.beam("RACK BAR", "alu", (d, -1.05, z + .13), (d, 1.05, z + .13), .05, .035)
            b.box("RACK FOOT", "alu", (d - .03, d + .03), (1.02, 1.08), (z - .005, z + .14), 0, both=True)
        b.pipe("RACK RAIL", "alu", [(.40, 1.05, z + .17), (L - .40, 1.05, z + .17)], .018, 8, both=True)
        for q in (.42, .78):
            b.box("LADDER ON THE ROOF", "alu", (.6, L - .5), (q - .015, q + .015), (z + .15, z + .22), .004)
        for d in np.arange(.80, L - .6, .28) if b.near else ():
            b.pipe("LADDER RUNG", "alu", [(d, .42, z + .185), (d, .78, z + .185)], .014, 6)
        b.pipe("PIPE TUBE", "orange_plate", [(.55, -.62, z + .24), (L - .55, -.62, z + .24)], .09, 18)
        for d in (.55, L - .55):
            b.lathe("TUBE LID", "black", [(0, -.03), (.097, -.03), (.097, .03), (0, .03)], (d, -.62, z + .24), "x", 18)
        b.ladder(L + .035, .62, .10, zt + .10, .34, off=-.02) if False else None
    b.lathe("ROOF VENT", "black", [(0, .07), (.15, .07), (.17, .04), (.17, .0), (0, 0)], (.75, -.10, zt - .01), "z", 18)
    b.side_markers(y + .001, SUB + .02)
    b.tape(.3, L - .3, y + .001, FLOOR + .045, .02)
    b.end_lamps(L - .0 + .01, y - .22, zt - .055, .005)
    b.beacon(.22, .95, zt, "body_beacon", both=True)
    b.work_lamp(L + .0 - .02, .35, zt + .10, "rear_work")
    b.boxes = [((L, W, H), (-L / 2, 0, FLOOR + H / 2))]
    b.logo = [(1, -L / 2, FLOOR + .55 * H, .5 * L, .5, y - .003), (-1, -L / 2, FLOOR + .55 * H, .5 * L, .5, y - .003)]
    return b.done(1)


def rear_doors(b, L, y, z0, z1, open_):
    """Two doors with their gap, rubber between them, hinges and lock bars; behind them the room."""
    for s in (1, -1):
        w = y - .105
        with b.move("rear_door" + (".L" if s > 0 else ".R"), (L - .012, s * w, 1.2), "z", s * 250.0, s * (165.0 if open_ else 0.0)):
            o = rounded([(s * .008, z0), (s * (w - .006), z0), (s * (w - .006), z1), (s * .008, z1)], .02, 3)
            b.sheet("REAR DOOR", "body", o, "front", L - .050, L - .014, .004 if b.close else 0)
            if b.near:
                b.sheet("DOOR FIELD", "body", rounded([(s * .10, z0 + .10), (s * (w - .10), z0 + .10), (s * (w - .10), z1 - .10), (s * .10, z1 - .10)], .05, 4), "front", L - .015, L - .006, .003)
                b.pipe("LOCK BAR", "steel", [(L + .006, s * .16, z0 + .02), (L + .006, s * .16, z1 - .02)], .013, 8)
                for z in (z0 + .06, 1.05, z1 - .06):
                    b.box("BAR GUIDE", "steel", (L - .008, L + .022), (s * .16 - .03, s * .16 + .03), (z - .025, z + .025), .004)
                b.beam("BAR LEVER", "steel", (L + .022, s * .16, .92), (L + .022, s * .42, .92), .012, .03)
                for z in (z0 + .25, .5 * (z0 + z1), z1 - .25):
                    b.box("DOOR HINGE", "steel", (L - .012, L + .004), (min(s * (w - .10), s * (w + .05)), max(s * (w - .10), s * (w + .05))), (z - .03, z + .03), .004)
                    b.pipe("HINGE PIN", "steel", [(L + .002, s * w, z - .045), (L + .002, s * w, z + .045)], .011, 8)
    b.box("DOOR SEAL", "rubber", (L - .052, L - .030), (-.008, .008), (z0, z1), 0) if not open_ else None


def floors(v):
    return [floor(FLOOR, .10, v.length - .10, 1.40 if v.style != "room" else 1.55, rails_strong(.1, v.length, 1.5), 1.0)]


FLOORS = {"workshop": floors}
MODULE = Body("workshop", "Workshop and service", make, weight=3, length=(3.4, 7.0, .05, 4.8), high=lambda v: FLOOR + (v.height or 2.15) + (.35 if v.roof == "rack" else .18), width=lambda v: 2.52, usual=REAR, gives=("closed", "service"), least=lambda v: 2.0,
              fields=(Field("style", "Made as", (Option("lockers", "Lockers on both sides", 6), Option("room", "Workshop to stand in", 4), Option("shutters", "Lockers with shutters", 3))), Number("height", "Height inside", 1.9, 2.4, .05),
                      Field("roof", "On the roof", (Option("rack", "Rack with a ladder", 6), Option("bare", "Nothing", 4))), Field("doors", "Doors", (Option("shut", "Shut", 9), Option("open", "Open", 0)))),
              mass=lambda v: 1.0 + .45 * v.bed, asks=("bed",))
