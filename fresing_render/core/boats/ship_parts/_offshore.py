"""What offshore ships, coasters and jack-ups share (task 0892e): a ship's lines from a few numbers, windows and openings let into a curved side, a tall mast with platforms, a rescue craft in
its davit, offshore cargo (boxes, baskets, tanks, pipes) with its slings, exhausts, stairs. Metres; made of ``boat_kit``'s and ``harbour_kit``'s pieces."""
import math
from dataclasses import dataclass

import manifold3d as m3
import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G, hull as H, shared as S
from ..boat_kit import box, by, cyl, light
from ..cabin import ccw
from ..harbour_kit import Shape
from ..hull import arrays
from ...vehicles import kit
from ...vehicles.kit import Part, part, revolve, rounded, tube

E = np.array
UP = E([0, 0, 1.0])
ease = lambda t: np.clip(t, 0, 1) ** 3 * (10 - 15 * np.clip(t, 0, 1) + 6 * np.clip(t, 0, 1) ** 2)          # noqa: E731


# --------------------------------------------------------------------------------------------- lines
@dataclass(frozen=True)
class Tall(Shape):
    """A hull whose side has rows between the corner of her bottom and the deck, so a high stem can be curved: ``up`` = their shares of that height, ``bulge`` < 1 = the side
    reaches the deck's breadth early (upright plate), 1 = a straight line."""
    up: tuple = ()
    bulge: float = 1.0

    def _section(self, u, arc=None):
        R = Shape._section(self, u, arc)
        B, D = R[-2], R[-1]
        more = [np.stack([B[:, 0] + (D[:, 0] - B[:, 0]) * h ** self.bulge, B[:, 1] + (D[:, 1] - B[:, 1]) * h], 1) for h in (self.up[1::2] if arc == 1 else self.up)]
        return np.concatenate([R[:-1], np.stack(more), R[-1:]]) if more else R


def lines(b, T, top, x0, x1, keel, fore, aft=None, full=.64, nose=2.5, low=(.50, 2.1, .975), rise=.45, corner=1.6, bottom=.22, side=.10, arc=5, tail=(0, 0), up=(), bulge=1.0) -> Shape:
    """A ship's ``Shape`` from ``x0`` to ``x1``, half breadth ``b``: straight sides, round corners of ``corner`` metres at the stern, a pointed bow. ``full`` = the share of her length where the deck begins to
    draw in, ``nose`` = how blunt (2 fine … 4 full); ``low`` = the same two for the corner of her bottom and its breadth; ``rise`` = how far that corner climbs at the bow (share of the draught); ``top`` = the
    height of her upper edge, a number or f(u); ``keel`` = f(u); ``fore`` / ``aft`` = x of stem and stern at a share of her height; ``tail`` = (metres, share): she
    grows narrower towards the stern."""
    L = x1 - x0

    def stern(u):
        d = np.asarray(u, float) * L
        w = b * (1 - tail[1] * np.maximum(0, 1 - d / tail[0]) ** 2) if tail[0] else b
        return w - corner + np.sqrt(np.maximum(0, corner ** 2 - np.maximum(0, corner - d) ** 2)) if corner else w + 0 * d

    def half(u):
        t = np.clip((np.asarray(u, float) - full) / (1 - full), 0, 1)
        return stern(u) * (1 - t ** nose)

    def chine(u):
        t = np.clip((np.asarray(u, float) - low[0]) / (1 - low[0]), 0, 1)
        return low[2] * stern(u) * (1 - t ** low[1]), keel(u) + .02 * T + rise * T * t ** 1.8
    return Tall(keel, chine, lambda u: (half(u), (top(np.asarray(u, float)) if callable(top) else top) + 0 * np.asarray(u, float)), aft or (lambda s: x0), fore, bottom, side, arc, tuple(up), bulge)


# --------------------------------------------------------------------------------------------- windows in a curved side
def on_side(f, x, z, s, w, h):
    """The flat ``Wall`` that touches her side at (x, z), its middle there: ``s`` = 1 to port."""
    y = f.side(x, z)
    d, e = min(.4, w / 2 + .05), min(.4, h / 2 + .05)
    t = E([1, (f.side(x + d, z) - f.side(x - d, z)) / (2 * d), 0])
    v = E([0, (f.side(x, z + e) - f.side(x, z - e)) / (2 * e), 1.0])
    t = t / np.linalg.norm(t)
    v = v - t * (v @ t)
    v = v / np.linalg.norm(v)
    m = E([1, s, 1.0])
    u, v = (-t if s > 0 else t) * m, v * m
    return K.face(E([x, s * y, z]) - u * w / 2 - v * h / 2, u, v, w, h)


def _hole(q, r, d=.30, over=.6, grow=0.0):
    P = ccw(rounded([(-grow, -grow), (q.w + grow, -grow), (q.w + grow, q.h + grow), (-grow, q.h + grow)], r + grow, by(6, 3 if 2 * r > .9 * q.w else 1, 1)))
    return m3.CrossSection([P]).extrude(d + over).transform(np.stack([q.u, q.v, q.n, q.o - q.n * d], 1))


def cut_in(f, M, W, d=.30):
    """Openings let into her side. ``W`` = ((x, z, width, height, corner radius[, "glass" / "dark" / "through"][, depth][, sides]), …), both sides."""
    if light():
        return M
    for w in W:
        x, z, a, b, r, *more = w
        kind, deep = (more + ["glass"])[0], (more[1:2] or [d])[0]
        for s in (more[2] if len(more) > 2 else (1, -1)):
            M = M - _hole(on_side(f, x, z, s, a, b), r, deep)
    return M


def glazed(f, W, d=.30, frame="frame", rim=.055):
    """Frames, glass and what is behind it in the openings of ``cut_in``."""
    out = []
    for w in W:
        x, z, a, b, r, *more = w
        kind, deep = (more + ["glass"])[0], (more[1:2] or [d])[0]
        if kind == "through":
            continue
        for s in (more[2] if len(more) > 2 else (1, -1)):
            q = on_side(f, x, z, s, a, b)
            hole = ccw(rounded([(0, 0), (a, 0), (a, b), (0, b)], r, by(6, 3 if 2 * r > .9 * a else 1, 1)))
            T = np.asarray(m3.triangulate([hole]), int)
            flat = lambda m, e: Part("PANE" if m == "glass" else "BEHIND", m, q.space(hole, e), T, np.repeat(q.n[None], len(hole), 0))           # noqa: B023,E731
            if light():
                out.append(flat("frame", .03))
                continue
            out.append(flat("dark" if kind == "dark" else "lining", -deep + .012))
            if kind == "glass":
                out.append(flat("glass", -.045))
            ring = _hole(q, r, .02, .018, rim) - _hole(q, r, .5, .5)
            out.append(part("WINDOW FRAME", frame if kind == "glass" else "hull", *arrays(ring), 30))
    return K.boxed(out)


# --------------------------------------------------------------------------------------------- mast
def tower(x, z, h, foot=(2.6, 1.9), mid=(.95, .8), mat="house", radars=2, rake=-.6, decks=(.34, .58, .80), door=True):
    """A ship's mast: a pylon of plate one can walk into, over it a round post with platforms, rails, radars, yards. -> (parts, moves, top)"""
    parts, moves = [], {}
    t = lambda q: E([x + rake * q, 0, z + h * q])                                                        # noqa: E731
    a = decks[0]
    P = [(x + sx * foot[0] / 2, sy * foot[1] / 2, z) for sx in (-1, 1) for sy in (-1, 1)] + [(t(a)[0] + sx * mid[0] / 2, sy * mid[1] / 2, z + h * a) for sx in (-1, 1) for sy in (-1, 1)]
    parts.append(part("MAST", mat, *arrays(m3.Manifold.hull_points(E(P))), 25))
    parts.append(tube("MAST", mat, [t(a) - [0, 0, .05], t(.9), t(1)], [.30, .20, .10], by(22, 12, 6)))
    if not light() and door:
        w = math.degrees(math.atan2((foot[1] - mid[1]) / 2, h * a))
        parts += F.turned([box("MAST DOOR", mat, (.72, .05, 1.65), (0, 0, .95), .02), box("DOOR HANDLE", "steel", (.12, .04, .03), (.24, .045, .95), .006)], x=w, t=(x, foot[1] / 2 - .01, z))
        parts += F.ladder(tuple(t(a) + [-.42, 0, 0]), tuple(t(decks[-1]) + [-.42, 0, 1.0]), .40)
    for k, q in enumerate(decks):
        c, l, w = t(q), (2.3, 1.9, 1.3)[min(k, 2)], (2.0, 2.4, 1.6)[min(k, 2)]
        c = c + [(.35, .35, 0)[min(k, 2)], 0, 0]
        parts.append(box("MAST SHELF", mat, (l, w, .06), tuple(c), .01))
        if not light():
            e = lambda u, v: (c[0] + u * (l / 2 - .06), v * (w / 2 - .06), c[2] + .03)                    # noqa: B023,E731
            parts += K.rail([e(1, -1), e(1, 1), e(-1, 1), e(-1, -1), e(1, -1)], .95, (.5,), .9, .018, low=False, feet=False)
            parts += [part("MAST BRACKET", mat, *arrays(H.side_prism([(c[0] - l * .3, c[2] - .02), (c[0] + l * .46, c[2] - .02), (c[0] - l * .3, c[2] - .62)], s * .14 - .012, s * .14 + .012)), 25) for s in (-1, 1)]
        if k < radars:
            got, mv = K.radar((c[0] + l * .24, 0, c[2] + .03), (3.3, 2.0)[k % 2], "radar" + ("" if k == 0 else f"_{k + 1}"), 20 + 50 * k)
            parts += got
            moves.update(mv)
    y = t(.93)
    parts.append(tube("MAST YARD", mat, [y - [0, 1.15, 0], y + [0, 1.15, 0]], .035, by(10, 6, 4)))
    if not light():
        parts += K.whip(tuple(y + [0, 1.05, 0]), 1.6, (0, 0)) + K.whip(tuple(y - [0, 1.05, 0]), 1.2, (0, 0)) + K.mushroom(tuple(y + [0, .5, 0])) + K.wind_vane(tuple(y - [0, .55, 0]))
    return parts, moves, t(1)


# --------------------------------------------------------------------------------------------- rescue craft
def rescue_boat(at, turn=0.0, k=1.0, node="body"):
    """A fast rescue craft, 6.5 m: an orange hull with its fat tube, a console, seats, an outdrive."""
    out = []
    n = by(9, 6, 3)
    u = np.linspace(0, 1, n + 1)
    half = lambda t: 1.02 * (1 - np.clip((t - .55) / .45, 0, 1) ** 2.3)                                   # noqa: E731
    top = [(-3.2 + 6.1 * t, half(t), .92 + .30 * max(0, t - .5) ** 1.5 * 2) for t in u]
    keel = [(-3.1 + 5.7 * t, 0, .10 + .75 * max(0, (t - .6) / .4) ** 2.2) for t in u]
    A = E([[k_, (d[0], d[1] * .86, d[2] - .42), d] for k_, d in zip(keel, top)], float).transpose(1, 0, 2)
    out.append(part("RESCUE BOAT", "orange", *arrays(G.closed(A)), 28))
    ring = [(p[0], p[1], p[2] + .02) for p in top] + [(p[0], -p[1], p[2] + .02) for p in top[-2::-1]]
    ring[n] = (ring[n][0], 0, ring[n][2])
    out.append(tube("RESCUE BOAT TUBE", "rubber", F._soft(ring, .3), .20, by(16, 9, 5)))
    out.append(box("RESCUE BOAT CONSOLE", "white", (.70, .75, .95), (-.2, 0, 1.30), .08))
    if not light():
        out += [box("RESCUE BOAT SCREEN", "glass", (.03, .7, .38), (.08, 0, 1.95), .004), box("RESCUE BOAT SEAT", "seat", (1.25, .36, .42), (-1.25, 0, 1.12), .06), box("RESCUE BOAT ENGINE", "engine", (.62, .55, .75), (-3.0, 0, 1.18), .12), box("RESCUE BOAT ENGINE", "engine", (.24, .20, .9), (-3.28, 0, .55), .05)]
        out += [tube("RESCUE BOAT ARCH", "white", F._soft([(-2.35, -.82, 1.0), (-2.35, -.72, 2.25), (-2.35, .72, 2.25), (-2.35, .82, 1.0)], .3), .045, by(10, 7, 4))]
        out += [tube("RESCUE BOAT FRAME", "steel", [(-.2 + x, s * .62, .95), (-.2, s * .10, 2.50)], .035, by(8, 6, 4)) for x in (-.75, .62) for s in (1, -1)] + [cyl("RESCUE BOAT EYE", "steel", (-.2, 0, 2.44), (-.2, 0, 2.62), .05), cyl("RESCUE BOAT EYE", "steel", (-.2, -.13, 2.50), (-.2, .13, 2.50), .045)]
        out += [tube("RESCUE BOAT LINE", "white", F._soft([(p[0], p[1] + .19, p[2] + (-.10 if j % 2 else .05)) for j, p in enumerate(top[:-1])], .08), .013, 4)]
        out.append(out[-1].mirrored())
    return F.turned([p.moved(np.eye(3) * k) for p in K.boxed(out)], z=turn, t=at, node=node)


def cradle(at, turn=0.0, mat="gear"):
    """The two bolsters the craft stands in."""
    out = []
    for x in (-1.7, 1.3):
        out += [part("BOAT CRADLE", mat, *arrays(H.prism([(-.85, 0), (.85, 0), (.95, .72), (.62, .72), (0, .20), (-.62, .72), (-.95, .72)], -.06, .06).rotate([90, 0, 90]).translate([x, 0, 0])), 25)]
        if not light():
            out += [box("BOAT CRADLE", mat, (.4, .25, .03), (x, s * .7, .015), .004) for s in (-1, 1)]
    return F.turned(out, z=turn, t=at)


def davit(at, turn=0.0, h=3.6, reach=2.3, mat="crane", node="davit", swing=0.0):
    """A one-armed davit that turns: post, arm, winch, wire down to ``hook`` metres. It reaches along +x of its own turn. -> parts, moves"""
    out = [cyl("DAVIT FOOT", mat, (0, 0, 0), (0, 0, .9), .30, by(26, 14, 7)), cyl("DAVIT FOOT", mat, (0, 0, -.09), (0, 0, .05), .48, by(26, 14, 7))]
    P = [cyl("DAVIT", mat, (0, 0, .9), (0, 0, h - .5), .24, by(24, 13, 7)), kit.bar("DAVIT", mat, F._soft([(0, 0, h - .9), (.1, 0, h - .1), (reach * .5, 0, h + .10), (reach, 0, h)], .5), rounded([(-.15, -.10), (.15, -.10), (.15, .10), (-.15, .10)], .03, by(3, 1, 1)), (0, 1, 0)),
         cyl("DAVIT SHEAVE", "gear", (reach, -.07, h - .12), (reach, .07, h - .12), .17, by(20, 11, 6)), box("DAVIT WINCH", "gear", (.42, .55, .42), (-.38, 0, 1.55), .05), cyl("DAVIT WINCH", "steel", (-.38, -.36, 1.55), (-.38, .36, 1.55), .15, by(18, 10, 6))]
    a = math.radians(turn + swing)
    R = E([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    parts = F.turned(out, z=turn, t=at) + [p.moved(R, at, node=node) for p in P]
    from ..model import Move
    return parts, {node: Move(tuple(at), (0, 0, 1), "turn", -110, 110, title="Davit")}


def davit_wire(at, turn, h, reach, low):
    """The wire and hook under a davit's end down to the height ``low``."""
    a = math.radians(turn)
    x, y = at[0] + (reach + .17) * math.cos(a), at[1] + (reach + .17) * math.sin(a)
    return [tube("DAVIT WIRE", "gear", [(x, y, at[2] + h - .12), (x, y, low)], .012, 4), box("DAVIT HOOK", "signal", (.12, .08, .22), (x, y, low), .03)]


def craft_over(at, side, h, reach, z, k=1.0):
    """The craft over her side: its eye hangs straight under the end of a davit that stands at ``at`` and points out to ``side``; ``z`` = its keel."""
    y = at[1] + side * (reach + .17)
    crew = [] if light() else K.person((at[0] - .55 * k, y + .30, z + .84 * k), 0, "OPERATOR", "OFFSHORE", 1.78, 1) + K.person((at[0] - 1.75 * k, y - .30, z + .84 * k), 0, "STANDING", "OFFSHORE", 1.74, 2)
    return rescue_boat((at[0] + .2 * k, y, z), 0, k) + crew + davit_wire(at, 90 * side, h, reach, z + 2.62 * k)


# --------------------------------------------------------------------------------------------- cargo
def sling(at, l, w, z):
    """A lifting set lying on a box: from its four corners to one ring."""
    x, y = at
    c = (x + .12 * l, y - .08 * w, z + .05)
    if not K.close():
        return []
    legs = [[(x + a * l * .47, y + b * w * .46, z + .01), (x + a * l * .30, y + b * w * .16, z + .035), c] for a in (-1, 1) for b in (-1, 1)]
    ring = [(c[0] + .11 * math.cos(q), c[1] + .07 * math.sin(q), c[2]) for q in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
    return [tube("SLING", "gear", F._soft(P, .3), .016, 4) for P in legs] + [tube("SLING RING", "steel", ring, .018, 4, closed=True)]


def _simple(make, *a, **kw):
    """A piece of cargo as it is drawn for ``Normal``, close up too: there are twenty of them on a deck."""
    with kit.at_level("near" if K.close() else "light" if light() else "near"):
        return make(*a, **kw)


def cargo_box(at, l=2.99, w=2.44, h=2.59, mat="box", turn=0.0):
    x, y, z = at
    p = _simple(lambda: K.blocky(F.container((0, 0, .03), l, w, h, mat), "CONTAINER CASTING", "CONTAINER POST", "CONTAINER RAIL", "CONTAINER BEAM", "CONTAINER DOOR", "CONTAINER ROOF", "CONTAINER FRONT"))
    if not K.close():
        p = [q for q in p if q.name != "CONTAINER BAR"]
    p += [box("CONTAINER FOOT", mat, (.18, w - .1, .06), (s * l * .28, 0, .03), 0, seg=0) for s in (-1, 1)] if not light() else []
    return F.turned(p + sling((0, 0), l, w, h + .03), z=turn, t=at)


def _lump(at, l, w, h, mat, turn):
    """A crate: ribs and all close up, a box with its lid from further off."""
    if K.close():
        return _simple(K.crate, at, l, w, h, mat, mat, turn)
    return F.turned([box("CRATE", mat, (l, w, h), (0, 0, h / 2), 0, seg=0), box("CRATE LID", mat, (l + .03, w + .03, .06), (0, 0, h), 0, seg=0)], z=turn, t=at)


def basket(at, l=6.0, w=1.6, h=1.15, mat="orange", turn=0.0, fill="pipes"):
    """An open cargo basket: frame, bars, floor, what lies in it."""
    if light():
        return F.turned([box("BASKET", mat, (l, w, h), (0, 0, h / 2), 0, seg=0)], z=turn, t=at)
    b = lambda s, c: box("BASKET", mat, s, c, .008, seg=None if K.close() else 0)                          # noqa: E731
    p = [b((l, .10, .12), (0, s * (w / 2 - .05), q)) for s in (-1, 1) for q in (.12, h * .55, h - .06)] + [b((.10, w, .12), (s * (l / 2 - .05), 0, q)) for s in (-1, 1) for q in (.12, h - .06)]
    p += [b((.09, .09, h), (q * (l / 2 - .05), s * (w / 2 - .05), h / 2)) for s in (-1, 1) for q in np.linspace(-1, 1, max(3, int(l / 1.2) + 1))] + [b((l - .1, w - .1, .05), (0, 0, .09))]
    if fill == "pipes":
        r = .10
        p += [cyl("PIPE", ("rusty", "gear", "steel")[k % 3], (-l * .44, -w / 2 + .22 + k * .215, .22 + r * (k % 2) * .3), (l * .43, -w / 2 + .22 + k * .215, .22 + r * (k % 2) * .3), r, by(14, 8, 5)) for k in range(int((w - .3) / .215))]
    elif fill == "boxes":
        p += [q for k, x in enumerate(np.arange(-l / 2 + .8, l / 2 - .4, 1.35)) for q in _lump((x, .06 * (-1) ** k, .12), 1.1, w * .66, .72, ("crate", "crate_tan", "crate_blue")[k % 3], 3 * k)]
    return F.turned(K.boxed(p) + sling((0, 0), l, w, h), z=turn, t=at)


def tank_frame(at, l=3.0, w=2.44, h=2.59, mat="white", frame="crate_blue", turn=0.0):
    """A tank lying in its frame."""
    r = min(w, h) / 2 - .17
    t = F.outward(revolve("TANK", mat, [(0, -l / 2 + .16), (r * .55, -l / 2 + .20), (r * .88, -l / 2 + .33), (r, -l / 2 + .52), (r, l / 2 - .52), (r * .88, l / 2 - .33), (r * .55, l / 2 - .20), (0, l / 2 - .16)], by(40, 18, 9), "x", 40)).moved(t=(0, 0, h / 2))
    b = lambda s, c: box("TANK FRAME", frame, s, c, .012, seg=None if K.close() else 0)                    # noqa: E731
    p = [t] + [b((l, .12, .14), (0, s * (w / 2 - .06), q)) for s in (-1, 1) for q in (.09, h - .07)] + [b((.12, w, .14), (s * (l / 2 - .06), 0, q)) for s in (-1, 1) for q in (.09, h - .07)] + [b((.12, .12, h), (a * (l / 2 - .06), s * (w / 2 - .06), h / 2)) for s in (-1, 1) for a in (-1, 1)]
    if not light():
        p += [tube("TANK FRAME", frame, [(a * (l / 2 - .06), -w / 2 + .1, .15), (a * (l / 2 - .06), w / 2 - .1, h - .15)], .04, 5) for a in (-1, 1)] + [cyl("TANK LID", "steel", (0, 0, h / 2 + r - .04), (0, 0, h / 2 + r + .10), .26, by(20, 11, 6)), box("TANK SADDLE", frame, (.16, w * .7, .56), (-l * .28, 0, .27), .01, seg=0), box("TANK SADDLE", frame, (.16, w * .7, .56), (l * .28, 0, .27), .01, seg=0)]
    return F.turned(K.boxed(p) + sling((0, 0), l, w, h), z=turn, t=at)


def _disc(name, mat, at, s, r, n):
    """A flat round that looks along +x or -x: a dark mouth for few triangles."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) * s
    V = np.stack([0 * a, r * np.cos(a), r * np.sin(a)], 1) + at
    return Part(name, mat, V, np.array([(0, k, k + 1) for k in range(1, n - 1)]), np.repeat([[float(s), 0, 0]], n, 0))


def pipe_stack(at, L=12.0, r=.17, across=8, high=4, mat="rusty", turn=0.0, seed=4):
    """Pipes in layers on timber with timber between them, stanchions at both sides."""
    rnd = np.random.default_rng(seed)
    W = across * 2.04 * r
    p = [box("BEARER", "timber", (.14, W + .3, .12), (q * L, 0, .06), 0, seg=0) for q in (-.36, 0, .36)]
    z = .10
    if light():
        return F.turned([box("PIPES", mat, (L, W, high * 2 * r), (0, 0, high * r + .12), 0, seg=0)], z=turn, t=at)
    for k in range(high):
        for j in range(across):
            y, e = (j - (across - 1) / 2) * 2.04 * r, rnd.uniform(-.09, .09)
            n = by(18, 7, 5)                                                                     # (few enough triangles that nothing thins them)
            p.append(tube("PIPE", mat, [(-L / 2 + e, y, z + r), (L / 2 + e, y, z + r)], r, n, caps=K.close()))
            p += [_disc("PIPE MOUTH", "dark", (s * (L / 2 + .004) + e, y, z + r), s, r * (.86 if K.close() else 1.0), n) for s in (-1, 1)]
        z += 2 * r - (.035 if K.close() else .065)                                                          # (a round pipe of a few flats rests a little into the wood)
        if k < high - 1:
            p += [box("BATTEN", "timber", (.10, W, .11 if K.close() else .15), (q * L, 0, z + .02), 0, seg=0) for q in (-.33, .0, .33)]
            z += .04
    p += [box("STANCHION", "signal", (.12, .12, z + .25), (q * L, s * (W / 2 + .08), (z + .25) / 2), .01, seg=0) for q in (-.36, 0, .36) for s in (-1, 1)]
    return F.turned(K.boxed(p), z=turn, t=at)


# --------------------------------------------------------------------------------------------- small things
def exhausts(at, n=3, r=.22, h=2.2, lean=-.7, gap=.62, mat="louvre"):
    """A row of bright exhaust pipes side by side, leaning aft, dark at their ends."""
    x, y, z = at
    out = []
    for k in range(n):
        q = y + (k - (n - 1) / 2) * gap
        a, b = E([x, q, z]), E([x + lean, q, z + h])
        d = (b - a) / np.linalg.norm(b - a)
        out += [tube("EXHAUST", mat, [a, b], r, by(22, 11, 6)), tube("EXHAUST", "dark", [b - d * .05, b + d * .004], r * .88, by(20, 10, 6))]
        if not light():
            out.append(tube("EXHAUST BAND", "steel", [a + d * h * .55, a + d * (h * .55 + .06)], r * 1.05, by(22, 11, 6)))
    return out


def rafts(at, n=2, turn=0.0, step=1.75):
    """Life rafts in their racks, one beside the other."""
    return F.turned([q for k in range(n) for q in K.raft(((k - (n - 1) / 2) * step, 0, .02), 0, l=1.45, r=.36)], z=turn, t=at)


def wall_of(x, z, w, h, turn=180.0, y=0.0):
    """An upright flat wall for windows and doors: its middle foot at (x, y, z), it looks along ``turn``."""
    a = math.radians(turn)
    n = E([math.cos(a), math.sin(a), 0])
    u = np.cross(UP, n)
    return K.face(E([x, y, z]) - u * w / 2, u, UP, w, h)


def pane_on(q, a, b, w, h, r=.10, frame="frame"):
    """A window on a wall that is not hollow: frame, glass 3 cm deep in it, a light colour behind."""
    P = ccw(rounded([(a - w / 2, b - h / 2), (a + w / 2, b - h / 2), (a + w / 2, b + h / 2), (a - w / 2, b + h / 2)], r, by(5, 3, 1)))
    T = np.asarray(m3.triangulate([P]), int)
    flat = lambda m, d: Part("PANE" if m == "glass" else "BEHIND", m, q.space(P, d), T, np.repeat(q.n[None], len(P), 0))         # noqa: E731
    if light():
        return [flat("frame", .02)]
    O = ccw(rounded([(a - w / 2 - .055, b - h / 2 - .055), (a + w / 2 + .055, b - h / 2 - .055), (a + w / 2 + .055, b + h / 2 + .055), (a - w / 2 - .055, b + h / 2 + .055)], r + .055, by(5, 3, 1)))
    ring = (m3.CrossSection([O]) - m3.CrossSection([P])).extrude(.055).transform(np.stack([q.u, q.v, q.n, q.o - q.n * .004], 1))
    return [flat("lining", .004), flat("glass", .022), part("WINDOW FRAME", frame, *arrays(ring), 30)]


def ship_lights(parts, side, mast, aft, anchor, fore=None, fast=None):
    """What a ship over 50 m shows: two white masthead lights (``fore`` lower and further forward), side lights, stern light, anchor lights; ``fast`` = the foot of the red – white – red ones."""
    lamps = S.lights(parts, side, mast, aft, anchor, fast)
    if fore is not None:
        lamps.append(F.nav(parts, "masthead_fore", "masthead", fore))
    return lamps


def spread_floods(parts, places, w=.34, h=.24):
    """Deck lights: ((x, y, z, (aim)), …), port ones; each has its twin to starboard."""
    out = []
    for k, (x, y, z, aim) in enumerate(places):
        for s in ((1, -1) if y else (1,)):
            out.append(K.flood(parts, f"flood.{'ps'[s < 0]}.{k}", (x, s * y, z), (aim[0], s * aim[1], aim[2]), w, h))
    return out


FINE = {"STAIRS NOSE", "WALL BAR", "DOOR HANDLE", "RESCUE BOAT LINE", "GRILLE BLADE", "GALLERY BRACKET", "RAIL FOOT"}


def spare(parts):
    """From ten metres on without what only a close look shows: so nothing that is seen has to be thinned."""
    return parts if K.close() else [p for p in parts if p.name not in FINE]
