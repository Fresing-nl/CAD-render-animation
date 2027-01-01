"""Small indexed meshes. Build in distance, offset left, height, then bend along the reach."""
import math
from dataclasses import dataclass, field

import numpy as np


# Linear RGB, roughness and typical surface detail length (m).
LOOKS = {
    'asphalt': ((.067, .066, .057), .74, .022),
    'water': ((.032, .095, .075), .14, .42), 'foam': ((.55, .65, .61), .3, .15),
    'mud': ((.11, .069, .037), .94, .15), 'wet': ((.045, .038, .026), .28, .09),
    'algae': ((.063, .085, .021), .52, .04), 'grass': ((.125, .18, .045), .86, .13),
    'reed': ((.25, .31, .06), .76, .025), 'leaf': ((.062, .16, .025), .8, .14),
    'lemon': ((.17, .27, .046), .78, .08), 'bark': ((.21, .165, .11), .93, .17),
    'brick': ((.30, .096, .052), .81, .21), 'tile': ((.26, .057, .025), .78, .23),
    'stone': ((.255, .237, .202), .83, .31), 'coping': ((.51, .47, .39), .73, .24),
    'gravel': ((.34, .27, .18), .86, .035), 'concrete': ((.32, .315, .29), .85, .3),
    'steel': ((.11, .135, .135), .44, .08), 'zinc': ((.42, .45, .45), .32, .02),
    'iron': ((.021, .026, .024), .49, .03), 'rust': ((.19, .053, .013), .71, .12),
    'wood': ((.18, .092, .042), .69, .1), 'oak': ((.34, .21, .105), .72, .12),
    'glass': ((.048, .094, .117), .12, .02), 'white': ((.78, .77, .67), .44, .035),
    'yellow': ((.94, .52, .01), .42, .03), 'red': ((.65, .026, .008), .37, .04),
    'green': ((.008, .29, .094), .38, .04), 'blue': ((.014, .094, .3), .31, .04),
    'stop': ((1., .01, .003), .23, .02), 'go': ((.01, .94, .12), .23, .02),
}


@dataclass
class Mesh:
    name: str
    vertices: list = field(default_factory=list)
    faces: list = field(default_factory=list)
    looks: list = field(default_factory=list)

    def face(self, look, *points):
        i = len(self.vertices)
        self.vertices.extend(points)
        self.faces.append(tuple(range(i, i + len(points))))
        self.looks.append(look)

    def loft(self, look, rings):
        """Successive sections, counterclockwise seen from the last end."""
        base = len(self.vertices)
        n = len(rings[0])
        for ring in rings:
            self.vertices.extend(ring)
        self.faces.append(tuple(reversed(range(base, base+n))))
        for _ in rings[1:]:
            for i in range(n):
                a, b = base+i, base+(i+1) % n
                self.faces.append((a, b, b+n, a+n))
            base += n
        self.faces.append(tuple(range(base, base+n)))
        self.looks.extend([look] * (2+n*(len(rings)-1)))

    def box(self, look, x, y, z, length, width, height, angle=0., bevel=0.):
        """Centre in plan, z at foot. Chamfers are cut in plan."""
        c, s = math.cos(angle), math.sin(angle)
        a, b = length/2, width/2
        t = min(bevel, a*.8, b*.8)
        path = [(-a, -b), (a, -b), (a, b), (-a, b)]
        if t:
            path = [(-a, t-b), (t-a, -b), (a-t, -b), (a, t-b),
                    (a, b-t), (a-t, b), (t-a, b), (-a, b-t)]
        self.loft(look, [[(x+c*u-s*v, y+s*u+c*v, h) for u, v in path] for h in (z, z+height)])

    def turned(self, look, x, y, profile, n=10):
        ring = [(math.cos(i*math.tau/n), math.sin(i*math.tau/n)) for i in range(n)]
        self.loft(look, [[(x+r*c, y+r*s, z) for c, s in ring] for z, r in profile])

    def rod(self, look, a, b, radius, n=6, tip=None):
        d = np.subtract(b, a, dtype=float)
        d /= float(np.linalg.norm(d))
        v = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0))
        v /= np.linalg.norm(v)
        w = np.cross(d, v)
        theta = np.arange(n)[:, None]*(math.tau/n)
        ring = np.cos(theta)*v + np.sin(theta)*w
        self.loft(look, [(a+radius*ring).tolist(), (b+(tip or radius)*ring).tolist()])

    def place(self, stations, xy, left, edit):
        points = np.asarray(self.vertices, dtype=float)
        s, offset = points[:, 0].copy(), points[:, 1].copy()
        for i in (0, 1):
            points[:, i] = np.interp(s, stations, xy[:, i]) + offset*np.interp(s, stations, left[:, i])
        # A pile centred on an endpoint overhangs by its radius. np.interp
        # clamps that half of the cap into a line unless we extend the tangent.
        for i, j, outside in ((0, 1, s < 0), (-1, -2, s > stations[-1])):
            if outside.any():
                tangent = (xy[i]-xy[j])/(stations[i]-stations[j])
                points[outside, :2] += (s[outside]-stations[i])[:, None]*tangent
        points += edit.get('move', (0., 0., 0.))
        if edit.get('look') in LOOKS:
            self.looks = [edit['look']]*len(self.faces)
        self.vertices = points
