"""Hook lift with a roll-off container (task 0883h). The hook stands 1.57 m above the container's underside."""
import math

import numpy as np

from ..trailer_parts import revolve
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import BARE, HALF, OVER_THE_REAR, Bed, cargo, grounded, leaves, mark, ram, rim_tube, subframe, tipped

SUB = .14
RUN = .53                                   # the runners' middle: 1.06 m apart
HOOK = 1.57
D0 = .42                                    # the container's front wall
ROLL = SUB + .02                            # the runners' underside when it lies on the truck
DOORS = ("ROLL DOOR", "ROLL DOOR POST", "ROLL DOOR BEAM", "ROLL DOOR BAR", "ROLL DOOR HANDLE")


def can(s, C, h, closed, load, deep=0.0):
    """The container, its front at d = 0, its underside at z = 0."""
    w, f = 2 * HALF - .05, .20
    y, z1 = w / 2, f + h
    n = "body"
    s.box("RUNNER", "body", (.02, C - .10), (RUN - .035, RUN + .035), (0, .012), .003, both=True)
    s.box("RUNNER", "body", (.02, C - .10), (RUN - .006, RUN + .006), (.012, f - .012), 0, both=True)
    s.box("RUNNER", "body", (.02, C - .05), (RUN - .035, RUN + .035), (f - .024, f - .012), .003, both=True)
    for d in np.arange(.25, C - .1, .50 if s.near else 1.8):
        s.box("ROLL BEARER", "body", (d - .025, d + .025), (-y + .03, y - .03), (f - .085, f - .012), .004)
    s.box("ROLL FLOOR", "body", (.0, C - .02), (-y + .02, y - .02), (f - .012, f), 0)
    s.box("ROLL SIDE", "body", (.01, C - .06), (y - .050, y - .042), (f, z1 - .05), 0, both=True)
    s.box("ROLL SILL", "body", (.0, C), (y - .055, y - .006), (f - .05, f + .05), .010, both=True)
    s.box("ROLL RIM", "body", (-.02, C), (y - .085, y), (z1 - .09, z1), .016, 2 if s.close else 1, both=True)
    m = max(3, round(C / .62))
    for k, d in enumerate(np.linspace(.04, C - .05, m + 1)):
        s.box("ROLL POST", "body", (d - .035, d + .035), (y - .043, y - .006), (f + .04, z1 - .08), .009, both=True)
        if s.near and k % 2 and h > .7:                                                  # hooks for the net
            s.tube("NET HOOK", "steel", [(d - .10, y - .004, z1 - .12), (d - .10, y + .022, z1 - .13), (d - .10, y + .022, z1 - .09)], .007, 5, both=True)
    s.box("ROLL FRONT", "body", (.0, .010), (-y + .02, y - .02), (f, max(z1, HOOK + .10) if h > 1.2 else z1), 0)
    s.box("ROLL FRONT RIM", "body", (-.03, .05), (-y + .086, y - .086), (z1 - .09, z1), .014)
    for q in (.24, y - .10):
        s.box("ROLL FRONT POST", "body", (-.075, -.001), (q - .045, q + .045), (.02, max(z1 - .05, HOOK + .04) if q < .5 else z1 - .05), .010, both=True)
    # the bale the hook takes
    rim_tube(s, "HOOK BALE", "steel", [(-.05, -.24, HOOK - .10), (-.10, -.16, HOOK), (-.10, .16, HOOK), (-.05, .24, HOOK - .10)], .025)
    s.box("BALE BEAM", "body", (-.09, -.001), (-.285, .285), (HOOK + .03, HOOK + .13), .010) if z1 < HOOK else None
    q = RUN                                                                              # rollers at the rear: it rolls on the ground on them
    if q:
        s.add(revolve("ROLL WHEEL", "steel", [(0, -.10), (.09, -.10), (.10, -.09), (.10, .09), (.09, .10), (0, .10)], 22).moved(t=(s.x(C - .16), q + .14, .08)), both=True)
        s.box("ROLL WHEEL PLATE", "body", (C - .28, C - .04), (q + .035, q + .043), (.02, f - .01), .003, both=True)
    # two leaves at the rear
    zone, s.zone = s.zone, 2
    since = s.count
    for a, b in ((.006, y - .06),):
        s.box("ROLL DOOR", "body", (C + .000, C + .010), (a, b), (f - .02, z1 - .01), 0, both=True)
        for q in (a + .035, b - .035):
            s.box("ROLL DOOR POST", "body", (C + .011, C + .058), (q - .035, q + .035), (f - .03, z1), .009, both=True)
        for z in np.linspace(f + .02, z1 - .05, max(2, round(h / .55) + 1)):
            s.box("ROLL DOOR BEAM", "body", (C + .011, C + .050), (a + .071, b - .071), (z - .035, z + .035), .009, both=True)
    s.tube("ROLL DOOR BAR", "galv", [(C + .080, .20, f - .04), (C + .080, .20, z1 + .02)], .018, 8, both=True)
    s.box("ROLL DOOR HANDLE", "galv", (C + .090, C + .108), (.18, .62), (f + min(.55, h * .5) - .016, f + min(.55, h * .5) + .016), .005, both=True)
    leaves(s, since, DOORS, C + .02, y - .03, "roll_door")
    s.zone = zone
    for z in (f + .12, z1 - .16) if s.near else ():
        s.box("ROLL HINGE", "steel", (C - .03, C + .045), (y - .045, y + .018), (z - .05, z + .05), .010, both=True)
    if s.near:                                                                           # a ladder on the left, near the front
        for z in np.arange(f + .22, z1 - .10, .28):
            s.tube("ROLL STEP", "body", [(.46, y - .03, z), (.46, y + .012, z), (.82, y + .012, z), (.82, y - .03, z)], .011, 6)
    if closed:
        k = 4 if C > 5 else 3
        s.box("LID FRAME", "body", (-.02, C), (-.05, .05), (z1 - .02, z1 + .06), .010)
        for i in range(k):
            a, b = C * i / k + .02, C * (i + 1) / k - .02
            for q in (1, -1):
                s.end_plate("ROLL LID", "body", [(q * .052, z1 + .052), (q * (y - .02), z1 + .006), (q * (y - .02), z1 + .030), (q * .052, z1 + .076)], (a, b))
                if s.near:
                    s.tube("LID HANDLE", "steel", [((a + b) / 2 - .10, q * (y - .10), z1 + .03), ((a + b) / 2 - .10, q * (y - .06), z1 + .075), ((a + b) / 2 + .10, q * (y - .06), z1 + .075), ((a + b) / 2 + .10, q * (y - .10), z1 + .03)], .010, 6)
    elif load != "empty":
        G.heap(s, .02, C - .02, y - .055, f + h * .72, f + h * .72 + .38, load, peaks=2 if C > 5 else 1)


def arm(s, A, M, P, a):
    """The hook arm, drawn lying: from its pivot ``P`` (d, z) forward by ``A``, up by ``M`` to the hook; then turned up by ``a`` degrees."""
    since, (p, z) = s.count, P
    s.box("HOOK ARM", "body", (p - A * .62, p + .10), (-.135, .135), (z - .055, z + .145), .014)
    s.box("HOOK ARM INNER", "chassis", (p - A - .06, p - A * .58), (-.105, .105), (z - .030, z + .120), .010)
    s.side_plate("HOOK MAST", "body", [(p - A - .16, z - .03), (p - A + .22, z - .03), (p - A + .22, z + .16), (p - A + .02, z + .42), (p - A + .02, z + M - .12), (p - A - .13, z + M - .12)], (.055, .105), bevel=.004 if s.close else 0)
    s.box("HOOK MAST BACK", "body", (p - A - .11, p - A - .02), (-.054, .054), (z + .02, z + M - .16), .006)
    s.side_plate("HOOK", "steel", [(p - A - .12, z + M - .30), (p - A - .02, z + M - .30), (p - A + .02, z + M - .10), (p - A + .07, z + M - .055), (p - A + .13, z + M - .03), (p - A + .13, z + M + .06), (p - A + .10, z + M + .06), (p - A + .085, z + M - .0),
                                  (p - A + .03, z + M - .03), (p - A - .01, z + M + .03), (p - A - .04, z + M + .10), (p - A - .13, z + M + .10)], (-.045, .045), both=False)
    s.pin("ARM PIVOT", p, (-.36, .36), z, .05)
    s.turned(since, "y", P, a) if a else None


def lowered(v):
    """While it is set down: its rear on the ground, its front in the hook, the runners over the rear roller. -> (angle, where a point (from the
    container's front, above its underside) is)."""
    L, C, a = v.length, v.length - D0 + .02, math.radians(v.angle or 32.0)
    c, q = math.cos(a), math.sin(a)
    T = (L - .06 + .098 * q, .06 + .098 * c)                                               # where the runners touch the roller
    f = C - min((T[1] - grounded(v)) / q, C - .9)
    return a, lambda u, z: (T[0] + (u - f) * c + z * q, T[1] - (u - f) * q + z * c)


def make(v):
    s, L = Bed(v), v.length
    C, h = L - D0 + .02, v.height or 1.5
    down = v.pose == "setting" and v.kind != "none"
    subframe(s, .03, L - .02, SUB)
    mark(s, L, 1.10, .035)
    if s.near:
        n = max(2, math.ceil((L - .9) / 2.9) + 1)
        for d in np.linspace(.45, L - .45, n):
            s.tube("MARKER ARM", "chassis", [(d, .43, .035), (d, 1.095, .035)], .014, 6, both=True)
    for d in np.linspace(1.0, L - 1.5, 3):                                                 # rests for the runners, outside the frame
        s.box("RUNNER REST", "chassis", (d - .10, d + .10), (.44, RUN + .075), (.03, SUB + .012), .010, both=True)
        s.box("RUNNER GUIDE", "chassis", (d - .10, d + .10), (RUN + .055, RUN + .075), (SUB, SUB + .10), .005, both=True)
    R = (L - .06, .06)
    s.pin("REAR ROLLER SHAFT", R[0], (-RUN - .13, RUN + .13), R[1], .035)
    s.add(revolve("REAR ROLLER", "steel", [(0, -.10), (.13, -.10), (.13, -.085), (.092, -.075), (.092, .075), (.13, .085), (.13, .10), (0, .10)], 24).moved(t=(s.x(R[0]), RUN, R[1])), both=True)
    P, M = (L - 1.55, SUB + .06), ROLL + HOOK - SUB - .06
    hook = (D0 - .10, ROLL + HOOK)
    if down:
        a, at = lowered(v)
        hook = at(-.10, HOOK)
    A = math.sqrt(max(.2, (hook[0] - P[0]) ** 2 + (hook[1] - P[1]) ** 2 - M * M))
    lying = math.atan2(M, A)
    turn = math.degrees(math.atan2(hook[1] - P[1], P[0] - hook[0]) - lying) % 360
    arm(s, A, M, P, turn if turn > .3 and turn < 359.7 else 0)
    for q in (.245,):                                                                      # two cylinders lift it
        k = (P[0] - A * .50, P[1] + .02)
        ram(s, (min(1.15, L * .24), SUB - .03), tipped(k, P, turn if down else 0), .062, 1, .62 if not down else .42, y=q, both=True)
    if v.kind != "none":
        since = s.count
        n0 = len(s.m.doors)
        load = v.cargo
        s.first, keep = -D0, s.first
        can(s, C, h, v.kind == "closed", load)
        s.first = keep
        up = np.array([0, 0, ROLL])
        s.m.parts[since:] = [p.moved(t=up) for p in s.m.parts[since:]]
        if down:
            c, q = math.cos(a), math.sin(a)
            Q = np.array([[c, 0, -q], [0, 1, 0], [q, 0, c]])                                # what lies ahead goes up
            o = np.array([s.x(D0), 0, ROLL])
            to = np.array([s.x(at(0, 0)[0]), 0, at(0, 0)[1]])
            s.m.parts[since:] = [p.moved(Q, to - Q @ o) for p in s.m.parts[since:]]
            s.m.doors = dict(list(s.m.doors.items())[:n0])                                  # on the ground its doors' hinges lean: drawn shut
            for p in s.m.parts[since:]:
                p.node = "body"
    boxes = [(0, L, .45, 0, SUB)]
    if v.kind != "none" and not down:
        boxes.append((D0, L, HALF - .02, ROLL, ROLL + .20 + h))
    far = []
    if down:
        from ..trailer_parts import SIDE, plate
        pts = [at(0, 0), at(C, 0), at(C, .2 + h), at(0, .2 + h)]
        far = [plate("w", "body", [(s.x(d), z) for d, z in pts], SIDE, -HALF, HALF)]
    return s.finish(boxes, {"roll_door_l": .43, "roll_door_r": .43} if v.doors == "open" and not down and v.kind != "none" else None, far)


def high(v):
    h = v.height or 1.5
    if v.kind == "none":
        return ROLL + HOOK + .12
    if v.pose == "setting":
        at = lowered(v)[1]
        return max(at(-.1, HOOK + .12)[1], at(-.1, .27 + h)[1])
    return ROLL + max(HOOK + .14, .20 + h + .09, .20 + h * .72 + .42 if v.cargo != "empty" and v.kind == "open" else 0)


MODULE = Body("hook_lift", "Hook lift", make, weight=2, length=(4.8, 7.0, .05, 6.2), asks=("bed", "frame_z"), usual=BARE, needs=OVER_THE_REAR, gives=("hook_lift",),
              fields=(Field("kind", "Container", (Option("open", "Open", 4), Option("closed", "With lids", 1), Option("none", "None", 1))), Number("height", "Container's side height", .60, 2.20, .10),
                      Field("pose", "Position", (Option("rest", "On the truck", 1), Option("setting", "Setting it down", 0))),
                      Number("angle", "Angle while setting down", 24.0, 42.0, 2.0, "°"),
                      Field("doors", "Rear doors", (Option("closed", "Closed", 1), Option("open", "Open", 0))),
                      cargo(("rubble", "Rubble"), ("soil", "Soil"), ("gravel", "Gravel"))),
              high=high, width=lambda v: 2.55 if v.doors == "closed" else 3.35, mass=lambda v: 2.2 + (.35 * v.bed if v.kind != "none" else 0), least=lambda v: 5.0, standing=lambda v: v.pose == "setting" or v.doors == "open",
              reach=lambda v: max(p[0] for p in (lowered(v)[1](v.length - D0 + .13, q) for q in (0, .2 + (v.height or 1.5)))) - v.length if v.pose == "setting" and v.kind != "none" else 1.2 if v.doors == "open" else .12)
