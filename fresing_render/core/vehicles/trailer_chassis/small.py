"""Frames and axles of small trailers and of farm trailers (task 0884i). x = 0 the ball or the eye, z = 0 the road.

``light_frame``: two galvanised beams whose floor, sides and wheel boxes the body brings (``tray`` in ``frames.py`` has a wooden floor of its own);
``boat``: a keel that dips in the middle, rollers or bunks, a winch post; ``farm``: two box beams on leaf springs; ``rolloff``: two rails a container is
pulled onto. Real sizes: tasks/0884/REF-trailers.md i."""
from __future__ import annotations

import numpy as np

from ..chassis import _steel as S
from ..kit import TOP, plate
from ..spec import Field, Option
from ..trailer_frame import Axle, Chassis, Deck, Lay
from . import _under as U
from ._kit import Bench, bar, revolve


def _lay(name):
    def lay(q):
        rear = q.whole - q.ahead
        return Lay((Deck(q.front_d, rear, q.floor, name),), rear, q.group(rear), (), seat=(q.front_d + .25, rear))
    return lay


# --------------------------------------------------------------------------------------------- behind a car
def light_frame(v):
    s = Bench(v, "galv")
    a, r, z, w = -v.ahead, v.rear, v.floor, v.wide / 2
    y = w * .62
    for q in (y, -y):
        if s.near:                                                    # pressed: open to the inside
            s.add(bar("TRAY BEAM", "galv", [(s.x(a + .02), q, z - .065), (s.x(r - .02), q, z - .065)], [(-.045, -.06), (0, -.06), (0, .06), (-.045, .06), (-.045, .054), (-.006, .054), (-.006, -.054), (-.045, -.054)], (0, 1.0 if q > 0 else -1.0, 0)))
        else:
            s.box("TRAY BEAM", "galv", (a + .02, r - .02), (q - .022, q + .022), (z - .125, z - .005), .0, 0)
    n = max(2, round((r - a) / (.62 if s.near else 2.0)))
    for d in np.linspace(a + .05, r - .05, n + 1):
        s.box("CROSS BEARER", "galv", (d - .02, d + .02), (-w + .03, w - .03), (z - .055, z - .007), .004)
    for d in (a + .005, r - .035):
        s.box("END RAIL", "galv", (d, d + .03), (-w + .02, w - .02), (z - .115, z - .004), .005)
    if s.close:
        U.bolts(s, "TRAY BOLT", [(d, q, z - .007) for d in np.linspace(a + .05, r - .05, n + 1) for q in (y - .022, -y + .022)], (0, 0, 1), .018, .003, "galv")
        U.bolts(s, "TRAY BOLT", [(d, y, z - q) for d in np.linspace(a + .15, r - .15, n + 1) for q in (.04, .09)], (0, 1, 0), .018, .008, "galv", both=True)
        U.hose(s, "CABLE LOOM", "black", [(a + .08, y - .06, z - .09), (r - .12, y - .06, z - .09)], .008)
    return s.ready([(a, r, w * .7, z - .12, z)])


def boat(v):
    """Beams that dip in the middle, the hull rests on rollers or long bunks; at the front a post with a winch and a rubber the bow stops at."""
    s = Bench(v, "galv")
    a, r, z, w = -v.ahead, v.rear, v.floor, v.wide / 2
    y, c = w * .62, s.close
    for q in (y, -y):
        s.box("TRAY BEAM", "galv", (a + .02, r - .02), (q - .03, q + .03), (z - .12, z), .006)
    n = max(3, round((r - a) / 1.25))
    at = np.linspace(a + .30, r - .06, n + 1)
    for d in at:                                                      # cross members bent down to the middle
        s.tube("KEEL BEARER", "galv", [(d, -y, z - .055), (d, -y * .45, z - .15), (d, y * .45, z - .15), (d, y, z - .055)], .030, 8 if s.near else 4)
        if s.near:                                                    # the keel's roller between two ears
            s.add(revolve("KEEL ROLLER", "mark_blue", [(.012, -.10), (.058, -.10), (.060, -.085), (.036, -.03), (.036, .03), (.060, .085), (.058, .10), (.012, .10)], 20 if c else 10, "y").moved(t=(s.x(d), 0, z - .045)))
            for q in (.115, -.115):
                s.side_plate("ROLLER EAR", "galv", [(d - .035, z - .15), (d + .035, z - .15), (d + .02, z - .02), (d - .02, z - .02)], (q - .003, q + .003), both=False)
            s.tube("ROLLER PIN", "steel", [(d, -.13, z - .045), (d, .13, z - .045)], .010, 6)
        else:
            s.box("KEEL ROLLER", "mark_blue", (d - .05, d + .05), (-.10, .10), (z - .10, z), 0, 0)
    tilt, hy = .30, y * .92                                           # the sides of the hull: a V of about 17 degrees
    if v.rest == "bunks":
        for q in (1, -1):
            s.add(bar("BUNK", "dark", [(s.x(a + 1.0), q * hy, z + .17), (s.x(r - .10), q * hy, z + .17)], [(-.012, -.065), (.040, -.065), (.040, .065), (-.012, .065)], (0, -q * np.sin(tilt), np.cos(tilt))))
        for d in np.linspace(a + 1.15, r - .3, max(2, round((r - a) / 1.6))):
            s.tube("BUNK POST", "galv", [(d, hy, z - .06), (d, hy, z + .17)], .020, 8, both=True)
            if s.near:
                s.box("BUNK CLAMP", "galv", (d - .045, d + .045), (hy - .035, hy + .055), (z - .08, z - .015), .005, both=True)
    else:
        for d in np.linspace(a + (r - a) * .45, r - .22, max(2, round((r - a) / 2.2))):       # rocking arms with four rollers
            s.tube("BUNK POST", "galv", [(d, hy, z - .06), (d, hy, z + .10)], .022, 8, both=True)
            s.tube("ROLLER ARM", "galv", [(d - .26, hy, z + .12), (d, hy, z + .09), (d + .26, hy, z + .12)], .020, 8, both=True)
            for e in (-.26, .26):
                s.tube("ROLLER PIN", "steel", [(d + e, hy - .15, z + .085), (d + e, hy + .15, z + .175)], .011, 6, both=True)
                for q in (-.09, .09):
                    wheel = revolve("HULL ROLLER", "mark_blue", [(.012, -.035), (.050, -.035), (.060, -.020), (.060, .020), (.050, .035), (.012, .035)], 18 if c else 9 if s.near else 6, "y")
                    s.add(wheel.moved(S.turn_to((0, 1, .30)) @ S.turn_to((0, 1, 0)).T, t=(s.x(d + e), hy + q, z + .13 + q * .30)), both=True)
    d = a + .10                                                       # the winch post
    s.box("WINCH POST", "galv", (d - .035, d + .035), (-.035, .035), (z - .12, z + .78), .008)
    for q in (.30, -.30):
        s.tube("WINCH POST BRACE", "galv", [(d + .02, 0, z + .45), (d + .42, q * .9, z - .03)], .018, 6)
    s.box("BOW STOP", "rubber", (d + .035, d + .13), (-.10, .10), (z + .62, z + .74), .02, 2)
    winch(s, d - .02, 0, z + .50)
    for q in (.0,) if s.near else ():
        U.hose(s, "WINCH STRAP", "yellow_hose", [(d + .03, 0, z + .55), (d + .14, 0, z + .52), (d + .30, 0, z + .42)], .008, 5)
    if s.close:
        U.bolts(s, "TRAY BOLT", [(q, y, z - e) for q in at for e in (.03, .08)], (0, 1, 0), .020, .012, "galv", both=True)
    return s.ready([(a, r, w * .7, z - .13, z), (a + .05, a + .15, .06, z, z + .78)])


def winch(s, d, y, z, node="body", mat="galv"):
    """A hand winch with its crank on the left."""
    n = s.v.pick(20, 12, 6)
    s.add(revolve("WINCH DRUM", "steel", [(.0, -.045), (.055, -.045), (.055, -.040), (.030, -.036), (.030, .036), (.055, .040), (.055, .045), (0, .045)], n, "y", node=node).moved(t=(s.x(d), y, z)))
    for q in (-.052, .048):
        s.side_plate("WINCH CHEEK", mat, [(d - .07, z - .06), (d + .07, z - .06), (d + .05, z + .065), (d - .05, z + .065)], (y + q, y + q + .004), both=False, node=node)
    s.tube("WINCH CRANK", "steel", [(d, y + .05, z), (d, y + .10, z), (d - .13, y + .10, z + .10), (d - .13, y + .20, z + .10)], .009, 6, node=node)
    s.tube("WINCH GRIP", "black", [(d - .13, y + .13, z + .10), (d - .13, y + .21, z + .10)], .016, 8, node=node)


def inside(v):
    """As ``torsion``, for a wheel that stands in a box of the body: only the arms, a short tube on each side."""
    s = Bench(v, "galv")
    c, z = s.close, v.tyre_r - .012
    e = v.track - v.tyre_w / 2 - .04
    up = min(v.floor - .06, z + .10)
    if not v.near:
        s.box("AXLE", "galv", (-.03, .10), (-e, e), (z - .02, up), 0, 0)
        return s.ready()
    s.box("AXLE", "galv", (.10, .18), (-e + .04, e - .04), (up - .04, up + .04), .006)
    s.side_plate("SWING ARM", "galv", [(.18, up + .04), (.06, up + .04), (-.05, z + .04), (-.05, z - .04), (.03, z - .04), (.18, up - .04)], (e - .03, e), bevel=.003 if c else 0)
    s.tube("AXLE STUB", "steel", [(0, e - .005, z), (0, v.track - .03, z)], .022, 8, both=True)
    if v.near:
        s.add(S.turned("BRAKE BACK PLATE", "galv", [(0, 0), (v.rim_r * .60, 0), (v.rim_r * .72, .008), (v.rim_r * .72, .014), (0, .014)], (0, e + .004, z), (0, 9, z), 24 if c else 10), both=True)
        s.box("BRAKE EQUALISER", "galv", (-.57, -.53), (-.055, .055), (z - .097, z - .073), .003)
        s.tube("BRAKE CABLE", "black", [(.05, e - .01, z + .05), (-.10, e - .10, up), (-.30, .06, z - .03), (-.55, .02, z - .085)], .006, 6 if c else 4, both=True)
    return s.ready()


# --------------------------------------------------------------------------------------------- on a farm
def farm(v):
    """Two box beams, cross tubes, a step at the front; nothing hangs from it that could catch in a field."""
    s = Bench(v)
    a, r, z = -v.ahead, v.rear, v.floor
    for y in (.42, -.42):
        s.box("FRAME BEAM", s.frame, (a, r), (y - .055, y + .055), (z - .22, z), .012)
    n = max(3, round((r - a) / (1.2 if s.near else 3)))
    for d in np.linspace(a + .06, r - .06, n + 1):
        s.box("CROSS MEMBER BEAM", s.frame, (d - .05, d + .05), (-.37, .37), (z - .20, z - .04), .008)
    if s.near:
        for q in (1, -1):
            s.add(plate("DRAWBAR GUSSET", s.frame, [(s.x(a), .36 * q), (s.x(a + .5), .36 * q), (s.x(a), .02 * q)], TOP, z - .215, z - .205))
        U.lines(s, [(a + .1, .33, z - .12), (r - .2, .33, z - .12)])
        for d in (v.axles[0] - .62, v.axles[-1] + .62):               # hangers of the springs
            s.side_plate("SPRING HANGER", s.frame, [(d - .11, z - .21), (d + .11, z - .21), (d + .05, z - .34), (d - .05, z - .34)], (.39, .45))
    if s.close:
        U.bolts(s, "FRAME BOLT", [(d, .475, z - e) for d in np.linspace(a + .3, r - .3, n) for e in (.06, .16)], (0, 1, 0), .024, .014, both=True)
    return s.ready([(a, r, .48, z - .22, z)])


def leaf(v):
    """An axle on leaf springs, with drum brakes and a brake lever."""
    s = Bench(v)
    z, c = v.tyre_r - .012, s.close
    e = v.track - v.tyre_w / 2
    s.box("AXLE", s.frame, (-.055, .055), (-e + .10, e - .10), (z - .055, z + .055), .010)
    s.tube("AXLE STUB", "steel", [(0, e - .12, z), (0, v.track - .06, z)], .045, 14 if c else 8, both=True)
    y, top = v.girder, max(z + .10, v.hang - .09)
    if not s.near:
        s.box("LEAF SPRING", "chassis", (-.55, .55), (y - .04, y + .04), (z + .06, z + .13), 0, 0, both=True)
        return s.ready()
    n = 5 if c else 3
    base = z + .070
    for k in range(n):                                                # the longest on top
        L = .60 * (1 - .16 * (n - 1 - k))
        rise = min(.075, max(0.0, top - base - .09))
        pts = [(q, base + .016 * k + rise * (q / .60) ** 2) for q in np.linspace(-L, L, 9 if c else 5)]
        s.add(bar("LEAF SPRING", "chassis", [(s.x(d), y, h) for d, h in pts], [(0, -.038), (.013, -.038), (.013, .038), (0, .038)], (0, 0, 1.0)), both=True)
    for d in (-.045, .045):
        s.tube("U-BOLT", "steel", [(d, y - .047, z - .07), (d, y - .047, base + .016 * n + .012), (d, y + .047, base + .016 * n + .012), (d, y + .047, z - .07)], .009, 6, both=True)
    s.box("SPRING PLATE", s.frame, (-.075, .075), (y - .06, y + .06), (z - .068, z - .056), .003, both=True)
    s.add(S.turned("BRAKE DRUM", "castiron", [(0, 0), (.13, 0), (.19, .012), (.20, .02), (.20, .11), (.17, .12), (0, .12)], (0, e - .10, z), (0, 9, z), 28 if c else 12), both=True)
    s.tube("BRAKE LEVER", s.frame, [(.12, e - .16, z), (.12, e - .16, z + .17)], .012, 6, both=True)
    s.add(S.brake_cylinder((s.x(.13), e - .16, z + .17), (1, 0, 0), False, close=c, n=14 if c else 8), both=True)
    for d in (-.60, .60):
        s.box("SPRING SHACKLE", s.frame, (d - .03, d + .03), (y - .05, y + .05), (base + .02, max(base + .10, v.hang)), .006, both=True)
    return s.ready()


def rolloff(v):
    """Two rails 1.06 m apart: the truck's hook pushes a roll-off container onto them; locks hold it."""
    s = Bench(v)
    a, r, z = -v.ahead, v.rear, v.floor
    y = .53
    for q in (y, -y):
        s.box("CONTAINER RAIL", s.frame, (a + .15, r), (q - .045, q + .045), (z - .16, z), .008)
        s.box("RAIL TOP", "steel", (a + .3, r - .02), (q - .035, q + .035), (z, z + .004), .001, 0)
    s.girder([(a, z - .17), (r - .05, z - .17)], [(a, z - .34), (r - .05, z - .34)], .42)
    for d in np.linspace(a + .10, r - .20, max(3, round((r - a) / (1.3 if s.near else 3)))):
        s.box("CROSS MEMBER BEAM", s.frame, (d - .05, d + .05), (-.95 if s.near else -.6, .95 if s.near else .6), (z - .28, z - .17), .008)
    s.box("CONTAINER STOP", s.frame, (a + .08, a + .20), (-.60, .60), (z - .16, z + .16), .012)
    for q in (.35, -.35):
        s.box("STOP RUBBER", "rubber", (a + .20, a + .225), (q - .07, q + .07), (z + .02, z + .13), .008)
    for d in (r - .10,):                                              # rollers that take the container on
        s.add(revolve("CONTAINER ROLLER", "steel", [(0, -.05), (.075, -.05), (.075, .05), (0, .05)], v.pick(24, 14, 6), "y").moved(t=(s.x(d), y + .12, z - .055)), both=True)
        s.side_plate("ROLLER EAR", s.frame, [(d - .10, z - .17), (d + .10, z - .17), (d + .05, z - .02), (d - .05, z - .02)], (y + .175, y + .187))
    for d in (a + 1.0, r - 1.2):                                      # locks that reach over the container's own beams
        s.box("CONTAINER LOCK", "yellow_hose", (d - .07, d + .07), (y + .048, y + .10), (z - .12, z + .05), .010, both=True)
        s.box("CONTAINER LOCK", "yellow_hose", (d - .05, d + .05), (y - .01, y + .098), (z + .16, z + .19), .006, both=True)
        s.box("CONTAINER LOCK", "yellow_hose", (d - .03, d + .03), (y + .070, y + .10), (z + .04, z + .186), .004, both=True)
    if s.near:
        U.lines(s, [(a + .3, .30, z - .24), (r - .3, .30, z - .24)])
    return s.ready([(a, r, .60, z - .34, z)])


# --------------------------------------------------------------------------------------------- the list
_CAR = ("195/70R14", "155/80R13", "195/55R10")
_FARM = ("560/60R22.5", "710/50R26.5", "385/65R22.5", "385/55R22.5")
_TYRE = ("tyre_r", "tyre_w", "twin")
_SMALL = {"lamps": "small", "stand": "jockey"}
_edge = lambda q, d: (round(q.floor - .06, 3), 0.0)                    # noqa: E731
_rail = lambda q: {"head_z": q.floor - .06, "lamp_z": q.floor - .06, "lamp_y": q.width / 2 - .13}                        # noqa: E731 – the lamps on the rail at the front
_bar = lambda q: {"head_z": q.floor - .10, "lamp_z": q.floor - .10, "lamp_y": q.width / 2 - .17, "bar": True}         # noqa: E731 – … on a bar of their own
MODULES = (
    Chassis("light_frame", "Light frame, the body brings its floor", light_frame, weight=.5, asks=("ahead", "rear", "floor", "wide"), lay=_lay("light"), numbers={"length": (1.4, 9.2, .01, 3.0), "floor": (.30, .95, .01, .52)}, fronts=("level",),
            axle=("beside", "inside", "torsion"), tyres=_CAR, lines=(1, 3), over=.04, legs=lambda q: q.floor - .10, girder=.50, under=lambda q: q.floor - .12, marks=_edge, nose=_rail, gives=("light", "own_floor"), usual={"body": "small_box", "guards": "each", "width": 1.5, **_SMALL}),
    Chassis("boat", "Boat trailer", boat, weight=.4, asks=("ahead", "rear", "floor", "wide"), lay=_lay("cradle"), numbers={"length": (3.2, 9.2, .01, 5.0), "floor": (.42, .80, .01, .52)}, fronts=("level",), axle=("beside",), tyres=_CAR, lines=(1, 3), over=.04,
            fields=(Field("rest", "The hull rests on", (Option("bunks", "Long bunks", 1), Option("rollers", "Rollers on rocking arms", 1))),),
            legs=lambda q: q.floor - .10, girder=.50, under=lambda q: q.floor - .12, top=lambda q: q.floor + .80, marks=_edge, nose=lambda q: {**_rail(q), "lamp_y": q.width * .31 + .035}, gives=("light", "cradle"), usual={"body": "bare", "guards": "each", "width": 1.6, **_SMALL}),
    Chassis("farm", "Farm frame, two box beams", farm, weight=.4, asks=("ahead", "rear", "floor", "axles", "paint"), low=lambda v, d: v.floor - .22, lay=_lay("farm"), numbers={"length": (3.5, 12.0, .01, 6.5), "floor": (.80, 1.60, .01, 1.25)}, fronts=("level",),
            axle=("leaf",), tyres=_FARM, lines=(1, 3), over=.03, girder=.42, legs=lambda q: q.floor - .22, under=lambda q: q.floor - .22, marks=_edge, nose=_bar, gives=("farm",),
            usual={"body": "farm_tipper", "frame_paint": "body", "guards": "none", "lamps": "round", "stand": "support", "spacing": 1.50}),
    Chassis("rolloff", "Rails for a roll-off container", rolloff, weight=.4, asks=("ahead", "rear", "floor", "wide", "paint"), low=lambda v, d: v.floor - .34, lay=_lay("rails"), numbers={"length": (5.5, 7.6, .01, 6.7), "floor": (1.15, 1.45, .01, 1.30)}, fronts=("level",),
            tyres=("385/65R22.5", "385/55R22.5", "445/45R19.5", "235/75R17.5x2"), lines=(1, 3), over=.03, girder=.42, legs=lambda q: q.floor - .34, under=lambda q: q.floor - .34, marks=lambda q, d: (round(q.floor - .22, 3), .50), nose=_bar,
            gives=("rails",), usual={"body": "roll_container", "lamps": "round"}),
    Axle("inside", "Rubber-sprung axle, wheels in boxes of the body", inside, weight=.3, asks=(*_TYRE, "rim_r", "track", "floor"), track=lambda t, w: (round(w / 2 - t.w / 2 - .045, 4), 0.0), guards=False, apart=True, gives=("wheel_room",)),
    Axle("leaf", "Axles on leaf springs", leaf, weight=.3, asks=(*_TYRE, "rim_r", "track", "hang", "paint", "girder"), track=lambda t, w: (round(w / 2 - t.w / 2 - .01, 4), 0.0), guards=False),
)
