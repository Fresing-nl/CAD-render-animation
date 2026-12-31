"""1034a - a soft travel bag of waxed cotton canvas, half packed. Sizes in mm.

Sewn as the real ones: one body panel from zip to zip, two end panels with a piped seam, two bands of the same cloth right round under the
bag that carry the load, each ending in a loop round a steel ring, sewn with a box and a cross; rolled handles from ring to ring; a brass
zip between two folded edges; a shoulder strap on snap hooks. The cloth is laid over what is packed in it by the cloth solver; every strap,
stitch and tooth then follows that cloth. Sources: tasks/1034/a/REF.md.
"""
import math

import kit as K
import cloth as C
import looks as L
import numpy as np

# ------------------------------------------------------------ sizes
LONG = 560.
END = ((0.0, 283.0), (40.0, 279.0), (80.0, 262.0), (111.4, 230.0), (127.9, 184.0), (132.2, 130.0), (127.9, 70.0), (116.6, 24.0), (94.0, 4.0), (52.2, 0.0), (0.0, 0.0))
BAND_X, BAND_W, BAND_T = 108., 38., 2.6          # the two bands: from the middle, width, two layers
BAND_S = 88.                                     # they stop this far from the zip
RING_W, RING_H, RING_D = 40., 17., 3.6           # rectangular ring, wire
HANDLE = 400.                                    # ring to ring along the handle
ROLL = 8.                                        # half its rolled middle
PIPE = 2.6
TOOTH, TOOTH_P = 5.4, 1.35                       # zip: chain width, one tooth to the next (left, right, left)
STRAP_W = 38.
SLACK, SQUEEZE = 0., 16.                       # more cloth than place; the ends lean in
CLOTH, CLOTH_D = (.335, .195, .088), (.225, .122, .05)


class Skin:
    """The settled cloth as a smooth surface: at(s, x, lift) with s round the girth from the zip, x along the bag."""

    def __init__(self, p, girth, long_):
        self.p, self.g, self.l = p, girth, long_             # p[i round, j along]
        self.way = 1.
        if p.shape[1] > 12:                                  # out is away from the bag's middle
            s, x = np.linspace(0, girth, 40), np.zeros(40)
            self.way = 1. if ((self._at(s, x) - self._at(s, x).mean(0)) * self.normal(s, x)).sum() > 0 else -1.

    def _at(self, s, x):
        n, m = self.p.shape[:2]
        u = np.asarray(s, float) / self.g * n
        w = np.clip((np.asarray(x, float) / self.l + .5) * (m - 1), 0, m - 1)
        i, j = np.floor(u).astype(int), np.minimum(np.floor(w).astype(int), m - 2)
        fu, fw = u - i, w - j

        def cub(f):
            return np.stack((-.5 * f + f * f - .5 * f ** 3, 1 - 2.5 * f * f + 1.5 * f ** 3, .5 * f + 2 * f * f - 1.5 * f ** 3, -.5 * f * f + .5 * f ** 3))
        a, b = cub(fu), cub(fw)
        out = 0
        for q in range(4):
            for r in range(4):
                out = out + (a[q] * b[r])[..., None] * self.p[(i + q - 1) % n, np.clip(j + r - 1, 0, m - 1)]
        return out

    def at(self, s, x, lift=0.):
        s, x = np.broadcast_arrays(np.asarray(s, float), np.asarray(x, float))
        p = self._at(s, x)
        return p + self.normal(s, x) * np.asarray(lift, float)[..., None]

    def normal(self, s, x):
        d = 3.
        a = self._at(s + d, x) - self._at(s - d, x)
        b = self._at(s, np.clip(x + d, -self.l / 2, self.l / 2)) - self._at(s, np.clip(x - d, -self.l / 2, self.l / 2))
        n = np.cross(b, a) * self.way
        return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def ribbon(skin, s, x, wide, thick, lift=.2, cols=6):
    """A strip sewn on: centre line (s, x) on the cloth, with rounded edges."""
    s, x = np.asarray(s, float), np.asarray(x, float)
    ds, dx = np.gradient(s), np.gradient(x)
    k = np.hypot(ds, dx)
    ns, nx = -dx / k, ds / k
    e = min(.7, thick * .4)
    h = wide / 2
    u = np.r_[-h, -h, -h + e * .3, np.linspace(-h + e, h - e, K.level(cols, 3, 2)), h - e * .3, h, h]
    z = np.r_[-.6, thick * .55, thick * .9, np.full(K.level(cols, 3, 2), thick), thick * .9, thick * .55, -.6]
    p = skin.at(s[:, None] + ns[:, None] * u, x[:, None] + nx[:, None] * u, lift + np.broadcast_to(z, (len(s), len(z))))
    a, b = p.shape[:2]
    le = K.lengths(np.c_[s, x])
    r = np.stack(np.broadcast_arrays(le[:, None], u, 0.), -1)
    f = [(i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j) for i in range(a - 1) for j in range(b - 1)]
    return K.Geo(p.reshape(-1, 3), f, r.reshape(-1, 3))


def seam(skin, pts, lift, seed=1, pitch=4.):
    """Stitches along a line of (s, x)."""
    q = np.asarray(pts, float)
    q = K.even(q, max(3, int(K.lengths(q)[-1] / 6)))
    if len(q) > 60:                                      # none where the bag lies on it
        q = q[skin.at(q[:, 0], q[:, 1])[:, 2] > 6]
    return K.stitches(skin.at(q[:, 0], q[:, 1], lift), skin.normal(q[:, 0], q[:, 1]), pitch, pitch * .74, .34, .1, seed=seed)


def loft(path, a, b, up, power, rest0=0., n=20, ends=None):
    """A strap that changes its section: half width a, half thickness b, 'power' 2 = round, more = flat with round edges."""
    n = K.level(n, 12, 8)
    t, side, _ = K.frames(path, up=up)
    if ends is not None:                                 # flat ends lie square to what holds them
        s = K.lengths(path)
        for e, q in ((ends[0], s), (ends[1], s[-1] - s)):
            e = e * (1 if e @ side[0 if q[0] == 0 else -1] > 0 else -1)
            w = np.clip(1 - (q - 34) / 40, 0, 1)[:, None]
            side = side * (1 - w) + e * w
            side -= (side * t).sum(1, keepdims=True) * t
            side /= np.linalg.norm(side, axis=1, keepdims=True)
    upv = np.cross(t, side)
    th = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    out, rest = [], []
    s = K.lengths(path)
    for i in range(len(path)):
        c, d = np.cos(th), np.sin(th)
        q = 2 / power[i]
        x = a[i] * np.sign(c) * np.abs(c) ** q
        y = b[i] * np.sign(d) * np.abs(d) ** q
        out.append(path[i] + x[:, None] * side[i] + y[:, None] * upv[i])
        rest.append(np.c_[np.full(n, s[i] + rest0), th / math.pi * 22., np.zeros(n)])
    m = len(path)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    f += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    return K.outward(K.Geo(np.vstack(out), f, np.vstack(rest))), upv


def stiffen(p, xs, girth, long_=26., near=30.):
    """The bands are two more layers of cloth: they take the small creases out of what they are sewn to. p[i round, j along]."""
    n = len(p)
    d = (np.arange(n) + n // 2) % n - n // 2
    g = np.exp(-.5 * (d * girth / n / long_) ** 2)
    g /= g.sum()
    soft = np.real(np.fft.ifft(np.fft.fft(p, axis=0) * np.fft.fft(g)[:, None, None], axis=0))
    s = np.minimum(np.arange(n), n - np.arange(n)) * girth / n
    out = p.copy()
    for bx in (-BAND_X, BAND_X):
        a = np.abs(xs - bx)
        in_ = np.flatnonzero(a <= BAND_W / 2 + 6)
        t = xs[in_] - bx                                 # straight across the band, as a stiff strip is
        mid = soft[:, in_].mean(1)
        slope = (soft[:, in_] * (t - t.mean())[None, :, None]).sum(1) / ((t - t.mean()) ** 2).sum()
        flat = mid[:, None] + slope[:, None] * (xs - bx - t.mean())[None, :, None]
        w = np.clip(1 - (a - BAND_W / 2 - 3) / near, 0, 1)
        w = (w * w * (3 - 2 * w))[None, :] * np.clip((s - BAND_S + 30) / 30, 0, 1)[:, None]
        out += (flat - p) * w[..., None]
    out[..., 2] = np.maximum(out[..., 2], np.minimum(p[..., 2], 1.6))
    return out


def ease(p, turns=60):
    """Heavy waxed duck takes no fold tighter than a finger: what the solver crumpled finer than its own mesh can show is let out again."""
    p = p.copy()
    for _ in range(turns):
        q = p[:, 1:-1]
        l = (np.roll(p, 1, 0)[:, 1:-1] + np.roll(p, -1, 0)[:, 1:-1] + p[:, :-2] + p[:, 2:]) / 4 - q
        w = np.clip((np.linalg.norm(l, axis=2) - .85) / .9, 0, 1)
        w = np.maximum(w, .8 * np.maximum(np.roll(w, 1, 0), np.roll(w, -1, 0)))
        w[:, 1:-1] = np.maximum(w[:, 1:-1], .8 * np.maximum(w[:, :-2], w[:, 2:]))
        p[:, 1:-1] = q + l * w[..., None] * .6
    p[..., 2] = np.maximum(p[..., 2], .8)
    return p


def calm(e):
    """An end panel is one flat piece of cloth: no creases may run together in its middle, where the solver's mesh does. e[i round, j inwards]."""
    n, k = e.shape[:2]
    f = np.fft.fft(e, axis=0)
    h = np.minimum(np.arange(n), n - np.arange(n))[:, None]
    f *= np.exp(-(h / np.maximum(.35, 26 * (1 - np.arange(k) / (k - 1))[None])) ** 2 * (np.arange(k) > 0))[..., None]
    e = np.real(np.fft.ifft(f, axis=0))
    e[:, -1] = e[:, -2].mean(0)
    return e


def settle(seed):
    """The bag's cloth, filled and at rest: (body as a grid, end panels as grids)."""
    half = K.curve(np.array(END), 200)
    whole = np.vstack((half, (half[1:-1] * (-1, 1))[::-1]))
    girth = K.lengths(np.vstack((whole, whole[:1])))[-1]
    n = K.level(128, 84, 48)
    m = int(LONG / (girth / n)) + 1
    ring = K.even(np.vstack((whole, whole[:1])), n, True)
    xs = np.linspace(-LONG / 2, LONG / 2, m)
    body = np.stack((np.broadcast_to(xs, (n, m)), np.repeat(ring[:, :1], m, 1), np.repeat(ring[:, 1:], m, 1)), -1).reshape(-1, 3)
    f = [(i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)]
    pts, base = [body], n * m
    k = 10
    mid = np.array((0., 135.))
    for side in (0, 1):
        x = xs[0] if side == 0 else xs[-1]
        rows = [np.arange(n) * m + (0 if side == 0 else m - 1)]
        for q in range(1, k):
            w = 1 - q / k
            pts.append(np.c_[np.full(n, x), mid + (ring - mid) * w])
            rows.append(np.arange(n) + base)
            base += n
        pts.append(np.array([[x, *mid]]))
        c = base
        base += 1
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                j = (i + 1) % n
                f.append((a[i], a[j], b[j], b[i]) if side == 1 else (a[i], b[i], b[j], a[j]))
        for i in range(n):
            j = (i + 1) % n
            f.append((rows[-1][i], rows[-1][j], c) if side == 1 else (rows[-1][i], c, rows[-1][j]))
    p = np.vstack(pts)
    p[:, 2] += 1.5
    rng = np.random.default_rng(seed)
    # the end seams: piping holds their shape; they lean in as the cloth sinks
    rim = np.zeros(len(p))
    left, right = np.arange(n) * m, np.arange(n) * m + m - 1
    rim[left] = rim[right] = 1
    goal = p.copy()
    for idx, sg, tilt in ((left, 1, .10), (right, -1, .06)):
        z = p[idx, 2]
        top = np.clip((z - 60) / 220, 0, 1)
        goal[idx, 0] += sg * (SQUEEZE * .55 + top * SQUEEZE * (1 + tilt * 4))
        goal[idx, 2] = z * (1 - .07 * top) - 5 * top * np.cos(p[idx, 1] / 60.)
        goal[idx, 1] += 6 * np.sin(z / 70 + sg) * top

    # what is packed: folded clothes, lower in the middle
    lumps = [((-204, 2, 122), (60, 110, 112)), ((-138, 4, 122), (90, 120, 116)), ((-55, -8, 112), (104, 124, 108)), ((60, 8, 115), (100, 124, 110)), ((143, -4, 124), (88, 120, 118)), ((206, 0, 124), (58, 110, 113)), ((2, 3, 106), (90, 124, 102)), ((0, 0, 70), (232, 122, 67))]
    hard = [C.solid(K.outward(K.block(1600, 1200, 20).move(0, 0, -10)), outer=.8, friction=18, name="floor")]
    for i, (c, r) in enumerate(lumps):
        ico = K.lathe([(max(0., math.cos(a)) , math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 18)], 32)
        ico.v = ico.v * np.array(r) + np.array(c)
        ico.v[:, 2] = np.maximum(ico.v[:, 2], 5)
        hard.append(C.solid(K.outward(ico), outer=1.5, friction=3, name="lump"))

    g = C.run(K.Geo(p, f), frames=K.level(64, 50, 36), pins=rim, goal=np.where(rim[:, None] > 0, goal, p), stiff=28, shear=7, bend=4., mass=.8, pressure=((1, .4), (20, .15), (45, .05)), shrink=SLACK, hard=hard, gap=1.5,
              quality=7, air=1.5)
    v = g.v
    v = v.copy()
    v[:n * m] = stiffen(ease(v[:n * m].reshape(n, m, 3)), xs, girth).reshape(-1, 3)
    sk = Skin(v[:n * m].reshape(n, m, 3), girth, LONG)
    ends = []
    o = n * m
    for side in (0, 1):
        rows = [v[left if side == 0 else right]] + [v[o + q * n:o + (q + 1) * n] for q in range(k - 1)] + [np.repeat(v[o + (k - 1) * n:o + (k - 1) * n + 1], n, 0)]
        o += (k - 1) * n + 1
        ends.append(calm(np.stack(rows, 1)))
    flat = ring
    return sk, ends, girth, flat, mid


def d_ring(at, side, up, w=RING_W, h=RING_H, d=RING_D):
    """Welded rectangular ring lying in the plane (side, up)."""
    c = K.rect(w, h, 5.5, 15) + (0, h / 2)
    c = K.even(np.vstack((c, c[:1])), K.level(64, 24, 12), True)
    p = np.asarray(at) + c[:, :1] * side + c[:, 1:] * up
    return K.tube(p, d / 2, K.level(12, 8, 5), closed=True)


def unit(v):
    return v / np.maximum(np.linalg.norm(v), 1e-9)


def build(seed=4, colour=CLOTH, dark=CLOTH_D, strap=True):
    root = K.begin("Travel bag")
    canvas = L.canvas("waxed cotton canvas", colour, dark, pitch=.74, depth=.15, wax=.35, soil=.5, rumple=.5)
    band = L.canvas("canvas, straps", [c * .9 for c in colour], dark, pitch=.74, depth=.15, wax=.45, soil=.6, rumple=.15)
    yarn = L.thread("thread", (.42, .25, .11))
    steel = L.metal("nickel plate", (.60, .575, .53), .16, pits=.15, dust=.2)
    brass = L.metal("brass", (.60, .43, .17), .24, pits=.1, dust=.3, uneven=.6)
    tape = L.canvas("zip tape", (.23, .135, .065), (.15, .08, .04), pitch=.45, depth=.08)
    hide = L.leather("bridle leather", (.36, .145, .052), (.20, .07, .025), grain=.8, depth=.05, rough=.42, soil=.5)
    sk, ends, G, flat, mid = settle(seed)
    # ---- body: finer than the solver's cloth, with the zip's slot let in
    slot = np.array((3.4, 3.9, 4.6, 6., 9., 13.))
    ns = K.level(200, 90, 44)
    ss = np.r_[0, slot, np.linspace(18, G - 18, ns), G - slot[::-1]]
    xs = np.linspace(-LONG / 2, LONG / 2, K.level(128, 60, 28))
    zipped = np.clip((LONG / 2 - 14 - np.abs(xs)) / 6, 0, 1)
    dd = np.minimum(ss, G - ss)
    dip = np.interp(dd, (0, 3.4, 3.9, 4.6, 9., 13., 18.), (-2.2, -2.2, .4, 1.2, 1.2, .5, 0))
    puck = .35 * np.sin(xs * 2 * math.pi / 15 + 1.3 * np.sin(xs / 31))
    lift = dip[:, None] * zipped + np.exp(-((dd[:, None] - 9) / 5) ** 2) * puck * zipped
    a, b = len(ss), len(xs)
    p = sk.at(ss[:, None], xs[None], lift)
    f = [(i * b + j, (i + 1) % a * b + j, (i + 1) % a * b + j + 1, i * b + j + 1) for i in range(a) for j in range(b - 1)]
    rest = np.stack(np.broadcast_arrays(ss[:, None], xs[None], 0.), -1)
    low = np.clip((45 - p[..., 2]) / 45, 0, 1)
    K.add("body", K.Geo(p.reshape(-1, 3), f, rest.reshape(-1, 3)), canvas, smooth=180, touch=low.ravel())
    cloths, sews, pipes = [], [], []
    # ---- end panels and the piped seams
    for side, e in enumerate(ends):
        q = Skin(np.concatenate((e, e[:, -2::-1]), 1), G, 2.)
        w = np.linspace(-1, 0, K.level(26, 12, 7))
        sg = np.linspace(0, G, K.level(170, 80, 40) + 1)[:-1]
        p = q._at(sg[:, None], np.broadcast_to(w[None], (len(sg), len(w))))
        fl = np.stack([np.interp(sg, np.linspace(0, G, len(flat) + 1), np.r_[flat[:, i], flat[0, i]]) for i in (0, 1)], -1)
        rr = mid + (fl - mid)[:, None] * -w[None, :, None]
        n, m = p.shape[:2]
        f = [(i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)]
        if side == 0:
            f = [t[::-1] for t in f]
        low = np.clip((45 - p[..., 2]) / 45, 0, 1)
        K.add("end panel", K.Geo(p.reshape(-1, 3), f, np.concatenate((rr, np.full((n, m, 1), 40. + side * 9)), -1).reshape(-1, 3) + (300 + 500 * side, 0, 0)), canvas, smooth=180, touch=low.ravel())
        # piping
        rim = e[:, 0]
        out = rim - e[:, 1]
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        x_ = np.array((-1. if side == 0 else 1., 0, 0))
        line = rim + out * 1.6 + x_ * 1.2
        line = K.even(np.vstack((line, line[:1])), K.level(300, 120, 48), True)
        pipes.append(K.tube(line, PIPE, K.level(12, 8, 5), closed=True))
        t = np.linspace(0, G, 240)
        sews.append(seam(sk, np.c_[t, np.full(240, (-1 if side == 0 else 1) * (LONG / 2 - 6.5))], .25, seed + side, 3.8))
    K.add("piping", K.join(pipes), band, smooth=180)
    # ---- bands, rings, handles
    rings, handles = [], []
    for j, x in enumerate((-BAND_X, BAND_X)):
        s = np.linspace(BAND_S, G - BAND_S, K.level(150, 70, 30))
        cloths.append(ribbon(sk, s, np.full(len(s), x), BAND_W, BAND_T))
        for o in (-1, 1):
            sews.append(seam(sk, np.c_[np.linspace(BAND_S + 4, G - BAND_S - 4, 90), np.full(90, x + o * (BAND_W / 2 - 3))], .2 + BAND_T, seed + j))
        for o in (0, 1):
            w = lambda t: BAND_S + t if o == 0 else G - BAND_S - t
            h = BAND_W / 2 - 3
            box = np.array(((w(8), x - h), (w(42), x - h), (w(42), x + h), (w(8), x + h), (w(8), x - h)))
            # the end is turned back under itself: a third layer
            t = np.linspace(-1, 46, 14)
            cloths.append(ribbon(sk, np.array([w(q) for q in t]), np.full(14, x), BAND_W - .6, BAND_T + 1.6, .2))
            top = .2 + BAND_T + 1.6
            sews += [seam(sk, box, top, seed), seam(sk, box[[0, 2]], top, seed + 1), seam(sk, box[[1, 3]], top, seed + 2)]
    out = {}
    for o in (0, 1):
        for j, x in enumerate((-BAND_X, BAND_X)):
            s0 = BAND_S if o == 0 else G - BAND_S
            to = -1 if o == 0 else 1                     # towards the zip
            base = sk.at(s0 + to * 3, x, 3.4)
            nrm = sk.normal(np.array(s0), np.array(x))
            along = unit(sk.at(s0 + to * 12, x) - sk.at(s0, x))
            side = unit(sk.at(s0, x + 10) - sk.at(s0, x - 10))
            lean = unit(along * (.80 if o == 0 else .5) + nrm * (.60 if o == 0 else .9))
            side = unit(side - lean * (side @ lean))
            rings.append(d_ring(base, side, lean))
            # the band's loop round the ring's lower bar
            loop = np.array([base + (-along * math.sin(q) * 3.4 + nrm * math.cos(q) * 3.2) for q in np.linspace(0, math.pi, 10)])
            loop = np.vstack((sk.at(s0 - to * 8, x, .2 + BAND_T)[None], loop, sk.at(s0 - to * 8, x, .3)[None]))
            loop = K.curve(loop, 26)
            cloths.append(K.sweep(loop, K.rect(1.5, BAND_W - 5, .6, 45), up=side))
            out[o, j] = (base + lean * RING_H, lean, side, nrm)
    # handles: up from the ring, across, and down; both slump the same way
    for o in (0, 1):
        (p0, l0, s0_, n0), (p1, l1, s1_, n1) = out[o, 0], out[o, 1]
        rng = np.random.default_rng(seed + o)
        up = np.array((0, 0, 1.))
        back = np.array((0, 1., 0)) * (1 if o == 0 else 1)
        hgt = 34 if o == 0 else 52
        far = p1 - p0
        fw = unit(far)
        mid_ = (p0 + p1) / 2 + up * hgt + back * (34 if o == 0 else 22)
        pts = [p0 + l0 * 2.2, p0 + l0 * 16, p0 + l0 * 34 + fw * 2, p0 + l0 * 46 + fw * 20 + up * 4, p0 * .72 + p1 * .28 + up * (hgt * .96) + back * 26 * (1 if o == 0 else .7), mid_,
               p0 * .28 + p1 * .72 + up * (hgt * .9) + back * 27 * (1 if o == 0 else .7), p1 + l1 * 46 - fw * 20 + up * 4, p1 + l1 * 34 - fw * 2, p1 + l1 * 16, p1 + l1 * 2.2]
        path = K.even(K.curve(np.array(pts), 240), K.level(110, 54, 26))
        far_ = np.minimum(K.lengths(path), K.lengths(path)[-1] - K.lengths(path))[1:-1, None]
        loose = np.clip((far_ - 14) / 24, 0, 1)
        for _ in range(int(K.level(110, 54, 26) ** 2 * .012)):     # a padded roll takes no tight bend
            path[1:-1] += (.5 * loose * ((path[:-2] + path[2:]) / 2 - path[1:-1]))
        u = K.lengths(path)
        d = np.minimum(u, u[-1] - u)
        k = np.clip((d - 26) / 44, 0, 1)
        k = k * k * (3 - 2 * k)
        wa = BAND_W / 2 * (1 - k) + ROLL * k - 1.5 * (1 - k)
        wb = 2.1 * (1 - k) + ROLL * .92 * k
        g, upv = loft(path, wa, wb, s0_ * 0 + np.cross(fw, unit(l0 + up)), 2 + 5 * (1 - k), rest0=600 * o, ends=(s0_, s1_))
        handles.append(g)
        # each end is led through its ring, turned back 40 mm under itself and sewn down
        for end in (0, 1):
            i_ = np.flatnonzero((u if end == 0 else u[-1] - u) < 42)
            i_ = i_[(u if end == 0 else u[-1] - u)[i_] > 1.5]
            sd = np.cross(np.gradient(path, axis=0)[i_], upv[i_])
            sd /= np.linalg.norm(sd, axis=1, keepdims=True)
            cloths.append(K.sweep(path[i_] - upv[i_] * (wb[i_] + .7)[:, None], K.rect(BAND_W - 5.5, 1.5, .6, 45), up=upv[i_]))
            dd_ = (u if end == 0 else u[-1] - u)[i_]
            for o_ in (-1, 1):
                sews.append(K.stitches(path[i_] + upv[i_] * wb[i_][:, None] + sd * (o_ * (np.minimum(wa[i_] - 3.2, 14)))[:, None], upv[i_], 3.6, 2.6, .3, .05, seed=seed + o_))
            for at_ in (8., 34.):
                q_ = i_[np.abs(dd_ - at_).argmin()]
                w_ = min(wa[q_] - 3.2, 14)
                s_ = unit(np.cross(path[min(q_ + 1, len(path) - 1)] - path[max(q_ - 1, 0)], upv[q_]))
                sews.append(K.stitches(path[q_] + upv[q_] * wb[q_] + s_ * np.linspace(-w_, w_, 12)[:, None], upv[q_], 3.6, 2.6, .3, .05, seed=seed + 2))
        # the roll's seam underneath and its end tacks
        sew_at = path - upv * (wb + .1)[:, None]
        i = d > 60
        sews.append(K.stitches(sew_at[i], -upv[i], 4.2, 3.1, .36, .1, seed=seed))
        for e, (pp, ll, ss_) in enumerate(((p0, l0, s0_), (p1, l1, s1_))):
            c = [pp + unit(ll * math.sin(q) + np.cross(ss_, ll) * math.cos(q)) * 3.3 for q in np.linspace(-.9 * math.pi, .1 * math.pi, 12)]
            q0 = path[6] if e == 0 else path[-7]
            cloths.append(K.sweep(K.curve(np.vstack((c, )), 18), K.rect(1.6, BAND_W - 4, .6, 45), up=ss_))
    K.add("bands", K.join(cloths), band, smooth=60)
    K.add("handles", K.join(handles), band, smooth=180)
    # ---- the zip
    zl = LONG / 2 - 16
    if K.LEVEL < 2:
        t = np.arange(-zl, zl, TOOTH_P * K.level(1, 4, 4))
        teeth = []
        one = K.rect(TOOTH * .66, TOOTH_P * .84 * K.level(1, 4, 4), .35, 45)
        # the closed chain is one stiff ribbon: its line and its lean change slowly, whatever the cloth beside it does
        xx = np.arange(-zl - 30, zl + 31, 2.)
        cc, nq = sk.at(np.zeros(len(xx)), xx, -.4), sk.normal(np.zeros(len(xx)), xx)
        gk = np.exp(-.5 * (np.arange(-12, 13) * 2. / 7.) ** 2)
        gk /= gk.sum()
        cc, nq = (np.stack([np.convolve(np.pad(a[:, i], 12, mode="reflect", reflect_type="odd"), gk, "valid") for i in range(3)], -1) for a in (cc, nq))
        on = lambda a, q: np.array([np.interp(q, xx, a[:, i]) for i in range(3)])
        for i, x in enumerate(t):
            o = 1 if i % 2 else -1
            m_ = np.eye(4)
            nn = unit(on(nq, x))
            ax = unit(on(cc, x + 2) - on(cc, x - 2))
            si = unit(np.cross(nn, ax))
            nn = np.cross(ax, si)
            c = on(cc, x) + si * o * TOOTH * .15
            q = one[:, :1] * si + one[:, 1:] * ax + c
            top = q + nn * 1.1
            tip = c + (q - c) * .72 + nn * 1.5
            n = len(one)
            fs = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)] + [(n + k, n + (k + 1) % n, 2 * n + (k + 1) % n, 2 * n + k) for k in range(n)] + [tuple(range(2 * n, 3 * n))]
            teeth.append(K.Geo(np.vstack((q, top, tip)), fs, np.vstack((q, top, tip)) * .3 + (0, 0, i)))
        K.add("zip teeth", K.outward(K.join(teeth)), brass, smooth=50)
        x = np.linspace(-zl - 6, zl + 6, 120)
        K.add("zip tape", ribbon(sk, np.zeros(120), x, 9.4, .7, -1.5, 30), tape, smooth=60)
    for o in (-1, 1):
        sews.append(seam(sk, np.c_[np.full(120, o * 7.2), np.linspace(-zl, zl, 120)], 1.35, seed + 5 + o, 3.4))
    metal, bits = [], []
    x0 = -zl + 62
    nn, ax = sk.normal(np.array(0.), np.array(x0)), unit(sk.at(0, x0 + 6) - sk.at(0, x0 - 6))
    si = np.cross(nn, ax)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = ax, si, nn, sk.at(0, x0, 1.2)
    body = K.plate([K.curve(np.array(((-8, -3.2), (0, -5.6), (8, -5.4), (9, 0), (8, 5.4), (0, 5.6), (-8, 3.2), (-9, 0))), 48, True)], 1.6, .5, 3)
    bridge = K.sweep(K.curve(np.array(((-6, 0, .5), (-4, 0, 3.6), (1, 0, 4.4), (5, 0, 3.2), (6.4, 0, .5))), 20), K.rect(1.4, 3.4, .5, 45), up=(0, 1, 0))
    pull = K.tube(K.even(np.array([(9 * math.cos(q) - 9, 4.2 * math.sin(q), 2.6 + .0 * q) for q in np.linspace(0, 2 * math.pi, 41)]), 40, True), .9, 8, closed=True)
    slider = K.join([body, bridge, pull]).at(M)
    K.add("zip slider", slider, brass, smooth=40)
    # leather pull lying over the cloth
    px = np.linspace(x0 - 17, x0 - 60, 16)
    ps = np.linspace(1, 24, 16)
    tab = ribbon(sk, ps, px, 11, 2.2, 1.4, 5)
    bits.append(tab)
    # ---- end tabs, hooks and the shoulder strap
    hooks = []
    tops, downs = {}, {}

    def pane(side, y, z, near=24.):
        """How far out the end panel stands (|x|) round a place."""
        e = ends[side].reshape(-1, 3)
        d = np.hypot(e[:, 1] - y, e[:, 2] - z)
        i = d < max(near, d.min() + 1)
        return np.abs(e[i, 0]).max()
    for side in (0, 1):
        sg = -1 if side == 0 else 1
        e = Skin(np.concatenate((ends[side], ends[side][:, -2::-1]), 1), G, 2.)
        at = lambda w: e._at(np.array(0.), np.array(-w))
        # two layers of leather from under the piping down the end panel, round a ring
        ln = np.array([at(w) for w in np.linspace(.985, .66, 10)])
        ln[:, 0] += sg * 1.6
        n_ = np.array((sg, 0, 0.))
        w_ = np.linspace(15, 9.6, 10)
        g = K.sweep(ln, K.rect(2.3, 2, .3, 45), up=(0, 1, 0), size=np.c_[np.ones(10), w_])
        g.r = g.v[:, [2, 1, 0]] * 1.
        bits.append(g)
        r_at = ln[-1] + n_ * 2.6
        fall = at(.34) - at(.66)                         # the panel's own slope under the tab: ring and hook lie on it
        lean = unit(unit(np.array((fall[0], 0, fall[2]))) + n_ * .22)
        downs[side] = lean
        ring = d_ring(r_at + (0, 0, -1.), np.array((0, 1., 0)), lean, 24, 15, 3.2)
        rings.append(ring)
        metal.append(K.rivet(4.2).at(K.look((sg, 0, .1), ln[5] + n_ * 3.5)))
        tops[side] = r_at + lean * 14
        # its end goes round the ring's bar and comes back over itself, held by the rivet and two short rows
        c_ = r_at + (0, 0, -1.)
        dn_ = unit(ln[-1] - ln[-4])
        turn = [c_ + (dn_ * math.sin(q) - n_ * math.cos(q)) * 2.9 for q in np.linspace(.1, math.pi * .95, 9)]
        over_ = [ln[i] + n_ * 2.5 for i in (8, 7, 6, 5, 4, 3)]
        lp_ = K.curve(np.vstack((ln[-2][None], turn, over_)), 40)
        wl = np.interp(np.linspace(0, 1, 40), (0, .5, 1), (9.4, 9.4, 11.5))
        g = K.sweep(lp_, K.rect(2.1, 2, .3, 45), up=(0, 1, 0), size=np.c_[np.ones(40), wl])
        g.r = g.v[:, [2, 1, 0]] + (0, 60., 0)
        bits.append(g)
        for o_ in (-1, 1):
            row = np.array([ln[i] + n_ * 3.6 + (0, o_ * (np.interp(i, (3, 9), (11.5, 9.4)) - 2.4), 0) for i in (3, 4, 5, 6, 7, 8)])
            sews.append(K.stitches(K.even(K.curve(row, 40), 24), n_, 3.4, 2.5, .33, .05, seed=seed + o_))
    if strap:
        for side in (0, 1):
            sg = -1 if side == 0 else 1
            p = tops[side]
            # snap hook: eye, swivel, gate
            dn = unit(downs[side] + np.array((-sg * .06, 0, 0)))
            p = p + np.array((sg, 0, 0)) * max(0, max(pane(side, p[1], (p + dn * q)[2]) + 6.5 - abs((p + dn * q)[0]) for q in (15, 30, 46)))
            hook = K.curve(np.array([(3.5, 0, -20), (7.5, 0, -13), (7.5, 0, -4), (3, 0, 3.2), (-3, 0, 3.2), (-7.2, 0, -3), (-7.2, 0, -7)]), 40)
            gate = np.array([(-7.0, 0, -8), (-6.2, 0, -14), (-2.5, 0, -20)])
            stem = K.lathe([(0, -32), (4.6, -32), (4.9, -30), (4.9, -27.5), (3.4, -26.5), (3.4, -25), (5.2, -24), (5.4, -20), (4, -18.6), (0, -18.6)], 24)
            eye = K.even(np.vstack((K.rect(STRAP_W + 7, 13, 4.5, 15) + (0, -40), )), 60, True)
            eye = K.tube(np.c_[eye[:, 0], np.zeros(60), eye[:, 1]], 1.9, 10, closed=True)
            g = K.join([K.tube(hook, 2.1, 10), K.tube(K.curve(gate, 12), 1.7, 8), stem, eye])
            m_ = np.eye(4)
            m_[:3, 2] = -dn
            m_[:3, 0] = (0, 1, 0)
            m_[:3, 1] = np.cross(m_[:3, 2], m_[:3, 0])
            m_[:3, 3] = p + dn * 1.5
            hooks.append(g.at(m_))
            tops[side] = p + dn * 45
        a_, b_ = tops[0], tops[1]
        w2 = STRAP_W / 2
        pts = [b_, b_ + (8, 6, -30), b_ + (22, 14, -95), (b_[0] + 58, b_[1] + 40, 22), (b_[0] + 92, 105, 4.6), (b_[0] + 40, 215, 2.6), (120, 262, 2.6), (-60, 236, 2.6), (-230, 250, 2.6),
               (a_[0] - 60, 190, 2.6), (a_[0] - 84, 90, 5.), (a_[0] - 52, 34, 24), a_ + (-20, 12, -92), a_ + (-7, 5, -30), a_]
        path = K.curve(np.array(pts), K.level(260, 110, 48))
        for _ in range(3):                                   # it hangs in front of the end panel, never in it
            push = np.array([max(0., pane(int(q[0] > 0), q[1], q[2]) + 4.5 - abs(q[0])) if q[2] > 12 and abs(q[1]) < 150 and abs(q[0]) > 150 else 0. for q in path])
            path[:, 0] += np.sign(path[:, 0]) * push
            path[1:-1] = path[1:-1] * .4 + (path[:-2] + path[2:]) * .3
        # the strap's flat side: out from the bag where it hangs, up where it lies
        hang = np.clip((path[:, 2] - 4) / 60, 0, 1)
        t = np.gradient(path, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        nr = np.zeros_like(path) + (0, 0, 1.)
        sgx = np.sign(path[:, :1])
        nr = nr * (1 - hang[:, None]) + np.c_[sgx, np.zeros(len(path)), np.zeros(len(path))] * hang[:, None]
        nr -= (nr * t).sum(1, keepdims=True) * t
        nr /= np.linalg.norm(nr, axis=1, keepdims=True)
        si = np.cross(t, nr)
        sec = K.rect(STRAP_W, 2.6, .9, 30)
        n, m = len(path), len(sec)
        v = path[:, None] + sec[None, :, :1] * si[:, None] + sec[None, :, 1:] * nr[:, None]
        u = K.lengths(path)
        r = np.stack(np.broadcast_arrays(u[:, None], sec[None, :, 0], 0.), -1)
        f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)] + [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
        K.add("shoulder strap", K.outward(K.Geo(v.reshape(-1, 3), f, r.reshape(-1, 3) + (0, 1500, 0))), band, smooth=60)
        for o in (-1, 1):
            q = K.level(1, 2, 3)
            sews.append(K.stitches(path[::q] + si[::q] * o * (w2 - 3) + nr[::q] * 1.3, nr[::q], 3.8, 2.8, .34, .1, seed=seed + 8))
        # turned round the hooks' eyes
        for e, i in ((0, 0), (1, -1)):
            c = path[i]
            tt = t[0] if i == 0 else -t[-1]
            lp = np.array([c + tt * -3.4 * math.sin(q) * 1. + nr[i] * 3.4 * math.cos(q) + tt * 0 for q in np.linspace(0, math.pi, 10)])
            lp = np.vstack((path[10 if i == 0 else -11] + nr[i] * 2.6, lp, path[10 if i == 0 else -11] - nr[i] * 2.4))
            K.add("strap loop", K.sweep(K.curve(lp, 24), K.rect(1.6, STRAP_W, .6, 45), up=si[i]), band, smooth=60)
        K.add("snap hooks", K.join(hooks), steel, smooth=45)
    K.add("rings", K.join(rings), steel, smooth=180)
    K.add("rivets", K.join(metal), steel, smooth=45)
    K.add("leather tabs", K.join(bits), hide, smooth=50)
    if K.LEVEL == 0:
        K.add("stitches", K.join(sews), yarn, smooth=180)
    return root
