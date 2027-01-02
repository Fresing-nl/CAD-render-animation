"""A ram that follows what it lifts (task 0884j): drawn as a barrel and stages that come out of one another, each a part of its own ("ram", "ram_1", "ram_2" …).

Its ``Door`` says ``how`` "ram": ``pivot`` = the pin at its foot, ``far`` = {"head": from there to the pin on the body while that is down, "by": the part
it lifts, "stage": 0 the barrel, 1 … ``of`` the stages}. Nobody moves it by hand: ``core/vehicle_moves.py`` works out its lean and how far each stage is out
from the body's own hinge, and the joints follow by a table."""
from __future__ import annotations

import math

from .kit import Door

LAP = .12                                # m a stage stays inside the one before when the ram is right out


def tipped(p, hinge, deg):
    """Where a point (d, z) of a body that tips to the rear is when it is tipped by ``deg``."""
    a, d, z = math.radians(deg), p[0] - hinge[0], p[1] - hinge[1]
    return hinge[0] + d * math.cos(a) + z * math.sin(a), hinge[1] - d * math.sin(a) + z * math.cos(a)


def stages_for(long: float, far: float, barrel: float) -> int:
    """How many stages a ram needs that is ``long`` when it is in and ``far`` when it is out."""
    n = 1
    while n < 9 and (far - barrel) / n > barrel - .02 * n - LAP:
        n += 1
    return n


def draw(s, foot, head, hinge, deg: float, r: float = .105, by: str = "tip") -> None:
    """The ram, in, between two pins (d, z) of a bench whose x counts from the front backwards; ``hinge`` and ``deg`` = how the body tips."""
    (d0, z0), (d1, z1) = foot, head
    L = math.hypot(d1 - d0, z1 - z0)
    far = math.dist(foot, tipped(head, hinge, deg))
    barrel = L - .08
    n = stages_for(L, far, barrel)

    def at(q):
        return (d0 + (d1 - d0) * q / L, 0, z0 + (z1 - z0) * q / L)

    x0, x1 = s.x(d0), s.x(d1)
    s.tube("RAM", "chassis", [at(0), at(barrel)], r, 20, node="ram")
    for k in range(1, n + 1):
        end = barrel + (L - barrel) * k / n
        s.tube("RAM STAGE", "chrome", [at(max(end - (barrel - .02 * k), .02)), at(end)], r * (.88 - .46 * (k - 1) / max(n - 1, 1)), 20, node=f"ram_{k}")
    for k in range(n + 1):
        s.m.doors["ram" if not k else f"ram_{k}"] = Door((x0, 0.0, z0), "ram", {"head": [x1 - x0, 0.0, z1 - z0], "by": by, "stage": k, "of": n})


def arms(s, tube, pin, ys, r: float = .045, by: str = "tail_lift", node: str = "tail_arm") -> None:
    """The arms under a tail lift (task 0884j): from the cross tube below the chassis to the pin at the plate's foot, both (d, z), at every ``ys``. They go
    down with the plate and keep pointing at their tube; the plate goes straight down, so an arm slides a few cm in the tube's bracket, out of sight."""
    d, z = pin[0] - tube[0], pin[1] - tube[1]
    L = math.hypot(d, z)
    front = (tube[0] - d / L * .14, tube[1] - z / L * .14)
    for y in ys:
        s.tube("TAIL LIFT ARM", "chassis", [(front[0], y, front[1]), (pin[0], y, pin[1])], r, 8, node=node)
        s.tube("TAIL LIFT BRACKET", "chassis", [(tube[0], y - .09, tube[1]), (tube[0], y + .09, tube[1])], .095, 12)
    x = s.x(pin[0])
    s.m.doors[node] = Door((x, 0.0, pin[1]), "arm", {"tube": [s.x(tube[0]) - x, 0.0, tube[1] - pin[1]], "by": by})
