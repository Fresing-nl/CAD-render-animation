"""Crossed timber battens over solid boards."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=False)


KIND = Kind("trellis", "Trellis screen", "Crossed timber battens over solid boards", "fence", draw, high=1.8, wide=.1,
            map=("trellis",), order=64, defaults=tuple(dict(top='lattice', board=0.18, gap=0.004).items()))
