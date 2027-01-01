"""A firethorn hedge. The scene month selects the foliage and blossom."""
from . import Kind, _hedge

SPEC = _hedge.Spec("bw_leaf_box", "bw_fill_box", size=0.044, broad=0.38, loose=0.38,
                   top=0.057, foot=0.065, many=.82)


def draw(run):
    _hedge.draw(run, SPEC)


KIND = Kind("firethorn", "Firethorn", "Evergreen with late spring flowers", "hedge", draw, high=1.5, wide=0.74,
            post=("bw_green", .11), map=("firethorn", "pyracantha", "firethorn"), order=66)
