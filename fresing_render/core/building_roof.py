"""Roofs over any outline (task 1018a): gable, hip, half hip, mansard, gambrel, mono, spire, barrel – with wings, skew
walls and inner yards. Pure Python, no Blender.

    faces = solve([outline, yard, …], stages)      ->  [Face] in metres above the eaves, or None: this roof cannot be made

The walls' top edges move inwards while the height grows, each at the speed of its slope; what an edge sweeps is its roof
face, and where edges meet are the ridge, the hips and the valleys (a "weighted straight skeleton"). An edge that does not
move is a gable: its face stands upright on the wall. A **stage** is ``(height, slopes)``: up to that height (None = to the
end) edge i rises ``slopes[i]`` metres for a metre inwards (0 = upright). After the last stage what is left open is closed
with a flat face: a hip roof with its top cut off. Several stages make the bent roofs: a mansard has two, a barrel five.

Every answer is proved before it is given: the faces seen from above cover the outline once, exactly.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import building_shape as S

TINY = 1e-7
SNAP = 2e-5                 # m: corners nearer than this are one
CORNERS_MOST = 60           # an outline with more gets a flat roof


@dataclass
class Face:
    edge: int               # the wall it stands on (all rings counted through); -1 = the flat top
    stage: int
    kind: str               # "slope" | "gable" (upright) | "top"
    points: list            # [(x, y, z)] counter-clockwise seen from outside


def _line(e):
    (x0, y0), (x1, y1) = e
    nx, ny = S.outward(e)
    return -nx, -ny, -nx * x0 - ny * y0          # inward normal n, and n·p = c on the wall


class _Front:
    """The moving edges at one height: loops of edge numbers with their start corners."""

    def __init__(self, loops, lines, speed):
        self.loops, self.lines, self.speed = loops, lines, speed      # loops = [[(edge, (x, y)), …], …]

    def velocity(self, i, j):
        """The corner between edge i and the next edge j: metres moved for a metre of height."""
        ax, ay, _c = self.lines[i]
        bx, by, _d = self.lines[j]
        u, v = self.speed[i], self.speed[j]
        det = ax * by - ay * bx
        if abs(det) < 1e-6:
            if ax * bx + ay * by > 0 and abs(u - v) < 1e-9:          # a straight wall in two pieces
                return ax * u, ay * u
            return None
        return (u * by - v * ay) / det, (ax * v - bx * u) / det


def _next(fr: _Front, z: float, most: float):
    """The height of the next event after ``z``, and the corners' velocities."""
    vel, best = [], most
    for loop in fr.loops:
        n = len(loop)
        vs = []
        for k in range(n):
            v = fr.velocity(loop[k - 1][0], loop[k][0])
            if v is None:
                return None, None
            vs.append(v)
        vel.append(vs)
        for k in range(n):                                  # an edge that shrinks to nothing
            (e, p), (_f, q) = loop[k], loop[(k + 1) % n]
            nx, ny, _c = fr.lines[e]
            dx, dy = ny, -nx                                # along the edge
            size = (q[0] - p[0]) * dx + (q[1] - p[1]) * dy
            w = vs[(k + 1) % n]
            rate = (w[0] - vs[k][0]) * dx + (w[1] - vs[k][1]) * dy
            if rate < -1e-12:
                best = min(best, z + max(0.0, size / -rate))
    for a, loop in enumerate(fr.loops):                     # an inner corner that meets an edge
        n = len(loop)
        for k in range(n):
            e0, (e1, p) = loop[k - 1][0], loop[k]
            l0, l1 = fr.lines[e0], fr.lines[e1]
            if l0[0] * l1[1] - l0[1] * l1[0] > -1e-9:       # turns left: an outer corner
                continue
            v = vel[a][k]
            for b, other in enumerate(fr.loops):
                m = len(other)
                for h in range(m):
                    e, q = other[h]
                    if e == e0 or e == e1:
                        continue
                    nx, ny, _c = fr.lines[e]
                    gap = (p[0] - q[0]) * nx + (p[1] - q[1]) * ny
                    rate = v[0] * nx + v[1] * ny - fr.speed[e]
                    if rate > -1e-12 or gap < -SNAP:
                        continue
                    t = max(0.0, gap / -rate)
                    if z + t >= best - TINY:
                        continue
                    r = other[(h + 1) % m][1]
                    vq, vr = vel[b][h], vel[b][(h + 1) % m]
                    px, py = p[0] + v[0] * t, p[1] + v[1] * t
                    dx, dy = ny, -nx
                    lo = (px - q[0] - vq[0] * t) * dx + (py - q[1] - vq[1] * t) * dy
                    hi = (r[0] + vr[0] * t - px) * dx + (r[1] + vr[1] * t - py) * dy
                    if lo >= -SNAP and hi >= -SNAP:
                        best = z + t
    return best, vel


def _rejoin(pieces, bounds, z):
    """Directed pieces (edge, a, b) at an event -> clean loops: pieces are cut where corners lie on them, two that lie
    on each other in opposite directions are a ridge, the rest is joined again with the building on its left."""
    pts = []

    def spot(p):
        for i, q in enumerate(pts):
            if abs(p[0] - q[0]) < SNAP and abs(p[1] - q[1]) < SNAP:
                return i
        pts.append(p)
        return len(pts) - 1
    segs = []
    for e, a, b in pieces:
        i, j = spot(a), spot(b)
        if i != j:
            segs.append((e, i, j))
    cut = []
    for e, i, j in segs:
        a, b = pts[i], pts[j]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        on = []
        for k, q in enumerate(pts):
            if k in (i, j):
                continue
            t = (q[0] - a[0]) * dx + (q[1] - a[1]) * dy
            if SNAP < t < n - SNAP and abs((q[0] - a[0]) * dy - (q[1] - a[1]) * dx) < SNAP:
                on.append((t, k))
        chain = [i] + [k for _t, k in sorted(on)] + [j]
        cut += [(e, chain[m], chain[m + 1]) for m in range(len(chain) - 1)]
    there: dict = {}
    for k, (_e, i, j) in enumerate(cut):
        there.setdefault((i, j), []).append(k)
    gone = set()
    for k, (e, i, j) in enumerate(cut):
        if k in gone:
            continue
        back = [m for m in there.get((j, i), ()) if m not in gone]
        if back:
            gone.update((k, back[0]))
            for m in (k, back[0]):
                f, a, b = cut[m]
                bounds[f].append((pts[b] + (z,), pts[a] + (z,)))
    left = [c for k, c in enumerate(cut) if k not in gone]
    outs: dict = {}
    for c in left:
        a, b = pts[c[1]], pts[c[2]]
        outs.setdefault(c[1], []).append((math.atan2(b[1] - a[1], b[0] - a[0]), c))
    follow = {}
    for c in left:
        rows = outs.get(c[2])
        if not rows:
            return None
        a, b = pts[c[1]], pts[c[2]]
        back = math.atan2(a[1] - b[1], a[0] - b[0])
        follow[c] = min(rows, key=lambda r: (back - r[0] - 1e-9) % (2 * math.pi))[1]
    if len(set(follow.values())) != len(left):
        return None
    loops, seen = [], set()
    for c in left:
        if c in seen:
            continue
        loop = []
        while c not in seen:
            seen.add(c)
            loop.append((c[0], pts[c[1]]))
            c = follow[c]
        joined = []                                          # one edge cut at a corner that is no corner any more
        for e, p in loop:
            if not joined or joined[-1][0] != e:
                joined.append((e, p))
        if len(joined) > 1 and joined[0][0] == joined[-1][0]:
            joined[0] = joined.pop()
        if len(joined) < 3:
            return None
        loops.append(joined)
    return loops


def _chain(bounds):
    """The directed border pieces of one face -> its rings of points (straight points taken out)."""
    pts: list = []

    def spot(p):
        for i, q in enumerate(pts):
            if abs(p[0] - q[0]) < 6 * SNAP and abs(p[1] - q[1]) < 6 * SNAP and abs(p[2] - q[2]) < 40 * SNAP:
                return i
        pts.append(p)
        return len(pts) - 1
    segs: dict = {}
    for a, b in bounds:
        i, j = spot(a), spot(b)
        if i == j:
            continue
        if segs.get((j, i)):
            segs[j, i] -= 1
        else:
            segs[i, j] = segs.get((i, j), 0) + 1
    nxt: dict = {}
    for (i, j), n in segs.items():
        for _ in range(n):
            nxt.setdefault(i, []).append(j)
    rings = []
    while nxt:
        first = next(iter(nxt))
        path, i = [first], first
        while True:
            js = nxt.get(i)
            if not js:
                return None
            j = js.pop()
            if not js:
                del nxt[i]
            if j == first:
                break
            path.append(j)
            i = j
        ring = [pts[k] for k in path]
        again = True
        while again and len(ring) > 3:
            again = False
            for k in range(len(ring)):
                a, b, c = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
                u = [c[m] - a[m] for m in range(3)]
                n2 = u[0] * u[0] + u[1] * u[1] + u[2] * u[2]
                w = [b[m] - a[m] for m in range(3)]
                t = (w[0] * u[0] + w[1] * u[1] + w[2] * u[2]) / (n2 or 1.0)
                if math.dist(b, (a[0] + t * u[0], a[1] + t * u[1], a[2] + t * u[2])) < 1e-4:
                    del ring[k]
                    again = True
                    break
        if len(ring) >= 3:
            rings.append(ring)
    return rings


def _area3(p) -> tuple:
    x = y = z = 0.0
    a = p[-1]
    for b in p:
        x += (a[1] - b[1]) * (a[2] + b[2])
        y += (a[2] - b[2]) * (a[0] + b[0])
        z += (a[0] - b[0]) * (a[1] + b[1])
        a = b
    return x / 2, y / 2, z / 2


def solve(rings, stages) -> list | None:
    """The roof's faces, or None. ``rings`` = the outline and its yards, cleaned; ``stages`` as in the module's text."""
    base = [e for p in rings for e in S.edges(p)]
    if not base or len(base) > CORNERS_MOST or not stages:
        return None
    lines = [_line(e) for e in base]
    loops, k = [], 0
    for p in rings:
        loops.append([(k + i, (float(q[0]), float(q[1]))) for i, q in enumerate(p)])
        k += len(p)
    z, out = 0.0, []
    for number, (top, slopes) in enumerate(stages):
        if not loops:
            break
        speed = [0.0 if s <= 0 or math.isinf(s) else 1.0 / s for s in slopes]
        if all(v == 0.0 for v in speed):
            return None
        most = top if top is not None else 1e9
        bounds = [[] for _ in base]
        for loop in loops:
            for i, (e, p) in enumerate(loop):
                bounds[e].append((p + (z,), loop[(i + 1) % len(loop)][1] + (z,)))
        for _turn in range(8 * len(base) + 8):
            fr = _Front(loops, lines, speed)
            z1, vel = _next(fr, z, most)
            if z1 is None or z1 > 1e6:
                return None
            pieces = []
            for loop, vs in zip(loops, vel):
                n = len(loop)
                new = [(p[0] + v[0] * (z1 - z), p[1] + v[1] * (z1 - z)) for (_e, p), v in zip(loop, vs)]
                for i in range(n):
                    e, p = loop[i]
                    if math.dist(p, new[i]) > 1e-12 or z1 > z:
                        bounds[loop[i - 1][0]].append((p + (z,), new[i] + (z1,)))
                        bounds[e].append((new[i] + (z1,), p + (z,)))
                    pieces.append((e, new[i], new[(i + 1) % n]))
            z = z1
            loops = _rejoin(pieces, bounds, z)
            if loops is None:
                return None
            if not loops or z >= most - TINY:
                break
        else:
            return None
        for loop in loops:
            for i, (e, p) in enumerate(loop):
                bounds[e].append((loop[(i + 1) % len(loop)][1] + (z,), p + (z,)))
        for e, b in enumerate(bounds):
            got = _chain(b)
            if got is None:
                return None
            out += [Face(e, number, "gable" if speed[e] == 0.0 else "slope", r) for r in got]
    for loop in _holes([[p for _e, p in loop] for loop in loops]):
        out.append(Face(-1, len(stages), "top", [p + (z,) for p in loop]))
    return out if _proved(rings, out) else None


def _holes(loops) -> list:
    """Loops of a flat top with a yard in it -> plain rings (the yard joined by a cut)."""
    outer = [p for p in loops if S.area(p) > 1e-6]
    for h in (p for p in loops if S.area(p) < -1e-6):
        k = max(range(len(h)), key=lambda i: h[i][0])
        best = None
        for m, p in enumerate(outer):
            if not S.inside(h[k], p):
                continue
            for i, q in enumerate(p):
                d = math.dist(q, h[k])
                if (best is None or d < best[0]) and not any(S.cross(h[k], q, a, b) for r in loops for a, b in S.edges(r)):
                    best = (d, m, i)
        if best:
            _d, m, i = best
            p = outer[m]
            outer[m] = p[:i + 1] + h[k:] + h[:k + 1] + p[i:]
    return outer


def _proved(rings, faces) -> bool:
    """Seen from above the faces cover the outline, once."""
    want = sum(S.area(p) for p in rings)
    got = 0.0
    for f in faces:
        x, y, z = _area3(f.points)
        if f.kind == "gable":
            continue
        if z <= 0:
            return False
        got += z
    return abs(got - want) < max(1e-3, 1e-4 * want)


def height(faces) -> float:
    return max((p[2] for f in faces for p in f.points), default=0.0)


def height_at(faces, x: float, y: float) -> float | None:
    """How high the roof is over a point (above the eaves); None = not over the building."""
    for f in faces:
        if f.kind == "gable" or not S.inside((x, y), [p[:2] for p in f.points]):
            continue
        nx, ny, nz = _area3(f.points)
        a = f.points[0]
        return a[2] - (nx * (x - a[0]) + ny * (y - a[1])) / nz
    return None
