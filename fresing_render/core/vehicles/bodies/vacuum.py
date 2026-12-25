"""Vacuum and sewer truck: a round tank that tips with a hydraulic rear door, the suction hose on its boom, the high-pressure reel, pump and lockers (task 0883i)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import BARE, SUB, Door, Shop, circle, math, np

R = 1.00


def make(v):
    b, L = Shop(v), v.length
    sewer = v.style == "sewer"
    n = v.pick(72, 40, 14)
    zc = SUB + .22 + R
    a, c = 1.05, L - .36                                                 # the pump room is ahead of the tank
    now = -35.0 if v.pose == "work" else 0.0
    ring = lambda r=R: np.asarray(circle(0, zc, r, n))                     # noqa: E731
    piv = (L - .75, 0, SUB + .11)
    b.subframe()
    with b.move("tank", piv, "y", -35.0, now):
        b.shell("VACUUM TANK", "body", [(a, ring()), (c - .02, ring())], .02, .24)
        for d in np.linspace(a, c - .10, max(4, round((c - a) / .75))) if b.near else ():       # stiffening rings of channel
            b.hoop("TANK RING", "body", d, ring(), .045, .07)
        for s in (1, -1):
            b.box("TANK SOLE", "body", (a + .1, c - .1), (s * .46 - .05, s * .46 + .05), (SUB + .02, SUB + .15), .008)
            b.box("TANK FOOT", "body", (a + .3, a + .7), (s * .46 - .012, s * .46 + .012), (SUB + .1, SUB + .55), 0)
        for d in np.linspace(a + .3, c - .3, 4 if b.near else 2):
            low = sorted((y, z) for y, z in circle(0, zc, R + .002, 160) if z < zc - .5 and abs(y) < .75)
            b.sheet("TANK SADDLE", "body", [(-.52, SUB + .13), (.52, SUB + .13), (.75, low[-1][1]), *low[::-1][::3], (-.75, low[0][1])], "front", d - .02, d + .02)
        # the rear door on its two hinges at the top, a ring of claws round it
        with b.move("rear_door", (c + .02, 0, zc + R + .06), "y", 85.0, -now * 2.2 if now else 0.0):
            b.shell("REAR DOOR", "body", [(c + .012, ring(R + .045)), (c + .06, ring(R + .045))], .24, 0)
            b.lathe("DOOR GLASS", "glass", [(0, .02), (.11, .02), (.11, -.05), (0, -.05)][::1], (c + .27, .40, zc + .25), "x", 18)
            b.lathe("GLASS RING", "steel", [(.10, .035), (.15, .035), (.15, -.06), (.10, -.06)], (c + .27, .40, zc + .25), "x", 20)
            for y, z, r in ((0, zc - .62, .075), (-.42, zc - .40, .055)):
                b.pipe("DOOR OUTLET", "body", [(c + .10, y, z), (c + .32, y, z)], r, 16)
                b.flange((c + .32, y, z), "x", r * 1.5, .03)
                b.valve((c + .24, y, z), "x", r * .9, "steel")
            for s in (1, -1):
                b.sheet("DOOR ARM", "body", [(c + .02, zc + R - .15), (c + .12, zc + R - .18), (c + .16, zc + R + .02), (c + .06, zc + R + .12), (c - .02, zc + R + .10)], "side", s * .38 - .02, s * .38 + .02)
        for q in range(10) if b.near else ():
            t = 2 * math.pi * (q + .5) / 10
            y, z = (R + .07) * math.cos(t), zc + (R + .07) * math.sin(t)
            b.box("DOOR CLAW", "steel", (c - .05, c + .08), (y - .035, y + .035), (z - .035, z + .035), .008)
        for s in (1, -1):
            b.ram((c - 1.0, s * .38, zc + R + .02), (c - .02, s * .38, zc + R + .13), .035, .5)
        # on top: walkway, lids, the level float, the big hose boom
        z = zc + R + .05
        b.grating((a + .2, c - 1.15), (.40, .74), z)
        b.manhole(a + .85, zc + R + .02, .26, 0, "steel", False, "lid_1")
        b.lathe("FLOAT DOME", "body", [(0, .30), (.14, .28), (.17, .22), (.17, -.05), (0, -.05)], (a + .30, 0, zc + R), "z", 20)
        b.pipe("AIR PIPE", "body", [(a + .30, 0, zc + R + .24), (a + .02, 0, zc + R + .24), (a - .12, 0, zc + R - .10), (a - .12, .0, zc + .1)], .065, 14, bend=.18)
        with b.move("top_rail", ((a + c) / 2, .72, z), "x", 90.0, 83.0):
            b.handrail([(a + .25, .72), (c - 1.2, .72)], z, 1.0, "galv")
        # the suction boom: a slewing post, the arm, the hose in its curved guide
        dp, zp = a + 1.55, zc + R
        b.lathe("BOOM POST", "body", [(0, 0), (.20, 0), (.20, .05), (.13, .07), (.13, .24), (0, .24)], (dp, 0, zp - .02), "z", 24)
        with b.move("suction_boom", (dp, 0, zp + .24), "z", 270.0, 0.0):
            tip = (min(c + .10, dp + 3.0), 0, zp + .32)
            b.beam("BOOM", "body", (dp - .10, 0, zp + .30), tip, .14, .16, .02)
            b.beam("BOOM INNER", "galv", (tip[0] - .1, 0, tip[2]), (tip[0] + .16, 0, tip[2]), .10, .12)
            b.ram((dp + .10, 0, zp + .18), (dp + .75, 0, zp + .26), .04, .4)
            g = [(dp - .05, .16, zp + .10), (dp + .25, .16, zp + .36), (dp + 1.2, .16, zp + .42), (tip[0] - .2, .16, zp + .42), (tip[0] + .10, .13, zp + .32), (tip[0] + .22, .08, zp - .10), (tip[0] + .20, .05, zp - .62)]
            b.pipe("SUCTION HOSE", "rubber", g, .080, 16, spline=10 if b.close else 5 if b.near else 0)
            for d in np.linspace(dp + .5, tip[0] - .15, 3) if b.near else ():
                b.lathe("HOSE CRADLE", "body", [(.083, -.03), (.10, -.03), (.10, .03), (.083, .03)], (d, .16, zp + .415), "x", 18)
    for s in (1, -1):
        b.lathe("TANK HINGE", "steel", [(0, -.09), (.06, -.09), (.06, .09), (0, .09)], (piv[0], s * .46, piv[2]), "y", 16)
        b.sheet("HINGE PLATE", "chassis", [(piv[0] - .22, SUB - .16), (piv[0] + .22, SUB - .16), (piv[0] + .09, piv[2] + .08), (piv[0] - .09, piv[2] + .08)], "side", s * .56 - .012, s * .56 + .012)
    t = math.radians(now)
    q = np.array([-(a + .45) + piv[0], SUB + .42 - piv[2]])
    e = (piv[0] - (q[0] * math.cos(t) + q[1] * math.sin(t)), 0, piv[2] - q[0] * math.sin(t) + q[1] * math.cos(t))
    b.ram((a + .95, 0, SUB - .02), e, .085, .5 if now else .12)
    # ---- the pump room behind the cab: vacuum pump, silencer, water pump in an open frame with doors
    zt = 1.62
    for s in (1, -1):
        b.lockers("PUMP ROOM", "body", .06, .92, SUB + .02, zt, 1.24, .46, 1, s, v.doors == "open", "pump_door", hinge="front")
        if b.near:
            b.lathe("VACUUM PUMP", "castiron", [(0, -.18), (.20, -.18), (.23, -.13), (.23, .10), (.17, .16), (0, .16)], (.42, s * .98, .62), "y", 24)
            b.pipe("PUMP PIPE", "body", [(.42, s * .92, .84), (.42, s * .92, 1.20), (.72, s * .92, 1.32)], .055, 12, bend=.12)
            b.lathe("OIL BOTTLE", "yellow_hose", [(0, 0), (.06, 0), (.06, .18), (.03, .22), (0, .22)], (.78, s * 1.02, SUB + .06), "z", 12)
    b.box("PUMP ROOM ROOF", "body", (.04, .94), (-1.25, 1.25), (zt, zt + .04), .015)
    b.lathe("SILENCER", "galv", [(0, 0), (.13, 0), (.14, .03), (.14, .56), (.06, .62), (.06, .74), (0, .74)], (.35, -.55, zt + .03), "z", 20)
    b.box("GRILLE", "dark", (.045, .055), (-.6, .6), (.4, 1.3), 0)
    # ---- along the sides: lockers low between tank and wheels, water tanks, the hose tray
    y = 1.235
    z0, z1 = SUB - .02, SUB + .52
    for s in (1, -1):
        if sewer or s > 0:
            b.box("WATER TANK", "alu" if not sewer else "body", (a + .12, c - .72), (s * .86, s * y) if s > 0 else (s * y, s * .86), (z0 + .02, z1 + .22), .07, 3)
            for d in np.linspace(a + .55, c - 1.15, 3) if b.near else ():
                b.box("TANK STRAP", "steel", (d - .025, d + .025), (s * .85, s * (y + .005)) if s > 0 else (s * (y + .005), s * .85), (z0 + .01, z1 + .23), .07, 3)
        else:
            b.lockers("SIDE LOCKER", "body", a + .12, c - .72, z0, z1 + .10, y, .38, None, s, v.doors == "open", "locker")
        b.box("SIDE SILL", "alu", (.06, c - .05), (s * y - .02, s * y + .02), (z0 - .09, z0 - .01), .010)
        for d in np.linspace(.35, c - .4, 5) if b.near else ():
            b.beam("SILL STAY", "chassis", (d, s * .46, SUB - .05), (d, s * (y - .02), SUB - .07), .05, .05)
        if s < 0:                                                         # suction hoses lie in their tray
            for k in range(2):
                b.pipe("LOOSE HOSE", "rubber", [(a + .2, -1.02 - .0 * k, z1 + .23 + .17 * k), (c - .9, -1.02, z1 + .23 + .17 * k)], .078, 14)
                b.flange((c - .9, -1.02, z1 + .23 + .17 * k), "x", .11, .05, "alu")
            for d in (a + .5, c - 1.3):
                b.box("HOSE TRAY", "galv", (d - .02, d + .02), (-1.20, -1.17), (z1 + .1, z1 + .50), 0)
                b.box("HOSE TRAY", "galv", (d - .02, d + .02), (-1.20, -.88), (z1 + .12, z1 + .14), 0)
    # ---- the rear: the high-pressure reel on its swinging frame, the panel, beam and lamps
    if sewer:
        with b.move("reel_frame", (L - .30, .95, SUB + .3), "z", 100.0, 0.0):
            b.reel((L - .28, .62, SUB + .46), .84, .36, .42, .032, .85, "body", "yellow_hose", "y", spokes=True, thick=.02, node="hose_reel")
            for q in (.36, .90):
                b.beam("REEL ARM", "body", (L - .28, q, SUB - .02), (L - .28, q, SUB + .46), .05, .07)
            b.pipe("REEL SHAFT", "steel", [(L - .28, .34, SUB + .46), (L - .28, .92, SUB + .46)], .03, 12)
    b.panel(L - .16, -.92, SUB + .46, "-x", .40, .50)
    b.beam("PANEL STAY", "chassis", (L - .22, -.92, SUB), (L - .22, -.92, SUB + .24), .06, .06)
    b.box("REAR BEAM", "body", (L - .14, L), (-1.24, 1.24), (-.02, SUB + .02), .014)
    b.board(L, 1.03, .27 if False else SUB + .20, .30, .30, lean=-1) if not sewer else None
    b.tape_rear(L + .001, .3, 1.2, .04)
    b.side_markers(y + .021, z0 - .05, .5, c - .4)
    b.tape(.3, c - .3, y + .021, z0 - .085, .015)
    b.beacon(.50, .95, zt + .04, "body_beacon", both=True)
    b.work_lamp(L - .20, -.92, SUB + .82, "rear_work")
    if not now:
        b.boxes = [((c - a, 1.9, 1.95), (-(a + c) / 2, 0, zc)), ((.86, 2.48, zt - SUB), (-.49, 0, (zt + SUB) / 2))]
        b.logo = [(s, -(a + c) / 2, zc + .28, .5 * (c - a), .55, R + .002) for s in (1, -1)]
    _ = Door
    return b.done(1)


def high(v):
    return SUB + .22 + 2 * R + .52                                       # as on the road: that is what the law measures


MODULE = Body("vacuum", "Vacuum and sewer truck", make, weight=2, length=(4.8, 7.6, .05, 6.4), high=high, width=lambda v: 2.50, usual=BARE, gives=("closed", "tank"), least=lambda v: 5.0,
              fields=(Field("style", "Made for", (Option("sewer", "Sewers, with a high-pressure reel", 6), Option("suction", "Suction only", 4))), Field("doors", "Lockers", (Option("shut", "Shut", 9), Option("open", "Open", 0))),
                      Field("pose", "Tank", (Option("road", "Down", 9), Option("work", "Tipped, rear door open", 0)))), mass=lambda v: 2.4 + .55 * v.bed, asks=("bed",))
