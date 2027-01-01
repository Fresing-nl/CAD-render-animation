"""Shoulder to shoulder sharpened boards."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=False)


KIND = Kind("stockade", "Stockade", "Shoulder to shoulder sharpened boards", "fence", draw, high=2.0, wide=.1,
            map=("stockade",), order=65, defaults=tuple(dict(top='pointed', board=0.11, gap=0.002, post='concrete').items()))
