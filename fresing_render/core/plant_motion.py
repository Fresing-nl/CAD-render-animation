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
        return Profile(.0025, .38, .56)
    if name == "reed":
        return Profile(.024, 1.05, .4, True)
    if role == "herbs":
        return Profile(.036, 2.2, .28, True)
    if role in ("young", "saplings", "shrubs"):
        return Profile(.012, .69, .8)
    return Profile(.0028, .26, 1.)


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
        if pressure and soft:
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
