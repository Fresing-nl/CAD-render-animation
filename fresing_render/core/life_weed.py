"""Tufts on the bed and on the strands of the floor's old rope. Use the actual sea's orbital velocity."""
import numpy as np

from .life import Track
from .life_birds import Buf
from .life_fish import MarineKind, TAU, ribbon
from .life_marine import sites


def shape(pose, far):
    b = Buf()
    rng = np.random.default_rng(413)
    t = np.linspace(0., 1., 6 if far else 17)
    for _ in range(6 if far else 15):
        height, a = rng.uniform(.19, .45), rng.uniform(0, TAU)
        spread = t**1.41*rng.uniform(.043, .176)
        bend = (pose-16)/16*t**1.6*height*.51
        path = np.c_[spread*np.cos(a)+bend, spread*np.sin(a), height*t-bend**2/height]
        turn = a+1.6*t+.38*np.sin(t*23.)
        width = .011*np.sin(t*3.13)**.5*(1+.21*np.sin(31*t+a))
        side = np.c_[width*np.cos(turn), width*np.sin(turn), width*.37]
        ribbon(b, path-side, path+side, np.array([.146, .178, .045])*rng.uniform(.43, 1.18))
    return b.out()


def paths(w, amount, rng):
    sea = w.extra["mackerel"]
    roots = [(p, rng.uniform(.18, .38)) for p in sea.ropes]
    if sea.level-sea.bed < 19:
        roots += [((*xy, sea.floor(*xy)), rng.uniform(.51, .92)) for xy, _ in sites(w, amount, rng)]
    for p, scale in roots:
        xyz = np.tile(p, (w.frames, 1)).astype(float)
        if sea.slide is not None:
            xyz += sea.slide
        if sea.flow is None:
            continue
        u, v, _ = sea.flow(xyz[:, 0], xyz[:, 1], sea.level-p[2], w.t)
        # Keep the tuft's orientation fixed. Bend along the dominant orbital direction.
        a = .5*np.arctan2(np.sum(2*u*v), np.sum(u**2-v**2))
        bend = np.tanh((u*np.cos(a)+v*np.sin(a))*2.7)
        yield Track(xyz, np.tile((0., 0., a), (w.frames, 1)), np.rint(16+16*bend).astype(int), scale)


KIND = MarineKind("weed", "Swaying weed", lambda w: w.sea and "mackerel" in w.extra,
                  paths, shape, .52, 5., 1.5)
