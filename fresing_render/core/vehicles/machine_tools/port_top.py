"""The frame that holds a full container from above on a mast (task 0891e): 20 to 40 ft, up to 45 t under it.

Two tall arms stand on the mast's carriage; on each a slide (``reach``) with a sleeve; through both sleeves goes the cross tube of the upper frame, which
slides in them (``shift``); under its corners hangs the container frame on four cylinders (``slope`` leans it): two beams beside each other, out of their ends
the sliding beams with the cross-beams and their four locks (``long``, ``locks``). x = 0 the carriage's front, z = 0 the ground while the mast is down; the
frame's pieces are drawn from the middle of the box's upper side.
"""
from __future__ import annotations

from types import GeneratorType

from .. import port_kit as X
from ..kit import FRONT, SIDE, TOP, Model, rbox
from ..port_kit import BOTH, K, drawn, math, np, pick, rounded, slab, tube
from ._kit import Move, Node, Put, Ram, Rig, Shape, Tool, carries, goods, load_mass, load_put, plus
from .containers import ACROSS, LOCKS

MAT = "greypaint"
LO, HI = LOCKS["c20"], LOCKS["c40"]
LOW = 2.30                              # the box's upper side as the mast is down
XC = 1.50                               # the box's middle before the carriage
TUBE = (.31, 3.80, .165)                # the cross tube: x, z, radius
ARM = .47                               # the arms' and sleeves' middle to each side
B0, B1 = .205, .665                     # the beams' lower and upper side over the box
BX = ((-.545, -.075), (.075, .545))     # the two beams, along the machine
PUSH, PUSH_AT, PUSH_Z = .058, 2.10, .440              # the push cylinders: so far beside their beam, their eye's place from the middle
OUT = 2.62                              # half their length
HANG = (-.70, .70, 1.33)                # the four cylinders: rear x, front x, y
TOPZ = TUBE[1] - LOW                    # the cross tube over the box's upper side


def few(*ps) -> list:
    """``port_kit.few`` that also takes a row of pieces as it is made."""
    return X.few(*(list(p) if isinstance(p, GeneratorType) else p for p in ps))


def side(name, o, y0, y1, r=.003, holes=(), mat=MAT):
    return slab(name, mat, np.asarray(o, float), SIDE, y0, y1, pick(r, 0, 0), seg=1, holes=holes if K.close() else ())


def front(name, o, x0, x1, r=.003, holes=(), mat=MAT):
    return slab(name, mat, np.asarray(o, float), FRONT, x0, x1, pick(r, 0, 0), seg=1, holes=holes if K.close() else ())


def cap(name, at, half, r, mat, to=1, edge=.008) -> list:
    """The outer half of ``port_kit.boss``: what lies against a plate is not drawn."""
    e = edge if K.close() else 0
    p = [(r, -half), (r, half - e), (r - .29 * e, half - .29 * e), (r - e, half), (0, half)] if e else [(r, -half), (r, half), (0, half)]
    n = pick(28, 12, 8)
    a = K._revolved(name, mat, p, n, max(32, 380 / n))               # left open at its back
    return [(a if to > 0 else a.mirrored()).moved(t=at)]


def both(left):
    return left + [a.mirrored() for a in left]


# --------------------------------------------------------------------------------------------- on the carriage
def d_hanger(v):
    """The two arms with the ways of the slides on top."""
    if not X.near():
        m = Model([rbox("HANGER ARM", MAT, (.16, .20, 2.85), (.085, s * ARM, 1.85), 0, 0) for s in BOTH] + [rbox("HANGER WAY", MAT, (.60, .26, .32), (.33, s * ARM, 3.10), 0, 0) for s in BOTH] + [rbox("HANGER BEAM", MAT, (.09, 1.3, .3), (.05, 0, 1.2), 0, 0)])
        m.boxes = [((.17, .20, 3.0), (.085, s * ARM, 1.9)) for s in BOTH]
        return m
    left = []
    o = rounded([(.004, .42), (.17, .42), (.20, .60), (.17, 1.10), (.17, 2.55), (.66, 2.93), (.66, 3.27), (.004, 3.27)], [0, .05, .10, .12, .22, .05, .02, .03], pick(5, 3, 1))
    for y in (ARM - .125, ARM + .100):                                # each arm = two plates and what closes them
        left.append(side("HANGER ARM", o, y, y + .025, .004))
    left += [rbox("HANGER ARM", MAT, (.018, .200, 2.1), (.155, ARM, 1.52), .0, 0), rbox("HANGER ARM", MAT, (.018, .200, 2.6), (.016, ARM, 1.75), 0, 0)]
    left += [rbox("HANGER WAY", MAT, (.60, .200, .020), (.345, ARM, z), .002, 1) for z in (2.985,)]
    left += [rbox("SLIDE BLOCK", "plastic", (.58, .012, .05), (.345, ARM + s * .092, z), 0, 0) for s in BOTH for z in (3.02, 3.22)]
    left += [*cap("HANGER ARM", (.10, ARM + .133, 1.72), .008, .075, MAT)] + X.pin("HANGER PIN", (.10, ARM, 1.72), .150, .040, keeper=1, turn=60, side=(1,))
    left += few(X.screw((x, ARM + .125, z), (0, 1, 0), .020) for x in (.24, .36, .48, .60) for z in (3.03, 3.21))
    # its hold on the carriage: a wide foot with bolts, a claw above
    left += [front("HANGER FOOT", rounded([(ARM - .30, .44), (ARM + .20, .44), (ARM + .20, .78), (ARM + .13, .90), (ARM - .20, .90), (ARM - .30, .70)], .03, pick(4, 2, 1)), .001, .034, .004), front("HANGER FOOT", rounded([(ARM - .22, 1.42), (ARM + .20, 1.42), (ARM + .20, 1.82), (ARM - .22, 1.82)], .03, pick(4, 2, 1)), .001, .034, .004)]
    left += few(X.screw((.034, ARM + y, z), (1, 0, 0), .030) for y in (-.24, .165) for z in (.52, .64)) + few(X.screw((.034, ARM + y, z), (1, 0, 0), .030) for y in (-.175, .165) for z in (1.50, 1.62, 1.74))
    left += [tube("WELD", MAT, [(.036, ARM + s * .128, .60), (.036, ARM + s * .128, 1.40)], .007, 5) for s in BOTH] if K.close() else []
    ps = both(left)
    # beams between the arms, the reach cylinders' feet, the distributor
    for z, h in ((.66, .26), (2.30, .22), (2.78, .14)):
        ps += [rbox("HANGER BEAM", MAT, (.10, 2 * ARM - .24, h), (.070, 0, z), .006, 1)]
    ps += both([side("REACH EAR", rounded([(.115, 2.18), (.115, 2.42), (.215, 2.37), (.235, 2.30), (.20, 2.24)], [0, 0, .04, .05, .04], pick(3, 2, 1)), .20 + s * .052 - .008, .20 + s * .052 + .008) for s in BOTH] + [tube("REACH PIN", "castiron", [(.185, .125, 2.31), (.185, .275, 2.31)], .024, pick(14, 8, 4))])
    ps += [rbox("VALVE BLOCK", "castiron", (.09, .34, .14), (.075, 0, 1.45), .006, 1), rbox("VALVE PLATE", "blackpaint", (.012, 2 * ARM - .24, .30), (.030, 0, 1.45), .002, 1)]
    for k in range(5):
        y = (k - 2) * .062
        ps += few(rbox("VALVE COIL", "plastic", (.048, .046, .07), (.075, y, 1.55), .007, 1), tube("VALVE NUT", "zinc", [(.075, y, 1.585), (.075, y, 1.60)], .012, 6))
        ps += few(K.hose([(.12, y, 1.45), (.165, y, 1.46), (.185, y * .9, 1.60), (.150, y * .8, 1.86), (.140, y * .7, 2.12), (.155, y * .6, 2.62)], .010, spline=3))
    m = Model(ps)
    m.boxes = [((.17, .20, 3.0), (.085, s * ARM, 1.9)) for s in BOTH]
    return m


def d_slide(v):
    """What goes out along the arms' ways: two slides with their sleeves, a beam between them."""
    x, z, r = TUBE
    if not X.near():
        m = Model([rbox("TUBE SLEEVE", MAT, (2.5 * r, .20, 2.5 * r), (x, s * ARM, z), 0, 0) for s in BOTH] + [rbox("SLIDE ARM", MAT, (.30, .14, .6), (x, s * ARM, 3.35), 0, 0) for s in BOTH])
        m.boxes = [((.4, .2, .8), (x, s * ARM, 3.6)) for s in BOTH]
        return m
    n = pick(20, 14, 8)
    ring = [(x + r * 1.42 * math.cos(a), z + r * 1.42 * math.sin(a)) for a in np.linspace(-.18 * math.pi, 1.18 * math.pi, n)]
    o = [(x - .16, 3.06), (x + .20, 3.06), (x + .20, 3.30), *ring, (x - .16, 3.30)]
    hole = [(x + (r + .004) * math.cos(a), z + (r + .004) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
    left = [side("SLIDE ARM", o, ARM + s * .066 - .013, ARM + s * .066 + .013, .004, [hole]) for s in BOTH]
    left += [rbox("SLIDE ARM", MAT, (.40, .150, .16), (x + .02, ARM, 3.115), .004, 1), rbox("SLIDE ARM", MAT, (.018, .108, .34), (x + .188, ARM, 3.32), 0, 0), rbox("SLIDE ARM", MAT, (.018, .108, .34), (x - .148, ARM, 3.32), 0, 0)]
    left += [K._revolved("TUBE SLEEVE", MAT, [(r + .040, -.095), (r + .040, .095)], pick(34, 18, 8), pick(32, 32, 48)).moved(t=(x, ARM, z))]
    left += [K._revolved("TUBE SLEEVE", MAT, p, pick(34, 18, 8), pick(32, 32, 48)).moved(t=(x, ARM, z)) for p in ([(r + .004, -.112), (r + .062, -.112), (r + .062, -.090), (r + .038, -.090)], [(r + .038, .090), (r + .062, .090), (r + .062, .112), (r + .004, .112)])]
    left += few(tube("GREASE NIPPLE", "zinc", [(x, ARM, z + r + .038), (x, ARM, z + r + .060)], .007, 8))
    left += [side("REACH EAR", rounded([(.17, 3.16), (.40, 3.16), (.395, 3.02), (.33, 2.975), (.265, 3.02)], [0, 0, .04, .05, .04], pick(3, 2, 1)), .20 + s * .052 - .008, .20 + s * .052 + .008) for s in BOTH] + [tube("REACH PIN", "castiron", [(.33, .125, 3.03), (.33, .275, 3.03)], .024, pick(14, 8, 4))]
    left += [rbox("SLIDE BEAM", MAT, (.26, ARM - .06, .020), (.29, ARM / 2 - .02, 3.165), 0, 0)]
    ps = both(left)
    ps += [rbox("SLIDE BEAM", MAT, (.13, 2 * ARM - .14, .13), (.29, 0, 3.235), .006, 1)]
    m = Model(ps)
    m.boxes = [((.4, .2, .8), (x, s * ARM, 3.6)) for s in BOTH]
    return m


# --------------------------------------------------------------------------------------------- the upper frame; 0 = the middle of the box's upper side
def d_upper(v):
    x, z, r = TUBE[0] - XC, TOPZ, TUBE[2]
    xr, xf, yh = HANG
    if not X.near():
        m = Model([rbox("UPPER FRAME", MAT, (xf + .16 - x, .10, .24), ((x + xf + .16) / 2, s * (yh - .16), z), 0, 0) for s in BOTH] + [tube("CROSS TUBE", MAT, [(x, -yh + .05, z), (x, yh - .05, z)], r, 6), rbox("UPPER BEAM", MAT, (.16, 2 * yh, .24), (xf - .02, 0, z - .02), 0, 0)])
        m.boxes = [((xf - x, .10, .24), ((x + xf) / 2, s * (yh - .16), z)) for s in BOTH] + [((.3, 2 * yh, .3), (x, 0, z)), ((.16, 2 * yh, .24), (xf, 0, z))]
        return m
    ye = yh - .10                                                     # the side plates' middle
    n = pick(16, 9, 4)
    # the side plate: a big round end at the tube, a hump, thinner towards the front
    end = [(x + 1.62 * r * math.cos(a), z + 1.62 * r * math.sin(a)) for a in np.linspace(.40 * math.pi, 1.42 * math.pi, n)]
    lowr = rounded([(x + .30, z - .13), (xf + .12, z - .16), (xf + .12, z + .085), (x + .95, z + .10), (x + .50, z + .20)], [.10, .05, .03, .25, .20], pick(5, 3, 1))
    o = [*lowr, *end]
    left = [side("UPPER FRAME", o, ye + s * .058 - .012, ye + s * .058 + .012, .004) for s in BOTH]
    left += [rbox("UPPER FRAME", MAT, (xf - x - .36, .106, .018), ((x + xf) / 2 + .22, ye, z - .138), 0, 0), slab("UPPER FRAME", MAT, np.array([(x + .85, ye - .056), (xf + .10, ye - .056), (xf + .10, ye + .056), (x + .85, ye + .056)]), TOP, z + .064, z + .082, 0)]
    n, R = pick(28, 12, 6), r * 1.06
    left += [K._revolved("CROSS TUBE", MAT, [(R, .055), (R, .092), (R - .006, .098), (r * .66, .098), (r * .66, .106), (r * .60, .112), (0, .112)] if K.close() else [(R, .055), (R, .098), (0, .098)], n, max(32, 380 / n)).moved(t=(x, ye, z))]          # its cap, a cover on it
    left += few(X.screw((x + r * .46 * math.cos(a), ye + .112, z + r * .46 * math.sin(a)), (0, 1, 0), .020) for a in (.5, 2.07, 3.64, 5.21))
    # the cylinders' upper ears: in front on the beam, at the rear on the side plates
    for xh in (xr, xf):
        s0 = rounded([(yh - .055, TOPH + .10), (yh + .055, TOPH + .10), (yh + .055, TOPH - .005), (yh + .03, TOPH - .055), (yh - .03, TOPH - .055), (yh - .055, TOPH - .005)], [0, 0, .03, .03, .03, .03], pick(3, 2, 1))
        left += [front("HANG EAR", s0, xh + s * .054 - .010, xh + s * .054 + .010) for s in BOTH] + [rbox("HANG EAR", MAT, (.13, .13, .016), (xh, yh, TOPH + .092), 0, 0)]
        left += [tube("HANG PIN", "castiron", [(xh - .082, yh, TOPH), (xh + .082, yh, TOPH)], .028, pick(14, 8, 4)), tube("HANG PIN", "zinc", [(xh + .080, yh, TOPH), (xh + .090, yh, TOPH)], .038, pick(14, 8, 4))]
        left += [rbox("HANG EAR", MAT, (.13, .10, .10), (xh, yh - .055, TOPH + .045), .004, 1)] if xh < 0 else []
    # a lamp under the frame's front corner, an eye on top
    left += [side("LIFTING EYE", rounded([(xf - .12, z + .075), (xf + .02, z + .075), (xf - .01, z + .19), (xf - .09, z + .19)], [0, 0, .05, .05], pick(3, 2, 1)), ye - .012, ye + .012, .003, [K.circle(xf - .05, z + .145, .025, 14)] if K.close() else ())]
    ps = both(left)
    ps.append(tube("CROSS TUBE", MAT, [(x, -ye, z), (x, ye, z)], r, pick(34, 18, 8)))
    ps.append(tube("CROSS TUBE", "worn", [(x, -ARM - .38, z), (x, ARM + .38, z)], r + .0015, pick(34, 18, 8)))
    # the front beam, the slanting stays, a rail for the hoses
    ps += [rbox("UPPER BEAM", MAT, (.17, 2 * ye + .02, .24), (xf - .02, 0, z - .025), .008, 1), rbox("UPPER BEAM", MAT, (.17, 2 * yh + .13, .10), (xf - .0, 0, z - .11), .008, 1)]
    for s in BOTH:
        a, b = np.array([x + r * .8, s * .12, z - .02]), np.array([xf - .09, s * (ye - .10), z - .05])
        ps.append(tube("STAY", MAT, [a, b], .048, pick(16, 8, 4)))
        ps += few(rbox("STAY PLATE", MAT, (.10, .16, .016), (xf - .14, s * (ye - .14), z - .05), .003, 1))
    for k in range(4):
        y = (k - 1.5) * .034
        ps += few(K.hose([(x - .10, y, z - .50), (x - .02, y, z - .22 - .0), (x + .24, y, z + .02), (x + .55, y, z + .05), (.05, y, z + .02), (.09, y, z - .20), (.02, y, B1 + .20)][2:], .011, spline=3))
    ps += few(rbox("HOSE CLAMP", "plastic", (.03, .16, .034), (x + .55, 0, z + .05), .005, 1), rbox("HOSE RAIL", "blackpaint", (.05, 2 * ye - .8, .012), (x + .55, 0, z + .030), .002, 1))
    m = Model(ps)
    if K.close():
        for s in BOTH:
            with X.level("near"):
                K.work_lamp(m, "frame.L" if s > 0 else "frame.R", (xf + .03, s * .55, z - .22), (.30, 0, -1), size=(.16, .11, .065))
    m.boxes = [((xf - x, .10, .24), ((x + xf) / 2, s * (yh - .16), z)) for s in BOTH] + [((.3, 2 * yh, .3), (x, 0, z)), ((.16, 2 * yh, .24), (xf, 0, z))]
    return m


TOPH = TOPZ - .19                       # the hanging cylinders' upper pins
LOWH = .53                              # … and their lower ones


# --------------------------------------------------------------------------------------------- the container frame
def d_beams(v):
    """The two beams beside each other, open at their ends, held together in the middle and by the collars."""
    if not X.near():
        m = Model([rbox("FRAME BEAM", MAT, (b - a, 2 * OUT, B1 - B0), ((a + b) / 2, 0, (B0 + B1) / 2), 0, 0) for a, b in BX])
        m.boxes = [((b - a, 2 * OUT, B1 - B0), ((a + b) / 2, 0, (B0 + B1) / 2)) for a, b in BX]
        return m
    ps, left, t = [], [], .014
    for a, b in BX:
        ps += [rbox("FRAME BEAM", MAT, (t, 2 * OUT, B1 - B0 - .02), (x, 0, (B0 + B1) / 2), 0, 0) for x in (a + .012, b - .012)]
        ps += [rbox("FRAME BEAM", MAT, (b - a, 2 * OUT, t), ((a + b) / 2, 0, z), .003, 1) for z in (B0 + t / 2, B1 - t / 2)]
        ps += few(tube("WELD", MAT, [(x, -OUT, z), (x, OUT, z)], .006, 5) for x in (a + .004, b - .004) for z in (B0 + t, B1 - t))
        ps += [rbox("BEAM INSIDE", "dark", (b - a - .05, .006, B1 - B0 - .04), ((a + b) / 2, (-1 if a > 0 else 1) * (OUT - .30), (B0 + B1) / 2), 0, 0)]
        c = [(a - .022, B0 - .022), (b + .022, B0 - .022), (b + .022, B1 + .022), (a - .022, B1 + .022)]
        h = [(a + .004, B0 + .004), (b - .004, B0 + .004), (b - .004, B1 - .004), (a + .004, B1 - .004)]
        for y in (OUT - .020, OUT - .36):                             # collars at the ends
            left.append(slab("BEAM COLLAR", MAT, np.array(c), SIDE, y, y + .022, pick(.003, 0, 0), seg=1, holes=[h[::-1]]) if K.close() else rbox("BEAM COLLAR", MAT, (b - a + .044, .022, .022), ((a + b) / 2, y + .011, B1 + .011), 0, 0))
        left += [rbox("SLIDE BLOCK", "plastic", (b - a - .10, .030, .022), ((a + b) / 2, OUT + .010, z), 0, 0) for z in (B0 + .030, B1 - .030)]
        out = a if a < 0 else b
        q = -1 if a < 0 else 1
        # what makes them stronger: a plate along the upper half, low plates at the hangers, their edges in a wave
        w = lambda y0, y1, z0, z1, n=pick(8, 3, 1): [(y0 + (y1 - y0) * k / n, z0 + (z1 - z0) * (1 - math.cos(math.pi * k / n)) / 2) for k in range(n + 1)]                    # noqa: E731
        o = [(-1.72, B0 + .03), (1.72, B0 + .03), *w(1.72, 1.52, B0 + .10, B0 + .24), *w(1.05, .82, B0 + .24, B0 + .12), *w(-.82, -1.05, B0 + .12, B0 + .24), *w(-1.52, -1.72, B0 + .24, B0 + .10)]
        ps.append(front("BEAM PLATE", o, *sorted((out - q * .006, out + q * .008)), .002))
        # the hanging cylinders' lower brackets
        xh, yh = (HANG[0] if q < 0 else HANG[1]), HANG[2]
        o = [(out - q * .01, B0 + .02), (xh - q * .02, B0 + .04), (xh + q * .055, LOWH - .06), (xh + q * .055, LOWH + .03), (xh, LOWH + .055), (out - q * .01, LOWH + .10)]
        o = np.array(o if q > 0 else o[::-1])
        left += [slab("HANG BRACKET", MAT, o, SIDE, yh + s * .062 - .011, yh + s * .062 + .011, pick(.003, 0, 0), seg=1, holes=[K.circle(out + q * PUSH, PUSH_Z, .054, pick(14, 8, 6))]) for s in BOTH]          # the push cylinder runs through them
        left += [tube("HANG PIN", "castiron", [(xh, yh - .092, LOWH), (xh, yh + .092, LOWH)], .028, pick(14, 8, 4)), rbox("HANG BRACKET", MAT, (abs(xh - out) - .01, .12, .014), ((xh + out) / 2, yh, B0 + .055), 0, 0)]
        # the cylinder that pushes this beam's end out lies beside it: its eye's bracket here
        ps += [rbox("PUSH BRACKET", MAT, (.012, .10, .13), (out + q * (PUSH - .030 + k), -q * PUSH_AT, PUSH_Z), 0, 0) for k in (0, .060)]
        ps += [rbox("PUSH BRACKET", MAT, (.100, .014, .13), (out + q * PUSH, -q * (PUSH_AT + .05), PUSH_Z), .002, 0), tube("PUSH PIN", "castiron", [(out + q * (PUSH - .045), -q * PUSH_AT, PUSH_Z), (out + q * (PUSH + .045), -q * PUSH_AT, PUSH_Z)], .020, pick(12, 6, 4))]
        ps += [rbox("CYLINDER CLAMP", MAT, (.100, .030, .022), (out + q * .046, q * y, PUSH_Z - .048), 0, 0) for y in (-.60, 1.10)]
    ps += both(left)
    # between them: cross plates, pipes, the valve box, the chain for the hoses
    ps += [rbox("FRAME TIE", MAT, (.17, .30, .016), (0, y, z), 0, 0) for y in (-2.0, -.75, .75, 2.0) for z in (B1 - .010, B0 + .012)]
    ps += [rbox("FRAME TIE", MAT, (.17, .020, B1 - B0 - .03), (0, y, (B0 + B1) / 2), 0, 0) for y in (-.75, .75)]
    ps += [p for k in range(3) for p in X.pipe([((k - 1) * .036, -2.3, B1 + .030), ((k - 1) * .036, .0, B1 + .030), ((k - 1) * .036, 2.3, B1 + .030)], .012)]
    ps += few(X.clamp((0, y, B1 + .012), (0, 0, 1), (0, 1, 0), 3, .036, .012) for y in (-1.9, -1.0, 1.0, 1.9))
    ps += [rbox("VALVE BOX", "blackpaint", (.34, .46, .16), (.31, 0, B1 + .08), .014, pick(1, 1, 0)), rbox("CONTROL BOX", "galv", (.26, .38, .17), (-.31, .10, B1 + .085), .010, pick(1, 1, 0)), rbox("CONTROL BOX", "galv", (.27, .39, .012), (-.31, .10, B1 + .172), .003, 1)]
    ps += few(X.screw((.31 + a * .15, b * .20, B1 + .16), (0, 0, 1), .010) for a in BOTH for b in BOTH)
    ps += few(K.hose([(-.31, .10 + k * .05, B1 + .06), (-.31 + .16, .10 + k * .04, B1 + .05), (-.05, .12 + k * .03, B1 + .045)], .009) for k in (-1, 0, 1))
    ps += few(front("LIFTING EYE", rounded([(y - .10, B1 - .01), (y + .10, B1 - .01), (y + .045, B1 + .13), (y - .045, B1 + .13)], [0, 0, .045, .045], 3), x - .011, x + .011, .003, [K.circle(y, B1 + .08, .026, 10)], "signal") for x in (BX[0][0] + .06, BX[1][1] - .06) for y in (-2.05, 2.05))
    m = Model(ps)
    m.boxes = [((b - a, 2 * OUT, B1 - B0), ((a + b) / 2, 0, (B0 + B1) / 2)) for a, b in BX]
    return m


def d_end(v):
    """The left end: its long sliding beam in the front one of the two and the cross-beam with its locks' housings. y = 0 the locks' line."""
    e = ACROSS / 2 + .115
    z0, z1 = .052, .330                                               # the cross-beam's box
    s0, s1 = B0 + .040, B1 - .040
    long, own = 4.95, BX[1:]                                          # it reaches past the middle: at 40 ft 1.6 m of it are still inside
    ps = [rbox("SLIDE BEAM", "blackpaint", (b - a - .060, long, s1 - s0), ((a + b) / 2, -long / 2, (s0 + s1) / 2), pick(.012, .012, 0), pick(1, 1, 0)) for a, b in own]
    if not X.near():
        m = Model([*ps, rbox("END BEAM", MAT, (2 * e, .27, z1 - z0), (0, 0, (z0 + z1) / 2), 0, 0)])
        m.boxes = [((2 * e, .27, z1 - z0), (0, 0, (z0 + z1) / 2))]
        return m
    ps += [rbox("SLIDE WAY", "worn", (.14, long - .25, .002), ((a + b) / 2, -long / 2, s1 + .0008), 0, 0) for a, b in own]
    t, y0, y1 = .016, -.135, .135
    ps += [rbox("END BEAM", MAT, (2 * e, t, z1 - z0), (0, y, (z0 + z1) / 2), .003, 1) for y in (y0 + t / 2, y1 - t / 2)] + [rbox("END BEAM", MAT, (2 * e - .012, y1 - y0 - 2 * t + .004, t), (0, 0, z), 0, 0) for z in (z0 + t / 2, z1 - t / 2)]
    ps += few(tube("WELD", MAT, [(-e, y, z1 - .001), (e, y, z1 - .001)], .006, 5) for y in (y0 + t, y1 - t))
    # the plate that carries the sliding beams, its sides falling to the ends; ribs
    o = rounded([(-1.02, z1 - .002), (1.02, z1 - .002), (.60, s1 + .035), (-.60, s1 + .035)], [0, 0, .10, .10], pick(6, 2, 1))
    ps += [side("END PLATE", o, y1 - .016, y1, .004), side("END PLATE", o, y0, y0 + .016, .004)]
    ps += [rbox("END PLATE", MAT, (1.13, y1 - y0 - .03, .014), (0, 0, s1 + .024), 0, 0)]
    ps += [rbox("END RIB", MAT, (.014, y1 - y0 - .03, s1 + .03 - z1), (x, 0, (z1 + s1 + .03) / 2), 0, 0) for x in (-.59, -.04, .04, .59)]
    ps += [slab("END RIB", MAT, np.array([(q * .60, s1 - .01), (q * .98, z1 + .016), (q * .60, z1 + .016)][::1 if q < 0 else -1]), SIDE, -.012, .012, 0) for q in BOTH]
    # stripes on its outer face
    where = K.plane((0, y1 + .0008, 0), (-1.0, 0, 0), (0, 0, 1.0))
    for q in BOTH:
        a, c = .03, e - .03
        pane = [(q * a, z0 + .018), (q * c, z0 + .018), (q * c, z1 - .018), (q * a, z1 - .018)]
        ps += X.stripes("STRIPES", pane if q > 0 else pane[::-1], where, .11, q * 1.0, ("ink", "signal"))
    for q in BOTH:                                                    # the locks' housings at the ends
        x = q * ACROSS / 2
        ps += [rbox("LOCK HOUSING", MAT, (.215, .29, .20), (x, 0, z0 + .085), .010, pick(1, 1, 0)), rbox("LOCK SHOE", "castiron", (.165, .15, .050), (x, 0, .030), .006, 1)]
        ps += [X.turned("LOCK HOUSING", "castiron", [(.030, 0), (.075, 0), (.072, .018), (.030, .018)], pick(24, 10, 6)).moved(np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]]), (x, 0, z1))]
        ps += [tube("LOCK SHAFT", "worn", [(x, 0, z1), (x, 0, z1 + .045)], .026, pick(14, 7, 4)), slab("LOCK LEVER", "zinc", rounded([(x - .03, -.03), (x + .03, -.03), (x + .022, .10), (x - .022, .10)], [.03, .03, .022, .022], pick(5, 2, 1)), TOP, z1 + .026, z1 + .038, 0)]
        ps += few(rbox("SENSOR", "plastic", (.034, .05, .034), (x - q * .10, .0, z1 + .018), 0, 0), rbox("SENSOR", "signal", (.022, .022, .05), (x - q * .055, .055, .045), .004, 1))
        # guide flaps beside the lock: on the outer face, and across the end
        o = rounded([(x - .07, -.15), (x + .07, -.15), (x + .10, .0), (x + .10, z0 + .055), (x - .10, z0 + .055), (x - .10, .0)], pick([.03, .03, .05, .01, .01, .05], 0, 0), pick(4, 1, 1))
        ps += [side("GUIDE FLAP", o, y1 + .002, y1 + .016, .003)]
        ps += few(X.screw((x + a * .065, y1 + .016, z0 + .025), (0, 1, 0), .018) for a in BOTH)
        ps += [front("GUIDE FLAP", rounded([(-.07, -.15), (.07, -.15), (.10, .02), (.10, .20), (-.10, .20), (-.10, .02)], pick([.03, .03, .05, .01, .01, .05], 0, 0), pick(4, 1, 1)), *sorted((q * (e + .002), q * (e + .016))), .003)]
        ps += few(X.screw((q * (e + .016), a * .06, z0 + .10), (q, 0, 0), .018) for a in BOTH)
        # rods to the locks
        ps += few(tube("LOCK ROD", "zinc", [(x - q * .0, .075, z1 + .045), (q * .10, .075, z1 + .045)], .009, 8))
    ps += [rbox("LOCK CYLINDER", "blackpaint", (.30, .055, .055), (0, .075, z1 + .045), .010, pick(2, 1, 0))]
    # where the push cylinders hold, and the marks for the driver
    xp = BX[1][1] + PUSH
    ps += [rbox("ROD BRACKET", MAT, (.012, .13, .12), (xp + k, y0 - .055, PUSH_Z), .003, 1) for k in (-.030, .030)] + [tube("ROD PIN", "castiron", [(xp - .045, y0 - .080, PUSH_Z), (xp + .045, y0 - .080, PUSH_Z)], .018, pick(12, 6, 4))]
    m = Model(ps)
    if K.close():
        for q in BOTH:
            with X.level("light"):
                K.work_lamp(m, f"end.{'F' if q > 0 else 'B'}", (q * .80, y0 - .05, z1 + .02), (0, -.35, -1), size=(.12, .09, .055), bow=False)
            m.parts.append(rbox("LAMP FOOT", "blackpaint", (.05, .05, .05), (q * .80, y0 - .018, z1 + .02), 0, 0))
    m.boxes = [((2 * e, .27, z1 - z0), (0, 0, (z0 + z1) / 2))]
    return m


# --------------------------------------------------------------------------------------------- its moving parts
REACH, SHIFT, SLOPE = .24, .20, 5.0


def rig(v, base, at):
    lo = LOCKS.get(v.load, LO)                              # a box it holds says how long it is
    C = plus(at, XC, 0, LOW)                                          # the middle of the box's upper side
    q = lambda part, on, p, turn=(1, 1), M=(1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0): Put("port_top_piece", {"part": part}, on, tuple(p), "tool", turn, M)      # noqa: E731
    N = [Node("top_reach", "Container frame, forward", base, tuple(at), "slide", lambda p, _a: p["reach"], (1.0, 0.0, 0.0)), Node("top_shift", "Container frame, to the side", "top_reach", C, "slide", lambda p, _a: p["shift"], (0.0, 1.0, 0.0)),
         Node("top_frame", "Container frame", "top_shift", plus(C, 0, 0, (B0 + B1) / 2), "x", lambda p, _a: p["slope"])]
    Q = [q("hanger", base, at), q("slide", "top_reach", at), q("upper", "top_shift", C), q("beams", "top_frame", C)]
    half = (-1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, 1.0)
    for s, name in ((1, "left"), (-1, "right")):
        on, P = f"top_{name}", plus(C, 0, s * LO / 2, 0)
        N.append(Node(on, f"Frame's {name} end", "top_frame", P, "slide", lambda p, _a, s=s: s * (p.get("long", lo) - LO) / 2, (0.0, 1.0, 0.0)))
        Q.append(q("end", on, P) if s > 0 else q("end", on, P, (1, 1), half))
        for e, end in ((1, "front"), (-1, "back")):
            L = plus(P, e * ACROSS / 2, 0, 0)
            N.append(Node(f"lock_{name}_{end}", f"Lock, {name} {end}", on, L, "z", lambda p, _a: p["locks"]))
            Q.append(Put("port_frame", {"part": "lock", "sizes": ()}, f"lock_{name}_{end}", L, "tool"))
    rams = [Ram(f"hang_{a}_{b}", f"Hanging cylinder, {a} {b}", ("top_shift", plus(C, x, s * HANG[2], TOPH)), ("top_frame", plus(C, x, s * HANG[2], LOWH)), .040, (1.0, 0.0, 0.0)) for s, a in ((1, "left"), (-1, "right")) for x, b in ((HANG[1], "front"), (HANG[0], "back"))]
    rams += [Ram(f"reach_{a}", f"Reach cylinder, {a}", (base, plus(at, .185, s * .20, 2.31)), ("top_reach", plus(at, .33, s * .20, 3.03)), .036) for s, a in ((1, "left"), (-1, "right"))]
    xp, zp = BX[1][1] + PUSH, PUSH_Z
    rams += [Ram(f"push_{t}", f"Cylinder of the {t} end", ("top_frame", plus(C, s * xp, -s * PUSH_AT, zp)), (f"top_{t}", plus(C, s * xp, s * (LO / 2 - .135 - .080), zp)), .036, (1.0, 0.0, 0.0)) for s, t in ((1, "left"), (-1, "right"))]
    M = [*([Move("long", "Between the locks", LO, HI, "m", .001, lo)] if v.load == "none" else []), Move("reach", "Frame forward", 0.0, REACH, "m", .01), Move("shift", "Frame to the side", -SHIFT, SHIFT, "m", .01), Move("slope", "Left side higher", -SLOPE, SLOPE, "°", .5), Move("locks", "Locks turned", 0.0, 90.0, "°", 1.0, 0.0 if v.load == "none" else 90.0)]
    c = goods.GOODS[v.load].size if v.load != "none" else None
    if c:
        Q += load_put(v, "top_frame", plus(C, -c[0] / 2, 0, -c[2] - .001))
    return Rig(M, N, Q, rams, [], marks=[("top_shift", plus(C, TUBE[0] - XC, 0, TOPZ + .24))])


def box(v):
    if v.load == "none":
        return (0.0, -3.10, .70), (XC + 1.29, 3.10, TUBE[1] + .27)
    a, b, c = goods.GOODS[v.load].size
    return (0.0, -max(b / 2, 3.10), LOW - c), (XC + 1.29, max(b / 2, 3.10), TUBE[1] + .27)


@drawn
def piece(v):
    return {"hanger": d_hanger, "slide": d_slide, "upper": d_upper, "beams": d_beams, "end": d_end}[v.part](v)


MODULES = (Shape("port_top_piece", "Container frame on a mast", piece, asks=("part",)),
           Tool("port_top", "Container frame from above, 20 to 40 ft", None, carried="level", weight=5, asks=("lifts", "face"), heads=("carriage",), box=box, rig=rig, takes=(25.0, 60.0), mass=lambda v: 0.0, least=lambda v: load_mass(v),
                moves=(Move("long", "Between the locks", LO, HI, "m", .001, LO), Move("reach", "Frame forward", 0.0, REACH, "m", .01), Move("shift", "Frame to the side", -SHIFT, SHIFT, "m", .01), Move("slope", "Left side higher", -SLOPE, SLOPE, "°", .5), Move("locks", "Locks turned", 0.0, 90.0, "°", 1.0)),
                fields=(carries("c20", "c40", often=2),)))
