"""Narrow pointed pales with daylight between."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=False)


KIND = Kind("cottage", "Cottage pales", "Narrow pointed pales with daylight between", "fence", draw, high=0.95, wide=.1,
            map=("cottage",), order=60, defaults=tuple(dict(top='pointed', board=0.078, gap=0.053).items()))
