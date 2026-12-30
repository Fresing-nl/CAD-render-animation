"""A low hedge of box, clipped sharp (task 1015f)."""

from __future__ import annotations

from . import Kind
from ._hedge import Spec, draw as _draw

SPEC = Spec("bw_leaf_box", "bw_fill_box", size=0.022, broad=0.60, lumps=0.010, lump=0.30, top=0.010, taper=0.03, many=1.15)


def draw(run):
    _draw(run, SPEC)


KIND = Kind("box", "Box, clipped low", "Tiny leaves, clipped sharp and low, round beds and front gardens", "hedge", draw, high=0.6, wide=0.4,
            post=("bw_green", 0.11), leaf="boards", map=("box", "buxus", "ilex", "boxwood"), order=2)
