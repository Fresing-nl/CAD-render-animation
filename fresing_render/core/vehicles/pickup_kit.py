"""What the pickups and SUVs are made with, on ``van_kit.py`` (task 0836e2; no Blender).

``Body`` = the van's ``Form`` for a car: the bonnet and the roof fall towards the sides by a table along the car, the rear goes in at its corners, the
windows' half gets narrower towards the rear. ``Make`` = one vehicle while it is made: glass, lamps, grille, mirrors, seats, what hangs below, the
wheels, a pickup's bed. A design (``designs/pickup_*.py``, ``suv_*.py``) is its numbers and its own face and rear.

Metres; x forward from the front axle, y left, z up from the road. Outlines on front and rear are (y, z), on the side (x, z), from above (x, y).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from . import wheels
from .kit import FRONT, LEVEL, SIDE, TOP, Axle, Model, Part, bar, circle, cross, join, loops, m3, manifold, part, plate, prism, rbox, rect, revolve, rounded, smoothstep, solid, tube
from .parts import bowl, dress, fr_badge, lamp_box, lamp_over, number_plate, piece, resample, round_lamp, steering, tagged
from .van_body import rim_of
from .van_kit import Cut, Form, Pressed, Sheet, Stairs, Van, cutter, even, fewer, grown, grown_cut, halves, less, poly_sd, soft_box, sym, through
from .van_people._seat import seats

BLADE = [(-.030, -.010), (-.004, -.013), (.004, -.006), (.004, .006), (-.004, .012), (-.030, .009)]


def straight(rows, step=.22):
    """Points between the ends of a long run, so the curve through them stays straight there."""
    out, n = [], len(rows)
    for k, a in enumerate(rows):
        b = rows[(k + 1) % n]
        out.append(a)
        d = math.dist(a[:2], b[:2])
        if d > .45:
            m = int(d / step)
            for i in range(1, m):
                q = i / m
                out.append(tuple(a[j] + (b[j] - a[j]) * q for j in range(3)))
    return out


class Body(Form):
    """``crown`` = [(x, metres the top falls at 1 m from the middle)], from the height ``over`` on; ``tail`` = like ``back``, for the rear; ``upper`` =
    [(x, metres less on each side)] above ``belt``."""
    def __init__(self, outline, back, half, narrow=((0, 0),), crown=((0, .05),), over=.80, tail=((0, ((0, 0), (1, .04))),), upper=((0, 0),), belt=1.2, soft=.03, ahead=(-2.3, 1.3), aft=1.1):
        super().__init__(straight(outline), back, half, narrow, (9.0, 0.0), soft, 0.0)
        self.fall, self.over = even(crown, .06), over
        self.tail, self.upper, self.belt = [(z, even(t, .03)) for z, t in tail], even(upper, .10), belt
        self.at, self.aft = ahead, aft

    def gone_behind(self, y, z):
        a = np.abs(y)
        v = self.tail[0][1](a)
        for (z0, _f), (z1, g) in zip(self.tail[:-1], self.tail[1:]):
            v = v + (g(a) - v) * smoothstep((z - z0) / (z1 - z0))
        return v

    def side(self, x, z):
        return self.half(z) - self.narrow(x) - self.upper(x) * smoothstep((z - self.belt) / .35)

    def field(self, P):
        x, y, z = np.asarray(P, float).T
        ahead, aft = smoothstep((x - self.at[0]) / self.at[1]), smoothstep((self.rear + self.aft - x) / (self.aft * .8))
        p, r = self.middle(x + self.gone(y, z) * ahead - self.gone_behind(y, z) * aft, z + self.fall(x) * y * y * smoothstep((z - self.over) / .22))
        q = np.abs(y) - self.side(x, z)
        r = r * 1.24
        a, b = np.maximum(p + r, 0), np.maximum(q + r, 0)
        return np.minimum(np.maximum(p + r, q + r), 0) + (a ** 2.5 + b ** 2.5) ** .4 - r


# --------------------------------------------------------------------------------------------- outlines
def opening(x, z, w, top, n=2.3, low=.10, lean=0.0):
    """A wheel's opening in the side: ``w`` = half its width, ``top`` = its highest point; ``n`` = 2 round, more = squarer."""
    a = np.radians(np.linspace(0, 180, 37))
    c, s = np.cos(a), np.sin(a)
    X = x + w * np.sign(c) * np.abs(c) ** (2 / n) + lean * s
    Z = z + (top - z) * np.abs(s) ** (2 / n)
    return np.concatenate([[(x + w, low)], np.stack([X, Z], 1), [(x - w, low)]])


def screen(low, high, w0, w1, r=(.05, .07), n=5):
    """A windscreen or rear window seen from the front: from ``low`` to ``high`` (each: height in the middle, at the corner), half widths there."""
    a, b = low, high
    right = [(0, a[0]), (w0 * .5, a[0] + (a[1] - a[0]) * .25)]
    corner = rounded([(0, a[1]), (w0, a[1]), (w1, b[1]), (0, b[1])], [0, r[0], r[1], 0], n)
    c = [tuple(p) for p in corner if p[0] > w0 * .55]
    return sym(right + c + [(w1 * .5, b[0] + (b[1] - b[0]) * .25), (0, b[0])])


def swept(p: Pressed, o, out, wide=.16, top=9.0, y=.6, soft=.12):
    """A flare round an opening: ``out`` metres at its edge, gone after ``wide``; above ``top`` it fades."""
    o = np.asarray(o, float)

    def f(P):
        h = np.zeros(len(P))
        on = (np.abs(P[:, 1]) > y) & (P[:, 0] > o[:, 0].min() - wide) & (P[:, 0] < o[:, 0].max() + wide)
        if on.any():
            d = np.clip(poly_sd(P[on][:, [0, 2]], o) / wide, 0, 1)
            h[on] = out * (1 - smoothstep(d)) * (1 - smoothstep((P[on][:, 2] - top) / soft))
        return h
    p.of.append(f)
    for q in (0, .3, .6, 1):
        c = cutter(o, SIDE, y, 1.6)(q * wide)
        p.scores += [c, c.mirror([0, 1, 0])]
    return p


# --------------------------------------------------------------------------------------------- wheels
def alloy(kind, rim, w, near=True):
    """The wheel inside the tyre: ``five`` (broad spokes), ``six`` (double spokes), ``ten`` (thin ones), ``blades`` (turned, nearly closed), ``star``
    (five spokes that fork); the face bright, the pockets dark. The steel ones are the vans'."""
    if kind in ("steel", "steel_old", "slots", "cover"):
        return rim_of(kind, rim, w, near)
    b, n = w / 2 * .80, 60 if near else 12
    out = [revolve("RIM", "gloss" if near else "rim", [(rim + .010, b), (rim + .004, b + .004), (rim - .010, b - .006), (rim - .016, b - .030), (rim - .030, b - .055), (rim - .030, -b)], n, angle=45)]
    R = rim - .004
    face = [(R, b - .004), (R - .012, b + .002), (R - .030, b - .004), (.62 * rim, b - .016), (.075, b - .030), (.02, b - .030), (.02, b - .060), (.075, b - .060), (.62 * rim, b - .048), (R - .030, b - .040), (R, b - .030)]
    f = revolve("RIM", "alu_paint", face, n, closed=True, angle=40)
    if not near:
        return [out[0], revolve("RIM", "alu_paint", [(R, b - .004), (.62 * rim, b - .016), (0, b - .030)], n, angle=50), revolve("WHEEL BACK", "dark", [(0, b - .1), (rim - .03, b - .1)], n)]
    count, s0, s1, turn = {"five": (5, .046, .064, 0), "six": (6, .040, .058, 0), "ten": (10, .022, .026, 0), "blades": (7, .036, .095, .42), "star": (5, .052, .110, 0), "eight": (8, .030, .034, .0)}[kind]
    r0, r1 = .082 if kind != "ten" else .090, R - .024

    def polar(r, a):
        a = a + turn * (r - r0) / (r1 - r0)
        return r * math.cos(a), r * math.sin(a)

    def pocket(k):
        """The hole between spoke k and the next: spokes ``s0`` broad at the hub, ``s1`` at the rim."""
        a0, a1 = 2 * math.pi * k / count, 2 * math.pi * (k + 1) / count
        pts = []
        for q in np.linspace(0, 1, 9):
            r = r0 + (r1 - r0) * q
            pts.append(polar(r, a0 + (s0 + (s1 - s0) * q) / 2 / r))
        end, start = a1 - s1 / 2 / r1, a0 + s1 / 2 / r1
        pts += [polar(r1, a) for a in np.linspace(start, end, 12)[1:-1]]
        for q in np.linspace(1, 0, 9):
            r = r0 + (r1 - r0) * q
            pts.append(polar(r, a1 - (s0 + (s1 - s0) * q) / 2 / r))
        return rounded(pts, .010, 2) if len(pts) < 8 else np.array(pts)

    def slit(k, a, b_, wide0, wide1):
        """An opening in the middle of a spoke, from radius a to b_."""
        c = 2 * math.pi * k / count
        q = [polar(r, c + sg * t / 2 / r) for sg, rows in ((-1, ((a, wide0), (b_, wide1))), (1, ((b_, wide1), (a, wide0)))) for r, t in rows]
        return rounded(q, [min(wide0, wide1) * .4] * 4, 3)
    M = manifold(f)
    for k in range(count):
        o = cross(pocket(k))
        o = o.offset(-.007, m3.JoinType.Miter, 2.0).offset(.007, m3.JoinType.Round, 2.0, 16)
        M = M - prism(o, SIDE, b - .2, b + .1)
        if kind in ("six", "star"):
            M = M - prism(cross(slit(k, *((.115, r1 - .006, .010, .018) if kind == "six" else (.55 * R, r1, .010, .060)))), SIDE, b - .2, b + .1)
    f = solid("RIM", "alu_paint", M, 35)
    side = f.N[f.T].mean(1)[:, 1] < .55                                                             # (the pockets' walls: dark; only the face shines)
    out += [piece(f, f.T[~side], "body"), replace(piece(f, f.T[side], "body"), mat="gloss")]
    out += [revolve("HUB CAP", "gloss", [(0, b - .020), (.024, b - .021), (.030, b - .026), (.031, b - .045)], 24, angle=30),
            wheels.ring_of(wheels.nut(.017, .012).moved(t=(0, b - .036, 0)), 5 if count != 6 else 6, .054, name="WHEEL BOLTS"),
            revolve("BRAKE DISC", "disc", [(.07, b - .100), (rim * .78, b - .100), (rim * .78, b - .124), (.07, b - .124)], 32, closed=True),
            revolve("WHEEL BACK", "dark", [(0, b - .135), (rim - .03, b - .135)], 32),
            rbox("CALIPER", "castiron", (.07, .06, .15), (-.62 * rim, b - .105, .02), .015, 1)]
    return out


def tyre(r, w, rim, near=True, rough=False, close=True):
    if not near:
        return revolve("TYRE", "rubber", [(rim, -w / 2 * .8), (r * .97, -w / 2), (r, -.8 * w / 2), (r, .8 * w / 2), (r * .97, w / 2), (rim, w / 2 * .8)], 20, angle=50)
    if not close:                                                                                    # (Normal: round, without its grooves)
        b, h = w / 2, r - rim - .012
        side = [(rim + .008, b * .74), (rim + .012 + .16 * h, b * .93), (rim + .012 + .45 * h, b), (r - .085 * h, b * .895), (r, b * .78)]
        return revolve("TYRE", "rubber", side + [(q, -y) for q, y in side[::-1]], 40, angle=50)
    return wheels.tyre(r, w, rim + .012, 64, True, block=.011 if rough else .0)


@dataclass(frozen=True)
class Feet:
    """Wheels: radius, width, rim, track (half), wheelbase, look."""
    r: float
    w: float
    rim: float
    track: float
    wb: float
    kind: str = "five"
    rough: bool = False
    driven: tuple = (True, True)


class Level:
    def __init__(self, level, split):
        self.level, self.split, self.close, self.near = level, split, level == "close", level != "light"


# --------------------------------------------------------------------------------------------- one vehicle
class Make:
    """One pickup or SUV while it is made. ``s`` = the sheet that is worked on (the cab, then the bed)."""
    def __init__(self, level, split, feet: Feet):
        self.v = Van(Level(level, split))
        self.near, self.close, self.feet, self.out = self.v.near, self.v.close, feet, self.v.out
        self.boxes = []

    def sheet(self, form, pressed=None) -> Sheet:
        self.s = Sheet(self.v, form, pressed)
        return self.s

    # ------------------------------------------------------------------ arches, glass
    def arch(self, o, x, trim=.0, mat="black", stand=.012, liner=None, r=None):
        f = self.feet
        y1 = float(self.s.B.side(np.array([x]), np.array([.75]))[0])
        q = np.asarray(o, float)
        r = r or float(np.hypot(q[:, 0] - x, q[:, 1] - f.r)[q[:, 1] > f.r].max()) + .012             # (no daylight over the tyre)
        self.v.arch(self.s, o, x, f.r, r, liner or (f.track - f.w / 2 - .10, y1 - .03), trim=trim, stand=stand, trim_mat=mat)

    def windscreen(self, o, clear, deep=2.6):
        self.s.pane("WINDSCREEN", "front", o, inner=clear, back=.006, gap=.006, deep=deep, dots=((.006, .0024), (.013, .0017)))

    def side_glass(self, panes, frame, mat="gloss", gap=.004):
        """The panes of the left side (both are made) and the black round them, all inside ``frame``."""
        for name, o in panes:
            self.s.pane(name, "side", o, band=.008, back=.009, gap=.003, deep=.40, edge="rubber")
        self.s.cut("DOOR WINDOW FRAME", self.s.by("side", frame, .40), mat, gap=gap, r=.002, depth=.012, lift=-.002)

    def belt(self, line, mat="black", wide=.009):
        self.s.strip("BELT SEAL", mat, line, [(-.008, -wide), (.004, -wide * .8), (.006, 0), (.004, wide * .8), (-.008, wide)], "side")

    # ------------------------------------------------------------------ lamps
    def ribbon(self, L, lamps, nm, kind, yz, high, back, mat, fn="", tag="DAY LIGHT", look="front", aim=(1, 0, 0), frame=True):
        """A flat guide of light let into the trim."""
        s, near = self.s, self.near
        P, N = s.line(yz if near else yz[::max(1, len(yz) - 1)], look)
        b = high / 2 if near else max(high / 2, .010)
        if near and frame:
            L.append(bar("HEAD LAMP MASK", "chrome", P - N * back, [(-.010, -b - .003), (.001, -b - .003), (.001, b + .003), (-.010, b + .003)], N))
        g = tagged(bar(tag, mat, P - N * back, [(-.006, -b), (.004, -b), (.0055, -.5 * b), (.0055, .5 * b), (.004, b), (-.006, b)], N), nm, "source" if near else "face")
        L.append(g), lamps.append(lamp_over(nm, kind, [g], aim, function=fn) if fn else lamp_over(nm, kind, [g], aim))

    def headlamp(self, front, side, eyes, day=(), turn=None, depth=.11, box=True, way=(-1, -.30, 0), trim="bezel", eye_box=None):
        """A filled lamp round the corner: cover, a deep recess, a trim plate with an opening, lenses with rings; ``day`` = [(points, height)] the
        day light, ``turn`` = (points, height) the indicator. ``eyes`` = [(y, z, r)]: dipped, main."""
        s, v, near = self.s, self.v, self.near
        c = s.wrap(front, side)
        s.cut("HEAD LAMP COVER", c, "clear", gap=.005, r=.002, depth=.010, lift=-.001)
        s.sunk("HEAD LAMP", c, depth, "bezel", "bezel", way, .90, cut=False)
        hole = None
        if eyes:
            ys, zs, rs = np.array(eyes, float).T
            m = .012
            hole = eye_box if eye_box is not None else rounded([(ys.min() - rs[0] - m, zs[ys.argmin()] - rs[0] - m), (ys.max() + rs[0] + m, zs[ys.argmax()] - rs[0] - m), (ys.max() + rs[0] + m, zs[ys.argmax()] + rs[0] + m), (ys.min() - rs[0] - m, zs[ys.argmin()] + rs[0] + m)], .014, 4)
        L, lamps = [], []
        if near and box:
            room = s.wrap(grown(front, -.004), grown(side, -.004))
            cut = cutter(hole, FRONT, 0, 1.6)(0) if hole is not None else None
            s.inset("HEAD LAMP TRIM", trim, Cut(lambda off=0.0: room.one(off) - cut if cut is not None else room.one(off), True), .022, .040)
        n = 32 if v.close else 18
        for (nm, kind), (y, z, r) in zip((("dipped.L", "dipped"), ("main.L", "main"), ("main_2.L", "main")), sorted(eyes, key=lambda e: -e[0]) if eyes else ()):
            at = s.line([(y, z)], "front")[0]
            if not len(at):
                continue
            q = at[0] - [.050 if near else .004, 0, 0]
            L += bowl("HEAD LAMP", nm, q, r, .8 * r, 1, True)
            lamps.append(round_lamp(nm, kind, q, r))
            if near:
                M = m3.CrossSection([rect(y - r - .016, z - r - .014, y + r + .016, z + r + .014, .010, 3)]) - cross(circle(y, z, r + .003, n))
                L.append(solid("HEAD LAMP MASK", "bezel", prism(M, FRONT, q[0] - .012, q[0] + .008), 40))
                M = cross(circle(y, z, r + .007, n)) - cross(circle(y, z, r + .002, n))
                L.append(solid("HEAD LAMP MASK", "chrome", prism(M, FRONT, q[0] - .012, q[0] + .013), 40))
        if not eyes:                                                                       # the day light's strip is all that shows: the dipped light sits in it
            pass
        for k, (pts, high) in enumerate(day):
            self.ribbon(L, lamps, f"drl{'' if not k else '_' + str(k)}.L", "daytime" if not k else "front_position", pts, high, .010, "white_lamp")
        if turn is not None:
            self.ribbon(L, lamps, "turn_front.L", "indicator", turn[0], turn[1], .014, "lens_amber", "left", "INDICATOR")
        v.pair(L, lamps)

    def taillamp(self, back, side, chambers, frame="gloss", depth=.045, lift=.004):
        """A lamp at the rear corner: ``chambers`` = [(name, kind, look, outline (y, z))], what is left between them is the lamp's body."""
        s, v = self.s, self.v
        c = s.wrap(back, side, True) if side is not None else s.by("backs", back)
        lens = []
        for nm, kind, mat, o in chambers:
            q = cutter(np.asarray(o, float), FRONT, s.B.rear - .5, s.B.rear + 1.2)(0)
            q = q + q.mirror([0, 1, 0])
            a = grown_cut(c, -.007)
            p = s.S.cut("TAIL LAMP " + nm.upper(), Cut(lambda off=0.0, a=a, b=q: a(min(off, 0)) ^ b), mat, gap=.0015, r=.0015, depth=.006, lift=lift)
            p.name = "TAIL LAMP LENS"
            lens.append((p, nm, kind))
        s.cut("TAIL LAMP FRAME", c, frame, gap=.005, r=.002, depth=.014)
        for p, nm, kind in lens:
            v.out[:] = [q for q in v.out if q is not p]
            for q, k, fn in zip(halves(p), "LR", ("left", "right")):
                if len(q.T):
                    q = tagged(q, f"{nm}.{k}", "face")
                    v.out.append(q)
                    v.lamps.append(lamp_over(f"{nm}.{k}", kind, [q], (-1, 0, 0), **({"function": fn} if kind == "indicator" else {})))

    def light_over(self, name, kind, part_, aim, fn=""):
        p = tagged(part_, name, "face")
        self.out.append(p)
        self.v.lamps.append(lamp_over(name, kind, [p], aim, **({"function": fn} if fn else {})))

    # ------------------------------------------------------------------ grille and openings
    def grille(self, name, o, bars=(), uprights=(), fin="black", blade="gloss", depth=.09, back=.012, frame=None, mesh=None, cooler=True, section=BLADE, wall="black"):
        """An opening with walls; ``bars`` = heights of broad blades, ``uprights`` = places of fins, ``mesh`` = (step y, step z): a pattern of
        slanting bars, ``frame`` = the look of a rim round it."""
        s, near = self.s, self.near
        s.sunk(name, s.by("front", o), depth, wall, "dark", gap=.004, r=.004)
        if bars:
            s.across("GRILLE BLADE", blade, o, bars, section, back)
        if len(uprights):
            s.upright("GRILLE FIN", fin, grown(o, -.006), uprights, [(-.022, -.0035), (0, -.002), (0, .002), (-.022, .0035)], back + .030)
        if near and frame:
            P, N = s.ring(o, "front", 96)
            self.out.append(bar("GRILLE FRAME", frame, P, [(-.040, -.002), (.004, -.002), (.007, .003), (.006, .010), (-.003, .013), (-.040, .008)], N, closed=True))
        if near and cooler:
            s.cooler(o, depth - .015)
        if near and mesh:
            self.pattern(name + " MESH", o, *mesh, back=back + .018)

    def pattern(self, name, o, dy, dz, back=.03, r=.0038, mat="black"):
        """A grid of slanting bars behind an opening: our own pattern, long flat diamonds."""
        s = self.s
        o = np.asarray(o, float)
        y1, z0, z1 = np.abs(o[:, 0]).max(), o[:, 1].min(), o[:, 1].max()
        inside = cross(grown(o, .002))
        T = m3.CrossSection()
        k = dz / dy
        n = int((2 * y1 + (z1 - z0) / k) / dy) + 2
        for i in range(-n, n + 1):
            for sg in (1, -1):
                c = i * dy
                a, b = (c, z0), (c + sg * (z1 - z0) / k, z1)
                d = np.array([b[0] - a[0], b[1] - a[1]])
                m = np.array([-d[1], d[0]]) / np.linalg.norm(d) * r
                T = T + m3.CrossSection([np.array([np.array(a) - m, np.array(b) - m, np.array(b) + m, np.array(a) + m])[::(1 if sg > 0 else -1)]], m3.FillRule.NonZero)
        M = T ^ inside
        if M.is_empty():
            return
        p = solid(name, mat, prism(M, FRONT, -.006, .006), 30)
        x = s.front_x(np.clip(p.V[:, 1], -y1, y1), np.clip(p.V[:, 2], z0, z1))
        p.V[:, 0] += x - back
        self.out.append(p)

    def badge(self, y, z, h, look="front", out=.004):
        P, N = self.s.line([(y, z)], look)
        self.out += fr_badge(P[0] + N[0] * out, N[0], h, self.near)

    def plate(self, z, look="front", out=.010, holder=True, back=.05, y=0.0):
        P, N = self.s.line([(y, z)], look)
        n = np.array([1.0 if look == "front" else -1.0, 0, 0])
        self.out += number_plate(P[0] + n * out, n)
        if holder:
            self.out.append(rbox("PLATE PANEL", "black", (back, .54, .125), P[0] + n * (out - back / 2 - .001), .004, 1))

    def bonnet(self, x, z, w, side, front, low, r=.004):
        """The bonnet: from its rear edge (``x`` in the middle, at the height ``z``, ``w`` half as wide) along ``side`` [(x, y)] to ``front`` = its lower
        edge seen from the front [(y, z)]; ``low`` = how far below the roof it reaches."""
        s = self.s
        y = np.linspace(0, w, 24)
        half = np.concatenate([np.stack([x - s.B.gone(y, np.full(24, z)), y], 1), rounded(side, [.02] + [.3] * (len(side) - 2) + [0], 5), [(1.5, side[-1][1])]])
        o = np.concatenate([half, (half * [1, -1])[::-1]])
        a, b = s.by("roof", o, low), s.by("front", np.concatenate([sym([*front, (front[-1][0], 2.2)]), np.zeros((0, 2))]), 2.4)
        s.cut("BONNET", Cut(lambda off=0.0: a(off) ^ b(off)), "body", gap=.0045, r=r, depth=.022, lift=.002)

    # ------------------------------------------------------------------ mirrors, handles, wipers
    def mirror(self, x, y, z, foot, mat="body", low=.38, lean=.18, r=(.04, .06, .06, .045), arm="black", foot_size=(.10, .055, .030)):
        """A mirror: housing ``x`` = (glass, nose), ``y``, ``z`` = (inner, outer), (low, high); its lower share ``low`` black; ``foot`` = (x, z) on the side."""
        s, v = self.s, self.v
        L = []
        zm = z[0] + (z[1] - z[0]) * low
        shell, rim = v.mirror_shell("MIRROR", mat, x, y, z, lean, r)
        if low > 0:
            a, b = sliced(shell, zm)
            L += [a, replace(b, mat="black")]
        else:
            L.append(shell)
        L += v.glass_in(rim, .010, .008)
        P, N = s.line([foot], "side")
        P, N = P[0], N[0]
        inner = np.array([(x[0] * .45 + x[1] * .55), y[0] + .03, z[0] + .025])
        L.append(bar("MIRROR ARM", arm, through([P - N * .01, P + N * .030, (P + N * .030 + inner) / 2 + [0, 0, .004], inner], .02), [(-.030, -.010), (.030, -.010), (.036, 0), (.030, .010), (-.030, .010), (-.036, 0)], np.array([0, 0, 1.0])))
        L.append(dress(s.S, "MIRROR FOOT", arm, P + N * .006, N, foot_size, .010))
        lamps = []
        if self.near:                                                                       # the indicator: a thin line in the housing's nose
            zz = zm + .012
            from mathutils.bvhtree import BVHTree
            tree = BVHTree.FromPolygons(shell.V.tolist(), shell.T.tolist())
            hits = [h for h in (tree.ray_cast((x[1] + .3, q, zz), (-1, 0, 0)) for q in np.linspace(y[0] + .07, y[1] - .012, 8)) if h[0] is not None]
            if len(hits) > 3:
                p = tagged(bar("MIRROR INDICATOR", "lens_amber", [tuple(h[0]) for h in hits], [(-.006, -.004), (.002, -.004), (.003, 0), (.002, .004), (-.006, .004)], [tuple(h[1] * (1 if h[1].x > 0 else -1)) for h in hits]), "turn_mirror.L", "face")
                L.append(p)
                lamps.append(lamp_over("turn_mirror.L", "indicator", [p], (1, 0, 0), function="left"))
        v.pair(L, lamps)

    def flap(self, x, z, look="side", w=.21, h=.030, mat="body", bowl_=True):
        """A handle as cars have it: a slim grip over a shallow bowl. Call it before the door is cut."""
        s = self.s
        if self.near and bowl_:
            o = rounded([(x - w * .40, z - .035), (x + w * .34, z - .035), (x + w * .34, z + .035), (x - w * .40, z + .035)], .033, 5)
            s.sunk("HANDLE BOWL", s.by(look, o), .022, "body", "body", (0, -1, 0), .90, gap=.001, r=.006)
        q = np.linspace(-1, 1, 11 if self.near else 4)
        P, N = s.line(np.stack([x + q * w / 2, np.full(len(q), z + .004)], 1), look)
        away = .014 + .020 * (1 - q ** 6)
        P = P + N * away[:, None]
        k = np.clip(1.05 - q ** 8 * .45, .5, 1)
        p = bar("DOOR HANDLE", mat, P, [(-.007, -h / 2), (.004, -h / 2), (.009, -h / 4), (.010, h / 6), (.005, h / 2), (-.007, h / 2)], N)
        del k
        feet = [rbox("DOOR HANDLE", mat, (.030, .030, h * .8), P[i] - N[i] * .014, .006, 1) for i in (0, -1)]
        self.out += [p, *feet] + ([p.mirrored(), *[f.mirrored() for f in feet]] if look == "side" else [])

    def wipers(self, z, y=((.58, -.02), (-.04, -.60)), lift=.012, drop=.045, rise=.010):
        """Two wipers along the screen's lower edge."""
        s = self.s
        if not self.near:
            return
        for a, b in y:
            yy = np.linspace(a, b, 12)
            P, N = s.line(np.stack([yy, z + rise * np.linspace(0, 1, 12)], 1), "front")
            self.out.append(bar("WIPER BLADE", "black", P + N * lift, [(.008, -.005), (.008, .005), (0, .007), (-.010, .0015), (-.010, -.0015), (0, -.007)], N))
            f = s.line([(a + .05, z - drop)], "front")[0]
            if len(f):
                self.out.append(tube("WIPER ARM", "black", through([f[0] + [.012, 0, .012], P[1] + N[1] * .040, P[5] + N[5] * .026], .04), .007, 6))

    def scuttle(self, x, w, z=0.0):
        """The black strip at the foot of the screen, under the bonnet's rear edge: from ``x`` in the middle, ``w`` half as wide."""
        s = self.s
        y = np.linspace(0, w, 16)
        g = s.B.gone(y, np.full(16, z or 1.2))
        side = [np.stack([x - d - g, sg * y], 1) for d, sg in ((0, 1), (.30, 1), (.30, -1), (0, -1))]
        s.cut("SCUTTLE", s.by("roof", np.concatenate([side[0], side[1][::-1], side[2], side[3][::-1]]), .75), "black", gap=.004, r=.003, depth=.02, lift=-.006)

    def aerial(self, x, y=0.0, fin=True):
        z = float(self.s.line([(x, y)], "roof")[0][0][2])
        if fin:
            self.out.append(soft_box("AERIAL FOOT", "gloss", (.16, .045, .066), (x, y, z + .024), r=.020, taper=.75, near=self.near))
        elif self.near:
            self.out += [soft_box("AERIAL FOOT", "black", (.07, .045, .030), (x, y, z + .010), r=.014, taper=.4), tube("AERIAL", "black", [(x, y, z + .02), (x - .10, y, z + .20), (x - .16, y, z + .34)], [.006, .004, .003], 6)]

    def rails(self, x0, x1, y, high=.045, mat="alu", feet=2):
        """Roof rails."""
        s = self.s
        xs = np.linspace(x0, x1, 16 if self.near else 4)
        yy = y - .012 * np.linspace(1, -1, len(xs)) ** 2
        P, _N = s.line(np.stack([xs, yy], 1), "roof")
        q = np.linspace(-1, 1, len(xs))
        P = P + np.stack([0 * q, 0 * q, high * (1 - q ** 8) + .004], 1)
        L = [bar("ROOF RAIL", mat, P, [(-.012, -.014), (.012, -.014), (.016, 0), (.010, .014), (-.010, .014), (-.016, 0)], np.array([0, 1.0, 0]))]
        for x in np.linspace(x0, x1, feet + 2)[1:-1]:
            z = float(s.line([(x, y)], "roof")[0][0][2])
            L.append(rbox("ROOF RAIL FOOT", mat, (.09, .024, high), (x, y - .006, z + high / 2 - .004), .008, 1))
        self.v.pair(L)

    # ------------------------------------------------------------------ inside and below
    def cabin(self, floor, dash, sill, wheel, rows, high, wall=None, split=1.0, seat_y=.38, light=None):
        """Seats, dashboard, wheel. ``dash`` = x of its edge towards the seats, ``sill`` = its height; ``wheel`` = (x, z, lean); ``rows`` = x of the
        seats' middles; ``high`` = the roof's height inside; ``wall`` = x of the wall behind."""
        s, v, out = self.s, self.v, self.out
        v.lining(s, light or high - .25, floor)
        wx, wz, lean = wheel
        c, d = math.cos(-lean), math.sin(-lean)
        v.steer = ((wx, seat_y, wz), (-math.cos(lean), 0, math.sin(lean)))
        if not self.near:
            return
        h = float(s.B.side(np.array([dash]), np.array([sill]))[0]) - .07
        end = (wall if wall is not None else rows[-1] - .45)
        out.append(rbox("FLOOR", "interior", (dash + .50 - end, 2 * h - .1, .04), ((dash + .50 + end) / 2, 0, floor), .005, 1))
        ys = np.linspace(-(h - .02), h - .02, 21)
        path = np.stack([dash - .06 * (ys / h) ** 2, ys, np.full(21, sill)], 1)
        sec = [(-.55, .02), (-.26, -.020), (-.05, -.035), (.05, -.030), (.075, .01), (.06, .10), (.02, .13), (.02, .30), (-.06, .40), (-.55, .40)]
        out.append(v.kept(s.S, bar("DASHBOARD", "van_trim", path, sec, [-1.0, 0, 0], angle=34), .05))
        out += [soft_box("INSTRUMENTS", "dark", (.18, .36, .08), (dash + .03, seat_y, sill + .040), r=.035), rbox("INSTRUMENTS", "gloss", (.012, .28, .16), (dash - .080, 0, sill - .02), .008, 1)]
        out.append(rbox("CONSOLE", "van_trim", (.75, .22, .22), (dash - .42, 0, floor + .20), .03, 1))
        for k, x in enumerate(rows):
            out += seats([x], (-seat_y, seat_y) if not k else (-.42, 0, .42), floor, high - floor)
        out += [p.moved([[c, 0, d], [0, 1, 0], [-d, 0, c]], (wx, seat_y, wz)) for p in steering(.185)]
        out.append(tube("STEERING COLUMN", "dark", [(wx + .02, seat_y, wz - .02), (dash + .04, seat_y, sill - .12)], .035, 8))
        P = s.line([(0, high - .16)], "front")[0]
        if len(P):
            out.append(soft_box("INNER MIRROR", "black", (.03, .24, .065), P[0] - [.13, 0, 0], r=.014))

    def below(self, floor, half, truck=False, tail=None, front=None, exhaust=-1):
        """What hangs under the floor: dark plates, on a pickup a ladder frame with a live axle and leaf springs."""
        f, out, near, B = self.feet, self.out, self.near, self.s.B
        a, tail, front = f.r + .09, tail if tail is not None else B.rear, front if front is not None else B.front
        out += [rbox("UNDERSIDE", "dark", (max(front - .34 - a, .05), 2 * half - .75, .02), ((front - .34 + a) / 2, 0, floor + .03), .004, 0), rbox("UNDERSIDE", "dark", (f.wb - 2 * a, 2 * half - .08, .02), (-f.wb / 2, 0, floor), .004, 0),
                rbox("UNDERSIDE", "dark", (max(-f.wb - a - tail - .34, .05), 2 * half - .70, .02), ((-f.wb - a + tail + .34) / 2, 0, floor + .06), .004, 0)]
        for x in (0, -f.wb):
            out.append(rbox("UNDERSIDE", "dark", (2 * a + .1, 2 * (f.track - f.w / 2) - .20, .02), (x, 0, f.r + .20), .004, 0))
        if not near:
            return
        z = f.r
        L = [tube("DRIVE SHAFT", "chassis", [(x, .15, z), (x, f.track - .10, z)], .022, 8) for x in (0, -f.wb)]
        L += [rbox("KNUCKLE", "castiron", (.09, .06, .20), (x, f.track - .15, z), .02, 1) for x in (0, -f.wb)]
        L += [bar("CONTROL ARM", "castiron", [(-.18, .36, z - .06), (0, .55, z - .08), (.0, f.track - .12, z - .10)], [(-.012, -.035), (.012, -.035), (.012, .035), (-.012, .035)], [0, 0, 1.0])]
        L.append(tube("DAMPER", "chassis", [(-.02, f.track - .22, z - .02), (-.06, f.track - .32, z + .40)], .030, 10))
        if truck:
            zf = floor - .06
            L += [rbox("FRAME RAIL", "chassis", (front - .25 - (tail + .12), .075, .13), ((front - .25 + tail + .12) / 2, .47, zf), .012, 1)]
            n = np.linspace(-1, 1, 11)
            for k in range(4):
                s0 = 1 - .20 * k
                L.append(bar("SPRING LEAF", "chassis", np.stack([-f.wb + n * .62 * s0, np.full(11, .555), z - .075 - .010 * k + .13 * (n * s0) ** 2], 1), [(-.0045, -.032), (.0045, -.032), (.0045, .032), (-.0045, .032)], [0, 0, 1.0]))
            out += [tube("REAR AXLE", "castiron", [(-f.wb, -f.track + .12, z), (-f.wb, f.track - .12, z)], .040, 12), revolve("DIFFERENTIAL", "castiron", [(0, .13), (.08, .115), (.14, .05), (.15, 0), (.14, -.05), (.08, -.115), (0, -.13)], 18, "x").moved(t=(-f.wb, 0, z)),
                    tube("DRIVE SHAFT", "steel", [(-.9, 0, floor - .06), (-f.wb + .1, 0, z + .02)], .036, 10)]
            out += [rbox("CROSS MEMBER", "chassis", (.08, .94, .08), (x, 0, zf), .010, 1) for x in (-.65, -1.5, -2.3, tail + .35)]
            out.append(rbox("FUEL TANK", "black", (.80, .32, .22), (-1.45, .72, floor - .10), .04, 1))
        else:
            out += [rbox("SUBFRAME", "chassis", (.42, .92, .07), (x, 0, z - .10), .02, 1) for x in (0, -f.wb)]
            L.append(rbox("SILL RAIL", "chassis", (f.wb - 2 * a - .1, .06, .05), (-f.wb / 2, half - .20, floor - .03), .012, 1))
        self.v.pair(L)
        if exhaust:
            y = exhaust * .50
            out += [tube("EXHAUST", "steel", [(-1.0, .2 * exhaust, floor - .06), (-f.wb + .50, .30 * exhaust, floor - .05), (-f.wb - .1, y, z + .16), (tail + .40, y, floor + .0), (tail + .03, y, floor - .03)], .028, 8, spline=3),
                    rbox("SILENCER", "steel", (.45, .22, .14), (-f.wb + 1.0, .28 * exhaust, floor - .06), .05, 1)]

    # ------------------------------------------------------------------ a pickup's bed
    def bed(self, x0, x1, half, top, floor, mat="black", wall=.055, boxes=(.62, .24, .42), rail="black", ribs=True, cap=.012, front_z=None):
        """The room for the load in the sheet that is worked on: open above from ``x0`` (the cab's side) back to ``x1``, ``half`` = half its width at the
        top, ``floor`` = its height. ``boxes`` = (half the room between the wheel boxes, their height, half their length)."""
        s, near, out = self.s, self.near, self.out
        o = rounded([(x1, -half), (x0, -half), (x0, half), (x1, half)], .06, 4)
        s.gone(s.by("roof", o), hole=False)
        o = resample(o, 60 if near else 20)
        z = lambda Q: s.line(grown(o, .012)[:, :2], "roof")[0] if False else None                                # noqa: E731
        del z
        k = len(o)
        i, j = np.arange(k), (np.arange(k) + 1) % k
        m = o.mean(0)
        low = m + (o - m) * [1 - .02 / (abs(x0 - x1) / 2), 1 - .02 / half]
        V = np.concatenate([np.column_stack([o, np.full(k, top - .004)]), np.column_stack([low, np.full(k, floor)])])
        T = np.concatenate([np.stack([i, j, k + j], 1), np.stack([i, k + j, k + i], 1)])
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        if np.einsum("ij,ij->i", f, np.array([*m, floor]) - V[T].mean(1)).sum() < 0:
            T = T[:, ::-1]
        out.append(part("BED WALL", mat, V, T, 40))
        out.append(plate("BED FLOOR", mat, low[::1 if near else 2], TOP, floor - .02, floor, 0))
        w, high, long = boxes
        for sg in (1, -1):
            out.append(rbox("WHEEL BOX", mat, (2 * long, half - w + .02, high), (-self.feet.wb, sg * (half + w) / 2, floor + high / 2 - .01), .05 if near else 0, 2 if near else 0))
        if near and ribs:
            for y in np.arange(-.60, .61, .12):
                out.append(rbox("BED RIB", mat, (x0 - x1 - .06, .055, .012), ((x0 + x1) / 2, y, floor + .004), .005, 1))
            for x in np.arange(x1 + .18, x0 - .05, .26):
                if abs(x + self.feet.wb) > long + .06:
                    out += [rbox("BED RIB", mat, (.055, .014, top - floor - .14), (x, sg * (half - .012), (top + floor) / 2), .005, 1) for sg in (1, -1)]
        if rail:                                                                                    # a cap on the walls' top
            P = np.column_stack([o, np.full(k, top)])
            c = np.array([*m, top])
            n = o - m
            n = np.where(np.abs(n / [abs(x0 - x1) / 2, half])[:, ::1].argmax(1)[:, None] == np.arange(2), np.sign(n), 0.0)
            del c
            out.append(bar("BED CAP", rail, P, [(-.012, -.020), (-.012, cap - .004), (-.004, cap), (wall - .012, cap), (wall, cap - .008), (wall, -.004)], np.column_stack([n, np.zeros(k)]), closed=True, angle=40))

    def bumper(self, x, z, half, high, mat="bumper_black", bend=.03, long=.30, thick=.09, corner=.075, inner=.04, front=False, soft=.018):
        """A bumper bar across the end at ``x``, its middle at ``z``: ends ``long`` round the corner; ``bend`` = how far its ends lie back."""
        sg = 1.0 if front else -1.0
        n = 25 if self.near else 5
        y = np.linspace(-(half - corner), half - corner, n)
        b = lambda y: x - sg * (thick + bend * (np.abs(y) / half) ** 3)                              # noqa: E731
        P = np.stack([b(y), y, np.full(n, z)], 1)
        c = [(b(half) - sg * corner, half), (b(half) - sg * corner * .32, half - corner * .30)] if self.near else [(b(half) - sg * corner * .4, half - corner * .1)]
        side = [[b(half) - sg * long, half]] + [list(q) for q in c]
        L = np.array([[a, q, z] for a, q in side])
        P = np.concatenate([L * [1, -1, 1], P, L[::-1]])
        h, t = high / 2, np.gradient(P, axis=0)
        out = np.stack([t[:, 1], -t[:, 0], 0 * t[:, 0]], 1) * sg                                       # straight out of the bar, round its corners too
        self.out.append(bar("REAR BUMPER" if not front else "BUMPER", mat, P, [(-inner, -h), (thick - soft, -h), (thick, -h + soft), (thick, h - soft), (thick - soft, h), (-inner, h)], out, angle=40))

    def spoiler(self, x, z, half, long=.12, thick=.030, bend=.10, mat="body", drop=.012):
        """The roof's lip over the rear window; the high stop lamp sits in its edge."""
        y = np.linspace(-half, half, 25 if self.near else 5)
        q = np.abs(y) / half
        P = np.stack([x + bend * q ** 2.4, y, z - .020 * q ** 2.2], 1)
        k = [(-.09, -thick), (long * .6, -thick - drop), (long - .012, -.014 - drop), (long, -.006 - drop), (long - .004, .002 - drop), (long * .5, .004), (-.09, .006)]
        self.out.append(bar("SPOILER", mat, P, k, np.array([-1.0, 0, 0]), angle=50))
        w = np.linspace(-.17, .17, 9 if self.near else 2)
        P = np.stack([x - long + .010 + bend * np.abs(w / half) ** 2.4, w, np.full(len(w), z - .018 - drop)], 1)
        self.light_over("stop_high", "stop", bar("HIGH STOP LAMP", "lens_red", P, [(-.01, -.009), (.004, -.009), (.004, .006), (-.01, .006)], np.array([-1.0, 0, 0])), (-1, 0, 0))

    def across_light(self, name, kind, z, half, mat, look="front", high=.018, sink=.006):
        """One line of light across the whole front or rear; at the front it is the left and the right day light, meeting in the middle."""
        s, sg = self.s, 1 if look == "front" else -1
        y = np.linspace(-half, half, 41 if self.near else 7)
        P, N = s.line(np.stack([y, np.broadcast_to(np.asarray(z, float), len(y)) if np.ndim(z) == 0 else np.interp(np.abs(y), *np.array(z).T)], 1), look)
        h = high / 2
        g = bar("DAY LIGHT", mat, P - N * sink, [(-.006, -h), (.003, -h), (.005, 0), (.003, h), (-.006, h)], N)
        c = g.V[g.T].mean(1)[:, 1]
        for k, a in (("L", 1), ("R", -1)):
            q = tagged(piece(g, g.T[c * a > 0], "body"), f"{name}.{k}", "source" if self.near and sg > 0 else "face")
            self.out.append(q), self.v.lamps.append(lamp_over(f"{name}.{k}", kind, [q], (sg, 0, 0)))

    def cladding(self, sill, z, x0, x1, mat="bumper_black", lift=.010):
        """The bare black band along the lower edge between the wheels, from below up to ``z``; ``sill`` = below the body."""
        self.s.cut("SILL CLADDING", self.s.by("side", [(x1, sill), (x0, sill), (x0, z), (x1, z)], .5), mat, gap=.004, r=.004, depth=.022, lift=lift)

    def reflectors(self, o):
        """The red reflectors in the rear bumper."""
        self.s.cut("REAR REFLECTOR", self.s.by("backs", o), "lens_red", gap=.002, r=.002, depth=.010, lift=.001)

    def high_stop(self, z, look="back", w=.26, out=.004):
        P, _N = self.s.line([(0, z)], look)
        self.light_over("stop_high", "stop", rbox("HIGH STOP LAMP", "lens_red", (.012, w, .018), P[0] + [-out, 0, 0], .003, 1), (-1, 0, 0))

    def rear_plate(self, x, z, y=.30, over=.045):
        """The number plate at the rear with its two lamps."""
        self.out += number_plate(np.array([x, 0, z]), np.array([-1.0, 0, 0]))
        for k, q in (("L", y), ("R", -y)):
            p, a = lamp_box("PLATE LAMP", f"plate.{k}", "plate", (.014, .05, .010), (x + .003, q, z + over + .02), (-.3, 0, -.95), .002, "white_lamp")
            self.out.append(p), self.v.lamps.append(a)

    def lens(self, name, kind, mat, front, side=None, back=False, fn="", gap=.004, lift=.002, part_="INDICATOR"):
        """A lamp that is one coloured lens in the skin, both sides."""
        s = self.s
        c = s.wrap(front, side, back) if side is not None else s.by("backs" if back else "pair", front)
        p = s.S.cut(part_, c, mat, gap=gap, r=.002, depth=.012, lift=lift)
        self.out[:] = [q for q in self.out if q is not p]
        for q, k, f in zip(halves(p), "LR", ("left", "right")):
            q = tagged(q, f"{name}.{k}", "face")
            self.out.append(q)
            self.v.lamps.append(lamp_over(f"{name}.{k}", kind, [q], (-1 if back else 1, 0, 0), **({"function": f} if fn or kind == "indicator" else {})))

    # ------------------------------------------------------------------ the end
    def wheel(self):
        """A left wheel with its middle at 0."""
        f = self.feet
        one = [tyre(f.r, f.w, f.rim, self.near, f.rough, self.close)] + alloy(f.kind, f.rim, f.w, self.near)
        if f.kind.startswith("steel"):
            for p in one:
                p.mat = "rim_satin" if p.mat == "rim" else p.mat
        if self.near and not self.close:
            most = {"alu_paint": 1100, "gloss": 420, "rim_satin": 1000}
            one = [Stairs(p, .02).to(1.0, most[p.mat]) if p.name == "RIM" and len(p.T) > most.get(p.mat, 9e9) else Stairs(p, .02).to(1.0, 60) if p.name == "BRAKE DISC" else p for p in one]
        return one

    def wheels(self):
        f = self.feet
        one = self.wheel()
        out = []
        for nm, x, sg in (("wheel_fl", 0, 1), ("wheel_fr", 0, -1), ("wheel_rl", -f.wb, 1), ("wheel_rr", -f.wb, -1)):
            for p in one:
                q = p.moved(t=(x, f.track, f.r), node=nm)
                out.append(q if sg > 0 else q.mirrored(node=nm))
        axles = [Axle(0, f.track, f.r, f.w, {"L": "wheel_fl", "R": "wheel_fr"}, steered=True, driven=f.driven[0]), Axle(-f.wb, f.track, f.r, f.w, {"L": "wheel_rl", "R": "wheel_rr"}, driven=f.driven[1])]
        return out, axles

    def done(self, skin, boxes=(), far=()) -> Model:
        w, axles = self.wheels()
        return Model([p for p in fewer(self.out, self.v.level) if len(p.T)] + w, skin=skin.S, lamps=self.v.lamps, axles=axles, steer=self.v.steer, boxes=list(boxes), far=list(far))


def sliced(p, z):
    """A part cut level at the height ``z``: (what is above, what is below)."""
    out = []
    for sg in (1.0, -1.0):
        V, N, T, new = list(p.V), list(p.N), [], {}

        def at(a, b):
            k = (min(a, b), max(a, b))
            if k not in new:
                q = (z - p.V[k[0]][2]) / (p.V[k[1]][2] - p.V[k[0]][2])
                n = p.N[k[0]] + (p.N[k[1]] - p.N[k[0]]) * q
                new[k] = len(V)
                V.append(p.V[k[0]] + (p.V[k[1]] - p.V[k[0]]) * q), N.append(n / max(np.linalg.norm(n), 1e-9))
            return new[k]
        high = (p.V[:, 2] - z) * sg > 0
        for t in p.T.tolist():
            o = []
            for a, b in zip(t, t[1:] + t[:1]):
                if high[a]:
                    o.append(a)
                if high[a] != high[b]:
                    o.append(at(a, b))
            T += [[o[0], o[i], o[i + 1]] for i in range(1, len(o) - 1)]
        out.append(piece(replace(p, V=np.array(V), N=np.array(N), uv=None), np.array(T, int).reshape(-1, 3), p.node))
    return out


def full(o):
    """An outline seen from the side, right through the vehicle."""
    return Cut(cutter(np.asarray(o, float), SIDE, -1.8, 1.8))


__all__ = [n for n in dir() if not n.startswith("__")]
