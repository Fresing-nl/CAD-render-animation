"""Long loads (task 0884g): a flat bed that pulls out up to three times, a dolly that steers itself with nothing but the load between it and the truck.

Real sizes (tasks/0884/REF-trailers.md, part g): 13.5 m to 29.0 / 44.0 m, 16.5 m to 55.5 m; bed 1.18 – 1.65 m high, 2 – 6 lines, 1.36 or 1.81 m apart.
The dolly: 2.55 m wide, lines 1.31 · 1.31 / 1.41 · 1.80 / 2.10 / 1.40 · 1.80 / 1.90 / 1.40 / 1.40 m apart. x = 0 the king pin, z = 0 the road.
"""
from __future__ import annotations

import numpy as np

from ..spec import Number
from ..trailer_frame import Chassis, Deck, Front, Lay
from ._heavy import BIG, LOOK, SMALL, TUBES, bolts, edge, hoses, lines_under, planks, spots, tubes
from ._kit import SIDE, Bench, plate, revolve

STEPS = {2: (1.31,), 3: (1.31, 1.41), 4: (1.80, 2.10, 1.40), 5: (1.80, 1.90, 1.40, 1.40)}         # metres between the lines of a dolly that steers itself


# --------------------------------------------------------------------------------------------- the flat bed that pulls out
def lay_flat(q):
    whole, n = q.whole - q.ahead, int(q.own("frame", q.F).get("tubes") or 1)
    rear = whole + q.pull
    ax = q.group(rear)
    c = round(min(4.4, whole - 6.0, *((ax[0] - q.pull - q.tyre.r - .30,) if q.pull else ())), 4)          # where it comes apart: ahead of the wheels
    if c < 3.30:
        q.clash("The first axle stands where it comes apart: fewer axles, or a longer trailer, to pull it out", "pull", "axles", "length", "spacing", "overhang")
        c = 3.30
    most = q.whole - 3.3                                              # of one tube: pushed in it lies in the beam, pulled out it is held by 1.5 m
    if q.pull / n > most + 1e-6:
        q.clash(f"One tube slides out {most:.1f} m at most from a trailer of {q.whole:.1f} m, not {q.pull / n:.1f} m", "pull", "frame_tubes", "length")
    decks = (Deck(q.front_d, c, q.floor), Deck(round(c + q.pull, 4), rear, q.floor)) if q.pull else (Deck(q.front_d, rear, q.floor),)
    free = ((q.front_d + .05, c), (round(c + q.pull, 4), rear - .35)) if q.pull else ((q.front_d + .05, rear - .35),)
    return Lay(decks, rear, ax, free, split=(c,), seat=(.45, round((ax[0] + ax[-1]) / 2, 4)))


def flat(v):
    s = Bench(v, "body")
    a, r, z, p, c, e, w, look = -v.ahead, v.rear, v.floor, v.pin + .015, v.joint[0], v.pull, v.wide / 2, v.build
    t, lo, a0 = z - .165, z - .62, v.axles[0]
    b = c + e
    neck = [(a + .06, t), (c, t), (c, lo), (2.95, lo), (1.75, p), (a + .06, p)]
    if p > t - .06:
        neck[-1] = (a + .06, t - .06)
    s.side_plate("SPINE", "body", neck, (-.21, .21), both=False, bevel=.006)
    s.box("SPINE FLANGE", "body", (2.95, c), (-.26, .26), (lo - .018, lo), .003)
    s.box("SPINE FLANGE", "body", (a + .06, c), (-.26, .26), (t - .018, t), .003)
    s.box("BEAM MOUTH", "body", (c - .16, c + (.02 if e else 0)), (-.255, .255), (lo - .04, t + .02), .010)
    s.side_plate("SPINE", "body", [(b, t), (r - .10, t), (r - .10, t - .14), (r - 1.1, t - .36), (b, lo - .02)], (-.25, .25), both=False, bevel=.006)
    s.box("SPINE FLANGE", "body", (b, r - .10), (-.29, .29), (t - .018, t), .003)
    if s.near:
        for d in np.arange(b + .9, r - 1.1, 1.05):
            s.box("SPINE RIB", "body", (d - .007, d + .007), (.248, .285), (lo + .10, t - .018), 0, 0, both=True)
    for d0, d1 in ((a, c), (b, r)) if e else ((a, r),):
        for d in spots(d0, d1, .60, .16):
            s.side_plate("CROSS BEARER", "body", [(d - .03, z - .046), (d + .03, z - .046), (d + .03, z - .165), (d - .03, z - .165)], (.0, w - .05), both=True) if not s.near else \
                s.box("CROSS BEARER", "body", (d - .035, d + .035), (-w + .05, w - .05), (z - .160, z - .046), .004)
        planks(s, d0 + .05, d1 - .05, z, w - .086, mat="wood" if look != "new" else "plywood")
        edge(s, d0, d1, z, w, look)
        for d in (d0, d1 - .05):
            s.box("BED END", "body", (d, d + .05), (-w + .086, w - .086), (z - .16, z + .006), .008)
    if e:
        n = int(v.tubes)
        tubes(s, c, e, n, lo + .010, t - .025, .205, (0.0,), .030, .45, w - .02, z - .013)
        hoses(s, c, b, .27, t - .20, [c + e * k / n for k in range(1, n)])
        s.box("HOSE REEL BRACKET", "body", (c - .62, c - .20), (.255, .30), (lo + .10, lo + .40), .006)
        s.add(revolve("HOSE REEL", "black", [(.07, -.07), (.21, -.07), (.21, -.055), (.10, -.055), (.10, .055), (.21, .055), (.21, .07), (.07, .07)], 28, closed=True).moved(t=(s.x(c - .41), .375, lo + .25)))
    lines_under(s, 3.0, c - .2, .212, t - .12)
    lines_under(s, b + .1, r - 1.3, .252, t - .12)
    boxes = [(a, c, w, z - .16, z), (b, r, w, z - .16, z), (2.6, b, .20, lo + .03, t - .03), (b, r - 1, .25, lo, t)]
    return s.ready(boxes if e else [(a, r, w, z - .16, z), (2.6, r - 1, .25, lo, t)])


# --------------------------------------------------------------------------------------------- nothing between truck and dolly but the load
def lay_dolly(q):
    load = q.carried()
    n = load[0] if load else 16.0
    reach = q.num("frame_reach")
    if reach is None:                                                 # the load lies over both ends: a little ahead of the truck's, a sixth behind the dolly
        reach = q.said["frame_reach"] = round(min(60.0, max(6.0, n * .80 - .4)), 1)
    b = round(reach, 4)
    steps = STEPS.get(q.n) if q.num("spacing") is None else None
    at = [0.0]
    for k in range(q.n - 1):
        at.append(at[-1] + (steps[k] if steps else q.pitch))
    d0 = b - (at[0] + at[-1]) / 2
    ax = tuple(round(x + d0, 4) for x in at)
    q.over_d = 1.30 if q.n < 3 else .95                               # (its beam turns ahead of the engine)
    rear = round(ax[-1] + q.over_d, 4)
    return Lay((Deck(round(ax[0] - .80, 4), rear, _dolly_z(q), "bogie"),), rear, ax, (), seat=(0.0, b))


def _dolly_z(q):
    return round(2 * q.tyre.r - .012 + .20, 3)


def dolly(v):
    s = Bench(v, "body")
    ax, r, z, w = v.axles, v.rear, v.bogie_z, v.wide / 2
    a, mid = ax[0] - .80, v.seat[1]
    s.side_plate("DOLLY BEAM", "body", [(a + .05, z - .04), (r - .05, z - .04), (r - .05, z - .20), (r - .50, z - .36), (a + .50, z - .36), (a + .05, z - .20)], (.40, .58), bevel=.008)
    for d in ax:
        s.box("AXLE BEAM", "body", (d - .14, d + .14), (-w + .20, w - .20), (z - .185, z - .045), .010)
    s.box("DOLLY DECK", "alu", (a + .06, r - .06), (-w + .086, w - .086), (z - .030, z), .003)
    edge(s, a, r, z, w, v.build, .13)
    for d in (a, r - .06):
        s.box("DECK END", "body", (d, d + .06), (-w + .086, w - .086), (z - .13, z + .006), .008)
    for q in (1, -1):
        lines_under(s, a + .5, r - .7, q * .582, z - .08)
    bolts(s, [(d + x, z - .14) for d in ax for x in (-.10, .10)], .58, .597)
    s.box("BOLSTER FRAME", "body", (mid - .62, mid + .62), (-.70, .70), (z, z + .035), .008)
    s.box("ENGINE BOX", "body", (r - .66, r - .10), (-w + .14, -.10), (z + .002, z + .60), .035, 2)
    s.box("ENGINE GRILLE", "dark", (r - .102, r - .096), (-w + .26, -.24), (z + .14, z + .48), .003, 0)
    s.box("ENGINE GRILLE", "dark", (r - .56, r - .20), (-w + .132, -w + .142), (z + .14, z + .48), .003, 0)
    s.tube("ENGINE PIPE", "castiron", [(r - .12, -.30, z + .50), (r - .055, -.30, z + .50), (r - .045, -.30, z + .44)], .030, 10)          # (low: the load lies close over it)
    s.box("STEERING BOX", "yellow_hose", (r - .46, r - .14), (w - .52, w - .16), (z + .002, z + .30), .02, 2)          # to steer it by hand
    if s.near:
        for k in range(3):
            s.tube("STEERING LEVER", "black", [(r - .38 + .08 * k, w - .34, z + .30), (r - .38 + .08 * k, w - .34, z + .42)], .010, 6)
        for y in (.16, -.16):                                         # the rods from the bolster to the axles
            s.tube("STEER ROD", "steel", [(ax[0] + .1, y, z - .28), (ax[-1] - .1, y, z - .28)], .025, 8)
    far = [plate("w", "body", [(-a, z), (-r, z), (-r, z - .20), (-(r - .5), z - .36), (-(a + .5), z - .36), (-a, z - .2)], SIDE, -w, w)]
    return s.ready([(r - .66, r - .1, w - .3, z, z + .6)], far)


def on_fifth(v):
    """A plate on the truck's fifth wheel that the front turning beam stands on."""
    s = Bench(v, "body")
    p, z, a = v.pin + .014, v.neck_z, v.ahead
    s.box("SADDLE PLATE", "body", (-a + .01, a - .01), (-.62, .62), (p, z), .012)
    for y in (.70, -.70):                                             # stops beside the fifth wheel: it cannot turn, the beam on it does
        s.box("SADDLE STOP", "body", (-.32, .32), (y - .055, y + .055), (p - .13, z - .02), .010)
    if s.near:
        for y in (.40, -.40):
            s.box("SADDLE RIB", "body", (-a + .04, a - .04), (y - .012, y + .012), (p + .01, z + .002), 0, 0)
    return s.ready([(-a, a, .62, p, z)])


_REACH = Number("reach", "From the truck to the dolly", 5.0, 60.0, .1)
_LAMPS = lambda q: {"head_z": q.neck_z - .06, "lamp_z": q.neck_z - .06, "lamp_y": .52, "out": .03}                    # noqa: E731
_PLAIN = {"guards": "none", "lamps": "small", "frame_paint": "body", "permit": "yes"}
MODULES = (
    Front("on_fifth", "On the truck itself, under a turning beam", on_fifth, weight=.1, asks=("ahead", "neck_z", "pin"), deck=(1.18, 1.50, 1.29), clear=lambda q: 4.0, stands=("none",), high=lambda q: q.neck_z),
    Chassis("long_flat", "Flat bed that pulls out up to three times", flat, weight=1, asks=("ahead", "rear", "floor", "wide", "pin", "pull", "joint", "axles"), fields=(TUBES, LOOK), lay=lay_flat,
            numbers={"length": (11.0, 16.5, .01, 13.6), "floor": (1.05, 1.65, .01, 1.30)}, tyres=(*BIG, *SMALL), lines=(2, 6), over=.17, pull=(13.0, 13.0, .5), girder=.29, legs=lambda q: q.floor - .17, under=lambda q: q.floor - .64,
            marks=lambda q, d: (q.floor - .19, 0.0) if q.deck_at(d) else (q.floor - .40, .21), gives=("floor", "spine", "pulls", "rests", "boards"), tare=lambda q, n: 4.0 + .28 * q.whole + .8 * n + 1.1 * (int(q.own("frame", q.F).get("tubes") or 1) - 1),
            usual={"body": "open", "frame_paint": "body", "steering": "led", "axles": 4, "stand": "square", "overhang": 2.10}),
    Chassis("pole_dolly", "A dolly that steers itself, the load between it and the truck", dolly, weight=.4, asks=("axles", "rear", "bogie_z", "wide", "seat"), fields=(_REACH, LOOK), lay=lay_dolly, fronts=("on_fifth",), axle=("low_arm",), tyres=SMALL,
            lines=(2, 5), over=.18, girder=.55, legs=lambda q: 1.0, under=lambda q: .60, out=.04, top=lambda q: _dolly_z(q) + .84, nose=_LAMPS, marks=lambda q, d: (_dolly_z(q) - .095, 0.0) if q.deck_at(d) else None,
            gives=("beam", "rests", "bogie", "boards", "narrow_nose"), tare=lambda q, n: 1.6 + 1.75 * n, usual={**_PLAIN, "body": "saddles", "load": "pole", "stand": "none", "steering": "bogie", "axles": 3, "ahead": .62}),
)
