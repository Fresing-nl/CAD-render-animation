"""What closed bodies are built from (task 0883g; no Blender): floor and subframe, walls, roof, rear frame, doors, curtain, pallets.

``Closed`` = a ``Bench`` that counts **backwards from the body's front wall** (``d``, metres; what stands over the cab is negative), y to the left,
z up from the frame. What is written is the left side's; ``sides`` says on which sides it stands. A part whose node ends in ``_l`` moves with
``…_r`` on the right. Built from pieces in front of and behind each other (the depth rule of ``tasks/0885-…``): rails are profiles with
steps, a wall lies behind its rails, a door behind its frame. Sizes: ``tasks/0883/REF-bodies-closed.md``.
"""
from __future__ import annotations

import contextlib
import math

import numpy as np

from .. import contour, kit
from ..chassis._kit import Bench, markers
from ..kit import FRONT, SIDE, TOP, Door, Part, plate, rbox, rect, revolve, tube, vertex_normals
from ..parts import lamp_box, opened
from ..truck_frame import Field, Number, Option

SUB, FLOOR, W = .10, .18, 2.55            # the body's own frame on the truck's; the loading floor; how wide
OPEN = lambda *more: Field("open", "Stands", (Option("closed", "Closed", 12), Option("rear", "Open at the rear", 0), *more))              # noqa: E731
CARGO = Field("cargo", "Inside", (Option("none", "Empty", 1), Option("pallets", "Pallets", 1)))
REAR = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}


def height(lo, hi, usual="") -> Number:
    return Number("height", "Height", lo, hi, .05)


FAR_LESS = ("DOOR EDGING", "LOCK BAR", "BOX HINGE", "RUBBER BUFFER", "STEP SIDE", "DOOR STEP", "SIDE DOOR SEAL", "RAMP GATE", "SHUTTER FOOT", "NOSE EDGE", "SIDE DOOR FRAME", "ROLLER GUIDE", "ROLLER FOOT", "FRONT SILL", "REAR DOOR TOP")


class Closed(Bench):
    def __init__(self, v, high, w=W):
        super().__init__(v)
        self.L, self.w, self.h, self.top = v.length, w, w / 2, round(SUB + high, 4)
        self.sides, self.zone, self.shares = (1, -1), 1, {}

    # -- adding
    def put(self, *parts, both=False, zone=None):
        """``both``: on the sides that are asked for (``only``), else as it is."""
        for p in parts:
            p.zone = self.zone if zone is None else zone
            if not both:
                self.out.append(p)
                continue
            for s in self.sides:
                q = p
                if s < 0:
                    q = p.mirrored(node=p.node[:-2] + "_r" if p.node.endswith("_l") else None)
                self.out.append(q)

    @contextlib.contextmanager
    def only(self, *sides):
        was, self.sides = self.sides, sides
        try:
            yield
        finally:
            self.sides = was

    def box(self, name, mat, d, y, z, r=.006, both=False, node="body", zone=None, seg=1):
        """A box from ``d[0]`` to ``d[1]`` … At Normal an edge under 12 mm is sharp: nobody sees it from 5 m, and it costs eight times as much."""
        s = (abs(d[1] - d[0]), abs(y[1] - y[0]), abs(z[1] - z[0]))
        if not self.v.close and r < .012:
            seg = 0
        self.put(rbox(name, mat, s, (-(d[0] + d[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2), min(r, min(s) * .45), seg, node), both=both, zone=zone)

    def run(self, name, mat, section, d0, d1, both=False, node="body", bevel=0.0):
        """A profile along the body: its section (y, z)."""
        self.put(plate(name, mat, section, FRONT, -d1, -d0, bevel, node), both=both)

    def upright(self, name, mat, section, z0, z1, both=False, node="body"):
        """A profile standing up: its section (d, y)."""
        self.put(plate(name, mat, [(-d, y) for d, y in section], TOP, z0, z1, 0, node), both=both)

    def across(self, name, mat, section, y0, y1, both=False, node="body", holes=(), bevel=0.0, zone=None):
        """A profile (or a plate with holes) seen from the side: its outline (d, z)."""
        f = lambda o: [(-d, z) for d, z in o]                                                      # noqa: E731
        self.put(plate(name, mat, f(section), SIDE, y0, y1, bevel, node, tuple(f(h) for h in holes)), both=both, zone=zone)

    def rod(self, name, mat, pts, r, n=8, both=False, node="body", **kw):
        """A bar along points (d, y, z)."""
        self.put(tube(name, mat, [(-d, y, z) for d, y, z in pts], r, n if self.near else 4, node, **kw), both=both)

    def rivets(self, places, r=.007, both=True, look="y", mat="alu"):
        """Rivet heads at (d, y, z), only for close-ups."""
        if not self.v.close:
            return
        one = revolve("RIVET ROW", mat, [(r, 0), (r * .8, r * .45), (0, r * .6)], 8, "y" if look == "y" else "x")
        if np.einsum("ij,ij->i", one.V[one.T[:, 0]] - (0, -1, 0) if look == "y" else one.V[one.T[:, 0]] - (1, 0, 0), np.cross(one.V[one.T[:, 1]] - one.V[one.T[:, 0]], one.V[one.T[:, 2]] - one.V[one.T[:, 0]])).sum() < 0:
            one = Part(one.name, one.mat, one.V, one.T[:, ::-1], -one.N)
        P = np.array([(-d, y, z) for d, y, z in places], float).reshape(-1, 3)
        if len(P):
            n = len(one.V)
            self.put(Part("RIVET ROW", mat, (P[:, None] + one.V[None]).reshape(-1, 3), (one.T[None] + n * np.arange(len(P))[:, None, None]).reshape(-1, 3), np.tile(one.N, (len(P), 1))), both=both)

    # -- the hinges
    def hinge(self, node, pivot, how, far, share=0.0):
        """``pivot`` = (d, y, z) of the left one; a node ``…_l`` gets its ``…_r``."""
        d, y, z = pivot
        for s in self.sides if node.endswith("_l") else (1,):
            name = node if s > 0 else node[:-2] + "_r"
            f = far if how == "y" else (far[0], far[1] * s, far[2]) if how == "slide" else far * s
            self.doors[name] = Door((-d, y * s, z), how, f)
            self.shares[name] = share

    def finish(self, boxes=(), logo=True):
        """``boxes`` = the far shape's: ((d0, d1), (y0, y1), (z0, z1)); none said = the whole body."""
        L, h = self.L, self.h
        for d, y, z in boxes or (((0, L), (-h, h), (.04, self.top)),):
            self.boxes.append(((d[1] - d[0], y[1] - y[0], z[1] - z[0]), (-(d[0] + d[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2)))
        if logo:
            t = (self.top + FLOOR) / 2 + .05
            self.logo = [(s, -L / 2, t, min(4.6, .66 * L), min(1.5, .52 * (self.top - FLOOR)), h + (logo if isinstance(logo, float) else -.012)) for s in self.sides]
        if not self.near:                                                    # what traffic does without
            self.out = [p for p in self.out if p.lamp or p.name not in FAR_LESS]
        m = self.done()
        m.parts = opened(m.parts, self.doors, self.shares)
        return m


# --------------------------------------------------------------------------------------------- what every one stands on
def bearers(L) -> np.ndarray:
    """Where the cross bearers lie, metres behind the front wall."""
    return np.linspace(.12, L - .20, max(3, round(L / .48)))


def bearing(v) -> dict:
    """The loading floor as data (``Body.bearing``): from where to where, how wide inside, and its strongest places: the cross bearers (x)
    where they lie on the two beams (y)."""
    return {"x": (-.10, round(-v.length + .12, 3)), "width": 2.44, "strong_x": tuple(round(-float(d), 3) for d in bearers(v.length)), "strong_y": (.425, -.425)}


def base(b: Closed, floor="plywood", sill="alu", rail=True):
    """Two beams on the truck's frame, cross bearers, the floor, and the stepped rail along its edge."""
    L, h = b.L, b.h
    b.zone = 0
    b.box("BODY BEAM", "chassis", (.03, L - .10), (.385, .465), (.002, .085), .008, both=True)
    if b.near:
        ds = bearers(L)
        for d in ds:
            if b.v.close:                                                                         # a channel, open to the rear
                b.across("CROSS BEARER", "chassis", [(d - .022, .055), (d + .022, .055), (d + .022, .063), (d - .014, .063), (d - .014, .142), (d + .022, .142), (d + .022, .150), (d - .022, .150)], -h + .05, h - .05)
            else:
                b.box("CROSS BEARER", "chassis", (d - .022, d + .022), (-h + .05, h - .05), (.055, .150))
        if b.v.close:
            for d in ds[::2]:
                b.box("BEAM BRACKET", "galv", (d + .04, d + .13), (.462, .476), (-.13, .06), .003, both=True)
                b.rivets([(d + .085, .478, z) for z in (-.10, -.05, .03)], .011, mat="steel")
    b.zone = 1
    b.box("BODY FLOOR", floor, (.03, L - .04), (-h + .05, h - .05), (.150, FLOOR), 0, seg=0)
    if rail:
        b.run("SIDE SILL", sill, [(h - .075, .045), (h - .016, .045), (h - .016, .062), (h - .002, .072), (h - .002, .150), (h - .010, .158), (h - .010, .212), (h - .030, .212), (h - .030, FLOOR), (h - .075, FLOOR)], .06, L - .09, both=True)
    markers(b, np.linspace(-.5, -L + .6, max(2, int(math.ceil((L - 1.1) / 2.9)) + 1)), h + .006, .100, 4)


def strip(name, colour, size, at, aim) -> tuple:
    """A strip of tape: only the face one sees, no edges."""
    p, q = lamp_box("CONTOUR TAPE", name, "tape_" + colour, size, at, aim, 0, "lens_" + colour)
    p.T = p.T[(p.N[p.T].mean(1) @ np.asarray(aim, float)) > .5]
    used, new = np.unique(p.T, return_inverse=True)
    p.V, p.N, p.T = p.V[used], p.N[used], new.reshape(-1, 3)
    return [p], [q]


def tape(b: Closed, y=None, z=.185, rear=None, wall=None):
    """Reflecting contour tape (``contour.py``; UN R48 6.21): the line along the side with, ``wall`` = where the side's face lies under the roof rail
    (None: nothing to stick on), its two upper corners; ``rear`` = ``tape_rear``'s."""
    y = b.h - .0085 if y is None else y
    for k, (x, u, dx, dz) in enumerate(contour.side(-b.L + .15, -.15, z, b.top - .14, "line" if wall is None else "contour")):
        b.pair(*strip(f"tape_side{k or ''}.L", "white", (dx, .002, dz), (x, wall if k else y, u), (0, 1, 0)))
    if rear is not None:
        tape_rear(b, *rear)


def tape_rear(b: Closed, d, y1, z0, z1):
    """The red one round the doors: ``y1`` = half the opening, ``z0`` the lower line's middle, ``z1`` the upper one's edge."""
    for k, (w, u, dy, dz) in enumerate(contour.rear(y1 - .05, z0, z1, middle=.05)):
        b.pair(*strip(f"tape_rear{k or ''}.L", "red", (.002, dy, dz), (-d, w, u), (-1, 0, 0)))


def roof(b: Closed, mat="body", trim="alu", over=0.0, wall=.045):
    """The rounded rail along the top, a sheet with a little camber, and the bows under it. ``over`` = how far it reaches over the cab."""
    h, t = b.h, b.top
    arc = [(h - .060 + .058 * math.sin(a), t - .060 + .058 * math.cos(a)) for a in np.linspace(.1, math.pi / 2, 5 if b.near else 3)]
    b.run("ROOF RAIL", trim, [(h - .110, t - .012), *arc, (h - .002, t - .125), (h - .012, t - .132), (h - wall - .008, t - .132), (h - wall - .008, t - .045), (h - .110, t - .030)], .03 - over, b.L - .09, both=True)
    y = np.linspace(-h + .10, h - .10, 9 if b.near else 3)
    z = t - .016 + .014 * (1 - (y / h) ** 2)
    b.run("ROOF SHEET", mat, [*zip(y, z), *zip(y[::-1], z[::-1] - .018)], .03 - over, b.L - .06)
    if b.v.close:
        for d in np.arange(.6, b.L - .3, .6):
            b.box("ROOF BOW", "galv", (d - .02, d + .02), (-h + .06, h - .06), (t - .085, t - .035), .004)
    elif b.near and b.v.level == "near":
        for d in np.arange(1.2, b.L - .6, 1.2):
            b.box("ROOF BOW", "galv", (d - .02, d + .02), (-h + .06, h - .06), (t - .085, t - .035))


def front(b: Closed, mat="body", trim="alu", z0=None, z1=None, r=.055, wall=.045):
    """The front wall and its rounded corner posts."""
    h, z0, z1 = b.h, FLOOR - .11 if z0 is None else z0, b.top - .02 if z1 is None else z1
    b.box("BOX FRONT", mat, (.008, wall), (-h + r + .02, h - r - .02), (z0, z1 - .05), 0, seg=0)
    if b.near:
        b.box("BOX LINING", "plate_white", (wall, wall + .006), (-h + .05, h - .05), (FLOOR, z1 - .06), 0, seg=0)
    arc = [(r - r * math.cos(a), h - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7 if b.v.close else 4 if b.near else 2)]
    b.upright("CORNER POST", trim, [(.0, h - r - .055), *arc, (r + .055, h), (r + .055, h - .010), (r, h - .014), (.014, h - r), (.014, h - r - .055)], z0, z1, both=True)
    if b.near:
        b.box("FRONT SILL", trim, (-.004, .03), (-h + r + .02, h - r - .02), (z0 - .03, z0 + .11), .010)
        b.box("FRONT RAIL", trim, (-.004, .05), (-h + r + .02, h - r - .02), (z1 - .115, z1 + .008), .014)
    b.rivets([(r + .040, h, z) for z in np.arange(z0 + .1, z1 - .1, .15)], .006)


# --------------------------------------------------------------------------------------------- walls
def wall(b: Closed, style="plain", holes=(), mat="body", trim="alu", thick=.030, d0=.07, d1=None, z1=None, step=None, inside="plate_white"):
    """One side's wall behind its rails (use ``b.only``). ``holes`` = ((d0, d1, z0, z1), …) of its doors. ``style``: plain · posts (sheet between
    riveted uprights) · ribbed (pressed)."""
    h, d1, z0, z1 = b.h, b.L - .09 if d1 is None else d1, FLOOR - .02, b.top - .10 if z1 is None else z1
    at = h - .012                                                            # the wall's face lies 1 cm behind the rails
    cut = [rect(a, c, e, f, .012, 2) for a, e, c, f in holes]
    if style == "ribbed":
        pitch, deep = .232, .032
        at = h - .006
        edges = sorted({d0, d1, *(x for a, e, *_ in holes for x in (a - .05, e + .05))})
        for a, e in zip(edges, edges[1:]):
            here = [q for q in holes if a <= (q[0] + q[1]) / 2 <= e]
            zz = [(z0, z1)] if not here else [(here[0][3] + .05, z1)]
            for za, zb in zz:
                if zb - za > .05 and e - a > .1:
                    pressed(b, a, e, at, za, zb, pitch, deep, mat)
        b.across("BOX WALL INNER", inside, [(d0, z0), (d1, z0), (d1, z1), (d0, z1)], h - .056, h - .046, both=True, holes=cut)
        return
    b.across("BOX WALL", mat, [(d0, z0), (d1, z0), (d1, z1), (d0, z1)], at - thick, at, both=True, holes=cut)
    if b.near:
        b.across("BOX LINING", inside, [(d0, FLOOR), (d1, FLOOR), (d1, z1), (d0, z1)], at - thick - .005, at - thick, both=True, holes=cut)
    free = lambda d, m=.06: not any(a - m < d < e + m for a, e, *_ in holes)                         # noqa: E731
    if style == "posts" and b.near:
        n = max(2, round((d1 - d0) / (step or .61)))
        for d in np.linspace(d0, d1, n + 1)[1:-1]:
            if free(d):
                b.upright("WALL POST", trim, [(d - .040, at - .002), (d - .040, at + .002), (d - .022, at + .003), (d - .016, at + .011), (d + .016, at + .011), (d + .022, at + .003), (d + .040, at + .002), (d + .040, at - .002)], .212, z1 - .03, both=True)
                b.rivets([(d + q, at + .002, z) for z in np.arange(.28, z1 - .1, .12) for q in (-.031, .031)], .006)
    if style in ("plain", "posts"):
        b.rivets([(d, h - .010, z) for d in np.arange(d0 + .1, d1 - .05, .15) for z in (.200,) if free(d, .02)], .006)
        b.rivets([(d, h - .002, b.top - .105) for d in np.arange(d0 + .1, d1 - .05, .15)], .006)


def pressed(b, a, e, y, z0, z1, pitch, deep, mat, node="body"):
    """A sheet pressed into upright ribs, from d = a to e."""
    n = max(1, round((e - a) / pitch))
    p, o = (e - a) / n, []
    for q in range(n):
        u = a + q * p
        o += [(u, y), (u + .30 * p, y), (u + .48 * p, y - deep), (u + .82 * p, y - deep)] if b.near or n < 9 else [(u, y)] if not q else []
    b.upright("BOX SIDE RIBS", mat, [*o, (e, y), (e, y - deep - .008), (a, y - deep - .008)], z0, z1, both=True, node=node)


def side_door(b: Closed, d, z1, mat="body", node="side_door_l", share=0.0, wide=.95, steps=True, handle=True):
    """A door for people in the side: frame, seal, leaf, hinges at its rear edge, a handle in its bowl, a fold-out step. ``d`` = its front
    edge. -> the hole."""
    h, z0, e = b.h, FLOOR + .03, d + wide
    y = h - .012
    fr = rect(d - .045, z0 - .045, e + .045, z1 + .045, .03, 3)
    b.across("SIDE DOOR FRAME", "alu", fr, y - .040, y + .008, both=True, holes=(rect(d, z0, e, z1, .02, 3),))
    b.across("SIDE DOOR SEAL", "black", rect(d - .002, z0 - .002, e + .002, z1 + .002, .02, 3), y - .036, y - .004, both=True, holes=(rect(d + .016, z0 + .016, e - .016, z1 - .016, .016, 3),))
    bowl = rect(d + .06, z0 + .86, d + .20, z0 + 1.02, .02, 3)
    if b.near:
        b.across("SIDE DOOR", mat, rect(d + .008, z0 + .008, e - .008, z1 - .008, .018, 3), y - .034, y + .006, both=True, node=node, holes=(bowl,) if handle else (), bevel=.003 if b.v.close else 0)
    else:
        b.box("SIDE DOOR", mat, (d + .008, e - .008), (y - .034, y + .006), (z0 + .008, z1 - .008), 0, both=True, node=node, seg=0)
    if b.near:                                                               # its inside, seen when it stands open
        b.across("SIDE DOOR LINING", "plate_white", rect(d + .040, z0 + .040, e - .040, z1 - .040, .018, 1), y - .038, y - .033, both=True, node=node)
        b.box("DOOR RIB", "alu", (d + .06, e - .06), (y - .050, y - .037), ((z0 + z1) / 2 - .035, (z0 + z1) / 2 + .035), .005, both=True, node=node)
    if b.near and handle:
        b.across("DOOR BOWL", "black", bowl, y - .030, y - .022, both=True, node=node)
        b.box("DOOR CATCH", "stainless", (d + .07, d + .19), (y - .012, y + .004), (z0 + .925, z0 + .955), .006, both=True, node=node)
        for z in (z0 + .18, (z0 + z1) / 2, z1 - .18):
            b.box("SIDE DOOR HINGE", "stainless", (e - .13, e + .035), (y + .006, y + .013), (z - .022, z + .022), .003, both=True, node=node)
            b.rod("SIDE DOOR HINGE", "stainless", [(e + .006, y + .014, z - .045), (e + .006, y + .014, z + .045)], .011, 8, both=True)
        b.rod("GRAB HANDLE", "stainless", [(d - .09, y + .002, z0 + .35), (d - .09, y + .045, z0 + .38), (d - .09, y + .045, z0 + .87), (d - .09, y + .002, z0 + .90)], .011, 8, both=True)
    b.hinge(node, (e + .006, y + .014, 0), "z", 168, share)
    if steps:                                                                # out when the door is open, else pushed in under the floor
        out = .30 if share else -.02
        for z in (-.20, -.50):
            b.box("DOOR STEP", "alu", (d + .12, e - .12), (h - .34 + out, h - .06 + out), (z - .015, z + .015), .004, both=True)
        b.box("STEP SIDE", "chassis", (d + .10, d + .12), (h - .32 + out, h - .10 + out), (-.52, .06), .004, both=True)
        b.box("STEP SIDE", "chassis", (e - .12, e - .10), (h - .32 + out, h - .10 + out), (-.52, .06), .004, both=True)
    return d, e, z0, z1


# --------------------------------------------------------------------------------------------- the rear
def rear_frame(b: Closed, mat="alu", post=.075, head=.17, sill=.17, buffer=True):
    """Posts, head with the high marker lamps, sill with its bump rubbers. -> (half the opening, its lower edge, its upper edge)."""
    L, h, t = b.L, b.h, b.top
    y1, z0, z1 = h - post, FLOOR + .012, t - head
    b.upright("REAR POST", mat, [(L - .105, h - .002), (L - .012, h - .002), (L, h - .014), (L, h - post), (L - .030, h - post), (L - .030, h - post + .016), (L - .105, h - post + .016)], z0 - sill, t - .012, both=True)
    b.across("REAR HEAD", mat, [(L - .105, z1), (L - .030, z1), (L - .030, z1 - .014), (L, z1 - .014), (L, t - .050), (L - .030, t - .004), (L - .105, t - .004)], -y1, y1)
    b.across("REAR SILL", mat, [(L - .105, z0 - sill), (L + .010, z0 - sill), (L + .022, z0 - sill + .016), (L + .022, z0 - .060), (L + .004, z0 - .044), (L + .004, z0), (L - .105, z0)], -y1, y1)
    for nm, kind, x, lens, a in (("outline_rear", "outline_rear", -L - .006, "lens_red", -1), ("outline_box", "outline_front", .004, "lens_white", 1)):
        b.lamp("END MARKER", nm + ".L", kind, (.022, .11, .042) if a < 0 else (.022, .042, .09), (x, h - .13 if a < 0 else h - .10, t - .075), (a, 0, 0), .008 if b.v.close else 0, lens, both=True)
    if buffer:
        b.box("RUBBER BUFFER", "rubber", (L + .018, L + .085), (h - .20, h - .06), (z0 - sill - .05, z0 - .05), .018, both=True)
        if b.v.close:
            for z in (z0 - sill + .0, z0 - .10):
                b.rivets([(L + .087, h - .13, z)], .014, look="x", mat="steel")
    return y1, z0, z1


def double_doors(b: Closed, frame, mat="body", leaf=.032, bars=2, hinges=4, metal="galv", node="rear_door_l", share=0.0, panel=False, far=-267):
    """Two leaves in the rear frame: edge profile, seal, hinges, lock bars with their guides, cams and handles, the hook that holds them open."""
    L, (y1, z0, z1) = b.L, frame
    a, z0, z1 = .005, z0 + .010, z1 - .022
    H, f = z1 - z0, L + .004                                                 # f = the leaf's face, a little behind the posts' lips
    b.box("BOX DOOR", mat, (f - leaf, f), (a + .010, y1 - .012), (z0 + .008, z1 - .008), .006, both=True, node=node, zone=2)
    e = f + .005
    b.across("DOOR EDGING", "alu" if metal == "galv" else metal, [(f - leaf - .002, z0), (e, z0), (e, z0 + .038), (f - leaf - .002, z0 + .038)], a, y1 - .004, both=True, node=node)
    b.across("DOOR EDGING", "alu" if metal == "galv" else metal, [(f - leaf - .002, z1 - .038), (e, z1 - .038), (e, z1), (f - leaf - .002, z1)], a, y1 - .004, both=True, node=node)
    for y in ((a, a + .030), (y1 - .034, y1 - .004)):
        b.box("DOOR EDGING", "alu" if metal == "galv" else metal, (f - leaf - .002, e), y, (z0 + .038, z1 - .038), .003, both=True, node=node)
    b.box("BOX LINING", "plate_white", (f - leaf - .006, f - leaf), (a + .03, y1 - .04), (z0 + .03, z1 - .03), 0, both=True, node=node, seg=0)
    if b.near:                                                               # the leaf's inside: a rubber lip all round, two stiffeners
        o, i = rect(a + .020, z0 + .020, y1 - .030, z1 - .020, .02, 1), rect(a + .045, z0 + .045, y1 - .055, z1 - .045, .02, 1)
        b.put(plate("DOOR SEAL", "rubber", o, FRONT, -(f - leaf - .005), -(f - leaf - .024), 0, node, (i,)), both=True)
        for z in (z0 + .30 * H, z0 + .64 * H):
            b.box("DOOR RIB", "alu", (f - leaf - .020, f - leaf - .005), (a + .055, y1 - .065), (z - .035, z + .035), .005, both=True, node=node)
        b.box("DOOR SEAL", "rubber", (f - .020, e + .004), (-.009, .009), (z0, z1), .004, node=node)
        if panel and b.v.close:
            for z in np.linspace(z0, z1, 4)[1:-1]:
                b.box("DOOR EDGING", "alu", (f, e), (a + .03, y1 - .035), (z - .03, z + .03), .003, both=True, node=node)
    P = (L + .045, b.h + .012)                                               # the hinge pin stands off, so the leaf lies along the side when open
    for z in np.linspace(z0 + .16, z1 - .16, hinges):
        b.box("BOX HINGE", metal, (e, e + .010), (y1 - .26, y1 + .008), (z - .030, z + .030), .004, both=True, node=node)
        if b.near:
            b.across("BOX HINGE", metal, [(e, z - .024), (P[0] - .004, z - .024), (P[0] + .010, z - .010), (P[0] + .010, z + .010), (P[0] - .004, z + .024), (e, z + .024)], y1 + .004, P[1], both=True, node=node)
            b.rod("BOX HINGE", metal, [(P[0], P[1], z - .055), (P[0], P[1], z + .055)], .013, 8, both=True)
            b.box("BOX HINGE", metal, (L - .080, P[0]), (b.h - .001, b.h + .010), (z + .030, z + .054), .003, both=True)
            b.rivets([(e + .010, y1 - q, z) for q in (.06, .13, .21)], .009, look="x", mat="steel")
    for k, y in enumerate((.115, .56 * y1)[:bars] if bars > 1 else (.20,)):
        d = e + .026
        b.rod("LOCK BAR", metal, [(d, y, z0 - .030), (d, y, z1 + .034)], .0145, 10 if b.v.close else 6, both=True, node=node)
        zh = z0 + .72 + .14 * k
        if b.near:
            for z in (z0 + .055, z0 + .28 * H, z0 + .55 * H, z0 + .79 * H, z1 - .055):
                b.box("LOCK GUIDE", metal, (e, d + .010), (y - .034, y + .034), (z - .020, z + .020), .005, both=True, node=node)
            for z, s in ((z0 - .030, 1), (z1 + .034, -1)):                   # the cam, and the keeper on the frame
                b.box("LOCK CAM", metal, (d - .022, d + .016), (y - .012, y + .036), (z - .014, z + .014), .005, both=True, node=node)
                b.box("LOCK KEEPER", metal, (L + .002, d - .006), (y + .014, y + .050), (z - .030, z + .030), .004, both=True)
            b.box("LOCK HANDLE", metal, (d + .008, d + .020), (y - .018, y + .36), (zh - .015, zh + .015), .005, both=True, node=node)
            b.box("LOCK HANDLE", "black", (d + .004, d + .024), (y + .22, y + .37), (zh - .019, zh + .019), .007, both=True, node=node)
            b.box("HANDLE CATCH", metal, (e, d + .014), (y + .28, y + .33), (zh - .050, zh + .030), .005, both=True, node=node)
    b.hinge(node, (*P, 0), "z", far, share)
    if b.near:                                                               # the hook on the side that holds the leaf
        b.box("DOOR HOLDER", metal, (L - 1.02, L - .96), (b.h - .012, b.h + .022), (.075, .115), .005, both=True)


def roller_door(b: Closed, frame, is_open=False, mat="plate_white"):
    """A door of slats that runs up under the roof: guides, the curtain, its foot with rubber, lock and strap."""
    L, (y1, z0, z1) = b.L, frame
    b.box("ROLLER GUIDE", "alu", (L - .075, L - .012), (y1 - .045, y1 + .004), (z0, z1), .005, both=True)
    b.box("ROLLER GUIDE", "alu", (L - 2.0 if b.L > 2.4 else .2, L - .075), (y1 - .045, y1 - .010), (z1 - .115, z1 - .060), .005, both=True)
    d, pitch = L - .036, .098 if b.v.close else .196
    if is_open:                                                              # the curtain lies under the roof
        b.box("ROLLER DOOR", mat, (max(.2, L - 2.0), L - .16), (-y1 + .012, y1 - .012), (z1 - .100, z1 - .075), 0, seg=0)
        z0 = z1 - .13
    else:
        n = max(2, int((z1 - z0 - .10) / pitch)) if b.near else 1
        zs = np.linspace(z0 + .10, z1, n + 1)
        o = []
        for a, c in zip(zs, zs[1:]):
            o += [(d + .006, a + .008), (d + .014, a + .018), (d + .014, c - .014), (d + .006, c - .004)] if b.near else [(d + .012, a), (d + .012, c)]
        b.across("ROLLER DOOR", mat, [(d - .008, zs[0]), *o, (d - .008, zs[-1])], -y1 + .012, y1 - .012, zone=2)
    b.box("ROLLER FOOT", "alu", (d - .012, d + .022), (-y1 + .012, y1 - .012), (z0 + .012, z0 + .105), .006)
    if b.near:
        b.box("ROLLER RUBBER", "rubber", (d - .010, d + .012), (-y1 + .012, y1 - .012), (z0, z0 + .014), 0, seg=0)
        b.box("ROLLER LOCK", "stainless", (d + .020, d + .036), (-.10, .10), (z0 + .030, z0 + .090), .006)
        b.box("ROLLER LOCK", "black", (d + .034, d + .052), (-.085, .055), (z0 + .046, z0 + .072), .006)
        b.box("ROLLER HANDLE", "black", (d + .020, d + .048), (-.62, -.48), (z0 + .040, z0 + .080), .008, both=True)
        b.rod("ROLLER STRAP", "black", [(d + .030, .34, z0 + .03), (d + .045, .34, z0 - .10), (d + .045, .345, z0 - .32)], .010, 6)


def rear(b: Closed, kind, is_open, frame_mat="alu", **kw):
    """The rear with the doors that are asked for: "double" or "roller"."""
    fr = rear_frame(b, frame_mat, **{k: kw.pop(k) for k in ("post", "head", "sill", "buffer") if k in kw})
    if kind == "roller":
        roller_door(b, fr, is_open)
    else:
        double_doors(b, fr, share=1.0 if is_open else 0.0, **kw)
    return fr


# --------------------------------------------------------------------------------------------- cloth
def cloth(b: Closed, d0, d1, y, z0, z1, step=.62, straps=True, billow=.016):
    """A tarpaulin wall on the left: it stands out a little between its straps; a buckle and a hook at the foot of each."""
    n = max(2, round((d1 - d0) / step))
    k = b.v.pick(10, 4, 1)
    u, v = np.linspace(0, n, n * k + 1), np.array(b.v.pick([0, .05, .15, .35, .6, .85, .96, 1], [0, .06, .5, 1], [0, 1.0]))
    U, Q = np.meshgrid(u, v, indexing="ij")
    puff = np.abs(np.sin(np.pi * U)) ** .7 * np.sin(np.pi * np.clip(Q, 0, 1)) ** .5 * billow * (.7 + .3 * np.sin(2.1 * np.round(U - .5)))
    fold = .003 * np.sin(23 * U + 5 * Q) * (Q < .5) if b.near else 0
    P = np.stack([-(d0 + (d1 - d0) * U / n), y + puff + fold, z0 + (z1 - z0) * Q], 2).reshape(-1, 3)
    b.put(sheet("CURTAIN", "tarp", P, len(u), len(v), (0, 1, 0)), both=True)
    if not (straps and b.near):
        return
    for q in np.linspace(d0, d1, n + 1)[1:-1]:
        b.box("STRAP", "black", (q - .022, q + .022), (y - .002, y + .007), (z0 - .055, z1), 0, both=True, seg=0)
        b.box("STRAP BUCKLE", "steel", (q - .030, q + .030), (y + .004, y + .024), (z0 - .01, z0 + .085), .005, both=True)
        if b.v.close:
            b.box("STRAP BUCKLE", "steel", (q - .020, q + .020), (y + .020, y + .032), (z0 + .030, z0 + .120), .005, both=True)
        b.box("STRAP HOOK", "steel", (q - .024, q + .024), (y - .03, y + .013), (z0 - .085, z0 - .050), .004, both=True)


def sheet(name, mat, P, n, m, look, node="body"):
    """n x m points as a skin that faces ``look``."""
    a = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    T = np.concatenate([np.stack([a, a + 1, a + m + 1], 1), np.stack([a, a + m + 1, a + m], 1)])
    if np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]).sum(0) @ np.asarray(look, float) < 0:
        T = T[:, ::-1]
    return Part(name, mat, P, T, vertex_normals(P, T), node)


def bunch(b: Closed, d0, y, z0, z1, wide):
    """The curtain pushed together: folds standing side by side."""
    n = max(3, round(wide / .055)) if b.near else 2
    d = np.linspace(d0, d0 + wide, 2 * n + 1)
    o = [(q, y + (.030 if k % 2 else -.115) + .012 * math.sin(2.7 * k)) for k, q in enumerate(d)]
    b.upright("CURTAIN", "tarp", [*o, *((q, w - .012) for q, w in o[::-1])], z0, z1, both=True)
    if b.near:
        for q in d[1::4]:
            b.box("STRAP BUCKLE", "steel", (q - .02, q + .02), (y + .034, y + .050), (z0 - .16, z0 - .06), .005, both=True)
            b.box("STRAP", "black", (q - .018, q + .018), (y + .034, y + .040), (z0 - .10, z0 + .55), 0, both=True, seg=0)


def cloth_roof(b: Closed, mat="tarp", w=None):
    """A sliding roof: cloth sagging between its hoops."""
    w = b.w - .14 if w is None else w
    n = max(2, round(b.L / (.72 if b.v.close else .90))) if b.near else 2
    y, k = np.linspace(-w / 2, w / 2, b.v.pick(13, 7, 3)), b.v.pick(6, 2, 1)
    d = np.linspace(.09, b.L - .10, n * k + 1)
    D, Y = np.meshgrid(d, y, indexing="ij")
    sag = .024 * np.abs(np.sin(np.pi * n * (D - .09) / (b.L - .19))) * (1 - (2 * Y / w) ** 2)
    P = np.stack([-D, Y, b.top - .020 + .012 * (1 - (2 * Y / w) ** 2) - sag], 2).reshape(-1, 3)
    b.put(sheet("ROOF COVER", mat, P, len(d), len(y), (0, 0, 1)))
    if b.near:
        b.put(sheet("ROOF COVER", mat, P - (0, 0, .004), len(d), len(y), (0, 0, -1)))
        for q in np.linspace(.09, b.L - .10, n + 1)[1:-1]:
            b.box("ROOF BOW", "alu", (q - .018, q + .018), (-w / 2, w / 2), (b.top - .070, b.top - .030), .004)


# --------------------------------------------------------------------------------------------- what is inside
def pallets(b: Closed, d0, d1, high=1.75, kind="cartons", inside=2.40, rows=2):
    """Euro pallets (1.20 x 0.80 x 0.144 m) from front to rear, two beside each other, their loads of different heights."""
    n = int((d1 - d0) / .82)
    if not b.near:                                                           # traffic: one block, one step in it
        e, mat = d0 + .82 * n, "carton" if kind == "cartons" else CRATES[0]
        b.box("PALLET", "wood", (d0, e), (-inside / 2, inside / 2), (FLOOR, FLOOR + .144), 0, seg=0)
        for a, c, k in ((d0, (d0 + e) / 2, 1), ((d0 + e) / 2, e, .85)):
            b.box("CARTONS" if kind == "cartons" else "CRATES", mat, (a, c), (-inside / 2, inside / 2), (FLOOR + .144, FLOOR + .144 + high * k), 0, seg=0)
        return
    for k in range(n):
        for s in range(rows):
            d, y = d0 + .82 * k + .41, (inside / 4 + .005) * (1 if s else -1) if rows > 1 else 0
            pallet(b, d, y)
            pick = (7 * k + 4 * s) % 5
            if kind == "crates":
                crates(b, d, y, 5 if high > 1.75 and pick != 2 else 4, pick)
            else:
                cartons(b, d, y, high * (1, .82, .93, .70, .88)[pick], pick)


def pallet(b, d, y, z=FLOOR):
    for q in (-.34, 0, .34):
        for w in (-.5275, 0, .5275) if b.v.close else ():
            b.box("PALLET BLOCK", "wood", (d + q - .05, d + q + .05), (y + w - .0725, y + w + .0725), (z + .022, z + .100), 0, seg=0)
        b.box("PALLET BOARD", "wood", (d + q - .05, d + q + .05), (y - .60, y + .60), (z, z + (.022 if b.v.close else .10)), 0, seg=0)
    if b.v.close:
        for q in np.linspace(-.335, .335, 5):
            b.box("PALLET BOARD", "wood", (d + q - .06, d + q + .06), (y - .60, y + .60), (z + .122, z + .144), 0, seg=0)
    b.box("PALLET BOARD", "wood", (d - .40, d + .40), (y - .60, y + .60), (z + .100, z + .122), 0, seg=0)


def cartons(b, d, y, high, pick):
    z, n = FLOOR + .144, max(2, round(high / .30))
    t = high / n
    if not b.v.close:
        b.box("CARTONS", "carton", (d - .39, d + .39), (y - .585, y + .585), (z, z + high), 0, seg=0)
        if b.near:
            for q in range(1, n):
                b.box("CARTON JOINT", "dark", (d - .392, d + .392), (y - .587, y + .587), (z + q * t - .004, z + q * t + .004), 0, seg=0)
        return
    for q in range(n):
        nx, ny = ((2, 3), (2, 2))[(q + pick) % 2]
        for i in range(nx):
            for j in range(ny):
                a, w = .78 / nx, 1.17 / ny
                b.box("CARTONS", "carton", (d - .39 + a * i + .003, d - .39 + a * (i + 1) - .003), (y - .585 + w * j + .003, y - .585 + w * (j + 1) - .003), (z + t * q + .002, z + t * (q + 1) - .002), 0, seg=0)
                b.box("CARTON TAPE", "tape", (d - .39 + a * (i + .5) - .025, d - .39 + a * (i + .5) + .025), (y - .585 + w * j + .002, y - .585 + w * (j + 1) - .002), (z + t * q + .004, z + t * (q + 1) - .0015), 0, seg=0)


CRATES = ("lens_red", "mark_green", "yellow_hose", "grey", "tape")


def crates(b, d, y, layers, pick):
    """Bottle crates (0.40 x 0.30 x 0.29 m), eight to a layer."""
    z, mat = FLOOR + .144, CRATES[pick]
    for q in range(layers):
        zz = z + .29 * q
        if not b.v.close:
            b.box("CRATES", mat, (d - .395, d + .395), (y - .595, y + .595), (zz + .006, zz + .284), 0, seg=0)
            continue
        for s in (1, -1):                                                    # what one sees: the two long faces and the ends
            for j in range(4):
                a = y - .60 + .30 * j
                b.box("CRATES", mat, (d + s * .20 - .197, d + s * .20 + .197), (a + .003, a + .297), (zz + .004, zz + .284), .004, seg=0)
                if s > 0:                                                    # (the front face looks at the next pallet)
                    b.box("CRATE GRIP", "dark", (d + s * .3905, d + s * .3985), (a + .09, a + .21), (zz + .205, zz + .245), 0, seg=0)
        for i in range(2):
            for s in (1, -1):
                q0 = d - .40 + .40 * i
                b.box("CRATE GRIP", "dark", (q0 + .13, q0 + .27), (y + s * .5905, y + s * .5985), (zz + .205, zz + .245), 0, seg=0)
        if q == layers - 1:
            for i in range(8):
                for j in range(12):
                    b.put(revolve("BOTTLE CAP", "steel", [(.013, .004), (.012, .012), (0, .013)], 4, "z").moved(t=(-(d - .35 + .10 * i), y - .55 + .10 * j, zz + .284)))


def loading(b: Closed, v, d0, d1, is_open, **kw):
    """The load, only where one can see it: a closed body has none, so all closed ones are one shape."""
    if is_open and v.cargo != "none":
        pallets(b, d0, d1, min(1.75, b.top - FLOOR - .45), **kw)
