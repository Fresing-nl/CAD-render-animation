"""What a walking excavator stands on, without its legs (task 0908b): the welded box between them with its collar, ring and screws, the ears of the four legs, the
steps over the swing cylinders, the swivel with the hoses out to every leg; and its wheels: a tyre with deep lugs, a rim one looks far into, the motor in it.

Places are metres from the ring's middle at scale 1 = 14 t; the pins are ``walker_legs``'s (nothing here moves one). Sizes: ``tasks/0908/REF-excavators.md`` part 2.
"""
from __future__ import annotations

import math

import numpy as np

from .. import excavator_kit as X
from ..excavator_kit import BOTH, drawn, pick, tube
from ..kit import FRONT, SIDE, TOP, Model, rbox, revolve, rounded
from ._kit import Shape

K = X.K
UPRIGHT = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])          # what is drawn along y stands up
PAINT = "greypaint"                                                 # everything under the ring


def every(q) -> list:
    """Pieces out of lists, tuples and generators as one list."""
    return [q] if isinstance(q, X.Part) else [] if q is None else [p for one in q for p in every(one)]


def few(*q) -> list:
    """Pieces for the Close-up only."""
    return every(q) if K.close() else []


def edge(r) -> float:
    """A plate's bevel: from close by only."""
    return r if K.close() else 0.0


def upright(ps, at) -> list:
    """Pieces drawn along y round 0, stood up at a place."""
    return [p.moved(UPRIGHT, at) for p in every(ps)]


# --------------------------------------------------------------------------------------------- its name
def _sign(c, b=.23) -> tuple:
    """The figures the shared letters have not: as ``excavator_kit._letter``."""
    if c == "1":
        return [np.array([(.17, 0), (.17 + b, 0), (.17 + b, 1), (.20, 1), (0, .80), (0, .60), (.17, .72)])], .17 + b
    if c == "4":
        w = .74
        return [np.array([(w - .13 - b, 0), (w - .13, 0), (w - .13, 1), (w - .13 - b, 1)]), np.array([(0, .22), (w, .22), (w, .22 + b * .92), (0, .22 + b * .92)]), np.array([(0, .22), (b * 1.05, .22 + b * .4), (w - .13, 1), (w - .13 - b * 1.05, 1), (0, .40)])], w
    if c == "W":
        w, q = 1.06, b * .98
        leg = lambda x0, x1: np.array([(x0, 1), (x0 + q, 1), (x1 + q, 0), (x1, 0)])      # noqa: E731
        return [leg(0, .19), leg(.19 + (w - q) / 2 - .19, .19), leg((w - q) / 2, w - q - .19), leg(w - q, w - q - .19)], w
    return X._letter(c, b)


def sign_wide(text, high) -> float:
    return sum(_sign(c)[1] + .17 for c in text.upper()) * high - .17 * high


def sign(text, high, mat="ink") -> list:
    """``X.bold`` with figures: large painted letters as one flat piece, the lower left corner at 0."""
    if not X.near():
        return []
    x, whole = 0.0, None
    for ch in text.upper():
        ps, w = _sign(ch)
        for q in ps:
            one = X.m3.CrossSection([q], X.m3.FillRule.NonZero)
            one = (one if one.area() > 0 else X.m3.CrossSection([q[::-1]])).translate((x, 0))
            whole = one if whole is None else whole + one
        x += w + .17
    q = whole.simplify(.001).to_polygons()
    V = np.concatenate(q) * high
    V = np.concatenate([V, np.zeros((len(V), 1))], 1)
    return [X.Part("LETTERS", mat, V, np.asarray(X.m3.triangulate(q), int), np.tile((0, 0, 1.0), (len(V), 1)), "body")]


# --------------------------------------------------------------------------------------------- plates and pins
def eye(name, at, half, r, mat=PAINT, edge=.007) -> list:
    """A cast eye along y with round rims."""
    return X.boss(name, at, half, r, mat=mat, edge=edge)


def disc(name, at, side, out, r, mat=PAINT) -> list:
    """A round doubler welded on a plate that looks ``side`` (y), ``out`` thick: where a pin goes through."""
    if not X.near():
        return []
    e = min(.004, out * .5)
    p = [(0, -.001), (r, -.001), (r, out - e), (r - e, out), (0, out)]
    return [X.turned(name, mat, p if side > 0 else [(a, -b) for a, b in p[::-1]], pick(28, 10, 6)).moved(t=at)] + \
        few(X.turned("WELD", mat, [(r - .001, 0), (r + .006, 0), (r - .001, .006)] if side > 0 else [(r - .001, -.006), (r + .006, 0), (r - .001, 0)], 28).moved(t=at))


def outline(pts, r) -> np.ndarray:
    return rounded(pts, r, pick(6, 3, 1))


def comb(a, b, y, z, out, n, high=.014) -> list:
    """The toothed edge of a step, from x = ``a`` to ``b``."""
    if not K.close():
        return []
    q = np.linspace(a, b, 2 * n + 1)
    P = [(x, z + (high if i % 2 else 0)) for i, x in enumerate(q)]
    return [X.slab("STEP", PAINT, [(b, z - .028), *P[::-1], (a, z - .028)], SIDE, *sorted((y, y + out * .005)), 0)]


# --------------------------------------------------------------------------------------------- the frame between the legs
@drawn
def frame(v):
    from .walker_legs import FROM, PIPES, pins, scale_of
    k = scale_of(v)
    x0, _y, z1 = v.ring
    px, py, pz = pins(v.wheelbase, v.width, v.tyre_r, k)
    R, top, low = min(.50 * k, py), z1 - .10, pz - .17 * k
    end = px - .245 * k                                               # the box ends here before the upright pins
    if not X.near():
        o = [(-end, -.40 * k), (end, -.40 * k), (end, .40 * k), (-end, .40 * k)]
        out = [X.slab("FRAME", PAINT, o, TOP, low, top, 0), X.revolve("SLEW RING", "steel", [(0, top), (R, top), (R, z1 - .005), (0, z1 - .005)], 10, "z")]
        out += [X.slab("FRAME EAR", PAINT, [(sx * (px + .06 * k), sy * (py + .05 * k)), (sx * (px - .4 * k), sy * .40 * k), (sx * (px - .4 * k), sy * .2 * k), (sx * (px + .06 * k), sy * (py - .06 * k))][::sx * sy], TOP, pz + z * k, pz + (z + .028) * k, 0)
                for sx in BOTH for sy in BOTH for z in (-.15, .122)]
        out += [X.slab("STEP", PAINT, [(-.5 * k, q * .40 * k), (.5 * k, q * .40 * k), (.42 * k, q * .76 * k), (-.42 * k, q * .76 * k)][::q], TOP, pz + .13 * k, pz + .17 * k, 0) for q in BOTH]
        m = Model([p.moved(t=(x0, 0, 0)) for p in out])
        m.boxes = [((2 * end, .80 * k, top - low), (x0, 0, (top + low) / 2))]
        return m
    out = []
    P = lambda *pts: np.array(pts) * k                                # noqa: E731
    e = end / k
    # the box: its walls stand back a little between a top and a bottom plate, the weld all round
    half = [(e, .37), (.52, .535), (-.52, .535), (-e, .37), (-e, -.37), (-.52, -.535), (.52, -.535), (e, -.37)]
    rr = [.02, .06, .06, .02, .02, .06, .06, .02]
    big, wall = outline(P(*half), [r * k for r in rr]), None
    wall = K._ccw(K.grown(big, -.016 * k))
    t = .018 * k
    out.append(X.slab("FRAME", PAINT, wall, TOP, low + t - .001, top - t + .001, 0))
    hole = X.circle(0, 0, .27 * k, pick(48, 20, 8))
    out.append(X.slab("FRAME PLATE", PAINT, big, TOP, top - t, top, edge(.004), seg=1, holes=[hole]))
    out.append(X.slab("FRAME PLATE", PAINT, big, TOP, low, low + t, edge(.004), seg=1, holes=[X.circle(q * .43 * k, 0, .055 * k, 14) for q in BOTH]))
    for z in (low + t, top - t):                        # welds along the walls
        ring = np.concatenate([wall, np.full((len(wall), 1), z)], 1)
        out += few(tube("WELD", PAINT, ring, .006 * k, 5, closed=True))
    out.append(X.slab("BOTTOM COVER", PAINT, outline(P((-.24, -.24), (.24, -.24), (.24, .24), (-.24, .24)), .05 * k), TOP, low - .010 * k, low + .001, edge(.003), seg=1, holes=[X.circle(0, 0, .085 * k, pick(24, 10, 6))]))
    for a in np.arange(12) * math.pi / 6 + .26:
        r_ = .215 * k / max(abs(math.cos(a)), abs(math.sin(a)))
        out += few(X.screw((r_ * math.cos(a), r_ * math.sin(a), low - .010 * k), (0, 0, -1), .016 * k, "zinc"))
    # the collar with its gussets, the ring with its seal and screws
    n = pick(96, 32, 12)
    rev = lambda name, mat, prof, n_=n: X.revolve(name, mat, prof, n_, "z", closed=True)      # noqa: E731
    c0, c1 = R - .050 * k, R + .035 * k
    out.append(rev("RING COLLAR", PAINT, [(R - .10 * k, top - .001), (R - .012 * k, top - .001), (R - .012 * k, top + .026), (c1, top + .026), (c1 + .003, top + .029), (c1 + .003, top + .041), (c1, top + .044), (R - .10 * k, top + .044)]))
    for i in range(16):
        a = (i + .5) * math.pi / 8
        s = X.slab("RING RIB", PAINT, [(R - .014 * k, top - .001), (R + .10 * k, top - .001), (R + .10 * k, top + .008), (c1 - .004, top + .028), (R - .014 * k, top + .028)], SIDE, -.006, .006, 0)
        c_, s_ = math.cos(a), math.sin(a)
        if abs((R + .10 * k) * s_) < .53 * k or abs(c_) * R < .5 * k:
            out += few(s.moved(np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1.0]])))
    z2 = z1 - .006
    out.append(rev("SLEW RING", "steel", [(c0 - .03 * k, top + .043), (R - .001, top + .043), (R, top + .046), (R, z2 - .020), (R - .003, z2 - .017), (c0 - .03 * k, z2 - .017)]))
    out.append(rev("RING SEAL", "seal", [(c0, z2 - .018), (R - .012 * k, z2 - .018), (R - .014 * k, z2 - .008), (c0, z2 - .006)], pick(64, 20, 8)))
    out.append(rev("SLEW RING", "greased", [(.36 * k, top - .02), (c0 - .010 * k, top - .02), (c0 - .010 * k, z2 - .002), (.36 * k, z2 - .002)], pick(64, 20, 8)))
    for i in range(30 if K.close() else 0):                           # through the collar from below and into the ring from above
        a = i * math.pi / 15
        out += X.screw(((R + .017 * k) * math.cos(a), (R + .017 * k) * math.sin(a), top + .044), (0, 0, 1), .017 * k, "zinc")
    out += few(revolve("GREASE NIPPLE", "brass", [(0, .015), (.003, .014), (.0045, .009), (.0033, .006), (.0055, .004), (.0055, 0)], 6, "z").moved(K._turn((q, 0, 0)), (q * R, .02 * k, top + .060)) for q in BOTH)
    out += swivel(k, top, low)
    # ---- a leg's corner: two thick ears with their eyes, the web between them, the eyes of its swing cylinder
    for sx in BOTH:
        for sy in BOTH:
            M = np.diag([sx, sy, 1.0])
            put = lambda ps, M=M: [p.moved(M) for p in every(ps)]      # noqa: E731
            o = np.array([(px + .001, py + .078 * k), (px - .10 * k, py + .072 * k), (px - .335 * k, .515 * k), (px - .43 * k, .515 * k), (px - .43 * k, .17 * k), (px - .28 * k, .17 * k), (px - .02 * k, py - .078 * k), (px + .062 * k, py - .046 * k), (px + .062 * k, py + .046 * k)])
            o = outline(o, [.05 * k, .3 * k, .06 * k, 0, 0, .10 * k, .06 * k, .055 * k, .055 * k])
            for w in BOTH:
                a, b = sorted((pz + w * .114 * k, pz + w * .142 * k))
                out += put(X.slab("FRAME EAR", PAINT, o, TOP, a, b, edge(.004), seg=1))
                f = pz + w * .142 * k                                 # its eye's thicker rim
                out += put(p.moved(UPRIGHT, (px, py, f)) for p in disc("FRAME EAR", (0, 0, 0), w, .010 * k, .072 * k))
                g = [(px - .43 * k, f), (px - .16 * k, f), (px - .20 * k, f + w * .018 * k), (px - .43 * k, f + w * (.060 if w > 0 else .020) * k)]
                out += put(few(X.slab("FRAME RIB", PAINT, g, SIDE, .345 * k - .007, .345 * k + .007, edge(.002), seg=1)))
            web = [(.17 * k, pz - .115 * k), (.485 * k, pz - .115 * k), (.485 * k, pz + .115 * k), (.17 * k, pz + .115 * k)]
            out += put(X.slab("FRAME EAR", PAINT, web, FRONT, px - .255 * k, px - .232 * k, 0))
            rows = PIPES[sx > 0]                                      # where the leg's hoses begin: a plate on the ear, pipes to it out of the box
            (hx, hz), w = FROM, max(y for y, _h in rows) + .022
            u, tall = -w, hz + .055
            g = rounded([(u * k, .140 * k), (w * k, .140 * k), (w * k, tall * k), (u * k, tall * k)], [0, 0, .012 * k, .012 * k], 3)
            out += put(X.slab("HOSE PLATE", PAINT, [(py + a, pz + b) for a, b in g], FRONT, px + (hx - .022) * k, px + (hx - .012) * k, edge(.002), seg=1))
            for y, h in rows if K.close() else rows[::2]:
                q = np.array([(px + hx * k, py + y * k, pz + (hz + h) * k), (px + (hx - .06) * k, py + y * k, pz + (hz + h - .015) * k), (px - .40 * k, .43 * k + y * k * .5, pz + (.185 + h) * k)])
                out += put([tube("PIPE", "blackpaint", q, .0085 * k, pick(7, 3, 3)), *few(tube("HOSE NUT", "zinc", [q[0] - [.030 * k, 0, .005 * k], q[0] + [.004 * k, 0, 0]], .0135 * k, 6))])
            out += put(X.revolve("SWIVEL", "castiron", [(0, pz + .2625 * k), (.044 * k, pz + .2625 * k), (.044 * k, pz + .306 * k), (.040 * k, pz + .311 * k), (0, pz + .311 * k)], pick(28, 10, 6), "z", 35).moved(t=(px, py, 0)))
            for a in range(4):
                out += put(few(X.screw((px + .031 * k * math.cos(a * math.pi / 2 + .5), py + .031 * k * math.sin(a * math.pi / 2 + .5), pz + .311 * k), (0, 0, 1), .009, "zinc", washer=False)))
            # the swing cylinder's eyes stand out from the box' side
            mx, my = px - .65 * k, py + .16 * k
            o = rounded([(mx - .075 * k, .50 * k), (mx + .075 * k, .50 * k), (mx + .046 * k, my + .030 * k), (mx + .020 * k, my + .046 * k), (mx - .020 * k, my + .046 * k), (mx - .046 * k, my + .030 * k)], [0, 0, .04 * k, .03 * k, .03 * k, .04 * k], pick(4, 2, 1))
            for w in BOTH:
                out += put(X.slab("CYLINDER EAR", PAINT, o, TOP, *sorted((pz + w * .047 * k, pz + w * .065 * k)), edge(.003), seg=1))
            out += put(upright(X.pin("CYLINDER PIN", (0, 0, 0), .074 * k, .021 * k, 1, 200, mat="zinc"), (mx, my, pz)))
            # under the swing cylinder: a guard screwed to the box and the lower ear, so that no stone comes at it from below
            g = outline([(mx - .10 * k, .50 * k), (mx - .04 * k, my + .075 * k), (px - .20 * k, my + .095 * k), (px - .20 * k, .50 * k)], [0, .05 * k, .03 * k, 0])
            out += put(X.slab("CYLINDER GUARD", PAINT, g, TOP, pz - .162 * k, pz - .152 * k, edge(.003), seg=1))
            out += put(few(X.screw((x, .555 * k, pz - .162 * k), (0, 0, -1), .012 * k, "zinc") for x in (mx, px - .24 * k)))
    out += [p for q in BOTH for p in side_step(k, q, pz)]
    out += [p for q in BOTH for p in fittings(k, q, e * k, pz)]
    # its number plate and what every one carries
    for q in BOTH:
        out += few(p.moved(*K.against((q * .43 * k, q * .5195 * k, pz - .105 * k), (0, q, 0))) for p in K.sticker("load", .10 * k))
    m = Model([p.moved(t=(x0, 0, 0)) for p in every(out)])
    m.boxes = [((2 * end, .80 * k, top - low), (x0, 0, (top + low) / 2))]
    return m


def swivel(k, top, low) -> list:
    """The oil's way through the ring: a turned column in its middle with rows of ports, hoses from it into the box; its foot looks out of the bottom."""
    out = [X.revolve("SWIVEL", "castiron", [(0, low - .030 * k), (.060 * k, low - .030 * k), (.066 * k, low - .024 * k), (.066 * k, low + .05 * k), (.085 * k, low + .06 * k), (.085 * k, top - .06), (.070 * k, top - .05), (.070 * k, top + .055), (0, top + .055)], pick(28, 12, 6), "z", 35)]
    for i in range(8):
        a = i * math.pi / 4 + .2
        c, s = math.cos(a), math.sin(a)
        z = low + (.10 + .055 * (i % 4)) * k
        P = K.through(np.array([(.08 * k * c, .08 * k * s, z), (.13 * k * c, .13 * k * s, z), (.20 * k * math.cos(a + .25), .20 * k * math.sin(a + .25), z - .02 * k), (.25 * k * math.cos(a + .6), .25 * k * math.sin(a + .6), z - .05 * k)]), .04)
        out += few(tube("HOSE", "hose", P, .011 * k, 7), tube("HOSE END", "zinc", [P[0], P[1]], .016 * k, 6))
    for q in range(4):
        a = q * math.pi / 2 + .5
        out += few(X.screw((.045 * k * math.cos(a), .045 * k * math.sin(a), low - .030 * k), (0, 0, -1), .012 * k, "zinc", washer=False))
    for q in BOTH:                                                    # what holds its foot on the bottom plate
        out.append(rbox("SWIVEL", "castiron", (.13 * k, .060 * k, .016 * k), (q * .118 * k, 0, low - .010 * k), .003 if K.close() else 0, 1 if K.close() else 0))
    return out


def side_step(k, q, pz) -> list:
    """Over a side's two swing cylinders: a tread with toothed edges on its brackets, a tool box' lid between them."""
    z, out = pz + .150 * k, []
    M = np.diag([1.0, q, 1.0])
    o = rounded(np.array([(-.500, .517), (.500, .517), (.430, .775), (-.430, .775)]) * k, [0, 0, .045 * k, .045 * k], pick(4, 2, 1))
    ps = [X.slab("STEP", PAINT, o, TOP, z, z + .007, .002 if K.close() else 0, seg=1)]
    if K.close():                                                     # the tread: rings with a hole, in rows
        P = [(x * k, y * k) for i, y in enumerate((.575, .640, .705)) for x in np.arange(-.36 + .03 * (i % 2), .361, .060)]
        from .excavator_house import cones, spots
        V, T = cones(P, .006, .0165 * k, .012 * k, TOP, z + .0068)
        ps.append(K.part("STEP", PAINT, V, T, 60))
        V, T = spots(P, .0088 * k, TOP, z + .0132)
        ps.append(K.part("STEP", "dark", V, T, 60))
    ps += [X.slab("STEP", PAINT, [(-.430 * k, z - .045 * k), (.430 * k, z - .045 * k), (.430 * k, z + .002), (-.430 * k, z + .002)], SIDE, .768 * k, .776 * k, .002 if K.close() else 0, seg=1)]
    ps += comb(-.41 * k, .41 * k, .776 * k, z + .010, 1, 22)
    for x in (-.40, -.09, .09, .40):                                  # what carries it, off the box' side
        g = rounded(np.array([(.517, -.02), (.517, .004), (.765, .004), (.765, -.036), (.62, -.045)]) * k + [0, z], [0, 0, 0, .01 * k, .05 * k], 3)
        if abs(x) < .3:
            g = rounded(np.array([(.517, -.24), (.517, .004), (.765, .004), (.765, -.036), (.60, -.24)]) * k + [0, z], [0, 0, 0, .02 * k, .03 * k], 3)
        ps.append(X.slab("STEP BRACKET", PAINT, g, FRONT, x * k - .006, x * k + .006, 0))
    # the lid of the box between the brackets, with its latch
    from .excavator_house import latch
    y = .620 * k
    ps.append(X.slab("TOOL LID", "body", rounded(np.array([(-.080, -.215), (.080, -.215), (.080, -.020), (-.080, -.020)]) * k + [0, z], .015, pick(4, 2, 1)), SIDE, y - .16 * k + .02, y, .006 if K.close() else 0, seg=pick(2, 1, 1)))
    ps += [p for p in latch((0, y, z - .060 * k), (0, 1, 0), (0, 0, 1))]
    ps += [p for x in (-.05, .05) for p in X.hinge((x * k, y + .0005, z - .212 * k), (1, 0, 0), (0, 1, 0), .045, .006, .022)]
    out += [p.moved(M) for p in every(ps)]
    return out


def fittings(k, q, end, pz) -> list:
    """On the box' end between two legs: the plate the legs' hoses begin at, each with its nut; a towing eye under it."""
    M = np.diag([float(q), float(q), 1.0])
    ps = [X.slab("HOSE PLATE", PAINT, rounded([(-.255 * k, pz - .02 * k), (.255 * k, pz - .02 * k), (.255 * k, pz + .125 * k), (-.255 * k, pz + .125 * k)], .015, 3), FRONT, end - .002, end + .010, edge(.002), seg=1)]
    for s in BOTH:
        for y, z in HOSES_AT:
            a = np.array([end + .008, s * y * k, pz + z * k])
            ps += [*few(tube("HOSE NUT", "zinc", [a, a + [.016, 0, 0]], .021 * k, 6)), *few(tube("HOSE NUT", "zinc", [a + [.015, 0, 0], a + [.028, 0, 0]], .0145 * k, 10))]
    for s in BOTH:
        ps += few(p for z in (.005, .100) for p in X.screw((end + .010, s * .238 * k, pz + z * k), (1, 0, 0), .012, "zinc"))
    o = rounded(np.array([(-.005, -.030), (.060, -.030), (.095, -.012), (.095, .012), (.060, .030), (-.005, .030)]) * k + [end, 0], [0, .01, .02, .02, .01, 0], 3)
    ps += [X.slab("TOW EYE", PAINT, [(a, b) for a, b in o], TOP, pz - .115 * k, pz - .085 * k, edge(.004), seg=1, holes=[X.circle(end + .058 * k, 0, .017 * k, 12)])]
    return [p.moved(M) for p in every(ps)]


HOSES_AT = ((.075, .085), (.130, .085), (.185, .085), (.1025, .030), (.1575, .030))      # where the five hoses to one leg leave the plate: beside the middle, over the pin


# --------------------------------------------------------------------------------------------- the wheel
def rim_r(v) -> float:
    return .505 * v.tyre_r


@drawn
def wheel(v):
    """A left wheel's tyre, its middle at 0: a carcass with round flanks and slanting lugs a hand's breadth deep that begin past the middle in turns, left and right."""
    R, w = v.tyre_r, v.tyre_w
    rim = rim_r(v)
    if not X.near():
        return Model([revolve("TYRE", "rubber", [(rim, -w / 2), (R * .97, -w / 2), (R, -w * .3), (R, w * .3), (R * .97, w / 2), (rim, w / 2), (rim, w * .02), (0, w * .02)], 8, angle=50)])
    count, deep = 19, .068 * R
    b = w / 2
    fall = lambda q: .055 * b * (np.abs(q) / b) ** 2.4                # noqa: E731
    r0, H = R - deep, R - rim
    side = [(rim - .010, b * .74), (rim + .006, b * .80), (rim + .018, b * .845), (rim + .034, b * .85), (rim + .045, b * .885), (rim + .22 * H, b * .955), (rim + .40 * H, b * .985), (rim + .56 * H, b * .985), (rim + .70 * H, b * .955), (r0 - .040 * R, b * .905)]
    tread = [(r0 - fall(q), q) for q in np.array([.84, .55, .25, 0]) * b]
    if not K.close():
        side = [side[i] for i in (0, 3, 5, 7, 9)]
        tread = [tread[i] for i in (0, 3)]
    half = side + tread
    prof = [(r, -y) for r, y in half] + half[::-1][1 if half[-1][1] == 0 else 0:]
    out = [K._revolved("TYRE", "rubber", prof, pick(57, 19, 8), 55)]
    # one lug, drawn flat: u = along the tread, w across; from past the middle back to the shoulder, wider there, and down over the shoulder
    pitch = 2 * math.pi * R / count
    lug = _lug(R, b, deep, fall, pitch)
    other = X.Part(lug.name, lug.mat, lug.V * [1, -1, 1], lug.T[:, ::-1], lug.N * [1, -1, 1], lug.node)
    a = math.pi / count
    c, s = math.cos(a), math.sin(a)
    other = other.moved([[c, 0, -s], [0, 1, 0], [s, 0, c]])
    out += [K._around(lug, count), K._around(other, count)]
    if K.close():                                                     # the rib round its flank and what is moulded in it
        for q in (1,):
            out.append(K._revolved("TYRE", "rubber", [(rim + .50 * H, q * (b * .985 - .002)), (rim + .505 * H, q * (b * .985 + .005)), (rim + .525 * H, q * (b * .985 + .005)), (rim + .53 * H, q * (b * .985 - .002))], 57, 40))
            for ph in (.4 + math.pi / 2,):
                for p in K.letters("600-26.5", .036, "rubber", .2, .0025, name="TYRE LETTERS"):
                    rr = rim + .33 * H
                    t, r = ph + math.pi / 2 + (p.V[:, 0] - K.wide("600-26.5", .036) / 2) / rr, rr + p.V[:, 1]
                    V = np.stack([r * np.cos(t), np.full(len(t), b * .972) + p.V[:, 2] - .0005, r * np.sin(t)], 1)
                    g = K.part("TYRE LETTERS", "rubber", V, p.T, 30)
                    if g.N[:, 1].sum() < 0:
                        g.T, g.N = g.T[:, ::-1], -g.N
                    out.append(g)
    return Model(out)


def _lug(R, b, deep, fall, pitch):
    """A lug as a skin of its own: its top bent round the tyre, its flanks leaning, its shoulder falling away."""
    n = pick(7, 3, 2)
    t = np.append(np.linspace(0, .88, n - 1), 1.0)
    y = b * (-.085 + 1.060 * t)                                       # across: from past the middle to the shoulder
    u = pitch * (.18 - 1.18 * t ** 1.12)                              # along: it slants back
    wide = R * (.052 + .020 * t)                                      # half as wide on top, more at the foot
    top = np.where(t > .92, R - .020 * R, R) - fall(np.minimum(np.abs(y), b * .9))
    low = np.where(np.abs(y) > .84 * b, R - deep - .055 * R, R - deep - fall(y) - .004)
    rows, k0 = [], n - 2 if K.close() else n - 1
    for i in range(n):
        d = np.array([np.gradient(u)[min(i, n - 2)], np.gradient(y)[min(i, n - 2)]])
        d /= np.linalg.norm(d)
        side = np.array([d[1], -d[0]])                                # square across the lug
        ring = []
        for q, r, g in ((-1, low[i], 1.34), (-1, top[i] - .006 * R, 1.02), (-1, top[i], .90), (1, top[i], .90), (1, top[i] - .006 * R, 1.02), (1, low[i], 1.34)) if K.close() else ((-1, low[i], 1.3), (-1, top[i], 1.0), (1, top[i], 1.0), (1, low[i], 1.3)):
            e = np.array([u[i], y[i]]) + side * q * wide[i] * g
            if i >= k0:                                               # the shoulder is cut off straight, along the tyre
                e += d * (y[i] + .010 * b - e[1]) / d[1]
            e[1] = np.clip(e[1], -.24 * b, b * .985)
            a = e[0] / R
            ring.append((r * math.cos(a), e[1], r * math.sin(a)))
        rows.append(ring)
    G = np.array(rows)
    k, m = G.shape[:2]
    V, T = G.reshape(-1, 3), []
    for i in range(k - 1):
        for j in range(m - 1):
            q = i * m + j
            T += [(q, q + 1, q + m + 1), (q, q + m + 1, q + m)]
    for i, s in ((0, 1), (k - 1, -1)):                                # both ends
        T += [(i * m + a, i * m + c_, i * m + b_)[::s] for a, b_, c_ in (((0, 1, 4), (0, 4, 5), (1, 2, 3), (1, 3, 4)) if m == 6 else ((0, 1, 2), (0, 2, 3)))]
    T = np.array(T)
    c = V.mean(0) * .9
    if np.einsum("ij,ij->i", V[T].mean(1) - c, np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])).sum() < 0:
        T = T[:, ::-1]
    return K.part("TYRE LUG", "rubber", V, T, 30)


@drawn
def rim(v):
    """The rim in it, its middle at 0: a deep well, the disc with its ribs and studs far inside, the motor's planet drum in the middle."""
    R, w = v.tyre_r, v.tyre_w
    r, b = rim_r(v), w / 2
    d = .16 * b                                                       # the disc's outer face
    if not X.near():
        return Model([revolve("RIM", "body", [(r, b * .80), (r * .86, b * .74), (r * .80, d), (0, d)], 10, "y", 45), tube("HUB", "blackpaint", [(0, d, 0), (0, b * .62, 0)], r * .36, 6)])
    n = pick(56, 18, 8)
    well = [(r + .024, b * .86), (r + .022, b * .885), (r + .008, b * .885), (r - .002, b * .86), (r - .006, b * .74), (r - .018, b * .69), (r - .030, b * .62), (r - .036, b * .30), (r - .040, d + .020), (r - .058, d), (.60 * r, d), (.52 * r, d + .022), (0, d + .022)]
    back = [(0, d - .016), (r - .060, d - .016), (r - .050, -b * .62), (r - .020, -b * .72), (r + .006, -b * .80), (r + .010, -b * .86), (r + .022, -b * .87)]
    out = [K._revolved("RIM", "body", well, n, 32), K._revolved("RIM", "body", back, pick(40, 14, 8), 40)]
    for i in range(8 if K.close() else 0):                            # ribs from the disc up the well
        a = i * math.pi / 4
        o = [(.56 * r, d - .004), (r - .042, d - .004), (r - .034, b * .50), (r - .060, b * .47), (.80 * r, d + .030), (.62 * r, d + .016)]
        s = X.slab("RIM RIB", "body", rounded(o, [0, 0, 0, .015, .06, .02], pick(4, 1, 1)), np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]]), -.006, .006, .0015 if K.close() else 0, seg=1)
        c, q = math.cos(a), math.sin(a)
        out.append(s.moved([[c, 0, -q], [0, 1, 0], [q, 0, c]]))
    ring = []
    for i in range(12):                                               # the studs with their nuts
        a = (i + .5) * math.pi / 6
        at = np.array([.475 * r * math.cos(a), d + .020, .475 * r * math.sin(a)])
        if K.close():
            ring += X.screw(at, (0, 1, 0), .0195, "zinc") + [tube("BOLT", "zinc", [at, at + [0, .021, 0]], .0075, 6)]
        elif i % 2 == 0:
            ring.append(tube("BOLT", "zinc", [at, at + [0, .018, 0]], .017, 6))
    out += ring
    h, m = .385 * r, "blackpaint"                                     # the planet drum: a flange, the drum with its plugs, the lid
    out.append(X.turned("HUB", m, [(0, d + .015), (h, d + .015), (h, d + .050), (h * .93, d + .058), (h * .90, d + .118), (h * .84, d + .130), (h * .60, d + .132), (h * .57, d + .140), (0, d + .140)] if K.close() else [(0, d + .015), (h, d + .015), (h, d + .050), (h * .88, d + .125), (0, d + .140)], pick(40, 12, 8)))
    for i in range(10 if K.close() else 0):
        a = i * math.pi / 5
        out += X.screw((h * .73 * math.cos(a), d + .131, h * .73 * math.sin(a)), (0, 1, 0), .013, "zinc", washer=False)
    out += few(X.turned("HUB PLUG", "zinc", [(0, d + .139), (.018, d + .139), (.018, d + .146), (0, d + .146)], 10).moved(t=(0, 0, .035 * R)), X.turned("HUB PLUG", "zinc", [(0, d + .139), (.018, d + .139), (.018, d + .146), (0, d + .146)], 10).moved(t=(.030 * R, 0, -.02 * R)),
               tube("VALVE", "brass", [(0, b * .56, r - .040), (0, b * .72, r - .055)], .005, 6), tube("VALVE", "rubber", [(0, b * .72, r - .055), (0, b * .77, r - .059)], .0065, 7))
    return Model(out)


FRAME = ("ring", "wheelbase", "width", "tyre_r", "n", "legs", "leg_z")
MODULES = (Shape("walk_frame", "Frame between four legs", frame, version=2, asks=FRAME), Shape("walk_wheel", "Tyre with deep lugs", wheel, asks=("tyre_r", "tyre_w")), Shape("walk_rim", "Rim with a motor in it", rim, asks=("tyre_r", "tyre_w")))
