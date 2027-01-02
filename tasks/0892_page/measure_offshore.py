"""Task 0892e: supply ship, anchor handler and standby ship measured against the makers' drawings (numbers read from sheets of 15 – 19 pixels a metre: good to about 0.1 m). Lengths from
the stern, heights over the keel's line (standby ship: over the water), metres. Writes e/measured_offshore.json.

    ~/venv/bin/python tasks/0892_page/measure_offshore.py"""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402
from mathutils import Vector as Vec  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from fresing_render.core import boats as C  # noqa: E402
from fresing_render.core.boats import bake  # noqa: E402

ALL = []


class Ship:
    def __init__(self, n, L, zero):
        self.n, self.L, self.zero = n, L, zero
        self.m = bake.model(C.new("offshore", design=n, length=L), "near")
        self.kept = {}

    def tree(self, *names):
        if names not in self.kept:
            V, T, n = [], [], 0
            for p in self.m.parts:
                if p.name.startswith(names):
                    V.append(p.V)
                    T.append(np.asarray(p.T) + n)
                    n += len(p.V)
            self.kept[names] = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())
        return self.kept[names]

    def hit(self, names, o, d):
        q = self.tree(*names).ray_cast(Vec(o), Vec(d))[0]
        return q if q is not None else Vec((np.nan,) * 3)

    def down(self, x, y, *names): return self.hit(names or ("HULL",), (x - self.L / 2, y, 60), (0, 0, -1)).z + self.zero                 # noqa: E704
    def side(self, x, z, *names): return self.hit(names or ("HULL",), (x - self.L / 2, 30, z - self.zero), (0, -1, 0)).y                 # noqa: E704
    def fwd(self, y, z, *names): return self.hit(names or ("HULL",), (90, y, z - self.zero), (-1, 0, 0)).x + self.L / 2                 # noqa: E704
    def aft(self, y, z, *names): return self.hit(names or ("HULL",), (-90, y, z - self.zero), (1, 0, 0)).x + self.L / 2                 # noqa: E704
    def V(self, *names): return np.concatenate([p.V for p in self.m.parts if p.name.startswith(names)]) + [self.L / 2, 0, self.zero]     # noqa: E704

    def row(self, what, real, ours, lim=.15):
        ALL.append((self.n, what, real, round(float(ours), 2), lim))


s = Ship("supply_ship", 80.1, 6.15)
s.row("Working deck", 7.5, s.down(4, 0))
s.row("Side wall's upper edge", 10.3, s.down(30, 7.6))
s.row("Side wall aft, higher", 11.3, s.down(5, 7.6))
s.row("Bow's upper edge at the very front", 17.0, s.down(79.6, 0), .25)
s.row("Bridge deck", 18.6, s.V("HULL DECK")[:, 2].max())
s.row("Bridge windows: lower edge", 19.1, s.V("HOUSE SILL")[:, 2].min())
s.row("Bridge windows: upper edge", 21.0, s.V("ROOF EDGE")[:, 2].min())
s.row("Bridge roof", 21.7, s.down(62, 0, "ROOF"), .3)
s.row("Top of the mast", 32.0, s.V("AERIAL", "MAST", "WIND", "GPS")[:, 2].max(), .8)
s.row("Stem at the water", 78.0, s.fwd(.01, 6.2), .3)
s.row("Stem at the working deck", 79.1, s.fwd(.01, 7.5), .3)
s.row("Stem at the top", 80.1, s.V("HULL HULL")[:, 0].max())
s.row("House's after wall at its foot", 55.9, s.aft(1.9, 10.6), 1.2)
s.row("House's after wall at the bridge deck", 53.8, s.aft(.2, 18.2), 1.2)
s.row("Bridge's front", 67.5, s.V("HOUSE")[:, 0].max(), .4)
s.row("Bridge wings, half the breadth", 9.5, s.V("HOUSE SILL")[:, 1].max(), .15)
s.row("Half breadth amidships", 8.1, s.side(35, 8.0), .1)
for x, y in ((60, 7.98), (66, 6.9), (72, 4.6)):
    s.row(f"Half breadth at the working deck, {x} m", y, s.side(x, 7.5), .4)
s = Ship("anchor_handler", 66.0, 5.2)
s.row("Working deck", 6.8, s.down(12, 0, "HULL", "PLANK") - .06)
s.row("Upper bar of the rail", 9.0, s.V("CRASH RAIL")[:, 2].max(), .35)
s.row("Deck over the winch's front half", 9.6, s.down(36.0, 6.5))
s.row("Bridge deck", 18.0, s.V("HULL DECK")[:, 2].max())
s.row("Bow's upper edge at the very front", 14.9, s.down(65.6, 0), .4)
s.row("Bridge roof", 20.5, s.down(51, 0, "ROOF"), .6)
s.row("Top of the mast", 29.0, s.V("MAST", "WIND")[:, 2].max(), 1.2)
s.row("House's after wall over the working deck", 35.0, s.aft(5.5, 8.2), .6)
s.row("House's after wall at the third deck", 41.5, s.aft(6.0, 13.0), 1.0)
s.row("Bridge's front", 53.0, s.V("HOUSE")[:, 0].max(), .5)
s.row("Bridge's after wall", 39.0, s.V("HOUSE SILL")[:, 0].min(), .6)
s.row("Roller, half its breadth", 2.5, s.V("STERN ROLLER")[:, 1].max(), .1)
s.row("Half breadth amidships", 8.2, s.side(25, 7.2), .12)
s = Ship("standby_ship", 48.2, 0.0)
s.row("Poop deck over the water", 3.9, s.down(3.0, 0), .12)
s.row("Bulwark round the poop", 5.07, s.V("HULL HULL")[(s.V("HULL HULL")[:, 0] < 12)][:, 2].max(), .12)
s.row("Low side amidships, upper edge", 2.43, s.down(20, s.side(20, 2.3) - .1), .12)
s.row("Low deck", 1.25, s.down(20, 4.2), .12)
s.row("Bow's upper edge", 5.75, s.V("HULL HULL")[:, 2].max(), .12)
s.row("Bridge deck", 6.8, s.V("HOUSE DECK")[:, 2].max(), .12)
s.row("Bridge windows: lower edge", 7.07, s.V("HOUSE SILL")[:, 2].min())
s.row("Bridge windows: upper edge", 9.0, s.V("ROOF")[:, 2].min())
s.row("Bridge roof", 9.7, s.down(17.5, 0, "ROOF"), .25)
s.row("Bridge's front", 20.2, s.V("HOUSE")[:, 0].max(), .35)
s.row("Bridge wings, half the breadth", 5.1, s.V("HOUSE SILL")[:, 1].max())
s.row("Top of the mast", 17.6, s.V("MAST", "WIND")[:, 2].max(), .8)
s.row("Funnel's upper edge", 12.6, s.V("FUNNEL")[:, 2].max(), .2)
s.row("Stem at the water", 46.7, s.fwd(.01, .05), .3)
s.row("Half breadth amidships", 5.5, s.side(20, 1.8), .12)
s.row("Half breadth at the stern", 4.5, s.side(1.5, 3.0), .5)
s.row("House's after wall on the poop", 3.4, s.aft(3.0, 5.0, "HOUSE"), .3)
json.dump(ALL, open(os.path.join(HERE, "e", "measured_offshore.json"), "w"), indent=0)
for r in ALL:
    print(f"{r[0]:16}{r[1]:46}{r[2]:8}{r[3]:8} {r[3] - r[2]:+7.2f}", "" if abs(r[3] - r[2]) <= r[4] + 1e-9 else "<<<")
