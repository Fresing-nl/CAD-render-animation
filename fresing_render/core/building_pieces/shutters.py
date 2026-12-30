"""Shutters (task 1018c): one leaf, x = 0 (its hinges) … w, its face to the street at y = -0.035, its back at y = 0. ``side`` 1:
the hinges are on the left, -1: on the right."""

from __future__ import annotations

LOOK = ("shutter", "{shutter}")
IRON = ("frame", "iron black")
T = .035


def _irons(op, w, h, side) -> None:
    if not op.full:
        return
    op.tag("hinge")
    a, b = (-.012, .17) if side > 0 else (w - .17, w + .012)
    for z in (h * .14, h * .86):
        op.shared.box(a, b, -T - .006, -T, z - .016, z + .016, IRON, skip="b")


def louvred(op, w, h, side=1) -> None:
    """Stiles and rails round slats that lean."""
    m = op.shared
    op.tag("shutter")
    if not op.full:
        m.box(0, w, -T, 0, 0, h, ("shutter", "louvres {shutter}"), skip="b", leaf=(w, h, 0.0))
        return
    s, r = min(.05, w * .15), .07
    for a, b in ((0, s), (w - s, w)):
        m.box(a, b, -T, 0, 0, h, LOOK)
    mid = h * .46
    for z0, z1 in ((0, r), (mid - r / 2, mid + r / 2), (h - r, h)):
        m.box(s, w - s, -T + .002, -.002, z0, z1, LOOK, skip="lr")
    for z0, z1 in ((r, mid - r / 2), (mid + r / 2, h - r)):
        n = max(2, round((z1 - z0) / .048))
        for k in range(n):
            z = z0 + (z1 - z0) * k / n
            dz = (z1 - z0) / n
            y0, y1 = -T + .004, -.006
            m.face([(s, y0, z), (w - s, y0, z), (w - s, y1, z + dz * 1.12), (s, y1, z + dz * 1.12)], LOOK)      # leans in upwards
            m.face([(w - s, y0, z), (s, y0, z), (s, y1, z + dz * 1.12), (w - s, y1, z + dz * 1.12)], LOOK)
            m.face([(s, y0, z), (w - s, y0, z), (w - s, y0, z + .008), (s, y0, z + .008)], LOOK)
    _irons(op, w, h, side)


def board(op, w, h, side=1) -> None:
    """Upright boards on two ledges."""
    m = op.shared
    op.tag("shutter")
    if not op.full:
        m.box(0, w, -T, 0, 0, h, ("shutter", "boards {shutter}"), skip="b", leaf=(w, h, 0.0))
        return
    n = max(2, round(w / .11))
    for k in range(n):
        m.box(w * k / n + .002, w * (k + 1) / n - .002, -T + .012, 0, 0, h, LOOK)
    for z in (h * .16, h * .84):
        m.box(.02, w - .02, -T, -T + .012, z - .05, z + .05, LOOK, skip="b")
    _irons(op, w, h, side)


def panel(op, w, h, side=1) -> None:
    """A frame with two fields."""
    m = op.shared
    op.tag("shutter")
    if not op.full:
        m.box(0, w, -T, 0, 0, h, ("shutter", "{shutter}"), skip="b", leaf=(w, h, 0.0))
        return
    s, r = min(.06, w * .16), .08
    for a, b in ((0, s), (w - s, w)):
        m.box(a, b, -T, 0, 0, h, LOOK)
    mid = h * .42
    for z0, z1 in ((0, r), (mid - r / 2, mid + r / 2), (h - r, h)):
        m.box(s, w - s, -T, 0, z0, z1, LOOK, skip="lr")
    for z0, z1 in ((r, mid - r / 2), (mid + r / 2, h - r)):
        m.box(s, w - s, -T + .014, -.008, z0, z1, LOOK, skip="lrud")
    _irons(op, w, h, side)


def roller(op, w, h, down) -> None:
    """A roller blind in the hole itself: its box under the head, the slats as far down as ``down``."""
    m = op.shared
    op.tag("shutter")
    look = ("frame", "plastic white")
    m.box(.01, w - .01, 0, .09, h - .16, h, look, skip="b")
    if down > .02:
        m.box(.02, w - .02, .03, .045, max(.02, h - .16 - (h - .16) * down), h - .16, ("door", "ribs plastic white"), skip="b", leaf=(w, h, 0.0))


PIECES = {"shutters/louvred": louvred, "shutters/board": board, "shutters/panel": panel, "shutters/roller": roller}
