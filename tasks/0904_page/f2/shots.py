"""Task 0904f2: helpers for the pictures of the owner's page (scenes: ``scene.py``)."""

import os
import time

from scene import *  # noqa: F401,F403
from scene import HERE

IMG = Path(os.environ.get("F2_IMG", HERE / "img"))
IMG.mkdir(exist_ok=True)
QUICK = bool(os.environ.get("F2_QUICK"))
Z = Vector((0, 0, 1))


def gate(o, x=0.0, more=lambda f: True):
    return min((f for f in o.frames if more(f)), key=lambda f: abs(f.p[0] - x))


def axes(f):
    return Vector(f.p), Vector(f.a), Vector(f.n)


def put(net, wire, **kw):
    sc = fresh(**kw)
    rails.put(sc, net)
    return sc, RB.put(sc, wire)


def snap(sc, name, small=False, grey=False, samples=48):
    t = time.time()
    if QUICK:
        shoot(sc, IMG / f"{name}.jpg", 800, 500, 20, grey=grey)
    else:
        shoot(sc, IMG / f"{name}.jpg", *((640, 400, 40) if small else (1200, 750, samples)), grey=grey)
    print(name, round(time.time() - t, 1), flush=True)
