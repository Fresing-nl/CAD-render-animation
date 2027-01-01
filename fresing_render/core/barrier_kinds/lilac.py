"""A lilac hedge. The scene month selects the foliage and blossom."""
from . import Kind, _hedge

SPEC = _hedge.Spec("bw_leaf_privet", "bw_fill_privet", size=0.097, broad=0.69, loose=0.55,
                   top=0.083, foot=0.094, many=.82)


def draw(run):
    _hedge.draw(run, SPEC)


KIND = Kind("lilac", "Lilac", "Bare in winter with late spring flowers", "hedge", draw, high=2, wide=1.15,
            post=("bw_green", .11), map=("lilac", "syringa", "lilac"), order=64)
