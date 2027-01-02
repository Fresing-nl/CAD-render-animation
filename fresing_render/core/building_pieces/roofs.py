"""Roofs (task 1018c): the covering with its overhang and thickness, flat roofs, ridge, hips and valleys, verges, dormers and
chimneys. 1018a's faces give the planes; here they are drawn out past the walls, lifted by their thickness, closed at every edge."""

from __future__ import annotations

import math

from .. import building as B
from .. import building_roof as BR
from .. import building_shape as S
from . import find, opening, roof_parts as RP
from .mesh import Mesh, _cross, _unit, normal
from .shell import Shell

ROOF = ("roof", "{roof}")
RIDGE = ("ridge", "{roof}")
FRAME = ("frame", "{gutter}")
TRIM = ("trim", "{trim}")
LEAD = ("gutter", "zinc grey")
RAISED = ("stepped", "neck", "bell", "spout", "raised")
WAVES = {"tiles_pan": .20, "tiles_barrel": .23, "tiles_interlock": .30, "tiles_concrete": .30}


def thick(sh) -> float:
    return .28 if sh.house.look(sh.p, "roof").startswith("reed") else .10


class Cover:
    """What the rest of the drawing asks of a finished roof."""

    def __init__(self):
        self.faces: list = []                    # 1018a's, z above zero
        self.lift = 0.0
        self.E: list = []                        # per wall how far the roof goes past it
        self.tan: dict = {}                      # eaves wall -> rise per metre
        self.gutter: dict = {}                   # eaves wall -> (metres before the wall, z) of its gutter's foot
        self.top = 0.0

    def z(self, x, y):
        h = BR.height_at(self.faces, x, y)
        return None if h is None else h + self.lift


# ----------------------------------------------------------------------------------------------------------------------
# gables
# ----------------------------------------------------------------------------------------------------------------------

def gables(sh: Shell, faces) -> dict:
    """wall -> [its shapes above the eaves in x and z]."""
    out: dict = {}
    for f in faces or ():
        if f.kind == "gable" and f.edge >= 0:
            a, d = sh.corner(f.edge, sh.eaves), sh.d[f.edge]
            q = [((x - a[0]) * d[0] + (y - a[1]) * d[1], z) for x, y, z in f.points]
            q = [p for k, p in enumerate(q) if math.dist(p, q[k - 1]) > 1e-5]
            if len(q) > 2:
                out.setdefault(f.edge, []).append(q)
    return out


def peak(polys, x) -> float:
    """The upper edge of some shapes at x."""
    best = -1e9
    for q in polys:
        for a, b in zip(q, q[1:] + q[:1]):
            lo, hi = min(a[0], b[0]), max(a[0], b[0])
            if lo - 1e-6 <= x <= hi + 1e-6:
                best = max(best, max(a[1], b[1]) if hi - lo < 1e-9 else a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))
    return best


def crown(word, polys, n, e) -> list:
    """The upper line of a gable that stands above the roof, from right to left [(x, z)]."""
    top = max(z for q in polys for _x, z in q)
    mid = [x for q in polys for x, z in q if z > top - .01]
    c = sum(mid) / len(mid)

    def t(x):
        return max(e, peak(polys, x))
    if word == "stepped":
        half = []
        for side in (1, -1):
            w = (n - c) if side > 0 else c
            k = max(2, min(9, round(w / .62)))
            pts = []
            for j in range(k):                                  # from the outside in
                x0, x1 = w * (1 - j / k), w * (1 - (j + 1) / k)
                z = t(c + side * x1 * (1 if j < k - 1 else 0)) + .22 if j < k - 1 else top + .45
                pts += [(c + side * x0, z), (c + side * x1, z)]
            half.append(pts)
        right, left = half
        return right[:-1] + left[:-1][::-1]
    if word in ("neck", "bell"):
        w = min(.24 * n, 1.3)
        zt = top + .35
        zs = max(t(c + w), t(c - w)) + .15
        out = []
        for side in (1, -1):
            far = (n - c) if side > 0 else c
            line = [(far, e + .35)]
            m = 8
            for k in range(m + 1):
                f = k / m
                if word == "neck":                              # a hollow scroll beside an upright neck
                    x, z = w + (far - w) * (1 - math.sin(f * math.pi / 2)) * .96 + .04 * (far - w) * (1 - f), e + .35 + (zs - e - .35) * (1 - math.cos(f * math.pi / 2))
                else:                                           # an S: hollow below, full above
                    x, z = w + (far - w) * (1 - f) ** 1.6, e + .35 + (zs - e - .35) * (f * f * (3 - 2 * f))
                line.append((x, max(z, t(c + side * x) + .12)))
            for k in range(1, len(line)):                       # never down again on the way in
                line[k] = (min(line[k][0], line[k - 1][0]), max(line[k][1], line[k - 1][1]))
            line.append((w, zt - .1 if word == "neck" else zt - .25))
            out.append([(c + side * x, z) for x, z in line])
        arc = [(c + w * math.cos(math.pi * k / 8), (zt - .1 if word == "neck" else zt - .25) + (.3 if word == "neck" else .4) * math.sin(math.pi * k / 8)) for k in range(1, 8)]
        return _once(out[0] + arc + out[1][::-1])
    pts = sorted({round(x, 4) for q in polys for x, _z in q}, reverse=True)
    if pts[0] < n - .01:
        pts.insert(0, n)
    if pts[-1] > .01:
        pts.append(0.0)
    line = [(x, t(x) + .27) for x in pts]
    if word == "spout":
        out = [p for p in line if p[0] > c + .35] + [(c + .35, t(c + .35) + .27), (c + .35, top + .5), (c - .35, top + .5), (c - .35, t(c - .35) + .27)] + [p for p in line if p[0] < c - .35]
        return _once(out)
    return _once(line)


def _once(p) -> list:
    return [q for k, q in enumerate(p) if k == 0 or math.dist(q, p[k - 1]) > 1e-4]


def raise_gable(sh: Shell, i, line, slot) -> None:
    """The back and the coping of a gable that stands above the roof (its front is the wall's)."""
    n, e, t = sh.n[i], sh.eaves, .28
    sh.tag("gable", slot)
    q = [(0.0, e - .1), (n, e - .1), *line]
    look = ("gable", "{gable}")
    r = sh.run[i]
    sh.m.face([sh.on(i, x, t, z) for x, z in reversed(q)], look, [(r + x, z) for x, z in reversed(q)], top=max(z for _x, z in line))
    for x, s in ((0.0, 0), (n, 1)):
        z1 = line[-1][1] if not s else line[0][1]
        f = [sh.on(i, x, 0, e), sh.on(i, x, 0, z1), sh.on(i, x, t, z1), sh.on(i, x, t, e)]
        sh.m.face(f if not s else f[::-1], look)
    sh.tag("coping", slot)
    for a, b in zip(line, line[1:]):
        s = math.dist(a, b)
        if abs(a[0] - b[0]) < 1e-4:                                              # an upright edge of a step
            f = [sh.on(i, a[0], 0, a[1]), sh.on(i, b[0], 0, b[1]), sh.on(i, b[0], t, b[1]), sh.on(i, a[0], t, a[1])]
            sh.m.face(f[::-1], look)
            continue
        h, w = .07, .035
        for y0, y1, z0, z1, side in ((-w, t + w, h, h, "u"), (-w, -w, -.01, h, "f"), (t + w, t + w, -.01, h, "b"), (-w, t + w, -.01, -.01, "d")):
            if side == "u":
                f = [sh.on(i, b[0], y0, b[1] + h), sh.on(i, a[0], y0, a[1] + h), sh.on(i, a[0], y1, a[1] + h), sh.on(i, b[0], y1, b[1] + h)]
            elif side == "d":
                f = [sh.on(i, a[0], y0, a[1] + z0), sh.on(i, b[0], y0, b[1] + z0), sh.on(i, b[0], y1, b[1] + z0), sh.on(i, a[0], y1, a[1] + z0)]
            else:
                f = [sh.on(i, b[0], y0, b[1] + z0), sh.on(i, a[0], y0, a[1] + z0), sh.on(i, a[0], y0, a[1] + z1), sh.on(i, b[0], y0, b[1] + z1)]
                f = f if side == "f" else f[::-1]
            sh.m.face(f, TRIM, [(0, 0), (s, 0), (s, .3), (0, .3)])
        for q, flip in ((a, False), (b, True)):
            f = [sh.on(i, q[0], y, q[1] + z) for y, z in ((-w, -.01), (t + w, -.01), (t + w, h), (-w, h))]
            sh.m.face(f[::-1] if flip else f, TRIM)


# ----------------------------------------------------------------------------------------------------------------------
# sloped roofs
# ----------------------------------------------------------------------------------------------------------------------

def overhangs(sh: Shell, faces, raised) -> tuple:
    """(per wall how far the roof goes past it, eaves wall -> rise per metre)."""
    r, n = sh.p.roof, len(sh.edges)
    tan = {}
    for f in faces:
        if f.kind == "slope" and f.stage == 0 and f.edge >= 0:
            x, y, z = normal(f.points)
            tan[f.edge] = math.hypot(x, y) / max(z, 1e-6)
    word = sh.det.get("eaves", "gutter")
    E = [0.0] * n
    for i in range(n):
        if sh.role[i] in ("party", "joint"):
            continue
        if i in tan:
            o = r.overhang
            if word in ("box_gutter", "cornice") and tan[i] > .35:
                o = min(o, .12)
            o = min(o, .55 / max(tan[i], .1))
            if sh.role[i] == "yard":
                o = min(o, .4)
            E[i] = max(o, .03)
        else:
            E[i] = 0.0 if i in raised else (max(r.verge, .02) if r.type != "mono" else max(r.verge, min(r.overhang, .3)))
            if i in r.ends and i not in raised:
                E[i] = getattr(sh, "layout", {}).get("verges", {}).get(sh.role[i], E[i])
    for i in range(n):                                               # an edge between two inner corners must not turn round
        if sh.n[i] + sh.past(i, True, E[i], E[sh.next[i]]) - sh.past(i, False, E[i], E[sh.prev[i]]) < .05:
            return [0.0] * n, tan
    return E, tan


def sloped(sh: Shell, faces, raised) -> Cover:
    p = sh.p
    c = Cover()
    c.faces, c.lift = faces, thick(sh)
    if not sh.near:
        c.lift = 0.02
    E, tan = overhangs(sh, faces, raised)
    c.E, c.tan = E, tan
    c.top = max(q[2] for f in faces for q in f.points)
    eaves = sh.eaves
    A = [sh.corner(i, eaves) for i in range(len(sh.edges))]
    n = [sh.long(i, eaves) for i in range(len(sh.edges))]
    good = [f for f in faces if f.kind != "gable"]
    plane = []
    for f in good:
        N = normal(f.points)
        q = f.points[0]
        plane.append((N, N[0] * q[0] + N[1] * q[1] + N[2] * q[2]))
    pyramid = p.roof.type == "spire" and not p.roof.ends and B._pyramid(p) is not None

    def z_of(k, x, y):
        N, w = plane[k]
        return (w - N[0] * x - N[1] * y) / N[2]
    at: dict = {}
    for k, f in enumerate(good):
        for q in f.points:
            at.setdefault((round(q[0], 3), round(q[1], 3), round(q[2], 3)), []).append(k)

    def around(q):
        out = []
        for dx in (0, .001, -.001):
            for dy in (0, .001, -.001):
                out += at.get((round(round(q[0], 3) + dx, 3), round(round(q[1], 3) + dy, 3), round(q[2], 3)), ())
        return sorted(set(out))
    upright = {f.edge for f in faces if f.kind == "gable"} | (set(p.roof.ends) if not pyramid else set())

    def lines(q):
        got = []
        for i in range(len(A)):
            if i not in upright and abs(q[2] - eaves) > 2e-3:
                continue
            dx, dy = q[0] - A[i][0], q[1] - A[i][1]
            if abs(dx * sh.out[i][0] + dy * sh.out[i][1]) < 3e-3 and -3e-3 <= dx * sh.d[i][0] + dy * sh.d[i][1] <= n[i] + 3e-3:
                got.append(i)
        return got
    ce = S.centre([a for a in A[:len(p.outline)]]) if pyramid else None
    away = max(1e-6, min(abs((A[i][0] - ce[0]) * sh.out[i][0] + (A[i][1] - ce[1]) * sh.out[i][1]) for i in range(len(p.outline)))) if pyramid else 1.0

    def moved(k, q, G) -> tuple:
        """The corner of face k drawn out over the walls ``G``."""
        if not G:
            return q
        if pyramid:
            s = 1 + min(max(E) / away, 1.42 * max(E) / max(math.dist(ce, q[:2]), 1e-6))     # a bay's wall may run close to the middle
            x, y = ce[0] + (q[0] - ce[0]) * s, ce[1] + (q[1] - ce[1]) * s
            return x, y, z_of(k, x, y)
        if len(G) > 1:
            i, j = max(((i, j) for i in G for j in G if i < j), key=lambda ij: abs(sh.d[ij[0]][0] * sh.d[ij[1]][1] - sh.d[ij[0]][1] * sh.d[ij[1]][0]))
            u, v = sh.out[i], sh.out[j]
            det = u[0] * v[1] - u[1] * v[0]
            if abs(det) > .05:
                x = q[0] + (E[i] * v[1] - E[j] * u[1]) / det
                y = q[1] + (u[0] * E[j] - v[0] * E[i]) / det
                if math.dist((x, y), q[:2]) < 2.5 * max(E[i], E[j]):         # two walls nearly in line meet far away
                    return x, y, z_of(k, x, y)
        i = G[0]
        o = sh.out[i]
        if E[i] == 0.0:
            return q
        others = [m for m in around(q) if abs(sum(a * b for a, b in zip(plane[m][0], plane[k][0]))) < .9999]
        w = None
        if others and i in upright:
            w = _unit(_cross(plane[k][0], plane[others[0]][0]))
        elif i in upright:
            w = _unit(_cross(plane[k][0], (0.0, 0.0, 1.0))) if plane[k][0][2] < .9999 else None
        if w is not None:
            s = w[0] * o[0] + w[1] * o[1]
            if abs(s) > .25:
                return q[0] + w[0] * E[i] / s, q[1] + w[1] * E[i] / s, q[2] + w[2] * E[i] / s
        x, y = q[0] + o[0] * E[i], q[1] + o[1] * E[i]
        return x, y, z_of(k, x, y)
    drawn = []                                                       # (face, [(new, old, lines)])
    for k, f in enumerate(good):
        row = []
        for q in f.points:
            G = lines(q)
            if f.edge in G and f.edge not in upright and E[f.edge] == 0.0 and not pyramid:
                free_ = [g for g in G if g != f.edge and g in upright and E[g] > 0]     # still out over the gable beside it
                row.append((moved(k, q, free_[:1]), q, G))
                continue
            new = moved(k, q, G)
            if len(G) > 1 and not pyramid and abs(q[2] - eaves) < 2e-3:
                other = [m for m in around(q) if m != k and good[m].kind == "slope" and good[m].edge in G]
                if any(abs(z_of(m, new[0], new[1]) - new[2]) > 2e-3 or E[good[m].edge] == 0.0 for m in other):
                    dx, dy = q[0] - A[f.edge][0], q[1] - A[f.edge][1]
                    start = dx * sh.d[f.edge][0] + dy * sh.d[f.edge][1] < n[f.edge] / 2
                    row += [(q, q, G), (new, q, G)] if start else [(new, q, G), (q, q, G)]
                    continue
            row.append((new, q, G))
        drawn.append((k, f, row))
    slot = p.id
    lift = c.lift
    verge = sh.det.get("verge", "flush")
    board = verge == "bargeboard" and sh.near
    smooth = p.body == "round"
    if sh.close:
        c.lights = [light for t in sh.house.things.get(p.id, ()) if t.what == "roof window"
                    for light in RP.roof_lights(sh, c, t.number)]
        c.first_tile = {}
        c.hips = set()
        valleys = _edges(sh, drawn, lift, c.hips)
        c.gutter_edges = {i for i in c.tan if c.E[i] > 0 and sh.role[i] not in ("party", "joint")}
    for k, f, row in drawn:
        N = plane[k][0]
        flat = f.kind == "top" or N[2] > .9999
        up = _unit((-N[0] * N[2], -N[1] * N[2], 1 - N[2] * N[2])) if not flat else (0.0, 1.0, 0.0)
        u = _cross(up, N) if not flat else (1.0, 0.0, 0.0)
        pts = [q[0] for q in row]
        v0 = min(q[0] * up[0] + q[1] * up[1] + q[2] * up[2] for q in pts)
        a = A[f.edge] if f.edge >= 0 else (0.0, 0.0)
        r0 = sh.run[f.edge] if f.edge >= 0 else 0.0
        uv = [(r0 + (x - a[0]) * u[0] + (y - a[1]) * u[1], x * up[0] + y * up[1] + z * up[2] - v0) for x, y, z in pts]
        long = max(v for _u, v in uv)
        sh.tag("roof", slot)
        sh.m.face([(x, y, z + lift) for x, y, z in pts], ROOF if f.kind != "top" else ("roof", "{flat}"), uv, top=long, smooth=smooth)
        if sh.close and not flat:
            RP.courses(sh, c, f, pts, uv, u, up, N, valleys)
        if p.body == "posts":                                        # one looks up at it
            sh.m.face([(x, y, z) for x, y, z in reversed(pts)], FRAME)
        m = len(row)
        for j in range(m):
            (a1, a0, Ga), (b1, b0, Gb) = row[j], row[(j + 1) % m]
            if math.dist(a1, b1) < 1e-4:
                continue
            g = None
            for i in Ga:
                if i in Gb and all(abs((q[0] - A[i][0]) * sh.out[i][0] + (q[1] - A[i][1]) * sh.out[i][1] - (E[i] if not pyramid else (q[0] - A[i][0]) * sh.out[i][0] + (q[1] - A[i][1]) * sh.out[i][1])) < 4e-3 for q in (a1, b1)):
                    g = i
                    break
            if g is None:
                continue
            side = g in upright or f.edge != g
            sh.tag("verge" if side else "eaves", slot)
            under = [a0, b0, b1, a1]
            under = [q for i, q in enumerate(under) if math.dist(q, under[i - 1]) > 1e-4]
            if len(under) > 2 and not (p.body == "posts" and "axes" in getattr(sh, "layout", {})):
                sh.m.face(under, ("frame", "{gutter}") if sh.det.get("eaves") != "rafters" else ("beam", "timber dark"))
            s = math.dist(a1, b1)
            up, along = (b1[2] - a1[2]) / s, math.dist(a1[:2], b1[:2]) / s
            if side and g in raised:                                     # behind the raised gable's own face, not in it
                ox, oy = sh.out[g][0] * .002, sh.out[g][1] * .002
                a1, b1 = (a1[0] - ox, a1[1] - oy, a1[2]), (b1[0] - ox, b1[1] - oy, b1[2])
            sh.m.face([a1, b1, (b1[0], b1[1], b1[2] + lift), (a1[0], a1[1], a1[2] + lift)], RIDGE if not (side and board) else FRAME,
                      [(0, 0), (s, 0), (s + up * lift, along * lift), (up * lift, along * lift)], smooth=smooth)
            if side and sh.near and E[g] > 0 and sh.role[g] not in ("party", "joint"):
                _verge(sh, g, a1, b1, lift, verge, N)
    if sh.close:
        RP.fittings(sh, c)
    elif sh.near:
        _edges(sh, drawn, lift)
    return c


def _verge(sh, g, a, b, lift, word, N) -> None:
    """The gable's edge of a roof: a board, or tiles that turn over it."""
    s = math.dist(a, b)
    if s < .15 or abs(a[2] - b[2]) < 1e-3 and s < .3:
        return
    o = sh.out[g]
    if word == "bargeboard":
        h, t = .2, .03
        q = [(p[0], p[1], p[2]) for p in (a, b)]
        out = [(p[0] + o[0] * t, p[1] + o[1] * t, p[2]) for p in q]
        z0, z1 = lift - h, lift + .02
        if sh.close:
            z1 += .06
            # Recessed screw heads on the weather face of the bargeboard.
            n = math.ceil(s / .55)
            for k in range(n):
                x, y, z = (r + (t - r) * (k + .5) / n for r, t in zip(*out))
                sh.m.tube([(x + o[0] * e, y + o[1] * e, z + lift - .05) for e in (-.003, .004)], .007, LEAD, 8, RP.CAPS)
        m = sh.m
        m.face([(*out[0][:2], out[0][2] + z0), (*out[1][:2], out[1][2] + z0), (*out[1][:2], out[1][2] + z1), (*out[0][:2], out[0][2] + z1)], FRAME)
        m.face([(*out[0][:2], out[0][2] + z1), (*out[1][:2], out[1][2] + z1), (*q[1][:2], q[1][2] + z1), (*q[0][:2], q[0][2] + z1)], FRAME)
        m.face([(*q[1][:2], q[1][2] + z0), (*q[0][:2], q[0][2] + z0), (*q[0][:2], q[0][2] + z1), (*q[1][:2], q[1][2] + z1)], FRAME)
        m.face([(*q[0][:2], q[0][2] + z0), (*q[1][:2], q[1][2] + z0), (*out[1][:2], out[1][2] + z0), (*out[0][:2], out[0][2] + z0)], FRAME)
        for i, flip in ((0, False), (1, True)):
            f = [(*q[i][:2], q[i][2] + z0), (*out[i][:2], out[i][2] + z0), (*out[i][:2], out[i][2] + z1), (*q[i][:2], q[i][2] + z1)]
            m.face(f if not flip else f[::-1], FRAME)
        return
    if not sh.full or not sh.house.look(sh.p, "roof").startswith("tiles"):
        return
    lo, hi = (a, b) if a[2] <= b[2] else (b, a)                          # tiles that turn over the edge, one on the other
    d = _unit(tuple(hi[i] - lo[i] for i in range(3)))
    n = max(1, round(s / .32))
    inn = _unit((N[1] * d[2] - N[2] * d[1], N[2] * d[0] - N[0] * d[2], N[0] * d[1] - N[1] * d[0]))
    if inn[0] * o[0] + inn[1] * o[1] > 0:
        inn = tuple(-v for v in inn)
    m = sh.m
    for k in range(n):
        t0, t1 = s * k / n - (.0 if k == 0 else .02), s * (k + 1) / n
        rise0, rise1 = .034, .016
        if sh.close:
            kind = sh.house.look(sh.p, "roof").split()[0]
            clearance = max(h for _, h in RP.profile(kind)) + .014
            rise0, rise1 = rise0 + clearance, rise1 + clearance
        p = [tuple(lo[i] + d[i] * t for i in range(3)) for t in (t0, t1)]
        rows = []
        for q, r, w in zip(p, (rise0, rise1), (.028, .016)):
            e = (q[0] + o[0] * w, q[1] + o[1] * w, q[2])
            rows.append([(e[0], e[1], e[2] - .02), (e[0] + N[0] * r, e[1] + N[1] * r, e[2] + lift + N[2] * r),
                         (q[0] + inn[0] * .15 + N[0] * r, q[1] + inn[1] * .15 + N[1] * r, q[2] + inn[2] * .15 + lift + N[2] * r)])
        flip = _dot3(_cross(d, (0, 0, 1)), (o[0], o[1], 0)) < 0
        for i in (0, 1):
            f = [rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]]
            m.face(f if not flip else f[::-1], RIDGE)
        lip = [rows[0][2], rows[1][2]] + [
            tuple(q[j] + inn[j]*.15 + (lift-.01 if j == 2 else 0) for j in range(3)) for q in reversed(p)]
        m.face(lip if not flip else lip[::-1], RIDGE)
        # Close the return under the projecting nose and at the uphill end.
        feet = [tuple(q[j] + inn[j]*.15 + (lift-.01 if j == 2 else 0) for j in range(3)) for q in p]
        for face in ([*rows[0], feet[0]], [feet[1], *reversed(rows[1])],
                     [feet[0], feet[1], rows[1][0], rows[0][0]]):
            m.face(face[::-1] if flip else face, RIDGE)


def _dot3(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _edges(sh, drawn, lift, hips=None) -> set:
    """Ridge, hips and valleys: where two faces of the roof meet."""
    word = sh.det.get("ridge", "tile")
    seen: dict = {}
    valleys = set()
    junctions = {}

    def key(q):
        return round(q[0], 2), round(q[1], 2), round(q[2], 2)
    for k, f, row in drawn:
        N = normal([q[0] for q in row])
        for j in range(len(row)):
            a, b = row[j][0], row[(j + 1) % len(row)][0]
            if math.dist(a, b) < .05:
                continue
            back = seen.pop((key(b), key(a)), None)
            if back is None:
                seen[key(a), key(b)] = (N, f, a, b)
                continue
            # Keep each face’s original endpoints. Their heights can differ by roundoff.
            M, g, other_a, other_b = back
            turn = _dot3(_cross(N, M), _unit(tuple(b[i] - a[i] for i in range(3))))
            angle = math.degrees(math.acos(max(-1, min(1, _dot3(N, M)))))
            if angle < 14 or f.edge == g.edge:                      # the bend of a mansard: no ridge tiles
                continue
            p, q = (a[0], a[1], a[2] + lift), (b[0], b[1], b[2] + lift)
            left = _unit(_cross(N, tuple(q[i] - p[i] for i in range(3))))        # into face f, square to the edge
            right = _unit(_cross(tuple(q[i] - p[i] for i in range(3)), M))
            up = _unit((N[0] + M[0], N[1] + M[1], N[2] + M[2]))
            if turn < 0:                                             # hollow: a valley's lead
                if sh.full:
                    valleys.update(((a, b), (other_a, other_b)))
                    sh.tag("valley", sh.p.id)
                    e = .009
                    for s, W in ((left, N), (right, M)):
                        f4 = [tuple(p[i] + W[i] * e for i in range(3)), tuple(q[i] + W[i] * e for i in range(3)),
                              tuple(q[i] + s[i] * .11 + W[i] * e for i in range(3)), tuple(p[i] + s[i] * .11 + W[i] * e for i in range(3))]
                        if _dot3(normal(f4), W) < 0:
                            f4.reverse()
                        if sh.close and RP.enabled(sh.b):
                            RP.valley(sh.m, p, q, s, W)
                        else:
                            sh.m.face(f4, LEAD)
                        if sh.close:
                            sh.m.tube([tuple(v[i] + s[i] * .068 + W[i] * .015 for i in range(3)) for v in (p, q)],
                                      .008, LEAD, 8, RP.CAPS)
                continue
            if word == "none":
                continue
            if sh.close:
                hips.update(((a, b), (other_a, other_b)))
            sh.tag("ridge", sh.p.id)
            spans = RP.ridge_spans(sh, p, q) if sh.close else [(p, q)]
            for start, end in spans:
                _cap(sh, start, end, left, right, up, word)
                if sh.close and RP.enabled(sh.b) and word != "cap":
                    for v, other in ((start, end), (end, start)):
                        junctions.setdefault(key(v), []).append((v, other))
    for arms in junctions.values():
        if len(arms) == 3:
            sh.tag("ridge", sh.p.id)
            RP.saddle(sh, arms, RIDGE)
    return valleys


def _cap(sh, p, q, left, right, up, word) -> None:
    """Half-round tiles over an edge (at the street a plain roof-shaped cap)."""
    m = sh.m
    s = math.dist(p, q)
    d = tuple((q[i] - p[i]) / s for i in range(3))
    if d[2] < -1e-3:
        p, q, left, right, d = q, p, right, left, tuple(-v for v in d)
    w = .13
    foot = [tuple(v * w for v in left), tuple(v * w for v in right)]
    lift = .012
    if sh.close:
        lift = {"tiles_barrel": .105, "tiles_pan": .084, "tiles_flat": .039, "slate": .03}.get(
            sh.house.look(sh.p, "roof").split()[0], .068)
    if not sh.full or word == "cap":
        h = .05
        a, b = [tuple(f[i] + up[i] * lift for i in range(3)) for f in foot]
        t = tuple(up[i] * h for i in range(3))
        prof = [a, t, b]
    else:
        prof = []
        for k in range(7):                                           # an arch from foot to foot over the edge
            f = k / 6
            base = [foot[0][i] * (1 - f) + foot[1][i] * f for i in range(3)]
            hi = _dot3(base, up)
            r = math.sin(math.pi * f)
            prof.append(tuple(base[i] + up[i] * (lift + (.075 - hi) * r ** .7) for i in range(3)))
    n = 1 if not sh.full or word == "cap" else max(1, round(s / .36))
    party = [(sh.edges[i][0], sh.out[i]) for i in range(len(sh.edges)) if sh.role[i] == "party"]

    def here(c):
        """Not past a shared wall."""
        for a, o in party:
            e = (c[0] - a[0]) * o[0] + (c[1] - a[1]) * o[1]
            if 0 < e < .2:
                c = (c[0] - o[0] * e, c[1] - o[1] * e, c[2])
        return c
    for k in range(n):
        t0, t1 = s * k / n - (.02 if k else -.004), s * (k + 1) / n - (.004 if k == n - 1 else 0.0)       # not in one plane with the verge
        g0, g1 = (1.10, 1.0) if n > 1 else (1.0, 1.0)
        A = [here(tuple(p[i] + d[i] * t0 + c[i] * g0 for i in range(3))) for c in prof]
        C = [here(tuple(p[i] + d[i] * t1 + c[i] * g1 for i in range(3))) for c in prof]
        if sh.close:
            for v in (0, -1):
                edge = [A[v], C[v]]
                foot = [here(tuple(a[i] - up[i] * (lift + .012) for i in range(3))) for a in edge]
                bed = edge + foot[::-1]
                if _dot3(normal(bed), left if v == 0 else right) < 0:
                    bed.reverse()
                m.face(bed, RP.STONE if RP.old(sh) else RP.STEEL)
            if k and RP.old(sh):
                m.tube(A, .009, RP.STONE, 7, RP.CAPS)
            elif k:
                clamp = [here(tuple(v[i] + up[i] * .005 for i in range(3))) for v in A]
                m.tube(clamp, .009, RP.STEEL, 6, RP.CAPS)
                v = clamp[len(clamp) // 2]
                m.tube([v, tuple(v[i] + up[i] * .016 for i in range(3))], .012, LEAD, 6, RP.CAPS)
        run = 0.0
        for j in range(len(prof) - 1):
            r = math.dist(prof[j], prof[j + 1])
            f = [A[j], C[j], C[j + 1], A[j + 1]]
            uv = [(t0, run), (t1, run), (t1, run + r), (t0, run + r)]
            if _dot3(normal(f), tuple(a + b for a, b in zip(prof[j], prof[j + 1]))) < 0 and _dot3(normal(f), up) < 0 or _dot3(normal(f), up) < -1e-6:
                f.reverse()
                uv.reverse()
            m.face(f, RIDGE, uv, smooth=sh.full and word != "cap")
            run += r
        if k == 0 or n > 1:
            f = list(A)
            if _dot3(normal(f), d) > 0:
                f.reverse()
            if k == 0 and sh.close and RP.enabled(sh.b) and len(f) > 3 and s > .15:
                RP.end_plate(m, f, d, RIDGE)
            else:
                m.face(f, RIDGE)
        if k == n - 1:
            f = list(C)
            if _dot3(normal(f), d) < 0:
                f.reverse()
            if sh.close and RP.enabled(sh.b) and len(f) > 3 and s > .15:
                RP.end_plate(m, f, tuple(-v for v in d), RIDGE)
            else:
                m.face(f, RIDGE)


# ----------------------------------------------------------------------------------------------------------------------
# flat roofs
# ----------------------------------------------------------------------------------------------------------------------

def inward(sh: Shell, t) -> list | None:
    """The part's rings, ``t`` metres further in; None = too narrow for it."""
    out, k = [], 0
    for r in B.rings_at(sh.p, sh.eaves):
        ring = []
        for j in range(len(r)):
            i = k + j
            x = sh.past(i, False, -t, -t)
            most = 8 * t
            if abs(x) > most:
                return None
            ring.append(sh.on(i, x, t, sh.eaves)[:2])
        for a, b, i in zip(ring, ring[1:] + ring[:1], range(k, k + len(r))):
            if (b[0] - a[0]) * sh.d[i][0] + (b[1] - a[1]) * sh.d[i][1] < .02:
                return None
        out.append(ring)
        k += len(r)
    return out


def flat(sh: Shell, faces) -> Cover:
    p, m = sh.p, sh.m
    c = Cover()
    c.faces = faces
    c.E = [0.0] * len(sh.edges)
    e, h = sh.eaves, p.roof.parapet
    look = ("roof", "{flat}")
    slot = p.id
    c.lift = .04
    c.top = e + max(h, .1)
    wall = ("wall", "{wall}")
    t = min(.3, max(.15, sh.b.wall))
    inner = inward(sh, t) if h > .05 and p.body == "walls" or h > .05 and p.body == "round" else None
    if inner and sh.house.thin < 4:
        sh.tag("roof", slot)
        for r in BR._holes([list(q) for q in inner]):
            m.face([(x, y, e + .04) for x, y in r], look, [(x, y) for x, y in r])
        k = 0
        for r in inner:
            for a, b in zip(r, r[1:] + r[:1]):
                sh.tag("parapet", slot)
                s = math.dist(a, b)
                m.face([(*b, e - .02), (*a, e - .02), (*a, e + h), (*b, e + h)], wall, [(s, e), (0, e), (0, e + h), (s, e + h)], top=e + h)
                sh.tag("coping", slot)
                _coping(sh, k, a, b, e + h, t)
                k += 1
        return c
    top = e + (h if h > .05 else .04)
    c.lift = top - e
    o = p.roof.overhang if h <= .05 else 0.0
    E = [0.0 if sh.role[i] in ("party", "joint") else max(o, .025) for i in range(len(sh.edges))]
    if any(sh.n[i] + sh.past(i, True, E[i], E[sh.next[i]]) - sh.past(i, False, E[i], E[sh.prev[i]]) < .05 for i in range(len(E))):
        E = [0.0] * len(E)
    c.E = E
    rings, k = [], 0
    drop = .1 if o < .06 else .2
    if p.body == "posts":
        drop = min(.45, max(.2, .07 * min(S.bbox(p.outline)[2] - S.bbox(p.outline)[0], S.bbox(p.outline)[3] - S.bbox(p.outline)[1])))
    c.drop = drop
    for r in B.rings_at(p, e):
        ring = [sh.on(k + j, sh.past(k + j, False, E[k + j], E[sh.prev[k + j]]), -E[k + j], e)[:2] for j in range(len(r))]
        rings.append(ring)
        sh.tag("eaves", slot)
        for j in range(len(ring)):
            a, b = ring[j], ring[(j + 1) % len(ring)]
            s = math.dist(a, b)
            if s < 1e-4:
                continue
            i = k + j
            trim = FRAME if o >= .06 or p.body == "posts" else LEAD
            if E[i] > 0 or h > .05 or p.body == "posts":
                m.face([(*a, top - drop), (*b, top - drop), (*b, top), (*a, top)], trim if E[i] > 0 else wall, [(0, 0), (s, 0), (s, drop), (0, drop)])
            else:
                m.face([(*a, e), (*b, e), (*b, top), (*a, top)], wall, [(0, e), (s, e), (s, top), (0, top)])
            if E[i] > 0 and p.body != "posts":
                q = [(*sh.corner(i, e), top - drop), (*sh.corner(i, e, True), top - drop), (*b, top - drop), (*a, top - drop)]
                m.face(q, trim)
        k += len(r)
    sh.tag("roof", slot)
    for r in BR._holes([list(q) for q in rings]):
        m.face([(x, y, top) for x, y in r], look, [(x, y) for x, y in r])
        if p.body == "posts":
            m.face([(x, y, top - drop) for x, y in reversed(r)], ("frame", "{gutter}"))
    return c


def _coping(sh: Shell, i, a, b, z, t) -> None:
    """The lid of a parapet: metal, stone, tiles, or a balustrade on it."""
    word = sh.det.get("coping", "metal")
    m = sh.m
    e = 0.0 if sh.role[i] in ("party", "joint") or not sh.near else {"metal": .025, "none": 0.0}.get(word, .05)
    h = {"metal": .05, "none": 0.0}.get(word, .08)
    look = LEAD if word == "metal" else ("wall", "{wall}") if word == "none" else ("ridge", "{roof}") if word == "tile" and not sh.house.look(sh.p, "roof").startswith(("bitumen", "gravel", "green")) else TRIM
    k = [j for j in (sh.prev[i], sh.next[i])]
    ep = [0.0 if sh.role[j] in ("party", "joint") or not sh.near else {"metal": .025, "none": 0.0}.get(word, .05) for j in k]
    p0, p1 = sh.on(i, sh.past(i, False, e, ep[0]), -e, z), sh.on(i, sh.past(i, True, e, ep[1]), -e, z, True)
    s = math.dist(p0, p1)
    inn = [(*a, z), (*b, z)]
    if h:
        d = sh.d[i]
        o = sh.out[i]
        w = .03 if sh.near else 0.0
        t0, t1 = (w * max(-3.0, min(3.0, math.tan(sh.turn(i, end) / 2))) for end in (False, True))      # its mitres
        A, C = (a[0] - o[0] * w + d[0] * t0, a[1] - o[1] * w + d[1] * t0, z), (b[0] - o[0] * w - d[0] * t1, b[1] - o[1] * w - d[1] * t1, z)
        if math.dist(A, C) < .02 or (C[0] - A[0]) * d[0] + (C[1] - A[1]) * d[1] < 0:
            A, C = inn
        m.face([p0, p1, (*p1[:2], z + h), (*p0[:2], z + h)], look, [(0, 0), (s, 0), (s, h), (0, h)])
        m.face([C, A, (*A[:2], z + h), (*C[:2], z + h)], look)
        w0, w1 = sh.corner(i, sh.eaves), sh.corner(i, sh.eaves, True)
        if e > 0 and sh.near:
            m.face([(*w0, z), (*w1, z), p1, p0], look)
            m.face([(*b, z), (*a, z), A, C], look)
        inn = [A, C]
    m.face([(*p0[:2], z + h), (*p1[:2], z + h), (*inn[1][:2], z + h), (*inn[0][:2], z + h)], look, [(0, 0), (s, 0), (s, t), (0, t)])
    if word == "balustrade" and sh.near and s > .8:
        from .balconies import railing
        sh.tag("rail", sh.p.id)
        q0, q1 = sh.on(i, .15, t / 2, z), sh.on(i, -.15, t / 2, z, True)
        railing(m, "bars", [q0[:2], q1[:2]], z + h, z + h + .8, sh.level, sh.house.said)


# ----------------------------------------------------------------------------------------------------------------------
# dormers
# ----------------------------------------------------------------------------------------------------------------------

def dormers(sh: Shell, c: Cover) -> None:
    for k, d in enumerate(sh.p.roof.dormers):
        i = d["wall"]
        if i in c.tan and i < len(sh.edges):
            _dormer(sh, c, k, d, i, c.tan[i])


def _dormer(sh, c, k, d, i, tan) -> None:
    m, near, full = sh.m, sh.near, sh.full
    item = next((v for v in sh.house.items.values() if sh.p.id == "main"
                 and d in v["detail"].get("dormers", ())), None)
    slot = "growth/" + item["id"] if item else f"{sh.p.id}/dormer/{k}"
    w, h, form, e = float(d["w"]), float(d["h"]), d.get("form", "flat"), sh.eaves
    x0, x1 = d["at"] - w / 2, d["at"] + w / 2
    sill = item["z0"] - e if item else .35 + thick(sh) + .10
    fall = item["detail"]["fall"] if item else 0.
    z0, z1 = e + sill, e + sill + h
    s = .35 / tan if item else max(.02, .35 / tan - (.05 if tan > 2 else 0.0))                  # on a steep roof the pane stays in front of the tiles
    lift = c.lift

    def back(z):                                                          # where a height meets the roof
        return (z - e - lift + .02) / tan
    t = .14 if form == "flat" else .09
    if item:
        z1 -= t  # the dated height includes the roof skin
    ov, front = (.12, .16) if form == "flat" else (.12, .18)
    cx = d["at"]
    model = RP.choice(sh, RP.brow, d, k) if not item else None
    if model == "M08":
        # The common tangent between two 350 mm arcs leaves thickness on the steep fold.
        t, front = 0.09, 0.12
        steps = 5 if full else 3 if near else 1
        bend = math.atan2(h - 0.70, 0.80) + math.asin(0.70 / math.hypot(0.80, h - 0.70))
        arc = [(math.sin(j * bend / steps) * 0.35, (1 - math.cos(j * bend / steps)) * 0.35) for j in range(steps + 1)]
        wing = [(a, z1 - h) for a, h in arc] + [(0.80 - a, z0 + h) for a, h in reversed(arc)]
        line = [(x0 - a, z) for a, z in reversed(wing)] + [(x1 + a, z) for a, z in wing]
    elif model in ("M03", "M04"):
        t, front = 0.11, 0.21
        rise = min(0.38, w * 0.17)
        line = [(x0 - ov, z1), (cx, z1 + rise), (x1 + ov, z1)]
        if model == "M03":
            line[1:2] = [(cx - w / 4, z1 + rise), (cx - 0.08, z1), (cx + 0.08, z1), (cx + w / 4, z1 + rise)]
    elif form == "flat":
        line = [(x0 - ov, z1), (x1 + ov, z1)]
    elif form == "round":
        r = w / 2 + ov
        rise = min(.42 * w, .5)
        z1 = max(z1 - rise * .6, z0 + .4)
        line = [(cx - r * math.cos(math.pi * a / 6), z1 + rise * math.sin(math.pi * a / 6)) for a in range(7)]
    else:
        p = math.radians(38)
        rise = math.tan(p) * w / 2
        z1 = max(z1 - rise * .35, z0 + .4)
        dz = math.tan(p) * ov
        line = [(x0 - ov, z1 - dz), (cx, z1 + rise), (x1 + ov, z1 - dz)]
    if model == "M02":
        front = 0.24
    slope = min(0.15, 0.3 * tan) if model == "M01" else 0.025 if model == "M03" else 0
    # The fall starts at the jamb line. Drop the leading edge by its overhang.
    if slope:
        line = [(x, z - slope * front) for x, z in line]

    def cap(x, z):
        if slope:
            run = (z - e - lift + 0.02 - tan * (s - front)) / (tan - slope)
            return sh.on(i, x, s - front + run, z + slope * run)
        if not fall:
            return sh.on(i, x, max(back(z), s - front + .02), z)
        run = item["detail"]["run"]
        return sh.on(i, x, s + run, z + fall*run)

    sh.tag("dormer", slot)
    side = ("gable", "{gable}") if form in ("gable", "hip", "round") and sh.house.look(sh.p, "gable").startswith(("render", "lime", "boards", "wall_tiles")) else ("frame", "{frame}")
    y0 = s
    zf = z0 - .02
    if model == "M08":
        for x, sign in ((x0, -1), (x1, 1)):
            for (a, z), (b, h) in zip(wing, wing[1:]):
                q = [sh.on(i, x + sign * u, s, level) for u, level in ((a, zf), (b, zf), (b, h), (a, z))]
                m.face(q if sign > 0 else q[::-1], side)
    for x, flip in (() if model == "M08" else ((x0, False), (x1, True))):  # the cheeks
        q = [sh.on(i, x, max(back(zf), 0.0) if back(zf) > y0 else y0, zf), sh.on(i, x, y0, zf), sh.on(i, x, y0, z1), cap(x, z1 - slope*front)]
        q = [a for j, a in enumerate(q) if math.dist(a, q[j - 1]) > 1e-4]
        sh.m.face(q if not flip else q[::-1], side)
    # the front: a window in a frame
    # The structural sill stays put. The exposed frame clears both the
    # covering and apron, independently of the drawing distance.
    fw, fz = .09, (thick(sh) + .12 if item else .06)
    ww, hh = w - 2 * fw, z1 - z0 - fz - .08
    P = [(x0, zf), (x1, zf), (x1, z1), *([(cx, z1 + rise * .97)] if form == "gable" else []), *([(cx + w / 2 * math.cos(math.pi * a / 6), z1 + rise * .93 * math.sin(math.pi * a / 6)) for a in range(1, 6)] if form == "round" else []), (x0, z1)]
    look = ("frame", "{frame}") if side[0] == "frame" or form == "flat" else side
    if ww > .25 and hh > .25 and near:
        from .shell import cells
        for q in cells(P, [(x0 + fw, x1 - fw, z0 + fz, z0 + fz + hh)]):
            m.face([sh.on(i, x, y0, z) for x, z in q], look, [(x, z) for x, z in q])
        from .. import building_styles as ST
        words = {**ST.piece(sh.b, d.get("letter", "W")), "depth": .04, "lintel": "none", "ledge": "none", "surround": "none", "shutters": "none", "head": "flat",
                 "leaves": max(1, round(ww / .62)), "rail": "none"}
        for x in ("box", "balcony", "over", "beside", "recess"):
            words.pop(x, None)
        words = {k2: v for k2, v in words.items() if k2 not in ("kind", "w", "h", "sill", "share", "else")}
        if model == "M03":
            words["leaves"] = 2
        variant = sh.house.variant(sh.p, slot, sh.level) if RP.enabled(sh.b) else {}
        key, piece = opening("window", round(ww, 2), round(hh, 2), sh.level, words, use=sh.house.use, **variant)
        sh.house.put(sh, i, key, piece, x0 + fw, z0 + fz, slot, y=y0, looks={})
    else:
        m.face([sh.on(i, x, y0, z) for x, z in P], look)
        m.tag = m.tag // 64 * 64 + 4
        q = [(x0 + fw, z0 + fz), (x1 - fw, z0 + fz), (x1 - fw, z1 - .1), (x0 + fw, z1 - .1)]
        m.face([sh.on(i, x, y0 - .01, z) for x, z in q], ("glass", sh.house.use), [(x, z) for x, z in q], pane=[(x - q[0][0], z - q[0][1]) for x, z in q],
               window=(max(ww, .1), max(hh, .1), sh.house.number(slot)))
        sh.tag("dormer", slot)
    # its roof
    yf = y0 if fall else y0 - front
    if model in ("M02", "M03", "M04"):
        casing = Mesh(m.tag)
        if model in ("M02", "M04"):
            width = 0.15 if model == "M02" else 0.08
            for a, b in ((x0 + 0.08 - width, x0 + 0.08), (x1 - 0.08, x1 - 0.08 + width)):
                # The wider box fins project past the cheeks, so their backs are exposed.
                casing.box(
                    a,
                    b,
                    yf,
                    y0 + 0.004,
                    zf,
                    z1 - 0.07 if model == "M04" else z1,
                    look,
                    skip="u" if model == "M02" else "bu",
                )
            if model == "M04":
                casing.box(x0 - 0.008, x1 + 0.008, yf - 0.01, y0 + 0.005, z1 - 0.07, z1 + 0.025, look, skip="b")
        if model in ("M03", "M04"):
            for j in range(0, len(line) - 1, 3):
                casing.slab(
                    [(line[j][0], z1), (line[j + 2][0], z1), (line[j + 1][0], z1 + rise)],
                    y0,
                    y0 + 0.032,
                    look,
                    back=True,
                    open_=(0,),
                )
            if model == "M03":
                casing.box(cx - 0.035, cx + 0.035, y0 - 0.058, y0 + 0.01, z0, z1, look)
        m.add(casing, sh.on(i, 0, 0, 0), sh.d[i])
    cover = LEAD if form in ("flat", "round") else ROOF
    hip = form == "hip"
    under, over = line, [(x, z + t) for x, z in line]

    def yof(j, z):
        return yf + (rise + dz) / math.tan(math.radians(50)) if hip and j == 1 else yf
    run = 0.0
    trim = ("frame", "{frame}")
    for j in range(len(line) - 1):
        a, b, A, C = under[j], under[j + 1], over[j], over[j + 1]
        n = math.dist(a, b)
        top = [sh.on(i, A[0], yof(j, A[1]), A[1]), sh.on(i, C[0], yof(j + 1, C[1]), C[1]), cap(*C), cap(*A)]
        far = max(back(z1 + (rise if form != "flat" else 0)), .5)
        if form in ("gable", "hip"):                                       # v up the slope, u along the ridge
            v0, v1 = (0.0, n) if j == 0 else (n, 0.0)
            uv = [(yof(j, 0), v0), (yof(j + 1, 0), v1), (back(C[1]), v1), (back(A[1]), v0)]
        else:
            uv = [(run, 0), (run + n, 0), (run + n, far), (run, far)]
        m.face(top, cover, uv, top=n if form in ("gable", "hip") else 99.0, smooth=form == "round")
        low = [sh.on(i, b[0], yof(j + 1, 0), b[1]), sh.on(i, a[0], yof(j, 0), a[1]), cap(*a), cap(*b)]
        m.face(low, trim)
        if not hip:
            m.face([sh.on(i, a[0], yf, a[1]), sh.on(i, b[0], yf, b[1]), sh.on(i, C[0], yf, C[1]), sh.on(i, A[0], yf, A[1])], trim, smooth=False)
        run += n
    if hip:
        a, b, A, C = under[0], under[2], over[0], over[2]
        ap = sh.on(i, over[1][0], yof(1, 0), over[1][1])
        n = math.dist(A, C)
        v = math.hypot(over[1][1] - A[1], yof(1, 0) - yf)
        m.face([sh.on(i, A[0], yf, A[1]), sh.on(i, C[0], yf, C[1]), ap], cover, [(0, 0), (n, 0), (n / 2, v)], top=n)
        m.face([sh.on(i, a[0], yf, a[1]), sh.on(i, b[0], yf, b[1]), sh.on(i, C[0], yf, C[1]), sh.on(i, A[0], yf, A[1])], trim)
        m.face([sh.on(i, b[0], yf, b[1]), sh.on(i, a[0], yf, a[1]), sh.on(i, under[1][0], yof(1, 0), under[1][1])], trim)
    for (x, za), zb, flip in ((under[0], over[0][1], False), (under[-1], over[-1][1], True)):
        q = [cap(x, za), sh.on(i, x, yf, za), sh.on(i, x, yf, zb), cap(x, zb)]
        m.face(q if not flip else q[::-1], trim)
    if sh.close:
        if model in ("M03", "M04"):
            for (x, z), (u, h) in zip(over, over[1:]):
                m.tube([sh.on(i, x, yf, z), sh.on(i, u, yf, h)], 0.016, LEAD, 4, RP.CAPS)
        if model:
            for x in (x0, x1):
                m.tube([sh.on(i, x, y0 - 0.008, z) for z in (z0, z1)], 0.013, trim, 4, RP.CAPS)
        RP.dormer(sh, c, i, x0, x1, y0, z1, yf, over, slot)
        return
    if full:                                                               # lead where it stands on the tiles
        sh.tag("flashing", slot)
        m.face([sh.on(i, x0 - .04, y0 - .13, z0 + lift - .13 * tan + .012), sh.on(i, x1 + .04, y0 - .13, z0 + lift - .13 * tan + .012), sh.on(i, x1 + .04, y0 - .002, z0 + lift + .012),
                sh.on(i, x0 - .04, y0 - .002, z0 + lift + .012)], LEAD)


# ----------------------------------------------------------------------------------------------------------------------
# chimneys
# ----------------------------------------------------------------------------------------------------------------------

def chimneys(sh: Shell, c: Cover) -> None:
    line = [e[0][0] for i, e in enumerate(sh.edges) if sh.role[i] == "party" and abs(e[0][0] - e[1][0]) < 1e-6]
    for k, (x, y, w, d, above) in enumerate(sh.p.roof.chimneys):
        low = [c.z(x + a * w / 2 * .98, y + b * d / 2 * .98) for a in (-1, 1) for b in (-1, 1)]
        low = [z for z in low if z is not None]
        z0 = (min(low) if low else sh.eaves) - .15
        z1 = c.top + (c.lift if sh.p.roof.type != "flat" else 0.0) + above
        x0, x1 = x - w / 2, x + w / 2
        a = next((v for v in line if -.001 < x0 - v < .1), None)              # half of a stack on a shared wall reaches the line …
        e = next((v for v in line if -.001 < v - x1 < .1), None)
        first = len(sh.m.V)
        _chimney(sh, c, k, x0 if a is None else a, x1 if e is None else e, y - d / 2, y + d / 2, z0, z1)
        if a is not None or e is not None:                                     # … and nothing of it goes over it
            lo, hi = -1e9 if a is None else a, 1e9 if e is None else e
            sh.m.V[first:] = [(min(max(v[0], lo), hi), v[1], v[2]) for v in sh.m.V[first:]]


def _chimney(sh, c, k, x0, x1, y0, y1, z0, z1) -> None:
    m = sh.m
    item = sh.house.items.get("chimney")
    added = item and sh.p.id == "main" and k == len(sh.p.roof.chimneys) - 1
    slot = "growth/chimney" if added else f"{sh.p.id}/chimney/{k}"
    look = ("chimney", "{chimney}")
    sh.tag("chimney", slot)
    w, d = x1 - x0, y1 - y0
    c4 = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    run = 0.0
    for a, b in zip(c4, c4[1:] + c4[:1]):
        s = math.dist(a, b)
        m.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], look, [(run, z0), (run + s, z0), (run + s, z1), (run, z1)], top=z1)
        run += s
    word = sh.det.get("chimney_top", "plain")
    lid = [(*p, z1) for p in c4]
    if not sh.near:
        m.face(lid, look)
        return
    fn = find("chimney", word, sh.house.said)
    treatment = RP.choice(sh, RP.terminal, slot) if sh.close and not added else None
    if treatment and min(w, d) >= 0.26:
        RP.stack(sh, slot, (x0, x1, y0, y1), z1, treatment, look)
    elif sh.close and word in ("plain", "tall_pots", "band", "pots"):
        RP.pots(sh, slot, x0, x1, y0, y1, z1, word, look)
    elif fn:
        fn(sh, m, look, x0, x1, y0, y1, z1, w, d)
    if sh.close and sh.p.roof.type != "flat":
        RP.flashing(sh, c, c4, slot)
        return
    if sh.full and sh.p.roof.type != "flat":                               # lead round its foot
        sh.tag("flashing", slot)
        e = .012
        for a, b in zip(c4, c4[1:] + c4[:1]):
            za, zb = c.z(*a), c.z(*b)
            if za is None or zb is None:
                continue
            o = ((b[1] - a[1]) / math.dist(a, b), -(b[0] - a[0]) / math.dist(a, b))
            p, q = (a[0] + o[0] * e, a[1] + o[1] * e), (b[0] + o[0] * e, b[1] + o[1] * e)
            m.face([(*p, za - .05), (*q, zb - .05), (*q, zb + .14), (*p, za + .14)], LEAD)


def _slab(m, x0, x1, y0, y1, z0, z1, look, open_top=False) -> None:
    m.box(x0, x1, y0, y1, z0, z1, look)


def ch_plain(sh, m, look, x0, x1, y0, y1, z, w, d) -> None:
    _slab(m, x0 - .05, x1 + .05, y0 - .05, y1 + .05, z, z + .07, ("sill", "concrete grey"))
    _flues(sh, m, x0, x1, y0, y1, z + .07, .1)


def _flues(sh, m, x0, x1, y0, y1, z, h) -> None:
    if not sh.full:
        return
    sh_tag = m.tag
    m.tag = m.tag // 64 * 64 + 31
    long = x1 - x0 >= y1 - y0
    n = max(1, round(max(x1 - x0, y1 - y0) / .32))
    for k in range(n):
        t = (k + .5) / n
        x, y = (x0 + (x1 - x0) * t, (y0 + y1) / 2) if long else ((x0 + x1) / 2, y0 + (y1 - y0) * t)
        r = min(.09, min(x1 - x0, y1 - y0) * .32)
        m.lathe([(r, z), (r, z + h)], ("ridge", "tiles_flat red"), (x, y), 8, caps=(False, False))
        m.lathe([(r * .8, z + h), (r, z + h)][::-1], ("ridge", "tiles_flat red"), (x, y), 8, smooth=False, caps=(False, False))
        m.face([(x + r * .8 * math.cos(math.pi * (j + .5) / 4), y + r * .8 * math.sin(math.pi * (j + .5) / 4), z + h - .003) for j in range(8)], ("dark", ""))
    m.tag = sh_tag


def ch_band(sh, m, look, x0, x1, y0, y1, z, w, d) -> None:
    """Two courses that stand out, a slab, the flues."""
    if sh.full:
        for a, b, e in ((-.42, -.30, .022), (-.16, -.08, .022), (-.08, 0.0, .044)):
            m.box(x0 - e, x1 + e, y0 - e, y1 + e, z + a, z + b, look)
    else:
        m.box(x0 - .035, x1 + .035, y0 - .035, y1 + .035, z - .16, z, look)
    _slab(m, x0 - .02, x1 + .02, y0 - .02, y1 + .02, z, z + .05, ("sill", "concrete grey"))
    _flues(sh, m, x0, x1, y0, y1, z + .05, .22)


def ch_pots(sh, m, look, x0, x1, y0, y1, z, w, d) -> None:
    """Clay pots in a row."""
    m.box(x0 - .04, x1 + .04, y0 - .04, y1 + .04, z - .14, z, look)
    m.box(x0 - .01, x1 + .01, y0 - .01, y1 + .01, z, z + .06, ("sill", "concrete grey"))
    m.tag = m.tag // 64 * 64 + 31
    long = w >= d
    n = max(1, round(max(w, d) / .3))
    clay = ("ridge", "tiles_flat orange")
    sides = 10 if sh.full else 5
    for k in range(n):
        t = (k + .5) / n
        x, y = (x0 + w * t, (y0 + y1) / 2) if long else ((x0 + x1) / 2, y0 + d * t)
        g = z + .06
        prof = [(.10, g), (.085, g + .28), (.105, g + .31), (.105, g + .36)] if sh.full else [(.10, g), (.095, g + .36)]
        m.lathe(prof, clay, (x, y), sides, caps=(False, False))
        m.face([(x + .1 * math.cos(2 * math.pi * (j + .5) / sides), y + .1 * math.sin(2 * math.pi * (j + .5) / sides), g + .355) for j in range(sides)], ("dark", ""))


def ch_hood(sh, m, look, x0, x1, y0, y1, z, w, d) -> None:
    """A small tiled roof on four low piers."""
    e = .05
    m.box(x0 - .03, x1 + .03, y0 - .03, y1 + .03, z - .06, z, look)
    m.face([(x0, y0, z + .002), (x1, y0, z + .002), (x1, y1, z + .002), (x0, y1, z + .002)], ("dark", ""))
    s = .11
    for a in (x0, x1 - s):
        for b in (y0, y1 - s):
            m.box(a, a + s, b, b + s, z, z + .22, look, skip="ud")
    X0, X1, Y0, Y1, Z = x0 - e, x1 + e, y0 - e, y1 + e, z + .22
    t, rise = .05, min(w, d) * .28
    m.box(X0, X1, Y0, Y1, Z, Z + t, ("ridge", "{roof}"), skip="u")
    Z += t
    if w >= d:
        c = (Y0 + Y1) / 2
        r0, r1 = (X0, c, Z + rise), (X1, c, Z + rise)
        fs = [[(X0, Y0, Z), (X1, Y0, Z), r1, r0], [(X1, Y1, Z), (X0, Y1, Z), r0, r1]]
        ends = [[(X0, Y1, Z), (X0, Y0, Z), r0], [(X1, Y0, Z), (X1, Y1, Z), r1]]
    else:
        c = (X0 + X1) / 2
        r0, r1 = (c, Y0, Z + rise), (c, Y1, Z + rise)
        fs = [[(X1, Y0, Z), (X1, Y1, Z), r1, r0], [(X0, Y1, Z), (X0, Y0, Z), r0, r1]]
        ends = [[(X0, Y0, Z), (X1, Y0, Z), r0], [(X1, Y1, Z), (X0, Y1, Z), r1]]
    for f in fs:
        n, v = math.dist(f[0], f[1]), math.dist(f[1], f[2])
        m.face(f, ROOF, [(0, 0), (n, 0), (n, v), (0, v)], top=v)
    for f in ends:
        m.face(f, look)
    if sh.full:
        m.tube([r0, r1], .055, RIDGE, n=8, caps=(True, True))


PIECES = {"chimney/plain": ch_plain, "chimney/band": ch_band, "chimney/pots": ch_pots, "chimney/hood": ch_hood}
