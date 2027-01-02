"""Canada geese. The outer birds lag the leader and each beats independently."""
from functools import partial

import numpy as np

from . import life_birds as bird
from .life import Kind, Track


def paths(w, amount, rng):
    t = w.t
    centre = np.asarray(w.centre)
    forward = np.array([0., 1., 0.])
    if w.eye is not None:
        forward = centre - np.broadcast_to(w.eye, (len(t), 3))[0]
        forward[2] = 0
        forward /= max(.001, np.linalg.norm(forward))
    heading = np.array([forward[1], -forward[0], 0])
    lead = centre + forward * 128 + (0, 0, 42 + w.extent[2])
    for i in range(5 + amount // 8):
        row = (i+1)//2
        p = lead + ((t-t[-1]*.5)*16-row*3.1)[:, None]*heading + (-1)**i * row*2.7*forward
        p[:, 2] += .4*np.sin(.9*t + i*.35)
        rot = np.zeros_like(p)
        rot[:, 2] = np.arctan2(heading[1], heading[0])
        pose = ((t*rng.uniform(3.1, 3.6)+rng.random()) % 1 * bird.PH).astype(int)
        yield Track(p, rot, pose)


KIND = Kind("geese", "Geese", lambda w: w.extra.get("outdoors", False), paths,
            partial(bird.shape, species="geese"), 1.26, 75.)
