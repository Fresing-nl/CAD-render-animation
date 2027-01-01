"""Common fittings for service openings on the two reach machines."""
from __future__ import annotations

from ..kit import rbox, tube
from ..machine_arm import turn
from ..modular import Values, first


def driver(at, degrees=0, hip=.51, cushion_width=None):
    """The cab library's compact driver's seat, bolted down at its normal setting."""
    from ..cab_inside import seats
    seat = next(m for m in seats.MODULES if m.id == "plain_seat_narrow")
    options = {f.id: first(f) for f in seat.fields}
    v = Values(seat, dict(hip_high=hip, back=.32, low_back=.31, foot=.24, hand=1, **options), "full")
    R = turn((0, 0, 1), degrees)
    # The short runner's release bail pivots just ahead of the carriage plate.
    parts = seats.front(v, cushion_width=cushion_width).parts
    return [p.moved(R, at + R[:, 0] * (.045 if p.node == "release" else 0), node="body") for p in parts]


def panel(x, y, z, width, height, side, scale=1, vent=False):
    """Pressed side skin with a return all round, liner, pull and quarter-turn latch. Local normal +Y."""
    t, d = .004 * scale, .016 * scale
    parts = []

    def strip(name, mat, w, depth, h, dx=0, dy=0, dz=0):
        parts.append(rbox(name, mat, (w, depth, h), (x + dx, y + side * dy, z + dz), min(t * .45, depth * .45), 1))

    for s in (-1, 1):
        strip("SIDE RETURN", "body", t, d, height, s * (width - t) / 2, -d / 2)
        strip("END RETURN", "body", width - 2*t, d, t, 0, -d / 2, s * (height - t) / 2)
    if vent:
        for s in (-1, 1):
            strip("VENT JAMB", "body", width * .12, t, height - 2*t, s * (width * .44 - t))
            strip("VENT RAIL", "body", width * .76 - 2*t, t, height * .21, 0, 0, s * (.395 * height - t))
            strip("INNER RAIL", "greypaint", width - 2*t, t, height * .18, 0, -d, s * (.39 * height))
        for i in range(10):
            a = (x, y, z + (i - 4.5) * height * .058)
            parts.append(rbox("LOUVRE", "blackpaint", (width * .76, t, .068 * height), r=t / 3, seg=1).moved(turn((1, 0, 0), 46 * side), a))
    else:
        strip("OUTER SKIN", "body", width - 2*t, t, height - 2*t)
        strip("INNER SKIN", "greypaint", width - 2*t, t, height - 2*t, 0, -d)
        strip("PRESSING", "greypaint", width * .72, t * 2, height * .56, 0, -d - t)
    h = z - height * .39
    strip("HANDLE RECESS", "dark", .111 * scale, t, .045 * scale, 0, t, h - z)
    strip("PULL", "plastic", .096 * scale, d, .012 * scale, 0, .7*d, h - z + .01*scale)
    a = x + width * .34
    parts.append(tube("LOCK", "zinc", [(a, y - side*d, h), (a, y + side*2*t, h)], .011*scale, 16))
    strip("LOCK CAM", "zinc", .013 * scale, t, .05 * scale, a-x, -d-t, h-z-.016*scale)
    return parts
