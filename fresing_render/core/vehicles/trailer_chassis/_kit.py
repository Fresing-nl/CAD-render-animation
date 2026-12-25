"""What the modules of a trailer are drawn with (task 0884a): ``Bench`` = ``trailer_parts.Semi`` in a module's own coordinates.

Places are written (d, y, z): d = metres **behind** the module's own zero, y to the left, z up; ``both=True`` puts a left thing on both sides.
"""
from __future__ import annotations

import numpy as np                                                                    # noqa: F401

from ..kit import FRONT, SIDE, TOP, Door, Part, bar, cross, plate, prism, rbox, solid        # noqa: F401
from ..parts import opened                                                             # noqa: F401
from ..trailer_parts import Semi, _wheel, loft, revolve                                 # noqa: F401
from . import _under as U


class Bench(Semi):
    def __init__(self, v, paint: str | None = None, zone: int = 0):
        super().__init__(0.0, v.near, paint or getattr(v, "_got", {}).get("paint", "chassis"))
        self.v, self.zone, self.close = v, zone, v.close

    # -- the same calls as ``Semi``, drawn piece by piece from Normal on (task 0884d)
    def girder(self, top, bottom, y=.60, flange=.14, t=.016, both=True, mat=None):
        if not self.near or not both:
            return super().girder(top, bottom, y, flange, t, both, mat)
        U.girder(self, top, bottom, y, flange, t, mat or self.frame)

    def king_pin(self, z, front=-1.0, back=.75, high=0.0):
        U.king_pin(self, z, front, back, high) or super().king_pin(z, front, back)

    def legs(self, d=2.45, top=1.05, y=.72, up=False, style="square", beam=.55, low=None):
        if not self.near:
            return super().legs(d, top, y, up, style, beam, low)
        U.legs(self, d, top, y, up, style, beam, low)

    def head(self, d, z=1.35):
        U.head(self, d, z) or super().head(d, z)

    def rear(self, d, z=.56, style="strip", w=2.42, h=.14, arms=.45, plate_y=0.0, mat=None, triangles=True, arm_top=1.05):
        super().rear(d, z, style, w, h, arms, plate_y, mat, triangles, arm_top)
        U.rear(self, d, z, style, w, h, arms, arm_top, mat or self.frame)

    def ready(self, boxes=(), far=(), shares=None):
        """The finished model. ``boxes`` = blocks of the far shape [(d0, d1, half the width, z0, z1)], ``far`` = parts of few triangles for it."""
        return self.done(list(boxes), None, shares, far)


def deck(s, d0, d1, z, w=2.55, mat="body", floor="wood", h=.16):
    """A level deck with a rail round it; its top at z."""
    y = w / 2
    s.box("FLOOR", floor, (d0 + .02, d1 - .02), (-y + .055, y - .055), (z - .035, z), .002, 0)
    s.box("SIDE RAIL", mat, (d0, d1), (y - .075, y), (z + .010 - h, z + .010), .010, both=True)
    s.box("END RAIL", mat, (d0, d0 + .05), (-y + .076, y - .076), (z + .008 - h, z + .008), .008)
    s.box("END RAIL", mat, (d1 - .05, d1), (-y + .076, y - .076), (z + .008 - h, z + .008), .008)
    if s.near:
        for q in np.linspace(-y + .075, y - .075, 11)[1:-1]:
            s.box("FLOOR JOINT", "dark", (d0 + .06, d1 - .06), (q - .003, q + .003), (z, z + .0012), 0, 0)


def bearers(s, d0, d1, z, w, step=.6, h=.08, flat=None, beam=0.0):
    """Cross bearers from edge to edge under a deck, evenly spaced; ``flat`` = (from, to, how high there): over the wheels they are lower; ``beam`` = where a
    beam runs: gussets outside it."""
    n = max(1, round((d1 - d0) / (step if s.near else step * 3)))
    for q in range(n + 1):
        d = d0 + (d1 - d0) * q / n
        low = h if flat is None or not flat[0] < d < flat[1] else flat[2]
        U.bearer(s, d, z, w, low, s.frame)
        if beam and low > .045 and q % 2 == 0:
            U.gussets(s, (d,), z - low, beam, w, s.frame)
