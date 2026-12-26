"""A walking excavator's cab (task 0908b): glass nearly down to the floor in front, its front edge like a bow, the painted flank sweeping up behind the door; the
door a piece of its own with a gap round it. Seat, consoles, levers, screen and roof are the excavator's (``excavator_cab``), laid out in this cab's own measure.
"""
from __future__ import annotations

import math

import numpy as np

from .. import excavator_kit as X
from ..excavator_kit import BOTH, drawn, pick, tube
from ..kit import FRONT, SIDE, Door, Model, rbox, rounded
from . import excavator_cab as C
from ._kit import Mount, Place
from .walker_frame import every, few

K = X.K
BOW = [(-.500, 1.262), (-.395, 1.640), (-.625, 2.800)]                # the front edge, seen from the side
REAR = [(-2.085, 2.800), (-2.222, 2.200), (-2.222, 1.262)]


class Cab(C.Cab):
    """Its places as in the excavator's drawing, stretched to this one's own length."""
    def __init__(self, v):
        super().__init__(v)
        self.k = v.room[0] / 1.782


def leaning(a, b, c) -> tuple:
    """The plane through two points of the front edge, looking forward: (where, how long)."""
    u = np.array([b[0] - a[0], 0, b[1] - a[1]])
    n = np.linalg.norm(u)
    return K.plane((a[0], c, a[1]), (0, 1.0, 0), u / n), n


@drawn
def cab(v):
    f = Cab(v)
    x, z, yi, yo = f.x, f.z, f.yi, f.yo
    fr = f.P(BOW)
    if not X.near():
        return C.far(v, f, fr)
    out, door, r, n = [], [], .055, pick(10, 5, 1)
    pts, rr = [*fr, *f.P(REAR)], [.057, .45, .10, .10, .50, .057]
    skin = X.cushion(pts, rr, SIDE, yi, yo, r, n, pick(6, 3, 1))
    shell = skin - X.cushion(K._ring(K._ccw(rounded(pts, rr, n)), .045), 0, SIDE, yi + .045, yo - .045, 0)
    curve = X.Curve(pts, rr, SIDE, yi, yo, r)
    low = lambda pts, rr: rounded(f.P(pts), rr, pick(8, 3, 1))        # noqa: E731
    W1 = low([(-.548, 1.500), (-.490, 1.640), (-.708, 2.705), (-1.480, 2.705), (-1.480, 2.030), (-1.300, 1.830), (-.860, 1.500)], [.05, .30, .08, .08, .10, .25, .10])
    W2 = low([(-1.690, 2.180), (-1.690, 2.705), (-1.985, 2.705), (-2.095, 2.220)], [.05, .08, .08, .05])
    W3 = low([(-.548, 1.500), (-.490, 1.640), (-.708, 2.705), (-1.985, 2.705), (-2.095, 2.220), (-1.560, 2.080), (-.860, 1.500)], [.05, .30, .08, .08, .06, .25, .10])
    E = [(-.545, 1.318), (-.443, 1.645), (-.665, 2.755), (-1.585, 2.755), (-1.585, 1.318)]
    edge = low(E, [.05, .40, .10, .09, .06])
    wide = (yo - yi) / 2 - .068
    top_, L = leaning(fr[1], fr[2], f.c)
    low_, L0 = leaning(fr[0], fr[1], f.c)
    F1 = rounded([(-wide, .026), (wide, .026), (wide - .010, L - .095), (-wide + .010, L - .095)], [.03, .03, .08, .08], pick(8, 4, 1))
    F0 = rounded([(-wide + .01, .072), (wide - .01, .072), (wide, L0 - .024), (-wide, L0 - .024)], [.08, .08, .03, .03], pick(8, 4, 1))
    B1 = rounded([(-wide + .02, z(2.29)), (wide - .02, z(2.29)), (wide - .03, z(2.695)), (-wide + .03, z(2.695))], .06, pick(8, 4, 1))
    through = lambda o, where: X.prism(X.cross(o), where[0], -.12, .12).translate(tuple(where[1]))      # noqa: E731
    side = lambda o, a, b: X.prism(X.cross(o) if isinstance(o, np.ndarray) else o, SIDE, a, b)          # noqa: E731
    frame = shell - side(W3, yi - .1, yi + .1) - through(F1, top_) - through(F0, low_) - X.prism(X.cross(B1 + [f.c, 0]), FRONT, x(-2.35), x(-1.98))
    gap = X.cross(edge)
    wall = frame - side(gap.offset(.004, X.m3.JoinType.Round, 2.0, 32), yo - .075, yo + .1) - side(W2, yo - .1, yo + .1)
    leaf = (shell ^ side(gap.offset(-.004, X.m3.JoinType.Round, 2.0, 32), yo - .058, yo + .1)) - side(W1, yo - .1, yo + .1)
    # painted: the lower edge, and behind the door's window a sweep up to the rear; what holds the glass is black
    line = f.P([(-.30, 1.445), (-.90, 1.445), (-1.36, 1.790), (-1.66, 2.110), (-2.40, 2.165)])
    under = side(np.array([*line, (x(-2.40), z(1.0)), (x(-.30), z(1.0))]), yi - .2, yo + .2)
    for name, mat, M, to in (("CAB FRAME", "blackpaint", wall - under, out), ("CAB SIDE", "body", wall ^ under, out), ("CAB DOOR", "blackpaint", leaf - under, door), ("CAB DOOR", "body", leaf ^ under, door)):
        to.append(X.true(X.solid(name, mat, M, 32), curve))
    out += X.seal("DOOR SEAL", K.grown(edge, -.010) * [-1, 1], K.plane((0, yo - .050, 0), (-1.0, 0, 0), (0, 0, 1.0)), .012, .012)
    # ---- the panes
    L_, R_ = K.plane((0, yo, 0), (-1.0, 0, 0), (0, 0, 1.0)), K.plane((0, yi, 0), (1.0, 0, 0), (0, 0, 1.0))
    s = (x(REAR[0][0]) - x(REAR[1][0])) / (z(2.8) - z(2.2))
    B_ = K.plane((x(REAR[1][0]) - s * z(2.2), f.c, 0), (0, -1.0, 0), (s, 0, 1.0))
    door += K.pane_in("DOOR", W1 * [-1, 1], L_)
    out += K.pane_in("SIDE", W2 * [-1, 1], L_) + K.pane_in("SIDE", W3, R_) + K.pane_in("REAR", B1, B_) + K.pane_in("FRONT", F1, top_) + K.pane_in("LOWER FRONT", F0, low_)
    out += C.roof(v, f)
    out += outside(f, fr, top_, wide, door)
    m = Model(every(out))
    with X.level("close" if K.close() else "light"):                 # (behind its panes, from further off: plain shapes)
        C.interior(m, v, f)
    C.lamps(m, f)
    m.parts += every(more_inside(f, top_, L, wide))
    hinge = (x(-1.585), yo - .012, z(1.4))
    for p in every(door):
        p.node = "door_fl"
    door = every(door)
    if v.doors == "open":
        a = math.radians(-105.0)
        c, q = math.cos(a), math.sin(a)
        Q = np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.0]])
        door = [p.moved(Q, np.array(hinge) - Q @ np.array(hinge)) for p in door]
    m.parts += door
    m.doors["door_fl"] = Door(hinge, "z", 105.0)
    m.boxes = [((x(-.42) - x(-2.22), yo - yi, z(2.9) - z(1.25)), ((x(-.42) + x(-2.22)) / 2, f.c, (z(2.9) + z(1.25)) / 2))]
    return m


def outside(f, fr, top_, wide, door) -> list:
    """Wiper, handle, hinges, the rails, the mirror, the beacon; what carries the cab."""
    x, z, yi, yo = f.x, f.z, f.yi, f.yo
    out, lay = [], lambda ps: [K.laid(p, top_) for p in every(ps)]    # noqa: E731
    # the wiper swings from above; its motor's cap, the arm, the blade parked upright
    if K.close():
        a, b = np.array([wide - .16, .965]), np.array([wide - .115, .47])
        out += lay([X.turned("WIPER", "blackpaint", [(0, 0), (.030, 0), (.027, .030), (0, .034)], 20).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (a[0], a[1], .004)), tube("WIPER", "blackpaint", [(a[0], a[1], .030), (a[0] + .008, a[1] - .16, .040), (b[0], b[1], .026)], [.010, .008, .006], 8),
                    tube("WIPER", "blackpaint", [(b[0], b[1] - .33, .020), (b[0], b[1], .026), (b[0], b[1] + .33, .020)], .0055, 6), X.slab("WIPER BLADE", "rubber", [(b[0] - .005, b[1] - .35), (b[0] + .005, b[1] - .35), (b[0] + .005, b[1] + .35), (b[0] - .005, b[1] + .35)], K.FLAT, .006, .018, .001)])
    out.append(X.slab("CAB FRAME", "blackpaint", rounded([(f.c - wide, fr[1][1] - .016), (f.c + wide, fr[1][1] - .016), (f.c + wide, fr[1][1] + .020), (f.c - wide, fr[1][1] + .020)], .006, 2), FRONT, fr[1][0] - .032, fr[1][0] - .003, .004))
    y = yo + .055                                                     # to climb in by: on the front post and behind the door
    P = K.through([(x(-.470), yo - .004, z(1.545)), (x(-.452), y - .012, z(1.575)), (x(-.450), y, z(1.66)), (x(-.490), y, z(1.90)), (x(-.590), y, z(2.38)), (x(-.608), y - .012, z(2.45)), (x(-.628), yo - .004, z(2.48))], pick(.03, .08, .3))
    out.append(tube("CAB RAIL", "blackpaint", P, .013, pick(10, 5, 3)))
    out += [p for p in rail_flat([(x(-1.640), yo, z(1.62)), (x(-1.640), y, z(1.62)), (x(-1.640), y, z(2.06)), (x(-1.640), yo, z(2.06))])]
    if K.close():
        w = K.against((x(-.700), yo, z(1.388)), (0, 1, 0))
        o = rounded([(-.075, -.032), (.075, -.032), (.075, .032), (-.075, .032)], .014, 5)
        door += [p.moved(*w) for p in (X.slab("DOOR HANDLE", "plastic", o, K.FLAT, -.004, .006, .003), X.slab("DOOR HANDLE", "dark", K.grown(o, -.010), K.FLAT, .004, .0068, 0), X.slab("DOOR HANDLE", "plastic", rounded([(-.066, .000), (.050, .000), (.050, .024), (-.066, .024)], .010, 4), K.FLAT, .010, .022, .005),
                                        X.turned("DOOR HANDLE", "zinc", [(0, 0), (.008, 0), (.008, .004), (0, .004)], 16).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (.056, -.012, .006)))]
        for q in (1.50, 2.12, 2.60):
            out += X.hinge((x(-1.585), yo + .001, z(q)), (0, 0, 1), (0, 1, 0), .085, .010, .034)
        out += [p.moved(*K.against((x(-1.72), yo, z(1.42)), (0, 1, 0))) for p in (X.slab("DOOR CATCH", "plastic", rounded([(-.02, -.03), (.02, -.03), (.02, .03), (-.02, .03)], .008, 3), K.FLAT, 0, .030, .005),)]
        # the air's way in: a grille in the painted flank behind the door, the number under the window
        w = K.against((x(-1.915), yo, z(1.50)), (0, 1, 0))
        o = rounded([(-.155, -.085), (.155, -.085), (.155, .085), (-.155, .085)], .03, 5)
        out += [p.moved(*w) for p in (X.slab("CAB VENT", "plastic", o, K.FLAT, -.004, .006, .003, holes=[K.grown(o, -.014)]), X.slab("CAB VENT", "dark", K.grown(o, -.010), K.FLAT, -.001, .0012, 0), *(X.slab("CAB VENT", "plastic", [(-.145, q - .0045), (.145, q - .0045), (.145, q + .0045), (-.145, q + .0045)], K.FLAT, .001, .0045, 0) for q in np.linspace(-.060, .060, 7)))]
        out += [p.moved(*K.against((x(-1.915), yo + .0004, z(1.955)), (0, 1, 0))) for p in K.sticker("load", .09)]
    # the mirror on the front post
    at = np.array([x(-.640), yo, z(2.58)])
    out.append(tube("MIRROR ARM", "blackpaint", K.through([at, at + [.05, .05, .015], at + [.10, .13, .02], at + [.10, .13, -.08]], pick(.02, .06, .2)), .010, pick(10, 6, 3)))
    w = K.against(at + [.075, .135, -.12], (-1.0, -.42, 0))
    o = rounded([(-.085, -.140), (.085, -.140), (.085, .140), (-.085, .140)], .040, pick(8, 4, 1))
    out += [X.slab("MIRROR", "plastic", o, K.FLAT, -.050, 0, .020).moved(*w), X.slab("MIRROR GLASS", "chrome", K.grown(o, -.012), K.FLAT, -.002, .0008, 0).moved(*w)]
    # a flashing lamp behind on the roof
    b = np.array([x(-1.93), yi + .20, float(C.crown(f, np.array([[x(-1.93), yi + .20]]))[0]) - .004])
    out += [X.revolve("BEACON", "plastic", [(0, 0), (.056, 0), (.056, .020), (.050, .026), (0, .026)], pick(28, 12, 5), "z").moved(t=b), X.revolve("BEACON", "lens_amber", [(0, .024), (.046, .024), (.046, .078), (.038, .094), (.020, .101), (0, .102)], pick(28, 12, 5), "z", 46).moved(t=b)]
    # four rubber feet between frame and cab, seen in the gap; the edge plate under it
    for a in (-.62, -2.08):
        for q in (yi + .12, yo - .10):
            out += few(X.revolve("CAB MOUNT", "rubber", [(0, 0), (.045, 0), (.052, .010), (.052, .026), (.045, .034), (0, .034)], pick(18, 8, 5), "z", 40).moved(t=(x(a), q, z(1.262) - .032)))
    return out


def rail_flat(P) -> list:
    from .excavator_house import rail
    return rail(P, r=.0125, bend=.035, mat="blackpaint")


def more_inside(f, top_, L, wide) -> list:
    """What makes it a place of work: the sun blind, the belt, warm air's nozzles, the lit screen, buttons on the levers, a bottle."""
    x, z, c = f.x, f.z, f.c
    if not K.close():
        return []
    on = lambda p: K.laid(p, top_)                                    # noqa: E731
    out = [on(tube("SUN BLIND", "plastic", [(-wide + .05, L - .135, -.085), (wide - .05, L - .135, -.085)], .020, 12)), on(X.slab("SUN BLIND", "vinyl", [(-wide + .07, L - .30), (wide - .07, L - .30), (wide - .07, L - .135), (-wide + .07, L - .135)], K.FLAT, -.078, -.076, 0)),
           on(rbox("SUN BLIND", "alu", (2 * wide - .13, .012, .008), (0, L - .302, -.077), .002, 1))]
    sx, sz = x(-1.44), z(1.62)
    belt = [(sx - .20, c + .27, sz - .02), (sx - .16, c + .245, sz + .12), (sx - .06, c + .12, sz + .165), (sx - .03, c, sz + .172), (sx - .06, c - .12, sz + .165), (sx - .16, c - .245, sz + .12), (sx - .20, c - .27, sz - .02)]
    B = K.through(belt, .04)
    out += [X.whole([K.part("BELT", "signal", np.array([a + [.020, 0, .012], a - [.020, 0, .008], b - [.020, 0, .008], b + [.020, 0, .012]]), np.array([(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)]), 60) for a, b in zip(B[:-1], B[1:])]), rbox("BELT", "blackpaint", (.052, .055, .018), (sx - .030, c + .02, sz + .180), .004, 1)]
    for q in BOTH:                                                    # nozzles behind the seat and on the front consoles
        for a, b in ((-1.965, 2.112),):
            out += [X.revolve("AIR NOZZLE", "blackpaint", [(0, 0), (.040, 0), (.040, .010), (.030, .014), (0, .008)], 20, "z").moved(t=(x(a), c + q * .24, z(b) - .012))]
        b = np.array([x(-1.115) + .036, c + q * .335, z(1.968) + .222])
        out += [tube("SWITCH", m, [b + [-.010, d, -.006], b + [-.004, d, .006]], .0045, 7) for d, m in ((-.011, "lens_red"), (.0, "signal"), (.011, "white"))]
    # what the screen shows: a lit field with bars and a round dial
    w = K.against((x(-.80), f.yi + .115, z(1.99)), (-1, .50, .10))
    pic = [X.slab("SCREEN PICTURE", "mark_blue", [(-.112, -.058), (.112, -.058), (.112, .068), (-.112, .068)], K.FLAT, .0009, .0011, 0), X.slab("SCREEN PICTURE", "led", X.circle(-.055, .012, .036, 20), K.FLAT, .0011, .0013, 0, holes=[X.circle(-.055, .012, .029, 20)])]
    pic += [X.slab("SCREEN PICTURE", "led", [(.015, q), (.015 + e, q), (.015 + e, q + .009), (.015, q + .009)], K.FLAT, .0011, .0013, 0) for q, e in ((.045, .080), (.025, .055), (.005, .070), (-.015, .040), (-.040, .080))]
    out += [K.laid(p, w) for p in pic]
    # the mat with its ribs, a foot rest in front, a fire hammer on the rear post
    out += [rbox("FLOOR MAT", "rubber", (.36, .010, .005), (x(-.98), c + d, z(1.314)), 0, 0) for d in np.linspace(-.30, .30, 13)]
    out += [rbox("FOOT REST", "blackpaint", (.05, .22, .030), (x(-.66), c + q * .34, z(1.345)), .006, 1) for q in BOTH]
    out += [tube("HAMMER", "lens_red", [(x(-1.99), f.yo - .075, z(2.24)), (x(-1.99), f.yo - .075, z(2.40))], .010, 8), rbox("HAMMER", "blackpaint", (.016, .018, .070), (x(-1.99), f.yo - .075, z(2.42)), .003, 1)]
    return out


def mounts(v) -> dict:
    got = C.mounts(v)
    f = Cab(v)
    w = (f.yo - f.yi) / 2
    got.update(roof_front=Mount((f.x(-.72), f.c, f.z(2.90)), (0, 0, 1), w - .10), roof_rear=Mount((f.x(-2.00), f.c, f.z(2.895)), (0, 0, 1), w - .12), post_l=Mount((f.x(-.60), f.yo - .002, f.z(2.45)), (0, 1, 0), .10), post_rear=Mount((f.x(-2.10), f.yo - .002, f.z(1.95)), (0, 1, 0), .10))
    return got


MODULES = (Place("walker_cab", "Cab of a walking excavator", cab, weight=6, asks=("rear", "width", "floor", "top", "seat", "room", "deck", "arm", "n", "doors"), mounts=mounts, gives=("roof", "door")),)
