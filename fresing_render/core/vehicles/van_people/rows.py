"""Seats in rows, and who sits in them (task 0887g).

``seats`` = one row of 1 – 3. ``minibus`` = rows from the front to the rear doors: as many as there is room for, an aisle where the van is wide enough, the
entrance free (a folding seat there), the last row right across. ``driver``, ``beside``, ``second`` = people in the seats the van itself brings.
On the floor: x = 0 its front end, y = 0 its middle, z = 0 the load floor.
"""
from __future__ import annotations

import math

from ...lamps import Lamp
from ..chassis._kit import Bench
from ..kit import rbox, tube
from ..parts import tagged
from ..spec import Field, Number, Option
from ..van_frame import Thing
from ._person import driving, sitting
from ._seat import BACK, CUSHION, FRONT, HIGH, STYLES, WIDE, folding, lower, one

DEEP = .78                                                       # one row
PITCH = .75                                                      # from row to row at least
FEET = .15                                                       # knees ahead of the first row's cushion
AISLE = .30
ENTRANCE = .78                                                   # what stays free behind the side door's front end
TOP = 1.92                                                       # as high as rails and lamps go: under a high roof they hang from the ceiling
HIP = -.10                                                       # someone's hips behind the seat's middle

STYLE = Field("style", "Seats", tuple(Option(i, n, w) for (i, n), w in zip(STYLES, (5, 3, 1, 2))))
WHO = Field("people", "People in it", (Option("none", "Nobody", 5), Option("half", "Half full", 2), Option("full", "Full", 2), Option("children", "Full of children", .3)))
NEEDS = (("windows", "Seats behind the front row need windows"), ("-wall", "Seats behind the front row need a van without a wall behind the seats"))


def head(v):
    """The head rests above the floor: lower under a low roof."""
    return HIGH - lower(v.inside_high - .05)


def someone(k, who) -> bool:
    """Does somebody sit on seat number k?"""
    return who in ("full", "children") or who == "half" and (k * 7 + k // 3) % 5 in (0, 2) or who == "half" and k == 1


def sat(b, v, k, x, y, low, who):
    """A person on the seat whose middle is at x, y."""
    if someone(k, who):
        b.add(*(p.moved(t=(x + HIP, y, CUSHION - low)) for p in sitting(k, "close" if v.close else "near", who == "children")))


# --------------------------------------------------------------------------------------------- one row
def number(v):
    return int(v.seats or 3)


def row(v):
    b, n, low = Bench(v), number(v), lower(v.inside_high - .05)
    if v.near:
        for k in range(n):
            y = ((n - 1) / 2 - k) * WIDE
            b.add(*(p.moved(t=(-FRONT, y, 0)) for p in one(v.style or "van", True, v.close, WIDE, low, 1 if k == 0 and v.style == "coach" else 0)))
            sat(b, v, k, -FRONT, y, low, v.people or "none")
    return b.done()


# --------------------------------------------------------------------------------------------- a minibus
def wide_one(v) -> bool:
    """Is there an aisle between two seats and one?"""
    return v.van_width >= 2.0


def width(v):
    return 3 * WIDE + (AISLE if wide_one(v) else 0)


def rows(v):
    return int(v.rows or 2)


def pitch(v):
    return float(v.pitch or PITCH)


def long(v):
    return FEET + DEEP - .03 + (rows(v) - 1) * pitch(v)


def plan(v) -> list:
    """The seats, front row first: [(x, y, kind)], kind = seat | wall (one leg, on the wall) | fold."""
    n, w, out = rows(v), width(v) / 2, []
    door = v.side_door in ("right", "both")
    a, b = -v.sill + .02, -v.sill - ENTRANCE                      # the entrance on the right: from x, to x
    for r in range(n):
        x = -FEET - FRONT - r * pitch(v)
        last = r == n - 1
        ys = [w - WIDE / 2, w - 1.5 * WIDE, -w + WIDE / 2]
        if last and wide_one(v) and n > 1:                        # right across: four where the aisle ends
            q = (2 * w - 4 * WIDE + .12) / 3
            ys = [w - .02 - (WIDE - .03) / 2 - k * (WIDE - .03 + max(0, q - .01)) for k in range(4)]
        for y in ys:
            shut = door and y < -.2 and x + FRONT > b and x + BACK < a
            if shut and wide_one(v):
                if not any(k == "fold" for _x, _y, k in out):
                    out.append((x, -w, "fold"))
            elif not shut:
                out.append((x, y, "seat" if last or abs(y) < w - WIDE else "wall"))
    return out


def seated(v) -> int:
    return len(plan(v))


def minibus(v):
    b, low, w = Bench(v), lower(v.inside_high - .05), width(v) / 2
    if not v.near:
        return b.done()
    st, who, got = v.style or "van", v.people or "none", plan(v)
    lv, tight = "close" if v.close else "near", wide_one(v) and rows(v) > 1
    end = min(x for x, _y, _k in got)
    for k, (x, y, kind) in enumerate(got):
        if kind == "fold":
            sits = who in ("full", "children")
            b.add(*(p.moved(t=(x, y, 0)) for p in folding(v.close, sits)))
            if sits:                                              # (it looks across the aisle)
                b.add(*(p.moved([[0, -1, 0], [1, 0, 0], [0, 0, 1]], (x, y + .16, CUSHION + .02)) for p in sitting(k, lv, who == "children")))
            continue
        s = 1 if y > 0 else -1
        narrow = tight and x == end
        aisle = 0 if not wide_one(v) or narrow else -1 if y > 0 and y < w - WIDE else 1 if y < 0 else 0
        b.add(*(p.moved(t=(x, y, 0)) for p in one(st, True, v.close, WIDE - (.03 if narrow else 0), low, aisle, True, "wall1" if s > 0 and kind == "wall" else "wall-1" if kind == "wall" else "floor")))
        sat(b, v, k, x, y, low, who)
    L, top = long(v), min(TOP, v.inside_high) - .06
    b.block("SALOON FLOOR", "floor_vinyl", (L, 2 * w, .008), (-L / 2, 0, .004), 0, 0)
    if wide_one(v):
        y = w - 2 * WIDE - AISLE / 2                              # the middle of the aisle
        if v.close:
            b.add(*(tube("GRAB POLE", "signal_yellow", [(-v.sill - ENTRANCE - .03, y - .17, .01), (-v.sill - ENTRANCE - .03, y - .17, top)], .0165, 12),))
        b.rail("GRAB RAIL", "alu", [(-.10, y + .10, top), (-L + .10, y + .10, top)], .015, 10 if v.close else 5)
        for x in (-.12, -L / 2, -L + .12):
            b.block("GRAB RAIL HOLDER", "black", (.03, .03, .07), (x, y + .10, top + .025), .005, 1 if v.close else 0)
    n = max(1, round(L / 1.6))
    for q in range(n):                                            # lamps under the ceiling, on from dusk
        x, name = -L * (q + .5) / n, f"inside_{q}"
        b.add(rbox("SALOON LAMP", "white_lamp", (.34, .11, .025), (x, -.02, top + .040), .008, 1),
              tagged(rbox("SALOON LAMP", "lamp_white", (.30, .08, .012), (x, -.02, top + .024), .004, 1), name, "face"))
        b.lamps.append(Lamp(name, "cab", (x, -.02, top + .012), (0.0, 0.0, -1.0), .30, .08, "inside"))
    return b.done()


# --------------------------------------------------------------------------------------------- people in the van's own seats
def driver(v):
    b = Bench(v)
    if v.near:
        b.add(*driving(int(v.look or 1), "close" if v.close else "near", (v.wheel_ahead, v.wheel_above, v.wheel_radius, v.wheel_lean)))
    return b.done()


def beside(v):
    b = Bench(v)
    if v.near:
        ys = v.beside[-1:] if (v.count or 1) < 2 else v.beside
        for k, y in enumerate(ys):
            b.add(*(p.moved(t=(-.02, y, -.005)) for p in sitting(int(v.look or 2) + 3 * k, "close" if v.close else "near")))
    return b.done()


def second(v):
    b = Bench(v)
    if v.near:
        ys = [y for k, y in enumerate(v.second) if k < (v.count or 3)]
        for k, y in enumerate(ys):
            b.add(*(p.moved(t=(0, y, 0)) for p in sitting(k + int(v.look or 0), "close" if v.close else "near")))
    return b.done()


LOOK = Number("look", "Who", 1, 12, 1, "", True)
MODULES = (
    Thing("seats", "Row of seats", row, weight=2, where="floor", above=True, room=lambda v: DEEP, wide=lambda v: WIDE * number(v), high=head, asks=("inside_high",), most=5,
          mass=lambda v: .025 * number(v), fields=(Number("seats", "Seats", 1, 3, 1, ""), STYLE, WHO), people=number, needs=NEEDS, kind="seating"),
    Thing("minibus", "Minibus seats", minibus, version=1, weight=1, where="floor", above=True, room=long, wide=width, high=lambda v: max(head(v), min(TOP, v.inside_high) - .01),
          asks=("inside_high", "van_width", "side_door", "sill"), most=1, grow="rows", likes=7, mass=lambda v: .022 * seated(v), people=seated, needs=NEEDS, kind="seating",
          fields=(Number("rows", "Rows", 1, 7, 1, ""), Number("pitch", "From row to row", PITCH, .95, .05), STYLE, WHO)),
    Thing("driver", "Driver", driver, weight=3, where="cab", mount="driver", slots=("driver",), asks=("wheel_ahead", "wheel_above", "wheel_lean", "wheel_radius"), fields=(LOOK,), mass=0.0),
    Thing("beside", "Someone beside the driver", beside, weight=1, where="cab", mount="driver", slots=("beside",), asks=("beside",), fields=(Number("count", "How many", 1, 2, 1, ""), LOOK), mass=.075),
    Thing("second", "People in the second row", second, weight=1, where="cab", mount="second", slots=("second",), asks=("second",), fields=(Number("count", "How many", 1, 3, 1, ""), LOOK), mass=lambda v: .075 * (v.count or 3)),
)
