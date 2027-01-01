"""Diagonal braces between paired rails."""
from . import Kind, _fence


def draw(run):
    _fence.rail_bay(run)


KIND = Kind("crossbuck", "Cross buck", "Diagonal braces between paired rails", "fence", draw, high=1.15, wide=.1,
            map=("crossbuck",), order=71, defaults=tuple(dict(rails=2, brace=True).items()))
