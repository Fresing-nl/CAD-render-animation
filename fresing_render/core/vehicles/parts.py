"""What several vehicles use: lamps in their wells, mirrors, seats, wipers, plates, handles, doors (task 0836b, no Blender)."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .kit import *  # noqa: F401,F403 – the kit's shapes are this file's words
from ..lamps import Lamp, mirrored
from .kit import LEVEL, Part, m3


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
    n = 18 if LEVEL[0] == "light" else n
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


def tagged(parts, lamp, role=None):
    """Say to which lamp faces belong; ``role`` None: every part keeps the role it has."""
    for p in parts if isinstance(parts, list) else [parts]:
        p.lamp = f"{lamp}:{role or p.lamp.rpartition(':')[2]}"
    return parts


def bowl(name, lamp, c, r, depth, look=1, lens=True):
    """A lamp: its bowl, the light in it, a projector lens; opens to ``look`` along x. The light level: one round face.
    ``c`` = the middle of the opening; put the lamp itself in with :func:`round_lamp`."""
    if LEVEL[0] == "light":
        p = facing(revolve(name + " REFLECTOR", "reflector", [(0, 0), (r, 0)], 8, "x", 60), look)
        return [tagged(p.moved(t=np.asarray(c) + [look * .002, 0, 0]), lamp, "face")]
    n = 20
    t = np.linspace(0, 1, 7)
    prof = [(r * s, -depth * (1 - s * s)) for s in t] + [(r + .004, .002), (r + .006, -.004)]
    out = [tagged(revolve(name + " REFLECTOR", "reflector", [(a, look * b) for a, b in prof], n, "x", 60), lamp, "reflector")]
    if lens:
        rl = r * .62
        ball = [(rl * math.sin(a), -.028 + .030 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 6)] + [(rl + .006, -.030), (rl + .006, -.05)]
        out.append(tagged(revolve(name + " LENS", "lens_glass", [(a, look * b) for a, b in ball], n, "x", 50), lamp, "lens"))
        out.append(tagged(revolve(name + " SOURCE", "white_lamp", [(0, look * -.034), (rl * .8, look * -.034)], 12, "x", 50), lamp, "source"))
        out.append(revolve(name + " RING", "chrome", [(rl + .004, look * -.026), (rl + .009, look * -.022), (rl + .013, look * -.028), (rl + .013, look * -.05)], n, "x", 50))
    else:
        out.append(tagged(revolve(name + " SOURCE", "white_lamp", [(0, look * -(depth * .45)), (r * .20, look * -(depth * .5)), (r * .22, look * -depth)], 10, "x", 50), lamp, "source"))
    return [facing(p, look).moved(t=c) for p in out]


def round_lamp(name, kind, c, r, look=1, **kw):
    return Lamp(name, kind, tuple(float(v) for v in c), (float(look), 0.0, 0.0), 2 * r, 2 * r, **kw)


def lamp_over(name, kind, parts, aim=(1, 0, 0), **kw):
    """The lamp whose faces these parts are: its middle and size from them."""
    V = np.concatenate([p.V for p in parts])
    lo, hi = V.min(0), V.max(0)
    a = np.abs(np.asarray(aim, float))
    w, h = ((hi - lo)[1] if a[0] > .7 else (hi - lo)[0]), (hi - lo)[2] if a[2] < .7 else (hi - lo)[1]
    c = (lo + hi) / 2
    if a[0] > .7:
        c[0] = hi[0] if aim[0] > 0 else lo[0]
    return Lamp(name, kind, tuple(c.tolist()), tuple(float(v) for v in aim), float(max(w, .01)), float(max(h, .01)), round=False, **kw)


def lamp_pair(parts, names, kind, stem, role="face", aim=(1, 0, 0), function=("", "")):
    """Pieces cut out of the skin on both sides at once: the left ones and the right ones get a lamp each -> (parts, lamps)."""
    out, lamps = [], []
    mine = [p for p in parts if p.name in names]
    for s, tail, fn in ((1, "L", function[0]), (-1, "R", function[1])):
        got = []
        for p in mine:
            c = p.V[p.T].mean(1)[:, 1] * s > 0
            if c.any():
                got.append(replace(piece(p, p.T[c], p.node), lamp=f"{stem}.{tail}:{role}"))
        if got:
            out += got
            lamps.append(lamp_over(f"{stem}.{tail}", kind, got, aim, function=fn))
    ids = {id(p) for p in mine}
    return [p for p in parts if id(p) not in ids] + out, lamps


def lamp_box(name, lamp, kind, size, at, aim, r=.008, mat="lens_red", **kw):
    """A lamp of its own housing on a flat place: a small box whose skin is the lamp's face -> (part, lamp)."""
    p = tagged(rbox(name, mat, size, at, r, 1), lamp, "face")
    return p, lamp_over(lamp, kind, [p], aim, **kw)


def both_sides(parts, lamps):
    """The left side's parts and lamps, and the same on the right."""
    return parts + [p.mirrored() for p in parts], lamps + [mirrored(p) for p in lamps]


def facing(p, look):
    """Open shells turned so they face ``look`` along x."""
    if np.einsum("ij,ij->i", np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]), np.tile([look, 0, 0], (len(p.T), 1))).sum() < 0:
        return replace(p, T=p.T[:, ::-1], N=-p.N)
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


PLATE_W, PLATE_H = .52, .11


def number_plate(P, N, w=PLATE_W, h=PLATE_H):
    """A plate on a dark holder. Its letters are drawn by the material (``blender/vehicles.py``) from the vehicle's own text,
    so equal vehicles share one shape and each still has its own number."""
    x = np.cross([0, 0, 1.0], N)
    x = x / np.linalg.norm(x)
    z = np.cross(N, x)
    R = np.stack([x, z, N], 1)
    V = np.array([[-w / 2, -h / 2, .0135], [w / 2, -h / 2, .0135], [w / 2, h / 2, .0135], [-w / 2, h / 2, .0135]])
    face = Part("NUMBER PLATE", "plate", V, np.array([[0, 1, 2], [0, 2, 3]]), np.tile([0, 0, 1.0], (4, 1)), uv=np.array([[0, 0], [1, 0], [1, 1], [0, 1.0]]))
    out = [plate("NUMBER PLATE HOLDER", "black", rect(-w / 2 - .008, -h / 2 - .008, w / 2 + .008, h / 2 + .008, .01, 3), TOP, .0, .010, .002),
           plate("NUMBER PLATE EDGE", "plate_white", rect(-w / 2, -h / 2, w / 2, h / 2, .008, 3), TOP, .009, .013, .0008), face]
    return [p.moved(R, P) for p in out]


def wiper(skin, foot, tip, blade, look=(-1, 0, 0), near=True):
    """Arm + blade on the screen: ``foot`` (y, z), the blade from ``blade[0]`` to ``blade[1]`` (y, z)."""
    P, N = front_line(skin, [foot, tip])
    b, bn = front_line(skin, [tuple(np.array(blade[0]) * (1 - s) + np.array(blade[1]) * s) for s in np.linspace(0, 1, 9)])
    out = [tube("WIPER", "black", [P[0] + N[0] * .010, P[0] + N[0] * .045, (P[0] * .5 + P[1] * .5) + N[1] * .055, P[1] + N[1] * .035], [.012, .011, .008, .006], 6)]
    out.append(bar("WIPER BLADE", "black", b + bn * .012, [(.014, -.006), (.014, .006), (0, .010), (-.011, .002), (-.011, -.002), (0, -.010)], bn))
    return out



def split_doors(parts, doors):
    """Give every door its own node. ``doors`` = {node: (part names that begin so, side of y (0 = both), (x from, x to))}; a
    part that lies on both sides is cut in two between its triangles."""
    out = []
    for p in parts:
        rest = p.T
        for node, (names, side, box) in doors.items():
            if p.node != "body" or not len(rest) or not any(p.name.startswith(n) for n in names):
                continue
            c = p.V[rest].mean(1)
            m = (c[:, 1] * side > 0 if side else np.ones(len(c), bool)) & (c[:, 0] > box[0]) & (c[:, 0] < box[1])
            if m.any():
                out.append(piece(p, rest[m], node))
                rest = rest[~m]
        if len(rest):
            out.append(p if len(rest) == len(p.T) else piece(p, rest, p.node))
    return out


def opened(parts, doors, share):
    """The doors' parts put where they are when open; ``share`` = {node: 0 … 1}. A part that sits on another one goes along with it."""
    out = []
    for p in parts:
        node = p.node
        while node in doors:
            d = doors[node]
            driver = getattr(d, "driver", "")
            key = node.rpartition(".")[0] + "." + driver if driver and "." in node else driver
            f = share.get(key, share.get(node, 0)) if driver else share.get(node, 0)
            if f:
                p = _swung(p, d, f)
            node = d.on
        out.append(p)
    return out


def _swung(p, d, f):
    if d.how == "spin":                                             # a share of one turn of what drives it
        a, u = 2 * math.pi * d.far[0] * f, np.asarray(d.far[1:], float)
        K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
        R, c = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K, np.asarray(d.pivot, float)
        return p.moved(R, c - R @ c)
    if d.how == "slide":
        return p.moved(t=np.asarray(d.far, float) * f)
    a = math.radians(d.far) * f
    if not isinstance(d.how, str):
        from .bodies._special import turn
        R = turn(d.how, d.far * f)
    elif d.how == "z":
        R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    elif d.how == "x":                                              # swings out and up about a hinge along the vehicle: + = what hangs on the left
        R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    else:                                                           # tips up about a hinge across the vehicle: + lifts what lies ahead of it
        R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    c = np.asarray(d.pivot, float)
    return p.moved(R, c - R @ c)


def piece(p, T, node):
    """Some of a part's triangles as a part of its own."""
    u, inv = np.unique(T, return_inverse=True)
    return replace(p, V=p.V[u], T=inv.reshape(-1, 3), N=p.N[u], node=node, uv=p.uv[u] if p.uv is not None else None)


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
    for mat, d in (("mark_green", FR_SWOOSH), ("chrome", FR_LETTERS)):
        out += [plate("BADGE", mat, (q + [-158.25, 121]) * s, TOP, h * .08, h * .125, h * .006) for q in _path(d, 5 if near else 2)]
    return [p.moved(R, P) for p in out]
