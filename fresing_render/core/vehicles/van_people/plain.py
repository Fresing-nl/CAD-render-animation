"""A row of seats (task 0887a, plain; 0887g makes them). On the floor: x = 0 its front end, y = 0 its middle, z = 0 the load floor."""
from __future__ import annotations

from ..chassis._kit import Bench
from ..van_frame import Number, Thing
from ._seat import HIGH, seats

WIDE = .44                                                       # metres across for one


def high(v):
    return min(HIGH + .02, v.inside_high - .03)


def row(v):
    b, n = Bench(v), int(v.seats or 3)
    ys = [(k - (n - 1) / 2) * WIDE for k in range(n)]
    if v.near:
        b.add(*seats([-.32], ys, 0.0, high(v)))
    else:
        for y in ys:
            b.block("SEAT", "cloth", (.45, .40, .45), (-.40, y, .225), .03, 1)
            b.block("SEAT", "cloth", (.12, .40, .60), (-.62, y, .70), .03, 1)
    return b.done()


MODULE = Thing("seats", "Row of seats", row, weight=2, where="floor", room=lambda v: .85, wide=lambda v: WIDE * int(v.seats or 3), high=high, asks=("inside_high",), most=5, mass=lambda v: .025 * int(v.seats or 3),
               fields=(Number("seats", "Seats", 1, 3, 1, ""),), people=lambda v: int(v.seats or 3), close=False,
               needs=(("windows", "Seats behind the front row need windows"), ("-wall", "Seats behind the front row need a van without a wall behind the seats")))
