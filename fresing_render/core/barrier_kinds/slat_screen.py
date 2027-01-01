"""Horizontal narrow battens on steel."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=True)


KIND = Kind("slat_screen", "Batten screen", "Horizontal narrow battens on steel", "fence", draw, high=1.55, wide=.1,
            map=("slat_screen",), order=68, defaults=tuple(dict(lying=True, post='steel', board=0.07, gap=0.038).items()))
