"""Where everything inside a bus stands (task 0888e): called by ``bus_space.Layout.pieces`` with its ``put``. What each thing looks like: ``fittings.py``, ``people.py``."""
from __future__ import annotations

import random

from .people import DRIVER, SEATED, STANDING
from .seats import Y

FILLED = {"some": .25, "half": .55, "full": 1.0}


def style_of(kin) -> str:
    return next((w for w in ("old", "coach", "regional") if w in kin), "city")


def fill(lay, put, shape) -> None:
    L, d, s = lay.level, -lay.s, lay.s
    style = style_of(lay.bus.kin)
    top = round((L.upper - .06 if L.upper else L.edge) - .004, 4)     # the lower deck's ceiling

    def under(z):                                                     # the ceiling above a floor
        return round((L.edge - .004 if L.upper and z >= L.upper - .01 else top) - z, 3)

    def add(i, x, side=1, n=None, z=None, kind="inside", way=1, y=0.0, at_z=0.0, **more):
        z = lay.floor_at(x) if z is None else z
        put(shape[i], {"floor_z": round(z, 4), "ceiling": under(z), "style": style, **more}, (x, y, at_z), side, lay.body_at(x) if n is None else n, kind, way=way)

    if L.upper:                                                       # the upper deck's own ceiling
        for n, b in enumerate(lay.bodies):
            lay.in_sections(b.x0, b.x1, lambda x, long: add("aisle", x, 1, n, L.upper, length=long))                # noqa: B023
    for x, z0, z1 in ((lay.x_cab, L.driver, L.floor), (lay.x_step if L.floor_rear else None, L.floor, L.floor_rear)):
        if x is not None and z1 - z0 > .02:
            many = max(1, -int(-((z1 - z0) / .25 - 1e-6) // 1))
            long = .28 * max(1, many - 1)
            add("step", x + long, 1, None, z0, length=round(long, 3), rise=round(z1 - z0, 4))
    front = next((g for g in lay.gaps if g.slot == "front"), None)
    if style in ("coach", "regional", "city") and not L.upper:
        add("screens", lay.driver_x - (.55 if style == "coach" else 1.85), 1, 0)
    # ---- doors: poles at their edges, panes before the seats, a card reader
    for g in lay.gaps if style != "coach" else ():
        z = lay.floor_at(g.x1 + .01)
        at = (g.x1 - .04,) if g is front else (g.x0 + .04, g.x1 - .04)
        for k, x in enumerate(at):
            if x < lay.bodies[g.body].x1 + .20:
                continue
            add("shield", x, s, g.body, z, half=round(lay.bus.width / 2, 4))
            add("pole", x, s, g.body, z, y=s * .335, what="reader" if style != "old" and (g is front or k == 0) else "button" if style != "old" else "bare")
    # ---- rows: a pole at every third seat, a footrest before a bench on a wheel's box
    if style != "coach":
        seen = {1: 0, -1: 0}
        for r in (r for r in lay.rows if r.way == 1 and r.stand >= 0 and not r.thing and not r.deck):
            seen[r.side] += 1
            if seen[r.side] % 3 == (1 if r.side == d else 2):
                add("pole", r.x - .748, r.side, r.body, r.z, y=r.side * .322, what="button" if style != "old" else "bare")
    for r in lay.rows:
        if r.stand < 0:
            x = r.x + r.way * .16
            z = lay.floor_at(x - r.way * .1)
            if r.z - z > .02:
                add("podium", x, r.side, r.body, z, way=r.way, length=.298, rise=round(r.z - z, 4))
    # ---- racks and curtains
    if style in ("coach", "regional") and not L.upper and L.ceiling >= 1.95:
        for side in (1, -1):
            for n, b in enumerate(lay.bodies):
                a = min(b.x0, (front.x1 if side == s and front else lay.driver_x - 1.6) - .06)
                cuts = [g for g in lay.gaps if g.body == n and side == s and g is not front] if style == "regional" else []
                for g in cuts:
                    lay.in_sections(a, g.x0 + .06, lambda x, long: add("rack", x, side, n, length=long)) if a - g.x0 > .5 else None                # noqa: B023
                    a = g.x1 - .06
                end = b.x1 + .06
                for x in (lay.x_step,) if lay.x_step is not None and a > lay.x_step > end else ():
                    lay.in_sections(a, x, lambda x, long: add("rack", x, side, n, length=long)) if a - x > .5 else None                # noqa: B023
                    a = x
                lay.in_sections(a, end, lambda x, long: add("rack", x, side, n, length=long)) if a - end > .5 else None                # noqa: B023
    if "curtains" in lay.f and lay.one("curtains") == "open":
        for c in lay.cells:
            if c.what == "window" and c.more.get("pane") != "closed" and c.x0 - c.x1 > .5:
                add("curtain", c.x0, c.side, c.body, half=round(lay.bus.width / 2, 4), length=round(c.x0 - c.x1, 4), glass=c.more["glass"])
    people(lay, add, style, front)


def people(lay, add, style, front) -> None:
    """Who is in it: the driver, then so many of the seats, the same ones for the same bus; in a full bus people stand as well."""
    how, L = lay.one("people"), lay.level
    if how == "none":
        return
    add("person", lay.driver_x, -lay.s, 0, L.driver, "person", y=-lay.s * .72, at_z=L.driver, who=DRIVER)
    if how == "driver":
        return
    part, dice, last = FILLED[how], random.Random(f"{lay.bus.id} people"), []
    for r in lay.rows:
        for y in Y:
            here, who = dice.random() < part, dice.choice([q for q in range(SEATED) if q not in last])
            if here:
                last = [*last[-2:], who]                              # nobody sits beside his double
                add("person", r.x, r.side, r.body, r.z, "person", way=r.way, y=r.side * y, at_z=r.z, who=who)
    if how != "full" or style == "coach" or not L.standing or L.upper:
        return
    stops = [q for q in (lay.x_step, lay.x_cab) if q is not None]
    x, k, left = (front.x1 if front else lay.driver_x) - 1.0, 0, min(lay.standing, 16)
    while x > lay.bodies[-1].x1 + 1.6 and k < left:
        n = lay.body_at(x)
        b = lay.bodies[n]
        if b.x0 - .3 > x > b.x1 + .3 and all(abs(x - q) > .5 for q in stops):
            side = 1 if k % 2 else -1
            z = lay.floor_at(x)
            add("person", x, side, n, z, "person", way=1 if k % 3 else -1, y=side * .06, at_z=z, who=10 + k % STANDING)
            k += 1
        x -= .78
