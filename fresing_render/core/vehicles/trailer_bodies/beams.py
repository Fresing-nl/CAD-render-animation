"""Two turning beams: the load lies on them and is the beam between them (task 0884a; more of them: 0884g). x = 0 the frame's front, z = 0 what the front one stands on."""
from __future__ import annotations

from ..trailer_chassis._kit import Bench, Door, revolve
from ..trailer_frame import Body

PAD = .29                                # what the load lies on, above the bed


def bolsters(v):
    s = Bench(v, "body")
    up = v.neck_z - v.bogie_z                                         # the rear one stands higher, so that the load lies level
    for d, low, node in ((v.seat[0] + v.ahead, 0.0, "bolster_f"), (v.seat[1] + v.ahead, -up, "bolster_r")):
        if low:
            s.box("BOLSTER STAND", "body", (d - .34, d + .34), (-.46, .46), (low, 0), .02, 2)
        s.add(revolve("TURNTABLE", "steel", [(0, 0), (.52, 0), (.52, .05), (.46, .07), (0, .07)], v.pick(48, 32, 12), "z").moved(t=(s.x(d), 0, 0)))
        s.box("BOLSTER", "body", (d - .16, d + .16), (-1.22, 1.22), (.07, .26), .02, 2, node=node)
        s.box("BOLSTER PAD", "rubber", (d - .13, d + .13), (-.95, .95), (.26, PAD), .008, node=node)
        for y in (1.10, -1.10):
            s.box("BOLSTER POST", "body", (d - .07, d + .07), (y - .05, y + .05), (.2, .98), .015, 2, node=node)
            s.box("BOLSTER POST PAD", "rubber", (d - .06, d + .06), (y - (.07 if y > 0 else -.05), y - (.05 if y > 0 else -.07)), (.32, .92), .004, node=node)
            s.tube("BOLSTER BRACE", "body", [(d, y * .78, .22), (d, y * .965, .55)], .025, 8, node=node)
        s.m.doors[node] = Door((s.x(d), 0.0, 0.0), "z", 90.0)
    return s.ready([(d + v.ahead - .16, d + v.ahead + .16, 1.2, 0, .28) for d in v.seat])


MODULE = Body("bolsters", "Two turning beams", bolsters, weight=1, asks=("seat", "ahead", "neck_z", "bogie_z"), high=lambda v: .98, width=2.55, closed=False, rest=PAD, dense=1.6, needs=(("beam", "Two turning beams need the frame made for them"),), mass=1.0, moving={"bolster_f": "The turning beam at the front", "bolster_r": "The turning beam at the rear"}, close=False)
