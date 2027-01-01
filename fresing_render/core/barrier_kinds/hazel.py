"""A hazel hedge. The scene month selects the foliage and blossom."""
from . import Kind, _hedge

SPEC = _hedge.Spec("bw_leaf_beech", "bw_fill_beech", size=0.091, broad=0.81, loose=0.63,
                   top=0.095, foot=0.107, many=.82)


def draw(run):
    _hedge.draw(run, SPEC)


KIND = Kind("hazel", "Hazel", "Bare in winter with early catkins", "hedge", draw, high=2.1, wide=1.35,
            post=("bw_green", .11), map=("hazel", "corylus", "hazel"), order=63)
