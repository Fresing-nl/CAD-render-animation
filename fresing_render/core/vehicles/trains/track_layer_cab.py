"""The front of the machine that lays the track (task 0907c): the cab over the crawler, a passage with ladders at both sides, an open platform with a roof where two people watch the
rails being picked up, the arms that lift them off the ballast, the front bogie hanging lifted. x = 0 where it meets the beam (``track_layer.py``), to the front; z = 0 the finished rails."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M, words
from ... import rail_lay
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..machines import beacon
from ..parts import seat
from ..train_frame import Head
from ._look import LIMITS, Look, drawn
from ._works import C, YELLOW, beam, box_beam, grating, hazard, hung_bogie, kit_model, ladder, ram, rail_clamp, railing, sign, work_lamp

LONG = 8.08                         # metres in front of the beam
AT = -2.1                           # u of x = 0
CAB, PASS = 4.0, 5.25               # the cab reaches to here, the passage to here
W, SILL, TOP_, ROOF = 1.50, 2.35, 3.66, 3.80
DECK = 1.30
FLOOR = 1.68                        # the cab's own floor, over the machine's beams
GATE = (7.27, 7.80)                 # where one climbs up to the platform: in front of the arms


@drawn
def cab(v):
    s = Look(v, LIMITS["machine_cab"], 0, drop=("BOLT", "HOSE CLIP", "BRAKE", "HANGER PIN"))
    s.boxes += [((CAB, 3.0, 2.5), (CAB / 2, 0, 2.55)), ((LONG - CAB, 2.9, .2), ((LONG + CAB) / 2, 0, 1.2)), ((LONG - PASS, 2.9, .08), ((LONG + PASS) / 2, 0, 3.56))]
    frame(s, v)
    house(s, v)
    front(s, v)
    s.put(hung_bogie(v, 6.55, .19))
    arms(s, v)
    if v.near:
        inside(s, v)
        lamps(s, v)
    return s.ready()


def frame(s, v):
    r = v.pick(.006, .003, 0)
    side = [(0, DECK), (4.7, DECK), (5.1, DECK - .22), (LONG - .06, DECK - .22), (LONG - .06, DECK - .02), (5.45, DECK - .02), (4.02, SILL), (0, SILL)]
    s.both(M.slab("FRONT SIDE", C, rounded(side, [0, .1, .1, .01, .01, .12, .06, 0], v.pick(5, 2, 1)), SIDE, W - .016, W, r, seg=1), M.slab("FRONT SIDE", C, side, SIDE, 1.355, 1.367, 0))
    s.both(M.slab("FRONT EDGE", C, rect(0, 1.355, 4.0, W - .005, 0), TOP, SILL - .014, SILL + .002, 0), M.slab("FRONT EDGE", C, rect(0, 1.355, 4.7, W - .005, 0), TOP, DECK - .002, DECK + .014, 0), M.slab("FRONT EDGE", C, rect(5.4, 1.355, LONG - .06, W - .005, 0), TOP, DECK - .036, DECK - .018, 0))
    s.put(M.slab("CAB BED", C, rect(.05, -1.36, 4.6, 1.36, 0), TOP, DECK, DECK + .02, 0))
    if not v.near:
        return
    for x in (1.2, 1.75, 2.45, 3.0, 4.3):                           # over the crawler's post
        s.put(beam("BED BEAM", C, (x, -1.36, DECK + .09), (x, 1.36, DECK + .09), "I", .16, .10))
    for x in np.arange(5.35, LONG - .2, .62):
        s.put(beam("DECK BEAM", C, (x, -1.36, DECK - .10), (x, 1.36, DECK - .10), "U", .12, .06))
    s.put(M.slab("HEADSTOCK", C, rect(-1.46, .88, 1.46, DECK - .01, .02, 2), FRONT, LONG - .07, LONG, r, seg=1), beam("HEADSTOCK", C, (LONG - .12, -1.40, .90), (LONG - .12, 1.40, .90), "box", .02, .16))
    for y in (1.2, .3, -.3, -1.2):
        s.put(M.slab("HEADSTOCK RIB", C, [(LONG - .9, DECK - .20), (LONG - .06, DECK - .20), (LONG - .06, .90), (LONG - .22, .90)], SIDE, y - .006, y + .006, 0))
    s.put(tube("BOGIE LIFT POST", "chrome", [(6.55, 0, .19 + .90), (6.55, 0, DECK - .05)], .15, v.pick(28, 14, 6)))
    for k in (1, -1):
        s.both(M.slab("BOGIE HOOK", YELLOW, rounded([(6.55 + k * .55 - .045, DECK - .20), (6.55 + k * .55 + .045, DECK - .20), (6.55 + k * .55 + .045, .80), (6.55 + k * .55 + .12, .80), (6.55 + k * .55 + .12, .74), (6.55 + k * .55 - .045, .74)], .015, 2), SIDE, 1.085, 1.115, 0))


def house(s, v):
    """Four walls with rounded corners that lean in a little, windows in rubber, a roof that stands out on all sides."""
    r, t = .085, .045
    out = []
    seg = v.pick(8, 4, 2)
    windows = [[(2.02, 2.60), (3.62, 2.60), (3.62, 3.42), (2.02, 3.42)], [(.36, 2.52), (1.72, 2.60), (1.72, 3.42), (.36, 3.42)]]
    windows = [rounded(w, .09, v.pick(6, 3, 1)) for w in windows]
    rear, screen, door = (rounded(w, .08, v.pick(6, 3, 1)) for w in ([(-1.16, 2.50), (1.16, 2.50), (1.16, 3.40), (-1.16, 3.40)], [(-.10, 2.52), (1.20, 2.52), (1.20, 3.42), (-.10, 3.42)], [(-.92, 2.42), (-.36, 2.42), (-.36, 3.36), (-.92, 3.36)]))
    wall = lambda a, b: rect(a, SILL, b, TOP_, 0)                                                                 # noqa: E731
    if v.near:
        for sg in (1, -1):
            out.append(M.slab("CAB SIDE", C, wall(r, CAB - r), SIDE, min(sg * (W - t), sg * W), max(sg * (W - t), sg * W), 0, holes=windows))
            for w in windows:
                out += pane(v, w, sg)
        out.append(M.slab("CAB REAR", C, wall(-W + r, W - r), FRONT, 0, t, 0, holes=[rear]))
        out.append(M.slab("CAB FRONT", C, wall(-W + r, W - r), FRONT, CAB - t, CAB, 0, holes=[screen, door]))
        out += face(v, rear, 0.0, -1) + face(v, screen, CAB, 1) + face(v, door, CAB, 1, "CAB DOOR WINDOW")
        for x, y, a0 in ((r, W - r, 90), (CAB - r, W - r, 0), (r, -W + r, 180), (CAB - r, -W + r, 270)):
            a = np.radians(np.linspace(a0, a0 + 90, seg + 1))
            o = [(x + r * math.cos(q), y + r * math.sin(q)) for q in a] + [(x + (r - t) * math.cos(q), y + (r - t) * math.sin(q)) for q in a[::-1]]
            out.append(M.slab("CAB CORNER", C, o, TOP, SILL, TOP_, 0))
        # the wall's lower half in the passage, the door in it from the cab's floor up, a step before it
        out.append(M.slab("CAB FRONT", C, rect(-1.355, DECK + .02, 1.355, SILL, 0), FRONT, CAB - t, CAB, 0))
        gap = rounded([(-1.04, FLOOR + .02), (-.24, FLOOR + .02), (-.24, 3.50), (-1.04, 3.50)], .06, v.pick(5, 2, 1))
        out.append(M.slab("DOOR GAP", "black", gap, FRONT, CAB + .0004, CAB + .0012, 0, holes=[M.grown(gap, -.012)]))
        s.put(M.slab("DOOR STEP", "galv", rect(CAB + .01, -1.04, CAB + .30, -.24, .01, 1), TOP, DECK + .17, DECK + .20, 0), M.slab("DOOR STEP", C, rect(-1.04, DECK, -1.02, DECK + .17, 0), FRONT, CAB + .01, CAB + .29, 0), M.slab("DOOR STEP", C, rect(-.26, DECK, -.24, DECK + .17, 0), FRONT, CAB + .01, CAB + .29, 0))
        if v.close:
            out += [p for z in (1.90, 2.62, 3.30) for p in M.hinge((CAB + .002, -1.04, z), (0, 0, 1), (1, 0, 0), .10, .010, .035, C)]
            out.append(tube("DOOR GRIP", "stainless", [(CAB, -.30, 2.42), (CAB + .05, -.30, 2.43), (CAB + .05, -.30, 2.72), (CAB, -.30, 2.73)], .009, 8, spline=3))
    else:
        out.append(M.slab("CAB WALLS", C, rect(0, -W, CAB, W, 0), TOP, SILL, TOP_, 0))
        for sg in (1, -1):
            out += [M.slab("CAB WINDOW", "gloss", w, SIDE, min(sg * W, sg * (W + .004)), max(sg * W, sg * (W + .004)), 0) for w in windows]
        out += [M.slab("CAB WINDOW", "gloss", rear, FRONT, -.004, 0, 0), M.slab("CAB WINDOW", "gloss", screen, FRONT, CAB, CAB + .004, 0), M.slab("CAB WINDOW", "gloss", door, FRONT, CAB, CAB + .004, 0)]
    lean = lambda V: V * np.stack([np.ones(len(V)), 1 - .030 * np.clip((V[:, 2] - SILL) / (TOP_ - SILL), 0, 1), np.ones(len(V))], 1)                                      # noqa: E731
    for p in out:
        p.V = lean(p.V)
        s.put(p)
    # ---- the roof: a pressed lid with a drip edge, wider than the cab, its front edge over the passage
    R = rounded([(-.32, -1.50), (CAB + 1.05, -1.50), (CAB + 1.05, 1.50), (-.32, 1.50)], .14, v.pick(8, 3, 1))
    s.put(M.slab("CAB ROOF", "panel_grey", R, TOP, TOP_ + .035, ROOF, v.pick(.035, .02, 0), seg=v.pick(3, 1, 1), both=False), M.slab("CAB ROOF EDGE", C, M.grown(R, .008), TOP, TOP_ - .02, TOP_ + .036, v.pick(.005, 0, 0), seg=1))
    if not v.near:
        return
    s.both(tube("ROOF POST", C, [(CAB + .97, 1.40, DECK), (CAB + .97, 1.40, TOP_)], .030, v.pick(12, 6, 4)))
    # on it: the cooler, two beacons, a horn, a row of ribs
    s.put(M.slab("ROOF COOLER", "panel_grey", rounded([(1.15, ROOF - .01), (2.75, ROOF - .01), (2.62, ROOF + .20), (1.28, ROOF + .20)], .05, 3), SIDE, -.55, .55, v.pick(.03, .01, 0), seg=v.pick(3, 1, 1)))
    s.close(*[revolve("COOLER FAN", "black", [(0, .004), (.17, .004), (.19, .010), (.20, 0), (0, 0)], 28, "z").moved(t=(x, 0, ROOF + .198)) for x in (1.62, 2.28)])
    if v.close:
        s.put(*[tube("FAN GUARD", "greypaint", [(x + q * math.cos(a), q * math.sin(a), ROOF + .212) for a in np.linspace(0, 2 * math.pi, 25)], .003, 4) for x in (1.62, 2.28) for q in (.05, .10, .15, .19)])
        s.both(*[M.slab("ROOF RIB", "panel_grey", rounded([(x - .03, ROOF - .002), (x + .03, ROOF - .002), (x + .018, ROOF + .012), (x - .018, ROOF + .012)], .004, 1), SIDE, .70, 1.36, 0) for x in np.arange(.15, CAB + .9, .42)])


def pane(v, w, sg):
    """A window in the side wall."""
    ps = M.pane_in("CAB WINDOW", w if sg > 0 else [(-x, z) for x, z in w], None)
    R = np.stack([[sg * 1.0, 0, 0], [0, 0, 1.0], [0, sg * 1.0, 0]], 1).astype(float)
    return [p.moved(R, (0, sg * W, 0)) for p in ps]


def face(v, w, x, k, name="CAB WINDOW"):
    """A window in the front or rear wall."""
    ps = M.pane_in(name, w if k > 0 else [(-y, z) for y, z in w], None)
    R = np.stack([[0, k * 1.0, 0], [0, 0, 1.0], [k * 1.0, 0, 0]], 1).astype(float)
    return [p.moved(R, (x, 0, 0)) for p in ps]


def front(s, v):
    """The passage and the platform: open floor, railings, a light roof on four posts."""
    y = 1.43
    z = 3.52
    lid = rounded([(PASS - .05, -1.46), (LONG + .04, -1.46), (LONG + .04, 1.46), (PASS - .05, 1.46)], .10, v.pick(6, 3, 1))
    s.put(M.slab("PLATFORM ROOF", "panel_grey", lid, TOP, z, z + .055, v.pick(.018, .01, 0), seg=v.pick(2, 1, 1), both=False))
    for x in (PASS + .10, LONG - .10):
        s.both(tube("PLATFORM POST", YELLOW, [(x, y, DECK - .02), (x, y, z)], .028, v.pick(14, 6, 4)))
    s.put(grating(v, 4.05, LONG - .08, -1.36, 1.36, DECK))
    if not v.near:
        s.both(tube("HAND RAIL", YELLOW, [(PASS + .1, y, DECK + 1.05), (LONG - .1, y, DECK + 1.05)], .025, 4))
        return
    s.both(railing(v, [(CAB + 1.0, y, DECK), (GATE[0], y, DECK)], 1.05), tube("RAIL POST", YELLOW, [(GATE[1], y, DECK), (GATE[1], y, DECK + 1.05), (LONG - .10, y, DECK + 1.05)], .0205, v.pick(10, 6, 4)))
    s.put(railing(v, [(LONG - .10, y, DECK), (LONG - .10, -y, DECK)], 1.05))
    for x in np.linspace(PASS + .1, LONG - .1, v.pick(5, 3, 2)):
        s.put(beam("ROOF BOW", "panel_grey", (x, -y, z - .025), (x, y, z - .025), "box", .05, .03))
    s.both(beam("ROOF EDGE", "panel_grey", (PASS, y, z - .025), (LONG, y, z - .025), "box", .05, .03))
    # up to it at both sides, with a gate chain; a cupboard, the red cylinder beside the door
    m = sum(GATE) / 2
    s.both(ladder(v, m, 1.475, .30, DECK - .02, .44), *[tube("LADDER GRIP", YELLOW, [(q, 1.45, DECK - .10), (q, 1.50, DECK - .02), (q, 1.50, DECK + .92), (q, 1.44, DECK + 1.0)], .017, v.pick(9, 5, 4)) for q in GATE])
    s.close(*[tube("GATE CHAIN", "tap_red", [(GATE[0] + .02, 1.44, h), (m - .12, 1.445, h - .07), (m, 1.445, h - .09), (m + .12, 1.445, h - .07), (GATE[1] - .02, 1.44, h)], .008, 6, spline=3) for h in (DECK + .55, DECK + 1.0)], both=True)
    s.box("TOOL CUPBOARD", "panel_grey", (CAB + .02, CAB + .36), (.30, 1.25), (DECK + .01, DECK + .98), .02, 2)
    s.put(revolve("FIRE EXTINGUISHER", "tap_red", [(0, 0), (.075, 0), (.080, .02), (.080, .42), (.05, .49), (.022, .51), (.022, .55), (0, .55)], v.pick(20, 10, 5), "z").moved(t=(PASS + .26, -1.27, DECK + .06)))
    # the desk with its levers, two seats that turn
    s.put(M.slab("PLATFORM DESK", "greypaint", rounded([(7.12, DECK + .78), (7.52, DECK + .86), (7.60, DECK + 1.02), (7.52, DECK + 1.04), (7.10, DECK + .90)], .02, 2), SIDE, -.92, .92, v.pick(.008, 0, 0), seg=1), M.slab("DESK FOOT", "greypaint", rect(7.25, DECK, 7.47, DECK + .84, .02, 1), SIDE, -.85, -.70, 0), M.slab("DESK FOOT", "greypaint", rect(7.25, DECK, 7.47, DECK + .84, .02, 1), SIDE, .70, .85, 0))
    for q in (.50, -.50):
        s.put([p.moved(np.eye(3) * [1.0, 1.0, .88], (6.62, q, DECK + .22)) for p in seat("SEAT", .48, True)], tube("SEAT POST", "black", [(6.62, q, DECK), (6.62, q, DECK + .25)], .05, v.pick(14, 8, 4)))
        s.box("DESK SCREEN", "gloss", (7.42, 7.45), (q - .15, q + .15), (DECK + 1.04, DECK + 1.25), .01, 1)
        if v.close:
            for d in (-.30, -.24, .22, .28, .34):
                s.put(tube("DESK LEVER", "black", [(7.26, q + d, DECK + .90), (7.24, q + d, DECK + 1.02)], .006, 6), revolve("DESK LEVER", "black", [(0, -.014), (.012, -.010), (.014, 0), (.012, .010), (0, .014)], 10, "z").moved(t=(7.24, q + d, DECK + 1.025)))
    s.put(hazard((LONG + .001, 0, 1.09), (0, 1, 0), (0, 0, 1), 1.1, .24))


def arms(s, v):
    """An arm at each side reaches down in front of the crawler and lifts the rail that lies ready."""
    u = 4.75
    (y, z), (y1, z1) = rail_lay.rail([u, u - .2])
    x = u - AT
    s.both(rail_clamp(v, (x, y, z), 1, 0.0, math.atan2(z - z1, .2)))
    a, e = np.array([4.55, 1.545, 1.62]), np.array([x, y, z + .33])
    t = (e - a) / np.linalg.norm(e - a)
    if not v.near:
        s.both(tube("PICK-UP ARM", C, [a, e], .09, 4))
        return
    up = np.cross([0, 1.0, 0], t) * -1
    up = up / np.linalg.norm(up)
    long = np.linalg.norm(e - a)
    s.both(box_beam("PICK-UP ARM", C, a - t * .14, a + t * long * .68, .21, .10, .02, up), box_beam("PICK-UP TUBE", "scuffed", a + t * long * .5, e, .13, .065, .012, up), M.pin(a - [0, .07, 0], a + [0, .075, 0], .045))
    s.both(box_beam("PICK-UP HEAD", C, e + [0, 0, .10], e + [0, 0, -.02], .15, .044, .014, (1, 0, 0)))
    b = np.array([4.05, 1.545, 1.36])
    s.both(ram("PICK-UP RAM", b, a + t * long * .52 - up * .13, .052, .75, way=(0, 0, 1)), M.pin(b - [0, .05, 0], b + [0, .06, 0], .032))
    s.both(ram("PICK-UP SLIDE", a + t * .22 + up * .15, e - t * .20 + up * .11, .032, .70, way=up), hazard(a + t * long * .30 + np.array([0, .0508, 0]), -t, -up if up[2] < 0 else up, .42, .15, stripe=.05))
    if v.close:
        p, q = M.port(b, a + t * long * .52 - up * .13, .052, .75, .1, (0, 0, 1)), M.port(a + t * .22 + up * .15, e - t * .20 + up * .11, .032, .70, .1, up)
        s.both(M.hose([p, p + [0, 0, .10], [4.02, 1.53, 1.62], [3.95, 1.51, 1.75]], .012), M.hose([q, q + up * .10, [4.45, 1.55, 1.95], [4.10, 1.51, 1.92]], .012))


def inside(s, v):
    """What one sees through the windows: pale walls, a desk to the rear where the sleepers come down, one to the front, two seats."""
    z = FLOOR
    s.box("CAB FLOOR", "interior", (.08, CAB - .08), (-1.34, 1.34), (z - .03, z), 0, 0)
    s.box("CAB CEILING", "headliner", (.08, CAB - .08), (-1.38, 1.38), (TOP_ - .05, TOP_ - .03), 0, 0)
    s.both(M.slab("CAB LINING", "headliner", rect(.09, SILL, CAB - .09, 2.50, 0), SIDE, 1.40, 1.42, 0))
    s.put(M.slab("REAR DESK", "interior", rounded([(.10, 1.72), (.55, 1.72), (.72, 2.36), (.55, 2.46), (.10, 2.44)], .03, 2), SIDE, -1.1, 1.1, 0))
    for x, y, k in ((1.35, .55, -1), (1.35, -.55, -1), (2.95, .60, 1)):
        s.put([p.moved(np.diag([k, k, 1.0]) * [1, 1, .95], (x, y, z + .10)) for p in seat("SEAT", .48, v.close)])
    if v.close:
        for y in (-.75, -.25, .25, .75):
            s.box("DESK SCREEN", "gloss", (.42, .45), (y - .18, y + .18), (2.46, 2.68), .01, 1)
        s.put(M.slab("FRONT DESK", "interior", rounded([(CAB - .60, 1.72), (CAB - .12, 1.72), (CAB - .12, 2.44), (CAB - .55, 2.40), (CAB - .66, 2.30)], .03, 2), SIDE, -.05, 1.25, 0))
        s.box("SWITCH CUPBOARD", "panel_grey", (2.2, 3.0), (-1.36, -.95), (z, 3.1), .01, 1)


def lamps(s, v):
    m = kit_model()
    for k in (1, -1):
        beacon(m, (CAB + .75, k * 1.15, ROOF), name=f"beacon.{'L' if k > 0 else 'R'}")
        work_lamp(m, f"rear.{'L' if k > 0 else 'R'}", (-.36, k * 1.10, TOP_ - .05), (-1, 0, -.55), (.15, .11, .06))
        work_lamp(m, f"front.{'L' if k > 0 else 'R'}", (LONG + .02, k * 1.05, 3.44), (1, 0, -.35), (.15, .11, .06))
        work_lamp(m, f"pick.{'L' if k > 0 else 'R'}", (4.95, k * 1.40, DECK - .32), (.55, k * .25, -1), (.13, .105, .055))
    s.out += m.parts
    s.lamps += m.lamps
    for k, n in ((1, "L"), (-1, "R")):
        s.lamp_at(f"head.{n}", "white", (LONG + .02, k * 1.24, DECK + .16), (.05, .17, .17))
        s.lamp_at(f"tail.{n}", "red", (LONG + .02, k * 1.03, DECK + .16), (.05, .15, .15))
    s.lamp_at("top", "white", (LONG + .06, 0, 3.545), (.05, .17, .10))
    for k in (1, -1):
        s.logo.append((k, 2.0, 1.86, 1.5, .62, W + .001))
        s.put(M.slab("NUMBER PLATE", C, rect(-.62, DECK + .34, .62, DECK + .56, .01, 1), FRONT, LONG - .075, LONG - .065, 0)) if k > 0 else None
        if v.close:
            s.put(sign("warn", .16, (3.55, k * (W + .002), 1.62), (0, k, 0)))
    s.put(words.strip("number", .13, 1.16, (LONG - .064, 0, DECK + .45), (1, 0, 0), "auto", name="FRONT NUMBER", lift=.002))
    # two horns under the roof's edge
    if v.close:
        for y in (.25, .37):
            s.put(revolve("HORN", "chrome", [(.012, -.22), (.014, -.08), (.030, -.02), (.055, 0), (.050, .002), (.02, -.03), (0, -.03)], 18, "x").moved(t=(CAB + 1.02, y, TOP_ - .06)))


MODULES = (
    Head("layer_cab", "Cab and front platform of a laying machine", cab, version=1, limit="machine_cab", weight=.05, kinds=("rail_wagon",), long=lambda v: LONG, mass=9.0, asks=("end",), says=("number",)),
)
