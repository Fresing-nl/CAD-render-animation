"""What the parts of trains are drawn with (task 0905a), in a module's own coordinates: x to the front, y to the left, z up, metres."""
from __future__ import annotations

import math

from ..chassis._kit import Bench as _Bench
from ..kit import FRONT, SIDE, plate, rbox, revolve, rounded, tube                 # noqa: F401
from ..parts import lamp_box
from ..train_frame import LAMPS, Number
from ..trailer_parts import loft


class Bench(_Bench):
    """``box(name, material, (x0, x1), (y0, y1), (z0, z1))``; ``both=True`` also on the other side, ``far=True`` also seen from far away."""
    def __init__(self, v, zone=0):
        super().__init__(v)
        self.zone = zone

    def box(self, name, mat, xs, ys, zs, r=.01, seg=2, both=False, far=False, node="body"):
        size, at = tuple(abs(b - a) for a, b in (xs, ys, zs)), tuple((a + b) / 2 for a, b in (xs, ys, zs))
        p = rbox(name, mat, size, at, min(r, .45 * min(size)), seg if self.near else 0, node)
        self.pair([p]) if both else self.add(p)
        if far:
            self.boxes.append((size, at))
            if both:
                self.boxes.append((size, (at[0], -at[1], at[2])))

    def side(self, name, mat, outline, y0, y1, bevel=.0, both=False, node="body"):
        """A plate cut from a side view ((x, z), …), from y0 to y1."""
        p = plate(name, mat, outline, SIDE, y0, y1, bevel if self.near else 0, node)
        self.pair([p]) if both else self.add(p)

    def section(self, name, mat, outline, x0, x1, node="body"):
        """A body with one cross-section ((y, z), …) from x0 to x1."""
        self.add(plate(name, mat, outline, FRONT, min(x0, x1), max(x0, x1), 0, node))

    def drum(self, name, mat, prof, at, axis="x", n=(48, 28, 12), node="body"):
        """A round body about an axis: ``prof`` = ((radius, place along the axis), …) as ``kit.revolve`` takes it."""
        self.add(revolve(name, mat, prof, n[0] if self.v.close else n[1] if self.near else n[2], axis, node=node).moved(t=at))

    def lamp_at(self, name, colour, at, size=(.03, .17, .17), look=1, end=None):
        """A lamp of a train at the end ``v.end`` (front or rear; ``end`` says it for a body), white or red: which of them is on is the train's (``consist.lamps``)."""
        kind, mat = ("front_position", "lens_white") if colour == "white" else ("tail", "lens_red")
        p, q = lamp_box("TRAIN LAMP", name, kind, size, at, (look, 0, 0), .02, mat, function=LAMPS[end or self.v.end, colour])
        self.add(p), self.lamps.append(q)

    def lamps_three(self, x, low=1.6, top=3.6, y=.85, end=None):
        """Three white and two red lamps, as trains in Europe have them. ``x`` = the front's place, or a function of the height."""
        at = x if callable(x) else lambda _z: x
        for s, n in ((1, "L"), (-1, "R")):
            self.lamp_at(f"head.{n}", "white", (at(low), s * y, low), end=end)
            self.lamp_at(f"tail.{n}", "red", (at(low), s * (y - .24), low), end=end)
        self.lamp_at("top", "white", (at(top), 0, top), end=end)

    def heap(self, x0, x1, half, z0, z1, mat="castiron", name="HEAP"):
        """Loose goods: flat at the sides, a low ridge along the middle, falling to the ends."""
        e = min(.8, (x1 - x0) / 4)
        rings = [[(x, half, z0), (x, half, z0 + k * (z1 - z0) * .75), (x, 0, z0 + k * (z1 - z0)), (x, -half, z0 + k * (z1 - z0) * .75), (x, -half, z0)] for x, k in ((x0, .75), (x0 + e, 1), (x1 - e, 1), (x1, .75))]
        self.add(loft(name, mat, rings, angle=30))

    def ready(self):
        return self.done(self.zone)


def shell(wide, floor, high, round_=.35, tuck=.06, n=5):
    """The cross-section of a coach: upright sides, a rounded roof, the sides drawn in a little at the bottom. -> ((y, z), …)."""
    w, r = wide / 2, min(round_, wide / 2 - .05)
    right = [(w - tuck, floor), (w, floor + .35)]
    arc = [(w - r + r * math.cos(a), high - r * .7 + r * .7 * math.sin(a)) for a in (math.pi / 2 * k / n for k in range(n + 1))]
    half = right + arc
    return [*half, *((-y, z) for y, z in reversed(half))]


def sized(asks, **own):
    """Width, floor and height as choices of a body – ``body_across``, ``body_bed``, ``body_top`` – and what the frame wants to know from them.
    Their usual numbers stand in ``usual``. ``across=(least, most)`` … sets the ranges, ``fields`` = its other choices."""
    n = [Number("across", "Width", *own.pop("across", (1.8, 3.4)), .01), Number("bed", "Floor above the rail", *own.pop("bed", (.8, 2.0)), .01), Number("top", "Height above the rail", *own.pop("top", (2.6, 4.95)), .01)]
    return {"asks": asks, "fields": (*n, *own.pop("fields", ())), "width": lambda v: v.across, "floor": lambda v: v.bed, "high": lambda v: max(v.top, v.bed), "close": False, **own}
