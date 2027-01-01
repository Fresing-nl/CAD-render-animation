"""What closed bodies are built from (task 0883g; no Blender): floor and subframe, walls, roof, rear frame, doors, curtain, pallets.

``Closed`` = a ``Bench`` that counts **backwards from the body's front wall** (``d``, metres; what stands over the cab is negative), y to the left,
z up from the frame. What is written is the left side's; ``sides`` says on which sides it stands. A part whose node ends in ``_l`` moves with
``…_r`` on the right. Built from pieces in front of and behind each other (the depth rule of ``tasks/0885-…``): rails are profiles with
steps, a wall lies behind its rails, a door behind its frame. Hinges, locks, seals: ``_fittings.py``. Sizes: ``tasks/0883/REF-bodies-closed.md``, ``tasks/0893/REF-detail.md``.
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
from . import _fittings as H

SUB, FLOOR, W = .10, .18, 2.55            # the body's own frame on the truck's; the loading floor; how wide over everything, folded for the road
HARD = .0255                              # how far hinges and what is folded away stand out of the shell: the law counts them, so the shell is that much narrower
OPEN = lambda *more: Field("open", "Stands", (Option("closed", "Closed", 12), Option("rear", "Open at the rear", 0), *more))              # noqa: E731
CARGO = Field("cargo", "Inside", (Option("none", "Empty", 1), Option("pallets", "Pallets", 1), Option("cages", "Roll cages", 0)))
REAR = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}


def height(lo, hi, usual="") -> Number:
    return Number("height", "Height", lo, hi, .05)


FAR_LESS = ("DOOR EDGING", "LOCK BAR", "BOX HINGE", "RUBBER BUFFER", "STEP SIDE", "DOOR STEP", "SIDE DOOR SEAL", "RAMP GATE", "SHUTTER FOOT", "NOSE EDGE", "SIDE DOOR FRAME", "ROLLER GUIDE", "ROLLER FOOT", "FRONT SILL", "REAR DOOR TOP",
            "CORNER CAP", "PANEL JOINT", "SILL STRIP", "DOOR SEAL")


class Closed(Bench):
    def __init__(self, v, high, w=W):
        super().__init__(v)
        self.L, self.w, self.h, self.half, self.top = v.length, round(w - 2 * HARD, 4), w / 2 - HARD, w / 2, round(SUB + high, 4)
        self.sides, self.zone, self.shares = (1, -1), 1, {}
        self.tyres, self.steps = getattr(v, "tyres_up", ()), getattr(v, "side_steps", None)     # where a tyre reaches up beside its low edge; its doors' steps
        self.busy, self.few = False, not v.close and getattr(v, "cargo", "none") != "none" and getattr(v, "open", "closed") != "closed"       # its load is seen too: fewer small things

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
        """Rivet heads at (d, y, z), only for close-ups. ``look`` = where they show: "y" outwards, "x" to the rear, "front", "z" up."""
        P = [(-d, y, z) for d, y, z in places]
        if self.v.close and P:
            self.put(H.heads("RIVET ROW", mat, P, {"y": (0, 1, 0), "x": (-1, 0, 0), "front": (1, 0, 0), "z": (0, 0, 1)}[look], r), both=both)

    def past_tyres(self, d0, d1):
        """From ``d0`` to ``d1`` in pieces: (from, to, how high the tyre below it wants it clear, 0 = no tyre)."""
        at = d0
        for a, e, z in self.tyres:
            a, e = max(a, at), min(e, d1)
            if e - a > .001:
                if a - at > .001:
                    yield at, a, 0.0
                yield a, e, z
                at = e
        if d1 - at > .001:
            yield at, d1, 0.0

    def tyre_at(self, d, half=.025) -> float:
        """How high it has to stay clear at ``d``, for something ``half`` as long: 0 = no tyre there."""
        return max((z for a, e, z in self.tyres if a - half < d < e + half), default=0.0)

    def hem(self, z) -> float:
        """The lower edge of a wall or a cloth in one piece: ``z``, or as high as the highest tyre wants."""
        return max([z, *(q[2] for q in self.tyres)])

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


def base(b: Closed, floor="ply_floor", sill="alu", rail=True, ribs=0.0):
    """Two beams on the truck's frame, cross bearers, the brackets that hold them on it, the floor, and the stepped rail along its edge. ``ribs`` = the floor is extruded: ribs along it, as far
    as this from the walls."""
    L, h, close = b.L, b.h, b.v.close
    b.zone = 0
    if close:                                                                # the beams are channels, open to the middle, on a strip of rubber
        b.run("BODY BEAM", "chassis", [(.385, .002), (.465, .002), (.465, .085), (.385, .085), (.385, .079), (.459, .079), (.459, .008), (.385, .008)], .03, L - .10, both=True)
        b.box("BEAM STRIP", "rubber", (.03, L - .10), (.380, .468), (-.004, .003), 0, both=True, seg=0)
    else:
        b.box("BODY BEAM", "chassis", (.03, L - .10), (.385, .465), (.002, .085), .008, both=True)
    if b.near:
        ds = bearers(L)
        for d in ds:
            up = b.tyre_at(d)
            if up:                                                           # over a tyre only the frame's middle carries the whole bearer, its ends are flat
                b.box("CROSS BEARER", "chassis", (d - .022, d + .022), (-.540, .540), (.055, .150))
                b.box("CROSS BEARER", "chassis", (d - .022, d + .022), (.540, h - .05), (up, .150), both=True)
            elif close:                                                      # an I-section
                b.across("CROSS BEARER", "chassis", [(d - .024, .055), (d + .024, .055), (d + .024, .061), (d + .003, .066), (d + .003, .139), (d + .024, .144), (d + .024, .150), (d - .024, .150), (d - .024, .144), (d - .003, .139), (d - .003, .066), (d - .024, .061)], -h + .05, h - .05)
            else:
                b.box("CROSS BEARER", "chassis", (d - .022, d + .022), (-h + .05, h - .05), (.055, .150))
        side = H.Face(b)
        for k, d in enumerate(np.linspace(.35, L - .45, max(3, round(L / 1.4)))):
            mount(side, d, k == 0)
    b.zone = 1
    b.box("BODY FLOOR", floor, (.03, L - .04), (-h + .05, h - .05), (.150, FLOOR), 0, seg=0)
    if ribs and close:
        for y in np.arange(.016, h - ribs - .03, .040):
            b.run("FLOOR RIB", floor, [(y - .006, FLOOR - .0002), (y - .005, FLOOR + .0035), (y + .005, FLOOR + .0035), (y + .006, FLOOR - .0002)], .10, L - .11, both=True)
    if rail:
        o = [(h - .075, .045), (h - .016, .045), (h - .016, .062), (h - .002, .072), (h - .002, .150), (h - .010, .158), (h - .010, .212), (h - .030, .212), (h - .030, FLOOR), (h - .075, FLOOR)]
        if close:                                                            # a groove for the marker lamps' cable, an edge the water drips from
            o[1:5] = [(h - .020, .045), (h - .020, .056), (h - .016, .056), (h - .016, .040), (h - .010, .040), (h - .010, .064), (h - .002, .072), (h - .002, .122), (h - .006, .125), (h - .006, .131), (h - .002, .134), (h - .002, .150)]
        for d0, d1, up in b.past_tyres(.06, L - .1045):
            high = [(h - .075, up + .012), (h - .034, up + .012), (h - .034, up), (h - .002, up), *o[next(k for k, q in enumerate(o) if q == (h - .002, .150)):]]
            b.run("SIDE SILL", sill, high if up else o, d0, d1, both=True)    # (up to the rear post, not into it: two faces in one plane render black)
    ds = np.linspace(.5, L - .6, max(2, int(math.ceil((L - 1.1) / 2.9)) + 1))
    for a, e, _z in b.tyres:                                                 # (no edge to sit on over a tyre: beside it)
        ds = [d if not a - .06 < d < e + .06 else a - .07 if d < (a + e) / 2 and a > .20 or e > L - .25 else e + .07 for d in ds]
    markers(b, [-d for d in ds], h + .006, .100, 4, r=.005 if close else 0)


def mount(f: H.Face, d, sprung):
    """What holds the body on the truck's frame: a bracket on the beam, one on the frame, the bolts between them (the first pair on springs, so the frame can twist)."""
    if not f.close:
        return f.box("BEAM BRACKET", "galv", (d - .045, d + .045), (.462, .478), (-.13, .06))
    f.flat("BEAM BRACKET", "galv", [(d - .055, .066), (d + .055, .066), (d + .055, .010), (d + .040, -.012), (d - .040, -.012), (d - .055, .010)], .464, .472, bevel=.0015)
    f.flat("BEAM BRACKET", "galv", [(d - .040, -.030), (d + .040, -.030), (d + .055, -.052), (d + .055, -.160), (d - .055, -.160), (d - .055, -.052)], .464, .472, bevel=.0015)
    for z in (-.012, -.036):
        f.upright("BEAM BRACKET", "galv", [(d - .040, .470), (d - .040, .525), (d - .030, .535), (d + .030, .535), (d + .040, .525), (d + .040, .470)], z, z + .008)
    f.heads([(d + q, .472, z) for q in (-.032, .032) for z in (.044, -.080, -.135)], .010, "steel", "bolt")
    low = -.125 if sprung else -.060
    f.rod("BEAM BRACKET", "steel", [(d, .505, .012), (d, .505, low - .018)], .007, 8)
    f.heads([(d, .505, -.004)], .012, "steel", "bolt", out="z")
    f.heads([(d, .505, low)], .012, "steel", "bolt", out="z-")
    if sprung:
        for k in range(5):
            f.rod("BEAM BRACKET", "black", [(d, .505, -.040 - .017 * k), (d, .505, -.051 - .017 * k)], .020, 12)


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


def roof(b: Closed, mat="body", trim="alu", over=0.0, wall=.045, bows=True):
    """The rounded rail along the top with its gutter, a sheet with a little camber, and the bows under it. ``over`` = how far it reaches over the cab; ``bows`` = no: an insulated roof, flat and white inside."""
    h, t = b.h, b.top
    arc = [(h - .060 + .058 * math.sin(a), t - .060 + .058 * math.cos(a)) for a in np.linspace(.1, math.pi / 2, b.v.pick(8, 5, 3))]
    gutter = [(h - .002, t - .082), (h - .009, t - .087), (h - .009, t - .108), (h + .003, t - .110), (h + .003, t - .098), (h + .0065, t - .097), (h + .0065, t - .116), (h - .002, t - .121)] if b.near else [(h - .002, t - .125)]
    b.run("ROOF RAIL", trim, [(h - .110, t - .012), *arc, *gutter, (h - .012, t - .132), (h - wall - .008, t - .132), (h - wall - .008, t - .045), (h - .110, t - .030)], .03 - over, b.L - .1045, both=True)
    y = np.linspace(-h + .10, h - .10, 9 if b.near else 3)
    z = t - .016 + .014 * (1 - (y / h) ** 2)
    b.run("ROOF SHEET", mat, [*zip(y, z), *zip(y[::-1], z[::-1] - .018)], .03 - over, b.L - .06)
    if bows and b.near and mat == "body":                                             # white under it, whatever the truck's colour
        b.run("ROOF LINING", "plate_white", [*zip(y, z - .0175), *zip(y[::-1], z[::-1] - .0195)], .05, b.L - .10)
    if not bows and b.near:
        b.box("ROOF LINING", "plate_white", (.05, b.L - .10), (-h + wall + .004, h - wall - .004), (t - .092, t - .086), 0, seg=0)
    if b.v.close:
        for d in np.arange(.6, b.L - .3, .6) if bows else ():                                # hats, open upwards
            b.across("ROOF BOW", "galv", [(d - .034, t - .036), (d - .018, t - .036), (d - .013, t - .084), (d + .013, t - .084), (d + .018, t - .036), (d + .034, t - .036), (d + .034, t - .033), (d + .015, t - .033), (d + .010, t - .080), (d - .010, t - .080), (d - .015, t - .033), (d - .034, t - .033)], -h + wall + .006, h - wall - .006)
        b.rivets([(d, h - .075, t - .0057) for d in np.arange(.12 - over, b.L - .12, .15)], .006, look="z")
    elif bows and b.near and b.v.level == "near":
        for d in np.arange(1.2, b.L - .6, 1.2):
            b.box("ROOF BOW", "galv", (d - .02, d + .02), (-h + wall + .006, h - wall - .006), (t - .085, t - .035))


def cap(b: Closed, mat, d, z, zone=None):
    """A cast corner at the rear, where three rails meet: ``d``, ``z`` = from … to. It goes round as the post does."""
    e, y, r = d[1], b.h + .0025, .022
    o = [(d[0], b.h - .078), (d[0], y), *((e - r + r * math.sin(a), y - r + r * math.cos(a)) for a in np.linspace(0, math.pi / 2, b.v.pick(7, 3, 2))), (e, b.h - .078)]
    b.put(plate("CORNER CAP", mat, [(-q, w) for q, w in o], TOP, *z, .005 if b.v.close else 0), both=True, zone=zone)


def front(b: Closed, mat="body", trim="alu", z0=None, z1=None, r=.055, wall=.045):
    """The front wall and its rounded corner posts, cast corners at their ends."""
    h, whole, z0, z1 = b.h, z1 is None, FLOOR - .11 if z0 is None else z0, b.top - .02 if z1 is None else z1
    b.box("BOX FRONT", mat, (.008, wall), (-h + r + .02, h - r - .02), (z0, z1 - .05), 0, seg=0)
    if b.near:
        b.box("BOX LINING", "plate_white", (wall, wall + .006), (-h + .05, h - .05), (FLOOR, z1 - .06), 0, seg=0)
    arc = [(r - r * math.cos(a), h - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, b.v.pick(9, 4, 2))]
    b.upright("CORNER POST", trim, [(.0, h - r - .055), *arc, (r + .055, h), (r + .055, h - .010), (r, h - .014), (.014, h - r), (.014, h - r - .055)], z0, z1, both=True)
    if b.near:
        b.box("FRONT SILL", trim, (-.004, .03), (-h + r + .02, h - r - .02), (z0 - .03, z0 + .11), .010)
        b.box("FRONT RAIL", trim, (-.004, .05), (-h + r + .02, h - r - .02), (z1 - .115, z1 + .008), .014)
    if whole and b.near:                                                     # its casting: the post's own round, a little proud
        k = r + .006
        o = [(-.006, h - r - .075), *((r - k * math.cos(a), h - r + k * math.sin(a)) for a in np.linspace(0, math.pi / 2, b.v.pick(9, 4, 2))), (r + .075, h + .006), (r + .075, h - .05), (r, h - r)]
        b.put(plate("CORNER CAP", trim, [(-d, y) for d, y in o], TOP, b.top - .142, b.top + .001, .004 if b.v.close else 0), both=True)
    b.rivets([(r + .040, h, z) for z in np.arange(z0 + .1, z1 - .1, .15)], .006)
    b.rivets([(-.0005, s * (h - r - .040), z) for s in (1, -1) for z in np.arange(z0 + .16, z1 - .16, .15)], .006, both=False, look="front")


def joints(b: Closed, d0, d1, at, z0, z1, holes=(), pitch=2.0):
    """Where the wall's sheets meet: a thin filled joint, beside an opening and never in it."""
    if not b.near:
        return
    n = max(1, round((d1 - d0) / pitch))
    for d in np.linspace(d0, d1, n + 1)[1:-1]:
        near = [q for q in holes if q[0] - .07 < d < q[1] + .07]
        d = d if not near else near[0][1] + .12
        if d < d1 - .25 and not any(q[0] - .07 < d < q[1] + .07 for q in holes):
            b.box("PANEL JOINT", "grey", (d - .002, d + .002), (at - .002, at + .0006), (z0, z1), 0, both=True, seg=0)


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
    if style == "plain" and thick < .05:
        joints(b, d0, d1, at, .212, z1, holes)
    if style in ("plain", "posts"):
        b.rivets([(d, h - .010, z) for d in np.arange(d0 + .1, d1 - .05, .15) for z in (.200,) if free(d, .02)], .006)
        b.rivets([(d, h - .002, b.top - .072) for d in np.arange(d0 + .1, d1 - .05, .15)], .006)


def pressed(b, a, e, y, z0, z1, pitch, deep, mat, node="body"):
    """A sheet pressed into upright ribs, from d = a to e."""
    n = max(1, round((e - a) / pitch))
    p, o = (e - a) / n, []
    for q in range(n):
        u = a + q * p
        o += [(u, y), (u + .30 * p, y), (u + .48 * p, y - deep), (u + .82 * p, y - deep)] if b.near or n < 9 else [(u, y)] if not q else []
    b.upright("BOX SIDE RIBS", mat, [*o, (e, y), (e, y - deep - .008), (a, y - deep - .008)], z0, z1, both=True, node=node)


def frame(b: Closed, d, e, z0, z1, lip=.045, out=.008, mat="alu", seal=True, deep=.040, drip=True):
    """The frame round an opening in a side: its flange on the wall, a raised edge, screws, a strip above it the rain runs off."""
    y = b.h - .012
    if not b.near:
        return
    f = H.Face(b)
    if f.close:                                                              # a flat flange, and the raised edge the leaf closes against
        f.ring("SIDE DOOR FRAME", mat, d - lip, e + lip, z0 - lip, z1 + lip, lip, y - deep, y + .0035, .03, 5, bevel=.001)
        f.ring("SIDE DOOR FRAME", mat, d - .016, e + .016, z0 - .016, z1 + .016, .016, y - .010, y + out, .022, 4, bevel=.0015)
        q = (lip + .016) / 2
        us, zs = np.linspace(d, e, max(2, round((e - d) / .22) + 1)), np.linspace(z0, z1, max(2, round((z1 - z0) / .22) + 1))
        f.heads([(u, y + .0035, z) for u in us for z in (z0 - q, z1 + q)] + [(u, y + .0035, z) for z in zs for u in (d - q, e + q)], .0045)
    else:
        f.ring("SIDE DOOR FRAME", mat, d - lip, e + lip, z0 - lip, z1 + lip, lip, y - deep, y + out, .03, f.n(3, 2, 1))
    if seal:                                                                 # the rebate behind the leaf, with its rubber
        f.ring("SIDE DOOR SEAL", "rubber", d - .002, e + .002, z0 - .002, z1 + .002, .018, y - deep + .004, y - .035, .02, f.n(3, 1))
    if drip and e - d > .45 and not f.few:
        z = z1 + lip - .004
        f.along("DRIP RAIL", mat, [(y, z), (y + .004, z - .002), (y + .022, z - .006), (y + .024, z + .002), (y + .021, z + .002), (y + .005, z + .010), (y, z + .012)] if f.close else [(y, z), (y + .023, z - .005), (y, z + .012)], d - lip + .01, e + lip - .01)


def leaf(b: Closed, d, e, z0, z1, node, front=False, grip=True, mat="body", y=None, seal=False, out=0.0, thick=.034):
    """A leaf that turns about its rear edge (``front``: its front edge): a panel with a rubber all round, hinges there, at the other edge a handle in its pan whose bar goes up and down
    inside to a cam at each end; behind it a lining, a second rubber, a kick plate, the knob one gets out with. ``out`` = the handle folded out."""
    y, tall, wide = b.h - .012 if y is None else y, z1 - z0, e - d
    grip = grip and tall > .5 and wide > .40
    if not b.near:
        return b.box("SIDE DOOR", mat, (d + .008, e - .008), (y - .034, y + .006), (z0 + .008, z1 - .008), 0, both=True, node=node, seg=0)
    f = H.Face(b, node, flip=d + e if front else None)
    fix, n = f.on(), f.n(4, 2, 1)
    size, at = (H.PAN if wide > .62 else (.200, .120)), z0 + min(.62, tall * .5)
    hole = (H.pan_hole(d + .062, at, *size),) if grip else ()
    f.flat("SIDE DOOR", mat, rect(d + .012, z0 + .012, e - .012, z1 - .012, .016, n), y - thick, y + .006, hole, .0025)
    if not f.few:                                                            # an aluminium edge, the rubber at its outer side
        f.ring("SIDE DOOR SEAL", "rubber", d + .003, e - .003, z0 + .003, z1 - .003, .0105, y - (.010 if f.close else thick - .004), y + .0035, .022, n)
        if f.close:
            f.ring("DOOR EDGING", "alu", d + .0045, e - .0045, z0 + .0045, z1 - .0045, .0095, y - thick + .003, y - .010, .021, 3)
    f.flat("SIDE DOOR LINING", "plate_white", rect(d + .034, z0 + .034, e - .034, z1 - .034, .014, 1), y - thick - .004, y - thick + .001)
    if f.close:                                                              # the lip on its inside, a scuff plate, the emergency knob
        f.ring("SIDE DOOR SEAL", "rubber", d + .014, e - .014, z0 + .014, z1 - .014, .016, y - thick - .010, y - thick + .001, .016, 3, bevel=.003)
        if tall > 1.2:
            f.flat("DOOR KICK PLATE", "alu", rect(d + .050, z0 + .050, e - .050, z0 + .30, .006, 1), y - thick - .0055, y - thick - .003)
            f.heads([(u, y - thick - .0056, z) for u in np.linspace(d + .07, e - .07, 5) for z in (z0 + .062, z0 + .288)], .0045, out="in")
            f.rod("DOOR KNOB", "steel", [(d + .114, y - thick - .003, at), (d + .114, y - thick - .012, at)], .030, 16)
            f.rod("DOOR KNOB", "mark_green", [(d + .114, y - thick - .012, at), (d + .114, y - thick - .034, at), (d + .114, y - thick - .040, at)], (.021, .021, .013), 14)
    if seal:                                                                 # the rubber where two leaves meet
        f.box("SIDE DOOR SEAL", "rubber", (d - .010, d + .014), (y - .008, y + .009), (z0 + .012, z1 - .012), .004)
    if grip:
        H.pan(f, d + .062, at, y + .006, *size, out=out)
        if tall > 1.2:
            H.bolt_ends(f, fix, d + .062 + (.052 if size[0] > .26 else .040), z0, z1, y + .006)
    for z in ((z0 + .17, (z0 + z1) / 2 + .06, z1 - .17) if tall > 1.2 else (z0 + .13, z1 - .13)):
        H.hinge(f, fix, e, z, y + .006, (e + .006, y + .014), long=min(.125, wide * .24), tall=.080 if tall > .6 else .060)


def side_door(b: Closed, d, z1, mat="body", node="side_door_l", share=0.0, wide=.95, handle=True):
    """A door for people in the side: frame, leaf, a bar to pull oneself up by, a step below. ``d`` = its front edge. -> the hole."""
    h, z0, e = b.h, FLOOR + .03, d + wide
    y = h - .012
    frame(b, d, e, z0, z1)
    leaf(b, d, e, z0, z1, node, grip=handle, mat=mat)
    if b.near and handle:
        H.grab(H.Face(b), d - .09, y + .001, z0 + .35, z0 + .90, share)
    b.hinge(node, (e + .006, y + .014, 0), "z", 168, share)
    wall, usual = "left" if b.sides[0] > 0 else "right", ("deep", d + .10, e - .10)       # out when the door is open, else pushed in under the floor; none over a wheel
    for kind, a, c in [("usual", d, e)] if b.steps is None else [q for w, *q in b.steps if w == wall and d < (q[1] + q[2]) / 2 < e]:
        treads(b, *(usual if kind == "usual" else (kind, a, c)), 1.0 if share else 0.0)
    return d, e, z0, z1


def treads(b: Closed, kind, d, e, k):
    """A step below the floor, out by the share ``k``: "deep" = two treads, "slim" = one, where a wheel's side guard or a tank hangs."""
    h, y = b.h, .30 * k - .04
    if not b.near:
        if k:
            b.box("STEP TREAD", "alu", (d, e), (h - .30 + y, h - .02 + y), (-.24, -.21), 0, both=True, seg=0)
        return
    f = H.Face(b)
    a, c = h - .30 + y, h - .02 + y
    for z in (-.20, -.50) if kind == "deep" else (-.24 * k + .024,):
        if f.close:                                                          # a folded sheet with raised holes, its nose turned down
            f.along("STEP TREAD", "alu", [(a, z - .022), (a + .003, z - .022), (a + .003, z + .010), (c - .006, z + .010), (c - .003, z + .006), (c - .003, z - .022), (c, z - .022), (c, z + .008), (c - .006, z + .014), (a, z + .014)], d + .012, e - .012)
            holes = [(u, w, z + .0138) for j, w in enumerate(np.arange(a + .040, c - .030, .036)) for u in np.arange(d + .045 + .018 * (j % 2), e - .035, .036)]
            f.heads(holes, .0066, "alu", name="STEP GRIP", out="z")
            f.box("STEP EDGE", "yellow_hose", (d + .012, e - .012), (c - .0035, c + .002), (z - .014, z + .009), .001)
        else:
            f.box("STEP TREAD", "alu", (d + .012, e - .012), (a, c), (z - .015, z + .015))
            f.box("STEP EDGE", "yellow_hose", (d + .012, e - .012), (c - .002, c + .004), (z - .012, z + .012))
    for q, s in ((d, 1), (e, -1)):
        t = tuple(sorted((q, q + s * .010)))
        if kind == "deep":                                                   # cheeks that run in two rails under the floor
            f.upright("STEP SIDE", "chassis", [(t[0], a + .010), (t[1], a + .010), (t[1], c - .050), (t[0], c - .050)], -.525, .030)
            f.box("STEP RAIL", "galv", (q - s * .020, q + s * .014), (h - .60, h - .068), (.028, .052), .003)
            f.box("STEP SIDE", "chassis", (q - s * .012, q + s * .008) if s > 0 else (q + s * .008, q - s * .012), (a - .14, a + .02), (.030, .050), .002)     # the runner in its rail
            if f.close:
                f.upright("STEP SIDE", "chassis", [(q - s * .018, a + .060), (q + s * .012, a + .060), (q + s * .012, a + .070), (q - s * .018, a + .070)], -.30, .030)
                f.heads([(q + s * .014 + u, c - .050, z) for u in (0,) for z in (-.20, -.50)], .007, "steel", "bolt")
        elif k:                                                              # two arms that fold: a parallelogram
            zt = -.24 * k + .024
            for o in (0, .034) if f.close else (0,):                         # (they hang outside the truck's side guard)
                f.rod("STEP SIDE", "chassis", [(q + s * .006, h - .050 + o, .044), (q + s * .006, h - .16 + y + o, zt)], .011, 10, 5, flat=.6)
                if f.close:
                    for w, z in ((h - .050 + o, .036), (h - .16 + y + o, zt)):
                        f.rod("STEP SIDE", "steel", [(q - s * .006, w, z), (q + s * .020, w, z)], .010, 8)


# --------------------------------------------------------------------------------------------- the rear
def rear_frame(b: Closed, mat="alu", post=.075, head=.17, sill=.17, buffer=True, brow=None):
    """Posts, head with the high marker lamps and a strip the rain runs off, sill with its rubber, drains and buffers, cast corners. ``brow`` = (how far before the front wall, how high) the front marker lamps sit on a part over the cab. -> (half the opening, its lower edge, its upper edge)."""
    L, h, t, close = b.L, b.h, b.top, b.v.close
    y1, z0, z1 = h - post, FLOOR + .012, t - head
    o = [(L - .105, h - .002), (L - .012, h - .002), (L, h - .014), (L, h - post), (L - .030, h - post), (L - .030, h - post + .016), (L - .105, h - post + .016)]
    if close:                                                                # a rolled section: a round edge, a bead beside the doors
        o[1:4] = [(L - .016, h - .002), (L - .008, h - .0045), (L - .0025, h - .010), (L, h - .018), (L, h - post + .014), (L + .003, h - post + .011), (L + .003, h - post + .003), (L, h - post)]
    b.upright("REAR POST", mat, o, z0 - sill, t - .012, both=True)
    b.across("REAR HEAD", mat, [(L - .105, z1), (L - .030, z1), (L - .030, z1 - .014), (L, z1 - .014), *([(L, z1 + .012), (L + .016, z1 + .008), (L + .018, z1 + .014), (L + .003, z1 + .022), (L, z1 + .022)] if close else []), (L, t - .050), (L - .030, t - .004), (L - .105, t - .004)], -y1, y1)
    b.across("REAR SILL", mat, [(L - .105, z0 - sill), (L + .010, z0 - sill), (L + .022, z0 - sill + .016), (L + .022, z0 - .060), (L + .004, z0 - .044), (L + .004, z0), (L - .105, z0)], -y1, y1)
    if b.near:
        cap(b, mat, (L - .100, L + .0045), (t - .098, t + .002))
    for nm, kind, x, lens, a in (("outline_rear", "outline_rear", -L - .006, "lens_red", -1), ("outline_box", "outline_front", .004, "lens_white", 1)):
        b.lamp("END MARKER", nm + ".L", kind, (.022, .11, .042) if a < 0 else (.022, .042, .09), (x, h - .13 if a < 0 else h - .10, t - .075) if a < 0 or not brow else (brow[0], h - .10, brow[1]), (a, 0, 0), .008 if close else 0, lens, both=True)
    f = H.Face(b, rear=True)
    if close:                                                                # the lamps' rubber feet
        f.box("LAMP FOOT", "rubber", (h - .193, h - .067), (L - .002, L + .004), (t - .102, t - .048), .002)
    if not b.near:
        return y1, z0, z1
    face = L + .022                                                          # the sill: rubber along its edge, a folded grip on top, what drains the floor
    m = z0 - .060 - (sill - .076) / 2
    if buffer:
        n = 4 if close else 2                                                # a nearly closed row of blocks
        w = (y1 - .16) / n - .012
        for k in range(n):
            u = (k + .5) * (y1 - .16) / n
            f.box("SILL STRIP", "rubber", (u - w / 2, u + w / 2), (face - .002, face + .034), (m - .040, m + .040), .008, 1)
            if close:
                f.heads([(u + q * w * .3, face + .034, m) for q in (-1, 1)], .008, "steel", "bolt")
        H.buffer(f, h - .13, z0 - sill / 2 - .05, L + .020, .14, sill * .80)
    if close:
        for u in np.arange(.06, y1 - .02, .045):
            f.box("SILL GRIP", mat, (u - .003, u + .003), (L - .095, L - .050), (z0 - .001, z0 + .0015), 0, 0)
        for u in (.30, y1 - .10):
            f.rod("FLOOR DRAIN", "rubber", [(u, L - .050, z0 - sill + .004), (u, L - .050, z0 - sill - .045), (u, L - .044, z0 - sill - .058)], (.011, .011, .014), 10)
        f.heads([(u, L, z) for u in (h - .040,) for z in np.arange(z0 - sill + .06, t - .14, .30)], .0065, "steel")
    return y1, z0, z1


def double_doors(b: Closed, frame, mat="body", leaf=.032, bars=2, hinges=4, metal="galv", node="rear_door_l", share=0.0, panel=False, far=-267):
    """Two leaves in the rear frame: edge profile, rubbers, hinges round the post, lock bars with their bearings, cams, keepers and handles, the hook that holds them open."""
    L, (y1, z0, z1) = b.L, frame
    a, z0, z1 = .005, z0 + .010, z1 - .022
    H_, f = z1 - z0, L + .004                                                # f = the leaf's face, a little behind the posts' lips
    e, trim = f + .005, "alu" if metal == "galv" else metal
    if not b.near:
        b.box("BOX DOOR", mat, (f - leaf, f), (a + .010, y1 - .012), (z0 + .008, z1 - .008), 0, both=True, node=node, zone=2, seg=0)
        b.box("BOX LINING", "plate_white", (f - leaf - .006, f - leaf), (a + .03, y1 - .04), (z0 + .03, z1 - .03), 0, both=True, node=node, seg=0)
    else:
        q, fix = H.Face(b, node, rear=True), H.Face(b, rear=True)
        lip = .013                                                           # the rubber one sees round each leaf
        b.box("BOX DOOR", mat, (f - leaf, f), (a + lip + .006, y1 - .004 - lip - .006), (z0 + lip + .006, z1 - lip - .006), 0, both=True, node=node, zone=2, seg=0)
        q.ring("DOOR EDGING", trim, a + lip, y1 - .004 - lip, z0 + lip, z1 - lip, .034, f - leaf - .002, e, .010, 2 if q.close else 0, bevel=.0015)
        q.ring("DOOR SEAL", "rubber", a, y1 - .004, z0, z1, lip + .002, f - (.013 if q.close else leaf), f + .0005, .012, 2 if q.close else 0)
        if q.close:                                                          # the leaf's own edge, lips round it, the one below that lies on the sill
            q.ring("DOOR EDGING", trim, a + .002, y1 - .006, z0 + .002, z1 - .002, lip + .002, f - leaf, f - .013, .012, 2)
            for back in np.arange(.030, leaf - .010, .017):
                q.ring("DOOR SEAL", "rubber", a - .0005, y1 - .0025, z0 - .0005, z1 + .0005, .006, f - back - .007, f - back, .012, 1)
            b.box("DOOR SEAL", "rubber", (f - .016, f - .007), (a + .004, y1 - .008), (z0 - .0095, z0 + .003), .002, both=True, node=node)
            q.ring("DOOR SEAL", "rubber", a - .001, y1 - .002, z0 - .001, z1 + .001, .0045, f - .006, f + .0035, .012, 2, bevel=.001)
            q.ring("DOOR SEAL", "rubber", a + .0075, y1 - .0115, z0 + .0075, z1 - .0075, .003, f - .002, f + .003, .010, 2)
            q.heads([(u, e, z) for z in np.arange(z0 + .15, z1 - .1, .22) for u in (a + lip + .024, y1 - .004 - lip - .024)], .004, trim)
        b.box("BOX LINING", "plate_white", (f - leaf - .006, f - leaf), (a + .03, y1 - .04), (z0 + .03, z1 - .03), 0, both=True, node=node, seg=0)
        q.ring("DOOR SEAL", "rubber", a + .016, y1 - .026, z0 + .016, z1 - .016, .022, f - leaf - .020 if q.close else f - leaf - .016, f - leaf - .002, .02, 3 if q.close else 0, bevel=.005)
        q.flat("DOOR KICK PLATE", "alu", rect(a + .055, z0 + .055, y1 - .065, z0 + .30, .006, 1), f - leaf - .0085, f - leaf - .005)
        if q.close:
            q.heads([(u, f - leaf - .0086, z) for u in np.linspace(a + .08, y1 - .09, 6) for z in (z0 + .067, z0 + .288)], .0045, out="in")
            if leaf > .05:                                                   # a thick leaf: a second lip, against the cold
                q.ring("DOOR SEAL", "rubber", a + .044, y1 - .054, z0 + .044, z1 - .044, .012, f - leaf - .013, f - leaf - .004, .016, 2, bevel=.003)
        b.box("DOOR SEAL", "rubber", (f - .016, e + .003), (-.0085, .0085), (z0, z1), .004, node=node)
        if panel and q.close:
            for z in np.linspace(z0, z1, 4)[1:-1]:
                b.box("DOOR EDGING", "alu", (f, e), (a + .03, y1 - .035), (z - .03, z + .03), .003, both=True, node=node)
    P = (L + .045, b.h + .012)                                               # the hinge pin stands off, so the leaf lies along the side when open
    if not b.near:
        for z in np.linspace(z0 + .16, z1 - .16, hinges):
            b.box("BOX HINGE", metal, (e, e + .010), (y1 - .26, y1 + .008), (z - .030, z + .030), 0, both=True, node=node, seg=0)
        for y in (.115, .56 * y1):
            b.rod("LOCK BAR", metal, [(e + .026, y, z0 - .030), (e + .026, y, z1 + .034)], .0145, 6, both=True, node=node)
    else:
        for z in np.linspace(z0 + .16, z1 - .16, hinges):
            H.strap_hinge(q, fix, y1, b.h, f + .0005, L, (P[1], P[0]), z, trim)
            if q.close:                                                      # the plate its fixed half stands on, bolted to the post's side
                w = H.Face(b)
                w.flat("BOX HINGE", trim, rect(L - .098, z - .070, L - .020, z + .070, .008, 2), b.h - .003, b.h + .0055, bevel=.001)
                w.heads([(L - .088 + .0 * s, b.h + .0055, z + s * .020) for s in (1, -1)], .0085, "steel", "bolt")
        for k, y in enumerate((.105, .56 * y1)[:bars] if bars > 1 else (.16,)):              # (not over the middle of the red tape)
            H.lock_bar(q, fix, y, f + .0005, z0, z1, z0 + (.40, .57)[k], "bar_zinc" if metal == "galv" else metal, L + .0045)
        H.holder(H.Face(b), L - y1 - .035, .096, b.h - .002, share)                  # the hook on the side that holds the leaf
    b.hinge(node, (*P, 0), "z", far, share)


def roller_door(b: Closed, frame, is_open=False, mat="plate_white"):
    """A door of slats that runs up under the roof: guides with their rails, the curtain, the shaft whose spring carries it, its foot with rubber, lock, step handles and strap."""
    L, (y1, z0, z1), close = b.L, frame, b.v.close
    back = L - 2.0 if b.L > 2.4 else .2
    d, pitch, inner = L - .036, .098 if close else .196, y1 - .012
    if close:                                                                # a channel each: the slats' rollers run in it
        b.upright("ROLLER GUIDE", "alu", [(L - .012, y1 + .004), (L - .012, y1 - .046), (L - .017, y1 - .046), (L - .017, y1 - .004), (L - .068, y1 - .004), (L - .068, y1 - .042), (L - .073, y1 - .042), (L - .073, y1 + .004)], z0, z1, both=True)
        b.run("ROLLER GUIDE", "alu", [(y1 - .004, z1 - .118), (y1 - .046, z1 - .118), (y1 - .046, z1 - .113), (y1 - .010, z1 - .113), (y1 - .010, z1 - .062), (y1 - .046, z1 - .062), (y1 - .046, z1 - .057), (y1 - .004, z1 - .057)], back, L - .075, both=True)
        b.rivets([(L - .0119, y1 - .030, z) for z in np.arange(z0 + .12, z1 - .1, .30)], .005, look="x")
    else:
        b.box("ROLLER GUIDE", "alu", (L - .075, L - .012), (y1 - .045, y1 + .004), (z0, z1), .005, both=True)
        b.box("ROLLER GUIDE", "alu", (back, L - .075), (y1 - .045, y1 - .010), (z1 - .115, z1 - .060), .005, both=True)
    if b.near:                                                               # the spring on its shaft, at the far end of the rails
        x = back - .06
        b.rod("ROLLER SHAFT", "steel", [(x, -y1 + .02, z1 - .10), (x, y1 - .02, z1 - .10)], .012, 8)
        b.rod("ROLLER SHAFT", "dark", [(x, .10, z1 - .10), (x, .75, z1 - .10)], .033, 14)
        for s in (1, -1):
            b.rod("ROLLER SHAFT", "alu", [(x, s * (y1 - .10), z1 - .10), (x, s * (y1 - .06), z1 - .10)], .055, 14)
    if is_open:                                                              # the curtain lies under the roof
        if close:
            ds = np.arange(back + .02, L - .16, pitch)
            for u in ds:
                b.box("ROLLER DOOR", mat, (u, u + pitch - .004), (-inner, inner), (z1 - .096, z1 - .080), .004)
        else:
            b.box("ROLLER DOOR", mat, (back, L - .16), (-inner, inner), (z1 - .100, z1 - .075), 0, seg=0)
        z0 = z1 - .13
    else:
        n = max(2, int((z1 - z0 - .10) / pitch)) if b.near else 1
        zs = np.linspace(z0 + .10, z1, n + 1)
        o = []
        for a, c in zip(zs, zs[1:]):
            o += [(d + .004, a + .003), (d + .006, a + .008), (d + .012, a + .013), (d + .0145, a + .022), (d + .0145, c - .018), (d + .012, c - .009), (d + .006, c - .005), (d + .004, c - .003)] if close else [(d + .006, a + .008), (d + .014, a + .018), (d + .014, c - .014), (d + .006, c - .004)] if b.near else [(d + .012, a), (d + .012, c)]
        b.across("ROLLER DOOR", mat, [(d - .008, zs[0]), *o, (d - .008, zs[-1])], -inner, inner, zone=2)
    b.box("ROLLER FOOT", "alu", (d - .012, d + .022), (-inner, inner), (z0 + .012, z0 + .105), .006)
    if b.near:
        f, w = H.Face(b, rear=True), d + .022
        b.box("ROLLER RUBBER", "rubber", (d - .010, d + .016), (-inner, inner), (z0, z0 + .014), .004)
        if close:
            b.across("ROLLER FOOT", "alu", [(w - .001, z0 + .014), (w + .006, z0 + .014), (w + .008, z0 + .020), (w - .001, z0 + .024)], -inner, inner)
            b.rivets([(w, u, z0 + .098) for u in np.linspace(-inner + .05, inner - .05, 16)], .005, both=False, look="x")
        with b.only(1):                                                      # the lock: its plate, a bar one lifts and turns, the hook that goes in the sill
            f.flat("ROLLER LOCK", "stainless", rect(-.125, z0 + .018, .125, z0 + .103, .010, f.n(3, 1)), w - .001, w + .004, bevel=.001)
            f.box("ROLLER LOCK", "galv", (-.026, .026), (w + .003, w + .020), (z0 - .012 if not is_open else z0 + .020, z0 + .094), .005, 2)
            f.rod("ROLLER LOCK", "galv", [(0, w + .010, z0 + .062), (0, w + .032, z0 + .062)], .011, 12)
            f.flat("ROLLER LOCK", "galv", [(-.012, z0 + .052), (-.012, z0 + .072), (.150, z0 + .070), (.150, z0 + .054)], w + .024, w + .033, bevel=.002)
            f.box("ROLLER LOCK", "black", (.075, .165), (w + .018, w + .039), (z0 + .047, z0 + .077), .008, 2)
            if close and not is_open:                                        # what the hook goes in, on the sill
                f.flat("LOCK KEEPER", "bar_cast", rect(-.045, z0 - .046, .045, z0 + .004, .006, 2), L + .003, L + .009, bevel=.001)
                f.heads([(u, L + .009, z0 - .024) for u in (-.032, .032)], .0072, "steel", "bolt")
            if close:
                f.heads([(u, w + .004, z) for u in (-.108, .108) for z in (z0 + .032, z0 + .090)], .006, "steel", "bolt")
        f.box("ROLLER HANDLE", "black", (.46, .64), (w - .001, w + .004), (z0 + .026, z0 + .094), .004)      # a step that is a handle too
        f.along("ROLLER HANDLE", "black", [(w, z0 + .070), (w + .034, z0 + .070), (w + .036, z0 + .086), (w + .030, z0 + .086), (w + .028, z0 + .077), (w, z0 + .078)], .475, .625)
        with b.only(1):                                                      # the strap one pulls it down with
            f.flat("ROLLER STRAP", "black", [(.315, z0 + .050), (.345, z0 + .050), (.347, z0 - .08), (.349, z0 - .30), (.319, z0 - .30), (.317, z0 - .08)] if is_open else [(.315, z0 + .050), (.345, z0 + .050), (.345, z0 + .014), (.315, z0 + .014)], w + .002, w + .006)
            f.box("ROLLER STRAP", "galv", (.308, .352), (w, w + .010), (z0 + .036, z0 + .060), .003)
            if close and is_open:                                            # (shut, it is tucked in behind the curtain)
                f.rod("ROLLER STRAP", "black", [(.334, w + .004, z0 - .29), (.334, w + .004, z0 - .335)], .012, 10)


def rear(b: Closed, kind, is_open, frame_mat="alu", **kw):
    """The rear with the doors that are asked for: "double" or "roller"."""
    fr = rear_frame(b, frame_mat, **{k: kw.pop(k) for k in ("post", "head", "sill", "buffer", "brow") if k in kw})
    if kind == "roller":
        roller_door(b, fr, is_open)
    else:
        double_doors(b, fr, share=1.0 if is_open else 0.0, **kw)
    return fr


# --------------------------------------------------------------------------------------------- cloth
def cloth(b: Closed, d0, d1, y, z0, z1, step=.62, straps=True, billow=.016):
    """A tarpaulin wall on the left: it stands out a little between its straps; a buckle and a hook at the foot of each."""
    n, foot = max(2, round((d1 - d0) / step)), z0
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
        z0 = foot + max(0.0, b.tyre_at(q, .03) - foot + .040)                 # (over a tyre the hook sits higher)
        b.box("STRAP", "black", (q - .022, q + .022), (y - .002, y + .007), (z0 - .010, z1), 0, both=True, seg=0)
        b.box("STRAP BUCKLE", "steel", (q - .030, q + .030), (y + .004, y + .024), (z0 - .01, z0 + .085), .005, both=True)
        if b.v.close:
            b.box("STRAP BUCKLE", "steel", (q - .020, q + .020), (y + .020, y + .032), (z0 + .030, z0 + .120), .005, both=True)
        b.box("STRAP HOOK", "steel", (q - .024, q + .024), (y - .03, y + .013), (z0 - .040, z0 - .005), .004, both=True)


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
        z0 += max(0.0, b.tyre_at(d0 + wide / 2, wide / 2) - z0 + .16)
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
def pallets(b: Closed, d0, d1, high=1.75, kind="cartons", inside=2.40, rows=None):
    """Euro pallets (1.20 x 0.80 x 0.144 m) from front to rear, two beside each other where there is room, their loads of different heights."""
    rows = rows or (2 if b.w > 2.5 else 1)                                   # (a van's box takes one row of them)
    inside = min(inside, 1.20 * rows + .02)
    n = int((d1 - d0) / .82)
    if not b.near:                                                           # traffic: one block, one step in it
        e, mat = d0 + .82 * n, "carton" if kind == "cartons" else CRATES[0]
        b.box("PALLET", "wood", (d0, e), (-inside / 2, inside / 2), (FLOOR, FLOOR + .144), 0, seg=0)
        for a, c, k in ((d0, (d0 + e) / 2, 1), ((d0 + e) / 2, e, .85)):
            b.box("CARTONS" if kind == "cartons" else "CRATES", mat, (a, c), (-inside / 2, inside / 2), (FLOOR + .144, FLOOR + .144 + high * k), 0, seg=0)
        return
    for k in range(n):
        for s in range(rows):
            d, y = d0 + .82 * k + .41, (inside / 4 + .001) * (1 if s else -1) if rows > 1 else 0
            pallet(b, d, y)
            pick = (7 * k + 4 * s) % 5
            if kind == "crates":
                crates(b, d, y, 5 if high > 1.75 and pick != 2 else 4, pick)
            else:
                cartons(b, d, y, high * (1, .82, .93, .70, .88)[pick], pick)


def cages(b: Closed, d0, d1, high=1.70, inside=2.40, bars=True):
    """Roll cages (0.72 x 0.80 x 1.70 m) from front to rear, three beside each other: a base on four wheels, wire on three sides, cartons in them; a bar across now and then holds them."""
    n = int((d1 - d0) / .84)
    if not b.near:
        b.box("CAGE LOAD", "carton", (d0, d0 + .84 * n), (-inside / 2 + .02, inside / 2 - .02), (FLOOR + .2, FLOOR + high * .8), 0, seg=0)
        return
    close, high = b.v.close, min(high, b.top - FLOOR - .30)
    see = lambda k, s: k > n - 3 or abs(s) > 0                                # noqa: E731  (what stands in the middle further in is hidden: no wire)
    for k in range(n):
        d = d0 + .84 * k + .41
        for s in (-1, 0, 1):
            y, z = s * (inside / 3 - .005), FLOOR + .17
            a, e, p, q = d - .39, d + .39, y - .35, y + .35
            b.box("CAGE BASE", "galv", (a, e), (p, q), (z - .03, z), 0, seg=0)
            for u in (a + .06, e - .06) if close else ():
                for w in (p + .06, q - .06):
                    b.rod("CAGE WHEEL", "rubber", [(u, w - .014, FLOOR + .060), (u, w + .014, FLOOR + .060)], .060, 10)
                    b.box("CAGE WHEEL", "steel", (u - .02, u + .02), (w - .02, w + .02), (FLOOR + .055, z - .029), 0, seg=0)
            if not close:
                b.box("CAGE WHEEL", "dark", (a + .02, e - .02), (p + .03, q - .03), (FLOOR, z - .029), 0, seg=0)
            out = (p, q) if close or k > n - 3 else (q,) if s > 0 else (p,) if s < 0 else ()       # (from further off: only what the open side shows)
            kind = (k * 2 + s + 1) % 3                                       # three kinds: wire all round · boards below · boards with half doors at the open side
            board = ("wood", "wood", "yellow_hose")[kind]
            for u, w in ((u, w) for u in (a, e) for w in out):
                b.rod("CAGE FRAME", "galv", [(u, w, z - .02), (u, w, FLOOR + high)], .013, 6 if close else 3)
                if close:
                    b.box("CAGE BUMPER", "black", (u - .020, u + .020), (w - .020, w + .020), (z - .032, z + .004), 0, seg=0)
            if see(k, s):
                low = z + (high - .17) * .48 if kind else z
                for w in out:
                    b.rod("CAGE FRAME", "galv", [(a, w, FLOOR + high), (e, w, FLOOR + high)], .013, 6 if close else 3)
                    if kind:
                        b.box("CAGE BOARD", board, (a + .012, e - .012), (w - .004, w + .004), (z + .012, low), 0, seg=0)
                        b.rod("CAGE FRAME", "galv", [(a, w, low + .010), (e, w, low + .010)], .010, 6 if close else 3)
                    for h in np.arange(low + .25, FLOOR + high - .05, .25 if close else .60):
                        b.rod("CAGE WIRE", "galv", [(a, w, h), (e, w, h)], .004, 4 if close else 3)
                    for u in np.arange(a + .13, e - .05, .13) if close else ():        # (they lie on the others, welded)
                        b.rod("CAGE WIRE", "galv", [(u, w + .0074, low), (u, w + .0074, FLOOR + high)], .0035, 4)
                if len(out) > 1:
                    if kind == 2:                                            # half doors, one open on its hinge above
                        b.box("CAGE DOOR", board, (e - .004, e + .004), (p + .004, q - .004), (z + .02, low), 0, seg=0)
                        b.rod("CAGE FRAME", "galv", [(e, p, low + .015), (e, q, low + .015)], .010, 6 if close else 3)
                    else:
                        for h in ((.36, .60, .84) if close else (.60,)):
                            b.rod("CAGE FRAME", "galv", [(e, p, FLOOR + high * h), (e, q, FLOOR + high * h)], .010 if h == .60 else .006, 6 if close else 3)
            full = (.95, .70, .84, .60)[(k * 3 + s + 1) % 4] * (high - .20)
            if not close:
                b.box("CAGE LOAD", "carton", (a + .03, e - .03), (p + .03, q - .03), (z - .001, z + full), 0, seg=0)
            else:                                                            # two stacks of different height, cartons of three sizes
                for side_, share_ in ((0, 1.0), (1, (.62, .88, .40)[(k + s) % 3])):
                    u0 = p + .035 if not side_ else y + .006
                    h, j = z - .001, 0
                    while h < z + full * share_ - .10:
                        t = (.31, .22, .26)[(j + k + side_) % 3]
                        t = min(t, z + high - .20 - h)
                        o = .012 * ((j * 3 + k) % 4)
                        b.box("CAGE LOAD", "plate_white" if (j + k + s + side_) % 5 == 3 else "carton", (a + .03 + o, e - .075 + o), (u0 + .004 * (j % 2), u0 + .300), (h, h + t - .003), 0, seg=0)
                        b.box("CAGE LABEL", "plate_white", (e - .076 + o, e - .0735 + o), (u0 + .07, u0 + .17), (h + t * .35, h + t * .70), 0, seg=0) if (j + side_) % 2 == 0 else None
                        h, j = h + t, j + 1
        if bars and (k % 4 == 3 or k == n - 1):
            y = min(inside / 2, b.h - (.069 if inside > 2.41 else .047))
            for h in (FLOOR + .62, FLOOR + 1.1):
                b.rod("CARGO BAR", "alu", [(d + .420, -y + .03, h), (d + .420, y - .03, h)], .015, 10 if close else 5)
                for s in (1, -1):                                            # sprung feet in a track on the wall
                    b.box("CARGO BAR", "black", (d + .400, d + .440), (min(s * y, s * (y - .045)), max(s * y, s * (y - .045))), (h - .020, h + .020), 0, seg=0)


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
        b.box("CARTONS", "carton", (d - .39, d + .39), (y - .575, y + .575), (z, z + high), 0, seg=0)
        if b.near:
            for q in range(1, n):
                b.box("CARTON JOINT", "dark", (d - .392, d + .392), (y - .577, y + .577), (z + q * t - .004, z + q * t + .004), 0, seg=0)
        return
    for q in range(n):
        nx, ny = ((2, 3), (2, 2))[(q + pick) % 2]
        for i in range(nx):
            for j in range(ny):
                a, w = .78 / nx, 1.15 / ny
                b.box("CARTONS", "carton", (d - .39 + a * i + .003, d - .39 + a * (i + 1) - .003), (y - .575 + w * j + .003, y - .575 + w * (j + 1) - .003), (z + t * q + .002, z + t * (q + 1) - .002), 0, seg=0)
                b.box("CARTON TAPE", "tape", (d - .39 + a * (i + .5) - .025, d - .39 + a * (i + .5) + .025), (y - .575 + w * j + .002, y - .575 + w * (j + 1) - .002), (z + t * q + .004, z + t * (q + 1) - .0015), 0, seg=0)


CRATES = ("lens_red", "mark_green", "yellow_hose", "grey", "tape")


def crates(b, d, y, layers, pick, last=True):
    """Bottle crates (0.40 x 0.30 x 0.29 m), eight to a layer."""
    z, mat = FLOOR + .144, CRATES[pick]
    seen = (1, -1) if abs(y) < .3 else (1,) if y > 0 else (-1,)              # (two rows: the inner sides look at the wall between them)
    for q in range(layers):
        zz = z + .29 * q
        if not b.v.close:
            b.box("CRATES", mat, (d - .395, d + .395), (y - .595, y + .595), (zz + .006, zz + .284), 0, seg=0)
            continue
        for s in (1, -1):                                                    # what one sees: the two long faces and the ends
            for j in range(4):
                a = y - .60 + .30 * j
                b.box("CRATES", mat, (d + s * .20 - .197, d + s * .20 + .197), (a + .003, a + .297), (zz + .004, zz + .284), .004, seg=0)
                if s > 0 and last:                                           # (the others look at the next pallet)
                    b.box("CRATE GRIP", "dark", (d + s * .3905, d + s * .3985), (a + .09, a + .21), (zz + .205, zz + .245), 0, seg=0)
        for i in range(2):
            for s in seen:
                q0 = d - .40 + .40 * i
                b.box("CRATE GRIP", "dark", (q0 + .13, q0 + .27), (y + s * .5905, y + s * .5985), (zz + .205, zz + .245), 0, seg=0)
        for s in seen:                                                       # the rim and the foot stand proud of the pierced walls, dark slots between
            for u, w in ((.262, .286), (.004, .030)):
                b.box("CRATE RIM", mat, (d - .3995, d + .3995), (y + s * .5985 - .0025, y + s * .5985 + .0010), (zz + u, zz + w), 0, seg=0)
            for i in range(2):
                b.box("CRATE SLOT", "dark", (d - .365 + .40 * i, d - .035 + .40 * i), (y + s * .5965, y + s * .5980), (zz + .085, zz + .170), 0, seg=0)
                for u in (-.075, .035):
                    b.box("CRATE SLOT", mat, (d - .18 + .40 * i + u, d - .14 + .40 * i + u), (y + s * .5965, y + s * .5984), (zz + .080, zz + .175), 0, seg=0)
        if q == layers - 1:
            caps = []
            for i in range(8):
                for j in range(12) if len(seen) > 1 else range(6, 12) if y > 0 else range(6):
                    caps.append((-(d - .35 + .10 * i), y - .55 + .10 * j, zz + .289))
            b.put(H.heads("BOTTLE CAP", "steel", caps, (0, 0, 1), .0135, "cap"))


def loading(b: Closed, v, d0, d1, is_open, **kw):
    """The load, only where one can see it: a closed body has none, so all closed ones are one shape."""
    if is_open and v.cargo == "cages":
        cages(b, d0, d1, inside=kw.get("inside", 2.40), bars=False)               # (between open sides nothing holds a bar)
    elif is_open and v.cargo != "none":
        pallets(b, d0, d1, min(1.75, b.top - FLOOR - .45), **kw)
