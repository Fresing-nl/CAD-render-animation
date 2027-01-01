"""Lapped planks on concrete feet."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=False)


KIND = Kind("lap_screen", "Lap screen", "Lapped planks on concrete feet", "fence", draw, high=1.9, wide=.1,
            map=("lap_screen",), order=67, defaults=tuple(dict(layout='overlap', post='concrete', board=0.17).items()))
