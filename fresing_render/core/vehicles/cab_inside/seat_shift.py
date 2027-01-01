"""The selector moves with the pan, even on a swivel base."""
from dataclasses import replace
from functools import partial

from ..kit import Door
from ._shift import selector
from .driver_controls import box, mm, rod


def draw(ps, doors, v):
    if not v._got.get("on_pan"):
        pod(ps, doors, v.material, v.hand, (-43, -11*v.hand, 154))


def attach(seat, lever, hand):
    from ._fit import facts
    facts(seat, grip_material=lever.v.material, pod_side=hand)
    facts(lever, on_pan=True)
    seat.part = replace(seat.part, make=partial(with_pod, original=seat.part.make))


def with_pod(v, original):
    model = original(v)
    ps = []
    pod(ps, model.doors, v.grip_material, v.pod_side, (157, -401*v.pod_side, 344))
    model.parts.extend(p.moved(node="lift") if p.node == "body" else p for p in ps)
    model.doors["selector"].on = "lift"
    return model


def pod(ps, doors, material, hand, at):
    x, y, z = at
    ps.append(box("POD CLEAT", "chassis", (x, y, z-103), (115, 80, 32), 6))
    ps.extend([box("POD BRIDGE", "chassis", (x, y+hand*116, z-123), (115, 236, 16), 6),
               box("SELECTOR POD", "black", (x, y, z), (270, 160, 180), 24, 4),
               box("POD INLAY", "grey", (x, y, z+90), (212, 123, 9), 4, 3),
               rod("SELECTOR GRIP", material, [(x, y, z+92), (x, y, z+167)], [22, 34], 20, "selector")])
    doors["selector"] = Door(tuple(mm((x, y, z+92))), "x", 13)


MODULE = selector("seat_shift", "Seat pod", draw)
