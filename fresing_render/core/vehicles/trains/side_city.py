"""What one sees on the sides of city trains up close (task 0905d2, round 2), after photographs: a bright sill with a lip at every door, hatches with hinges and grips, louvred vents, small print,
warning signs, marks on the doors, a tilting pane's joint and handle. ``A`` is the car's ``Side``, ``P`` its plan; x along the car, s up the skin."""
from __future__ import annotations

import numpy as np

from ..kit import rbox, revolve, tube
from ._side import box, union


def clear(P, x0, x1):
    """Nothing of a door between these."""
    return all(x1 < x - h - .03 or x0 > x + h + .03 for x, h in P.doors) and x0 > -P.L + .05 and x1 < P.L - .05


def bays(P, edge=.12):
    """From door to door: [(x0, x1)]."""
    q = [-P.L + edge, *sorted(k for x, h in P.doors for k in (x - h - edge, x + h + edge)), P.L - edge]
    return [(a, b) for a, b in zip(q[::2], q[1::2]) if b - a > .3]


def hatch(s, A, P, x0, z0, x1, z1, mat="body", hinges="low", grip=False):
    """A flap in the skin: the gap round it, two hinges, two locks or a bowl to pull at."""
    a, b = P.S.at_z(z0), P.S.at_z(z1)
    A.panel("HATCH GAP", "dark", box(x0 - .005, a - .005, x1 + .005, b + .005, .022), d=.0007, r=0)
    A.panel("SIDE HATCH", mat, box(x0, a, x1, b, .018), d=.0022, r=.003, deep=.003, zone=1)
    k = a if hinges == "low" else b
    for x in (x0 + .14 * (x1 - x0), x1 - .14 * (x1 - x0)):
        A.panel("HATCH HINGE", "zinc", box(x - .035, k - .012, x + .035, k + .012, .006), d=.008, r=.004, deep=.008)
        lock(s, P, x, z1 - .05 if hinges == "low" else z0 + .05)
    if grip:
        m = (x0 + x1) / 2
        A.panel("HATCH GRIP", "dark", box(m - .07, (a + b) / 2 - .018, m + .07, (a + b) / 2 + .018, .018), d=.0030, r=0)


def lock(s, P, x, z):
    y, zz = P.S.yz(P.S.at_z(z))
    s.both(revolve("SKIRT LOCK", "zinc", [(0, .007), (.012, .006), (.016, .0)], 12, "y").moved(t=(x, float(y), float(zz))))


def free(P, x, half, step=.06):
    """The place nearest to ``x`` where nothing of this width lies on a joint of the skirt."""
    for k in range(12):
        for q in (x + k * step, x - k * step):
            if all(abs(q - j) > half + .03 for j in getattr(P, "seams", ())) and clear(P, q - half, q + half):
                return q
    return x


def print_(A, P, x, z, wide=.16, rows=3, ink="dark"):
    """Small print: a few dark lines of uneven length, as one reads it from two metres."""
    for k in range(rows):
        s0 = P.S.at_z(z - .026 * k)
        w = wide * (1.0, .72, .86, .5)[k % 4]
        A.panel("SMALL PRINT", ink, box(x - wide / 2, s0, x - wide / 2 + w, s0 + .011), d=.0010, r=0)


def plate(A, P, x, z, mat="plate_white", wide=.12, tall=.08, mark=None):
    s0 = P.S.at_z(z)
    A.panel("SIDE PLATE", mat, box(x - wide / 2, s0 - tall / 2, x + wide / 2, s0 + tall / 2, .008), d=.0014, r=0)
    if mark:
        A.panel("SIDE PLATE MARK", mark, box(x - wide * .32, s0 - tall * .10, x + wide * .32, s0 + tall * .10), d=.0024, r=0)


def flash(A, P, x, z, size=.05):
    """High voltage: a yellow triangle with a dark mark."""
    from ..kit import cross
    s0 = P.S.at_z(z)
    A.panel("SIDE WARNING", "tap_yellow", cross([(x - size, s0 - size * .8), (x + size, s0 - size * .8), (x, s0 + size)]), d=.0014, r=0)
    A.panel("SIDE WARNING", "dark", cross([(x - size * .28, s0 - size * .5), (x + size * .28, s0 - size * .5), (x, s0 + size * .45)]), d=.0024, r=0)


def sill(s, A, P, z, mat="zinc", tall=.050, out=.022):
    """A bright bar along the floor's edge, open at the doors: there its lip stands further out, ribbed, with a yellow edge (the door's own step)."""
    a = P.S.at_z(z)
    c = box(-P.L + .02, a - tall / 2, P.L - .02, a + tall / 2)
    for x, h in P.doors:
        c = c - box(x - h - .035, a - 1, x + h + .035, a + 1)
    A.panel("SIDE SILL", mat, c, d=out, r=.007 if A.v.close else 0, deep=out + .004)
    if A.v.close:
        n = round(2 * P.L / 1.9)
        xs = [x for x in np.linspace(-P.L, P.L, n + 1)[1:-1] if clear(P, x - .05, x + .05)]                            # it comes in lengths, screwed on
        A.sheet("SILL JOINT", "dark", union([box(x - .004, a - tall * .36, x + .004, a + tall * .36) for x in xs]), d=out + .0008)
        at = [x for x in np.linspace(-P.L, P.L, 4 * n + 1)[1:-1] if clear(P, x - .05, x + .05) and all(abs(x - q) > .03 for q in xs)]
        A.sheet("SILL SCREW", "chassis", union([box(x - .007, a - .007, x + .007, a + .007, .0068, 3) for x in at]), d=out + .0010)
        for x, h in P.doors:
            for k in (1, -1):
                y = float(P.S.yz(a)[0])
                s.both(rbox("SILL END", "chassis", (.045, .05, tall + .02), (x + k * (h + .012), y + .010, z), .010, 1))


def leaves(s, A, P, v, first=.62):
    """On the doors: a round mark by the finger guard, a small sign in each pane, a sealed lock."""
    if not v.close:
        return
    z = P.door_z[0]
    deep = P.proud - ({"shell": .0385, "bench": .0475}.get(P.style, .0515) if v.full else .0135)         # on the pane, wherever that is
    for x, h in P.doors:
        for k in (1, -1) if 2 * h > 1.05 else (1,):
            c = x + k * h * .5 if 2 * h > 1.05 else x
            a = P.S.at_z(z + first + .62)
            A.panel("DOOR MARK", ("wear_blue", "tap_red")[k > 0], box(c - .032, a - .032, c + .032, a + .032, .031, 6), d=deep - .002, r=0)
            A.panel("DOOR MARK", "plate_white", box(c - .018, a - .005, c + .018, a + .005), d=deep - .001, r=0)
        a = P.S.at_z(z + .34)
        A.panel("DOOR LOCK", "zinc", box(x + h * .82 - .018, a - .018, x + h * .82 + .018, a + .018, .017, 5), d=P.proud - .012, r=.002, deep=.006)


def vent(s, A, P, x, z, wide=.34, tall=.13, round_=True):
    """An air vent in the side: a rim, a dark hollow, blades."""
    a = P.S.at_z(z)
    o = box(x - wide / 2, a - tall / 2, x + wide / 2, a + tall / 2, tall * .49 if round_ else .015, 6)
    A.panel("VENT RIM", "body", o, d=.006, r=.003, deep=.007, zone=1)
    i = box(x - wide / 2 + .016, a - tall / 2 + .016, x + wide / 2 - .016, a + tall / 2 - .016, (tall / 2 - .016) * .98 if round_ else .008, 6)
    A.panel("VENT FIELD", "dark", i, d=.0068, r=0)
    for k in np.linspace(-1, 1, 5)[1:-1] if tall < .2 else np.linspace(-1, 1, 9)[1:-1]:
        q = a + k * (tall / 2 - .016)
        A.panel("VENT BLADE", "greypaint", i ^ box(x - wide, q - .006, x + wide, q + .006), d=.012, r=0, deep=.006)


def tilting(s, A, P, v):
    """Panes whose upper part tilts inwards: its joint and the handle that shines through."""
    if not v.close or v.panes != "band":
        return
    for k, (a, b, _z0, z1, *_r) in enumerate(P.panes):
        if b - a < .8 or k % 2:
            continue
        q = P.S.at_z(z1 - .46)
        A.panel("TILT JOINT", "black", box(a + .06, q - .010, b - .06, q + .010), d=-.001, r=0, deep=.004)
        m = (a + b) / 2
        A.panel("TILT HANDLE", "zinc", box(m - .045, q + .016, m + .045, q + .034, .008), d=.0005, r=0, deep=.004)


def metro(s, A, P, v, tube_=False):
    if not v.near:
        return
    z = P.bed - .075
    sill(s, A, P, z, "zinc" if not tube_ else "stainless", .055 if not tube_ else .040, .026)
    if not v.close:
        return
    leaves(s, A, P, v)
    under = [P.bed + P.sill]
    for i, (a, b) in enumerate(bays(P, .10)):
        m, w = (a + b) / 2, b - a
        if tube_:                                                       # two oval vents under each pair of windows, the car's number stands between them
            if w > 1.4:
                for k in (1, -1):
                    vent(s, A, P, m + k * min(.62, w * .30), P.bed + .30)
        else:
            if w > 1.2 and i % 2 == 0:
                hatch(s, A, P, a + .16, P.bed + .10, a + .60, P.bed + .34)
            if w > 1.2 and i % 2:
                vent(s, A, P, b - .42, P.bed + .24, .44, .22, False)
        if b < P.L - .2:
            plate(A, P, b - .13, under[0] - .13, "plate_white", .09, .06, "tap_red")
        print_(A, P, a + .14, P.bed + .045, .15, 2)
    # ---- near each end: small print, a warning, the hook's mark
    for k in (1, -1):
        x = k * (P.L - .30)
        if clear(P, x - .15, x + .15):
            print_(A, P, x, P.bed + .57, .16, 3)
            flash(A, P, x, P.bed + .665, .042)
            plate(A, P, x, P.bed + .435, "tap_yellow", .13, .05, "dark")
    # ---- a red lamp that says a brake is on, an amber one that a door is open: in the middle, high
    for x, m in ((.10, "lens_amber"), (-.10, "lens_red")):
        q = P.S.at_z(P.S.gutter) - .11
        if clear(P, x - .1, x + .1):
            A.panel("SIDE LAMP", m, box(x - .030, q - .030, x + .030, q + .030, .029, 6), d=.012, r=.004, deep=.013)


def tram(s, A, P, v):
    if not v.near:
        return
    if not v.close:
        return
    if not P.old:
        leaves(s, A, P, v, .50)
    if P.old:
        for a, b, _z0, z1, *_r in P.panes:                                               # the upper third slides: a bright bar, two catches
            if b - a > .6:
                q = P.S.at_z(z1 - .26)
                A.panel("SLIDE BAR", "zinc", box(a + P.post + .015, q - .013, b - P.post - .015, q + .013), d=.004, r=0, deep=.010)
                for x in (a + .22, (a + b) / 2):
                    A.panel("SLIDE CATCH", "blackpaint", box(x, q + .035, x + .012, q + .11), d=.004, r=0, deep=.006)
        for a, b in bays(P, .10):
            if b - a > 1.0 and not any(a < q < b for q in P.wheels):
                hatch(s, A, P, a + .20, P.foot + .10, a + .72, P.foot + .36)
            print_(A, P, b - .16, P.bed + .30, .13, 3)
        for k in (1, -1):
            if clear(P, k * (P.L - .28) - .06, k * (P.L - .28) + .06):
                plate(A, P, k * (P.L - .28), P.bed + .42, "tap_yellow", .11, .045, "dark")
        return
    tilting(s, A, P, v)
    top = P.bed + P.sill
    for i, (a, b) in enumerate(bays(P, .08)):
        if b - a < .8:
            continue
        print_(A, P, free(P, a + .30, .08), top - .20, .14, 3)
        flash(A, P, free(P, b - .16, .04), top - .165, .036)
        if v.wheels != "open" or not any(a - .1 < q < b + .1 for q in P.wheels):
            # hinges along the skirt's upper joint, one more hatch with a grip
            q = P.S.at_z(top - .10)
            for x in np.arange(a + .30, b - .2, .74):
                A.panel("SKIRT HINGE", "zinc", box(x - .040, q - .014, x + .040, q + .010, .006), d=.008, r=.003, deep=.008)
            if b - a > 1.8:
                hatch(s, A, P, a + .42, P.foot + .13, a + .86, P.foot + .35, "body", "high", True)


def strap(s, x, y, z, r=.02):
    """A hook's eye under the sole bar."""
    s.both(tube("TOW EYE", "castiron", [(x + r * np.cos(t), y, z + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 11)[:-1]], .007, 6, closed=True))
