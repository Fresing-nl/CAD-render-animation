"""What a ship carries, for her weight (task 0890d; no Blender): how many tonnes and where their middle lies. A module says it with ``cargo=``; ``ship_space.Layout.weigh`` counts it.

Weights of a cubic metre as ships reckon with them (the usual stowage factors): what differs between two loads is what matters here, not the third digit.
"""
import math
from dataclasses import dataclass, replace

DENSE = {"grain": .78, "coal": .85, "ore": 2.5, "sand": 1.55, "stone": 1.6, "oil": .86, "petrol": .74, "lng": .45, "lpg": .56}        # tonnes a cubic metre
BELOW = 14.0                            # tonnes of a long container in the hold: the heavy ones go below


@dataclass(frozen=True)
class _Layer:
    """A tank between two changes of slope. At h above its foot the area is a + b h + c h²."""
    height: float
    a: float
    b: float = 0.
    c: float = 0.

    def volume(self, h):
        return h * (self.a + h * (self.b / 2 + h * self.c / 3))

    def moment(self, h):
        return h * h * (self.a / 2 + h * (self.b / 3 + h * self.c / 4))

    def filled(self, volume):
        if not self.b and not self.c:
            return replace(self, height=volume / self.a)
        # Volume increases even where the area starts to shrink.
        low, high = 0., self.height
        for _ in range(48):
            mid = (low + high) / 2
            if self.volume(mid) < volume:
                low = mid
            else:
                high = mid
        return replace(self, height=(low + high) / 2)


def _middle(layers):
    """Volume and height of its middle above the tank bottom."""
    volume = moment = base = 0.
    for layer in layers:
        v = layer.volume(layer.height)
        moment += base * v + layer.moment(layer.height)
        volume += v
        base += layer.height
    return volume, moment / volume if volume else 0.


@dataclass(frozen=True)
class Cargo:
    """``at`` = (x, y, z) of its middle of weight in the module's own coordinates; what hangs from a crane counts where its rope leaves the boom, for there it pulls.
    ``floor``: loose or liquid, lying on a floor at this height: she takes as much of it as she can carry at her draught, and with less in it the middle sinks. None = all of it, as it is."""
    tonnes: float
    at: tuple = (0.0, 0.0, 0.0)
    floor: float | None = None
    layers: tuple[_Layer, ...] = ()    # filled part, bottom up, for a tank with varying cross-section

    def share(self, q: float):
        """What is left of it when only the share ``q`` goes in."""
        if self.floor is None or q >= 1:
            return self
        x, y, z = self.at
        q = max(0., q)
        if not self.layers:
            return Cargo(self.tonnes * q, (x, y, self.floor + (z - self.floor) * q), self.floor)
        left = q * sum(layer.volume(layer.height) for layer in self.layers)
        filled = []
        for layer in self.layers:
            if left <= 0:
                break
            v = layer.volume(layer.height)
            if left < v:
                filled.append(layer.filled(left))
                break
            filled.append(layer)
            left -= v
        _, height = _middle(filled)
        return Cargo(self.tonnes * q, (x, y, self.floor + height), self.floor, tuple(filled))


def bottom(depth: float) -> float:
    """The height of a hold's or a tank's floor over the ship's bottom."""
    return min(2.0, .5 + .08 * depth)


def fill(kind: str, long: float, wide: float, floor: float, top: float, x: float = 0.0) -> tuple:
    """A hold or tank full of ``kind`` up to ``top``; () = nothing in it."""
    if kind not in DENSE or top <= floor:
        return ()
    return (Cargo(DENSE[kind] * long * wide * (top - floor), (x, 0.0, (floor + top) / 2), floor),)


def ball(kind: str, x: float, z: float, r: float) -> tuple:
    if kind not in DENSE or r <= 0:
        return ()
    # Horizontal slices of the sphere have area pi h (2r - h).
    layer = _Layer(2 * r, 0., 2 * math.pi * r, -math.pi)
    return (Cargo(DENSE[kind] * layer.volume(2 * r), (x, 0., z), z - r, (layer,)),)


def trunk(kind: str, long: float, wide: float, floor: float, top: float, x: float, *,
          shoulder: float, end_slope: float, across: float, side_slope: float) -> tuple:
    """A box below deck (z = 0). Above it the trunk limits the breadth. Each end and side
    comes in by its slope in metres per metre of rise above the shoulder."""
    if kind not in DENSE or top <= floor:
        return ()
    if top <= 0:
        return fill(kind, long, wide, floor, top, x)
    layers = [_Layer(-floor, long * wide)] if floor < 0 else []

    def dimensions(z):
        rise = max(0., z - shoulder)
        return long - 2 * end_slope * rise, min(wide, across - 2 * side_slope * rise)

    # Break at the shoulder and where the sloping cover first cuts into the tank.
    base = max(0., floor)
    cross = shoulder + max(0., across - wide) / (2 * side_slope) if side_slope else shoulder
    levels = sorted({base, top, *(z for z in (shoulder, cross) if base < z < top)})
    for low, high in zip(levels, levels[1:]):
        h = high - low
        length, breadth = dimensions(low)
        end_length, end_breadth = dimensions(high)
        dl, dw = (end_length - length) / h, (end_breadth - breadth) / h
        # The product of two linearly changing dimensions is quadratic.
        layers.append(_Layer(h, length * breadth, dl * breadth + dw * length, dl * dw))
    volume, height = _middle(layers)
    return (Cargo(DENSE[kind] * volume, (x, 0., floor + height), floor, tuple(layers)),)
