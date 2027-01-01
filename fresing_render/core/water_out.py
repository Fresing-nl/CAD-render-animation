"""0862d – water carried out on a moving part. Metres, seconds and zero-based film frames.

Save births, not pictures. A ballistic drop is read from the same launch on a jump.
"""
from __future__ import annotations

import numpy as np

GRAVITY = 9.81
DRY_ROAD = 60.0
DRY_ROLL = 8.0


def _table(rows, width):
    a = np.concatenate(rows).astype(np.float32) if rows else np.empty((0, width), np.float32)
    return a[a[:, 0].argsort(kind="stable")]


def _since(a, frame, span):
    lo, hi = np.searchsorted(a[:, 0], [frame - span, frame], side="right")
    return a[lo:hi]


class Film:
    def __init__(self, fps):
        self.fps = fps
        self.rng = np.random.default_rng(862)
        self.launches, self.marks = [], []
        self.depth = {}
        self.treads = {}
        self.coats = []
        self.following = set()

    def roll(self, hub, axle, radius, width, level, half_run=0., key=None):
        """One tyre or track. The axle follows steering. Use translation to choose the
        trailing side, including in reverse. half_run is half the straight track run."""
        speed = np.diff(hub, axis=0, prepend=hub[:1]) * self.fps
        speed[~np.isfinite(speed)] = 0
        along = np.column_stack((axle[:, 1], -axle[:, 0], np.zeros(len(hub))))
        along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-8)
        v = (speed * along).sum(1)
        along[v < 0] *= -1
        v = np.abs(v)
        depth = level - hub[:, 2] + radius
        wet = depth > 0
        if not wet.any():
            return
        self.treads[key] = hub, along, v, depth, width, radius, half_run
        distance = np.cumsum(v / self.fps)
        last = np.maximum.accumulate(np.where(wet, np.arange(len(wet)), -1))
        left = (distance - distance[last]) / DRY_ROLL + (np.arange(len(wet)) - last) / (self.fps * DRY_ROAD)
        film = np.where(last >= 0, np.maximum(1 - left, 0), 0)
        foot = hub - half_run * along
        foot[:, 2] -= radius
        rim = np.array([-.5, .5])[None, :, None] + self.rng.uniform(-.016, .016, (len(hub), 1, 1))
        ends = foot[:, None] + rim * width * axle[:, None]
        k = np.flatnonzero(~wet & (film > 0) & (v > .01))
        if half_run:
            # The last shoe is still being replenished while the middle climbs the bank.
            film = np.where(last >= 0, np.maximum(0, 1 - np.maximum(0, left-half_run/DRY_ROLL)), 0)
            k = np.flatnonzero(~wet & (film > 0) & (v > .01) & (distance-distance[last] >= half_run))
        if len(k):
            quads = np.concatenate((ends[k-1], ends[k, ::-1]), axis=1)
            self.marks.append(np.column_stack((k, film[k], quads.reshape(-1, 12))))
        # At hub depth a wheel mostly pushes. A track lifts a thin load over the rear sprocket.
        rate = np.where(wet, .62 if half_run else np.clip(1.12 - 1.65 * depth / radius, .045, 1),
                        .055 * film ** 2)
        count = self.rng.poisson(np.minimum(95, 155 * rate * np.minimum(v, 7) ** 1.65 / self.fps))
        k = np.repeat(np.arange(len(hub)), count)
        if not len(k):
            return
        u, b, side, jitter, size = self.rng.random((5, len(k)))
        sign = np.where(side > .5, 1., -1.)
        # The trailing intersection of the water plane and the circle of the tread.
        z = np.where(wet[k], level[k] - hub[k, 2], -.65 * radius)
        z = np.minimum(z, radius)
        back = np.sqrt(np.maximum(radius**2 - z**2, 0))
        if half_run:
            z = radius * (.68 + .32 * u)
            back = np.sqrt(radius**2 - z**2)
        x = hub[k] - (back + half_run)[:, None] * along[k]
        x += (sign * width * (.45 + .14 * jitter))[:, None] * axle[k]
        x[:, 2] += z + .01
        throw = np.where(wet[k], v[k], .23 * v[k])
        w = ((.6 + .75 * u) * throw)[:, None] * along[k]
        w += (sign * (.15 + b) * throw * .68)[:, None] * axle[k]
        w[:, 2] = (.16 + .53 * jitter) * throw
        if half_run:
            w = -.32 * w
            x += (.5 * width * sign)[:, None] * axle[k]
        bottom = np.where(wet[k], level[k], foot[k, 2])
        self.launches.append(np.column_stack((k, x, w, .002 + .004 * size**3, bottom)))

    def crest(self, key, k, patch, pic, shore):
        """Unresolved broken water on the upstream shoulder. A head limit in metres,
        spread over the tread width. Only the picture changes, never the solver's volume."""
        hub, along, speed, depth, width, r, run = self.treads[key]
        if k >= len(hub) or not depth[k] > 0 or speed[k] < .15:
            return
        x, y = hub[k, :2]
        u, v = along[k, :2]
        dx = patch.dx
        reach = run + r + width + .85
        i, j = (x - patch.x0) / dx, (y - patch.y0) / dx
        def piece(c, n):
            return slice(max(1, int(c - reach/dx)), min(n, max(1, int(c + reach/dx)+1)))
        a, b = piece(j, patch.ny), piece(i, patch.nx)
        if a.stop <= a.start or b.stop <= b.start:
            return
        X = (np.arange(b.start, b.stop)[None] - i) * dx
        Y = (np.arange(a.start, a.stop)[:, None] - j) * dx
        s, t = u*X + v*Y, np.abs(v*X - u*Y)
        chop = .5 + .25*np.sin(23*s + 13*t + k*.43) + .25*np.sin(14*s - 29*t - k*.28)
        front = run + np.sqrt(max(0, r*r - max(0, r-depth[k])**2))
        d = np.hypot(s-front+.8*t*t, np.maximum(t-width*.45, 0))
        bow = np.exp(-(d / (.15 + .35*r))**2)
        trail = np.clip(-s-run, 0., 1.5)
        surge = np.sin(5.5*s + 3*t + k*.23) + .64*np.sin(12*s - 6*t + k*.38)
        side = np.exp(-((t - .5*width - .03 - .18*chop - .22*trail - .09*surge) /
                        (.13+.14*width+.2*trail))**2)
        side *= np.clip((front-s)*4, 0, 1) * np.clip((run+r+s+1.5)*.8, 0, 1)
        side *= np.clip(.64 + .48*surge, .06, 1.15)
        here = (a, b)
        mask = shore[here] * np.clip(pic["depth"][here] * 16, 0, 1)
        head = min(speed[k]**2/(2*GRAVITY), 1.6*depth[k], .55*r)
        if key in self.following:
            bow *= .46
            side *= 1.25
        rise = mask * head * (bow + .6*side) * (.52+.48*chop)
        # Do not stack a second full crest over an already resolved bow wave.
        base = 0. if hasattr(patch, "drawn") else hub[k, 2] - r + depth[k]
        extra = np.maximum(0, pic["z"][here] - base)
        pic["z"][here] += np.maximum(0, rise - .8*extra)
        white = (bow + side) * (.42 + .87*chop) * min(1., speed[k]/1.25) * patch.foam_gain
        np.maximum(pic["foam"][here], np.minimum(mask*white, 1), out=pic["foam"][here])

    def finish(self):
        self.air = _table(self.launches, 9)
        self.road = _table(self.marks, 14)
        self.launches.clear()
        self.marks.clear()

    def drops(self, frame):
        a = _since(self.air, frame, 3 * self.fps)
        t = ((frame - a[:, 0]) / self.fps)[:, None]
        w = a[:, 4:7].copy()
        x = a[:, 1:4] + t * w
        x[:, 2] -= .5 * GRAVITY * t[:, 0] ** 2
        w[:, 2] -= GRAVITY * t[:, 0]
        ok = x[:, 2] >= a[:, 8]
        return x[ok], w[ok], a[ok, 7]

    def prints(self, frame):
        a = _since(self.road, frame, DRY_ROAD * self.fps)
        return a[:, 2:].reshape(-1, 4, 3), a[:, 1] * (1 - (frame - a[:, 0]) / (DRY_ROAD * self.fps))
