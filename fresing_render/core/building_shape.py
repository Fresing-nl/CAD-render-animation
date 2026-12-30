"""Plain 2D geometry of a building's outline (task 1018a, from study 0755's prototype). Pure Python, no library: small
polygons are quicker this way than through numpy, and the answer is the same on every PC.

An outline is a list of (x, y) in metres, counter-clockwise, without the first point repeated; a yard is clockwise, so
the building is always on the left of every edge.
"""

from __future__ import annotations

import math

EPS = 1e-9


def area(p) -> float:
    a, (x0, y0) = 0.0, p[-1]
    for x1, y1 in p:
        a += x0 * y1 - x1 * y0
        x0, y0 = x1, y1
    return a / 2.0


def ccw(p) -> list:
    return list(p) if area(p) > 0 else list(reversed(p))


def cw(p) -> list:
    return list(p) if area(p) < 0 else list(reversed(p))


def edges(p) -> list:
    n = len(p)
    return [(p[i], p[(i + 1) % n]) for i in range(n)]


def length(e) -> float:
    return math.dist(e[0], e[1])


def direction(e) -> tuple:
    (x0, y0), (x1, y1) = e
    n = math.hypot(x1 - x0, y1 - y0) or 1.0
    return (x1 - x0) / n, (y1 - y0) / n


def outward(e) -> tuple:
    dx, dy = direction(e)
    return dy, -dx


def bbox(p) -> tuple:
    xs, ys = [q[0] for q in p], [q[1] for q in p]
    return min(xs), min(ys), max(xs), max(ys)


def centre(p) -> tuple:
    """The centre of the area (of a shape without area: of its corners)."""
    a = area(p)
    if abs(a) < 1e-9:
        return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    ox, oy = p[0]                       # near the shape: map coordinates are hundreds of thousands of metres
    cx = cy = 0.0
    for (x0, y0), (x1, y1) in edges(p):
        k = (x0 - ox) * (y1 - oy) - (x1 - ox) * (y0 - oy)
        cx += (x0 + x1 - 2 * ox) * k
        cy += (y0 + y1 - 2 * oy) * k
    return ox + cx / (6 * a), oy + cy / (6 * a)


def clean(p, tol: float = 0.02) -> list:
    """Without repeated corners and corners on a straight wall."""
    pts = [(float(q[0]), float(q[1])) for q in p]
    again = True
    while again and len(pts) > 3:
        again = False
        n = len(pts)
        for i in range(n):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
            if math.dist(a, b) < tol:
                del pts[i]
                again = True
                break
            ac = math.dist(a, c)
            if ac < tol:                # out and back again: a spike
                del pts[i]
                again = True
                break
            ux, uy = (c[0] - a[0]) / ac, (c[1] - a[1]) / ac
            off = abs((b[0] - a[0]) * uy - (b[1] - a[1]) * ux)
            along = (b[0] - a[0]) * ux + (b[1] - a[1]) * uy
            if off < tol and -tol <= along <= ac + tol:
                del pts[i]
                again = True
                break
    return pts


def inside(q, p) -> bool:
    x, y = q
    c = False
    x0, y0 = p[-1]
    for x1, y1 in p:
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
        x0, y0 = x1, y1
    return c


def inside_shape(q, outline, yards=()) -> bool:
    return inside(q, outline) and not any(inside(q, h) for h in yards)


def to_edge(q, a, b) -> tuple:
    """(distance, the nearest point on a-b)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (dx * dx + dy * dy or 1e-12)))
    w = (a[0] + t * dx, a[1] + t * dy)
    return math.dist(q, w), w


def to_ring(q, p) -> float:
    return min(to_edge(q, a, b)[0] for a, b in edges(p))


def _side(a, b, c) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def cross(a, b, c, d, tol: float = 1e-9) -> bool:
    """The two pieces cross in their insides (touching is no crossing)."""
    s1, s2, s3, s4 = _side(a, b, c), _side(a, b, d), _side(c, d, a), _side(c, d, b)
    return ((s1 > tol and s2 < -tol) or (s1 < -tol and s2 > tol)) \
        and ((s3 > tol and s4 < -tol) or (s3 < -tol and s4 > tol))


def self_crossing(p) -> bool:
    """Crosses itself, or runs over itself: a corner on another wall."""
    es = edges(p)
    n = len(es)
    for i in range(n):
        for j in range(i + 1, n):
            if j - i in (1, n - 1):
                continue
            if cross(*es[i], *es[j]) or to_edge(es[i][0], *es[j])[0] < 1e-6 or to_edge(es[j][0], *es[i])[0] < 1e-6:
                return True
    return False


def overlap(a, b, slack: float = 0.05) -> bool:
    """The two outlines share ground (more than ``slack`` metres deep; a shared wall is none)."""
    ax0, ay0, ax1, ay1 = bbox(a)
    bx0, by0, bx1, by1 = bbox(b)
    if ax1 <= bx0 + slack or bx1 <= ax0 + slack or ay1 <= by0 + slack or by1 <= ay0 + slack:
        return False
    for p, q in ((a, b), (b, a)):
        for e in edges(p):
            n = max(1, min(40, int(length(e) / 1.0)))
            nx, ny = outward(e)
            for k in range(n):          # points just inside each wall of the one: in the other?
                t = (k + 0.5) / n
                w = (e[0][0] + (e[1][0] - e[0][0]) * t - nx * slack, e[0][1] + (e[1][1] - e[0][1]) * t - ny * slack)
                if inside(w, q) and to_ring(w, q) > slack / 2 and inside(w, p):
                    return True
    return False


def rotate(p, ang: float, about=(0.0, 0.0)) -> list:
    c, s = math.cos(ang), math.sin(ang)
    ox, oy = about
    return [((x - ox) * c - (y - oy) * s + ox, (x - ox) * s + (y - oy) * c + oy) for x, y in p]


def orthogonal(p, tol_deg: float = 1.0) -> bool:
    t = math.sin(math.radians(tol_deg))
    return all(min(abs(dx), abs(dy)) < t for dx, dy in map(direction, edges(p)))


def main_angle(p) -> float:
    """The direction (radians, 0 … pi/2) most of the walls run along or across – exact, not rounded."""
    rows = [(math.degrees(math.atan2(d[1], d[0])) % 90.0, length(e)) for e in edges(p) for d in (direction(e),)]

    def off(a, b):
        return (a - b + 45.0) % 90.0 - 45.0
    best = max((a for a, _n in rows), key=lambda k: round(sum(n for a, n in rows if abs(off(a, k)) <= 2.0), 6))
    near = [(off(a, best), n) for a, n in rows if abs(off(a, best)) <= 3.0]
    ang = (best + sum(d * n for d, n in near) / sum(n for _d, n in near)) % 90.0
    return math.radians(ang)


def squared(p, ang: float, tol_deg: float = 3.0) -> list:
    """The outline turned into its own frame, every wall within ``tol_deg`` of an axis put exactly on it."""
    q = rotate(p, -ang, p[0])
    n = len(q)
    kind = []
    for a, b in edges(q):
        w = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180.0
        kind.append("h" if min(w, 180.0 - w) <= tol_deg else "v" if abs(w - 90.0) <= tol_deg else "")
    out = []
    for i in range(n):
        x, y = q[i]
        for e in (i - 1, i):
            a, b = q[e], q[(e + 1) % n]
            if kind[e] == "h":
                y = (a[1] + b[1]) / 2
            elif kind[e] == "v":
                x = (a[0] + b[0]) / 2
        out.append((round(x, 3) + 0.0, round(y, 3) + 0.0))
    return clean(out)


def rectangles(outline, yards=()) -> list:
    """A right-angled outline cut into few, large rectangles [(x0, y0, x1, y1)], the biggest first."""
    pts = list(outline) + [q for h in yards for q in h]
    xs = sorted({round(q[0], 3) for q in pts})
    ys = sorted({round(q[1], 3) for q in pts})
    nx, ny = len(xs) - 1, len(ys) - 1
    free = {(i, j) for i in range(nx) for j in range(ny)
            if inside_shape(((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2), outline, yards)}
    out = []
    while free:
        best = None
        for i, j in sorted(free):
            for first in (0, 1):
                a, b = i, j
                for ax in (first, 1 - first):
                    if ax == 0:
                        while all((a + 1, k) in free for k in range(j, b + 1)):
                            a += 1
                    else:
                        while all((k, b + 1) in free for k in range(i, a + 1)):
                            b += 1
                size = (xs[a + 1] - xs[i]) * (ys[b + 1] - ys[j])
                if best is None or size > best[0] + 1e-9:
                    best = (size, i, j, a, b)
        _s, i, j, a, b = best
        free -= {(k, m) for k in range(i, a + 1) for m in range(j, b + 1)}
        out.append((xs[i], ys[j], xs[a + 1], ys[b + 1]))
    return out


def rect(x0: float, y0: float, x1: float, y1: float) -> list:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def ring(cx: float, cy: float, r: float, n: int = 16) -> list:
    return [(cx + r * math.cos(2 * math.pi * (k + 0.5) / n), cy + r * math.sin(2 * math.pi * (k + 0.5) / n))
            for k in range(n)]


def through(q, d, outline, yards=()) -> tuple:
    """How far the building goes from ``q`` in the direction ``d`` and in the opposite one."""
    ahead = back = float("inf")
    for p in (outline, *yards):
        for a, b in edges(p):
            ex, ey = b[0] - a[0], b[1] - a[1]
            k = d[0] * ey - d[1] * ex
            if abs(k) < 1e-12:
                continue
            t = ((a[0] - q[0]) * ey - (a[1] - q[1]) * ex) / k
            s = ((a[0] - q[0]) * d[1] - (a[1] - q[1]) * d[0]) / k
            if -1e-9 <= s <= 1 + 1e-9:
                if t >= 0:
                    ahead = min(ahead, t)
                else:
                    back = min(back, -t)
    return ahead, back


def narrowest(outline, yards=()) -> float:
    """The width of the thinnest wing: from the middle of every wall (a wall longer than 1 m) straight through the
    building to the other side. A step of less than 1 m in a wall is no wing, a light well makes no wing thin."""
    best = float("inf")
    for p in (outline, *yards):
        for e in edges(p):
            n = length(e)
            if n < 1.0:
                continue
            ox, oy = outward(e)
            for t in ((0.5,) if n < 4 else (1.0 / n, 0.5, 1 - 1.0 / n)):
                q = (e[0][0] + (e[1][0] - e[0][0]) * t - ox * 1e-6, e[0][1] + (e[1][1] - e[0][1]) * t - oy * 1e-6)
                ahead, _b = through(q, (-ox, -oy), outline, yards)
                # a corner of a slanted shape: the width there is the way ACROSS too, if that is the longer one
                left, right = through((q[0] - ox * min(0.5, ahead / 2), q[1] - oy * min(0.5, ahead / 2)),
                                      direction(e), outline, yards)
                best = min(best, max(ahead, min(left + right, n) if t != 0.5 else ahead))
    return best if best < float("inf") else 0.0


def in_frame(p, at, turn_deg: float) -> list:
    """World points -> the frame that stands at ``at``, turned ``turn_deg``."""
    c, s = math.cos(math.radians(turn_deg)), math.sin(math.radians(turn_deg))
    return [((x - at[0]) * c + (y - at[1]) * s, -(x - at[0]) * s + (y - at[1]) * c) for x, y in p]


def in_world(p, at, turn_deg: float) -> list:
    c, s = math.cos(math.radians(turn_deg)), math.sin(math.radians(turn_deg))
    return [(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in p]
