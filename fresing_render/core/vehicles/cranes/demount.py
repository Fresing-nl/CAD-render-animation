"""A loader crane that is taken off at the rear (task 0897a): it stands on a coupling frame behind the bed, held by two locks a hand turns, and is put down on its own legs in a
few minutes. Taken off, the frame alone stays on the truck and the truck may carry the crane's weight more. The frame's sizes from a maker's list of mounting parts:
``tasks/0883/REF-cranes.md``."""
from __future__ import annotations

import numpy as np

from . import _kit as K
from . import _numbers as N
from . import _shape
from ..kit import revolve
from ..truck_frame import Crane, Field, Number, Option

DEEP = .16                              # the frame's own depth


class Work(_shape.Work):
    tank = False                                                       # its oil comes from the truck through two couplings

    def setup(self, v):
        self.off_truck = v.mount == "off"

    def make(self):
        if not self.off_truck:
            return super().make()
        self.arm = []
        self.coupling()
        self.b.far = [p for p in self.b.out][:1]
        return self.b.done()

    def second(self):
        i = len(self.b.out)
        self.coupling()
        self.b.out[i:] = [p.moved(t=(self.ahead, 0, 0)) for p in self.b.out[i:]]

    def coupling(self):
        """The frame on the truck's rails (x = 0 its front) with two upright posts, hooks above, turning locks below."""
        v, b, rbox = self.v, self.base, _shape.rbox
        b(rbox("COUPLING BEAM", "chassis", (DEEP, 1.44, .14), (-DEEP / 2 - .01, 0, .09), .010, v.pick(2, 1, 0)))
        if not v.near:
            return
        # A raised coupling bears on top of the rails, inside the stays.
        support = (.385, .08, self.up + .04, .02 - self.up / 2) if self.up else (.47, .09, .36, -.14)
        y, width, height, z = support
        for s in (1, -1):
            b(rbox("COUPLING POST", "chassis", (.10, .12, .13), (-DEEP / 2 - .01, s * .60, .215), .010, v.pick(2, 1, 0)), rbox("COUPLING HOOK", "steel", (.15, .07, .05), (-DEEP / 2 - .035, s * .60, .275), .010, 1),
              rbox("COUPLING BEAM", "chassis", (DEEP, width, height), (-DEEP / 2 - .01, s * y, z), .008, 1),
              revolve("COUPLING LOCK", "yellow_hose", [(0, 0), (.035, 0), (.035, .05), (0, .05)], v.pick(20, 8, 6), "x", 30).moved(np.diag([-1.0, 1, -1]), (-DEEP - .01, s * .32, .09)),
              rbox("LOCK HANDLE", "yellow_hose", (.018, .025, .20), (-DEEP - .055, s * .32, .15), .005, 1),
              revolve("OIL COUPLING", "steel", [(0, 0), (.022, 0), (.022, .05), (.014, .05), (.014, .08), (0, .08)], v.pick(16, 8, 5), "x", 30).moved(np.diag([-1.0, 1, -1]), (-DEEP - .01, s * .07, .11)))


_ALL = K.shared(Work)
FIELDS = (
    Field("size", "Size", tuple(Option(i, S.label, 1) for i, S in N.DEMOUNT.items())),
    Field("mount", "On the truck", (Option("on", "On its frame", 5), Option("off", "Taken off, the frame stays", 1))),
    Number("extensions", "Extensions", 2, 6, 1), Number("by_hand", "Of these pulled out by hand", 0, 4, 1),
    Field("tool", "On the boom", tuple(o for i in ("hook", "fork", "brick", "clamshell", "winch") for o in K.TOOLS if o.id == i)),
    Field("control", "Worked from", K.CONTROL[:2]), K.HOSES, K.SWING, K.POSE, K.LEGS, *K.AT_WORK,
)


def wrong(v):
    return () if v.mount == "off" else K.wrong(v, Work)


MODULE = Crane("demount", "Loader crane, taken off at the rear", _ALL.pop("make"), weight=.4, fields=FIELDS, needs=(("-closed", "A loader crane needs an open bed"), ("rigid", "A tractor carries no crane at the rear")),
               **{**_ALL, "places": ("rear",), "wrong": wrong, "mass": lambda v: .15 if v.mount == "off" else K.mass(v), "high": lambda v: .55 if v.mount == "off" else K.high(v)})
