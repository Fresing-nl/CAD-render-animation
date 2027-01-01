"""A locomotive with hoods (task 0905c1): a frame with a walkway round it, one cab right across with windows that lean inwards under a wide roof, a long and a short hood of folded sheets with
doors, louvres, a radiator at the end, rails along both sides. x = 0 its middle, z from the rail. Drawn 3.08 m wide, 4.225 m high, floor at 1.43. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, rbox, rect, revolve, rounded, solid, tube
from ..train_frame import Body, Field, Number, Option
from ..trains_plain.locos import ASKS
from ._kit import sized
from ._look import LIMITS, Look, drawn

FLOOR, HIGH = 1.430, 4.225
BELT, EAVE, LEAN = 3.160, 3.830, .240            # where the cab's side starts to lean, where the roof lies on it, how far it leans in till there
RAIL = "alu_paint"
CAB_AT = {"near": -.14, "middle": .0, "rear": -.26, "front": .36, "end": -.42}          # the cab's middle, as a part of the length


@drawn
def body(v):
    return _body(v)


def hull(name, mat, pts, r=.02, seg=8, angle=30):
    """A body pulled tight over balls at the given points: folded sheet with round edges."""
    from manifold3d import Manifold
    if r <= 0:
        return solid(name, mat, Manifold.hull_points(np.asarray(pts, float)), angle)
    ball = Manifold.sphere(r, seg)
    return solid(name, mat, Manifold.batch_hull([ball.translate(tuple(float(q) for q in p)) for p in pts]), angle)


class Hood:
    """The drawing's numbers at another width, floor and roof."""
    def __init__(self, v):
        self.v, self.w, self.f, self.h = v, v.wide / 2, v.floor, v.high
        self.k = (v.high - v.floor) / (HIGH - FLOOR)
        self.wh = min(v.hood_wide / 2, self.w - .35)
        L, long = v.length / 2, v.cab_long
        self.L, self.long = L, long
        self.cx = max(-L + long / 2, min(L - long / 2, CAB_AT[v.cab] * v.length))
        self.a, self.b = self.cx - long / 2, self.cx + long / 2

    def z(self, z):
        return self.f + (z - FLOOR) * self.k


def _body(v):
    s, c = Look(v, LIMITS["body"], 0), Hood(v)
    L, w, f = c.L, c.w, c.f
    frame(s, v, c)
    cab(s, v, c)
    n = len(s.out)
    longest = max(c.a + L, L - c.b)
    for way, end, start in ((1, L - .02, c.b), (-1, -L + .02, c.a)):
        if abs(end - start) > .45:
            hood(s, v, c, way, start, end, abs(end - start) >= longest - .05)
    for p in s.out[n:]:
        p.zone = 1                                                # the hoods can have a colour of their own
    if v.near:
        rails(s, v, c)
        aside(s, v, c)
    s.logo += [(q, c.cx, c.z(2.62), min(1.45, c.long - .35), .62, w + .0025) for q in (1, -1)]
    return s.ready()


# ------------------------------------------------------------------------------------------------ the frame
def frame(s, v, c):
    L, w, f = c.L, c.w, c.f
    deep = .620 if v.skirt == "deep" else .280
    s.box("WALKWAY", "chassis", (-L, L), (-w + .03, w - .03), (f - .10, f - .008), 0, 0)
    s.boxes.append(((2 * L, 2 * w, .28), (0, 0, f - .14)))
    s.box("FRAME", "chassis", (-L, L), (.36, .56), (f - .30, f - .09), 0, 0, both=True)
    if not v.near:
        s.both(M.slab("FRAME SIDE", "chassis", rect(-L, f - deep, L, f, 0), SIDE, w - .03, w, 0))
        return
    # the side plate: openings for the hand, a foot along its lower edge
    holes = []
    if v.skirt == "deep":
        for x in np.arange(-L + .55, L - .5, 1.32):               # in pairs, low in the plate
            for q in (0, .34):
                if not any(at - .60 < x + q < at + .60 for at in (table_at(c), panel_at(c))):
                    holes.append(rounded(rect(x + q, f - .545, x + q + .17, f - .425, 0), .012, v.pick(3, 1, 0)))
        holes.append(rounded(rect(panel_at(c) - .24, f - .43, panel_at(c) + .24, f - .08, 0), .02, v.pick(3, 1, 0)))
    s.both(M.slab("FRAME SIDE", "chassis", rounded([(-L, f - deep + .06), (-L + .06, f - deep), (L - .06, f - deep), (L, f - deep + .06), (L, f - .004), (-L, f - .004)], .015, 2), SIDE, w - .022, w, v.pick(.003, 0, 0), seg=1, holes=holes),
           M.slab("FRAME LIP", "chassis", [(w - .10, f - deep - .004), (w + .004, f - deep - .004), (w + .004, f - deep + .012), (w - .10, f - deep + .012)], FRONT, -L + .06, L - .06, v.pick(.003, 0, 0), seg=1),
           M.slab("FRAME LIP", "chassis", [(w - .06, f - .012), (w + .012, f - .012), (w + .012, f), (w - .06, f)], FRONT, -L, L, v.pick(.003, 0, 0), seg=1))
    if v.skirt == "deep":
        s.both(M.slab("FRAME BACK", "dark", rect(-L + .1, f - .56, L - .1, f - .05, 0), SIDE, w - .16, w - .15, 0))
        panel(s, v, c)
    for a, b in ((-L, c.a), (c.b, L)):                              # the walkway: plates with a tread, bolted down
        if b - a < .2:
            continue
        m = max(1, round((b - a) / 1.2))
        for i in range(m):
            x0, x1 = a + (b - a) * i / m + .003, a + (b - a) * (i + 1) / m - .003
            s.both(M.slab("WALKWAY PLATE", "tread", rect(x0, c.wh - .02, x1, w - .012, 0), TOP, f - .010, f, 0))
            for x in (x0 + .06, x1 - .06) if v.close else ():
                s.both(M.bolt((x, w - .06, f), (0, 0, 1), .009, washer=False))


# ------------------------------------------------------------------------------------------------ the cab
def cab(s, v, c):
    a, b, w, f, z, k = c.a, c.b, c.w, c.f, c.z, c.k
    belt, eave = z(BELT), z(EAVE)
    lean = LEAN * min(1, k)
    mid, half, up = c.cx, c.long / 2, eave - belt
    slope = float(np.hypot(up, lean))
    s.boxes += [((c.long, 2 * w, belt - f), (mid, 0, (f + belt) / 2)), ((c.long, 2 * w - .24, up), (mid, 0, (belt + eave) / 2)), ((c.long + .5, 2 * w - .5, c.h - eave), (mid, 0, (c.h + eave) / 2))]
    section = [(-w, f), (w, f), (w, belt), (w - lean, eave), (-w + lean, eave), (-w, belt)]
    roof(s, v, c, eave)
    if not v.near:
        s.put(M.slab("CAB SIDE", "body", section, FRONT, a, b, 0))
        s.both(M.laid(M.slab("CAB SIDE GLASS", "gloss", rect(-half + .15, .10, half - .15, slope - .08, 0), TOP, .002, .010, 0), M.plane((mid, w, belt), (-1, 0, 0), (0, -lean, up))))
        for x, g in ((b, 1), (a, -1)):
            s.box("CAB SCREEN GLASS", "gloss", (x, x + g * .01), (-w + .42, w - .42), (max(top_of(c, True), top_of(c, False)) + .05, eave - .10), 0, 0)
        return
    e = v.pick(.010, .005, 0)
    # ---- the sides: upright sheet with a hem at its foot, a seam over it, the leaning band with one long window in three
    s.both(M.slab("CAB SIDE", "body", rounded(rect(a, z(1.890), b, belt + .004, 0), .004, 1), SIDE, w - .035, w, 0),
           M.slab("CAB FOOT", "body", rounded(rect(a + .003, f - .055, b - .003, z(1.870), 0), .02, 3), SIDE, w - .030, w + .006, e, both=False),
           M.slab("CAB HEM", "body", [(w - .01, z(1.866)), (w + .018, z(1.872)), (w + .018, z(1.886)), (w - .01, z(1.902))], FRONT, a + .01, b - .01, .002, seg=1))
    for x in (a + .014, b - .014):                                # the bent corner between a side and an end wall
        s.both(tube("CAB CORNER", "body", [(x, w - .014, f), (x, w - .014, belt - .003), (x, w - lean - .014, eave)], .0145, v.pick(12, 8, 4)))
    lean_on = M.plane((mid, w, belt), (-1, 0, 0), (0, -lean, up))
    o = rounded(rect(-half + .13, .085, half - .13, slope - .070, 0), .075, v.pick(7, 4, 1))
    pieces = [M.slab("CAB BAND", "body", rect(-half, 0, half, slope, 0), TOP, -.035, 0, 0, holes=[o]),
              M.slab("SIDE GLASS RUBBER", "rubber", M.grown(o, .020), TOP, -.012, .010, v.pick(.005, 0, 0), seg=v.pick(2, 1, 1), holes=[M.grown(o, -.026)]), M.slab("SIDE GLASS", "pane", M.grown(o, -.012), TOP, -.010, -.004, 0)]
    for q in (-(half - .13) / 3, (half - .13) / 3):
        pieces.append(M.slab("SIDE GLASS POST", "rubber", rect(q - .028, .09, q + .028, slope - .075, 0), TOP, -.010, .008, v.pick(.004, 0, 0), seg=1))
    for sgn in (-1, 1) if v.close else ():                          # hinges and catches of the outer two that open
        pieces += [M.slab("GLASS CATCH", "blackpaint", rect(sgn * (half - .13) - .03, q, sgn * (half - .13) + .03, q + .055, .006, 2), TOP, .008, .024, .003) for q in (.16, slope - .22)]
    s.both([M.laid(p, lean_on) for p in pieces])
    # ---- the end walls: a door beside the hood on the right as one looks out, a window over the hood right into the other corner
    for x, g in ((b, 1), (a, -1)):
        end_wall(s, v, c, x, g, section, belt, eave, lean)
    inside(s, v, c, belt, eave, lean)
    # letters on the side
    for sgn in (1, -1):
        s.put(words.strip("number", .105, .80, (mid, sgn * w, z(2.080)), (0, sgn, 0), name="CAB NUMBER", lift=.0020))
        if v.skirt == "deep" and v.close:
            s.put(words.strip("number", .085, .85, (table_at(c) + (1.12 if table_at(c) > c.cx else -1.12), sgn * w, f - .20), (0, sgn, 0), name="FRAME NUMBER", lift=.0020))


def top_of(c, long):
    """How high a hood is; the short one stands a little higher (what cools the engine is in it)."""
    return c.f + (c.v.hood_high + (0 if long else .065)) * (c.h - c.f)


def end_wall(s, v, c, x, g, section, belt, eave, lean):
    w, f, z = c.w, c.f, c.z
    long = (x == c.b) == (c.L - c.b >= c.a + c.L)
    over = max(top_of(c, long) + .055, f + .9)
    y = c.wh + .035                                               # the door's inner edge
    side = -g                                                     # which side the door is on
    wide = w - .070 - y
    door = [(y, f + .015), (w - .070, f + .015), (w - .070, belt - .02), (w - .070 - lean * .84, eave - .11), (y, eave - .11)]
    lean_at = lambda h: w - max(0, h - belt) / (eave - belt) * lean                                                          # noqa: E731
    pane = [(-lean_at(over) + .13, over), (y - .09, over), (y - .09, eave - .09), (-lean_at(eave - .09) + .13, eave - .09)]
    turn = lambda q: [(side * a, h) for a, h in q][::side]                                                                    # noqa: E731
    holes = []
    X = (x - .035, x) if g > 0 else (x, x + .035)
    out_ = lambda d0, d1: (x + min(g * d0, g * d1), x + max(g * d0, g * d1))                                                  # noqa: E731
    if wide > .30:
        d = rounded(turn(door), .05, v.pick(5, 3, 1))
        holes.append(M.grown(d, .006))
        gl = [(y + .085, z(2.98)), (w - .150, z(2.98)), (w - .150, belt - .02), (w - .150 - lean * .80, eave - .20), (y + .085, eave - .20)]
        gl = rounded(turn(gl), .045, v.pick(5, 3, 1))
        s.put(M.slab("CAB DOOR", "body", d, FRONT, *out_(-.030, -.004), v.pick(.005, 0, 0), seg=1, holes=[gl]),
              M.slab("DOOR GLASS RUBBER", "rubber", M.grown(gl, .016), FRONT, *out_(-.020, .006), v.pick(.004, 0, 0), seg=1, holes=[M.grown(gl, -.022)]), M.slab("DOOR GLASS", "pane", M.grown(gl, -.010), FRONT, *out_(-.016, -.010), 0),
              tube("DOOR GRIP", "stainless", [(x - g * .004, side * (y + .10), z(2.40)), (x + g * .055, side * (y + .10), z(2.40)), (x + g * .055, side * (y + .10), z(2.66)), (x - g * .004, side * (y + .10), z(2.66))], .010, v.pick(10, 6, 4)))
        for h in (1.62, 2.62, 3.62) if v.close else ():
            s.box("DOOR HINGE", "body", out_(-.004, .016), sorted((side * (w - .095), side * (w - .050))), (z(h) - .05, z(h) + .05), .006, 2)
        q0, q1 = sorted((side * (y - .03), side * (w - lean)))
        s.put(M.slab("DOOR DRIP", "body", rect(q0, eave - .092, q1, eave - .078, 0), FRONT, *out_(-.002, .028), .003, seg=1))
    if eave - .09 - over > .18:
        p = rounded(turn(pane), .06, v.pick(6, 3, 1))
        holes.append(p)
        s.put(M.slab("WINDSCREEN RUBBER", "rubber", M.grown(p, .020), FRONT, *out_(-.012, .010), v.pick(.005, 0, 0), seg=v.pick(2, 1, 1), holes=[M.grown(p, -.024)]), M.slab("WINDSCREEN", "pane", M.grown(p, -.010), FRONT, *out_(-.012, -.004), 0))
        for q in (-.55, .35):                                      # a wiper on each half
            m = side * (q * c.wh)
            s.put(revolve("WIPER BEARING", "blackpaint", [(0, 0), (.026, 0), (.026, .02), (.014, .035), (0, .035)], v.pick(16, 10, 5), "x").moved(np.diag([g, g, 1.0]), (x, m, eave - .045)),
                  tube("WIPER ARM", "blackpaint", [(x + g * .030, m, eave - .045), (x + g * .034, m + .16, eave - .16), (x + g * .020, m + .30, over + .13)], .0065, v.pick(8, 5, 4)),
                  tube("WIPER BLADE", "black", [(x + g * .010, m + .27, eave - .15), (x + g * .010, m + .34, over + .045)], .0075, v.pick(6, 4, 3)))
    s.put(M.slab("CAB END", "body", rounded(section, [.012, .012, .02, .02, .02, .02], v.pick(3, 1, 0)), FRONT, *X, v.pick(.006, 0, 0), seg=1, holes=holes))


def roof(s, v, c, eave):
    """A lid folded from one sheet: flat in the middle, falling to all four sides, out over the end windows as a visor. Two horns, an aerial, a lamp's hood."""
    x0, x1, w, h = c.a - .40, c.b + .40, c.w - LEAN * min(1, c.k) + .165, eave + .185 * c.k          # thin and low: horns and exhaust are the highest
    horn = eave + (h - eave) * .62 + .05
    # On a low cab the horns stand above the stack. Keep that outline at a distance.
    if horn + .085 + .056 > c.h:
        for x in (c.b + .10, c.a - .10):
            if v.near:
                s.boxes.append(((.28, .11, .14), (x, .20, horn + .07)))
            else:
                s.box("HORN", "alu", (x - .14, x + .14), (.145, .255), (horn, horn + .14), 0, 0)
    if not v.near:
        s.put(hull("CAB ROOF", "body", [(x, y, q) for x, y, q in ((x0, w - .11, eave), (x1, w - .11, eave), (x0, .11 - w, eave), (x1, .11 - w, eave), (c.a, .88, h), (c.b, .88, h), (c.a, -.88, h), (c.b, -.88, h))], 0))
        return
    r = .022
    low = [(x, y, q) for x in (x0 + r, x1 - r) for y in (w - .11 - r, .11 + r - w) for q in (eave - .02 + r, eave + .030)]
    top = [(x, y, h - r) for x in (c.a + .02, c.b - .02) for y in (.88, -.88)]
    s.put(hull("CAB ROOF", "body", low + top, r, v.pick(16, 8, 4), 34))
    s.box("CAB CEILING", "headliner", (c.a + .04, c.b - .04), (-w + .32, w - .32), (eave - .035, eave - .022), 0, 0)
    for i, y in enumerate((.20, -.02)):                            # horns on the visor: a bell, a throat, a foot
        for g, x in ((1, c.b + .06), (-1, c.a - .06)):
            q = horn
            s.put(revolve("HORN", "alu", [(.012, -.16), (.014, -.02), (.022, .06), (.050, .115), (.056, .118), (.050, .108), (.016, .05), (.008, -.02), (0, -.16)], v.pick(20, 10, 5), "x").moved(np.diag([g, g, 1.0]), (x + g * .04, y, q + .085 - .03 * i)),
                  tube("HORN FOOT", "chassis", [(x - g * .02, y, q - .06), (x - g * .02, y, q + .08)], .011, v.pick(8, 5, 4)))
    s.put(tube("AERIAL", "blackpaint", [(c.cx - .3, -.45, h - .01), (c.cx - .3, -.45, h + .03)], .045, v.pick(20, 10, 6)))
    for q in (-.42, .42):
        s.box("ROOF RIB", "body", (c.a + .10, c.b - .10), (q - .03, q + .03), (h - .012, h + .012), .010, v.pick(2, 1, 0))


def inside(s, v, c, belt, eave, lean):
    w, f, z = c.w, c.f, c.z
    s.box("CAB FLOOR", "interior", (c.a + .04, c.b - .04), (-w + .04, w - .04), (f, f + .02), 0, 0)
    s.both(M.slab("CAB LINING", "headliner", [(c.a + .04, f), (c.b - .04, f), (c.b - .04, belt - .01), (c.a + .04, belt - .01)], SIDE, w - .075, w - .060, 0))
    if c.long < 1.5:
        return
    for g in (1, -1):                                             # a desk with a screen by each side window, a seat that turns
        x, y = c.cx + g * (c.long / 2 - .42), -g * (w - .52)
        s.put(rbox("DESK", "interior", (.55, .72, .16), (x, y, z(2.66)), .03, v.pick(2, 0, 0)), rbox("DESK FOOT", "interior", (.40, .55, z(2.60) - f), (x + g * .05, y, (z(2.60) + f) / 2), .02, 0))
        s.put(M.slab("DESK SCREEN", "gloss", rect(x - .02, z(2.76), x + .02, z(3.02), .01, 1), SIDE, y - .17, y + .17, .004, seg=1))
        x -= g * .72
        sg = v.pick(2, 0, 0)
        s.put(rbox("SEAT", "seat", (.46, .46, .12), (x, y, z(2.24)), .05, sg), rbox("SEAT BACK", "seat", (.12, .44, .62), (x - g * .24, y, z(2.62)), .05, sg), rbox("SEAT HEAD", "seat", (.09, .26, .16), (x - g * .26, y, z(3.04)), .04, sg))
        s.close(revolve("SEAT POST", "black", [(0, 0), (.06, 0), (.05, z(2.20) - f), (0, z(2.20) - f)], 16, "z").moved(t=(x, y, f)))


# ------------------------------------------------------------------------------------------------ the hoods
def hood(s, v, c, g, start, end, long):
    """A hood from the cab's wall to the end: upright sides, a shoulder, a flat top; doors all along, a radiator behind a mesh at the end."""
    f, w = c.f, c.wh
    top = top_of(c, long)
    sh, wt = top - .23, w - .30
    n = abs(end - start)
    lo, hi = sorted((start, end))
    s.boxes += [((n, 2 * w, sh - f), ((lo + hi) / 2, 0, (sh + f) / 2)), ((n, 2 * wt + .2, top - sh), ((lo + hi) / 2, 0, (sh + top) / 2))]
    section = [(-w, f), (w, f), (w, sh), (wt, top), (-wt, top), (-w, sh)]
    exhaust = long and n > 1.5
    if not v.near:
        if exhaust:
            x = start + g * .30
            s.box("STACK", "galv", (x - .15, x + .15), (-.45, -.15), (top, c.h), 0, 0)
        s.put(M.slab("HOOD", "body", section, FRONT, lo, hi, 0))
        s.box("RADIATOR MESH", "dark", (end, end + g * .008), (-w + .16, w - .16), (f + .20, sh - .06), 0, 0)
        return
    cut = max(n * .42, n - 1.35) if n > 1.9 else 0                   # the end is a section of its own: a joint before it
    r = v.pick(.018, .010, 0)
    A = lambda d: start + g * d                                                                                               # noqa: E731
    for d0, d1 in ((0, cut - .004), (cut + .004, n - .16)) if cut else ((0, n - .16),):
        s.put(M.slab("HOOD", "body", rounded(section, [0, 0, .045, .045, .045, .045], v.pick(5, 2, 1)), FRONT, *sorted((A(d0), A(d1))), 0, angle=30))
    if cut:
        s.put(M.slab("HOOD JOINT", "rubber", [(y * .994, h - .008 * (h > f)) for y, h in section], FRONT, *sorted((A(cut - .006), A(cut + .006))), 0))
    back = [(A(n - .165), y * (1 - r / w), h - r * (h > f)) for y, h in section]
    face = [(A(n - r), y, h) for y, h in ((-w + .10, f), (w - .10, f), (w - .10, sh - .02), (wt - .03, top - .07), (-wt + .03, top - .07), (-w + .10, sh - .02))]
    s.put(hull("HOOD END", "body", back + face, r, v.pick(12, 8, 4), 34))
    radiator(s, v, c, g, end, long, w, sh, top)
    # ---- doors along both sides
    z0, z1 = f + .13, sh - .065
    at = [(.05, cut - .05), (cut + .06, n - .20)] if cut else [(.05, n - .20)]
    i = 0
    for d0, d1 in at:
        m = max(1, round((d1 - d0) / .62))
        for j in range(m):
            p, q = d0 + (d1 - d0) * j / m + .012, d0 + (d1 - d0) * (j + 1) / m - .012
            door(s, v, *sorted((A(p), A(q))), z0, z1, w, ("plain", "louvre", "plain", "glass")[(i + (0 if long else 1)) % 4], j % 2)
            i += 1
    # ---- on top: hatches with a grille and a fan, eyes to lift by, the exhaust beside the cab
    y = wt - .06
    for d0, d1 in ((.55, cut - .10), (cut + .10, n - .28)) if cut else ((.30, n - .28),):
        if d1 - d0 < .4:
            continue
        x0, x1 = sorted((A(d0), A(d1)))
        s.put(M.slab("HOOD HATCH", "body", rect(x0, -y, x1, y, .03, v.pick(3, 1, 0)), TOP, top - .004, top + .014, v.pick(.005, 0, 0), seg=1, both=False))
        if d0 > .6 or not cut:
            m, R = (x0 + x1) / 2, min((x1 - x0) / 2, y) - .07
            s.put(revolve("FAN RING", "blackpaint", [(R, top), (R + .03, top), (R + .03, top + .045), (R, top + .045)], v.pick(48, 24, 8), "z").moved(t=(m, 0, 0)), revolve("FAN WELL", "black", [(0, top + .016), (R, top + .016), (R, top + .013), (0, top + .013)], v.pick(40, 20, 8), "z").moved(t=(m, 0, 0)))
            for q in np.arange(-R + .03, R, v.pick(.038, .08, .3)):
                e = float(np.sqrt(max(R * R - q * q, 0)))
                s.box("FAN GRILLE", "blackpaint", (m - e, m + e), (q - .003, q + .003), (top + .034, top + .042), 0, 0)
        else:
            for x in np.linspace(x0 + .12, x1 - .12, 3) if v.close else ():
                for t in (y, -y):
                    s.box("HATCH HINGE", "steel", (x - .035, x + .035), (t - .018, t + .018), (top + .002, top + .026), .003, 1)
    for d in (.16, n - .30):
        for t in (wt - .02, -wt + .02):
            x = A(d)
            s.put(tube("LIFTING EYE", "body", [(x - .04, t, top - .01), (x - .04, t, top + .05), (x, t, top + .078), (x + .04, t, top + .05), (x + .04, t, top - .01)], .010, v.pick(10, 6, 4), spline=v.pick(4, 2, 0)))
    if exhaust:
        x, y, h = A(.30), -.30, c.h
        o = rounded(rect(x - .15, y - .15, x + .15, y + .15, 0), .09, v.pick(6, 3, 1))
        s.put(M.slab("EXHAUST", "galv", o, TOP, top - .05, h, .004, seg=1, holes=[M.grown(o, -.012)]), M.slab("EXHAUST MOUTH", "black", M.grown(o, -.010), TOP, h - .10, h - .08, 0), M.slab("EXHAUST RIM", "galv", M.grown(o, .010), TOP, h - .03, h - .008, .003, seg=1, holes=[M.grown(o, -.004)]))


def door(s, v, x0, x1, z0, z1, w, kind, hand):
    """One door in a hood's side: a sheet with rolled edges a finger before it, two locks, two hinges; louvres, or a grille with darkness behind."""
    if x1 - x0 < .16:
        return
    o = rounded(rect(x0, z0, x1, z1, 0), .022, v.pick(4, 2, 0))
    hole = rounded(rect(x0 + .07, z1 - .62, x1 - .07, z1 - .10, 0), .02, v.pick(3, 1, 0)) if kind == "glass" and x1 - x0 > .3 else None
    s.both(M.slab("HOOD DOOR", "body", o, SIDE, w - .010, w + .014, v.pick(.006, .003, 0), seg=v.pick(2, 1, 1), both=False, holes=[hole] if hole is not None else ()))
    if hole is not None:
        s.both(M.slab("DOOR DARK", "black", M.grown(hole, .01), SIDE, w - .006, w + .001, 0))
        for h in np.arange(z1 - .60, z1 - .11, v.pick(.032, .07, .3)):
            s.both(M.slab("DOOR BLADE", "body", [(w, h + .016), (w + .012, h - .004), (w + .012, h + .001), (w, h + .021)], FRONT, x0 + .068, x1 - .068, 0))
    elif kind == "louvre" and x1 - x0 > .3:
        for h in np.arange(z0 + .12, z0 + .62, v.pick(.045, .09, .3)):
            s.both(M.slab("DOOR LOUVRE", "body", [(w + .012, h), (w + .030, h + .002), (w + .029, h + .007), (w + .012, h + .030)], FRONT, x0 + .09, x1 - .09, v.pick(.0015, 0, 0), seg=1))
    e, l = (x0, x1) if hand else (x1, x0)                            # hinges on this edge, locks on that
    t = 1 if l < e else -1
    for q in (.16, .84):
        h = z0 + (z1 - z0) * q
        s.close(M.hinge((e, w + .012, h), (0, 0, 1), (0, 1, 0), .085, .009, .030, "body"), both=True)
        s.both(M.slab("DOOR LOCK", "blackpaint", rect(l + t * .045 - .017, h - .045, l + t * .045 + .017, h + .045, .014, v.pick(4, 2, 1)), SIDE, w + .010, w + .022, v.pick(.004, 0, 0), seg=1))
        s.close(revolve("DOOR LOCK PIN", "zinc", [(0, .008), (.009, .008), (.011, .003), (.011, 0), (0, 0)], 12, "y").moved(t=(l + t * .045, w + .021, h + .012)), both=True)


def radiator(s, v, c, g, end, long, w, sh, top):
    """The hood's end: a plate with the number above, below it the radiator behind two fields of mesh in one frame."""
    f = c.f
    y, z0, z1 = w - .155, f + .16, sh - .09
    X = lambda a, b: sorted((end + g * a, end + g * b))                                                                         # noqa: E731
    s.put(M.slab("NUMBER PLATE", "body", rounded(rect(-y, z1 + .035, y, sh + .055, 0), .02, 3), FRONT, *X(-.004, .010), .004, seg=1))
    m = (z0 + z1) / 2 + .12
    for a, b in ((z0, m - .012), (m + .012, z1)) if long else ((z0, z1),):
        s.put(M.slab("RADIATOR FRAME", "body", rect(-y, a, y, b, .018, v.pick(3, 1, 0)), FRONT, *X(-.004, .024), v.pick(.005, .003, 0), seg=1, holes=[rect(-y + .045, a + .045, y - .045, b - .045, .01, v.pick(2, 0, 0))]))
        s.put(M.slab("RADIATOR BACK", "black", rect(-y + .03, a + .03, y - .03, b - .03, 0), FRONT, *X(-.002, .004), 0))
        if long:                                                  # a square mesh
            p = v.pick(.034, .075, .3)
            for q in np.arange(-y + .045 + p / 2, y - .045, p):
                s.box("RADIATOR MESH", "blackpaint", X(.012, .017), (q - .0025, q + .0025), (a + .04, b - .04), 0, 0)
            for q in np.arange(a + .045 + p / 2, b - .045, p):
                s.box("RADIATOR MESH", "blackpaint", X(.010, .015), (-y + .04, y - .04), (q - .0025, q + .0025), 0, 0)
        else:                                                     # upright blades
            for q in np.arange(-y + .065, y - .050, v.pick(.040, .08, .3)):
                s.put(M.slab("RADIATOR BLADE", "body", [(end + g * .004, q - .010), (end + g * .020, q + .006), (end + g * .020, q + .012), (end + g * .004, q - .004)][::g], TOP, a + .04, b - .04, 0))
        s.box("RADIATOR POST", "blackpaint" if long else "body", X(.012, .022), (-.008, .008), (a + .04, b - .04), 0, 0)
    s.put(words.strip("number", .085, .80, (end + g * .010, 0, (z1 + sh) / 2 + .045), (g, 0, 0), name="HOOD NUMBER", lift=.0015))


# ------------------------------------------------------------------------------------------------ rails, small things
def rails(s, v, c):
    """Rails along the walkway: high beside the cab, a step lower further on; posts on the frame's edge, a second rail at knee height."""
    f, y, n, r = c.f, c.w - .035, v.pick(12, 7, 5), .0185
    hi, lo = f + 1.38, f + 1.05
    for g, a, b in ((1, c.b + .03, c.L - .04), (-1, c.a - .03, -c.L + .04)):
        long = abs(b - a)
        if long < .5:
            continue
        A = lambda d: a + g * d                                                                                                  # noqa: E731
        step = long > 2.0
        for k in (0, .50):
            u, q = hi - k, lo - k
            line = [(A(.0), y, u), (A(.80), y, u), (A(1.02), y, q), (A(long), y, q)] if step else [(A(0), y, q), (A(long), y, q)]
            if k == 0:                                            # down again at the end, into the lower rail: the head's own rail goes on from there
                line = [(A(0), y, f), *line, (A(long), y, q - .50)]
            s.both(tube("SIDE RAIL", RAIL, _soft(line, .07), r if k == 0 else r * .85, n))
        for d in ([.84] if step else []) + list(np.linspace(1.02 if step else 0, long - .22, max(2, round((long - (1.02 if step else 0)) / 1.15) + 1))[1 if not step else 0:]):
            if step and d == .84:
                continue
            s.both(tube("SIDE RAIL POST", RAIL, [(A(d), y, f), (A(d), y, lo)], r * .9, n))
        for d in np.linspace(0, long - .22, 4) if v.close else ():
            s.both(M.slab("RAIL FOOT", RAIL, rect(A(d) - .035, y - .035, A(d) + .035, y + .030, .006, 1), TOP, f, f + .010, .002, seg=1))


def _soft(line, r):
    """A bent tube: every corner cut by two points, so that it goes round."""
    P = [np.asarray(p, float) for p in line]
    out = [P[0]]
    for a, b, c in zip(P[:-2], P[1:-1], P[2:]):
        u, w = a - b, c - b
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        q = min(r, lu * .45, lw * .45)
        p0, p1 = b + u / lu * q, b + w / lw * q
        out += [p0, b * .5 + (p0 + p1) * .25, p1]
    return [*out, P[-1]]


def table_at(c):
    """The middle of the table with the locomotive's data: under the long hood's walkway, beside the cab."""
    return c.b + .72 if c.L - c.b >= c.a + c.L else c.a - .72


def panel_at(c):
    """The middle of the panel with taps and switches: in the frame under the cab."""
    return c.cx + (.30 if table_at(c) > c.cx else -.30)


def panel(s, v, c):
    """Set into the frame's side: a plate with three taps, a gauge, a main switch and lines of pipe; beyond it sockets for the workshop's cable at both ends, struts behind the openings."""
    X, f, w, n = panel_at(c), c.f, c.w, v.pick(14, 8, 5)
    s.both(M.slab("PANEL", "greypaint", rect(X - .25, f - .44, X + .25, f - .07, 0), SIDE, w - .085, w - .080, 0))
    for i, (q, mat) in enumerate(((-.17, "tap_red"), (-.06, "tap_yellow"), (.05, "tap_red"))):
        s.both(M.turned("PANEL TAP", "brass", [(0, w - .080), (.022, w - .080), (.022, w - .045), (0, w - .045)], n).moved(t=(X + q, 0, f - .33)),
               M.slab("PANEL TAP", mat, rounded(rect(X + q - .012, f - .335, X + q + .012, f - .245, 0), .008, 2), SIDE, w - .045, w - .036, .002, seg=1))
    s.both(M.turned("GAUGE", "blackpaint", [(0, w - .08), (.050, w - .08), (.050, w - .050), (0, w - .050)], n + 6).moved(t=(X - .13, 0, f - .155)), M.turned("GAUGE FACE", "white", [(0, w - .0505), (.041, w - .0505), (.041, w - .0485), (0, w - .0485)], n + 6).moved(t=(X - .13, 0, f - .155)),
           M.slab("MAIN SWITCH", "tap_yellow", rounded(rect(X + .10, f - .40, X + .21, f - .29, 0), .01, 2), SIDE, w - .080, w - .056, .003, seg=1), M.slab("MAIN SWITCH", "tap_red", rect(X + .145, f - .385, X + .165, f - .305, .006, 2), SIDE, w - .056, w - .030, .002, seg=1),
           M.slab("PANEL BOX", "blackpaint", rounded(rect(X - .01, f - .215, X + .20, f - .10, 0), .01, 2), SIDE, w - .080, w - .040, .003, seg=1))
    for x in (-c.L + .22, c.L - .22):
        s.both(M.slab("SOCKET BOX", "greypaint", rounded(rect(x - .085, f - .235, x + .085, f - .065, 0), .015, 3), SIDE, w - .002, w + .040, .005, seg=1), M.slab("SOCKET LID", "alu_paint", rounded(rect(x - .055, f - .205, x + .055, f - .095, 0), .012, 3), SIDE, w + .040, w + .052, .003, seg=1))
    for x in np.arange(-c.L + .9, c.L - .6, .66):
        s.both(M.slab("FRAME STRUT", "castiron", rect(x - .02, f - .58, x + .02, f - .10, 0), SIDE, w - .15, w - .035, 0))


def aside(s, v, c):
    """Boxes for batteries and tools on the walkway beside the cab, the big table with the locomotive's data on the frame, small signs, taps to fill it, a row of hatches."""
    f, w, L = c.f, c.w, c.L
    g, a = (1, c.b) if L - c.b >= c.a + L else (-1, c.a)
    n = L - abs(a) if g * a > 0 else L + abs(a)
    if n > 2.2 and w - c.wh > .42:
        for i in range(2):
            x0, x1 = sorted((a + g * (.12 + .56 * i), a + g * (.64 + .56 * i)))
            s.both(M.slab("BATTERY BOX", "greypaint", rounded(rect(x0, f, x1, f + .34, 0), .015, 2), SIDE, c.wh + .10, w - .10, .008), M.slab("BATTERY LID", "greypaint", rect(x0 - .012, f + .34, x1 + .012, f + .372, .008, 2), SIDE, c.wh + .088, w - .088, .006))
            for q in (x0 + .12, x1 - .12) if v.close else ():
                s.both(M.slab("BOX LOCK", "zinc", rect(q - .018, f + .27, q + .018, f + .36, .005, 1), SIDE, w - .101, w - .084, .003))
    if v.skirt != "deep" or not v.close:
        return
    for sgn in (1, -1):
        R = np.stack([np.array([-sgn, 0, 0.]), np.array([0, 0, 1.]), np.array([0, sgn, 0.])], 1)
        lay = lambda ps, x, h: s.put([p.moved(R, (x, sgn * (w + .0006), h)) for p in ps])                                      # noqa: E731,B023
        X = table_at(c)
        h0 = f - .55
        lines = [M.slab("SIGN", "white", [*rect(-.45, y, .45, y + .006, 0)], TOP, 0, .0008, 0) for y in np.linspace(.02, .47, 7)] + [M.slab("SIGN", "white", [*rect(x, .02, x + .005, .476, 0)], TOP, 0, .0008, 0) for x in (-.45, .10, .445)]
        lay(lines, X, h0)
        for i, (t, u) in enumerate((("BEND", "R 50 M"), ("LENGTH", "10.35 M"), ("PARKED", "35 T"), ("BRAKE G", "58 T"), ("BRAKE P", "60 T"), ("WEIGHT", "67 T"))):
            lay([p.moved(t=(-.43, .045 + .075 * i, 0)) for p in M.letters(t, .034, "white", weight=.15)] + [p.moved(t=(.13, .045 + .075 * i, 0)) for p in M.letters(u, .034, "white", weight=.15)], X, h0)
        lay(M.sticker("warn", .085), panel_at(c) + .34, f - .20)
        way = 1 if table_at(c) < c.cx else -1
        for x in (panel_at(c) + way * .52, panel_at(c) + way * .74):
            s.put(revolve("FILLER", "tap_red" if abs(x - panel_at(c)) > .6 else "castiron", [(0, .030), (.045, .030), (.052, .022), (.055, 0), (0, 0)], 24, "y").moved(np.diag([1.0, sgn, sgn]), (x, sgn * w, f - .44)))


SKIRTS = Field("skirt", "Frame", (Option("flat", "Shallow, bogies below it"), Option("deep", "Deep, the wheels behind it")))
CABS = Field("cab", "Cab", (Option("rear", "Behind the middle"), Option("near", "Just behind the middle"), Option("middle", "In the middle"), Option("front", "At the front"), Option("end", "At the rear")))
MODULES = (
    Body("loco_hood", "Hood and one cab", body, version=2, says=("number", "mark"), weight=4, kinds=("rail_loco",), length=(6.0, 23.5, .01, 14.7), over=3.7, clear=lambda v: v.bed - .28, belly=lambda v: v.bed - .75, waist=lambda v: v.bed + .5, gives=("hood",),
         mass=lambda v: 2.6 * v.length,
         usual={"body_across": 3.08, "body_bed": 1.45, "body_top": 4.22, "body_cab_long": 2.4, "body_hood_high": .62, "body_hood_wide": 1.8, "body_skirt": "flat", "gear": "diesel", "head": "balcony", "tail": "balcony"},
         **{**sized(ASKS, fields=(CABS, SKIRTS, Number("cab_long", "Cab's length", 1.4, 4.5, .1), Number("hood_high", "Hood's height beside the cab's", .3, 1.0, .01, ""), Number("hood_wide", "Hood's width", 1.0, 3.0, .05))), "close": True}),
)
