"""What a skid steer loader goes on (task 0891f): four equal wheels close together that never turn, or two rubber tracks round their own frames."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, m3, math, pick, rounded, tube
from ..kit import SIDE, Model, rbox
from ._kit import Run, Shape
from ._skin import pressed
from .earth_wheels import WASKS, wheel
from .runs import ROWS, four

LUG = .024                                                            # how far a track's bars stand out


@drawn
def stub(v):
    """What a wheel sits on: a flange on the chain's case, the hub's tube."""
    r, t = v.r, max(v.track, .12)
    out = []
    for s in BOTH:
        prof = [(0, 0), (r * 1.18, 0), (r * 1.18, .016), (r * .80, .026), (r * .70, .050), (r * .70, v.wide + .012), (0, v.wide + .012)]
        out.append(X.turned("HUB", "castiron", prof, pick(32, 14, 5), 40).moved(np.diag([1.0, s, s * 1.0]), (0, s * t, 0)))
        for a in range(0, 360, 45):
            c = math.radians(a + 22)
            out += few(X.screw((r * 1.0 * math.cos(c), s * (t + .018), r * 1.0 * math.sin(c)), (0, s, 0), .014, "zinc", washer=False))
    return Model(X.flat(out))


# --------------------------------------------------------------------------------------------- rubber tracks
def route(L, r):
    """The track's inner line and what it runs round: [(x, z, radius)] from the front idler over the top to the sprocket and along the ground; r = half its height.
    Read from the side view of a track loader of 3.7 t, whose track is 0.78 m high."""
    d, q = LUG + .022, r / .39                                        # the belt with its bars
    return d, [(-.022 * q, .246 * q, .246 * q - d), (-L + .170 * q, 2 * r - .240 * q, .240 * q - d), (-L - .020 * q, .210 * q, .210 * q - d)]


def belt_line(L, r, grow, n):
    """The closed line ``grow`` outside the belt's inner side: round the three wheels as a tight string."""
    d, W = route(L, r)
    c = None
    for x, z, q in W:
        k = m3.CrossSection([K.circle(x, z, q + grow, n)])
        c = k if c is None else c + k
    return np.asarray(c.hull().simplify(.0004).to_polygons()[0])


def along(P, n):
    """``n`` places evenly round a closed line: (place, way on, way out)."""
    Q = np.concatenate([P, P[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    s = (np.arange(n) + .5) * d[-1] / n
    at = np.stack([np.interp(s, d, Q[:, i]) for i in (0, 1)], 1)
    e = d[-1] / n * .35
    ways = np.stack([np.interp((s + e) % d[-1], d, Q[:, i]) - np.interp((s - e) % d[-1], d, Q[:, i]) for i in (0, 1)], 1)
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    return at, ways, np.stack([ways[:, 1], -ways[:, 0]], 1), d[-1]


@drawn
def tracks(v):
    """One belt a side with bars set off to each other, its guide lugs inside; a cast sprocket high at the back, idlers in front and behind, rollers in a frame."""
    L, r, w = v.wheelbase, v.tyre_r, v.tyre_w
    y0 = (v.width - w) / 2
    d, W = route(L, r)
    ps = []
    n = pick(96, 40, 14)
    inner, outer = belt_line(L, r, 0, n), belt_line(L, r, .022, n)
    if not X.near():
        for s in BOTH:
            ps.append(X.slab("TRACK", "rubber", belt_line(L, r, .040, 14), SIDE, *sorted((s * (y0 - w / 2), s * (y0 + w / 2))), 0))
        m = Model(ps)
        m.boxes = [((L + 2 * r, w, 2 * r), (-L / 2, s * y0, r)) for s in BOTH]
        return m
    b = w / 2
    ps.append(X.slab("TRACK", "rubber", outer, SIDE, -b + .004, b - .004, pick(.004, 0, 0), holes=[inner], seg=1, angle=30))
    # the bars: one half from each edge, the halves half a step apart, slanted
    _a, _w, _o, long = along(outer, 8)
    N = int(round(long / (.110 if r > .36 else .098) / 2) * 2)
    at, ways, out_, _l = along(outer, 2 * N)
    lug = np.array([(-.5, -.030), (.10, -.020), (.5, .006), (.5, .040), (.10, .022), (-.5, .014)])            # across its half of the belt 0 … 1, along it (metres)
    for q in BOTH:
        a = np.stack([lug[:, 1] * 1.0, q * (lug[:, 0] + .5) * (b + .012) - q * .012], 1)
        p = K.slab("TRACK BAR", "rubber", K._ccw(a), K.FLAT, -.004, LUG, pick(.005, 0, 0), seg=1, both=False, angle=35)
        p.T = p.T[(p.V[p.T][:, :, 2] > -.0035).any(1)]
        for c, t, o in list(zip(at, ways, out_))[(0 if q > 0 else 1)::2]:
            ps.append(p.moved(np.array([[t[0], 0, o[0]], [0, 1.0, 0], [t[1], 0, o[1]]]), (c[0], 0, c[1])))
    if K.close():                                                     # the iron teeth inside that keep it on its rollers
        at, ways, out_, _l = along(inner, N)
        for c, t, o in zip(at, ways, out_):
            for q in BOTH:
                ps.append(rbox("TRACK TOOTH", "rubber", (.040, .020, .034), (0, q * .045, -.016), 0, 0).moved(np.array([[t[0], 0, o[0]], [0, 1.0, 0], [t[1], 0, o[1]]]), (c[0], 0, c[1])))
    (xi, zi, ri), (xs, zs, rs), (xj, zj, rj) = W
    m = pick(34, 15, 8)
    # the sprocket: a hub with its motor, a ring of rollers between two plates
    T = 11
    if K.close():
        a = np.linspace(0, 2 * math.pi, T * 10, endpoint=False)
        o = np.stack([(rs - .012 - .018 * (.5 - .5 * np.cos(T * a))) * np.cos(a), (rs - .012 - .018 * (.5 - .5 * np.cos(T * a))) * np.sin(a)], 1)
    else:
        o = K.circle(0, 0, rs - .02, m)
    for q in BOTH:
        ps.append(X.slab("SPROCKET", "castiron", o, SIDE, q * .040 - .008, q * .040 + .008, pick(.002, 0, 0), seg=1).moved(t=(xs, 0, zs)))
    ps += few([tube("SPROCKET ROLLER", "worn", [(xs + (rs - .012) * math.cos(c), -.034, zs + (rs - .012) * math.sin(c)), (xs + (rs - .012) * math.cos(c), .034, zs + (rs - .012) * math.sin(c))], .014, 10) for c in (np.arange(T) + .0) * 2 * math.pi / T])
    h = b * .62
    g = rs * .62
    ps.append(X.turned("DRIVE HUB", "blackpaint", [(0, -b), (g * .80, -b), (g * .80, 0), (g, .010), (g, h * .55), (g * .94, h * .62), (g * .60, h * .66), (g * .56, h), (0, h)], m, 30).moved(t=(xs, 0, zs)))
    ps += few([X.screw((xs + g * .80 * math.cos(c), h * .63, zs + g * .80 * math.sin(c)), (0, 1, 0), .016, "zinc", washer=False) for c in np.arange(9) * 2 * math.pi / 9], X.turned("HUB PLUG", "zinc", [(0, 0), (.012, 0), (.012, .008), (0, .008)], 6).moved(t=(xs + g * .3, h - .001, zs)))
    ps.append(X.slab("DRIVE ARM", "greypaint", rounded([(xs - g * .5, zs - g * .7), (xs + rs + .06, zs - rs * .55), (xs + rs + .06, zs + g * .35), (xs - g * .5, zs + g * .7)], .05, pick(5, 2, 1)), SIDE, -b * .78, -.052, 0))
    # idlers: two dished discs on a hub
    for x, z, q in ((xi, zi, ri), (xj, zj, rj)):
        for e in BOTH:
            y1, y2 = .062, min(.062 + .11 * w / .4, b - .03)
            ps.append(X.turned("IDLER", "blackpaint", [(q * .30, y1 + .004), (q - .030, y1 + .004), (q - .004, y1), (q - .001, y1 + .006), (q - .001, y2 - .006), (q - .004, y2), (q - .034, y2), (q - .042, y1 + .030), (q * .46, y1 + .036), (q * .40, y2 - .01), (q * .30, y2 - .01)] if K.close() else
                               [(q * .30, y1), (q - .001, y1), (q - .001, y2), (q - .034, y2), (q - .042, y1 + .030), (q * .30, y1 + .030)], m, 30).moved(np.diag([1.0, e, e * 1.0]), (x, 0, z)))
        ps.append(tube("IDLER HUB", "castiron", [(x, -b * .72, z), (x, b * .72, z)], q * .30, pick(24, 9, 5)))
        ps += few(X.turned("HUB CAP", "castiron", [(0, 0), (q * .22, 0), (q * .20, .012), (0, .012)], 24).moved(t=(x, b * .72, z)))
    # rollers on the ground
    ra = .068 * r / .37
    x0, x1 = xj + rj * .55 + ra, xi - ri * .55 - ra
    k = max(3, int((x1 - x0) / (2.35 * ra)) + 1)
    for x in np.linspace(x0, x1, k):
        for e in BOTH:
            ps.append(X.turned("ROLLER", "blackpaint", [(0, .060), (ra - .003, .060), (ra, .064), (ra, b * .74), (ra - .006, b * .78), (ra * .62, b * .78), (ra * .55, b * .74), (0, b * .74)] if K.close() else [(0, .060), (ra, .060), (ra, b * .78), (0, b * .78)], pick(28, 11, 5), 30).moved(np.diag([1.0, e, e * 1.0]), (x, 0, d + ra)))
        ps.append(tube("ROLLER PIN", "castiron", [(x, -.07, d + ra), (x, .07, d + ra)], ra * .30, pick(12, 6, 4)))
    zr = d + 2 * ra                                                   # over the rollers
    # the frame: a welded box over the rollers that fills the track to just below its upper run, cut round the sprocket; the front idler in its fork
    q = r / .39
    top = lambda x, down: float(np.interp(x, [xs, xi], [zs + rs, zi + ri])) - down * q      # noqa: E731    below the upper run
    xm = xs + (rs + .020 * q)
    P = [(x0 - ra * .3, zr - ra * .75), (xi - .02 * q, zr - ra * .75), (xi + ri * .42, zi - .05 * q), (xi + ri * .42, zi + .05 * q), (xi - .02 * q, zi + .115 * q), (xi - .36 * q, top(xi - .36 * q, .085)), (xm + .05 * q, top(xm + .05 * q, .075)),
         (xm - .01 * q, zs - .02 * q), (xs + .05 * q, zs - rs - .018 * q), (xj + rj * .3, zs - rs - .045 * q), (x0 - ra * .3, zr + .055 * q)]
    f = rounded(P, [.03, .10, .04, .04, .10, .25, .05, .12, .10, .05, .05], pick(7, 3, 1))
    pocket = rounded([(xi - .33 * q, zr + .035 * q), (xi - .10 * q, zr + .035 * q), (xi - .10 * q, zi + .050 * q), (xi - .33 * q, zi + .105 * q)], .035 * q, pick(6, 2, 1))
    for e in BOTH:
        a, c = sorted((e * (b * .80), e * (b * .80 + .014)))
        ps.append(X.slab("TRACK FRAME", "greypaint", f, SIDE, a, c, pick(.005, 0, 0), seg=pick(2, 1, 1)))
    y1 = b * .80 + .014
    ps.append(X.slab("TRACK FRAME", "greypaint", K.grown(f, -.020 * q), SIDE, -b * .80, b * .80, 0))
    ps.append(pressed("FRAME COVER", "greypaint", K.grown(pocket, 0), 0, SIDE, y1 - .004, y1 + .008, .005, 1, pick(3, 1, 1)))
    if K.close():
        (cx0, cz0), (cx1, cz1) = pocket.min(0), pocket.max(0)
        for x, z in ((cx0 + .03 * q, cz0 + .03 * q), (cx1 - .03 * q, cz0 + .03 * q), (cx0 + .035 * q, cz1 - .045 * q)):
            ps += X.screw((x, y1 + .008, z), (0, 1, 0), .014, "zinc", washer=False)
        for x in np.linspace(x0, x1, k):                              # the rollers' bolts through the frame
            ps += X.screw((x, y1, zr - ra * .30), (0, 1, 0), .016, "zinc", washer=False)
        ps.append(X.slab("TENSIONER", "dark", K.circle(xi - .46 * q, zr + .075 * q, .026 * q, 20), SIDE, y1 + .0005, y1 + .001, 0))
    # one roller holds the upper run up, in front of the sprocket
    xu = xm + .19 * q
    zu = top(xu, 0)
    ps.append(X.turned("ROLLER", "blackpaint", [(0, -b * .55), (ra * .62, -b * .55), (ra * .62, b * .55), (0, b * .55)], pick(26, 10, 5), 30).moved(t=(xu, 0, zu - ra * .64)))
    out = [q.moved(np.diag([1.0, s, 1.0]), (0, s * y0, 0)) if s > 0 else q.mirrored().moved(t=(0, -y0, 0)) for s in BOTH for q in ps]
    # the arms the frames hang on the body with
    hb = min(v.width / 2 - w - .052, .40)
    for x in (x0 + .12, x1 - .10):
        for s in BOTH:
            ya, yb = sorted((s * (hb - .01), s * (y0 - b * .80 + .02)))
            out.append(rbox("FRAME ARM", "chassis", (.13, yb - ya, .11), (x, (ya + yb) / 2, zr + .085), .012 if K.close() else 0, 1 if K.close() else 0))
    m = Model(X.flat(out))
    m.boxes = [((L + 2 * r, w, 2 * r), (-L / 2, s * y0, r)) for s in BOTH]
    return m


MODULES = (
    Shape("skid_wheel_bar", "Wheel with bars, painted rim", wheel("bar", 8, "body", "body"), asks=WASKS), Shape("skid_wheel_block", "Wheel with blocks, painted rim", wheel("block", 8, "body", "body"), asks=WASKS),
    Shape("skid_stub", "Hub on the chain's case", stub, asks=("track", "r", "wide")),
    Run("skid_bar", "Four, tyres with bars", None, weight=4, asks=ROWS, wheels=four, steers=("skid",), shapes={"wheel": "skid_wheel_bar", "axle": "skid_stub"}),
    Run("skid_block", "Four, tyres with blocks", None, weight=2, asks=ROWS, wheels=four, steers=("skid",), shapes={"wheel": "skid_wheel_block", "axle": "skid_stub"}),
    Run("skid_tracks", "Rubber tracks", tracks, weight=5, asks=("wheelbase", "width", "tyre_r", "tyre_w"), tracks=True, steers=("skid",)))

