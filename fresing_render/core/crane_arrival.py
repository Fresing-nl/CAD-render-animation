"""An all-terrain crane drives onto site (task 0847f): the way in to where it will stand, and the order in which it sets itself up –
legs out, jacks down, boom up, round, out, hook down. Pure numbers; ``blender/crane_arrival.py`` makes ordinary steps of them.

Metres and radians for the way; the set-up in the crane file's own units (degrees, mm), as ``core/lifting_path.py``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

LEFT, RIGHT, BEHIND = "LEFT", "RIGHT", "BEHIND"
SIDES = (LEFT, RIGHT, BEHIND)
WORDS = {LEFT: "from the left", RIGHT: "from the right", BEHIND: "from behind"}
EASY = 1.25                         # the bend is this much wider than the tightest it can drive
RAMP = 0.35                         # share of the bend in which it is steered in, and out again
CLEAR = 25.0                        # degrees: the boom is over the driver's cab from here on, so the crane may turn round

# how fast each thing goes in the film (mm/s, degrees/s) and how long a step is at least and at most (s). A real crane takes
# minutes; the steps are ordinary ones, so each can be made longer
SPEEDS = {"legs": 220.0, "jacks": 110.0, "luff": 6.0, "slew": 9.0, "tele": 900.0, "hoist": 900.0}
LEAST, MOST = 2.0, 12.0


def radius(kmax: float, rate: float, a_lat: float, speed: float) -> float:
    """m: a bend it can steer, takes without slowing down for the pull, and has time to steer into (``way`` ramps it over ``RAMP``)."""
    ramp = RAMP * math.pi / 2.0 / (1.0 - RAMP)               # x the radius = the metres in which it is steered in
    return EASY * max(1.0 / kmax, speed ** 2 / a_lat, math.sqrt(speed / (rate * ramp)))


def way(end, heading: float, side: str, far: float, radius: float, last: float) -> list:
    """Points (x, y) of the way to ``end``, where it arrives looking along ``heading``: ``far`` metres straight, a quarter turn of
    ``radius`` that comes and goes evenly, as a driver steers it, and ``last`` metres straight. ``BEHIND``: straight on."""
    ex, ey = float(end[0]), float(end[1])
    c, s = math.cos(heading), math.sin(heading)
    if side == BEHIND:
        pts = [(-(far + last), 0.0), (-(far + last) / 2.0, 0.0), (0.0, 0.0)]
    else:
        turn = 1.0 if side == LEFT else -1.0             # from its left it comes across and turns left
        n = 240
        long = radius * math.pi / 2.0 / (1.0 - RAMP)     # (a bend that ramps up and down is longer than its arc)
        h, x, y, back = 0.0, -last, 0.0, []
        for i in range(n + 1):
            back.append((x, y))
            u = (i + 0.5) / n
            k = min(u / RAMP, (1.0 - u) / RAMP, 1.0) / radius
            h2 = h - turn * k * long / n                 # backwards along the way
            m = 0.5 * (h + h2)
            x, y, h = x - math.cos(m) * long / n, y - math.sin(m) * long / n, h2
        x, y = back[-1]
        d = -turn * math.pi / 2.0
        start = (x - math.cos(d) * far, y - math.sin(d) * far)
        half = (x - math.cos(d) * far / 2.0, y - math.sin(d) * far / 2.0)
        bend = [back[round(n * q / 6)] for q in range(7)]
        pts = [start, *([half] if far > 1.5 * radius else []), *bend[::-1], (-last / 2.0, 0.0), (0.0, 0.0)]
    return [(ex + c * x - s * y, ey + s * x + c * y) for x, y in pts]


@dataclass
class Step:
    word: str                       # "Legs out"
    joint: str                      # the crane file's name of the joint
    value: float                    # at the end, degrees or mm
    seconds: float
    beside: bool = False            # together with the step before


@dataclass
class Tie:
    """How the hook is tied while it drives (``blender/hook_tie.py``): the sling's joint and its values, how low the hook goes."""
    joint: str
    tied: float
    loose: float                    # the sling with the hook lowered; 0 = off the hook
    slack: float                    # the hoist then, mm
    seconds: float = 4.0            # taking it off


def seconds(kind: str, by: float) -> float:
    return round(min(max(abs(by) / SPEEDS[kind], LEAST), MOST), 1)


def set_up(want: dict, role: dict, legs: str = "Outriggers", jacks: str = "Jacks", start: dict | None = None,
           tie: Tie | None = None) -> list:
    """From the travel pose (``start``; a joint not in it: 0) to ``want`` in the order a crane does it. ``role`` = {"luff": joint
    name …} as the crane's file says (``lifting_reach.Rig.role``). Joints that stay where they are get no step. ``tie``: its hook is tied
    to the bumper: let go on its legs, before the boom moves."""
    out: list = []
    now = {k: float(v) for k, v in (start or {}).items()}

    def to(word, kind, joint, value, beside=False):
        by = float(value) - now.get(joint, 0.0)
        if joint and abs(by) > 1e-3:
            out.append(Step(word, joint, float(value), seconds(kind, by), beside and bool(out)))
            now[joint] = float(value)

    def of(name):
        return float(want.get(name, 0.0)) if name else 0.0
    luff, slew, tele, hoist = (role.get(k) for k in ("luff", "slew", "tele", "hoist"))
    to("Legs out", "legs", legs, of(legs))
    to("Jacks down", "jacks", jacks, of(jacks))
    if tie is not None:
        to("Hook lowered", "hoist", hoist, tie.slack)
        now[tie.joint] = tie.tied
        if len(out) and out[-1].word == "Hook lowered":                  # (the sling follows the hook, in the same time)
            out.append(Step("Sling slack", tie.joint, tie.loose, out[-1].seconds, True))
            now[tie.joint] = tie.loose
        out.append(Step("Hook let go", tie.joint, 0.0, tie.seconds))
        to("Hook up again", "hoist", hoist, 0.0)
    up = max(of(luff), CLEAR) if abs(of(slew) - now.get(slew, 0.0)) > 1e-3 else of(luff)
    to("Boom up", "luff", luff, up)
    to("Turns round", "slew", slew, of(slew))
    if up > of(luff) + 1e-3:
        to("Boom down again", "luff", luff, of(luff))
    n = len(out)
    to("Boom out", "tele", tele, of(tele))
    to("Hook down", "hoist", hoist, of(hoist), beside=len(out) > n)
    if len(out) > 1 and out[-1].beside:                  # the two end together, so the hook never runs up into the boom's head
        out[-1].seconds = out[-2].seconds = max(out[-1].seconds, out[-2].seconds)
    return out


def ready_to_lift(want: dict, legs: str = "Outriggers", jacks: str = "Jacks") -> bool:
    """Does the crane stand on its legs in this pose (else there is nothing to set up)?"""
    return abs(float(want.get(legs, 0.0))) > 1.0 and abs(float(want.get(jacks, 0.0))) > 1.0


# the names of its steps (a step of the arrival is known by its name when it is made again)
STEP_WORDS = ("Legs out", "Jacks down", "Hook lowered", "Sling slack", "Hook let go", "Hook up again",
              "Boom up", "Turns round", "Boom down again", "Boom out", "Hook down")
