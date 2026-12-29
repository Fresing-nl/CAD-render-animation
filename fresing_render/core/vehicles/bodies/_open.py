"""What the open and tipping bodies are built from (task 0883h, no Blender): subframe, bed, walls, posts, rams, brackets.

``Bed`` = one body being made, on ``trailer_parts.Semi``: places are counted **from the body's front wall to the rear** (``d``), z from the
truck frame's upper edge, y to the left. ``Bed.close`` = Close-up, ``Bed.near`` = Close-up and Normal. Each thing that is a separate piece on
the real one is a separate piece here, with a gap or a step to its neighbour (tasks/0885, the depth rule).
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import FRONT, bar, circle, plate, rbox, revolve
from ..kit import Door
from ..parts import opened
from ..spec import Field, Number, Option
from ..trailer_parts import Semi
from ..truck_frame import Floor

SUB = .12                                   # the body's own frame on the truck's
RAIL = .395                                 # the truck's rails: their middle
HALF = 1.275                                # half of 2.55 m


class Bed(Semi):
    def __init__(self, v, frame="chassis"):
        super().__init__(0.0, v.near, frame)
        self.v, self.close, self.L, self.zone, self.logo = v, v.close, v.length, 1, []

    def box(self, name, mat, d, y, z, r=.006, seg=1, both=False, node="body", zone=None):
        s = (abs(d[1] - d[0]), abs(y[1] - y[0]), abs(z[1] - z[0]))
        seg = 0 if r < (.003 if self.close else .0105) else seg                     # an edge nobody sees costs 96 triangles
        self.add(rbox(name, mat, s, (self.x((d[0] + d[1]) / 2), (y[0] + y[1]) / 2, (z[0] + z[1]) / 2), r, seg, node), both=both, zone=zone)

    def end_plate(self, name, mat, outline, d, bevel=0.0, node="body", holes=()):
        """A plate seen from the front: its outline (y, z), from ``d[0]`` to ``d[1]``."""
        self.add(plate(name, mat, outline, FRONT, self.x(max(d)), self.x(min(d)), bevel, node, holes))

    def bolts(self, places, look="y", r=.013, high=.011, both=True, node="body"):
        """Six-sided heads at (d, y, z), only at Close-up. ``look``: the axis they point along, "-x" = to the rear."""
        if not self.close:
            return
        one = revolve("BOLT", "galv", [(0, high), (r, high), (r, -.002)], 6, look[-1], 20)
        if look == "-x":
            one = one.moved(np.diag([-1., -1., 1.]))
        for d, y, z in places:
            self.add(one.moved(t=(self.x(d), y, z), node=node), both=both)

    def pin(self, name, d, y, z, r=.03, mat="steel", node="body", both=False):
        """A pin across the truck, from ``y[0]`` to ``y[1]``."""
        self.tube(name, mat, [(d, y[0], z), (d, y[1], z)], r, 14 if self.close else 8, node=node, both=both)

    def turned(self, since, about, at, deg):
        """Turn what was added since part number ``since``: about "y" (tips up what lies ahead of ``at`` = (d, z)) or "x" (at = (y, z), + lifts
        the left side)."""
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        R = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) if about == "y" else np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        p = np.array([self.x(at[0]), 0, at[1]]) if about == "y" else np.array([0, at[0], at[1]])
        self.m.parts[since:] = [q.moved(R, p - R @ p) for q in self.m.parts[since:]]

    def lighter(self, most=880):
        """The light level: what shows least from its largest side goes first, always on both sides at once; lamps stay."""
        def shows(p):
            a, b, c = np.sort(np.ptp(p.V, axis=0))
            return round(float(b * c), 4)
        left = sum(len(p.T) for p in self.m.parts)
        for much in sorted({shows(p) for p in self.m.parts if not p.lamp}):
            if left <= most:
                break
            gone = [p for p in self.m.parts if not p.lamp and shows(p) == much]
            left -= sum(len(p.T) for p in gone)
            out = {id(p) for p in gone}
            self.m.parts = [p for p in self.m.parts if id(p) not in out]

    @property
    def count(self) -> int:
        return len(self.m.parts)

    def finish(self, boxes, shares=None, far=()):
        """``boxes`` = the far shape's blocks [(d0, d1, y half, z0, z1)]."""
        if not self.near:
            self.lighter()
        m = self.done(boxes, shares=shares, far=opened(list(far), self.m.doors, shares or {}))
        m.logo = self.logo
        return m


def mark(s: Bed, L, y, z, first=.45):
    """Amber side markers, at most 3 m apart (R48 6.18)."""
    n = max(2, math.ceil((L - 2 * first) / 2.9) + 1)
    s.markers([float(d) for d in np.linspace(first, L - first, n)], z, y, (.11, .016, .036))


# --------------------------------------------------------------------------------------------- frames and floors
def subframe(s: Bed, d0, d1, h=SUB, step=1.05, mat="chassis"):
    """Two channel beams on the truck's rails, cross members between, and the brackets that hold them on it."""
    zone, s.zone = s.zone, 0
    s.box("SUBFRAME", mat, (d0, d1), (RAIL - .035, RAIL + .035), (.006, h), .006, both=True)
    if s.near:
        for d in np.linspace(d0 + .08, d1 - .08, max(2, round((d1 - d0) / 1.1))):
            s.box("SUBFRAME MEMBER", mat, (d - .035, d + .035), (-RAIL + .036, RAIL - .036), (.02, h - .012), .004)
        for d in np.linspace(d0 + .35, d1 - .45, max(2, round((d1 - d0) / step))):
            y = RAIL + .038
            s.box("BODY BRACKET", mat, (d - .07, d + .07), (y, y + .010), (-.17, h - .02), .003, both=True)
            s.box("BODY BRACKET EAR", mat, (d - .07, d + .07), (y + .010, y + .060), (.012, .022), 0, both=True)
            s.bolts([(d + a, y + .010, z) for a in (-.045, .045) for z in (-.14, -.07, h - .05)])
    s.zone = zone


def bearers(s: Bed, d0, d1, w, z0, z1, step=.52, mat="chassis", node="body"):
    """Beams across under the floor: channels, open to the rear."""
    n = max(2, round((d1 - d0) / (step if s.near else step * 3.2)) + 1)
    for d in np.linspace(d0, d1, n):
        if s.close:
            C = [(-.03, z0), (.03, z0), (.03, z0 + .008), (-.022, z0 + .008), (-.022, z1 - .008), (.03, z1 - .008), (.03, z1), (-.03, z1)]
            s.side_plate("CROSS BEARER", mat, [(d + a, z) for a, z in C], (-w / 2, w / 2), both=False, node=node)
        else:
            s.box("CROSS BEARER", mat, (d - .03, d + .03), (-w / 2, w / 2), (z0, z1), 0, node=node)


def boards(s: Bed, name, mat, d0, d1, w, z0, z1, n=11, node="body", gap=.004):
    """A floor of planks lying along."""
    n = n if s.close else max(3, n // 2) if s.near else 1
    for k in range(n):
        a, b = -w / 2 + w * k / n, -w / 2 + w * (k + 1) / n
        s.box(name, mat, (d0, d1), (a + gap / 2, b - gap / 2), (z0, z1), .004 if s.close else 0, node=node)


def bed(s: Bed, d0, d1, w, top, rail="chassis", floor="plywood", tall=.17, rings=True, step=.52, track=False):
    """A flat bed: subframe, bearers, planks and the edge beam round it. ``top`` = the floor's upper side, ``rings`` = how many per side (True = as many as
    its length gives), ``track`` = a lashing rail along each edge."""
    subframe(s, d0 + .06, d1 - .06)
    h = w / 2
    t = top - .030
    bearers(s, d0 + .12, d1 - .12, w - .11, SUB, t - .001, step)
    boards(s, "BED FLOOR", floor, d0 + .05, d1 - .05, w - .11, t, top)
    s.box("BED EDGE", rail, (d0, d1), (h - .052, h - .008), (top - tall, top + .012), .010, both=True)
    s.box("BED EDGE LIP", rail, (d0 + .002, d1 - .002), (h - .012, h), (top - .030, top + .016), .006, both=True)       # stands out: rain runs off, straps hook under
    s.box("BED EDGE FOOT", rail, (d0 + .002, d1 - .002), (h - .012, h), (top - tall - .002, top - tall + .020), .004, both=True)
    s.box("BED END", rail, (d1 - .05, d1), (-h + .053, h - .053), (top - tall, top + .012), .010)
    s.box("BED END", rail, (d0, d0 + .05), (-h + .053, h - .053), (top - tall, top + .012), .010)
    if track:                                                                       # a rail with holes along each edge: a hook every 10 cm
        s.box("LASHING RAIL", "galv", (d0 + .10, d1 - .10), (h - .105, h - .057), (top + .001, top + .007), 0, both=True)
        for d in np.arange(d0 + .16, d1 - .14, .10 if s.close else .30) if s.near else ():
            s.box("LASHING RAIL HOLE", "dark", (d - .016, d + .016), (h - .097, h - .065), (top + .0071, top + .0078), 0, both=True)
    if rings and s.near:
        for d in ring_places(d1 - d0, rings):
            d += d0
            s.box("LASHING PLATE", "galv", (d - .045, d + .045), (h - .016, h - .002), (top - .125, top - .045), .004, both=True)
            s.tube("LASHING RING", "steel", [(d - .030, h - .001, top - .07), (d - .034, h + .003, top - .125), (d, h + .004, top - .145), (d + .034, h + .003, top - .125), (d + .030, h - .001, top - .07)], .006, 6 if s.close else 4, both=True)
            s.bolts([(d + a, h - .004, top - .057) for a in (-.032, .032)], r=.008, high=.006)
    mark(s, d1, h - .004, top - .108)
    tape(s, d0 + .1, d1 - .1, h, top)


def tape(s: Bed, d0, d1, h, top):
    s.tape(d0, d1, top - .006, h + .001)


def headboard(s: Bed, w, floor, high, style="boards", d=0.0, mat="alu", post="chassis"):
    """The wall behind the cab that holds the load: "boards" planks between posts, "mesh" bars in a frame, "low" a bar."""
    h = w / 2
    top = floor + high
    for y in (h - .045, .43):
        s.box("HEADBOARD POST", post, (d + .004, d + .084), (y - .045, y + .045), (floor - .10, top), .010, 2 if s.close else 1, both=True)
        if s.near:
            s.box("HEADBOARD CAP", "black", (d - .002, d + .090), (y - .049, y + .049), (top, top + .012), .005, both=True)
            s.side_plate("HEADBOARD GUSSET", post, [(d + .084, floor), (d + .20, floor), (d + .084, floor + .26)], (y - .006, y + .006))
    if style == "mesh":
        s.box("HEADBOARD RAIL", post, (d + .018, d + .070), (-h + .09, h - .09), (top - .07, top - .01), .008)
        s.box("HEADBOARD RAIL", post, (d + .018, d + .070), (-h + .09, h - .09), (floor + .30, floor + .36), .008)
        boards_up(s, "HEADBOARD", mat, h, floor + .02, floor + .30, d + .030, 2)
        for y in np.arange(-h + .16, h - .12, .10 if s.near else .4):
            s.tube("HEADBOARD BAR", post, [(d + .044, float(y), floor + .35), (d + .044, float(y), top - .06)], .009, 8 if s.close else 4)
        if s.near:
            for z in np.arange(floor + .50, top - .12, .20):
                s.tube("HEADBOARD BAR", post, [(d + .060, -h + .09, float(z)), (d + .060, h - .09, float(z))], .009, 8 if s.close else 4)
    else:
        boards_up(s, "HEADBOARD", mat, h, floor + .02, top - .02, d + .030, max(1, round(high / .21)))
    if s.near and high > .7:                                                      # a rest for the straps, hooks and a step
        s.box("STRAP RAIL", "galv", (d - .012, d + .004), (-.38, .38), (floor + high * .62, floor + high * .62 + .05), .004)
        for y in np.linspace(-.32, .32, 6 if s.close else 3):
            s.box("STRAP HOOK", "galv", (d - .030, d - .010), (y - .012, y + .012), (floor + high * .62 - .03, floor + high * .62 + .01), .003)


def boards_up(s: Bed, name, mat, h, z0, z1, d, n):
    """Planks one above the other across the bed, a groove between them."""
    n = n if s.near else 1
    for k in range(n):
        a, b = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        s.box(name, mat, (d, d + .028), (-h + .092, h - .092), (a + .003, b - .003), .008)


# --------------------------------------------------------------------------------------------- sides
def side_panel(s: Bed, d0, d1, y, z0, high, mat="alu", node="body", latches=True, side=1):
    """One drop side of hollow planks: closed it stands on the bed's edge, its hinges below and its latches at both ends."""
    n = max(1, round(high / .20)) if s.near else 1
    f = lambda a, b: (side * a, side * b)                                         # noqa: E731
    for k in range(n):
        a, b = z0 + high * k / n, z0 + high * (k + 1) / n
        s.box("DROP SIDE", mat, (d0, d1), f(y - .032, y - .004), (a + .0025, b - .0025), .007, node=node)
    if s.near:
        s.box("DROP SIDE RIM", mat, (d0 - .002, d1 + .002), f(y - .036, y + .001), (z0 + high - .032, z0 + high + .004), .009, 2 if s.close else 1, node=node)
        for d in (d0 + .012, d1 - .012):
            s.box("DROP SIDE END", mat, (d - .014, d + .014), f(y - .036, y + .000), (z0 + .004, z0 + high - .004), .005, node=node)
        for d in np.linspace(d0 + .28, d1 - .28, max(2, round((d1 - d0) / .75))):
            s.box("DROP HINGE", "galv", (d - .030, d + .030), f(y - .006, y + .010), (z0 - .055, z0 + .13), .004, node=node)
            s.tube("DROP HINGE PIN", "steel", [(d - .045, side * (y + .008), z0 - .012), (d + .045, side * (y + .008), z0 - .012)], .011, 8 if s.close else 5)
            s.bolts([(d, side * (y + .010), z0 + q) for q in (.05, .10)] if side > 0 else (), r=.008, high=.006, both=False, node=node)
        if latches:
            for d, k in ((d0 + .07, 1), (d1 - .07, -1)):
                z = z0 + high - .11
                s.box("DROP LATCH", "galv", (d - .035, d + .035), f(y - .002, y + .014), (z - .055, z + .055), .005, node=node)
                s.box("DROP LATCH LEVER", "steel", (d - .012, d + .012), f(y + .012, y + .028), (z - .10, z + .03), .005, node=node)


def stake(s: Bed, d, y, z0, z1, mat="chassis", w=.08, t=.06, node="body"):
    """An upright that can be pulled out of its pocket: the pocket stands outside the edge beam's face."""
    a = abs(y)
    k = 1 if y > 0 else -1
    s.box("STAKE", mat, (d - w / 2, d + w / 2), (k * (a - t), k * a), (z0 - .10, z1), .010, 2 if s.close else 1, node=node)
    if s.near:
        s.box("STAKE CAP", "black", (d - w / 2 - .003, d + w / 2 + .003), (k * (a - t - .003), k * (a + .003)), (z1, z1 + .012), .004, node=node)
        s.box("STAKE POCKET", "galv", (d - w / 2 - .012, d + w / 2 + .012), (k * (a - t - .012), k * (a - t - .002)), (z0 - .10, z0 + .06), .003, node=node)


# --------------------------------------------------------------------------------------------- hydraulics
def ram(s: Bed, a, b, r=.075, stages=1, share=.5, mat="chassis", y=0.0, node="body", both=False, bend=0.0):
    """A cylinder between two points (d, z) at ``y``: barrel for ``share`` of its length, then bright rods, each thinner; eyes and pins on both
    ends. ``bend`` = how far its head stands beside (y)."""
    p, q = np.array([a[0], y, a[1]], float), np.array([b[0], y + bend, b[1]], float)
    n = 24 if s.close else 14 if s.near else 6
    u = q - p
    u /= max(1e-9, np.linalg.norm(u))
    at = lambda f: tuple((p + (q - p) * f).tolist())                               # noqa: E731
    s.tube("RAM", mat, [at(0), at(share)], r, n, both=both, node=node)
    if s.near:
        s.tube("RAM HEAD", mat, [at(share - .03 / max(.3, np.linalg.norm(q - p))), at(share + .012 / max(.3, np.linalg.norm(q - p)))], r * 1.12, n, both=both, node=node)
    for k in range(stages):
        f0, f1 = share + (1 - share) * k / stages, share + (1 - share) * (k + 1) / stages
        s.tube("RAM ROD", "chrome", [at(f0), at(f1)], r * (.80 - .42 * (k + 1) / (stages + 1)) if stages > 1 else r * .58, n, both=both, node=node)
    if s.near:
        for c in (p, q):
            s.tube("RAM PIN", "steel", [(c[0], c[1] - r * 1.35, c[2]), (c[0], c[1] + r * 1.35, c[2])], r * .42, 12 if s.close else 7, both=both, node=node)
    if s.close:                                                                    # two hoses to the barrel
        for f in (.08, share - .06):
            m = p + (q - p) * f
            s.tube("RAM HOSE", "black", [m + [0, 0, r * .9], m + [.02, .03, r + .05], m + [.10, .06, r + .02], m + [.16, .07, -.02]], .011, 8, spline=3, both=both, node=node)


def tipped(p, hinge, deg):
    """Where a point (d, z) is when what lies ahead of the hinge is lifted by ``deg``."""
    a, d, z = math.radians(deg), p[0] - hinge[0], p[1] - hinge[1]
    return hinge[0] + d * math.cos(a) + z * math.sin(a), hinge[1] - d * math.sin(a) + z * math.cos(a)


def hinge(s: Bed, d, z, y=.52, low=.0):
    """The rear tipping bearing: two blocks on the subframe, a shaft through them."""
    s.pin("TIP SHAFT", d, (-y - .10, y + .10), z, .036)
    s.side_plate("TIP BLOCK", "chassis", [(d - .16, low), (d + .16, low), (d + .055, z + .055), (d - .055, z + .055)], (y - .022, y + .022))
    s.side_plate("TIP BLOCK", "chassis", [(d - .13, low), (d + .13, low), (d + .055, z + .050), (d - .055, z + .050)], (y - .13, y - .10))
    if s.near:
        s.add(revolve("TIP SHAFT CAP", "steel", [(0, .012), (.055, .012), (.055, 0)], 16, "y").moved(t=(s.x(d), y + .10, z)), both=True)


def ladder(s: Bed, d, y, z0, z1, w=.34, node="body", mat="galv"):
    """Rungs on the front or the rear wall, ``d`` = the wall's face, standing off it by 8 cm (to the front when ``w`` < 0)."""
    k, w = (-1 if w < 0 else 1), abs(w)
    for q in (-w / 2, w / 2):
        s.tube("LADDER", mat, [(d + k * .08, y + q, z0), (d + k * .08, y + q, z1)], .013, 8 if s.close else 4, node=node)
    for z in np.arange(z0 + .08, z1, .28):
        s.tube("LADDER RUNG", mat, [(d + k * .08, y - w / 2, float(z)), (d + k * .08, y + w / 2, float(z))], .012, 8 if s.close else 4, node=node)


def outriggers(s: Bed, d, down, ground, y=.47):
    """Two rear props with rollers, on the frame's end: up, or on the road (``ground`` = its z). Narrow: what hangs on the frame's sides begins at y .56."""
    z1 = ground if down else ground + .42
    s.box("PROP BEAM", "chassis", (d - .10, d + .02), (-y - .08, y + .08), (-.10, .10), .010)
    s.box("PROP", "chassis", (d - .10, d + .02), (y - .07, y + .07), (-.52, .12), .012, both=True)
    s.box("PROP INNER", "galv", (d - .085, d + .005), (y - .052, y + .052), (z1 + .06, -.45), .006, both=True)
    s.add(revolve("PROP ROLLER", "steel", [(0, -.13), (.065, -.13), (.07, -.12), (.07, .12), (.065, .13), (0, .13)], 20 if s.close else 10).moved(t=(s.x(d - .04), y, z1 + .07)), both=True)


def rim_tube(s: Bed, name, mat, pts, r=.03, node="body", closed=False, n=None):
    """A bent bar along points (d, y, z)."""
    s.add(bar(name, mat, [(s.x(d), y, z) for d, y, z in pts], circle(0, 0, r, n or (12 if s.close else 6)), (0, 0, 1.0), node, closed))


def grounded(v) -> float:
    """The road's z in the body's coordinates."""
    return -v.frame_z


def strong(length, step=1.0, y=RAIL):
    """The strongest places of a bed: over the truck's two rails, at its bearers -> ((x, y), …)."""
    n = max(2, int(length / step))
    return tuple((round(-float(d), 3), k * y) for d in np.linspace(.5, length - .5, n) for k in (1, -1))


def leaves(s: Bed, since, names, d, hinge_y, stem="body_door", far=255.0):
    """The rear doors among the parts added since ``since`` become two leaves that turn on upright hinges at ``hinge_y``."""
    for k, side in (("l", 1), ("r", -1)):
        n = f"{stem}_{k}"
        for p in s.m.parts[since:]:
            if p.name in names and p.V[:, 1].mean() * side > 0:
                p.node = n
        s.m.doors[n] = Door((s.x(d), side * hinge_y, 0.0), "z", far * -side)


def arms(s: Bed, L, z=.035, y=1.13, first=.6):
    """Amber side markers on short arms from the frame: for bodies that move."""
    n = max(2, math.ceil((L - 2 * first) / 2.9) + 1)
    at = [float(d) for d in np.linspace(first, L - first, n)]
    if s.near:
        for d in at:
            s.tube("MARKER ARM", "chassis", [(d, RAIL + .03, z), (d, y - .008, z)], .014, 6, both=True)
    s.markers(at, z, y, (.11, .016, .036))


def lugs(length, half, z, step=.78):
    """Where the lashing rings of ``bed`` are."""
    n = max(2, round(length / step))
    return tuple((round(-float(d), 3), k * half, z) for d in np.linspace(.35, length - .35, n) for k in (1, -1))


def ring_places(length, rings=True):
    """Where the lashing rings of a side are."""
    n = max(2, round(length / .78)) if rings is True or rings is None else int(rings)
    return [float(d) for d in np.linspace(.35, length - .35, n)] if n > 1 else [length / 2] * n


def flat_floor(z, each=1.5, half=1.275):
    """The answer to "where does a load stand" for a plain bed."""
    return lambda v: Floor(z, 0.0, -v.length, 2 * half - .1, strong(v.length), each, lugs(v.length, half, z - .09) if getattr(v, "_got", {}).get("rings_side") is None else tuple((round(-d, 3), k * half, z - .09) for d in ring_places(v.length, v.rings_side) for k in (1, -1)))


ONE_PIECE = (("-crane_middle", "This body is one piece: a crane goes behind the cab or to the rear"),)
OVER_THE_REAR = (("-crane_middle", "This body is one piece: a crane goes behind the cab"), ("-crane_rear", "This body works over the rear: a crane goes behind the cab"))
GUARDED = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
BARE = {"rear": ("lamps", "underrun")}
EMPTY = Option("empty", "Empty", 2)


def cargo(*pairs):
    return Field("cargo", "On it", (EMPTY, *(a if isinstance(a, Option) else Option(a[0], a[1], 1) for a in pairs)))


MORE = "More of the body"
RINGS = Number("rings_side", "Lashing rings on each side", 0, 16, 1, "", True, MORE)
TRACK = Field("track", "Lashing rail along the edge", (Option("none", "None", 5), Option("rail", "On both sides", 0)), True, MORE)
FILL = Number("fill", "How full", 10, 100, 5, "%")
LOOSE = {"sand": "Sand", "gravel": "Gravel", "soil": "Soil", "rubble": "Rubble", "asphalt": "Asphalt", "wood_chips": "Wood chips", "grain": "Grain", "snow": "Snow"}


def loose(*first):
    """The heaps as options, these first (they were there before)."""
    return tuple(Option(i, LOOSE[i], 1 if i in first else .2) for i in (*first, *(i for i in LOOSE if i not in first)))


def full(v) -> float:
    return 1.0 if v.fill is None else v.fill / 100


USUAL = {"sand": "Wet sand", "gravel": "Gravel", "soil": "Wet sand", "rubble": "Rubble", "asphalt": "Asphalt", "wood_chips": "Wood chips", "grain": "Grain", "snow": "Snow"}


def holds(x0, x1, half, z0, z1, v, lids=(), node="tip"):
    """What a box-shaped bed says about its inside (``core.carried_marks``): from x0 (rear) to x1, open above; no wall where a lid is."""
    box = [[(x0, -half, z0), (x1, -half, z0), (x1, half, z0), (x0, half, z0)]]
    for axis, at in ((0, x0), (0, x1), (1, -half), (1, half)):
        a, b = ((-half, half) if axis == 0 else (x0, x1)), (z0, z1)
        holes = []
        for q in lids:
            c = np.array(q["corners"])
            if np.ptp(c[:, axis]) < 1e-6 and abs(c[0, axis] - at) < .08:
                c = c[:, [1 - axis, 2]]
                holes.append((*c.min(0), *c.max(0)))
        us, ws = (sorted({lo, hi, *(min(max(h[k + m], lo), hi) for h in holes for m in (0, 2))}) for k, (lo, hi) in enumerate((a, b)))
        for u0, u1 in zip(us, us[1:]):
            for w0, w1 in zip(ws, ws[1:]):
                if any(h[0] <= (u0 + u1) / 2 <= h[2] and h[1] <= (w0 + w1) / 2 <= h[3] for h in holes):
                    continue
                box.append([((at, u, w) if axis == 0 else (u, at, w)) for u, w in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))])
    return walled(box, v, lids, node)


def walled(faces, v, lids=(), node="body"):
    """The same for a bed of any flat walls."""
    from ... import carried_marks as cm
    faces = [[[round(float(q), 4) for q in p] for p in f] for f in faces]
    return ((node, cm.mark("BED", lids=lids, usual=USUAL.get(v.cargo, "Gravel"), inside=("walls", {"faces": faces}))),)


def rear_lid(x, half, z0, z1, by, opens="bottom", of=45):
    from ... import carried_marks as cm
    return cm.lid([(x, -half, z0), (x, half, z0), (x, half, z1), (x, -half, z1)], opens, by, of)


COVERS = Field("net", "Over the load", (Option("none", "Nothing", 9), Option("net", "Net", 1), Option("cloth", "Cloth", 1)))


def draped(s: Bed, d0, d1, half, edge, top, kind, node="body"):
    """A net or a cloth over a load: from rim to rim, ``edge`` high there and ``top`` in the middle, its hem over the rims."""
    if kind == "none":
        return
    up = lambda u, w: edge + (max(top, edge + .02) - edge) * (1 - (2 * u - 1) ** 4) * (1 - abs(w) ** 1.7)      # noqa: E731
    at = lambda u, w: (d0 + (d1 - d0) * u, half * w, up(u, w))                                                 # noqa: E731
    if kind == "net":
        n, m = (max(6, round((d1 - d0) / .30)), 8) if s.close else (max(4, round((d1 - d0) / .60)), 4) if s.near else (3, 2)
        k = 9 if s.close else 5 if s.near else 3
        for u in np.linspace(0, 1, n + 1):
            s.tube("LOAD NET", "black", [at(u, w) for w in np.linspace(-1, 1, k)], .007 if s.close else .010, 4, node=node)
        for w in np.linspace(-1, 1, m + 1):
            s.tube("LOAD NET", "black", [at(u, w) for u in np.linspace(0, 1, k + 2)], .007 if s.close else .010, 4, node=node)
        return
    from ..kit import Part, vertex_normals
    n, m = (26, 14) if s.close else (12, 7) if s.near else (4, 4)
    W = np.r_[-1, np.linspace(-1, 1, m + 1), 1]
    P = []
    for i in range(n + 1):
        for j, w in enumerate(W):
            d, y, z = at(i / n, w)
            ripple = .008 * math.sin(9.0 * d + 3 * w) if s.near else 0
            hem = j in (0, m + 2)
            P.append((-d, y + (.012 * np.sign(w) if hem else 0), z - .16 - ripple if hem else z + ripple))
    P, q = np.array(P), m + 3
    a = (np.arange(n)[:, None] * q + np.arange(q - 1)[None]).ravel()
    T = np.concatenate([np.stack([a, a + q + 1, a + q], 1), np.stack([a, a + 1, a + q + 1], 1)])
    c = q // 2
    if np.cross(P[c + q + 1] - P[c], P[c + q] - P[c])[2] < 0:
        T = T[:, ::-1]
    under = P - (0, 0, .004)
    both = np.concatenate([P, under])
    T2 = np.concatenate([T, T[:, ::-1] + len(P)])
    s.add(Part("LOAD COVER", "tarp", both, T2, np.concatenate([vertex_normals(P, T), vertex_normals(under, T[:, ::-1])]), node))


def hoops(s: Bed, d0, d1, w, z0, z1, cloth=True):
    """Hoops of steel over a bed, from the sides' upper edge ``z0`` to ``z1``; a cloth over them, open at the rear."""
    h, r = w / 2 - .03, .28
    a = np.radians(np.linspace(0, 90, 6 if s.close else 4 if s.near else 2))
    half = [(h - r + r * math.cos(q), z1 - r + .8 * r * math.sin(q)) for q in a]
    line = [(h, z0), *half, (0, z1), *((-y, z) for y, z in half[::-1]), (-h, z0)]
    for d in np.linspace(d0 + .06, d1 - .06, max(2, round((d1 - d0) / 1.15) + 1)):
        s.tube("COVER HOOP", "galv", [(float(d), y, z) for y, z in line], .017, 8 if s.close else 5)
    for y in (0, h - .10, -h + .10) if s.near else ():
        s.tube("COVER RUNNER", "galv", [(d0 + .06, y, z1 - (.02 if not y else .09)), (d1 - .06, y, z1 - (.02 if not y else .09))], .012, 5)
    if cloth:
        o = lambda t: [(y * (1 + t / h), z + (t if z > z0 else 0)) for y, z in line]                      # noqa: E731
        s.end_plate("HOOP COVER", "tarp", o(.026) + o(.020)[::-1], (d0 + .02, d1 - .02))
        s.end_plate("HOOP COVER", "tarp", o(.020), (d0 + .02, d0 + .026))
        for d in np.arange(d0 + .3, d1 - .2, .42) if s.near else ():
            s.box("COVER EYE", "galv", (d - .012, d + .012), (h + .024, h + .032), (z0 + .05, z0 + .074), 0, both=True)
