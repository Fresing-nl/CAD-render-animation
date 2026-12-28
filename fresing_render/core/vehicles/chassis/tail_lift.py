"""Tail lifts (task 0883g): one whose platform closes against the doors, one that folds away under the floor. x = 0 the frame's end, z = 0 its
upper edge. It comes up to the body's own ``floor``; when the body stands open at the rear, a platform against the doors is let down to it.
Sizes: ``tasks/0883/REF-bodies-closed.md``."""
from __future__ import annotations

import math

import numpy as np

from ..kit import SIDE, Door, plate, rbox, rect, tube
from ..parts import opened
from ..truck_frame import Field, Option, Thing
from ._kit import Bench

DEEP, THICK, AXIS, OFF = 1.75, .075, .50, .105            # the platform; how far the arms' upper pins lie under the frame's edge; clear of the doors' handles


def platform(b, node, z, deep, wide, x, moves=False):
    """Lying: hollow aluminium planks in a frame, thin at its far edge, a grip pattern, two flaps that stop a trolley."""
    s = [(x, z - THICK), (x, z), (x - deep, z - .010), (x - deep, z - .024), (x - deep * .72, z - THICK)]
    b.add(plate("LIFT PLATFORM", "alu", s, SIDE, -wide / 2, wide / 2, 0, node))
    if not b.near:
        return
    for y in (-wide / 2, wide / 2 - .05):
        b.add(plate("LIFT EDGE", "alu", [(x + .004, z - THICK - .004), (x + .004, z + .008), (x - deep - .004, z - .004), (x - deep - .004, z - .030), (x - deep * .72, z - THICK - .004)], SIDE, y, y + .05, 0, node))
    for q in np.arange(x - .10, x - deep + .06, -(.055 if b.v.close else .30)):
        t = (x - q) / deep
        b.add(rbox("LIFT GRIP", "alu", (.012, wide - .14, .006), (float(q), 0, z - .010 * t + .002), .002, 1 if b.v.close else 0, node))
    for q in np.linspace(x - .12, x - deep * .70, 6):       # the planks' joints underneath: what one sees when it stands against the doors
        b.add(rbox("LIFT JOINT", "dark", (.010, wide - .10, .006), (float(q), 0, z - THICK - .001), 0, 0, node))
    for y in (-.55, .55):                                 # the flaps lie flush
        b.add(rbox("LIFT FLAP", "galv", (.10, .82, .010), (x - deep + .30, y, z - .002), .003, 1 if b.v.close else 0, node))
    tall, at = (.05, z - .035) if moves else (.16, max(z - .085, -b.v.frame_z + .09))      # (one that comes down to the road has its flags no lower than its plate)
    b.pair([rbox("LIFT FLAG", "lens_red", (.004, .20, tall), (x - deep - .006, wide / 2 - .12, at), 0, 0, node)])


def lift(v):
    """The arms swing in a parallelogram from the frame to the platform's hinge; ``at`` = the platform's height."""
    b = Bench(v)
    ground, floor = -v.frame_z + THICK + .02, v.floor + .012
    under = v.kind == "under"
    wide, deep = (2.10, 1.30) if under else (2.42, DEEP)
    pose = v.pose
    if pose == "auto":
        pose = "level" if v.rear_open and not under else "stowed"
    y, reach = .56, .62
    root = (reach - .04, -AXIS)                           # the arms' pin on the frame
    z = {"ground": ground, "level": floor}.get(pose, floor if not under else -.40)
    b.block("LIFT BEAM", "chassis", (.13, 1.90, .13), (root[0] + .02, 0, root[1]), .012, 1)
    if v.near:
        b.pair([plate("LIFT BRACKET", "chassis", rect(root[0] - .10, root[1] - .08, root[0] + .16, -.04, .03, 3), SIDE, .44, .458)])
    x = -OFF
    if under and pose == "stowed":                       # folded in two on the arms, under the frame's end
        zf = -.62
        for k, dz in enumerate((0.0, .085)):
            b.add(rbox("LIFT PLATFORM", "alu", (.66, wide, .06), (.40, 0, zf - dz), .010, 1))
        if v.near:
            b.pair([rbox("LIFT EDGE", "alu", (.67, .05, .155), (.40, wide / 2 - .024, zf - .042), .008, 1), rbox("LIFT ARM", "chassis", (.56, .07, .10), (.38, y, zf + .10), .012, 1)])
        b.boxes = [((.66, wide, .16), (.40, 0, zf - .04))]
    else:
        tip = (x + .05, z - THICK / 2 - .02)
        shut = pose == "stowed"                           # then it can go down (task 0884j): its arms swing along, its foot goes with it
        arm, foot = ("tail_arm", "tail_foot") if shut else ("body", "body")
        for r in (.055, .036) if v.near else (.055,):
            up = .0 if r > .05 else max(-.16, -v.frame_z + .06 - tip[1])
            b.pair([tube("LIFT ARM", "chassis" if r > .05 else "steel", [(root[0], y if r > .05 else y - .14, root[1] + up * .4), (tip[0], y if r > .05 else y - .14, tip[1] + up)], r, v.pick(12, 8, 4), arm, flat=.62 if r > .05 else 1)])
        low = max(z - (THICK if shut else .28), -v.frame_z + .02)              # (one that goes down reaches no lower than its plate)
        if v.near:
            b.pair([rbox("LIFT FOOT", "chassis", (.12, .30, z - .02 - low), (x + .055, y - .07, (z - .02 + low) / 2), .012, 1 if v.close else 0, foot)])
        if shut:
            pin = (tip[0], 0.0, tip[1])
            b.doors[arm] = Door(pin, "arm", {"tube": [root[0] - pin[0], 0.0, root[1] - pin[2]], "by": "tail_lift"})
            if v.near:
                b.doors[foot] = Door(pin, "arm", {"tube": None, "by": "tail_lift"})
        node = "tail_lift"
        platform(b, node, z, deep, wide, x, shut)
        if pose == "level" and v.near:                                # the lip that reaches the floor
            b.block("LIFT LIP", "galv", (OFF + .02, wide - .10, .010), (-OFF / 2, 0, z + .006), .003, 1)
        b.doors[node] = Door((x + .02, 0.0, z - THICK), "y", -88.5)
        b.out = opened(b.out, b.doors, {node: 1.0 if shut else 0.0})
        b.boxes = [((THICK, wide, deep), (x - .06, 0, z + deep / 2 - .06))] if shut else [((deep, wide, THICK), (x - deep / 2, 0, z - THICK / 2))]
        if v.near:
            b.pair([rbox("LIFT PUMP", "chassis", (.34, .22, .20), (root[0] + .32, .60, -.36), .012, 1 if v.close else 0)])
    b.block("UNDERRUN BAR", "chassis", (.10, 2.30, .11), (.10 if not under else -.0, 0, -v.frame_z + .47), .015, 1)
    if v.near:
        b.add(tube("LIFT SWITCH", "yellow_hose", [(-.005, -1.10, -.02), (-.020, -1.10, -.14), (-.005, -1.08, -.24)], .008, 6), rbox("LIFT SWITCH", "black", (.035, .11, .15), (-.012, -.98, -.10), .010, 1))
    return b.done()


def room(v):
    lying = v.pose in ("ground", "level") or v.pose == "auto" and v.kind != "under" and v.rear_open
    return (1.34 if v.kind == "under" else DEEP + .02) + OFF if lying else (.05 if v.kind == "under" else .20)


MODULE = Thing("tail_lift", "Tail lift", lift, version=2, weight=2, where="rear", asks=("frame_z", "floor", "rear_open"), slots=("floor", "low"), room=room, mass=lambda v: .75 if v.kind == "under" else 1.0,
               fields=(Field("kind", "Kind", (Option("doors", "Closes against the doors", 4), Option("under", "Folds away under the floor", 2))),
                       Field("pose", "Platform", (Option("auto", "Put away", 12), Option("level", "At the floor", 0), Option("ground", "On the ground", 0)))),
               needs=(("floor", "A tail lift needs a loading floor at the rear"),))
