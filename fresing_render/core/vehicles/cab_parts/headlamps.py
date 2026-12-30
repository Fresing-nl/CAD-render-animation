"""Headlamps (task 0903b): they fill whatever outline the cab has for them – halogen, xenon, LED with a light strip, LED matrix – with a bright or a dark surround and, for rough work, a
guard before them. Places in a lamp are shares of its outline (across from the inner edge, up), so one drawing fits every cab. The lights' shapes are our own."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ..spec import Field, Option
from ._draw import Draw, blocks, bowl, circle, cross, cup, inset, m3, rbox, rect, ring, rod, rounded, soft, span, tagged, tube

ASKS = ("outline", "bow", "lean")
DARK, CLEAR = Option("smoked", "Smoked"), Option("clear", "Bright")
GUARD = Field("guard", "Guard", (Option("none", "None", 4), Option("bars", "Bars"), Option("mesh", "Wire mesh", .5)))


class Lamp(Draw):
    """A lamp's housing, cover and guard; what shines is drawn between."""
    def __init__(self, v, deep=.115):
        super().__init__(v)
        self.back = deep
        q = np.linspace(self.a0, self.a1, 200)                                 # where the cab turns its corner no light stands: the outer edge of the eyes
        self.most = float(q[self.bow(q) > float(self.bow(np.array([self.a0]))[0]) - .125].max())
        self.size = min(self.most - self.a0 + .02, self.high)
        self.dark = v.surround == "smoked"
        reg = self.region()
        self.put(cup("HEAD LAMP HOUSING", "chassis" if self.dark else "grey", reg, deep, .007, "gloss" if self.dark else "alu_paint", .004))
        self.put(soft("HEAD LAMP COVER", "clear", inset(reg, -.006), .003, .012, .005))

    def place(self, u, w):
        """As ``share``, but only as far out as the cab's front is still a front."""
        b = self.b0 + w * self.high
        a0, a1 = span(self.outline, b)
        return a0 + u * (min(a1, self.most) - a0), b

    def eye(self, lamp, kind, u, w, r, lens=True, out=-.045, square=True):
        """A round light with its mask. ``r`` = share of the lamp's smaller size."""
        a, b = self.place(u, w)
        r = r * self.size
        t = np.linspace(0, 2 * np.pi, 16)
        low = float((self.surface(a + 1.1 * r * np.cos(t), b + 1.1 * r * np.sin(t)) - self.surface(np.array([a]), np.array([b]))).min())
        out = min(out, low - .014)                                             # where the cab's corner runs back, the bowl stands as deep as its outer edge asks
        c = self.bowl(lamp, kind, (a, b), r, lens, out, min(.75, max(.25, (self.back - .006 + out) / r)))
        if self.v.near and square:
            q = 1.20 * r
            m = m3.CrossSection([rect(-q, -q, q, q, .30 * r, 4)]) - cross(circle(0, 0, r + .004, 28))
            self.free([p.moved(t=c) for p in soft("HEAD LAMP MASK", "gloss" if self.dark else "chrome", m, .004, .040, .003)])
        return c

    def line(self, lamp, kind, pts, r=.006, out=-.022):
        pts = [self.share(*p) for p in pts]
        mat = "lens_amber" if kind == "indicator" else "white_lamp"
        name = "INDICATOR" if kind == "indicator" else "DAY LIGHT"
        self.glow(lamp, kind, self.put(rod(f"HEAD LAMP {name}", mat, pts, r if self.v.near else .012, out, 8)))
        if self.v.near:
            self.put(rod("HEAD LAMP STRIP BED", "chassis" if self.dark else "chrome", pts, r * 1.9, out - .013, 8))

    def fin(self, w, u0=.05, u1=.95, t=.004, out=-.050, deep=.05):
        a, b = self.share(u0, w), self.share(u1, w)
        self.put(blocks("HEAD LAMP FIN", "chassis" if self.dark else "chrome", [((a[0] + b[0]) / 2, a[1])], (deep, b[0] - a[0], t), out, .001))

    def end(self):
        g = self.v.guard
        if g != "none":
            o, x = inset(self.region(), .004), .052
            line = max(o.to_polygons(), key=len)
            from ..parts import resample
            line = resample(np.asarray(line), self.v.pick(48, 26, 12))
            self.put(rod("LAMP GUARD", "black", [*map(tuple, line)], .007, x, 7, closed=True))
            wires = [(k, z) for k, n in ((0, 4 if g == "bars" else 7), (1, 0 if g == "bars" else 7)) for z in np.arange(1, n) / n]
            for k, z in wires:
                pts = [self.share(u, z) for u in (.02, .5, .98)] if k == 0 else [(a, b) for a, b in self._up(z)]
                self.put(rod("LAMP GUARD", "black", pts, .0055 if g == "bars" else .0022, x, 6 if g == "bars" else 4))
            for u, w in ((.06, .16), (.06, .84), (.94, .16), (.94, .84)):
                a, b = self.share(u, w)
                self.put(rod_out("LAMP GUARD FOOT", "black", a, b, -.004, x, .006))
        return self.done()

    def _up(self, u):
        a = self.a0 + u * self.wide
        z0, z1 = span(self.outline[:, ::-1], a + 1e-4)
        return [(a, z0 + .01), (a, (z0 + z1) / 2), (a, z1 - .01)]


def rod_out(name, mat, a, b, x0, x1, r):
    """A stay straight out of the surface."""
    return tube(name, mat, [(x0, a, b), (x1, a, b)], r, 6)


def halogen(v):
    """Two round reflectors under a clear cover, the indicator an amber block below them, a small bulb beside it."""
    d = Lamp(v, .135)
    d.eye("dipped.L", "dipped", .73, .60, .25, False, -.030, False)
    d.eye("main.L", "main", .26, .60, .25, False, -.030, False)
    (a0, b0), (a1, _b) = d.share(.38, .155), d.share(.90, .155)
    h = .055 * d.high
    if v.near:                                                                 # amber plastic, the bulb's stripes in it are what shines
        d.put(soft("HEAD LAMP INDICATOR", "lens_amber", rounded(rect(a0, b0 - h, a1, b0 + h, 0), .008, 3), -.034, .04, .005))
    d.glow("indicator.L", "indicator", d.put([soft("HEAD LAMP INDICATOR LIGHT", "lens_amber", rect(a0 + .012, b0 + q * h - .004, a1 - .012, b0 + q * h + .004, 0), -.032, .02, .002) for q in (-.45, .45)]))
    a, b = d.share(.20, .155)
    d.glow("position.L", "front_position", d.put(soft("HEAD LAMP POSITION", "white_lamp", circle(a, b, .050 * d.high, 14), -.034, .03, .004)))
    return d.end()


def xenon(v):
    """A big projector lens in a bright ring, the main beam a smaller reflector beside it, the indicator a band over both."""
    d = Lamp(v, .145)
    c = d.eye("dipped.L", "dipped", .66, .47, .30, True, -.034, False)
    r = .30 * d.size
    if v.near:
        d.free([p.moved(t=c) for p in soft("HEAD LAMP RING", "chrome", cross(circle(0, 0, r + .015, 36)) - cross(circle(0, 0, r + .004, 36)), .006, .035, .004)])
    d.eye("main.L", "main", .22, .40, .175, False, -.040, False)
    d.line("indicator.L", "indicator", [(.10, .885), (.5, .885), (.90, .885)], .010, -.026)
    d.line("position.L", "front_position", [(.12, .10), (.45, .10)], .005)
    return d.end()


def strip(v):
    """Two LED lenses in square masks; the light strip runs in from the grille under them, steps up between them and runs out over the outer one. A thin line along its lower
    edge is the position lamp: the strip's shape stays at night, when the daytime light is off."""
    d = Lamp(v)
    d.eye("main.L", "main", .25, .60, .205)
    d.eye("dipped.L", "dipped", .75, .42, .215)
    way = [(.05, .20), (.42, .20), (.49, .25), (.52, .68), (.58, .75), (.92, .75)]
    d.line("position.L", "daytime", way, .0065, -.018)
    d.line("front.L", "front_position", [(.05, .155), (.43, .155), (.512, .22), (.545, .64), (.60, .705), (.92, .705)], .004, -.018)
    d.line("indicator.L", "indicator", [(.52, .895), (.92, .895)], .007, -.020)
    if v.near:
        d.fin(.10, .56, .94)
        d.fin(.30, .06, .40, .003)
    return d.end()


def matrix(v):
    """Eight small square lenses in two rows, a low dark brow between them; three short upright bars at the outer end are the daytime light."""
    d = Lamp(v)
    s = .150 * d.size
    for lamp, kind, w in (("main.L", "main", .66), ("dipped.L", "dipped", .36)):
        at = [d.share(u, w) for u in (.13, .335, .54, .745)]
        d.put(blocks("HEAD LAMP CELL", "chassis" if d.dark else "chrome", at, (.050, s * 1.22, s * 1.22), -.066, .006, 1))
        p = d.put(blocks("HEAD LAMP SOURCE", "white_lamp", at, (.004, s * .92, s * .92), -.040, 0, 0))
        d.glow(lamp, kind, p)
        d.put(blocks("HEAD LAMP LENS", "lens_glass", at, (.022, s, s), -.034, .008, 2), lamp=(lamp, "lens"))
    d.fin(.51, .05, .84, .006, -.040, .05)
    three_ = []
    for u in (.875, .925, .97):
        a0, a1 = d.share(u, .32), d.share(u, .70)
        three_.append(rod("HEAD LAMP DAY LIGHT", "white_lamp", [a0, a1], .006 if v.near else .010, -.024, 8))
    d.glow("position.L", "daytime", d.put(three_))
    d.line("indicator.L", "indicator", [(.08, .875), (.5, .875), (.93, .875)], .007, -.020)
    d.line("front.L", "front_position", [(.10, .13), (.60, .13)], .004, -.020)
    return d.end()


HEAD = dict(slot="headlamps", asks=ASKS, fits=("truck", "now"), wide=(.26, .50), high=(.24, .45))
MODULES = (
    Part("halogen", "Halogen", halogen, **HEAD, weight=2, fields=(Field("surround", "Surround", (CLEAR, DARK)), GUARD), ahead=lambda v: 0.0, ages=("classic", "now")),
    Part("xenon", "Xenon", xenon, **HEAD, weight=2, fields=(Field("surround", "Surround", (CLEAR, DARK)), GUARD), ages=("now",)),
    Part("led_strip", "LED with light strip", strip, **HEAD, weight=3, fields=(Field("surround", "Surround", (DARK, CLEAR)), GUARD), ages=("now", "new")),
    Part("led_matrix", "LED matrix", matrix, **HEAD, weight=1.5, fields=(Field("surround", "Surround", (DARK, CLEAR)), GUARD), ages=("new",)),
)
