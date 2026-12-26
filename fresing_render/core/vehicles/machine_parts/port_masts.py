"""The masts of heavy port trucks (task 0891e): for empty boxes, thin and up to 11.4 m high, and for full boxes, pipes and logs, low and thick.

Both have two sections and lift the way of ``masts.py``'s small free lift: the inner section goes up half as far as the carriage. The makers' sheets hold to
that: "height over all, lifted" is the top of the spreader's posts (0.24 m over its locks), not of the mast. The class gives the mast's own numbers in ``n``:
``mast_down`` (its height lowered), ``mast_lift`` (how far the carriage goes up), ``tilt_front`` / ``tilt_back`` (degrees), ``tilt_x`` / ``tilt_z`` (where the
long tilt cylinders stand on the chassis). Everything of one mast is drawn from few numbers by one ``Shape``, so equal ones are one mesh.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import GeneratorType

import numpy as np

from .. import port_kit as X
from ..kit import FRONT, SIDE, TOP, Model, bar, rbox
from ..port_kit import BOTH, K, drawn, math, pick, rounded, slab, tube
from ._kit import Arm, Line, Move, Node, Put, Ram, Rig, Shape, hose

FOOT = .25                              # the rails' lower end above the ground (the sheets' "ground clearance, mast")


def few(*ps) -> list:
    """``port_kit.few`` that also takes a row of pieces as it is made."""
    return X.few(*(list(p) if isinstance(p, GeneratorType) else p for p in ps))


@dataclass(frozen=True)
class Look:
    """The numbers of one mast, metres. x from the outer rails' back, y from the middle."""
    deep: float                         # the outer rails along the machine
    t: float                            # one rail across
    web: float
    flange: float
    y: float                            # the outer rails' outer face
    deep2: float                        # the inner rails, and where their back is
    back2: float
    face: float                         # from the outer rails' back to the carriage's front face
    r: float                            # the lift cylinders
    tilt_r: float
    ear: tuple                          # where the tilt cylinder is pinned to the mast: x, and z over the ground
    lobe: float                         # how far the bracket plate reaches to the rear
    plate: float                        # its thickness
    wheel: float                        # the chain's wheels
    low: float                          # the carriage: its lower and upper edge over the ground
    high: float
    chain: tuple                        # (wide, thick, pitch)
    beams: tuple                        # the outer cross beams' height, the inner ones'
    mat: str = "greypaint"


EMPTY = Look(.33, .115, .030, .046, .83, .30, .022, .45, .072, .082, (-.34, 3.35), .29, .028, .112, .30, 1.21, (.050, .046, .0508), (.24, .15))
LADEN = Look(.42, .150, .042, .060, .73, .39, .024, .55, .092, .125, (-.27, 2.52), .24, .036, .150, .35, 1.88, (.085, .060, .0635), (.34, .22))
LOOKS = {"e": EMPTY, "l": LADEN}


def inner_y(q: Look) -> tuple:
    """The inner rails' outer face and what they leave free, from the middle."""
    return q.y - q.t - .006, q.y - 2 * q.t - .006


def cyl_at(q: Look) -> tuple:
    return .055 + .02 * (q is LADEN), q.y + q.r + .014


def tilt_y(q: Look) -> float:
    """The tilt cylinders: between the bracket plates; the heavy ones outside, behind the lift cylinders, clear of the engine's hood."""
    return q.y - .004 - q.plate - .008 - q.tilt_r * .9 if q is EMPTY else q.y + .010 + q.tilt_r


def carriage_back(q: Look) -> float:
    """How far to the rear the carriage's side plates reach in the inner rails, from the outer ones' back."""
    return q.back2 + q.deep2 / 2 - .042


def pipe_low(q: Look) -> float:
    """Where the pipes up the mast begin, over the axle."""
    return 1.0 if q is EMPTY else 1.20


def lobes(q: Look, L: float) -> list:
    """[(z over the rails' foot, which kind)]: the noses of the bracket plate, one at the tilt cylinder's ear."""
    e = q.ear[1] - FOOT
    top, low = L - .62, 1.0 if q is EMPTY else 1.15
    up = max(1, round((top - e) / (1.42 if q is EMPTY else 1.55)))
    dn = max(1, round((e - low) / 1.35))
    return [*(low + (e - low) * k / dn for k in range(dn)), e, *(e + (top - e) * (k + 1) / up for k in range(up))]


def outer_long(L: float) -> float:
    """The outer section ends under the top beam that sits on the inner one."""
    return L - .36


# --------------------------------------------------------------------------------------------- the outer section
def rail_of(q: Look, d: float, y: float, x0=0.0, step=0.0):
    f, w, t = q.flange, q.web, q.t
    o = [(0, 0), (d, 0), (d, -t), (d - f, -t), (d - f * 1.25, -w * 1.25), (f * 1.25, -w * 1.25), (f, -t), (0, -t)]
    if step:                                                          # a rolled groove along its front, as the mast's own section has it
        o[1:3] = [(d, 0), (d, -t * .34), (d - step, -t * .40), (d - step, -t * .54), (d, -t * .60), (d, -t)]
    return np.array(o) + [x0, y]


def rails(q: Look, L: float, y: float, d: float, x0: float, step=0.0, name="MAST RAIL") -> list:
    if not X.near():
        return [rbox(name, q.mat, (d, q.t, L), (x0 + d / 2, s * (y - q.t / 2), L / 2), 0, 0) for s in BOTH]
    p = slab(name, q.mat, rail_of(q, d, y, x0, step if K.close() else 0), TOP, 0, L, pick(.004, .003, 0), seg=1)
    f = q.flange
    ps = [p, rbox("ROLLER WAY", "greased", (d - 2.5 * f, .004, L * .985), (x0 + d / 2, y - q.web * 1.25 - .0012, L * .5), 0, 0)]
    return ps + [a.mirrored() for a in ps]


def lamp(m, name, at, to, size, bow=True):
    """``machine_kit.work_lamp`` with a third of its triangles: a housing, a bezel, two rows of LEDs in their cups, a glass. For the ones high up or low down."""
    w, h, d = size
    n = len(m.parts)
    with X.level("light"):
        K.work_lamp(m, name, at, to, size=size, bow=False)            # the lamp itself, and what it is from far away
    if not K.close():
        return
    del m.parts[n:]
    to = np.asarray(to, float) / np.linalg.norm(to)
    R = np.stack([to, np.cross([0, 0, 1.0], to), np.zeros(3)], 1)
    R[:, 1] /= np.linalg.norm(R[:, 1])
    R[:, 2] = np.cross(R[:, 0], R[:, 1])
    o, i_ = (rounded([(-a, -b), (a, -b), (a, b), (-a, b)], e, 1) for a, b, e in ((w / 2, h / 2, .018), (w / 2 - .010, h / 2 - .010, .010)))
    ps = [slab("WORK LAMP", "blackpaint", o, FRONT, -d, -.0155, .006, seg=1), slab("WORK LAMP", "blackpaint", o, FRONT, -.0155, 0, 0, holes=[i_]), slab("WORK LAMP", "reflector", i_, FRONT, -.0156, -.0150, 0),
          K.tagged(slab("WORK LAMP GLASS", "clear", i_, FRONT, -.002, -.001, 0), name, "lens")]
    for y in np.linspace(-1, 1, 4) * (w / 2 - .028):
        for z in (.028 - h / 2, h / 2 - .028):
            ps += [K._revolved("WORK LAMP CUP", "chrome", [(.005, -.0146), (.0116, -.007), (.0135, -.002)], 7, 80).moved(np.array([[0, 1.0, 0], [0, 0, 1.0], [1.0, 0, 0]]).T, (0, y, z)),
                   K.tagged(slab("WORK LAMP", "led", [(y + .0055 * math.cos(a), z + .0055 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 5, endpoint=False)], FRONT, -.0150, -.0135, 0), name, "source")]
    if bow:
        b, c = w / 2 + .005, -h / 2 - .022
        ps.append(tube("WORK LAMP BOW", "blackpaint", [(-d * .45, -b, .006), (-d * .45, -b, c + .010), (-d * .45, .010 - b, c), (-d * .45, b - .010, c), (-d * .45, b, c + .010), (-d * .45, b, .006)], .0045, 6))
    m.parts += [p.moved(R, at) for p in ps]


def nose_plate(q: Look, L: float) -> np.ndarray:
    """The bracket plate from the side: straight at the rail, noses with round bays between them behind."""
    Z = lobes(q, L)
    h = .15 if q is EMPTY else .17                                    # half a nose's height
    n = pick(9, 5, 1)
    e = q.ear[1] - FOOT
    x_in = -.045
    P, start = [], Z[0] - .30
    P.append((.03, start))
    P.append((x_in, start))
    prev = None
    for z in Z:
        out = -q.lobe if abs(z - e) > 1e-6 else q.ear[0] - q.tilt_r * 1.25
        a, b = z - h * (1.25 if out < -q.lobe else 1), z + h
        if prev is None:
            P += [(x_in, a - .10)]
        else:
            r0 = prev                                                 # a bay: from the last nose down to the plate's narrow place and out again
            deep = min(q.lobe + x_in, (a - r0[1]) / 2)
            for k in range(1, n):
                u = math.pi * k / n
                s = math.sin(u) ** .75
                xb = r0[0] + (out - r0[0]) * k / n
                P.append((xb + (x_in - xb) * s if deep > .1 else xb, r0[1] + (a - r0[1]) * (1 - math.cos(u)) / 2))
        c = .055
        if out < -q.lobe:
            m = [(out + .02 + q.tilt_r * 1.0 * (1 - math.cos(t)), z - q.tilt_r * 1.1 * math.sin(t)) for t in np.linspace(math.pi / 2, -math.pi / 2, pick(10, 5, 2))]
            P += [(out + .10, a), *m, (out + .12, b)]
        else:
            P += [(out, a), (out, b - c), (out + c, b)]
        prev = (out + (.12 if out < -q.lobe else c), b)
    P += [(x_in, prev[1] + .16), (.03, prev[1] + .16)]
    return np.array(P)[::-1]


def beam(name, q, x0, x1, z, high, y, mat=None, lip=.012) -> list:
    """A cross beam between two rails: a welded box, its plates a little over each other."""
    mat = mat or q.mat
    if not X.near():
        return [rbox(name, mat, (x1 - x0, 2 * y, high), ((x0 + x1) / 2, 0, z), 0, 0)]
    if not K.close():
        return [rbox(name, mat, (x1 - x0, 2 * y, high), ((x0 + x1) / 2, 0, z), 0, 0)]
    t = .014
    return [rbox(name, mat, (x1 - x0, 2 * y, t), ((x0 + x1) / 2, 0, z + s * (high - t) / 2), *((.003, 1) if x1 - x0 > .08 else (0, 0))) for s in BOTH] + \
           [rbox(name, mat, (t, 2 * y - .002, high - 2 * t), (x, 0, z), 0, 0) for x in (x0 + lip * .6 + t / 2, x1 - lip * .6 - t / 2)] + \
           [tube("WELD", mat, [(x, -y + .01, z + s * (high / 2 - t)), (x, y - .01, z + s * (high / 2 - t))], .005, 5) for s in BOTH for x in (x0 + lip * .6 + .002, x1 - lip * .6 - .002)]


def gussets(q, x0, x1, z, y, big, down=True, mat=None) -> list:
    """The plates with a round edge in the corners between a beam and its rails."""
    n = pick(5, 2, 1)
    s = -1 if down else 1
    arc = [(y - big + big * math.sin(a), z + s * (big - big * math.cos(a))) for a in np.linspace(0, math.pi / 2, n + 1)]
    o = [(y, z), *[(a, b) for a, b in arc]]
    p = slab("GUSSET", mat or q.mat, np.array(o), FRONT, x0, x1, pick(.003, 0, 0), seg=1)
    return [p, p.mirrored()]


def d_outer(v):
    """The rails, the beams across behind the inner section, the pipes. ``bracket`` = what stands at its sides."""
    q, L = LOOKS[v.sizes[0]], v.sizes[1]
    h = outer_long(L)
    yb = q.y - (.004 if q is EMPTY else .012) - q.plate
    e = q.ear[1] - FOOT
    Z = lobes(q, L)
    ps = rails(q, h, q.y, q.deep, 0.0, .010)
    m = Model(ps)
    if not X.near():
        ps += [rbox("MAST BEAM", q.mat, (.13, 2 * yb, .24), (-.075, 0, z), 0, 0) for z in (.35, e - .35, h - .20)]
        m.boxes = [((q.deep, q.t * 1.8, h), (q.deep / 2, s * (q.y - q.t * .8), h / 2)) for s in BOTH] + [((.2, 2 * yb, .7), (-.05, 0, .35))]
        return m
    # beams across, behind the inner section
    y = yb + .001
    zb = [(.80 if q is LADEN else .98, q.beams[0]), (e - .36, q.beams[0]), *[((e + h) / 2 + k, q.beams[0]) for k in ((-.02,) if q is EMPTY else ())], (h - .22, q.beams[0])]
    for z, high in zb:
        ps += beam("MAST BEAM", q, -.150, -.006, z, high, y)
        ps += gussets(q, -.030, -.012, z - high / 2, y, .26, True)
    # the closed plate at the foot, in front of the axle
    ps.append(slab("MAST FOOT PLATE", q.mat, rounded([(-y, .0), (y, .0), (y, .62), (-y, .62)], .0, 1), FRONT, -.030, -.008, pick(.003, 0, 0), seg=1))
    ps += beam("MAST BEAM", q, -.12, -.006, .055, .11, y)
    # the pipes up the middle; under the beam that holds the chains they come forward to the hoses' clamp
    zc, zp = anchor(q, L), pipe_low(q) - FOOT
    zh, xh = zc - .30, hose_x(q)
    for k in (-1.5, -.5, .5, 1.5):
        ps += [tube("PIPE", "blackpaint", [(-.165, k * .045, zp), (-.165, k * .045, zh)], .011, pick(8, 5, 3)),
               tube("PIPE", "blackpaint", [(-.165, k * .045, zh), (-.165 + .02, k * .044, zh + .055), (xh - .02, k * .027, zh + .085), (xh, k * .025, zh + .14), (xh, k * .025, zc - .04)], .010, pick(7, 4, 3), spline=pick(3, 2, 1))]
        ps += few(tube("PIPE NUT", "zinc", [(-.165, k * .045, z), (-.165, k * .045, z + .028)], .017, 6) for z in (zp, zh - .028)) + few(tube("PIPE NUT", "zinc", [(xh, k * .025, zc - .075), (xh, k * .025, zc - .045)], .0122, 6))
    ps += [rbox("HOSE CLAMP", q.mat, (.012, .22, .190), (.0, 0, zc - .055), 0, 0), rbox("HOSE CLAMP", "plastic", (xh + .004, .115, .070), ((xh + .004) / 2, 0, zc - .010), pick(.004, 0, 0), pick(1, 0, 0)),
           rbox("HOSE CLAMP", "zinc", (.030, .125, .040), (xh - .0035, 0, zc - .010), 0, 0)] + few(X.screw((xh - .004, s * .0625, zc - .010), (0, s, 0), .014) for s in BOTH)
    for z in (zb[0][0], zb[1][0], *([zb[2][0]] if q is EMPTY and zb[2][0] < zh else [])):
        ps += few(rbox("PIPE CLAMP", "plastic", (.034, .21, .034), (-.166, 0, z), .004, 1), X.screw((-.184, 0, z), (-1, 0, 0), .010))
    # the chains' anchors on a beam up there
    if zc:
        ps += beam("CHAIN BEAM", q, -.105, -.006, zc - .10, .13, y)
        yc = chain_y(q)
        xs = q.back2 + rear_strand(q)
        for s in BOTH:
            ps += [rbox("CHAIN ANCHOR", "castiron", (xs + .045, .075, .050), ((xs + .045) / 2 - .016, s * yc, zc - .055), pick(.006, 0, 0), 1), rbox("CHAIN ANCHOR", "zinc", (.040, q.chain[0] + .016, .060), (xs, s * yc, zc - .010), pick(.004, 0, 0), 1), tube("CHAIN BOLT", "zinc", [(xs, s * yc, zc - .19), (xs, s * yc, zc - .04)], .014, pick(12, 6, 3))]
            ps += few(tube("CHAIN BOLT", "zinc", [(xs, s * yc, zc - .11 - k * .020), (xs, s * yc, zc - .094 - k * .020)], .024, 6) for k in (0, 1))
    m.parts = ps
    m.boxes = [((q.deep, q.t * 1.8, h), (q.deep / 2, s * (q.y - q.t * .8), h / 2)) for s in BOTH] + [((.2, 2 * yb, .7), (-.05, 0, .35))]
    return m


def d_bracket(v):
    """The left side of the outer section: the plate with its noses, the lift cylinder's clamps and foot, the tilt cylinder's ear, the ear round the front axle."""
    q, L, axle = LOOKS[v.sizes[0]], v.sizes[1], v.sizes[2:]           # axle = (x, z) of the front axle from the rails' foot, how thick it is
    h = outer_long(L)
    yb = q.y - (.004 if q is EMPTY else .012) - q.plate
    e = q.ear[1] - FOOT
    Z = lobes(q, L)
    m = Model([])
    if not X.near():
        return [rbox("MAST PLATE", q.mat, (q.lobe * .75, q.plate, h - .7), (-q.lobe * .37, yb + q.plate / 2, h / 2 + .1), 0, 0)]
    # the bracket plates with their noses
    holes = [[(-q.lobe * .62 + .024 * math.cos(a), z + .05 + .024 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)] for z in Z if abs(z - e) > 1e-6]
    p = slab("MAST PLATE", q.mat, nose_plate(q, L), SIDE, yb, yb + q.plate, pick(.004, 0, 0), seg=1, holes=holes if K.close() else ())
    r = q.tilt_r
    ty, half = tilt_y(q), r * .9 + (.008 if q is EMPTY else .012)
    zc, xc = e, q.ear[0]
    xa = -.004 if q is EMPTY else -.040
    o = rounded([(xa, zc + r * 2.6), (xa, zc - r * 3.2), (xc + r * .3, zc - r * 1.25), (xc - r * 1.25, zc - r * 1.0), (xc - r * 1.25, zc + r * 1.0), (xc + r * .3, zc + r * 1.25)], [0, 0, r * .8, r * .95, r * .95, r * .8], pick(7, 3, 1))
    left = [p, *(slab("MAST EAR", q.mat, o, SIDE, *sorted((ty + u * half, ty + u * (half + q.plate))), pick(.004, 0, 0), seg=1) for u in (BOTH if q is LADEN else (-1,)))]
    left += cap("MAST EAR", (xc, ty + half + q.plate + .010, zc), .012, r * 1.05, q.mat) + X.pin("TILT PIN", (xc, ty, zc), half + q.plate + .030, r * .60, keeper=1, turn=70)
    if q is LADEN:                                                    # what holds the outer ear: a plate behind the lift cylinder, two shelves
        out = ty + half + q.plate
        left += [slab("MAST EAR", q.mat, np.array([(yb + .01, zc - r * 3.2), (out - .06, zc - r * 3.2), (out, zc - r * 2.6), (out, zc + r * 2.6), (yb + .01, zc + r * 2.6)]), FRONT, xa - .024, xa, pick(.004, 0, 0), seg=1)]
        left += [slab("MAST EAR", q.mat, np.array([(xa, yb + .02), (xa, out - .01), (xc + r * .75, out - .01), (xc + r * .75, yb + .02)][::-1]), TOP, zc + u * r * 2.0 - .010, zc + u * r * 2.0 + .010, 0) for u in BOTH]
    # the plate stands on the rail's outside; its weld
    left += few(tube("WELD", q.mat, [(-.004, yb + q.plate, .35), (-.004, yb + q.plate, h - .3)], .007, 5))
    # clamps round the lift cylinder
    cx, cy = cyl_at(q)
    for z in Z[1:] if q is EMPTY else Z:
        if abs(z - e) < 1e-6:
            z += .30
        if z > h - .15:
            continue
        w = q.r + .030
        ring = [(cx + (q.r + .001) * math.cos(a), cy + (q.r + .001) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, pick(16, 7, 6), endpoint=False)]
        o = rounded([(cx - w - .055, yb + q.plate), (cx - w + .02, yb + q.plate), (cx - w * .2, yb + q.plate), (cx + w, cy - w * .4), (cx + w, cy + w), (cx - w, cy + w), (cx - w - .055, cy + .03)], [0, 0, 0, .02, .035, .03, .02], pick(2, 1, 1))
        left.append(slab("LIFT CLAMP", q.mat, o, TOP, z - .032, z + .032, pick(.004, 0, 0), seg=1, holes=[ring]))
        left += few(X.screw((cx + s * (q.r + .017), cy + w - .001, z), (0, 1, 0), .016) for s in BOTH)
        left += few(X.screw((cx - w - .034, cy + .015, z + s * .016), (0, 1, 0), .012) for s in BOTH)
    # the socket its foot stands in
    left += [rbox("LIFT FOOT", q.mat, (.20, cy + q.r * 1.3 - yb - q.plate, .036), (cx, (cy + q.r * 1.3 + yb + q.plate) / 2, .012), pick(.004, 0, 0), 1)]
    left += [slab("LIFT FOOT EAR", q.mat, rounded([(cx - .10, .02), (cx + .10, .02), (cx + q.r * .9, .02 + q.r * 1.6 + .03), (cx - q.r * .9, .02 + q.r * 1.6 + .03)], [0, 0, q.r * .7, q.r * .7], pick(6, 3, 1)), SIDE, *sorted((cy + s * (q.r * .9 + .006), cy + s * (q.r * .9 + .024))), pick(.003, 0, 0), seg=1) for s in BOTH]
    # the ears round the front axle, with their caps
    ax, az, ar = axle
    ya = q.y - q.t * .5
    R = ar + .045
    o = rounded([(.02, max(.0, az - R * 1.5)), (.02, az + R * 2.3), (ax, az + R), (ax - R, az + R * .4), (ax - R, az - R * .5), (ax - R * .2, az - R)], [0, 0, R * .7, R * .5, R * .5, R * .6], pick(5, 3, 1))
    for s in BOTH:
        left.append(slab("MAST AXLE EYE", q.mat, o, SIDE, *sorted((ya + s * .070, ya + s * .036)), 0))
    left += [X.turned("MAST AXLE EYE", q.mat, [(0, -.105), (R * .98, -.105), (R * .98, .105), (0, .105)], pick(24, 12, 8)).moved(t=(ax, ya, az))]          # deep under the machine
    left += few(X.screw((ax - R - .001, ya + s * .05, az + u * R * .55), (-1, 0, 0), .024) for s in BOTH for u in BOTH)
    m.parts = left
    # a work lamp over the tilt cylinder: an arm from the bracket plate round the lift cylinder's back, the lamp bolted to its end
    to = np.array([1, .10, -.45]) / np.linalg.norm([1, .10, -.45])
    xa, yl, zl = -.042, q.y + .10 + 2 * q.r, e + .60
    lamp(m, "mast.L", tuple(np.array([xa, yl, zl]) + .071 * to), tuple(to), size=(.16, .11, .065), bow=False)
    R = np.stack([to, np.cross([0, 0, 1.0], to) / np.linalg.norm(np.cross([0, 0, 1.0], to)), np.zeros(3)], 1)
    R[:, 2] = np.cross(R[:, 0], R[:, 1])
    m.parts += [slab("LAMP BRACKET", "blackpaint", rounded([(yb + .004, zl - .075), (yl + .045, zl - .030), (yl + .045, zl + .030), (yb + .004, zl + .045)], [0, .015, .015, 0], pick(3, 1, 1)), FRONT, xa - .005, xa + .005, pick(.002, 0, 0), seg=1),
                rbox("LAMP BRACKET", "blackpaint", (.012, .090, .070), (0, 0, 0), 0, 0).moved(R, (xa, yl, zl))]
    m.parts += few(X.screw((xa - .005, yl + s * .024, zl), (-1, 0, 0), .014) for s in BOTH)
    return m


# --------------------------------------------------------------------------------------------- the inner section
def rear_strand(q: Look) -> float:
    """The chain's rear strand from the inner rails' back."""
    return q.chain[1] / 2 + .006


def hose_x(q: Look) -> float:
    """Where the hoses hang down behind their wheel."""
    return wheel_x(q) - q.wheel - .002


def wheel_x(q: Look) -> float:
    return q.back2 + rear_strand(q) + q.wheel + q.chain[1] / 2


def wheel_z(q: Look, L: float) -> float:
    return L - .30 - q.wheel - q.chain[1] - .02


def chain_y(q: Look) -> float:
    return inner_y(q)[1] - .055 - q.chain[0] / 2


def anchor(q: Look, L: float) -> float:
    return min(outer_long(L) - .45, wheel_z(q, L) - .55)


def d_inner(v):
    q, L = LOOKS[v.sizes[0]], v.sizes[1]
    y, yi = inner_y(q)
    ps = rails(q, L - .28, y, q.deep2, q.back2, .008, "MAST RAIL")
    m = Model(ps)
    cx, cy = cyl_at(q)
    xw, zt = wheel_x(q), L
    x0, x1, ye = xw - .085, xw + .085, cy + q.r * .9 + .018           # the top beam: over the wheels' middle, out to the cylinders
    m.boxes = [((q.deep2, q.t, L - .3), (q.back2 + q.deep2 / 2, s * (y - q.t / 2), L / 2)) for s in BOTH] + [((x1 - x0, 2 * ye, .28), (xw, 0, L - .14))]
    if not X.near():
        ps.append(rbox("TOP BEAM", q.mat, (x1 - x0, 2 * ye, .26), (xw, 0, L - .13), 0, 0))
        ps += [rbox("MAST BEAM", q.mat, (.05, 2 * yi, q.beams[1]), (beam_x(q)[0], 0, z), 0, 0) for z in inner_beams(q, L)[::2]]
        return m
    # a narrow bridge from rail to rail, open over the chains' strands: a box between two plates that stand a little proud
    half = [(ye, zt - .235), (ye, zt - .105), (ye - .05, zt - .070), (yi * .62, zt)]
    low = [(yi * .80, zt - .160), (yi - .045, zt - .281), (y + .012, zt - .281)]
    ring = [*half, *[(-a, z) for a, z in half[::-1]], *[(-a, z) for a, z in low[::-1]], *low]
    edge = [*[.02, .03, .04, .10], *[.10, .04, .03, .02], *[.04, .04, .05], *[.05, .04, .04]]
    o = rounded(ring, edge, 5) if K.close() else np.array(ring)       # further away its corners are plain ones
    if K.close():
        c = np.array([(a * (1 - .008 / ye), zt - .14 + (z - zt + .14) * (1 - .008 / .14)) for a, z in o])
        ps.append(slab("TOP BEAM", q.mat, c, FRONT, x0 + .015, x1 - .015, 0))
        ps += [slab("TOP BEAM", q.mat, o, FRONT, a, a + .016, .003, seg=1) for a in (x0, x1 - .016)]
        top = [(-ye + .055, zt - .080), (-yi * .62, zt - .009), (yi * .62, zt - .009), (ye - .055, zt - .080)]
        ps += [tube("WELD", q.mat, [(x, a, z) for a, z in top], .006, 5) for x in (x0 + .016, x1 - .016)]
    else:
        ps.append(slab("TOP BEAM", q.mat, o, FRONT, x0, x1, 0))
    # what the rods push: ears that reach back from the beam's ends
    left = [slab("LIFT HEAD EAR", q.mat, rounded([(x0 + .01, zt - .100), (x0 + .01, zt - .230), (cx + q.r * .5, zt - .125 - q.r * .8), (cx - q.r * .8, zt - .125 - q.r * .8), (cx - q.r * .8, zt - .070), (cx + .02, zt - .070)], [0, 0, .02, q.r * .7, q.r * .5, .03], pick(5, 3, 1)), SIDE,
                 *sorted((cy + s * (q.r * .9 + .004), cy + s * (q.r * .9 + .018))), pick(.003, 0, 0), seg=1) for s in BOTH]
    ps += left + [a.mirrored() for a in left]
    # beams between the rails, thin enough to pass between a chain's two strands
    xb, tb = beam_x(q)
    for z in inner_beams(q, L):
        ps += beam("MAST BEAM", q, xb - tb, xb + tb, z, q.beams[1], yi + .001, lip=.006)
        ps += gussets(q, xb - .008, xb + .008, z - q.beams[1] / 2, yi, .16 if q is EMPTY else .20, True)
    ps.append(slab("MAST FOOT PLATE", q.mat, np.array([(-yi - .001, .01), (yi + .001, .01), (yi + .001, .42), (-yi - .001, .42)]), FRONT, xb - .012, xb + .006, pick(.003, 0, 0), seg=1))
    # the wheels: two plates hang from the top beam, the wheel between them
    zw, yc = wheel_z(q, L), chain_y(q)
    for yy, w in ((yc, q.chain[0]), (-yc, q.chain[0]), (0.0, .10)):
        ps += wheel(q, xw, yy, zw, w, hoses=yy == 0)
        for s in BOTH:
            a = yy + s * (w / 2 + .013)
            ps.append(slab("WHEEL PLATE", q.mat, rounded([(xw - .080, zt - .158), (xw + .080, zt - .158), (xw + .055, zw - .055), (xw - .055, zw - .055)], [0, 0, .05, .05], pick(4, 3, 1)), SIDE, *sorted((a, a + s * .014)), pick(.002, 0, 0), seg=1))
        ps += X.pin("WHEEL PIN", (xw, yy, zw), w / 2 + .034, .026, keeper=0 if abs(yy) < 1e-6 else 1 if yy > 0 else -1, turn=90, side=(1,) if yy >= 0 else (-1,))
    m.parts = ps
    return m


def beam_x(q: Look) -> tuple:
    """The inner beams' middle and half depth: in front of the chains' rear strands, behind the carriage that passes them."""
    a, b = q.back2 + rear_strand(q) + q.chain[1] / 2 + .005, carriage_back(q) - .008
    return (a + b) / 2, (b - a) / 2


def cap(name, at, half, r, mat, to=1, edge=.008) -> list:
    """The outer half of ``port_kit.boss``: what lies against a plate is not drawn."""
    e = edge if K.close() else 0
    p = [(r, -half), (r, half - e), (r - .29 * e, half - .29 * e), (r - e, half), (0, half)] if e else [(r, -half), (r, half), (0, half)]
    n = pick(28, 12, 8)
    a = K._revolved(name, mat, p, n, max(32, 380 / n))               # left open at its back
    return [(a if to > 0 else a.mirrored()).moved(t=at)]


def inner_beams(q: Look, L: float) -> list:
    n = max(3, round((L - 1.6) / (1.30 if q is EMPTY else 1.20)))
    return [.55 + (wheel_z(q, L) - q.wheel - .32 - .55) * k / n for k in range(n + 1)]


def wheel(q, x, y, z, w, hoses=False) -> list:
    r, h = q.wheel, w / 2 + .010
    if hoses:                                                         # a wheel with four grooves
        prof = [(r * .22, -h), (r * 1.10, -h)]
        for k in range(4):
            c = -h + .010 + (k + .5) * (2 * h - .020) / 4
            g = (2 * h - .020) / 8
            prof += [(r * 1.10, c - g * .98), (r - .008, c - g * .55), (r - .012, c), (r - .008, c + g * .55), (r * 1.10, c + g * .98)] if K.close() else []
        prof += [(r * 1.10, h), (r * .22, h)]
    else:
        prof = [(r * .24, -h), (r * 1.18, -h), (r * 1.18, -h + .006), (r - .002, -h + .009), (r - .002, h - .009), (r * 1.18, h - .006), (r * 1.18, h), (r * .24, h)]
    return [X.turned("CHAIN WHEEL", "plastic" if hoses else "castiron", prof if K.close() else [(r * .24, -h), (r * 1.03, -h), (r * 1.03, h), (r * .24, h)], pick(20, 14, 8)).moved(t=(x, y, z))]


# --------------------------------------------------------------------------------------------- the carriage
def d_carriage(v):
    """x = 0 its front face, z = 0 the ground."""
    q = LOOKS[v.sizes[0]]
    back = carriage_back(q) - q.face
    y, yi = inner_y(q)
    lo, hi, X0 = q.low, q.high, -q.face                               # X0 = the outer rails' back
    xf = X0 + q.deep + .022                                           # clear of the rails
    xr = X0 + q.back2 + q.deep2 / 2                                   # the rollers' middle
    rr = q.deep2 / 2 - q.flange - .006
    w = yi + q.t * .9
    H = hi - lo
    if not X.near():
        m = Model([rbox("CARRIAGE", q.mat, (-xf, .16, H), (xf / 2, s * (w - .10), (lo + hi) / 2), 0, 0) for s in BOTH] + [rbox("CARRIAGE", q.mat, (.08, 2 * w - .1, .20), (-.05, 0, z), 0, 0) for z in (lo + .10, hi - .10)])
        m.boxes = [((-xf, 2 * w, H), (xf / 2, 0, (lo + hi) / 2))]
        return m
    ps, left = [], []
    zs = (lo + rr + .02, hi - rr - .02)
    ys = yi - .030 - .034                                             # the side plates between the rails
    o = rounded([(back, zs[0] - .075), (xr + .06, lo), (-.004, lo), (-.004, hi), (xr + .06, hi), (back, zs[1] + .075), (back, zs[1] - .10), (xr + .115, zs[1] - .22), (xr + .115, zs[0] + .22), (back, zs[0] + .10)],
                [.05, .03, 0, 0, .03, .05, .05, .08, .08, .05], pick(4, 2, 1))
    left.append(slab("CARRIAGE SIDE", q.mat, o, SIDE, ys, ys + .034, pick(.004, 0, 0), seg=1))
    for z in zs:                                                      # rollers in the inner rails
        left += [X.turned("CARRIAGE ROLLER", "steel", [(rr * .86, 0), (rr, .010), (rr, .052), (rr * .92, .058), (rr * .55, .058), (rr * .5, .052), (rr * .30, .052)] if K.close() else [(rr * .3, 0), (rr, 0), (rr, .055), (rr * .3, .055)], pick(20, 10, 6)).moved(t=(xr, yi + .006, z)),
                 *cap("CARRIAGE SIDE", (xr, ys + .049, z), .015, .050, q.mat), tube("ROLLER PIN", "steel", [(xr, ys + .02, z), (xr, yi + .070, z)], .030, pick(16, 8, 5))]
        left += few(X.screw((xr, ys - .001, z), (0, -1, 0), .030))
    # the frame in front: two uprights, bars across, a plate with a window
    yu = w - .085
    left += [rbox("CARRIAGE POST", q.mat, (.026, .17, H), (-.013, yu, (lo + hi) / 2), pick(.003, 0, 0), 1), rbox("CARRIAGE POST", q.mat, (-xf - .024, .024, H - .05), ((xf - .024) / 2, yu + .055, (lo + hi) / 2), pick(.003, 0, 0), 1)]
    left += [slab("CARRIAGE RIB", q.mat, np.array([(xf + .004, ys + .030), (-.024, ys + .030), (-.024, yu + .046), (xf + .004, yu + .046)]), TOP, z - .009, z + .009, 0) for z in ((lo + .16, (lo + hi) / 2, hi - .16) if K.close() else (lo + .16, hi - .16))]
    left += few(tube("WELD", q.mat, [(-.027, yu + .042, lo + .03), (-.027, yu + .042, hi - .03)], .006, 5))
    ps += left + [a.mirrored() for a in left]
    hb = .16 if q is EMPTY else .22
    for z in (lo + hb / 2 + .012, hi - hb / 2 - .012):
        ps += beam("CARRIAGE BEAM", q, xf + .012, -.028, z, hb, ys + .002)
    ps.append(slab("CARRIAGE PLATE", q.mat, np.array([(-ys, lo + hb), (ys, lo + hb), (ys, hi - hb), (-ys, hi - hb)]), FRONT, -.066, -.048, 0, holes=[rounded([(s * a, z) for a, z in ((.07, lo + hb + .05), (ys - .06, lo + hb + .05), (ys - .06, hi - hb - .05), (.07, hi - hb - .05))], .06, pick(5, 2, 1)) for s in BOTH]))
    # the chains' ends: their bolts through a lug on the upper beam
    xs, yc = chain_front(q) + X0, chain_y(q)
    zc = chain_low(q)
    for s in BOTH:
        ps += [rbox("CHAIN LUG", q.mat, (-.03 - xs + .05, .080, .05), ((-.03 + xs - .05) / 2, s * yc, zc - .085), pick(.005, 0, 0), 1), rbox("CHAIN ANCHOR", "zinc", (.044, q.chain[0] + .018, .075), (xs, s * yc, zc - .015), pick(.005, 0, 0), 1), tube("CHAIN BOLT", "zinc", [(xs, s * yc, zc - .22), (xs, s * yc, zc - .04)], .015, pick(12, 6, 3))]
        ps += few(tube("CHAIN BOLT", "zinc", [(xs, s * yc, zc - .140 - k * .021), (xs, s * yc, zc - .123 - k * .021)], .025, 6) for k in (0, 1))
    # a valve block with its hoses on the middle
    xh, zh = X0 + wheel_x(q) + q.wheel + .002, hose_low(q)
    ps += [rbox("HOSE BLOCK", "castiron", (-.118 - xh + .018, .118, zh - (lo + hi) / 2 + .05), ((xh - .018 - .118) / 2, 0, (zh + (lo + hi) / 2 - .05) / 2 + .005), pick(.003, 0, 0), pick(1, 0, 0))]
    ps += [rbox("VALVE BLOCK", "castiron", (.075, .30, .12), (-.10, 0, (lo + hi) / 2), .005, 1)] + few(rbox("VALVE COIL", "plastic", (.05, .042, .06), (-.10, k * .07, (lo + hi) / 2 + .09), .006, 1) for k in (-1.5, -.5, .5, 1.5))
    m = Model(ps)
    m.boxes = [((-xf, 2 * w, H), (xf / 2, 0, (lo + hi) / 2))]
    return m


def chain_front(q: Look) -> float:
    """The chain's front strand from the outer rails' back."""
    return wheel_x(q) + q.wheel + q.chain[1] / 2


def hose_low(q: Look) -> float:
    """Where the hoses end on the carriage."""
    return (q.low + q.high) / 2 + .155


def chain_low(q: Look) -> float:
    return q.high - .10


# --------------------------------------------------------------------------------------------- on the chassis; lines
def d_foot(v):
    """What a tilt cylinder stands on, its pin at 0; ``sizes`` = the look, how far down its foot plate lies."""
    q, down = LOOKS[v.sizes[0]], v.sizes[1]
    r, y0, t = q.tilt_r, q.tilt_r * .9 + .010, .030
    if not X.near():
        return [rbox("TILT FOOT", q.mat, (3.2 * r, 2 * y0 + .06, down), (0, 0, -down / 2), 0, 0)]
    o = rounded([(-r * 1.9, -down), (r * 2.2, -down), (r * 1.15, r * 1.05), (-r * 1.05, r * 1.05)], [0, 0, r, r], pick(8, 4, 1))
    ps = [slab("TILT FOOT", "blackpaint", o, SIDE, *sorted((s * y0, s * (y0 + t))), pick(.004, 0, 0), seg=1) for s in BOTH]
    ps += [rbox("TILT FOOT PLATE", "blackpaint", (4.8 * r, 2 * (y0 + t) + .07, .024), (r * .15, 0, -down + .012), .004, 1)]
    ps += [a for s in BOTH for a in cap("TILT FOOT", (0, s * (y0 + t + .006), 0), .012, r * .98, "blackpaint", s)]
    ps += X.pin("TILT PIN", (0, 0, 0), y0 + t + .034, r * .60, keeper=1, turn=-75)
    ps += few(X.screw((r * .15 + a * 2.0 * r, s * (y0 + t + .018), -down + .024), (0, 0, 1), .020) for s in BOTH for a in BOTH)
    return ps


def d_chain(v):
    """A leaf chain along ``points``: two rows of plates that swell round every pin."""
    P, w, t = np.array(v.points), v.wide / 2, v.thick / 2
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    dP = np.gradient(P, axis=0)
    U = np.stack([dP[:, 2], 0 * dP[:, 0], -dP[:, 0]], 1)
    U /= np.maximum(np.linalg.norm(U, axis=1, keepdims=True), 1e-9)
    if not K.close():
        keep = range(len(P)) if X.near() else [0, *range(1, len(P) - 1, 8), len(P) - 1]
        return [bar("CHAIN", "steel", P[list(keep)], [(-t, -w), (t, -w), (t, w), (-t, w)], U[list(keep)])]
    n = min(int(d[-1] / v.long), 150)
    s = np.linspace(0, d[-1], 2 * n + 1)
    Q = np.stack([np.interp(s, d, P[:, k]) for k in range(3)], 1)
    O = np.stack([np.interp(s, d, U[:, k]) for k in range(3)], 1)
    O /= np.linalg.norm(O, axis=1, keepdims=True)
    p = bar("CHAIN", "steel", Q, [(-t, -w), (t, -w), (t, w), (-t, w)], O, angle=25)
    near_ = np.linalg.norm(p.V[:, None, :] - Q[None, :, :], axis=2) if len(p.V) * len(Q) < 4e6 else None
    if near_ is not None:
        i = near_.argmin(1)
        off = p.V - Q[i]
        along = np.einsum("ij,ij->i", off, O[i])[:, None] * O[i]
        p.V = p.V - np.where((i % 2 == 1)[:, None], along * .34, 0)
    return [p]


# --------------------------------------------------------------------------------------------- its moving parts
def numbers(v) -> dict:
    return dict(v.n)


def rig_of(key):
    def rig(v, base):
        q, n = LOOKS[key], numbers(v)
        down, lift = n["mast_down"], n["mast_lift"]
        L, x0 = round(down - FOOT, 4), round(v.face - q.face, 4)
        ar = round(min(v.tyre_r * .24, .19), 3)
        piece = lambda part, sizes, on, at, turn=(1, 1): Put("port_mast_piece", {"part": part, "sizes": (key, *(round(float(a), 3) for a in sizes))}, on, tuple(at), "arm", turn)      # noqa: E731
        nodes = [Node("mast", "Mast", base, (0.0, 0.0, v.tyre_r), "y", lambda p, at: p["tilt"]),
                 Node("mast_2", "Mast, inner section", "mast", (x0, 0.0, FOOT), "slide", lambda p, at: p["lift"] / 2),
                 Node("carriage", "Carriage", "mast_2", (v.face, 0.0, FOOT), "slide", lambda p, at: p["lift"] / 2)]
        puts = [piece("outer", (L,), "mast", (x0, 0, FOOT)), *(piece("bracket", (L, -x0, v.tyre_r - FOOT, ar), "mast", (x0, 0, FOOT), (1, s)) for s in BOTH), piece("inner", (L,), "mast_2", (x0, 0, FOOT)), piece("carriage", (), "carriage", (v.face, 0, 0))]
        rams, lines = [], []
        cx, cy = cyl_at(q)
        yt = tilt_y(q)
        fx, fz = n["tilt_x"], n["tilt_z"]
        for s, t in ((1, "left"), (-1, "right")):
            rams.append(Ram(f"lift_{t}", f"Lift cylinder, {t}", ("mast", (x0 + cx, s * cy, FOOT + .030 + q.r)), ("mast_2", (x0 + cx, s * cy, FOOT + L - .125)), q.r, span=(L - .155 - q.r - .004, L - .155 - q.r + lift / 2 + .004)))
            rams.append(Ram(f"tilt_{t}", f"Tilt cylinder, {t}", (base, (fx, s * yt, fz)), ("mast", (x0 + q.ear[0], s * yt, q.ear[1])), q.tilt_r))
            puts.append(piece("foot", (n.get("tilt_down", .34),), base, (fx, s * yt, fz), (1, s)))
        xw, zw, r = x0 + wheel_x(q), FOOT + wheel_z(q, L), q.wheel
        za, zb = FOOT + anchor(q, L), chain_low(q)
        ch = {"wide": q.chain[0], "thick": q.chain[1], "long": max(q.chain[2], round((2 * L) / 260, 4))}

        def reeve(i, name, y, zb, rr, shape, more, za=za, up=.014):
            lines.append(Line(i, name, "mast", lambda at, p: [(xw - rr, y, za + up), *(tuple(at("mast_2", (xw - rr * math.cos(a), y, zw + rr * math.sin(a)), "mast")) for a in np.linspace(0, math.pi, 17)), tuple(at("carriage", (xw + rr, y, zb + up), "mast"))], shape, more))
        for s, t in ((1, "l"), (-1, "r")):
            reeve(f"chain_{t}", "Lift chain", s * chain_y(q), zb, r + q.chain[1] / 2, "port_chain", ch)
        for k in range(4):                                            # four hoses beside each other over the middle wheel
            y = (k - 1.5) * .025
            reeve(f"mast_hose_{k + 1}", "Hose", y, hose_low(q), r + .002, "hose", {"r": .0095})
        for s, t in ((1, "l"), (-1, "r")):
            lines.append(hose(f"tilt_hose_{t}", "Hose to the mast", base, (base, (-.320 - .10 * (v.tyre_r > .7), s * .16, 2 * v.tyre_r - .13)), (1, 0, .2), ("mast", (x0 - .165, s * .16, pipe_low(q) + .06)), (-1, 0, -.4), .013, 1.15))
        back, front = n.get("tilt_back", 6.0), n.get("tilt_front", 3.0)
        g = Rig([Move("lift", "Lifted", 0.0, round(lift, 2), "m", .01, 0.0), Move("tilt", "Mast tilted back", -front, back, "°", .5)], nodes, puts, rams, lines, ("carriage", (v.face, 0.0, 0.0)),
                [("mast_2", (x0 + .1, 0.0, FOOT + L)), ("mast", (x0, 0.0, FOOT))])
        g.key = ("port_mast", key, base, down, lift, fx, fz, v.face, v.tyre_r, back, front)
        return g
    return rig


@drawn
def piece_(v):
    return {"outer": d_outer, "bracket": d_bracket, "inner": d_inner, "carriage": d_carriage, "foot": d_foot}[v.part](v)


MOVES = (Move("lift", "Lifted", 0.0, 20.0, "m", .01), Move("tilt", "Mast tilted back", -10.0, 8.0, "°", .5))
ASKS = ("n", "face", "tyre_r", "arm_wide")
STANDS = {"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": 1.0}}


def work_of(key):
    def work(v):
        q = LOOKS[key]
        need = 2 * (cyl_at(q)[1] + q.r + .02)
        if v.arm_wide < need - 1e-6:
            return {}, [(f"This mast is {need:.2f} m wide, there are {v.arm_wide:.2f} m between the front wheels", ("size", "run"))]
        return {}, []
    return work


def _arm(i, label, key):
    return Arm(i, label, None, asks=ASKS, work=work_of(key), rig=rig_of(key), moves=MOVES, head="carriage", high=lambda v: numbers(v)["mast_down"], wide=2 * (cyl_at(LOOKS[key])[1] + LOOKS[key].r + .02), gives=("lifts_forks",), stands=STANDS)


MODULES = (_arm("port_mast", "High mast for empty boxes", "e"), _arm("port_mast_laden", "Heavy mast, two sections", "l"),
           Shape("port_mast_piece", "Mast", piece_, asks=("part", "sizes")), Shape("port_chain", "Lift chain", drawn(d_chain), asks=("points", "wide", "thick", "long")))
