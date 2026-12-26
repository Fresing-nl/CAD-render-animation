"""What stands on a locomotive's roof under the wire (task 0905b): a pantograph with one arm, the main switch, arresters and the bus bar on its insulators. x = 0 a thing's front end, z = 0 the
roof it stands on."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, revolve, rounded, tube
from ..train_frame import Field, Number, Option, Thing
from ._look import LIMITS, Look, drawn

WIRED = ("rail_loco", "rail_coach", "rail_metro", "rail_tram")
BASE = .310                                     # the insulators' height: the frame lies on them


def insulator(at, h, r=.062, sheds=6, core=.034, mat="porcelain", cap="galv", axis="z"):
    """A ribbed insulator between two metal caps. ``at`` = its foot."""
    if M.light():
        return [tube("INSULATOR", mat, [at, np.asarray(at) + ([0, 0, h] if axis == "z" else [h, 0, 0])], r * .8, 5)]
    n = 16 if M.close() else 8
    c = min(.030, h * .14)
    k = sheds if M.close() else max(2, sheds // 2)
    p = (h - 2 * c) / k
    prof = [(core, c)]
    for i in range(k):
        z = c + i * p
        prof += [(core, z + p * .18), (r, z + p * .42), (r * .99, z + p * .55), (core, z + p * .88)] if M.close() else [(r, z + p * .4), (core, z + p * .9)]
    prof += [(core, h - c)]
    out = [revolve("INSULATOR", mat, prof, n, "z", 34), *[revolve("INSULATOR CAP", cap, [(0, a), (core * 1.45, a), (core * 1.45, b), (0, b)], n, "z") for a, b in ((0, c), (h - c, h))]]
    R = np.eye(3) if axis == "z" else np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]])
    return [q.moved(R, at) for q in out]


@drawn
def pantograph(v):
    return _pantograph(v)


def joints(v):
    """The arm's joints seen from the side, for this height -> (foot, knee, head, foot of the coupling rod, its upper end): (x, z)."""
    foot, low, long = np.array([-1.720, BASE + .115]), 1.42, 1.62
    top = BASE + .295 if v.up == "no" else max(v.reach_up - .065, BASE + .33)
    x = -1.700 if v.up == "no" else None
    if x is None:                                                 # the head goes straight up over the middle of the frame
        x = foot[0] + .62
        d = np.array([x, top]) - foot
        D = min(np.linalg.norm(d), low + long - .02)
        d = d / np.linalg.norm(d) * D
    else:
        d = np.array([x, top]) - foot
        D = np.linalg.norm(d)
        D = max(D, long - low + .002)
        d = d / np.linalg.norm(d) * D
    a = math.acos(np.clip((low * low + D * D - long * long) / (2 * low * D), -1, 1))
    b = math.atan2(d[1], d[0])
    if v.up == "no":                                              # folded: both arms lie nearly level, the knee in front
        knee = foot + low * np.array([math.cos(math.radians(4.0)), math.sin(math.radians(4.0))])
        q = np.array([-1.700, top])
        head = knee + (q - knee) / np.linalg.norm(q - knee) * long
        return foot, knee, head
    knee = foot + low * np.array([math.cos(b - a), math.sin(b - a)])
    return foot, knee, foot + d


def _pantograph(v):
    s, n = Look(v, LIMITS["thing"], drop=("PANTO BOLT",)), v.pick(12, 7, 4)
    w = float(v.head_wide) / 2 - .016                           # to the outside of the horns
    red = "tap_red"
    foot, knee, head = joints(v)
    P = lambda q, y: (float(q[0]), y, float(q[1]))                                                                      # noqa: E731
    if not v.near:                                               # from further off: the frame, the arms, the head
        bar = lambda name, mat, a, b, r: s.put(tube(name, mat, [a, b], r, 3, caps=False))                                # noqa: E731
        s.box("PANTO FRAME", red, (-1.82, -.62), (-.43, .43), (BASE, BASE + .07), 0, 0)
        for x in (-1.75, -.69):
            for y in (.43, -.43):
                bar("INSULATOR", "porcelain", (x, y, 0), (x, y, BASE), .055)
        bar("LOWER ARM", red, P(foot, 0), P(knee, 0), .055)
        for k in (1, -1):
            bar("UPPER ARM", red, P(knee, k * .09), P(head, k * .36), .02)
            for dx in (-.19, .19):
                bar("PANTO HORN", "blackpaint", (head[0] + dx, 0, head[1] + .055), (head[0] + dx * .9, k * w * .93, head[1] - .06), .022)
        s.boxes.append(((1.6, .9, .10), (-1.0, 0, BASE + .10)))
        s.boxes.append(((.10, 2 * w, .06), (float(head[0]), 0, float(head[1]) + .05)))
        return s.ready()
    # ---- the frame on four insulators
    x0, x1, wy = -1.82, -.62, .43
    for x in (x0 + .07, x1 - .07):
        for y in (wy, -wy):
            s.put(insulator((x, y, .012), BASE - .012), M.slab("INSULATOR FOOT", "roofgrey", M.arc(x, y, .085, 0, 360, v.pick(20, 10, 5) + 1)[:-1], TOP, 0, .014, .003))
    if v.near:
        for y in (wy, -wy):
            s.put(M.slab("PANTO FRAME", red, [(y - .035, BASE), (y + .035, BASE), (y + .035, BASE + .065), (y - .035, BASE + .065)], FRONT, x0, x1, .007, seg=v.pick(2, 1, 1)))
        for x in (x0 + .05, (x0 + x1) / 2, x1 - .05):
            s.put(M.slab("PANTO FRAME", red, [(x - .032, BASE + .004), (x + .032, BASE + .004), (x + .032, BASE + .060), (x - .032, BASE + .060)], SIDE, -wy, wy, .006, seg=v.pick(2, 1, 1)))
    # ---- the lower arm on its shaft, the coupling rod under it, the air bellows that lifts it
    s.put(tube("PANTO SHAFT", red, [(foot[0], -.30, foot[1]), (foot[0], .30, foot[1])], .038, n + 2))
    for y in (.26, -.26) if v.near else ():
        s.put(M.slab("SHAFT LUG", red, rounded([(foot[0] - .06, BASE + .055), (foot[0] + .06, BASE + .055), (foot[0] + .038, foot[1] + .045), (foot[0] - .038, foot[1] + .045)], .02, 3), SIDE, y - .012, y + .012, .003))
    d = (knee - foot) / np.linalg.norm(knee - foot)
    s.put(tube("LOWER ARM", red, [P(foot, 0), P(foot + d * .28, 0), P(knee - d * .10, 0), P(knee, 0)], np.array([.060, .058, .044, .042]), v.pick(18, 9, 5)))
    s.put(tube("PANTO KNEE", red, [P(knee, -.115), P(knee, .115)], .034, n + 2))
    rod0, rod1 = foot + [.300, -.030], knee + np.array([d[1], -d[0]]) * .085 + d * .055
    s.put(tube("COUPLING ROD", red, [P(rod0, 0), P(rod1, 0)], .016, n), tube("ROD PIN", "zinc", [P(rod0, -.05), P(rod0, .05)], .014, 8), tube("ROD PIN", "zinc", [P(rod1, -.05), P(rod1, .05)], .014, 8))
    if v.near:
        s.put(M.slab("ROD LUG", red, rounded([(rod0[0] - .05, BASE + .055), (rod0[0] + .05, BASE + .055), (rod0[0] + .026, rod0[1] + .03), (rod0[0] - .026, rod0[1] + .03)], .015, 3), SIDE, .022, .034, .002),
              M.slab("KNEE LUG", red, rounded([tuple(knee + [-.04, .03]), tuple(rod1 + [-.03, -.025]), tuple(rod1 + [.03, -.025]), tuple(knee + [.05, .03])], .02, 3), SIDE, .022, .034, .002))
        for y in (.13, -.13):                                     # two bellows between the frame and the shaft's levers
            bx = foot[0] + .175
            ring = [(0, 0)] + [q for i in range(v.pick(4, 2, 1)) for q in ((.050, .012 + i * .036), (.066, .030 + i * .036))] + [(.050, .012 + v.pick(4, 2, 1) * .036), (0, .012 + v.pick(4, 2, 1) * .036)]
            s.put(revolve("PANTO BELLOWS", "rubber", ring, v.pick(18, 10, 5), "x").moved(t=(bx, y, foot[1] + .012)))
        s.put(M.slab("BELLOWS PLATE", red, [(-.21, foot[1] - .06), (.21, foot[1] - .06), (.21, foot[1] + .07), (-.21, foot[1] + .07)], FRONT, foot[0] + .160, foot[0] + .172, .003))
        s.put(tube("BELLOWS CABLE", "zinc", [(foot[0] + .33, 0, foot[1] + .012), (foot[0] + .10, 0, foot[1] + .060), (foot[0], 0, foot[1] + .062)], .006, 5))
    # ---- the upper arm: a frame of two thin tubes that spread towards the head, braced
    ax = (head - knee) / np.linalg.norm(head - knee)
    for k in (1, -1):
        s.put(tube("UPPER ARM", red, [P(knee, k * .085), P(knee + ax * .30, k * .105), P(head - ax * .10, k * .34), P(head, k * .36)], .0165 if v.near else .02, n, spline=v.pick(3, 0, 0)))
    if v.near:
        L = np.linalg.norm(head - knee)
        at = lambda t, k: P(knee + ax * L * t, k * (.095 + .255 * t))                                                    # noqa: E731
        ts = (.28, .52, .74, .92)
        for i, t in enumerate(ts):
            s.put(tube("ARM BRACE", red, [at(t, 1), at(t, -1)], .008, v.pick(8, 5, 4)))
            if i and v.close:
                s.put(tube("ARM BRACE", red, [at(ts[i - 1], 1 if i % 2 else -1), at(t, -1 if i % 2 else 1)], .006, 7))
        s.put(tube("HEAD GUIDE ROD", "galv", [P(knee + [0, .055], .02), P(head + [0, .030], .02)], .0065, v.pick(8, 5, 4)))
    s.put(tube("HEAD SHAFT", red, [P(head, -.42), P(head, .42)], .018, n))
    _head(s, v, w, head, n)
    # ---- the cable that carries the current past every joint, the damper, the lock that holds it down
    if v.close:
        for y in (.055, -.055):
            s.put(tube("PANTO LEAD", "copper", [P(foot + [.02, .05], y), P(foot + [-.07, .10], y * 1.6), P(foot + [-.09, .0], y * 2.6), P(foot + [-.03, -.045], y * 3.2)], .009, 7, spline=4))
            s.put(tube("PANTO LEAD", "copper", [P(knee + [-.07, .045], y * 1.2), P(knee + [.035, .085], y * 1.7), P(knee + [.075, .01], y * 1.8), P(knee + ax * .12, y * 1.7)], .009, 7, spline=4))
        s.put(tube("PANTO DAMPER", "blackpaint", [(foot[0] + .42, .21, BASE + .085), (foot[0] + .72, .11, BASE + .115)], .020, 10), tube("PANTO DAMPER", "zinc", [(foot[0] + .72, .11, BASE + .115), P(foot + d * .95, .05)], .009, 8))
        s.put(M.slab("DOWN LOCK", red, rounded([(x1 - .12, BASE + .06), (x1 - .02, BASE + .06), (x1 - .04, BASE + .16), (x1 - .10, BASE + .16)], .012, 3), SIDE, -.03, .03, .004))
        for x in (x0 + .07, x1 - .07):
            for y in (wy, -wy):
                s.put(M.bolt((x, y, BASE + .065), (0, 0, 1), .016))
    s.boxes.append(((1.6, .9, .10), (-1.0, 0, BASE + .10)))
    s.boxes.append(((.10, 2 * w, .06), (float(head[0]), 0, float(head[1]) + .05)))
    return s.ready()


def _head(s, v, w, head, n):
    """Two carbon strips on springs, their insulated horns bent down at the ends."""
    x, z = float(head[0]), float(head[1]) + .055
    for dx in (-.19, .19):
        flat = min(.62, w - .34)
        horn = [(x + dx * .985, flat + .02, z), (x + dx * .97, flat + .13, z - .012), (x + dx * .93, w - .105, z - .085), (x + dx * .90, w - .020, z - .190), (x + dx * .89, w, z - .255)]
        for k in (1, -1):
            s.put(tube("PANTO HORN", "blackpaint", [(a, k * b, c) for a, b, c in horn], .0165, n, spline=v.pick(4, 2, 0)))
        s.put(M.slab("CONTACT STRIP", "alu", [(x + dx - .032, z - .018), (x + dx + .032, z - .018), (x + dx + .026, z + .002), (x + dx - .026, z + .002)], SIDE, -flat - .03, flat + .03, .003, seg=1))
        s.put(M.slab("CONTACT CARBON", "dark", [(x + dx - .024, z + .002), (x + dx + .024, z + .002), (x + dx + .018, z + .022), (x + dx - .018, z + .022)], SIDE, -flat, flat, .004, seg=1))
    if not v.near:
        return
    for y in (.37, -.37):
        s.put(M.slab("HEAD ROCKER", "alu", rounded([(x - .21, z - .040), (x + .21, z - .040), (x + .21, z - .018), (x + .05, z - .024), (x, z - .080), (x - .05, z - .024), (x - .21, z - .018)], .008, 2), SIDE, y - .010, y + .010, .003))
        if v.close:
            for dx in (-.115, .115):
                s.put(tube("HEAD SPRING", "zinc", [(x + dx * .3, y, z - .050), (x + dx * 1.45, y, z - .030)], .0135, 8))


@drawn
def gear_box(v):
    return _gear(v)


def _gear(v):
    """From the front: the arrester, the main switch on its two insulators, the transformer that measures, the earthing switch, the bushing down into the roof; over all of them the bar."""
    s, L, n = Look(v, LIMITS["thing"]), v.long, v.pick(12, 7, 4)
    z = .345
    k = max(2, round(L / 1.45) + 1)
    posts = np.linspace(-.12, -L + .12, k)
    y = .30
    if not v.near:
        for x in posts[:6]:
            s.put(tube("INSULATOR", "porcelain", [(x, y, 0), (x, y, z)], .055, 3, caps=False))
        s.put(tube("BUS BAR", "copper", [(-.01, y, z + .022), (-L + .01, y, z + .022)], .022, 3, caps=False))
        if L >= 1.1:
            s.box("SWITCH HEAD", "greypaint", (-L * .36 - .08, -L * .36 + .08), (-.42, .08), (.05, .44), 0, 0)
        s.boxes.append(((L, .10, z), (-L / 2, y, z / 2)))
        return s.ready()
    for x in posts:                                              # the bus bar on its posts
        s.put(insulator((x, y, .012), z - .012), M.slab("INSULATOR FOOT", "roofgrey", M.arc(x, y, .080, 0, 360, v.pick(18, 9, 5) + 1)[:-1], TOP, 0, .014, .003))
        if v.near:
            s.put(M.slab("BAR CLAMP", "alu", rounded([(x - .035, z - .004), (x + .035, z - .004), (x + .035, z + .046), (x - .035, z + .046)], .010, 2), SIDE, y - .030, y + .030, .003))
    s.put(tube("BUS BAR", "copper", [(-.01, y, z + .022), (-L + .01, y, z + .022)], .0155, n))
    s.boxes.append(((L, .10, z), (-L / 2, y, z / 2)))
    if L >= 1.1:
        # the main switch: a housing across the roof between two ribbed columns
        m = -L * .36
        s.put(M.slab("SWITCH FOOT", "greypaint", rounded([(m - .22, -.46), (m + .22, -.46), (m + .22, .08), (m - .22, .08)], .03, 3), TOP, 0, .085, .010))
        s.put(insulator((m, -.19, .085), .215, .098, 6, .062, "porcelain"))
        if v.near:
            s.put(M.cast("SWITCH HEAD", "greypaint", M.join(M.rod((m, -.40, .372), (m, .06, .372), .073, .014), M.rod((m, -.19, .295), (m, -.19, .36), .088, .008), .02), .012),
                  tube("SWITCH LEAD", "copper", [(m, .06, .380), (m, .16, .420), (m, .24, .400), (m, y, z + .028)], .011, n, spline=v.pick(4, 2, 0)))
            for q in (-.17, .17):
                for h in (-.40, .02):
                    s.close(M.bolt((m + q, h, .085), (0, 0, 1), .016))
        else:
            s.box("SWITCH HEAD", "greypaint", (m - .08, m + .08), (-.42, .08), (.30, .44), 0, 0)
    if L >= 1.6:
        # the arrester: a slim column with a ring of its own, and the measuring transformer beside it
        a, b = -L * .66, -L * .86
        s.put(insulator((a, -.02, .012), .36, .070, 8, .040, "greypaint"), tube("ARRESTER LEAD", "copper", [(a, -.02, .378), (a, .12, .425), (a, .25, .39), (a, y, z + .026)], .009, n, spline=v.pick(4, 0, 0)))
        s.put(M.slab("SENSOR FOOT", "greypaint", rounded([(b - .13, -.42), (b + .13, -.42), (b + .13, -.12), (b - .13, -.12)], .03, 3), TOP, 0, .14, .012), insulator((b, -.27, .14), .20, .080, 5, .050, "porcelain"),
              tube("SENSOR LEAD", "copper", [(b, -.27, .345), (b, -.05, .425), (b, .20, .405), (b, y, z + .026)], .009, n, spline=v.pick(4, 0, 0)))
    if v.close and L >= 1.6:                                      # the earthing blade and its lever; the horns that warn
        c = -L * .20
        s.put(tube("EARTH SWITCH", "worn", [(c, -.36, .05), (c, .10, .19), (c, y - .035, z + .005)], .010, 8), M.slab("EARTH FOOT", "greypaint", rounded([(c - .06, -.42), (c + .06, -.42), (c + .06, -.28), (c - .06, -.28)], .015, 3), TOP, 0, .055, .006))
    return s.ready()


LONG = Number("long", "Length", .4, 8.0, .1)
MODULES = (
    Thing("pantograph", "Pantograph", pantograph, version=2, weight=5, kinds=WIRED, room=lambda v: 2.0, high=lambda v: .70 if v.up == "no" else v.reach_up, most=4, mass=.25, power=25000, gives=("wire",), usual={"reach_up": 1.95},
          fields=(Field("up", "Raised", (Option("no", "Down"), Option("yes", "Up", 0))), Field("head_wide", "Head", (Option("1.95", "1950 mm"), Option("1.6", "1600 mm"))), Number("reach_up", "Raised: head above the roof", .6, 3.0, .01))),
    Thing("gear_box", "Main switch and bus bar", gear_box, version=2, weight=3, kinds=WIRED, room=lambda v: v.long, grow="long", likes=2.0, fields=(LONG,), high=lambda v: .46, most=6, mass=.6),
)
