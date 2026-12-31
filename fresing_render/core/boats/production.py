"""Station plan shared by the production ship's steel, equipment, tank loads and pipe ends (0890e5).
All drawings use ship x and y, height above main deck. Each module is translated back to its own foot.
"""
from dataclasses import dataclass
import math

import numpy as np

from . import dredge_gear as D, fit as F, plain as PL, ship_kit as K, steel_house as S
from .model import Model
from .ship_frame import Thing, shifted


@dataclass
class Plan:
    length: float
    beam: float
    depth: float
    spread: bool
    working: bool = False

    def __post_init__(self):
        def at(a, b, c):
            return float(np.interp(self.length, (215, 270, 322), (a, b, c)))

        n = 4 if self.length < 245 else 6 if self.length < 296 else 8
        aft = -self.length / 2
        house = aft + at(16, 23, 24)
        first = house + at(22, 28, 34) + at(6, 8, 12)
        # Keep the entire turntable bay even when the long hull has a turret.
        last = -aft - (at(87, 79, 79) if not self.spread else at(65, 60, 60))
        pitch = (last - first) / n
        self.n, self.aft, self.hx = n, aft, house
        self.hab = at(22, 28, 34)
        self.first, self.last, self.pitch = first, last, pitch
        self.xs = tuple(first + (i + .5) * pitch for i in range(n))
        self.turret, self.radius = last + 23, 8 if n == 4 else 10
        self.rise = at(3, 4, 5)
        self.forecastle, self.flare = -aft - at(29, 32, 35), -aft - 21
        self.tip = at(72, 94, 100)
        self.rack = 3 if n == 4 else 4
        self.edge = self.beam / 2 - (5.5 if n == 4 else 7)
        self.draft = at(12, 18, 20.5)
        self.cell = min(.34 * self.beam, self.beam / 2 - 5)
        self.reel = -min(12, .28 * self.beam)

    @property
    def middle(self):
        return (self.first + self.last) / 2

    @property
    def bank(self):
        return (self.edge + self.rack + 1) / 2

    @property
    def fill_depth(self):
        return self.depth - 3.2

    @property
    def capacity(self):
        return 2 * self.n * (self.pitch - .5) * self.cell * self.fill_depth * .86

    @property
    def oil_inlet(self):
        return (self.xs[2 if self.n == 4 else -4] + 1.5, -1.25, 0)

    @property
    def crane_y(self):
        return self.beam / 2 - 2.4


def plan(v):
    # Other hulls can be tried in the chooser before the frame checks the required tag.
    spread = v.cuts[0] == "balcony" if v.cuts else v.length >= 296
    return Plan(v.length, v.beam, v.depth, spread, getattr(v, "lift", "park") == "work")


def station(key, label, draw, foot, room, tonnes, high, limits, far, **options):
    """Fixed station, in ship coordinates. The frame counts the fitted mass at the foot."""
    def boxes(v):
        p = plan(v)
        return tuple((a - foot(p), b - foot(p), c, d, e, f) for a, b, c, d, e, f in room(p))

    def make(v):
        p = plan(v)
        g = Drawing(v)
        draw(g, p)
        return shifted(g.model(), (-foot(p), 0, 0))

    def distant(v):
        p = plan(v)
        return shifted(Model(far(p)), (-foot(p), 0, 0)).parts

    return Thing(key, label, make, where="through", over=True, weight=0, ships=(215, 322),
                 asks=("length", "beam", "depth", "cuts"), needs=(("storage", "This station needs the production ship's hull"),),
                 spots=lambda v, room: [(foot(plan(v)), 0, (1, 1))], rooms=boxes,
                 size=lambda v: (2 * min(-boxes(v)[0][0], boxes(v)[0][1]), v.beam, boxes(v)[0][5]),
                 mass=lambda v: tonnes(plan(v)), high=lambda v: high(plan(v)), limits=limits, distant=distant, **options)


class Drawing:
    def __init__(self, v):
        self.v = v
        self.parts, self.many, self.lamps, self.moves = [], [], [], {}

    def model(self):
        return Model(S._joined(self.parts), lamps=self.lamps, moves=self.moves, many=K.gather(self.many))

    def box(self, name, mat, at, size, r=0):
        self.parts.append(PL.rbox(name, mat, size, at, r if self.v.close else 0))

    def rod(self, name, mat, a, b, r, sides=16, **opts):
        self.parts.append(D.cyl(name, mat, a, b, r, sides if self.v.near else 5, **opts))

    def post(self, name, mat, x, y, z, top, r, sides=16):
        self.rod(name, mat, (x, y, z), (x, y, top), r, sides)

    def beam(self, name, mat, a, b, w, h=None):
        d = np.subtract(a, b)
        self.parts.append(D.beam(name, mat, a, b, w, h or w, side=np.eye(3)[np.argmin(abs(d))]))

    def run(self, name, path, r, mat="silver", bend=None):
        path = [q for i, q in enumerate(path) if not i or math.dist(q, path[i - 1]) > 1e-5]
        path = D.bend(path, bend or 2.6 * r, self.v.pick(5, 2, 1))
        self.parts.append(D.tube(name, mat, path, r, self.v.pick(12, 6, 4)))

    def ring(self, name, mat, x, y, z, radius, r):
        self.parts.append(PL.tube(name, mat, [(x + radius * math.cos(a), y + radius * math.sin(a), z)
                                               for a in angles(self.v.pick(48, 28, 8))], r, 8, closed=True))

    def unit(self, name, x, y, z, angle=0, **own):
        self.many.append((name, own, [(x, y, z, angle)]))

    def light(self, at, aim):
        self.lamps.append(F.flood(self.parts, "plant." + str(len(self.lamps)), at, aim, .5, .2))


def angles(n):
    return np.arange(n) * (2 * math.pi / n)


def block(mat, at, size):
    return PL.rbox("FAR", mat, size, at)
