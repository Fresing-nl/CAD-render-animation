"""A yew hedge. The scene month selects the foliage and blossom."""
from . import Kind, _hedge

SPEC = _hedge.Spec("bw_leaf_conifer", "bw_fill_conifer", size=0.046, broad=0.48, loose=0.04,
                   top=0.006, foot=0.007, many=.82)


def draw(run):
    _hedge.draw(run, SPEC)


KIND = Kind("yew", "Yew", "Evergreen sprays with cones", "hedge", draw, high=2, wide=0.75,
            post=("bw_green", .11), map=("yew", "taxus", "yew"), order=61)
