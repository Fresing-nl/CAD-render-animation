"""Local zero at the pad, or directly below the hook. X towards the glass, Y to the left."""
from math import cos, sin, pi

import numpy as np

from .. import kit
from ..parts import lamp_over, tagged


def mm(p):
    return np.asarray(p, float) * .001


class Drawing:
    def __init__(self, tint):
        self.parts, self.lamps, self.doors = [], [], {}
        self.tint = tint
        self.node = "body"

    def box(self, name, mat, size, at, r=1, seg=2):
        self.parts.append(kit.rbox(name, mat, mm(size), mm(at), r*.001, seg if r else 0, self.node))
        return self.parts[-1]

    def pipe(self, name, mat, path, r=1, n=8, loop=False):
        self.parts.append(kit.tube(name, mat, mm(path), r*.001, n, self.node, closed=loop))
        return self.parts[-1]

    def lathe(self, name, mat, profile, at=(0, 0, 0), axis="z", loop=False, sides=24):
        q = kit.revolve(name, mat, mm(profile), sides, axis, node=self.node, closed=loop)
        self.parts.append(q.moved(t=mm(at)))
        return self.parts[-1]

    def oval(self, name, mat, radii, at):
        a, b, h = radii
        small = max(radii) <= 16
        profile = [(a*cos(t), h*sin(t)) for t in np.linspace(-pi/2, pi/2, 8 if small else 11)]
        q = self.lathe(name, mat, [(0, -h), *profile[1:-1], (0, h)], at, sides=14 if small else 24)
        q.V[:, 1] = (q.V[:, 1] - at[1]*.001) * b/a + at[1]*.001
        q.N[:, 1] *= a/b
        q.N /= np.maximum(1e-10, np.linalg.norm(q.N, axis=1)[:, None])

    def panel(self, name, mat, outline, start, end):
        self.parts.append(kit.plate(name, mat, mm(outline), kit.FRONT, start*.001, end*.001, node=self.node))

    def lamp(self, name, faces, colour=(1., .64, .31), aim=(-1, 0, 0)):
        self.lamps.append(lamp_over(name, "inside", tagged(faces, name, "face"), aim, colour=colour))

    def swing(self, height):
        self.pipe("PIVOT PIN", "cab_nickel", [(-5, 0, height), (5, 0, height)], 2)
        self.node = "pendant"
        self.doors[self.node] = kit.Door((0., 0., height*.001), "x", 6)

    def model(self):
        return kit.Model(self.parts, lamps=self.lamps, doors=self.doors)


def cable(d, depth, width, h):
    """Plug in a flush socket at the far corner, slack loop to the back of the appliance."""
    x, y = depth/2-9, width/2-10
    d.lathe("SOCKET", "cab_nickel", [(0, 0), (8, 0), (8, 3), (6, 4), (0, 4)], (x, y, 0))
    d.pipe("PLUG", "black", [(x, y, 3), (x, y, 14)], 5, 12)
    d.pipe("POWER LEAD", "rubber", [(x, y, 13), (x, y, 17), (x, y-4, 19), (x, y-10, 15),
                                     (x, y-16, 8), (x, y-24, 6), (x, 0, h), (0, 0, h)], 1.6)
