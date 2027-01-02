"""Common starfish. Very slow glide with independently curling arm tips."""
import numpy as np

from .life_birds import Buf
from .life_fish import MarineKind, TAU, oval, tube
from .life_marine import bottom, sites


def shape(pose, far):
    b = Buf()
    ochre = (.453, .164, .053)
    oval(b, (0, 0, .015), (.036, .036, .019), ochre)
    for i in range(5):
        a = TAU*i/5
        u = np.linspace(0, 1, 7 if far else 16)
        r = .004+.114*u*(1-.09*np.sin(3*i))
        t = a+.057*u*np.sin(pose*TAU/18+i)
        width = .016*(1-u**1.4)+.001
        p = np.c_[r*np.cos(t), r*np.sin(t), width*.79+.005*u**3*(1+np.cos(pose*TAU/18+i))]
        tube(b, p, width, ochre, 6 if far else 10)
        if not far:
            for q, size in zip(p[::2], width[::2]):
                oval(b, q+[0, 0, size*.95], (.002,)*3, (.73, .452, .19), 4)
    return b.out()


def paths(w, amount, rng):
    for xy, yaw in sites(w, amount, rng):
        p = xy+.0023*w.t[:, None]*[np.cos(yaw), np.sin(yaw)]
        track = bottom(w, p, yaw, ((w.t*.14+rng.random())*18).astype(int) % 18, rng.uniform(.62, 1.07))
        if track is not None:
            yield track


KIND = MarineKind("starfish", "Common starfish", lambda w: w.sea and "mackerel" in w.extra,
                  paths, shape, .135, 4., 1.5)
