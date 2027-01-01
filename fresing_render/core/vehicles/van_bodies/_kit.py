"""What the bodies on a chassis van share (task 0887e, no Blender): their fields and limits, and ``Shell`` = a closed body that stands on the
frame, or low between the wheels of a platform cab.

Bodies that a truck has too are the truck's own (``bodies/``) with a van's width; nothing is drawn twice.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..bodies import _closed as C
from ..bodies._closed import FLOOR, SUB, Closed
from ..kit import rect
from ..truck_frame import Field, Option
from ..van_frame import Body, Number
from .. import van_space as VS

REAR = {"at_rear": ("lamps",)}
WIDE = Number("width", "Width", 2.00, 2.30, .05)
SIDES = Number("side_height", "Drop sides", .30, .60, .10)
ON_FRAME = (("-platform", "This body stands on a frame, a platform cab has none"), ("-own_frame", "The classic pick-up has its own bed over the engine"))
NEEDS_LOW = "needs a platform cab: a frame would stand in its floor"
BUFFER = .097                              # extent of the rear fittings, including the door handles
OVER = .08                                 # metres between the cab's roof and what reaches over it
DOWN = .20                                 # how much lower a low body's floor lies than one on a frame


def truck_values(v, module, **overrides):
    """Use the truck's standard fittings for choices the van does not offer."""
    from ..modular import Values, first
    defaults = {f.id: first(f) for f in module.fields}
    return Values(module, {**defaults, **v._got, **overrides}, v.level, v.split)


def body(i, label, make, **kw):
    """A body on a van: as a truck's, with what is the same for all."""
    kw.setdefault("usual", REAR)
    kw.setdefault("asks", ("bed",))
    kw.setdefault("needs", ON_FRAME)
    kw["asks"] = tuple(dict.fromkeys(("bed", *kw["asks"])))
    return Body(i, label, lambda v: make(v) if v.near else lighter(make(v)), **kw)


def lighter(m, most=690):
    """In traffic: what shows least from its largest side goes first, on both sides at once; lamps and the skin stay."""
    def shows(p):
        a, b, c = np.sort(np.ptp(p.V, axis=0))
        return round(float(b * c), 4)
    left = sum(len(p.T) for p in m.parts)
    for much in sorted({shows(p) for p in m.parts if not p.lamp}):
        if left <= most:
            break
        out = {id(p): len(p.T) for p in m.parts if not p.lamp and shows(p) == much}
        left -= sum(out.values())
        m.parts = [p for p in m.parts if id(p) not in out]
    return m


def tall_enough(v, usual, need, under=0.0) -> float:
    """The height it has when nobody chose one: the usual one, or as high as what stands over this cab needs (its top ``under`` below the body's)."""
    return max(usual, math.ceil((over_cab(v) + need + under) / .05 - 1e-6) * .05)


def one(i, label, *options):
    """A choice of one: (id, its words, how often it is seen)."""
    return Field(i, label, tuple(Option(*o) for o in options))


def high(lo, hi, usual=None):
    return Number("height", "Height", lo, hi, .05)


def over_cab(v, down=0.0) -> float:
    """From which height on a body may reach over the cab (its own z)."""
    return round(v.cab_roof - v.frame_z + OVER + down, 4)


def behind(front, floor):
    """A floor whose first ``front`` metres the winch takes."""
    return replace(floor, front=-front, strong=tuple(p for p in floor.strong if p[0] <= -front), lash=tuple(p for p in floor.lash if p[0] <= -front))


def doors_out(v) -> float:
    """How much wider it is for its doors: hinges and handles, or a leaf that stands open."""
    return .50 if v.open in ("side", "all") and v.side_door != "none" else .42 if v.open in ("rear", "all") else .06


def clear_roof(lay, what, need, top, *fields):
    """The sentences when ``what`` over the cab has no room: ``top`` = its upper edge above the frame, ``need`` = metres it needs."""
    room = lay.floor + top - lay.roof.high - lay.up - OVER
    if room < need - 1e-6:
        yield f"{what} needs {VS.full(need)} above the cab; {VS.spare(room)} are free", fields
    elif any(p.field == "on_roof" for p in lay.puts):
        yield f"{what} takes the place over the cab: nothing else fits on its roof", ("on_roof", *fields)


def wheel_house(v) -> tuple:
    """Of a low body: (d of the axle, radius of the arch, half the way between the wheel boxes)."""
    return v.wheelbase + v.cab_back - v.gap, max(v.tyre_r + .075, .42), .40 if v.drive == "twin" else .66


class Shell(Closed):
    """A closed body. ``low``: its floor lies ``DOWN`` lower than on a frame, its walls are cut round the wheels; it is drawn as one on a
    frame and set down at the end (``finish``)."""
    def __init__(self, v, top, w=2.10, low=False):
        self.low, self.down = low, DOWN if low else 0.0
        super().__init__(v, top - SUB + self.down, w)
        if low:
            self.axle, self.arch, self.inner = wheel_house(v)
            self.mid = v.axle_z - v.frame_z + DOWN                          # z of the axle, while it is drawn

    @property
    def cut(self):
        """The wheel arch's edge from front to rear (d, z), above the wall's foot."""
        z0 = FLOOR - .11
        a = math.asin(max(-1, min(1, (z0 - self.mid) / self.arch)))
        return [(self.axle - self.arch * math.cos(t), self.mid + self.arch * math.sin(t)) for t in np.linspace(a, math.pi - a, self.v.pick(24, 14, 5))]

    def wheel_boxes(self):
        """The housings that stand in the load space."""
        z1, r = self.mid + self.arch + .02, self.arch + .02
        self.box("WHEEL BOX", "galv", (self.axle - r, self.axle + r), (self.inner, self.h - .045), (FLOOR - .02, z1), .02, both=True)
        if self.near:
            self.box("WHEEL BOX LINER", "black", (self.axle - r + .02, self.axle + r - .02), (self.inner + .02, self.h - .10), (FLOOR - .025, FLOOR + .02), 0, both=True, seg=0)

    def floor(self, mat="plywood"):
        if not self.low:
            return C.base(self, floor=mat)
        L, h, r = self.L, self.h, self.arch + .02
        self.zone = 0
        for d0, d1 in ((.05, self.axle - r), (self.axle + r, L - .06)):          # beams before and behind the wheels, a bent one between
            if d1 - d0 > .15:
                self.box("LOW BEAM", "chassis", (d0, d1), (.42, .50), (.055, .148), .008, both=True)
                for d in np.arange(d0 + .10, d1 - .05, .45) if self.near else ():
                    self.box("CROSS BEARER", "chassis", (d - .020, d + .020), (-h + .06, h - .06), (.095, .149), 0, seg=0)
        self.zone = 1
        self.box("BODY FLOOR", mat, (.03, L - .04), (-self.inner, self.inner), (.150, FLOOR), 0, seg=0)
        for d0, d1 in ((.03, self.axle - r), (self.axle + r, L - .04)):
            if d1 - d0 > .05:
                self.box("BODY FLOOR", mat, (d0, d1), (self.inner, h - .05), (.150, FLOOR), 0, both=True, seg=0)
        self.wheel_boxes()
        for d0, d1 in ((.06, self.cut[0][0] - .03), (self.cut[-1][0] + .03, L - .09)):
            if d1 - d0 > .06:
                self.run("SIDE SILL", "alu", [(h - .060, .062), (h - .016, .062), (h - .002, .072), (h - .002, .150), (h - .010, .158), (h - .010, .212), (h - .030, .212), (h - .030, FLOOR), (h - .060, FLOOR)], d0, d1, both=True)
        lip = self.cut
        out = [(self.axle + (d - self.axle) * (1 + .035 / self.arch), self.mid + (z - self.mid) * (1 + .035 / self.arch)) for d, z in lip]
        self.across("WHEEL ARCH", "black", [*lip, *out[::-1]], h - .040, h + .006, both=True)
        n = [d for d in np.linspace(.45, L - .45, max(2, math.ceil((L - .9) / 2.9) + 1)) if abs(d - self.axle) > self.arch + .10] or [.45]
        C.markers(self, [-float(d) for d in n], h + .006, .108, 4)

    def side(self, holes=(), style="plain", mat="body", d0=.07, **kw):
        """One wall, behind its rails (``only``)."""
        if not self.low:
            return C.wall(self, style, holes, mat=mat, d0=d0, **kw)
        d1, z0, z1, at = self.L - .09, FLOOR - .02, self.top - .10, self.h - .012
        arc = [(d, max(z0, z)) for d, z in self.cut if z > z0]
        line = [(d0, z0), *arc, (d1, z0), (d1, z1), (d0, z1)]
        cut = [rect(a, c, e, f, .012, 2) for a, e, c, f in holes]
        self.across("BOX WALL", mat, line, at - .030, at, both=True, holes=cut)
        if self.near:
            self.across("BOX LINING", "plate_white", line, at - .035, at - .030, both=True, holes=cut)
        self.rivets([(d, self.h - .002, self.top - .105) for d in np.arange(d0 + .1, d1 - .05, .15)], .006)

    def finish(self, boxes=(), logo=True):
        if self.low and not boxes:
            boxes = [((0, self.L), (-self.h, self.h), (.07, self.top))]
        m = super().finish(boxes, logo)
        return lowered(m, self.down) if self.low else m


def lowered(m, down):
    """A finished body set down by ``down``."""
    from dataclasses import replace
    t = (0.0, 0.0, -down)
    m.parts = [p.moved(t=t) for p in m.parts if p.name != "DOOR HOLDER"]
    m.lamps = [replace(q, at=(q.at[0], q.at[1], q.at[2] - down)) for q in m.lamps]
    m.boxes = [(s, (a[0], a[1], a[2] - down)) for s, a in m.boxes]
    m.logo = [(s, x, z - down, *more) for s, x, z, *more in m.logo]
    m.doors = {n: replace(d, pivot=(d.pivot[0], d.pivot[1], d.pivot[2] - down)) for n, d in m.doors.items()}
    m.far = [p.moved(t=t) for p in m.far]
    return m


# what a low shell asks for
LOW_ASKS = ("wheelbase", "cab_back", "gap", "tyre_r", "axle_z", "frame_z", "drive", "form")


def slide_door(b: Shell, d, z1, wide=.80, node="slide_door_l", share=0.0, window=False, mat="body"):
    """A door that slides to the rear on the outside of the wall, on a rail above and one below. ``d`` = its front edge. -> its hole."""
    z0, e, y = FLOOR + .02, d + wide, b.h - .012
    b.across("SIDE DOOR FRAME", "alu", rect(d - .035, z0 - .035, e + .035, z1 + .035, .03, 3), y - .040, y + .003, both=True, holes=(rect(d, z0, e, z1, .02, 3),))
    pane = rect(d + .14, (z0 + z1) / 2 + .08, e - .14, z1 - .16, .05, 4)
    b.across("SLIDE DOOR", mat, rect(d - .030, z0 - .010, e + .030, z1 + .028, .03, 3), y + .005, y + .033, both=True, node=node, holes=(pane,) if window else (), bevel=.004 if b.v.close else 0)
    if window:
        b.across("DOOR WINDOW", "glass", pane, y + .012, y + .018, both=True, node=node)
        if b.near:
            b.across("WINDOW RUBBER", "black", rect(d + .125, (z0 + z1) / 2 + .065, e - .125, z1 - .145, .06, 4), y + .004, y + .036, both=True, node=node, holes=(pane,))
    for z in (z1 + .055, z0 - .045):
        b.box("SLIDE RAIL", "alu", (d - .06, e + wide + .02), (y - .004, y + .026), (z - .018, z + .018), .006, both=True)
    if b.near:
        b.box("DOOR CATCH", "black", (d + .02, d + .06), (y + .030, y + .056), (z0 + .80, z0 + 1.10), .010, both=True, node=node)
        for q in (d + .10, e - .10):
            b.box("SLIDE HANGER", "galv", (q - .035, q + .035), (y + .010, y + .040), (z1 + .012, z1 + .070), .005, both=True, node=node)
    b.hinge(node, (d, y, 0), "slide", (-(wide + .02), 0.0, 0.0), share)
    return d, e, z0, z1


def shutter(b, name, d0, d1, z0, z1, y, is_open=False, mat="alu", node="body"):
    """A roller shutter in a side: slats between two guides, or rolled up in its box."""
    t = .07
    b.box("SHUTTER BOX", mat, (d0, d1), (y - .11, y - .006), (z1 - t, z1), .008, both=True)
    for d in (d0 + .012, d1 - .012):
        b.box("SHUTTER GUIDE", "alu", (d - .012, d + .012), (y - .040, y - .002), (z0, z1 - t), .003, both=True)
    foot = z1 - t - .055 if is_open else z0
    if not is_open:
        n = max(2, round((z1 - t - z0) / b.v.pick(.045, .13, 9)))
        zs, o = np.linspace(z0 + .05, z1 - t, n + 1), []
        for a, c in zip(zs, zs[1:]):
            o += [(y - .020, a + .002), (y - .010, a + .30 * (c - a)), (y - .010, a + .70 * (c - a)), (y - .020, c - .002)] if b.near else [(y - .012, a), (y - .012, c)]
        b.run(name, mat, [(y - .030, zs[0]), *o, (y - .030, zs[-1])], d0 + .024, d1 - .024, both=True, node=node)
    b.box("SHUTTER FOOT", "grey", (d0 + .024, d1 - .024), (y - .036, y - .004), (foot, foot + .05), .006, both=True, node=node)
    if b.near:
        b.box("SHUTTER HANDLE", "black", ((d0 + d1) / 2 - .09, (d0 + d1) / 2 + .09), (y - .006, y + .010), (foot + .012, foot + .036), .005, both=True, node=node)


def shelves_in(b, d0, d1, y0, y1, zs, load=True, seed=0):
    """Shelves between two heights with boxes and tools on them, both sides."""
    g = np.random.default_rng([31, seed, round(100 * d0)])
    for k, z in enumerate(zs):
        b.box("LOCKER SHELF", "galv", (d0, d1), (y0, y1), (z - .012, z), 0, both=True, seg=0)
        d = d0 + .03
        while load and b.near and d < d1 - .16:
            w, t = float(g.uniform(.16, .34)), float(g.uniform(.12, .24))
            w = min(w, d1 - .02 - d)
            top = min(t, (zs[k + 1] - z - .03) if k + 1 < len(zs) else t)
            b.box("STORE BOX", ("red_hose", "grey", "carton", "yellow_hose", "mark_green")[int(g.integers(5))], (d, d + w - .02), (y0 + .03, y1 - .05), (z, z + top), .006, both=True)
            d += w + float(g.uniform(0, .05))


def rear_steps(b, z, wide=1.5, deep=.26):
    """A step across the rear, on two arms."""
    b.box("REAR STEP", "galv", (b.L + .02, b.L + .02 + deep), (-wide / 2, wide / 2), (z - .035, z), .008)
    if b.near:
        for q in np.arange(b.L + .05, b.L + deep, .045):
            b.box("STEP GRIP", "dark", (q, q + .012), (-wide / 2 + .03, wide / 2 - .03), (z - .001, z + .003), 0, seg=0)
        b.box("STEP ARM", "chassis", (b.L - .20, b.L + .20), (wide / 2 - .16, wide / 2 - .10), (z - .10, z - .036), .006, both=True)
