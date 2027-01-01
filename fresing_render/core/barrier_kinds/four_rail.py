"""Four nailed rails on timber posts."""
from . import Kind, _fence


def draw(run):
    _fence.rail_bay(run)


KIND = Kind("four_rail", "Four rails", "Four nailed rails on timber posts", "fence", draw, high=1.25, wide=.1,
            map=("four_rail",), order=70, defaults=tuple(dict(rails=4).items()))
