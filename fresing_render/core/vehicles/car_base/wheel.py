"""The wheel of a car: its middle at 0, the left one (task 0836e3)."""
from ..car_frame import Shape
from ..car_kit import wheel_of
from ..kit import Model


def wheel(v):
    return Model(wheel_of(v))


MODULE = Shape("wheel", "Wheel", wheel, asks=("tyre_r", "tyre_w", "rim_r", "rim"))
