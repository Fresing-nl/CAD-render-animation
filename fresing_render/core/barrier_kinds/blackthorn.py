"""A blackthorn hedge. The scene month selects the foliage and blossom."""
from . import Kind, _hedge

SPEC = _hedge.Spec("bw_leaf_thorn", "bw_fill_thorn", size=0.041, broad=0.51, loose=0.72,
                   top=0.108, foot=0.122, many=.82)


def draw(run):
    _hedge.draw(run, SPEC)


KIND = Kind("blackthorn", "Blackthorn", "Bare in winter with white April blossom", "hedge", draw, high=1.7, wide=1.2,
            post=("bw_green", .11), map=("blackthorn", "prunus_spinosa", "blackthorn"), order=62)
