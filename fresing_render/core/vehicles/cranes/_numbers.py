"""The loader crane as numbers: how large each piece is, and how the booms stand (task 0883j; no shapes here).

Room, weight, folded width and height, and the spread of the legs are the makers' own numbers; how the pins lie was measured from the drawing
of a 32 tm crane and checked on others: ``tasks/0883/REF-cranes.md``, with the links.

The booms lie in one upright plane through the slewing axis: ``u`` = away from the axis, the way the boom points, ``z`` = above the truck's frame,
``w`` = to the left of ``u``. An angle is above the horizontal.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Size:
    label: str
    room: float                         # metres of the frame, folded, with a hook and levers
    tonnes: float
    high: float                         # folded, above the frame
    axles: int
    s: float                            # how thick everything is: 1 = the 32 tm crane that was measured
    main: float                         # the main boom from pin to pin
    outer: float                        # the outer boom from its pin to the hook, pushed in
    step: float                         # what one extension adds
    usual: int                          # extensions
    pushed: int                         # how many of them have a cylinder; more are pulled out by hand
    spread: float                       # between the legs, pulled out


SIZES = {
    "xs": Size("Very small, 6 tm", .57, .71, 1.75, 2, .58, 1.95, 2.00, 1.45, 2, 4, 3.4),
    "s": Size("Small, 10 tm", .70, 1.03, 2.00, 2, .68, 2.15, 2.30, 1.70, 3, 5, 4.4),
    "m": Size("Medium, 18 tm", .88, 2.12, 2.25, 2, .85, 2.25, 2.45, 1.95, 4, 6, 5.6),
    "l": Size("Large, 32 tm", .97, 3.13, 2.35, 3, 1.0, 2.38, 2.55, 2.00, 5, 8, 6.0),
    "xl": Size("Very large, 70 tm", 1.64, 6.44, 2.65, 4, 1.36, 2.35, 2.48, 2.10, 6, 8, 7.4),
}
WIDE = 2.50                             # nothing folded stands outside this
# the knuckle: a cylinder under the main boom turns the outer boom by two pairs of links, so it folds flat (metres from the knuckle's pin, size "l")
K1, L1, L2, R2, F2, FOOT = (-.158, .074), .494, .393, .165, math.radians(67.7), (-1.651, -.321)
FOLD, OPEN = -171.0, 12.0               # how far the outer boom turns against the main boom
TOOLS = {"hook": .42, "grab": 1.45, "fork": 2.05, "clamshell": 1.35, "winch": .75}        # how deep each hangs under the boom's end, on a 32 tm crane


UPWARD = {"hook": 45.0, "winch": 42.0}   # degrees the last boom points up at most, so that what hangs on it stays clear of its lower side
UPWARD_TOOL = 30.0


def of(v) -> Size:
    return SIZES[v.size]


def count(v) -> int:
    return int(round(v.extensions or of(v).usual))


def tool_scale(S: Size) -> float:
    return .62 + .38 * min(S.s, 1.15)


def hang(v) -> float:
    """From the pin at the boom's end down to the tool's lowest point."""
    return TOOLS[v.tool] * (tool_scale(of(v)) if v.tool != "hook" else of(v).s)


@dataclass(frozen=True)
class Plan:
    """Where everything stands. Points are (u, z), angles in radians."""
    S: Size
    n: int                              # extensions
    p1: tuple                           # the main boom's pin on the column
    p2: tuple                           # the knuckle
    a: float                            # the main boom's angle
    b: float                            # the outer boom's
    out: tuple                          # how far each extension is pushed out, the thickest first
    tip: tuple                          # the pin the hook hangs on
    turn: float                         # where the boom points: 0 = forward, + = left
    legs: str                           # up, out, down
    jib: tuple = ()                     # (its pin, its angle, its extensions' way out)
    side: float = 0.0                   # y of the slewing axis

    @property
    def rel(self) -> float:
        return self.b - self.a


def way(a: float) -> tuple:
    return math.cos(a), math.sin(a)


def along(p, a, d, up=0.0) -> tuple:
    c, s = way(a)
    return p[0] + d * c - up * s, p[1] + d * s + up * c


def pushed_out(S: Size, n: int, more: float) -> tuple:
    """The extensions with a cylinder go out together, the ones pulled by hand after them."""
    k = min(n, S.pushed)
    first = min(1.0, more / (k * S.step))
    rest = max(0.0, more - k * S.step)
    out = [first * S.step] * k
    for _ in range(n - k):
        out.append(min(S.step * .9, rest))
        rest -= out[-1]
    return tuple(out)


def longest(S: Size, n: int) -> float:
    k = min(n, S.pushed)
    return S.outer + S.step * (k + .9 * (n - k))


def pins(S: Size) -> tuple:
    """The main boom's pin: the column leans back, away from the load."""
    return -.34 * S.s, S.high - .22 * S.s


JIB = {"none": 0.0, "jib": 1.0}


def jib_long(S: Size) -> tuple:
    """The jib folded in, what one of its extensions adds, how many it has."""
    return S.outer * .74, S.outer * .50, 2 if S.s < .8 else 3


def lifting(S: Size, a: float) -> tuple:
    """The lifting cylinder's two pins with the main boom at an angle: on the column's foot and under the boom."""
    k = S.s
    return (.30 * k, .05 + .60 * k), along(pins(S), a, .47 * k, -.205 * k)


def steepest(S: Size) -> float:
    """How steep the main boom goes: a cylinder comes out by at most 85 % of its own length."""
    shut = math.dist(*lifting(S, folded(S)[2]))
    return next(a for a in (math.radians(d) for d in range(78, 20, -1)) if math.dist(*lifting(S, a)) <= 1.85 * .985 * shut)


def folded(S: Size) -> tuple:
    p1 = pins(S)
    low = .30 * S.s + .20                                              # the knuckle stands over the legs' beams
    a = -math.asin((p1[1] - low) / S.main)
    p2 = along(p1, a, S.main)
    rise = S.high - .27 * S.s - low
    b = math.pi - math.asin(min(.86, rise / S.outer))
    lo = a + math.radians(FOLD) + 2 * math.pi                          # (not further than the links let it)
    return p1, p2, a, max(b, lo) - 2 * math.pi


def reached(S: Size, n: int, to: tuple, upward: float = 90.0) -> tuple | None:
    """The angles and the length that bring the outer boom's end to ``to``: the main boom steep, the outer one flat, as they do it."""
    p1, best = pins(S), None
    far, steep = longest(S, n), steepest(S)
    for k in range(-20, 157, 2):
        a = math.radians(k / 2)
        if a > steep:
            break
        p2 = along(p1, a, S.main)
        d = math.hypot(to[0] - p2[0], to[1] - p2[1])
        b = math.atan2(to[1] - p2[1], to[0] - p2[0])
        if not S.outer <= d <= far or not math.radians(FOLD) <= b - a <= math.radians(OPEN) or b > math.radians(upward):
            continue
        cost = ((math.degrees(a) - 60) / 26) ** 2 + ((math.degrees(b) - 18) / 26) ** 2 + .3 * (d - S.outer) / S.step
        if best is None or cost < best[0]:
            best = (cost, p2, a, b, d)
    return best


def plan(v) -> Plan:
    S, n, jib = of(v), count(v), v.jib == "jib"
    p1 = pins(S)
    back = 0.0 if v.crane_at == "rear" else math.pi                    # over the bed: a crane at the rear lies forward
    legs = v.legs if v.legs != "auto" else "down" if v.pose == "work" else "up"
    shut = (0.0,) * n
    if v.pose in ("folded", "moving"):
        p1, p2, a, b = folded(S)
        tip = along(p2, b, S.outer)
        turn = -math.pi / 2
        out = shut
        j = (tip, b + math.radians(FOLD - 3), ()) if jib else ()
    elif v.pose == "bed":
        a, b = math.radians(6), math.radians(-4)
        p2 = along(p1, a, S.main)
        tip, turn, out = along(p2, b, S.outer), back, shut
        j = (tip, b + math.radians(FOLD - 3), ()) if jib else ()
    else:
        return at_work(v, S, n, jib, back, legs)
    return Plan(S, n, p1, p2, a, b, out, tip, turn, legs, j, middle(S))


def middle(S: Size) -> float:
    """y of the slewing axis with which the folded booms (they point to the right) stand in the middle of the truck."""
    p1, p2, _a, b = folded(S)
    tip = along(p2, b, S.outer)
    lo, hi = min(p1[0] - .19 * S.s, tip[0] - .15 * S.s), p2[0] + .21 * S.s
    return round((lo + hi) / 2, 3)


BESIDE = 105.0                          # degrees from the rear a crane behind the cab turns at most


def at_work(v, S, n, jib, back, legs) -> Plan:
    ask = v.turn if v.turn is not None else 65.0
    if v.crane_at == "behind_cab":                                     # the cab's roof stands in the booms' way
        ask = max(-BESIDE, min(BESIDE, ask))
    turn = math.pi + math.radians(ask)
    jl, js, jn = jib_long(S)
    jout = js * .75 * jn if jib else 0.0
    reach = v.reach or round((pins(S)[0] + S.main + S.outer + .45 * (longest(S, n) - S.outer) + (jl + jout) * .8 * jib) * 2) / 2
    up = (v.lift if v.lift is not None else 8.0 if jib else 4.5 if v.tool in ("hook", "winch") else 1.5) - v.frame_z + hang(v)
    upward = 90.0 if jib else UPWARD.get(v.tool, UPWARD_TOOL)
    pitch, got, want = math.radians(18), None, reach
    while got is None and up > -3.0:                                   # it goes as far as it can, then as high
        reach = want
        while got is None and reach > .5:
            for more in (0.0, 1.0, 2.0, 3.0, 4.5, 6.0):
                for p in ((18, 0, -25, -50) if jib else (0,)):
                    pitch = math.radians(p)
                    to = (reach - (jl + jout) * math.cos(pitch) * jib, up + more - (jl + jout) * math.sin(pitch) * jib)
                    got = reached(S, n, to, upward)
                    if got and not (jib and not math.radians(FOLD) < pitch - got[3] < math.radians(OPEN)):
                        break
                    got = None
                if got:
                    break
            reach -= .25
        up -= 1.0
    if got is None:                                                    # (not reached by any size: the pose over the bed always goes)
        got = (0, along(pins(S), math.radians(60), S.main), math.radians(60), 0.0, S.outer)
    _c, p2, a, b, d = got
    tip = along(p2, b, d)
    return Plan(S, n, pins(S), p2, a, b, pushed_out(S, n, d - S.outer), tip, turn, legs, (tip, pitch, (js * .75,) * jn) if jib else (), middle(S))


def links(k: float, rel: float) -> tuple:
    """The knuckle's links at a size: where the links' pin and the outer boom's lever stand, in the main boom's own (along, up) from the knuckle."""
    ang = F2 + rel
    q = (k * R2 * math.cos(ang), k * R2 * math.sin(ang))
    o = (k * K1[0], k * K1[1])
    dx, dy = q[0] - o[0], q[1] - o[1]
    D = math.hypot(dx, dy)
    x = (D * D + (k * L1) ** 2 - (k * L2) ** 2) / (2 * D)
    h = math.sqrt(max(0.0, (k * L1) ** 2 - x * x))
    return o, q, (o[0] + x * dx / D + h * dy / D, o[1] + x * dy / D - h * dx / D)
