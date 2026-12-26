"""What the cars are made with (task 0836e3; no Blender).

A car is a table of measured numbers (:class:`Car`): the outline of its middle from the side, how far nose, screen and tail have gone back towards the corners, the line of
its waist, the half width up its height, and the outlines of glass, doors, lamps and openings. :class:`CarForm` = that table as one smooth outside (the vans' ``Form`` with a
waist that climbs, a cabin narrower than the body and a tail that is round from above too); ``make`` = the pieces, with the vans' words (``van_kit.Sheet``, ``Van``).

Metres; x forward from the front axle, y left, z up from the road.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import wheels
from .kit import FRONT, LEVEL, SIDE, TOP, Door, Part, bar, circle, cross, m3, part, plate, prism, rbox, rect, revolve, rounded, smoothstep, solid, triangles, tube
from .parts import opened, dress, fr_badge, lamp_box, lamp_over, number_plate, piece, resample, round_lamp, seat, steering, tagged
from .van_kit import PLAIN, Cut, Form, Pressed, Sheet, Stairs, Van, _round, ahead, bowl, cutter, even, far_off, grown, grown_cut, halves, less, poly_sd, soft_box, sym, through


class CarForm(Form):
    """``nose`` / ``tail`` = [(z, metres gone in at y = 0.75, power)]: how far the front (the rear) has gone in towards the corner at that height; one power of y, so it bends
    without a wave. ``waist`` = [(x, z)]: the line where the body ends and the cabin begins. ``half`` = [(height above the waist, half width)]: below it the body, above it the
    cabin. ``narrow`` / ``narrow_top`` = [(x, metres less on each side)] for body and cabin. ``crown`` = [(x, metres roof and bonnet have fallen at 1 m from the middle)].
    ``flat`` = the height of the lowest line that does not climb with the waist. ``cabin`` = (x of the screen's upper edge, x of the rear glass's): up to there nose and tail bend."""
    def __init__(self, outline, nose, tail, waist, half, narrow, narrow_top, crown, cabin, flat=.30, soft=.03):
        super().__init__(outline, [(0, [(0, 0), (1, 0)])], half, narrow, (9, 0), soft, 0)
        self.wide = max(b for _a, b in half)
        self.bends = [[even([(q[0], q[k]) for q in t], .20) for k in (1, 2)] for t in (nose, tail)]
        self.waist, self.above, self.fall = even(waist, .10), even(narrow_top, .25), even(crown, .15)
        self.w0, self.flat, self.cabin = float(self.waist(cabin[0])), flat, cabin

    def gone(self, y, z):
        """How far the nose has gone back at (y, z)."""
        far, n = self.bends[0]
        return far(z) * (np.minimum(np.abs(y), 1.0) / .75) ** n(z)

    def lifted(self, x, z):
        """The height above the waist, as the table of half widths counts it."""
        w = self.waist(x)
        body = self.w0 - self.flat
        return np.where(z > w, z - w, (np.maximum(z, self.flat) - w) * body / np.maximum(w - self.flat, .05) + np.minimum(z - self.flat, 0))

    def side(self, x, z):
        h = self.lifted(x, z)
        u = smoothstep((h + .02) / .16)
        return self.half(h) - self.narrow(x) * (1 - u) - self.above(x) * u

    def _back(self, y, z):
        far, n = self.bends[1]
        return far(z) * (np.minimum(np.abs(y), 1.0) / .75) ** n(z)

    def field(self, P):
        x, y, z = np.asarray(P, float).T
        a, b = self.cabin
        ahead, aft = smoothstep((x - a + .45) / .60), smoothstep((b + .45 - x) / .60)
        p, r = self.middle(x + self.gone(y, z) * ahead - self._back(y, z) * aft, z + self.fall(x) * y * y * smoothstep((z - .60) / .25))
        return _round(p, np.abs(y) - self.side(x, z), r)


def leaning(edge, lean, bend, high=.70):
    """The cabin's half of ``half``: from ``edge`` at the waist inwards by ``lean`` a metre, ever more by ``bend``: one even curve up to the roof."""
    return [(h, edge - lean * h - bend * h * h) for h in np.arange(0, high + .01, .05)]


# --------------------------------------------------------------------------------------------- a car as numbers
@dataclass(frozen=True)
class Car:
    """One car's table. Lines on the side are (x, z), on the front and the rear (y, z), on the bonnet (x, y); ``loop`` = points (x, y, z) round something that lies round a corner."""
    form: dict                                      # what ``CarForm`` asks for
    wb: float
    tyre: tuple                                     # radius, width, rim radius
    track: float                                    # to the outer face of a wheel's rim
    glass: tuple                                    # the side windows together, one outline
    posts: tuple                                    # ((x at the belt, x at the top, width), …): what stands between the panes, from the front
    doors: tuple                                    # ((front line, rear line), …): the joints of each door, from the sill up
    sill: float                                     # the doors' lower edge
    screen: tuple                                   # the windscreen's right half seen from the front (y, z), from the bottom to the top
    rear_glass: tuple                               # the rear window's, seen from behind
    bonnet: tuple                                   # half its outline from above, from the nose's middle round to the cowl's middle
    lip: tuple                                      # (y, z): the bonnet's front edge, seen from the front
    hatch: tuple                                    # half the tailgate's (or the boot lid's) outline from behind
    lamp: tuple                                     # loop of the left head lamp
    eyes: tuple                                     # (kind, y, z, radius): its lenses
    drl: tuple                                      # (y, z) of its daytime light
    turn: tuple                                     # … of its indicator
    tail: tuple                                     # loop of the left tail lamp
    zones: tuple                                    # (kind, outline (y, z)): what of it is not the tail light
    arch: tuple = (.372, .378)                      # a wheel's opening: half its width, its height over the hub
    grille: tuple = ()                              # openings on the front: half outlines (y, z)
    slats: tuple = ()                               # (outline number, heights of its bars)
    dark: tuple = ()                                # half outlines (y, z) of black fields on the front (no opening)
    vents: tuple = ()                               # loops of openings beside the grille
    plate: tuple = (.46, .52)                       # height of the number plate: front, rear
    badge: tuple = (.62, .90, .10)                  # height of the badge: front, rear; its size
    folds: tuple = ()                               # (line (x, z), depth, width): the sharp folds of the side
    low: tuple = ()                                 # the fold low in the doors
    ridges: tuple = ()                              # (line (x, y), depth, width, side) on the bonnet
    handles: tuple = ()                             # (x, z)
    handle: str = "bow"                             # "bow", "flush", "flap"
    mirror: tuple = (-.70, .96, .98)                # x, y, z of its middle
    mirror_foot: float = .90                        # height of its foot
    bumper: tuple = ()                              # the joint between bumper and wing (x, z), from the lamp to the arch
    rear_bumper: tuple = ()                         # … at the rear
    skirt: float = 0.0                              # black below this height at the sills; 0 = in the car's colour
    front_skirt: tuple = ()                         # half outline (y, z) of the black lower edge in front
    rear_skirt: tuple = ()                          # … behind
    reflex: tuple = (.58, .56)                      # y, z of the red reflectors
    marker: float = 0.0                             # height of the side markers; 0 = none (a car under 6 m needs none)
    seats: tuple = (-1.36, -2.22)                   # x of the front seats and the rear bench
    dash: float = -.62                              # x of the dashboard's edge
    wheel: tuple = (-.98, .86, .42)                 # steering wheel: x, z, lean
    floor: float = .30
    exhaust: tuple = (.52, 1)                       # y of the pipe, how many; () = none to be seen
    fuel: tuple = ()                                # (x, z) of its flap, on the right
    trim: str = "gloss"                             # the frame round the side windows
    line: str = ""                                  # a bright line under them: its material
    rails: bool = False                             # rails on the roof
    fin: bool = True                                # the aerial: a fin, else a rod
    spoiler: float = 0.0                            # how far a lip stands out over the rear window
    old: bool = False                               # chromed or bare details of forty years ago
    face: object = None                             # face(s, v, car): what this car's front has more
    back: object = None                             # back(s, v, car)
    rim: str = "alloy"
    top: str = "body"                               # the roof's colour
    pillar: str = ""                                # the last roof post's material, when it is another
    boot: bool = False                              # a boot lid of its own (saloon): the rear window stays in the body
    ride: float = 0.0
    power: tuple = ("engine",)                      # what it is sold with, the usual first: "engine", "battery"
    more: dict = field(default_factory=dict)


def cone(loop, soft=.005, reach=1.5, inside=.55, two=True):
    """A cut round a corner: what lies on the rays from a point ``inside`` metres behind it through ``loop`` (x, y, z); left and right (``two``)."""
    P = np.asarray(loop, float)
    m = P.mean(0)
    n = np.linalg.svd(P - m)[2][2]                                               # square to the loop's own plane
    c = np.array([-1.2, 0.0, .6])
    n = n if n @ (m - c) > 0 else -n
    A = m - n * inside
    w = m - A
    L = np.linalg.norm(w)
    w = w / L
    u = np.cross([0, 0, 1.0], w)
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    d = P - A
    t = L / (d @ w)
    o = np.stack([(d @ u) * t, (d @ v) * t], 1)
    if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]) < 0:
        o = o[::-1]
    k = .30

    r = soft

    def one(off=0.0):
        C = cross(o).offset(-r, m3.JoinType.Miter, 2.0).offset(r, m3.JoinType.Round, 2.0, 24)
        if off:
            C = C.offset(off, m3.JoinType.Round, 2.0, 24)
        if LEVEL[0] == "light":
            C = C.simplify(.006)
        M = C.scale((k, k)).extrude(L * (reach - k), 0, 0.0, (reach / k, reach / k))
        X = np.stack([u, v, w, A + w * L * k], 1)
        return M.transform(X)
    got = Cut(one, two)
    got.eye = A
    return got


def eased(pts, keep=(), times=2):
    """An open line with its corners cut, but at the points ``keep`` (numbers) and its ends."""
    P, k = [np.asarray(p, float) for p in pts], set(keep)
    for _ in range(times):
        out, now = [P[0]], set()
        for i in range(1, len(P) - 1):
            if i in k:
                now.add(len(out))
                out.append(P[i])
            else:
                a, b = np.linalg.norm(P[i] - P[i - 1]), np.linalg.norm(P[i + 1] - P[i])
                q = min(a, b) * .3
                out += [P[i] + (P[i - 1] - P[i]) * q / a, P[i] + (P[i + 1] - P[i]) * q / b]
        P, k = out + [P[-1]], now
    return np.array(P)


def between(front, rear, top=2.2):
    """The outline between two joints that run up from the sill."""
    a, b = [tuple(p) for p in front], [tuple(p) for p in rear]
    a, b = a + [(a[-1][0], top)], b + [(b[-1][0], top)]
    return np.array(a + b[::-1])


class Press(Pressed):
    """The vans' pressings, and a bonnet's folds where a car has its bonnet."""
    def ridge(self, line, drop, w, side=1, ends=.14):
        """A fold along the bonnet: ``line`` (x, y); the hollow lies towards the middle (``side`` -1: outwards)."""
        a = np.asarray(line, float)
        a = a[np.argsort(a[:, 0])]

        def f(P):
            d = np.maximum((np.interp(P[:, 0], a[:, 0], a[:, 1]) - np.abs(P[:, 1])) * side, 0) / w
            e = smoothstep((P[:, 0] - a[0, 0]) / ends) * smoothstep((a[-1, 0] - P[:, 0]) / ends) * smoothstep((P[:, 2] - .62) / .06)
            return -drop * e * d * np.exp((1 - d * d) / 2)
        self.of.append(f)
        for q in (-.10, 0, .10, 1.1):
            b = a - [0, side * w * q]
            c = cutter(np.concatenate([b, b[::-1] - [0, .30]]), TOP, .66, 1.4)(0)
            self.scores += [c, c.mirror([0, 1, 0])]
        return self


def opening(c: Car, x):
    """A wheel's opening in the side."""
    a = np.radians(np.linspace(0, 180, 25))
    z = c.tyre[0] - .015
    q = np.stack([c.arch[0] * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .94, z + c.arch[1] * np.abs(np.sin(a)) ** .94], 1)
    return np.concatenate([[(c.arch[0] * .97, .02)], q, [(-c.arch[0] * .97, .02)]]) + [x, 0]


def pressed(c: Car, f: CarForm) -> Press:
    """The side's folds and flares, the bonnet's ridges."""
    p = Press()
    if len(c.low):
        low = np.asarray(c.low, float)
        low = low[np.argsort(low[:, 0])]
        o = cross(np.concatenate([low, [(low[-1][0], -.2), (low[0][0], -.2)]]))
        for x in (0, -c.wb):
            o = o + cross(grown(opening(c, x), c.more.get("flare", .075)))
        o = o - cross(rect(-9, -1, 9, -.1))
        o = o.offset(.22, m3.JoinType.Round, 2.0, 32).offset(-.22, m3.JoinType.Round, 2.0, 32)                    # (no notch where the flare meets the lower line)
        p.waist(np.asarray(max(o.simplify(.002).to_polygons(), key=len)), [opening(c, 0), opening(c, -c.wb)], c.more.get("lean_from", .80), c.more.get("pit", .012), c.more.get("flare_out", .001), wide=c.more.get("flare_wide", .095), flare=.012, lip=(.012, .004), ahead=.20,
                below=-.006, hollow=.004, ends=(f.rear + .30, f.front - .42), y=.55)
    for line, drop, w in c.folds:
        p.crease(line, 1.4 * drop, .72 * w, "side", .60, taper=.75)
    for line, drop, w, side in c.ridges:
        p.ridge(line, drop, w, side)
    return p


# --------------------------------------------------------------------------------------------- the car
def halved(p, z):
    """A part whose triangles are cut along the height ``z``: a clean edge between two colours."""
    V, N, T, new = list(p.V), list(p.N), [], {}

    def at(a, b):
        k = (min(a, b), max(a, b))
        if k not in new:
            u, w = p.V[k[0]], p.V[k[1]]
            t = (z - u[2]) / (w[2] - u[2])
            new[k] = len(V)
            V.append(u + (w - u) * t), N.append(p.N[k[0]] * (1 - t) + p.N[k[1]] * t)
        return new[k]
    up = p.V[:, 2] > z
    for t in p.T.tolist():
        k = sum(bool(up[i]) for i in t)
        if k in (0, 3):
            T.append(t)
            continue
        while bool(up[t[0]]) != (k == 1) or bool(up[t[1]]) == (k == 1) or bool(up[t[2]]) == (k == 1):          # the corner that is alone comes first
            t = t[1:] + t[:1]
        a, b = at(t[0], t[1]), at(t[0], t[2])
        T += [[t[0], a, b], [a, t[1], t[2]], [a, t[2], b]]
    N = np.array(N)
    return replace(p, V=np.array(V), T=np.array(T, p.T.dtype), N=N / np.linalg.norm(N, axis=1, keepdims=True))


def _post(c, x0, x1, w):
    """A post between two panes: its middle stands at ``x0`` at the belt and at ``x1`` at the top of the glass."""
    o = np.asarray(c.glass, float)
    z0, z1 = o[:, 1].min(), o[:, 1].max()
    lean, a, b = (x1 - x0) / (z1 - z0), z0 - .1, z1 + .1
    p, q = x0 + lean * (a - z0), x0 + lean * (b - z0)
    return [(p - w / 2, a), (p + w / 2, a), (q + w / 2, b), (q - w / 2, b)]


def panes(c: Car):
    """The side windows one by one: their outlines, from the front."""
    G = cross(grown(c.glass, -.016))
    for x0, x1, w in c.posts:
        G = G - cross(_post(c, x0, x1, w))
    G = G.offset(-.012, m3.JoinType.Miter, 2.0).offset(.012, m3.JoinType.Round, 2.0, 24)
    return sorted((np.asarray(q) for q in G.to_polygons() if np.ptp(np.asarray(q)[:, 0]) > .07), key=lambda q: -q[:, 0].mean())


def in_posts(c: Car) -> tuple:
    """The door joints, each in the middle of its post where it runs beside the windows."""
    o = np.asarray(c.glass, float)
    z0, z1 = o[:, 1].min(), o[:, 1].max()

    def line(q):
        q = [tuple(p) for p in q]
        low = [p for p in q if p[1] < z0 + .03]
        if not low or q[-1][1] < z0 + .15:
            return q
        x = low[-1][0]
        x0, x1, w = min(c.posts, key=lambda p: abs(p[0] - x) + (1 if p[2] < .055 else 0))
        if abs(x0 - x) > .16 or w < .055:
            return q
        belt = z0 + .03 + max(np.interp(x0, *np.asarray(sorted(o[o[:, 1] < (z0 + z1) / 2].tolist()), float).T) - z0, 0)
        return [p for p in low if p[1] < belt - .03] + [(x0 + (x1 - x0) * (z - z0) / (z1 - z0), z) for z in (belt, z1)]
    return tuple((line(a), line(b)) for a, b in c.doors)


def flowing(o, times=3, most=60):
    """An outline whose flat corners (a measured point on a curve) are cut until it runs as a curve; its real corners stay."""
    P = np.asarray(o, float)
    for _ in range(times):
        a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
        la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
        turn = np.degrees(np.arccos(np.clip((a * b).sum(1) / np.maximum(la * lb, 1e-12), -1, 1)))
        out = []
        for p, u, w, t, i, j in zip(P, a, b, turn, la, lb):
            if 1.0 < t < most and min(i, j) > .012:
                k = min(.26 * min(i, j), .09)
                out += [p - u / i * k, p + w / j * k]
            else:
                out.append(p)
        P = np.array(out)
    return P


def make_of(c: Car, v):
    """The whole car but its wheels -> ``kit.Model``."""
    van, v = v, Van(v)
    c = replace(c, doors=in_posts(c))
    if v.near:
        line = lambda q: [tuple(p) for p in through(q, .06)]                                                                               # noqa: E731
        c = replace(c, glass=flowing(c.glass), doors=tuple((line(a), line(b)) for a, b in c.doors))
    v.sharp = ("body", "frit", "gloss")
    v.middle = .035                                                      # (Traffic: the dark sheet along the middle stays behind a bumper of a few flat pieces)
    f = CarForm(**c.form)
    s = Sheet(v, f, pressed(c, f))
    near, close, out = v.near, v.close, v.out
    full = lambda o: Cut(cutter(np.asarray(o, float), SIDE, -1.7, 1.7))                                                    # noqa: E731
    z = c.tyre[0] - .015
    for x in (0, -c.wb):
        v.arch(s, opening(c, x), x, z, c.tyre[0] + .045, (.50, .56), trim=c.more.get("arch_trim", 0), trim_mat="black")
        liner(v, c, f, x, z)
    lo = min(q[1] for q in c.glass)
    # ---- glass
    ws, rg = (flowing(sym(q), 2 if near else 0) for q in (c.screen, c.rear_glass))
    clear = less(grown(ws, -.040), [(-.07, ws[:, 1].max() - .17), (.07, ws[:, 1].max() - .17), (.09, 3), (-.09, 3)], r=.02)
    s.pane("WINDSCREEN", "front", ws, inner=clear, back=.004, gap=.005, deep=f.front - c.form["cabin"][0] + .35, dots=((.006, .0022), (.013, .0015)))
    s.pane("REAR GLASS", "back", rg, mat="smoke" if c.more.get("tint") else "pane", band=.045, back=.004, gap=.005, deep=c.form["cabin"][1] - f.rear + .30, dots=((.006, .0022), (.013, .0015)))
    for o in panes(c):
        dark = c.more.get("tint") and o[:, 0].mean() < c.doors[0][1][-1][0]                                # (behind the front doors: privacy glass)
        s.pane("DOOR GLASS", "side", o, mat="smoke" if dark else "pane", band=.004, back=.010, gap=.003, deep=.40, edge="rubber")
    G, names = cross(grown(c.glass, -.004)), ("FRONT DOOR", "REAR DOOR")       # (round its windows a door is its black frame: the painted posts and the roof edge are the body's)
    belt = belt_of(c)
    under = cross([(-9, c.sill), (9, c.sill)] + [(9, belt[-1][1])] + [tuple(p) for p in belt[::-1]] + [(-9, belt[0][1])])
    G = G + (cross(grown(c.glass, .016)) ^ under.offset(.022, m3.JoinType.Miter, 2.0) ^ cross(rect(-9, 0, max(q[0] for q in c.glass) - .05, 3)))       # (in one piece with the sheet below)
    leaves = {}
    for k, (a, b) in enumerate(c.doors):
        o = cross(between(a, b)) ^ (under + G)
        if k == 0:                                                       # ahead of its first joint only what the window needs
            o = o + (G ^ cross(between([(2, 0), (2, 2)], [(p[0], p[1]) for p in b])))
        o = o.offset(-.045, m3.JoinType.Miter, 2.0).offset(.045, m3.JoinType.Round, 2.0, 32) + (o ^ cross(rect(-9, belt[0][1] - .16, 9, 3)))       # (round below, square at the window)
        o = max(o.offset(-.002, m3.JoinType.Miter, 2.0).offset(.002, m3.JoinType.Miter, 2.0).to_polygons(), key=lambda q: abs(np.ptp(np.asarray(q)[:, 0])))
        leaves[k] = np.asarray(o, float)
    G = cross(c.glass)
    for i, o in leaves.items():                                          # the frame of each door's window, then what stands still
        q = G ^ cross(o).offset(-.002, m3.JoinType.Miter, 2.0)
        for w in q.to_polygons():
            if len(leaves) > 1 or v.near:
                s.cut(f"DOOR WINDOW FRAME {i + 1}", s.by("side", np.asarray(w), .40), c.trim, gap=.0015, r=.0012, depth=.010, lift=-.002)
    s.cut("DOOR WINDOW FRAME", s.by("side", c.glass, .40), c.trim, gap=.003, r=.002, depth=.010, lift=-.002)
    # ---- the shelf under the screen
    b0 = np.asarray(c.bonnet, float)
    ys = np.linspace(0, max(q[0] for q in c.screen) - .03, 20)
    edge = lambda y: np.interp(y, *np.asarray(sorted((q[1], q[0]) for q in b0[c.more.get("cowl_from", -5):]), float).T)             # noqa: E731  (the bonnet's rear edge)
    foot = f_x(f, ys, np.interp(ys, *np.asarray(sorted((q[0], q[1]) for q in c.screen[:4]), float).T) - .004)
    q = np.concatenate([np.stack([edge(ys) + .004, ys], 1), np.stack([np.minimum(foot, edge(ys) - .015), ys], 1)[::-1]])
    q = np.concatenate([q, (q * [1, -1])[::-1]])
    cowl = cross(q)
    q = np.asarray(max(cowl.to_polygons(), key=len))
    if c.more.get("cowl") == "panel":                                    # a black panel level with the sheet, from the bonnet to the screen
        s.panel("COWL", "roof", q, "gloss", f.top - lo + .30, gap=.003, r=.003, depth=.014)
    else:
        s.sunk("COWL", s.by("roof", q, f.top - lo + .16), .035, "black", "black", (-.25, 0, -1), gap=.003, r=.003)
    # ---- the face
    lamp = cone(c.lamp)
    glass = s.cut("HEAD LAMP COVER", lamp, "lens_white" if c.old else "clear", gap=.004, r=.002, depth=.008, lift=-.001)
    if c.old and glass is not None:                                       # ribbed glass: what one sees of the lamp, dark or lit
        v.out.remove(glass)
        v.out += [tagged(q, f"dipped.{k}", "lens") for q, k in zip(halves(glass), "LR")]
    s.sunk("HEAD LAMP", lamp, c.more.get("lamp_deep", .10), "bezel", "bezel", (-1, -.35, 0), .88, cut=False)
    eyes = [circle(y, zz, r + .009, 26 if near else 12) for _k, y, zz, r in c.eyes]
    if near:
        a = lamp.one
        E = None
        for o in eyes:
            q = cutter(o, FRONT, -.2, 1.3)(0)
            E = q if E is None else E + q
        s.inset("HEAD LAMP TRIM", "bezel", Cut(lambda off=0.0: a(off - .004) - E, True), .022, .035)
    for k, o in enumerate(c.grille):
        s.sunk("GRILLE" if k == c.more.get("grille", 0) else "INTAKE", s.by("front", sym(o), .75), .10, "black", "dark", gap=.002, r=.005)
    for k, w, mat in c.more.get("frames", ()):                            # a bright or black edge round an opening
        s.cut("GRILLE FRAME" if k == c.more.get("grille", 0) else "INTAKE FRAME", s.by("front", grown(sym(c.grille[k]), w), .75), mat, gap=.0015, r=.002, depth=.014, lift=.003)
    for o in c.vents:
        s.sunk("BUMPER VENT", cone(o, .018), .045, "black", "black", (-1, -.5, 0), .85, gap=.002, r=.005)
    if c.more.get("fog"):                                                 # round fog lamps
        y, zz, r = c.more["fog"]
        O = np.asarray(circle(y, zz, r, 24 if near else 10), float)
        s.sunk("FOG LAMP", cone(np.c_[f_x(f, O[:, 0], O[:, 1]), O], .004), .050, "chrome" if c.old else "bezel", "bezel", (-1, -.3, 0), .9, gap=.002, r=.004)
    for o in c.dark:
        s.panel("FRONT PANEL", "front", sym(o), "gloss", .75, gap=.002, r=.002, depth=.010, lift=-.002)
    # the bonnet
    half = [tuple(p) for p in eased(b0, c.more.get('bonnet_corners', ()))]
    top = s.by("roof", np.array(half + [(x, -y) for x, y in half[::-1] if y > 1e-6]), f.top - .55)
    lip = sorted(c.lip)
    over = s.by("front", sym([(0, lip[0][1]), *lip, (1.2, lip[-1][1]), (1.2, 1.5), (0, 1.5)]), f.front + .9)
    s.cut("BONNET", Cut(lambda off=0.0: top(off) ^ over(off)), "body", gap=.0032, r=.0032, depth=.020, lift=0)
    if c.front_skirt:
        s.cut("BUMPER LOWER", s.by("front", sym(c.front_skirt), 1.0), "bumper_black", gap=.002, r=.004, depth=.02, lift=.003)
    # ---- the rear
    tail = cone(c.tail)
    tail_lamps(s, v, c, tail)
    if c.more.get("outlet"):                                              # the exhaust ends in the bumper: a bright rim round a dark hole, one on each side
        y, z, w, h = c.more["outlet"]
        o = rounded([(y - w, z - h), (y + w, z - h), (y + w, z + h), (y - w, z + h)], .92 * h, 7)
        s.sunk("TAIL PIPE", s.by("backs", grown(o, -.007), .5), .09, "steel", "black", (1, 0, 0), .96, gap=.0004, r=.001)
        s.cut("TAIL PIPE RIM", s.by("backs", o, .5), "steel", gap=.002, r=.003, depth=.02, lift=.006)
    if c.rear_skirt:
        s.cut("REAR BUMPER LOWER", s.by("back", sym(c.rear_skirt), -c.wb - f.rear - .10), "bumper_black", gap=.002, r=.004, depth=.02, lift=.003)
    if c.more.get("bowl", True):
        z = c.plate[1]
        s.sunk("PLATE BOWL", s.by("back", rounded([(-.315, z - .070), (.315, z - .070), (.300, z + .098), (-.300, z + .098)], .03, 5), .5), .024, c.more.get("bowl_mat", "body"), c.more.get("bowl_mat", "body"), (1, 0, 0), .97, gap=0, r=.010)
    for o, mat in c.more.get("rear_panels", ()):                          # dark fields between the lamps
        s.panel("REAR PANEL", "back", sym(o), mat, .6, gap=.002, r=.002, depth=.010, lift=-.002)
    if c.boot:
        s.hatch = s.by("back", sym(c.hatch), deep_of(c))
    else:
        s.loop, s.up = hatch_loop(c, f)
        s.hatch = cone(s.loop, .012, 1.9, .80, False)
    s.cut("BOOT LID" if c.boot else "TAILGATE", s.hatch, c.more.get("hatch_mat", "body"), gap=.0045, r=.004, depth=.024)
    # ---- the sides
    for x, zz in c.handles:
        if c.handle == "flush":
            o = rounded([(x - .105, zz - .020), (x + .105, zz - .020), (x + .105, zz + .020), (x - .105, zz + .020)], .018, 5)
            s.panel("DOOR HANDLE", "side", o, "body", .5, gap=.003, r=.003, depth=.014, lift=.002)
        elif c.handle == "flap":
            o = rounded([(x - .085, zz - .026), (x + .085, zz - .026), (x + .085, zz + .026), (x - .085, zz + .026)], .006, 3)
            s.sunk("HANDLE BOWL", s.by("side", o, .5), .020, "black", "black", (0, -1, 0), .92, gap=.002, r=.002)
            P, N = s.line([(x + .010, zz + .010)], "side")
            v.pair([dress(s.S, "DOOR HANDLE", "black", P[0] - N[0] * .002, N[0], (.125, .024, .014), .004)])
        else:
            s.handle(x, zz, "side", w=.200, high=.078, deep=.026, hinge=1, mat="body")
    if c.fuel:
        s.panel("FUEL FLAP", c.more.get("fuel_side", "right"), c.fuel, gap=.003, r=.0025, depth=.012)
    for i, o in leaves.items():
        s.panel(names[i], "side", o, deep=.45, gap=.0042, r=.0036, depth=.024)
    # ---- the joints of the sheet itself
    if c.skirt:
        s.cut("SILL", s.by("side", [(.0, .05), (.0, c.skirt), (-c.wb, c.skirt + c.more.get("skirt_rise", 0)), (-c.wb, .05)], .5), "bumper_black", gap=.002, r=.004, depth=.016, lift=.003)
    if c.bumper:
        o = [(2, .05), (2, c.bumper[0][1])] + list(c.bumper) + [(.10, c.bumper[-1][1]), (.10, .05)]
        s.cut("BUMPER", full(o), "body", gap=.003, r=.0028, depth=.020)
    if c.rear_bumper:
        o = [(-9, .05), (-9, c.rear_bumper[0][1])] + list(c.rear_bumper) + [(-c.wb - .10, c.rear_bumper[-1][1]), (-c.wb - .10, .05)]
        s.cut("REAR BUMPER", full(o), "body", gap=.003, r=.0028, depth=.020)
    if c.top != "body" or near and c.more.get("ditch"):
        y1 = c.more.get("ditch", .50)
        a, b = c.form["cabin"]
        o = [(a + .05, -y1), (a + .05, y1), (b - .02, y1 - .05), (b - .02, -y1 + .05)]
        if c.top != "body":                                              # another colour goes on to the screen and to the tailgate
            o = [(a + .6, -y1), (a + .6, y1), (b - .02, y1 - .05), (b - .8, y1 - .05), (b - .8, -y1 + .05), (b - .02, -y1 + .05)]
        s.panel("ROOF", "roof", o, c.top, .25, gap=.0022, r=.002, depth=.010)
    if near:                                                              # wing and side wall: a joint down from the bonnet's corner, one at the rear
        x, zz = c.doors[0][0][-1]
        s.cut("WING", Cut(cutter(np.array([(x + .001, .02), (x + .001, 1.3), (2, 1.3), (2, .02)]), SIDE, .45, 1.7), True), "body", gap=.0022, r=.002, depth=.014)
    s.rest("BODY")
    face(s, v, c, van)
    dressed(s, v, c, van)
    if c.face:
        c.face(s, v, c)
    if c.back:
        c.back(s, v, c)
    # ---- inside and below
    share = {n: 1.0 for n, when in OPEN.items() if getattr(van, "doors", "closed") in when}
    if near and (van.split or share):                                      # the lining of a door goes with the door
        leaf_lining(s, v, c, leaves, float(np.mean([p[1] for p in belt])), .24)
        hang(v, c, belt)
    else:
        v.lining(s, float(np.mean([p[1] for p in belt])), .24)
        if van.split or share:
            hang(v, c, belt)
    cabin(s, v, c, belt)
    below(s, v, c, van)
    m = v.done(s, c.ride, van.split or bool(share), None, [(k, -1.55 if len(c.doors) > 1 else -1.2, .62, 1.0, .30, None) for k in (1, -1)])
    if share and not van.split:
        m.parts = [p.moved(node="body") if p.node in m.doors else p for p in opened(m.parts, m.doors, share)]
        m.doors = {}
    return m


def liner(v, c, f, x, z):
    """The black shell over a wheel, out to 8 mm behind the edge of the opening all the way round."""
    a = np.radians(np.linspace(-8, 188, 40 if v.near else 13))
    r = c.tyre[0] + .045 + (.012 if v.near else .022)
    X, Z = x + r * np.cos(a), z + r * np.sin(a)
    o = opening(c, x)[1:-1] - [x, 0]
    b = np.arctan2(o[:, 1] - z, o[:, 0])
    k = np.argsort(b)
    ex, ez = x + np.interp(a, b[k], o[k, 0]), np.interp(a, b[k], o[k, 1])                   # the opening's edge in the same direction
    y1 = f.side(ex, ez)
    for _ in range(3):                                                                      # round the nose and the tail the sheet lies further in
        lo, hi = np.full(len(a), .55), np.full(len(a), f.wide)
        for _k in range(18):
            m = (lo + hi) / 2
            out = f.field(np.stack([ex, m, ez], 1)) > 0
            lo, hi = np.where(out, lo, m), np.where(out, m, hi)
        y1 = lo
    y1 = np.maximum(y1 - .016, .56)
    n, i = len(a), np.arange(len(a) - 1)
    mid = np.stack([X, y1 - .045, Z], 1)
    V = np.concatenate([np.stack([ex + (X - ex) * .15, y1, ez + (Z - ez) * .15], 1), mid, np.stack([X, np.full(n, .55), Z], 1)])
    T = np.concatenate([np.stack(q, 1) for k in (0, n) for q in ((k + i, k + i + 1, k + n + i), (k + i + 1, k + n + i + 1, k + n + i))])
    g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if np.einsum("ij,ij->i", g, np.array([x, .7, z]) - V[T].mean(1)).sum() < 0:
        T = T[:, ::-1]
    v.pair([part("WHEEL ARCH LINER", "black", V, T, 40)])


def f_x(f, y, z):
    """x of the front at (y, z)."""
    a, b = np.full(len(y), f.front - 1.6), np.full(len(y), f.front + .1)
    z = np.broadcast_to(z, len(y))
    for _ in range(24):
        m = (a + b) / 2
        o = f.field(np.stack([m, y, z], 1)) > 0
        a, b = np.where(o, a, m), np.where(o, m, b)
    return a


def hatch_loop(c, f):
    """The tailgate's joint as points on the sheet, all the way round. From behind it was measured; where the sheet turns away from there (the roof's end) a few millimetres
    up are centimetres along, so its upper edge is laid as one even bow over the roof."""
    g = np.asarray(c.rear_glass, float)
    y1 = np.abs(g[g[:, 1] > g[:, 1].max() - .03, 0]).max()
    o = cross(sym(c.hatch)) + (cross(sym(c.rear_glass)).offset(.022, m3.JoinType.Round, 2.0, 24) ^ cross(rect(-y1, g[:, 1].max() - .02, y1, 3)))           # (above always outside the window)
    o = resample(rounded(np.asarray(max(o.to_polygons(), key=len)), .012, 3), 160)
    P = np.stack([f_back(f, o[:, 0], o[:, 1]), o[:, 0], o[:, 1]], 1)
    t = np.clip((f.normals(P)[:, 2] - .30) / .30, 0, 1) * np.clip((P[:, 2] - P[:, 2].max() + .16) / .05, 0, 1)
    up = t > .5
    mid = up & (np.abs(P[:, 1]) < .75 * np.abs(P[up, 1]).max())
    y = np.abs(P[mid, 1])
    a, b = np.linalg.lstsq(np.stack([np.ones(len(y)), y ** 2], 1), P[mid, 0], rcond=None)[0]
    w = t > 0
    P[w, 0] += t[w] * (a + min(max(b, -.5), 0) * P[w, 1] ** 2 - P[w, 0])
    z0 = P[w, 2] - .012
    for _ in range(30):                                                                             # (never beyond the roof's end)
        z = f_z(f, P[w, 0], P[w, 1])
        P[w, 0] += np.where(z < z0, .008, 0)
    P[w, 2] = np.maximum(z, z0)
    for _ in range(5):
        P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
    return P, up


def f_back(f, y, z):
    """x of the rear at (y, z)."""
    a, b = np.full(len(y), f.rear + .9), np.full(len(y), f.rear - .1)
    z = np.broadcast_to(z, len(y))
    for _ in range(24):
        m = (a + b) / 2
        o = f.field(np.stack([m, y, z], 1)) > 0
        a, b = np.where(o, a, m), np.where(o, m, b)
    return a


def f_side(f, x, z):
    """y of the left side at (x, z)."""
    a, b = np.full(len(x), .2), np.full(len(x), f.wide + .1)
    z = np.broadcast_to(z, len(x))
    for _ in range(24):
        m = (a + b) / 2
        o = f.field(np.stack([x, m, z], 1)) > 0
        a, b = np.where(o, a, m), np.where(o, m, b)
    return a


def f_z(f, xs, ys):
    """The roof's or the bonnet's height at (x, y), seen from above."""
    xs, ys = np.broadcast_arrays(np.asarray(xs, float), np.asarray(ys, float))
    a, b = np.full(xs.shape, .30), np.full(xs.shape, f.top + .10)       # (inside … outside)
    for _k in range(26):
        m = (a + b) / 2
        inside = f.field(np.stack([xs, ys, m], -1).reshape(-1, 3)).reshape(xs.shape) < 0
        a, b = np.where(inside, m, a), np.where(inside, b, m)
    return (a + b) / 2


def belt_of(c: Car):
    """The lower edge of the side windows, from the rear to the front."""
    o = np.asarray(c.glass, float)
    xs = np.linspace(o[:, 0].min() + .02, o[:, 0].max() - .02, 14)
    out = []
    a, b = o, np.roll(o, -1, 0)
    for x in xs:
        hit = (a[:, 0] - x) * (b[:, 0] - x) < 0
        q = a[hit, 1] + (b[hit, 1] - a[hit, 1]) * (x - a[hit, 0]) / (b[hit, 0] - a[hit, 0])
        out.append((float(x), float(q.min()) - .012))
    return out


def tail_lamps(s, v, c, cut):
    """The lamp round each rear corner: one cover in zones, behind it a dark bowl with a bright reflector and a guide of light."""
    a, first, lens = grown_cut(cut, -.004), None, []
    for k, (kind, o) in enumerate(c.zones):
        z = cutter(np.asarray(o, float), FRONT, s.B.rear - .4, s.B.rear + 1.0)(0)
        mine = z if first is None else z - first
        first = z if first is None else first + z
        mat = {"reversing": "lens_white", "indicator": "lens_amber"}.get(kind, "lens_red")
        got = s.S.cut("TAIL LAMP LENS", Cut(lambda off=0.0, m=mine: a.one(min(off, 0)) ^ m, True), mat, gap=0, r=.0012, depth=.006, lift=.001)
        if got is not None and len(got.T):
            lens.append((got, kind))
    lens.append((s.S.cut("TAIL LAMP LENS", Cut(lambda off=0.0: a.one(min(off, 0)) - first if first is not None else a.one(min(off, 0)), True), "lens_red", gap=0, r=.0012, depth=.006, lift=.001), "tail"))
    if v.near:
        s.cut("TAIL LAMP FRAME", cut, "gloss", gap=.003, r=.0015, depth=.012, lift=-.001)
    s.sunk("TAIL LAMP BOWL", grown_cut(cut, -.006), .050, "bezel", "bezel", (1, -.5, 0), .90, cut=False)
    names = {"tail": "tail", "stop": "stop", "indicator": "turn_rear", "reversing": "reversing", "rear_fog": "rear_fog"}
    lamps = []
    for p, kind in lens:
        v.out.remove(p)
        nm = names[kind]
        for q, k, fn in zip(halves(p), "LR", ("left", "right")):
            if not len(q.T):
                continue
            mine = [tagged(q, f"{nm}.{k}", "lens" if v.near else "face")]
            if v.near:
                m = (q.V.max(0) + q.V.min(0)) / 2
                P, N = s.line([(m[1], m[2])], "backs" if k == "L" else "back")
                if len(P):
                    n = N[0]
                    size = np.maximum(np.ptp(q.V, 0) * .70, .02)
                    mine.append(tagged(dress(s.S, "TAIL LAMP REFLECTOR", "reflector", P[0] - n * .032, n, (min(size[1], .18), min(size[2], .07), .010), .006), f"{nm}.{k}", "reflector"))
            v.out += mine
            lamps.append(lamp_over(f"{nm}.{k}", kind, mine[:1], (-1, 0, 0), **({"function": fn} if kind == "indicator" else {})))
    if v.near:                                                            # the guide of light inside the tail light's edge
        P = np.asarray(c.tail, float)
        m = P.mean(0)
        Q = m + (P - m) * .80
        o = s.S.form.onto(Q, 3)
        g = tube("TAIL LAMP GUIDE", "white_lamp", o - s.S.normals(o) * .014, .0045, 7, closed=True)
        for q, k in ((g, "L"), (g.mirrored(), "R")):
            v.out.append(tagged(q, f"tail.{k}", "source"))
    v.lamps += lamps


def face(s, v, c, van):
    """The lamps' insides, the bars in the openings, the plate, the badge, sensors, the day lights."""
    out, near = v.out, v.near
    L, lamps = [], []
    for i, (kind, y, z, r) in enumerate(c.eyes):
        P, N = s.line([(y, z)], "front")
        if not len(P):
            continue
        at = P[0] - [.050, .018, 0]
        L += bowl("HEAD LAMP", f"{kind}.L", at, r, .8 * r, 1, not c.old)
        lamps.append(round_lamp(f"{kind}.L", kind, at, r))
        if near:
            M = cross(circle(y - .018, z, r + .008, 32 if v.close else 18)) - cross(circle(y - .018, z, r + .002, 32 if v.close else 18))
            L.append(solid("HEAD LAMP MASK", "chrome", prism(M, FRONT, at[0] - .012, at[0] + .010), 40))

    if c.more.get("fog"):
        y, z, r = c.more["fog"]
        P, N = s.line([(y, z)], "front")
        at = P[0] - [.034, .010, 0]
        L += bowl("FOG LAMP", "fog.L", at, r * .82, .7 * r, 1, True)
        lamps.append(round_lamp("fog.L", "front_fog", at, r * .82))

    def ribbon(nm, kind, pts, high, back, mat, fn="", tag="DAY LIGHT"):
        pts = np.asarray(pts, float)
        if pts.shape[1] == 3:                                             # round the corner: points on the car
            P = s.S.form.onto(pts, 3)
            N = s.S.normals(P)
        else:
            P, N = s.line(pts if near else pts[::max(1, len(pts) - 1)], "front")
        b = max(high / 2, .003 if near else .010)
        g = tagged(bar(tag, mat, P - N * back, [(-.006, -b), (.003, -b), (.0045, -.5 * b), (.0045, .5 * b), (.003, b), (-.006, b)], N), nm, "source" if near else "face")
        L.append(g), lamps.append(lamp_over(nm, kind, [g], function=fn))
    if c.drl:
        ribbon("drl.L", "daytime", c.drl, .013, .007, "white_lamp")
    ribbon("position.L", "front_position", c.more.get("position", [(*p[:-1], p[-1] - .011) for p in c.drl]), .006, .007, "white_lamp", tag="POSITION LAMP")
    if c.turn:
        ribbon("turn_front.L", "indicator", c.turn, .016, .012, "lens_amber", "left", "INDICATOR")
    v.pair(L, lamps)
    bar_ = c.more.get("slat", [(-.030, -.007), (-.004, -.010), (.003, -.004), (.001, .007), (-.030, .005)])
    for k, zs in c.slats:
        o = sym(c.grille[k])
        nm = "GRILLE BLADE" if k == c.more.get("grille", 0) else "INTAKE SLAT"
        s.across(nm, c.more.get("slat_mat", "gloss"), o, zs, bar_, .010, n=25, short=.012)
        if near and c.more.get("bright"):
            s.across("GRILLE LINE", c.more["bright"], o, zs[:1], [(-.004, -.002), (.002, -.002), (.002, .002), (-.004, .002)], .004, n=25, short=.004)
    for o in c.grille:
        s.cooler(np.clip(sym(o), [-.52, 0], [.52, 9]), .085)               # (flat: it stays behind the flat of the nose)
    z = c.badge[0]
    P, N = s.line([(0, z)], "front")
    if z and len(P):
        n = N[0] / np.linalg.norm(N[0])
        out.extend(fr_badge(P[0] + n * c.more.get("badge_out", .003), n, c.badge[2], v.close) if near else [replace(p, name="BADGE MARK") for p in fr_badge(P[0] + n * .003, n, c.badge[2], near)])
    x = float(s.front_x(0, c.plate[0])) + c.more.get("plate_out", .004)
    if near:
        out.append(plate("PLATE PANEL", "bumper_black", rect(-.262, c.plate[0] - .058, .262, c.plate[0] + .058, .008, 3), FRONT, x - .035, x - .001, .003))
    out.extend(number_plate(np.array([x, 0, c.plate[0]]), np.array([1.0, 0, 0])))
    if v.close and not c.old:
        for y in (.30, .68):
            P, N = s.line([(y, c.more.get("sensor", .56))], "front")
            if len(P):
                v.pair([dress(s.S, "PARK SENSOR", "body", P[0] + N[0] * .001, N[0], (.020, .020, .004), .0095)])


def dressed(s, v, c, van):
    """What sits on the sheet: belt line, mirrors, markers, plate and lamps behind, aerial, wipers, exhaust, roof rails."""
    out, near = v.out, v.near
    belt = belt_of(c)
    if near:                                                              # (short pieces: a door takes its own along)
        belt = np.asarray(belt, float)
        q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(belt, axis=0), axis=1))])
        t = np.linspace(0, q[-1], int(q[-1] / .04))
        belt = np.stack([np.interp(t, q, belt[:, 0]), np.interp(t, q, belt[:, 1])], 1)
    sec = [(-.008, -.010), (.0025, -.009), (.0045, 0), (.0025, .009), (-.008, .010)]
    s.strip("BELT SEAL", c.line or "black", [(x, z + .010) for x, z in belt], sec, "side")
    if c.more.get("glass_line"):                                          # a bright line round the side windows
        G = cross(c.glass)
        for x0, x1, w in c.posts if c.old else ():                        # forty years ago each window had its own
            if w > .05:
                G = G - cross(_post(c, x0, x1, w))
        for o in G.offset(.004, m3.JoinType.Round, 2.0, 24).simplify(.0006).to_polygons():
            o = np.asarray(o, float)
            k = int(np.argmin(np.abs(o - belt[0]).sum(1)))
            s.strip("WINDOW LINE", c.more["glass_line"], np.concatenate([np.roll(o, -k, 0), o[k:k + 1]]) if near else o[::3], [(-.006, -.007), (.002, -.006), (.004, 0), (.002, .006), (-.006, .007)], "side")
    # ---- mirrors
    mx, my, mz = c.mirror
    w, h, d = c.more.get("mirror_size", (.172, .135, .150))
    y0, y1, z0, z1 = my - w / 2, my + w / 2, mz - h / 2, mz + h / 2
    r = (h * .34, h * .48, h * .44, h * .20)
    L, lamps = [], []
    cut = z0 + .36 * h
    cap, rim = v.mirror_shell("MIRROR", "body" if not c.old else "black", (mx - d * .42, mx + d * .58), (y0, y1), (z0, z1), .24, r)
    if near:
        cap = halved(cap, cut)
    m = cap.V[cap.T].mean(1)[:, 2] < cut
    if not c.old and near:
        L += [replace(piece(cap, cap.T[~m], cap.node), name="MIRROR CAP"), replace(piece(cap, cap.T[m], cap.node), mat="black")]
    else:
        L.append(cap)
    L += v.glass_in(rim, .010, .006)
    o = rim[:, 1:]
    lean = np.polyfit(o[:, 0], rim[:, 0], 1)
    t = np.asarray(m3.triangulate([o]), int)
    V = np.stack([np.polyval(lean, o[:, 0]) + .012, o[:, 0], o[:, 1]], 1)
    n = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    L.append(Part("MIRROR", "black", V, t if n[:, 0].sum() < 0 else t[:, ::-1], np.tile([-1.0, 0, 0], (len(V), 1))))
    P, N = s.line([(mx + c.more.get("mirror_arm", .035), c.mirror_foot)], "side")
    P, N = P[0], N[0]
    b = np.array([mx + .010, y0 + .055, z0 + .030])
    L.append(bar("MIRROR ARM", "black", through([P - N * .010, P + N * .030 + [0, 0, .004], (P + N * .05 + b) / 2 + [0, .0, -.004], b], .02),
                 [(-.040, -.010), (-.030, -.016), (.030, -.016), (.040, -.010), (.040, .010), (.030, .016), (-.030, .016), (-.040, .010)], np.array([0, 0, 1.0])))
    tree = s.S.bvh.FromPolygons(cap.V.tolist(), cap.T.tolist())
    hits = [q for q in (tree.ray_cast((mx + 1.0, y, cut + .010), (-1, 0, 0)) for y in np.linspace(y0 + .06, y1 - .020, 13 if near else 3)) if q[0] is not None]
    if c.old:                                                            # the wing's own amber lamp
        x, z = c.more["wing_lamp"]
        P, N = s.line([(x + .022, z), (x - .022, z)], "side")
        g = tagged(bar("WING LAMP", "lens_amber", P, [(-.004, -.011), (.006, -.010), (.010, 0), (.006, .010), (-.004, .011)], N), "turn_mirror.L", "face")
        L.append(g), lamps.append(lamp_over("turn_mirror.L", "indicator", [g], (0, 1, 0), function="left"))
    elif len(hits) > 1:
        # (a strip that follows the shell evenly: its own line, smoothed, a hair in front of the facets)
        Q, M = np.array([tuple(q[0]) for q in hits]), np.array([tuple(q[1]) if q[1].x > 0 else tuple(-q[1]) for q in hits]) * [1, 1, 0]
        for _ in range(3 if near else 0):
            Q[1:-1], M[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4, (M[:-2] + 2 * M[1:-1] + M[2:]) / 4
        M /= np.linalg.norm(M, axis=1, keepdims=True)
        g = tagged(bar("MIRROR INDICATOR", "lens_white", Q, [(-.008, -.006), (.004, -.006), (.0055, 0), (.004, .006), (-.008, .006)], M), "turn_mirror.L", "face")
        L.append(g), lamps.append(lamp_over("turn_mirror.L", "indicator", [g], (1, 0, 0), function="left"))
    v.pair(L, lamps)
    # ---- reflectors behind, a small amber one in front
    L, lamps = [], []
    y, z = c.reflex
    P, N = s.line([(q, z) for q in np.linspace(y - .085, y + .085, 9 if near else 2)], "back")
    p = tagged(bar("REFLECTOR", "lens_red", P, [(-.008, -.014), (.004, -.014), (.0055, 0), (.004, .014), (-.008, .014)], N), "reflector.L", "face")
    L.append(p), lamps.append(lamp_over("reflector.L", "reflector_red", [p], (-1, 0, 0)))
    if c.marker:
        P, N = s.line([(c.arch[0] + .13, c.marker)], "side")
        p = tagged(dress(s.S, "SIDE MARKER", "reflex_amber", P[0] + N[0] * .001, N[0], (.052, .016, .006), .002), "side_1.L", "face")
        L.append(p), lamps.append(lamp_over("side_1.L", "side_marker", [p], (0, 1, 0)))
    v.pair(L, lamps)
    # ---- the rear plate with its lamps, the badge, the high stop lamp
    z = c.plate[1]
    P, N = s.line([(0, z)], "back")
    at = P[0] + [(.012 if c.more.get("bowl", True) else -.004) + c.more.get("rear_plate_in", 0), 0, 0]
    if near:
        out.append(rbox("PLATE HOLDER", "black", (.030, .53, .118), at + [.016, 0, 0], .003, 1))
    out.extend(number_plate(at, np.array([-1.0, 0, 0])))
    for tag, y in (("L", .12), ("R", -.12)):
        q = s.line([(y, z + (.090 if c.more.get("bowl", True) else .069))], "back")
        p, a = lamp_box("PLATE LAMP", f"plate.{tag}", "plate", (.014, .045, .010), q[0][0] + [.008, 0, 0], (.36, 0, -.93), .0015, "white_lamp")
        out.append(p), v.lamps.append(a)
    if near and c.badge[1]:
        P, N = s.line([(0, c.badge[1])], "back")
        out.extend(fr_badge(P[0], N[0], c.badge[2] * .86, v.close))
    zz = c.more.get("stop_high", max(q[1] for q in c.rear_glass) - .022)
    if zz:
        P, N = s.line([(y, zz) for y in np.linspace(-.17, .17, 9 if near else 2)], "back")
        p = tagged(bar("HIGH STOP LAMP", "lens_red", P - N * .001, [(-.006, -.007), (.001, -.007), (.002, 0), (.001, .007), (-.006, .007)], N), "stop_high", "face")
        out.append(p), v.lamps.append(lamp_over("stop_high", "stop", [p], (-1, 0, 0)))
    if c.spoiler:
        out.append(spoiler(s, c, near))
    # ---- on the roof
    if near:
        x = c.more.get("fin_x", c.form["cabin"][1] + .28)
        z = float(s.line([(x, 0)], "roof")[0][0][2])
        if c.fin:
            o = through([(-.075, 0), (-.070, .030), (-.055, .058), (-.040, .062), (.02, .030), (.085, .004), (.095, 0)], .02)
            q = plate("AERIAL FIN", c.top if c.top != "body" else c.more.get("fin_mat", "body"), np.concatenate([o, [(.09, -.012), (-.075, -.012)]])[::-1], SIDE, -.016, .016, .009)
            q.V[:, 1] *= 1 - .72 * np.clip(q.V[:, 2] / .062, 0, 1)
            out.append(q.moved(t=(x, 0, z)))
        else:
            out += [soft_box("AERIAL FOOT", "black", (.075, .040, .030), (x, 0, z + .008), r=.014, taper=.5), tube("AERIAL", "black", [(x - .01, 0, z + .012), (x - .30, 0, z + .20)], [.0045, .0028], 6)]
    if c.rails:
        a, b = c.more.get("rail", (c.form["cabin"][0] - .12, c.form["cabin"][1] + .10))
        y = c.more.get("rail_y", .56)
        xs = np.linspace(a, b, 21 if near else 5)
        P, N = s.line([(x, y - .02 * abs(2 * k / (len(xs) - 1) - 1)) for k, x in enumerate(xs)], "roof")
        u = np.linspace(0, 1, len(xs))
        P = P + np.array([0, 0, 1.0]) * (.030 * np.minimum(1, np.minimum(u, 1 - u) / .07) ** .5 + .004)[:, None]
        v.pair([bar("ROOF RAIL", c.more.get("rail_mat", "alu"), P, [(-.012, -.012), (.008, -.014), (.013, -.006), (.013, .006), (.008, .014), (-.012, .012)], N)])
    # ---- wipers, exhaust
    if near:
        wipers(s, v, c)
        if c.more.get("rear_wiper", not c.boot):
            rear_wiper(s, v, c)
        if c.exhaust and van.power != "battery" and not c.more.get("outlet"):
            y, n = c.exhaust
            r, z = c.more.get("pipe", (.031, .262))
            x = float(s.line([(y, .30)], "back")[0][0][0]) if len(s.line([(y, .30)], "back")[0]) else s.B.rear + .10
            for q in ([y - (2 * r + .013) * k for k in range(n)] if n > 0 else [y, -y]):                                    # (-1: one on each side)
                at = (x + c.more.get("pipe_in", .035), q, z)
                out.append(revolve("TAIL PIPE", "steel", [(r - .001, .02), (r, -.004), (r - .003, -.006), (r - .005, 0), (r - .005, .16)], 28 if near else 12, "x").moved(t=at))
                out.append(revolve("TAIL PIPE", "dark", [(0, .06), (r - .004, .06)], 12, "x").moved(t=at))


def spoiler(s, c, near):
    """The lid's upper end drawn on over the glass: its upper side goes on as the roof ends, its lower side comes back to the window's edge."""
    half = c.more.get("spoiler_half", .94 * max(q[0] for q in c.rear_glass if q[1] > max(p[1] for p in c.rear_glass) - .03))
    y = np.linspace(-half, half, 33 if near else 7)
    P = s.loop[s.up]
    P = P[np.argsort(P[:, 1])]
    z = max(q[1] for q in c.rear_glass) + .010
    G, m = s.line(np.stack([y, np.interp(np.abs(y), *np.asarray(sorted((q[0], q[1]) for q in c.rear_glass if q[1] > z - .06), float).T) + .010], 1), "back")
    q = P[np.abs(P[:, 1]) < half]
    b, a = np.polyfit(q[:, 1] ** 2, q[:, 0], 1)                                                     # (the joint's bow)
    F, n = s.line(np.stack([np.maximum(a + b * y ** 2 - .012, G[:, 0] + .025), y], 1), "roof")
    k = np.clip(-n[:, 0] / np.maximum(n[:, 2], .1), 0, .45)
    t = np.stack([-np.ones(len(y)), 0 * y, -k], 1)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    e = (1 - np.abs(y / half) ** 6)[:, None]                                                        # it runs out to nothing at its ends
    long = np.maximum(F[:, 0] - (G[:, 0] - c.spoiler), .02)[:, None] / -t[:, :1]
    T = G + m * .002 + (F + t * long - G) * e
    down = np.array([0, 0, -1.0])
    ring = [F - n * .006, F + n * .0004, F + t * long * .5 * e + (G - F) * .5 * (1 - e) + n * .0012, T, T + down * .009 * e, G + m * .001 + (T - G) * .35 + down * .006 * e, G - m * .008]
    k, V = len(ring), np.stack(ring, 1).reshape(-1, 3)
    X = [q for i in range(len(y) - 1) for a in range(k - 1) for q in ((i * k + a, i * k + a + 1, i * k + k + a), (i * k + a + 1, i * k + k + a + 1, i * k + k + a))]
    X = np.array(X)
    a = V[X]
    if (np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])[:, 2][(X[:, 0] % k) == 1]).sum() < 0:
        X = X[:, ::-1]
    return part("ROOF SPOILER", c.more.get("spoiler_mat", "body"), V, X, 40)


def wipers(s, v, c):
    """Two wipers at rest along the screen's lower edge."""
    L = []
    zs = np.asarray(sorted(c.screen[:4]), float)
    low = lambda y: float(np.interp(abs(y), zs[:, 0], zs[:, 1]))                                                             # noqa: E731
    half = max(q[0] for q in c.screen)
    for y, tip in ((.78 * half, .02), (-.02 * half, -.70 * half)):
        blade = through([(y - .03, low(y) + .022), ((y + tip) / 2, low((y + tip) / 2) + .026), (tip, low(tip) + .034)], .05)
        b, bn = s.line(blade, "front")
        if len(b) < 4:
            continue
        L.append(bar("WIPER BLADE", "black", b + bn * .006, [(.006, -.005), (.006, .005), (.000, .007), (-.010, .0014), (-.010, -.0014), (.000, -.007)], bn))
        k = len(b) // 2
        P, N = s.line([(y, low(y) - .012)], "front")
        ft = P[0] + [.010, 0, -.008]
        L.append(revolve("WIPER FOOT", "black", [(0, .020), (.010, .019), (.014, .012), (.015, 0)], 16, "z").moved(t=ft))
        L.append(bar("WIPER ARM", "black", through([ft + [0, 0, .012], ft + [-.012, -.05, .024], b[max(k - 4, 1)] + bn[max(k - 4, 1)] * .016, b[k] + bn[k] * .016], .03), [(-.003, -.006), (.002, -.006), (.0035, 0), (.002, .006), (-.003, .006)], [.7, 0, .7]))
    v.out += L


def rear_wiper(s, v, c):
    """One at rest along the rear window's lower edge: its foot in the middle of the lid, right under the glass."""
    z0, wide = min(q[1] for q in c.rear_glass), max(q[0] for q in c.rear_glass)
    a, tip = .02, -.50 * wide
    zb = z0 + .050
    b, bn = s.line(through([(a - .02, zb - .006), ((a + tip) / 2, zb), (tip, zb + .004)], .05), "back")
    P, N = s.line([(a, z0 + .014)], "back")
    if len(b) < 4 or not len(P):
        return
    k, ft, n = len(b) // 2, P[0], N[0]
    L = [bar("REAR WIPER BLADE", "black", b + bn * .008, [(.006, -.004), (.006, .004), (.000, .006), (-.010, .0014), (-.010, -.0014), (.000, -.006)], bn),
         dress(s.S, "REAR WIPER FOOT", "black", ft + n * .008, n, (.050, .038, .020), .007),
         bar("REAR WIPER ARM", "black", through([ft + n * .016, ft + n * .024 + [0, -.06, .012], b[max(k - 3, 1)] + bn[max(k - 3, 1)] * .020, b[k] + bn[k] * .018], .03),
             [(-.004, -.010), (.002, -.009), (.004, 0), (.002, .009), (-.004, .010)], bn[k])]
    v.out += L


def cabin(s, v, c, belt):
    """Floor, dashboard, five seats, wheel."""
    out, near, S, B = v.out, v.near, s.S, s.B
    sy, z0 = .36, c.floor
    wx, wz, lean = c.wheel
    v.steer = ((wx, sy, wz), (-math.cos(lean), 0, math.sin(lean)))
    if not near:
        return
    h = B.wide - .12
    top = float(np.interp(c.dash, *np.asarray(belt).T))
    end = c.seats[1] - .42
    out.append(rbox("FLOOR", "interior", (c.dash + .55 - end, 2 * h - .06, .03), ((c.dash + .55 + end) / 2, 0, z0), .005, 1))
    ys = np.linspace(-(h - .02), h - .02, 19)
    path = np.stack([c.dash - .07 * (ys / h) ** 2, ys, np.full(19, top - .13)], 1)
    sec = [(-.60, .02), (-.28, -.030), (-.05, -.045), (.045, -.030), (.060, .02), (.030, .12), (.02, .32), (-.06, .42), (-.55, .42)]
    out.append(v.kept(S, bar("DASHBOARD", "van_trim", path, [(a, b - .0) for a, b in sec], [-1.0, 0, 0], angle=34), .055))
    out += [soft_box("INSTRUMENTS", "dark", (.16, .30, .075), (c.dash + .02, sy, top - .085), r=.03), rbox("INSTRUMENTS", "gloss", (.012, .24, .070), (c.dash - .062, sy, top - .10), .008, 1),
            rbox("INSTRUMENTS", "gloss", (.016, .24, .13), (c.dash - .068, 0, top - .14), .008, 1), rbox("CONSOLE", "van_trim", (.95, .20, .26), (c.dash - .40, 0, z0 + .14), .03, 1), rbox("DASHBOARD LINE", "alu", (.006, .44, .008), (c.dash - .062, -.46, top - .19), .002, 1)]
    a, b = math.cos(-lean), math.sin(-lean)
    out += [p.moved([[a, 0, b], [0, 1, 0], [-b, 0, a]], (wx, sy, wz)) for p in steering(.182)]
    out.append(tube("STEERING COLUMN", "dark", [(wx + .02, sy, wz - .02), (c.dash + .04, sy, top - .26)], .035, 8))
    q = np.diag([.92, 1.0, .78])
    for x, y, w in ((c.seats[0], sy, .50), (c.seats[0], -sy, .50), (c.seats[1], sy, .56), (c.seats[1], -sy, .56), (c.seats[1], 0, .30)):
        out += [v.kept(S, p.moved(q, (x, y, z0 + .01)), .06) for p in seat(w=w, near=near)]
    out.append(rbox("PARCEL SHELF", "van_trim", (max(.12, c.seats[1] - .48 - (B.rear + .42)), 2 * h - .22, .02), ((c.seats[1] - .48 + B.rear + .42) / 2, 0, float(belt[0][1]) - .06), .004, 0))
    P, N = s.line([(0, max(p[1] for p in c.screen) - .075)], "front")
    out += [soft_box("ROOM MIRROR", "black", (.035, .23, .062), P[0] + [-.11, 0, -.015], r=.02), dress(S, "SENSOR BOX", "dark", P[0] - N[0] * .040, N[0], (.10, .10, .050), .012)]


def below(s, v, c, van):
    """What hangs under a car: floor, subframes, arms, springs, tank or battery, exhaust."""
    out, near, B, wb, z = v.out, v.near, s.B, c.wb, c.tyre[0] - .012
    w = 2 * c.track - .56
    out += [rbox("UNDERSIDE", "dark", (B.front - B.rear - .59, w, .02), ((B.front + B.rear) / 2 + .125, 0, .235), .004, 0),
            rbox("UNDERSIDE", "dark", (wb - 2 * c.arch[0] - .06, 2 * B.wide - .16, .02), (-wb / 2, 0, .205), .004, 0)]
    if not near:
        return
    y = c.track - .15
    out.append(rbox("SUBFRAME", "chassis", (.42, .92, .05), (.02, 0, .205), .02, 1))
    out.append(rbox("SUBFRAME", "chassis", (.34, .98, .06), (-wb + .04, 0, .215), .02, 1))
    L = []
    for x in (0, -wb):
        L += [bar("CONTROL ARM", "castiron", [(x - .10, .42, z - .10), (x, .56, z - .105), (x + .01, y, z - .10)], [(-.010, -.028), (.010, -.028), (.010, .028), (-.010, .028)], [0, 0, 1.0]),
              rbox("KNUCKLE", "castiron", (.08, .05, .17), (x, y - .02, z), .02, 1), tube("DRIVE SHAFT", "chassis", [(x, .26, z - .01), (x, y, z)], .014, 8), tube("STRUT", "chassis", [(x - .02, y - .03, z + .05), (x - .05, y - .10, z + .32)], .026, 10)]
        a = np.linspace(0, 9 * math.pi, 64)
        L.append(tube("STRUT SPRING", "black", np.stack([x - .035 - .03 * a / a[-1] + .055 * np.cos(a), y - .07 - .04 * a / a[-1] + .055 * np.sin(a), z + .16 + .16 * a / a[-1]], 1), .0055, 5))
    v.pair(L)
    if van.power == "battery":
        out.append(rbox("BATTERY", "black", (wb - 2 * c.arch[0] - .22, 1.18, .10), (-wb / 2, 0, .195), .02, 1))
    elif c.exhaust:
        y0, z1 = c.exhaust[0], c.more.get("pipe", (0, .262))[1]
        out += [tube("EXHAUST PIPE", "steel", [(-.35, .10, .19), (-wb + .55, .10, .19), (-wb + .30, .16, .24), (-wb - .30, .20, .26), *(((B.rear + .55, y0, .30), (B.rear + .42, y0, .31)) if c.more.get("outlet") else ((B.rear + .28, y0, z1), (B.rear + .10, y0, z1)))], .026, 9, spline=4),
                soft_box("SILENCER", "steel", (.24, .52, .15), (B.rear + .34, y0 * .45, .27), r=.05, taper=.02), soft_box("FUEL TANK", "black", (.48, .98, .13), (-wb + .52, 0, .24), r=.05, taper=.02)]


DOOR_PARTS = ("FRONT DOOR", "REAR DOOR", "DOOR GLASS", "BELT SEAL", "DOOR HANDLE", "HANDLE BOWL", "DOOR LOCK", "MIRROR")


def leaf_lining(s, v, c, leaves, split, floor):
    """As ``Van.lining``, cut along the doors and the tailgate: what lies behind a door moves with it, and door and opening have an edge."""
    S, thick = s.S, .058
    C = S.coarse(.008)
    M = C.solid
    for w in s.holes:
        M = M - w
    where = {}
    for k, o in leaves.items():
        for t, side in (("l", 1), ("r", -1)):
            where[("door_f", "door_r")[k] + t] = prism(cross(o), SIDE, *sorted((side * .40, side * 1.7)))
    where["tailgate"] = s.hatch(0)
    rest = M
    for w in where.values():
        rest = rest - w
    room = m3.Manifold.cube([40, 10, 10], True).translate([0, 0, floor - 5.0])
    big = m3.Manifold.cube([40, 10, 20], True).translate([0, 0, split + 10])
    for node, q in [("body", rest), *((n, M ^ w) for n, w in where.items())]:
        V, T = C.surface(q)
        if len(T):
            N = S.normals(V)
            v.out.append(Part("JOINT BACK", "dark", V - N * .026, T, N, node))
        for w, mat in ((q - room - big, "van_trim" if node == "body" else "interior"), ((q - room) ^ big, "headliner" if node == "body" else "interior")):
            V, T = C.surface(w)
            if len(T):
                N = S.normals(V)
                v.out.append(Part("INNER SHELL", mat, V - N * (.042 if node == "body" else thick), T[:, ::-1], -N, node))
    edges = [(("door_f", "door_r")[k] + "l", o, "side") for k, o in leaves.items()] + [("tailgate", sym(c.hatch), "back")]
    for node, o, look in edges:
        o = np.asarray(o, float)
        o = resample(o, int(np.linalg.norm(o - np.roll(o, 1, 0), axis=1).sum() / .03))
        o = np.concatenate([o, o[:1]])
        if look == "back" and not c.boot:
            q = np.concatenate([s.loop, s.loop[:1]])[::2] - s.hatch.eye
            P, N = s.S.on_many(s.hatch.eye + 3 * q, -q / np.linalg.norm(q, axis=1, keepdims=True))
        else:
            P, N = s.line(o, look)
        if len(P) < 8:
            continue
        got = []
        for name, node_, grow in (("DOOR EDGE", node, -1), ("DOOR FRAME", "body", 1)):
            a, b = P - N * .020, P - N * (thick + .002)
            d = np.gradient(P, axis=0)
            n = np.cross(d, N) * grow
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
            m = len(P)
            V = np.concatenate([a, b])
            T = np.array([t for i in range(m - 1) for t in ((i, i + 1, m + i), (i + 1, m + i + 1, m + i))])
            T = T[np.linalg.norm(V[T[:, 0]] - V[T[:, 1]], axis=1) < .12]
            for f in (1, -1):                                               # (seen from both sides)
                got.append(Part(name, "body", V, T if f > 0 else T[:, ::-1], np.concatenate([n, n]) * f, node_))
        if look == "side":                                                # what one rests an arm on, and a pocket
            for z, w, h in ((split - .20, .085, .050), (o[:, 1].min() + .13, .060, .11)):
                near_ = o[(np.abs(o[:, 1] - z) < h / 2 + .035), 0]
                mid = o[:, 0].mean()
                if not (near_ > mid).any() or not (near_ < mid).any():
                    continue
                x1, x0 = near_[near_ < mid].max() + .05, near_[near_ > mid].min() - .06
                Q, M_ = s.line([(x, z) for x in np.linspace(x0, x1, 9)], "side")
                if len(Q) > 2:
                    got.append(bar("DOOR ARMREST", "interior", Q - M_ * thick, [(.004, -h / 2), (-w, -h / 2), (-w - .006, 0), (-w, h / 2), (.004, h / 2)], M_, node))
        v.out += got
        if look == "side":
            v.out += [q.moved(node=q.node.replace("l", "r") if q.node != "body" else "body", R=np.diag([1.0, -1.0, 1.0])) for q in got]


OPEN = {"door_fl": ("driver", "all"), "door_fr": ("all",), "door_rl": ("all",), "door_rr": ("all",), "tailgate": ("tailgate",)}     # which choice opens what


def inside(cs, Q):
    """Which points lie in an outline."""
    Q, m = np.asarray(Q, float), np.zeros(len(Q), bool)
    for o in cs.to_polygons():
        a, b = np.asarray(o, float), np.roll(np.asarray(o, float), -1, 0)
        for (x0, y0), (x1, y1) in zip(a, b):
            if y0 != y1:
                m ^= ((y0 > Q[:, 1]) != (y1 > Q[:, 1])) & (Q[:, 0] < (x1 - x0) * (Q[:, 1] - y0) / (y1 - y0) + x0)
    return m


def deep_of(c):
    """How far the tailgate or the boot lid reaches forward from the car's end."""
    return c.more.get("hatch_deep") or -min(q[0] for q in c.form["outline"]) + hinge_of(c)[0]


def hinge_of(c) -> tuple:
    """(x, z) of the tailgate's hinge."""
    return c.more.get("hinge", (c.form["cabin"][1] + .04, max(q[1] for q in c.hatch) - .02))


def hinges_of(c) -> dict:
    """{"door_fl": Door, … "tailgate": Door}: where they turn, how far."""
    out = {}
    for k, (a, _b) in enumerate(c.doors):
        for t, side in (("l", 1), ("r", -1)):
            out[("door_f", "door_r")[k] + t] = Door((float(a[-1][0]) - .02, side * (v_half(c) - .02), 0), "z", (-62, -60)[k] * side)
    x = hinge_of(c)
    out["tailgate"] = Door((x[0], 0, x[1]), "y", -c.more.get("hatch_open", 72))
    return out


def hang(v, c, belt):
    """The doors on their hinges, the tailgate on its own."""
    v.doors.update(hinges_of(c))
    whole = {"FRONT DOOR": "door_f", "REAR DOOR": "door_r", "DOOR WINDOW FRAME 1": "door_f", "DOOR WINDOW FRAME 2": "door_r"}                       # (whole parts: their triangles are long)
    v.out[:] = [q for p in v.out for q in ([piece(p, p.T[m], whole[p.name] + t) for t, m in (("l", p.V[p.T].mean(1)[:, 1] > 0), ("r", p.V[p.T].mean(1)[:, 1] < 0)) if m.any()] if p.name in whole else
                                           [p.moved(node="tailgate")] if p.name in ("BOOT LID", "TAILGATE", "REAR GLASS") else [p])]
    for k, (a, b) in enumerate(c.doors):
        n = ("door_f", "door_r")[k]
        x0, x1 = float(a[-1][0]), float(b[-1][0])
        for t, side in (("l", 1), ("r", -1)):
            v.with_[n + t] = (DOOR_PARTS if k == 0 else tuple(p for p in DOOR_PARTS if p != "MIRROR"), side, (x1, 9.0 if k == 0 else x0))
    H = cross(sym(c.hatch))
    edge = sym(c.hatch)
    for i, p in enumerate(list(v.out)):                                    # the part of the rear lamps that sits in the lid
        if p.name.startswith("TAIL LAMP") and p.node == "body":
            d = poly_sd(p.V[:, 1:], edge)
            if (d < 0).any():                                              # (cut along the joint: nothing of it sticks out of an open boot)
                a, b = ahead(p, 0, d), ahead(p, 0, -d)
                got = [replace(q, node=n) for q, n in ((a, "body"), (b, "tailgate")) if q is not None and len(q.T)]
                v.out[i] = got[0]
                v.out += got[1:]
    lid = ("BOOT LID", "BADGE", "REAR PANEL") if c.boot else ("TAILGATE", "REAR GLASS", "HIGH STOP LAMP", "ROOF SPOILER", "BADGE", "REAR PANEL", "REAR WIPER")
    if min(q[1] for q in c.hatch) < c.plate[1] - .05:
        lid += ("NUMBER PLATE", "PLATE HOLDER", "PLATE LAMP", "PLATE BOWL")
    v.with_["tailgate"] = (lid, 0, (-9, c.form["cabin"][1] + .4))


def v_half(c):
    return max(b for _a, b in c.form["half"])


def distant_of(c, v):
    return far_off(lambda q: make_of(c, q), v)


# --------------------------------------------------------------------------------------------- wheels
RIMS = (("alloy", "Alloy, ten spokes"), ("five", "Alloy, five spokes"), ("seven", "Alloy, seven spokes"), ("split", "Alloy, split spokes"), ("turbine", "Alloy, turned blades"), ("smooth", "Smooth covers"), ("steel", "Steel"))


def _turned(o, a):
    c, s = math.cos(a), math.sin(a)
    return np.asarray(o, float) @ np.array([[c, s], [-s, c]])


def car_rim(kind, rim, w, near, close):
    """The wheel inside a car's tyre: a deep well, a brake disc, and a face whose holes leave the spokes."""
    b = w / 2 * .82
    n = 64 if close else 40 if near else 16
    out = [revolve("RIM", "rim", [(rim + .010, b), (rim + .003, b + .004), (rim - .009, b - .004), (rim - .014, b - .022), (rim - .030, b - .045), (rim - .034, -b)], n, angle=45)]
    face_ = [(rim - .010, b - .006), (rim - .024, b + .001), (rim - .060, b - .006), (.075, b - .022), (.034, b - .018), (.020, b - .018), (.020, b - .046), (.075, b - .050), (rim - .060, b - .036), (rim - .016, b - .030)]
    r0, r1 = .066, rim - .021
    wide = lambda r, a: (r * math.cos(a), r * math.sin(a))                                                              # noqa: E731

    def hole(a0, a1, b0, b1, q0=r0, q1=r1, lean=0.0):
        """From angle a0 … a1 near the hub to b0 … b1 at the rim."""
        return rounded([wide(q0, a0), wide(q1, b0 + lean), wide(q1 * 1.004, (b0 + b1) / 2 + lean), wide(q1, b1 + lean), wide(q0, a1)], [.006, .012, 0, .012, .006], 3)
    holes = []
    if kind == "alloy":                                                          # five pairs
        for k in range(5):
            a = 2 * math.pi * k / 5
            holes += [_turned(hole(-.16, .16, -.13, .13, .085), a), _turned(hole(-.13, .13, -.33, .33, .075), a + math.pi / 5)]
    elif kind == "five":
        holes = [_turned(hole(-.30, .30, -.45, .45, .082), 2 * math.pi * k / 5) for k in range(5)]
    elif kind == "seven":                                                        # slim ones, a little leant
        holes = [_turned(hole(-.27, .27, -.36, .36, .080, lean=.10), 2 * math.pi * k / 7) for k in range(7)]
    elif kind == "split":                                                        # five spokes, each forked at the rim
        for k in range(5):
            a = 2 * math.pi * k / 5
            holes += [_turned(hole(-.34, .34, -.36, .36, .088), a), _turned(rounded([wide(.128, -.05), wide(r1, -.17), wide(r1 * 1.004, 0), wide(r1, .17), wide(.128, .05)], [.006, .012, 0, .012, .006], 3), a + math.pi / 5)]
    elif kind == "turbine":
        for k in range(9):
            o = rounded([wide(.072, -.16), wide(.13, .02), wide(r1, .16), wide(r1 * 1.003, .36), wide(r1, .55), wide(.14, .42), wide(.072, .20)], [.006, .03, .010, 0, .010, .03, .006], 3)
            holes.append(_turned(o, 2 * math.pi * k / 9))
    elif kind == "smooth":
        holes = [_turned(rounded([wide(.10, -.05), wide(r1, -.16), wide(r1, .10), wide(.10, .05)], [.004, .010, .010, .004], 3), 2 * math.pi * k / 6) for k in range(6)]
    f = revolve("RIM", "rim" if kind != "smooth" else "alu_paint", face_, n, closed=True, angle=40)
    from .kit import manifold
    if near:
        M = manifold(f)
        for h in holes:
            M = M - prism(cross(h), SIDE, b - .16, b + .06)
        f = solid("RIM", f.mat, M, 38)
        out.append(revolve("BRAKE DISC", "disc", [(.06, b - .095), (rim - .070, b - .095), (rim - .068, b - .098), (rim - .068, b - .118), (rim - .070, b - .120), (.06, b - .120)], 32, closed=True))
        out.append(wheels.ring_of(wheels.nut(.017, .012).moved(t=(0, b - .034, 0)), 5, .056, name="WHEEL BOLTS"))
    out.append(f)
    out.append(revolve("WHEEL BACK", "dark", [(0, b - .125), (rim - .035, b - .125)], 24 if near else 10))
    out.append(revolve("HUB CAP", "gloss", [(0, b - .009), (.024, b - .010), (.029, b - .013), (.031, b - .024)], 24 if near else 8))
    return out


def wheel_of(v):
    """A left wheel with its middle at 0; ``v`` = level, ``tyre_r``, ``tyre_w``, ``rim_r``, ``rim``."""
    from .van_kit import wheel
    if v.rim == "steel":
        from types import SimpleNamespace
        return wheel(SimpleNamespace(near=v.near, close=v.close, tyre_r=v.tyre_r, tyre_w=v.tyre_w, rim_r=v.rim_r, rim="steel", twin=False))
    r, w, rim = v.tyre_r, v.tyre_w, v.rim_r
    if not v.near:
        b = w / 2
        out = [revolve("TYRE", "rubber", [(rim, -b), (r * .97, -b), (r, -.8 * b), (r, .8 * b), (r * .97, b), (rim, b), (rim, b - .03)], 24, angle=50), revolve("RIM", "rim", [(rim, b - .03), (rim * .92, b - .015), (.055, b - .03), (0, b - .025)], 24, angle=50)]
        with_dark = []
        for k in range(5):                                                       # five dark wedges: spokes seen from the street
            a = 2 * math.pi * k / 5
            o = [(.085 * math.cos(a + q), .085 * math.sin(a + q)) for q in (-.30, .30)] + [(rim * .88 * math.cos(a + q), rim * .88 * math.sin(a + q)) for q in (.40, 0, -.40)]
            V = np.array([(p[0], b - .010, p[1]) for p in o])
            with_dark.append(part("RIM HOLE", "black", V, np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4]]), 20))
        for p in with_dark:
            q = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
            if q[:, 1].sum() < 0:
                p.T, p.N = p.T[:, ::-1], -p.N
        return out + with_dark
    h = r - rim - .012
    if v.close:
        got = [wheels.tyre(r, w, rim + .012, 64, True, block=0.0)]
        for q in (.34, .66):
            c, b = rim + q * (r - rim), w / 2
            got.append(revolve("TYRE LINE", "rubber", [(c - .003, b - .003), (c - .001, b + .0014), (c + .001, b + .0014), (c + .003, b - .003)], 60))
    else:
        b = w / 2
        side = [(rim + .008, b * .74), (rim + .012 + .16 * h, b * .93), (rim + .012 + .45 * h, b), (r - .085 * h, b * .895), (r, b * .78)]
        got = [revolve("TYRE", "rubber", side + [(q, -y) for q, y in side[::-1]], 40, angle=50)]
    got += car_rim(v.rim, rim, w, True, v.close)
    limit = 9000 if v.close else 2200
    if triangles(got) > limit:
        free = [p for p in got if len(p.T) > 200 and p.name == "RIM"]
        rest = triangles(got) - triangles(free)
        big = max(free, key=lambda p: len(p.T))
        want = max(200, limit - rest - sum(len(p.T) for p in free if p is not big))
        got = [Stairs(p, .02).to(1.0, want) if p is big else p for p in got]
    return got
