"""The race team's semi-trailer (task 0884e): cars above, a workshop below, an office over the neck, a part of the side that slides out, an awning on the other
side, a platform at the rear that lifts to both decks. x = 0 the bed's front edge, z = 0 the low bed behind the neck."""
from __future__ import annotations

import numpy as np

from ..kit import rounded
from ..trailer_chassis._kit import Bench, Door, bar
from ..trailer_frame import Body
from . import _closed as C

OUT, WIDE = .85, 3.20                    # metres the side slides out; the awning reaches
REACH = 2.40                             # the platform behind the body
POSES = {"slide": {"out": {"slide_out": 1.0}}, "platform": {"low": {"platform": 1.0}, "high": {"platform": 1.0, "platform_up": 1.0}}, "side_door": {"open": {"door_side_l": 1.0}}}


def _plan(v):
    """(slide-out from, to, its foot, its top, the upper deck) – all numbers in one place."""
    L, H = v.long, v.height
    e, up = C.step_of(v)
    a = e + .55
    deck = round((H - .10) * .60, 3)
    return round(a, 3), round(min(a + 4.2, L * .72), 3), .06, round(deck - .16, 3), deck


def _window(s, d, z, y, side, name="WINDOW"):
    """Dark glass in a frame that stands proud; ``d``, ``z`` = from, to."""
    k = side
    ys = lambda a, b: (min(k * a, k * b), max(k * a, k * b))           # noqa: E731
    o = lambda g: rounded([(d[0] + g, z[0] + g), (d[1] - g, z[0] + g), (d[1] - g, z[1] - g), (d[0] + g, z[1] - g)], [.07 - g] * 4, 4 if s.near else 1)       # noqa: E731
    if s.near:
        s.side_plate(name + " RUBBER", "black", o(-.018), ys(y - .006, y + .007), both=False, holes=[o(.012)])
    s.side_plate(name, "smoke", o(.0), ys(y - .004, y + .002), both=False)


def make(v):
    s = Bench(v, zone=1)
    L, H, w = v.long, v.height, v.wide
    y, (e, up) = w / 2, C.step_of(v)
    a, b, z0, z1, deck = _plan(v)
    has = v.side == "yes"
    o = C.outline(v, L, H, .14)
    hole = [(a - .02, z0 - .02), (b + .02, z0 - .02), (b + .02, z1 + .02), (a - .02, z1 + .02)]
    da, dz = b + .25 if b + 1.2 < L - .3 else a + .4, min(2.05, deck - .15)
    C.shell(s, v, L, H, w, "smooth", outline=o, front_low=up - .14, holes=([C.door_hole(da, .85, .04, dz)], [hole] if has else ()), round_=.10, trim="body")
    s.box("SIDE STRIPE", "gloss", (.09, L - .11), (y - .004, y + .0015), (deck - .10, deck + .02), .001, 0, both=True)
    C.side_door(s, v, da, .85, .04, dz, y, 1, "door_side_l", steps=2, window=True)
    for q in ((.45, 1.35), (1.55, 2.45)):                             # the office over the neck
        if q[1] < e - .1:
            _window(s, q, (deck + .25, deck + .85), y, 1)
            _window(s, q, (deck + .25, deck + .85), y, -1)
    # inside: the upper deck, rails for the cars, benches with drawers, tools on the wall
    q = y - .061
    s.box("UPPER DECK", "grey", (.08, L - .16), (-q + .01, q - .01), (deck - .012, deck), 0, 0)
    for d in np.arange(.30, L - .2, .70 if s.near else 2.8):
        s.box("DECK BEAM", "alu", (d - .030, d + .030), (-q + .004, q - .004), (deck - .085, deck - .013), .004)
    for k in (-.72, .72):
        s.box("CAR TRACK", "alu", (e + .3, L - .18), (k - .17, k + .17), (deck, deck + .014), .003)
        if s.near:
            for d in np.arange(e + .6, L - .3, .30):
                s.box("TRACK SLOT", "dark", (d - .03, d + .03), (k - .10, k + .10), (deck + .0135, deck + .0148), 0, 0)
    s.box("WORK FLOOR", "grey", (e + .04, L - .13), (-q, q), (.002, .014), 0, 0)
    s.box("STEP WALL", "plate_white", (e + .006, e + .026), (-q, q), (0, up), .002)
    f0, f1 = (b + 1.30 if b + 1.30 < L - 1.5 else a + 1.4), L - .30
    m = max(1, round((f1 - f0) / .80))
    for k in range(m):                                                 # a bench along the left: drawers below, tools above
        p0, p1 = f0 + (f1 - f0) * k / m, f0 + (f1 - f0) * (k + 1) / m
        s.box("CABINET", "grey", (p0 + .003, p1 - .003), (q - .55, q), (.02, .86), .004)
        for r in range(5 if s.near else 0):
            s.box("DRAWER", "body" if k % 2 else "grey", (p0 + .02, p1 - .02), (q - .566, q - .548), (.08 + r * .155, .22 + r * .155), .004)
            s.box("DRAWER GRIP", "alu", (p0 + .08, p1 - .08), (q - .580, q - .564), (.196 + r * .155, .208 + r * .155), .003)
    s.box("BENCH", "stainless", (f0, f1), (q - .60, q), (.86, .895), .006)
    s.box("TOOL WALL", "alu", (f0, f1), (q - .02, q), (1.0, deck - .55), .002)
    if s.near:
        for i, d in enumerate(np.arange(f0 + .10, f1 - .06, .13)):
            t = .12 + .16 * C._rand(i + 1)
            s.box("TOOL", "steel" if i % 3 else "red_hose", (d - .012, d + .012), (q - .040, q - .018), (deck - .72 - t, deck - .72), .004)
    s.box("LAMP STRIP", "white_lamp", (e + .2, L - .4), (-.05, .05), (deck - .108, deck - .090), .003)
    # the part of the right side that slides out: a room with its own floor, roof and ends
    if has:
        n1 = "slide_out"
        s.box("SLIDE SIDE", "body", (a, b), (-y + .003, -y + .050), (z0, z1), .010, 1, node=n1)
        for z, h in ((z0, "SLIDE FLOOR"), (z1 - .05, "SLIDE ROOF")):
            s.box(h, "plate_white", (a + .02, b - .02), (-y + .045, -y + .12 + OUT), (z + .002, z + .048), .004, node=n1)
        for d in (a + .02, b - .06):
            s.box("SLIDE END", "body", (d, d + .04), (-y + .045, -y + .12 + OUT), (z0 + .048, z1 - .052), .003, node=n1)
        s.box("SLIDE RIM", "alu", (a - .010, b + .010), (-y - .003, -y + .010), (z1 - .008, z1 + .022), .004, node=n1)
        for d in (a - .010, b - .020):
            s.box("SLIDE RIM", "alu", (d, d + .030), (-y - .0025, -y + .010), (z0 - .018, z1 - .008), .004, node=n1)
        for p in ((a + .35, a + 1.55), (b - 1.55, b - .35)):
            _w = len(s.m.parts)
            _window(s, p, (z0 + .85, z1 - .25), y - .003, -1)
            for part in s.m.parts[_w:]:
                part.node = n1
        s.box("SLIDE BENCH", "seat", (a + .20, b - .20), (-y + .06, -y + .55), (z0 + .07, z0 + .46), .04, 2, node=n1)
        s.box("SLIDE SEAL", "black", (a - .02, b + .02), (-y + .006, -y + .030), (z1 + .004, z1 + .026), .003)
        for d in (a + .5, b - .5):
            s.box("SLIDE RAIL", "steel", (d - .04, d + .04), (-y + .10, -y + .10 + OUT), (z0 - .055, z0 - .004), .004, node=n1)
        s.m.doors[n1] = Door((s.x((a + b) / 2), -y, z0), "slide", (0.0, -OUT, 0.0))
    # the awning on the left: a cassette under the roof, two arms, cloth
    if v.shade == "yes":
        g0, g1, h, r0 = e + .10, L - .45, H + .045, y - .075           # on the roof's edge: nothing stands out beside the body on the road
        s.box("AWNING CASE", "body", (g0 - .06, g1 + .06), (y - .145, y - .012), (H - .008, H + .125), .035, 2, both=False)
        out = v.awning == "out"
        far = WIDE if out else .03
        k, mm = v.pick(24, 16, 3), v.pick(10, 7, 3)
        U, W = np.meshgrid(np.linspace(0, 1, k), np.linspace(0, 1, mm), indexing="ij")
        C.sheet(s, "AWNING", np.stack([s.x(0) - (g0 + (g1 - g0) * U), r0 + far * W, h - (.62 * far / WIDE) * W - .05 * far / WIDE * np.sin(np.pi * W) + (.035 * (1 - W) if out else 0)], 2), up=(0, 0, 1))
        z_end = h - .62 * far / WIDE
        s.box("AWNING BAR", "alu", (g0, g1), (r0 + far + .005, r0 + far + .050), (z_end - .035, z_end + .03), .010)
        if out:
            for d in (g0 + .12, g1 - .12):
                s.add(bar("AWNING ARM", "alu", [(s.x(d), r0 + .02, h - .02), (s.x(d), r0 + far + .02, z_end - .03)], [(-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02)], (0, 0, 1.0)))
                s.tube("AWNING LEG", "alu", [(d, r0 + far + .03, z_end - .02), (d, r0 + far + .03, .03 - v.floor)], .024, 8)
                s.box("AWNING FOOT", "galv", (d - .11, d + .11), (r0 + far - .08, r0 + far + .14), (.012 - v.floor, .030 - v.floor), .004)
    # on the roof: cooling, a rail
    s.box("AIR CONDITIONER", "plate_white", (e + .3, e + 1.35), (-.40, .40), (H - .012, H + .17), .05, 2)
    s.box("AIR CONDITIONER GRILLE", "black", (e + 1.34, e + 1.356), (-.30, .30), (H + .03, H + .13), .003)
    # the rear: a frame, a door that folds down as the platform, a fixed field above
    C.rear_frame(s, v, L, w, 0.0, H, "body", .085, .13, .12)
    s.box("LIFT RAIL", "steel", (L - .006, L + .030), (y - .080, y - .008), (-.02, H - .14), .006, both=True)
    s.box("LIFT RAIL SLOT", "dark", (L + .029, L + .0305), (y - .058, y - .030), (.02, H - .18), 0, 0, both=True)
    p, t = y - .095, "platform"
    top = min(REACH, H - .20)
    s.box("PLATFORM", "body", (L + .034, L + .082), (-p, p), (.040, .040 + top), .010, node=t, zone=2)
    s.box("PLATFORM INSIDE", "alu", (L + .026, L + .036), (-p + .05, p - .05), (.07, .01 + top), .002, node=t)
    for k in np.arange(.2, top - .1, .16) if s.near else ():
        s.box("PLATFORM TREAD", "alu", (L + .020, L + .028), (-p + .06, p - .06), (k - .010, k + .010), .002, 0, node=t)
    s.box("PLATFORM FOOT", "steel", (L + .032, L + .080), (-p, p), (-.03, .042), .010, node="platform_up")
    s.box("PLATFORM CARRIAGE", "steel", (L + .031, L + .060), (y - .078, y - .010), (-.02, .60), .006, both=True, node="platform_up")
    if H - .13 - (.05 + top) > .05:
        s.box("UPPER REAR", "body", (L - .060, L - .020), (-p, p), (.05 + top, H - .125), .004, zone=2)
    s.m.doors["platform_up"] = Door((s.x(L + .05), 0.0, 0.0), "slide", (0.0, 0.0, deck))
    s.m.doors["platform"] = Door((s.x(L + .056), 0.0, .034), "y", 90.0, "platform_up")
    C.lamps(s, v, 1.05, .14, .07)
    return C.ready(s, v, y, [(e, L, y, -.14, H), (0, e, y, up - .14, H)], POSES)


MODULE = Body(
    "race", "Race team: cars, workshop, office", make, weight=.3, asks=("long", "height", "wide", *C.STEP, "axles", "tyre_r"), needs=(("low", "This body is made for a low bed behind a neck"),),
    fields=(C.choice("side", "Side that slides out", ("yes", "Yes, on the right", 2), ("no", "No", 1)), C.choice("shade", "Awning", ("yes", "Yes, on the left", 3), ("no", "No", 1))),
    states=(C.choice("slide", "Side", ("in", "In", 4), ("out", "Slid out", 1)), C.choice("awning", "Awning", ("in", "In", 4), ("out", "Out", 1)),
            C.choice("platform", "Lifting platform", ("up", "Folded up", 5), ("low", "Down at the lower deck", 1), ("high", "Up at the upper deck", 1)), C.choice("side_door", "Side door", ("closed", "Closed", 6), ("open", "Open", 1))),
    poses=POSES, only={"slide": ("side", ("yes",)), "awning": ("shade", ("yes",))}, high=lambda v: v.height + .17, back=lambda v: .09 if v.platform == "up" else min(REACH, v.height - .20) + .08,
    height=(2.6, 3.30, .01, 2.90), dense=.7, edge="box", mass=6.5, special=lambda v: v.platform != "up" or v.side_door == "open" or v.side == "yes" and v.slide == "out" or v.shade == "yes" and v.awning == "out",
    side=lambda v: max(WIDE + .07 if v.shade == "yes" and v.awning == "out" else 0, OUT if v.side == "yes" and v.slide == "out" else 0, .90 if v.side_door == "open" else 0),
    usual={"lamps": "small", "guards": "none", "stand": "square", "left": ("lockers",), "right": ("lockers",), "under": ()},
    moving={"slide_out": "Side that slides out", "platform": "Lifting platform, folds", "platform_up": "Lifting platform, up and down", "door_side_l": "Side door"})
