"""Common starfish. Very slow glide with independently curling arm tips."""
import numpy as np

from .life_birds import Buf
from .life_fish import MarineKind, TAU, oval, tube
from .life_marine import bottom, sites


def shape(pose, far):
    b = Buf()
    ochre = (.453, .164, .053)
    oval(b, (0, 0, .015), (.033, .033, .021), ochre, 16)
    for i in range(5):
        a = TAU*i/5+.08*np.sin(4*i)
        u = np.linspace(0, 1, 7 if far else 16)
        r = .003+.108*u*(1-.14*np.sin(2*i))
        t = a+.21*u**2*np.cos(2.4*i)+.092*u*np.sin(pose*TAU/18+i)
        width = .018*(1-u**1.45)**.61+.0017
        p = np.c_[r*np.cos(t), r*np.sin(t), width*.74+.008*u**3*(1+np.cos(pose*TAU/18+i))]
        tube(b, p, width, ochre, 6 if far else 10)
        if not far:
            for q, size in zip(p[1::2], width[1::2]):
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
