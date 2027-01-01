"""Rounded heads dip between raised posts."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=False)


KIND = Kind("scallop", "Scalloped bays", "Rounded heads dip between raised posts", "fence", draw, high=1.25, wide=.1,
            map=("scallop",), order=61, defaults=tuple(dict(top='rounded', board=0.095, gap=0.029, curve=-1).items()))
