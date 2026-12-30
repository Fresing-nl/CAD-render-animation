"""A cherry laurel hedge with large shining leaves (task 1015f)."""

from __future__ import annotations

from . import Kind
from ._hedge import Spec, draw as _draw

SPEC = Spec("bw_leaf_laurel", "bw_fill_laurel", size=0.125, broad=0.42, lumps=0.050, lump=0.5, top=0.06, loose=0.12, droop=0.15)


def draw(run):
    _draw(run, SPEC)


KIND = Kind("laurel", "Laurel", "Large shining leaves, green all year", "hedge", draw, high=1.8, wide=0.8,
            post=("bw_green", 0.11), leaf="boards", map=("laurel", "prunus", "photinia", "laurus", "camellia", "elaeagnus"), order=5)
