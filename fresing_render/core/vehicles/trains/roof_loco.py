"""What stands on a locomotive's roof under the wire (task 0905b): a pantograph with one arm, the main switch, arresters and the bus bar on its insulators. x = 0 a thing's front end, z = 0 the
roof it stands on."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, revolve, rounded, tube
from ..train_frame import Field, Number, Option, Thing
from . import _roof_full as whole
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
    if v.arms == "four":
        from .roof_city import scissors
        return scissors(v, .17)
    return _pantograph(v)


# (the shaft's place, lower arm, upper arm, where the head lies, the frame from … to): a large one lies with its knee over the cab's roof, a small one keeps within its place
SIZES = {"large": (-.780, 1.90, 2.20, -1.070, -1.55, -.35), "small": (-1.720, 1.40, 1.44, -1.700, -1.82, -.62)}


# the four-bar that lifts it: the coupling rod's foot from the shaft (x, z), the crank on the upper arm behind the knee: its length, its angle from that arm. Sought (task 0905h) so that the
# head goes nearly straight up – within 60 mm for the large one, 180 for the small.
RODS = {"large": (.215, -.050, .1210, -3.0407), "small": (.215, -.050, .1229, -2.9305)}
FOLDED = math.radians(4.0)                       # the lower arm then


def rod(v):
    """-> (the coupling rod's length, the upper arm's angle when folded): the same at every height."""
    x, low, _long, rest = SIZES[v.size][:4]
    gx, gz, c, phi = RODS[v.size]
    knee = low * np.array([math.cos(FOLDED), math.sin(FOLDED)])
    q = np.array([rest - x, .18]) - knee
    a = math.atan2(q[1], q[0])
    return float(np.linalg.norm(knee + c * np.array([math.cos(a + phi), math.sin(a + phi)]) - (gx, gz))), a


def pose(v, t):
    """The joints with the lower arm at the angle ``t`` -> (foot, knee, head, the rod's foot, its upper pin): (x, z)."""
    x, low, long, _rest = SIZES[v.size][:4]
    gx, gz, c, phi = RODS[v.size]
    R, folded = rod(v)
    foot = np.array([x, BASE + .115])
    knee, f = foot + low * np.array([math.cos(t), math.sin(t)]), foot + [gx, gz]
    w = knee - f
    D = float(np.linalg.norm(w))
    q = math.acos(float(np.clip((R * R - c * c - D * D) / (2 * c * D), -1, 1)))
    b, near = math.atan2(w[1], w[0]), folded - .75 * (t - FOLDED)              # (of the two ways it could stand the one it comes to from below)
    a = min((k + 2 * math.pi * round((near - k) / (2 * math.pi)) for k in (b + q - phi, b - q - phi)), key=lambda k: abs(k - near))
    return foot, knee, knee + long * np.array([math.cos(a), math.sin(a)]), f, knee + c * np.array([math.cos(a + phi), math.sin(a + phi)])


def joints(v):
    """The arm's joints seen from the side, for this height (``pose``): the lower arm's angle at which the strips touch it."""
    lo, hi = FOLDED, math.radians(80)
    top = BASE + .295 if v.up == "no" else max(v.reach_up - .078, BASE + .33)
    for _ in range(40):
        t = (lo + hi) / 2
        lo, hi = (t, hi) if pose(v, t)[2][1] < top else (lo, t)
    return pose(v, lo if v.up != "no" else FOLDED)


def crank(a, b, n):
    """A plate from the knee to the rod's pin, round at both ends."""
    d = np.asarray(b) - a
    t = math.degrees(math.atan2(d[1], d[0]))
    return np.array([*M.arc(float(a[0]), float(a[1]), .046, t + 95, t + 265, n), *M.arc(float(b[0]), float(b[1]), .028, t - 85, t + 85, n)])


def _pantograph(v):
    s, n = Look(v, LIMITS["thing"], drop=("PANTO BOLT",)), v.pick(12, 7, 4)
    w = float(v.head_wide) / 2 - .016                           # to the outside of the horns
    red = "tap_red"
    foot, knee, head, rod0, rod1 = joints(v)
    P = lambda q, y: (float(q[0]), y, float(q[1]))                                                                      # noqa: E731
    if not v.near:                                               # from further off: the frame, the arms, the head
        bar = lambda name, mat, a, b, r: s.put(tube(name, mat, [a, b], r, 3, caps=False))                                # noqa: E731
        s.box("PANTO FRAME", red, SIZES[v.size][4:], (-.43, .43), (BASE, BASE + .07), 0, 0)
        for x in (SIZES[v.size][4] + .07, SIZES[v.size][5] - .07):
            for y in (.43, -.43):
                bar("INSULATOR", "porcelain", (x, y, 0), (x, y, BASE), .055)
        bar("LOWER ARM", red, P(foot, 0), P(knee, 0), .055)
        bar("UPPER ARM", "galv", P(knee, 0), P(head, 0), .035)
        for k in (1, -1):
            for dx in (-.19, .19):
                bar("PANTO HORN", "blackpaint", (head[0] + dx, 0, head[1] + .055), (head[0] + dx * .9, k * w * .93, head[1] - .06), .022)
        s.boxes.append(((1.2, .9, .10), (sum(SIZES[v.size][4:]) / 2, 0, BASE + .10)))
        s.boxes.append(((.10, 2 * w, .06), (float(head[0]), 0, float(head[1]) + .05)))
        return s.ready()
    # ---- the frame on four insulators
    # Match the insulator at Close. Two sets of rounded feet count towards the locomotive limit.
    x0, x1, wy = *SIZES[v.size][4:], .43
    ribbed = insulator if not v.full else whole.insulator
    for x in (x0 + .07, x1 - .07):
        for y in (wy, -wy):
            s.put(ribbed((x, y, .012), BASE - .012, .062, 6, .034), M.slab("INSULATOR FOOT", "roofgrey", M.arc(x, y, .085, 0, 360, v.pick(16, 10, 5) + 1)[:-1], TOP, 0, .014, .003))
    if v.near:
        for y in (wy, -wy):
            s.put(M.slab("PANTO FRAME", red, [(y - .035, BASE), (y + .035, BASE), (y + .035, BASE + .065), (y - .035, BASE + .065)], FRONT, x0, x1, .007, seg=v.pick(2, 1, 1)))
        for x in (x0 + .05, (x0 + x1) / 2, x1 - .05):
            s.put(M.slab("PANTO FRAME", red, [(x - .032, BASE + .004), (x + .032, BASE + .004), (x + .032, BASE + .060), (x - .032, BASE + .060)], SIDE, -wy, wy, .006, seg=v.pick(2, 1, 1)))
    # ---- the lower arm on its shaft, the coupling rod under it, the air bellows that lifts it
    s.put(tube("PANTO SHAFT", red, [(foot[0], -.30, foot[1]), (foot[0], .30, foot[1])], .038, n + 2))
    for y in (.26, -.26) if v.near and not v.full else ():
        s.put(M.slab("SHAFT LUG", red, rounded([(foot[0] - .06, BASE + .055), (foot[0] + .06, BASE + .055), (foot[0] + .038, foot[1] + .045), (foot[0] - .038, foot[1] + .045)], .02, 3), SIDE, y - .012, y + .012, .003))
    d = (knee - foot) / np.linalg.norm(knee - foot)
    s.put(tube("LOWER ARM", red, [P(foot, 0), P(foot + d * .28, 0), P(knee - d * .10, 0), P(knee, 0)], np.array([.068, .066, .054, .050]), v.pick(18, 9, 5)))
    s.put(tube("PANTO KNEE", red, [P(knee, -.064), P(knee, .064)], .034, n + 2))                          # (the rod passes beside it)
    s.put(tube("ROD PIN", "zinc", [P(rod0, .045), P(rod0, .125)], .013, 8), tube("ROD PIN", "zinc", [P(rod1, .044), P(rod1, .112)], .013, 8))
    if not v.full:
        s.put(tube("COUPLING ROD", red, [P(rod0, .085), P(rod1, .085)], .016, n))
    if v.near:
        for w0 in (.050, .108) if not v.full else ():
            s.put(M.slab("ROD LUG", red, rounded([(rod0[0] - .05, BASE + .010), (rod0[0] + .05, BASE + .010), (rod0[0] + .024, rod0[1] + .025), (rod0[0] - .024, rod0[1] + .025)], .015, 3), SIDE, w0, w0 + .012, .002))
        s.put(M.slab("KNEE CRANK", red, crank(knee, rod1, v.pick(8, 5, 3)), SIDE, .046, .062, .002))                       # on the upper arm, on past the knee
        for y in (.19, -.19):                                     # two bellows between the frame and the shaft's levers
            bx = foot[0] + .175
            ring = [(0, 0)] + [q for i in range(v.pick(4, 2, 1)) for q in ((.050, .012 + i * .036), (.066, .030 + i * .036))] + [(.050, .012 + v.pick(4, 2, 1) * .036), (0, .012 + v.pick(4, 2, 1) * .036)]
            s.put(revolve("PANTO BELLOWS", "rubber", ring, v.pick(18, 10, 5), "x").moved(t=(bx, y, foot[1] + .012)))
        s.put(M.slab("BELLOWS PLATE", red, [(-.248, foot[1] - .06), (.248, foot[1] - .06), (.248, foot[1] + .07), (-.248, foot[1] + .07)], FRONT, foot[0] + .160, foot[0] + .172, .003))
        s.put(tube("BELLOWS CABLE", "zinc", [(foot[0] + .33, 0, foot[1] + .012), (foot[0] + .10, 0, foot[1] + .060), (foot[0], 0, foot[1] + .062)], .006, 5))
    # ---- the upper arm: one drawn tube, thinner towards the head, a cross tube at its end; the thin rod beside it that keeps the head level
    ax = (head - knee) / np.linalg.norm(head - knee)
    L = np.linalg.norm(head - knee)
    s.put(tube("UPPER ARM", "galv", [P(knee, 0), P(knee + ax * L * .10, 0), P(knee + ax * L * .92, 0), P(head, 0)], np.array([.048, .046, .030, .029]), v.pick(18, 9, 5)))
    s.put(M.slab("ARM GUSSET", "galv", [(-.012, -.20), (.012, -.20), (.012, .20), (-.012, .20)], TOP, -.028, .028, .003, seg=1).moved(t=P(head - ax * .055, 0)))
    s.put(tube("HEAD GUIDE ROD", "galv", [P(knee + [0, .060], .066), P(head + [0, .060], .066)], .0085, v.pick(8, 5, 4)))
    if v.near:                                                   # held on a lever at each end
        s.put(*(M.slab("GUIDE LEVER", "galv", [(float(q[0]) - .014, float(q[1])), (float(q[0]) + .014, float(q[1])), (float(q[0]) + .010, float(q[1]) + .070), (float(q[0]) - .010, float(q[1]) + .070)], SIDE, .049, .057, 0) for q in (knee, head)))
    if v.close:
        for t in (.12, .88):
            s.put(tube("ARM CLAMP", "zinc", [P(knee + ax * L * t, 0), P(knee + ax * L * (t + .012), 0)], .052 - .018 * t, 14))
    s.put(tube("HEAD SHAFT", red, [P(head, -.42), P(head, .42)], .018, n))
    if v.full:
        whole.head(s, w, float(head[0]), float(head[1]))
        whole.one(s, v, foot, knee, head, rod0, rod1, d, ax, BASE, x0, x1, red)
        whole.frame_bolts(s, [(x, y) for x in (x0 + .07, x1 - .07) for y in (wy, -wy)], BASE + .065, BASE)
    else:
        _head(s, v, w, head, n)
    # ---- the cable that carries the current past every joint, the damper, the lock that holds it down
    if v.wide < 2.72 and v.size == "small":                       # on a tram: a cable down through the roof, an arrester beside it
        from .roof_city import lead
        lead(s, v, x0, wy, BASE)
    else:
        s.put(tube("ROOF STRAP", "galv", [(x0 + .05, .30, BASE + .050), (x0 - .05, .30, BASE + .100), ((x0 - 2.0) / 2, .30, BASE + .110), (-2.0, .30, BASE + .058), (-2.06, .30, BASE + .058)], .014, v.pick(9, 6, 4), spline=v.pick(4, 2, 0)))
    if v.close and not v.full:
        for y in (.055, -.055):
            s.put(tube("PANTO LEAD", "copper", [P(foot + [.02, .05], y), P(foot + [-.07, .10], y * 1.6), P(foot + [-.09, .0], y * 2.6), P(foot + [-.03, -.045], y * 3.2)], .009, 7, spline=4))
            s.put(tube("PANTO LEAD", "copper", [P(knee + [-.07, .045], y * 1.2), P(knee + [.035, .085], y * 1.7), P(knee + [.075, .01], y * 1.8), P(knee + ax * .12, y * 1.7)], .009, 7, spline=4))
    if v.close:
        s.put(tube("PANTO DAMPER", "blackpaint", [(foot[0] + .42, -.21, BASE + .085), (foot[0] + .72, -.11, BASE + .115)], .020, 10), tube("PANTO DAMPER", "zinc", [(foot[0] + .72, -.11, BASE + .115), P(foot + d * .95, -.05)], .009, 8)) if v.size == "small" else \
            s.put(tube("PANTO DAMPER", "blackpaint", [(x0 + .06, .21, BASE + .085), (x0 + .40, .20, BASE + .100)], .022, 10), tube("PANTO DAMPER", "zinc", [(x0 + .40, .20, BASE + .100), (foot[0] - .02, .19, foot[1] - .02)], .010, 8))
        s.put(M.slab("DOWN LOCK", red, rounded([(x1 - .12, BASE + .06), (x1 - .02, BASE + .06), (x1 - .04, BASE + .16), (x1 - .10, BASE + .16)], .012, 3), SIDE, -.03, .03, .004))
        for x in (x0 + .07, x1 - .07):
            for y in (wy, -wy):
                s.put(M.bolt((x, y, BASE + .065), (0, 0, 1), .016))
    s.boxes.append(((1.2, .9, .10), (sum(SIZES[v.size][4:]) / 2, 0, BASE + .10)))
    s.boxes.append(((.10, 2 * w, .06), (float(head[0]), 0, float(head[1]) + .05)))
    return s.ready()


def _head(s, v, w, head, n):
    """Two carbon strips on springs, their insulated horns bent down at the ends."""
    x, z = float(head[0]), float(head[1]) + .055
    for dx in (-.19, .19):
        flat = min(.62, w - .34)
        horn = [(x + dx * .985, flat + .02, z), (x + dx * .97, flat + .13, z - .012), (x + dx * .93, w - .105, z - .085), (x + dx * .90, w - .020, z - .190), (x + dx * .89, w, z - .255)]
        for k in (1, -1):
            # Three spans per bend keep two collectors on the six-axle dual locomotive within the Close limit.
            s.put(tube("PANTO HORN", "blackpaint", [(a, k * b, c) for a, b, c in horn], .0165, n, spline=v.pick(3, 2, 0)))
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
        s.put(tube("BUS BAR", "galv", [(-.01, y, z + .022), (-L + .01, y, z + .022)], .022, 3, caps=False))
        if L >= 1.1:
            s.box("SWITCH HEAD", "greypaint", (-L * .36 - .08, -L * .36 + .08), (-.42, .08), (.05, .44), 0, 0)
        s.boxes.append(((L, .10, z), (-L / 2, y, z / 2)))
        return s.ready()
    lift = [.085 if 0 < i < k - 1 and i % 3 == 1 else 0 for i in range(k)]                      # it steps up over the switch's lead and down again, as real ones do
    for x, up in zip(posts, lift):                               # the line on its posts
        s.put(insulator((x, y, .012), z + up - .012, .062 + .012 * bool(up), 6 + bool(up)), M.slab("INSULATOR FOOT", "roofgrey", M.arc(x, y, .080, 0, 360, v.pick(18, 9, 5) + 1)[:-1], TOP, 0, .014, .003),
              M.slab("BAR CLAMP", "alu", rounded([(x - .035, z + up - .004), (x + .035, z + up - .004), (x + .035, z + up + .046), (x - .035, z + up + .046)], .010, 2), SIDE, y - .030, y + .030, .003))
    line = [(-.01, y, z + .022)]
    for i, (x, up) in enumerate(zip(posts, lift)):
        line += [(x + .10, y, z + up + .022), (x - .10, y, z + up + .022)] if 0 < i < k - 1 else [(x, y, z + up + .022)]
    s.put(tube("BUS BAR", "galv", [*line, (-L + .01, y, z + .022)], .0165, n))
    for i in range(1, k - 1, 2):                                 # a woven strap that lets it grow in the sun
        x, h = posts[i] - .16, z + lift[i] + .022
        s.close(tube("LINE STRAP", "copper", [(x + .09, y + .012, h + .01), (x + .04, y + .02, h + .055), (x - .06, y + .02, h + .045), (x - .11, y + .012, h - .01)], .009, 7, spline=4))
    for i, h in enumerate((-.30, -.52) if L >= 3 else ()):        # two horns
        o = np.array([posts[-2] + .30, h, .115])
        s.put(revolve("HORN", "blackpaint", [(0, 0), (.020, 0), (.020, .14), (.030, .24 + .06 * i), (.052, .30 + .06 * i), (.082, .335 + .06 * i), (.074, .335 + .06 * i), (.046, .30 + .06 * i), (0, .20)], v.pick(28, 14, 6), "x").moved(np.diag([1., 1., 1.]), o),
              revolve("HORN BODY", "greypaint", [(0, -.05), (.045, -.05), (.045, .01), (0, .01)], v.pick(20, 10, 6), "x").moved(t=o), M.slab("HORN FOOT", "greypaint", [(o[0] - .03, 0), (o[0] + .14, 0), (o[0] + .11, .10), (o[0] - .02, .10)], SIDE, h - .008, h + .008, .002))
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
    Thing("pantograph", "Pantograph", pantograph, version=3, full=True, weight=5, kinds=WIRED, room=lambda v: 2.0, high=lambda v: .70 if v.up == "no" else v.reach_up, most=4, mass=.25, power=25000, gives=("wire",), usual={"reach_up": 1.95},
          asks=("wide",), fields=(Field("arms", "Its arms", (Option("one", "One arm"), Option("four", "Four arms, the old kind", 0))), Field("size", "Size", (Option("small", "Small, within its place"), Option("large", "Large, the knee over the cab's roof"))), Field("up", "Raised", (Option("no", "Down"), Option("yes", "Up", 0))), Field("head_wide", "Head", (Option("1.95", "1950 mm"), Option("1.6", "1600 mm"))), Number("reach_up", "Raised: head above the roof", .6, 3.0, .01))),
    Thing("gear_box", "Main switch and bus bar", gear_box, version=2, weight=3, kinds=WIRED, room=lambda v: v.long, grow="long", likes=2.0, fields=(LONG,), high=lambda v: .46, most=6, mass=.6),
)
