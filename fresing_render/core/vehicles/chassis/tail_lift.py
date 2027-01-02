"""Tail lifts (task 0883g): one whose platform closes against the doors, one that folds away under the floor. x = 0 the frame's end, z = 0 its
upper edge. It comes up to the body's own ``floor``; when the body stands open at the rear, a platform against the doors is let down to it.
Sizes: ``tasks/0883/REF-bodies-closed.md``."""
from __future__ import annotations

import math

import numpy as np

from ..kit import SIDE, Door, circle, plate, rbox, rect, revolve, tube
from ..parts import opened
from ..truck_frame import Field, Option, Thing
from ..bodies._fittings import heads
from ._kit import Bench

DEEP, THICK, AXIS, OFF = 1.75, .075, .50, .105            # the platform; how far the arms' upper pins lie under the frame's edge; clear of the doors' handles


def platform(b, node, z, deep, wide, x, moves=False):
    """Lying: hollow aluminium planks in a frame, thin at its far edge, a grip pattern, two flaps that stop a trolley, foot switches, the lugs it hangs on."""
    s = [(x, z - THICK), (x, z), (x - deep, z - .010), (x - deep, z - .024), (x - deep * .72, z - THICK)]
    b.add(plate("LIFT PLATFORM", "alu", s, SIDE, -wide / 2 + .005 * b.near, wide / 2 - .005 * b.near, 0, node))          # (inside its edges: two faces in one plane render black)
    if not b.near:
        return
    close = b.v.close
    for y in (-wide / 2, wide / 2 - .05):
        o = [(x + .004, z - THICK - .004), (x + .004, z + .008), (x - deep + .03, z - .001), (x - deep - .004, z - .008), (x - deep - .008, z - .018), (x - deep - .004, z - .030), (x - deep * .72, z - THICK - .004)]
        b.add(plate("LIFT EDGE", "alu", o if close else [o[k] for k in (0, 1, 3, 5, 6)], SIDE, y, y + .05, .002 if close else 0, node))
    for q in np.arange(x - .10, x - deep + .06, -(.040 if close else .30)):
        t = (x - q) / deep
        b.add(rbox("LIFT GRIP", "alu", (.010, wide - .14, .006), (float(q), 0, z - .010 * t + .0015), .002, 0, node))
    under = lambda q: z - THICK if x - q < deep * .72 else z - THICK + (THICK - .024) * ((x - q) / deep - .72) / .28                       # noqa: E731
    for q in np.linspace(x - .12, x - deep * .97, 14 if close else 7):       # the planks' joints underneath: what one sees when it stands against the doors
        b.add(rbox("LIFT JOINT", "grey", (.005 if close else .010, wide - .10, .005), (float(q), 0, under(float(q)) - .0005), 0, 0, node))
    b.add(rbox("LIFT EDGE", "alu", (.045, wide - .02, .020), (x - deep + .014, 0, z - .0165), .006, 1 if close else 0, node))          # the tip it lies on the ground with
    for y in (-.55, .55):                                                    # the flaps lie flush
        b.add(rbox("LIFT FLAP", "galv", (.10, .82, .010), (x - deep + .30, y, z - .002), .003, 1 if close else 0, node))
        if close:
            b.add(tube("LIFT FLAP", "steel", [(x - deep + .355, y - .41, z + .0005), (x - deep + .355, y + .41, z + .0005)], .006, 8, node))
            b.add(rbox("LIFT FLAP", "dark", (.018, .055, .003), (x - deep + .272, y, z + .0025), .001, 0, node))
    tall, at = (.05, z - .035) if moves else (.16, max(z - .085, -b.v.frame_z + .09))
    b.pair([rbox("LIFT FLAG", "lens_red", (.004, .20, tall), (x - deep - .006, wide / 2 - .12, at), 0, 0, node)])
    if close:
        b.pair([rbox("LIFT FLAG", "reflector", (.0046, .20, .045), (x - deep - .006, wide / 2 - .12, at + q), 0, 0, node) for q in ((0.,) if moves else (-.045, .045))])
        for y in (-wide / 2 + .22, -wide / 2 + .42):                         # two foot switches
            b.add(revolve("LIFT SWITCH", "black", [(.045, 0), (.045, .010), (.034, .018), (0, .018)], 20, "z", node=node).moved(t=(x - .34, y, z - .004)))
    low = max(z - THICK / 2 - .12, -b.v.frame_z + .006)
    for y in (.56, -.56):                                                    # its lugs, two sheets each, with the pin
        for q in (-.045, .035):
            if moves:
                # The powered platform lands flat. Its hinge ears wrap the
                # pivot in the thickness of the deck, clear of the ground.
                b.add(plate("LIFT LUG", "chassis", [(x - .11, z - .023), (x + .03, z - .023), (x + .07, z - .047),
                       (x + .04, z - THICK - .006), (x - .09, z - THICK)], SIDE, y + q, y + q + .010, .001 if close else 0, node))
                continue
            b.add(plate("LIFT LUG", "chassis", [(x - .115, z - THICK + .002), (x + .02, z - THICK + .002), (x + .085, z - THICK / 2 - .055), (x + .085, low + .01), (x + .02, low), (x - .045, max(low, z - THICK - .040)), (x - .105, max(low, z - THICK - .026)), (x - .115, max(low, z - THICK - .018))] if close else
                        [(x - .115, z - THICK + .002), (x + .02, z - THICK + .002), (x + .085, low + .02), (x + .02, low), (x - .11, max(low, z - THICK - .025))], SIDE, y + q, y + q + .010, .001 if close else 0, node))


def beam(b, name, mat, a, c, y, r0, r1, thick, node="body"):
    """A flat arm from ``a`` to ``c`` (x, z), round at its ends, a boss with its pin in each."""
    P, Q = np.asarray(a, float), np.asarray(c, float)
    u = (Q - P) / max(np.linalg.norm(Q - P), 1e-6)
    t, k = math.degrees(math.atan2(u[1], u[0])), b.v.pick(9, 4, 2)
    end = lambda m, r, g: [(m[0] + r * math.cos(w), m[1] + r * math.sin(w)) for w in np.radians(np.linspace(g - 90, g + 90, k))]          # noqa: E731
    b.add(plate(name, mat, [*end(Q, r1, t), *end(P, r0, t + 180)], SIDE, y - thick / 2, y + thick / 2, .004 if b.v.close else 0, node))
    if b.near:
        for m, r in ((P, r0), (Q, r1)):
            b.add(tube(name, mat, [(m[0], y - thick / 2 - .012, m[1]), (m[0], y + thick / 2 + .012, m[1])], r * .78, 16 if b.v.close else 6))
            if b.v.close:
                b.add(tube("LIFT PIN", "steel", [(m[0], y - thick / 2 - .020, m[1]), (m[0], y + thick / 2 + .020, m[1])], r * .42, 12))


def ram(b, a, c, y, r):
    """A cylinder between two pins (x, z): barrel, gland, rod, an eye at each end, the hose's nipple."""
    P, Q = np.array([a[0], y, a[1]]), np.array([c[0], y, c[1]])
    at, n = lambda q: tuple(P + (Q - P) * q), 16 if b.v.close else 6                                                                       # noqa: E731
    b.add(tube("LIFT RAM", "chassis", [at(.05), at(.60)], r, n), tube("LIFT RAM", "chrome", [at(.59), at(.96)], r * .55, n))
    if b.v.close:
        b.add(tube("LIFT RAM", "black", [at(.585), at(.61)], r * 1.07, n), tube("LIFT RAM", "steel", [tuple(np.array(at(.12)) + (0, 0, r * .8)), tuple(np.array(at(.12)) + (0, 0, r + .022))], .009, 8))
        for q in (P, Q):
            b.add(tube("LIFT RAM", "chassis", [tuple(q - (0, .026, 0)), tuple(q + (0, .026, 0))], r * .85, 14), tube("LIFT PIN", "steel", [tuple(q - (0, .040, 0)), tuple(q + (0, .040, 0))], r * .42, 10))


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
        b.pair([plate("LIFT BRACKET", "chassis", rect(root[0] - .10, root[1] - .08, root[0] + .16, -.04, .03, v.pick(4, 2, 1)), SIDE, .44, .458, .002 if v.close else 0,
                      holes=[circle(root[0] + .03, q, .028, 16) for q in (-.17, -.29)] if v.close else ())])
    if v.close:
        for y1 in (-.95, .95):                                               # the beam's end plates, the bolts of its brackets
            b.block("LIFT BEAM", "chassis", (.150, .012, .150), (root[0] + .02, y1, root[1]), .004, 1)
        b.pair([heads("SCREW HEADS", "steel", [(root[0] + q, .458, z) for q in (-.06, .12) for z in (-.08, -.23, -.36)], (0, 1, 0), .013, "bolt")])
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
        begin = len(b.out)
        for s in (1, -1):
            beam(b, "LIFT ARM", "chassis", root, tip, s * y, .062, min(.046, tip[1] + v.frame_z - .008), .055)
            if v.near:                                                       # the ram that lifts it, the one that tips the platform
                on = np.asarray(root) + (np.asarray(tip) - np.asarray(root)) * .66
                ram(b, (root[0] + .03, root[1] - .105), (on[0], on[1] - .045), s * (y - .085), .034)
                up = max(-.15, -v.frame_z + .050 - tip[1])
                ram(b, (root[0], root[1] - .06), (tip[0], tip[1] + up), s * (y - .185), .038)
        for part in b.out[begin:]:
            part.node = arm
        low = max(z - (THICK if shut else .28), -v.frame_z + .02)
        if v.near:
            b.pair([plate("LIFT FOOT", "chassis", [(x + .005, z - .03), (x + .10, z - .03), (x + .115, (z + low) / 2), (x + .09, low), (x + .02, low), (x + .005, (z + low) / 2)], SIDE, y - q - .008, y - q + .008, .002 if v.close else 0) for q in ((.135, .235) if v.close else (.185,))])
            for part in b.out[begin:]:
                if part.name == "LIFT FOOT":
                    part.node = foot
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
            b.add(rbox("LIFT PUMP", "chassis", (.34, .22, .20), (root[0] + .32, .60, -.36), .012, 2 if v.close else 0), rbox("LIFT PUMP", "chassis", (.34, .22, .20), (root[0] + .32, -.60, -.36), .012, 2 if v.close else 0))
            if v.close:                                                      # the pump's lid with its catches, its hoses along the beam
                b.add(rbox("LIFT PUMP", "black", (.352, .232, .030), (root[0] + .32, .60, -.268), .008, 2), *(rbox("LIFT PUMP", "steel", (.030, .010, .060), (root[0] + .32 + q, .714, -.285), .003, 1) for q in (-.10, .10)))
                for q in (0, .024):
                    b.add(tube("LIFT HOSE", "black", [(root[0] + .15, .55 - q, -.40), (root[0] + .10, .50 - q, -.42), (root[0] + .06, .40 - q, -.43 - q), (root[0] + .05, .0, -.44 - q), (root[0] + .05, -.36 + q, -.43 - q), (root[0] + .02, -.42 + q, -.50)], .009, 8, spline=4))
    b.block("UNDERRUN BAR", "chassis", (.10, 2.30, .11), (.10 if not under else -.0, 0, -v.frame_z + .47), .015, 1)
    if v.near:
        b.add(tube("LIFT SWITCH", "yellow_hose", [(-.005, -1.10, -.02), (-.020, -1.10, -.14), (-.005, -1.08, -.24)], .008, 6), rbox("LIFT SWITCH", "black", (.035, .11, .15), (-.012, -.98, -.10), .010, 1),
              *(rbox("LIFT SWITCH", m, (.010, .030, .022), (-.031, -.98, z1), .004, 1) for m, z1 in ((("lens_red", -.055), ("mark_green", -.095), ("white_lamp", -.135)) if v.close else ())))
    return b.done()


def room(v):
    lying = v.pose in ("ground", "level") or v.pose == "auto" and v.kind != "under" and v.rear_open
    return (1.34 if v.kind == "under" else DEEP + .02) + OFF if lying else (.05 if v.kind == "under" else .20)


MODULE = Thing("tail_lift", "Tail lift", lift, version=4, weight=2, where="rear", asks=("frame_z", "floor", "rear_open"), slots=("floor", "low"), room=room, mass=lambda v: .75 if v.kind == "under" else 1.0,
               fields=(Field("kind", "Kind", (Option("doors", "Closes against the doors", 4), Option("under", "Folds away under the floor", 2))),
                       Field("pose", "Platform", (Option("auto", "Put away", 12), Option("level", "At the floor", 0), Option("ground", "On the ground", 0)))),
               needs=(("floor", "A tail lift needs a loading floor at the rear"),))
