"""Close roof fittings (1018k). Dimensions in metres, references in tasks/1018/close/REF-k.md."""
from __future__ import annotations

import math
import random

from . import looks
from .mesh import Mesh
from .shell import cells, clip, free

ZINC = ("gutter", "zinc grey")
STEEL = ("frame", "steel dark")
DARK = ("dark", "")
RUST = ("gutter", "iron #724832")
STONE = ("sill", "stone grey")
CAPS = (True, True)


def old(sh):
    return sh.b.care in ("old", "run down")


def outlet(sh, i):
    """Same location for the hole and the pipe. Keep the shoe and clamps clear of openings."""
    if sh.p.on or sh.p.body != "walls" or sh.det.get("downpipes") == "none" or sh.n[i] < 2.2:
        return None
    blocked = [(a - .13, b + .13) for a, b, _, _ in sh.blocked[i]]
    for x in (.14, sh.n[i] - .14, .3, sh.n[i] - .3):
        if not any(a < x < b for a, b in blocked):
            return x
    gaps = free(.18, sh.n[i] - .18, blocked)
    if not gaps:
        return None
    return gaps[0][0] if sh.house.number(f"{sh.p.id}/{i}/drain") < .65 else gaps[-1][1]


def supports(a, b, x):
    """Allow room for the drop outlet, itself clamped to the fascia."""
    for lo, hi in ([(a, b)] if x is None else [(a, x - .11), (x + .11, b)]):
        if hi <= lo:
            continue
        n = math.ceil((hi - lo) / .60)
        step = (hi - lo) / n
        # The two nearest hooks must be within 300 mm of the outlet,
        # even when the pipe is halfway along the wall.
        shift = 0 if x is None else math.copysign(max(0, .5 * step - .19), x - hi)
        for k in range(n):
            yield lo + step * (k + .5) + shift


def band(sh, i, a, b, profile, look):
    sh.sweep(i, [*profile, profile[0]], look, a, b)


def gutter(sh, i, E, o, z, left, right, look):
    """Rolled bead, open drop, stopped or mitred ends. Work outwards from the fascia."""
    sh.tag("gutter", sh.p.id)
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
    sh.sweep(i, [(E - .023, z - .084), (E + .003, z - .084), (E + .003, z + .036), (E - .023, z + .036), (E - .023, z - .084)],
             ("frame", "{trim}"), left=left, right=right)
    sh.tag("gutter")
    # Fold the drip over the back lip. Water running under the first
    # course falls inside the trough, clear of the board.
    drip = [(E - .005, z + .04), (E + .023, z + .01), (E + .023, z - .012),
            (E + .026, z - .012), (E + .026, z + .011), (E - .005, z + .044)]
    sh.sweep(i, drip + drip[:1], ZINC, left=left, right=right)
    # Collars bridge the lengths, hooks return behind the fascia.
    a = max(.035, sh.past(i, False, o, o if left == "mitre" else left) + .04)
    b = sh.n[i] + min(-.035, sh.past(i, True, o, o if right == "mitre" else right) - .04)
    if x is not None:
        # Sediment collects along the invert up to the drop. Keep the bore open.
        if old(sh):
            for sign in (-1, 1):
                reach = min(.38, x if sign < 0 else sh.n[i] - x)
                if reach > .065:
                    lo, hi = sorted((x + sign * .036, x + sign * reach))
                    band(sh, i, lo, hi, arc(.059)[5:8] + arc(.056)[5:8][::-1], ("gutter", "iron #56473b"))
        # Split the saddle round the open neck. Neither lip closes the slot.
        for sign in (-1, 1):
            u = x + sign * .081
            band(sh, i, u - .008, u + .008, arc(.071) + arc(.061)[::-1], look)
        for lo, hi in ((0, 5), (8, 13)):
            band(sh, i, x - .078, x + .078, arc(.066)[lo:hi] + arc(.061)[lo:hi][::-1], look)
    for j in range(1, math.ceil((b - a) / 3)):
        u = a + 3 * j
        if u < b and (x is None or abs(x - u) > .13):
            band(sh, i, u - .035, u + .035, arc(.067) + arc(.061)[::-1], look)
    for j, u in enumerate(supports(a, b, x)):
        colour = RUST if old(sh) and sh.house.number(f"{sh.p.id}/{i}/hook{j}") < .18 else look
        band(sh, i, u - .013, u + .013, arc(.069) + arc(.062)[::-1], colour)
        band(sh, i, u - .015, u + .015, [(E, z - .078), (E + .009, z - .078), (E + .009, z + .02), (E, z + .02)], colour)
        for h in (.009, -.065):
            sh.m.tube([sh.on(i, u, -v, z + h) for v in (E + .008, E + .015)], .006, STEEL, 6, CAPS)


def tray(sh, i, prof, board, left, right):
    """Cut through the lining and soffit together. Turn the lining down into the socket."""
    x = outlet(sh, i)
    centre = (prof[-1][0] + prof[-2][0]) / 2
    r = .032
    for a, b, look in ((prof[0], prof[1], board), (prof[-2], prof[-1], ZINC)):
        if x is None:
            sh.sweep(i, [a, b], look, left=left, right=right)
            continue
        h = a[1]
        sh.sweep(i, [a, b], look, u1=x - r, left=left)
        sh.sweep(i, [a, b], look, u0=x + r, right=right)
        for v in (a, b):
            p = (centre + math.copysign(r, v[0] - centre), h)
            sh.sweep(i, [a, p] if v == a else [p, b], look, x - r, x + r)
    if x is not None:
        corners = [(x - r, centre - r), (x + r, centre - r), (x + r, centre + r), (x - r, centre + r)]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            sh.m.face([sh.on(i, u, -v, z) for (u, v), z in ((a, prof[0][1]), (b, prof[0][1]),
                       (b, prof[-1][1]), (a, prof[-1][1]))], ZINC)


def box_details(sh, c, i, E, o, z, zb):
    """Dutch timber tray with metal lining, seams and supporting blocks."""
    x = outlet(sh, i)
    c.gutter[i] = ((E + o - .05) / 2, zb)
    sh.tag("gutter")
    for j, u in enumerate(supports(.035, sh.n[i] - .035, x)):
        band(sh, i, u - .03, u + .03, [(0, zb - .14), (.043, zb - .14), (.062, zb - .119),
             (.067, zb - .09), (.092, zb - .065), (.12, zb - .052),
             (o - .085, zb - .052), (o - .085, zb - .065), (o - .058, zb - .065), (o - .046, zb - .043), (o - .046, zb), (0, zb)], ("frame", "{trim}"))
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
    m.box(-.115, .115, -y - .23, -y, 0, .005, STONE)
    m.box(-.098, .098, -y - .213, -y - .017, .005, .006, DARK)
    for j in range(-4, 5):
        u = .021 * j
        m.box(u - .006, u + .006, -y - .214, -y - .016, .006, .011, STEEL)
    sh.m.add(m, sh.on(i, x, 0, 0), sh.d[i])


# Cover widths and exposed lengths agree with the style shaders. Give each
# real tile the plain ceramic of a ridge, so the shader cannot add a second grid.
COURSES = {"tiles_flat": (.165, .10), "tiles_pan": (.20, .30), "tiles_barrel": (.23, .36),
           "tiles_concrete": (.30, .335), "tiles_interlock": (.30, .335), "slate": (.25, .21)}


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


def _palette(name, kind, care):
    colour = looks.hex_of(looks.choice("roof", name)[1]) or "#655e59"
    rgb = [int(colour[k:k + 2], 16) for k in (1, 3, 5)]
    def shade(amount):
        hex_ = "".join(f"{min(255, round(v * amount)):02x}" for v in rgb)
        return ("ridge", f"{kind} #{hex_}")
    spread = .13 if care in ("old", "run down") else .028 if care == "new" else .075
    batch = [shade(1 + i * spread / 2) for i in range(-2, 3)]
    fresh = shade(1.31)
    return batch, fresh


def _strip(op, kind, name, care, rise, gauge, variant, count):
    """Only whole tiles. Cut ends and pieces around openings stay in the house mesh."""
    if not op.close:
        return
    op.tag("tiles")
    width = COURSES[kind][0]
    wave = profile(kind)
    thin = thickness(kind)
    batch, _ = _palette(name, kind, care)
    rng = random.Random(variant)
    run = math.sqrt(max(0, 1 - rise * rise))

    def at(x, y, h):
        return x, y * run, y * rise + h / run

    for j in range(count):
        x = j * width
        y = 0 if care == "new" else rng.uniform(-.003, .003)
        high = gauge * 1.24
        l, r = x + .001, x + width - .001
        shape = [(l, y), (r, y), (r, high), (l, high)]
        _tile(op.shared, at, shape, x, y, width, gauge, wave, rng.choice(batch), thin)


PIECES = {"roof/course": _strip}


def thickness(kind):
    return .007 if kind == "slate" else .011 if kind == "tiles_flat" else .014


def courses(sh, c, f, pts, uv, u, up, normal, valleys):
    """Lay in true slope coordinates. The vertical offset preserves the plan cut at each hip."""
    name = sh.house.look(sh.p, "roof")
    kind = name.split()[0]
    if kind not in COURSES or f.kind != "slope" or normal[2] < .24 or sh.p.body == "round":
        return
    width, gauge = COURSES[kind]
    wave = profile(kind)
    thin = thickness(kind)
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
        elif (pts[j - 1], pts[j]) in c.hips:
            shape = cut(shape, a, b, .067)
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
        for i, x, _ in c.lights:
            if i == f.edge:
                start = c.E[i] * slope + 1.10
                holes.append((sh.run[i] + x, sh.run[i] + x + .78, start, start + 1.18))
        for d in sh.p.roof.dormers:
            if d["wall"] == f.edge:
                start = (c.E[f.edge] + .35 / c.tan[f.edge]) * slope
                mid = sh.run[f.edge] + d["at"]
                holes.append((mid - d["w"] / 2 - .028, mid + d["w"] / 2 + .028, start - .068,
                              start + (d["h"] + .065) / up[2]))
    sh.tag("tiles")
    rng = random.Random(sh.house.number(f"{sh.p.id}/course/{f.edge}/{f.stage}"))
    worn = old(sh)
    repair = 0 if sh.b.care == "new" else .008 if worn else .003
    batch, fresh = _palette(name, kind, sh.b.care)
    x0 = min(p[0] for p in shape)
    if f.stage == 0 and f.edge >= 0:
        c.first_tile[f.edge] = x0 - sh.run[f.edge]
    y0, last = min(p[1] for p in shape), max(p[1] for p in shape)
    count = max(1, round((last - y0) / gauge))
    gauge = (last - y0) / count
    if gauge < .03:
        return
    # A straight, unbroken run on the wall's own slope is an instance. Eight tiles
    # per piece keeps the point count down even on a school or an entire block.
    i = f.edge
    share = (i >= 0 and sh.p.taper == 1 and math.dist(sh.d[i], u[:2]) < 1e-6 and len(shape) <= 8)
    for j in range(count):
        y = y0 + j * gauge
        row = clip(clip(shape, 1, y - .025, False), 1, y + gauge * 1.24, True)
        if not row:
            continue
        left, right = min(a for a, _ in row), max(a for a, _ in row)
        start = x0 - (width / 2 if len(wave) == 2 and j % 2 else 0)
        k = math.floor((left - start) / width)
        while k < math.ceil((right - start) / width):
            x = start + k * width
            if share and j and j + 1 < count:
                # A rectangle lies within a convex face if its least favourable
                # corner is on the inside of every edge. For a concavity the
                # test is conservative and the tiles there are clipped below.
                for size in (8, 4):
                    end = x + size * width
                    if end > right or any(h[0] < end and h[1] > x and h[2] < y + gauge * 1.24 and h[3] > y - .005 for h in holes):
                        continue
                    if all((b - a) * ((y - .005 if b > a else y + gauge * 1.24) - v)
                           >= (w - v) * ((end if w > v else x) - a)
                           for (a, v), (b, w) in zip(shape, shape[1:] + shape[:1])):
                        px, py, pz = at(x, y, 0)
                        a, b = sh.edges[i][0]
                        sh.house.one(sh, i, "roof/course", kind, name, sh.b.care, round(up[2], 7), round(gauge, 7),
                                     rng.randrange(16), size, x=x - sh.run[i], z=pz,
                                     y=(a - px) * sh.out[i][0] + (b - py) * sh.out[i][1], slot=sh.p.id)
                        k += size
                        break
                else:
                    size = 0
                if size:
                    continue
            k += 1
            chance = rng.random()
            slip = .020 if worn and chance < .004 else rng.uniform(-.003, .003) if sh.b.care != "new" else 0
            toe = y - slip
            tile = clip(clip(clip(row, 1, toe, False), 0, x + .001, False), 0, x + width - .001, True)
            if not tile:
                continue
            cross = [h for h in holes if h[0] < x + width and h[1] > x and h[2] < y + gauge * 1.24 and h[3] > toe]
            tone = fresh if .004 <= chance < .004 + repair else rng.choice(batch)
            for piece in cells(tile, cross) if cross else [tile]:
                _tile(sh.m, at, piece, x, toe, width, gauge, wave,
                      tone, thin)


def ridge_spans(sh, p, q):
    """Clip the ridge centreline to the exposed runs between chimney aprons."""
    gaps = []
    for x, y, w, d, _ in sh.p.roof.chimneys:
        lo, hi = 0., 1.
        for a, b, mid, half in ((p[0], q[0], x, w / 2), (p[1], q[1], y, d / 2)):
            half += .13 if p[2] != q[2] else .045  # allow for the width of a diagonal hip
            if abs(a - b) < 1e-8:
                if abs(a - mid) > half:
                    hi = -1.
                continue
            t0, t1 = sorted(((mid - half - a) / (b - a), (mid + half - a) / (b - a)))
            lo, hi = max(lo, t0), min(hi, t1)
        if hi > lo:
            gaps.append((lo, hi))
    for a, b in free(0, 1, gaps):
        if (b - a) * math.dist(p, q) > .05:
            yield [tuple(x + t * (y - x) for x, y in zip(p, q)) for t in (a, b)]


def flashing(sh, c, corners, slot):
    """Fold into horizontal bed joints. Sample along each side so a stack straddling a ridge has two aprons."""
    sh.tag("flashing", slot)
    m = sh.m
    for a, b in zip(corners, corners[1:] + corners[:1]):
        length = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length

        def point(u, v, h):
            return a[0] + dx * u + dy * v, a[1] + dy * u - dx * v, h

        def level(u, v):
            return c.z(*point(u, v, 0)[:2])

        n = max(2, math.ceil(length / .14))
        for j in range(n):
            l, r = length * j / n, length * (j + 1) / n
            za, zb = level(l, 0), level(r, 0)
            if za is None or zb is None:
                continue
            hi = sh.eaves + .075 * math.ceil((max(za, zb) - sh.eaves + .17) / .075)
            offset = .007 + (j % 2) * .002
            first, last = l - .010, r + .010
            # Close the cut ends of each stepped return. The lead runs back
            # into the joint even where the next step finishes lower.
            for u, z, flip in ((first, za, False), (last, zb, True)):
                side = [point(u, offset, z + .015), point(u, offset, hi),
                        point(u, -.002, hi), point(u, -.002, z + .015)]
                m.face(side if flip else side[::-1], ZINC)
            m.face([point(first, offset, za + .015), point(last, offset, zb + .015),
                    point(last, offset, hi), point(first, offset, hi)], ZINC)
            m.face([point(first, offset, hi), point(last, offset, hi), point(last, -.015, hi), point(first, -.015, hi)], ZINC)
            # Turn down over the tiles. Flare the two end pieces across the corners.
            rim = []
            for u, z in ((l, za), (r, zb)):
                v = -.13 if u == 0 else length + .13 if u == length else u
                toe = level(v, .13)
                rim.append([point(u, .003, z + .119), point(v, .13, (toe if toe is not None else z) + .088),
                            point(v, .13, (toe if toe is not None else z) - .003)])
            for k in range(2):
                m.face([rim[0][k], rim[0][k + 1], rim[1][k + 1], rim[1][k]], ZINC)


def pots(sh, slot, x0, x1, y0, y1, z, word, brick):
    """Flaunching, hollow flues and a ventilated rain cap. UK stacks keep their tall, varied pots."""
    m = sh.m
    w, d = x1 - x0, y1 - y0
    tall = word in ("pots", "tall_pots")
    if word in ("band", "tall_pots"):
        for t, lo, hi in ((.025, -.37, -.29), (.024, -.16, -.08), (.049, -.08, 0)):
            m.box(x0 - t, x1 + t, y0 - t, y1 + t, z + lo, z + hi, brick)
    m.box(x0 - .033, x1 + .033, y0 - .033, y1 + .033, z, z + .052, STONE)
    m.box(x0 - .047, x1 + .047, y0 - .047, y1 + .047, z + .052, z + .075, STONE)
    sh.tag("pot", slot)
    n = max(1, round(max(w, d) / .32))
    r = min(.105, .35 * min(w, d, max(w, d) / n))
    for j in range(n):
        seed = sh.house.number(f"{slot}/pot{j}")
        t = (j + .5) / n
        x, y = x0 + w * (t if w >= d else .5), y0 + d * (t if w < d else .5)
        g = z + .075
        top = g + (.39 + .19 * seed if tall else .19 + .06 * seed)
        clay = ("ridge", "tiles_flat orange" if seed < .75 else "tiles_flat yellow")
        m.lathe([(1.31*r, g), (1.21*r, g + .026), (r, g + .051)], STONE, (x, y), 16, caps=(False, False))
        m.lathe([(1.05*r, g + .039), (1.014*r, g + .069), (.84*r, top - .072), (1.04*r, top - .054),
                 (1.04*r, top - .038), (.96*r, top - .029), (.96*r, top - .012), (1.05*r, top),
                 (.77*r, top)], clay, (x, y), 20, caps=(False, False))
        m.lathe([(.77*r, top), (.73*r, top - .10), (0, top - .10)], DARK, (x, y), 20, caps=(False, False))
        if old(sh):
            m.lathe([(1.053*r, top - .008), (1.06*r, top + .002), (.76*r, top + .002)], STEEL, (x, y), 20, caps=(False, False))
        if j == 0 and (tall or seed > .6):
            m.lathe([(1.06*r, top - .043), (1.08*r, top - .024)], STEEL, (x, y), 20, caps=(False, False))
            for sign in (-1, 1):
                u = x + sign * .98*r
                m.box(u - .008, u + .008, y - .014, y + .014, top - .037, top + .096, STEEL)
            m.lathe([(1.31*r, top + .073), (1.31*r, top + .088), (1.15*r, top + .10),
                     (.24*r, top + .147)], STEEL, (x, y), 20, caps=CAPS)


def dormer(sh, c, i, x0, x1, y, top, front, over, slot):
    """A sill tray tucked under the frame and a turned edge on the brow."""
    sh.tag("flashing", slot)
    t = c.tan[i]
    m = sh.m
    a = sh.eaves + y * t + c.lift
    # Dress the foot of the apron to the pans. The rise above the roof
    # is vertical here, while tile relief is measured normal to the slope.
    slope = math.hypot(1, t)
    kind = sh.house.look(sh.p, "roof").split()[0]
    width = COURSES.get(kind, (.2, .3))[0]
    wave = profile(kind)
    crest = (max(h for _, h in wave) + .052) * slope
    f = y - .155
    left, right = x0 - .09, x1 + .09
    rows = []
    origin = c.first_tile.get(i, 0)
    for j in range(math.floor((left - origin) / width), math.ceil((right - origin) / width)):
        for u, h in wave[:-1]:
            x = origin + (j + u) * width
            if left < x < right:
                rows.append((x, h))
    lip = []
    for x, h in [(left, wave[0][1]), *rows, (right, wave[-1][1])]:
        z = a - .155 * t + (h + .048) * slope
        lip.append([sh.on(i, x, f, z - .04 * slope), sh.on(i, x, f, z),
                    sh.on(i, x, y - .045, a - .045 * t + crest), sh.on(i, x, y, a + crest)])
    for p, q in zip(lip, lip[1:]):
        for k in range(3):
            m.face([p[k], q[k], q[k+1], p[k+1]], ZINC)
    # Fold the lead into the sill, including the two outside corners.
    m.face([sh.on(i, x, v, h) for x, v, h in ((left, y, a + crest), (right, y, a + crest),
            (right, y + .009, a + crest + .024), (left, y + .009, a + crest + .024))], ZINC)
    for x, sign in ((x0, -1), (x1, 1)):
        far = max(y + .01, y + (top - a - .04) / t)
        strip = [(x, crest + .024), (x + .012 * sign, crest + .024), (x + .012 * sign, crest),
                 (x + .09 * sign, crest), (x + .09 * sign, .003)]
        for p, q in zip(strip, strip[1:]):
            pts = [sh.on(i, u, v, a + (v - y) * t + h) for (u, h), v in ((p, y), (q, y), (q, far), (p, far))]
            m.face(pts if sign > 0 else pts[::-1], ZINC)
    for p, q in zip(over, over[1:]):
        path = [sh.on(i, x, front, h) for x, h in (p, q)]
        m.tube(path, .015, ZINC, 8, CAPS)


def roof_lights(sh, c, seed):
    """Use the same bays as life.on_slope, keeping the side channels clear of a hip."""
    from .life import _best_slope, _spot, _taken
    for f in _best_slope(sh, c, seed):
        i = f.edge
        positions = []
        for j in range(1, 6):
            x = sh.n[i] * ((j * .37 + seed) % 1)
            if x < .5 or x + .78 > sh.n[i] - .5 or _taken(sh, i, x, x + .78):
                continue
            if _spot(sh, c, i, x - .09, x + .87, .96, 2.42) and all(abs(x - p) > .98 for p in positions):
                positions.append(x)
            if len(positions) > int(seed * 10) % 2:
                break
        if positions:
            return [(i, x, seed) for x in positions]
    return []


def roof_light(sh, c, i, x, seed):
    """Kerb, glazing recess, side channels and roller shutter, in the frame of the roof."""
    from .life import _spot
    sh.tag("roof window", f"{sh.p.id}/roof window")
    m = sh.m

    def panel(a, b, low, high, z, t, look):
        base, lid = [_spot(sh, c, i, x + a, x + b, 1.10 + low, 1.10 + high, h) for h in (z, z + t)]
        if base and lid:
            m.face(lid, look)
            m.face(base[::-1], look)
            for k in range(4):
                m.face([base[k - 1], base[k], lid[k], lid[k - 1]], look)

    # Head and side flanges slip under the adjacent courses.
    panel(-.085, .865, 0, 1.26, .005, .006, ZINC)
    for a in (-.03, .78):
        panel(a, a + .03, -.018, 1.184, .011, .062, ZINC)
    panel(-.055, .835, -.14, .01, .069, .006, ZINC)
    panel(-.055, .835, -.143, -.14, .008, .067, ZINC)
    panel(0, .78, 0, 1.18, -.005, .103, STEEL)
    panel(.048, .732, .048, 1.132, .098, .011, DARK)
    q = _spot(sh, c, i, x + .07, x + .71, 1.17, 2.21, .113)
    uv = [(0, 0), (.64, 0), (.64, 1.04), (0, 1.04)]
    if q:
        m.face(q, ("glass", sh.house.use), uv, pane=uv, window=(.64, 1.04, seed))
    for a in (0, .715):
        panel(a, a + .065, .002, 1.178, .098, .049, STEEL)
        panel(a + .014, a + .051, .012, 1.17, .147, .009, ZINC)
    for h in (0, 1.115):
        panel(.065, .715, h, h + .065, .098, .045, STEEL)
    panel(-.012, .792, 1.104, 1.243, .145, .092, STEEL)
    panel(-.014, .794, 1.093, 1.246, .229, .013, ZINC)
    amount = sh.house.number(f"{sh.p.id}/blind/{i}/{x:.2f}")
    for j in range(int(18 * amount ** 2) + 5):
        h = 1.104 - (j + 1) * .043
        panel(.064, .716, h, h + .041, .133, .010, ZINC)


def guard(sh, c, i):
    """Two rails on hooked feet. Only use slopes with space above the eaves."""
    from .life import _spot
    a, b = .75, sh.n[i] - .75
    if b - a < 1 or not _spot(sh, c, i, a, b, .34, .54):
        return
    sh.tag("rail", sh.p.id)
    t = c.tan[i]
    s = math.hypot(1, t)

    def at(x, u, h):
        return sh.on(i, x, (u - t * h) / s, sh.eaves + c.lift + (u * t + h) / s)
    for h in (.145, .245):
        sh.m.tube([at(x, .41, h) for x in (a, b)], .014, STEEL, 10, CAPS)
    n = math.ceil((b - a) / .8)
    for j in range(n + 1):
        x = a + .055 + (b - a - .11) * j / n
        sh.m.tube([at(x, .51, .0), at(x, .51, .092), at(x, .41, .113), at(x, .41, .258)], .019, STEEL, 4, CAPS)


def aerial(sh, c, seed):
    """A boot sealed to the ridge, coax from the feed box to a gland with a drip loop."""
    from .. import building_shape as S
    top = max((q for f in c.faces for q in f.points), key=lambda q: q[2])
    far = max((q for f in c.faces for q in f.points if q[2] > top[2] - .01), key=lambda q: math.dist(q, top))
    dx, dy = far[0] - top[0], far[1] - top[1]
    for k in (.3 + .4 * seed, .5, .25, .75, .1, .9):
        x, y = top[0] + dx * k, top[1] + dy * k
        if S.inside_shape((x, y), sh.p.outline, sh.p.yards) and not any(
                abs(x - a) < w / 2 + .3 and abs(y - b) < d / 2 + .3 for a, b, w, d, _ in sh.p.roof.chimneys):
            break
    else:
        return
    z = c.z(x, y)
    if z is None:
        return
    sh.tag("antenna", f"{sh.p.id}/antenna")
    m = Mesh(sh.m.tag)
    m.lathe([(.088, -.026), (.083, .158), (.05, .18), (.028, .22)], ZINC, n=14)
    m.lathe([(.018, .22), (.018, 1.59), (.014, 1.6)], ZINC, n=12)
    m.tube([(-.46, 0, 1.5), (.46, 0, 1.5)], .012, ZINC, 8, CAPS)
    for j in range(8):
        u, half = -.42 + j * .12, .26 - .012 * j
        m.box(u - .012, u + .012, -.022, .022, 1.493, 1.523, STEEL)
        m.tube([(u, -half, 1.523), (u, half, 1.523)], .005, ZINC, 6, CAPS)
    m.box(-.11, -.02, -.036, .036, 1.434, 1.50, STEEL)
    m.tube([(-.08, 0, 1.44), (-.078, 0, 1.385), (-.021, 0, 1.31), (-.031, 0, .92),
            (-.021, 0, .68), (-.021, 0, .33), (-.052, 0, .256), (-.084, 0, .235),
            (-.103, 0, .257), (-.108, 0, .29), (-.12, 0, .28), (-.12, 0, .09)], .005, DARK, 6)
    for h in (.33, .68, 1.31):
        m.lathe([(.026, h), (.026, h + .011)], STEEL, n=10, caps=CAPS)
    m.lathe([(.022, .01), (.02, .167), (.009, .18)], STEEL, (-.12, 0), 10)
    r = math.hypot(dx, dy)
    sh.m.add(m, (x, y, z), (dx / r, dy / r) if r > .1 else (1, 0))


def fittings(sh, c):
    """Handle only roof items in this drawing's work list. Other wall and plot items remain with life."""
    from . import life
    remaining = []
    for t in sh.house.things.get(sh.p.id, ()):
        if t.what == "roof window":
            for light in c.lights:
                roof_light(sh, c, *light)
        elif t.what == "antenna":
            aerial(sh, c, t.number)
        elif t.what == "solar":
            # Lift the existing array clear of the crowns and support each panel at four corners.
            from copy import copy
            stand = copy(c)
            stand.lift += .117
            start, face = len(sh.m.V), len(sh.m.N)
            life.on_slope(sh, stand, t)
            for k in range(face, len(sh.m.N)):
                end = start + sh.m.N[k]
                if sh.m.looks[sh.m.look[k]] == ("panel", "solar"):
                    for x, y, z in sh.m.V[start:end]:
                        sh.m.tube([(x, y, z - .19), (x, y, z - .017)], .016, STEEL, 6, CAPS)
                start = end
        else:
            remaining.append(t)
    sh.house.things[sh.p.id] = remaining
    if not sh.house.owns("snow_guard") and sh.house.number(f"{sh.p.id}/snow") < .23 and sh.p.body == "walls" and not sh.p.roof.dormers:
        for i in c.gutter_edges:
            if .56 <= c.tan[i] <= 1.4:
                guard(sh, c, i)
