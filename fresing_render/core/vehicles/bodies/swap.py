"""Swap body on its legs (task 0883h). EN 284: 7.15, 7.45 and 7.82 m long; locks 5.853 m apart, as a 20 ft container's."""
import numpy as np

from ..trailer_walls import curtain, rear_doors, ribbed, twist_locks
from ..truck_frame import Body, Field, Floor, Option
from . import _house as H
from ._open import GUARDED, ONE_PIECE, SUB, Bed, grounded, leaves, strong
from .container import cradle

Z = SUB + .08
HOUSE = 2.55                                # the box above its frame
DOORS = ("BOX DOOR", "LOCK BAR", "LOCK HANDLE", "DOOR SEAL", "LOCK GUIDE", "LOCK CAM")


def shell(s, L, z0, kind, v=None):
    """The box: its own steel frame with lock castings, walls, roof, doors."""
    w, f = 2.55, z0 + .17
    y, z1 = w / 2, z0 + HOUSE
    mid = L / 2
    for d in (mid - 2.9265, mid + 2.9265):                                           # the castings a crane or the truck takes
        s.box("SWAP CASTING", "chassis", (d - .089, d + .089), (y - .162 - .056, y - .056), (z0, z0 + .118), .010, both=True)
        if s.near:
            s.box("CASTING HOLE", "dark", (d - .055, d + .055), (y - .060, y - .0555), (z0 + .030, z0 + .090), 0, both=True)
        s.box("SWAP BEARER", "chassis", (d - .06, d + .06), (-y + .22, y - .22), (z0 + .02, f - .031), .006)
    for d in np.arange(.35, L - .2, .55 if s.near else 1.8):
        s.box("SWAP BEARER", "chassis", (d - .025, d + .025), (-y + .06, y - .06), (f - .11, f - .031), .003)
    s.box("SWAP SILL", "chassis", (0, L), (y - .055, y - .003), (z0 + .055, f), .010, both=True)
    s.box("SWAP FLOOR", "plywood", (.03, L - .05), (-y + .06, y - .06), (f - .03, f), 0)
    if s.near:                                                                         # pockets for a grab: four, marked yellow
        for d in (mid - 2.45, mid + 2.45):
            s.box("GRAB EDGE", "yellow_hose", (d - .20, d + .20), (y - .010, y + .001), (z0 + .058, z0 + .105), .002, both=True)
    if v is not None and v.places is not None and kind == "box":                          # with things in its walls: the box of the closed bodies on this frame
        return H.house(s, v, 0.0, L, f, HOUSE - .17, w, "double", 1.0 if v.doors == "open" else 0.0)
    if kind == "box":
        s.box("SWAP SIDE", "body", (.04, L - .09), (y - .045, y - .008), (f, z1 - .06), 0, both=True)
        s.box("SWAP FRONT", "body", (.004, .045), (-y + .05, y - .05), (f - .05, z1 - .06), 0)
        if s.near:
            for d in np.arange(1.24, L - .6, 1.24):
                s.box("SWAP JOINT", "alu", (d - .020, d + .020), (y - .012, y - .001), (f + .01, z1 - .07), .003, both=True)
    else:
        curtain(s, .10, L - .12, y - .012, f - .06, z1 - .09)
        ribbed(s, "SWAP FRONT", "body", -y + .06, y - .06, .008, f - .05, z1 - .07, .25, .03, end=1)
        for q in np.linspace(.9, L - .9, 3) if s.near else ():                              # posts and slats seen when a curtain is open
            s.box("SWAP POST", "alu", (q - .04, q + .04), (y - .10, y - .05), (f, z1 - .09), .006, both=True)
    s.box("SWAP RAIL", "alu", (0, L - .10), (y - .06, y), (z1 - .10, z1), .014, both=True)
    s.box("SWAP CORNER", "alu", (0, .075), (y - .075, y), (z0 + .06, z1), .018, 2 if s.close else 1, both=True)
    s.box("SWAP RAIL", "alu", (0, .06), (-y + .08, y - .08), (z1 - .10, z1 - .004), .012)
    s.box("SWAP ROOF", "body" if kind == "box" else "tarp", (.03, L - .06), (-y + .05, y - .05), (z1 - .035, z1 - .012), 0)
    n0 = s.count
    rear_doors(s, L, w, f + .01, z1, bars=2, frame="alu")
    leaves(s, n0, DOORS, L - .01, y - .085, "body_door", 262.0)
    s.logo = [(k, s.x(L / 2), (f + z1) / 2, min(4.0, L * .5), .95, y - .007) for k in (1, -1)]


def legs(s, L, z0, down, ground):
    """Four legs with a foot, in brackets under the frame; folded they lie along it."""
    mid, y, k = L / 2, 1.275 - .13, z0 + .05
    long = k - ground
    for d, q in ((mid - 2.9265 + .42, 1), (mid + 2.9265 - .42, -1)):
        s.box("LEG BRACKET", "chassis", (d - .085, d + .085), (y - .065, y + .065), (z0 - .02, z0 + .10), .008, both=True)
        s.pin("LEG PIN", d, (y - .085, y + .085), k, .022, both=True)
        n0 = s.count
        s.tube("SWAP LEG", "galv", [(d, y, k), (d, y, k - long + .02)], .040, 16 if s.close else 8, both=True)
        s.box("SWAP LEG FOOT", "galv", (d - .10, d + .10), (y - .09, y + .09), (k - long, k - long + .014), .004, both=True)
        s.tube("SWAP LEG STAY", "galv", [(d, y, k - long * .62), (d + q * .55, y, k - .05)], .018, 6, both=True) if down else None
        if not down:
            s.turned(n0, "y", (d, k), 90.0 * -q)


def make(v):
    s, L = Bed(v), v.length
    at = [L / 2 - 2.9265, L / 2 + 2.9265]
    cradle(s, L, at, Z)
    twist_locks(s, at, Z, 1.275 - .137)
    share = None
    if v.kind != "none":
        shell(s, L, Z, v.kind, v)
        legs(s, L, Z, v.legs == "down", grounded(v))
        share = {"body_door_l": 1.0, "body_door_r": 1.0} if v.doors == "open" and "body_door_l" in s.m.doors and v.places is None else None
    return s.finish([(0, L, 1.25, .02, Z - .02)] + ([(0, L, 1.275, Z, Z + HOUSE)] if v.kind != "none" else []), share)


def check(v, lay):
    if v.kind != "none" and v.legs == "down":
        for d in (v.length / 2 - 2.9265 + .42, v.length / 2 + 2.9265 - .42):
            x = lay.body_front - d
            if any(abs(q[0] - x) < lay.tyre[0] + .12 for q in lay.xs):
                yield "A swap body's leg would stand in a wheel of this truck", ("body_legs", "axles")
            for i, side, x0, x1 in lay.places():
                if x1 - .12 < x < x0 + .12 and i == "traction":
                    yield "Where the swap body's legs stand the batteries hang on the frame", ("body_legs", side)


def walls(v, lay):
    if v.kind != "box":
        from ..body_places import Wall
        why = "The side is a curtain" if v.kind == "curtain" else "There is no box on it"
        return {w: Wall(w, v.length if w in ("left", "right", "roof") else 2.55, 2.2, closed=why) for w in ("left", "right", "rear", "front", "roof")}
    return H.walls(v, lay, v.length, HOUSE - .17)


MODULE = Body("swap", "Swap body", make, weight=2, length=(7.15, 7.80, .05, 7.45), asks=("bed", "frame_z"), usual=GUARDED, needs=ONE_PIECE, gives=("container",), check=check,
              fields=(Field("kind", "Swap body", (Option("box", "Box", 3), Option("curtain", "Curtain sides", 2), Option("none", "None", 1))),
                      Field("legs", "Legs", (Option("folded", "Folded", 1), Option("down", "On the ground", 0))), Field("doors", "Rear doors", (Option("closed", "Closed", 1), Option("open", "Open", 0))), H.S.PLACES), walls=walls, stands=lambda v: [],
              high=lambda v: Z + (HOUSE + .005 + (H.S.tops(v) if v.kind == "box" else 0) if v.kind != "none" else .04), mass=lambda v: .9 + (0 if v.kind == "none" else 2.7), least=lambda v: 4.0, reach=lambda v: .08,
              width=lambda v: 2.55 if v.doors == "closed" else 3.1, standing=lambda v: v.kind != "none" and "folded closed" != f"{v.legs} {v.doors}",
              floor=lambda v: Floor(Z, 0.0, -v.length, 2.5, tuple((-round(v.length / 2 + q, 3), k * 1.138) for q in (-2.9265, 2.9265) for k in (1, -1)), 6.0) if v.kind == "none" else Floor(Z + .17, -.06, -v.length + .06, 2.42, strong(v.length), 1.0))
