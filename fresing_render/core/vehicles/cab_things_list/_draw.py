"""Local zero at the pad, or directly below the hook. X towards the glass, Y to the left."""
from math import cos, sin, pi

import numpy as np

from .. import kit
from ..parts import lamp_over, tagged


def mm(p):
    return np.asarray(p, float) * .001


class Drawing:
    def __init__(self, tint, crowded=False):
        self.crowded = crowded
        self.parts, self.lamps, self.doors = [], [], {}
        self.tint = tint
        self.node = "body"

    def box(self, name, mat, size, at, r=1, seg=2):
        # A second facet is lost below a millimetre on the small fittings.
        if self.crowded:
            seg = 1 if r >= 3 else 0
        if r <= 3:
            seg = min(seg, 1)
        self.parts.append(kit.rbox(name, mat, mm(size), mm(at), r*.001, seg if r else 0, self.node))
        return self.parts[-1]

    def pipe(self, name, mat, path, r=1, n=8, loop=False):
        if self.crowded:
            n = min(n, 5)
        self.parts.append(kit.tube(name, mat, mm(path), r*.001, n, self.node, closed=loop))
        return self.parts[-1]

    def lathe(self, name, mat, profile, at=(0, 0, 0), axis="z", loop=False, sides=24):
        if self.crowded:
            sides = min(sides, 10)
        q = kit.revolve(name, mat, mm(profile), sides, axis, node=self.node, closed=loop)
        self.parts.append(q.moved(t=mm(at)))
        return self.parts[-1]

    def oval(self, name, mat, radii, at):
        a, b, h = radii
        small = max(radii) <= 23
        profile = [(a*cos(t), h*sin(t)) for t in np.linspace(-pi/2, pi/2, 7 if small else 11)]
        q = self.lathe(name, mat, [(0, -h), *profile[1:-1], (0, h)], at, sides=12 if small else 24)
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
    d.lathe("PLUG", "black", [(0, 3), (5, 3), (5, 12), (3, 14), (3, 16), (0, 16)], (x, y, 0), sides=12)
    d.pipe("POWER LEAD", "rubber", [(x, y, 13), (x, y, 17), (x, y-4, 19), (x, y-10, 15),
                                     (x, y-16, 8), (x, y-24, 5), (x, (y-24)*.5, 4), (x, 0, 7),
                                     (.78*x, -6, 12), (.45*x, -5, h), (0, 0, h)], 1.6)


def finish(key, standard):
    """Use the 1017l swatch where installed. The earlier cab still draws on its own."""
    from .. import looks
    return key if key in looks.PLAIN else standard


def print_on(d, word, mat, at, width, height, face="-x", style="block", thickness=.12):
    """Fine raised ink. Width follows the reader's right, height the top of the label."""
    from ._plates import letters, rows
    ink = letters([rows(c) for c in word], style, width, height, 0)
    frame = {"-x": ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
             "x": kit.FRONT, "top": ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
             "-y": ((1, 0, 0), (0, 0, -1), (0, 1, 0))}[face]
    q = kit.solid("PRINT", mat, kit.prism(ink, frame, 0, thickness*.001), node=d.node)
    d.parts.append(q.moved(t=mm(at)))


def stitch(d, a, b, mat="cab_cream", pitch=5):
    """A lockstitch row with small gaps at the needle holes."""
    a, b = np.array(a), np.array(b)
    if d.crowded:
        d.pipe("STITCHING", mat, (a, b), .31, 4)
        return
    count = max(1, round(np.linalg.norm(b-a)/pitch))
    step = (b-a)/count
    thread = [kit.tube("STITCHING", mat, mm([a+i*step, a+(i+.73)*step]), .00031, 4, d.node)
              for i in range(count)]
    d.parts.append(kit.join(thread))


def screw(d, at, direction=(-1, 0, 0), r=2.2):
    a = np.array(at)
    axis = np.array(direction)
    d.pipe("PAN HEAD", "steel", [a-axis*.25, a+axis*.65], r, 10)
    d.pipe("HEX SOCKET", "dark", [a+axis*.65, a+axis*.73], r*.52, 6)


def binding(d, name, mat, w, h, z, r=4, thread=1, centre=(0, 0)):
    x, y = centre
    path = kit.rect(x-w/2, y-h/2, x+w/2, y+h/2, r, 4)
    d.pipe(name, mat, [(a, b, z) for a, b in path], thread, 6, True)


def folded(d, name, mat, width, height, point, thickness=.65):
    """A continuous thin sheet. The two sides share a closed edge all round."""
    u, v = np.meshgrid(np.linspace(0, 1, width), np.linspace(0, 1, height))
    mid = np.stack(point(u, v), -1)
    n = np.cross(np.gradient(mid, axis=1), np.gradient(mid, axis=0))
    n *= thickness*.5/np.linalg.norm(n, axis=2, keepdims=True)
    pts = np.concatenate((mid+n, mid-n)).reshape(-1, 3)
    idx = np.arange(width*height).reshape(height, width)
    a = idx[:-1, :-1].ravel()
    top = np.vstack((np.c_[a, a+1, a+width], np.c_[a+width, a+1, a+1+width]))
    rim = np.r_[idx[0, :-1], idx[:-1, -1], idx[-1, :0:-1], idx[:0:-1, 0]]
    b, k = np.roll(rim, -1), idx.size
    faces = np.vstack((top, top[:, ::-1]+k, np.c_[rim, rim+k, b], np.c_[b, rim+k, b+k]))
    d.parts.append(kit.part(name, mat, mm(pts), faces, 65, d.node))
