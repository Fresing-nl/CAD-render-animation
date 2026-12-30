"""How the parts of a cab are drawn (task 0903b): **flat, then bent**. A part is drawn from its slot's zero as if the cab were a flat board – (out, across, up) – with the
kit's own words and ``soft`` (a plate with round edges). ``Draw.put`` lays it onto the cab's own surface, takes as few triangles as the bend needs and works the normals
out from the surface itself, so one drawing fits every cab and shines as evenly as the cab beside it. ``Draw.fix`` sets what does not bend (a lamp's bowl).

    d = Draw(v)
    d.put(soft("BUMPER", v.finish, d.region(d.holes(.004)), .0, .12, .020), over=ledge)
    return d.done()

At a side (``Draw(v, "side")``) across = along the vehicle, x. ``over(a, b)`` = metres the surface stands further out there: a shoulder, a fold, a lip.
"""
from __future__ import annotations

import math

import numpy as np

from ..cab_kit import _one, curve, less, span, sym                                                     # noqa: F401
from ..coarse import once, pick
from ..kit import FRONT, Model, Part, bar, circle, cross, m3, part, plate, prism, rbox, rect, rect_sd, revolve, rounded, smoothstep, triangles, tube          # noqa: F401
from ..parts import Lamp, bowl, fr_badge, lamp_over, number_plate, round_lamp, tagged                   # noqa: F401
from ..slots import LIMIT, box
from ..spec import Field, Option

FORE = (1.0, 0.0, 0.0)
ROUND = m3.JoinType.Round


# --------------------------------------------------------------------------------------------- choices many parts have
PAINT = {"body": "As the cab", "half": "Half painted", "grey": "Plastic grey", "black": "Black", "gloss": "Shiny black", "alu": "Aluminium", "steel": "Steel", "chrome": "Chrome", "smoke": "Tinted"}
MAT = {"body": "body", "grey": "grey", "black": "black", "gloss": "gloss", "alu": "alu", "steel": "steel", "chrome": "chrome", "smoke": "smoke", "half": "body"}


def colours(*ids, id="colour", label="Colour"):
    """A choice of colours: the first is what it has when nothing is said."""
    return Field(id, label, tuple(Option(i, PAINT[i], 3.0 if k == 0 else 1.0) for k, i in enumerate(ids)))


# --------------------------------------------------------------------------------------------- flat shapes: x = out, y = across, z = up
def _contours(cs):
    return [np.asarray(p, float) for p in cs.to_polygons()]


def _corners(p):
    """A closed line's outward directions at both ends of each edge, corners sharper than 40 degrees kept."""
    e = np.roll(p, -1, 0) - p
    n = np.stack([e[:, 1], -e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
    m, k = np.roll(n, 1, 0), np.roll(n, -1, 0)
    a, b = np.where((np.einsum("ij,ij->i", n, m) > .766)[:, None], n + m, n), np.where((np.einsum("ij,ij->i", n, k) > .766)[:, None], n + k, n)
    return a / np.linalg.norm(a, axis=1, keepdims=True), b / np.linalg.norm(b, axis=1, keepdims=True)


def soft(name, mat, region, out=0.0, deep=.02, r=.004, steps=None, wall=None):
    """A plate cut to ``region`` (an outline or a cross-section), its front ``out`` before the surface, its edges ``deep`` long and rounded by ``r``. Open behind: nobody sees it there.
    ``wall`` = another material for the edges, for what is seen into a hole."""
    from ..kit import LEVEL
    cs = region if isinstance(region, m3.CrossSection) else cross(region)
    light = LEVEL[0] == "light"
    if light:
        cs, r = cs.simplify(.006), 0.0
    r = min(r, deep)
    k = 0 if r <= 0 else steps or (1 if r < .006 else 2 if r < .014 else 3)
    lines, w = [cs], [out - r]
    for t in np.linspace(0, math.pi / 2, k + 1)[1:]:
        q = cs.offset(-r * (1 - math.cos(t)), ROUND if r > .003 else m3.JoinType.Miter, 2.0, 24)      # (a hair's edge needs no round corners: a comb would cost three times as much)
        if q.is_empty():
            break
        lines.append(q), w.append(out - r + r * math.sin(t))
    V, T, N, n = [], [], [], 0

    def add(v, t, m):
        nonlocal n
        V.append(v), T.append(np.asarray(t, int) + n), N.append(m)
        n += len(v)
    top = _contours(lines[-1])
    if top:
        P = np.concatenate(top)
        add(np.column_stack([np.full(len(P), w[-1]), P]), m3.triangulate(top), np.tile(FORE, (len(P), 1)))
    for i in range(len(lines) - 1):                                            # the round edge, ring by ring
        a, b = _contours(lines[i]), _contours(lines[i + 1])
        tilt = [math.pi / 2 * j / (len(lines) - 1) for j in (i, i + 1)]
        ring = _contours(lines[i] - lines[i + 1])
        if not ring:
            continue
        P = np.concatenate(ring)
        A = np.concatenate(a)
        D = np.concatenate([_mean(q) for q in a])
        B = np.concatenate(b)
        E = np.concatenate([_mean(q) for q in b])
        da, ia = _near(P, A)
        db, ib = _near(P, B)
        low = da <= db
        h = np.where(low[:, None], D[ia], E[ib])
        t = np.where(low, tilt[0], tilt[1])
        add(np.column_stack([np.where(low, w[i], w[i + 1]), P]), m3.triangulate(ring), np.column_stack([np.sin(t), h * np.cos(t)[:, None]]))
    faces = Part(name, mat, np.concatenate(V), np.concatenate(T), np.concatenate(N))
    if deep - r <= 1e-6:
        return [faces]
    V, T, N, n = [], [], [], 0
    for p in _contours(cs):
        a, b = _corners(p)
        q, m = np.roll(p, -1, 0), len(p)
        i = np.arange(m)
        add(np.concatenate([np.column_stack([np.full(m, z), u]) for z, u in ((out - r, p), (out - r, q), (out - deep, q), (out - deep, p))]),
            np.concatenate([np.stack([i, i + 3 * m, i + 2 * m], 1), np.stack([i, i + 2 * m, i + m], 1)]), np.column_stack([np.zeros(4 * m), np.concatenate([a, b, b, a])]))
    edge = Part(name, wall or mat, np.concatenate(V), np.concatenate(T), np.concatenate(N))
    return [faces, edge] if wall else [Part(name, mat, np.concatenate([faces.V, edge.V]), np.concatenate([faces.T, edge.T + len(faces.V)]), np.concatenate([faces.N, edge.N]))]


def _mean(p):
    a, b = _corners(p)
    m = a + np.roll(b, 1, 0)
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)


def _near(P, Q):
    d = ((P[:, None] - Q[None]) ** 2).sum(-1)
    i = d.argmin(1)
    return d[np.arange(len(P)), i], i


def inset(region, d):
    cs = region if isinstance(region, m3.CrossSection) else cross(region)
    return cs.offset(d, ROUND, 2.0, 24) if d > 0 else cs.offset(d, m3.JoinType.Miter, 2.0, 24)


def ring(region, w, gap=0.0):
    """A frame ``w`` wide inside the edge of a region."""
    return inset(region, -gap) - inset(region, -gap - w)


def biggest(cs):
    return max(_contours(cs), key=lambda p: abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])))


def slab(b0, b1, a=3.0):
    """Everything between two heights."""
    return cross([(-a, b0), (a, b0), (a, b1), (-a, b1)])


def upright(a0, a1, b=3.0):
    """Everything between two places across, on both sides."""
    return cross([(a0, -b), (a1, -b), (a1, b), (a0, b)]) + cross([(-a1, -b), (-a0, -b), (-a0, b), (-a1, b)])


def edge_line(outline, n=60):
    from ..parts import resample
    return resample(np.asarray(outline, float), n)


# --------------------------------------------------------------------------------------------- onto the cab
class Draw:
    def __init__(self, v, look="front"):
        self.v, self.look, self.parts, self.lamps, self.doors, self.drawn, self.deepest = v, look, [], [], {}, [], -9.0
        got = v._got
        self.bow, self.lean = (curve(t) if len(t) > 1 else (lambda q: 0.0 * np.asarray(q, float)) for t in (got.get("bow", ()), got.get("lean", ())))
        self.tol, self.turn = v.pick(.0005, .0016, .010), v.pick(.05, .14, .60)
        if "outline" in got:
            (self.a0, self.a1), (self.b0, self.b1) = box(v)
            self.wide, self.high = self.a1 - self.a0, self.b1 - self.b0
            self.outline = np.asarray(v.outline, float)

    # ---- the place
    def surface(self, a, b, over=None):
        d = self.bow(a) + self.lean(b)
        return d + over(np.asarray(a, float), np.asarray(b, float)) if over else d

    def region(self, less_=None, gap=0.0):
        cs = inset(self.outline, -gap) if gap else cross(self.outline)
        return cs if less_ is None else cs - less_

    def holes(self, gap=.004, *only):
        """What must stay open: the openings of the lamps and grilles cut into this part."""
        out = m3.CrossSection()
        for i, o in self.v.holes:
            if not only or i in only:
                out = out + inset(np.asarray(o, float), gap)
        return out

    def at(self, a, b, out=0.0, over=None):
        x = float(self.surface(np.array([a]), np.array([b]), over)[0]) + out
        return np.array([x, a, b])

    def share(self, u, w):
        """A place in the outline: ``u`` from its inner to its outer edge at the height ``w`` (0 … 1)."""
        b = self.b0 + w * self.high
        got = span(self.outline, b) or (self.a0, self.a1)
        return got[0] + u * (got[1] - got[0]), b

    # ---- laying on
    def put(self, *parts, over=None, lamp=""):
        """Flat shapes bent onto the surface."""
        got = []
        for p in _flat(parts):
            q = self._bend(p, over)
            got.append(q)
            self.drawn.append((q, p, over))
        if lamp:
            tagged(got, *lamp) if isinstance(lamp, tuple) else tagged(got, lamp, "face")
        self.parts += got
        return got

    def _bend(self, p, over):
        V, N, T = self.bent(p.V, p.N, p.T, over)
        q = Part(p.name, p.mat, V, T, N, p.node, p.lamp)
        q.zone = p.zone
        return self._side(q)

    def fix(self, *parts, at=(0.0, 0.0), out=0.0, over=None, turn=None, lamp=""):
        """Shapes that keep their form, set at a place on the surface."""
        got = [self._side(p.moved(np.eye(3) if turn is None else turn, self.at(*at, out, over))) for p in _flat(parts)]
        if lamp:
            tagged(got, *lamp)
        self.parts += got
        return got

    def free(self, *parts):
        """Shapes drawn from the slot's zero in the vehicle's own directions."""
        self.parts += _flat(parts)
        return _flat(parts)

    def _side(self, p):
        if self.look != "side":
            return p
        q = Part(p.name, p.mat, p.V[:, [1, 0, 2]], p.T[:, ::-1], p.N[:, [1, 0, 2]], p.node, p.lamp, uv=p.uv)
        q.zone = p.zone
        return q

    def bent(self, V, N, T, over=None):
        V, N, T = np.asarray(V, float), np.asarray(N, float), np.asarray(T, int)
        e = 1e-3

        def on(P, M):
            x, a, b = P.T
            s, s0 = self.surface(a, b, over), self.surface(a, b)
            ga, gb = (self.surface(a + e, b, over) - self.surface(a - e, b, over)) / (2 * e), (self.surface(a, b + e, over) - self.surface(a, b - e, over)) / (2 * e)
            Q = np.stack([M[:, 0], M[:, 1] - M[:, 0] * ga, M[:, 2] - M[:, 0] * gb], 1)
            return np.stack([np.maximum(x + s, s0 + self.deepest), a, b], 1), Q / np.maximum(np.linalg.norm(Q, axis=1, keepdims=True), 1e-9)
        P, Q = on(V, N)
        for _ in range(9 if self.v.close else 7 if self.v.near else 4):
            E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
            E = np.unique(E, axis=0)
            i, j = E.T
            m = (V[i] + V[j]) / 2
            nm = N[i] + N[j]
            nm = nm / np.maximum(np.linalg.norm(nm, axis=1, keepdims=True), 1e-9)
            p, q = on(m, nm)
            mean = Q[i] + Q[j]
            mean = mean / np.maximum(np.linalg.norm(mean, axis=1, keepdims=True), 1e-9)
            long = np.linalg.norm(P[i] - P[j], axis=1)
            t = [on(V[i] + (V[j] - V[i]) * k, nm)[0] - (P[i] + (P[j] - P[i]) * k) for k in (.25, .75)]        # (a fold that lies beside the middle)
            off = np.maximum(np.linalg.norm(p - (P[i] + P[j]) / 2, axis=1), .8 * np.maximum(*(np.linalg.norm(q_, axis=1) for q_ in t)))
            cut = (off > self.tol) | (np.linalg.norm(q - mean, axis=1) > self.turn) & (long > .02)
            cut &= long > .006
            if not cut.any():
                break
            new = {tuple(x): len(V) + k for k, x in enumerate(E[cut].tolist())}
            V, N, P, Q = np.concatenate([V, m[cut]]), np.concatenate([N, nm[cut]]), np.concatenate([P, p[cut]]), np.concatenate([Q, q[cut]])
            T = _split(T, new, P)
        return P, Q, T

    # ---- lamps
    def lens(self, name, kind, place, w, h, function="", out=0.0, round_=False):
        at = self.at(*place, out)
        self.lamps.append(Lamp(name, kind, tuple(at.tolist()), FORE, w, h, function or ("left" if kind == "indicator" else ""), round=round_))

    def glow(self, lamp, kind, parts, **kw):
        """These faces are that lamp's glass."""
        tagged(parts, lamp, "face" if not self.v.near else "source")
        self.lamps.append(lamp_over(lamp, kind, parts, function="left" if kind == "indicator" else "", **kw))
        return parts

    def bowl(self, lamp, kind, place, r, lens=True, out=0.0, deep=.75, name="HEAD LAMP"):
        c = self.at(*place, out)
        self.parts += bowl(name, lamp, c, r, deep * r, 1, lens)
        self.lamps.append(round_lamp(lamp, kind, c, r, function="left" if kind == "indicator" else ""))
        return c

    # ---- the end
    def done(self, keep=()) -> Model:
        """The part with no more triangles than its level may have, each shape as coarse as is seen least."""
        most = LIMIT[0 if self.v.close else 1 if self.v.near else 2]
        for _ in range(9):                                                     # first the bends as coarse as fits: drawn too fine and thinned after costs twenty times as long
            if triangles(self.parts) <= most or not self.drawn:
                break
            k = max(1.12, triangles(self.parts) / most)
            self.tol, self.turn = k * self.tol, k ** .5 * self.turn
            for q, p, over in self.drawn:
                n = self._bend(p, over)
                q.V, q.N, q.T = n.V, n.N, n.T
        parts = [p for p in self.parts if len(p.T)]
        if not self.v.near:
            parts = [p for p in parts if p.lamp or np.ptp(p.V, 0).max() > .16 and not p.name.startswith(keep or ("~",))]
        return Model(squeezed(parts, most, .0006 if self.v.near else .004), None, self.lamps, doors=self.doors, made=True)


def _split(T, new, P):
    out = []
    for a, b, c in T.tolist():
        x, y, z = new.get((min(a, b), max(a, b))), new.get((min(b, c), max(b, c))), new.get((min(c, a), max(c, a)))
        if x is None and y is None and z is None:
            out.append((a, b, c))
            continue
        while x is None or z is not None and y is None:
            a, b, c, x, y, z = b, c, a, y, z, x
        if y is None:
            out += [(a, x, c), (x, b, c)]
        elif z is None:                                                        # across the shorter way: no needles
            if np.sum((P[a] - P[y]) ** 2) <= np.sum((P[x] - P[c]) ** 2):
                out += [(x, b, y), (a, x, y), (a, y, c)]
            else:
                out += [(x, b, y), (a, x, c), (x, y, c)]
        else:
            out += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
    return np.array(out, int)


def _flat(parts):
    out = []
    for p in parts:
        out += _flat(p) if isinstance(p, (list, tuple)) else [p]
    return out


def squeezed(parts, most, off):
    """At most ``most`` triangles: every shape thinned by how far it is then really off, the same distance for all (as ``cab_kit.fewer``)."""
    if triangles(parts) <= most:
        return parts
    todo, seen = [], {}
    for p in parts:
        k = None
        if len(p.T) > 8 and p.uv is None:
            k = once(seen, p.V, _one(p.V)[p.T], np.zeros(len(p.T), int), .5 * off, 60 * off, grow=1.4)
        todo.append((p, k))
    count = lambda e: sum(len(p.T) if k is None else len(pick(k, e, whole=True)[2]) for p, k in todo)                  # noqa: E731
    while count(off) > most and off < .08:
        off *= 1.08
    out = []
    for p, k in todo:
        if k is not None:
            e, P, F, _lab, _used = pick(k, off, whole=True)
            if e > 0:
                if not len(F):
                    continue
                q = part(p.name, p.mat, P, F, 40, p.node)
                q.lamp, q.zone = p.lamp, p.zone
                p = q
        out.append(p)
    if triangles(out) > most:                                                  # still too many: the smallest go, never a lamp
        size = lambda p: np.linalg.norm(np.ptp(p.V, 0))                                                                # noqa: E731
        for p in sorted((p for p in out if not p.lamp), key=size):
            if triangles(out) <= most:
                break
            out = [q for q in out if q is not p]
    return out


# --------------------------------------------------------------------------------------------- things many parts have
def bars(name, mat, outline, zs, section, n=9, short=0.0):
    """Bars across an opening, flat: ``section`` = (out, up)."""
    out = []
    for z in zs:
        got = span(np.asarray(outline, float), z)
        if got and got[1] - got[0] > 2 * short + .02:
            y = np.linspace(got[0] + short, got[1] - short, 2)
            out.append(bar(name, mat, np.stack([0 * y, y, 0 * y + z], 1), section, FORE))
    return out


def posts(name, mat, outline, ys, section, short=0.0):
    """Bars up and down in an opening, flat: ``section`` = (out, across)."""
    o, out = np.asarray(outline, float)[:, ::-1], []
    for y in ys:
        got = span(o, y + 1e-4)
        if got and got[1] - got[0] > 2 * short + .02:
            out.append(bar(name, mat, np.array([[0, y, got[0] + short], [0, y, got[1] - short]]), section, FORE))
    return out


def honeycomb(region, cell=.05, web=.007, flat=1.0):
    """A region with six-sided holes; ``flat`` < 1 presses the cells together."""
    from ..kit import LEVEL
    cs = region if isinstance(region, m3.CrossSection) else cross(region)
    if LEVEL[0] == "light":
        return cs
    (a0, b0, a1, b1) = cs.bounds()
    r, h = cell / math.sqrt(3), cell
    k = np.radians(np.arange(0, 360, 60))
    hexa = np.stack([np.cos(k), np.sin(k)], 1) * (r - web / math.sqrt(3))
    holes = [hexa * [1, flat] + [a0 + 1.5 * r * i, b0 + flat * h * (j + (.5 if i % 2 else 0))] for i in range(int((a1 - a0) / (1.5 * r)) + 2) for j in range(int((b1 - b0) / (h * flat)) + 2)]
    return cs - (m3.CrossSection(holes) ^ cs.offset(-web, m3.JoinType.Miter, 2.0))


def slotted(region, cell=(.08, .03), web=.008, slant=.0, shift=True):
    """A region with rows of slots."""
    from ..kit import LEVEL
    cs = region if isinstance(region, m3.CrossSection) else cross(region)
    if LEVEL[0] == "light":
        return cs
    (a0, b0, a1, b1), (w, h) = cs.bounds(), cell
    a, b, s, holes = (w - web) / 2, (h - web) / 2, slant * (h - web) / 2, []
    for j in range(int((b1 - b0) / h) + 2):
        for i in range(int((a1 - a0) / w) + 2):
            y, z, k = a0 + (i + (.5 if shift and j % 2 else 0)) * w, b0 + (j + .5) * h, 1 if j % 2 else -1
            holes.append(np.array([(y - a - k * s, z - b), (y + a - k * s, z - b), (y + a + k * s, z + b), (y - a + k * s, z + b)]))
    return cs - (m3.CrossSection(holes) ^ cs.offset(-web, m3.JoinType.Miter, 2.0))


def studs(name, mat, places, r=.012, high=.008, n=6):
    """Bolt heads, flat."""
    return [revolve(name, mat, [(0, high), (r * .86, high), (r, high * .5), (r, 0)], n, "x").moved(t=(0, a, b)) for a, b in places]


def shoulder(at, soft_, out, up=True):
    """A step in the surface across the whole width: above (``up``) or below ``at`` it stands ``out`` further out, over ``soft_`` metres."""
    k = 1 if up else -1
    return lambda a, b: out * smoothstep(k * (b - at) / soft_ + .5)


def added(*fns):
    return lambda a, b: sum(f(a, b) for f in fns)


def plate_at(d, a, b, out=0.0, over=None):
    """The number plate on its holder at a place on the surface, upright. ``b`` None (no room anywhere): on a bracket before the foot of the lower grille, as many trucks have it."""
    if b is None:
        o = next((np.asarray(o, float) for i, o in d.v.holes if i == "intake"), np.array([[0, d.b0 + .20]]))
        b, out = float(o[:, 1].min()) + .080, .012
        d.put(soft("PLATE BRACKET", "black", rounded(rect(a - .20, b - .11, a + .20, b + .04, 0), .012, 4), .008, .012, .003), over=over)
    d.parts += number_plate(d.at(a, b, out, over), FORE)


def badge_at(d, a, b, h=.12, out=0.0, over=None):
    p = d.at(a, b, out, over)
    e = .02
    n = np.array([1.0, 0, -(d.at(a, b + e, 0, over)[0] - d.at(a, b - e, 0, over)[0]) / (2 * e)])
    d.parts += fr_badge(p, n / np.linalg.norm(n), h, d.v.close)


def room_for(d, w, h, b0, b1, a=0.0, gap=.02):
    """The middle height for a thing ``w`` x ``h`` at ``a`` across between two heights where no opening is, the lowest; None = there is none."""
    open_ = d.holes(gap)
    for b in np.arange(b0 + h / 2, b1 - h / 2 + 1e-6, .01):
        if (cross(rect(a - w / 2, b - h / 2, a + w / 2, b + h / 2, 0)) ^ open_).is_empty():
            return float(b)
    return None


def cup(name, mat, region, deep, lip=.005, floor=None, out=0.0):
    """A recess: its rim, its walls, its floor ``deep`` behind the surface, open to the front."""
    cs = region if isinstance(region, m3.CrossSection) else cross(region)
    return soft(name, mat, inset(cs, -.0005) - inset(cs, -lip), out, deep + out, .002) + soft(name, floor or mat, inset(cs, -.001), -deep, .002, 0)


def grown(cs, d):
    return inset(cs, d)


def blocks(name, mat, places, size, at=0.0, r=.004, seg=1):
    """Small blocks, flat: ``size`` = (deep, across, up), their middles ``at`` before the surface."""
    return [rbox(name, mat, size, (at, a, b), r, seg) for a, b in places]


def rod(name, mat, line, r, out=0.0, n=8, spline=0, closed=False):
    """A round bar along (across, up) places, flat."""
    return tube(name, mat, [(out, a, b) for a, b in line], r, n, spline=spline, closed=closed)


def loft(name, mat, rows, closed=True, caps=True, angle=40):
    """A skin over sections (k, n, 3), each a closed line (``closed``) or an open one; faces out."""
    P = np.asarray(rows, float)
    k, n, _ = P.shape
    i = np.arange(n if closed else n - 1)
    j = (i + 1) % n
    T = [q for r in range(k - 1) for q in (np.stack([r * n + i, r * n + j, (r + 1) * n + j], 1), np.stack([r * n + i, (r + 1) * n + j, (r + 1) * n + i], 1))]
    V = P.reshape(-1, 3)
    if caps and closed:
        for r in (0, k - 1):
            q = P[r] - P[r].mean(0)
            _u, _s, B = np.linalg.svd(q, full_matrices=False)
            f = q @ B[:2].T
            area = np.sum(f[:, 0] * np.roll(f[:, 1], -1) - np.roll(f[:, 0], -1) * f[:, 1])
            t = np.asarray(m3.triangulate([f if area > 0 else f[::-1]]), int)
            t = t if area > 0 else (n - 1 - t)[:, ::-1]                        # the same way round as the section's own points
            T.append((t[:, ::-1] if r == 0 else t) + r * n)
    T = np.concatenate(T)
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if closed and np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), c).sum() < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, angle)


def sheet(line, thick):
    """An open line (…, 2) as a thin closed section around it."""
    L = np.asarray(line, float)
    t = np.gradient(L, axis=0)
    n = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    return np.concatenate([L, (L - n * thick)[::-1]])
