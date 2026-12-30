"""Reflecting contour tape (task 0883k; no Blender): where the rules ask for it, as strips a body or a trailer sticks on.

UN R48 6.21 as explained in "Conspicuity marking requirements" of Logistics UK and the British government, edition 7 (Dec 2026), read 25 Dec 2026:
https://assets.publishing.service.gov.uk/media/688206659fab8e2e86160fc0/conspicuity-marking-requirements-goods-vehicle.pdf (the regulation's own text could not
be opened). Tape 50 mm wide (R104); sides white or yellow, rear red or yellow.
"""
from __future__ import annotations

TAPE = .05
TICK = .30                                              # length of a corner's two strips: at least .25
LOW, HIGH = .25, 1.50                                   # the lower line above the ground; to 2.50 where the bodywork leaves no other place
END, TOP = .60, .40                                     # it begins this close to the vehicle's ends, the corners this close to the top
SHARE = .80                                             # of the length (the width) it covers, gaps left out


def asked(tonnes: float, length: float, width: float, trailer: bool = False, tractor: bool = False, closed: bool = True) -> tuple:
    """(sides, rear): "contour", "line" or "". ``tonnes`` = the most it may weigh; ``closed`` = a body with walls to its top. Goods vehicles over 7.5 t and
    trailers over 3.5 t; not tractors; no sides up to 6 m long, no rear up to 2.10 m wide."""
    if tractor or tonnes <= (3.5 if trailer else 7.5):
        return "", ""
    return ("contour" if closed else "line") if length > 6.0 else "", ("contour" if closed else "line") if width > 2.10 else ""


def side(x0: float, x1: float, low: float, top: float, how: str = "contour") -> list:
    """Strips on a side from ``x0`` (rear) to ``x1`` (front): [(middle x, middle z, along x, along z)]: the line at ``low``, and the two upper corners."""
    out = [((x0 + x1) / 2, low, x1 - x0, TAPE)] if how else []
    if how == "contour":
        for x, s in ((x0, 1), (x1, -1)):
            out += [(x + s * TICK / 2, top - TAPE / 2, TICK, TAPE), (x + s * TAPE / 2, top - TAPE - (TICK - TAPE) / 2, TAPE, TICK - TAPE)]
    return out


def rear(half: float, low: float, top: float, how: str = "contour", middle: float = .02) -> list:
    """Strips on the left half of the rear (the right half is its mirror image): [(middle y, middle z, along y, along z)], ``half`` = its outer edge."""
    out = [((middle + half) / 2, low, half - middle, TAPE)] if how else []
    if how == "contour":
        out += [((middle + half) / 2, top - TAPE / 2, half - middle, TAPE), (half - TAPE / 2, (low + top) / 2 - TAPE / 4, TAPE, top - low - 1.5 * TAPE)]
    return out


def problems(strips: list, front: float, back: float, roof: float, stop_lamps=()) -> list:
    """What is wrong with the strips of a side, in words; places on the vehicle, z from the ground. ``back`` < ``front``."""
    out = []
    if not strips:
        return ["No tape"]
    line = [s for s in strips if s[2] > 2 * TICK] or strips[:1]
    a, b = min(s[0] - s[2] / 2 for s in line), max(s[0] + s[2] / 2 for s in line)
    if a - back > END or front - b > END:
        out.append("The line does not begin within 0.60 m of the ends")
    if sum(s[2] for s in line) < SHARE * (front - back):
        out.append("The line covers less than 80 % of the length")
    if not all(LOW <= s[1] <= 2.5 for s in line):
        out.append("The line is not between 0.25 and 2.50 m above the ground")
    if len(strips) > len(line) and roof - max(s[1] + s[3] / 2 for s in strips) > TOP:
        out.append("The corners are not within 0.40 m of the top")
    if any(abs(s[0] - p[0]) < s[2] / 2 + .2 and abs(s[1] - p[1]) < s[3] / 2 + .2 for s in strips for p in stop_lamps):
        out.append("Tape is closer than 0.20 m to a stop lamp")
    return out
