"""Horizontal planks cover alternate seams."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=True)


KIND = Kind("shiplap", "Horizontal lap", "Horizontal planks cover alternate seams", "fence", draw, high=1.7, wide=.1,
            map=("shiplap",), order=69, defaults=tuple(dict(lying=True, layout='overlap', board=0.17).items()))
