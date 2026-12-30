"""Close roof fittings (1018k). Dimensions in metres, references in tasks/1018/close/REF-k.md."""
from __future__ import annotations

import math
import random

from .mesh import Mesh
from .shell import cells, clip, free

ZINC = ("gutter", "zinc grey")
STEEL = ("frame", "steel dark")
DARK = ("dark", "")
RUST = ("gutter", "iron #724832")
GUTTER = ("gutter", "{gutter}")
STONE = ("sill", "stone grey")
CAPS = (True, True)


def old(sh):
    return sh.b.care in ("old", "run down")


def outlet(sh, i):
    """Same location for the hole and the pipe. Keep the shoe and clamps clear of openings."""
    if sh.p.on or sh.p.body != "walls" or sh.det.get("downpipes") == "none" or sh.n[i] < 2.2:
        return None
    blocked = [(a - .13, b + .13) for a, b, _, _ in sh.blocked[i]]
    gaps = free(.18, sh.n[i] - .18, blocked)
    if not gaps:
        return None
    return gaps[0][0] if sh.house.number(f"{sh.p.id}/{i}/drain") < .65 else gaps[-1][1]


def supports(a, b, x):
    """Allow room for the drop outlet, itself clamped to the fascia."""
    for lo, hi in ([(a, b)] if x is None else [(a, x - .09), (x + .09, b)]):
        if hi <= lo:
            continue
        n = math.ceil((hi - lo) / .60)
        for k in range(n):
            yield lo + (hi - lo) * (k + .5) / n


def band(sh, i, a, b, profile, look):
    sh.sweep(i, [*profile, profile[0]], look, a, b)


def gutter(sh, i, E, o, z, left, right, look):
    """Rolled bead, open drop, stopped or mitred ends. Work outwards from the fascia."""
    x = outlet(sh, i)
    n = 12

    def arc(r):
        return [(o - r * math.cos(j * math.pi / n), z - r * math.sin(j * math.pi / n)) for j in range(n + 1)]

    outer, inner = arc(.062), arc(.059)
    for row in (outer, inner[::-1]):
        for j, (a, b) in enumerate(zip(row, row[1:])):
            spans = [(None, None)] if x is None or not 4 <= j < 8 else [(None, x - .033), (x + .033, None)]
            for lo, hi in spans:
                sh.sweep(i, [a, b], look, lo, hi, left, right, closed=False, smooth=True)
    for end, way in enumerate((left, right)):
        edge = outer[-1 if end else 0][0]
        bead = [(edge + .006 * math.cos(j * math.pi / 4), z + .006 * math.sin(j * math.pi / 4)) for j in range(9)]
        sh.sweep(i, bead, look, left=left, right=right, smooth=True)
        if way != "mitre":
            u = end * sh.n[i] + sh.past(i, end, o, way)
            band(sh, i, u - .005 * end, u + .005 * (1 - end), arc(.064), look)
    sh.tag("eaves")
    sh.sweep(i, [(E - .023, z - .084), (E, z - .084), (E, z + .036), (E - .023, z + .036), (E - .023, z - .084)],
             ("frame", "{trim}"), left=left, right=right)
    sh.tag("gutter")
    # Collars bridge the lengths, hooks return behind the fascia.
    a = max(.035, sh.past(i, False, o, o if left == "mitre" else left) + .04)
    b = sh.n[i] + min(-.035, sh.past(i, True, o, o if right == "mitre" else right) - .04)
    for j in range(1, math.ceil((b - a) / 3)):
        u = a + 3 * j
        if u < b and (x is None or abs(x - u) > .13):
            band(sh, i, u - .035, u + .035, arc(.067) + arc(.061)[::-1], look)
    for j, u in enumerate(supports(a, b, x)):
        colour = RUST if old(sh) and sh.house.number(f"{sh.p.id}/{i}/hook{j}") < .18 else look
        band(sh, i, u - .013, u + .013, arc(.069) + arc(.062)[::-1], colour)
        band(sh, i, u - .015, u + .015, [(E, z - .078), (E + .009, z - .078), (E + .009, z + .02), (E, z + .02)], colour)
        sh.m.tube([sh.on(i, u, -v, z - .065) for v in (E + .008, E + .015)], .006, STEEL, 6, CAPS)


def box_details(sh, c, i, E, o, z, zb):
    """Dutch timber tray with metal lining, seams and supporting blocks."""
    x = outlet(sh, i)
    c.gutter[i] = ((E + o - .05) / 2, zb)
    sh.tag("gutter")
    for j, u in enumerate(supports(.035, sh.n[i] - .035, x)):
        band(sh, i, u - .03, u + .03, [(0, zb - .14), (.055, zb - .14), (.11, zb - .055),
             (o - .05, zb - .028), (o - .05, zb), (0, zb)], ("frame", "{trim}"))
        if j % 4 == 2:
            band(sh, i, u - .009, u + .009, [(E, z - .091), (o - .05, z - .091), (o - .035, z),
                 (o - .04, z), (o - .056, z - .082), (E, z - .082)], ZINC)


def pipe(sh, i, x, o, z, look, square):
    """A local frame lets the square pipe turn with its wall. The shoe opens above the grate."""
    m = Mesh(sh.m.tag)
    r, n = (.054, 4) if square else (.04, 14)
    y = .095 if sh.det.get("corners") == "pilasters" else .075
    high = z - .16
    low = high - max(.115, abs(o - y))
    if low < .42:
        return
    m.tube([(0, -o, z + .019), (0, -o, z - .025), (0, -o, z - .096)], [r * 1.53, r * 1.42, r * 1.08], look, n)
    # The inside of the neck is visible through the slot.
    m.lathe([(.034, z + .018), (.032, z - .08), (0, z - .08)], DARK, (0, -o), 12, caps=(False, False))
    path = [(0, -o, z - .09), (0, -o, high), (0, -y, low), (0, -y, .183), (0, -y - .11, .093)]
    m.tube(path, r, look, n)
    m.tube([path[-1], (0, -y - .088, .111)], r * .88, DARK, n, caps=(False, True))
    m.tube([(0, -y - .085, .113), path[-1]], [r * 1.12, r * 1.10], look, n)
    m.tube([path[-1], (0, -y - .109, .09382)], [r * 1.10, r * .87], look, n)
    for v, h in [(o, high + .052), (y, low - .06), (y, .25)] + [(y, .25 + 3 * k) for k in range(1, math.ceil((low - .45) / 3))]:
        m.tube([(0, -v, h + dz) for dz in (-.04, -.03, .025, .032, .04)],
               [r, r + .005, r + .005, r + .009, r], look, n)
    count = max(1, math.ceil((low - .25) / 1.8))
    for j in range(count):
        h = .32 + (low - .46) * (j + .25) / count
        metal = RUST if old(sh) and j == 0 else STEEL
        m.box(-.034, .034, -.009, 0, h - .043, h + .043, metal)
        m.tube([(0, -.009, h), (0, -y + .04, h)], .011, metal, 8)
        m.tube([(0, -y, h + dz) for dz in (-.014, -.012, .012, .014)], [r, r + .005, r + .005, r], metal, n)
        for sign in (-1, 1):
            u = .054 * sign
            m.box(u - .016, u + .016, -y - .005, -y + .005, h - .012, h + .012, metal)
            m.tube([(u, -y + .009, h), (u, -y - .012, h)], .007, ZINC, 6, CAPS)
    m.box(-.115, .115, -y - .23, -y, 0, .027, STONE)
    m.box(-.098, .098, -y - .213, -y - .017, .027, .031, DARK)
    for j in range(-4, 5):
        u = .021 * j
        m.box(u - .006, u + .006, -y - .214, -y - .016, .031, .039, STEEL)
    sh.m.add(m, sh.on(i, x, 0, 0), sh.d[i])


# Cover widths and exposed lengths agree with the style shaders. Give each
# real tile the plain ceramic of a ridge, so the shader cannot add a second grid.
COURSES = {"tiles_flat": (.165, .10), "tiles_pan": (.20, .30), "tiles_barrel": (.23, .36),
           "tiles_concrete": (.30, .335), "tiles_interlock": (.30, .335), "slate": (.25, .21)}
CLAY = ("ridge", "{roof}")


def profile(kind):
    if kind == "tiles_pan":
        return [(0, .04), (.14, .034), (.35, .005), (.51, 0), (.67, .003), (.9, .036), (1, .04)]
    if kind == "tiles_barrel":
        return [(0, .066), (.16, .055), (.27, .031), (.33, .004), (.5, 0),
                (.67, .004), (.73, .031), (.84, .055), (1, .066)]
    if kind in ("tiles_concrete", "tiles_interlock"):
        return [(0, .026), (.08, .022), (.18, 0), (.32, 0), (.44, .024), (.5, .026),
                (.56, .024), (.68, 0), (.82, 0), (.92, .022), (1, .026)]
    return [(0, 0), (1, 0)]


def cut(poly, a, b, inset):
    """Clip to the left of the directed slope edge, measured on the slope."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    threshold = inset * math.hypot(dx, dy)
    heights = [(y - a[1]) * dx - (x - a[0]) * dy - threshold for x, y in poly]
    out = []
    for j, p in enumerate(poly):
        u, v = heights[j - 1], heights[j]
        if u * v < 0:
            t = v / (v - u)
            q = poly[j - 1]
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        if v >= 0:
            out.append(p)
    return out


def _tile(m, at, shape, x, y, w, gauge, wave, look, thin):
    """A sloping web. Its drop in one gauge equals its thickness at the lap."""
    for (a, h), (b, k) in zip(wave, wave[1:]):
        l, r = x + a * w, x + b * w
        q = clip(clip(shape, 0, l, False), 0, r, True)
        if not q:
            continue
        top, bottom, uv = [], [], []
        for u, v in q:
            t = (v - y) / gauge
            lift = h + (k - h) * (u - l) / (r - l) + thin * (2.24 - t)
            top.append(at(u, v, lift))
            bottom.append(at(u, v, lift - thin))
            uv.append((.035 + .28 * (u - x) / w, v))
        m.face(top, look, uv)
        m.face(bottom[::-1], look, uv[::-1])
        for j, (u, v) in enumerate(q):
            # Leave out the internal walls between strips of a wave.
            if abs(u - q[j - 1][0]) < 1e-7 and (a and abs(u - l) < 1e-7 or b < 1 and abs(u - r) < 1e-7):
                continue
            m.face([bottom[j - 1], bottom[j], top[j], top[j - 1]], look,
                   [uv[j - 1], uv[j], (uv[j][0], v + thin), (uv[j - 1][0], uv[j - 1][1] + thin)])


def courses(sh, c, f, pts, uv, u, up, normal, valleys):
    """Lay in true slope coordinates. The vertical offset preserves the plan cut at each hip."""
    name = sh.house.look(sh.p, "roof")
    kind = name.split()[0]
    if kind not in COURSES or f.kind != "slope" or normal[2] < .24 or sh.p.body == "round":
        return
    width, gauge = COURSES[kind]
    wave = profile(kind)
    thin = .007 if kind == "slate" else .011 if kind == "tiles_flat" else .014
    ux, vy = uv[0]
    ax, ay, az = pts[0]
    slope = 1 / normal[2]

    def at(x, y, h):
        return (ax + (x - ux) * u[0] + (y - vy) * up[0], ay + (x - ux) * u[1] + (y - vy) * up[1],
                az + (y - vy) * up[2] + c.lift + h * slope)

    shape = list(uv)
    for j, b in enumerate(uv):
        a = uv[j - 1]
        if (pts[j - 1], pts[j]) in valleys:
            shape = cut(shape, a, b, .078)
    if len(shape) < 3:
        return
    # Carry the first noses beyond the fascia into the gutter.
    if f.stage == 0 and f.edge in c.gutter_edges:
        shape = [(x, y - .035 * slope if y < 1e-5 else y) for x, y in shape]
    holes = []
    for x, y, w, d, _ in sh.p.roof.chimneys:
        corners = [(ux + (x + dx - ax) * u[0] + (y + dy - ay) * u[1],
                    vy + ((x + dx - ax) * up[0] + (y + dy - ay) * up[1]) * slope ** 2)
                   for dx in (-w / 2, w / 2) for dy in (-d / 2, d / 2)]
        xs, ys = zip(*corners)
        holes.append((min(xs) - .01, max(xs) + .01, min(ys) - .01, max(ys) + .01))
    if f.edge >= 0 and not f.stage:
        for d in sh.p.roof.dormers:
            if d["wall"] == f.edge:
                start = (c.E[f.edge] + .35 / c.tan[f.edge]) * slope
                mid = sh.run[f.edge] + d["at"]
                holes.append((mid - d["w"] / 2, mid + d["w"] / 2, start, start + max(.1, d["h"] - .14) / up[2]))
    sh.tag("tiles")
    rng = random.Random(sh.house.number(f"{sh.p.id}/course/{f.edge}/{f.stage}"))
    worn = old(sh)
    repair = 0 if sh.b.care == "new" else .008 if worn else .003
    fresh = ("ridge", "tiles_flat #464447" if any(q in name for q in ("dark", "black", "grey")) else "tiles_flat #99523b")
    x0 = min(p[0] for p in shape)
    y0, last = min(p[1] for p in shape), max(p[1] for p in shape)
    count = max(1, round((last - y0) / gauge))
    gauge = (last - y0) / count
    if gauge < .03:
        return
    for j in range(count):
        y = y0 + j * gauge
        row = clip(clip(shape, 1, y - .025, False), 1, y + gauge * 1.24, True)
        if not row:
            continue
        left, right = min(a for a, _ in row), max(a for a, _ in row)
        start = x0 - (width / 2 if len(wave) == 2 and j % 2 else 0)
        for k in range(math.floor((left - start) / width), math.ceil((right - start) / width)):
            x = start + k * width
            chance = rng.random()
            slip = .020 if worn and chance < .004 else rng.uniform(-.003, .003) if sh.b.care != "new" else 0
            toe = y - slip
            tile = clip(clip(clip(row, 1, toe, False), 0, x + .001, False), 0, x + width - .001, True)
            if not tile:
                continue
            cross = [h for h in holes if h[0] < x + width and h[1] > x and h[2] < y + gauge * 1.24 and h[3] > toe]
            for piece in cells(tile, cross) if cross else [tile]:
                _tile(sh.m, at, piece, x, toe, width, gauge, wave,
                      fresh if kind != "slate" and .004 <= chance < .004 + repair else CLAY, thin)
