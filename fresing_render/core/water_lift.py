"""0862f. Short lived free surfaces at the scale of a lifting tool.

The solver owns the waves. A thin line never enters it. Ring, splash and ribbon
geometry can all be sampled directly at a film time, including on a cold jump.
"""
from __future__ import annotations

import numpy as np

from .water_out import GRAVITY, _since, _table

FAST = 2.8   # m/s, deep seal example in Water entry of spheres at various contact angles (0862/d/REF)
CLOSE = .34


def bottom(thing, path):
    """Lowest height of the actual mesh, including on a lean. Reuse equal orientations."""
    points = thing.P[np.unique(thing.tri)]
    axes, at = np.unique(path[:, 2, :3], axis=0, return_inverse=True)
    low = np.array([np.min(points @ a) for a in axes])
    centre = path[:, :3, 3] + path[:, :3, :3] @ thing.mid
    centre[:, 2] = low[at.ravel()] + path[:, 2, 3]
    return centre


def edge(thing, m, height, dx):
    """Low discharge edge in local coordinates and area that went under (triangle
    fraction estimated from the height range). A flooded open hold drains at its lip."""
    A = m[:3, :3]
    v = thing.P @ A.T
    z = v[:, 2]
    tri = v[thing.tri]
    area = np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1) / 2
    h = tri[:, :, 2].min(axis=1)
    fraction = np.clip((height-h) / np.maximum(.0001, tri[:, :, 2].max(axis=1)-h), 0, 1)
    cols, Q = thing._columns(A, dx)
    rim = Q[2, 0]*cols.x + Q[2, 1]*cols.y + Q[2, 2]*cols.rim
    flooded = (cols.hold >= 0) & np.isfinite(rim) & (rim <= height+.001)
    # Ignore tiny pockets caused by the columns cutting a sloping wall.
    openings = np.bincount(cols.hold[flooded], weights=cols.area[flooded])
    lip = flooded & (cols.hold == np.argmax(openings)) if len(openings) and openings.max() > dx**2 else None
    level = np.min(rim[lip]) if lip is not None else np.nanmin(z)
    distance = np.abs(z-level)
    low = v[distance <= np.nanmin(distance)+.006]
    a = low[np.argmin(low[:, np.argmax(np.ptp(low, axis=0))])]
    b = low[np.argmax(np.linalg.norm(low-a, axis=1))]
    # Stay on a lip rather than drawing a chord right across an open mouth.
    if lip is not None:
        b = a + .1 * (b-a)
    return np.stack((a, b)) @ np.linalg.inv(A).T, float(fraction @ area)


class Lift:
    def __init__(self, film):
        self.film = film
        self.rings, self.crowns, self.ribbons, self.falling = [], [], [], []

    def line(self, k, contact, flow, radius):
        """One small ring and a trailing V in the relative current, even if the
        line is running straight up. No changes to the height field."""
        if not len(k):
            return
        length = np.linalg.norm(flow, axis=1)
        lee = flow / np.maximum(length[:, None], 1e-6)
        lee[length < .01] = (1, 0)
        # Rings detach at the contact and expand behind the moving line.
        for i in range(0, len(k), max(1, round(.29*self.film.fps))):
            self.ring(k[i], contact[i], radius+.004, .59)
        self.rings.append(np.column_stack((k, contact, np.full(len(k), radius+.012),
                                           np.zeros(len(k)), lee * (.07+.1*np.minimum(length[:, None], 3)))))

    def ring(self, k, x, r, duration=.78):
        self.rings.append(np.array([[k, *x, r, duration, 0., 0.]]))

    def enter(self, k, x, r, speed):
        self.ring(k, x, r)
        if speed < FAST:
            return
        self.crowns.append([k, *x, r, min(.50, .097*speed)])
        rng = self.film.rng
        n = 260
        a = rng.uniform(0, 2*np.pi, n)
        u = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
        v = u * rng.uniform(.25, 1.4, (n, 1))
        v[:, 2] = rng.uniform(1., min(4., speed), n)
        self.falling.append(np.column_stack((np.full(n, k), x + r*u, v,
                                             rng.uniform(.0025, .009, n), np.full(n, x[2]))))

    def leave(self, k, path, ends, area, line=False):
        """The short sheet divides into threads and beads. Planning stops at
        re-immersion or hiding. Drops already in flight are independent."""
        fps, rng = self.film.fps, self.film.rng
        duration = min(5., .83 + 1.45*np.sqrt(area))
        m = path[:int(np.ceil(fps * duration))]
        n = len(m)
        if not n:
            return
        points = m[:, None, :3, 3] + ends @ m[:, :3, :3].transpose(0, 2, 1)
        span = points[:, 1] - points[:, 0]
        width = np.linalg.norm(span, axis=1)
        span[width < .02, 0] += .022
        age = np.arange(n) / fps
        for i in np.flatnonzero(age < .53):
            t = age[i]
            length = min(.55, .045+2.7*t) * (1-(t/.55)**2)
            a, d = points[i, 0], span[i]
            if t < .14 and not line:
                self.ribbons.append([k+i, *a, *d, length, .52])
            else:
                for j, u in enumerate((.05, .32, .67, .96)):
                    if t < .53-.045*j:
                        size = min(.015 / max(width[i], .02), .27)
                        self.ribbons.append([k+i, *(a + u*d), *(size*d), length*(.72+.24*np.sin(29*t+5*j)), .78])
        count = rng.poisson((28 + 26*min(area, 3)) * (1-age/duration)**2 / fps)
        i = np.repeat(np.arange(n), count)
        if len(i):
            x = points[i, 0] + rng.random((len(i), 1))*span[i]
            w = np.diff(points[:, 0], axis=0, prepend=points[:1, 0]) * fps
            v = np.clip(.55*w[i], -2., 2.) + rng.normal(0, .09, x.shape)
            v[:, 2] = -rng.uniform(.24, .81, len(i))
            self.falling.append(np.column_stack((k+i, x, v, rng.uniform(.004, .0055, len(i)), np.zeros(len(i)))))

    def land(self, ground):
        """Intersect ballistic paths with water or the highest deck under the fall.
        Two passes account for horizontal travel while falling. ground returns
        (solid height, water height), with NaN outside the water."""
        if not self.falling:
            return
        a = np.concatenate(self.falling)
        x, v = a[:, 1:4], a[:, 4:7]
        xy = x[:, :2]
        t = np.zeros(len(a))
        for _ in range(3):
            floor, water = ground(xy, x[:, 2], a[:, 0]+t*self.film.fps)
            z = np.fmax(water, floor)
            t = (v[:, 2]+np.sqrt(v[:, 2]**2+2*GRAVITY*np.maximum(0, x[:, 2]-z))) / GRAVITY
            xy = x[:, :2] + t[:, None]*v[:, :2]
        a[:, 8] = z
        self.film.launches.append(a)
        k = a[:, 0] + np.ceil(t*self.film.fps)
        hit = (water >= floor) & (x[:, 2] >= z-.01)
        if hit.any():
            self.rings.append(np.column_stack((k[hit], xy[hit], z[hit], np.tile([.009, .32, 0, 0], (hit.sum(), 1)))))
        dry = ~hit & (x[:, 2] >= z)
        if dry.any():
            centre = np.column_stack((xy[dry], z[dry]+.004))
            # A small polygonal spot, in the same fading ground film as the prints.
            angles = np.arange(9) * (np.pi/4)
            rim = .022 * np.column_stack((np.cos(angles), np.sin(angles), np.zeros(9)))
            for i in range(0, 8, 2):
                q = centre[:, None] + np.vstack(([0, 0, 0], rim[i:i+3]))
                self.film.marks.append(np.column_stack((k[dry], np.ones(dry.sum()), q.reshape(-1, 12))))
        self.falling.clear()

    def finish(self):
        self.rings = _table(self.rings, 8)
        self.crowns = np.asarray(self.crowns, float).reshape(-1, 6)
        self.ribbons = np.asarray(self.ribbons, float).reshape(-1, 9)
        for a in (self.crowns, self.ribbons):
            a[:] = a[np.argsort(a[:, 0])]

    def holes(self, frame, patch, pic, shore):
        for k, x, y, z, r, height in _since(self.crowns, frame, self.film.fps):
            age = (frame-k) / (CLOSE*self.film.fps)
            width = max(r*1.35, 1.6*patch.dx)+.27*min(age, 2.)
            i, j = (x-patch.x0)/patch.dx, (y-patch.y0)/patch.dx
            a = np.arange(max(1, int(j-2*width/patch.dx)), min(patch.ny, int(j+2*width/patch.dx)+1))
            b = np.arange(max(1, int(i-2*width/patch.dx)), min(patch.nx, int(i+2*width/patch.dx)+1))
            d = np.hypot(a[:, None]-j, b-i)*patch.dx / width
            at = np.ix_(a, b)
            chop = .73+.27*np.sin(a[:, None]*19 + frame*.9)*np.cos(b*11-frame*.5)
            white = patch.foam_gain*1.65*chop*np.exp(-1.6*d*d)*max(0, 1-age*CLOSE)
            pic["foam"][at] = np.maximum(pic["foam"][at], np.minimum(1, white*shore[at]))
            dip = .7*height*max(0, 1-age)**1.5 * np.exp(-d**2) * shore[at]
            pic["z"][at] -= np.minimum(dip, .9*pic["depth"][at])

    def surfaces(self, frame, surface):
        """Quads at this picture only. Follow the actual drawn water, including the sea."""
        fps = self.film.fps
        meshes, alpha = [], []

        def strip(a, b, strength):
            q = np.stack((a[:, :-1], b[:, :-1], b[:, 1:], a[:, 1:]), axis=2)
            meshes.append(q.reshape(-1, 4, 3))
            alpha.append(np.broadcast_to(strength, q.shape[:2]).ravel())

        r = _since(self.rings, frame, fps)
        if len(r):
            r = r[(frame-r[:, 0] <= r[:, 5]*fps)]
        if len(r):
            age = (frame-r[:, :1])/fps
            ratio = age / np.maximum(.001, r[:, 5:6])
            radius = r[:, 4:5] + age*np.where(r[:, 5:6] < .65, .54, .96)
            a = np.linspace(0, 2*np.pi, 49)
            unit = np.column_stack((np.cos(a), np.sin(a), np.zeros(len(a))))
            phase = 7*r[:, :1]+3*r[:, 2:3]
            glint = np.sin(7*a+phase+frame*.31)*np.cos(4*a+phase-frame*.16)
            swell = radius * (1+.036*np.sin(3*a+phase)+.014*np.cos(8*a+phase))
            base = r[:, None, 1:4] + swell[..., None]*unit
            base[..., 2] = surface(base) + .002
            lip = base + ((.005+.022*radius)*(1+.58*glint))[..., None]*unit
            lip[..., 2] += .003 + .002*glint
            strength = (.33+.24*glint[:, :-1])*(1-ratio)**1.6
            strip(base, lip, strength)
            outer = lip + (.008 + .032*radius)[..., None]*unit
            outer[..., 2] -= .004
            strip(lip, outer, .32*strength)
            line = r[r[:, 5] == 0]
            if len(line):
                along = line[:, 6:]
                across = np.column_stack((-along[:, 1], along[:, 0]))
                across /= np.linalg.norm(across, axis=1, keepdims=True)
                w = np.linspace(0, 1, 8)
                for side in (-1, 1):
                    q = np.repeat(line[:, None, 1:4], len(w), axis=1)
                    q[..., :2] += along[:, None]*w[:, None] + side*across[:, None]*(line[:, 4:5]+.049*w**.5+.007*np.sin(8*w+.42*frame))[..., None]
                    q[..., 2] = surface(q)+.003
                    b = q.copy()
                    b[..., :2] += .012*across[:, None]
                    strip(q, b, .31*(1-w[:-1])**2)
        c = _since(self.crowns, frame, CLOSE*fps)
        if len(c):
            t = (frame-c[:, :1])/(CLOSE*fps)
            a = np.linspace(0, 2*np.pi, 97)
            unit = np.column_stack((np.cos(a), np.sin(a), np.zeros(len(a))))
            ragged = .56+.2*np.sin(7*a+4*t)+.18*np.sin(19*a-6*t)+.12*np.sin(37*a)
            foot = c[:, None, 1:4] + (c[:, 4:5]+.15*t+.11*ragged)[..., None]*unit
            foot[..., 2] = surface(foot)-.02
            last = foot
            for u in (.33, .65, .84, 1.):
                lip = foot + (u*(.04+(.23+.09*ragged)*t)+.06*u*u*ragged)[..., None]*unit
                lip[..., 2] = c[:, 3:4] + c[:, 5:6]*4*t*(1-t)*ragged*u
                torn = np.clip(1.35-u*(1.25+.49*np.sin(27*a[:-1]+t)), 0, 1)
                strip(last, lip, .74*(1-t**3)*torn)
                last = lip
        b = _since(self.ribbons, frame, .99)
        if len(b):
            h = np.linspace(0, 1, 5)
            q = b[:, None, 1:4] + (.26*h**2)[:, None]*b[:, None, 4:7]
            q[..., 2] -= h*b[:, 7:8]
            q[..., 0] += .004*np.sin(frame+9*h)
            q[..., 2] = np.maximum(q[..., 2], surface(q, clip=True))
            strip(q, q + (1-.38*h**2)[:, None]*b[:, None, 4:7], b[:, 8:9]*(1-.5*h[:-1]))
        return (np.concatenate(meshes), np.concatenate(alpha)) if meshes else ([], [])
