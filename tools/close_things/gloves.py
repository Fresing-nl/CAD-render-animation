"""1034a - a pair of leather work gloves (driver's pattern, size 10), as they lie when put down. Sizes in mm.

Cut and sewn as the real ones: a back and a palm of 1.1 mm cowhide joined along the outline with the seam turned in, a thumb of its own set
on the palm with two rows of stitches, elastic sewn across the back of the wrist, the hem bound with a rolled strip. The flat pieces are laid
together, filled with a little air, gathered by the elastic and let fall on a table by the cloth solver. Sources: tasks/1034/a/REF.md.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import kit as K
import cloth as C
import bmesh
import looks as L

# ------------------------------------------------------------ sizes (the flat pieces; index finger at -x, hem at y = 0)
THICK = 1.15
TIP = ((-51.5, 235.), (-19.5, 251.), (19., 245.), (51., 222.))         # finger tips
FOOT = ((-48., 141.), (-16.5, 146.), (17., 143.), (46., 129.))   # their middles at the root
WIDE = ((29., 29.5), (31., 31.5), (31., 31.), (26., 23.))         # their widths: root, near the tip
CROTCH = ((-34.5, 160.), (-.5, 164.), (33.5, 156.))
SIDE_L = ((-66., 0.), (-60., 24.), (-56., 50.), (-56.5, 80.), (-60., 118.))    # hem, wrist, side of the hand
SIDE_R = ((58.5, 112.), (56., 76.), (55., 48.), (60., 23.), (66., 0.))
THUMB = ((-58.5, 124.), (-55., 92.), (-24., 52.), (-6., 82.), (13., 138.), (17., 160.), (11., 174.), (-3., 176.), (-13., 167.), (-34., 148.))
ELASTIC_Y, ELASTIC_W, ELASTIC_PULL = 52., 15., .27
CUFF = 13.                                                          # how far the cuff stands open
SETTLE = (2, .4, 1.)                                                # hide is stiff: it eases and creases, it does not fall flat (steps, air, weight)
STEP = 4.2                                                          # the solver's mesh
WHEAT, WHEAT_D = (.43, .275, .088), (.27, .160, .046)


def outline():
    """The hand's outline and which part of it is the open hem."""
    p = [np.array(q) for q in SIDE_L]
    for i in range(4):
        f, t = np.array(FOOT[i]), np.array(TIP[i])
        d = (t - f) / np.linalg.norm(t - f)
        n = np.array((-d[1], d[0]))
        w0, w1 = WIDE[i]
        r = w1 / 2
        c = t - d * r
        if i:
            p.append(np.array(CROTCH[i - 1]))
        a = f + n * w0 / 2
        if i:
            p.append(CROTCH[i - 1] + (c + n * r - CROTCH[i - 1]) * .22 + n * 1.2)
        p += [c + n * r]
        for k in np.radians((60, 25, -10 + 10, -25, -60)):
            p.append(c + d * r * math.cos(k) * 1.04 + n * r * math.sin(k))
        p.append(c - n * r)
        if i < 3:
            p.append(CROTCH[i] + (c - n * r - CROTCH[i]) * .22 - n * 1.2)
    p += [np.array(q) for q in SIDE_R]
    q = K.curve(np.array(p), 900)
    return q


def pieces(line, step, closed=True):
    """A piece of hide as a mesh: points along its edge and an even net inside."""
    n = int(K.lengths(np.vstack((line, line[:1])))[-1] / step)
    edge = K.even(np.vstack((line, line[:1])), n, True)
    lo, hi = edge.min(0), edge.max(0)
    xs = np.arange(lo[0], hi[0], step)
    ys = np.arange(lo[1], hi[1], step * .866)
    g = np.array([(x + (j % 2) * step / 2, y) for j, y in enumerate(ys) for x in xs])
    rng = np.random.default_rng(1)
    g += rng.normal(0, step * .06, g.shape)
    # inside, and not too near the edge
    a, b = edge, np.roll(edge, -1, 0)
    cross = ((a[:, 1] > g[:, None, 1]) != (b[:, 1] > g[:, None, 1])) & (g[:, None, 0] < (b[:, 0] - a[:, 0]) * (g[:, None, 1] - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-12) + a[:, 0])
    inside = cross.sum(1) % 2 == 1
    near = np.sqrt(((g[:, None] - edge[None]) ** 2).sum(2)).min(1)
    g = g[inside & (near > step * .62)]
    pts = np.vstack((edge, g))
    e = [(i, (i + 1) % n) for i in range(n)]
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], e, [list(range(n))], 1, 1e-6)
    v = np.array([p[:] for p in v])
    return v, [tuple(q) for q in f], n


def smooth_noise(p, size, seed):
    rng = np.random.default_rng(seed)
    out = np.zeros(len(p))
    for _ in range(5):
        k = rng.normal(0, 1 / size, 2)
        out += np.sin(p @ k * 2 * math.pi + rng.uniform(0, 6.28))
    return out / 5


def creases(p, seed):
    """Where a hand has bent the hide: across the fingers' joints, the fist line, the wrist."""
    y = p[:, 1]
    at = lambda c, w: np.exp(-((y - c) / w) ** 2)
    f = .75 * at(52, 20) + .6 * at(105, 26) + .7 * at(166, 9) + .55 * at(198, 8)
    return np.clip(f * (.8 + .5 * smooth_noise(p[:, :2], 50, seed)) + .08, 0, 1)


def sew(face, seed, table):
    """One hand, index at -x: the filled and settled hide as (geo, panel mask, edge indices). ``face``: which side lies up."""
    line = outline()
    step = STEP * K.level(1, 1.9, 3.4)
    v, f, n = pieces(line, step)
    m = len(v)
    hem = (np.arange(m) < n) & (v[:, 1] < .5)
    # the second panel shares the seam's points, the hem's stay its own
    own = np.ones(m, bool)
    own[:n] = hem[:n]
    second = np.full(m, -1)
    second[own] = m + np.arange(own.sum())
    second[~own] = np.flatnonzero(~own)
    d = np.sqrt(((v[:, None] - v[None, :n][:, :, :]) ** 2).sum(2)).min(1) if m < 9000 else np.zeros(m)
    puff = 6.5 * np.sqrt(np.clip(d / 17, 0, 1)) + .5
    top = np.c_[v, 9 + puff]
    low = np.c_[v[own], 9 - puff[own]]
    pts = np.vstack((top, low))
    rest = np.vstack((np.c_[v, np.zeros(m)], np.c_[v[own] + (400, 90), np.zeros(own.sum())]))
    # the cuff stands open round what the hand leaves behind
    k = np.clip(1 - np.maximum(pts[:, 1], 0) / 48, 0, 1)
    k = k * k * (3 - 2 * k) * np.sqrt(np.clip(1 - (pts[:, 0] / 66) ** 2, 0, 1))
    pts[:, 2] += np.where(np.arange(len(pts)) < m, 1, 0) * k * CUFF - np.where(np.arange(len(pts)) >= m, 1, 0) * k * 5
    pts[:, 2] += smooth_noise(pts[:, :2], 45, seed) * .5
    faces = list(f) + [tuple(second[i] for i in q[::-1]) for q in f]
    panel = np.r_[np.zeros(m), np.ones(own.sum())]
    g = K.Geo(pts, faces, rest)
    # elastic: on the back's wrist
    back = 0 if face == "back" else 1
    band = np.clip(1 - np.abs(pts[:, 1] - ELASTIC_Y) / ELASTIC_W, 0, 1) ** .5 * (panel == back)
    pull = np.clip(band + .0, 0, 1)
    rng = np.random.default_rng(seed)
    curl = rng.uniform(.6, 1.2, 4)

    def form(u, t):
        y = -14 + 50 * t
        q = np.sqrt(np.maximum(1 - (np.maximum(y, 0) / 37) ** 2, 0.))
        a = u * 2 * math.pi
        return np.stack((54 * q * np.cos(a), y, 2.6 + (CUFF / 2 - 1) * q * (1 + np.sin(a)) + 0 * a), -1)

    r = C.run(g, frames=SETTLE[0], stiff=22, shear=12, bend=5.5, mass=.55, pressure=SETTLE[1], gravity=SETTLE[2], shrink=(0., ELASTIC_PULL), shrink_group=pull, hard=[table(), C.solid(K.outward(K.grid(form, 20, 24, closed_u=False)), outer=.6, friction=2, name="form")], gap=1.2, quality=9, air=2.)
    crot = np.zeros(n)
    for c in CROTCH:
        crot = np.maximum(crot, np.exp(-((v[:n] - c) ** 2).sum(1) / 40))
    crot[hem[:n]] = 1
    r = true(calm(r, n), n, but=crot)
    # hem loop: the two panels' edges, end to end
    h = np.flatnonzero(hem)
    h = h[np.argsort(v[h, 0])]
    ends = [h[0], h[-1]]
    lp = list(h) + [int(second[i]) for i in h[::-1]]
    return r, panel, lp, n, second


def thumb(on, face, seed):
    """The thumb: a sack of its own, its foot sewn on the palm, lying where it fell."""
    line = K.curve(np.array(THUMB), 260, closed=True)
    if face == "back":           # palm down: it lies out to the side, half under the hand
        a = math.radians(38)
        c = np.array((-42., 74.))
        line = (line - c) @ np.array(((math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)))) + c + (3, 0)
    step = STEP * K.level(.92, 1.8, 3.2)
    v, f, n = pieces(line, step)
    m = len(v)
    own = np.arange(m) >= n
    second = np.where(own, m + np.arange(m) - n, np.arange(m))
    d = np.sqrt(((v[:, None] - v[None, :n]) ** 2).sum(2)).min(1)
    puff = 6.5 * np.sqrt(np.clip(d / 14, 0, 1)) + .3
    return v, f, n, m, own, second, puff


def height(g, faces_up):
    """The top surface's height above any place, from the settled points."""
    p = g.v

    def z(q):
        out = np.empty(len(q))
        for i in range(0, len(q), 400):
            d = ((q[i:i + 400, None, :2] - p[None, faces_up, :2]) ** 2).sum(2)
            k = np.argsort(d, 1)[:, :4]
            w = 1 / (np.take_along_axis(d, k, 1) + .5)
            out[i:i + 400] = (p[faces_up][k, 2] * w).sum(1) / w.sum(1)
        return out
    return z


def one(name, face, seed, mats, parent):
    hide, flesh, yarn, bind = mats
    size = 420.
    table = lambda: C.solid(K.outward(K.block(size, size, 10).move(0, 120, -5.0)), outer=.6, friction=14, name="table")
    g, panel, hem, n, second = sew(face, seed, table)
    top = np.flatnonzero(panel == 0)
    v, f, tn, m, own, tsec, puff = thumb(None, face, seed)
    if face == "palm":
        z = height(g, top)(v)
        base = z + 2.2
    else:
        base = np.full(m, 2.)
    up_ = np.c_[v, base + puff * 1.3]
    dn_ = np.c_[v[own], base[own] + .2]
    pts = np.vstack((up_, dn_))
    faces = list(f) + [tuple(tsec[i] for i in q[::-1]) for q in f]
    rest = np.vstack((np.c_[v @ np.array(((.6, .8), (-.8, .6))) + (900, 300), np.zeros(m)], np.c_[v[own] + (1300, 0), np.zeros(own.sum())]))
    t = K.Geo(pts, faces, rest)
    foot = np.zeros(len(pts))
    A, B, D = (np.array(THUMB[i]) for i in (0, 1, 2))
    if face == "back":
        a = math.radians(38)
        c = np.array((-42., 74.))
        rr = lambda q: (q - c) @ np.array(((math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)))) + c + (3, 0)
        A, B, D = rr(A), rr(B), rr(D)

    def seg(p, a, b):
        ab = b - a
        k = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
        return np.linalg.norm(p - a - k[:, None] * ab, axis=1)
    near = np.minimum(seg(v[:tn], A, B), seg(v[:tn], B, D))
    foot[:tn] = near < 9
    if face == "palm":
        # the hand itself is what the thumb rests on
        body = C.solid(g, outer=1.1, friction=20, name="hand")
        hard = [body, table()]
        q = np.flatnonzero(foot[:tn])
        t.v[q, 2] = base[q] - 1.4
    else:
        hard = [table()]
        t.v[:, 2] += 1.5

    t = C.run(t, frames=SETTLE[0], pins=foot, stiff=22, shear=12, bend=5., mass=.55, pressure=SETTLE[1], gravity=SETTLE[2], shrink=-.012, hard=hard, gap=1.1, quality=8, air=2.)
    true(calm(t, tn), tn)
    if face == "back":           # the hand lies over the thumb's root
        k = height(t, np.flatnonzero(np.r_[np.zeros(m), np.ones(len(t.v) - m)] == 0))
        inside = np.sqrt(((g.v[:, None, :2] - t.v[None, :m, :2]) ** 2).sum(2)).min(1) if len(g.v) * m < 4e7 else np.full(len(g.v), 99.)
        lift = np.where(inside < 4, k(g.v) * .8, 0) * np.clip(1 - inside / 26, 0, 1)
        w = np.clip(1 - inside / 26, 0, 1)
        w = w * w * (3 - 2 * w)
        near_ = k(g.v) * .85
        g.v[:, 2] += w * near_
    hands = lambda p: np.clip(np.interp(p[:, 1], (60, 150, 215, 245), (.12, .5, .85, 1.)) * (.75 + .25 * smooth_noise(p[:, :2], 60, seed + 5)), 0, 1)
    gg = g
    # no two gloves of a pair settle alike: fingers lie a little apart, one hide stretched more than the other
    for q in (g, t):
        w = np.clip((q.v[:, 1] - 70) / 120, 0, 1)
        for k_ in (0, 1):
            q.v[:, k_] += smooth_noise(q.v[:, :2] * (1, .35), 34, seed + 71 + k_) * (1.5, 1.0)[k_] * w
    # empty fingers lie nearly flat, one more than the other
    for q in (g, t):
        x, y = q.v[:, 0], q.v[:, 1]
        lie = np.interp(y, (0, 45, 110, 165, 250), (.95, .8, .74, .60, .56)) + .10 * np.sin(x / 11. + seed) * np.clip((y - 120) / 40, 0, 1) + .05 * smooth_noise(q.v[:, :2], 60, seed + 90)
        q.v[:, 2] = 1. + (q.v[:, 2] - 1.) * lie
    # which way out: the top panel looks up
    flat3 = gg.r - (400, 90, 0) * (panel == 1)[:, None]
    a_ = K.add(name + " hand", gg, hide, smooth=180, sub=0, solid=(THICK, -1, "plain"), touch=hands(flat3), fold=creases(flat3, seed), parent=parent)
    dress(a_, flesh, np.tile(flat3[:, 1], 2))
    b_ = K.add(name + " thumb", t, hide, smooth=180, touch=np.clip((t.v[:, 1] - 70) / 90, 0, 1), fold=np.full(len(t.v), .55) + smooth_noise(t.r[:, :2], 40, seed) * .4, parent=parent)
    round_(b_)
    # hem binding: a strip rolled round the edge, a row of stitches above it
    h = np.array(hem)
    lp = g.v[h]
    lp = np.vstack((lp, lp[:1]))
    keep = np.r_[True, np.linalg.norm(np.diff(lp, axis=0), axis=1) > .4]
    lp = lp[keep]
    for _ in range(1):
        lp[1:-1] = lp[1:-1] * .5 + (lp[:-2] + lp[2:]) * .25
    e = K.even(lp, K.level(230, 90, 30), True)
    bound = K.level(1, 0, 0)
    if not bound:
        K.add(name + " binding", K.tube(e, 2.2, 8, closed=True), bind, smooth=180, parent=parent)
    else:
        K.add(name + " binding", binding(g, panel, seed), bind, smooth=70, parent=parent)
    if K.LEVEL == 0:
        rows = []
        # the row runs 6 mm above the hem, on both panels
        for pan in (0, 1):
            idx = np.flatnonzero(panel == pan)
            r2 = g.r[idx] - ((400, 90, 0) if pan else (0, 0, 0))
            xs = np.linspace(-55.5, 55.5, 60)
            line, nrm = on(g, idx, r2[:, :2], np.c_[xs, np.full(60, 5.6)], pan)
            rows.append(K.stitches(line, nrm, 3.6, 2.6, .2, .86, seed=seed, sag=.6))
        # the thumb's foot: two rows
        r2 = t.r[:m]
        idx = np.arange(m)
        flat = v
        for off in (3.0, 6.4):
            c = np.mean(v, 0)
            pth = np.array((A, B, D))
            u = [(pth[i + 1] - pth[i]) / np.linalg.norm(pth[i + 1] - pth[i]) for i in (0, 1)]
            w = [np.array((-d[1], d[0])) * (1 if np.dot((-d[1], d[0]), c - pth[1]) > 0 else -1) for d in u]
            mid = (w[0] + w[1]) / (1 + w[0] @ w[1])
            q = np.array((pth[0] + w[0] * off + u[0] * 2, pth[1] + mid * off, pth[2] + w[1] * off - u[1] * 9))
            q = K.even(K.fillet(q, 9, 8), 60)
            line, nrm = on(t, idx, flat, q, 0)
            rows.append(K.stitches(line, nrm, 3.2, 2.3, .23, .04, seed=seed + 3))
        # the elastic's zigzag shows as a row across the back
        pan = 0 if face == "back" else 1
        idx = np.flatnonzero(panel == pan)
        r2 = g.r[idx] - ((400, 90, 0) if pan else (0, 0, 0))
        xs = np.linspace(-50, 50, 90)
        for yy in (ELASTIC_Y - 3.5, ELASTIC_Y + 3.5):
            line, nrm = on(g, idx, r2[:, :2], np.c_[xs, np.full(90, yy)], pan)
            rows.append(K.stitches(line, nrm, 2.9, 2.1, .23, -.03, seed=seed + 9))
        K.add(name + " stitches", K.join(rows), yarn, smooth=180, parent=parent)


def binding(g, panel, seed):
    """The hem's binding: a strip of thin hide folded flat over the raw edge, its end lapped over its beginning."""
    rng = np.random.default_rng(seed)
    a, b, n = [], [], []
    for pan in (0, 1):
        idx = np.flatnonzero(panel == pan)
        flat = (g.r[idx] - ((400, 90, 0) if pan else (0, 0, 0)))[:, :2]
        xs = np.linspace(-64.5, 64.5, 110)
        lo, nl = on(g, idx, flat, np.c_[xs, np.full(110, .4)], pan)
        hi, nh = on(g, idx, flat, np.c_[xs * .985, 7.4 + .35 * np.sin(xs / 9. + pan) + .2 * rng.normal(0, 1, 110).cumsum() / 6], pan)
        k = slice(None) if pan == 0 else slice(None, None, -1)
        a.append(lo[k]), b.append(hi[k]), n.append(unit(nl + nh)[k])
    a, b, n = np.vstack(a), np.vstack(b), np.vstack(n)
    for _ in range(5):                           # round the two sides the strip turns over without a corner
        a, b, n = (q * .5 + (np.roll(q, 1, 0) + np.roll(q, -1, 0)) * .25 for q in (a, b, n))
    n = unit(n)
    n = unit(n - unit(b - a) * (n * unit(b - a)).sum(1)[:, None])
    m = len(a)
    t, lap = .8, np.clip(1 - np.abs(np.arange(m) - 32) / 5., 0, 1)[:, None] ** .3 * .75
    in_ = unit(b - a)
    row = [b + n * .1, b + n * (t * .8 + lap), b - in_ * .7 + n * (t + lap), a * .5 + b * .5 + n * (t + .05 + lap), a + n * (t + .1 + lap)]
    mid = a - n * THICK / 2
    row += [mid + (n * math.cos(q) - in_ * math.sin(q)) * (THICK / 2 + t + lap) for q in np.linspace(.45, math.pi - .45, 5)]
    row += [a - n * (THICK + t), b - in_ * .7 - n * (THICK + t), b - n * (THICK + t * .8), b - n * (THICK + .1)]
    v = np.stack(row, 1)
    k = v.shape[1]
    run, across = K.lengths(a), np.cumsum(np.r_[0, np.linalg.norm(np.diff(v[0], axis=0), axis=1)])
    r = np.zeros_like(v)
    r[..., 0], r[..., 1] = run[:, None], across[None]
    f = [(i * k + j, (i + 1) % m * k + j, (i + 1) % m * k + j + 1, i * k + j + 1) for i in range(m) for j in range(k - 1)]
    return K.outward(K.Geo(v.reshape(-1, 3), f, r.reshape(-1, 3)))


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def on(g, idx, flat, q, low):
    """Where places of the flat piece have come to lie: points and normals."""
    p = g.v[idx]
    d = ((q[:, None] - flat[None]) ** 2).sum(2)
    k = np.argsort(d, 1)[:, :6]
    w = 1 / (np.take_along_axis(d, k, 1) + .6)
    w /= w.sum(1, keepdims=True)
    line = (p[k] * w[..., None]).sum(1)
    nr = normals(g)[idx]
    nrm = (nr[k] * w[..., None]).sum(1)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    for _ in range(6):
        line[1:-1] = line[1:-1] * .5 + (line[:-2] + line[2:]) * .25
    return line, nrm


def normals(g):
    n = np.zeros_like(g.v)
    f = np.array([q[:3] for q in g.f])
    c = np.cross(g.v[f[:, 1]] - g.v[f[:, 0]], g.v[f[:, 2]] - g.v[f[:, 0]])
    for j in range(3):
        np.add.at(n, f[:, j], c)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def calm(g, n0, turns=14):
    """Pinched places of the settled hide (neighbour faces bent back on themselves) are eased out; the rest keeps its folds."""
    f = np.array(g.f)
    e = np.vstack((f[:, :2], f[:, 1:], f[:, [2, 0]]))
    e = np.vstack((e, e[:, ::-1]))
    n = np.bincount(e[:, 0], minlength=len(g.v)).astype(float)
    for _ in range(turns):
        fn = np.cross(g.v[f[:, 1]] - g.v[f[:, 0]], g.v[f[:, 2]] - g.v[f[:, 0]])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)
        s = np.zeros_like(g.v)
        for j in range(3):
            np.add.at(s, f[:, j], fn)
        flat = np.linalg.norm(s, axis=1) / np.maximum(np.bincount(f.ravel(), minlength=len(g.v)), 1)
        bad = np.clip((.86 - flat) / .3, 0, 1)
        bad[:n0] = 0
        m = np.zeros_like(g.v)
        np.add.at(m, e[:, 0], g.v[e[:, 1]])
        g.v = g.v + (m / n[:, None] - g.v) * (.10 + .6 * bad)[:, None] * np.where(bad > 0, 1, .25)[:, None] * (np.arange(len(g.v)) >= n0)[:, None]
    return g


def true(g, n, times=40, but=None):
    """The turned seam is four layers thick and keeps a flowing line: the first ``n`` points (the edge, in order) are eased along it."""
    e = g.v[:n].copy()
    keep = np.zeros(n) if but is None else but
    for _ in range(times):
        for k in (.6, -.625):
            q = (np.roll(e, 1, 0) + np.roll(e, -1, 0)) / 2
            e = e + (q - e) * k * (1 - keep)[:, None]
    move = e - g.v[:n]
    out = g.v.copy()
    d = ((g.v[:, None, :2] - g.v[None, :n:2, :2]) ** 2).sum(2)
    k = d.argmin(1)
    w = np.exp(-d[np.arange(len(k)), k] / 30.)
    out += move[::2][k] * w[:, None]
    out[:n] = e
    g.v = out
    return g


def round_(ob):
    if K.LEVEL == 0:
        m = ob.modifiers.new("u", "SUBSURF")
        m.levels = m.render_levels = 1
        K.bake(ob)
        ob.data.shade_smooth()


def dress(ob, flesh, y):
    """The grain outside, the flesh side inside: solidify's inner shell gets the suede; then one smooth subdivision."""
    me = ob.data
    ob.data.materials.append(flesh)
    n = len(me.polygons)
    nv = len(me.vertices)
    # solidify writes the outer faces first, then the inner
    mi = np.zeros(n, np.int32)
    k = n // 2
    a = np.empty(n, np.int32)
    me.polygons.foreach_get("loop_start", a)
    first = np.array([me.polygons[i].vertices[0] for i in range(n)])
    mi[first >= nv // 2] = 1
    me.polygons.foreach_set("material_index", mi)
    # nobody sees the inside beyond the wrist
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[q for q in bm.verts[nv // 2:] if y[q.index] > 74], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    round_(ob)


def build(faces=("palm", "back"), wear=.5, seed=5, colour=WHEAT, dark=WHEAT_D, lay=None):
    root = K.begin("Leather work gloves")
    hide = L.leather("cowhide, grain side", colour, dark, grain=.46, depth=.038, rough=.58, soil=min(1, wear * 1.7), crease=.7, rumple=.5, soil_colour=(.150, .098, .040))
    palm = L.leather("cowhide, palm with its seam", colour, dark, grain=.46, depth=.038, rough=.58, soil=min(1, wear * 1.7), crease=.7, rumple=.5, soil_colour=(.150, .098, .040), gunn=(34., 149., 9.))
    flesh = L.suede("cowhide, flesh side", (.40, .285, .145), depth=.2)
    yarn = L.thread("waxed thread", (.60, .47, .27))
    bind = L.leather("binding", (.36, .245, .095), (.24, .155, .055), grain=.7, depth=.08, rough=.64, soil=min(1, wear * 1.5), crease=.5, rumple=.12, soil_colour=(.150, .098, .040))
    # left hand and right hand: the second is cut mirrored
    lay = lay or (((-78, 0, 0), 7, 1), ((80, -6, 0), -9, -1))
    for i, (face, (at, turn, hand)) in enumerate(zip(faces, lay)):
        e = K.pivot("glove " + "LR"[i], at)
        mir = hand if face == "palm" else -hand
        e.rotation_euler[2] = math.radians(turn)
        one("glove " + "LR"[i], face, seed + i * 11, (palm if face == "palm" else hide, flesh, yarn, bind), e)
        if mir < 0:
            for ob in e.children:
                me = ob.data
                co = np.empty(len(me.vertices) * 3)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3) * (-1, 1, 1)
                me.vertices.foreach_set("co", co.ravel())
                me.flip_normals()
        e.location.y -= .120
        e.location.z += .0021                       # the hide's own thickness: it lies on the table, not in it
    return root
