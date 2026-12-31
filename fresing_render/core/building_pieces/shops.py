"""Shop windows (task 1018c, cut out of ``windows.py`` for 1018m)."""

from __future__ import annotations

from .windows import FRAME, arched, around, glazing


def shop(op) -> None:
    """A shop window: a low solid foot, large panes, a rail for the upper lights; one that starts at the floor has doors in it."""
    if op.word("opens") == "leaf" or op.word("head", "flat") != "flat" and op.floor < 0.35:
        from .doors import door
        door(op)
        return
    around(op, flat_foot=op.floor < 0.35)
    foot = max(0.0, 0.45 - op.floor) if op.full or op.floor < 0.3 else 0.0
    foot = min(foot, op.h * 0.2)
    if foot > 0.05:
        op.tag("frame")
        op.shared.box(0, op.w, op.depth - .03, op.depth + .05, 0, foot, FRAME, skip="blrd")
        if op.full:
            n = max(1, int(op.word("leaves", 1)))
            for k in range(n):
                a, b = op.w * k / n + .08, op.w * (k + 1) / n - .08
                if b - a > .1 and foot > .25:
                    op.shared.box(a, b, op.depth - .042, op.depth - .03, .08, foot - .08, FRAME, skip="b")
    if op.head == "flat":
        glazing(op, z0=foot)
    else:
        arched(op, z0=foot)
    if op.word("over") not in ("none", "fanlight"):
        op.draw("over", op.word("over"))


PIECES = {"kind/shop": shop}
