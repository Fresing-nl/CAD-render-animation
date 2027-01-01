"""Staggered upright faces with light between."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=False)


KIND = Kind("shadowbox", "Shadow box", "Staggered upright faces with light between", "fence", draw, high=1.8, wide=.1,
            map=("shadowbox",), order=66, defaults=tuple(dict(layout='both', gap=0.055, top='dog_eared').items()))
