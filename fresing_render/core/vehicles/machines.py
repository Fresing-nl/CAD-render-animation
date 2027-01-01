"""What machines on wheels share (task 0836f1, no Blender): bodies with round edges out of two or three drawn views, panes, posts, work
lamps, a beacon, tyres with lugs, forks with their carriage, a load on them. ``forklifts.py`` adds the mast, ``telehandlers.py`` the boom.

A machine is not one smooth skin like a van: castings, plates and bars. ``soft`` cuts a body out of its side, top and front view and
rounds every edge at once; ``Hull`` gives the far shape and whoever asks for ``Model.skin`` a plain version of it.
"""
from __future__ import annotations

import math

import numpy as np

from .kit import *  # noqa: F401,F403
from .kit import BVHTree, LEVEL, Part, Vector, m3
from .parts import bowl, facing, lamp_box, lamp_over, tagged
from ..lamps import Lamp


def unit(*v):
    """A direction of length 1."""
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def near() -> bool:
    return LEVEL[0] != "light"


# --------------------------------------------------------------------------------------------- bodies
def views(cut, r=0.0):
    """What lies inside every drawn view. ``cut`` = [(outline, frame, from, to)]; ``r`` = that much smaller all round."""
    M = None
    for o, frame, a, b in cut:
        c = o if isinstance(o, m3.CrossSection) else cross(o)
        p = prism(c.offset(-r, m3.JoinType.Miter, 4.0) if r else c, frame, a + r, b - r)
        M = p if M is None else M ^ p
    return M


def soft(cut, r=.03, seg=12):
    """A body out of its views, every edge rounded with ``r`` (a ball rolled round it). The light level keeps sharp edges."""
    if not near() or r <= 0:
        return views([(cross(o).simplify(.008), *k) if not near() else (o, *k) for o, *k in cut])
    return views(cut, r).minkowski_sum(m3.Manifold.sphere(r, seg)).simplify(.0004)


def groove(M, outline, frame, a, b, gap=.007):
    """A joint between two panels: the outline's line, ``gap`` wide, cut into the body between the depths a and b."""
    if not near():
        return M
    c = cross(outline)
    return M - prism(c.offset(gap / 2, m3.JoinType.Round, 2.0, 16) - c.offset(-gap / 2, m3.JoinType.Round, 2.0, 16), frame, a, b)


def slots(M, boxes, frame, a, b, r=.006):
    """Air slots: rectangles (u0, v0, u1, v1) cut into the body between the depths a and b."""
    if not near():
        return M
    for u0, v0, u1, v1 in boxes:
        M = M - prism(cross(rect(u0, v0, u1, v1, r, 2)), frame, a, b)
    return M


class Hull:
    """The plain body the far shape is made of, with what ``kit.Skin`` answers: ``solid``, ``normals``, ``on``."""

    def __init__(self, *solids):
        self.solid = solids[0] if len(solids) == 1 else m3.Manifold.batch_boolean(list(solids), m3.OpType.Add)
        me = self.solid.to_mesh64()
        self.V, self.T = np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)
        n = np.cross(self.V[self.T[:, 1]] - self.V[self.T[:, 0]], self.V[self.T[:, 2]] - self.V[self.T[:, 0]])
        self.F = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        self.bvh = BVHTree.FromPolygons(self.V.tolist(), self.T.tolist())

    def normals(self, P):
        return self.F[[self.bvh.find_nearest(p)[2] for p in np.asarray(P, float).tolist()]]

    def on(self, origin, direction):
        hit = self.bvh.ray_cast(Vector(origin), Vector(direction).normalized())
        return None if hit[0] is None else (np.array(hit[0]), self.F[hit[2]])


def block(x0, x1, w, z0, z1):
    """A plain box for a hull: from x0 to x1, ``w`` wide about the middle (or (y0, y1)), z0 to z1."""
    y0, y1 = (-w / 2, w / 2) if np.isscalar(w) else w
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


# --------------------------------------------------------------------------------------------- posts, panes, rails
def bent(pts, r=.08, n=5):
    """A path with its corners rounded (3D)."""
    P = [np.asarray(p, float) for p in pts]
    n = n if near() else 2
    out = [P[0]]
    rs = [r] * len(P) if np.isscalar(r) else list(r)
    for i in range(1, len(P) - 1):
        a, b = P[i - 1] - P[i], P[i + 1] - P[i]
        d = min(rs[i], .48 * np.linalg.norm(a), .48 * np.linalg.norm(b))
        a, b = P[i] + a / np.linalg.norm(a) * d, P[i] + b / np.linalg.norm(b) * d
        out += [(1 - t) ** 2 * a + 2 * t * (1 - t) * P[i] + t * t * b for t in np.linspace(0, 1, n)]
    return np.array(out + [P[-1]])


def post(name, mat, pts, a, b, out, r=.012, bend=.08, node="body"):
    """A bar of ``a`` (along ``out``) x ``b``, its edges rounded, along a path with rounded corners."""
    P = bent(pts, bend)
    s = rounded([(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)], r if near() else 0, 3)
    return bar(name, mat, P, s, np.asarray(out, float), node=node, angle=40)


def rail(name, mat, pts, r=.016, bend=.06, node="body"):
    return tube(name, mat, bent(pts, bend, 4), r, 8, node)


def pane(name, outline, frame, w, mat="clear", node="body"):
    """One sheet of glass (one surface, so it is no darker than glass is)."""
    c = cross(outline)
    P = c.to_polygons()
    V2 = np.concatenate(P)
    T = np.asarray(m3.triangulate(P), int)
    V = V2[:, :1] * frame[:, 0] + V2[:, 1:] * frame[:, 1] + w * frame[:, 2]
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).sum(0)
    if n @ frame[:, 2] * (1 if w >= 0 else -1) < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, 30, node)


def framed(name, outline, frame, w, bead=.035, t=.03, mat="black", glass="clear", r=.02, node="body"):
    """A window: a rubber or steel frame round the outline with its glass."""
    o = rounded(outline, r, 4)
    lo, hi = min(w, w - math.copysign(t, w)), max(w, w - math.copysign(t, w))
    return [plate(name + " FRAME", mat, o, frame, lo, hi, .004, node, holes=[cross(o).offset(-bead, m3.JoinType.Round, 2.0, 16).to_polygons()[0]]) if near()
            else solid(name + " FRAME", mat, prism(cross(o) - cross(o).offset(-bead), frame, lo, hi), node=node),
            pane(name + " GLASS", cross(o).offset(-bead * .8).to_polygons()[0], frame, w - math.copysign(t * .4, w), glass, node)]


def grip(name, mat, size, at, axis=0):
    """A step's or floor's chequer: thin raised bars."""
    if not near():
        return []
    n = max(2, int(size[1] / .035))
    return [rbox(name, mat, (size[0], .008, .005), (at[0], y, at[2]), 0, 0) for y in np.linspace(at[1] - size[1] / 2, at[1] + size[1] / 2, n)]


# --------------------------------------------------------------------------------------------- lamps
def lamp(m, name, kind, at, r, look=1, box="round", stalk=None, tilt=0.0, mat="black", function="", power=1.0):
    """A work or driving lamp in its own housing, opening along x; the lamp goes into ``m.lamps``. ``box`` "round" | "square"."""
    c, d = np.asarray(at, float), r * 1.1
    ps = bowl(name.upper(), name, (0, 0, 0), r * .86, d * .8, look, lens=kind == "dipped")
    if box == "round":
        ps.append(revolve(name.upper() + " CASE", mat, [(r * .86, look * .002), (r, look * .008), (r * 1.02, -look * .02), (r * .9, -look * d), (0, -look * d * 1.15)], 20, "x", 40))
        ps[-1] = _outwards(ps[-1])
    else:
        o = rect(-r * 1.08, -r * .95, r * 1.08, r * .95, r * .2, 4)
        a, b = sorted((look * .004, -look * d))
        ps.append(plate(name.upper() + " CASE", mat, o, FRONT, a, b, .004, holes=[circle(0, 0, r * .87, 20)]) if near() else rbox(name.upper() + " CASE", mat, (d, 2.1 * r, 1.9 * r), (-look * d / 2 - look * .004, 0, 0)))
        ps.append(rbox(name.upper() + " BACK", mat, (.012, 2.1 * r, 1.8 * r), (-look * d, 0, 0), .003, 1))
    a = math.radians(tilt) * look
    R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    m.parts += [p.moved(R, c) for p in ps]
    if stalk is not None:
        m.parts.append(rail(name.upper() + " HOLDER", mat, [np.asarray(stalk, float), c - [look * d * .6, 0, 0]], r * .18))
    m.lamps.append(Lamp(name, kind, tuple(c.tolist()), tuple((R @ [look, 0.0, 0.0]).tolist()), 1.72 * r, 1.72 * r, function=function, power=power))


def _outwards(p):
    c = p.V.mean(0)
    f = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
    if np.einsum("ij,ij->i", p.V[p.T[:, 0]] - c, f).sum() < 0:
        p.T, p.N = p.T[:, ::-1], -p.N
    return p


def rear_lamps(m, x, y, z, size=(.05, .09, .24), upright=True, plain=False):
    """Tail, stop, indicator and reversing lamp in one housing per side, flat on the back at ``x``."""
    d, w, h = size
    m.parts += [rbox("REAR LAMP", "black", (d, w + .02, h + .02), (x + d * .3, s * y, z), .010, 1) for s in (1, -1)]
    n = 3 if plain else 4
    kinds = (("tail", "tail", "lens_red", ""), ("stop", "stop", "lens_red", ""), ("turn_rear", "indicator", "lens_amber", "left"), ("reverse", "reversing", "lens_white", ""))[:n]
    for k, (nm, kind, mat, fn) in enumerate(kinds):
        q = (k + .5) / n - .5
        at = (x - d * .28, y, z + q * h) if upright else (x - d * .28, y - q * w, z)
        s = (.02, w, h / n - .006) if upright else (.02, w / n - .006, h)
        for side, tail in ((1, "L"), (-1, "R")):
            p, l_ = lamp_box("REAR LAMP", f"{nm}.{tail}", kind, s, (at[0], side * at[1], at[2]), (-1, 0, 0), .006, mat, function=("left" if side > 0 else "right") if fn else "")
            m.parts.append(p), m.lamps.append(l_)


def front_turns(m, x, y, z, size=(.02, .07, .05)):
    for side, tail in ((1, "L"), (-1, "R")):
        p, l_ = lamp_box("FRONT INDICATOR", f"turn.{tail}", "indicator", size, (x, side * y, z), (1, 0, 0), .006, "lens_amber", function="left" if side > 0 else "right")
        m.parts.append(p), m.lamps.append(l_)


def beacon(m, at, r=.062, h=.12, name="beacon"):
    """A turning lamp on its foot; ``at`` = where the foot stands."""
    x, y, z = at
    m.parts.append(revolve("BEACON FOOT", "black", [(0, 0), (r * 1.05, 0), (r * 1.05, .028), (r * .9, .036), (0, .036)], 20, "z").moved(t=at))
    if near():
        dome = [(r * .92, .036), (r * .92, .036 + h * .62), (r * .75, .036 + h * .86), (r * .4, .036 + h * .98), (0, .036 + h)]
        m.parts += [tagged(_outwards(revolve("BEACON", "lens_amber", dome, 20, "z", 60)).moved(t=at), name, "lens"),
                    tagged(rbox("BEACON", "white_lamp", (.02, r * .9, h * .45), (x, y, z + .036 + h * .4), .004, 1), name, "source")]
    else:
        m.parts.append(tagged(rbox("BEACON", "lens_amber", (r * 1.7, r * 1.7, h), (x, y, z + .036 + h / 2), 0, 0), name, "face"))
    m.lamps.append(Lamp(name, "beacon", (x, y, z + .036 + h / 2), (1.0, 0.0, 0.0), r * 1.84, h))


# --------------------------------------------------------------------------------------------- wheels
def rim(R, w, dish=.05, nuts=8, circle_=.55, mat="rim", hub=.30, holes=0):
    """A machine's steel wheel: ``R`` its bead radius, ``dish`` how deep the disc lies, ``circle_`` the nuts' circle and ``hub`` the hub (shares of R)."""
    b, n = w / 2 * .80, 32 if near() else 10
    out = [revolve("RIM", mat, [(R + .012, b), (R + .004, b + .004), (R - .012, b - .010), (R - .030, b - dish * .7), (R - .034, b - dish), (R - .034, -b)], n, angle=45)]
    d = b - dish
    face = [(R - .026, d), (R - .05, d + .006), (R * .80, d - .012), (R * .70, d), (R * .30, d), (R * .30, d - .014), (R * .70, d - .014), (R * .80, d - .026), (R - .026, d - .014)]
    f = revolve("RIM", mat, face, n, closed=True, angle=50)
    if near() and holes:
        M = manifold(f)
        for q in range(holes):
            a = 2 * math.pi * (q + .5) / holes
            M = M - prism(cross(circle(R * .82 * math.cos(a), R * .82 * math.sin(a), R * .075, 10)), SIDE, -1, 1)
        f = solid("RIM", mat, M, 40)
    out.append(f)
    out.append(revolve("HUB", "castiron", [(0, d + R * .20), (R * hub * .62, d + R * .20), (R * hub * .75, d + R * .15), (R * hub * .8, d + .012), (R * hub, d + .010), (R * hub, d - .01)], 24 if near() else 8))
    if near() and nuts:
        from .wheels import nut, ring_of
        out.append(ring_of(nut(R * .085, R * .06).moved(t=(0, d, 0)), nuts, R * circle_, name="WHEEL NUTS"))
    out.append(revolve("WHEEL BACK", "dark", [(0, d - .03), (R - .036, d - .03)], n))
    return out


def lug_tyre(R, w, rim_, lugs=20, h=.032, mat="rubber"):
    """A cross-country tyre: a round carcass with slanted lugs that meet in the middle like arrows."""
    b, H = w / 2, R - rim_ - h
    side = [(rim_ - .004, b * .72), (rim_ + .012, b * .86), (rim_ + .25 * H, b * .97), (rim_ + .55 * H, b), (rim_ + .85 * H, b * .93), (rim_ + H, b * .80)]
    prof = [(r, -y) for r, y in side] + [(r, y) for r, y in side[::-1]]
    t = _outwards(revolve("TYRE", mat, prof[::-1], 36 if near() else 14, angle=50))
    if not near():
        k = R / (rim_ + H) * .99
        V = t.V.copy()
        rr = np.hypot(V[:, 0], V[:, 2])
        V[:, [0, 2]] *= np.where(rr > rim_ + .8 * H, k, 1)[:, None]
        t.V = V
        return [t]
    out, r0 = [], rim_ + H - .012
    for s in (1, -1):
        for q in range(lugs):
            a0 = 2 * math.pi * (q + (.5 if s < 0 else 0)) / lugs
            P, U = [], []
            for y, da, dr in ((-.02 * b, 0, 0), (.45 * b, .16, 0), (.80 * b, .36, -.004), (.97 * b, .45, -.05)):
                a = a0 + da * (20 / lugs)
                rad = r0 + (h + .012) / 2 + dr * (R / .6)
                P.append((rad * math.cos(a), s * y, rad * math.sin(a))), U.append((math.cos(a), 0, math.sin(a)))
            hw, hh = .021 * (R / .6), (h + .012) / 2
            out.append(bar("TYRE LUG", mat, P, [(-hh, -hw * 1.3), (hh, -hw), (hh, hw), (-hh, hw * 1.3)], U, angle=30))
    return [t, join(out)]


def on_axle(parts, x, y, R, names, mirror=True, turn=0.0):
    """One wheel's parts (axle along y, outside +y) put on both sides; ``names`` = (left, right) node."""
    out = []
    for nm, s in ((names[0], 1), (names[1], -1)):
        for p in parts:
            q = p.moved(t=(x, y, R * .985), node=nm)
            out.append(q if s > 0 else q.mirrored(node=nm))
    return out


# --------------------------------------------------------------------------------------------- forks and what lies on them
def fork(length, wide, thick, high, at, node="forks"):
    """One fork: the heel upright at x = 0 of ``at``, its blade forward, thinner and narrower to the tip. ``at`` = the heel's underside."""
    r = thick * 1.2
    top = [(0, high), (-thick, high)]
    o = rounded([(-thick, 0), (length * .55, 0), (length, thick * .32), (length, thick * .55), (length * .45, thick), (0, thick), *top], [r, 0, .004, .004, 0, r * .7, .005, .005], 4)
    plan = rounded([(-.2, -wide / 2), (length - wide * .9, -wide / 2), (length, -wide * .22), (length, wide * .22), (length - wide * .9, wide / 2), (-.2, wide / 2)], [0, .05, .03, .03, .05, 0], 3)
    M = views([(o, SIDE, -1, 1), (plan, TOP, -1, 3)])
    return solid("FORK", "castiron", M, 30, node).moved(t=at)


def carriage(width, z, high, length, wide, thick, gap, at, rest=1.0, bars=7, mat="chassis", node="forks", tines=2):
    """The fork carriage with its forks and load guard. ``at`` = (x of the fork's front face, 0, height of the blades' underside);
    ``z`` = the heels' height; ``high`` = how far the guard reaches above the blades; ``gap`` = between the forks' middles."""
    x, y, z0 = at
    out = []
    for s in np.linspace(-1, 1, tines):
        out.append(fork(length, wide, thick, z, (x, y + s * gap / 2, z0), node))
    bx = x - thick - .035
    for h in (.12, z - .06):                                                   # the two hook bars
        out.append(rbox("FORK BAR", mat, (.06, width, .11), (bx, y, z0 + h), .010, 1, node))
        if near():
            for s in np.linspace(-1, 1, tines):
                out.append(rbox("FORK HOOK", "castiron", (.05, wide * .9, .05), (bx + .02, y + s * gap / 2, z0 + h + (.06 if h > .2 else -.06)), .006, 1, node))
    for s in (1, -1):
        out.append(rbox("CARRIAGE PLATE", mat, (.05, .06, z - .02), (bx - .03, y + s * width * .27, z0 + z / 2 + .02), .008, 1, node))
    if rest:
        w, h0, h1 = width * .98, z0 + z - .05, z0 + high
        gx = x - .02
        frame = [(gx, y - w / 2 + .02, h0), (gx, y - w / 2 + .02, h1), (gx, y + w / 2 - .02, h1), (gx, y + w / 2 - .02, h0)]
        out.append(post("LOAD GUARD", mat, frame, .022, .05, (1, 0, 0), .004, .05, node))
        for q in np.linspace(-w / 2, w / 2, bars + 2)[1:-1]:
            out.append(rbox("LOAD GUARD BAR", mat, (.014, .03, h1 - h0), (gx, y + q, (h0 + h1) / 2), .003, 1, node))
    return out


def pallet_load(at, what="cartons", node="forks", wide=1.2, deep=.8):
    """A pallet on the forks with cartons on it. ``at`` = the blades' upper side at the heel."""
    x, y, z = at
    x += deep / 2 + .02
    o, z0 = [], z - .10
    for q in (-1, 0, 1):
        o.append(rbox("PALLET", "wood", (deep, .10, .10), (x, y + q * (wide / 2 - .05), z0 + .05), .004, 1, node))
    for q in np.linspace(-1, 1, 7 if near() else 3):
        o.append(rbox("PALLET", "wood", (deep, .13, .022), (x, y + q * (wide / 2 - .07), z0 + .115), .003, 1, node))
    ni, nj = max(1, int(deep / .39)), max(1, int(wide / .39))
    for i in range(ni):
        for j in range(nj):
            for k in range(3):
                c = (x + (i - (ni - 1) / 2) * deep / ni, y + (j - (nj - 1) / 2) * wide / nj, z0 + .28 + .305 * k)
                o.append(rbox("CARTON", "carton", (deep / ni - .01, wide / nj - .01, .30), c, .006, 1, node))
                if near():
                    o.append(rbox("CARTON TAPE", "tape", (deep / ni - .008, .05, .302), c, .006, 1, node))
    return o


def levers(x, y, z, n=3, mat="black"):
    """Short hand levers with their knobs."""
    out = []
    for q in range(n):
        yy = y + (q - (n - 1) / 2) * .055
        out.append(tube("LEVER", "steel", [(x, yy, z), (x - .02, yy, z + .13)], .006, 6))
        out.append(revolve("LEVER KNOB", mat, [(0, .025), (.016, .015), (.019, 0), (.014, -.018), (0, -.022)], 10, "z").moved(t=(x - .022, yy, z + .15)))
    return out if near() else []


def hose(pts, r=.011, mat="black", node="body"):
    return tube("HOSE", mat, pts, r, 7, node, spline=4)


def cylinder(name, a, b, r, share=.55, node="body", rod="chrome"):
    """A hydraulic cylinder from its foot ``a`` to its eye ``b``: ``share`` of the way is barrel."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    c = a + (b - a) * share
    d = (b - a) / np.linalg.norm(b - a)
    out = [tube(name, "chassis", [a, c], r, 14, node), tube(name + " ROD", rod, [c, b], r * .55, 12, node)]
    if near():
        out += [tube(name + " HEAD", "chassis", [c - d * r * .9, c + d * r * .25], r * 1.12, 14, node),
                *(tube(name + " EYE", "castiron", [p - np.array([0, r * 1.0, 0]), p + np.array([0, r * 1.0, 0])], r * .95, 14, node) for p in (a, b))]
    return out
