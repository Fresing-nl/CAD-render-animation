"""A privet hedge, clipped square twice a year (task 1015f)."""

from __future__ import annotations

from . import Kind
from ._hedge import Spec, draw as _draw

SPEC = Spec("bw_leaf_privet", "bw_fill_privet", size=0.042, broad=0.48, lumps=0.022, top=0.03, winter="bare")


def draw(run):
    _draw(run, SPEC)


KIND = Kind("hedge", "Privet", "Small leaves, clipped square. The usual garden hedge", "hedge", draw, high=1.4, wide=0.6,
            post=("bw_green", 0.11), leaf="boards", map=("privet", "ligustrum", "hedge"), order=1)
