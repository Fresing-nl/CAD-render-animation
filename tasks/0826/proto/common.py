"""Things both vehicles use: lamps, mirrors, seats, wipers, plates, handles. Every one is the kit's, not one vehicle's."""
import math
import numpy as np
from kit import *


def on_line(skin, pts, direction, start):
    """Points and normals on the skin under a drawn line. ``pts`` = lines' start points; ``direction`` = where they look."""
    P, N = [], []
    for p in pts:
        h = skin.on(p, direction)
        if h is not None:
            P.append(h[0]), N.append(h[1])
    return np.array(P), np.array(N)


def front_line(skin, yz, x=3.0):
    return on_line(skin, [(x, y, z) for y, z in yz], (-1, 0, 0), x)


def back_line(skin, yz, x=-9.0):
    return on_line(skin, [(x, y, z) for y, z in yz], (1, 0, 0), x)


def side_line(skin, xz, y=3.0):
    return on_line(skin, [(x, y, z) for x, z in xz], (0, -1 if y > 0 else 1, 0), y)


def inset_loop(outline, d):
    c = cross(outline).offset(-d, m3.JoinType.Round, 2.0, 24).to_polygons()
    return np.asarray(max(c, key=len))


def resample(P, n, closed=True):
    P = np.asarray(P, float)
    Q = np.concatenate([P, P[:1]]) if closed else P
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(t, s, Q[:, c]) for c in range(Q.shape[1])], 1)


def lamp_well(skin, name, outline, look, depth=.085, mat="bezel", inset=.006, back=.80, n=64, start=3.0, tilt=(0, 0, 0)):
    """The lamp's inside behind its clear cover: a wall from the cover's edge to a back plate. ``look`` = +1 front lamps
    (outline in y, z seen from +x), −1 rear lamps."""
    n = n if LEVEL[0] == "near" else 18
    o = resample(inset_loop(outline, inset), n)
    c2, P, N = o.mean(0), [], []
    for k, p in enumerate(o):                                # beyond the corner the skin runs along the line: step in to it
        for s in np.linspace(1, .3, 71):
            q = c2 + (p - c2) * s
            hit = skin.on((start * look if look > 0 else -9.0, *q), (-look, 0, 0))
            if hit and abs(hit[1][0]) > .12:
                break
        o[k] = q
        P.append(hit[0]), N.append(hit[1])
    P, N = np.array(P), np.array(N)
    c = P.mean(0)
    B = c + (P - c) * back
    B[:, 0] = np.minimum(P[:, 0], c[0] + .05) - depth if look > 0 else np.maximum(P[:, 0], c[0] - .05) + depth
    B = B + np.asarray(tilt)
    A = P - N * .006
    k = len(P)
    V = np.concatenate([A, B])
    i = np.arange(k)
    j = (i + 1) % k
    T = np.concatenate([np.stack([i, j, k + j], 1), np.stack([i, k + j, k + i], 1)])
    f = np.asarray(m3.triangulate([o if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]) > 0 else o[::-1]]), int)
    flip = np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]) <= 0
    if flip:
        f = k - 1 - f
    T = np.concatenate([T, f + k])
    # both sides: the walls are looked at from inside
    ctr = (A.mean(0) + B.mean(0)) / 2
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    inw = np.einsum("ij,ij->i", fn, ctr - V[T].mean(1)) < 0
    isback = np.arange(len(T)) >= 2 * k
    inw = np.where(isback, fn[:, 0] * look < 0, inw)
    T[inw] = T[inw][:, ::-1]
    return part(name, mat, V, T, 40)


def bowl(name, c, r, depth, look=1, lens=True, near=True):
    """A reflector bowl with a rim ring and a projector lens; opens to ``look`` along x."""
    n = 20 if near else 8
    t = np.linspace(0, 1, 7)
    prof = [(r * s, -depth * (1 - s * s)) for s in t] + [(r + .004, .002), (r + .006, -.004)]
    out = [revolve(name + " REFLECTOR", "reflector", [(a, look * b) for a, b in prof][::1], n, "x", 60)]
    if lens:
        rl = r * .62
        ball = [(rl * math.sin(a), -.028 + .030 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 6)] + [(rl + .006, -.030), (rl + .006, -.05)]
        out.append(revolve(name + " LENS", "lens_glass", [(a, look * b) for a, b in ball], n, "x", 50))
        out.append(revolve(name + " RING", "chrome", [(rl + .004, look * -.026), (rl + .009, look * -.022), (rl + .013, look * -.028), (rl + .013, look * -.05)], n, "x", 50))
    return [facing(p, look).moved(t=c) for p in out]


def facing(p, look):
    """Open shells turned so they face ``look`` along x."""
    if np.einsum("ij,ij->i", np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]), np.tile([look, 0, 0], (len(p.T), 1))).sum() < 0:
        return Part(p.name, p.mat, p.V, p.T[:, ::-1], -p.N, p.node)
    return p


def light_bar(skin, name, yz, r=.007, back=.02, mat="white_lamp", look=1):
    """The daytime running light: a white rod just behind the cover, following it."""
    P, N = (front_line if look > 0 else back_line)(skin, yz)
    return tube(name, mat, P - N * back, r, 8)


def mirror(h, w, d, mat="black", near=True):
    """A mirror head: a soft box from a cage, its glass set in; the glass looks along −x; the arm side is y = 0."""
    ys, zs, xs = [0, .12, .5, .88, 1], [0, .1, .5, .9, 1], [0, .25, .7, 1]

    def pos(i, j, k):
        x, y, z = xs[i], ys[j], zs[k]
        b = 1 - .30 * (x ** 2)
        return (d * (x - .35) * (1 - .18 * (2 * y - 1) ** 2), w * (.5 + (y - .5) * b), h * (z - .5) * b)
    V, F, _ = box_cage(4, 5, 5, pos)
    V, F = smooth(V, F, 2 if near else 1)
    T = tris(F)
    head = thinned(Part("MIRROR", mat, V, T, vertex_normals(V, T)), .30 if near else .35)
    x0 = V[:, 0].min()
    out = [head]
    for z0, z1 in ((-.30, .40), (-.43, -.33)):
        o = rounded([(w * .12, h * z0), (w * .88, h * z0), (w * .88, h * z1), (w * .12, h * z1)], .02 if z0 > -.4 else .012, 4)
        out.append(plate("MIRROR GLASS", "mirror", o, FRONT, x0 - .001, x0 + .004))
    return out


def seat(name="SEAT", w=.50, near=True):
    """Cushion, back and head rest from cages; the seat's middle at the origin of its base, looking along +x."""
    lv = 1 if near else 0

    def pad(L, W, H, at, tilt=0.0, dish=.02):
        def pos(i, j, k):
            x, y, z = (i / 3 - .5), (j / 4 - .5), (k / 2 - .5)
            return (x * L, y * W, z * H - (dish * (1 - (2 * y) ** 2) * (k == 2)))
        V, F, _ = box_cage(4, 5, 3, pos)
        V, F = smooth(V, F, lv)
        c, s = math.cos(tilt), math.sin(tilt)
        V = V @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T + at
        T = tris(F)
        return thinned(Part(name, "seat", V, T, vertex_normals(V, T)), .42)
    out = [pad(.56, w, .18, (0, 0, .33), -.10), pad(.17, w, .74, (-.30, 0, .74), -.20, 0), pad(.12, w * .52, .24, (-.41, 0, 1.22), -.12, 0)]
    out.append(rbox(name + " BASE", "dark", (.42, w * .8, .24), (0, 0, .12), .02, 1))
    return out


def steering(r=.21, near=True):
    a = np.linspace(0, 2 * math.pi, 28 if near else 12, endpoint=False)
    ring = np.stack([0 * a, r * np.cos(a), r * np.sin(a)], 1)
    out = [tube("STEERING WHEEL", "dark", ring, .014, 8, closed=True, node="steer")]
    out.append(rbox("STEERING WHEEL", "dark", (.05, .17, .13), (.03, 0, -.01), .03, 2, node="steer"))
    for q in (0, math.pi, -math.pi / 2):
        out.append(tube("STEERING WHEEL", "dark", [(.02, .05 * math.cos(q), .05 * math.sin(q)), (0, r * math.cos(q), r * math.sin(q))], .012, 6, node="steer"))
    return out


def dress(skin, name, mat, P, N, size, r=.004, node="body"):
    """A small box laid on the skin (a badge, a sensor cap, a hinge)."""
    x = np.cross([0, 0, 1.0], N)
    x = x / np.linalg.norm(x)
    z = np.cross(N, x)
    R = np.stack([x, z, N], 1)
    return rbox(name, mat, size, (0, 0, 0), r, 1, node).moved(R, P)


def number_plate(P, N, text, near=True, mat="plate_white", w=.52, h=.11):
    """A plate on a dark holder; the letters are cut shapes of a plain stencil (an invented number)."""
    x = np.cross([0, 0, 1.0], N)
    x = x / np.linalg.norm(x)
    z = np.cross(N, x)
    R = np.stack([x, z, N], 1)
    o = rect(-w / 2, -h / 2, w / 2, h / 2, .008, 3)
    out = [plate("NUMBER PLATE HOLDER", "black", rect(-w / 2 - .008, -h / 2 - .008, w / 2 + .008, h / 2 + .008, .01, 3), TOP, .0, .010, .002),
           plate("NUMBER PLATE", mat, o, TOP, .009, .013, .0008)]
    if near:
        out += letters(text, h * .66, "ink", .0128, .0142)
    return [p.moved(R, P) for p in out]


GLYPH = {  # strokes on a 0 … 1 (wide) x 0 … 1 (high) field
    "A": ["0,0 .5,1 1,0", ".2,.38 .8,.38"], "B": ["0,0 0,1 .7,1 .95,.78 .7,.53 0,.53", ".7,.53 1,.28 .7,0 0,0"], "C": ["1,.85 .75,1 .25,1 0,.75 0,.25 .25,0 .75,0 1,.15"],
    "D": ["0,0 0,1 .6,1 1,.7 1,.3 .6,0 0,0"], "E": ["1,1 0,1 0,0 1,0", "0,.52 .8,.52"], "F": ["1,1 0,1 0,0", "0,.52 .8,.52"], "G": ["1,.85 .75,1 .25,1 0,.75 0,.25 .25,0 .75,0 1,.25 1,.48 .6,.48"],
    "H": ["0,0 0,1", "1,0 1,1", "0,.5 1,.5"], "I": [".5,0 .5,1"], "K": ["0,0 0,1", "1,1 0,.45 1,0"], "L": ["0,1 0,0 1,0"], "M": ["0,0 0,1 .5,.4 1,1 1,0"], "N": ["0,0 0,1 1,0 1,1"],
    "O": [".25,0 0,.25 0,.75 .25,1 .75,1 1,.75 1,.25 .75,0 .25,0"], "P": ["0,0 0,1 .75,1 1,.77 .75,.5 0,.5"], "R": ["0,0 0,1 .75,1 1,.77 .75,.5 0,.5", ".5,.5 1,0"], "S": ["1,.85 .75,1 .25,1 0,.78 .2,.55 .8,.45 1,.22 .75,0 .25,0 0,.15"],
    "T": ["0,1 1,1", ".5,1 .5,0"], "U": ["0,1 0,.25 .25,0 .75,0 1,.25 1,1"], "V": ["0,1 .5,0 1,1"], "X": ["0,0 1,1", "0,1 1,0"], "Y": ["0,1 .5,.5 1,1", ".5,.5 .5,0"], "Z": ["0,1 1,1 0,0 1,0"],
    "0": [".25,0 0,.25 0,.75 .25,1 .75,1 1,.75 1,.25 .75,0 .25,0"], "1": [".2,.8 .55,1 .55,0"], "2": ["0,.8 .25,1 .75,1 1,.75 0,0 1,0"], "3": ["0,.85 .25,1 .75,1 1,.78 .7,.53 1,.25 .75,0 .25,0 0,.15"],
    "4": [".75,0 .75,1 0,.3 1,.3"], "5": ["1,1 .1,1 .05,.55 .7,.6 1,.35 .8,.05 .25,0 0,.12"], "6": [".9,1 .4,.95 0,.5 0,.25 .25,0 .75,0 1,.25 .75,.52 .1,.45"], "7": ["0,1 1,1 .35,0"],
    "8": [".25,.53 .02,.76 .25,1 .75,1 .98,.76 .75,.53 .25,.53 0,.27 .25,0 .75,0 1,.27 .75,.53"], "9": [".1,0 .6,.05 1,.5 1,.75 .75,1 .25,1 0,.75 .25,.48 .9,.55"], "-": [".1,.45 .9,.45"]}


def letters(text, h, mat, z0, z1, weight=.17, centre=True, name="LETTERS"):
    w, adv, x, cs = h * .56, h * .80, 0.0, []
    t = h * weight
    for ch in text:
        if ch == " ":
            x += adv * .6
            continue
        for st in GLYPH[ch]:
            p = np.array([[float(v) for v in q.split(",")] for q in st.split()]) * [w, h]
            for a, b in zip(p[:-1], p[1:]):
                d = (b - a) / np.linalg.norm(b - a) * t / 2
                q = np.array([-d[1], d[0]])
                cs.append(cross([a - d * .9 - q, b + d * .9 - q, b + d * .9 + q, a - d * .9 + q] + np.array([x, 0])))
        x += adv
    c = m3.CrossSection.batch_boolean(cs, m3.OpType.Add)
    if centre:
        c = c.translate([-(x - (adv - w)) / 2, -h / 2])
    return [solid(name, mat, prism(c, TOP, z0, z1), 40)]


def wiper(skin, foot, tip, blade, look=(-1, 0, 0), near=True):
    """Arm + blade on the screen: ``foot`` (y, z), the blade from ``blade[0]`` to ``blade[1]`` (y, z)."""
    P, N = front_line(skin, [foot, tip])
    b, bn = front_line(skin, [tuple(np.array(blade[0]) * (1 - s) + np.array(blade[1]) * s) for s in np.linspace(0, 1, 9)])
    out = [tube("WIPER", "black", [P[0] + N[0] * .010, P[0] + N[0] * .045, (P[0] * .5 + P[1] * .5) + N[1] * .055, P[1] + N[1] * .035], [.012, .011, .008, .006], 6)]
    out.append(bar("WIPER BLADE", "black", b + bn * .012, [(.014, -.006), (.014, .006), (0, .010), (-.011, .002), (-.011, -.002), (0, -.010)], bn))
    return out



def split_doors(parts, doors):
    """Give every door its own node. ``doors`` = {node: (test on a part's name, side of y (0 = both), pivot, axis)}; a part
    that lies on both sides is cut in two between its triangles."""
    out = []
    for p in parts:
        rest = p.T
        for node, (names, side, box, *_r) in doors.items():
            if p.node != "body" or not len(rest) or not any(p.name.startswith(n) for n in names): continue
            c = p.V[rest].mean(1)
            m = (c[:, 1] * side > 0 if side else np.ones(len(c), bool)) & (c[:, 0] > box[0]) & (c[:, 0] < box[1])
            if m.any():
                out.append(Part(p.name, p.mat, *used(p, rest[m]), node)); rest = rest[~m]
        if len(rest): out.append(p if len(rest) == len(p.T) else Part(p.name, p.mat, *used(p, rest), p.node))
    return out


def used(p, T):
    u, inv = np.unique(T, return_inverse=True)
    return p.V[u], inv.reshape(-1, 3), p.N[u]


def linings(C, M, doors, depth):
    """The inside of the body, cut at the doors: the piece behind each door goes with it. -> (what is left of M, parts)."""
    out = []
    for node, cut in doors.items():
        for nd, half in (((node, None),) if node != "rear" else (("door_rl", rect(.003, -9, 9, 9, 0)), ("door_rr", rect(-9, -9, -.003, 9, 0)))):
            piece = M ^ cut(-.012)                                       # two leaves share one opening: cut in the middle, no post left
            if half is not None: piece = piece ^ cutter(half, FRONT, -9, 9)(0)
            V, T = C.surface(piece)
            if len(T): out.append(Part("DOOR LINING", "interior", V - C.normals(V) * depth, T, C.normals(V), nd))
        M = M - cut(-.012)
    return M, out


def _path(d, n=10):
    """An SVG path of M, L, A (one radius) and Z as closed outlines, y upwards, in the mark's own units."""
    import re
    t, i, loops, cur = re.findall(r"[MLAZ]|-?[\d.]+", d), 0, [], []
    while i < len(t):
        c = t[i]; i += 1
        if c == "Z": loops.append(np.array(cur) * [1, -1]); cur = []
        elif c in "ML": cur.append((float(t[i]), float(t[i + 1]))); i += 2
        elif c == "A":
            r, sweep, q = float(t[i]), t[i + 4] == "1", np.array([float(t[i + 5]), float(t[i + 6])]); i += 7
            p = np.array(cur[-1]); m = (p + q) / 2; h = q - p; L = np.linalg.norm(h)
            c0 = m + np.array([-h[1], h[0]]) / L * math.sqrt(max(r * r - L * L / 4, 0)) * (1 if sweep else -1)
            a0, a1 = np.arctan2(*(p - c0)[::-1]), np.arctan2(*(q - c0)[::-1])
            da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            cur += [tuple(c0 + r * np.array([math.cos(a0 + da * k / n), math.sin(a0 + da * k / n)])) for k in range(1, n + 1)]
    return loops


FR_SWOOSH = "M0.087 49 A52 52 0 0 1 52 0 L189.5 0 L172.7 40 L54.5 40 A16 16 0 0 0 40.113 49 Z"        # site/brand/fresing-render, the mark "Fr", nothing redrawn
FR_LETTERS = "M0 60 L38.5 60 L38.5 102 L166.5 102 L151.8 137 L38.5 137 L38.5 242 L0 242 Z M193.5 242 L193.5 123 A52 52 0 0 1 245.5 71 L316.5 71 L303.9 101 L244.5 101 A16 16 0 0 0 228.5 117 L228.5 242 Z"


def fr_badge(P, N, h, near=True):
    """The owner's Fr mark as the vehicle's badge: a dark tile with a bright rim, raised bright letters, the green swoosh. ``h`` = height of the tile."""
    N = np.asarray(N, float); x = np.cross([0, 0, 1.0], N); x /= np.linalg.norm(x)
    R = np.stack([x, np.cross(N, x), N], 1)
    w, s = h * 1.22, h * .62 / 242
    tile, r = rect(-w / 2, -h / 2, w / 2, h / 2, h * .2, 4 if near else 2), h * .02
    out = [plate("BADGE", "chrome", tile, TOP, -.006, h * .07, h * .02), plate("BADGE", "gloss", inset_loop(tile, h * .035), TOP, h * .05, h * .085, h * .008)]
    for mat, d in (("fr_green", FR_SWOOSH), ("chrome", FR_LETTERS)):
        out += [plate("BADGE", mat, (q + [-158.25, 121]) * s, TOP, h * .08, h * .125, h * .006) for q in _path(d, 5 if near else 2)]
    return [p.moved(R, P) for p in out]
