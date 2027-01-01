"""A raised arch of dog-eared boards."""
from . import Kind, _fence


def draw(run):
    _fence.timber(run, lying=False)


KIND = Kind("arched", "Arched screen", "A raised arch of dog-eared boards", "fence", draw, high=1.65, wide=.1,
            map=("arched",), order=62, defaults=tuple(dict(top='dog_eared', curve=1).items()))
