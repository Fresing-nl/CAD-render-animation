"""People in a metro or a tram at the level "Full" (task 0905h): they sit, stand and hold on, in city clothes, with a phone, a book or a bag. The skeleton is the app's own
(``core/props_detail``) and the clothes are drawn as on board a ship (``core/boats/boat_crew``: a distance field round the bones, one skin with its folds); head, hair and hands are
fields too, so nothing is stacked on anything. A made-up face, nobody's likeness.

``sitting(k, hold)``: the seat's foot at x = 0, its top at z = .455 · ``standing(k, hold)``: the feet round x = 0. Both look to +x with the soles on z = 0; ``k`` chooses the person
(twelve of them) and what the hands do; ``hold`` = (x, y, z) where one hand holds a post (upright) or, above 1.75, a bar or strap (across)."""
from __future__ import annotations

import functools
import math

import numpy as np

from ....boats import boat_crew as C
from .... import props_detail as D
from ... import kit
from ...kit import Part, join, part, rbox, tube

# skin, hair (how, look), top (cut, look, what is under it), legs (cut, look), shoes, size, breadth, glasses
WHO = (
    ("a", ("short", "brown"), ("coat", "wool_navy", "knit_cream"), ("trousers", "twill"), "leather", 1.00, 1.00, 0),
    ("a", ("long", "fair"), ("jacket", "shell_teal", "wool_grey"), ("jeans", "denim"), "sole", .945, .90, 0),
    ("c", ("short", "dark"), ("jumper", "knit_red", "knit_cream"), ("jeans", "denim_dark"), "sole", 1.02, 1.03, 0),
    ("b", ("bun", "dark"), ("coat", "wool_camel", "black"), ("trousers", "black"), "leather", .95, .91, 1),
    ("a", ("crop", "grey"), ("jacket", "wool_green", "knit_cream"), ("trousers", "wool_grey"), "leather", .99, 1.05, 1),
    ("b", ("short", "dark"), ("jacket", "shell_rust", "black"), ("jeans", "denim"), "sole", 1.01, .98, 0),
    ("a", ("beanie", "brown"), ("coat", "wool_grey", "black"), ("jeans", "denim_dark"), "leather", .96, .92, 0),
    ("c", ("bun", "dark"), ("jumper", "knit_cream", "black"), ("jeans", "denim"), "sole", .94, .91, 0),
    ("b", ("long", "brown"), ("jacket", "black", "knit_red"), ("trousers", "wool_grey"), "leather", .955, .91, 0),
    ("a", ("short", "fair"), ("jumper", "wool_navy", "knit_cream"), ("trousers", "twill"), "sole", 1.03, 1.0, 1),
    ("c", ("crop", "dark"), ("coat", "black", "wool_grey"), ("trousers", "wool_navy"), "leather", 1.00, 1.02, 0),
    ("a", ("long", "grey"), ("coat", "wool_green", "knit_cream"), ("trousers", "black"), "leather", .93, .94, 0),
)
SEAT = .455
NARROW = .90                                                                      # the app's worker is broader than most who ride a tram
_smin, _smax, _bone = C._smin, C._smooth_max, C._bone
_u = lambda v: np.asarray(v, float) / (np.linalg.norm(v) or 1)                                                                  # noqa: E731
E3 = C.E3


# ---------------------------------------------------------------- fields
def _ball(P, c, r):
    """An ellipsoid, about in metres near its surface."""
    r = np.broadcast_to(np.asarray(r, float), 3)
    q = (P - c) / r
    k = np.sqrt((q ** 2).sum(1)) + 1e-9
    return (k - 1) * k / (np.sqrt(((q / r) ** 2).sum(1)) + 1e-9)


def _rod(P, a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip((P - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * d, axis=1) - (ra + ((ra if rb is None else rb) - ra) * t)


def _blend(parts, k):
    out = parts[0]
    for q in parts[1:]:
        out = _smin(out, q, k)
    return out


def _near(f, lo, hi, step, k=4):
    """The field for ``boat_crew.skin``: on its whole grid it is worked out coarsely first and exactly only near the surface – five times as fast."""
    n = np.ceil((hi - lo) / step).astype(int) + 1
    m = (n - 1) // k + 2

    def g(P):
        if len(P) != n.prod():
            return f(P)
        c = np.stack(np.meshgrid(*[np.arange(q) for q in m], indexing="ij"), -1).reshape(-1, 3)
        F = f(lo + c * step * k).reshape(m)
        idx = np.stack(np.meshgrid(*[np.arange(q) for q in n], indexing="ij"), -1).reshape(-1, 3)
        F = F[tuple(np.rint(idx / k).astype(int).T)]
        w = np.abs(F) < step * k * 1.7
        F[w] = f(P[w])
        return F
    return g


def _drawn(name, mat, f, lo, hi, step, tol):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    g = lambda P: np.maximum(f(P), np.maximum(lo + step * .6 - P, P - hi + step * .6).max(1))                                # noqa: E731  (closed where the box cuts it)
    V, T, _n = C.skin(_near(g, lo, hi, step), lo, hi, step)
    V, T, N = C._less(V, T, g, tol)
    return Part(name, "room_" + mat, V, T, N)


def _on(f, at, way, far=.05):
    """The points ``at`` pushed along ``way`` onto the field's surface."""
    at, way = np.asarray(at, float), _u(way)
    lo, hi = np.full(len(at), -far), np.full(len(at), far)
    for _ in range(14):
        m = (lo + hi) / 2
        inside = f(at + way * m[:, None]) < 0
        hi, lo = np.where(inside, m, hi), np.where(inside, lo, m)
    return at + way * hi[:, None]


def _strip(name, mat, f, line, half, lift, way=(0, 1, 0), up=(0, 0, 1)):
    """A thin raised strip on the surface along ``line``; ``half`` = its half width at each point."""
    line, half, up = np.asarray(line, float), np.asarray(half, float), np.asarray(up, float)
    rows = [_on(f, line + up * (half * s)[:, None], way) - _u(way) * h for s, h in ((-1, -.0008), (-.55, lift * .8), (0, lift), (.55, lift * .8), (1, -.0008))]
    n, V, T = len(line), np.concatenate(rows), []
    for r in range(4):
        for i in range(n - 1):
            a, b, c, d = r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i
            T += [(a, b, c), (a, c, d)]
    T = np.array(T)
    g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).sum(0)
    return part(name, "room_" + mat, V, T if g @ _u(way) < 0 else T[:, ::-1], 60)


# ---------------------------------------------------------------- the head: in its own frame, the chin at z = 0, the face to −y
EYE = (.0315, -.0730, .1035)


def _face(P, wide=1.0):
    x, y, z = P.T
    A = np.stack([np.abs(x) / wide, y, z], 1)                                      # both halves alike
    d = _blend([_ball(A, (0, .014, .142), (.074, .094, .082)), _ball(A, (0, -.026, .085), (.063, .060, .084)), _ball(A, (.016, -.040, .030), (.036, .046, .032)), _ball(A, (0, -.080, .013), (.017, .013, .014))], .028)
    d = _smin(d, _ball(A, (.041, -.056, .077), (.020, .022, .016)), .020)            # cheekbone
    d = _smin(d, _rod(A, (.010, -.083, .1195), (.046, -.067, .1200), .0080), .012)   # brow
    d = _smax(d, -_ball(A, (EYE[0], -.097, .1040), (.0185, .0165, .0120)), .010)      # the eye's hollow
    lid = _smax(_ball(A, EYE, .0134), -_ball(A, (EYE[0], -.0880, .1010), (.0150, .014, .0037)), .0012)
    d = _smin(d, lid, .004)
    nose = _blend([_rod(A, (0, -.084, .113), (0, -.106, .078), .0062, .0088), _ball(A, (0, -.107, .0745), (.0088, .0085, .0078)), _ball(A, (.0105, -.0965, .0715), (.0070, .0095, .0068))], .007)
    d = _smin(d, nose, .009)
    d = _smax(d, -_ball(A, (.0062, -.099, .0655), (.0034, .0050, .0034)), .003)       # nostril
    d = _smin(d, _ball(A, (0, -.0850, .0480), (.026, .0125, .0125)), .010)             # round the mouth
    d = _smax(d, -_rod(A, (0, -.0995, .0478), (.0225, -.0905, .0470), .0016), .0025)
    d = _smax(d, -_rod(A, (0, -.103, .063), (0, -.101, .056), .0022), .004)
    ear = _smax(_ball(A, (.0765, .010, .095), (.0085, .0175, .0305)), -_ball(A, (.0865, .006, .097), (.0070, .0100, .0190)), .004)
    return _smin(d, ear, .005)


def _hair(P, how, seed, wide=1.0):
    x, y, z = P.T
    A = np.stack([np.abs(x) / wide, y, z], 1)
    thick = {"crop": .0035, "short": .013, "long": .013, "bun": .008, "beanie": .010}[how]
    r = np.random.default_rng(seed)
    cap = _ball(A, (0, .016, .142), np.array((.0755, .0955, .0845)) + thick)
    if how == "short":                                                              # longer on the top, swept to one side
        cap = _smin(cap, _ball(P, (.008, -.022, .205), (.062, .070, .030)), .03)
    if how == "long":                                                               # falls beside the face and down the back
        fall = _blend([_rod(A, (.070, .012, .135), (.073, .006, -.020), .020, .017), _rod(A, (.056, .062, .11), (.054, .056, -.060), .032, .020), _rod(A, (0, .085, .12), (0, .078, -.070), .036, .022)], .03)
        cap = _smin(cap, fall, .025)
    wide_, mid, high = {"long": (.056, .070, .094), "beanie": (.090, .060, .070)}.get(how, (.066, .080, .086))
    face = (1 - np.sqrt((x / wide_) ** 2 + ((z - mid - .10 * x * (how != "beanie")) / high) ** 2)) * .06      # the face stays free, up to the hairline (a little higher on one side)
    f = _smax(cap, np.where(y < .02, face, -9.0) - np.clip(y + .02, 0, .04) * 2, .004)
    if how != "long":                                                               # above the ears, and to the nape
        f = _smax(f, np.where(y < .045, .110 + np.clip(y + .030, -.02, .03) * -.5, .050) - z, .006)
    if how == "bun":
        f = _smin(f, _ball(P, (0, .108, .185), (.034, .030, .032)), .008)
    a = np.arctan2(x, -(y - .016))
    if how == "beanie":
        f = np.maximum(f, .124 - z + .16 * (-y).clip(-.1, .1))
        return f - np.where(z < .165 + .16 * y, .0035, .0010 * np.sin(a * 40))
    wave = np.sin(a * 9 + 5 * np.sin(z * 18 + r.uniform(0, 6)) + r.uniform(0, 6)) + .5 * np.sin(a * 17 + z * 40)
    return f - {"short": .0024, "bun": .0011, "long": .0028}.get(how, .0002) * wave


def _head(sk, who, seed):
    h, R, t = sk["head"]
    skin, (how, hue), wide = who[0], who[1], .97 + .06 * ((seed * 5) % 4) / 3
    n0 = R.T @ (sk["neck"][0] - h)                                                  # the neck, down into the collar
    f = lambda P: _smin(_face(P, wide), _rod(P, n0 + (0, .010, -.05), (0, .014, .055), .056, .051), .012)                       # noqa: E731
    out = [_drawn("PERSON HEAD", "skin_" + skin, f, (-.10, -.128, min(-.09, n0[2] - .045)), (.10, .118, .236), .0042, .0012)]
    g = lambda P: _hair(P, how, seed, wide)                                         # noqa: E731
    out.append(_drawn("PERSON HAIR", {"beanie": "wool_grey"}.get(how, "hair_" + hue), g, (-.125, -.13, -.11 if how == "long" else .02), (.125, .155, .262), .0070, .0020))
    if how == "beanie":                                                             # hair that looks out under it
        q = lambda P: np.maximum(np.maximum(_ball(P, (0, .018, .135), (.0790, .0965, .085)), .050 - P[:, 2]), np.maximum(P[:, 2] - .135, .008 - P[:, 1]))                                 # noqa: E731
        out.append(_drawn("PERSON HAIR", "hair_" + hue, q, (-.10, -.03, .03), (.10, .13, .15), .009, .0010))
    for s in (1, -1):
        c = np.array((EYE[0] * s * wide, EYE[1], EYE[2]))
        a = np.linspace(0, 2 * math.pi, 14, endpoint=False)
        rings = [(r, -math.sqrt(max(0, .0122 ** 2 - r * r))) for r in (.0112, .0085, .0057, .0024)]
        ball = np.concatenate([[(r * math.cos(q), y, r * math.sin(q)) for q in a] for r, y in rings] + [[(0, -.0122, 0)]]) @ D._rx(math.radians(6)).T + c             # (they look a little down)
        T = [(i * 14 + k, i * 14 + (k + 1) % 14, (i + 1) * 14 + (k + 1) % 14) for i in range(3) for k in range(14)] + [(i * 14 + k, (i + 1) * 14 + (k + 1) % 14, (i + 1) * 14 + k) for i in range(3) for k in range(14)]
        T += [(42 + k, 42 + (k + 1) % 14, 56) for k in range(14)]
        T, T3 = np.array(T[:56]), np.array(T[56:])
        T = np.array([t for t in np.concatenate([T, T3])])
        inner, pupil = (T >= 28).all(1), (T >= 42).all(1)                           # the iris and the pupil are the ball's middle
        out += [part("PERSON EYE", m, ball + ((0, -.0002, 0) if m == "room_iris" else 0), T[w], 80) for m, w in (("room_eye", ~inner), ("room_iris", inner & ~pupil), ("room_screen", pupil))]
        x = np.array((.013, .022, .032, .042, .049))
        out.append(_strip("PERSON BROW", "hair_" + hue, f, np.stack([x * s * wide, np.full(5, -.09), (.1235, .1262, .1275, .1262, .1225)], 1), (.0022, .0030, .0029, .0022, .0010), .0011))
    x = np.linspace(-.0225, .0225, 15)
    e, mat = 1 - (np.abs(x) / .0235) ** 2.0, "lip" if skin == "a" else "lip_dark"
    bow = .0009 * np.exp(-((np.abs(x) - .006) / .004) ** 2)
    out.append(_strip("PERSON LIP", mat, f, np.stack([x, np.full(15, -.10), .0505 + .0010 * e], 1), .0003 + .0022 * e + bow, .0005))
    out.append(_strip("PERSON LIP", mat, f, np.stack([x, np.full(15, -.10), .0462 - .0016 * e], 1), .0003 + .0030 * e, .0007))
    if who[7]:                                                                      # glasses
        for s in (1, -1):
            a = np.linspace(0, 2 * math.pi, 17)[:-1]
            rim = [(s * (.0325 + .0215 * np.sign(math.cos(q)) * abs(math.cos(q)) ** .8), -.1015 + .006 * abs(math.cos(q)) ** 2 * (1 if math.cos(q) > 0 else 0), .1010 + .0165 * np.sign(math.sin(q)) * abs(math.sin(q)) ** .8) for q in a]
            out += [tube("PERSON GLASSES", "room_dark", rim, .0013, 6, closed=True), tube("PERSON GLASSES", "room_dark", [(s * .054, -.0955, .104), (s * .0775, -.082, .106), (s * .0815, .000, .107), (s * .0800, .016, .097)], .0013, 6)]
        out.append(tube("PERSON GLASSES", "room_dark", [(-.0110, -.1015, .104), (0, -.1055, .1065), (.0110, -.1015, .104)], .0012, 6))
    for p in out:
        p.V = p.V * (1.05 / who[6] / NARROW, 1.05, 1.05)                              # (the whole figure is made narrower later: not its head)
    return [p.moved(R, h) for p in out]


# ---------------------------------------------------------------- hands
def _hand(sk, side, skin, curl, thumb=.5):
    h, R, t = sk[f"{side}_hand"]
    sd = 1 if side == "l" else -1
    out, X, Y, Z = [], np.array((1., 0, 0)) * sd, np.array((0, 1., 0)), np.array((0, 0, -1.))      # X: out of the back of the hand, Z: along the fingers
    bones = [(Y * a[0] + Z * a[1], Y * b[0] + Z * b[1], ra, rb) for a, b, ra, rb in (((-.012, -.02), (-.026, .088), .0165, .0120), ((.004, -.02), (.000, .092), .0170, .0125), ((.014, -.01), (.024, .084), .0155, .0110))]
    for i, (y, ln) in enumerate(zip((-.031, -.0105, .0100, .0290), (.074, .083, .077, .061))):
        p, d = Y * y + Z * (.090 - .006 * (i == 3) - .003 * (i == 0)), Z.copy()
        for q, (share, bend) in enumerate(((.46, 62), (.31, 88), (.23, 55))):
            c = math.radians(bend) * min(1, curl * (1 + .10 * i) + .03 * i)
            side_ = -X - d * ((-X) @ d)
            d = _u(d * math.cos(c) + _u(side_) * math.sin(c))
            e = p + d * ln * share
            out.append((p, e, (.0088, .0080, .0074)[q] - .0009 * (i == 3), (.0080, .0074, .0066)[q] - .0009 * (i == 3)))
            p = e
    p, d = Y * -.026 + Z * .018 - X * .004, _u(Z * .62 - Y * .70 - X * .30)
    fold = []
    for q, (ln, bend) in enumerate(((.044, 0), (.032, 30), (.027, 35))):
        c = math.radians(bend) * thumb * 2 * curl
        d = _u(d * math.cos(c) + _u(Y * .6 - X * .8 + Z * .2) * math.sin(c) + Z * .10 * q)
        e = p + d * ln
        fold.append((p, e, (.0125, .0092, .0084)[q], (.0095, .0084, .0070)[q]))
        p = e

    def f(P):
        palm = _blend([_rod(P, *b) for b in bones], .014)
        fingers = np.min([_rod(P, *b) for b in out], 0)
        wrist = _ball(P, Z * -.030, (.0180, .0265, .060))
        return _smin(_smin(_smin(palm, fingers, .005), _blend([_rod(P, *b) for b in fold], .004), .010), wrist, .014)
    ends = np.array([q for b in (*bones, *out, *fold) for q in b[:2]])
    lo, hi = ends.min(0) - .02, ends.max(0) + .02
    hi[2] = .060
    return _drawn("PERSON HAND", "skin_" + skin, f, np.minimum(lo, -.034), np.maximum(hi, (.034, .034, 0)), .0052, .0015).moved(R, h)


# ---------------------------------------------------------------- clothes
_JEANS = {k: tuple((u, a - .008, b - .008, dx, dy) for u, a, b, dx, dy in rows) for k, rows in (("thigh", C._THIGH), ("shin", C._SHIN))}


def _legs(P, sk, seed, cut):
    slim = .006 if cut == "jeans" else 0
    d = C._torso(P, sk, -.014)                                                     # (the waist is under the jumper)
    for sd, s in ((1.0, "l"), (-1.0, "r")):
        leg = _smin(_bone(P, sk[f"{s}_thigh"], _JEANS["thigh"], sd)[0], _bone(P, sk[f"{s}_shin"], _JEANS["shin"], sd)[0] + slim, .035)
        d = _smin(d, leg, .030)
    h, R, t = sk["spine"]
    return np.maximum(d - .75 * C._folds(P, sk, seed), (P - h) @ R[:, 2] - .10)


def _top(P, sk, seed, cut, bust):
    """Jumper, jacket or coat: the trunk and both sleeves, cut off at the hem; a coat and a jacket stand open at the neck."""
    grow = {"jumper": .008, "jacket": .014, "coat": .013}[cut]
    d = C._torso(P, sk, grow)
    h, R, t = sk["chest"]
    q = (P - h) @ R
    if bust:
        d = _smin(d, _ball(np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1), (.066, -.092, .108), (.062, .052 + grow, .062)), .035)
    ph, pR, _t = sk["pelvis"]
    w = (P - ph) @ pR
    if cut == "coat":                                                               # its skirt lies over the thighs
        for sd, s in ((1.0, "l"), (-1.0, "r")):
            d = _smin(d, _bone(P, sk[f"{s}_thigh"], tuple((u, a + .012, b + .010, dx, dy) for u, a, b, dx, dy in _JEANS["thigh"]), sd)[0], .06)
        a, b = ((sk["l_thigh"][i] + sk["r_thigh"][i]) / 2 for i in (0, 2))
        d = _smin(d, _bone(P, (a, sk["pelvis"][1] if abs((b - a)[2]) > .2 else sk["l_thigh"][1], b), ((-.2, .10, .09, 0, 0), (.3, .125, .088, 0, 0), (1.0, .150, .092, 0, 0)))[0], .05)      # … from one to the other
        hh = np.minimum(*(((P - sk[f"{s}_thigh"][0]) @ _u(sk[f"{s}_thigh"][2] - sk[f"{s}_thigh"][0])) for s in "lr")) - .30
        d = np.maximum(d, hh)
    else:
        d = np.maximum(d, {"jumper": -.015, "jacket": -.055}[cut] - w[:, 2] + .012 * np.sin(np.arctan2(w[:, 0], w[:, 1]) * 2))
    for sd, s in ((1.0, "l"), (-1.0, "r")):
        rows = lambda r: tuple((u, a - .010 + grow, b - .010 + grow, dx, dy) for u, a, b, dx, dy in r)                                   # noqa: E731
        arm = _smin(_bone(P, sk[f"{s}_arm"], rows(C._ARM), sd)[0], _bone(P, sk[f"{s}_forearm"], rows(C._FOREARM[:-1]), sd)[0], .025)
        near = np.clip((q[:, 2] / np.linalg.norm(t - h) - .35) / .4, 0, 1)
        d = _smin(d, arm, .004 + .045 * near)
    d = d - {"jumper": .8, "jacket": 1.0, "coat": .9}[cut] * C._folds(P, sk, seed)
    front = q[:, 1] < -.02
    if cut != "jumper":
        d = d - np.where(front, .0022 * np.exp(-((q[:, 0] - (.012 if cut == "coat" else 0)) / .012) ** 2), 0)      # the strip its buttons sit on
        low = .09 if cut == "coat" else .195
        open_ = np.where(front & (q[:, 2] < .30) & (np.abs(q[:, 0]) < .14), (np.abs(q[:, 0]) - .55 * (q[:, 2] - low)) * .85, 9.0)
        d = _smax(d, -open_, .008)
    n = sk["neck"]
    hole = _rod(P, n[0] - (n[2] - n[0]) * .2, n[2] + (n[2] - n[0]) * 2, .066 if cut == "jumper" else .078)
    d = _smax(d, -hole, .008)
    return d


def _collar(P, sk, cut):
    """A band round the neck: a rib, a stand-up collar, or a coat's collar that is turned down."""
    h, R, t = sk["neck"]
    q = (P - h) @ R - (0, .002, 0)
    r = np.hypot(q[:, 0] / .94, q[:, 1])
    if cut == "jumper":
        return np.hypot(np.maximum(np.abs(q[:, 2] - .014 - .10 * q[:, 1]) - .011, 0), r - .0655) - .0055
    if cut == "jacket":
        d = np.hypot(np.maximum(np.abs(q[:, 2] - .022 - .22 * q[:, 1]) - .030, 0), r - .079 - .10 * (q[:, 2] - .02)) - .0060
        return np.maximum(d, .016 - np.abs(q[:, 0]) + np.where(q[:, 1] < -.02, 0, -9))
    lay = np.clip((.030 - q[:, 2]) / .06, 0, 1)
    d = np.hypot(np.maximum(np.abs(q[:, 2] - .010 - .28 * q[:, 1]) - .032, 0), r - .078 - .034 * lay) - .0055
    return np.maximum(d, .022 - np.abs(q[:, 0]) + np.where(q[:, 1] < -.02, 0, -9))


def _shoes(sk, side, mat):
    b = D._Body(sk, D.DETAILED)
    b.n = 18
    D._shoe(b, side, "x")
    up, sole = (np.array(s.rings) for s in b.shapes)
    out = []
    for name, m, A in (("PERSON SHOE", "leather" if mat == "leather" else "black", up), ("PERSON SOLE", "black" if mat == "leather" else "sole", sole)):
        n, k = A.shape[:2]
        V = np.concatenate([A.reshape(-1, 3), A[0].mean(0)[None], A[-1].mean(0)[None]])
        T = [t for i in range(n - 1) for j in range(k) for a, b_, c, d in [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)] for t in ((a, b_, c), (a, c, d))]
        T += [(n * k, (j + 1) % k, j) for j in range(k)] + [(n * k + 1, (n - 1) * k + j, (n - 1) * k + (j + 1) % k) for j in range(k)]
        T = np.array(T)
        vol = np.einsum("ij,ij->", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]]))
        out.append(part(name, "room_" + m, V, T if vol > 0 else T[:, ::-1], 50))
    if mat != "leather":
        h, R, _t = sk[f"{side}_foot"]
        for i in range(4):                                                          # laces
            s, z = .045 + .022 * i, .026 - .013 * i
            out.append(tube("PERSON LACE", "room_sole", [h + R @ E3(x, -s, zz) for x, zz in ((-.026, z - .012), (0, z + .0015), (.026, z - .012))], .0022, 5, spline=3))
    return out


# ---------------------------------------------------------------- how they sit and stand
def _reach(sk, side, grip, along, palm, off=(.082, .030)):
    """The arm's bones bent so that the hand's grip is at ``grip``: ``along`` = where the fingers point, ``palm`` = where the palm looks."""
    sd = 1 if side == "l" else -1
    Z, X = -_u(along), None
    X = -sd * _u(np.asarray(palm, float) - Z * (np.asarray(palm, float) @ Z))         # (the palm looks to −sd·X)
    H = np.stack([X, np.cross(Z, X), Z], 1)
    wrist = np.asarray(grip, float) - H @ (-sd * off[1], 0, -off[0])
    h, R, t = sk[f"{side}_arm"]
    a, b = .29, .255
    d = wrist - h
    far = np.linalg.norm(d)
    if far > (a + b) * .985:                                                        # too far: the hand stays where the arm ends
        wrist, far = h + d / far * (a + b) * .985, (a + b) * .985
        d = wrist - h
    x = (a * a - b * b + far * far) / (2 * far)
    pole = np.array((.55 * sd, .35, -1.0)) if d[2] < .10 else np.array((1.0 * sd, .1, -.55))
    pole = _u(pole - _u(d) * (pole @ _u(d)))
    elbow = h + _u(d) * x + pole * math.sqrt(max(0, a * a - x * x))

    def frame(p, q, y):
        z = _u(p - q)
        y = _u(y - z * (y @ z))
        return np.stack([np.cross(y, z), y, z], 1)
    sk[f"{side}_arm"] = (h, frame(h, elbow, R[:, 1]), elbow)
    sk[f"{side}_forearm"] = (elbow, frame(elbow, wrist, H[:, 1]), wrist)
    sk[f"{side}_hand"] = (wrist, H, wrist - H[:, 2] * .18)


def _things(sk, k, busy, sits, wide):
    """What the free hands do and hold → (parts, {side: how far the fingers are bent})."""
    out, curl = [], {"l": .30, "r": .30}
    free = [s for s in "rl" if s != busy]
    ch, cR, _t = sk["chest"]
    look = k % 6
    if sits:
        lap = sk["l_thigh"][0][2] + .105
        if look == 2 and not busy:                                                  # a book, a hand at each side
            c = np.array((0, -.40, lap + .135))
            tilt = math.radians(52)
            up, to = np.array((0, -math.sin(tilt) * .0 - math.cos(tilt), math.sin(tilt))), np.array((0, math.sin(tilt), math.cos(tilt)))
            B = np.stack([(1., 0, 0), np.cross(up, (1., 0, 0)), up], 1)              # x across, y away from the reader, z up the page
            for s in (1, -1):
                turn = np.array([[math.cos(.16 * s), -math.sin(.16 * s), 0], [math.sin(.16 * s), math.cos(.16 * s), 0], [0, 0, 1.]])
                out += [p.moved(B @ turn, c) for p in (rbox("PERSON BOOK", "room_blue", (.118, .003, .188), (s * .059, .010, 0), .001, 0), rbox("PERSON BOOK", "room_paper", (.110, .012, .178), (s * .056, .001, 0), .003, 1),
                                                      *[rbox("PERSON BOOK", "room_ink", (.084 if i % 5 else .050, .0003, .0022), (s * .058 - (0 if i % 5 else .017), -.0052, .070 - i * .0095), 0, 0) for i in range(15)])]
            for s, sd in (("l", 1), ("r", -1)):
                _reach(sk, s, c + B @ E3(sd * .108, .012, -.03), _u(up * .55 - E3(sd * .75, 0, 0)), to, (.085, .012))
                curl[s] = .22
            return out, curl
        if look in (0, 5):                                                          # a phone
            s, sd = free[0], 1 if free[0] == "l" else -1
            c = np.array((sd * .035, -.335, lap + .185))
            up = _u((sd * -.10, -.62, .78))
            to = _u(np.cross((1., 0, 0), up)) * -1
            to = to if to[1] > 0 else -to
            _reach(sk, s, c - to * .004, _u(up + E3(-sd * .55, 0, 0)), to, (.088, .020))
            curl[s] = .42
            out += _phone(c + to * .002, up, to)
            free = free[1:]
        if look == 3:                                                               # a bag on the lap, both hands on it
            c = np.array((0, -.225, lap + .115))
            out += _handbag(c, "leather")
            for s in free:
                sd = 1 if s == "l" else -1
                _reach(sk, s, c + E3(sd * .055, -.030, .125), _u((-sd * .85, -.35, -.08)), (0, .15, -1), (.080, .016))
                curl[s] = .30
            return out, curl
        for s in free:                                                              # a hand on the thigh
            sd, (a, R, b) = 1 if s == "l" else -1, sk[f"{s}_thigh"]
            u = .62 + .10 * ((k + (sd > 0)) % 3) / 2
            up = _u(np.cross(np.cross(b - a, (0, 0, 1.)), b - a))
            _reach(sk, s, a + (b - a) * u + up * .078, _u(b - a + E3(-sd * .10, 0, 0)), -up, (.070, .016))
            curl[s] = .20
        return out, curl
    if look in (1, 5) and free:                                                     # a phone, standing
        s, sd = free[0], 1 if free[0] == "l" else -1
        c = ch + E3(sd * .050, -.300, .085)
        up = _u((sd * -.08, -.55, .84))
        to = np.cross((1., 0, 0), up)
        to = to if to[1] > 0 else -to
        _reach(sk, s, c - to * .004, _u(up + E3(-sd * .55, 0, 0)), to, (.088, .020))
        curl[s] = .42
        out += _phone(c + to * .002, up, to)
    return out, curl


def _phone(c, up, to):
    B = np.stack([np.cross(-to, up), -to, up], 1)                                    # the screen looks to ``to``
    A = lambda ps: [p.moved(B, c) for p in ps]                                      # noqa: E731
    f = -1                                                                          # its own y: −1 = towards the reader
    out = [rbox("PERSON PHONE", "room_dark", (.072, .0085, .148), (0, 0, 0), .003, 2), rbox("PERSON PHONE", "room_screen", (.067, .0006, .143), (0, f * .0044, 0), .0002, 0), rbox("PERSON PHONE", "room_lit_blue", (.062, .0004, .132), (0, f * .0048, 0), 0, 0)]
    out += [rbox("PERSON PHONE", "room_lit_white", (.050 - .012 * (i % 3), .0003, .008), (-.004 - .003 * (i % 3), f * .0051, .046 - i * .0165), 0, 0) for i in range(6)]
    out += [rbox("PERSON PHONE", "room_dark", (.022, .0025, .026), (.018, -f * .0052, .052), .004, 1)]
    return A(out)


def _handbag(c, mat):
    out = [rbox("PERSON BAG", "room_" + mat, (.300, .105, .215), c, .030, 3), rbox("PERSON BAG", "room_" + mat, (.306, .112, .012), c + E3(0, 0, .070), .005, 1), rbox("PERSON BAG", "room_steel", (.024, .006, .018), c + E3(0, -.058, .060), .002, 1)]
    out += [tube("PERSON BAG", "room_" + mat, [c + E3(-.085, y * 1.0, .092), c + E3(-.080, y * 1.5, .150), c + E3(0, y * 1.9, .185), c + E3(.080, y * 1.5, .150), c + E3(.085, y, .092)], .0055, 8, spline=4) for y in (-.030, .030)]
    return out


def _carry(sk, trunk, k):
    """What somebody who stands carries: a rucksack, or a bag on a strap across the chest."""
    ch, R, t = sk["chest"]
    if k % 4 == 1:                                                                  # rucksack
        mat = ("room_denim_dark", "room_knit_red", "room_wool_green")[k // 4 % 3]
        back = _on(trunk, [ch + R @ E3(0, .10, z) for z in (-.05, .10)], -R[:, 1], .12)[:, 1].max()
        c = np.array((ch[0], back + .078, ch[2] + .02))
        out = [rbox("PERSON BAG", mat, (.300, .150, .430), c, .060, 4), rbox("PERSON BAG", mat, (.240, .060, .200), c + E3(0, .085, -.085), .026, 3), tube("PERSON BAG", "room_steel", [c + E3(-.125, .075, .115), c + E3(-.09, .080, .165), c + E3(.09, .080, .165), c + E3(.125, .075, .115)], .0022, 6, spline=3),
               tube("PERSON BAG", mat, [c + E3(-.035, -.045, .205), c + E3(0, -.050, .245), c + E3(.035, -.045, .205)], .007, 8, spline=4)]
        for s in (1, -1):
            line = np.array([ch + R @ E3(s * x, y, z) for x, y, z in ((.084, .06, .205), (.083, 0, .235), (.085, -.06, .200), (.090, -.10, .120), (.102, -.09, .020), (.128, -.02, -.050), (.122, .07, -.090))])
            out.append(_strap(trunk, line, ch + R @ E3(0, 0, .05), mat, .024))
        return out
    if k % 4 == 3:                                                                  # a strap from the left shoulder to the right hip
        line = [ch + R @ E3(x, y, z) for x, y, z in ((.100, .055, .215), (.100, -.01, .235), (.078, -.075, .185), (.020, -.12, .090), (-.050, -.12, -.020), (-.120, -.10, -.150), (-.175, -.03, -.225))]
        back = [ch + R @ E3(x, y, z) for x, y, z in ((.100, .055, .215), (.050, .115, .130), (-.040, .13, -.020), (-.130, .10, -.160), (-.175, .02, -.230))]
        mid = ch + R @ E3(0, 0, -.02)
        c = ch + R @ E3(-.232, -.01, -.335)
        return [_strap(trunk, np.array(line), mid, "room_leather", .017), _strap(trunk, np.array(back), mid, "room_leather", .017),
                rbox("PERSON BAG", "room_leather", (.075, .270, .205), c, .024, 3), rbox("PERSON BAG", "room_leather", (.082, .276, .110), c + E3(-.002, 0, .052), .020, 2), rbox("PERSON BAG", "room_steel", (.006, .030, .020), c + E3(-.043, 0, .008), .002, 1)]
    return []


def _strap(f, line, mid, mat, half):
    """A band laid on the clothes along ``line`` (seen from ``mid``)."""
    L = np.stack([np.interp(np.linspace(0, len(line) - 1, 22), range(len(line)), line[:, i]) for i in range(3)], 1)
    for _ in range(2):
        L[1:-1] = (L[:-2] + 2 * L[1:-1] + L[2:]) / 4
    n = L - mid
    n[:, 2] *= .35
    n /= np.linalg.norm(n, axis=1)[:, None]
    lo, hi = np.full(len(L), -.10), np.full(len(L), .16)
    for _ in range(14):
        m = (lo + hi) / 2
        o = f(L + n * m[:, None]) > .001
        hi, lo = np.where(o, m, hi), np.where(o, lo, m)
    for _ in range(3):
        hi[1:-1] = np.maximum(hi[1:-1], (hi[:-2] + hi[2:]) / 2)
    L = L + n * hi[:, None]
    t = np.gradient(L, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    s = np.cross(t, n)
    s /= np.linalg.norm(s, axis=1)[:, None]
    n = np.cross(s, t)
    k, V, T = len(L), np.concatenate([L - s * half - n * .002, L - s * half + n * .003, L + s * half + n * .003, L + s * half - n * .002]), []
    for r in range(4):
        for i in range(k - 1):
            a, b, c, d = r * k + i, r * k + i + 1, ((r + 1) % 4) * k + i + 1, ((r + 1) % 4) * k + i
            T += [(a, b, c), (a, c, d)]
    T = np.array(T)
    return part("PERSON BAG", mat, V, T[:, ::-1] if np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[2 * (k - 1) + k] @ n[k // 2] < 0 else T, 40)


def _pose(k, sits, r):
    w = lambda a: float(r.uniform(-a, a))                                           # noqa: E731
    down = k % 6 in ((0, 2, 5) if sits else (1, 5))
    head = (20 + w(3), w(2), w(4)) if down else (3 + w(4), w(4), (0, 28, -30, 12)[k // 2 % 4] + w(5))
    if sits:
        p = {"pelvis": (-9, 0, 0), "spine": (3 + w(2), w(2), 0), "chest": (6 + w(2), w(1.5), w(3)), "neck": (6, 0, 0), "head": head, "l_foot": 0, "r_foot": 0}
        for s in "lr":
            p[f"{s}_thigh"] = (0, 7 + w(4), 0)
        return p
    lean = (-1) ** k
    return {"pelvis": (0, 2.2 * lean, w(4)), "spine": (1, -2.4 * lean, 0), "chest": (3, -.8 * lean, w(4)), "neck": (5, 0, 0), "head": head, "l_arm": (3, 9, 0), "r_arm": (2, 9, 0), "l_forearm": 16, "r_forearm": 14, "l_twist": 15, "r_twist": 15,
            "l_thigh": (2 + 5 * (lean > 0), 7, 0), "r_thigh": (2 + 5 * (lean < 0), 7, 0), "l_shin": 3 + 7 * (lean > 0), "r_shin": 3 + 7 * (lean < 0), "l_foot": 1 + 2 * (lean > 0), "r_foot": 1 + 2 * (lean < 0)}


def _turned(sk, bone, angle):
    """The bone and all that hangs on it turned forwards (degrees) about its own head."""
    h, R, t = sk[bone]
    Q = R @ D._rx(math.radians(-angle)) @ R.T
    kids = {"thigh": ("thigh", "shin", "foot"), "shin": ("shin", "foot"), "foot": ("foot",)}[bone[2:]]
    for q in kids:
        a, S, b = sk[bone[:2] + q]
        sk[bone[:2] + q] = (h + Q @ (a - h), Q @ S, h + Q @ (b - h))


@functools.lru_cache(maxsize=64)
def _figure(k, sits, hold):
    who = WHO[k % len(WHO)]
    size, broad = who[5], who[6] * NARROW
    r = np.random.default_rng(k * 17 + sits)
    sk = D.skeleton(_pose(k, sits, r))
    h, R, t = sk["chest"]                                                            # shoulders lower and closer in
    sk["chest"] = (h, R, h + (t - h) * .92)
    for s, sd in (("l", 1), ("r", -1)):
        for q in ("arm", "forearm", "hand"):
            a, S, b = sk[f"{s}_{q}"]
            d = R @ E3(-sd * .010, 0, -.020)
            sk[f"{s}_{q}"] = (a + d, S, b + d)
    grow = lambda V: np.asarray(V, float) * size                                    # noqa: E731
    if sits:                                                                        # legs so that both soles stand on the floor
        hip = (SEAT + .088) / size
        base = np.array((0, 0, hip - sk["l_thigh"][0][2]))
        for q, (h, R, t) in sk.items():
            sk[q] = (h + base, R, t + base)
        for i, s in enumerate("lr"):
            out_ = (-9, 0, 7)[(k + i) % 3]                                           # the shin: a little in or out
            c = (sk[f"{s}_thigh"][0][2] - D.ANKLE_H - .395 * math.cos(math.radians(out_))) / .43
            up = math.degrees(math.acos(np.clip(c, -1, 1)))
            _turned(sk, f"{s}_thigh", up + 9 * 0)
            for _ in range(3):                                                      # (the pelvis is tilted: once more, measured)
                h, R, t = sk[f"{s}_thigh"]
                now = math.degrees(math.atan2(-(t - h)[1], -(t - h)[2]))
                _turned(sk, f"{s}_thigh", up - now)
            h, R, t = sk[f"{s}_shin"]
            _turned(sk, f"{s}_shin", out_ - math.degrees(math.atan2(-(t - h)[1], -(t - h)[2])))
            h, R, t = sk[f"{s}_foot"]
            y = R[:, 1].copy()
            y[2] = 0
            y = _u(y)
            R = np.stack([np.cross(y, (0, 0, 1.)), y, (0, 0, 1.)], 1)
            sk[f"{s}_foot"] = (h, R, h - y * .15)
    low = min(sk[f"{s}_foot"][0][2] for s in "lr") - D.ANKLE_H
    move = np.array((-sk["pelvis"][0][0], -sk["pelvis"][0][1] if sits else -(sk["l_foot"][0][1] + sk["r_foot"][0][1]) / 2, -low))
    for q, (h, R, t) in sk.items():
        sk[q] = (h + move, R, t + move)
    busy, back = None, .200 if sits else 0.0                                         # (the pelvis' middle in front of the seat's foot)
    if hold is not None:
        g = np.array((hold[1] / broad, -(hold[0] - back), hold[2])) / size           # in the skeleton's own directions: it looks to −y
        busy = "l" if g[0] > 0 else "r"
        sd = 1 if busy == "l" else -1
        d = _u((g - sk[f"{busy}_arm"][0]) * (1, 1, 0))
        if hold[2] > 1.75:                                                          # up at a bar or a strap: the fingers over it
            _reach(sk, busy, g, _u(d * .35 + E3(0, 0, 1)), d, (.080, .028))
        else:                                                                       # round a post: the fingers lie flat, the thumb up
            _reach(sk, busy, g, _u(d + np.cross((0, 0, 1.), d) * sd * -.25), _u(np.cross((0, 0, 1.), d) * sd), (.080, .028))
    extra, curl = _things(sk, k, busy, sits, broad)
    if busy:
        curl[busy] = .80
    cut, look, under = who[2]
    bust = broad < .93
    pts = np.array([q for b, (h, _r, t) in sk.items() if b[2:] != "foot" for q in (h, t)])
    lo, hi = pts.min(0) - .19, pts.max(0) + .19
    hip = sk["pelvis"][0][2]
    f = lambda P: _top(P, sk, k, cut, bust)                                         # noqa: E731
    g = lambda P: _legs(P, sk, k + 3, who[3][0])                                    # noqa: E731
    out = [_drawn("PERSON", look, f, (lo[0], lo[1], min(lo[2] + .1, hip - .42) if cut == "coat" else hip - .24), hi, .0185, .0030)]
    legs_lo, legs_hi = np.array((lo[0], lo[1], .045)), np.array((hi[0], hi[1], hip + .20))
    out.append(_drawn("PERSON", who[3][1], g, legs_lo, legs_hi, .0220, .0032))
    if cut != "jumper":                                                             # what shows under an open collar
        n = sk["neck"][0]
        q = lambda P: _smax(C._torso(P, sk, -.012), -_rod(P, n, n + (0, -.01, .2), .057), .01)                                   # noqa: E731
        s = lambda P: np.maximum(np.maximum(q(P), P[:, 1] - n[1] + .012), n[2] - .19 - P[:, 2])                                  # noqa: E731
        out.append(_drawn("PERSON", under, s, n - (.13, .16, .20), n + (.13, .02, .04), .0135, .0008))
        out.append(_drawn("PERSON", under, lambda P: _collar(P + sk["neck"][1] @ E3(0, 0, .006), sk, "jumper"), n - (.09, .09, .05), n + (.09, .09, .07), .0085, .0007))
    n = sk["neck"][0]
    out.append(_drawn("PERSON", look, lambda P: _collar(P, sk, cut), n - (.15, .15, .10), n + (.15, .15, .12), .0095, .0008))
    if cut in ("coat", "jacket"):                                                   # buttons or a zip on the strip
        ch, R, _t = sk["chest"]
        at = [ch + R @ E3(.012 if cut == "coat" else 0, -.12, z) for z in ((.065, -.025, -.115) if cut == "coat" else (.19, .15, .11, .07, .03, -.01, -.05, -.09))]
        at = _on(f, at, R[:, 1], .09)
        if cut == "coat":
            B = np.stack([R[:, 0], R[:, 1], R[:, 2]], 1)
            for p in at:
                out.append(kit.revolve("PERSON BUTTON", "room_ink", [(0, .0045), (.0085, .0045), (.0105, .0030), (.0105, -.002)], 12).moved(B @ np.diag((-1., -1, 1)), p))
        else:
            out.append(tube("PERSON ZIP", "room_dark", [tuple(p - R[:, 1] * .0002) for p in at], .0024, 6, spline=3))
    out += _head(sk, who, k)
    for s in "lr":
        out += [_hand(sk, s, who[0], curl[s]), *_shoes(sk, s, who[4])]
    if not sits:
        out += _carry(sk, f, k)
    out += extra
    M = np.array([[0, -1., 0], [1, 0, 0], [0, 0, 1]])                                  # it looks to +x
    done = []
    for p in out:
        p.V = grow(p.V) * (broad, 1, 1)
        q = p.N / (broad, 1, 1)
        p.N = q / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]
        done.append(p.moved(M, (back, 0, 0)))
    by = {}
    for p in done:
        by.setdefault(p.mat, []).append(p)
    return tuple(join(ps, name="PERSON") if len(ps) > 1 else ps[0] for ps in by.values())


def _given(k, sits, hold):
    ps = _figure(int(k) % 60, sits, None if hold is None else tuple(round(float(q), 3) for q in hold))
    return [Part("PERSON", p.mat, p.V.copy(), p.T.copy(), p.N.copy()) for p in ps]


def sitting(k, hold=None):
    """Somebody on a seat whose foot is at x = 0, its top at z = .455."""
    return _given(k, True, hold)


def standing(k, hold=None):
    """Somebody on their feet round x = 0."""
    return _given(k, False, hold)
