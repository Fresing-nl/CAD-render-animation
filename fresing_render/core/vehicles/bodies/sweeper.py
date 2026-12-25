"""Road sweeper: hopper with its sloping lid, water tank and fan ahead of it, brushes and suction nozzles between the axles (task 0883i)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import SUB, Shop, math, np, rounded


def make(v):
    b, L = Shop(v), v.length
    W, F = 2.42, 1.35                                                    # the engine and water room in front, then the hopper
    now = -50.0 if v.pose == "tipped" else 0.0
    zt = 2.10
    b.subframe()
    y = W / 2
    # ---- front: fan room with louvres, the water tank as a shoulder over it
    for s in (1, -1):
        b.lockers("FAN ROOM", "body", .04, F - .04, SUB + .02, 1.36, y, .50, 1, s, v.doors == "open", "fan_door", hinge="front")
        if b.near:
            for z in np.arange(.55, 1.12, .055 if b.close else .11):        # louvres on the door
                b.sheet("LOUVRE", "body", [(.24, z), (F - .24, z), (F - .24, z + .030), (.24, z + .030)], "side", s * (y - .004), s * (y + .012), .004) if v.doors != "open" else None
    b.box("FAN ROOM BACK", "interior", (F - .06, F - .04), (-y + .02, y - .02), (SUB + .02, 1.34), 0)
    b.sheet("WATER TANK", "body", rounded([(.02, 1.38), (F - .03, 1.38), (F - .03, zt + .02), (.24, zt + .02), (.02, zt - .24)], [.02, .02, .05, .10, .10], 5 if b.close else 2), "side", -y + .01, y - .01, .025)
    b.lathe("WATER CAP", "black", [(0, .06), (.12, .06), (.13, .03), (.13, -.02), (0, -.02)], (.65, .55, zt + .02), "z", 20)
    if b.near:
        b.lathe("FAN OUTLET", "black", [(.20, .10), (.23, .10), (.23, -.03), (.20, -.03)], (.70, -.45, zt + .02), "z", 24)
        b.lathe("FAN GRID", "dark", [(0, .02), (.20, .02), (.20, 0), (0, 0)], (.70, -.45, zt + .03), "z", 16)
        for q in np.linspace(-.16, .16, 7):
            b.pipe("FAN GUARD", "steel", [(.70 + q, -.45 - math.sqrt(.041 - q * q), zt + .115), (.70 + q, -.45 + math.sqrt(.041 - q * q), zt + .115)], .005, 5)
        b.lathe("FAN", "castiron", [(0, -.14), (.30, -.14), (.33, -.10), (.33, .10), (.30, .14), (0, .14)], (.70, .0, .75), "y", 28)
    # ---- the hopper: five panes of plate with frames, tips to the rear; its rear door hangs from the top
    piv = (L - .38, 0, SUB + .16)
    a, c = F, L - .06
    side = [(a, SUB + .12), (c - .28, SUB + .12), (c, SUB + .62), (c - .10, zt - .18), (c - .42, zt), (a + .12, zt), (a, zt - .10)]
    if v.style == "sloping":
        side = [(a, SUB + .12), (c - .28, SUB + .12), (c, SUB + .62), (c - .04, SUB + 1.02), (c - .72, zt), (a + .12, zt), (a, zt - .10)]
    rr = [.03, .05, .05, .06, .10, .06, .06]
    n = 5 if b.close else 2
    with b.move("hopper", piv, "y", -50.0, now):
        b.sheet("HOPPER", "body", rounded(side, rr, n), "side", -y + .04, y - .04, .012)
        for s in (1, -1):                                                 # a frame round the side pane, ribs inside it
            m = np.array(side).mean(0)
            inner = [tuple(np.asarray(p) + (m - p) / np.linalg.norm(m - p) * .16) for p in side]
            b.sheet("HOPPER FRAME", "body", rounded(side, rr, n), "side", s * (y - .041), s * y, .008 if b.close else 0, holes=[rounded(inner, .05, n)])
            for d in np.linspace(a + .75, c - .85, 3 if L > 4.2 else 2) if b.near else ():
                b.beam("HOPPER RIB", "body", (d, s * (y - .022), SUB + .24), (d, s * (y - .022), zt - .13), .034, .06)
            b.box("SPLASH RUBBER", "rubber", (a + .1, c - .4), (s * (y - .03), s * (y - .015)), (SUB - .04, SUB + .14), 0)
        slope = np.array(side[3:5], float) if v.style == "sloping" else np.array(side[2:4], float)
        with b.move("rear_door", (float(side[4][0]), 0, zt), "y", 80.0, 70.0 if now else 0.0):
            p, q = np.array(side[2], float), np.array(side[3], float)
            for k, (p, q) in enumerate(((np.array(side[2]), np.array(side[3])), (np.array(side[3]), np.array(side[4])))):
                u = (q - p) / np.linalg.norm(q - p)
                o = np.array([u[1], -u[0]])
                if o[0] < 0:
                    o = -o
                p, q = p + u * .03, q - u * .03
                b.sheet("REAR DOOR", "body", [tuple(p + o * .004), tuple(q + o * .004), tuple(q + o * .045), tuple(p + o * .045)], "side", -y + .05, y - .05, .006)
                if b.near:
                    for yy in (-.55, 0, .55):
                        b.sheet("REAR DOOR RIB", "body", [tuple(p + u * .06 + o * .045), tuple(q - u * .06 + o * .045), tuple(q - u * .10 + o * .080), tuple(p + u * .10 + o * .080)], "side", yy - .03, yy + .03)
                del k
        del slope
        for s in (1, -1):
            b.ram((c - 1.15, s * .8, zt + .03), (c - .30 if v.style != "sloping" else c - .62, s * .8, zt + .06), .028, .5)
        if b.near:                                                        # the hand hose for leaves lies on the roof
            b.pipe("LEAF HOSE", "rubber", [(a + .30, -.35, zt + .11), (c - 1.35, -.35, zt + .11), (c - .75, -.10, zt + .11), (c - 1.35, .15, zt + .11), (a + .5, .15, zt + .11)], .10, 14, bend=.30)
            for d in (a + .5, c - 1.4):
                b.box("HOSE CRADLE", "galv", (d - .02, d + .02), (-.52, .32), (zt, zt + .025), 0)
    for s in (1, -1):
        b.lathe("HOPPER HINGE", "steel", [(0, -.07), (.05, -.07), (.05, .07), (0, .07)], (piv[0], s * .52, piv[2]), "y", 14)
        b.sheet("HINGE PLATE", "chassis", [(piv[0] - .2, SUB - .10), (piv[0] + .2, SUB - .10), (piv[0] + .08, piv[2] + .07), (piv[0] - .08, piv[2] + .07)], "side", s * .60 - .01, s * .60 + .01)
    t = math.radians(now)
    q = np.array([-(a + .5) + piv[0], SUB + .16 - piv[2]])
    b.ram((a + 1.35, 0, SUB - .02), (piv[0] - (q[0] * math.cos(t) + q[1] * math.sin(t)), 0, piv[2] - q[0] * math.sin(t) + q[1] * math.cos(t)), .07, .55 if now else .15) if now else None
    # ---- the wide brush across, ahead of the rear axle; nozzles and channel brushes are things on the frame's sides (side_things.py)
    g = -.985                                                             # the road
    lift = 0.0 if v.pose == "sweeping" else .20
    dw = 1.22
    b.pipe("WIDE BRUSH", "dark", [(dw + .10, -.50, g + .20 + lift), (dw - .05, .50, g + .20 + lift)], .20, 24)
    b.pipe("WIDE BRUSH SHAFT", "steel", [(dw + .11, -.54, g + .20 + lift), (dw - .06, .54, g + .20 + lift)], .035, 12)
    if b.near:
        for k in range(16 if b.close else 8):                             # its bristles in rows
            e = 2 * math.pi * k / (16 if b.close else 8)
            o = (.205 * math.cos(e), .205 * math.sin(e))
            b.pipe("BRUSH ROW", "yellow_hose" if k % 2 else "black", [(dw + .10 + o[0], -.49, g + .20 + lift + o[1]), (dw - .05 + o[0], .49, g + .20 + lift + o[1])], .016, 5)
    # ---- the rear: beam, lamps up high, arrow lamps, boards
    b.box("REAR BEAM", "body", (L - .26, L - .16), (-1.2, 1.2), (-.06, SUB + .06), .012)
    b.tape_rear(L - .159, .3, 1.15, .02)
    b.side_markers(y + .002, SUB + .20 if not now else SUB + .06, .5, .9) if now else b.side_markers(y + .002, SUB + .20, .30, c - .55)
    b.beacon(.55, .95, zt + .02, "body_beacon", both=True)
    if not now:
        b.end_lamps(side[4][0] + .02, y - .12, zt - .06, None)
        b.boxes = [((c - a, W, zt - SUB - .1), (-(a + c) / 2, 0, (zt + SUB) / 2)), ((F, W, zt - SUB), (-F / 2, 0, (zt + SUB) / 2))]
        b.logo = [(s, -(a + c - .3) / 2, (zt + SUB) / 2 + .1, .55 * (c - a), .6, y - .035) for s in (1, -1)]
    return b.done(1)


MODULE = Body("sweeper", "Road sweeper", make, weight=0, length=(4.2, 6.0, .05, 5.2), high=lambda v: 2.10 + .23, width=lambda v: 2.45, usual={"rear": ("lamps", "underrun"), "left": ("sweep_gear",), "right": ("sweep_gear",)}, gives=("closed", "sweeps"), least=lambda v: 4.0,
              fields=(Field("style", "Hopper", (Option("sloping", "Sloping rear", 6), Option("upright", "Upright rear", 4))), Field("pose", "Stands", (Option("road", "On the road", 9), Option("sweeping", "Sweeping", 0), Option("tipped", "Hopper tipped", 0))), Field("doors", "Doors", (Option("shut", "Shut", 9), Option("open", "Open", 0)))),
              mass=lambda v: 2.6 + .5 * v.bed, asks=("bed",))
