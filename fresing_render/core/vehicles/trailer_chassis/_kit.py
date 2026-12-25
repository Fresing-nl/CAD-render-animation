"""What the modules of a trailer are drawn with (task 0884a): ``Bench`` = ``trailer_parts.Semi`` in a module's own coordinates.

Places are written (d, y, z): d = metres **behind** the module's own zero, y to the left, z up; ``both=True`` puts a left thing on both sides.
"""
from __future__ import annotations

import numpy as np                                                                    # noqa: F401

from ..kit import FRONT, SIDE, TOP, Door, Part, bar, cross, plate, prism, rbox, solid        # noqa: F401
from ..parts import opened                                                             # noqa: F401
from ..trailer_parts import Semi, _wheel, loft, revolve                                 # noqa: F401


class Bench(Semi):
    def __init__(self, v, paint: str | None = None, zone: int = 0):
        super().__init__(0.0, v.near, paint or getattr(v, "_got", {}).get("paint", "chassis"))
        self.v, self.zone = v, zone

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


def bearers(s, d0, d1, z, w, step=.6, h=.08, flat=None):
    """Cross bearers from edge to edge under a deck, evenly spaced; ``flat`` = (from, to, how high there): over the wheels they are lower."""
    n = max(1, round((d1 - d0) / (step if s.near else step * 3)))
    for q in range(n + 1):
        d = d0 + (d1 - d0) * q / n
        low = h if flat is None or not flat[0] < d < flat[1] else flat[2]
        s.box("CROSS BEARER", s.frame, (d - .025, d + .025), (-w / 2, w / 2), (z - low, z), .003 if low > .02 else 0)
