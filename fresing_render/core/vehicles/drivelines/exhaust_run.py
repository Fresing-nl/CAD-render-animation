"""The pipe from the engine's flexible piece to the exhaust box at the frame or to the upright one behind the cab (task 0896a).
``run`` = where it begins and where it ends, in the frame's coordinates. Which of them it reaches: ``truck_drive.Drive.run``."""
from __future__ import annotations

import numpy as np

from ..chassis import _steel as S
from ..chassis._steel import rbox
from ..truck_frame import Shape
from . import _draw as D


def exhaust_run(v):
    b = D.Drive(v)
    b.tilt = 0
    a, e = np.array(v.run[:3]), np.array(v.run[3:])
    if not b.near:
        return b.done()
    m = (a + e) / 2 - [0, .030, 0]                                   # clear of the cab's bearer
    P = [a + [0, 0, .010], a + [-.004, 0, -.060], a + [-.050, -.004, -.110], [m[0], m[1], min(a[2], e[2]) - .110], e + [.075, 0, -.050], e + [.020, 0, -.012], e]
    if b.c:
        from ..lines import exhaust
        b.add(exhaust(v.run).lines["exhaust"].draw(20))
    else:
        D.pipe(b, "EXHAUST PIPE", "hot", P, .056, 9, 2)
    if b.c:                                                           # its clamp at the engine's side
        b.add(S.turned("EXHAUST PIPE CLAMP", "steel", [(.057, 0), (.064, 0), (.064, .028), (.057, .028)], a + [0, 0, -.030], a + [0, 0, 9], 24), rbox("EXHAUST PIPE BOLT", "zinc", (.030, .014, .014), a + [.074, 0, -.016], .002, 1))
    return b.done()


MODULE = Shape("exhaust", "Exhaust pipe", exhaust_run, asks=("run", "condition"))
