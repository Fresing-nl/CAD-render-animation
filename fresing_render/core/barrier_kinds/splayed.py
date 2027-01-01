"""Slant-cut boards on steel posts."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=False)


KIND = Kind("splayed", "Raked pales", "Slant-cut boards on steel posts", "fence", draw, high=1.35, wide=.1,
            map=("splayed",), order=63, defaults=tuple(dict(top='slanted', post='steel', gap=0.04).items()))
