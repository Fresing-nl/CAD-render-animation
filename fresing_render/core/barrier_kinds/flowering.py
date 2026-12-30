"""A loose hedge that flowers (task 1015f)."""

from __future__ import annotations

from . import Kind
from ._hedge import Spec, draw as _draw

SPEC = Spec("bw_leaf_privet", "bw_fill_thorn", size=0.050, broad=0.58, lumps=0.12, lump=0.65, top=0.16, taper=0.05, loose=0.75, foot=0.08, winter="bare", bloom=42.0)


def draw(run):
    _draw(run, SPEC)


KIND = Kind("flowering", "Flowering, loose", "Left to grow as it likes, full of blossom in summer, bare in winter", "hedge", draw, high=1.6, wide=1.1,
            post=("bw_green", 0.11), leaf="boards", map=("flowering", "rosa", "rose", "syringa", "lilac", "forsythia", "hydrangea", "spiraea", "hibiscus", "nerium", "oleander"), order=7)
