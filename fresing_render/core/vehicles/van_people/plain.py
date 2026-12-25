"""A row of seats (task 0887a, plain; 0887g makes them). On the floor: x = 0 its front end, y = 0 its middle, z = 0 the load floor."""
from __future__ import annotations

from ..chassis._kit import Bench
from ..parts import seat
from ..van_frame import Number, Thing


def row(v):
    b, n = Bench(v), int(v.seats or 3)
    for k in range(n):
        y = (k - (n - 1) / 2) * .46
        if v.near:
            b.add(*(p.moved(t=(-.32, y, .02)) for p in seat(w=.42, near=False)))
        else:
            b.block("SEAT", "cloth", (.45, .42, .45), (-.40, y, .22), .03, 1)
            b.block("SEAT", "cloth", (.12, .42, .60), (-.66, y, .70), .03, 1)
    return b.done()


MODULE = Thing("seats", "Row of seats", row, weight=2, where="floor", room=lambda v: .85, wide=lambda v: .46 * int(v.seats or 3), high=lambda v: 1.36, most=5, mass=lambda v: .025 * int(v.seats or 3),
               fields=(Number("seats", "Seats", 1, 3, 1, ""),), people=lambda v: int(v.seats or 3), close=False,
               needs=(("windows", "Seats behind the front row need windows"), ("-wall", "Seats behind the front row need a van without a wall behind the seats")))
