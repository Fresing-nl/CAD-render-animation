"""A field hedge of hawthorn: uneven, open at the foot, bare in winter (task 1015f)."""

from __future__ import annotations

from . import Kind
from ._hedge import Spec, draw as _draw

SPEC = Spec("bw_leaf_thorn", "bw_fill_thorn", size=0.044, broad=0.75, lumps=0.09, lump=0.7, top=0.14, taper=0.18, loose=0.55, foot=0.22, winter="bare", many=0.85)


def draw(run):
    _draw(run, SPEC)


KIND = Kind("hawthorn", "Hawthorn, in the field", "Uneven and open at the foot, twigs seen through it, bare in winter", "hedge", draw, high=1.9, wide=1.2,
            post=("bw_green", 0.11), leaf="bars", map=("hawthorn", "crataegus", "blackthorn", "hedgerow", "field", "corylus", "acer"), order=6)
