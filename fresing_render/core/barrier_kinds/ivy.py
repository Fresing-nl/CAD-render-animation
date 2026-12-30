"""Ivy grown up a wire fence: a thin green wall (task 1015f)."""

from __future__ import annotations

from . import Kind
from ._hedge import Spec, draw as _draw

SPEC = Spec("bw_ivy", "bw_fill_ivy", size=0.062, broad=0.95, lumps=0.022, lump=0.35, top=0.05, taper=0.0, droop=0.8, net=True)


def draw(run):
    _draw(run, SPEC)


KIND = Kind("ivy", "Ivy on wire", "Ivy grown up a wire fence, a thin green wall", "hedge", draw, high=1.7, wide=0.22,
            post=("bw_green", 0.11), leaf="none", map=("ivy", "hedera"), order=8)
