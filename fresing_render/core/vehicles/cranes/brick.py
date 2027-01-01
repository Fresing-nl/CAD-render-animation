"""A brick crane on rails (task 0897a): it rolls along the bed's floor on a carriage, so that a crane of middling size reaches the whole length of the load; a clamp for packs of
bricks. The support legs are the truck's own, under its rear end or before its bumper. x = 0 its front, z = 0 the bed's floor."""
from __future__ import annotations

import numpy as np

from . import _kit as K
from . import _numbers as N
from . import _shape
from ..kit import revolve, tube
from ..truck_frame import Crane, Field, Number, Option

RAIL, HIGH = .52, .26                   # from the middle to a rail; the carriage above the floor


class Work(_shape.Work):
    wide = 1.16                                                        # folded it stands between the drop sides
    under = None
    tank = False
    legs_at = ()

    def __init__(self, v, lean=0):
        super().__init__(v, lean)
        self.ahead = max(self.ahead, sum(self.long()) - self.long()[0] / 2 + .01)

    def long(self) -> tuple:
        """How long the carriage is, and its middle before the slewing axis."""
        return max(.80, 1.10 * self.k), (self.front - self.tw / 2) / 2

    def stand(self):
        """The rails along the bed, the carriage with four pairs of rollers and its drive, the slewing housing on it."""
        v, k, b, rbox = self.v, self.k, self.base, _shape.rbox
        x0, x1 = N.asked(v, "to_board", 1.0) + self.ahead - .10, N.asked(v, "to_board", 1.0) + self.ahead - (N.asked(v, "bed") or 5.0) + .06
        for s in (1, -1):
            b(rbox("CRANE RAIL", "galv", (x0 - x1, .10, .03), ((x0 + x1) / 2, s * RAIL, .017), .002, 1), rbox("CRANE RAIL", "steel", (x0 - x1, .045, .045), ((x0 + x1) / 2, s * RAIL, .05), .004, 1))
            if v.near:
                b([rbox("RAIL STOP", "yellow_hose", (.05, .10, .12), (x, s * RAIL, .09), .006, 1) for x in (x0 - .03, x1 + .03)])
        long, mid = self.long()
        self.zs = HIGH + .17 * k
        b(rbox("CARRIAGE", "body", (long, 2 * RAIL + .26, .12), (mid, 0, HIGH - .06), .015, v.pick(3, 1, 0)))
        if v.near:
            for s in (1, -1):
                b(rbox("CARRIAGE SIDE", "body", (long, .03, .20), (mid, s * (RAIL + .10), HIGH - .12), .006, 1))
                for x in (mid - long * .36, mid + long * .36):
                    b(revolve("CARRIAGE ROLLER", "steel", [(0, -.03), (.055, -.03), (.055, .03), (0, .03)], v.pick(28, 12, 6), "y", 30).moved(t=(x, s * RAIL, .128)))
            b(rbox("CARRIAGE DRIVE", "chassis", (.22, .20, .16), (mid - long * .20, RAIL + .22, HIGH + .06), .015, 1))
        z, y0 = HIGH, self.p.side
        prof = [(0, z), (.30 * k, z), (.30 * k, z + .05 * k), (.23 * k, z + .07 * k), (.23 * k, self.zs), (0, self.zs)]
        b(revolve("SLEWING HOUSING", "body", prof, v.pick(40, 12, 6), "z", 30).moved(t=(0, y0, 0)))
        if v.near:
            b(tube("HOSE", "dark", [(mid - long * .3, -RAIL + .15, HIGH + .02), (mid, -RAIL + .10, HIGH + .16), (0, y0 - .24 * k, HIGH + .10)], .016, v.pick(8, 5, 4), spline=v.pick(5, 2, 0)))

    def legs(self):
        pass

    def supply(self):
        pass


_ALL = K.shared(Work)
FIELDS = (
    Field("size", "Size", tuple(Option(i, S.label, 1) for i, S in N.BRICK.items())),
    Number("along", "Stands behind the bed's front wall", 0.0, 8.0, .25),
    Number("extensions", "Extensions", 2, 6, 1),
    Field("tool", "On the boom", tuple(o for i in ("brick", "fork", "hook") for o in K.TOOLS if o.id == i)),
    Field("control", "Worked from", (Option("remote", "Remote control", 4), Option("seat", "High seat", 1))), K.HOSES,
    Field("pair", "Support legs", (Option("rear", "Under the rear end", 6), Option("front", "Before the bumper", 1), Option("none", "None", .2))),
    K.POSE, K.LEGS, *K.AT_WORK,
)


def wrong(v):
    from ..truck_space import RAILS
    yield from K.wrong(v, Work)
    bed, at, need = N.asked(v, "bed") or 9.0, v.along or 0.0, K.room(v, Work)
    if at + need + RAILS > bed:
        yield f"At {at:.2f} m behind the front wall this crane stands beyond the end of the bed: it needs {need + RAILS:.2f} m of {bed:.2f} m", ("along", "body_length")


MODULE = Crane("brick", "Brick crane on rails", _ALL.pop("make"), weight=.4, fields=FIELDS, needs=(("open", "A crane on rails needs an open bed"), ("floor", "A crane on rails needs a flat bed's floor"), ("rigid", "A crane on rails needs a flat bed")),
               **{**_ALL, "places": ("rails",), "wrong": wrong, "asks": (*_ALL["asks"], "bed")})
