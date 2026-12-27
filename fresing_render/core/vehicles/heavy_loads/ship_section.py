"""A section of a ship: the shell with its frames, decks and stiffeners open to see at its cut ends; its bottom rises and narrows to the front."""
from ._kit import FRONT, STEEL, Load, Size, math, near, np, rail, rbox, sheet, slab


def tonnes(v):
    return STEEL * .0165 * (v["long"] * (2 * v["wide"] + 2 * v["high"]) * 1.15 + 3 * v["long"] * v["wide"] * .8)


def _curve(v, f, n):
    """The outside of half a frame at ``f`` (0 = the rear cut, 1 = the front one): (y, z) from the keel to the deck."""
    W, H = v["wide"] / 2, v["high"]
    k = max(0.0, f - .12) / .88
    keel = H * .16 * k ** 2.2
    bottom = W * (1 - .62 * k ** 1.7)                                 # half its width where the bilge ends
    deck = W * (1 - .20 * k ** 2.4)
    bilge = keel + H * (.20 + .16 * k)
    q = 2.0 + 2.2 * (1 - k)                                           # square amidships, rounder forward
    m = n * 3 // 5
    t = np.linspace(0, 1, m) ** 1.0
    a = t * math.pi / 2
    y = bottom * np.sin(a) ** (2 / q)
    z = keel + (bilge - keel) * (1 - np.cos(a) ** (2 / q))
    s = np.linspace(0, 1, n - m + 1)[1:]
    return np.stack([np.r_[y, bottom + (deck - bottom) * s ** 1.25], np.r_[z, bilge + (H - bilge) * s]], 1)


def _inside(C, d):
    """The curve ``d`` further in."""
    t = np.gradient(C, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    P = C + d * np.stack([-t[:, 1], t[:, 0]], 1)
    P[:, 0] = np.maximum(P[:, 0], 0)
    return P


def make(v):
    L, W, H = v["long"], v["wide"] / 2, v["high"]
    n, m = (44, 40) if near() else (16, 8)
    fs = np.linspace(0, 1, m)
    out, water = [], H * .52
    C = np.array([_curve(v, f, n) for f in fs])                       # (m, n, 2)
    I = np.array([_inside(c, .035) for c in C])                       # noqa: E741
    x = (fs - .5) * L
    for s in (1, -1):
        G = np.stack([np.repeat(x[:, None], n, 1), s * C[..., 0], C[..., 1]], -1)
        Q = np.stack([np.repeat(x[:, None], n, 1), s * I[..., 0], I[..., 1]], -1)
        cut = int(np.argmin(np.abs(C[0, :, 1] - water)))
        out.append(sheet("HULL BOTTOM", "load_red", G[:, :cut + 1], 40, s < 0))
        out.append(sheet("HULL SIDE", "load_grey", G[:, cut:], 40, s < 0))
        out.append(sheet("HULL INSIDE", "load_inside", Q, 40, s > 0))
        for i, flip in ((0, s < 0), (-1, s > 0)):
            out.append(sheet("HULL EDGE", "load_steel", np.stack([G[i], Q[i]]), 40, flip))
        out.append(sheet("DECK EDGE", "load_steel", np.stack([G[:, -1], Q[:, -1]]), 40, s > 0))
    # frames across: a deep one each 2.5 m, as a ring inside the shell
    frames = np.arange(.12, L - .1, 2.4 if near() else L)
    for at in (*frames, L - .12):
        c = _inside(_curve(v, at / L, n), .035)
        inner = _inside(c, .42)
        ok = inner[:, 1] < H - .1
        half = [*c.tolist(), *inner[ok][::-1].tolist()]
        for s in (1, -1):
            out.append(slab("FRAME", "load_inside", _clean([(s * max(.004, y), z) for y, z in half]), FRONT, at - L / 2 - .008, at - L / 2 + .008))
    floors = [H * .24, H * .62, H - .03]
    for k, z in enumerate(floors):                                    # the inner bottom and the decks
        P = []
        for f in np.linspace(.004, .996, 24 if near() else 6):
            c = _inside(_curve(v, f, n), .04)
            P.append(((f - .5) * L, float(np.interp(z, c[:, 1], c[:, 0]))))
        o = [*P, *((a, -b) for a, b in reversed(P))]
        out.append(slab("DECK", "load_red" if k == 2 else "load_inside", o, np.array([[1., 0, 0], [0, 1, 0], [0, 0, 1]]), z - .02, z))
        if near():
            for y in np.arange(-W + .7, W - .6, .7):                  # stiffeners under it, as far as it is wide
                reach = [a for a, b in P if b > abs(y) + .05]
                if len(reach) > 1:
                    out.append(rbox("STIFFENER", "load_inside", (reach[-1] - reach[0], .012, .16), ((reach[0] + reach[-1]) / 2, y, z - .10), 0, 0))
    for y in ([0, W * .5, -W * .5] if near() else [0]):               # plates lengthways between the bottom and the first deck, walls above
        z0 = max(float(np.interp(abs(y), _curve(v, f, n)[:n * 3 // 5, 0], _curve(v, f, n)[:n * 3 // 5, 1])) for f in (0, .5, .62))
        out.append(rbox("GIRDER", "load_inside", (L * .62, .016, floors[0] - z0 - .05), (-L * .19 + .05, y, (floors[0] + z0) / 2), 0, 0))
    for f in (.33, .72):
        c = _inside(_curve(v, f, n), .05)
        out.append(slab("BULKHEAD", "load_inside", _clean([*((max(0, y), z) for y, z in c.tolist()), *((-max(0, y), z) for y, z in c[::-1].tolist())]), FRONT, (f - .5) * L - .008, (f - .5) * L + .008))
    if near():
        P = [((f - .5) * L, s * (float(_curve(v, f, n)[-1, 0]) - .12), H) for s in (1, -1) for f in np.linspace(.01, .99, max(5, round(L / 1.6)))]
        out += [*rail(P[:len(P) // 2]), *rail(P[len(P) // 2:])]
        for sx in (-.36, .30):                                        # lugs a crane takes it by
            for y in (-W * .45, W * .45):
                out.append(slab("LIFTING LUG", "load_yellow", [(sx * L - .3, H), (sx * L + .3, H), (sx * L + .14, H + .5), (sx * L - .14, H + .5)], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), y - .02, y + .02))
    return out


def _clean(P):
    out = [P[0]]
    for q in P[1:]:
        if math.dist(q, out[-1]) > .004:
            out.append(q)
    return out[:-1] if math.dist(out[0], out[-1]) < .004 else out


LOAD = Load("ship_section", "Ship section", (Size("long", "Length", 6, 30, 16, .5), Size("wide", "Width", 5, 26, 13, .5), Size("high", "Height", 3, 14, 8.0)), tonnes, make, 10)
