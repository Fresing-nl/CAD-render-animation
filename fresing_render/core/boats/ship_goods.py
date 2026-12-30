"""What a ship carries, for her weight (task 0890d; no Blender): how many tonnes and where their middle lies. A module says it with ``cargo=``; ``ship_space.Layout.weigh`` counts it.

Weights of a cubic metre as ships reckon with them (the usual stowage factors): what differs between two loads is what matters here, not the third digit.
"""
import math
from dataclasses import dataclass

DENSE = {"grain": .78, "coal": .85, "ore": 2.5, "sand": 1.55, "stone": 1.6, "oil": .86, "petrol": .74, "lng": .45, "lpg": .56}        # tonnes a cubic metre
BELOW = 14.0                            # tonnes of a long container in the hold: the heavy ones go below


@dataclass(frozen=True)
class Cargo:
    """``at`` = (x, y, z) of its middle of weight in the module's own coordinates; what hangs from a crane counts where its rope leaves the boom, for there it pulls.
    ``floor``: loose or liquid, lying on a floor at this height: she takes as much of it as she can carry at her draught, and with less in it the middle sinks. None = all of it, as it is."""
    tonnes: float
    at: tuple = (0.0, 0.0, 0.0)
    floor: float | None = None

    def share(self, q: float):
        """What is left of it when only the share ``q`` goes in."""
        if self.floor is None or q >= 1:
            return self
        x, y, z = self.at
        return Cargo(self.tonnes * q, (x, y, self.floor + (z - self.floor) * q), self.floor)


def bottom(depth: float) -> float:
    """The height of a hold's or a tank's floor over the ship's bottom."""
    return min(2.0, .5 + .08 * depth)


def fill(kind: str, long: float, wide: float, floor: float, top: float, x: float = 0.0) -> tuple:
    """A hold or tank full of ``kind`` up to ``top``; () = nothing in it."""
    if kind not in DENSE or top <= floor:
        return ()
    return (Cargo(DENSE[kind] * long * wide * (top - floor), (x, 0.0, (floor + top) / 2), floor),)


def ball(kind: str, x: float, z: float, r: float) -> tuple:
    if kind not in DENSE:
        return ()
    return (Cargo(DENSE[kind] * 4 / 3 * math.pi * r ** 3, (x, 0.0, z), z - r),)
