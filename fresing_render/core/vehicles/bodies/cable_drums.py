"""Cable-drum carrier (task 0883i, the owner's own trade): a low deck between two side beams, the drums hanging on their shafts in hydraulic arms or
standing in cradles, so they can turn while the cable runs off over the rear roller. Sizes: ``tasks/0883/REF-i.md``."""
from __future__ import annotations

from ..truck_frame import Body, Field, Number, Option
from ._special import BARE, SUB, Shop, floor, np, rounded

DRUMS = {2.0: (1.00, .85), 2.2: (1.10, .90), 2.4: (1.20, .95), 2.6: (1.40, 1.05), 2.8: (1.60, 1.15)}      # flange: core, winding width (maker's list, rounded)
DECK = SUB + .16


def drums(v):
    """How many drums of this size stand on it, and where."""
    D = v.drum or 2.2
    n = max(1, int((v.length - .75) / (D + .16)))
    n = min(n, {"one": 1, "full": 9, "empty": 0}[v.carries])
    room = v.length - .75
    return D, [.45 + room * (k + .5) / n for k in range(n)] if n else []


def make(v):
    b, L = Shop(v), v.length
    D, at = drums(v)
    D0 = min(DRUMS, key=lambda q: abs(q - D))
    core, wide = DRUMS[D0]
    W, y = 2.50, .98
    b.subframe()
    # ---- the deck: a sunk middle the drums hang into, side beams with their web set back, cross bearers under it
    b.box("DECK", "chassis", (.05, L - .10), (-.80, .80), (SUB, SUB + .012), 0)
    if b.near:
        b.grating((.10, L - .16), (.62, .84), SUB + .050, both=True)
        for d in np.arange(.35, L - .3, .62):
            b.box("DECK RIB", "chassis", (d - .02, d + .02), (-.60, .60), (SUB + .012, SUB + .045), 0)
    for s in (1, -1):
        b.box("SIDE BEAM WEB", "body", (.02, L - .04), (s * y - .018, s * y + .018), (SUB + .01, DECK + .24), 0)
        for z in (SUB + .0, DECK + .22):
            b.box("SIDE BEAM FLANGE", "body", (.0, L - .02), (s * y - .10, s * y + .10), (z, z + .025), .004)
        for d in np.linspace(.12, L - .16, max(4, round(L / .62))) if b.near else ():
            b.box("BEAM STIFFENER", "body", (d - .006, d + .006), (s * y - .088, s * y + .088), (SUB + .025, DECK + .22), 0)
    # ---- the edge: outriggers, a checker walkway, the outer rail
    b.box("WALKWAY", "alu", (.0, L - .02), (y + .10, W / 2 - .045), (DECK - .02, DECK), .003, both=True)
    b.box("OUTER RAIL", "body", (.0, L - .02), (W / 2 - .045, W / 2), (DECK - .11, DECK + .015), .010, both=True)
    if b.near:
        for d in np.linspace(.35, L - .35, max(4, round(L / .8))):
            b.beam("OUTRIGGER", "chassis", (d, .46, SUB - .02), (d, W / 2 - .05, DECK - .06), .045, .06, both=True)
        for d in np.arange(.5, L - .3, .9):                               # lashing rings sunk in the walkway
            b.lathe("LASHING CUP", "galv", [(.045, .002), (.055, .002), (.055, .008), (.045, .008)], (d, y + .18, DECK), "z", 16, both=True)
            b.pipe("LASHING RING", "steel", [(d - .03, y + .18, DECK + .006), (d, y + .155, DECK + .010), (d + .03, y + .18, DECK + .006)], .007, 6, both=True, spline=3)
        if b.close:
            for d in np.arange(.08, L - .1, .055):
                b.box("TREAD BAR", "alu", (d - .003, d + .003), (y + .12, W / 2 - .06), (DECK, DECK + .003), 0, both=True)
    # ---- the front wall: a frame with mesh, the hydraulic unit, a small winch
    zt = 1.55
    for q in (-1.18, -.42, .42, 1.18):
        b.beam("FRONT POST", "body", (.05, q, SUB), (.05, q, zt), .07, .07)
    for z in (DECK + .30, zt):
        b.beam("FRONT BAR", "body", (.05, -1.215, z), (.05, 1.215, z), .07, .07)
    if b.near:
        st = .075 if b.close else .15
        for q in np.arange(-1.12, 1.13, st):
            b.pipe("FRONT MESH", "galv", [(.05, q, DECK + .32), (.05, q, zt - .03)], .004, 4)
        for z in np.arange(DECK + .36, zt - .05, st):
            b.pipe("FRONT MESH", "galv", [(.055, -1.14, z), (.055, 1.14, z)], .004, 4)
        b.box("OIL TANK", "body", (.14, .40), (-1.18, -.62), (DECK + .02, DECK + .52), .025, 2)
        b.lathe("TANK CAP", "black", [(0, .05), (.04, .05), (.04, 0), (0, 0)], (.27, -.80, DECK + .52), "z", 14)
        b.box("VALVE BLOCK", "steel", (.16, .36), (-.52, -.24), (DECK + .05, DECK + .22), .006)
        for q in range(4):
            yq = -.49 + q * .075
            b.lathe("SOLENOID", "black", [(0, 0), (.026, 0), (.026, .08), (0, .08)], (.26, yq, DECK + .22), "z", 10)
            b.hose([(.36, yq, DECK + .12), (.46, yq, DECK + .10), (.60, yq + .05, SUB + .06), (.95, yq + .02, SUB + .04)], .011)
    # ---- the drums on their shafts
    zc = DECK + .06 + D / 2
    lift = .22 if v.pose == "work" else 0.0
    if v.holds == "arms":                                                 # four-sided arms on the side beams, a ram each, tipping back to fetch a drum
        for k in range(max(1, len(at)) if at else max(1, int((L - .75) / (D + .16)))):
            n = max(1, int((L - .75) / (D + .16)))
            d = at[k] if at else .45 + (L - .75) * (k + .5) / n
            foot = (d - .62, y, DECK + .28)
            head = np.array([d, y, zc + lift])
            with b.move(f"arms_{k + 1}", (foot[0], 0, foot[2]), "y", -120.0, 0.0):
                b.sheet("DRUM ARM", "body", rounded([(foot[0] - .13, foot[2] - .05), (foot[0] + .13, foot[2] - .10), (d + .14, zc + lift - .16), (d + .17, zc + lift + .05), (d + .10, zc + lift + .11), (d + .075, zc + lift - .02),
                                                (d - .075, zc + lift - .02), (d - .10, zc + lift + .11), (d - .17, zc + lift + .05), (foot[0] - .14, foot[2] + .14)], .03, 3), "side", y - .055, y + .055, .008, both=True)
                b.sheet("DRUM ARM CHEEK", "body", rounded([(foot[0] - .10, foot[2] - .02), (foot[0] + .10, foot[2] - .05), (d + .05, zc + lift - .20), (d - .08, zc + lift - .12)], .03, 3), "side", y + .055, y + .067, .003, both=True)
                b.lathe("ARM PIVOT", "steel", [(0, -.10), (.055, -.10), (.055, .10), (0, .10)], foot, "y", 16, both=True)
                b.box("SHAFT CATCH", "red_hose", (d - .11, d - .07), (y - .04, y + .04), (zc + lift + .07, zc + lift + .15), .006, both=True)
            b.ram((d + .42, y, DECK + .27), (d + .02, y, zc + lift - .30), .050, .35, "body", both=True)
            b.sheet("ARM FOOT", "body", rounded([(foot[0] - .20, DECK + .24), (foot[0] + .20, DECK + .24), (foot[0] + .08, foot[2] + .08), (foot[0] - .08, foot[2] + .08)], .02, 2), "side", y + .07, y + .09, both=True)
            _ = head
    else:                                                                 # cradles: two rollers a flange, a drive on one of them
        for k in range(len(at) or 1):
            d = at[k] if at else L / 2
            for q in (-1, 1):
                x, z = d + q * D * .30, DECK + .06 + D / 2 - (D / 2 + .09) * np.sqrt(1 - (.30 * D / (D / 2 + .09)) ** 2)
                b.pipe("CRADLE SHAFT", "steel", [(x, -y + .05, z), (x, y - .05, z)], .030, 12)
                for s in (1, -1):
                    b.lathe("CRADLE ROLLER", "rubber", [(0, -.09), (.080, -.09), (.09, -.08), (.09, .08), (.080, .09), (0, .09)], (x, s * (wide / 2 + .03), z), "y", 20)
                    b.sheet("CRADLE CHEEK", "body", rounded([(x - .13, SUB + .03), (x + .13, SUB + .03), (x + .07, z + .07), (x - .07, z + .07)], .03, 3), "side", s * (wide / 2 + .17), s * (wide / 2 + .19), .003)
        d = at[-1] if at else L / 2
        b.lathe("DRIVE MOTOR", "black", [(0, 0), (.08, 0), (.08, .05), (.065, .07), (.065, .22), (0, .22)], (d + D * .30, wide / 2 + .22, DECK + .10), "y", 18)
    for k, d in enumerate(at):
        z = zc + (lift if v.holds == "arms" else 0)
        b.reel((d, 0, z), D, core, wide, .055 if v.cable == "thick" else .032, .0 if v.wound == "bare" else .84 if k != 1 else .62, "plywood" if v.flange == "wood" else "body" if False else "galv",
               {"black": "rubber", "red": "red_hose"}[v.sheath], "y", v.flange == "steel", .07 if v.flange == "wood" else .035, f"drum_{k + 1}", steel=.05 if v.flange == "wood" else 0)
        b.pipe("DRUM SHAFT", "steel", [(d, -y - .10, z), (d, y + .10, z)] if v.holds == "arms" else [(d, -wide / 2 - .14, z), (d, wide / 2 + .14, z)], .045, 16)
        b.lathe("SHAFT COLLAR", "steel", [(0, -.025), (.085, -.025), (.085, .025), (0, .025)], (d, wide / 2 + (.10 if v.flange == "wood" else .06) + .03, z), "y", 18, both=True)
    # ---- where the cable leaves: a roller between two upright ones, on a frame at the rear
    zr = DECK + .56
    b.beam("ROLLER POST", "body", (L - .16, .78, SUB + .05), (L - .16, .78, zr + .32), .09, .09, both=True)
    b.pipe("CABLE ROLLER", "galv", [(L - .16, -.70, zr), (L - .16, .70, zr)], .055, 18)
    if b.near:
        for q in (.42, -.42):
            b.pipe("CABLE ROLLER", "galv", [(L - .06, q, zr + .06), (L - .06, q, zr + .34)], .045, 16)
        b.beam("ROLLER BAR", "body", (L - .06, -.60, zr + .02), (L - .06, .60, zr + .02), .07, .05)
        b.beam("ROLLER BAR", "body", (L - .06, -.60, zr + .37), (L - .06, .60, zr + .37), .07, .05)
        for q in (.60, -.60):
            b.beam("ROLLER BAR", "body", (L - .16, q, zr + .37), (L - .06, q, zr + .37), .07, .05)
    if at and v.wound != "bare" and b.near and v.pose == "work":          # the cable runs off the last drum over it
        d, r = at[-1], core / 2 + (D / 2 - .05 - core / 2) * (.84 if len(at) != 2 else .62)
        t = .055 if v.cable == "thick" else .032
        z = zc + (lift if v.holds == "arms" else 0)
        b.pipe("CABLE", {"black": "rubber", "red": "red_hose"}[v.sheath], [(d - .02, .05, z + r + t * .4), (d + .5, .05, z + r - .16), (L - .16, .03, zr + .055 + t / 2), (L - .02, .02, zr + .04)], t / 2, 12, spline=8)
    # ---- the rear face, tool lockers
    b.box("REAR BEAM", "body", (L - .10, L), (-1.25, 1.25), (SUB - .04, DECK + .0), .012, 1)
    b.board(L, .98, DECK + .36 if False else DECK + .30, .36, .36, lean=-1)
    b.board(L, -.98, DECK + .30, .36, .36, lean=1)
    b.box("BOARD POST", "body", (L - .05, L - .01), (.94, 1.02), (DECK, DECK + .42), .006, both=True)
    b.tape_rear(L + .001, .30, 1.15, SUB + .03)
    b.side_markers(W / 2 + .001, DECK - .06)
    b.tape(.3, L - .3, W / 2 + .001, DECK - .015, .025)
    b.beacon(.05, 1.18, zt + .035, "body_beacon", both=True)
    b.work_lamp(.12, .90, zt - .16, "deck_work", both=True)
    b.boxes = [((L, W, .30), (-L / 2, 0, SUB + .13)), *(((D * .9, wide, D * .9), (-d, 0, zc)) for d in at[:2])]
    b.logo = [(s, -L / 2, DECK + .10, .5 * L, .16, y + .019) for s in (1, -1)]
    return b.done(1)


def floors(v):
    """The deck between the side beams, without drums."""
    L = v.length
    return [floor(SUB + .05, .42, L - .30, 1.70, [(d, s * .98, 5.0) for d in (.25 * L, .75 * L) for s in (1, -1)], 5.0)]


def high(v):
    """As on the road; paying out, the arms lift the drums 0.22 m."""
    return max(1.76, DECK + .07 + (v.drum or 2.2)) if v.carries != "empty" else max(1.76, DECK + .20 + (v.drum or 2.2) / 2 if v.holds == "arms" else 0)


FLOORS = {"cable_drums": floors}
MODULE = Body("cable_drums", "Cable-drum carrier", make, weight=2, length=(3.2, 8.0, .05, 6.0), high=high, width=lambda v: 2.50, usual=BARE, gives=("open", "drums"), least=lambda v: 4.0,
              fields=(Number("drum", "Drums, flange", 2.0, 2.8, .2), Field("carries", "Load", (Option("full", "As many drums as fit", 6), Option("one", "One drum", 3), Option("empty", "Empty", 2))),
                      Field("holds", "Drums held by", (Option("arms", "Lifting arms", 5), Option("rollers", "Driven rollers", 3))),
                      Field("flange", "Drums made of", (Option("wood", "Wood", 7), Option("steel", "Steel", 3))),
                      Field("wound", "Cable on them", (Option("cable", "Wound", 8), Option("bare", "Bare drums", 1))),
                      Field("cable", "Cable", (Option("thick", "Power cable, 55 mm", 5), Option("thin", "32 mm", 4))),
                      Field("sheath", "Its colour", (Option("black", "Black", 7), Option("red", "Red", 2))), Field("pose", "Stands", (Option("road", "On the road", 9), Option("work", "Paying out", 0)))),
              mass=lambda v: 1.1 + .28 * v.bed, asks=("bed",))
