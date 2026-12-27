"""Steel tracks of a loader (task 0891f, round 2): a chain with shoes that have two bars each, a toothed wheel behind, an idler in front, rollers under a long box
and one above it. Sizes: ``crawler_arms`` (metres: x from the idler's middle, z from the ground; half the track's height = .50)."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, m3, math, pick, rounded, tube
from ..kit import SIDE, Model, rbox
from ._kit import Run
from ._skin import pressed
from .skid_runs import along

BAR, PLATE, HIGH, TREAD = .032, .022, .066, .052                      # the shoe's bars, its plate, the chain's middle over the plate's inner side, the rail inside that


def wheels(L, q):
    """[(x, z, radius of the chain's middle line)]: idler, sprocket, the roller above, the last roller below."""
    d = BAR + PLATE + HIGH
    return [(0, .512 * q, .512 * q - d), (-L, .555 * q, .462 * q - d), (-.535 * L, 1.130 * q - d - .06, .06), (-.875 * L, d + .06, .06), (-.10 * L, d + .06, .06)]


def line(L, q, grow, n=140):
    c = None
    for x, z, r in wheels(L, q):
        k = m3.CrossSection([K.circle(x, z, r + grow, n)])
        c = k if c is None else c + k
    return np.asarray(c.hull().simplify(.0004).to_polygons()[0])


@drawn
def tracks(v):
    L, q, w = v.wheelbase, v.tyre_r / .50, v.tyre_w
    b, y0 = w / 2, (v.width - w) / 2
    W = wheels(L, q)
    d = HIGH + PLATE
    if not X.near():
        ps = [X.slab("TRACK", "castiron", line(L, q, d + BAR * .6, 20), SIDE, *sorted((s * (y0 - b), s * (y0 + b))), 0) for s in BOTH]
        m = Model(ps)
        m.boxes = [((L + 2 * v.tyre_r, w, 2 * v.tyre_r), (-L / 2, s * y0, v.tyre_r)) for s in BOTH]
        return m
    ps = []
    P = line(L, q, 0)
    _a, _w, _o, long = along(P, 8)
    N = int(round(long / (.190 * q)))
    at, ways, out_, _l = along(P, N)
    p = long / N
    # a shoe across the track: a plate with two bars, its ends cut off
    e = pick(.004, 0, 0)
    prof = [(-.490 * p, HIGH), (.490 * p, HIGH), (.490 * p, HIGH + PLATE), (.40 * p, HIGH + PLATE), (.355 * p, d + BAR), (.255 * p, d + BAR), (.21 * p, HIGH + PLATE), (-.11 * p, HIGH + PLATE), (-.155 * p, d + BAR), (-.255 * p, d + BAR), (-.30 * p, HIGH + PLATE), (-.490 * p, HIGH + PLATE)]
    shoe = [X.slab("TRACK SHOE", "castiron", prof, SIDE, -b, b, e, seg=1)]
    if K.close():
        shoe += [X.slab("TRACK BOLT", "worn", K.circle(x * p, y, .015, 6), np.eye(3), HIGH + PLATE - .001, HIGH + PLATE + .011, 0) for x in (.03, .43) for y in (-.075, .075)][:4]
        lk = rounded([(-.55 * p, -.030), (-.40 * p, -.046), (.10 * p, -.046), (.55 * p, -.036), (.55 * p, .032), (.30 * p, HIGH), (-.42 * p, HIGH), (-.55 * p, .034)], [.028, 0, 0, .030, .030, 0, 0, .028], 1)
        shoe += [X.slab("TRACK LINK", "castiron", lk, SIDE, *sorted((s * .052, s * .080)), 0) for s in BOTH] + [tube("TRACK PIN", "worn", [(-.5 * p, -.090, 0), (-.5 * p, .090, 0)], .020, 6)]
        for a in shoe[1:5]:
            a.T = a.T[(a.V[a.T][:, :, 2] > HIGH + PLATE).any(1)]
    else:
        shoe += [rbox("TRACK LINK", "castiron", (p * .96, .030, HIGH + .044), (0, s * .066, (HIGH - .044) / 2), 0, 0) for s in BOTH]
    for c, t, o in zip(at, ways, out_):
        Q = np.array([[t[0], 0, o[0]], [0, 1.0, 0], [t[1], 0, o[1]]])
        ps += [a.moved(Q, (c[0], 0, c[1])) for a in shoe]
    (xi, zi, ri), (xs, zs, rs), (xu, zu, ru), (xl, zl, rl), (xf, _z, _r) = W
    n = pick(42, 18, 8)
    # the sprocket: a ring of teeth on a hub that stands out to the side with its cover and bolts
    T_ = 23
    if K.close():
        a = np.linspace(0, 2 * math.pi, T_ * 6, endpoint=False)
        r = rs + .004 - .026 * (.5 - .5 * np.cos(T_ * a))
        o = np.stack([r * np.cos(a), r * np.sin(a)], 1)
    else:
        o = K.circle(0, 0, rs - .010, n)
    ps.append(X.slab("SPROCKET", "worn", o, SIDE, -.044, .044, pick(.004, 0, 0), seg=1).moved(t=(xs, 0, zs)))
    hub = rs - .062
    ps.append(X.turned("DRIVE HUB", "greypaint", [(0, -b * .8), (hub * .8, -b * .8), (hub * .8, -.05), (hub, -.05), (hub, .075), (hub * .93, .085), (hub * .90, .100), (hub * .74, .110), (hub * .71, b * .62), (hub * .66, b * .66), (hub * .42, b * .67), (hub * .38, b * .74), (0, b * .74)], n, 30).moved(t=(xs, 0, zs)))
    ps += few([X.screw((xs + hub * .84 * math.cos(c), .100, zs + hub * .84 * math.sin(c)), (0, 1, 0), .022, "zinc", washer=False) for c in np.arange(16) * 2 * math.pi / 16],
              [X.screw((xs + hub * .54 * math.cos(c), b * .67, zs + hub * .54 * math.sin(c)), (0, 1, 0), .018, "zinc", washer=False) for c in np.arange(10) * 2 * math.pi / 10])
    # the idler: a dished wheel with a raised middle between the rails
    g = ri - TREAD
    prof = [(0, -.075), (g * .42, -.075), (g * .46, -.045), (g * .80, -.035), (g * .84, -.090), (g, -.090), (g, -.045), (g + .024, -.038), (g + .024, .038), (g, .045), (g, .090), (g * .84, .090), (g * .80, .035), (g * .46, .045), (g * .42, .075), (0, .075)]
    ps.append(X.turned("IDLER", "greypaint", prof if K.close() else [(0, -.07), (g * .8, -.04), (g * .84, -.09), (g, -.09), (g, .09), (g * .84, .09), (g * .8, .04), (0, .07)], n, 30).moved(t=(xi, 0, zi)))
    # rollers below: flanged; one above
    rr = zl - (BAR + PLATE + HIGH + TREAD) + .0
    rr = max(.085 * q, rr)
    zr = BAR + PLATE + HIGH + TREAD + rr
    x0, x1 = xl + .02, xf - .02 * q
    xx = np.linspace(x0, x1 - .16 * q, 6)
    for i, x in enumerate(xx):
        fl = rr + .020
        prof = [(0, -.115), (rr, -.115), (rr, -.050), (fl, -.044), (fl, -.030), (rr * .8, -.022), (rr * .8, .022), (fl, .030), (fl, .044), (rr, .050), (rr, .115), (0, .115)] if K.close() else [(0, -.115), (rr, -.115), (rr, .115), (0, .115)]
        ps.append(X.turned("ROLLER", "greypaint", prof, pick(18, 8, 6), 30).moved(t=(x, 0, zr)))
        ps.append(tube("ROLLER PIN", "castiron", [(x, -.150, zr), (x, .150, zr)], .032, pick(12, 6, 4)))
    ru_ = zu + ru - TREAD
    ps.append(X.turned("ROLLER", "greypaint", [(0, -.10), (.075, -.10), (.075, -.045), (.088, -.040), (.088, .040), (.075, .045), (.075, .10), (0, .10)], pick(28, 12, 6), 30).moved(t=(xu, 0, ru_ - .075)))
    # the box over the rollers: slanted on top, its guards below reach over the rollers' ends, the idler's guide in front, a stand for the upper roller
    zt = zr + rr + .030
    S = lambda x, z: (x * q, z * q)                                   # noqa: E731
    h = min(.200, b - .03)
    ps.append(X.slab("TRACK FRAME", "greypaint", rounded([(-h, zt), (h, zt), (h, zt + .205 * q), (h - .075, zt + .300 * q), (-h + .075, zt + .300 * q), (-h, zt + .205 * q)], [.012, .012, .03, .03, .03, .03], pick(3, 1, 1)), np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]), xs + rs + .075 * q, xi - ri * .62 - .02, pick(.008, 0, 0), seg=1))
    for s in BOTH:
        a, c = sorted((s * .128, s * .152))
        ps.append(X.slab("ROLLER GUARD", "greypaint", rounded([(x0 - .16 * q, zt + .012), (x0 - .13 * q, zr - .015), (x0 + .02, zr - rr * .55), (x1 - .02, zr - rr * .55), (x1 + .10 * q, zr - .015), (x1 + .10 * q, zt + .012)], [.01, .03, .05, .05, .03, .01], pick(4, 1, 1)), SIDE, a, c, pick(.004, 0, 0), seg=1))
        # beside the idler: the plates its axle slides in
        a, c = sorted((s * .100, s * .135))
        ps.append(X.slab("IDLER GUIDE", "greypaint", rounded([(xi - ri * .62 - .10, zt + .015), (xi - .02 * q, zi - .135 * q), (xi + .16 * q, zi - .125 * q), (xi + .165 * q, zi + .10 * q), (xi - .03 * q, zi + .135 * q), (xi - ri * .62 - .10, zt + .270 * q)], [.01, .06, .04, .04, .06, .01], pick(5, 2, 1)), SIDE, a, c, pick(.004, 0, 0), seg=1))
    ps.append(tube("IDLER AXLE", "castiron", [(xi, -.150, zi), (xi, .150, zi)], .045 * q, pick(22, 9, 5)))
    zb = zt + .290 * q
    ps.append(X.slab("ROLLER STAND", "greypaint", rounded([(xu - .10 * q, zb), (xu + .10 * q, zb), (xu + .040 * q, ru_ - .045), (xu - .040 * q, ru_ - .045)], [.01, .01, .03, .03], pick(4, 1, 1)), SIDE, -.150, -.115, pick(.004, 0, 0), seg=1))
    ps.append(tube("ROLLER PIN", "castiron", [(xu, -.150, ru_ - .075), (xu, .110, ru_ - .075)], .030, pick(14, 6, 4)))
    if K.close():
        for x in xx:                                                  # the rollers' screws, the cover over the tensioner, a step
            ps += X.screw((x - .05, .152, zt - .010), (0, 1, 0), .020, "zinc", washer=False)
        xa, xb = xi - ri * .62 - .52 * q, xi - ri * .62 - .16 * q
        ps.append(pressed("TENSIONER COVER", "greypaint", [(xa, zt + .035 * q), (xb, zt + .035 * q), (xb, zt + .165 * q), (xa, zt + .165 * q)], .02, SIDE, h - .004, h + .010, (0, .006), 5, 2))
        for x in (xa + .03, xb - .03):
            for z in (zt + .062 * q, zt + .138 * q):
                ps += X.screw((x, h + .010, z), (0, 1, 0), .018, "zinc", washer=False)
        c = m3.CrossSection
        del c, S
    xm = -.535 * L - .30 * q
    ps.append(X.slab("TRACK STEP", "greypaint", rounded([(xm - .19 * q, zt + .290 * q), (xm + .19 * q, zt + .290 * q), (xm + .19 * q, zt + .325 * q), (xm - .19 * q, zt + .325 * q)], .008, 1), SIDE, h - .085, min(h + .075, b), 0))
    out = [a.moved(np.diag([1.0, s, 1.0]), (0, s * y0, 0)) if s > 0 else a.mirrored().moved(t=(0, -y0, 0)) for s in BOTH for a in ps]
    # the beam across in front that lets the tracks tilt, the pivots behind
    for x, z, hh in ((-.26 * L, zt + .15 * q, .15 * q),):
        for s in BOTH:
            a, c = sorted((s * (y0 - b - .16 * q), s * (y0 - h + .01)))
            out.append(rbox("CROSS BEAM", "chassis", (.22 * q, c - a, hh), (x, (a + c) / 2, z), .010 if K.close() else 0, 1 if K.close() else 0))
    m = Model(X.flat(out))
    m.boxes = [((L + 2 * v.tyre_r, w, 2 * v.tyre_r), (-L / 2, s * y0, v.tyre_r)) for s in BOTH]
    return m


MODULES = (Run("crawler_tracks", "Steel tracks", tracks, weight=1, asks=("wheelbase", "width", "tyre_r", "tyre_w"), tracks=True, steers=("skid",)),)
