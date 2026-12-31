"""Sunshades over shop windows, doors and balconies (task 1018c, cut out of ``around.py`` for 1018m)."""

from __future__ import annotations

import math

from .around import _wide


def awning(op, look=("cloth", "{awning}"), d=None, drop=None) -> None:
    """Striped or plain cloth rolled out over a shop window or a balcony."""
    op.tag("awning")
    d = float(op.word("over_d", 1.2)) if d is None else d
    x0, x1 = _wide(op, .1)
    s = float(op.word("surround_w", 0)) if op.word("surround") != "none" else 0.0
    z = op.h + min(s + .04, max(.0, op.up - .3))
    box = min(.16, max(.06, op.up - s - .06))
    fall = d * .42 if drop is None else drop
    m = op.shared
    m.box(x0, x1, -.16, 0, z, z + box, ("frame", "aluminium white"), skip="b")
    sl = math.hypot(d, fall)
    a, b = (-.12, z + .02), (-.12 - d, z + .02 - fall)
    m.face([(x0, *b), (x1, *b), (x1, *a), (x0, *a)], look, [(x0, 0), (x1, 0), (x1, sl), (x0, sl)])
    m.face([(x1, b[0], b[1] - .006), (x0, b[0], b[1] - .006), (x0, a[0], a[1] - .006), (x1, a[0], a[1] - .006)], look, [(x1, 0), (x0, 0), (x0, sl), (x1, sl)])
    v = .2
    m.face([(x0, b[0], b[1] - v), (x1, b[0], b[1] - v), (x1, *b), (x0, *b)], look, [(x0, -v), (x1, -v), (x1, 0), (x0, 0)])
    m.face([(x1, b[0] + .004, b[1] - v), (x0, b[0] + .004, b[1] - v), (x0, b[0] + .004, b[1]), (x1, b[0] + .004, b[1])], look, [(x1, -v), (x0, -v), (x0, 0), (x1, 0)])
    if op.full:
        for x in (x0 + .04, x1 - .04):
            m.tube([(x, 0, z - fall * .75), (x, b[0] + .03, b[1] - .02)], .012, ("frame", "steel grey"), n=4)


PIECES = {"over/awning": awning}
