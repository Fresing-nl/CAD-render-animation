"""A yard transporter for ship sections (task 0889b): 50 to 1,000 tonnes. One long table on 3 – 9 lines of wheel pairs in two groups, the engine between
them, a low cab under the table's thin end at one or both corners. Sizes: ``tasks/0889/REF-heavy.md`` part 2.
"""
from __future__ import annotations

import math

from . import _cargo, _table                                                                   # noqa: F401 – they bring the shapes
from ._carrier import LOOKS, WHEELS, Carrier, Number, height_field, machine, one, steer_fields
from ._deck import CABS, OVER, PORCH as PORCHES, deck

SPAN = 2.05                                     # from line to line in a group
LONG = {3: 14, 4: 16, 5: 18, 6: 18, 7: 20, 8: 22, 9: 24}
PORCH = PORCHES["yard"]
BEAR = 45.0                                     # tonnes a wheel pair takes at most, its share of the machine included


class Layout(Carrier):
    def work(self, got):
        T = got["tonnes"] = got["tonnes"] if got["tonnes"] is not None else 400
        W = self.auto("width", 5.0 if T <= 250 else 6.0 if T <= 700 else 10.0)
        rows = 2 if W > 8 else 1                                 # wheel pairs a side in one line
        least = max(3, math.ceil(T * 1.25 / (BEAR * 2 * rows)))
        n = int(self.auto("lines", min(9, least)))
        cabs = {"none": 0, "one": 1, "two": 2}[got["cabs"]]
        L = self.auto("long", max(LONG[n], math.ceil(cabs * PORCH + 2 * OVER + (n - 1) * SPAN)))
        gap = L - cabs * PORCH - 2 * OVER - (n - 2) * SPAN
        if T * 1.25 > BEAR * 2 * rows * n + 1e-6:
            self.clash(f"{T:g} t on {2 * rows * n} wheel pairs is too much: {least} lines, or a wider table" if least <= 9 else f"{T:g} t needs a wider table", "lines", "tonnes", "width")
        if gap < SPAN - 1e-6:
            self.clash(f"{n} lines do not fit under {L:g} m: from {math.ceil(cabs * PORCH + 2 * OVER + (n - 1) * SPAN)} m it works", "long", "lines", "cabs")
        self.tonnes, self.own = T, round((8.5 + 1.7 * rows) * n * (.6 + W / 15), 0)
        front = n // 2 + n % 2
        xs = [-SPAN * k for k in range(front)] + [-SPAN * (front - 1) - gap - SPAN * k for k in range(n - front)]
        out = W / 2 - .66
        ys = [out] if rows == 1 else [out, out - 2.75]
        self.pairs("yard", [(k + 1, j + 1, s, x, s * y) for k, x in enumerate(xs) for j, y in enumerate(ys) for s in (1, -1)], got, driven=lambda k: k in ((1, n) if n < 6 else (1, 2, n)))
        front_end, rear_end = deck(self, "yard", got, xs, ys, W, CABS[got["cabs"]], text=f"{T:g}t")
        H = self.height
        # --- what it carries
        self.top = H + .028
        self.load_at = (round((front_end + rear_end) / 2, 3), 0.0, round(self.top, 4))
        if got["load"] == "section":
            k = (T / 400) ** (1 / 3)
            lw = round(min(1.55 * W, 9.2 * k), 2)
            ll, h = round(min(L * .92, 13.5 * k), 2), round(min(7.6, 6.4 * k), 2)
            self.put("load_section", "load", self.load_at, long=ll, wide=lw, high=h, bilge=round(min(1.9, 1.5 * k), 2), bottom=round(min(1.7, 1.45 * k), 2), wing=round(min(2.0, 1.6 * k), 2))
            m = self.load_at[0]
            self.takes(m - ll / 2, m + ll / 2, lw / 2, self.top + h + .33)


_F = (Number("tonnes", "Carries", 50, 1000, 50, "t", True, "Size"), Number("lines", "Lines of wheels", 3, 9, 1, "", True, "Size"), Number("long", "Length of the table", 13, 30, 1, "m", True, "Size"),
      Number("width", "Width of the table", 5, 10, 1, "m", True, "Size"), LOOKS,
      one("cabs", "Cabs under the table", "Look", ("two", "One at each end", 4), ("one", "One at the front", 2), ("none", "None, a radio box", 1)),
      one("load", "It carries", "Load", ("none", "Nothing", 2), ("section", "A section of a ship", 4)))


def fields(sp):
    return (*_F, height_field("yard"), WHEELS, *steer_fields(sp))


KIND, DESIGN_, FRAME = machine("yard_transporter", "Yard transporter", "Drives low under a ship's section on its stands, lifts it and carries it through the yard: 50 to 1,000 t", Layout, fields,
                               lambda lay: f"Yard transporter, {lay.tonnes:g} t", "RAL 1003", order=("look", "cabs", "crab", "radius", "load", "height", "wheels", "long", "lines", "width", "tonnes"), lead=("tonnes", "load"),
                               lucky={"tonnes": [(100, 1), (200, 2), (300, 3), (400, 4), (500, 2), (800, 1), (1000, 1)]})
KINDS = (KIND,)
DESIGNS = (DESIGN_,)
