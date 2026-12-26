"""The spreader of an empty container handler (task 0891e): it takes a box of 20 to 40 ft by its long side, at the two upper corners. One box, or two on
top of each other (``port_side_two``: a second pair of locks for the upper box's feet).

A hanger on the mast's carriage; along it slides the middle beam (``shift``); out of its ends come two beams (``long``) with a post each; in every post a tube
floats up and down and carries the head with its locks, so a box that stands on a slope is gripped level with it (``slope``). x = 0 the carriage's front, z = 0
the ground while the mast is down.
"""
from __future__ import annotations

from types import GeneratorType

from .. import port_kit as X
from ..kit import FRONT, SIDE, Model, bar, rbox
from ..port_kit import BOTH, K, drawn, math, np, pick, rounded, slab, tube
from ._kit import Line, Move, Node, Put, Ram, Rig, Shape, Tool, carries, goods, load_mass, load_put, plus

MAT = "greypaint"
LOCK = 2.30                             # the locks over the ground, mast down
BOX = .405                              # where the box's long side is
SHORT, LONG = 6.058, 12.192
OUT = 2.70                              # half the middle beam
X0, X1 = .090, .350                     # the middle beam
Z0, ZE, Z1 = .350, .455, .915            # its lower edge in the middle and at its ends, its upper one
MID = 1.12                              # so far to each side it is at its highest
POST = .092                             # a post's middle from the box's end
SHIFT_AT = (-.88, 1.32, .145)           # its x too;                # the side shift's cylinder: its foot on the hanger, its rod on the beam
LONG_X = (.240, .322)                   # the long cylinders beside each other: the left one's x, the right one's
FAR_END = 1.02                          # how far past the middle the long cylinders begin
TOPS = {1: 2.545, 2: 3.20}              # the heads' upper end (the sheets: 0.24 and 0.94 m over the locks)


def few(*ps) -> list:
    """``port_kit.few`` that also takes a row of pieces as it is made."""
    return X.few(*(list(p) if isinstance(p, GeneratorType) else p for p in ps))


def plate_x(name, o, x0, x1, r=.003, holes=(), mat=MAT):
    """A plate standing across the machine, drawn in y – z."""
    return slab(name, mat, np.asarray(o, float), FRONT, x0, x1, pick(r, 0, 0), seg=1, holes=holes if K.close() else ())


def lugs(name, x, y, z, foot, r, gap, mat=MAT, t=.014):
    """Two ears with a pin along x: a cylinder's end; ``foot`` = the height they stand on."""
    s = 1 if z > foot else -1
    o = rounded([(y - r * 1.9, foot), (y + r * 1.9, foot), (y + r * 1.25, z + s * r * 1.25), (y - r * 1.25, z + s * r * 1.25)], [0, 0, r * 1.2, r * 1.2], pick(6, 3, 1))
    ps = [plate_x(name, o, *sorted((x + q * gap, x + q * (gap + t))), .002, mat=mat) for q in BOTH]
    ps.append(tube("PIN", "castiron", [(x - gap - t - .012, y, z), (x + gap + t + .012, y, z)], r * .62, pick(14, 8, 4)))
    return ps


# --------------------------------------------------------------------------------------------- on the carriage
def d_hanger(v):
    """What hangs on the carriage and holds the middle beam above and below."""
    if not X.near():
        m = Model([rbox("HANGER", MAT, (.06, 1.9, .80), (.03, 0, .60), 0, 0), *(rbox("HANGER EAR", MAT, (.09, .04, .75), (.045, q * .50, 1.35), 0, 0) for q in BOTH), rbox("HANGER FOOT", MAT, (.26, 1.7, .10), (.16, 0, .185), 0, 0)])
        m.boxes = [((.07, 1.9, 1.0), (.035, 0, .70))]
        return m
    ps = [plate_x("HANGER", rounded([(-.95, .15), (.95, .15), (.95, .62), (.62, .98), (-.62, .98), (-.95, .62)], [.03, .03, .10, .10, .10, .10], pick(6, 3, 1)), .002, .030, .004,
                  holes=[rounded([(q * a, z) for a, z in ((.13, .40), (.42, .40), (.42, .76), (.13, .76))], .06, 5) for q in BOTH])]
    left = []
    # two tall ears that lean on the carriage's uprights, with their eyes for a crane's hook
    o = rounded([(.004, .16), (.066, .16), (.066, 1.36), (.112, 1.42), (.112, 1.54), (.072, 1.74), (.004, 1.74)], [0, .0, .05, .06, .10, .035, .02], pick(6, 3, 1))
    for y in (.47, .57):
        left.append(slab("HANGER EAR", MAT, o, SIDE, y - .011, y + .011, pick(.003, 0, 0), seg=1, holes=[[(.040 + .020 * math.cos(a), 1.68 + .020 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]] if K.close() else ()))
    left += [rbox("HANGER RIB", MAT, (.012, .078, .90), (.012, .52, 1.22), .002, 1), *X.pin("HANGER PIN", (.036, .52, 1.56), .048, .022, keeper=1, turn=-90, side=(1,))]
    left += [tube("HOOK BOLT", "zinc", [(.03, .52, z), (.045, .52, z)], .020, 6) for z in ((.95, 1.12) if K.close() else ())]
    # hooks over the beam's rail, with their sliding blocks
    for y in (.30, .74):
        o = rounded([(.028, .90), (.066, .955), (.130, .955), (.130, .925), (.158, .925), (.158, .985), (.140, 1.000), (.028, 1.000)], [0, 0, 0, 0, .004, .012, .012, 0], pick(3, 1, 1))
        left += [slab("SLIDE HOOK", MAT, o, SIDE, y - .075, y + .075, pick(.003, 0, 0), seg=1), rbox("SLIDE BLOCK", "plastic", (.055, .13, .012), (.100, y, .949), 0, 0)]
        left += few(X.screw((.09 + k * .035, y + q * .045, 1.000), (0, 0, 1), .012) for k in (0, 1) for q in BOTH)
    for y in (.35, .85):                                              # blocks behind the beam
        left += [rbox("SLIDE BLOCK", "plastic", (.056, .16, .10), (.059, y, .44), 0, 0), rbox("SLIDE BLOCK", "plastic", (.056, .16, .10), (.059, y, .80 if y < .5 else .55), 0, 0)]
    # the box below the beam, its brackets with two bolts each
    left += [slab("KEEPER", MAT, rounded([(.030, .150), (.332, .150), (.372, .20), (.372, .440), (.354, .440), (.354, .335), (.030, .335)], [0, .02, .02, .004, .004, 0, 0], pick(4, 2, 1)), SIDE, .70, .84, pick(.003, 0, 0), seg=1),
             rbox("SLIDE BLOCK", "plastic", (.24, .14, .014), (.215, .77, .342), 0, 0)]
    left += few(X.screw((.372, .77 + q * .04, .372 + k * .040), (1, 0, 0), .014) for q in BOTH for k in (0, 1))
    ps += left + [a.mirrored() for a in left]
    ps += [rbox("KEEPER BEAM", MAT, (.27, 1.42, .010), (.165, 0, .150), .002, 1), rbox("KEEPER BEAM", MAT, (.012, 1.42, .165), (.292, 0, .237), .002, 1), rbox("KEEPER BEAM", MAT, (.012, 1.42, .165), (.048, 0, .237), 0, 0)]
    # the plate between the ears, the side shift's foot
    ps += [plate_x("HANGER", rounded([(-.462, 1.03), (.462, 1.03), (.462, 1.36), (.30, 1.42), (-.30, 1.42), (-.462, 1.36)], [0, 0, .02, .06, .06, .02], pick(4, 2, 1)), .030, .048), rbox("HANGER BEAM", MAT, (.085, .92, .10), (.054, 0, 1.075), .005, 1)]
    yf = SHIFT_AT[0]
    ps += [slab("SHIFT EAR", MAT, rounded([(yf - .06, z), (yf + .06, z), (yf + .036, 1.25 + s * .036), (yf - .036, 1.25 + s * .036)], [0, 0, .034, .034], pick(5, 2, 1)), FRONT, x - .007, x + .007, pick(.002, 0, 0), seg=1) for x in (SHIFT_AT[2] - .043, SHIFT_AT[2] + .043) for z, s in ((1.17, 1),)]
    ps += [slab("SHIFT ARM", MAT, rounded([(-.58, 1.03), (-.58, 1.34), (yf - .06, 1.21), (yf - .06, 1.10)], [0, 0, .03, .03], pick(4, 1, 1)), FRONT, .040, .056, pick(.003, 0, 0), seg=1), rbox("SHIFT ARM", MAT, (.16, .14, .016), (.122, yf, 1.165), .003, 1), slab("SHIFT ARM", MAT, np.array([(.054, 1.09), (.18, 1.158), (.054, 1.158)]), SIDE, yf - .006, yf + .006, 0),
           tube("SHIFT PIN", "castiron", [(.080, yf, 1.25), (.196, yf, 1.25)], .022, pick(16, 8, 4))]
    # the arm that holds the energy chain, valves with their hoses
    ps += [slab("CHAIN ARM", MAT, rounded([(.30, 1.20), (.44, 1.20), (.98, 1.60), (1.24, 1.60), (1.24, 1.648), (.94, 1.648), (.30, 1.40)], [0, .05, .10, .01, .01, .10, .05], pick(5, 2, 1)), FRONT, .052, .072, pick(.003, 0, 0), seg=1), rbox("CHAIN ARM", MAT, (.14, .30, .010), (.13, 1.09, 1.643), .002, 1)]
    ps += [rbox("VALVE BLOCK", "castiron", (.07, .36, .10), (.085, -.02, 1.36 + .10), .005, 1), rbox("VALVE BLOCK", "blackpaint", (.05, .40, .02), (.075, -.02, 1.40), .003, 1)]
    for k in range(5):
        y = -.02 + (k - 2) * .068
        ps += few(rbox("VALVE COIL", "plastic", (.042, .046, .062), (.09, y, 1.54), .007, 1), tube("VALVE NUT", "zinc", [(.09, y, 1.57), (.09, y, 1.582)], .011, 6))
        ps += few(K.hose([(.122, y, 1.46), (.150, y, 1.45), (.158, y + .02 * (k - 2), 1.40), (.150, y + .05 * (k - 2), 1.36), (.10, y + .055 * (k - 2), 1.345)], .0095, spline=3))
    for k in range(4):
        y = .20 + k * .030
        ps += few(K.hose([(.09, .17, 1.48 - .0 * k), (.10 + k * .012, y + .06, 1.50 + k * .012), (.10 + k * .010, .60 + k * .02, 1.56 + k * .01), (.10 + k * .018, .92, 1.662), (.10 + k * .018, 1.06, 1.664)], .009, spline=3))
    m = Model(ps)
    m.boxes = [((.07, 1.9, 1.0), (.035, 0, .70))]
    return m


# --------------------------------------------------------------------------------------------- the middle beam
def d_middle(v):
    """The beam that slides on the hanger: open at both ends. x and z as they stand, y from its middle."""
    if not X.near():
        m = Model([rbox("SPREADER BEAM", MAT, (X1 - X0, 2 * OUT, Z1 - Z0), ((X0 + X1) / 2, 0, (Z0 + Z1) / 2), 0, 0)])
        m.boxes = [((X1 - X0, 2 * OUT, Z1 - Z0), ((X0 + X1) / 2, 0, (Z0 + Z1) / 2))]
        return m
    t = .012
    low = [(-OUT, ZE), (-MID, Z0), (MID, Z0), (OUT, ZE)]
    face = [*[(y, z + t) for y, z in low], (OUT, Z1 - t), (-OUT, Z1 - t)]
    ps = [plate_x("SPREADER BEAM", face, X1 - .010 - t, X1 - .010, 0), plate_x("SPREADER BEAM", face, X0 + .006, X0 + .006 + t, 0)]
    ps += [rbox("SPREADER BEAM", MAT, (X1 - X0, 2 * OUT, t), ((X0 + X1) / 2, 0, Z1 - t / 2), .003, 1), plate_x("SPREADER BEAM", [*low, *[(y, z + t) for y, z in low[::-1]]], X0, X1, .002)]
    ps += few(tube("WELD", MAT, [(X1 - .009, -OUT, Z1 - t), (X1 - .009, OUT, Z1 - t)], .005, 5), tube("WELD", MAT, [(X1 - .009, y, z + t) for y, z in low], .005, 5))
    # plates that make it stronger: over the ends and round the middle, their edges cut in a wave
    n = pick(10, 4, 1)
    wave = lambda y0, y1, z0, z1: [(y0 + (y1 - y0) * k / n, z0 + (z1 - z0) * (1 - math.cos(math.pi * k / n)) / 2) for k in range(n + 1)]                    # noqa: E731
    left = []
    zm, zh = (ZE + Z1) / 2, (Z1 - ZE) / 2 - .035                      # a round tongue
    o = [(OUT - .004, zm - zh), (OUT - .004, zm + zh), *[(OUT - .66 - .26 * math.sin(a) ** 1.5, zm + zh * math.cos(a)) for a in np.linspace(0, math.pi, pick(18, 6, 2))]]
    left.append(plate_x("BEAM PLATE", o, X1 - .010, X1, .003))
    o = [(.0, Z0 + .022), (MID, Z0 + .022), (1.42, Z0 + .080), (1.42, Z0 + .12), *wave(1.36, .92, Z0 + .13, Z0 + .27), (.0, Z0 + .27)]
    ps.append(plate_x("BEAM PLATE", [*o, *[(-y, z) for y, z in o[::-1] if y > 0]], X1 - .010, X1 + .001, .003))
    # the collar at its end with the blocks the sliding beam runs on
    left += [rbox("BEAM COLLAR", MAT, (.012, .20, Z1 - ZE + .044), (X1 + .008, OUT - .10, (ZE + Z1) / 2), .003, 1), *(rbox("BEAM COLLAR", MAT, (X1 - X0 + .03, .20, .012), ((X0 + X1) / 2 + .006, OUT - .10, z), .003, 1) for z in (ZE - .010, Z1 + .010))]
    left += [rbox("SLIDE BLOCK", "plastic", (.20, .020, .030), ((X0 + X1) / 2, OUT + .004, z), 0, 0) for z in (ZE + .030, Z1 - .030)]
    left += few(X.screw((X1 + .014, OUT - .10 + a * .06, (ZE + Z1) / 2 + b * .17), (1, 0, 0), .014) for a in BOTH for b in (-1, 0, 1))
    left += [rbox("BEAM MOUTH", "dark", (X1 - X0 - .05, .002, Z1 - ZE - .05), ((X0 + X1) / 2, OUT - .30, (ZE + Z1) / 2), 0, 0)]
    # a lamp in its cage at the end, a cable to it
    x = .300
    left += few([K.arc(0, 0, 1, 0, 1)[0:0]][1:])
    cage = [(x, OUT - .52, Z1 + .02), (x, OUT - .52, Z1 + .285), (x, OUT - .47, Z1 + .345), (x, OUT - .31, Z1 + .345), (x, OUT - .26, Z1 + .285), (x, OUT - .26, Z1 + .02)]
    left += [bar("LAMP BRACKET", "blackpaint", np.array(cage), [(-.006, -.030), (.006, -.030), (.006, .030), (-.006, .030)], [(0, -1, 0), (0, -1, .4), (0, -.4, 1), (0, .4, 1), (0, 1, .4), (0, 1, 0)], angle=30),
             *(rbox("LAMP BRACKET", "blackpaint", (.06, .09, .012), (x, OUT + y, Z1 + .020), .002, 1) for y in (-.53, -.25))]
    left += few(X.screw((x + a * .018, OUT + y, Z1 + .026), (0, 0, 1), .012) for y in (-.555, -.225) for a in BOTH)
    # rails for the cylinders, and what they stand on
    for yy, z in ((-FAR_END, 1.005),):
        left += lugs("CYLINDER EAR", LONG_X[0], yy, z, Z1 - .001, .040, .040)
    left += [rbox("CABLE TRAY", "blackpaint", (.004, 1.50, .05), (.118, 1.55, Z1 + .020), 0, 0)]
    right = [a.mirrored() for a in left if a.name != "CYLINDER EAR" and not (a.name == "PIN")]
    right = [a.moved(t=(-.115, 0, 0)) if a.name == "LAMP BRACKET" else a for a in right]        # clear of the cylinder that runs there
    right += [a.moved(t=(LONG_X[1] - LONG_X[0], 0, 0)) for a in (b.mirrored() for b in left if b.name in ("CYLINDER EAR", "PIN"))]
    ps += left + right
    for y in (.55, 1.65):                                             # saddles that carry the long cylinders
        for q, xc in ((1, LONG_X[0]), (-1, LONG_X[1])):
            ps += [rbox("CYLINDER SADDLE", MAT, (.055, .05, 1.005 - .035 - Z1 + .004), (xc, q * y, (Z1 + 1.005 - .035) / 2), .002, 1)]
            ps += few(tube("CYLINDER STRAP", "zinc", [(xc - .038, q * y, .965), (xc - .038, q * y, 1.012), (xc - .022, q * y, 1.040), (xc, q * y, 1.046), (xc + .022, q * y, 1.040), (xc + .038, q * y, 1.012), (xc + .038, q * y, .965)], .005, 6))
    # the side shift's rod ends here
    ye = SHIFT_AT[1]
    ps += [slab("SHIFT EAR", MAT, rounded([(ye - .09, Z1 - .002), (ye + .10, Z1 - .002), (ye + .038, 1.29), (ye - .038, 1.29)], [0, 0, .036, .036], pick(6, 3, 1)), FRONT, x - .007, x + .007, pick(.002, 0, 0), seg=1) for x in (SHIFT_AT[2] - .043, SHIFT_AT[2] + .043)]
    ps += [tube("SHIFT PIN", "castiron", [(.080, ye, 1.25), (.196, ye, 1.25)], .022, pick(16, 8, 4)), rbox("SHIFT EAR", MAT, (.13, .22, .014), (.145, ye, Z1 + .006), .003, 1), rbox("SHIFT EAR", MAT, (.076, .012, .15), (.145, ye + .055, Z1 + .08), 0, 0)]
    # the tray the energy chain lies in
    ps += [rbox("CHAIN TRAY", "blackpaint", (.13, 1.30, .005), (.165, 2.00 - .15, 1.372), .001, 1), *(rbox("CHAIN TRAY", "blackpaint", (.005, 1.30, .05), (.165 + q * .063, 1.85, 1.395), 0, 0) for q in BOTH)]
    ps += [rbox("CHAIN TRAY", "blackpaint", (.05, .05, 1.37 - Z1 + .002), (.165, y, (1.37 + Z1) / 2), .003, 1) for y in (1.58, 2.28)]
    m = Model(ps)
    if K.close():
        for s, i in ((1, "tool.L"), (-1, "tool.R")):
            x = .300 if s > 0 else .185
            with X.level("near"):
                K.work_lamp(m, i, (x + .035, s * (OUT - .39), Z1 + .20), (.55, -s * .10, .80), size=(.15, .11, .06), bow=False)
            m.parts.append(rbox("LAMP FOOT", "blackpaint", (.02, .25, .02), (x - .005, s * (OUT - .39), Z1 + .155), .003, 1))
            m.parts.append(rbox("LAMP FOOT", "blackpaint", (.03, .05, .06), (x + .005, s * (OUT - .39), Z1 + .165), .003, 1))
    m.boxes = [((X1 - X0, 2 * OUT, Z1 - Z0), ((X0 + X1) / 2, 0, (Z0 + Z1) / 2))]
    return m


# --------------------------------------------------------------------------------------------- a sliding beam with its post (the left one)
def d_end(v):
    """y = 0 the box's end; ``sizes`` = which half of the middle beam its beam runs in (0 rear, 1 front)."""
    f = v.sizes[0]
    y0 = -POST
    xa = X0 + .020 + (.110 if f else 0)
    ya = -(SHORT / 2 - OUT) - .02
    if not X.near():
        m = Model([rbox("SLIDE BEAM", MAT, (.108, 4.0, .40), (xa + .054, -2.2, .685), 0, 0), rbox("END POST", MAT, (.24, .22, 1.33), (.215, y0, .945), 0, 0)])
        m.boxes = [((.24, .22, 1.40), (.215, y0, .95))]
        return m
    ps = [rbox("SLIDE BEAM", "blackpaint", (.108, 4.00, Z1 - ZE - .064), (xa + .054, y0 - .11 - 2.0, (ZE + Z1) / 2), .008, 2)]
    ps += [rbox("SLIDE WAY", "worn", (.080, 3.9, .002), (xa + .054, y0 - 2.12, z), 0, 0) for z in (ZE + .0315, Z1 - .0315)]
    # the end plate, ribs to the post
    ps += [rbox("END PLATE", MAT, (X1 - X0 - .02, .020, Z1 - ZE - .03), ((X0 + X1) / 2, y0 - .122, (ZE + Z1) / 2), .003, 1)]
    ps += [slab("END RIB", MAT, np.array([(y0 - .30, z), (y0 - .13, z), (y0 - .13, z + s * .14)]), FRONT, X1 - .055, X1 - .043, pick(.002, 0, 0), seg=1) for z, s in ((Z1 - .034, 1),)]
    # the post: a square tube, open above, with bolted collars and guide blocks
    x0, x1 = .092, .338
    w, t = .110, .010
    z0, z1 = .300, 1.640
    ps += [rbox("END POST", MAT, (x1 - x0, t, z1 - z0), ((x0 + x1) / 2, y0 + s * (w - t / 2), (z0 + z1) / 2), .004, 1) for s in BOTH]
    ps += [rbox("END POST", MAT, (t, 2 * (w - t) + .004, z1 - z0), (x, y0, (z0 + z1) / 2), .0, 0) for x in (x0 + t / 2 + .004, x1 - t / 2 - .004)]
    for z in (z1 - .055, z0 + .055):                                  # collars
        ps += [rbox("POST COLLAR", MAT, (x1 - x0 + .040, .014, .10), ((x0 + x1) / 2, y0 + s * (w + .006), z), .003, 1) for s in BOTH] + [rbox("POST COLLAR", MAT, (.014, 2 * w + .024, .10), (x, y0, z), .003, 1) for x in (x0 - .006, x1 + .006)]
        ps += few(X.screw((x1 + .013, y0 + a * .07, z + b * .025), (1, 0, 0), .013) for a in BOTH for b in BOTH) + few(X.screw(((x0 + x1) / 2 + a * .08, y0 + w + .013, z), (0, 1, 0), .013) for a in BOTH)
    ps += [rbox("GUIDE BLOCK", "plastic", (x1 - x0 - .034, .012, .05), ((x0 + x1) / 2, y0 + s * (w - .018), z1 - .012), 0, 0) for s in BOTH] + [rbox("GUIDE BLOCK", "plastic", (.012, .17, .05), (x, y0, z1 - .012), 0, 0) for x in (x0 + .020, x1 - .020)]
    # its foot: a short square tube forward to the box's side
    zf = .225
    ps += [rbox("POST FOOT", MAT, (x1 - x0 - .03, .17, .15), ((x0 + x1) / 2, y0, .235), .006, 1)]
    o, i = rounded([(-.075, -.07), (.075, -.07), (.075, .07), (-.075, .07)], .016, pick(4, 2, 1)), rounded([(-.063, -.058), (.063, -.058), (.063, .058), (-.063, .058)], .008, pick(3, 1, 1))
    ps.append(slab("POST FOOT", MAT, o + [y0, zf], FRONT, x0 + .03, BOX - .012, pick(.003, 0, 0), seg=1, holes=[i[::-1] + [y0, zf]]))
    ps.append(rbox("POST FOOT", MAT, (.008, .13, .12), (x1 - .02, y0, zf), 0, 0))
    ps.append(rbox("BUMPER", "rubber", (.012, .15, .030), (BOX - .008, y0, zf + .052), .003, 1))
    # where the cylinder pushes, and a guard over the hoses
    xc = LONG_X[0] if f else LONG_X[1]
    ps += lugs("CYLINDER EAR", xc, y0 - .235, 1.005, 1.075, .036, .034)
    ps += [rbox("CYLINDER EAR", MAT, (.13, .16, .014), (xc, y0 - .19, 1.072), .003, 1), slab("CYLINDER EAR", MAT, np.array([(y0 - .27, 1.078), (y0 - .105, 1.078), (y0 - .105, 1.25)]), FRONT, xc - .006, xc + .006, pick(.002, 0, 0), seg=1)]
    # warning stripes on its outer side
    where = K.plane(((x0 + x1) / 2, y0 + w + .0005, 0), (-1, 0, 0), (0, 0, 1))
    ps += X.stripes("STRIPES", [(-.105, .46), (.105, .46), (.105, 1.50), (-.105, 1.50)], where, .10, 1.0)
    ps += few(K.hose([(.13, y0 - .13, 1.12), (.12, y0 - .20, 1.20), (.115, y0 - .19, 1.45), (.13, y0 - .135, 1.62)], .009, spline=3))
    m = Model(ps)
    m.boxes = [((.24, .22, 1.40), (.215, y0, .95))]
    return m


def d_head(v):
    """The tube that floats in the post with the locks' box on it; y = 0 the box's end. ``sizes`` = one or two pairs of locks."""
    n = int(v.sizes[0])
    y0 = -POST
    top = TOPS[n]
    if not X.near():
        m = Model([rbox("HEAD POST", MAT, (.19, .17, 1.0), (.215, y0, 1.70), 0, 0), rbox("LOCK HEAD", MAT, (.42, .17, top - 2.05), (.185, y0, (top + 2.05) / 2), 0, 0)])
        m.boxes = [((.42, .17, top - 1.9), (.185, y0, (top + 1.9) / 2))]
        return m
    x0, x1 = .124, .306
    ps = [rbox("HEAD POST", "blackpaint", (x1 - x0, .164, 1.30), ((x0 + x1) / 2, y0, 1.49), .010, 2)]
    ps += [rbox("SLIDE WAY", "worn", (.12, .002, .80), ((x0 + x1) / 2, y0 + s * .0825, 1.60), 0, 0) for s in BOTH]
    ps += [tube("FLOAT ROD", "chrome", [(.105, y0 - .055, 1.55), (.105, y0 - .055, 2.08)], .012, pick(10, 6, 3)), tube("FLOAT ROD", "chrome", [(.105, y0 + .055, 1.55), (.105, y0 + .055, 2.08)], .012, pick(10, 6, 3))]
    xa, xb = -.030, BOX - .006                                        # the head: two side plates, a lid, a floor, the front with its locks
    zl = 2.075
    side = rounded([(xa, zl + .10), (xa + .13, zl), (xb, zl), (xb, top), (xa, top)], [.02, .04, .004, .012, .012], pick(4, 2, 1))
    hole = [(.055 + .035 * math.cos(a), top - .11 + .035 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    ps += [slab("LOCK HEAD", MAT, side, SIDE, *sorted((y0 + s * .088, y0 + s * .076)), pick(.003, 0, 0), seg=1, holes=[hole] if K.close() else ()) for s in BOTH]
    ps += [rbox("LOCK HEAD", MAT, (xb - xa - .010, .190, .012), ((xa + xb) / 2, y0, top + .003), .003, 1), rbox("LOCK HEAD", MAT, (xb - xa - .15, .150, .012), ((xa + xb) / 2 + .07, y0, zl + .012), 0, 0), rbox("LOCK HEAD", MAT, (.012, .151, top - zl - .11), (xa + .010, y0, (top + zl + .10) / 2), 0, 0)]
    ps += [rbox("LOCK FACE", "castiron", (.030, .150, .27), (xb - .016, y0, LOCK + .01), .004, 1)]
    ps += [slab("HEAD RIB", MAT, np.array([(y0 - .080, 1.86), (y0 - .080, 2.08), (y0 - .180, 2.08), (y0 - .165, 2.02)]), FRONT, .20, .212, pick(.002, 0, 0), seg=1)] if n < 2 else []
    lock(ps, y0, LOCK)
    ps += few(rbox("SENSOR", "plastic", (.05, .034, .034), (xb - .002, y0 + .045, LOCK - .095), .005, 1), tube("SENSOR", "zinc", [(xb + .02, y0 - .04, LOCK - .095), (xb + .034, y0 - .04, LOCK - .095)], .010, 10))
    if n == 2:                                                        # the upper box's: a housing that draws back, on a taller plate
        ps += [rbox("LOCK HOUSING", MAT, (.30, .130, .16), (xb - .155, y0, LOCK + .24), .006, 1), rbox("LOCK FACE", "castiron", (.030, .124, .15), (xb - .012, y0, LOCK + .24), .004, 1)]
        lock(ps, y0, LOCK + .24)
        ps += [rbox("GUIDE PLATE", MAT, (.012, .26, .36), (xb - .010, y0, top - .20), .004, 1), rbox("GUIDE PLATE", MAT, (.14, .26, .012), (xb - .075, y0, top - .012), .004, 1)]
    # hoses down to the post, a cover with screws on the head's outer side
    ps += few(K.hose([(xa + .02, y0 + k * .03, 2.18), (xa - .03, y0 + k * .03, 2.10), (.02, y0 + k * .03, 1.98), (.085, y0 + k * .03, 1.90), (.098, y0 + k * .03, 1.75)], .008, spline=3) for k in (-1, 0, 1))
    ps += few(rbox("HEAD COVER", MAT, (.17, .006, .16), (.19, y0 + .090, LOCK - .01), .002, 1), [X.screw((.19 + a * .07, y0 + .093, LOCK - .01 + b * .065), (0, 1, 0), .009) for a in BOTH for b in BOTH])
    m = Model(ps)
    m.boxes = [((.42, .17, top - 1.9), (.185, y0, (top + 1.9) / 2))]
    return m


def lock(ps, y, z):
    """A lock that lies in the side hole of a corner casting: its neck and its cross piece, turned to hold."""
    ps += [tube("SIDE LOCK", "worn", [(BOX - .010, y, z), (BOX + .052, y, z)], .025, pick(16, 8, 4)), rbox("SIDE LOCK", "worn", (.030, .046, .092), (BOX + .048, y, z), pick(.010, 0, 0), pick(1, 0, 0))]


def d_energy(v):
    """An energy chain along ``points``: its links, every one with a yellow eye on its side as the maker marks them."""
    P, w, h = np.array(v.points), v.wide / 2, v.thick / 2
    d = np.gradient(P, axis=0)
    U = np.stack([0 * d[:, 0], -d[:, 2], d[:, 1]], 1)
    U /= np.maximum(np.linalg.norm(U, axis=1, keepdims=True), 1e-9)
    if not X.near():
        P, U = P[[0, *range(1, len(P) - 1, 4), -1]], U[[0, *range(1, len(P) - 1, 4), -1]]
    ps = [bar("ENERGY CHAIN", "plastic", P, [(-h, -w), (h, -w), (h, w), (-h, w)], U, angle=30)]
    if K.close():
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        at = np.stack([np.interp(np.arange(.02, s[-1], .058), s, P[:, k]) for k in range(3)], 1)
        ps += [X.turned("CHAIN EYE", "signal", [(0, 0), (.011, 0), (.010, .002), (0, .002)], 6).moved(np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.0]]), a + [w - .0005, 0, 0]) for a in at]
    return ps


# --------------------------------------------------------------------------------------------- its moving parts
SHIFT, SLOPE = .60, .10


def rig_of(n):
    def rig(v, base, at):
        c = goods.GOODS[v.load].size if v.load != "none" else None
        rest = c[1] if c else SHORT                              # a box it holds says how long it is
        q = lambda part, sizes, on, p, turn=(1, 1): Put("port_side_piece", {"part": part, "sizes": tuple(sizes)}, on, tuple(p), "tool", turn)      # noqa: E731
        N = [Node("spreader", "Spreader", base, tuple(at), "slide", lambda p, _a: p["shift"], (0.0, 1.0, 0.0))]
        Q = [q("hanger", (), base, at), q("middle", (), "spreader", at)]
        rams, lines = [], []
        for s, t in ((1, "left"), (-1, "right")):
            E = plus(at, 0, s * SHORT / 2, 0)
            N += [Node(f"end_{t}", f"Spreader's {t} end", "spreader", E, "slide", lambda p, _a, s=s: s * (p.get("long", rest) - SHORT) / 2, (0.0, 1.0, 0.0)),
                  Node(f"head_{t}", f"Lock head, {t}", f"end_{t}", plus(E, .2, 0, 1.5), "slide", lambda p, _a, s=s: s * p["slope"])]
            f = 1 if s > 0 else 0
            Q += [q("end", (f,), f"end_{t}", E, (1, s)), q("head", (n,), f"head_{t}", E, (1, s))]
            xc = LONG_X[0] if f else LONG_X[1]
            rams.append(Ram(f"long_{t}", f"Spreader's cylinder, {t}", ("spreader", plus(at, xc, -s * FAR_END, 1.005)), (f"end_{t}", plus(E, xc, s * (-POST - .235), 1.005)), .038, (1.0, 0.0, 0.0)))
        rams.append(Ram("shift", "Side shift cylinder", (base, plus(at, SHIFT_AT[2], SHIFT_AT[0], 1.25)), ("spreader", plus(at, SHIFT_AT[2], SHIFT_AT[1], 1.25)), .036, (1.0, 0.0, 0.0)))
        # the energy chain: from the hanger's arm round its bend onto the tray of the beam
        z1, z2 = 1.660, 1.400
        r = (z1 - z2) / 2
        ya, yb = 1.18, 1.30

        def way(at_, p):
            a, b = at_(base, plus(at, .165, ya, z1), base), at_("spreader", plus(at, .165, yb, z2), base)
            y = (a[1] + b[1]) / 2 + .62
            t_ = np.linspace(math.pi / 2, -math.pi / 2, 11)
            return [tuple(a), *[(a[0], y + r * math.cos(k), (a[2] + b[2]) / 2 + r * math.sin(k)) for k in t_], tuple(b)]
        lines.append(Line("spreader_chain", "Energy chain", base, way, "port_energy", {"wide": .10, "thick": .040}))
        M = [*([Move("long", "Length of the box", SHORT, LONG, "m", .001, rest)] if v.load == "none" else []), Move("shift", "Box to the left", -SHIFT, SHIFT, "m", .01), Move("slope", "Left end higher", -SLOPE, SLOPE, "m", .01)]
        marks = [(f"head_{t}", plus(at, .1, s * SHORT / 2, TOPS[n])) for s, t in ((1, "left"), (-1, "right"))]
        if c:
            z = LOCK + .058
            N.append(Node("box", "Box it carries", "spreader", plus(at, BOX, 0, LOCK), "x", lambda p, _a: math.degrees(math.asin(2 * p["slope"] / (p.get("long", rest) - 2 * POST)))))
            for k in range(n):
                Q += load_put(v, "box", plus(at, BOX + .002, 0, z - c[2] + k * (c[2] + .002)))
        g = Rig(M, N, Q, rams, lines, marks=marks)
        return g
    return rig


def box_of(n):
    def box(v):
        if v.load == "none":
            return (0.0, -SHORT / 2 - .05, .13), (BOX + .06, SHORT / 2 + .05, TOPS[n])
        a, b, c = goods.GOODS[v.load].size
        z = LOCK + .058 - c
        return (0.0, -b / 2 - .05, z), (BOX + a, b / 2 + .05, max(TOPS[n], z + n * c))
    return box


@drawn
def piece(v):
    return {"hanger": d_hanger, "middle": d_middle, "end": d_end, "head": d_head}[v.part](v)


MOVES = (Move("long", "Length of the box", SHORT, LONG, "m", .001, SHORT), Move("shift", "Box to the left", -SHIFT, SHIFT, "m", .01), Move("slope", "Left end higher", -SLOPE, SLOPE, "m", .01))


def _tool(i, label, n, takes, weight):
    return Tool(i, label, None, carried="level", weight=weight, asks=("lifts", "face"), heads=("carriage",), box=box_of(n), rig=rig_of(n), takes=takes, mass=lambda v: 0.0, least=lambda v: n * load_mass(v), moves=MOVES,
                fields=(carries("c20", "c40", often=2),))


MODULES = (Shape("port_side_piece", "Side spreader", piece, asks=("part", "sizes")), Shape("port_energy", "Energy chain", drawn(d_energy), asks=("points", "wide", "thick")),
           _tool("port_side", "Side spreader, one empty box", 1, (7.0, 12.0), 5), _tool("port_side_two", "Side spreader, two empty boxes", 2, (8.5, 12.0), 1))

