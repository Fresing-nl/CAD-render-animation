"""Shutters (task 1018c): one leaf, x = 0 (its hinges) … w, its face to the street at y = -0.035, its back at y = 0. ``side`` 1:
the hinges are on the left, -1: on the right."""

from __future__ import annotations

LOOK = ("shutter", "{shutter}")
IRON = ("frame", "iron black")
T = .035


def _hardware(op, w, h, side, mount, board):
    m = op.shared
    hinge, free = (0., w) if side > 0 else (w, 0.)
    # Wall pintle runs behind the shutter edge. Two collars hold each strap.
    for z in (.14*h, .86*h):
        x = hinge-side*.009
        m.lathe([(.009, z-.048), (.01, z-.043), (.01, z-.02), (.008, z-.018),
                 (.011, z-.016), (.011, z+.019), (.008, z+.022), (.008, z+.028)],
                IRON, (x, -T-.003), caps=(True, True))
        end = hinge+.021*side if mount else x-.015*side
        y = mount[0]+.021*mount[1] if mount else .003
        m.tube([(x, -T-.008, z-.032), (x, -.014, z-.032), (end, y, z-.032)], .006, IRON, caps=(True, True))
        for d in (.024, min(.145, .55*w)):
            a = hinge+side*d
            m.tube([(a, -T-.006, z), (a, -T-.010, z)], .006, ("frame", "steel grey"), n=6, caps=(False, True))
            m.box(a-.003, a+.003, -T-.0105, -T-.010, z-.0007, z+.0007, IRON, skip="b")
    x = free-side*min(.025, .09*w)
    # The espagnolette turns in two guides, with its hooked grip at hand height.
    op.tag("handle")
    y = -T-.013
    m.lathe([(.006, .033), (.006, h-.033)], IRON, (x, y), n=8, caps=(True, True))
    for z in (.085, h-.085):
        m.box(x-.015, x+.015, y-.009, -T+.012 if board else -T, z-.012, z+.012, IRON, skip="b")
        m.tube([(x, y-.009, z), (x, y-.012, z)], .004, ("frame", "steel grey"), caps=(False, True))
    z = min(.43*h, .92)
    m.tube([(x, y, z), (x, y-.026, z), (x-side*.016, y-.036, z),
            (x-side*.084, y-.036, z), (x-side*.095, y-.024, z)], .006, IRON, caps=(True, True))
    if mount is None:
        return
    op.tag("hinge")
    # Low turn button, with a round toe in front of the bottom rail.
    a = free-side*min(.09, w*.26)
    reach = mount[0] + abs(a-hinge)*mount[1]
    m.tube([(a, reach, -.016), (a, -T-.016, -.016)], .006, IRON, caps=(True, True))
    m.lathe([(.008, -.025), (.012, -.016), (.009, .002), (.014, .047), (.006, .055)],
            IRON, (a, -T-.016), n=8, caps=(True, True))


def _irons(op, w, h, side, mount, board=False) -> None:
    if not op.full:
        return
    op.tag("hinge")
    a, b = (-.012, .17) if side > 0 else (w - .17, w + .012)
    for z in (h * .14, h * .86):
        op.shared.box(a, b, -T - .006, -T, z - .016, z + .016, IRON, skip="b")
    if op.close:
        _hardware(op, w, h, side, mount, board)
    else:
        # Keep a solid return from the strap into the jamb even if a large
        # house, or just its upper floor, has fallen back to full.
        x = 0 if side > 0 else w
        reach = mount[0] + .02*mount[1] if mount else .003
        u = x + (.02 if mount else -.026)*side
        for z in (.14*h, .86*h):
            op.shared.box(min(x,u), max(x,u), -T-.003, reach, z-.012, z+.012, IRON)


def louvred(op, w, h, side=1, mount=(.012, .04)) -> None:
    """Stiles and rails round slats that lean."""
    m = op.shared
    op.tag("shutter")
    if not op.full:
        m.box(0, w, -T, 0, 0, h, ("shutter", "louvres {shutter}"), skip="d", leaf=(w, h, 0.0))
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
            t, up = .007, dz * 1.1
            if op.close:
                pitch = (z1-z0)/(n+.1)
                z = z0+k*pitch
                up = 1.1*pitch-t
            P = ((y0, z), (y1, z + up), (y1, z + up + t), (y0, z + t))                                          # leans in upwards
            for (ya, za), (yb, zb) in zip(P, P[1:] + P[:1]):
                m.face([(s, ya, za), (s, yb, zb), (w - s, yb, zb), (w - s, ya, za)], LOOK)
    _irons(op, w, h, side, mount)


def board(op, w, h, side=1, mount=(.012, .04)) -> None:
    """Upright boards on two ledges."""
    m = op.shared
    op.tag("shutter")
    if not op.full:
        m.box(0, w, -T, 0, 0, h, ("shutter", "boards {shutter}"), skip="d", leaf=(w, h, 0.0))
        return
    n = max(2, round(w / .11))
    for k in range(n):
        m.box(w * k / n + .002, w * (k + 1) / n - .002, -T + .012, 0, 0, h, LOOK)
    for z in (h * .16, h * .84):
        m.box(.02, w - .02, -T, -T + .012, z - .05, z + .05, LOOK, skip="b")
    _irons(op, w, h, side, mount, board=True)


def panel(op, w, h, side=1, mount=(.012, .04)) -> None:
    """A frame with two fields."""
    m = op.shared
    op.tag("shutter")
    if not op.full:
        m.box(0, w, -T, 0, 0, h, ("shutter", "{shutter}"), skip="d", leaf=(w, h, 0.0))
        return
    s, r = min(.06, w * .16), .08
    for a, b in ((0, s), (w - s, w)):
        m.box(a, b, -T, 0, 0, h, LOOK)
    mid = h * .42
    for z0, z1 in ((0, r), (mid - r / 2, mid + r / 2), (h - r, h)):
        m.box(s, w - s, -T, 0, z0, z1, LOOK, skip="lr")
    for z0, z1 in ((r, mid - r / 2), (mid + r / 2, h - r)):
        m.box(s, w - s, -T + .014, -.008, z0, z1, LOOK, skip="lrud")
    _irons(op, w, h, side, mount)


def roller(op, w, h, down) -> None:
    """A roller blind in the hole itself: its box under the head, the slats as far down as ``down``."""
    m = op.shared
    op.tag("shutter")
    look = ("frame", "plastic white")
    m.box(.01, w - .01, 0, .09, h - .16, h, look, skip="b")
    if op.close:
        for x in (.018, w-.018):
            m.box(x-.014, x+.014, .02, .055, .004, h-.16, look, skip="u")
        if down > .02:
            foot = max(.022, (h-.16)*(1-down))
            count = max(1, round((h-.16-foot)/.04))
            step = (h-.16-foot)/count
            for i in range(count):
                z = foot+i*step
                m.box(.032, w-.032, .027, .045, z, z+step-.002, look, skip="lr")
                m.box(.032, w-.032, .031, .043, z+step-.002, z+step, ("frame", "steel grey"), skip="lrud")
            m.box(.032, w-.032, .023, .048, foot-.02, foot, ("frame", "aluminium grey"))
        return
    if down > .02:
        m.box(.02, w - .02, .03, .045, max(.02, h - .16 - (h - .16) * down), h - .16, ("door", "ribs plastic white"), skip="b", leaf=(w, h, 0.0))


PIECES = {"shutters/louvred": louvred, "shutters/board": board, "shutters/panel": panel, "shutters/roller": roller}
