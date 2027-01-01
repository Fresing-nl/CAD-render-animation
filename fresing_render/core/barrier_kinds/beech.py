"""A beech or hornbeam hedge: it keeps its brown leaves in winter (task 1015f)."""

from __future__ import annotations

from . import Kind
from ._hedge import Spec, draw as _draw

SPEC = Spec("bw_leaf_beech", "bw_fill_beech", size=0.066, broad=0.66, lumps=0.030, lump=0.5, top=0.035, winter="brown")


def draw(run):
    _draw(run, SPEC)


KIND = Kind("beech", "Beech", "Broad leaves; in winter they stay on it, brown", "hedge", draw, high=1.8, wide=0.6,
            post=("bw_green", 0.11), leaf="boards", map=("beech", "fagus", "hornbeam", "carpinus"), order=3)
