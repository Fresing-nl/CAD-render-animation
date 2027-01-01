"""Slimmer, more drooping winter leaves than beech."""
from . import Kind
from ._hedge import Spec, draw as _draw

SPEC = Spec("bw_leaf_beech", "bw_fill_beech", size=.075, broad=.48, winter="brown",
            droop=.58, lumps=.038, foot=.055, top=.052, many=.84)


def draw(run):
    _draw(run, SPEC)


KIND = Kind("hornbeam", "Hornbeam", "Slender pointed leaves, some still hanging brown in January", "hedge", draw,
            high=1.6, wide=.65, post=("bw_green", .11), map=("hornbeam", "carpinus"), order=4)
