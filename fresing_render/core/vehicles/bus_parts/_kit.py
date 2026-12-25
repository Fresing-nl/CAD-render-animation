"""What the plain parts of a bus are drawn with (task 0888a). A bay is drawn on the left: its front end x = 0, back to -v.length, z above the road."""
from __future__ import annotations

import numpy as np

from ..chassis._kit import Bench                                                    # noqa: F401
from ..kit import Part, bar, part, plate, rbox, revolve, rounded, tube, TOP          # noqa: F401
from ..parts import facing, lamp_box, number_plate, tagged                          # noqa: F401

SKIN = .035                                                                          # metres a panel is thick


class Wall(Bench):
    """A bench for a side: ``wall`` = a panel in it; in traffic only its outer face."""
    def wall(self, name, mat, x0, x1, z0, z1, out=0.0, thick=SKIN, r=.004, node="body"):
        """From x0 back to x1 and z0 up to z1, its face ``out`` metres outside the bus's own."""
        if x0 - x1 < .001 or z1 - z0 < .001:
            return
        y = self.v.half + out
        if self.near:
            r = min(r, (x0 - x1) / 4, (z1 - z0) / 4)
            self.add(rbox(name, mat, (x0 - x1, thick, z1 - z0), ((x0 + x1) / 2, y - thick / 2, (z0 + z1) / 2), r, 1 if self.v.close else 0, node=node))
        else:
            self.add(flat(name, mat, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], node))

    def inner(self, name, mat, x0, x1, z0, z1, deep=.055, node="body"):
        """The lining: one face that looks into the bus."""
        if self.near and z1 - z0 > .01 and x0 - x1 > .01:
            y = self.v.half - deep
            self.add(flat(name, mat, [(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)], node))


def flat(name, mat, corners, node="body") -> Part:
    """One flat face with four corners, seen from where they run anticlockwise."""
    V = np.array(corners, float)
    N = np.cross(V[1] - V[0], V[2] - V[0])
    return Part(name, mat, V, np.array([[0, 1, 2], [0, 2, 3]]), np.tile(N / np.linalg.norm(N), (4, 1)), node)


def loft(name, mat, rings, angle=40, node="body") -> Part:
    """Closed rings of equally many points joined to a tube without ends (the first ring in front, points anticlockwise seen from behind)."""
    n, V = len(rings[0]), np.concatenate([np.asarray(r, float) for r in rings])
    i = np.arange(n)
    j = (i + 1) % n
    T = np.concatenate([q for k in range(len(rings) - 1) for q in (np.stack([k * n + i, k * n + j, (k + 1) * n + j], 1), np.stack([k * n + i, (k + 1) * n + j, (k + 1) * n + i], 1))])
    return part(name, mat, V, T, angle, node)


def cap(name, mat, half, deep, r, z0, z1, n, thick=.04, sign=1):
    """An end of the bus: a wall from side to side with round corners, x = 0 where the side begins, reaching ``deep`` out (``sign`` -1: the rear; ``thick`` 0: a lid)."""
    r = min(r, deep)
    a = np.radians(np.linspace(0, 90, n))
    o = [(0, half), *((deep - r + r * np.sin(t), half - r + r * np.cos(t)) for t in a)]
    i = [(0, half - thick), *((deep - r + (r - thick) * np.sin(t), half - r + (r - thick) * np.cos(t)) for t in a)]
    out = [(sign * x, y) for x, y in [*o, *((x, -y) for x, y in o[::-1]), *(((x, -y) for x, y in i) if thick else ()), *(i[::-1] if thick else ())]]
    return plate(name, mat, out, TOP, z0, z1)
