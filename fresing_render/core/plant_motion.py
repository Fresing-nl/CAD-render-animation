"""Wind and transient loads in metres and seconds. Sources in tasks/1047/a/REFERENCES.md."""
from typing import NamedTuple

import numpy as np


class Profile(NamedTuple):
    flex: float       # radians per m/s
    hz: float         # stem
    crown: float      # secondary motion
    soft: bool = False


def profile(name, role):
    if name in ("fallen_limb", "litter", "moss_mat", "trodden"):
        return Profile(0, 0, 0)
    if "hedge" in name:
        return Profile(.003, 1.05, .25)
    if "palm" in name:
        return Profile(.0035, .28, 1.6)
    if any(k in name for k in ("pine", "spruce", "fir", "larch", "cedar")):
        return Profile(.0031, .38, .56)
    if name == "reed":
        return Profile(.024, 1.05, .4, True)
    if role == "herbs":
        return Profile(.036, 2.2, .28, True)
    if role in ("young", "saplings", "shrubs"):
        return Profile(.012, .69, .8)
    return Profile(.0041, .26, 1.)


FRONT_SPEED = 3.1
# A broad front with shorter humps. Both travel with the weather vector.
WAVES = ((.32, 1.48), (.15, 2.73), (.07, 4.13))
MEAN = .63


def gust(seconds, along):
    return MEAN + sum(a*np.sin(w*(seconds-along/FRONT_SPEED)) for a, w in WAVES)


def shelter(roots, heights, walls, woods=()):
    """Strongest upwind screen (direction away from it times opacity), free radius.
    Boxes are pairs of XYZ corners. A stand screens wind but isn't a solid wall.
    Bucket the feet so a town doesn't require every house times every plant.
    """
    from collections import defaultdict

    bins = defaultdict(list)
    for i, key in enumerate(np.floor(roots[:, :2]/16).astype(int)):
        bins[tuple(key)].append(i)
    screen = np.zeros_like(roots, dtype=float)
    strength = np.zeros(len(roots))
    free = np.full(len(roots), np.inf)
    for boxes, solid in ((walls, True), (woods, False)):
        for lo, hi in boxes:
            lo, hi = np.array(lo), np.array(hi)
            reach = np.clip((hi[2]-lo[2])*4, 2, 60)
            x, y = np.floor((lo[:2]-reach)/16).astype(int)
            u, v = np.floor((hi[:2]+reach)/16).astype(int)
            ids = [i for a in range(x, u+1) for b in range(y, v+1) for i in bins.get((a, b), ())]
            if not ids:
                continue
            ix = np.array(ids)
            p = roots[ix]
            delta = p[:, :2]-np.clip(p[:, :2], lo[:2], hi[:2])
            dist = np.linalg.norm(delta, axis=1)
            if solid:
                overlap = (p[:, 2]+heights[ix] >= lo[2]) & (p[:, 2] < hi[2])
                free[ix[overlap]] = np.minimum(free[ix[overlap]], dist[overlap])
            opacity = (.93 if solid else .72)*np.clip(1-dist/reach, 0, 1)
            opacity *= np.clip((hi[2]-p[:, 2])/np.maximum(.01, heights[ix]), 0, 1)
            take = (opacity > strength[ix]) & (dist > .001)
            strength[ix[take]] = opacity[take]
            screen[ix[take], :2] = delta[take]*(opacity[take]/dist[take])[:, None]
    return screen, free


def response(seconds, touches, soft):
    """Sparse samples (index, push X, push Y, pressure). 0 air, 1 solid, 2 track.
    Resolve overlapping shapes once per instant. Count passes, never frames.
    Output XY bend and Z compression, with 2 reserved for ruts.
    """
    out = np.zeros((len(seconds), 3))
    last = -np.inf
    passes = 0
    for i, x, y, pressure in sorted(touches):
        if pressure >= .85 and soft:
            if seconds[i]-last > .65:
                passes += 1
            last = seconds[i]
        if pressure >= out[i, 2]:
            out[i] = (x, y, pressure)
        if soft and (pressure == 2 or passes >= 2):
            out[i:] = (x, y, pressure)
            break
    active = np.flatnonzero(np.any(out, axis=1))
    for j, i in enumerate(active):
        stop = active[j+1] if j+1 < len(active) else len(out)
        tail = slice(i+1, stop)
        t = seconds[tail]-seconds[i]
        if soft and out[i, 2]:
            decay = np.exp(-t/1.35)
        else:
            decay = np.exp(-t*3.1)*np.cos(2*np.pi*t)
        out[tail] = decay[:, None]*out[i]
        if stop < len(out) and seconds[stop]-seconds[i] <= .55:
            out[tail] = out[i]
    return out


class Field:
    """Collect only feet within reach of swept boxes. Work in the planter's axes."""

    def __init__(self, roots, heights, soft):
        from collections import defaultdict
        self.roots, self.heights, self.soft = roots, heights, soft
        self.cells = defaultdict(list)
        self.touches = defaultdict(list)
        self.parked = {}
        self.edges = defaultdict(dict)
        self.reach = max(1.8, min(9., 2.*max(heights, default=0.)))
        for i, key in enumerate(np.floor(roots[:, :2]/4).astype(int)):
            self.cells[tuple(key)].append(i)

    def visit(self, frame, lo, hi, velocity, kind="solid", parked=False):
        """Wind from a vehicle, rotor or pipe falls off outside the footprint."""
        speed = np.linalg.norm(velocity[:2])
        air = {"rotor": 7., "exhaust": 2.5, "vehicle": min(4., speed*.25) if speed > 6 else 0}.get(kind, 0)
        reach = max(air, self.reach)
        x, y = np.floor((lo[:2]-reach)/4).astype(int)
        u, v = np.floor((hi[:2]+reach)/4).astype(int)
        for a in range(x, u+1):
            for b in range(y, v+1):
                for i in self.cells.get((a, b), ()):
                    p, h = self.roots[i], self.heights[i]
                    if p[2] > hi[2] or p[2]+1.5*h+air < lo[2]:
                        continue
                    d = p[:2]-np.clip(p[:2], lo[:2], hi[:2])
                    gap = np.linalg.norm(d)
                    radius = min(.72, .49*h) if self.soft[i] else min(1.8, .26*h)
                    # A reed crown can extend a full stem length sideways.
                    # Keep the nearest separating plane for tips beyond the
                    # pressed strip. Carry a parked edge throughout the shot.
                    if .001 < gap < min(self.reach, (2. if self.soft[i] else .95)*h):
                        slot = -1 if parked else frame
                        edge = self.edges[i].get(slot)
                        if edge is None or gap < edge[0]:
                            self.edges[i][slot] = (gap, d[0], d[1], max(0., lo[2]-p[2]-.04))
                    if gap > max(radius, air):
                        continue
                    if gap < .001:
                        d = p[:2]-(lo[:2]+hi[:2])*.5
                    if self.soft[i] and speed > .04:
                        d = velocity[:2]
                    length = np.linalg.norm(d)
                    direction = d/length if length > .001 else np.array([1., 0.])
                    if gap < radius and p[2]+1.16*h >= lo[2]:
                        pressure = 2 if kind == "track" and lo[2]-p[2] < .12 else 1
                        if self.soft[i]:
                            if pressure != 2:
                                # Follow the underside all the way down. Start
                                # slightly ahead of it to clear swaying tips.
                                pressure = min(1., 1.17-(lo[2]-p[2])/max(.01, h))
                            bend = 1.25*min(1., pressure)
                        else:
                            bend = min(.78, (radius-gap+.09)/max(.2, h*.53))
                    elif air:
                        pressure = 0
                        distance = np.hypot(gap, max(0, lo[2]-p[2]-h))
                        bend = (.52 if self.soft[i] else .11)*max(0, 1-distance/air)
                        if not bend:
                            continue
                    else:
                        continue
                    event = (*direction*bend, pressure)
                    if parked and pressure:
                        self.parked[i] = event
                    self.touches[i].append((frame, *event))
