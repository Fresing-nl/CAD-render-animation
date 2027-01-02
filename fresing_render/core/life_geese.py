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
    # Flight is staggered, not a rigid wedge. Hold a wingtip gap in the
    # wake while slowly correcting fore/aft position relative to the leader.
    gaps = rng.uniform(2.4, 3.2, (2, 10)).cumsum(axis=1)
    lag = rng.uniform(2.3, 3.9, (2, 10)).cumsum(axis=1)
    for i in range(5 + amount // 8):
        row = (i+1)//2
        arm = i % 2
        phase = rng.uniform(0, 2*np.pi)
        back = lag[arm, row-1] + .48*np.sin(.85*t+phase) if row else 0
        out = gaps[arm, row-1] + .25*np.cos(.66*t+phase) if row else 0*t
        p = lead + ((t-t[-1]*.5)*16-back)[:, None]*heading + (-1)**i * out[:, None]*forward
        p[:, 2] += .4*np.sin(.9*t + i*.35)
        rot = np.zeros_like(p)
        rot[:, 2] = np.arctan2(heading[1], heading[0])
        pose = ((t*rng.uniform(3.1, 3.6)+rng.random()) % 1 * bird.PH).astype(int)
        yield Track(p, rot, pose)


KIND = Kind("geese", "Geese", lambda w: w.extra.get("outdoors", False), paths,
            partial(bird.shape, species="geese"), 1.26, 75.)
