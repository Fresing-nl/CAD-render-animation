"""Moon jelly. Squeeze the scalloped margin, then let the bell refill."""
import numpy as np

from .life import Track
from .life_birds import Buf, _grid
from .life_fish import MarineKind, TAU, tube
from .life_marine import focus, in_water


def shape(pose, far):
    b = Buf()
    phase = pose*TAU/24
    pulse = (.5+.5*np.cos(phase))**2
    n = 14 if far else 48
    a = TAU*np.arange(n)/n
    t = np.linspace(.001, 1, 5 if far else 13)[:, None]
    r = .139*np.sin(1.74*t)*(1-.24*pulse*t**2)
    z = (.064+.029*pulse)*np.cos(1.72*t)+.004*np.cos(8*a)*t**4
    b.add(np.stack((r*np.cos(a), r*np.sin(a), z), -1).reshape(-1, 3),
          _grid(len(t), n, True), (.68, .75, .83))
    end = b.n
    for i in range(4):
        angle = TAU*i/4
        u = np.linspace(-2.51, 2.51, 16)
        x, y = .036+.018*np.cos(u), .021*np.sin(u)
        line = np.c_[x*np.cos(angle)-y*np.sin(angle), x*np.sin(angle)+y*np.cos(angle),
                     u*0+.061+.029*pulse]
        tube(b, line, np.full(len(line), .0038), (.62, .397, .52), 5)
        v = np.linspace(0, 1, 13)
        arm = .029+.009*np.sin(v*10+phase)
        tube(b, np.c_[arm*np.cos(angle), arm*np.sin(angle), .03-.176*v],
             .013*(1-v**2), (.58, .62, .72), 5)
    if not far:
        for i in range(n):
            x, y, h = r[-1, 0]*np.cos(a[i]), r[-1, 0]*np.sin(a[i]), z[-1, i]
            tube(b, [(x, y, h), (x, y, h-.026), (x+.007*np.cos(phase), y, h-.048+.01*np.sin(i))],
                 [.0013, .0009, .0001], (.65, .73, .75), 3)
    p, f, c = b.out()
    return p, f, np.c_[c, np.where(np.arange(len(p)) < end, .22, .61)]


def paths(w, amount, rng):
    centre, span, bearing = focus(w)
    t = w.t
    for i in range(1+amount//26):
        a = bearing+rng.uniform(-2.2, 2.2)
        x, y = centre[:2]+(span+1.6)*np.array([np.cos(a), np.sin(a)])
        pulse = rng.random()+t*rng.uniform(.49, .81)
        h = centre[2]+rng.uniform(-.45, .45)+.042*pulse+.009*np.sin(TAU*pulse)
        xyz = np.c_[x+.057*t, y+.105*np.sin(.76*t+a), h]
        if in_water(w, xyz, .18):
            yield Track(xyz, np.c_[.13*np.cos(t), .32+.1*np.sin(t), t*.12], (24*pulse).astype(int) % 24)


KIND = MarineKind("jellyfish", "Moon jellyfish", lambda w: w.sea and "mackerel" in w.extra,
                  paths, shape, .18, 5., 1.5)
