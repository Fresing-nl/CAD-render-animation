"""Brown crab. Alternate diagonal sets of four feet through each sideways stride."""
import numpy as np

from .life_birds import Buf
from .life_fish import DARK, MarineKind, TAU, oval, tube
from .life_marine import bottom, sites

SHELL = (.254, .082, .04)
CLAW = (.369, .153, .069)


def shape(pose, far):
    b = Buf()
    oval(b, (0, 0, .041), (.062, .096, .033), SHELL, 10 if far else 28)
    if not far:
        for a in np.linspace(-1.85, 1.85, 17):
            oval(b, (.052*np.cos(a), .082*np.sin(a), .045), (.011, .015, .01), SHELL, 7)
        g = np.random.default_rng(16)
        for x, y in g.uniform(-.88, .88, (104, 2)):
            if x*x+y*y < .85:
                oval(b, (x*.062, y*.096, .041+.033*np.sqrt(1-x*x-y*y)),
                     (.0018, .0018, .001), CLAW, 4)
    for side in (-1, 1):
        oval(b, (.054, .023*side, .055), (.007, .006, .007), DARK, 7)
        for i in range(4):
            x = .027-.022*i
            u = (pose/16+.5*((i+(side > 0)) % 2)) % 1.
            step = .032*(abs(2*u-1)-.5)
            up = max(0, -np.sin(TAU*u))*.014
            y = side*(.159-.008*i)
            knee = (x*1.94-.016, .785*y+step*.45, .065+up-.004*i)
            ankle = (x*2.12+.004, y+step, .03+up)
            toe = (x*2.55-.004, y*1.06+step, .002+up)
            tube(b, [(x, side*.05, .033), knee, ankle, toe],
                 [.01, .008, .005, .0007], CLAW, 5 if far else 8)
            if not far:
                oval(b, knee, (.009, .008, .009), SHELL, 6)
                oval(b, ankle, (.006, .005, .006), SHELL, 6)
        tube(b, [(.021, side*.062, .033), (.069, side*.105, .034), (.104, side*.081, .034)],
             [.016, .018, .013], SHELL)
        oval(b, (.102, side*.068, .034), (.026, .035, .023), CLAW)
        for h in (-1, 1):
            tube(b, [(.11, side*.056, .034+h*.01), (.121, side*.035, .036+h*.011),
                     (.124, side*.021, .034+h*.003)], [.01, .007, .0015], DARK)
    return b.out()


def paths(w, amount, rng):
    for xy, yaw in sites(w, amount, rng):
        scale = rng.uniform(.68, 1.05)
        # 32 mm of stance travel in half a cycle. The return is off the ground.
        u = np.maximum(0., w.t-rng.uniform(.2, 2.))*.65
        pos = xy+(.064*scale*u[:, None])*[-np.sin(yaw), np.cos(yaw)]
        track = bottom(w, pos, yaw, np.rint(u*16).astype(int) % 16, scale)
        if track is not None:
            yield track


KIND = MarineKind("crab", "Brown crabs", lambda w: w.sea and "mackerel" in w.extra,
                  paths, shape, .205, 5., 1.5)
