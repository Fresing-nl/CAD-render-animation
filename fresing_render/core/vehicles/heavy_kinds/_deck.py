"""A whole carrier with a table (task 0889b): its wheel pairs, the table, thin ends with a low cab under them, engine and tank where there is room."""
from __future__ import annotations

from ._carrier import clear

PORCH = {"yard": 1.62, "works": 1.72}           # the thin end a cab hangs under
CAB = {"yard": (1.42, 1.10, 1.30), "works": (1.50, 1.15, 1.02)}          # under a low table he sits low
OVER = 1.32                                     # from the last line to the table's end


def deck(c, type_, got, xs, ys, W, cabs=(0, 0), over=(OVER, OVER), text="", boxes=True, beacons=1, grip=1):
    """Stands a table on lines at ``xs`` with pairs at ±``ys``; ``cabs`` = one under the front end, one under the rear -> (its front end, its rear end).
    ``boxes``: True = engine and tank between its wheels, "end" = under the thin end, beside the cab."""
    t, H = c.t, c.height
    look, r = got["look"], clear(type_)
    x0, x1 = xs[0] + over[0], xs[-1] - over[1]
    spots = tuple((round(x0 - x, 3), s * y) for x in xs for y in ys for s in (1, -1))
    c.put("table", "table", (x0, 0, H), long=x0 - x1, wide=W, edge=t.edge, pairs=spots, reach=r, deep=round(t.edge + .27, 3), look=look, corner=.35, nose=0, tail=0, grip=grip, beacons=beacons, text=text, seat=.40)
    porch, (cl, cw, ch) = PORCH[type_], CAB[type_]
    y = W / 2 - cw / 2 - .11
    ends = [x0, x1]
    for k, on in enumerate(cabs):
        if on:
            s, xe = (1, x0) if k == 0 else (-1, x1)
            c.put("porch", "small", (xe, 0, H), (s, s), long=porch, wide=W, edge=t.edge, look=look, cab=round(y, 3))
            c.put("cab_", "cab", (xe + s * (porch / 2), -s * y, H - .13 - ch), long=cl, wide=cw, high=ch, look=look, way=s, side=-s, hung=.05, step=round(H - .13 - ch, 1))
            ends[k] = xe + s * porch
            if boxes == "end":
                w = min(W - cw - .60, 2.4)
                c.put("power", "power", (xe + s * (porch / 2 - .02), s * (W / 2 - .12 - w / 2), H - .13), (1, s), what="engine" if k == 0 else "tank", long=porch - .24, wide=round(w, 2), high=ch, look=look)
    if boxes is True:
        power(c, type_, xs, ys, W, look, (x0, x1))
    c.takes(ends[1], ends[0], W / 2, H)
    return tuple(ends)


def power(c, type_, xs, ys, W, look, ends):
    """Engine and tank: on both sides in the widest space between two lines, else one behind the other between the long girders."""
    t, H, r = c.t, c.height, clear(type_)
    hi = t.low - t.edge - .20
    inner = ys[-1] - r - .05 - .26
    gaps = [(a - b, (a + b) / 2) for a, b in zip(xs, xs[1:])] or [(0, 0)]
    gap, xm = max(gaps)
    room = gap - 2 * r - .30
    if room >= 1.25:
        w = min(W / 2 - max(inner, 0) - .45, 1.9)
        for s, what in ((1, "engine"), (-1, "tank")):
            c.put("power", "power", (xm, s * (W / 2 - .22 - w / 2), H - t.edge - .02), (1, s), what=what, long=round(min(room, 3.2), 2), wide=round(w, 2), high=round(hi, 3), look=look)
    elif inner > .32:
        deep = t.edge + .29
        long = min(2.4, (ends[0] - ends[1]) / 2 - .5)
        for s, what in ((1, "engine"), (-1, "tank")):
            c.put("power", "power", ((ends[0] + ends[1]) / 2 + s * (long / 2 + .15), 0, H - deep), what=what, long=round(long, 2), wide=round(2 * inner - .10, 2), high=round(t.low - deep - .20, 3), look=look)


CABS = {"none": (0, 0), "one": (1, 0), "two": (1, 1)}
