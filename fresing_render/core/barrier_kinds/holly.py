"""A holly hedge. The scene month selects the foliage and blossom."""
from . import Kind, _hedge

SPEC = _hedge.Spec("bw_leaf_laurel", "bw_fill_laurel", size=0.067, broad=0.54, loose=0.15,
                   top=0.022, foot=0.026, many=.82)


def draw(run):
    _hedge.draw(run, SPEC)


KIND = Kind("holly", "Holly", "Evergreen with small May and June flowers", "hedge", draw, high=1.9, wide=0.75,
            post=("bw_green", .11), map=("holly", "ilex", "holly"), order=60)
