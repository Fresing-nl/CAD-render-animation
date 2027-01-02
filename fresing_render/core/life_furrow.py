"""Low flight behind an agricultural plough. Use 1047b's actual crow and gull."""
import numpy as np

from . import life_birds as birds
from .life import Kind, Track, distance
from .life_farm import suitable

GULL = 1000


def paths(w, amount, rng):
    terrain, centre = w.extra["furrow"]
    if len(centre) < 2 or distance(centre[-1]-centre[0]) < 2:
        return
    direction = np.gradient(centre, axis=0)
    if np.min(distance(direction)) < 1e-6:
        # Use the nearest moving heading on a pause.
        moving = np.flatnonzero(distance(direction) >= 1e-6)
        if not len(moving):
            return
        direction = direction[moving[np.maximum(0, np.searchsorted(moving, np.arange(w.frames), side="right")-1)]]
    direction /= distance(direction)[:, None]
    across = np.column_stack((-direction[:, 1], direction[:, 0]))
    for i in range(2+amount//9):
        gull = i % 2
        if ("gull" if gull else "crow") in w.extra.get("left_out", ()):
            continue
        phase = rng.uniform(0, 6.28)+w.t*rng.uniform(.85, 1.4)
        along = 4.8+i*1.3+.67*np.cos(phase)
        side = (-1 if gull else 1)*rng.uniform(.4, 2.)+.82*np.sin(phase)
        xy = centre-direction*along[:, None]+across*side[:, None]
        if not suitable(terrain, None, xy, .9, ploughed=True):
            continue
        z = terrain.height(*xy.T)+1.4+.68*gull+.38*np.sin(phase*.92)
        dx, dy = np.gradient(xy, axis=0).T
        rot = np.column_stack((.16*np.sin(phase), -.08*np.cos(phase), np.unwrap(np.arctan2(dy, dx))))
        poses = birds.beats(w.t if gull else w.t*1.6, rng)+gull*GULL
        yield Track(np.column_stack((xy, z)), rot, poses)


def shape(code, far):
    return birds.shape(code % GULL, far, "gull" if code >= GULL else "crow")


KIND = Kind("furrow", "Behind a plough", lambda w: "furrow" in w.extra, paths, shape, .89, 46.)
