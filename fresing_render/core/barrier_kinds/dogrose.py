"""A dog rose hedge. The scene month selects the foliage and blossom."""
from . import Kind, _hedge

SPEC = _hedge.Spec("bw_leaf_thorn", "bw_fill_thorn", size=0.055, broad=0.56, loose=0.82,
                   top=0.123, foot=0.139, many=.82)


def draw(run):
    _hedge.draw(run, SPEC)


KIND = Kind("dogrose", "Dog rose", "Bare in winter with June and July flowers", "hedge", draw, high=1.45, wide=1.18,
            post=("bw_green", .11), map=("dogrose", "rosa", "rose"), order=65)
