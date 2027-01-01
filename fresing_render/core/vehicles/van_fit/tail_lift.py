"""Tail lift on a chassis van (task 0887e): the truck's (``chassis/tail_lift.py``) with a shorter, narrower platform."""
from __future__ import annotations

from ..chassis import tail_lift as T
from ..kit import within
from ..modular import Values
from ..van_bodies._kit import lowered
from ..van_frame import BUDGET, Thing

WIDE, DEEP = 1.96, 1.45


def lift(kind):
    def make(v):
        want = {**v._got, "kind": kind}
        m = lowered(T.lift(Values(v._module, want, v.level, v.split), WIDE, DEEP, 1.0), -v.frame_z)
        if v.level == "near":
            m.parts = within(m.parts, BUDGET["thing"][1], least=40)
        return m

    def room(v):
        lying = v.pose in ("ground", "level") or v.pose == "auto" and kind != "under" and v.rear_open
        return (1.34 if kind == "under" else DEEP + .02) + T.OFF if lying else (.05 if kind == "under" else .20)
    return make, room


FIELDS = tuple(f for f in T.MODULE.fields if f.id != "kind")
FLOOR = ("floor", "A tail lift needs a body with a loading floor")
FRAME = ("chassis_form", "This lift hangs on a frame; a closed van takes the lift under its floor")


def thing(i, label, kind, mass, *needs):
    make, room = lift(kind)
    return Thing(i, label, make, weight=1, where="rear", asks=("frame_z", "floor", "rear_open"), slots=("tow", "step", "low", "floor"), room=room, mass=lambda v: mass, fields=FIELDS, needs=(FLOOR, FRAME, *needs))


MODULES = (thing("tail_lift", "Tail lift behind the doors", "doors", .20),
           thing("tail_lift_under", "Tail lift under the body", "under", .25, ("-platform", "Under a low floor there is no room for this lift; take the one behind the doors")))
