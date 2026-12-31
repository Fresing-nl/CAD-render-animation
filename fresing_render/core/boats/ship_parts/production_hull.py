"""0890e5 · the moonpool goes through both the closed displacement mesh and the plated hull."""
from dataclasses import replace
import math

import manifold3d as m3
import numpy as np

from .. import plain as PL, ship_kit as K
from ..production import Plan, plan, station
from ..ship_form import RHO, Numbers
from ..ship_frame import Field, Hull, Number, Option, form
from ..ship_goods import Cargo
from ..ship_trim import Afloat
from . import dredge_hull as skin


class Storage(Afloat):
    def __init__(self, v):
        p = self.plan = Plan(v.length, v.beam, v.depth, v.station == "spread" or v.station == "usual" and v.length >= 296)
        self.cuts = ("balcony" if p.spread else "well",)
        n = Numbers(v.length, v.beam, v.depth, v.draught, .84, .61, "straight", "transom", 0,
                    v.length / 2 - p.forecastle, 3.8, bilge=min(4.5, .12 * v.beam))
        super().__init__(n, min(p.draft, .8 * v.depth))

    def solid(self, fine):
        solid = super().solid(fine)
        p = self.plan
        if p.spread or fine == (5, 13):
            return solid
        return solid - m3.Manifold.cylinder(p.depth + 4, p.radius, circular_segments=min(96, 2 * fine[0])).translate(
            [p.turret, 0, -self.draught - 1])

    def water(self, draught=None):
        w = super().water(draught)
        p = self.plan
        if p.spread:
            return w
        t = self.draught if draught is None else draught
        area = math.pi * p.radius ** 2
        vol, hole = w.weight / RHO, area * t
        net = vol - hole
        return replace(w, weight=net * RHO, kb=(w.kb * vol - hole * t / 2) / net,
                       bm=(w.bm * vol - area * p.radius ** 2 / 4) / net,
                       lcb=(w.lcb * vol - hole * p.turret) / net, block=w.block * net / vol)


def _make(v):
    m = skin._make(v)
    if v.near:
        f = form(v)
        line = skin.paint_line(f, v)
        for side in (-1, 1):
            xs = np.linspace(-.448 * v.length, .408 * v.length, 60)
            V, T = skin._strip([(x, side * (f.side(x, line + .03) + .05), line + .03) for x in xs],
                               [(x, side * (f.side(x, line + 1.3) + .05), line + 1.3) for x in xs])
            m.parts.append(K.part("BOOT TOP", "anthracite", V, T, 30))
            m.many += K.guard([(x, side * (f.edge(x) - .22), f.deck(x)) for x in np.linspace(-.32 * v.length, .345 * v.length, 24)])
        for x in np.linspace(-.31 * v.length, .29 * v.length, 12):
            for s in (-1, 1):
                y = s * f.edge(x)
                h = f.deck(x)
                m.parts += [PL.rbox("SCUPPER LIP", "worn", (.48, .3, .24), (x, y, h - .35)),
                            PL.cyl("SCUPPER DROP", "rusty", (x, y, h - .43), (x, y, h - 1.65), .085, 8)]
    return m


def _oil(v):
    p = plan(v)
    f = v.fill / 100
    return tuple(Cargo(f * p.capacity / (2 * p.n), (x - p.middle, s * p.cell / 2, 2.2 - p.depth + f * p.fill_depth / 2))
                 for x in p.xs for s in (-1, 1)) if f else ()


def _tanks(g, p):
    if not g.v.near:
        g.box("DOUBLE BOTTOM", "belly", (p.middle, 0, 2.2 - p.depth), (p.last - p.first, p.cell * 2, .1))
        return
    # The discharge header under the upper deck ends at the stern meter inlet.
    aft, lane = p.aft + 13.8, p.reel + 7.6
    g.run("EXPORT PIPE", [(p.xs[-1] + 2, 1.4, -.57), (aft, 1.4, -.57), (aft, lane, -.57), (aft, lane, 0)], .275)
    # The inlet tee and tank drops are a separate system below the pump discharge branches.
    u, v, _ = p.oil_inlet
    g.post("FILL TEE", "white", u, v, -1.65, 0, .18)
    g.rod("FILL PIPE", "white", (p.xs[0] - 2, v, -1.65), (p.xs[-1] - 2, v, -1.65), .18)
    for x in p.xs:
        g.rod("FILL BRANCH", "white", (x - 2, -p.cell / 2, -1.65), (x - 2, p.cell / 2, -1.65), .15)
        g.rod("PUMP DISCHARGE", "steel", (x + 2, -p.cell / 2, -.57), (x + 2, p.cell / 2, -.57), .17)
        for s in (-1, 1):
            y = s * p.cell / 2
            g.box("TANK BOTTOM", "worn", (x, y, 2.1 - p.depth), (p.pitch, p.cell, .2))
            g.post("FILL DROP", "white", x - 2, y, 2.8 - p.depth, -1.65, .15, 8)
            g.post("CARGO PUMP", "steel", x + 2, y, 2.45 - p.depth, 0, .175, 8)
            if g.v.close:
                g.box("DEEP WEB", "steel", (x - p.pitch / 2, y, 1.1 - p.depth / 2), (.15, p.cell, p.depth - 2.2))
                g.box("WING BULKHEAD", "worn", (x, s * p.cell, 1.1 - p.depth / 2), (p.pitch, .12, p.depth - 2.2))
                g.post("SUCTION BELL", "worn", x + 2, y, 2.45 - p.depth, 2.8 - p.depth, .35)
                if g.v.fill:
                    height = p.fill_depth * g.v.fill / 100
                    g.box("STORED OIL", "engine", (x, y, 2.2 - p.depth + height / 2), (p.pitch - .5, p.cell - .1, height))
        if g.v.close:
            g.box("CENTRELINE", "steel", (x, 0, 1.1 - p.depth / 2), (p.pitch, .06, p.depth - 2.2))


def _fixed(p):
    # Permanently retained ballast in double bottom and wings. Target loaded displacement at the
    # drawing line less shell steel, outfits and usable oil. Not a second share of changeable oil.
    return max(0, .84 * RHO * p.length * p.beam * p.draft - 2 * p.length * p.beam
               - p.capacity - (outfit(p) + 600 + 120 * p.hab + 460))


def outfit(p):
    return 2 * p.n * (460 + 48 * (p.edge - p.rack)) + (1300 if p.spread else 2900)


MODULES = (
    Hull("storage", "Oil storage hull", _make, form=Storage, ships=(215, 322), gives=("storage",), weight=0,
         fields=(Field("station", "Mooring and risers", (Option("usual", "To suit her length"), Option("turret", "Through a turret"),
                                                     Option("spread", "Corner chains and a side balcony")), True, "Hull"),
                 Number("tunnels", "Bow thrusters", 0, 0, 1), Field("bow", "Bow", (Option("straight", "Upright"),))),
         size=lambda v: (v.length, v.beam, v.depth), limits=(68000, 11500, 1450)),
    station("oil_cells", "Oil in the tanks", _tanks, lambda p: p.middle,
            lambda p: [(p.first - .1, p.last, -p.cell - .1, p.cell + .1, -p.depth + 2, 0), (p.aft + 13.4, p.first, -6, 1.8, -1, 0)],
            _fixed, lambda p: .29 * p.depth - p.depth, (7500, 2100, 20), lambda p: [],
            fields=(Number("fill", "Oil in the tanks", 0, 100, 1, "%", True, "On deck"),), auto={"fill": lambda f: 80}, cargo=_oil),
)
