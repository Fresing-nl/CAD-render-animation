"""Study 0755 prototype: plain 2D geometry for building outlines (no Blender, no library).

Outlines are lists of (x, y) in metres, counter-clockwise, without the first point repeated. Holes (inner yards) are
clockwise. Everything here is whole-number-free float maths that gives the same answer on every PC.
"""

from __future__ import annotations

import math

EPS = 1e-9


def area(poly) -> float:
    a = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return a / 2.0


def ccw(poly):
    return list(poly) if area(poly) > 0 else list(reversed(poly))


def cw(poly):
    return list(poly) if area(poly) < 0 else list(reversed(poly))


def clean(poly, tol=0.02):
    """Drop repeated points and points on a straight line (within tol metres)."""
    pts = [tuple(map(float, p)) for p in poly]
    changed = True
    while changed and len(pts) > 3:
        changed = False
        n = len(pts)
        for i in range(n):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
            if math.dist(a, b) < tol:
                del pts[i]
                changed = True
                break
            # distance of b from line a-c
            L = math.dist(a, c)
            if L > EPS:
                d = abs((c[0] - a[0]) * (a[1] - b[1]) - (a[0] - b[0]) * (c[1] - a[1])) / L
                if d < tol and min(a[0], c[0]) - tol <= b[0] <= max(a[0], c[0]) + tol \
                        and min(a[1], c[1]) - tol <= b[1] <= max(a[1], c[1]) + tol:
                    del pts[i]
                    changed = True
                    break
    return pts


def edges(poly):
    n = len(poly)
    return [(poly[i], poly[(i + 1) % n]) for i in range(n)]


def length(e) -> float:
    return math.dist(e[0], e[1])


def direction(e):
    (x0, y0), (x1, y1) = e
    L = math.hypot(x1 - x0, y1 - y0) or 1.0
    return ((x1 - x0) / L, (y1 - y0) / L)


def outward(e):
    """The outward normal of an edge of a ccw outline (right-hand side)."""
    dx, dy = direction(e)
    return (dy, -dx)


def inside(pt, poly) -> bool:
    x, y = pt
    c = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y):
            xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            if x < xi:
                c = not c
    return c


def inside_shape(pt, outline, holes=()) -> bool:
    return inside(pt, outline) and not any(inside(pt, h) for h in holes)


def _seg_cross(a, b, c, d) -> bool:
    def o(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-12 else (1 if v > 0 else -1)
    o1, o2, o3, o4 = o(a, b, c), o(a, b, d), o(c, d, a), o(c, d, b)
    return o1 * o2 < 0 and o3 * o4 < 0


def self_crossing(poly) -> bool:
    es = edges(poly)
    n = len(es)
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _seg_cross(es[i][0], es[i][1], es[j][0], es[j][1]):
                return True
    return False


def bbox(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def orthogonal(poly, tol_deg=2.0) -> bool:
    """Every edge along x or y (within tol degrees)."""
    for e in edges(poly):
        dx, dy = direction(e)
        a = math.degrees(math.atan2(abs(dy), abs(dx)))
        if not (a < tol_deg or a > 90 - tol_deg):
            return False
    return True


def main_angle(poly) -> float:
    """The direction (radians, 0 … pi/2) most of the outline's length runs along – the frame a building is drawn in.
    The bin with most length (0.5° bins, a bin's neighbours within 2° counted with it), then the length-weighted mean of
    the edges within 3° of it – exact, not rounded (a building at 17.2° stays at 17.2°; study 0755's breaker)."""
    rows = []
    for e in edges(poly):
        dx, dy = direction(e)
        rows.append((math.degrees(math.atan2(dy, dx)) % 90.0, length(e)))

    def near(a, b, tol):
        d = abs(a - b) % 90.0
        return min(d, 90.0 - d) <= tol
    best = max((k / 2 for k in range(180)), key=lambda k: sum(L for a, L in rows if near(a, k, 2.0)))
    # the mean of the angles near it, unwrapped round ``best``
    num = den = 0.0
    for a, L in rows:
        if near(a, best, 3.0):
            d = (a - best + 45.0) % 90.0 - 45.0
            num += d * L
            den += L
    ang = (best + (num / den if den else 0.0)) % 90.0
    return math.radians(ang)


def rotate(poly, ang, about=(0.0, 0.0)):
    c, s = math.cos(ang), math.sin(ang)
    ox, oy = about
    return [((x - ox) * c - (y - oy) * s + ox, (x - ox) * s + (y - oy) * c + oy) for x, y in poly]


def squared(poly, ang, tol_deg: float = 3.0):
    """The outline turned into its own frame and snapped square: an edge within ``tol_deg`` of an axis gets both its
    ends on one line (the mean), so a map outline drawn a little off square becomes right-angled."""
    p = rotate(poly, -ang)
    n = len(p)
    kind = []
    for i in range(n):
        (ax, ay), (bx, by) = p[i], p[(i + 1) % n]
        a = math.degrees(math.atan2(by - ay, bx - ax)) % 180.0
        kind.append("h" if min(a, 180.0 - a) <= tol_deg else "v" if abs(a - 90.0) <= tol_deg else "")
    out = []
    for i in range(n):
        x, y = p[i]
        for e in (i - 1, i):        # the edge before and the edge after this corner
            e %= n
            (ax, ay), (bx, by) = p[e], p[(e + 1) % n]
            if kind[e] == "h":
                y = (ay + by) / 2
            elif kind[e] == "v":
                x = (ax + bx) / 2
        out.append((round(x, 3), round(y, 3)))
    return clean(out)


# ----------------------------------------------------------------------------------------------------- rectangles

def rectangles(outline, holes=()):
    """An orthogonal outline (with orthogonal holes) cut into rectangles, few and large: the grid of its own x and y
    coordinates, cells inside merged row by row and then down. Gives [(x0, y0, x1, y1), …], biggest first."""
    xs = sorted({round(p[0], 4) for p in outline} | {round(p[0], 4) for h in holes for p in h})
    ys = sorted({round(p[1], 4) for p in outline} | {round(p[1], 4) for h in holes for p in h})
    nx, ny = len(xs) - 1, len(ys) - 1
    cell = [[inside_shape(((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2), outline, holes)
             for j in range(ny)] for i in range(nx)]
    used = [[False] * ny for _ in range(nx)]
    out = []
    while True:
        # the free cell whose maximal rectangle is the largest
        best = None
        for i in range(nx):
            for j in range(ny):
                if not cell[i][j] or used[i][j]:
                    continue
                # grow in x first
                i1 = i
                while i1 + 1 < nx and cell[i1 + 1][j] and not used[i1 + 1][j]:
                    i1 += 1
                j1 = j
                while j1 + 1 < ny and all(cell[k][j1 + 1] and not used[k][j1 + 1] for k in range(i, i1 + 1)):
                    j1 += 1
                a1 = (xs[i1 + 1] - xs[i]) * (ys[j1 + 1] - ys[j])
                # grow in y first
                j2 = j
                while j2 + 1 < ny and cell[i][j2 + 1] and not used[i][j2 + 1]:
                    j2 += 1
                i2 = i
                while i2 + 1 < nx and all(cell[i2 + 1][k] and not used[i2 + 1][k] for k in range(j, j2 + 1)):
                    i2 += 1
                a2 = (xs[i2 + 1] - xs[i]) * (ys[j2 + 1] - ys[j])
                cand = (a1, i, j, i1, j1) if a1 >= a2 else (a2, i, j, i2, j2)
                if best is None or cand[0] > best[0] + 1e-9:
                    best = cand
        if best is None:
            break
        _a, i0, j0, i1, j1 = best
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                used[i][j] = True
        out.append((xs[i0], ys[j0], xs[i1 + 1], ys[j1 + 1]))
    return out


def hull(points):
    pts = sorted(set(map(tuple, points)))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def min_width(points) -> float:
    """The least distance between two parallel lines that hold every point (rotating calipers over the hull)."""
    h = hull(points)
    if len(h) < 3:
        return 0.0
    best = float("inf")
    for e in edges(h):
        nx, ny = -direction(e)[1], direction(e)[0]
        best = min(best, max(abs((p[0] - e[0][0]) * nx + (p[1] - e[0][1]) * ny) for p in h))
    return best


def narrowest(outline, holes=()) -> float:
    """The narrowest width of the building. Orthogonal: every piece of the rectangle cut grown as far as the building
    goes (a step or a notch is no narrow wing; a light well does not make a block narrow), its smaller side. Other
    shapes: a right-angled outline at an angle is read in its own frame; else the smaller of the hull's least width and 4 x area / perimeter (a thin strip at any angle reads thin)."""
    if not orthogonal(outline):
        ang = main_angle(outline)
        turned = rotate(outline, -ang)
        if orthogonal(turned, 0.5):         # a right-angled outline at an angle: read it in its own frame (breaker 2)
            return narrowest(turned, [rotate(h, -ang) for h in holes])
        a = abs(area(outline)) - sum(abs(area(h)) for h in holes)
        return min(min_width(outline), 4 * a / max(1e-9, perimeter(outline)))
    xs = sorted({round(p[0], 4) for p in outline} | {round(p[0], 4) for h in holes for p in h})
    ys = sorted({round(p[1], 4) for p in outline} | {round(p[1], 4) for h in holes for p in h})
    nx, ny = len(xs) - 1, len(ys) - 1
    cell = [[inside_shape(((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2), outline, holes)
             for j in range(ny)] for i in range(nx)]

    def full(i0, j0, i1, j1):
        return all(cell[i][j] for i in range(i0, i1 + 1) for j in range(j0, j1 + 1))
    wid = {}
    for i in range(nx):
        for j in range(ny):
            if not cell[i][j]:
                continue
            # the widest piece through this cell: grow across first, then along, both ways round; keep the larger
            # smaller side
            widest = 0.0
            for first in ("x", "y"):
                i0 = i1 = i
                j0 = j1 = j
                for axis in (first, "y" if first == "x" else "x"):
                    grow = True
                    while grow:
                        grow = False
                        if axis == "x":
                            if i0 > 0 and full(i0 - 1, j0, i0 - 1, j1):
                                i0 -= 1
                                grow = True
                            if i1 < nx - 1 and full(i1 + 1, j0, i1 + 1, j1):
                                i1 += 1
                                grow = True
                        else:
                            if j0 > 0 and full(i0, j0 - 1, i1, j0 - 1):
                                j0 -= 1
                                grow = True
                            if j1 < ny - 1 and full(i0, j1 + 1, i1, j1 + 1):
                                j1 += 1
                                grow = True
                widest = max(widest, min(xs[i1 + 1] - xs[i0], ys[j1 + 1] - ys[j0]))
            wid[i, j] = widest
    # a cell less than 1 m deep towards a wider neighbour is a jog in that neighbour's wall (a 0.4 m step); a cell
    # that runs on further than 1 m away from its neighbour is a wing, however thin (breaker rounds 1 and 2)
    best = float("inf")
    for (i, j), w in wid.items():
        for (a, b), deep in (((i - 1, j), xs[i + 1] - xs[i]), ((i + 1, j), xs[i + 1] - xs[i]),
                             ((i, j - 1), ys[j + 1] - ys[j]), ((i, j + 1), ys[j + 1] - ys[j])):
            if deep < 1.0 and (a, b) in wid:
                w = max(w, wid[a, b])
        best = min(best, w)
    return best if best < float("inf") else 0.0


def perimeter(poly) -> float:
    return sum(length(e) for e in edges(poly))


# ----------------------------------------------------------------------------------------------------- triangles

def triangulate(outline, holes=()):
    """Ear clipping; holes are joined to the outline by a bridge first. Returns triangles as index triples into the
    returned point list."""
    pts = list(ccw(outline))
    for h in sorted((cw(h) for h in holes), key=lambda h: -max(p[0] for p in h)):
        pts = _bridge(pts, h)
    idx = list(range(len(pts)))
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        n = len(idx)
        for k in range(n):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % n]
            a, b, c = pts[i0], pts[i1], pts[i2]
            cr = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cr <= 1e-12:
                continue
            ok = True
            for m in idx:
                if m in (i0, i1, i2):
                    continue
                p = pts[m]
                if p in (a, b, c):
                    continue
                if _in_tri(p, a, b, c):
                    ok = False
                    break
            if ok:
                tris.append((i0, i1, i2))
                del idx[k]
                break
        else:
            break   # no ear found: a broken outline; give what we have
    if len(idx) == 3:
        tris.append(tuple(idx))
    return pts, tris


def _in_tri(p, a, b, c):
    def s(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = s(p, a, b), s(p, b, c), s(p, c, a)
    neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    return not (neg and pos)


def _bridge(pts, hole):
    # the hole's right-most point, joined to the nearest outline point it can see to its right
    hi = max(range(len(hole)), key=lambda i: hole[i][0])
    hp = hole[hi]
    best, bd = None, 1e18
    for i, p in enumerate(pts):
        if p[0] < hp[0] - 1e-9:
            continue
        d = math.dist(p, hp)
        if d < bd and not any(_seg_cross(hp, p, pts[j], pts[(j + 1) % len(pts)]) for j in range(len(pts))):
            bd, best = d, i
    if best is None:
        best = min(range(len(pts)), key=lambda i: math.dist(pts[i], hp))
    h = hole[hi:] + hole[:hi]
    return pts[:best + 1] + h + [h[0], pts[best]] + pts[best + 1:]
