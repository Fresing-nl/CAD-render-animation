"""Mobile winch: a cable-pulling winch on the truck's bed – two capstans, the rope store behind them, its engine, a pull-force panel, the anchor plate that digs in
at the rear (task 0883i, the owner's own trade)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Number, Option
from ._special import SUB, Shop, floor, math, np, rails_strong, rounded

DECK = SUB + .14


def make(v):
    b, L = Shop(v), v.length
    y, n = 1.24, 5 if v.close else 2
    work = v.pose == "work"
    b.subframe()
    b.box("DECK", "alu", (.03, L - .05), (-y + .05, y - .05), (DECK - .012, DECK), 0)
    b.box("EDGE BEAM", "body", (.0, L), (y - .05, y + .0), (DECK - .13, DECK + .03), .010, both=True)
    b.box("REAR BEAM", "body", (L - .08, L - .02), (-y, y), (DECK - .15, DECK + .03), .012)
    for d in np.arange(.3, L - .1, .6) if b.near else ():
        b.box("CROSS BEARER", "chassis", (d - .025, d + .025), (-y + .05, y - .05), (SUB, DECK - .012), 0)
    for d in np.arange(.06, L - .1, .062) if b.close else ():
        for s in (1, -1):
            b.box("TREAD BAR", "alu", (d - .004, d + .004), (s * 1.02 - .14, s * 1.02 + .14), (DECK, DECK + .003), 0)
    # ---- the engine under its hood, in front
    hz = DECK + 1.28
    b.sheet("ENGINE HOOD", "body", rounded([(.10, DECK + .08), (1.28, DECK + .08), (1.28, hz - .12), (1.10, hz), (.22, hz), (.10, hz - .10)], [.02, .02, .10, .10, .10, .10], n), "side", -.80, .80, .025)
    b.box("HOOD FOOT", "chassis", (.12, 1.26), (-.74, .74), (DECK, DECK + .09), 0)
    for s in (1, -1):
        if b.near:                                                        # doors in the hood with louvres, the dark behind them
            b.sheet("HOOD DOOR", "body", rounded([(.24, DECK + .18), (1.14, DECK + .18), (1.14, hz - .22), (.24, hz - .22)], .04, n), "side", s * .802, s * .818, .004)
            for z in np.arange(DECK + .62, hz - .34, .05 if b.close else .10):
                b.sheet("LOUVRE", "black", [(.36, z), (1.02, z), (1.02, z + .022), (.36, z + .022)], "side", s * .815, s * .8195)
                b.sheet("LOUVRE LIP", "body", [(.34, z + .020), (1.04, z + .020), (1.04, z + .034), (.34, z + .034)], "side", s * .815, s * .834)
            for d in (.36, 1.02):
                b.box("HOOD CATCH", "black", (d - .03, d + .03), (s * .822 - .006, s * .822 + .006), (DECK + .30, DECK + .37), .004)
    b.lathe("EXHAUST", "galv", [(0, 0), (.035, 0), (.035, .30), (.028, .30), (.028, .02), (0, .02)], (.40, .45, hz - .01), "z", 14)
    b.box("RADIATOR", "black", (.085, .10), (-.56, .56), (DECK + .22, hz - .24), 0)
    # ---- the two capstans: grooved drums one behind the other, their gearbox between the cheeks
    R = .36 if (v.pull or 100) >= 80 else .30
    d1 = 1.28 + .32 + R
    gap = 2 * R + .16
    zc = DECK + .20 + R
    cy = -.10
    for s, yy in ((1, cy + .30), (-1, cy - .30)):
        o = rounded([(d1 - R - .20, DECK), (d1 + gap + R + .20, DECK), (d1 + gap + R + .06, zc + .24), (d1 - R - .06, zc + .24)], .10, n)
        b.sheet("WINCH FRAME", "body", o, "side", yy - .014, yy + .014, .004)
        b.box("WINCH FRAME FOOT", "body", (d1 - R - .20, d1 + gap + R + .20), (yy - .07, yy + .07), (DECK, DECK + .018), 0)
        del s
    for k, d in enumerate((d1, d1 + gap)):
        with b.move(f"capstan_{k + 1}", (d, cy, zc), "y", 360.0, 0.0):
            prof = [(0, .30), (R + .04, .30), (R + .04, .275)]
            m = 7 if b.close else 5 if b.near else 0
            w = .54 / max(m, 1)
            for q in range(m):                                            # one groove a turn
                z = .27 - q * w
                prof += [(R + .012, z), (R - .012, z - w * .25), (R - .018, z - w * .5), (R - .012, z - w * .75)]
            prof += [(R + .012, -.27)] if m else [(R, .27), (R, -.27)]
            prof += [(R + .04, -.275), (R + .04, -.30), (0, -.30)]
            b.lathe("CAPSTAN", "steel", [(r, -a) for r, a in prof], (d, cy + (.30 + .33), zc), "y", 32)
            if b.near:
                for q in range(6):
                    a = 2 * math.pi * q / 6
                    b.lathe("CAPSTAN BOLT", "black", [(0, 0), (.020, 0), (.020, .018), (0, .018)], (d + .22 * math.cos(a), cy + .93, zc + .22 * math.sin(a)), "y", 8)
        b.lathe("CAPSTAN GEAR", "castiron", [(0, 0), (.20, 0), (.20, .10), (.16, .13), (.16, .24), (.10, .26), (0, .26)], (d, cy - .29, zc), "y", 24)
        b.lathe("CAPSTAN MOTOR", "black", [(0, 0), (.08, 0), (.08, .16), (0, .16)], (d, cy - .05, zc), "y", 16)
        if b.near:
            for q in range(5 if b.close else 3):                          # the rope lying in the grooves
                yy = cy + .63 + .27 - (q + .5) * .54 / (5 if b.close else 3)
                b.pipe("ROPE", "galv", [(d + (R + .004) * math.cos(a), yy, zc + (R + .004) * math.sin(a)) for a in np.linspace(math.pi / 2, 3 * math.pi / 2, 14) + (0 if k == 0 else math.pi)], .009, 6)
    if b.near:
        for q in range(5 if b.close else 3):
            yy = cy + .63 + .27 - (q + .5) * .54 / (5 if b.close else 3)
            for z in (zc + R + .004, zc - R - .004):
                b.pipe("ROPE", "galv", [(d1, yy, z), (d1 + gap, yy, z)], .009, 6)
    # ---- the rope store with its guide, in a frame of its own
    ds = d1 + gap + R + .30 + .46
    b.reel((ds, .02, DECK + .56), .92, .34, .74, .018 if b.close else .03, .7, "body", "galv", "y", spokes=True, thick=.02, node="rope_drum")
    for s in (1, -1):
        b.sheet("STORE FRAME", "body", rounded([(ds - .42, DECK), (ds + .42, DECK), (ds + .10, DECK + .68), (ds - .10, DECK + .68)], .05, n), "side", .02 + s * .46 - .010, .02 + s * .46 + .010, .003)
    b.pipe("STORE SHAFT", "steel", [(ds, -.50, DECK + .56), (ds, .54, DECK + .56)], .035, 14)
    b.pipe("GUIDE SCREW", "steel", [(ds - .50, -.42, DECK + .86), (ds - .50, .46, DECK + .86)], .022, 12)
    b.pipe("GUIDE SCREW", "steel", [(ds - .50, -.42, DECK + .74), (ds - .50, .46, DECK + .74)], .016, 10)
    for q in (-.43, .47):
        b.beam("GUIDE POST", "body", (ds - .50, q, DECK), (ds - .50, q, DECK + .92), .05, .06)
    with b.move("rope_guide", (0, 0, 0), "slide", (0, .7, 0), 0.0):
        b.box("ROPE GUIDE", "body", (ds - .56, ds - .44), (.12, .24), (DECK + .70, DECK + .92), .010)
        b.lathe("GUIDE WHEEL", "steel", [(0, -.02), (.06, -.02), (.045, 0), (.06, .02), (0, .02)], (ds - .50, .18, DECK + .98), "y", 16)
    if b.near:
        b.pipe("ROPE", "galv", [(d1 + gap, .30, zc + R + .004), (ds - .50, .18, DECK + 1.04), (ds - .1, .16, DECK + .90)], .009, 6)
    # ---- where the rope leaves: a sheave on a swinging arm at the rear, the anchor plate under it
    dr = L - .30
    zr = DECK + .52
    b.beam("SHEAVE POST", "body", (dr - .10, .42, DECK), (dr - .10, .42, zr + .02), .14, .14, .015)
    with b.move("rope_sheave", (dr - .10, .42, zr), "z", 200.0, 0.0):
        for s in (1, -1):
            b.sheet("SHEAVE CHEEK", "body", rounded([(dr - .22, zr), (dr + .24, zr + .06), (dr + .28, zr + .34), (dr - .02, zr + .44), (dr - .22, zr + .20)], .08, n), "side", .42 + s * .045 - .007, .42 + s * .045 + .007, .002)
        b.lathe("ROPE SHEAVE", "steel", [(0, -.030), (.17, -.030), (.19, -.026), (.165, 0), (.19, .026), (.17, .030), (0, .030)], (dr + .06, .42, zr + .22), "y", 30)
        b.pipe("SHEAVE PIN", "steel", [(dr + .06, .35, zr + .22), (dr + .06, .49, zr + .22)], .025, 12)
    if b.near:
        b.pipe("ROPE", "galv", [(d1 + gap, cy + .50, zc - R - .004) if False else (d1 + gap, .42, zc + R + .004), (dr + .06, .42, zr + .22 + .175)], .009, 6)
        if work:
            b.pipe("ROPE", "galv", [(dr + .06 + .165, .42, zr + .19), (L + 2.6, .42, -v.frame_z + .02)], .009, 6)
    with b.move("anchor", (L - .16, 0, .02), "y", -70.0, -62.0 if not work else 0.0):
        b.sheet("ANCHOR PLATE", "body", rounded([(-1.05, -v.frame_z + .10), (1.05, -v.frame_z + .10), (.95, -.10), (-.95, -.10)], .05, n), "front", L - .14, L - .115, .003)
        for q in (-.85, -.42, 0, .42, .85):
            b.sheet("ANCHOR TOOTH", "steel", [(L - .15, -v.frame_z + .30), (L - .10, -v.frame_z + .30), (L - .105, -v.frame_z - (.10 if work else -.02)), (L - .125, -v.frame_z - (.10 if work else -.02))], "side", q - .07, q + .07)
        for s in (1, -1):
            b.beam("ANCHOR ARM", "body", (L - .16, s * .55, .02), (L - .16, s * .55, -v.frame_z + .45), .09, .12, .01)
    for s in (1, -1):
        b.box("ANCHOR HINGE", "body", (L - .24, L - .08), (s * .55 - .09, s * .55 + .09), (-.08, DECK - .10), .012)
    # ---- the panel where the pull is read and written down, a roof over it; lockers under the edge
    b.box("PANEL POST", "body", (.36, .56), (-1.16, -.96), (DECK, DECK + .62), .02)
    b.panel(.46, -1.17, DECK + .84, "-y", .44, .46, "body")
    b.box("PANEL ROOF", "body", (.18, .74), (-1.235, -.92), (DECK + 1.12, DECK + 1.15), .010)
    b.box("SCREEN", "gloss", (.40, .60), (-1.181, -1.176), (DECK + .92, DECK + 1.03), 0)
    if v.canopy == "yes":                                                 # a low cage with a cover over the whole winch
        for d in (1.42, L - .55):
            b.pipe("CANOPY BOW", "alu", [(d, -y + .03, DECK), (d, -y + .03, hz + .06), (d, -y + .25, hz + .22), (d, y - .25, hz + .22), (d, y - .03, hz + .06), (d, y - .03, DECK)], .022, 8, bend=.10)
        b.sheet("CANOPY", "tarp", [(-y + .02, hz + .02), (-y + .02, hz + .06), (-y + .24, hz + .245), (y - .24, hz + .245), (y - .02, hz + .06), (y - .02, hz + .02), (y - .035, hz + .02), (y - .035, hz + .055), (y - .25, hz + .228), (-y + .25, hz + .228), (-y + .035, hz + .055), (-y + .035, hz + .02)], "front", 1.36, L - .48)
    b.side_markers(y + .002, DECK - .06)
    b.tape(.2, L - .2, y + .002, DECK - .11, .025)
    b.tape_rear(L - .019, .3, 1.15, DECK - .05)
    b.beacon(.70, -.45, hz - .002, "body_beacon")
    b.work_lamp(1.31, .40, hz - .10, "deck_work", both=True)
    b.boxes = [((L, 2.48, .16), (-L / 2, 0, DECK - .06)), ((1.18, 1.6, 1.24), (-.69, 0, DECK + .66)), ((gap + 2 * R, 1.0, 2 * R), (-(d1 + gap / 2), .4, zc))]
    b.logo = [(s, -.69, DECK + .36, .8, .22, .82) for s in (1, -1)]
    return b.done(1)


FLOORS = {"winch": lambda v: [floor(DECK, .10, v.length - .10, 2.38, rails_strong(.1, v.length, 2.5), 2.5)]}
MODULE = Body("winch", "Mobile winch", make, weight=1, length=(4.7, 6.4, .05, 5.0), high=lambda v: DECK + (1.53 if v.canopy == "yes" else 1.59), width=lambda v: 2.49, usual={"rear": ("lamps",), "left": ("side_locker",), "right": ("side_locker",)}, gives=("open", "drums"), least=lambda v: 1.0,
              fields=(Number("pull", "Pulls", 50, 100, 10, "kN"), Field("canopy", "Cover over it", (Option("no", "No", 6), Option("yes", "Yes", 4))), Field("pose", "Anchor plate", (Option("road", "Up", 9), Option("work", "In the ground", 0)))), mass=lambda v: 2.6 + .25 * v.bed, asks=("bed", "frame_z"))
