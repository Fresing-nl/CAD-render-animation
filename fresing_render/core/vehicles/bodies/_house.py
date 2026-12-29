"""A closed box with walls that take doors, windows, hatches … on something else than a truck's own frame (task 0893c): today the swap body.

It is the box of ``_closed.py`` / ``_places.py`` without its bed, lifted and moved to where it belongs."""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from ..modular import renamed
from . import _places as S
from ._closed import FLOOR, SUB, Closed, front, roof


def _as_box(v, L, rear, tall):
    got = dict(length=L, bed=L, look="smooth", rear=rear, open="closed", height=tall, posts=0, skin="closed", places=v.places, close=v.close, near=v.near, level=v.level, split=v.split, pick=v.pick)
    return SimpleNamespace(**got)


def walls(v, lay, L, tall, wide=2.55, rear="double", front_shut=""):
    """Its walls for ``Body.walls``: ``L`` long, ``tall`` = from its floor to its roof's upper side."""
    from ..body_places import Wall
    got = S.walls(_as_box(v, L, rear, tall), SimpleNamespace(bed=L, beside_frame=lambda *a: (), puts=(), top=0.0, frame_z=lay.frame_z), tall + FLOOR - SUB, wide)
    if front_shut:
        got["front"] = Wall("front", wide, got["front"].high, closed=front_shut)
    return got


def house(s, v, d0, L, floor, tall, wide=2.55, rear="double", share=0.0):
    """Draws it into the bed ``s``: from ``d0`` backwards, its floor at ``floor``. -> what stands open."""
    q = _as_box(v, L, rear, tall)
    b = Closed(q, tall + FLOOR - SUB, wide)
    things = S.Things(b, q)
    front(b)
    S.cut_front(b, things)
    for side, name in ((1, "left"), (-1, "right")):
        with b.only(side):
            S.side_wall(b, "plain", things.holes(name))
    roof(b)
    S.cut_roof(b, things)
    S.rear_of(b, q, things, share > 0, "alu", hinges=4) if rear != "wall" else S.rear_of(b, q, things, False, "alu")
    b.box("BOX FLOOR", "plywood", (.03, L - .05), (-wide / 2 + .06, wide / 2 - .06), (FLOOR - .03, FLOOR), 0, seg=0)
    things.draw()
    m = b.finish(logo=-.0115)
    things.sticker(m)
    t = np.array([s.x(d0), 0, floor - FLOOR])
    new = renamed([p.name for p in s.m.lamps], [p.name for p in m.lamps])                 # (both have tape along the side)
    for p in m.parts:
        a, _, c = p.lamp.rpartition(":")
        if a:
            p.lamp = f"{new[a]}:{c}"
    s.m.parts += [p.moved(t=t) for p in m.parts]
    s.m.lamps += [replace(p, name=new[p.name], at=tuple(float(a + c) for a, c in zip(p.at, t))) for p in m.lamps]
    s.m.doors.update({n: replace(d, pivot=tuple(float(a + c) for a, c in zip(d.pivot, t))) for n, d in m.doors.items()})
    s.logo = [(k, x + t[0], z + t[2], w, h, y) for k, x, z, w, h, y in m.logo]
